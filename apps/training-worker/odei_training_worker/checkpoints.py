"""Crash-consistent checkpoint manifests for the isolated worker.

Training frameworks write checkpoint payloads. This module commits a manifest
only after validating artifact paths and hashes; it never deserializes weights.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path, PureWindowsPath
from typing import Any

_JOB_ID = re.compile(r"^[a-f0-9]{16,64}$")


class CheckpointError(ValueError):
    """Raised when a checkpoint cannot be safely committed or recovered."""


def _validate_relative_path(relative_path: Any) -> str:
    if (
        not isinstance(relative_path, str)
        or not relative_path
        or "\x00" in relative_path
        or "\\" in relative_path
        or PureWindowsPath(relative_path).drive
        or PureWindowsPath(relative_path).is_absolute()
    ):
        raise CheckpointError("artifact path must be a normalized relative path")
    parts = relative_path.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise CheckpointError("artifact path contains an unsafe path component")
    if Path(relative_path).is_absolute():
        raise CheckpointError("artifact path must be relative")
    return relative_path


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_artifact(root: Path, relative_path: str) -> Path:
    relative_path = _validate_relative_path(relative_path)
    candidate = root.joinpath(*relative_path.split("/"))
    try:
        root_resolved = root.resolve(strict=True)
        # Reject symlinks in every component, including parents. Checking
        # only the final path misses aliases through symlinked directories.
        current = root
        for part in relative_path.split("/"):
            current = current / part
            if current.is_symlink():
                raise CheckpointError("checkpoint artifacts must not use symlinked path components")
        resolved = candidate.resolve(strict=True)
        resolved.relative_to(root_resolved)
    except CheckpointError:
        raise
    except (OSError, ValueError) as exc:
        raise CheckpointError("artifact path is missing or escapes the checkpoint root") from exc
    if not resolved.is_file():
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
        if not isinstance(job_id, str) or not _JOB_ID.fullmatch(job_id):
            raise CheckpointError("invalid job identifier")
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1:
            raise CheckpointError("checkpoint sequence must be a positive integer")
        if not isinstance(base_model_revision, str) or not base_model_revision:
            raise CheckpointError("base model revision is required")
        if not isinstance(dataset_fingerprint, str) or not dataset_fingerprint:
            raise CheckpointError("dataset fingerprint is required")
        if (
            not isinstance(artifact_paths, list)
            or not artifact_paths
            or any(not isinstance(item, str) for item in artifact_paths)
        ):
            raise CheckpointError("at least one string artifact path is required")
        normalized_paths = [_validate_relative_path(item) for item in artifact_paths]
        if len(set(normalized_paths)) != len(normalized_paths):
            raise CheckpointError("checkpoint artifact paths must be unique")

        artifacts = []
        for relative in sorted(normalized_paths):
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
        fd, temporary_name = tempfile.mkstemp(prefix=".checkpoint-", dir=self.root)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(manifest, stream, sort_keys=True, separators=(",", ":"))
                stream.flush()
                os.fsync(stream.fileno())
            # Hard-link is an atomic create-if-absent commit point; unlike
            # os.replace it cannot silently overwrite an existing sequence.
            os.link(temporary_name, destination)
            os.unlink(temporary_name)
            directory_fd = os.open(self.root, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        except FileExistsError as exc:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass
            raise CheckpointError("checkpoint sequence already committed") from exc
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
        if not isinstance(job_id, str) or not _JOB_ID.fullmatch(job_id):
            raise CheckpointError("invalid job identifier")
        manifests = []
        for path in self.root.glob(f"{job_id}.*.checkpoint.json"):
            match = re.fullmatch(rf"{re.escape(job_id)}\.(\d+)\.checkpoint\.json", path.name)
            if match:
                manifests.append((int(match.group(1)), path))
        manifests.sort(key=lambda item: item[0], reverse=True)
        for _, manifest_path in manifests:
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                if (
                    not isinstance(manifest, dict)
                    or type(manifest.get("schema_version")) is not int
                    or manifest.get("schema_version") != 1
                    or manifest.get("job_id") != job_id
                ):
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
                    if not isinstance(artifact, dict):
                        verified = False
                        break
                    path = _safe_artifact(self.root, artifact.get("path"))
                    size_bytes = artifact.get("size_bytes")
                    digest = artifact.get("sha256")
                    if (
                        isinstance(size_bytes, bool)
                        or not isinstance(size_bytes, int)
                        or size_bytes < 0
                        or path.stat().st_size != size_bytes
                        or not isinstance(digest, str)
                        or not re.fullmatch(r"[a-f0-9]{64}", digest)
                        or _sha256(path) != digest
                    ):
                        verified = False
                        break
                if verified:
                    return manifest
            except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
                continue
        return None
