"""Authenticated NEXUS queue and run-control endpoints."""
from __future__ import annotations

import logging
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from pydantic import BaseModel, ConfigDict, Field, StrictStr
from pymongo.errors import PyMongoError

from odei_api.config import get_settings
from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.nexus_message_queue import NexusQueueError
from odei_api.services.nexus_tasks import _authorize_project

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter()
principal_dependency = Depends(get_current_principal)


class QueueMessageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content: StrictStr = Field(min_length=1, max_length=8_000)
    mode: str = Field(default="agent", pattern="^(ask|plan|agent|debug)$")
    action: str = Field(default="queue", pattern="^(queue|steer|interrupt)$")
    client_request_id: str | None = Field(default=None, min_length=1, max_length=128)


class QueueControlRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: str = Field(pattern="^(steer|interrupt)$")
    content: StrictStr = Field(default="", max_length=8_000)


async def _context(request: Request, organization_id: str, project_id: str, conversation_id: str, principal: Principal):
    try:
        await _authorize_project(request, organization_id, project_id, principal)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "PROJECT_STORE_UNAVAILABLE", "message": "Project authorization is temporarily unavailable."}) from exc
    conversations = getattr(request.app.state, "conversation_store", None)
    queue = getattr(request.app.state, "nexus_message_queue", None)
    if conversations is None or queue is None:
        raise HTTPException(status_code=503, detail={"code": "NEXUS_QUEUE_UNAVAILABLE", "message": "NEXUS queue storage is unavailable."})
    try:
        conversation = await conversations.get_for_owner(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            conversation_id=conversation_id,
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "CONVERSATION_READ_FAILED", "message": "Conversation authorization is temporarily unavailable."}) from exc
    if conversation is None:
        raise HTTPException(status_code=404, detail={"code": "CONVERSATION_NOT_FOUND", "message": "Conversation was not found."})
    return queue


async def _audit(request: Request, principal: Principal, organization_id: str, project_id: str, conversation_id: str, action: str, outcome: str, metadata: dict | None = None):
    store = getattr(request.app.state, "audit_event_store", None)
    if store is None:
        raise HTTPException(status_code=503, detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "Audit storage is unavailable."})
    try:
        await store.append(
            organization_id=organization_id, actor_issuer=principal.issuer,
            actor_subject=principal.subject, action=action,
            target_type="nexus_queue", target_id=conversation_id,
            outcome=outcome, request_id=uuid4().hex, metadata=metadata or {},
        )
    except Exception as exc:
        logger.error("NEXUS queue audit failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "Queue audit is temporarily unavailable."}) from exc


def _item(item: dict) -> dict:
    return {
        "queue_item_id": item["queue_item_id"], "conversation_id": item["conversation_id"],
        "content": item["content"], "mode": item["mode"], "action": item["action"],
        "status": item["status"], "created_at": item["created_at"].isoformat(),
        "updated_at": item["updated_at"].isoformat(), "attempts": item["attempts"],
    }


@router.post(f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/conversations/{{conversation_id}}/queue", tags=["nexus"])
async def enqueue_message(
    payload: QueueMessageRequest, request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    conversation_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    queue = await _context(request, organization_id, project_id, conversation_id, principal)
    try:
        item = await queue.enqueue(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            conversation_id=conversation_id, content=payload.content,
            mode=payload.mode, action=payload.action,
            client_request_id=payload.client_request_id,
        )
    except NexusQueueError as exc:
        raise HTTPException(status_code=422, detail={"code": "INVALID_QUEUE_MESSAGE", "message": str(exc)}) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "QUEUE_WRITE_FAILED", "message": "NEXUS could not queue the message."}) from exc
    await _audit(request, principal, organization_id, project_id, conversation_id, "nexus.queue.enqueue", "success", {"action": payload.action, "mode": payload.mode})
    return _item(item)


@router.post(f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/conversations/{{conversation_id}}/control", tags=["nexus"])
async def control_agent_run(
    payload: QueueControlRequest, request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    conversation_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    queue = await _context(request, organization_id, project_id, conversation_id, principal)
    try:
        item = await queue.request_control(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            conversation_id=conversation_id, action=payload.action,
            content=payload.content,
        )
    except NexusQueueError as exc:
        raise HTTPException(status_code=422, detail={"code": "INVALID_RUN_CONTROL", "message": str(exc)}) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "QUEUE_WRITE_FAILED", "message": "NEXUS could not record the run-control request."}) from exc
    await _audit(request, principal, organization_id, project_id, conversation_id, "nexus.run.control", "success", {"action": payload.action})
    return _item(item)


@router.get(f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/conversations/{{conversation_id}}/queue", tags=["nexus"])
async def list_queue(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    conversation_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    queue = await _context(request, organization_id, project_id, conversation_id, principal)
    try:
        items = await queue.list_for_owner(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            conversation_id=conversation_id,
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "QUEUE_READ_FAILED", "message": "NEXUS queue is temporarily unavailable."}) from exc
    await _audit(request, principal, organization_id, project_id, conversation_id, "nexus.queue.list", "success", {"count": len(items)})
    return {"items": [_item(item) for item in items]}
