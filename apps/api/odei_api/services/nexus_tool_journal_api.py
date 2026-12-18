"""Authenticated, metadata-only access to NEXUS tool execution journal records."""
from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Request

from odei_api.config import get_settings
from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.nexus_tasks import _authorize_project

settings = get_settings()
router = APIRouter()
principal_dependency = Depends(get_current_principal)
_ALLOWED_STATUSES = {
    "prepared", "dispatching", "succeeded", "failed", "reconciliation_required",
}


@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/tool-executions",
    tags=["nexus"],
)
async def list_nexus_tool_executions(
    request: Request,
    status: str = "all",
    limit: int = 100,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Return only non-sensitive journal metadata for the authenticated project owner."""
    if organization_id != organization_id.strip() or project_id != project_id.strip():
        raise HTTPException(status_code=422, detail={
            "code": "INVALID_RESOURCE_ID", "message": "Resource identifier is invalid.",
        })
    if status != "all" and status not in _ALLOWED_STATUSES:
        raise HTTPException(status_code=422, detail={
            "code": "INVALID_TOOL_JOURNAL_STATUS", "message": "Tool journal status is invalid.",
        })
    if isinstance(limit, bool) or not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail={
            "code": "INVALID_TOOL_JOURNAL_LIMIT", "message": "Tool journal limit must be between 1 and 100.",
        })
    await _authorize_project(request, organization_id, project_id, principal)
    journal = getattr(request.app.state, "nexus_tool_execution_journal", None)
    audit = getattr(request.app.state, "audit_event_store", None)
    if journal is None or audit is None:
        raise HTTPException(status_code=503, detail={
            "code": "NEXUS_TOOL_JOURNAL_UNAVAILABLE",
            "message": "Tool execution journal and audit storage are unavailable.",
        })
    try:
        items = await journal.list_for_owner(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            status=None if status == "all" else status, limit=limit,
        )
        await audit.append(
            organization_id=organization_id,
            actor_issuer=principal.issuer,
            actor_subject=principal.subject,
            action="nexus.tool_journal.list",
            target_type="nexus_tool_journal",
            target_id=f"{project_id}:{status}",
            outcome="success",
            request_id=uuid4().hex,
            metadata={"project_id": project_id, "status": status, "count": len(items)},
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail={
            "code": "NEXUS_TOOL_JOURNAL_UNAVAILABLE",
            "message": "Tool execution journal could not be listed and audited.",
        }) from exc
    return {"items": items}



@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/agent-runs",
    tags=["nexus"],
)
async def list_nexus_agent_runs(
    request: Request,
    status: str = "all",
    limit: int = 100,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """List resumable run IDs and safe checkpoint metadata for the authenticated owner."""
    if status not in {"all", "ready", "paused", "claimed"}:
        raise HTTPException(status_code=422, detail={
            "code": "INVALID_AGENT_RUN_STATUS", "message": "Agent run status is invalid.",
        })
    if isinstance(limit, bool) or not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail={
            "code": "INVALID_AGENT_RUN_LIMIT", "message": "Agent run limit must be between 1 and 100.",
        })
    await _authorize_project(request, organization_id, project_id, principal)
    store = getattr(request.app.state, "nexus_agent_checkpoint_store", None)
    audit = getattr(request.app.state, "audit_event_store", None)
    if store is None or audit is None:
        raise HTTPException(status_code=503, detail={
            "code": "NEXUS_CHECKPOINT_STORE_UNAVAILABLE",
            "message": "NEXUS checkpoint and audit storage are unavailable.",
        })
    try:
        items = await store.list_for_owner(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            status=None if status == "all" else status, limit=limit,
        )
        await audit.append(
            organization_id=organization_id,
            actor_issuer=principal.issuer,
            actor_subject=principal.subject,
            action="nexus.agent_runs.list",
            target_type="nexus_agent_runs",
            target_id=project_id,
            outcome="success",
            request_id=uuid4().hex,
            metadata={"project_id": project_id, "status": status, "count": len(items)},
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail={
            "code": "NEXUS_CHECKPOINT_STORE_UNAVAILABLE",
            "message": "NEXUS run metadata could not be listed and audited.",
        }) from exc
    return {"items": items}
