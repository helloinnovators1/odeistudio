"""Immutable local model-package manifests for promotion handoff.

The central, tenant-scoped model registry belongs in the API/control plane.
This worker-side component creates a verifiable package manifest and refuses
to mark a candidate eligible unless its evaluation gate passed.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Mapping


class RegistryError(ValueError):
    """Model package is incomplete, mutable or not evaluation-qualified."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def create_model_package(
    *,
    output_root: str | Path,
    model_id: str,
    model_version: str,
    base_model_revision: str,
    dataset_fingerprint: str,
    artifact_paths: list[str],
    evaluation_report: Mapping[str, Any],
) -> dict[str, Any]:
    if not all(isinstance(v, str) and v.strip() for v in (model_id, model_version, base_model_revision, dataset_fingerprint)):
        raise RegistryError("model identity, version, base revision and dataset fingerprint are required")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", model_id) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", model_version):
        raise RegistryError("model ID or version contains unsupported characters")
    if not isinstance(evaluation_report, Mapping):
        raise RegistryError("evaluation report must be a mapping")
    if (
        evaluation_report.get("gate") != "passed"
        or evaluation_report.get("base_model_revision") != base_model_revision
        or evaluation_report.get("dataset_fingerprint") != dataset_fingerprint
    ):
        raise RegistryError("candidate has no passing evaluation for the pinned model and dataset")
    report_body = {key: value for key, value in evaluation_report.items() if key != "evidence_sha256"}
    try:
        expected_report_hash = hashlib.sha256(
            json.dumps(report_body, sort_keys=True, separators=(",", ":"), allow_nan=False)
            .encode("utf-8", errors="strict")
        ).hexdigest()
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise RegistryError("evaluation evidence is not canonical finite JSON") from exc
    if evaluation_report.get("evidence_sha256") != expected_report_hash:
        raise RegistryError("evaluation evidence digest is invalid")

    if (
        not isinstance(artifact_paths, list)
        or not artifact_paths
        or any(
            not isinstance(relative, str)
            or not relative
            or len(relative) > 1024
            or Path(relative).is_absolute()
            or "\\\\" in relative
            or any(part in {"", ".", ".."} for part in relative.split("/"))
            for relative in artifact_paths
        )
        or len(set(artifact_paths)) != len(artifact_paths)
    ):
        raise RegistryError("artifact paths must be unique normalized relative paths")

    root = Path(output_root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    artifacts = []
    for relative in sorted(artifact_paths):
        candidate = root / relative
        try:
            # Enforce the same no-symlink-components policy as worker staging;
            # a final-file check alone misses symlinked parent directories.
            current = root
            for part in Path(relative).parts:
                current = current / part
                if current.is_symlink():
                    raise RegistryError("model artifacts must not use symlinked path components")
            resolved = candidate.resolve(strict=True)
            resolved.relative_to(root)
        except RegistryError:
            raise
        except (OSError, ValueError) as exc:
            raise RegistryError("artifact path is missing or escapes package root") from exc
        if not resolved.is_file():
            raise RegistryError("model artifacts must be regular non-symlink files")
        artifacts.append({
            "path": resolved.relative_to(root).as_posix(),
            "size_bytes": resolved.stat().st_size,
            "sha256": _sha256(resolved),
        })
    if not artifacts:
        raise RegistryError("at least one model artifact is required")

    manifest = {
        "schema_version": 1,
        "model_id": model_id,
        "model_version": model_version,
        "base_model_revision": base_model_revision,
        "dataset_fingerprint": dataset_fingerprint,
        "artifacts": artifacts,
        "evaluation_evidence_sha256": expected_report_hash,
        "promotion_eligible": True,
        "deployment_status": "not_deployed",
    }
    destination = root / f"{model_id}.{model_version}.model-package.json"
    fd, temporary_name = tempfile.mkstemp(prefix=".model-package-", dir=root)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(manifest, stream, sort_keys=True, separators=(",", ":"), allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary_name, destination)
        os.unlink(temporary_name)
        directory_fd = os.open(root, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    except FileExistsError as exc:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise RegistryError("model version already exists and is immutable") from exc
    except Exception:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise
    return manifest
