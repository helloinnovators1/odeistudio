"""Read-only ODEI NEXUS CLI for inspecting durable task state and events.

This first CLI slice deliberately exposes no approval, execution, patch, merge,
deployment, or arbitrary tool commands. Authorization remains server-side.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

_MAX_RESPONSE_BYTES = 1_000_000
_DEFAULT_TIMEOUT_SECONDS = 15


class CliError(RuntimeError):
    """A safe, user-displayable CLI error."""


class _NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        # Never forward a bearer token to a redirected origin or path.
        return None


def _validate_api_root(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CliError("ODEI_API_URL must be set to the API root (including /api/v1).")
    parsed = urlsplit(value.strip())
    try:
        parsed.port
    except ValueError:
        raise CliError("ODEI_API_URL contains an invalid port.") from None
    host = (parsed.hostname or "").lower()
    local_hosts = {"localhost", "127.0.0.1", "::1"}
    if parsed.scheme != "https" and not (parsed.scheme == "http" and host in local_hosts):
        raise CliError("ODEI_API_URL must use HTTPS; HTTP is allowed only for loopback development.")
    if not host or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise CliError("ODEI_API_URL is not a valid API root.")
    if not parsed.path or parsed.path == "/":
        raise CliError("ODEI_API_URL must include the API prefix, for example /api/v1.")
    return value.strip().rstrip("/")


def _validate_access_token(value: str) -> str:
    if (
        not isinstance(value, str) or not value or value != value.strip()
        or len(value) > 16_384
        or any(not char.isascii() or ord(char) < 33 or ord(char) == 127 for char in value)
    ):
        raise CliError("ODEI_ACCESS_TOKEN is malformed; use a trimmed short-lived token.")
    return value


def _required_identifier(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise CliError(f"{field} is required and must not contain surrounding whitespace.")
    if len(value) > 128 or any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise CliError(f"{field} is invalid.")
    return quote(value, safe="")


def _request_json(
    *,
    api_root: str,
    token: str,
    path: str,
    timeout: int = _DEFAULT_TIMEOUT_SECONDS,
    opener_factory: Any | None = None,
) -> dict[str, Any]:
    url = f"{api_root}/{path.lstrip('/')}"
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "odei-cli/0.1",
        },
        method="GET",
    )
    factory = opener_factory if opener_factory is not None else build_opener
    opener = factory(_NoRedirectHandler())
    try:
        with opener.open(request, timeout=timeout) as response:
            raw = response.read(_MAX_RESPONSE_BYTES + 1)
    except HTTPError as exc:
        # Do not print response bodies, which may contain provider/internal data.
        raise CliError(f"ODEI API returned HTTP {exc.code}.") from None
    except (URLError, TimeoutError, OSError) as exc:
        raise CliError(f"Could not reach the ODEI API ({type(exc).__name__}).") from None
    if len(raw) > _MAX_RESPONSE_BYTES:
        raise CliError("ODEI API response exceeded the 1 MB safety limit.")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise CliError("ODEI API returned an invalid JSON response.") from None
    if not isinstance(payload, dict):
        raise CliError("ODEI API returned an unexpected response shape.")
    return payload


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="odei",
        description="Inspect ODEI NEXUS tasks and execution history. Commands are read-only.",
    )
    parser.add_argument("--timeout", type=int, default=_DEFAULT_TIMEOUT_SECONDS)
    commands = parser.add_subparsers(dest="resource", required=True)

    task = commands.add_parser("task", help="inspect a durable NEXUS task")
    task_commands = task.add_subparsers(dest="action", required=True)
    task_history = task_commands.add_parser("list", help="list authorized project task history")
    task_history.add_argument("--organization", required=True)
    task_history.add_argument("--project", required=True)
    task_history.add_argument("--limit", type=int, default=50)
    task_history.add_argument("--before-created-at")
    task_history.add_argument("--before-task-id")

    for action in ("show", "events"):
        command = task_commands.add_parser(action, help=f"read task {action}")
        command.add_argument("--organization", required=True)
        command.add_argument("--project", required=True)
        command.add_argument("--task", required=True)
        if action == "events":
            command.add_argument("--after-version", type=int, default=-1)
            command.add_argument("--limit", type=int, default=50)

    execution = commands.add_parser("execution", help="inspect durable execution history")
    execution_commands = execution.add_subparsers(dest="action", required=True)
    history = execution_commands.add_parser("list", help="list authorized project execution runs")
    history.add_argument("--organization", required=True)
    history.add_argument("--project", required=True)
    history.add_argument("--limit", type=int, default=50)
    history.add_argument("--before-created-at")
    history.add_argument("--before-run-id")

    profiles = execution_commands.add_parser("profiles", help="list approved execution profiles")
    profiles.add_argument("--organization", required=True)
    profiles.add_argument("--project", required=True)

    for action in ("show", "events"):
        command = execution_commands.add_parser(action, help=f"read execution {action}")
        command.add_argument("--organization", required=True)
        command.add_argument("--project", required=True)
        command.add_argument("--task", required=True)
        command.add_argument("--run", required=True)
        if action == "events":
            command.add_argument("--after-version", type=int, default=-1)
            command.add_argument("--limit", type=int, default=50)
    return parser


def _resource_path(args: argparse.Namespace) -> str:
    org = _required_identifier(args.organization, "organization")
    project = _required_identifier(args.project, "project")
    root = f"organizations/{org}/projects/{project}"
    if args.resource == "task":
        if args.action == "list":
            query: dict[str, str | int] = {"limit": args.limit}
            if args.before_created_at is not None:
                query["before_created_at"] = args.before_created_at
                query["before_task_id"] = args.before_task_id
            return f"{root}/tasks?{urlencode(query)}"
        task = _required_identifier(args.task, "task")
        path = f"{root}/tasks/{task}"
        if args.action == "events":
            query = urlencode({"after_version": args.after_version, "limit": args.limit})
            return f"{path}/events?{query}"
        return path

    if args.action == "profiles":
        return f"{root}/execution/profiles"
    if args.action == "list":
        query: dict[str, str | int] = {"limit": args.limit}
        if args.before_created_at is not None:
            query["before_created_at"] = args.before_created_at
            query["before_run_id"] = args.before_run_id
        return f"{root}/executions?{urlencode(query)}"

    task = _required_identifier(args.task, "task")
    run = _required_identifier(args.run, "run")
    path = f"{root}/tasks/{task}/executions/{run}"
    if args.action == "events":
        query = urlencode({"after_version": args.after_version, "limit": args.limit})
        return f"{path}/events?{query}"
    return path


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if isinstance(args.timeout, bool) or not 1 <= args.timeout <= 60:
        parser.error("--timeout must be between 1 and 60 seconds")
    if args.action == "events":
        if args.after_version < -1 or not 1 <= args.limit <= 100:
            parser.error("--after-version must be >= -1 and --limit must be between 1 and 100")
    if args.resource == "execution" and args.action == "list":
        if not 1 <= args.limit <= 100:
            parser.error("--limit must be between 1 and 100")
        if (args.before_created_at is None) != (args.before_run_id is None):
            parser.error("--before-created-at and --before-run-id must be supplied together")
    if args.resource == "task" and args.action == "list":
        if not 1 <= args.limit <= 100:
            parser.error("--limit must be between 1 and 100")
        if (args.before_created_at is None) != (args.before_task_id is None):
            parser.error("--before-created-at and --before-task-id must be supplied together")
    try:
        env = os.environ
        api_root = _validate_api_root(env.get("ODEI_API_URL", ""))
        token = _validate_access_token(env.get("ODEI_ACCESS_TOKEN", ""))
        path = _resource_path(args)
        payload = _request_json(
            api_root=api_root,
            token=token,
            path=path,
            timeout=args.timeout,
        )
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    except CliError as exc:
        print(f"odei: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
