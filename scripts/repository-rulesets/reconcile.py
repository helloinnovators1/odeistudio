#!/usr/bin/env python3
"""Discover job-level checks on main and reconcile ODEI's ruleset policy files.

The native GitHub ruleset still requires explicit context names. This script
keeps those names dynamic by deriving them from the latest completed check-run
for each GitHub Actions job on the current main commit.

Live application is opt-in and requires ODEI_RULESET_ADMIN_TOKEN with
repository Administration: write permission. It only replaces the required
status-check contexts; all other live ruleset protections are preserved.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API = "https://api.github.com"
RULESET_ID = 28698756
ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "docs/repository-rulesets/required-checks.json"
RULESET = ROOT / "docs/repository-rulesets/odeistudio-main-protection-ruleset.json"


def request_json(method: str, url: str, token: str, payload: dict | None = None) -> dict:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        url,
        data=body,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "odeistudio-ruleset-reconciler",
        },
    )
    try:
        with urlopen(request, timeout=30) as response:
            raw = response.read()
            return json.loads(raw.decode("utf-8")) if raw else {}
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API {method} {url} returned {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"GitHub API request failed: {exc}") from exc


def discover_checks(repo: str, branch: str, token: str) -> tuple[str, list[str]]:
    branch_data = request_json("GET", f"{API}/repos/{repo}/branches/{branch}", token)
    sha = branch_data["commit"]["sha"]
    latest_by_name: dict[str, dict] = {}
    page = 1
    while True:
        data = request_json(
            "GET",
            f"{API}/repos/{repo}/commits/{sha}/check-runs?per_page=100&page={page}",
            token,
        )
        runs = data.get("check_runs", [])
        for run in runs:
            app = run.get("app") or {}
            if app.get("slug") != "github-actions" and app.get("name") != "GitHub Actions":
                continue
            name = run.get("name")
            if not name:
                continue
            prior = latest_by_name.get(name)
            if prior is None or run.get("created_at", "") > prior.get("created_at", ""):
                latest_by_name[name] = run
        if len(runs) < 100:
            break
        page += 1

    if not latest_by_name:
        raise RuntimeError(f"No GitHub Actions job check-runs were found for {branch}@{sha}.")

    pending = sorted(
        name for name, run in latest_by_name.items()
        if run.get("status") != "completed"
    )
    failed = sorted(
        f"{name} ({run.get('conclusion')})"
        for name, run in latest_by_name.items()
        if run.get("status") == "completed" and run.get("conclusion") != "success"
    )
    if pending:
        raise RuntimeError(
            "Refusing to reconcile while checks are still running: " + ", ".join(pending)
        )
    if failed:
        raise RuntimeError(
            "Refusing to turn failed jobs into a reduced required-check set: " + ", ".join(failed)
        )

    return sha, sorted(latest_by_name)


def write_policy(repo: str, branch: str, sha: str, contexts: list[str]) -> bool:
    previous = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    previous_contexts = sorted(
        item.get("context", "") for item in previous.get("required_status_checks", [])
    )
    ruleset = json.loads(RULESET.read_text(encoding="utf-8"))
    required_rule = next(
        (rule for rule in ruleset.get("rules", []) if rule.get("type") == "required_status_checks"),
        None,
    )
    if required_rule is None:
        raise RuntimeError("Importable ruleset JSON has no required_status_checks rule.")
    previous_import_contexts = sorted(
        item.get("context", "")
        for item in required_rule.get("parameters", {}).get("required_status_checks", [])
    )
    # Do not create a daily PR merely because main received an unrelated commit.
    # Reconcile only when the actual discovered job-name set or generated JSON drifts.
    if previous_contexts == contexts and previous_import_contexts == contexts:
        return False

    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    manifest = {
        "schema_version": 1,
        "repository": repo,
        "target": f"refs/heads/{branch}",
        "source": "Latest successful GitHub Actions job-level check-runs on the current main commit",
        "observed_main_sha": sha,
        "observed_at": now,
        "refresh_policy": (
            "Automatically rediscover successful job-level check names from main; "
            "open a reviewable PR when names change; apply the live ruleset only "
            "after the generated manifest is merged and an authorized admin opts in."
        ),
        "required_status_checks": [{"context": name} for name in contexts],
    }
    required_rule.setdefault("parameters", {})["required_status_checks"] = manifest[
        "required_status_checks"
    ]
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    RULESET.write_text(json.dumps(ruleset, indent=2) + "\n", encoding="utf-8")
    return True


def apply_live(repo: str, token: str, contexts: list[str]) -> dict:
    current = request_json("GET", f"{API}/repos/{repo}/rulesets/{RULESET_ID}", token)
    rules = current.get("rules", [])
    required_rule = next(
        (rule for rule in rules if rule.get("type") == "required_status_checks"),
        None,
    )
    if required_rule is None:
        raise RuntimeError("Live ruleset has no required_status_checks rule; refusing to replace it.")
    required_rule.setdefault("parameters", {})["required_status_checks"] = [
        {"context": name} for name in contexts
    ]
    payload = {
        "name": current["name"],
        "target": current["target"],
        "enforcement": current["enforcement"],
        "conditions": current["conditions"],
        "rules": rules,
        "bypass_actors": current.get("bypass_actors", []),
    }
    return request_json(
        "PUT", f"{API}/repos/{repo}/rulesets/{RULESET_ID}", token, payload
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "helloinnovators1/odeistudio"))
    parser.add_argument("--branch", default="main")
    parser.add_argument("--apply-live", action="store_true")
    args = parser.parse_args()
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        parser.error("Set GH_TOKEN or GITHUB_TOKEN with repository read access.")

    sha, contexts = discover_checks(args.repo, args.branch, token)
    write_policy(args.repo, args.branch, sha, contexts)
    print(f"Discovered {len(contexts)} successful job-level checks on {args.branch}@{sha}:")
    for name in contexts:
        print(f"  - {name}")

    if args.apply_live:
        admin_token = os.environ.get("ODEI_RULESET_ADMIN_TOKEN")
        if not admin_token:
            raise RuntimeError(
                "--apply-live requires ODEI_RULESET_ADMIN_TOKEN with repository Administration: write."
            )
        result = apply_live(args.repo, admin_token, contexts)
        saved = next(
            rule for rule in result.get("rules", [])
            if rule.get("type") == "required_status_checks"
        )
        saved_contexts = sorted(
            item["context"] for item in saved.get("parameters", {}).get("required_status_checks", [])
        )
        if saved_contexts != contexts:
            raise RuntimeError("Live ruleset update returned a context list different from the generated manifest.")
        print(f"Verified live ruleset {RULESET_ID} with {len(saved_contexts)} required job checks.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (KeyError, OSError, RuntimeError, ValueError) as exc:
        print(f"ruleset reconciliation failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
