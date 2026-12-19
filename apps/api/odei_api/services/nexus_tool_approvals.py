"""Durable, user-reviewed, exact-argument, one-use NEXUS tool approvals."""
from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr
from pymongo import ReturnDocument
from pymongo.errors import PyMongoError

from odei_api.config import get_settings
from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.governed_tool_registry import ToolApproval
from odei_api.services.nexus_tasks import _authorize_project
from odei_api.services.nexus_tool_approval_crypto import (
    ToolApprovalEncryptionError,
    decrypt_tool_approval_arguments,
    encrypt_tool_approval_arguments,
)

settings = get_settings()
router = APIRouter()
principal_dependency = Depends(get_current_principal)
_NAME = re.compile(r"^[a-z][a-z0-9_.:-]{0,127}$")
_MAX_ARGUMENT_BYTES = 16_384
_TTL_SECONDS = 15 * 60


class ToolApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    tool_name: StrictStr = Field(min_length=1, max_length=128)
    tool_description: StrictStr = Field(min_length=1, max_length=1_000)
    arguments: dict = Field(max_length=64)


class ToolApprovalDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_version: StrictInt = Field(ge=1)
    decision: Literal["approve", "deny"]


class ConsumeToolApproval(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    tool_name: StrictStr = Field(min_length=1, max_length=128)
    arguments: dict = Field(max_length=64)


def _digest(tool_name: str, arguments: dict) -> str:
    if type(tool_name) is not str or not _NAME.fullmatch(tool_name):
        raise HTTPException(status_code=422, detail={"code": "INVALID_TOOL_NAME", "message": "Tool name is invalid."})
    if type(arguments) is not dict:
        raise HTTPException(status_code=422, detail={"code": "INVALID_TOOL_ARGUMENTS", "message": "Tool arguments must be a JSON object."})

    def validate_value(value, ancestors: set[int], depth: int = 0) -> None:
        if depth > 100:
            raise ValueError("tool arguments exceed the JSON nesting limit")
        if value is None or type(value) in (str, bool, int):
            return
        if type(value) is float:
            if not math.isfinite(value):
                raise ValueError("tool arguments contain a non-finite number")
            return
        if type(value) not in (dict, list):
            raise TypeError("tool arguments contain a non-JSON value")
        identity = id(value)
        if identity in ancestors:
            raise ValueError("tool arguments contain a circular reference")
        ancestors.add(identity)
        try:
            if type(value) is dict:
                for key, child in value.items():
                    if type(key) is not str:
                        raise TypeError("tool argument object keys must be strings")
                    validate_value(child, ancestors, depth + 1)
            else:
                for child in value:
                    validate_value(child, ancestors, depth + 1)
        finally:
            ancestors.remove(identity)

    try:
        validate_value(arguments, set())
        encoded = json.dumps(
            {"tool_name": tool_name, "arguments": arguments},
            sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError, RecursionError) as exc:
        raise HTTPException(status_code=422, detail={"code": "INVALID_TOOL_ARGUMENTS", "message": "Tool arguments must be canonical JSON."}) from exc
    if len(encoded) > _MAX_ARGUMENT_BYTES:
        raise HTTPException(status_code=413, detail={"code": "TOOL_ARGUMENTS_TOO_LARGE", "message": "Tool arguments exceed the approval size limit."})
    return hashlib.sha256(encoded).hexdigest()


def _owner(principal: Principal) -> dict:
    return {"owner_issuer": principal.issuer, "owner_subject": principal.subject}


def _scope(organization_id: str, project_id: str, principal: Principal) -> dict:
    return {
        "organization_id": organization_id, "project_id": project_id,
        **_owner(principal),
    }


async def _context(request: Request, organization_id: str, project_id: str, principal: Principal):
    if organization_id != organization_id.strip() or project_id != project_id.strip():
        raise HTTPException(status_code=422, detail={"code": "INVALID_RESOURCE_ID", "message": "Resource identifier is invalid."})
    await _authorize_project(request, organization_id, project_id, principal)
    database = getattr(request.app.state, "mongo_database", None)
    audit = getattr(request.app.state, "audit_event_store", None)
    if database is None or audit is None:
        raise HTTPException(status_code=503, detail={"code": "TOOL_APPROVAL_STORE_UNAVAILABLE", "message": "Tool approval and audit storage are unavailable."})
    return database["nexus_tool_approvals"], audit


async def _audit(audit, principal: Principal, organization_id: str, project_id: str, approval_id: str, action: str, outcome: str, metadata: dict | None = None, session=None):
    await audit.append(
        organization_id=organization_id, actor_issuer=principal.issuer,
        actor_subject=principal.subject, action=action,
        target_type="nexus_tool_approval", target_id=approval_id,
        outcome=outcome, request_id=uuid4().hex,
        metadata={"project_id": project_id, **(metadata or {})},
        session=session,
    )


def _arguments(row: dict, principal: Principal) -> dict:
    try:
        return decrypt_tool_approval_arguments(
            row["arguments_encrypted"],
            organization_id=row["organization_id"],
            project_id=row["project_id"],
            owner_issuer=principal.issuer,
            owner_subject=principal.subject,
            approval_id=row["approval_id"],
        )
    except ToolApprovalEncryptionError as exc:
        raise HTTPException(status_code=503, detail={"code": "TOOL_APPROVAL_DECRYPT_FAILED", "message": "Approval arguments could not be authenticated."}) from exc


async def resolve_approved_tool_action(
    collection, *, organization_id: str, project_id: str, principal: Principal,
    tool_name: str, arguments: dict,
) -> ToolApproval | None:
    """Resolve one approved record matching the exact authenticated tool action."""
    digest = _digest(tool_name, arguments)
    now = datetime.now(timezone.utc)
    query = {
        **_scope(organization_id, project_id, principal),
        "tool_name": tool_name, "arguments_sha256": digest,
        "status": "approved", "decision_audited": True,
        "arguments_encrypted": {"$exists": True}, "expires_at": {"$gt": now},
    }
    rows = await collection.find(query, {"_id": 0}).sort("created_at", -1).limit(2).to_list(length=2)
    if len(rows) != 1:
        return None
    row = rows[0]
    if _arguments(row, principal) != arguments:
        return None
    return ToolApproval(
        organization_id=organization_id,
        project_id=project_id,
        actor_issuer=principal.issuer,
        actor_subject=principal.subject,
        tool_name=tool_name,
        arguments_sha256=digest,
        expires_at=row["expires_at"].timestamp(),
        aasync def consume_approved_tool_action(
    collection, audit, *, organization_id: str, project_id: str,
    principal: Principal, approval: ToolApproval,
) -> bool:
    """Consume an exact approved action and its audit event in one Mongo transaction."""
    database = getattr(collection, "database", None)
    mongo_client = getattr(database, "client", None)
    if mongo_client is None or not callable(getattr(mongo_client, "start_session", None)):
        raise HTTPException(status_code=503, detail={
            "code": "TOOL_APPROVAL_TRANSACTIONS_UNAVAILABLE",
            "message": "Transactional approval consumption is unavailable.",
        })

    async def transaction(session):
        now = datetime.now(timezone.utc)
        row = await collection.find_one_and_update(
            {
                **_scope(organization_id, project_id, principal),
                "approval_id": approval.approval_id,
                "tool_name": approval.tool_name,
                "arguments_sha256": approval.arguments_sha256,
                "status": "approved", "decision_audited": True,
                "arguments_encrypted": {"$exists": True},
                "expires_at": {"$gt": now},
            },
            {"$set": {"status": "consumed", "consumed_at": now, "updated_at": now},
             "$inc": {"version": 1}},
            return_document=ReturnDocument.AFTER,
            session=session,
        )
        if row is None:
            return False
        stored_arguments = _arguments(row, principal)
        if _digest(approval.tool_name, stored_arguments) != approval.arguments_sha256:
            raise HTTPException(status_code=409, detail={
                "code": "TOOL_APPROVAL_ARGUMENTS_CHANGED",
                "message": "The approved arguments no longer match the authenticated action.",
            })
        await _audit(
            audit, principal, organization_id, project_id, approval.approval_id,
            "nexus.tool_approval.consumed", "success",
            {"tool_name": approval.tool_name, "arguments_sha256": approval.arguments_sha256},
            session=session,
        )
        return True

    try:
        async with mongo_client.start_session() as session:
            return await session.with_transaction(transaction)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail={
            "code": "TOOL_APPROVAL_TRANSACTION_FAILED",
            "message": "Approval consumption and its audit could not be committed.",
        }) from exc
guments_sha256},
    )
    return True


def _view(row: dict, principal: Principal) -> dict:
    return {
        "approval_id": row["approval_id"], "tool_name": row["tool_name"],
        "tool_description": row["tool_description"], "arguments": _arguments(row, principal),
        "arguments_sha256": row["arguments_sha256"], "status": row["status"],
        "version": row["version"], "created_at": row["created_at"].isoformat(),
        "expires_at": row["expires_at"].isoformat(),
        "decided_at": row.get("decided_at").isoformat() if row.get("decided_at") else None,
        "consumed_at": row.get("consumed_at").isoformat() if row.get("consumed_at") else None,
    }


@router.post(f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tool-approvals", tags=["nexus"])
async def request_tool_approval(
    payload: ToolApprovalRequest, request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    if not _NAME.fullmatch(payload.tool_name):
        raise HTTPException(status_code=422, detail={"code": "INVALID_TOOL_NAME", "message": "Tool name is invalid."})
    digest = _digest(payload.tool_name, payload.arguments)
    collection, audit = await _context(request, organization_id, project_id, principal)
    now = datetime.now(timezone.utc)
    approval_id = uuid4().hex
    try:
        encrypted_arguments = encrypt_tool_approval_arguments(
            payload.arguments, organization_id=organization_id, project_id=project_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            approval_id=approval_id,
        )
    except ToolApprovalEncryptionError as exc:
        raise HTTPException(status_code=503, detail={"code": "TOOL_APPROVAL_ENCRYPTION_UNAVAILABLE", "message": "Approval arguments cannot be safely encrypted."}) from exc
    row = {
        **_scope(organization_id, project_id, principal),
        "approval_id": approval_id, "tool_name": payload.tool_name,
        "tool_description": payload.tool_description,
        "arguments_encrypted": encrypted_arguments, "arguments_sha256": digest,
        "status": "pending", "version": 1, "decision_audited": False,
        "created_at": now, "expires_at": now + timedelta(seconds=_TTL_SECONDS),
    }
    try:
        await collection.insert_one(row)
        await _audit(audit, principal, organization_id, project_id, approval_id, "nexus.tool_approval.requested", "success", {"tool_name": payload.tool_name, "arguments_sha256": digest})
    except Exception as exc:
        await collection.delete_one({"approval_id": approval_id, **_scope(organization_id, project_id, principal)})
        raise HTTPException(status_code=503, detail={"code": "TOOL_APPROVAL_PERSIST_FAILED", "message": "Tool approval could not be durably recorded and audited."}) from exc
    return _view(row, principal)


@router.get(f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tool-approvals", tags=["nexus"])
async def list_tool_approvals(
    request: Request, status: str = "pending",
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    if status not in {"pending", "approved", "denied", "consumed", "expired"}:
        raise HTTPException(status_code=422, detail={"code": "INVALID_APPROVAL_STATUS", "message": "Approval status is invalid."})
    collection, audit = await _context(request, organization_id, project_id, principal)
    now = datetime.now(timezone.utc)
    try:
        await collection.update_many(
            {**_scope(organization_id, project_id, principal), "status": {"$in": ["pending", "approval_auditing", "approved"]}, "expires_at": {"$lte": now}},
            {"$set": {"status": "expired", "updated_at": now}, "$inc": {"version": 1}},
        )
        rows = await collection.find(
            {**_scope(organization_id, project_id, principal), "status": status, "arguments_encrypted": {"$exists": True}},
            {"_id": 0},
        ).sort("created_at", -1).limit(100).to_list(length=100)
        await _audit(audit, principal, organization_id, project_id, "list", "nexus.tool_approval.list", "success", {"status": status, "count": len(rows)})
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "TOOL_APPROVAL_STORE_UNAVAILABLE", "message": "Tool approvals are temporarily unavailable."}) from exc
    return {"items": [_view(row, principal) for row in rows]}


@router.post(f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tool-approvals/{{approval_id}}/decision", tags=["nexus"])
async def decide_tool_approval(
    payload: ToolApprovalDecision, request: Request,
    approval_id: str = Path(min_length=32, max_length=32),
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    if payload.decision not in {"approve", "deny"}:
        raise HTTPException(status_code=422, detail={"code": "INVALID_APPROVAL_DECISION", "message": "Decision must be approve or deny."})
    collection, audit = await _context(request, organization_id, project_id, principal)
    now = datetime.now(timezone.utc)
    status = "approved" if payload.decision == "approve" else "denied"
    try:
        # Keep approvals non-executable until their decision audit is durable.
        intermediate_status = "approval_auditing" if status == "approved" else "denied"
        row = await collection.find_one_and_update(
            {**_scope(organization_id, project_id, principal),
             "approval_id": approval_id, "status": "pending",
             "arguments_encrypted": {"$exists": True},
             "version": payload.expected_version, "expires_at": {"$gt": now}},
            {"$set": {"status": intermediate_status, "decided_at": now, "updated_at": now},
             "$inc": {"version": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if row is None:
            existing = await collection.find_one(
                {**_scope(organization_id, project_id, principal), "approval_id": approval_id},
                {"_id": 0, "status": 1, "version": 1},
            )
            if existing is None:
                raise HTTPException(status_code=404, detail={"code": "TOOL_APPROVAL_NOT_FOUND", "message": "Tool approval was not found."})
            raise HTTPException(status_code=409, detail={"code": "TOOL_APPROVAL_CONFLICT", "message": "Approval expired or changed. Refresh the approval before deciding."})
        await _audit(audit, principal, organization_id, project_id, approval_id, f"nexus.tool_approval.{status}", "success", {"tool_name": row["tool_name"], "arguments_sha256": row["arguments_sha256"]})
        if status == "approved":
            finalized_at = datetime.now(timezone.utc)
            row = await collection.find_one_and_update(
                {**_scope(organization_id, project_id, principal),
                 "approval_id": approval_id, "status": "approval_auditing",
                 "version": row["version"], "expires_at": {"$gt": finalized_at}},
                {"$set": {"status": "approved", "decision_audited": True, "updated_at": finalized_at},
                 "$inc": {"version": 1}},
                return_document=ReturnDocument.AFTER,
            )
            if row is None:
                raise HTTPException(status_code=409, detail={"code": "TOOL_APPROVAL_FINALIZE_CONFLICT", "message": "The audited approval could not be safely finalized. Request a new approval."})
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail={"code": "TOOL_APPROVAL_DECISION_FAILED", "message": "Approval decision could not be durably audited."}) from exc
    return _view(row, principal)


@router.post(f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tool-approvals/{{approval_id}}/consume", tags=["nexus"])
async def consume_tool_approval(
    payload: ConsumeToolApproval, request: Request,
    approval_id: str = Path(min_length=32, max_length=32),
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Internal execution handshake: atomically consume an approved exact action once."""
    digest = _digest(payload.tool_name, payload.arguments)
    collection, audit = await _context(request, organization_id, project_id, principal)
    now = datetime.now(timezone.utc)
    try:
        stored = await collection.find_one(
            {**_scope(organization_id, project_id, principal),
             "approval_id": approval_id, "tool_name": payload.tool_name,
             "arguments_sha256": digest, "status": "approved",
             "arguments_encrypted": {"$exists": True},
             "expires_at": {"$gt": now}},
            {"_id": 0},
        )
        if stored is None or _arguments(stored, principal) != payload.arguments:
            raise HTTPException(status_code=409, detail={"code": "TOOL_APPROVAL_INVALID_OR_CONSUMED", "message": "Approval is missing, expired, denied, consumed, or does not match the authenticated stored arguments."})
        row = await collection.find_one_and_update(
            {**_scope(organization_id, project_id, principal),
             "approval_id": approval_id, "tool_name": payload.tool_name,
             "arguments_sha256": digest, "status": "approved",
             "decision_audited": True, "arguments_encrypted": {"$exists": True},
             "expires_at": {"$gt": now}},
            {"$set": {"status": "consumed", "consumed_at": now, "updated_at": now},
             "$inc": {"version": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if row is None:
            raise HTTPException(status_code=409, detail={"code": "TOOL_APPROVAL_INVALID_OR_CONSUMED", "message": "Approval is missing, expired, denied, already consumed, or does not match the exact tool arguments."})
        # Re-authenticate the exact ciphertext after atomic consumption.
        consumed_arguments = _arguments(row, principal)
        if consumed_arguments != payload.arguments or _digest(payload.tool_name, consumed_arguments) != digest:
            raise HTTPException(status_code=409, detail={"code": "TOOL_APPROVAL_ARGUMENTS_CHANGED", "message": "The consumed approval no longer matches its authenticated arguments."})
        await _audit(audit, principal, organization_id, project_id, approval_id, "nexus.tool_approval.consumed", "success", {"tool_name": row["tool_name"], "arguments_sha256": row["arguments_sha256"]})
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail={"code": "TOOL_APPROVAL_CONSUME_FAILED", "message": "Approval consumption could not be durably audited."}) from exc
    return {"approval_id": approval_id, "consumed": True, "tool_name": payload.tool_name, "arguments_sha256": digest}
