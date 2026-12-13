"""Authenticated NEXUS specialist-agent spawn and listing API."""
from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from pydantic import BaseModel, ConfigDict, Field, StrictStr
from pymongo.errors import DuplicateKeyError, PyMongoError

from odei_api.config import get_settings
from odei_api.security.auth import Principal, get_current_principal, require_organization_membership
from odei_api.services.nexus_capabilities import (
    NexusCapabilityDenied,
    NexusCapabilityPolicy,
    derive_specialist_capabilities,
)
from odei_api.services.nexus_specialist_agents import SpecialistAgentConflict
from odei_api.services.project_access import require_project_access
from odei_api.services.tasks import identity_owner_key

settings = get_settings()
router = APIRouter()
principal_dependency = Depends(get_current_principal)


class SpawnSpecialistRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    child_agent_id: StrictStr | None = Field(default=None, min_length=1, max_length=128)
    parent_task_id: StrictStr = Field(min_length=1, max_length=128)
    role: StrictStr = Field(min_length=1, max_length=32)


class BindSpecialistExecutionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    execution_run_id: StrictStr = Field(min_length=1, max_length=128)


async def _authorized(request: Request, organization_id: str, project_id: str, principal: Principal):
    database = getattr(request.app.state, "mongo_database", None)
    store = getattr(request.app.state, "nexus_specialist_agent_store", None)
    audit = getattr(request.app.state, "audit_event_store", None)
    if database is None or store is None or audit is None:
        raise HTTPException(status_code=503, detail={
            "code": "SPECIALIST_AGENT_STORAGE_UNAVAILABLE",
            "message": "Specialist-agent storage and audit are not configured.",
        })
    await require_organization_membership(
        database["organization_memberships"], principal=principal,
        organization_id=organization_id,
    )
    project = await require_project_access(
        database["projects"], database["project_memberships"],
        organization_id=organization_id, project_id=project_id,
        identity_issuer=principal.issuer, identity_subject=principal.subject,
    )
    return database, store, audit, project


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/specialists",
    tags=["nexus-specialists"],
)
async def spawn_nexus_specialist(
    payload: SpawnSpecialistRequest, request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    if organization_id != organization_id.strip() or project_id != project_id.strip():
        raise HTTPException(status_code=422, detail={"code": "INVALID_RESOURCE_ID"})
    _database, store, _audit, _project = await _authorized(
        request, organization_id, project_id, principal,
    )
    actor_id = identity_owner_key(principal.issuer, principal.subject)
    try:
        parent_grant = NexusCapabilityPolicy.capabilities("agent")
        child_grant = derive_specialist_capabilities(
            payload.role, parent_capabilities=parent_grant, owner_consent=True,
        )
        child_id = payload.child_agent_id or uuid4().hex
        audit_event = {
            "organization_id": organization_id, "actor_issuer": principal.issuer,
            "actor_subject": principal.subject, "action": "nexus.specialist.spawn",
            "target_type": "nexus_task", "target_id": payload.parent_task_id,
            "outcome": "success", "request_id": uuid4().hex,
            "metadata": {"project_id": project_id},
        }
        child = await store.spawn(
            organization_id=organization_id, project_id=project_id,
            parent_task_id=payload.parent_task_id, child_agent_id=child_id,
            role=payload.role, capabilities=child_grant, actor_id=actor_id,
            owner_consent=True, audit_event=audit_event,
        )
    except NexusCapabilityDenied as exc:
        raise HTTPException(status_code=403, detail={
            "code": "SPECIALIST_ROLE_NOT_AUTHORIZED",
            "message": "The parent agent grant does not authorize this specialist role.",
        }) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail={
            "code": "SPECIALIST_OWNER_CONSENT_REQUIRED",
            "message": "The parent task must be owned by this requester and have explicit execution continuation consent.",
        }) from exc
    except DuplicateKeyError as exc:
        raise HTTPException(status_code=409, detail={
            "code": "SPECIALIST_ID_CONFLICT", "message": "The specialist identifier already exists.",
        }) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "SPECIALIST_AGENT_STORE_UNAVAILABLE",
            "message": "Specialist-agent state could not be durably recorded.",
        }) from exc
    return {
        "child_agent_id": child["child_agent_id"], "parent_task_id": child["parent_task_id"],
        "role": child["role"], "capabilities": child["capabilities"],
        "status": child["status"], "version": child["version"],
        "execution_run_id": None, "workspace_id": None,
    }


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/specialists/{{child_agent_id}}/bind-execution",
    tags=["nexus-specialists"],
)
async def bind_nexus_specialist_execution(
    payload: BindSpecialistExecutionRequest,
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    child_agent_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    database, store, _audit, _project = await _authorized(
        request, organization_id, project_id, principal,
    )
    actor_id = identity_owner_key(principal.issuer, principal.subject)
    try:
        specialist = await store.get(
            organization_id=organization_id, project_id=project_id,
            child_agent_id=child_agent_id,
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "SPECIALIST_AGENT_STORE_UNAVAILABLE",
            "message": "Specialist-agent state could not be read.",
        }) from exc
    if specialist is None:
        raise HTTPException(status_code=404, detail={"code": "SPECIALIST_NOT_FOUND"})
    try:
        parent = await database["tasks"].find_one({
            "_id": specialist["parent_task_id"], "organization_id": organization_id,
            "project_id": project_id, "owner_id": actor_id,
        }, {"_id": 1})
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "SPECIALIST_AGENT_STORE_UNAVAILABLE",
            "message": "Specialist ownership could not be verified.",
        }) from exc
    if parent is None:
        raise HTTPException(status_code=404, detail={"code": "SPECIALIST_NOT_FOUND"})
    execution_runs = getattr(request.app.state, "execution_run_store", None)
    tool_router = getattr(request.app.state, "nexus_tool_router", None)
    if specialist.get("role") != "test_engineer" or "execution.run" not in specialist.get("capabilities", []):
        raise HTTPException(status_code=403, detail={
            "code": "SPECIALIST_ROLE_CANNOT_EXECUTE",
            "message": "Only a test engineer with an explicit execution grant can bind an execution run.",
        })
    if execution_runs is None or tool_router is None:
        raise HTTPException(status_code=503, detail={
            "code": "SPECIALIST_EXECUTION_ROUTING_UNAVAILABLE",
            "message": "Approved execution profile routing is not configured.",
        })
    approved_profiles = set()
    try:
        for capability in ("tests.run", "build.run", "lint.run"):
            try:
                approved_profiles.add(tool_router.resolve(capability))
            except ValueError:
                continue
    except (TypeError, ValueError):
        approved_profiles.clear()
    try:
        execution_run = await execution_runs.get(
            organization_id=organization_id, run_id=payload.execution_run_id,
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "SPECIALIST_EXECUTION_BINDING_UNAVAILABLE",
            "message": "The approved execution run could not be checked.",
        }) from exc
    if execution_run is None or execution_run.profile_id not in approved_profiles:
        raise HTTPException(status_code=403, detail={
            "code": "SPECIALIST_EXECUTION_PROFILE_NOT_ALLOWED",
            "message": "The run must use a deployment-approved test, build or lint profile.",
        })
    audit_event = {
        "organization_id": organization_id, "actor_issuer": principal.issuer,
        "actor_subject": principal.subject, "action": "nexus.specialist.execution.bind",
        "target_type": "nexus_task", "target_id": payload.execution_run_id,
        "outcome": "success", "request_id": uuid4().hex,
        "metadata": {"project_id": project_id, "child_agent_id": child_agent_id},
    }
    try:
        child = await store.bind_approved_execution_run(
            organization_id=organization_id, project_id=project_id,
            child_agent_id=child_agent_id, execution_run_id=payload.execution_run_id,
            actor_id=actor_id, audit_event=audit_event,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail={
            "code": "SPECIALIST_EXECUTION_NOT_AUTHORIZED",
            "message": "Only the parent owner may bind an existing approved run while continuation consent remains active.",
        }) from exc
    except SpecialistAgentConflict as exc:
        raise HTTPException(status_code=409, detail={
            "code": "SPECIALIST_EXECUTION_BINDING_CONFLICT",
            "message": str(exc),
        }) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={
            "code": "SPECIALIST_EXECUTION_REFERENCE_INVALID",
            "message": "The specialist or execution-run reference is invalid.",
        }) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "SPECIALIST_EXECUTION_BINDING_UNAVAILABLE",
            "message": "The specialist execution binding could not be durably recorded.",
        }) from exc
    return {
        "child_agent_id": child_agent_id,
        "execution_run_id": child["execution_run_id"],
        "status": child["status"],
        "version": child["version"],
        "dispatch_started": False,
    }


@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/specialists/{{child_agent_id}}/join",
    tags=["nexus-specialists"],
)
async def join_nexus_specialist(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    child_agent_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    database, store, audit, _project = await _authorized(
        request, organization_id, project_id, principal,
    )
    child = await store.get(
        organization_id=organization_id, project_id=project_id,
        child_agent_id=child_agent_id,
    )
    if child is None:
        raise HTTPException(status_code=404, detail={"code": "SPECIALIST_NOT_FOUND"})
    actor_id = identity_owner_key(principal.issuer, principal.subject)
    parent = await database["tasks"].find_one({
        "_id": child["parent_task_id"], "organization_id": organization_id,
        "project_id": project_id, "owner_id": actor_id,
    }, {"_id": 1})
    if parent is None:
        raise HTTPException(status_code=404, detail={"code": "SPECIALIST_NOT_FOUND"})
    await audit.append(
        organization_id=organization_id, actor_issuer=principal.issuer,
        actor_subject=principal.subject, action="nexus.specialist.join",
        target_type="nexus_task", target_id=child["parent_task_id"],
        outcome="success", request_id=uuid4().hex,
        metadata={"child_agent_id": child_agent_id, "status": child["status"]},
    )
    return {
        "child_agent_id": child_agent_id, "parent_task_id": child["parent_task_id"],
        "role": child["role"], "capabilities": child["capabilities"],
        "status": child["status"], "version": child["version"],
        "execution_run_id": child.get("execution_run_id"),
        "workspace_id": child.get("workspace_id"),
        "result": child.get("result") if child["status"] in {"completed", "failed", "cancelled"} else None,
        "has_checkpoint": child.get("checkpoint") is not None,
    }

@router.delete(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/specialists/{{child_agent_id}}",
    tags=["nexus-specialists"],
)
async def cancel_nexus_specialist(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    child_agent_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    database, store, _audit, _project = await _authorized(
        request, organization_id, project_id, principal,
    )
    actor_id = identity_owner_key(principal.issuer, principal.subject)
    child = await store.get(
        organization_id=organization_id, project_id=project_id,
        child_agent_id=child_agent_id,
    )
    if child is None:
        raise HTTPException(status_code=404, detail={"code": "SPECIALIST_NOT_FOUND"})
    parent = await database["tasks"].find_one({
        "_id": child["parent_task_id"], "organization_id": organization_id,
        "project_id": project_id, "owner_id": actor_id,
    }, {"_id": 1})
    if parent is None:
        raise HTTPException(status_code=404, detail={"code": "SPECIALIST_NOT_FOUND"})
    audit_event = {
        "organization_id": organization_id, "actor_issuer": principal.issuer,
        "actor_subject": principal.subject, "action": "nexus.specialist.cancel",
        "target_type": "nexus_task", "target_id": child["parent_task_id"],
        "outcome": "success", "request_id": uuid4().hex,
        "metadata": {"project_id": project_id},
    }
    try:
        cancelled = await store.cancel(
            organization_id=organization_id, project_id=project_id,
            child_agent_id=child_agent_id, actor_id=actor_id,
            audit_event=audit_event,
        )
    except SpecialistAgentConflict as exc:
        raise HTTPException(status_code=409, detail={
            "code": "SPECIALIST_ALREADY_TERMINAL",
            "message": "The specialist is already terminal or cannot be cancelled.",
        }) from exc
    return {"child_agent_id": child_agent_id, "status": cancelled["status"], "version": cancelled["version"]}


@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/specialists",
    tags=["nexus-specialists"],
)
async def list_nexus_specialists(
    request: Request,
    parent_task_id: str = Query(min_length=1, max_length=128),
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    if organization_id != organization_id.strip() or project_id != project_id.strip():
        raise HTTPException(status_code=422, detail={"code": "INVALID_RESOURCE_ID"})
    database, store, audit, _project = await _authorized(
        request, organization_id, project_id, principal,
    )
    actor_id = identity_owner_key(principal.issuer, principal.subject)
    try:
        parent = await database["tasks"].find_one({
            "_id": parent_task_id, "organization_id": organization_id,
            "project_id": project_id, "owner_id": actor_id,
        }, {"_id": 1})
        if parent is None:
            await audit.append(
                organization_id=organization_id, actor_issuer=principal.issuer,
                actor_subject=principal.subject, action="nexus.specialist.list",
                target_type="nexus_task", target_id=parent_task_id,
                outcome="denied", request_id=uuid4().hex,
                metadata={"reason": "parent_task_owner_required", "project_id": project_id},
            )
            raise HTTPException(status_code=404, detail={
                "code": "PARENT_TASK_NOT_FOUND",
                "message": "Parent task was not found for this requester.",
            })
        rows = await store.list_for_parent(
            organization_id=organization_id, project_id=project_id,
            parent_task_id=parent_task_id,
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "SPECIALIST_AGENT_STORE_UNAVAILABLE",
            "message": "Specialist-agent state could not be read.",
        }) from exc
    return {"specialists": [{
        "child_agent_id": row["child_agent_id"], "parent_task_id": row["parent_task_id"],
        "role": row["role"], "capabilities": row["capabilities"],
        "status": row["status"], "version": row["version"],
        "execution_run_id": row.get("execution_run_id"),
        "workspace_id": row.get("workspace_id"),
    } for row in rows]}
