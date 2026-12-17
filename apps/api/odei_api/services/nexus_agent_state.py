"""Authenticated NEXUS agent preferences and durable conversation command queue."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictStr
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError, PyMongoError

from odei_api.config import get_settings
from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.nexus_skills import enqueue_cloud_skill_snapshot
from odei_api.services.nexus_tasks import _authorize_project
from odei_api.services.project_lifecycle import fence_project_write
from odei_api.services.secret_redaction import redact_secrets

settings = get_settings()
router = APIRouter()
principal_dependency = Depends(get_current_principal)

DEFAULT_PREFERENCES = {
    "textSize": "default",
    "submitWithCtrlEnter": False,
    "defaultModel": "provider-default",
    "newMessages": "steer",
    "queuedMessages": "interrupt",
    "codeBlockWordWrap": False,
    "usageSummary": "auto",
    "autocomplete": False,
    "autoApproveModeTransitions": False,
    "importThirdPartyConfigs": False,
    "webSearch": True,
    "autoAcceptWebSearch": False,
    "webFetch": True,
    "waitForMcpAuthentication": False,
    "syncSkillsForCloudAgents": False,
    "requireApprovalForTools": True,
    "requireApprovalForWorkspaceChanges": True,
}


class AgentPreferencesPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    textSize: Literal["small", "default", "large"] = "default"
    submitWithCtrlEnter: StrictBool = False
    defaultModel: Literal["provider-default", "local-first", "cloud-first"] = "provider-default"
    newMessages: Literal["steer", "queue", "interrupt"] = "steer"
    queuedMessages: Literal["interrupt", "queue"] = "interrupt"
    codeBlockWordWrap: StrictBool = False
    usageSummary: Literal["auto", "always", "never"] = "auto"
    autocomplete: StrictBool = False
    autoApproveModeTransitions: StrictBool = False
    importThirdPartyConfigs: StrictBool = False
    webSearch: StrictBool = True
    autoAcceptWebSearch: StrictBool = False
    webFetch: StrictBool = True
    waitForMcpAuthentication: StrictBool = False
    syncSkillsForCloudAgents: StrictBool = False
    requireApprovalForTools: StrictBool = True
    requireApprovalForWorkspaceChanges: StrictBool = True


class QueueMessagePayload(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    content: StrictStr = Field(min_length=1, max_length=8_000)
    behavior: Literal["steer", "queue", "interrupt"] = "queue"
    idempotency_key: StrictStr = Field(min_length=16, max_length=128)


class AgentControlPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    action: Literal["steer", "interrupt"]
    content: StrictStr = Field(min_length=1, max_length=8_000)


def _secure_preferences(payload: AgentPreferencesPayload) -> dict:
    values = payload.model_dump()
    # Client settings cannot disable server approval safeguards or silently
    # approve transitions/searches. The API remains the authority boundary.
    values["autoApproveModeTransitions"] = False
    values["autoAcceptWebSearch"] = False
    values["requireApprovalForTools"] = True
    values["requireApprovalForWorkspaceChanges"] = True
    return values


async def _authorized_context(request: Request, organization_id: str, project_id: str, principal: Principal):
    if organization_id != organization_id.strip() or project_id != project_id.strip():
        raise HTTPException(status_code=422, detail={"code": "INVALID_RESOURCE_ID", "message": "Resource identifier is invalid."})
    try:
        await _authorize_project(request, organization_id, project_id, principal)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "PROJECT_STORE_UNAVAILABLE", "message": "Project authorization is temporarily unavailable."}) from exc
    database = getattr(request.app.state, "mongo_database", None)
    if database is None:
        raise HTTPException(status_code=503, detail={"code": "AGENT_STATE_UNAVAILABLE", "message": "NEXUS agent state storage is not configured."})
    return database


def _identity(principal: Principal) -> dict:
    return {"owner_issuer": principal.issuer, "owner_subject": principal.subject}


def _preference_key(organization_id: str, project_id: str, principal: Principal) -> dict:
    return {
        "organization_id": organization_id, "project_id": project_id,
        "owner_issuer": principal.issuer, "owner_subject": principal.subject,
    }


async def _audit_state(request: Request, principal: Principal, organization_id: str, project_id: str, action: str, target_id: str, metadata: dict | None = None) -> None:
    audit = getattr(request.app.state, "audit_event_store", None)
    if audit is None:
        raise HTTPException(status_code=503, detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "NEXUS agent state audit storage is unavailable."})
    try:
        await audit.append(
            organization_id=organization_id, actor_issuer=principal.issuer,
            actor_subject=principal.subject, action=action,
            target_type="nexus_agent_state", target_id=target_id,
            outcome="success", request_id=uuid4().hex, metadata=metadata or {},
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "NEXUS agent state audit could not be recorded."}) from exc


@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/agent-preferences",
    tags=["nexus"],
)
async def get_agent_preferences(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    database = await _authorized_context(request, organization_id, project_id, principal)
    try:
        document = await database["nexus_agent_preferences"].find_one(
            _preference_key(organization_id, project_id, principal), {"_id": 0, "preferences": 1, "version": 1}
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "AGENT_PREFERENCES_UNAVAILABLE", "message": "NEXUS preferences could not be loaded."}) from exc
    await _audit_state(request, principal, organization_id, project_id, "nexus.agent_preferences.read", project_id)
    return {"preferences": {**DEFAULT_PREFERENCES, **(document or {}).get("preferences", {})}, "version": (document or {}).get("version", 0)}


@router.put(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/agent-preferences",
    tags=["nexus"],
)
async def put_agent_preferences(
    payload: AgentPreferencesPayload,
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    database = await _authorized_context(request, organization_id, project_id, principal)
    if payload.syncSkillsForCloudAgents and (
        not settings.nexus_cloud_agent_sync_url or not settings.nexus_cloud_agent_sync_token
    ):
        raise HTTPException(status_code=503, detail={
            "code": "CLOUD_SYNC_NOT_CONFIGURED",
            "message": "Cloud-agent skill synchronization is not configured for this deployment.",
        })
    key = _preference_key(organization_id, project_id, principal)
    try:
        previous = await database["nexus_agent_preferences"].find_one(
            key, {"_id": 0, "preferences.syncSkillsForCloudAgents": 1},
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "AGENT_PREFERENCES_UNAVAILABLE", "message": "NEXUS preferences could not be loaded."}) from exc
    previous_sync = (previous or {}).get("preferences", {}).get("syncSkillsForCloudAgents") is True
    now = datetime.now(timezone.utc)
    values = _secure_preferences(payload)
    try:
        async with database.client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                database["projects"], organization_id=organization_id,
                project_id=project_id, session=session,
            )
            document = await database["nexus_agent_preferences"].find_one_and_update(
                key,
                {"$set": {"preferences": values, "updated_at": now},
                 "$setOnInsert": {**key, "created_at": now},
                 "$inc": {"version": 1}},
                upsert=True, return_document=ReturnDocument.AFTER, session=session,
            )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "AGENT_PREFERENCES_WRITE_FAILED", "message": "NEXUS preferences could not be saved."}) from exc
    if settings.nexus_cloud_agent_sync_url and settings.nexus_cloud_agent_sync_token and (
        payload.syncSkillsForCloudAgents or previous_sync
    ):
        try:
            await enqueue_cloud_skill_snapshot(
                database, settings=settings, organization_id=organization_id,
                project_id=project_id, principal=principal,
                revoked=not payload.syncSkillsForCloudAgents,
            )
        except PyMongoError as exc:
            raise HTTPException(status_code=503, detail={
                "code": "CLOUD_SYNC_QUEUE_FAILED",
                "message": "Preferences were saved, but the cloud-agent synchronization event could not be queued.",
            }) from exc
    await _audit_state(request, principal, organization_id, project_id, "nexus.agent_preferences.update", project_id, {"version": document["version"]})
    return {"preferences": document["preferences"], "version": document["version"]}


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/conversations/{{conversation_id}}/queue",
    tags=["nexus"],
)
async def enqueue_agent_message(
    payload: QueueMessagePayload,
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    conversation_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    database = await _authorized_context(request, organization_id, project_id, principal)
    conversations = getattr(request.app.state, "conversation_store", None)
    if conversations is None:
        raise HTTPException(status_code=503, detail={"code": "CONVERSATION_STORE_UNAVAILABLE", "message": "Conversation storage is unavailable."})
    try:
        conversation = await conversations.get_for_owner(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            conversation_id=conversation_id,
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "CONVERSATION_READ_FAILED", "message": "Conversation could not be verified."}) from exc
    if conversation is None:
        raise HTTPException(status_code=404, detail={"code": "CONVERSATION_NOT_FOUND", "message": "Conversation was not found."})
    queue = database["nexus_agent_queue"]
    now = datetime.now(timezone.utc)
    item = {
        "queue_id": uuid4().hex, "organization_id": organization_id, "project_id": project_id,
        "conversation_id": conversation_id, **_identity(principal),
        "idempotency_key": payload.idempotency_key,
        "content": redact_secrets(payload.content),
        "behavior": payload.behavior, "status": "pending",
        "version": 0, "created_at": now, "updated_at": now,
    }
    try:
        async with database.client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                database["projects"], organization_id=organization_id,
                project_id=project_id, session=session,
            )
            await queue.insert_one(item, session=session)
    except DuplicateKeyError:
        existing = await queue.find_one({
            "organization_id": organization_id, "project_id": project_id,
            "owner_issuer": principal.issuer, "owner_subject": principal.subject,
            "idempotency_key": payload.idempotency_key,
        }, {"_id": 0})
        if existing is None or existing.get("content") != redact_secrets(payload.content) or existing.get("behavior") != payload.behavior or existing.get("conversation_id") != conversation_id:
            raise HTTPException(status_code=409, detail={"code": "QUEUE_IDEMPOTENCY_CONFLICT", "message": "Idempotency key was already used for a different queue request."})
        item = existing
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "AGENT_QUEUE_UNAVAILABLE", "message": "NEXUS message queue is temporarily unavailable."}) from exc
    await _audit_state(request, principal, organization_id, project_id, "nexus.agent_queue.enqueue", item["queue_id"], {"behavior": item["behavior"], "status": item["status"]})
    return {"item": {k: v for k, v in item.items() if k not in {"_id", "owner_issuer", "owner_subject", "content"} } | {"content": item["content"]}}


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/conversations/{{conversation_id}}/control",
    tags=["nexus"],
)
async def request_agent_control(
    payload: AgentControlPayload,
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    conversation_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    database = await _authorized_context(request, organization_id, project_id, principal)
    conversations = getattr(request.app.state, "conversation_store", None)
    if conversations is None:
        raise HTTPException(status_code=503, detail={"code": "CONVERSATION_STORE_UNAVAILABLE", "message": "Conversation storage is unavailable."})
    try:
        conversation = await conversations.get_for_owner(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            conversation_id=conversation_id,
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "CONVERSATION_READ_FAILED", "message": "Conversation could not be verified."}) from exc
    if conversation is None:
        raise HTTPException(status_code=404, detail={"code": "CONVERSATION_NOT_FOUND", "message": "Conversation was not found."})
    control_id = uuid4().hex
    now = datetime.now(timezone.utc)
    control = {
        "control_id": control_id, "organization_id": organization_id,
        "project_id": project_id, "conversation_id": conversation_id,
        **_identity(principal), "action": payload.action,
        "content": redact_secrets(payload.content), "status": "requested",
        "version": 0, "created_at": now, "updated_at": now,
    }
    try:
        async with database.client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                database["projects"], organization_id=organization_id,
                project_id=project_id, session=session,
            )
            await database["nexus_agent_controls"].insert_one(control, session=session)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "AGENT_CONTROL_UNAVAILABLE", "message": "NEXUS run-control request could not be persisted."}) from exc
    await _audit_state(request, principal, organization_id, project_id, "nexus.agent_control.request", control_id, {"action": payload.action})
    return {
        "queue_item_id": control_id, "status": control["status"],
        "action": payload.action, "conversation_id": conversation_id,
        "version": control["version"],
    }



@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/conversations/{{conversation_id}}/queue",
    tags=["nexus"],
)
async def list_agent_queue(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    conversation_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    database = await _authorized_context(request, organization_id, project_id, principal)
    query = {
        "organization_id": organization_id, "project_id": project_id,
        "conversation_id": conversation_id, **_identity(principal),
    }
    try:
        items = await database["nexus_agent_queue"].find(query, {"_id": 0, "owner_issuer": 0, "owner_subject": 0}).sort("created_at", 1).limit(100).to_list(length=100)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "AGENT_QUEUE_UNAVAILABLE", "message": "NEXUS queue history is temporarily unavailable."}) from exc
    await _audit_state(request, principal, organization_id, project_id, "nexus.agent_queue.read", conversation_id, {"count": len(items)})
    return {"items": items}


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/conversations/{{conversation_id}}/queue/{{queue_id}}/cancel",
    tags=["nexus"],
)
async def cancel_agent_queue_item(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    conversation_id: str = Path(min_length=1, max_length=128),
    queue_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    database = await _authorized_context(request, organization_id, project_id, principal)
    now = datetime.now(timezone.utc)
    query = {
        "queue_id": queue_id, "organization_id": organization_id, "project_id": project_id,
        "conversation_id": conversation_id, **_identity(principal),
        "status": "pending",
    }
    try:
        async with database.client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                database["projects"], organization_id=organization_id,
                project_id=project_id, session=session,
            )
            item = await database["nexus_agent_queue"].find_one_and_update(
                query, {"$set": {"status": "cancelled", "updated_at": now}, "$inc": {"version": 1}},
                return_document=ReturnDocument.AFTER,
                projection={"_id": 0, "owner_issuer": 0, "owner_subject": 0},
                session=session,
            )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "AGENT_QUEUE_WRITE_FAILED", "message": "NEXUS queue item could not be cancelled."}) from exc
    if item is None:
        raise HTTPException(status_code=409, detail={"code": "QUEUE_ITEM_NOT_PENDING", "message": "Queue item is not pending or is not owned by this user."})
    await _audit_state(request, principal, organization_id, project_id, "nexus.agent_queue.cancel", queue_id, {"version": item["version"]})
    return {"item": item}
