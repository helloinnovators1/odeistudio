"""Domain-separated encryption for persisted NEXUS tool approval arguments."""
from __future__ import annotations

import base64
import json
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
    if any(not isinstance(v, str) or not v or v != v.strip() or len(v) > 512 for v in scope.values()):
        raise ToolApprovalEncryptionError("approval encryption scope is invalid")
    if not owner_issuer.startswith("https://"):
        raise ToolApprovalEncryptionError("approval principal issuer must be HTTPS")
    return json.dumps(scope, sort_keys=True, separators=(",", ":")).encode()


def encrypt_tool_approval_arguments(arguments: Mapping[str, Any], *, organization_id: str,
                                    project_id: str, owner_issuer: str,
                                    owner_subject: str, approval_id: str) -> dict[str, str]:
    if not isinstance(arguments, Mapping):
        raise ToolApprovalEncryptionError("approval arguments must be an object")
    try:
        plaintext = json.dumps(dict(arguments), sort_keys=True, separators=(",", ":"),
                               ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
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


def decrypt_tool_approval_arguments(encrypted: Mapping[str, Any], *, organization_id: str,
                                    project_id: str, owner_issuer: str,
                                    owner_subject: str, approval_id: str) -> dict[str, Any]:
    if not isinstance(encrypted, Mapping) or encrypted.get("algorithm") != "AES-256-GCM":
        raise ToolApprovalEncryptionError("approval encryption format is unsupported")
    try:
        nonce = base64.b64decode(encrypted["nonce"], validate=True)
        ciphertext = base64.b64decode(encrypted["ciphertext"], validate=True)
        if len(nonce) != 12 or not 16 <= len(ciphertext) <= _MAX_BYTES + 16:
            raise ValueError("invalid encrypted argument size")
        plaintext = AESGCM(_key()).decrypt(
            nonce, ciphertext,
            _aad(organization_id=organization_id, project_id=project_id,
                 owner_issuer=owner_issuer, owner_subject=owner_subject, approval_id=approval_id),
        )
        value = json.loads(plaintext)
        if not isinstance(value, dict):
            raise ValueError("decrypted approval arguments are not an object")
        return value
    except (InvalidTag, KeyError, ValueError, TypeError, UnicodeDecodeError) as exc:
        raise ToolApprovalEncryptionError("approval arguments failed authentication") from exc
