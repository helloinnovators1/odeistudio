"""Domain-separated encryption for persisted NEXUS tool approval arguments."""
from __future__ import annotations

import base64
import json
import math
import os
from collections.abc import Mapping
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from odei_api.config import get_settings

_MAX_BYTES = 16_384
_PURPOSE = "nexus-tool-approval-arguments-v1"


class ToolApprovalEncryptionError(RuntimeError):
    """Approval arguments cannot be safely encrypted or authenticated."""


def _key() -> bytes:
    configured = get_settings().nexus_tool_approval_encryption_key
    if configured is None:
        raise ToolApprovalEncryptionError("NEXUS tool approval encryption is not configured")
    try:
        key = base64.b64decode(configured.get_secret_value(), validate=True)
    except (ValueError, TypeError) as exc:
        raise ToolApprovalEncryptionError("NEXUS tool approval encryption key is invalid") from exc
    if len(key) != 32:
        raise ToolApprovalEncryptionError("NEXUS tool approval encryption key must be 32 bytes")
    return key


def _aad(*, organization_id: str, project_id: str, owner_issuer: str,
         owner_subject: str, approval_id: str) -> bytes:
    scope = {
        "purpose": _PURPOSE,
        "organization_id": organization_id,
        "project_id": project_id,
        "owner_issuer": owner_issuer,
        "owner_subject": owner_subject,
        "approval_id": approval_id,
    }
    if any(type(v) is not str or not v or v != v.strip() or len(v) > 512 for v in scope.values()):
        raise ToolApprovalEncryptionError("approval encryption scope is invalid")
    if not owner_issuer.startswith("https://"):
        raise ToolApprovalEncryptionError("approval principal issuer must be HTTPS")
    return json.dumps(scope, sort_keys=True, separators=(",", ":")).encode()


def _validate_json_value(value: Any, ancestors: set[int], depth: int = 0) -> None:
    """Require exact JSON types before encryption; never rely on encoder coercion."""
    if depth > 100:
        raise ValueError("approval arguments exceed the JSON nesting limit")
    if value is None or type(value) in (str, bool, int):
        return
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("approval arguments contain a non-finite number")
        return
    if type(value) not in (dict, list):
        raise TypeError("approval arguments contain a non-JSON value")
    identity = id(value)
    if identity in ancestors:
        raise ValueError("approval arguments contain a circular reference")
    ancestors.add(identity)
    try:
        if type(value) is dict:
            for key, child in value.items():
                if type(key) is not str:
                    raise TypeError("approval argument object keys must be strings")
                _validate_json_value(child, ancestors, depth + 1)
        else:
            for child in value:
                _validate_json_value(child, ancestors, depth + 1)
    finally:
        ancestors.remove(identity)


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON constant {value} is forbidden")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key is forbidden")
        result[key] = value
    return result


def encrypt_tool_approval_arguments(arguments: dict[str, Any], *, organization_id: str,
                                    project_id: str, owner_issuer: str,
                                    owner_subject: str, approval_id: str) -> dict[str, str]:
    if type(arguments) is not dict:
        raise ToolApprovalEncryptionError("approval arguments must be a JSON object")
    try:
        _validate_json_value(arguments, set())
        plaintext = json.dumps(arguments, sort_keys=True, separators=(",", ":"),
                               ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError, RecursionError) as exc:
        raise ToolApprovalEncryptionError("approval arguments must be canonical JSON") from exc
    if not plaintext or len(plaintext) > _MAX_BYTES:
        raise ToolApprovalEncryptionError("approval arguments exceed the encryption size limit")
    nonce = os.urandom(12)
    ciphertext = AESGCM(_key()).encrypt(
        nonce, plaintext,
        _aad(organization_id=organization_id, project_id=project_id,
             owner_issuer=owner_issuer, owner_subject=owner_subject, approval_id=approval_id),
    )
    return {"algorithm": "AES-256-GCM", "nonce": base64.b64encode(nonce).decode(),
            "ciphertext": base64.b64encode(ciphertext).decode()}


def decrypt_tool_approval_arguments(encrypted: dict[str, Any], *, organization_id: str,
                                    project_id: str, owner_issuer: str,
                                    owner_subject: str, approval_id: str) -> dict[str, Any]:
    if (type(encrypted) is not dict
            or type(encrypted.get("algorithm")) is not str
            or encrypted.get("algorithm") != "AES-256-GCM"):
        raise ToolApprovalEncryptionError("approval encryption format is unsupported")
    try:
        if type(encrypted.get("nonce")) is not str or type(encrypted.get("ciphertext")) is not str:
            raise TypeError("encrypted approval fields must be canonical strings")
        nonce = base64.b64decode(encrypted["nonce"], validate=True)
        ciphertext = base64.b64decode(encrypted["ciphertext"], validate=True)
        if len(nonce) != 12 or not 16 <= len(ciphertext) <= _MAX_BYTES + 16:
            raise ValueError("invalid encrypted argument size")
        plaintext = AESGCM(_key()).decrypt(
            nonce, ciphertext,
            _aad(organization_id=organization_id, project_id=project_id,
                 owner_issuer=owner_issuer, owner_subject=owner_subject, approval_id=approval_id),
        )
        value = json.loads(
            plaintext, parse_constant=_reject_json_constant,
            object_pairs_hook=_unique_object,
        )
        if type(value) is not dict:
            raise TypeError("decrypted approval arguments are not an object")
        _validate_json_value(value, set())
        canonical = json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
        if canonical != plaintext:
            raise ValueError("decrypted approval arguments are not canonical JSON")
        return value
    except (InvalidTag, KeyError, ValueError, TypeError, UnicodeDecodeError, UnicodeEncodeError, RecursionError) as exc:
        raise ToolApprovalEncryptionError("approval arguments failed authentication") from exc
