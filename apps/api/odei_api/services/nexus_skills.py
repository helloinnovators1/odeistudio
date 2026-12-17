"""Authenticated, declarative NEXUS skill registry.

Skills are bounded instruction manifests only. Imported content is never executed
as code and cannot grant capabilities, bypass mode policy, or approve tools.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictStr
from pymongo.errors import DuplicateKeyError, PyMongoError

from odei_api.config import Settings, get_settings
from odei_api.services.nexus_cloud_sync import enqueue_cloud_sync_event
from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.nexus_tasks import _authorize_project
from odei_api.services.project_lifecycle import fence_project_write
from odei_api.services.secret_redaction import redact_secrets

settings = get_settings()
router = APIRouter()
principal_dependency = Depends(get_current_principal)
_SKILL_ID = re.compile(r"^[a-z][a-z0-9-]{1,47}$")
_ALLOWED_CAPABILITIES = {"workspace.read", "web.search", "web.fetch", "mcp.read", "patch.propose"}
_MAX_SKILLS_PER_OWNER = 50


class SkillImportPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    skill_id: StrictStr = Field(min_length=2, max_length=48)
    name: StrictStr = Field(min_length=1, max_length=96)
    description: StrictStr = Field(min_length=1, max_length=500)
    instructions: StrictStr = Field(min_length=1, max_length=12_000)
    source: Literal["local", "third-party"] = "local"
    version: StrictStr = Field(default="1.0.0", min_length=1, max_length=32)
    capabilities: list[StrictStr] = Field(default_factory=list, max_length=5)


class SkillStatePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: StrictBool


def _owner_scope(organization_id: str, project_id: str, principal: Principal) -> dict:
    return {
        "organization_id": organization_id, "project_id": project_id,
        "owner_issuer": principal.issuer, "owner_subject": principal.subject,
    }


async def _context(request: Request, organization_id: str, project_id: str, principal: Principal):
    if organization_id != organization_id.strip() or project_id != project_id.strip():
        raise HTTPException(status_code=422, detail={"code": "INVALID_RESOURCE_ID", "message": "Resource identifier is invalid."})
    try:
        await _authorize_project(request, organization_id, project_id, principal)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "PROJECT_STORE_UNAVAILABLE", "message": "Project authorization is temporarily unavailable."}) from exc
    database = getattr(request.app.state, "mongo_database", None)
    if database is None:
        raise HTTPException(status_code=503, detail={"code": "SKILL_REGISTRY_UNAVAILABLE", "message": "NEXUS skill storage is not configured."})
    return database


async def _audit(request: Request, principal: Principal, organization_id: str, project_id: str, action: str, skill_id: str) -> None:
    audit = getattr(request.app.state, "audit_event_store", None)
    if audit is None:
        raise HTTPException(status_code=503, detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "Skill registry audit storage is unavailable."})
    try:
        await audit.append(
            organization_id=organization_id, actor_issuer=principal.issuer,
            actor_subject=principal.subject, action=action,
            target_type="nexus_skill", target_id=skill_id, outcome="success",
            request_id=uuid4().hex, metadata={"project_id": project_id},
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "Skill registry action could not be audited."}) from exc


@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/skills",
    tags=["nexus"],
)
async def list_skills(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    database = await _context(request, organization_id, project_id, principal)
    rows = await database["nexus_skills"].find(
        _owner_scope(organization_id, project_id, principal),
        {"_id": 0, "instructions": 0, "owner_issuer": 0, "owner_subject": 0},
    ).sort("skill_id", 1).limit(_MAX_SKILLS_PER_OWNER).to_list(length=_MAX_SKILLS_PER_OWNER)
    await _audit(request, principal, organization_id, project_id, "nexus.skill_registry.read", "catalogue")
    return {"items": rows}


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/skills",
    tags=["nexus"],
)
async def import_skill(
    payload: SkillImportPayload,
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    database = await _context(request, organization_id, project_id, principal)
    if not _SKILL_ID.fullmatch(payload.skill_id):
        raise HTTPException(status_code=422, detail={"code": "INVALID_SKILL_ID", "message": "Skill identifier is invalid."})
    if len(set(payload.capabilities)) != len(payload.capabilities) or set(payload.capabilities) - _ALLOWED_CAPABILITIES:
        raise HTTPException(status_code=422, detail={"code": "INVALID_SKILL_CAPABILITY", "message": "Skill requests an unsupported capability."})
    preferences = await database["nexus_agent_preferences"].find_one(
        _owner_scope(organization_id, project_id, principal), {"_id": 0, "preferences.importThirdPartyConfigs": 1},
    )
    imports_enabled = (preferences or {}).get("preferences", {}).get("importThirdPartyConfigs") is True
    if payload.source == "third-party" and not imports_enabled:
        raise HTTPException(status_code=403, detail={"code": "THIRD_PARTY_IMPORTS_DISABLED", "message": "Enable third-party imports in NEXUS Agent Settings before importing this skill."})
    collection = database["nexus_skills"]
    scope = _owner_scope(organization_id, project_id, principal)
    now = datetime.now(timezone.utc)
    skill = {
        **scope, "skill_id": payload.skill_id, "name": redact_secrets(payload.name),
        "description": redact_secrets(payload.description),
        "instructions": redact_secrets(payload.instructions),
        "source": payload.source, "version": payload.version,
        "capabilities": payload.capabilities, "enabled": False,
        "trust": "untrusted", "created_at": now, "updated_at": now, "revision": 1,
    }
    try:
        async with database.client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                database["projects"], organization_id=organization_id,
                project_id=project_id, session=session,
            )
            count = await collection.count_documents(scope, session=session)
            existing = await collection.find_one(
                {**scope, "skill_id": payload.skill_id}, {"_id": 1}, session=session,
            )
            if existing is None and count >= _MAX_SKILLS_PER_OWNER:
                raise HTTPException(status_code=409, detail={"code": "SKILL_LIMIT_REACHED", "message": "This project has reached its skill registry limit."})
            if existing is not None:
                raise HTTPException(status_code=409, detail={"code": "SKILL_ALREADY_EXISTS", "message": "A skill with this identifier already exists."})
            await collection.insert_one(skill, session=session)
    except DuplicateKeyError as exc:
        raise HTTPException(status_code=409, detail={"code": "SKILL_ALREADY_EXISTS", "message": "A skill with this identifier already exists."}) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "SKILL_IMPORT_FAILED", "message": "NEXUS could not persist the imported skill."}) from exc
    await _audit(request, principal, organization_id, project_id, "nexus.skill_registry.import", payload.skill_id)
    return {"item": {key: value for key, value in skill.items() if key not in {"instructions", "owner_issuer", "owner_subject"}}}


@router.patch(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/skills/{{skill_id}}",
    tags=["nexus"],
)
async def set_skill_state(
    payload: SkillStatePayload,
    request: Request,
    skill_id: str = Path(min_length=2, max_length=48),
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    database = await _context(request, organization_id, project_id, principal)
    if not _SKILL_ID.fullmatch(skill_id):
        raise HTTPException(status_code=422, detail={"code": "INVALID_SKILL_ID", "message": "Skill identifier is invalid."})
    scope = {**_owner_scope(organization_id, project_id, principal), "skill_id": skill_id}
    try:
        async with database.client.start_session() as session, await session.start_transaction():
            await fence_project_write(database["projects"], organization_id=organization_id, project_id=project_id, session=session)
            result = await database["nexus_skills"].update_one(
                scope, {"$set": {"enabled": payload.enabled, "updated_at": datetime.now(timezone.utc)}, "$inc": {"revision": 1}},
                session=session,
            )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "SKILL_UPDATE_FAILED", "message": "NEXUS could not update this skill."}) from exc
    if not result.matched_count:
        raise HTTPException(status_code=404, detail={"code": "SKILL_NOT_FOUND", "message": "Skill was not found."})
    try:
        await enqueue_cloud_skill_snapshot(
            database, settings=settings, organization_id=organization_id,
            project_id=project_id, principal=principal,
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "CLOUD_SKILL_SYNC_QUEUE_FAILED", "message": "The skill state changed, but its cloud synchronization event could not be queued."}) from exc
    await _audit(request, principal, organization_id, project_id, "nexus.skill_registry.state", skill_id)
    return {"skill_id": skill_id, "enabled": payload.enabled}


@router.delete(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/skills/{{skill_id}}",
    tags=["nexus"],
)
async def delete_skill(
    request: Request,
    skill_id: str = Path(min_length=2, max_length=48),
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    database = await _context(request, organization_id, project_id, principal)
    if not _SKILL_ID.fullmatch(skill_id):
        raise HTTPException(status_code=422, detail={"code": "INVALID_SKILL_ID", "message": "Skill identifier is invalid."})
    try:
        async with database.client.start_session() as session, await session.start_transaction():
            await fence_project_write(database["projects"], organization_id=organization_id, project_id=project_id, session=session)
            result = await database["nexus_skills"].delete_one({
                **_owner_scope(organization_id, project_id, principal), "skill_id": skill_id,
            }, session=session)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "SKILL_DELETE_FAILED", "message": "NEXUS could not remove this skill."}) from exc
    if not result.deleted_count:
        raise HTTPException(status_code=404, detail={"code": "SKILL_NOT_FOUND", "message": "Skill was not found."})
    try:
        await enqueue_cloud_skill_snapshot(
            database, settings=settings, organization_id=organization_id,
            project_id=project_id, principal=principal,
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "CLOUD_SKILL_SYNC_QUEUE_FAILED", "message": "The skill was removed, but its cloud synchronization event could not be queued."}) from exc
    await _audit(request, principal, organization_id, project_id, "nexus.skill_registry.delete", skill_id)
    return {"deleted": True, "skill_id": skill_id}


async def load_enabled_skills(
    database, organization_id: str, project_id: str, principal: Principal,
    *, include_third_party: bool = False,
) -> list[dict]:
    """Return bounded, owner-scoped enabled instruction manifests for the active agent run."""
    if database is None:
        return []
    query = {**_owner_scope(organization_id, project_id, principal), "enabled": True}
    if not include_third_party:
        query["source"] = {"$ne": "third-party"}
    rows = await database["nexus_skills"].find(
        query,
        {"_id": 0, "skill_id": 1, "name": 1, "instructions": 1, "source": 1, "capabilities": 1},
    ).sort("updated_at", -1).limit(10).to_list(length=10)
    return rows


async def enqueue_cloud_skill_snapshot(
    database, *, settings: Settings, organization_id: str, project_id: str,
    principal: Principal, revoked: bool = False,
) -> str | None:
    """Queue the current consented skill set; no remote sync occurs without explicit opt-in."""
    if not settings.nexus_cloud_agent_sync_url or not settings.nexus_cloud_agent_sync_token:
        return None
    scope = _owner_scope(organization_id, project_id, principal)
    preferences = await database["nexus_agent_preferences"].find_one(
        scope, {"_id": 0, "preferences.syncSkillsForCloudAgents": 1,
                "preferences.importThirdPartyConfigs": 1},
    )
    prefs = (preferences or {}).get("preferences", {})
    if not revoked and prefs.get("syncSkillsForCloudAgents") is not True:
        return None
    include_third_party = prefs.get("importThirdPartyConfigs") is True
    query = {**scope, "enabled": True}
    if not include_third_party:
        query["source"] = {"$ne": "third-party"}
    skills = await database["nexus_skills"].find(
        query,
        {"_id": 0, "skill_id": 1, "name": 1, "description": 1,
         "instructions": 1, "version": 1, "source": 1, "capabilities": 1},
    ).sort("skill_id", 1).limit(10).to_list(length=10)
    if revoked:
        skills = []
    return await enqueue_cloud_sync_event(
        database, settings=settings, organization_id=organization_id,
        project_id=project_id, owner_issuer=principal.issuer,
        owner_subject=principal.subject, event_type="skills.snapshot",
        payload={"schema_version": 1, "revoked": revoked, "skills": skills},
    )
