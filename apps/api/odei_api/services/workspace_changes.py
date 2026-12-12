"""Bounded extraction of worker workspace changes against an immutable ZIP snapshot.

The result is review input only. It never writes to the source workspace or applies changes.
"""
from __future__ import annotations

import hashlib
import io
import os
import pathlib
import re
import stat
import zipfile
from typing import Any

_MAX_FILES = 20
_MAX_FILE_BYTES = 1_000_000
_MAX_TOTAL_BYTES = 5_000_000
_MAX_SCAN_BYTES = 100_000_000
_FORBIDDEN_PARTS = {".git", ".ssh", ".aws", ".azure", ".kube", "__pycache__", "secrets", "credentials"}
_FORBIDDEN_NAMES = {".env", ".env.local", ".env.production", "id_rsa", "id_ed25519"}
_SECRET_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".keystore")
_PATH_PART = re.compile(r"^[A-Za-z0-9._ -]{1,128}$")


class WorkspaceChangeError(ValueError):
    """Workspace changes cannot safely be represented as a review proposal."""


def _safe_relative_path(value: str) -> str:
    path = pathlib.PurePosixPath(value)
    if (
        not value or value.startswith("/") or "\\" in value
        or any(part in {"", ".", ".."} or not _PATH_PART.fullmatch(part) for part in path.parts)
        or any(part.lower() in _FORBIDDEN_PARTS for part in path.parts)
        or path.name.lower() in _FORBIDDEN_NAMES
        or path.name.lower().endswith(_SECRET_SUFFIXES)
    ):
        raise WorkspaceChangeError("workspace change contains an unsafe or credential path")
    return path.as_posix()


def _decode_text(path: str, data: bytes) -> str:
    if len(data) > _MAX_FILE_BYTES:
        raise WorkspaceChangeError("workspace change exceeds the per-file review limit")
    if b"\x00" in data:
        raise WorkspaceChangeError("binary workspace changes cannot be proposed for text review")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise WorkspaceChangeError("non-UTF-8 workspace changes cannot be proposed for text review") from exc


def capture_workspace_changes(snapshot_archive: bytes, workspace: str | pathlib.Path) -> dict[str, Any]:
    """Return a bounded base/change/hash payload suitable for a review-only proposal."""
    if not isinstance(snapshot_archive, bytes) or not snapshot_archive:
        raise WorkspaceChangeError("immutable workspace snapshot is unavailable")
    root = pathlib.Path(workspace)
    if root.is_symlink() or not root.is_dir():
        raise WorkspaceChangeError("worker workspace is not a real directory")
    root = root.resolve(strict=True)

    baseline: dict[str, bytes] = {}
    baseline_scan_bytes = 0
    try:
        with zipfile.ZipFile(io.BytesIO(snapshot_archive)) as archive:
            for entry in archive.infolist():
                if entry.is_dir():
                    continue
                name = _safe_relative_path(entry.filename)
                mode = entry.external_attr >> 16
                kind = stat.S_IFMT(mode)
                if kind not in {0, stat.S_IFREG}:
                    raise WorkspaceChangeError("snapshot contains a link or special filesystem entry")
                if name in baseline:
                    raise WorkspaceChangeError("snapshot contains duplicate normalized paths")
                if entry.file_size > _MAX_SCAN_BYTES or baseline_scan_bytes + entry.file_size > _MAX_SCAN_BYTES:
                    raise WorkspaceChangeError("snapshot exceeds the bounded workspace comparison scan limit")
                baseline_scan_bytes += entry.file_size
                baseline[name] = archive.read(entry)
    except (zipfile.BadZipFile, OSError, RuntimeError) as exc:
        raise WorkspaceChangeError("immutable workspace snapshot is invalid") from exc

    current: dict[str, bytes] = {}
    current_scan_bytes = 0
    for directory, dirnames, filenames in os.walk(root, followlinks=False):
        base = pathlib.Path(directory)
        for name in list(dirnames):
            candidate = base / name
            if candidate.is_symlink():
                raise WorkspaceChangeError("worker created a symbolic link; refusing to propose changes")
            _safe_relative_path(candidate.relative_to(root).as_posix() + "/placeholder")
        for name in filenames:
            candidate = base / name
            if candidate.is_symlink() or not candidate.is_file():
                raise WorkspaceChangeError("worker created a link or special filesystem entry")
            relative = _safe_relative_path(candidate.relative_to(root).as_posix())
            resolved = candidate.resolve(strict=True)
            if root not in resolved.parents:
                raise WorkspaceChangeError("workspace file escaped the worker root")
            file_size = candidate.stat().st_size
            if file_size > _MAX_SCAN_BYTES or current_scan_bytes + file_size > _MAX_SCAN_BYTES:
                raise WorkspaceChangeError("worker workspace exceeds the bounded comparison scan limit")
            current_scan_bytes += file_size
            current[relative] = candidate.read_bytes()

    changed_paths = sorted(
        path for path in set(baseline) | set(current)
        if baseline.get(path) != current.get(path)
    )
    if len(changed_paths) > _MAX_FILES:
        raise WorkspaceChangeError("workspace change exceeds the 20-file review limit")

    base_files: dict[str, str] = {}
    changes: dict[str, str | None] = {}
    expected_base_hashes: dict[str, str | None] = {}
    total_bytes = 0
    for path in changed_paths:
        old, new = baseline.get(path), current.get(path)
        if old is None and "/" in path:
            raise WorkspaceChangeError("new files are limited to workspace-root paths until nested directory creation is supported")
        old_text = _decode_text(path, old) if old is not None else None
        new_text = _decode_text(path, new) if new is not None else None
        total_bytes += (len(old) if old is not None else 0) + (len(new) if new is not None else 0)
        if total_bytes > _MAX_TOTAL_BYTES:
            raise WorkspaceChangeError("workspace change exceeds the 5 MB aggregate review limit")
        if old_text is not None:
            base_files[path] = old_text
        changes[path] = new_text
        expected_base_hashes[path] = hashlib.sha256(old).hexdigest() if old is not None else None

    return {
        "base_files": base_files,
        "changes": changes,
        "expected_base_hashes": expected_base_hashes,
        "changed_file_count": len(changed_paths),
        "content_bytes": total_bytes,
        "status": "ready" if changed_paths else "unchanged",
    }
