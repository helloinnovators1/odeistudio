"""Authenticated worker job envelope, resource policy and artifact staging.

HMAC provides integrity/authenticity only when the signing secret is protected
and provisioned out-of-band. Production deployments should use asymmetric
signatures backed by a managed key service and short-lived worker identities.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import shutil
import sqlite3
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping

_JOB_ID = re.compile(r"^[a-f0-9]{16,64}$")
_REQUIRED = {
    "schema_version", "job_id", "organization_id", "project_id",
    "dataset_fingerprint", "base_model_revision", "recipe_id",
    "issued_at", "expires_at", "idempotency_key", "resource_limits",
}


class ContractError(ValueError):
    """An envelope or artifact violates the worker execution contract."""


@dataclass(frozen=True)
class ResourceLimits:
    cpu_cores: int
    memory_mb: int
    gpu_count: int
    disk_mb: int
    wall_time_seconds: int

    @classmethod
    def parse(cls, value: Mapping[str, Any]) -> "ResourceLimits":
        try:
            limits = cls(**{key: value[key] for key in cls.__dataclass_fields__})
        except (KeyError, TypeError) as exc:
            raise ContractError("resource limits are incomplete") from exc
        bounds = {
            "cpu_cores": (1, 256),
            "memory_mb": (512, 1_048_576),
            "gpu_count": (0, 16),
            "disk_mb": (256, 4_194_304),
            "wall_time_seconds": (60, 604_800),
        }
        for name, (minimum, maximum) in bounds.items():
            item = getattr(limits, name)
            if isinstance(item, bool) or not isinstance(item, int) or not minimum <= item <= maximum:
                raise ContractError(f"resource limit {name} is outside policy")
        return limits


def canonical_json(payload: Mapping[str, Any]) -> bytes:
    try:
        return json.dumps(
            payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8", errors="strict")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise ContractError("envelope payload must be canonical JSON") from exc


def sign_envelope(payload: Mapping[str, Any], secret: bytes) -> str:
    if len(secret) < 32:
        raise ContractError("signing secret must contain at least 32 bytes")
    return hmac.new(secret, canonical_json(payload), hashlib.sha256).hexdigest()


def verify_envelope(
    envelope: Mapping[str, Any],
    secret: bytes,
    *,
    now: int | None = None,
    max_lifetime_seconds: int = 900,
) -> dict[str, Any]:
    if not isinstance(secret, bytes) or len(secret) < 32:
        raise ContractError("worker signing secret is not configured securely")
    if not isinstance(envelope, Mapping) or set(envelope) != _REQUIRED | {"signature"}:
        raise ContractError("envelope fields do not match the contract")
    payload = {key: envelope[key] for key in _REQUIRED}
    signature = envelope.get("signature")
    if not isinstance(signature, str) or not hmac.compare_digest(sign_envelope(payload, secret), signature):
        raise ContractError("invalid envelope signature")
    if (
        isinstance(payload["schema_version"], bool)
        or not isinstance(payload["schema_version"], int)
        or payload["schema_version"] != 1
        or not isinstance(payload["job_id"], str)
        or not _JOB_ID.fullmatch(payload["job_id"])
    ):
        raise ContractError("unsupported schema or invalid job identifier")
    for field in ("organization_id", "project_id", "dataset_fingerprint", "base_model_revision", "recipe_id", "idempotency_key"):
        if not isinstance(payload[field], str) or not payload[field].strip() or len(payload[field]) > 512:
            raise ContractError(f"invalid {field}")
    current = int(time.time()) if now is None else now
    if isinstance(current, bool) or not isinstance(current, int) or current < 0:
        raise ContractError("worker clock must be a non-negative integer Unix timestamp")
    if (
        isinstance(max_lifetime_seconds, bool)
        or not isinstance(max_lifetime_seconds, int)
        or not 1 <= max_lifetime_seconds <= 86_400
    ):
        raise ContractError("maximum envelope lifetime is outside policy")
    issued, expires = payload["issued_at"], payload["expires_at"]
    if isinstance(issued, bool) or isinstance(expires, bool) or not isinstance(issued, int) or not isinstance(expires, int):
        raise ContractError("envelope timestamps must be integer Unix seconds")
    if issued > current + 30 or expires <= current or expires <= issued or expires - issued > max_lifetime_seconds:
        raise ContractError("envelope is expired or outside its permitted lifetime")
    payload["resource_limits"] = asdict(ResourceLimits.parse(payload["resource_limits"]))
    return payload


class EnvelopeReplayGuard:
    """Persistently reject reuse of a verified organization/idempotency key."""

    def __init__(self, database: str | Path):
        self.database = str(database)
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS consumed_envelopes (
                    organization_id TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    job_id TEXT NOT NULL,
                    expires_at INTEGER NOT NULL,
                    PRIMARY KEY (organization_id, idempotency_key),
                    UNIQUE (job_id)
                )
            """)

    def _connect(self):
        return sqlite3.connect(self.database, timeout=10, isolation_level="IMMEDIATE")

    def consume(self, verified_payload: Mapping[str, Any], *, now: int | None = None) -> None:
        """Consume a payload returned by verify_envelope exactly once."""
        if not isinstance(verified_payload, Mapping):
            raise ContractError("verified envelope identity is incomplete")
        string_fields = ("organization_id", "idempotency_key", "job_id")
        if any(
            not isinstance(verified_payload.get(key), str)
            or not verified_payload[key].strip()
            or len(verified_payload[key]) > 512
            for key in string_fields
        ) or not _JOB_ID.fullmatch(verified_payload["job_id"]):
            raise ContractError("verified envelope identity is incomplete")
        expires_at = verified_payload.get("expires_at")
        if isinstance(expires_at, bool) or not isinstance(expires_at, int) or expires_at < 1:
            raise ContractError("verified envelope expiry is invalid")
        current = int(time.time()) if now is None else now
        if isinstance(current, bool) or not isinstance(current, int) or current < 0:
            raise ContractError("replay-guard clock must be a non-negative integer")
        if expires_at <= current:
            raise ContractError("cannot consume an expired envelope")
        with self._connect() as connection:
            connection.execute("DELETE FROM consumed_envelopes WHERE expires_at<=?", (current,))
            try:
                connection.execute(
                    """INSERT INTO consumed_envelopes
                       (organization_id, idempotency_key, job_id, expires_at)
                       VALUES (?, ?, ?, ?)""",
                    (
                        verified_payload["organization_id"],
                        verified_payload["idempotency_key"],
                        verified_payload["job_id"],
                        verified_payload["expires_at"],
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise ContractError("job envelope replay or duplicate job identity rejected") from exc


def stage_artifact(source_root: str | Path, relative_path: str, destination_root: str | Path) -> dict[str, Any]:
    """Copy one regular file into a private staging area and verify its digest."""
    if (
        not isinstance(relative_path, str)
        or not relative_path
        or Path(relative_path).is_absolute()
        or "\\" in relative_path
        or any(part in {"", ".", ".."} for part in relative_path.split("/"))
    ):
        raise ContractError("artifact source path must be a normalized relative path")
    source_root = Path(source_root).resolve(strict=True)
    source = source_root / relative_path
    try:
        # Reject symlinks in every path component, not just the final filename.
        # A symlinked parent can otherwise resolve back inside the allowed root.
        current = source_root
        for part in Path(relative_path).parts:
            current = current / part
            if current.is_symlink():
                raise ContractError("only regular non-symlink artifacts may be staged")
        resolved = source.resolve(strict=True)
        resolved.relative_to(source_root)
    except ContractError:
        raise
    except (OSError, ValueError) as exc:
        raise ContractError("artifact source is missing or escapes the allowed root") from exc
    if not resolved.is_file():
        raise ContractError("only regular non-symlink artifacts may be staged")

    destination_root = Path(destination_root)
    destination_root.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".odei-stage-", dir=destination_root))
    destination = staging / resolved.name
    digest = hashlib.sha256()
    size = 0
    try:
        with resolved.open("rb") as reader, destination.open("xb") as writer:
            for chunk in iter(lambda: reader.read(1024 * 1024), b""):
                writer.write(chunk)
                digest.update(chunk)
                size += len(chunk)
            writer.flush()
            os.fsync(writer.fileno())
        return {
            "staging_directory": str(staging),
            "artifact_path": str(destination),
            "size_bytes": size,
            "sha256": digest.hexdigest(),
        }
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise
