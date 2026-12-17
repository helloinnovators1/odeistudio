"""Authenticated, owner-scoped NEXUS agent preferences."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from pydantic import BaseModel, ConfigDict, Field
from pymongo import ReturnDocument
from pymongo.errors import PyMongoError

from odei_api.config import get_settings
from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.nexus_tasks import _authorize_project

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter()
principal_dependency = Depends(get_current_principal)


class AgentPreferencesPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text_size: str = Field(default="default", pattern="^(small|default|large)$")
    submit_with_ctrl_enter: bool = False
    default_model: str = Field(default="provider-default", pattern="^(provider-default|local-first|cloud-first)$")
    new_messages: str = Field(default="steer", pattern="^(steer|queue|interrupt)$")
    queued_messages: str = Field(default="interrupt", pattern="^(interrupt|queue)$")
    code_block_word_wrap: bool = False
    usage_summary: str = Field(default="auto", pattern="^(auto|always|never)$")
    autocomplete: bool = True
    auto_approve_mode_transitions: bool = False
    import_third_party_configs: bool = False
    web_search: bool = True
    auto_accept_web_search: bool = False
    web_fetch: bool = True
    wait_for_mcp_authentication: bool = True
    sync_skills_for_cloud_agents: bool = False
    require_approval_for_tools: bool = True
    require_approval_for_workspace_changes: bool = True


def _owner(principal: Principal) -> dict:
    return {"owner_issuer": principal.issuer, "owner_subject": principal.subject}


async def _context(request: Request, organization_id: str, project_id: str, principal: Principal):
    try:
        await _authorize_project(request, organization_id, project_id, principal)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "PROJECT_STORE_UNAVAILABLE", "message": "Project authorization is temporarily unavailable."}) from exc
    collection = getattr(request.app.state, "nexus_preferences", None)
    if collection is None:
        raise HTTPException(status_code=503, detail={"code": "NEXUS_PREFERENCES_UNAVAILABLE", "message": "NEXUS preferences storage is unavailable."})
    return collection


async def _audit(request: Request, principal: Principal, organization_id: str, project_id: str, action: str, outcome: str) -> None:
    store = getattr(request.app.state, "audit_event_store", None)
    if store is None:
        raise HTTPException(status_code=503, detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "Audit storage is unavailable."})
    try:
        await store.append(
            organization_id=organization_id, actor_issuer=principal.issuer,
            actor_subject=principal.subject, action=action,
            target_type="nexus_agent_preferences", target_id=project_id,
            outcome=outcome, request_id=uuid4().hex, metadata={},
        )
    except Exception as exc:
        logger.error("NEXUS preferences audit failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "Preference audit is temporarily unavailable."}) from exc


def _key(organization_id: str, project_id: str, principal: Principal) -> dict:
    return {
        "organization_id": organization_id, "project_id": project_id,
        "owner_issuer": principal.issuer, "owner_subject": principal.subject,
    }


@router.get(f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/agent-preferences", tags=["nexus"])
async def get_agent_preferences(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    collection = await _context(request, organization_id, project_id, principal)
    try:
        document = await collection.find_one(_key(organization_id, project_id, principal), {"_id": 0})
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "NEXUS_PREFERENCES_READ_FAILED", "message": "Preferences could not be loaded."}) from exc
    await _audit(request, principal, organization_id, project_id, "nexus.preferences.read", "success")
    if document is None:
        return {"preferences": AgentPreferencesPayload().model_dump(), "version": 0}
    return {"preferences": document["preferences"], "version": document["version"]}


@router.put(f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/agent-preferences", tags=["nexus"])
async def put_agent_preferences(
    payload: AgentPreferencesPayload, request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    collection = await _context(request, organization_id, project_id, principal)
    key = _key(organization_id, project_id, principal)
    now = datetime.now(timezone.utc)
    try:
        document = await collection.find_one_and_update(
            key,
            {
                "$set": {"preferences": payload.model_dump(), "updated_at": now},
                "$setOnInsert": key,
                "$inc": {"version": 1},
            },
            upsert=True,
            return_document=ReturnDocument.AFTER,
            projection={"_id": 0},
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "NEXUS_PREFERENCES_WRITE_FAILED", "message": "Preferences could not be saved."}) from exc
    await _audit(request, principal, organization_id, project_id, "nexus.preferences.write", "success")
    return {"preferences": document["preferences"], "version": document["version"]}
