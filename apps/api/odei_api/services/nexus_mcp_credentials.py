"""Encrypted per-user bearer credentials for deployment-allowlisted MCP servers."""
from __future__ import annotations

import base64
import os
import re
from datetime import datetime, timezone
from uuid import uuid4

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import APIRouter, Depends, HTTPException, Path, Request
from pydantic import BaseModel, ConfigDict, Field, StrictStr
from pymongo.errors import PyMongoError

from odei_api.config import get_settings
from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.mcp_gateway import load_mcp_servers
from odei_api.services.nexus_tasks import _authorize_project
from odei_api.services.project_lifecycle import fence_project_write

settings = get_settings()
router = APIRouter()
principal_dependency = Depends(get_current_principal)
_SERVER_ID = re.compile(r"^[a-z][a-z0-9_]{0,15}$")


class McpCredentialPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    access_token: StrictStr = Field(min_length=16, max_length=8_192)


def _key() -> bytes:
    if settings.nexus_mcp_credentials_encryption_key is None:
        raise HTTPException(status_code=503, detail={
            "code": "MCP_CREDENTIAL_VAULT_UNAVAILABLE",
            "message": "Per-user MCP credential encryption is not configured.",
        })
    return base64.b64decode(
        settings.nexus_mcp_credentials_encryption_key.get_secret_value(),
        validate=True,
    )


def _aad(
    organization_id: str, project_id: str, principal: Principal, server_id: str,
) -> bytes:
    # Bind ciphertext to the exact tenant, owner and deployment server identity.
    return "\\0".join((
        organization_id, project_id, principal.issuer, principal.subject, server_id,
    )).encode("utf-8")  # noqa: FLY002 - preserve the established NUL-delimited AAD format


def _encrypt(token: str, *, organization_id: str, project_id: str, principal: Principal, server_id: str) -> dict:
    if not token.isascii() or any(ord(ch) < 33 or ord(ch) > 126 for ch in token):
        raise HTTPException(status_code=422, detail={
            "code": "INVALID_MCP_CREDENTIAL",
            "message": "MCP bearer credentials must contain printable ASCII characters without spaces.",
        })
    nonce = os.urandom(12)
    ciphertext = AESGCM(_key()).encrypt(
        nonce, token.encode("ascii"),
        _aad(organization_id, project_id, principal, server_id),
    )
    return {
        "nonce": base64.b64encode(nonce).decode("ascii"),
        "ciphertext": base64.b64encode(ciphertext).decode("ascii"),
        "algorithm": "AES-256-GCM",
    }


def _decrypt(document: dict, *, organization_id: str, project_id: str, principal: Principal, server_id: str) -> str:
    try:
        nonce = base64.b64decode(document["nonce"], validate=True)
        ciphertext = base64.b64decode(document["ciphertext"], validate=True)
        if len(nonce) != 12 or len(ciphertext) > 8_208:
            raise ValueError("invalid encrypted credential")
        token = AESGCM(_key()).decrypt(
            nonce, ciphertext,
            _aad(organization_id, project_id, principal, server_id),
        ).decode("ascii")
        if not token or len(token) > 8_192 or any(ord(ch) < 33 or ord(ch) > 126 for ch in token):
            raise ValueError("invalid decrypted credential")
        return token
    except (InvalidTag, KeyError, ValueError, UnicodeDecodeError) as exc:
        raise HTTPException(status_code=503, detail={
            "code": "MCP_CREDENTIAL_DECRYPTION_FAILED",
            "message": "A saved MCP credential could not be safely decrypted.",
        }) from exc


async def _context(request: Request, organization_id: str, project_id: str, principal: Principal):
    if organization_id != organization_id.strip() or project_id != project_id.strip():
        raise HTTPException(status_code=422, detail={"code": "INVALID_RESOURCE_ID", "message": "Resource identifier is invalid."})
    try:
        await _authorize_project(request, organization_id, project_id, principal)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "PROJECT_STORE_UNAVAILABLE", "message": "Project authorization is temporarily unavailable."}) from exc
    database = getattr(request.app.state, "mongo_database", None)
    if database is None:
        raise HTTPException(status_code=503, detail={"code": "MCP_CREDENTIAL_STORE_UNAVAILABLE", "message": "MCP credential storage is not configured."})
    return database


def _allowed_server_ids() -> set[str]:
    try:
        return {server.server_id for server in load_mcp_servers(settings.nexus_mcp_servers_json)}
    except ValueError as exc:
        raise HTTPException(status_code=503, detail={"code": "MCP_CONFIGURATION_INVALID", "message": "Deployment MCP allowlist is invalid."}) from exc


async def _audit(request: Request, principal: Principal, organization_id: str, project_id: str, action: str, server_id: str) -> None:
    audit = getattr(request.app.state, "audit_event_store", None)
    if audit is None:
        raise HTTPException(status_code=503, detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "MCP credential audit storage is unavailable."})
    try:
        await audit.append(
            organization_id=organization_id, actor_issuer=principal.issuer,
            actor_subject=principal.subject, action=action,
            target_type="nexus_mcp_connection", target_id=server_id,
            outcome="success", request_id=uuid4().hex,
            metadata={"project_id": project_id},
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "MCP credential action could not be audited."}) from exc


@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/mcp-connections",
    tags=["nexus"],
)
async def list_mcp_connections(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    database = await _context(request, organization_id, project_id, principal)
    allowed = _allowed_server_ids()
    rows = await database["nexus_mcp_credentials"].find(
        {
            "organization_id": organization_id, "project_id": project_id,
            "owner_issuer": principal.issuer, "owner_subject": principal.subject,
            "server_id": {"$in": sorted(allowed)},
        }, {"_id": 0, "server_id": 1, "updated_at": 1},
    ).to_list(length=20)
    connected = {row["server_id"]: row for row in rows}
    await _audit(request, principal, organization_id, project_id, "nexus.mcp_credentials.read", "catalogue")
    return {"items": [
        {"server_id": server_id, "connected": server_id in connected,
         "updated_at": connected[server_id].get("updated_at").isoformat() if server_id in connected else None}
        for server_id in sorted(allowed)
    ]}


@router.put(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/mcp-connections/{{server_id}}/credential",
    tags=["nexus"],
)
async def save_mcp_credential(
    payload: McpCredentialPayload,
    request: Request,
    server_id: str = Path(min_length=1, max_length=16),
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    database = await _context(request, organization_id, project_id, principal)
    if not _SERVER_ID.fullmatch(server_id) or server_id not in _allowed_server_ids():
        raise HTTPException(status_code=404, detail={"code": "MCP_SERVER_NOT_ALLOWED", "message": "This MCP server is not configured by the deployment."})
    encrypted = _encrypt(
        payload.access_token, organization_id=organization_id,
        project_id=project_id, principal=principal, server_id=server_id,
    )
    key = {
        "organization_id": organization_id, "project_id": project_id,
        "owner_issuer": principal.issuer, "owner_subject": principal.subject,
        "server_id": server_id,
    }
    now = datetime.now(timezone.utc)
    try:
        async with database.client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                database["projects"], organization_id=organization_id,
                project_id=project_id, session=session,
            )
            await database["nexus_mcp_credentials"].update_one(
                key,
                {"$set": {**encrypted, "updated_at": now},
                 "$setOnInsert": {**key, "created_at": now},
                 "$inc": {"version": 1}},
                upsert=True, session=session,
            )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "MCP_CREDENTIAL_SAVE_FAILED", "message": "MCP credentials could not be securely saved."}) from exc
    await _audit(request, principal, organization_id, project_id, "nexus.mcp_credentials.save", server_id)
    return {"server_id": server_id, "connected": True, "updated_at": now.isoformat()}


@router.delete(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/mcp-connections/{{server_id}}/credential",
    tags=["nexus"],
)
async def delete_mcp_credential(
    request: Request,
    server_id: str = Path(min_length=1, max_length=16),
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    database = await _context(request, organization_id, project_id, principal)
    if not _SERVER_ID.fullmatch(server_id) or server_id not in _allowed_server_ids():
        raise HTTPException(status_code=404, detail={"code": "MCP_SERVER_NOT_ALLOWED", "message": "This MCP server is not configured by the deployment."})
    try:
        async with database.client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                database["projects"], organization_id=organization_id,
                project_id=project_id, session=session,
            )
            result = await database["nexus_mcp_credentials"].delete_one(
                {
                    "organization_id": organization_id, "project_id": project_id,
                    "owner_issuer": principal.issuer, "owner_subject": principal.subject,
                    "server_id": server_id,
                }, session=session,
            )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "MCP_CREDENTIAL_DELETE_FAILED", "message": "MCP credentials could not be removed."}) from exc
    await _audit(request, principal, organization_id, project_id, "nexus.mcp_credentials.delete", server_id)
    return {"server_id": server_id, "connected": False, "deleted": bool(result.deleted_count)}


async def load_user_mcp_credentials(
    database, *, organization_id: str, project_id: str, principal: Principal,
) -> dict[str, str]:
    """Decrypt only the active user's credentials for deployment-allowlisted servers."""
    if database is None or settings.nexus_mcp_credentials_encryption_key is None:
        return {}
    allowed = _allowed_server_ids()
    rows = await database["nexus_mcp_credentials"].find(
        {
            "organization_id": organization_id, "project_id": project_id,
            "owner_issuer": principal.issuer, "owner_subject": principal.subject,
            "server_id": {"$in": sorted(allowed)},
        },
        {"_id": 0, "server_id": 1, "nonce": 1, "ciphertext": 1},
    ).to_list(length=20)
    return {
        row["server_id"]: _decrypt(
            row, organization_id=organization_id, project_id=project_id,
            principal=principal, server_id=row["server_id"],
        )
        for row in rows
    }
