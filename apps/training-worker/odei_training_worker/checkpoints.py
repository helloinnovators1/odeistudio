"""Crash-consistent checkpoint manifests for the isolated worker.

Training frameworks write their checkpoint payloads. This module inventories
those files, commits a manifest atomically, and verifies the manifest before
recovery. It does not deserialize model or optimizer state.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

_JOB_ID = re.compile(r"^[a-f0-9]{16,64}$")


class CheckpointError(ValueError):
    """Raised when a checkpoint cannot be safely committed or recovered."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_artifact(root: Path, relative_path: str) -> Path:
    candidate = root / relative_path
    try:
        resolved = candidate.resolve(strict=True)
        resolved.relative_to(root.resolve(strict=True))
    except (OSError, ValueError) as exc:
        raise CheckpointError("artifact path is missing or escapes the checkpoint root") from exc
    if candidate.is_symlink() or not resolved.is_file():
        raise CheckpointError("checkpoint artifacts must be regular, non-symlink files")
    return resolved


class CheckpointStore:
    """Persist a verified manifest as the commit point for a checkpoint."""

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def commit(
        self,
        *,
        job_id: str,
        sequence: int,
        base_model_revision: str,
        dataset_fingerprint: str,
        artifact_paths: list[str],
    ) -> dict[str, Any]:
        if not _JOB_ID.fullmatch(job_id):
            raise CheckpointError("invalid job identifier")
        if sequence < 1 or not base_model_revision or not dataset_fingerprint:
            raise CheckpointError("checkpoint identity and sequence are required")
        if not artifact_paths or len(set(artifact_paths)) != len(artifact_paths):
            raise CheckpointError("at least one unique artifact is required")

        artifacts = []
        for relative in sorted(artifact_paths):
            path = _safe_artifact(self.root, relative)
            artifacts.append({
                "path": path.relative_to(self.root).as_posix(),
                "size_bytes": path.stat().st_size,
                "sha256": _sha256(path),
            })

        manifest = {
            "schema_version": 1,
            "job_id": job_id,
            "sequence": sequence,
            "base_model_revision": base_model_revision,
            "dataset_fingerprint": dataset_fingerprint,
            "artifacts": artifacts,
        }
        destination = self.root / f"{job_id}.{sequence}.checkpoint.json"
        if destination.exists():
            raise CheckpointError("checkpoint sequence already committed")

        fd, temporary_name = tempfile.mkstemp(prefix=".checkpoint-", dir=self.root)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(manifest, stream, sort_keys=True, separators=(",", ":"))
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary_name, destination)
            directory_fd = os.open(self.root, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        except Exception:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass
            raise
        return manifest

    def recover(
        self,
        *,
        job_id: str,
        expected_base_model_revision: str,
        expected_dataset_fingerprint: str,
    ) -> dict[str, Any] | None:
        if not _JOB_ID.fullmatch(job_id):
            raise CheckpointError("invalid job identifier")
        manifests = sorted(
            self.root.glob(f"{job_id}.*.checkpoint.json"),
            key=lambda item: int(item.name.split(".")[1]),
            reverse=True,
        )
        for manifest_path in manifests:
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                if manifest.get("schema_version") != 1 or manifest.get("job_id") != job_id:
                    continue
                if manifest.get("base_model_revision") != expected_base_model_revision:
                    continue
                if manifest.get("dataset_fingerprint") != expected_dataset_fingerprint:
                    continue
                artifacts = manifest.get("artifacts")
                if not isinstance(artifacts, list) or not artifacts:
                    continue
                verified = True
                for artifact in artifacts:
                    path = _safe_artifact(self.root, artifact["path"])
                    if path.stat().st_size != artifact["size_bytes"] or _sha256(path) != artifact["sha256"]:
                        verified = False
                        break
                if verified:
                    return manifest
            except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
                continue
        return None
