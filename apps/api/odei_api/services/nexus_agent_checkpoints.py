"""Authenticated encryption primitives for durable NEXUS agent continuations.

This module deliberately contains no tool dispatcher. A checkpoint is opaque until
its authenticated tenant, project, principal and run scope has been verified.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
from collections.abc import Mapping
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from odei_api.config import get_settings

_ALGORITHM = "AES-256-GCM"
_FORMAT_VERSION = 1
_MAX_CHECKPOINT_BYTES = 256 * 1024


class AgentCheckpointError(RuntimeError):
    """A checkpoint is unavailable, malformed, out of scope or unauthentic."""


def _scope(
    *, organization_id: str, project_id: str, owner_issuer: str,
    owner_subject: str, run_id: str,
) -> dict[str, str]:
    values = {
        "organization_id": organization_id,
        "project_id": project_id,
        "owner_issuer": owner_issuer,
        "owner_subject": owner_subject,
        "run_id": run_id,
    }
    for name, value in values.items():
        if type(value) is not str or not value or value != value.strip() or len(value) > 512:
            raise AgentCheckpointError(f"invalid checkpoint {name}")
    if not owner_issuer.startswith("https://"):
        raise AgentCheckpointError("checkpoint principal issuer must be HTTPS")
    return values


def _key() -> bytes:
    configured = get_settings().nexus_agent_checkpoint_encryption_key
    if configured is None:
        raise AgentCheckpointError("NEXUS agent checkpoint encryption is not configured")
    try:
        key = base64.b64decode(configured.get_secret_value(), validate=True)
    except (ValueError, TypeError) as exc:
        raise AgentCheckpointError("NEXUS agent checkpoint encryption key is invalid") from exc
    if len(key) != 32:
        raise AgentCheckpointError("NEXUS agent checkpoint encryption key must be 32 bytes")
    return key


def _aad(scope: Mapping[str, str]) -> bytes:
    # Stable canonical AAD prevents ciphertext being moved between principals,
    # projects, organizations, runs, or format versions.
    return json.dumps(
        {"format_version": _FORMAT_VERSION, **dict(scope)},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    ).encode("utf-8")


def encrypt_agent_checkpoint(
    continuation: Mapping[str, Any], *, organization_id: str, project_id: str,
    owner_issuer: str, owner_subject: str, run_id: str,
) -> dict[str, Any]:
    """Encrypt bounded JSON continuation state; return ciphertext-only fields."""
    if type(continuation) is not dict:
        raise AgentCheckpointError("agent continuation must be a JSON object")
    scope = _scope(
        organization_id=organization_id, project_id=project_id,
        owner_issuer=owner_issuer, owner_subject=owner_subject, run_id=run_id,
    )
    try:
        plaintext = json.dumps(
            dict(continuation), sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise AgentCheckpointError("agent continuation must be canonical JSON") from exc
    if not plaintext or len(plaintext) > _MAX_CHECKPOINT_BYTES:
        raise AgentCheckpointError("agent continuation exceeds the checkpoint size limit")
    nonce = os.urandom(12)
    ciphertext = AESGCM(_key()).encrypt(nonce, plaintext, _aad(scope))
    return {
        "checkpoint_format": _FORMAT_VERSION,
        "encryption_algorithm": _ALGORITHM,
        "nonce": base64.b64encode(nonce).decode("ascii"),
        "ciphertext": base64.b64encode(ciphertext).decode("ascii"),
        "continuation_sha256": hashlib.sha256(plaintext).hexdigest(),
    }


def decrypt_agent_checkpoint(
    encrypted: Mapping[str, Any], *, organization_id: str, project_id: str,
    owner_issuer: str, owner_subject: str, run_id: str,
) -> dict[str, Any]:
    """Authenticate exact scope and decrypt a checkpoint without fallback."""
    scope = _scope(
        organization_id=organization_id, project_id=project_id,
        owner_issuer=owner_issuer, owner_subject=owner_subject, run_id=run_id,
    )
    format_version = encrypted.get("checkpoint_format") if type(encrypted) is dict else None
    if (
        type(encrypted) is not dict
        or type(format_version) is not int
        or format_version != _FORMAT_VERSION
        or type(encrypted.get("encryption_algorithm")) is not str
        or encrypted.get("encryption_algorithm") != _ALGORITHM
    ):
        raise AgentCheckpointError("agent checkpoint format is unsupported")
    try:
        if (type(encrypted.get("nonce")) is not str
                or type(encrypted.get("ciphertext")) is not str
                or type(encrypted.get("continuation_sha256")) is not str):
            raise TypeError("checkpoint fields must be canonical strings")
        nonce = base64.b64decode(encrypted["nonce"], validate=True)
        ciphertext = base64.b64decode(encrypted["ciphertext"], validate=True)
        if len(nonce) != 12 or not 16 <= len(ciphertext) <= _MAX_CHECKPOINT_BYTES + 16:
            raise ValueError("invalid encrypted checkpoint size")
        plaintext = AESGCM(_key()).decrypt(nonce, ciphertext, _aad(scope))
        expected_digest = hashlib.sha256(plaintext).hexdigest()
        if encrypted.get("continuation_sha256") != expected_digest:
            raise ValueError("checkpoint digest mismatch")
        value = json.loads(plaintext)
        if type(value) is not dict:
            raise TypeError("checkpoint payload is not an object")
        return value
    except (InvalidTag, KeyError, ValueError, TypeError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AgentCheckpointError("agent checkpoint authentication or decoding failed") from exc


def checkpoint_scope_matches(
    document: Mapping[str, Any], *, organization_id: str, project_id: str,
    owner_issuer: str, owner_subject: str, run_id: str,
) -> bool:
    """Return true only when persisted ownership metadata matches the caller."""
    expected = _scope(
        organization_id=organization_id, project_id=project_id,
        owner_issuer=owner_issuer, owner_subject=owner_subject, run_id=run_id,
    )
    return type(document) is dict and all(
        type(document.get(key)) is str and document.get(key) == value
        for key, value in expected.items()
    )
