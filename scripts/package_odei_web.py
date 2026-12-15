#!/usr/bin/env python3
"""Create a credential-free static ODEI web bundle for disconnected hosting accounts."""
from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
PROVIDERS = {
    "vercel": "Use Vercel Git integration or its supported repository deployment workflow. This ZIP is portable static output, not a replacement for Vercel project configuration. Configure the documented base path and a separately hosted API origin.",
    "namecheap-shared": "Upload the contents of this archive to the domain document root using cPanel File Manager or SFTP/FTP. Configure SPA fallback rewrites and a separately hosted API origin.",
    "bluehost-shared": "Upload the contents of this archive to the domain document root using File Manager or SFTP/FTP. Configure SPA fallback rewrites and a separately hosted API origin.",
    "generic-static": "Upload the contents of this archive to the static document root and configure SPA fallback rewrites."
}
DENIED_NAME = re.compile(r"(^|/)(\.env(?:\..*)?|.*\.(?:pem|key|p12|pfx)|id_rsa|credentials?\.json|secrets?\.(?:json|ya?ml))$", re.I)
SECRET_MARKERS = (
    re.compile(rb"-----BEGIN (?:RSA |EC )?PRIVATE KEY-----"),
    re.compile(rb"mongodb(?:\+srv)?://[^/\s:]+:[^@\s]+@", re.I),
    re.compile(rb"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(rb"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(rb"\bsk-[A-Za-z0-9]{24,}\b"),
)


def safe_files(dist: Path) -> list[Path]:
    if not dist.is_dir():
        raise ValueError(f"Build output directory does not exist: {dist}")
    files = []
    for path in sorted(dist.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Refusing symlink in static artifact: {path.relative_to(dist)}")
        if not path.is_file():
            continue
        relative = path.relative_to(dist).as_posix()
        if DENIED_NAME.search(relative):
            raise ValueError(f"Refusing credential-like file in static artifact: {relative}")
        if relative.startswith("/") or ".." in PurePosixPath(relative).parts:
            raise ValueError(f"Unsafe artifact path: {relative}")
        content = path.read_bytes()
        if any(marker.search(content) for marker in SECRET_MARKERS):
            raise ValueError(f"Refusing likely credential material in static artifact: {relative}")
        files.append(path)
    if not files:
        raise ValueError("Build output directory is empty")
    if not any(path.name == "index.html" for path in files):
        raise ValueError("Static build is missing index.html")
    return files


def build_bundle(dist: Path, output: Path, provider: str, base_path: str) -> Path:
    if provider not in PROVIDERS:
        raise ValueError(f"Unknown static hosting profile: {provider}")
    if not base_path.startswith("/") or not base_path.endswith("/") or "//" in base_path:
        raise ValueError("base path must begin and end with one slash")
    files = safe_files(dist)
    if output.resolve() == dist.resolve() or dist.resolve() in output.resolve().parents:
        raise ValueError("Output archive must be outside the build output directory")
    output.parent.mkdir(parents=True, exist_ok=True)
    readme = (
        "ODEI Studio static web artifact\n"
        f"Provider profile: {provider}\n"
        f"Expected base path: {base_path}\n\n"
        f"{PROVIDERS[provider]}\n\n"
        "This archive contains only public static web assets. It does not contain "
        "the FastAPI API, workers, database, identity provider, secrets or OCI runtime. "
        "Do not add server credentials to browser environment variables.\n"
    )
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            archive.write(path, path.relative_to(dist).as_posix())
        archive.writestr("ODEI_DEPLOYMENT_README.txt", readme)
        archive.writestr("odei-static-deployment.json", json.dumps({
            "provider_profile": provider,
            "base_path": base_path,
            "artifact_kind": "public-static-web-only",
            "api_and_workers_included": False,
            "secrets_included": False
        }, indent=2) + "\n")
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=sorted(PROVIDERS), required=True)
    parser.add_argument("--dist", type=Path, default=ROOT / "apps" / "web" / "dist")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--base-path", default="/")
    args = parser.parse_args()
    output = args.output or ROOT / "artifacts" / "deploy" / f"odei-web-{args.provider}.zip"
    try:
        result = build_bundle(args.dist.resolve(), output.resolve(), args.provider, args.base_path)
        print(f"created static-only deployment artifact: {result}")
        return 0
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"package-error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
