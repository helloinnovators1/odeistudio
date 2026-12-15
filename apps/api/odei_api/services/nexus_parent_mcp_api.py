"""Authenticated project-owner controls for parent-agent MCP grants."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr
from pymongo.errors import PyMongoError
from starlette.concurrency import run_in_threadpool

from odei_api.config import get_settings
from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.mcp_gateway import McpGatewayError
from odei_api.services.mcp_grants import McpGrantError
from odei_api.services.nexus_parent_runs import ParentAgentRunError
from odei_api.services.nexus_tasks import _authorize_project

settings = get_settings()
router = APIRouter()
principal_dependency = Depends(get_current_principal)


class ParentRunMcpGrantRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    server_id: StrictStr = Field(min_length=1, max_length=16)
    tool_name: StrictStr = Field(min_length=1, max_length=64)
    schema_sha256: StrictStr = Field(min_length=64, max_length=64)
    expires_in_seconds: StrictInt = Field(default=3600, ge=60, le=28_800)
    max_calls: StrictInt = Field(default=100, ge=1, le=10_000)


def _require_owner(project: dict, principal: Principal) -> None:
    if project.get("owner_issuer") != principal.issuer or project.get("owner_subject") != principal.subject:
        raise HTTPException(status_code=403, detail={
            "code": "NEXUS_PARENT_MCP_OWNER_REQUIRED",
            "message": "Only the current project owner may manage parent-agent MCP grants.",
        })


async def _load_parent_run(request: Request, organization_id: str, project_id: str,
                           task_id: str, run_id: str, principal: Principal) -> dict:
    store = getattr(request.app.state, "nexus_parent_run_store", None)
    if store is None:
        raise HTTPException(status_code=503, detail={"code": "NEXUS_PARENT_RUN_STORE_UNAVAILABLE"})
    try:
        run = await store.get_for_owner(
            organization_id=organization_id, project_id=project_id, task_id=task_id,
            run_id=run_id, actor_issuer=principal.issuer, actor_subject=principal.subject,
        )
    except (ValueError, PyMongoError) as exc:
        raise HTTPException(status_code=503, detail={"code": "NEXUS_PARENT_RUN_STORE_UNAVAILABLE"}) from exc
    if run is None:
        raise HTTPException(status_code=404, detail={"code": "NEXUS_PARENT_RUN_NOT_FOUND"})
    if run.get("status") != "running":
        raise HTTPException(status_code=409, detail={"code": "NEXUS_PARENT_RUN_NOT_ACTIVE"})
    return run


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
    project = await _authorize_project(request, organization_id, project_id, principal)
    _require_owner(project, principal)
    await _load_parent_run(request, organization_id, project_id, task_id, run_id, principal)
    gateway = getattr(request.app.state, "nexus_mcp_gateway", None)
    if gateway is None:
        raise HTTPException(status_code=503, detail={"code": "MCP_GATEWAY_UNAVAILABLE"})
    try:
        tools = await run_in_threadpool(gateway.catalogue)
    except McpGatewayError as exc:
        raise HTTPException(status_code=503, detail={"code": "MCP_CATALOGUE_UNAVAILABLE"}) from exc
    return {"run_id": run_id, "tools": tools[:128]}


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tasks/{{task_id}}/agent-runs/{{run_id}}/mcp-grants",
    status_code=201, tags=["nexus"],
)
async def grant_parent_run_mcp_tool(
    payload: ParentRunMcpGrantRequest,
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    run_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    project = await _authorize_project(request, organization_id, project_id, principal)
    _require_owner(project, principal)
    await _load_parent_run(request, organization_id, project_id, task_id, run_id, principal)
    grant_store = getattr(request.app.state, "nexus_mcp_grant_store", None)
    gateway = getattr(request.app.state, "nexus_mcp_gateway", None)
    client = getattr(request.app.state, "mongo_client", None)
    audit = getattr(request.app.state, "audit_event_store", None)
    if any(value is None for value in (grant_store, gateway, client, audit)):
        raise HTTPException(status_code=503, detail={"code": "PARENT_MCP_GRANTS_UNAVAILABLE"})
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
            grant = await grant_store.grant_parent_run(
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
                    "server_id": payload.server_id, "tool_name": payload.tool_name,
                    "schema_sha256": payload.schema_sha256,
                    "expires_at": expires_at.isoformat(), "max_calls": payload.max_calls},
                session=session,
            )
    except HTTPException:
        raise
    except McpGatewayError as exc:
        raise HTTPException(status_code=503, detail={"code": "MCP_CATALOGUE_UNAVAILABLE"}) from exc
    except (McpGrantError, ValueError) as exc:
        raise HTTPException(status_code=409, detail={"code": "PARENT_MCP_GRANT_REJECTED"}) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "PARENT_MCP_GRANT_STORE_UNAVAILABLE"}) from exc
    return {"grant_id": grant["grant_id"], "run_id": run_id,
        "server_id": payload.server_id, "tool_name": payload.tool_name,
        "schema_sha256": payload.schema_sha256, "expires_at": expires_at.isoformat(),
        "max_calls": payload.max_calls, "status": "active"}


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
    project = await _authorize_project(request, organization_id, project_id, principal)
    _require_owner(project, principal)
    await _load_parent_run(request, organization_id, project_id, task_id, run_id, principal)
    grant_store = getattr(request.app.state, "nexus_mcp_grant_store", None)
    client = getattr(request.app.state, "mongo_client", None)
    audit = getattr(request.app.state, "audit_event_store", None)
    if any(value is None for value in (grant_store, client, audit)):
        raise HTTPException(status_code=503, detail={"code": "PARENT_MCP_GRANTS_UNAVAILABLE"})
    try:
        async with client.start_session() as session, await session.start_transaction():
            grant = await grant_store.revoke_parent_run(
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
    except McpGrantError as exc:
        raise HTTPException(status_code=409, detail={"code": "PARENT_MCP_GRANT_NOT_ACTIVE"}) from exc
    except (ValueError, PyMongoError) as exc:
        raise HTTPException(status_code=503, detail={"code": "PARENT_MCP_GRANT_STORE_UNAVAILABLE"}) from exc
    return {"grant_id": grant_id, "run_id": run_id, "status": "revoked"}
