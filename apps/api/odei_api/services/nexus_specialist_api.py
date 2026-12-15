"""Authenticated owner controls for durable NEXUS specialist-agent consent and join."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr
from pymongo.errors import PyMongoError
from starlette.concurrency import run_in_threadpool

from odei_api.config import get_settings
from odei_api.model_client import ModelConfigurationError, model_route_requires_cloud_consent
from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.mcp_gateway import McpGatewayError
from odei_api.services.mcp_grants import McpGrantError
from odei_api.services.nexus_parent_mcp_grants import ParentMcpGrantError
from odei_api.services.nexus_parent_runs import ParentAgentRunError
from odei_api.services.nexus_specialist_agents import (
    SpecialistAgentError,
    _canonical_checkpoint,
)
from odei_api.services.nexus_specialist_plans import (
    SpecialistPlanError,
    validate_specialist_plan,
)
from odei_api.services.nexus_tasks import _authorize_project

settings = get_settings()
router = APIRouter()
principal_dependency = Depends(get_current_principal)
_SPECIALIST_EVENT_NAMES = {
    "specialist.consent.granted",
    "specialist.spawned",
    "specialist.execution_bound",
    "specialist.cancel.requested",
    "specialist.cancelled",
    "specialist.lease.claimed",
    "specialist.lease.renewed",
    "specialist.checkpoint.saved",
    "specialist.completed",
    "specialist.failed",
}


class SpecialistConsentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_task_version: StrictInt = Field(ge=0)
    roles: list[Literal["planner", "researcher", "implementer", "reviewer", "test_engineer"]] = Field(min_length=1, max_length=5)
    child_limit: StrictInt = Field(ge=1, le=8)
    expires_in_seconds: StrictInt = Field(default=3600, ge=60, le=28_800)


class SpecialistExecutionBindingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    execution_run_id: StrictStr = Field(min_length=1, max_length=128)


class SpecialistMcpGrantRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    server_id: StrictStr = Field(min_length=1, max_length=16)
    tool_name: StrictStr = Field(min_length=1, max_length=64)
    schema_sha256: StrictStr = Field(min_length=64, max_length=64)
    expires_in_seconds: StrictInt = Field(default=3600, ge=60, le=28_800)
    max_calls: StrictInt = Field(default=100, ge=1, le=10_000)

class ParentAgentRunPrepareRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    conversation_id: StrictStr = Field(min_length=1, max_length=128)



class SpecialistSpawnRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    consent_id: StrictStr = Field(min_length=1, max_length=128)
    role: Literal["planner", "researcher", "implementer", "reviewer", "test_engineer"]
    goal: StrictStr = Field(min_length=1, max_length=2_000)
    model_id: StrictStr = Field(min_length=1, max_length=64)
    cloud_model_consent: StrictBool = False
    local_model_storage_consent: StrictBool = False


def _parent_run_is_grantable(run: dict | None) -> bool:
    if not isinstance(run, dict) or run.get("status") != "prepared":
        return False
    expires_at = run.get("expires_at")
    if not isinstance(expires_at, datetime):
        return False
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return expires_at > datetime.now(timezone.utc)


def _require_current_owner(project: dict, principal: Principal) -> None:
    if (project.get("owner_issuer") != principal.issuer
            or project.get("owner_subject") != principal.subject):
        raise HTTPException(
            status_code=403,
            detail={"code": "SPECIALIST_OWNER_REQUIRED", "message": "Only the current project owner may manage specialist agents."},
        )


def _require_specialist_model_consent(
    *, role: str, requires_cloud_consent: bool,
    cloud_model_consent: bool, local_model_storage_consent: bool,
) -> None:
    if role == "test_engineer":
        if cloud_model_consent or local_model_storage_consent:
            raise HTTPException(status_code=422, detail={
                "code": "SPECIALIST_EXECUTION_MODEL_CONSENT_NOT_APPLICABLE",
                "message": "Test-engineer specialists execute only pre-approved local execution runs; model-context consent is not applicable.",
            })
        return
    if requires_cloud_consent and cloud_model_consent is not True:
        raise HTTPException(status_code=403, detail={
            "code": "SPECIALIST_CLOUD_CONTEXT_CONSENT_REQUIRED",
            "message": "Explicit owner consent is required before repository context is sent to this cloud model.",
        })
    if role == "implementer" and not requires_cloud_consent and local_model_storage_consent is not True:
        raise HTTPException(status_code=403, detail={
            "code": "SPECIALIST_LOCAL_PROPOSAL_STORAGE_CONSENT_REQUIRED",
            "message": "Explicit owner consent is required before storing a local-model patch proposal on the ODEI server.",
        })
    if requires_cloud_consent and local_model_storage_consent:
        raise HTTPException(status_code=422, detail={
            "code": "SPECIALIST_LOCAL_CONSENT_NOT_APPLICABLE",
            "message": "Local-model proposal storage consent is only valid for a loopback-local model.",
        })


def _safe_plan_artifact(item: dict) -> dict | None:
    checkpoint = item.get("checkpoint")
    if not isinstance(checkpoint, dict) or checkpoint.get("phase") != "plan_proposed":
        return None
    try:
        verified, digest = _canonical_checkpoint(checkpoint)
        if digest != item.get("checkpoint_sha256"):
            return None
        return validate_specialist_plan(verified.get("plan_artifact"))
    except (SpecialistPlanError, TypeError, ValueError):
        return None


def _safe_specialist_tool_event(event: dict) -> dict | None:
    allowed_actions = {
        "nexus.tool.started", "nexus.tool.completed", "nexus.tool.failed",
    }
    if (
        not isinstance(event, dict)
        or event.get("action") not in allowed_actions
        or event.get("outcome") not in {"started", "success", "failure", "denied"}
        or not isinstance(event.get("occurred_at"), datetime)
        or not isinstance(event.get("metadata"), dict)
        or not isinstance(event["metadata"].get("tool_name"), str)
    ):
        return None
    result = {
        "action": event["action"],
        "outcome": event["outcome"],
        "occurred_at": event["occurred_at"].isoformat(),
        "tool_name": event["metadata"]["tool_name"][:128],
    }
    digest = event["metadata"].get("arguments_sha256")
    if isinstance(digest, str) and len(digest) == 64 and all(ch in "0123456789abcdef" for ch in digest):
        result["arguments_sha256"] = digest
    return result


def _safe_specialist_event(event: dict) -> dict | None:
    if (
        not isinstance(event, dict)
        or event.get("event") not in _SPECIALIST_EVENT_NAMES
        or not isinstance(event.get("occurred_at"), datetime)
    ):
        return None
    result = {
        "event": event["event"][:128],
        "occurred_at": event["occurred_at"].isoformat(),
        "artifact_refs": [],
    }
    reason = event.get("reason")
    if isinstance(reason, str):
        result["reason"] = reason[:128]
    attempt = event.get("attempt")
    if isinstance(attempt, int) and not isinstance(attempt, bool) and attempt >= 0:
        result["attempt"] = attempt
    digest = event.get("checkpoint_sha256")
    if isinstance(digest, str) and len(digest) == 64 and all(ch in "0123456789abcdef" for ch in digest):
        result["checkpoint_sha256"] = digest
    refs = event.get("artifact_refs")
    if isinstance(refs, list):
        result["artifact_refs"] = [
            item[:128] for item in refs[:8]
            if isinstance(item, str) and item
        ]
    return result


def _summarize_specialists(children: list[dict]) -> dict:
    """Build a bounded parent-level view of all specialist child outcomes."""
    statuses = ("queued", "running", "completed", "failed", "cancelled")
    counts = {
        status: sum(1 for child in children if child.get("status") == status)
        for status in statuses
    }
    active = counts["queued"] + counts["running"]
    terminal = len(children) > 0 and active == 0
    if not children:
        state = "idle"
    elif active:
        state = "running"
    elif counts["failed"] or counts["cancelled"]:
        state = "finished_with_issues"
    else:
        state = "completed"
    outcomes = []
    for child in children[:8]:
        summary = child.get("output_summary")
        refs = child.get("artifact_refs")
        outcomes.append({
            "child_id": child.get("child_id"),
            "role": child.get("role"),
            "status": child.get("status"),
            "output_summary": summary[:4_000] if isinstance(summary, str) else None,
            "artifact_refs": [
                item[:128] for item in refs[:8]
                if isinstance(item, str) and item
            ] if isinstance(refs, list) else [],
        })
    return {
        "state": state,
        "total": len(children),
        **counts,
        "successful": counts["completed"],
        "has_failures": bool(counts["failed"] or counts["cancelled"]),
        "all_terminal": terminal,
        "outcomes": outcomes,
    }


def _audit_event(principal: Principal, organization_id: str, project_id: str, action: str) -> dict:
    return {
        "organization_id": organization_id,
        "actor_issuer": principal.issuer,
        "actor_subject": principal.subject,
        "action": action,
        "target_type": "project",
        "target_id": project_id,
        "outcome": "success",
        "request_id": uuid4().hex,
        "metadata": {"surface": "nexus_specialist_agents"},
    }


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tasks/{{task_id}}/specialists/consent",
    tags=["nexus"],
)
async def grant_specialist_consent(
    payload: SpecialistConsentRequest,
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Grant short-lived, role-limited consent to spawn children for one approved task."""
    try:
        project = await _authorize_project(request, organization_id, project_id, principal)
        _require_current_owner(project, principal)
        store = getattr(request.app.state, "specialist_agent_store", None)
        if store is None:
            raise HTTPException(status_code=503, detail={
                "code": "SPECIALIST_AGENT_STORE_UNAVAILABLE",
                "message": "Specialist-agent persistence is not configured.",
            })
        consent = await store.grant_consent(
            organization_id=organization_id, project_id=project_id, task_id=task_id,
            expected_task_version=payload.expected_task_version,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            roles=tuple(payload.roles), child_limit=payload.child_limit,
            expires_at=datetime.now(timezone.utc) + timedelta(seconds=payload.expires_in_seconds),
            audit_event=_audit_event(principal, organization_id, project_id, "nexus.specialist.consent.granted"),
        )
    except HTTPException:
        raise
    except SpecialistAgentError as exc:
        raise HTTPException(status_code=409, detail={
            "code": "SPECIALIST_CONSENT_REJECTED", "message": str(exc),
        }) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={
            "code": "SPECIALIST_CONSENT_INVALID", "message": str(exc),
        }) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "SPECIALIST_AGENT_STORE_UNAVAILABLE",
            "message": "Specialist-agent consent could not be persisted.",
        }) from exc
    return {
        "consent_id": consent["_id"], "task_id": task_id,
        "roles": consent["roles"], "child_limit": consent["child_limit"],
        "expires_at": consent["expires_at"].isoformat(), "status": consent["status"],
    }


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tasks/{{task_id}}/specialists",
    tags=["nexus"],
)
async def spawn_specialist(
    payload: SpecialistSpawnRequest,
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Spawn one server-identified specialist using a previously granted owner consent."""
    try:
        project = await _authorize_project(request, organization_id, project_id, principal)
        _require_current_owner(project, principal)
        store = getattr(request.app.state, "specialist_agent_store", None)
        if store is None:
            raise HTTPException(status_code=503, detail={
                "code": "SPECIALIST_AGENT_STORE_UNAVAILABLE",
                "message": "Specialist-agent persistence is not configured.",
            })
        snapshot_store = getattr(request.app.state, "workspace_snapshot_store", None)
        index_store = getattr(request.app.state, "repository_index_store", None)
        if snapshot_store is None or index_store is None:
            raise HTTPException(status_code=503, detail={
                "code": "SPECIALIST_CONTEXT_UNAVAILABLE",
                "message": "Immutable workspace snapshot and repository index stores are required.",
            })
        snapshot = await snapshot_store.get_latest_for_tenant(
            organization_id=organization_id, project_id=project_id,
        )
        index = await index_store.get_state(
            organization_id=organization_id, project_id=project_id,
        )
        if (
            snapshot is None or snapshot.get("task_id") != task_id
            or index is None
            or index.get("snapshot_id") != snapshot.get("_id")
            or index.get("snapshot_sha256") != snapshot.get("sha256")
        ):
            raise HTTPException(status_code=409, detail={
                "code": "SPECIALIST_CONTEXT_STALE",
                "message": "Refresh the repository index from the current immutable task snapshot before spawning a specialist.",
            })
        requires_cloud_consent = (
            False if payload.role == "test_engineer"
            else model_route_requires_cloud_consent(payload.model_id)
        )
        _require_specialist_model_consent(
            role=payload.role,
            requires_cloud_consent=requires_cloud_consent,
            cloud_model_consent=payload.cloud_model_consent,
            local_model_storage_consent=payload.local_model_storage_consent,
        )
        child = await store.spawn(
            organization_id=organization_id, project_id=project_id, task_id=task_id,
            consent_id=payload.consent_id, owner_issuer=principal.issuer,
            owner_subject=principal.subject, role=payload.role, goal=payload.goal,
            snapshot_id=snapshot["_id"], snapshot_sha256=snapshot["sha256"],
            index_revision=index["revision"], index_revision_id=index["revision_id"],
            model_id=("test-runner" if payload.role == "test_engineer" else payload.model_id),
            cloud_model_consent=payload.cloud_model_consent,
            local_model_storage_consent=payload.local_model_storage_consent,
            audit_event=_audit_event(principal, organization_id, project_id, "nexus.specialist.spawned"),
        )
    except HTTPException:
        raise
    except ModelConfigurationError as exc:
        raise HTTPException(status_code=422, detail={
            "code": "SPECIALIST_MODEL_UNAVAILABLE", "message": str(exc),
        }) from exc
    except SpecialistAgentError as exc:
        raise HTTPException(status_code=409, detail={
            "code": "SPECIALIST_SPAWN_REJECTED", "message": str(exc),
        }) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={
            "code": "SPECIALIST_SPAWN_INVALID", "message": str(exc),
        }) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "SPECIALIST_AGENT_STORE_UNAVAILABLE",
            "message": "Specialist-agent spawn could not be persisted.",
        }) from exc
    return {
        "child_id": child["child_id"], "role": child["role"],
        "capabilities": child["capabilities"], "status": child["status"],
        "parent_task_id": task_id, "version": child["version"],
        "snapshot_id": child["snapshot_id"],
        "snapshot_sha256": child["snapshot_sha256"],
        "index_revision": child["index_revision"],
        "model_id": child["model_id"],
        "cloud_model_consent": child["cloud_model_consent"],
    }





@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tasks/{{task_id}}/specialists/{{child_id}}/mcp-tools",
    tags=["nexus"],
)
async def list_specialist_mcp_tools(request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    child_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency) -> dict:
    """List validated deployment tools for an owner to grant explicitly."""
    project = await _authorize_project(request, organization_id, project_id, principal)
    _require_current_owner(project, principal)
    store = getattr(request.app.state, "specialist_agent_store", None)
    gateway = getattr(request.app.state, "nexus_mcp_gateway", None)
    if store is None or gateway is None:
        raise HTTPException(status_code=503, detail={"code": "MCP_GRANTS_UNAVAILABLE"})
    child = await store.get(organization_id=organization_id, project_id=project_id, child_id=child_id)
    if child is None or child.get("parent_task_id") != task_id:
        raise HTTPException(status_code=404, detail={"code": "SPECIALIST_NOT_FOUND"})
    try:
        return {"child_id": child_id, "tools": (await run_in_threadpool(gateway.catalogue))[:128]}
    except McpGatewayError as exc:
        raise HTTPException(status_code=503, detail={"code": "MCP_CATALOGUE_UNAVAILABLE"}) from exc


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tasks/{{task_id}}/specialists/{{child_id}}/mcp-grants",
    status_code=201, tags=["nexus"],
)
async def grant_specialist_mcp_tool(payload: SpecialistMcpGrantRequest, request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    child_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency) -> dict:
    """Grant one exact read-only tool to one active specialist child."""
    project = await _authorize_project(request, organization_id, project_id, principal)
    _require_current_owner(project, principal)
    specialist_store = getattr(request.app.state, "specialist_agent_store", None)
    grant_store = getattr(request.app.state, "nexus_mcp_grant_store", None)
    gateway = getattr(request.app.state, "nexus_mcp_gateway", None)
    client = getattr(request.app.state, "mongo_client", None)
    audit = getattr(request.app.state, "audit_event_store", None)
    if any(x is None for x in (specialist_store, grant_store, gateway, client, audit)):
        raise HTTPException(status_code=503, detail={"code": "MCP_GRANTS_UNAVAILABLE"})
    child = await specialist_store.get(organization_id=organization_id, project_id=project_id, child_id=child_id)
    if (child is None or child.get("parent_task_id") != task_id
        or child.get("role") not in {"planner", "researcher", "implementer", "reviewer"}
        or child.get("status") != "queued"
        or "mcp.read" not in child.get("capabilities", [])):
        raise HTTPException(status_code=409, detail={"code": "MCP_CHILD_NOT_ELIGIBLE"})
    try:
        catalogue = await run_in_threadpool(gateway.catalogue)
        selected = next((x for x in catalogue if
            x["server_id"] == payload.server_id and x["tool_name"] == payload.tool_name
            and x["schema_sha256"] == payload.schema_sha256), None)
        if selected is None:
            raise HTTPException(status_code=409, detail={"code": "MCP_TOOL_SCHEMA_NOT_CURRENT"})
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=payload.expires_in_seconds)
        async with client.start_session() as session, await session.start_transaction():
            grant = await grant_store.grant(
                organization_id=organization_id, project_id=project_id, parent_task_id=task_id,
                child_id=child_id, actor_issuer=child["child_issuer"], actor_subject=child["child_subject"],
                server_id=payload.server_id, tool_name=payload.tool_name, schema_sha256=payload.schema_sha256,
                granted_by_issuer=principal.issuer, granted_by_subject=principal.subject,
                expires_at=expires_at, max_calls=payload.max_calls, session=session)
            await audit.append(organization_id=organization_id, actor_issuer=principal.issuer,
                actor_subject=principal.subject, action="nexus.mcp.grant.created",
                target_type="specialist_child", target_id=child_id, outcome="success",
                request_id=uuid4().hex, metadata={"project_id": project_id, "parent_task_id": task_id,
                "server_id": payload.server_id, "tool_name": payload.tool_name,
                "schema_sha256": payload.schema_sha256, "expires_at": expires_at.isoformat(),
                "max_calls": payload.max_calls}, session=session)
    except HTTPException:
        raise
    except McpGatewayError as exc:
        raise HTTPException(status_code=503, detail={"code": "MCP_CATALOGUE_UNAVAILABLE"}) from exc
    except (McpGrantError, ValueError) as exc:
        raise HTTPException(status_code=409, detail={"code": "MCP_GRANT_REJECTED"}) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "MCP_GRANT_STORE_UNAVAILABLE"}) from exc
    return {"grant_id": grant["grant_id"], "child_id": child_id, "server_id": payload.server_id,
        "tool_name": payload.tool_name, "schema_sha256": payload.schema_sha256,
        "expires_at": expires_at.isoformat(), "max_calls": payload.max_calls, "status": "active"}


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tasks/{{task_id}}/specialists/{{child_id}}/mcp-grants/{{grant_id}}/revoke",
    tags=["nexus"],
)
async def revoke_specialist_mcp_tool(request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    child_id: str = Path(min_length=1, max_length=128),
    grant_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency) -> dict:
    """Revoke one grant; active workers re-check the grant at every call."""
    project = await _authorize_project(request, organization_id, project_id, principal)
    _require_current_owner(project, principal)
    specialist_store = getattr(request.app.state, "specialist_agent_store", None)
    grant_store = getattr(request.app.state, "nexus_mcp_grant_store", None)
    client = getattr(request.app.state, "mongo_client", None)
    audit = getattr(request.app.state, "audit_event_store", None)
    if any(x is None for x in (specialist_store, grant_store, client, audit)):
        raise HTTPException(status_code=503, detail={"code": "MCP_GRANTS_UNAVAILABLE"})
    child = await specialist_store.get(organization_id=organization_id, project_id=project_id, child_id=child_id)
    if child is None or child.get("parent_task_id") != task_id:
        raise HTTPException(status_code=404, detail={"code": "SPECIALIST_NOT_FOUND"})
    try:
        async with client.start_session() as session, await session.start_transaction():
            grant = await grant_store.revoke(organization_id=organization_id, project_id=project_id,
                child_id=child_id, grant_id=grant_id, revoked_by_issuer=principal.issuer,
                revoked_by_subject=principal.subject, session=session)
            await audit.append(organization_id=organization_id, actor_issuer=principal.issuer,
                actor_subject=principal.subject, action="nexus.mcp.grant.revoked",
                target_type="specialist_child", target_id=child_id, outcome="success",
                request_id=uuid4().hex, metadata={"project_id": project_id, "parent_task_id": task_id,
                "grant_id": grant_id, "server_id": grant["server_id"], "tool_name": grant["tool_name"]},
                session=session)
    except McpGrantError as exc:
        raise HTTPException(status_code=409, detail={"code": "MCP_GRANT_NOT_ACTIVE"}) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "MCP_GRANT_STORE_UNAVAILABLE"}) from exc
    return {"grant_id": grant_id, "status": "revoked"}


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tasks/{{task_id}}/specialists/{{child_id}}/execution-run",
    tags=["nexus"],
)
async def bind_specialist_execution_run(
    payload: SpecialistExecutionBindingRequest,
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    child_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Bind a test-engineer child to an existing owner-approved plan-step run."""
    try:
        project = await _authorize_project(request, organization_id, project_id, principal)
        _require_current_owner(project, principal)
        store = getattr(request.app.state, "specialist_agent_store", None)
        if store is None:
            raise HTTPException(status_code=503, detail={
                "code": "SPECIALIST_AGENT_STORE_UNAVAILABLE",
                "message": "Specialist-agent persistence is not configured.",
            })
        child = await store.bind_approved_execution_run(
            organization_id=organization_id, project_id=project_id, task_id=task_id,
            child_id=child_id, execution_run_id=payload.execution_run_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            audit_event=_audit_event(
                principal, organization_id, project_id, "nexus.specialist.execution_bound",
            ),
        )
    except HTTPException:
        raise
    except SpecialistAgentError as exc:
        raise HTTPException(status_code=409, detail={
            "code": "SPECIALIST_EXECUTION_BINDING_REJECTED", "message": str(exc),
        }) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={
            "code": "SPECIALIST_EXECUTION_BINDING_INVALID", "message": str(exc),
        }) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "SPECIALIST_AGENT_STORE_UNAVAILABLE",
            "message": "Approved execution run could not be bound to the specialist.",
        }) from exc
    return {
        "child_id": child["child_id"],
        "execution_run_id": child["execution_run_id"],
        "role": child["role"],
        "status": child["status"],
        "version": child["version"],
    }


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tasks/{{task_id}}/specialists/consent/{{consent_id}}/revoke",
    tags=["nexus"],
)
async def revoke_specialist_consent(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    consent_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Revoke owner consent and cancel queued children / fence active leases."""
    try:
        project = await _authorize_project(request, organization_id, project_id, principal)
        _require_current_owner(project, principal)
        store = getattr(request.app.state, "specialist_agent_store", None)
        if store is None:
            raise HTTPException(status_code=503, detail={
                "code": "SPECIALIST_AGENT_STORE_UNAVAILABLE",
                "message": "Specialist-agent persistence is not configured.",
            })
        consent = await store.revoke_consent(
            organization_id=organization_id, project_id=project_id, task_id=task_id,
            consent_id=consent_id, owner_issuer=principal.issuer,
            owner_subject=principal.subject,
            audit_event=_audit_event(principal, organization_id, project_id, "nexus.specialist.consent.revoked"),
        )
    except HTTPException:
        raise
    except SpecialistAgentError as exc:
        raise HTTPException(status_code=409, detail={
            "code": "SPECIALIST_REVOCATION_REJECTED", "message": str(exc),
        }) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "SPECIALIST_AGENT_STORE_UNAVAILABLE",
            "message": "Specialist-agent consent could not be revoked.",
        }) from exc
    return {"consent_id": consent["_id"], "status": consent["status"]}


@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tasks/{{task_id}}/specialists",
    tags=["nexus"],
)
async def join_specialists(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Read specialist progress and provenance for the current project owner."""
    try:
        project = await _authorize_project(request, organization_id, project_id, principal)
        _require_current_owner(project, principal)
        store = getattr(request.app.state, "specialist_agent_store", None)
        if store is None:
            raise HTTPException(status_code=503, detail={
                "code": "SPECIALIST_AGENT_STORE_UNAVAILABLE",
                "message": "Specialist-agent persistence is not configured.",
            })
        children = await store.join(
            organization_id=organization_id, project_id=project_id, task_id=task_id,
        )
        audit_store = getattr(request.app.state, "audit_event_store", None)
        if audit_store is None:
            raise HTTPException(status_code=503, detail={
                "code": "AUDIT_STORE_UNAVAILABLE",
                "message": "Specialist-agent access audit storage is unavailable.",
            })
        for item in children:
            item["tool_events"] = await audit_store.list_specialist_tool_events(
                organization_id=organization_id,
                project_id=project_id,
                parent_task_id=task_id,
                child_id=item["child_id"],
                limit=40,
            )
        await audit_store.append(**_audit_event(
            principal, organization_id, project_id, "nexus.specialist.joined",
        ))
    except HTTPException:
        raise
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "SPECIALIST_AGENT_STORE_UNAVAILABLE",
            "message": "Specialist-agent status could not be loaded.",
        }) from exc
    return {"summary": _summarize_specialists(children), "children": [{
        "child_id": item["child_id"], "consent_id": item.get("consent_id"),
        "consent_status": item.get("consent_status", "unavailable"), "role": item["role"],
        "capabilities": item["capabilities"], "status": item["status"],
        "version": item["version"], "attempt": item["attempt"],
        "output_summary": item.get("output_summary"),
        "artifact_refs": item.get("artifact_refs", []),
        "snapshot_id": item.get("snapshot_id", None),
        "snapshot_sha256": item.get("snapshot_sha256", None),
        "execution_run_id": item.get("execution_run_id"),
        "index_revision": item.get("index_revision", None),
        "index_revision_id": item.get("index_revision_id", None),
        "model_id": item.get("model_id", None),
        "cloud_model_consent": item.get("cloud_model_consent", False),
        "plan_artifact": _safe_plan_artifact(item),
        "events": [
            safe_event for event in item.get("events", [])
            if (safe_event := _safe_specialist_event(event)) is not None
        ],
        "tool_events": [
            safe_event for event in item.get("tool_events", [])
            if (safe_event := _safe_specialist_tool_event(event)) is not None
        ],
        "created_at": item["created_at"].isoformat(),
        "updated_at": item["updated_at"].isoformat(),
    } for item in children]}


@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tasks/{{task_id}}/agent-runs",
    tags=["nexus"],
)
async def recover_prepared_parent_agent_run(
    request: Request,
    conversation_id: str = Query(min_length=1, max_length=128),
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Recover the current owner's prepared run and active grants for one saved conversation."""
    project = await _authorize_project(request, organization_id, project_id, principal)
    _require_current_owner(project, principal)
    tasks = getattr(request.app.state, "task_store", None)
    conversations = getattr(request.app.state, "conversation_store", None)
    runs = getattr(request.app.state, "nexus_parent_run_store", None)
    grants = getattr(request.app.state, "nexus_parent_mcp_grant_store", None)
    if any(item is None for item in (tasks, conversations, runs, grants)):
        raise HTTPException(status_code=503, detail={"code": "PARENT_AGENT_RUN_UNAVAILABLE"})
    try:
        task = await tasks.get(organization_id=organization_id, task_id=task_id)
        if task is None or task.project_id != project_id:
            raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND"})
        if getattr(task, "conversation_id", None) != conversation_id:
            raise HTTPException(status_code=409, detail={
                "code": "PARENT_AGENT_TASK_CONVERSATION_MISMATCH",
                "message": "The durable task is bound to a different saved conversation.",
            })
        conversation = await conversations.get_for_owner(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            conversation_id=conversation_id,
        )
        if conversation is None:
            raise HTTPException(status_code=404, detail={"code": "CONVERSATION_NOT_FOUND"})
        run = await runs.find_latest_recoverable_for_owner(
            organization_id=organization_id, project_id=project_id, task_id=task_id,
            conversation_id=conversation_id, actor_issuer=principal.issuer,
            actor_subject=principal.subject,
        )
        if run is None:
            return {"run": None, "active_grants": []}
        if run["status"] == "running":
            mongo_client = getattr(request.app.state, "mongo_client", None)
            audit = getattr(request.app.state, "audit_event_store", None)
            if mongo_client is None or audit is None:
                raise HTTPException(status_code=503, detail={"code": "PARENT_AGENT_RUN_UNAVAILABLE"})
            async with mongo_client.start_session() as session, await session.start_transaction():
                interrupted = await runs.reconcile_expired_lease(
                    organization_id=organization_id, project_id=project_id,
                    task_id=task_id, run_id=run["run_id"],
                    actor_issuer=principal.issuer, actor_subject=principal.subject,
                    session=session,
                )
                if interrupted is not None:
                    revoked_count = await grants.revoke_all_for_run(
                        organization_id=organization_id, project_id=project_id,
                        parent_task_id=task_id, parent_run_id=run["run_id"],
                        revoked_by_issuer=principal.issuer,
                        revoked_by_subject=principal.subject, session=session,
                    )
                    await audit.append(
                        organization_id=organization_id, actor_issuer=principal.issuer,
                        actor_subject=principal.subject,
                        action="nexus.parent_run.interrupted",
                        target_type="nexus_parent_agent_run", target_id=run["run_id"],
                        outcome="failure", request_id=uuid4().hex,
                        metadata={"project_id": project_id, "task_id": task_id,
                                  "revoked_mcp_grants": revoked_count},
                        session=session,
                    )
                    run = interrupted
                else:
                    run = await runs.get_for_owner(
                        organization_id=organization_id, project_id=project_id,
                        task_id=task_id, run_id=run["run_id"],
                        actor_issuer=principal.issuer, actor_subject=principal.subject,
                    ) or run
        active_grants = []
        if run["status"] == "prepared":
            active_grants = await grants.list_active_for_run(
                organization_id=organization_id, project_id=project_id,
                parent_task_id=task_id, parent_run_id=run["run_id"],
                actor_issuer=principal.issuer, actor_subject=principal.subject,
            )
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"code": "INVALID_PARENT_AGENT_RUN_SCOPE"}) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "PARENT_AGENT_RUN_UNAVAILABLE"}) from exc
    return {
        "run": {
            "run_id": run["run_id"], "task_id": task_id,
            "conversation_id": conversation_id, "status": run["status"],
            "expires_at": run["expires_at"].isoformat() if run.get("expires_at") else None,
            "lease_expires_at": run["lease_expires_at"].isoformat() if run.get("lease_expires_at") else None,
            "mcp_grants": "recovered" if run["status"] == "prepared" else "not_recovered",
        },
        "active_grants": [
            {**item, "expires_at": item["expires_at"].isoformat()}
            for item in active_grants
        ],
    }


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tasks/{{task_id}}/agent-runs",
    status_code=201, tags=["nexus"],
)
async def prepare_parent_agent_run(
    payload: ParentAgentRunPrepareRequest, request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Prepare a durable parent run so its owner can grant exact MCP tools before execution."""
    project = await _authorize_project(request, organization_id, project_id, principal)
    _require_current_owner(project, principal)
    tasks = getattr(request.app.state, "task_store", None)
    conversations = getattr(request.app.state, "conversation_store", None)
    runs = getattr(request.app.state, "nexus_parent_run_store", None)
    audit = getattr(request.app.state, "audit_event_store", None)
    if any(item is None for item in (tasks, conversations, runs, audit)):
        raise HTTPException(status_code=503, detail={"code": "PARENT_AGENT_RUN_UNAVAILABLE"})
    try:
        task = await tasks.get(organization_id=organization_id, task_id=task_id)
        if task is None or task.project_id != project_id:
            raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND"})
        if getattr(task, "conversation_id", None) != payload.conversation_id:
            raise HTTPException(status_code=409, detail={
                "code": "PARENT_AGENT_TASK_CONVERSATION_MISMATCH",
                "message": "The durable task is bound to a different saved conversation.",
            })
        status = getattr(task.status, "value", task.status)
        if status not in {"approved", "executing"}:
            raise HTTPException(status_code=409, detail={
                "code": "TASK_NOT_APPROVED",
                "message": "Approve the durable task before preparing a parent-agent MCP run.",
            })
        conversation = await conversations.get_for_owner(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            conversation_id=payload.conversation_id,
        )
        if conversation is None:
            raise HTTPException(status_code=404, detail={"code": "CONVERSATION_NOT_FOUND"})
        run = await runs.create(
            organization_id=organization_id, project_id=project_id,
            task_id=task_id, conversation_id=payload.conversation_id,
            actor_issuer=principal.issuer, actor_subject=principal.subject,
        )
        await audit.append(
            organization_id=organization_id, actor_issuer=principal.issuer,
            actor_subject=principal.subject, action="nexus.parent_run.prepared",
            target_type="nexus_parent_agent_run", target_id=run["run_id"],
            outcome="success", request_id=uuid4().hex,
            metadata={"project_id": project_id, "task_id": task_id,
                      "conversation_id": payload.conversation_id},
        )
    except HTTPException:
        raise
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "PARENT_AGENT_RUN_UNAVAILABLE"}) from exc
    return {
        "run_id": run["run_id"], "task_id": task_id,
        "conversation_id": payload.conversation_id,
        "status": run["status"], "expires_at": run["expires_at"].isoformat(),
        "mcp_grants": "not_granted",
    }


@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tasks/{{task_id}}/agent-runs/{{run_id}}/mcp-tools",
    tags=["nexus"],
)
async def list_parent_run_mcp_tools(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    run_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Return the deployment-owned MCP catalogue to the project owner for one prepared run."""
    project = await _authorize_project(request, organization_id, project_id, principal)
    _require_current_owner(project, principal)
    runs = getattr(request.app.state, "nexus_parent_run_store", None)
    gateway = getattr(request.app.state, "nexus_mcp_gateway", None)
    if runs is None or gateway is None:
        raise HTTPException(status_code=503, detail={"code": "PARENT_MCP_UNAVAILABLE"})
    run = await runs.get_for_owner(
        organization_id=organization_id, project_id=project_id, task_id=task_id,
        run_id=run_id, actor_issuer=principal.issuer, actor_subject=principal.subject,
    )
    if not _parent_run_is_grantable(run):
        raise HTTPException(status_code=404, detail={"code": "PARENT_AGENT_RUN_NOT_FOUND"})
    try:
        catalogue = await run_in_threadpool(gateway.catalogue)
    except McpGatewayError as exc:
        raise HTTPException(status_code=503, detail={"code": "MCP_CATALOGUE_UNAVAILABLE"}) from exc
    return {"run_id": run_id, "tools": catalogue[:128]}


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tasks/{{task_id}}/agent-runs/{{run_id}}/mcp-grants",
    status_code=201, tags=["nexus"],
)
async def grant_parent_run_mcp_tool(
    payload: SpecialistMcpGrantRequest, request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    run_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Grant one exact read-only MCP tool to one prepared parent-agent run."""
    project = await _authorize_project(request, organization_id, project_id, principal)
    _require_current_owner(project, principal)
    runs = getattr(request.app.state, "nexus_parent_run_store", None)
    grant_store = getattr(request.app.state, "nexus_parent_mcp_grant_store", None)
    gateway = getattr(request.app.state, "nexus_mcp_gateway", None)
    client = getattr(request.app.state, "mongo_client", None)
    audit = getattr(request.app.state, "audit_event_store", None)
    if any(item is None for item in (runs, grant_store, gateway, client, audit)):
        raise HTTPException(status_code=503, detail={"code": "PARENT_MCP_UNAVAILABLE"})
    run = await runs.get_for_owner(
        organization_id=organization_id, project_id=project_id, task_id=task_id,
        run_id=run_id, actor_issuer=principal.issuer, actor_subject=principal.subject,
    )
    if run is None or run.get("status") != "prepared":
        raise HTTPException(status_code=409, detail={"code": "PARENT_AGENT_RUN_NOT_GRANTABLE"})
    try:
        catalogue = await run_in_threadpool(gateway.catalogue)
        selected = next((item for item in catalogue if
            item["server_id"] == payload.server_id
            and item["tool_name"] == payload.tool_name
            and item["schema_sha256"] == payload.schema_sha256), None)
        if selected is None:
            raise HTTPException(status_code=409, detail={"code": "MCP_TOOL_SCHEMA_NOT_CURRENT"})
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=payload.expires_in_seconds)
        async with client.start_session() as session, await session.start_transaction():
            grant = await grant_store.grant(
                organization_id=organization_id, project_id=project_id,
                parent_task_id=task_id, parent_run_id=run_id,
                actor_issuer=principal.issuer, actor_subject=principal.subject,
                server_id=payload.server_id, tool_name=payload.tool_name,
                schema_sha256=payload.schema_sha256,
                granted_by_issuer=principal.issuer, granted_by_subject=principal.subject,
                expires_at=expires_at, max_calls=payload.max_calls, session=session,
            )
            await audit.append(
                organization_id=organization_id, actor_issuer=principal.issuer,
                actor_subject=principal.subject, action="nexus.parent_mcp.grant.created",
                target_type="nexus_parent_agent_run", target_id=run_id,
                outcome="success", request_id=uuid4().hex,
                metadata={"project_id": project_id, "task_id": task_id,
                          "grant_id": grant["grant_id"], "server_id": payload.server_id,
                          "tool_name": payload.tool_name, "schema_sha256": payload.schema_sha256,
                          "expires_at": expires_at.isoformat(), "max_calls": payload.max_calls},
                session=session,
            )
    except HTTPException:
        raise
    except McpGatewayError as exc:
        raise HTTPException(status_code=503, detail={"code": "MCP_CATALOGUE_UNAVAILABLE"}) from exc
    except (ParentMcpGrantError, ValueError) as exc:
        raise HTTPException(status_code=409, detail={"code": "MCP_GRANT_REJECTED"}) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "MCP_GRANT_STORE_UNAVAILABLE"}) from exc
    return {
        "grant_id": grant["grant_id"], "run_id": run_id,
        "server_id": payload.server_id, "tool_name": payload.tool_name,
        "schema_sha256": payload.schema_sha256, "expires_at": expires_at.isoformat(),
        "max_calls": payload.max_calls, "status": "active",
    }


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tasks/{{task_id}}/agent-runs/{{run_id}}/mcp-grants/{{grant_id}}/revoke",
    tags=["nexus"],
)
async def revoke_parent_run_mcp_tool(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    run_id: str = Path(min_length=1, max_length=128),
    grant_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Revoke one parent-run MCP grant; subsequent calls fail authorization."""
    project = await _authorize_project(request, organization_id, project_id, principal)
    _require_current_owner(project, principal)
    runs = getattr(request.app.state, "nexus_parent_run_store", None)
    grant_store = getattr(request.app.state, "nexus_parent_mcp_grant_store", None)
    client = getattr(request.app.state, "mongo_client", None)
    audit = getattr(request.app.state, "audit_event_store", None)
    if any(item is None for item in (runs, grant_store, client, audit)):
        raise HTTPException(status_code=503, detail={"code": "PARENT_MCP_UNAVAILABLE"})
    run = await runs.get_for_owner(
        organization_id=organization_id, project_id=project_id, task_id=task_id,
        run_id=run_id, actor_issuer=principal.issuer, actor_subject=principal.subject,
    )
    if run is None:
        raise HTTPException(status_code=404, detail={"code": "PARENT_AGENT_RUN_NOT_FOUND"})
    try:
        async with client.start_session() as session, await session.start_transaction():
            grant = await grant_store.revoke(
                organization_id=organization_id, project_id=project_id,
                parent_task_id=task_id, parent_run_id=run_id, grant_id=grant_id,
                revoked_by_issuer=principal.issuer, revoked_by_subject=principal.subject,
                session=session,
            )
            await audit.append(
                organization_id=organization_id, actor_issuer=principal.issuer,
                actor_subject=principal.subject, action="nexus.parent_mcp.grant.revoked",
                target_type="nexus_parent_agent_run", target_id=run_id,
                outcome="success", request_id=uuid4().hex,
                metadata={"project_id": project_id, "task_id": task_id,
                          "grant_id": grant_id, "server_id": grant["server_id"],
                          "tool_name": grant["tool_name"]}, session=session,
            )
    except ParentMcpGrantError as exc:
        raise HTTPException(status_code=409, detail={"code": "MCP_GRANT_NOT_ACTIVE"}) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "MCP_GRANT_STORE_UNAVAILABLE"}) from exc
    return {"grant_id": grant_id, "run_id": run_id, "status": "revoked"}


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tasks/{{task_id}}/agent-runs/{{run_id}}/cancel",
    tags=["nexus"],
)
async def cancel_prepared_parent_agent_run(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    run_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Discard a prepared parent run and revoke every grant bound to it."""
    project = await _authorize_project(request, organization_id, project_id, principal)
    _require_current_owner(project, principal)
    runs = getattr(request.app.state, "nexus_parent_run_store", None)
    grant_store = getattr(request.app.state, "nexus_parent_mcp_grant_store", None)
    client = getattr(request.app.state, "mongo_client", None)
    audit = getattr(request.app.state, "audit_event_store", None)
    if any(item is None for item in (runs, grant_store, client, audit)):
        raise HTTPException(status_code=503, detail={"code": "PARENT_AGENT_RUN_UNAVAILABLE"})
    run = await runs.get_for_owner(
        organization_id=organization_id, project_id=project_id, task_id=task_id,
        run_id=run_id, actor_issuer=principal.issuer, actor_subject=principal.subject,
    )
    if run is None:
        raise HTTPException(status_code=404, detail={"code": "PARENT_AGENT_RUN_NOT_FOUND"})
    try:
        async with client.start_session() as session, await session.start_transaction():
            cancelled = await runs.cancel(
                organization_id=organization_id, project_id=project_id,
                task_id=task_id, run_id=run_id,
                actor_issuer=principal.issuer, actor_subject=principal.subject,
                session=session,
            )
            revoked_count = await grant_store.revoke_all_for_run(
                organization_id=organization_id, project_id=project_id,
                parent_task_id=task_id, parent_run_id=run_id,
                revoked_by_issuer=principal.issuer, revoked_by_subject=principal.subject,
                session=session,
            )
            await audit.append(
                organization_id=organization_id, actor_issuer=principal.issuer,
                actor_subject=principal.subject, action="nexus.parent_run.cancelled",
                target_type="nexus_parent_agent_run", target_id=run_id,
                outcome="success", request_id=uuid4().hex,
                metadata={"project_id": project_id, "task_id": task_id,
                          "revoked_mcp_grants": revoked_count}, session=session,
            )
    except ParentAgentRunError as exc:
        raise HTTPException(status_code=409, detail={"code": "PARENT_AGENT_RUN_NOT_PREPARED"}) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "PARENT_AGENT_RUN_UNAVAILABLE"}) from exc
    return {"run_id": run_id, "status": cancelled["status"], "revoked_mcp_grants": revoked_count}
