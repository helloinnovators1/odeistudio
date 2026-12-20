"""Project-authorized durable NEXUS task API.

Planning is cloud-model work requiring explicit consent. Approval records intent only;
it does not execute code, write files, or launch a command.
"""
from __future__ import annotations

import asyncio
import json
import logging
import queue
import threading
from typing import Any, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictStr
from pymongo.errors import PyMongoError
from starlette.concurrency import run_in_threadpool

from odei_api.config import get_settings
from odei_api.model_client import (
    ModelConfigurationError,
    get_openai_client,
    list_available_models,
    model_supports_images,
)
from odei_api.security.auth import Principal, get_current_principal, require_organization_membership
from odei_api.services.conversation_store import ConversationStoreError
from odei_api.services.execution_runs import ExecutionRunConflict
from odei_api.services.nexus_capabilities import NexusCapabilityDenied, NexusCapabilityPolicy
from odei_api.services.nexus_chat import NexusChatError, run_nexus_chat, stream_nexus_chat
from odei_api.services.nexus_image_messages import (
    NexusImageResolutionError,
    rehydrate_persisted_image_messages,
    resolve_clean_image_attachments,
)
from odei_api.services.planning import PlanningError, create_task_plan
from odei_api.services.project_access import require_project_access
from odei_api.services.tasks import (
    InvalidTaskTransition,
    TaskRecord,
    TaskStatus,
    identity_owner_key,
)

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter()
principal_dependency = Depends(get_current_principal)


class CreateProjectTaskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    task: str = Field(min_length=1, max_length=8_000)
    project_context: str = Field(default="", max_length=24_000)
    cloud_model_consent: StrictBool
    model_id: StrictStr | None = Field(default=None, min_length=1, max_length=64)


class NexusChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    messages: list[dict[str, StrictStr]] = Field(min_length=1, max_length=20)
    workspace_files: list[dict[str, StrictStr]] = Field(default_factory=list, max_length=5)
    attachment_ids: list[StrictStr] = Field(default_factory=list, max_length=8)
    cloud_model_consent: StrictBool
    model_id: StrictStr | None = Field(default=None, min_length=1, max_length=64)
    conversation_id: StrictStr | None = Field(default=None, min_length=1, max_length=128)
    mode: Literal["ask", "debug", "agent"] = "ask"
    execution_repair_task_id: StrictStr | None = Field(default=None, min_length=1, max_length=128)
    execution_repair_run_id: StrictStr | None = Field(default=None, min_length=1, max_length=128)
    execution_repair_consent: StrictBool = False
    resume_run_id: StrictStr | None = Field(default=None, min_length=1, max_length=128)
    resume_expected_version: int | None = Field(default=None, ge=1)


class NexusAgentResumeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    conversation_id: StrictStr = Field(min_length=1, max_length=128)
    expected_version: int = Field(ge=1)
    cloud_model_consent: StrictBool


async def _append_nexus_chat_audit(
    request: Request,
    principal: Principal,
    organization_id: str,
    project_id: str,
    *,
    outcome: str,
    message_count: int,
    file_count: int,
    model: str | None = None,
    tool_calls: int = 0,
    mode: str = "ask",
    action: str = "nexus.chat.request",
) -> None:
    """Audit NEXUS access without recording prompts, source text or model output."""
    store = getattr(request.app.state, "audit_event_store", None)
    if store is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "Audit storage is not available."},
        )
    metadata = {"message_count": message_count, "workspace_file_count": file_count, "mode": mode}
    if model:
        metadata["model"] = model
    if tool_calls:
        metadata["tool_call_count"] = tool_calls
    try:
        await store.append(
            organization_id=organization_id,
            actor_issuer=principal.issuer,
            actor_subject=principal.subject,
            action=action,
            target_type="project",
            target_id=project_id,
            outcome=outcome,
            request_id=uuid4().hex,
            metadata=metadata,
        )
    except Exception as exc:
        logger.error("NEXUS chat audit append failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=503,
            detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "Chat audit storage is temporarily unavailable."},
        ) from exc


class TaskTransitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_version: int = Field(ge=0)


async def _authorize_project(request: Request, organization_id: str, project_id: str, principal: Principal):
    database = getattr(request.app.state, "mongo_database", None)
    if database is None:
        raise HTTPException(status_code=503, detail={"code": "PROJECT_STORE_UNAVAILABLE", "message": "Project storage is not configured."})
    try:
        await require_organization_membership(
            database["organization_memberships"], principal=principal, organization_id=organization_id
        )
        return await require_project_access(
            database["projects"], database["project_memberships"],
            organization_id=organization_id, project_id=project_id,
            identity_issuer=principal.issuer, identity_subject=principal.subject,
        )
    except HTTPException as exc:
        if exc.status_code in (403, 404):
            audit = getattr(request.app.state, "audit_event_store", None)
            if audit is None:
                raise HTTPException(status_code=503, detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "Authorization audit storage is not available."}) from exc
            try:
                await audit.append(
                    organization_id=organization_id, actor_issuer=principal.issuer,
                    actor_subject=principal.subject, action="nexus.project.access",
                    target_type="project", target_id=project_id, outcome="denied",
                    request_id=uuid4().hex, metadata={"reason": "project_access_denied"},
                )
            except Exception as audit_error:
                raise HTTPException(status_code=503, detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "Authorization audit storage is temporarily unavailable."}) from audit_error
        raise


def _task_audit_event(
    principal: Principal, organization_id: str, task_id: str,
    action: str, metadata: dict | None = None, outcome: str = "success",
) -> dict:
    """Build a redacted, tenant-scoped event for the task-store transaction."""
    return {
        "organization_id": organization_id,
        "actor_issuer": principal.issuer,
        "actor_subject": principal.subject,
        "action": action,
        "target_type": "nexus_task",
        "target_id": task_id,
        "outcome": outcome,
        "request_id": uuid4().hex,
        "metadata": metadata or {},
    }



async def _append_task_audit_decision(
    request: Request, principal: Principal, organization_id: str, task_id: str,
    action: str, outcome: str, reason: str | None = None,
    metadata: dict | None = None,
) -> None:
    """Persist read/denial decisions before returning a response."""
    store = getattr(request.app.state, "audit_event_store", None)
    if store is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "Audit storage is not available."},
        )
    event_metadata = dict(metadata or {})
    if reason:
        event_metadata["reason"] = reason
    try:
        await store.append(**_task_audit_event(
            principal, organization_id, task_id, action,
            event_metadata, outcome=outcome,
        ))
    except Exception as exc:
        logger.error("NEXUS task decision audit append failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=503,
            detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "Audit storage is temporarily unavailable."},
        ) from exc


def _task_response(task: TaskRecord) -> dict:
    return {
        "task_id": task.id, "organization_id": task.organization_id,
        "project_id": task.project_id, "owner_id": task.owner_id,
        "goal": task.goal, "status": task.status.value, "plan": task.plan,
        "version": task.version,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "updated_at": task.updated_at.isoformat() if task.updated_at else None,
    }


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/tasks",
    tags=["nexus"],
)
async def create_project_task(
    payload: CreateProjectTaskRequest, request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Create an approval-ready task after org/project authorization and model consent."""
    if organization_id != organization_id.strip() or project_id != project_id.strip():
        raise HTTPException(status_code=422, detail={"code": "INVALID_RESOURCE_ID", "message": "Resource identifier is invalid."})
    if payload.cloud_model_consent is not True:
        raise HTTPException(status_code=400, detail={"code": "CLOUD_MODEL_CONSENT_REQUIRED", "message": "Explicit consent is required before sending task data to the cloud model."})
    try:
        await _authorize_project(request, organization_id, project_id, principal)
    except PyMongoError as exc:
        logger.warning("NEXUS project authorization lookup failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail={"code": "PROJECT_STORE_UNAVAILABLE", "message": "Project authorization storage is temporarily unavailable."}) from exc
    task_store = getattr(request.app.state, "task_store", None)
    if task_store is None:
        raise HTTPException(status_code=503, detail={"code": "TASK_STORE_UNAVAILABLE", "message": "NEXUS task storage is not configured."})
    task_id = uuid4().hex
    try:
        client, model = get_openai_client(payload.model_id)
        plan = await run_in_threadpool(
            create_task_plan, client, model=model, task=payload.task,
            project_context=payload.project_context, cloud_model_consent=True,
        )
        task = await task_store.create_planned(
            TaskRecord(
                id=task_id, organization_id=organization_id, project_id=project_id,
                owner_id=identity_owner_key(principal.issuer, principal.subject), goal=payload.task,
            ),
            plan=plan.text,
            audit_event=_task_audit_event(
                principal, organization_id, task_id, "nexus.task.create",
                {"project_id": project_id, "model": plan.model, "status": TaskStatus.AWAITING_APPROVAL.value},
            ),
        )
    except ModelConfigurationError as exc:
        raise HTTPException(status_code=503, detail={"code": "MODEL_NOT_CONFIGURED", "message": "The NEXUS model provider is not configured."}) from exc
    except (PlanningError, ValueError) as exc:
        raise HTTPException(status_code=502, detail={"code": "NEXUS_PLANNING_FAILED", "message": "NEXUS could not produce a usable plan."}) from exc
    except RuntimeError as exc:
        logger.error("NEXUS task transaction or audit store failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "Task and audit storage are temporarily unavailable."}) from exc
    except PyMongoError as exc:
        logger.warning("NEXUS planned task persistence failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail={"code": "TASK_STORE_UNAVAILABLE", "message": "NEXUS task storage is temporarily unavailable."}) from exc
    return _task_response(task)


async def _load_authorized_task(
    request: Request, organization_id: str, project_id: str, task_id: str,
    principal: Principal, *, audit_action: str = "nexus.task.read",
):
    project = await _authorize_project(request, organization_id, project_id, principal)
    store = getattr(request.app.state, "task_store", None)
    if store is None:
        raise HTTPException(status_code=503, detail={"code": "TASK_STORE_UNAVAILABLE", "message": "NEXUS task storage is not configured."})
    task = await store.get(organization_id=organization_id, task_id=task_id)
    if task is None or task.project_id != project_id:
        await _append_task_audit_decision(
            request, principal, organization_id, task_id, audit_action,
            "denied", reason="task_not_found_or_project_mismatch",
        )
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "Task was not found."})
    is_project_owner = project.get("owner_issuer") == principal.issuer and project.get("owner_subject") == principal.subject
    if task.owner_id != identity_owner_key(principal.issuer, principal.subject) and not is_project_owner:
        await _append_task_audit_decision(
            request, principal, organization_id, task_id, audit_action,
            "denied", reason="task_owner_required",
        )
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "Task was not found."})
    return project, store, task


@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/tasks/{{task_id}}",
    tags=["nexus"],
)
async def get_project_task(
    request: Request, organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    try:
        _, _, task = await _load_authorized_task(request, organization_id, project_id, task_id, principal)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "TASK_STORE_UNAVAILABLE", "message": "Task storage is temporarily unavailable."}) from exc
    await _append_task_audit_decision(
        request, principal, organization_id, task_id, "nexus.task.read",
        "success", metadata={"status": task.status.value},
    )
    return _task_response(task)


async def _transition_project_task(
    request: Request, organization_id: str, project_id: str, task_id: str,
    payload: TaskTransitionRequest, principal: Principal, next_status: TaskStatus,
) -> dict:
    action = "nexus.task.approve" if next_status is TaskStatus.APPROVED else "nexus.task.cancel"
    try:
        project, store, _task = await _load_authorized_task(
            request, organization_id, project_id, task_id, principal, audit_action=action,
        )
        is_project_owner = project.get("owner_issuer") == principal.issuer and project.get("owner_subject") == principal.subject
        if next_status is TaskStatus.APPROVED and not is_project_owner:
            await _append_task_audit_decision(
                request, principal, organization_id, task_id, action,
                "denied", reason="project_owner_approval_required",
            )
            raise HTTPException(status_code=403, detail={"code": "PROJECT_OWNER_APPROVAL_REQUIRED", "message": "Only the project owner can approve this task."})
        cancelled_with_run = False
        if next_status is TaskStatus.CANCELLED:
            run_store = getattr(request.app.state, "execution_run_store", None)
            database = getattr(request.app.state, "mongo_database", None)
            if run_store is not None and database is not None:
                active_run = await run_store.get_active_for_task(
                    organization_id=organization_id, project_id=project_id, task_id=task_id,
                )
                if active_run is not None:
                    try:
                        cancellation = await run_store.request_cancel(
                            organization_id=organization_id, run_id=active_run.id,
                            actor_id="authenticated-user",
                            audit_event={
                                "organization_id": organization_id,
                                "actor_issuer": principal.issuer,
                                "actor_subject": principal.subject,
                                "action": "nexus.execution.cancel",
                                "target_type": "nexus_execution_run",
                                "target_id": active_run.id,
                                "outcome": "success",
                                "request_id": uuid4().hex,
                                "metadata": {"source": "task_cancel"},
                            },
                            tasks=database["tasks"], task_events=database["task_events"],
                            task_audit_event=_task_audit_event(
                                principal, organization_id, task_id, "nexus.task.cancel",
                                {"version": payload.expected_version + 1, "source": "task_cancel"},
                            ),
                        )
                        cancelled_with_run = cancellation.status.value == "cancelled"
                    except ExecutionRunConflict:
                        latest_run = await run_store.get(
                            organization_id=organization_id, run_id=active_run.id,
                        )
                        if latest_run is not None and latest_run.status.value not in {
                            "completed", "failed", "cancelled", "expired",
                        } and not latest_run.cancel_requested:
                            raise
        if cancelled_with_run:
            updated = await store.get(organization_id=organization_id, task_id=task_id)
            if updated is None or updated.status is not TaskStatus.CANCELLED:
                raise RuntimeError("Queued execution was cancelled but task state could not be confirmed")
        else:
            updated = await store.transition(
                organization_id=organization_id, task_id=task_id,
                next_status=next_status, expected_version=payload.expected_version,
                actor_id=identity_owner_key(principal.issuer, principal.subject),
                audit_event=_task_audit_event(
                    principal, organization_id, task_id,
                    "nexus.task.approve" if next_status is TaskStatus.APPROVED else "nexus.task.cancel",
                    {"version": payload.expected_version + 1},
                ),
            )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "Task was not found."}) from exc
    except (InvalidTaskTransition, ExecutionRunConflict) as exc:
        raise HTTPException(status_code=409, detail={"code": "TASK_VERSION_OR_STATE_CONFLICT", "message": "Task or execution state changed; reload before retrying."}) from exc
    except RuntimeError as exc:
        logger.error("NEXUS task transaction or audit store failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail={"code": "AUDIT_STORE_UNAVAILABLE", "message": "Task and audit storage are temporarily unavailable."}) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "TASK_STORE_UNAVAILABLE", "message": "Task storage is temporarily unavailable."}) from exc
    return _task_response(updated)


@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/tasks/{{task_id}}/events",
    tags=["nexus"],
)
async def list_project_task_events(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    after_version: int = Query(default=-1, ge=-1),
    limit: int = Query(default=50, ge=1, le=100),
    principal: Principal = principal_dependency,
) -> dict:
    """Read ordered task lifecycle events with a reconnectable version cursor."""
    try:
        _, store, _ = await _load_authorized_task(
            request, organization_id, project_id, task_id, principal,
            audit_action="nexus.task.events.read",
        )
        rows, has_more = await store.list_events(
            organization_id=organization_id, task_id=task_id,
            after_version=after_version, limit=limit,
        )
    except PyMongoError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "TASK_STORE_UNAVAILABLE", "message": "Task event storage is temporarily unavailable."},
        ) from exc
    events = [{
        "event_id": row["event_id"],
        "type": row["type"],
        "version": row["version"],
        "from_status": row.get("from_status"),
        "to_status": row.get("to_status", row.get("status")),
        "occurred_at": row["occurred_at"].isoformat(),
    } for row in rows]
    next_cursor = events[-1]["version"] if events else after_version
    await _append_task_audit_decision(
        request, principal, organization_id, task_id, "nexus.task.events.read",
        "success", metadata={
            "after_version": after_version, "limit": limit,
            "returned_count": len(events), "has_more": has_more,
        },
    )
    return {"events": events, "has_more": has_more, "next_after_version": next_cursor}


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/tasks/{{task_id}}/approve",
    tags=["nexus"],
)
async def approve_project_task(
    payload: TaskTransitionRequest, request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Record human approval. Execution remains a separate, not-yet-enabled operation."""
    return await _transition_project_task(request, organization_id, project_id, task_id, payload, principal, TaskStatus.APPROVED)


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/tasks/{{task_id}}/cancel",
    tags=["nexus"],
)
async def cancel_project_task(
    payload: TaskTransitionRequest, request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    task_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Cancel an uncompleted task with optimistic concurrency control."""
    return await _transition_project_task(request, organization_id, project_id, task_id, payload, principal, TaskStatus.CANCELLED)



@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/models",
    tags=["nexus"],
)
async def list_project_nexus_models(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """List only server-configured NEXUS models after project authorization."""
    if organization_id != organization_id.strip() or project_id != project_id.strip():
        raise HTTPException(
            status_code=422,
            detail={"code": "INVALID_RESOURCE_ID", "message": "Resource identifier is invalid."},
        )
    try:
        await _authorize_project(request, organization_id, project_id, principal)
        models = list_available_models()
    except PyMongoError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "PROJECT_STORE_UNAVAILABLE", "message": "Project authorization storage is temporarily unavailable."},
        ) from exc
    except ModelConfigurationError as exc:
        logger.error("NEXUS model catalog is invalid: %s", type(exc).__name__)
        raise HTTPException(
            status_code=503,
            detail={"code": "MODEL_CATALOG_UNAVAILABLE", "message": "The NEXUS model catalog is not configured correctly."},
        ) from exc
    await _append_nexus_chat_audit(
        request, principal, organization_id, project_id,
        outcome="success", message_count=0, file_count=0, mode="ask",
        action="nexus.model_catalog.read",
    )
    return {
        "models": models,
        "default_model_id": next((item["id"] for item in models if item["is_default"]), None),
    }


async def _close_nexus_chat_stream(client: Any, worker: asyncio.Task) -> None:
    """Close the per-request HTTP client so an aborted stream releases its worker thread."""
    close = getattr(client, "close", None)
    if callable(close):
        try:
            await asyncio.to_thread(close)
        except Exception:  # noqa: BLE001 - cleanup must not mask the stream outcome
            logger.warning("NEXUS chat client close failed")
    if not worker.done():
        try:
            await asyncio.wait_for(asyncio.shield(worker), timeout=3)
        except asyncio.TimeoutError:
            worker.cancel()
            logger.warning("NEXUS provider stream did not stop within the cancellation grace period")

@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/usage",
    tags=["nexus"],
)
async def get_project_nexus_usage(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Return durable provider-reported token totals for this exact project owner."""
    if organization_id != organization_id.strip() or project_id != project_id.strip():
        raise HTTPException(status_code=422, detail={
            "code": "INVALID_RESOURCE_ID",
            "message": "Resource identifier is invalid.",
        })
    try:
        await _authorize_project(request, organization_id, project_id, principal)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "PROJECT_STORE_UNAVAILABLE",
            "message": "Project authorization is temporarily unavailable.",
        }) from exc
    usage_store = getattr(request.app.state, "nexus_usage_store", None)
    if usage_store is None:
        raise HTTPException(status_code=503, detail={
            "code": "USAGE_STORE_UNAVAILABLE",
            "message": "NEXUS usage metering storage is not configured.",
        })
    try:
        totals = await usage_store.totals_for_owner(
            organization_id=organization_id,
            project_id=project_id,
            owner_issuer=principal.issuer,
            owner_subject=principal.subject,
        )
    except Exception as exc:
        logger.error("NEXUS usage totals read failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=503, detail={
            "code": "USAGE_STORE_UNAVAILABLE",
            "message": "NEXUS could not read durable usage totals.",
        }) from exc
    await _append_nexus_chat_audit(
        request, principal, organization_id, project_id,
        outcome="success", message_count=0, file_count=0, mode="ask",
        action="nexus.usage.read",
    )
    return {"source": "provider_response_ledger", **totals}


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/chat/stream",
    tags=["nexus"],
)

async def nexus_project_chat_stream(
    payload: NexusChatRequest,
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
):
    """Stream redacted model deltas over SSE and persist the completed assistant turn."""
    if organization_id != organization_id.strip() or project_id != project_id.strip():
        raise HTTPException(status_code=422, detail={"code": "INVALID_RESOURCE_ID", "message": "Resource identifier is invalid."})
    try:
        NexusCapabilityPolicy.require(payload.mode, "chat.read" if payload.mode == "ask" else "chat.debug")
    except NexusCapabilityDenied as exc:
        raise HTTPException(status_code=403, detail={"code": "NEXUS_MODE_FORBIDDEN", "message": "This endpoint permits only Ask or Debug mode."}) from exc
    if payload.cloud_model_consent is not True:
        raise HTTPException(status_code=400, detail={"code": "CLOUD_MODEL_CONSENT_REQUIRED", "message": "Explicit consent is required before sending chat or workspace data to the cloud model."})
    if payload.conversation_id is None:
        raise HTTPException(status_code=400, detail={"code": "CONVERSATION_REQUIRED", "message": "Streaming chat requires a saved conversation."})
    try:
        await _authorize_project(request, organization_id, project_id, principal)
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "PROJECT_STORE_UNAVAILABLE", "message": "Project authorization storage is temporarily unavailable."}) from exc
    if not payload.messages or payload.messages[-1].get("role") != "user":
        raise HTTPException(status_code=422, detail={"code": "INVALID_CHAT_HISTORY", "message": "The final conversation message must be from the user."})
    conversation_store = getattr(request.app.state, "conversation_store", None)
    if conversation_store is None:
        raise HTTPException(status_code=503, detail={"code": "CONVERSATION_STORE_UNAVAILABLE", "message": "NEXUS conversation storage is not configured."})
    try:
        conversation = await conversation_store.get_for_owner(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            conversation_id=payload.conversation_id,
        )
        if conversation is None:
            raise HTTPException(status_code=404, detail={"code": "CONVERSATION_NOT_FOUND", "message": "Conversation was not found."})
        prior_history_has_images = any(
            bool(item.get("content_blocks"))
            for item in conversation.get("messages", [])[-18:]
        )
        if prior_history_has_images and not payload.attachment_ids:
            try:
                if not model_supports_images(payload.model_id):
                    raise HTTPException(status_code=422, detail={
                        "code": "MODEL_IMAGE_INPUT_UNSUPPORTED",
                        "message": "The selected NEXUS model is not configured for image input.",
                    })
            except ModelConfigurationError as exc:
                raise HTTPException(status_code=503, detail={
                    "code": "MODEL_NOT_CONFIGURED",
                    "message": "The NEXUS model provider is not configured.",
                }) from exc
        resolved_images = None
        if payload.attachment_ids:
            try:
                if not model_supports_images(payload.model_id):
                    raise HTTPException(status_code=422, detail={
                        "code": "MODEL_IMAGE_INPUT_UNSUPPORTED",
                        "message": "The selected NEXUS model is not configured for image input.",
                    })
            except ModelConfigurationError as exc:
                raise HTTPException(status_code=503, detail={
                    "code": "MODEL_NOT_CONFIGURED",
                    "message": "The NEXUS model provider is not configured.",
                }) from exc
            attachment_store = getattr(request.app.state, "nexus_attachment_store", None)
            if attachment_store is None:
                raise HTTPException(status_code=503, detail={
                    "code": "ATTACHMENT_STORE_UNAVAILABLE",
                    "message": "NEXUS image storage is not configured.",
                })
            try:
                resolved_images = await resolve_clean_image_attachments(
                    attachment_store, list(payload.attachment_ids),
                    organization_id=organization_id, project_id=project_id,
                    conversation_id=payload.conversation_id,
                    owner_issuer=principal.issuer, owner_subject=principal.subject,
                )
            except NexusImageResolutionError as exc:
                raise HTTPException(status_code=422, detail={
                    "code": "IMAGE_NOT_READY",
                    "message": str(exc),
                }) from exc
        persisted_user = await conversation_store.append(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            conversation_id=payload.conversation_id, role="user",
            content=payload.messages[-1]["content"], mode=payload.mode,
            content_blocks=resolved_images.content_blocks if resolved_images else None,
            expected_version=conversation["version"],
        )
        if persisted_user is None:
            raise HTTPException(status_code=409, detail={"code": "CONVERSATION_VERSION_CONFLICT", "message": "Conversation changed. Reload its history before sending another message."})
    except ConversationStoreError as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "INVALID_CONVERSATION_MESSAGE", "message": str(exc)},
        ) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={"code": "CONVERSATION_STORE_UNAVAILABLE", "message": "NEXUS conversation storage is temporarily unavailable."}) from exc

    persisted_history = persisted_user["messages"][-19:]
    model_messages = [
        {"role": item["role"], "content": item["content"]}
        for item in persisted_history
    ]
    images_by_message: dict[int, list[dict[str, str]]] = {}
    if any(item.get("content_blocks") for item in persisted_history):
        attachment_store = getattr(request.app.state, "nexus_attachment_store", None)
        try:
            images_by_message = await rehydrate_persisted_image_messages(
                persisted_history, attachment_store,
                organization_id=organization_id,
                project_id=project_id,
                conversation_id=payload.conversation_id,
                owner_issuer=principal.issuer,
                owner_subject=principal.subject,
            )
        except NexusImageResolutionError as exc:
            raise HTTPException(status_code=422, detail={
                "code": "IMAGE_NOT_READY",
                "message": str(exc),
            }) from exc
    await _append_nexus_chat_audit(
        request, principal, organization_id, project_id,
        outcome="started", message_count=len(model_messages),
        file_count=len(payload.workspace_files), mode=payload.mode,
    )
    try:
        client, model = get_openai_client(payload.model_id)
    except ModelConfigurationError as exc:
        await _append_nexus_chat_audit(
            request, principal, organization_id, project_id,
            outcome="failure", message_count=len(model_messages),
            file_count=len(payload.workspace_files), mode=payload.mode,
        )
        raise HTTPException(status_code=503, detail={"code": "MODEL_NOT_CONFIGURED", "message": "The NEXUS model provider is not configured."}) from exc

    events: queue.Queue[tuple[str, Any]] = queue.Queue(maxsize=16)
    usage_request_id = persisted_user["messages"][-1]["message_id"]
    cancelled = threading.Event()

    def publish(kind: str, value: Any = None) -> bool:
        while not cancelled.is_set():
            try:
                events.put((kind, value), timeout=0.25)
                return True
            except queue.Full:
                continue
        return False

    def provider_worker() -> None:
        try:
            for delta in stream_nexus_chat(
                client, model=model, messages=model_messages,
                workspace_files=payload.workspace_files, mode=payload.mode,
                images_by_message=images_by_message or None,
                on_usage=lambda usage: publish("usage", usage),
            ):
                if not publish("delta", delta):
                    return
            publish("complete")
        except Exception:  # noqa: BLE001 - provider SDK failures must become safe SSE errors
            publish("error", "NEXUS could not complete the streamed response.")

    def encode_event(name: str, data: dict) -> bytes:
        return (
            f"event: {name}\n"
            f"data: {json.dumps(data, ensure_ascii=False, separators=(',', ':'))}\n\n"
        ).encode()

    async def event_stream():
        worker = asyncio.create_task(asyncio.to_thread(provider_worker))
        answer_parts: list[str] = []
        usage_result: dict[str, int] | None = None
        usage_persisted = False
        loop = asyncio.get_running_loop()
        last_heartbeat = loop.time()
        try:
            yield encode_event("status", {"status": "generating"})
            while True:
                try:
                    kind, value = await asyncio.to_thread(events.get, True, 0.5)
                except queue.Empty:
                    if cancelled.is_set():
                        return
                    if loop.time() - last_heartbeat >= 15:
                        last_heartbeat = loop.time()
                        yield b": keep-alive\n\n"
                    continue
                if kind == "delta" and value is not None:
                    answer_parts.append(value)
                    yield encode_event("delta", {"delta": value})
                elif kind == "usage" and isinstance(value, dict):
                    usage_result = value
                elif kind == "error":
                    if usage_result is not None:
                        try:
                            usage_store = getattr(request.app.state, "nexus_usage_store", None)
                            if usage_store is None:
                                raise RuntimeError("Durable NEXUS usage storage is unavailable")
                            await usage_store.record_provider_usage(
                                request_id=usage_request_id,
                                organization_id=organization_id,
                                project_id=project_id,
                                owner_issuer=principal.issuer,
                                owner_subject=principal.subject,
                                conversation_id=payload.conversation_id,
                                model=model,
                                input_tokens=usage_result["input_tokens"],
                                output_tokens=usage_result["output_tokens"],
                                total_tokens=usage_result["total_tokens"],
                            )
                            usage_persisted = True
                        except Exception as usage_error:  # noqa: BLE001 - usage failure must not mask stream termination
                            logger.error("NEXUS interrupted-stream usage persistence failed (%s)", type(usage_error).__name__)
                    await _append_nexus_chat_audit(
                        request, principal, organization_id, project_id,
                        outcome="failure", message_count=len(model_messages),
                        file_count=len(payload.workspace_files), mode=payload.mode,
                    )
                    yield encode_event("error", {"message": value or "NEXUS streaming failed."})
                    return
                elif kind == "complete":
                    break
            await worker
            answer = "".join(answer_parts)
            try:
                if usage_result is not None:
                    usage_store = getattr(request.app.state, "nexus_usage_store", None)
                    if usage_store is None:
                        raise RuntimeError("Durable NEXUS usage storage is unavailable")
                    await usage_store.record_provider_usage(
                        request_id=usage_request_id,
                        organization_id=organization_id,
                        project_id=project_id,
                        owner_issuer=principal.issuer,
                        owner_subject=principal.subject,
                        conversation_id=payload.conversation_id,
                        model=model,
                        input_tokens=usage_result["input_tokens"],
                        output_tokens=usage_result["output_tokens"],
                        total_tokens=usage_result["total_tokens"],
                    )
                    usage_persisted = True
                saved = await conversation_store.append(
                    organization_id=organization_id, project_id=project_id,
                    owner_issuer=principal.issuer, owner_subject=principal.subject,
                    conversation_id=payload.conversation_id, role="assistant",
                    content=answer, mode=payload.mode, expected_version=persisted_user["version"],
                )
                if saved is None:
                    raise RuntimeError("Conversation version changed during streamed generation")
                await _append_nexus_chat_audit(
                    request, principal, organization_id, project_id,
                    outcome="success", message_count=len(model_messages),
                    file_count=len(payload.workspace_files), mode=payload.mode, model=model,
                )
            except Exception:  # noqa: BLE001 - persist/audit failures must not leak through SSE
                try:
                    await _append_nexus_chat_audit(
                        request, principal, organization_id, project_id,
                        outcome="failure", message_count=len(model_messages),
                        file_count=len(payload.workspace_files), mode=payload.mode,
                    )
                except HTTPException:
                    logger.warning("NEXUS stream completion audit could not be written")
                yield encode_event("error", {"message": "NEXUS could not save the completed response. Reload conversation history."})
                return
            yield encode_event("done", {
                "model": model,
                "conversation_id": payload.conversation_id,
                "conversation_persisted": True,
                "read_only": True,
                "tools_executed": 0,
                "usage_persisted": usage_persisted,
                **({"usage": usage_result} if usage_result is not None else {}),
            })
        except asyncio.CancelledError:
            cancelled.set()
            await _append_nexus_chat_audit(
                request, principal, organization_id, project_id,
                outcome="failure", message_count=len(model_messages),
                file_count=len(payload.workspace_files), mode=payload.mode,
            )
            raise
        finally:
            cancelled.set()
            await _close_nexus_chat_stream(client, worker)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-store",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )

@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/chat",
    tags=["nexus"],
)
async def nexus_project_chat(
    payload: NexusChatRequest,
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Authenticated, project-authorized, read-only NEXUS chat.

    When a conversation ID is supplied, the server reloads its owner-scoped
    history and persists the user and assistant turns. The legacy no-ID request
    remains stateless. Selected file excerpts require explicit cloud consent.
    No tools, filesystem writes or command execution are enabled.
    """
    if organization_id != organization_id.strip() or project_id != project_id.strip():
        raise HTTPException(
            status_code=422,
            detail={"code": "INVALID_RESOURCE_ID", "message": "Resource identifier is invalid."},
        )
    try:
        NexusCapabilityPolicy.require(payload.mode, "chat.read" if payload.mode == "ask" else "chat.debug")
    except NexusCapabilityDenied as exc:
        raise HTTPException(status_code=403, detail={"code": "NEXUS_MODE_FORBIDDEN", "message": "This endpoint permits only Ask or Debug mode."}) from exc
    if payload.cloud_model_consent is not True:
        raise HTTPException(
            status_code=400,
            detail={"code": "CLOUD_MODEL_CONSENT_REQUIRED", "message": "Explicit consent is required before sending chat or workspace data to the cloud model."},
        )
    try:
        await _authorize_project(request, organization_id, project_id, principal)
    except PyMongoError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "PROJECT_STORE_UNAVAILABLE", "message": "Project authorization storage is temporarily unavailable."},
        ) from exc

    if not payload.messages or payload.messages[-1].get("role") != "user":
        raise HTTPException(
            status_code=422,
            detail={"code": "INVALID_CHAT_HISTORY", "message": "The final conversation message must be from the user."},
        )
    await _append_nexus_chat_audit(
        request, principal, organization_id, project_id,
        outcome="started", message_count=len(payload.messages),
        file_count=len(payload.workspace_files), mode=payload.mode,
    )
    model_messages = payload.messages
    persisted_user_message = None
    resolved_images = None
    images_by_message: dict[int, list[dict[str, str]]] = {}
    if payload.attachment_ids and payload.conversation_id is None:
        raise HTTPException(status_code=400, detail={
            "code": "CONVERSATION_REQUIRED",
            "message": "Image input requires a saved conversation.",
        })
    conversation_store = getattr(request.app.state, "conversation_store", None)
    if payload.conversation_id is not None:
        if conversation_store is None:
            raise HTTPException(status_code=503, detail={"code": "CONVERSATION_STORE_UNAVAILABLE", "message": "NEXUS conversation storage is not configured."})
        try:
            conversation = await conversation_store.get_for_owner(
                organization_id=organization_id, project_id=project_id,
                owner_issuer=principal.issuer, owner_subject=principal.subject,
                conversation_id=payload.conversation_id,
            )
            if conversation is None:
                raise HTTPException(status_code=404, detail={"code": "CONVERSATION_NOT_FOUND", "message": "Conversation was not found."})
            history_contains_images = bool(payload.attachment_ids) or any(
                bool(item.get("content_blocks"))
                for item in conversation.get("messages", [])[-19:]
            )
            if history_contains_images:
                try:
                    if not model_supports_images(payload.model_id):
                        raise HTTPException(status_code=422, detail={
                            "code": "MODEL_IMAGE_INPUT_UNSUPPORTED",
                            "message": "The selected NEXUS model is not configured for image input.",
                        })
                except ModelConfigurationError as exc:
                    raise HTTPException(status_code=503, detail={
                        "code": "MODEL_NOT_CONFIGURED",
                        "message": "The NEXUS model provider is not configured.",
                    }) from exc
            if payload.attachment_ids:
                attachment_store = getattr(request.app.state, "nexus_attachment_store", None)
                if attachment_store is None:
                    raise HTTPException(status_code=503, detail={
                        "code": "ATTACHMENT_STORE_UNAVAILABLE",
                        "message": "NEXUS image storage is not configured.",
                    })
                try:
                    resolved_images = await resolve_clean_image_attachments(
                        attachment_store, list(payload.attachment_ids),
                        organization_id=organization_id, project_id=project_id,
                        conversation_id=payload.conversation_id,
                        owner_issuer=principal.issuer, owner_subject=principal.subject,
                    )
                except NexusImageResolutionError as exc:
                    raise HTTPException(status_code=422, detail={
                        "code": "IMAGE_NOT_READY", "message": str(exc),
                    }) from exc
            persisted_user_message = await conversation_store.append(
                organization_id=organization_id, project_id=project_id,
                owner_issuer=principal.issuer, owner_subject=principal.subject,
                conversation_id=payload.conversation_id, role="user",
                content=payload.messages[-1]["content"], mode=payload.mode,
                content_blocks=resolved_images.content_blocks if resolved_images else None,
                expected_version=conversation["version"],
            )
            if persisted_user_message is None:
                raise HTTPException(status_code=409, detail={"code": "CONVERSATION_VERSION_CONFLICT", "message": "Conversation changed. Reload its history before sending another message."})
            persisted_history = persisted_user_message["messages"][-19:]
            model_messages = [
                {"role": item["role"], "content": item["content"]}
                for item in persisted_history
            ]
            images_by_message: dict[int, list[dict[str, str]]] = {}
            if any(item.get("content_blocks") for item in persisted_history):
                attachment_store = getattr(request.app.state, "nexus_attachment_store", None)
                try:
                    images_by_message = await rehydrate_persisted_image_messages(
                        persisted_history, attachment_store,
                        organization_id=organization_id,
                        project_id=project_id,
                        conversation_id=payload.conversation_id,
                        owner_issuer=principal.issuer,
                        owner_subject=principal.subject,
                    )
                except NexusImageResolutionError as exc:
                    raise HTTPException(status_code=422, detail={
                        "code": "IMAGE_NOT_READY", "message": str(exc),
                    }) from exc
        except ConversationStoreError as exc:
            raise HTTPException(
                status_code=422,
                detail={"code": "INVALID_CONVERSATION_MESSAGE", "message": str(exc)},
            ) from exc
        except PyMongoError as exc:
            raise HTTPException(status_code=503, detail={"code": "CONVERSATION_STORE_UNAVAILABLE", "message": "NEXUS conversation storage is temporarily unavailable."}) from exc
    try:
        client, model = get_openai_client(payload.model_id)
        result = await run_in_threadpool(
            run_nexus_chat,
            client,
            model=model,
            messages=model_messages,
            workspace_files=payload.workspace_files,
            mode=payload.mode,
            images_by_message=images_by_message or None,
        )
    except ModelConfigurationError as exc:
        await _append_nexus_chat_audit(
            request, principal, organization_id, project_id,
            outcome="failure", message_count=len(payload.messages),
            file_count=len(payload.workspace_files), mode=payload.mode,
        )
        raise HTTPException(
            status_code=503,
            detail={"code": "MODEL_NOT_CONFIGURED", "message": "The NEXUS model provider is not configured."},
        ) from exc
    except NexusChatError as exc:
        await _append_nexus_chat_audit(
            request, principal, organization_id, project_id,
            outcome="failure", message_count=len(payload.messages),
            file_count=len(payload.workspace_files), mode=payload.mode,
        )
        raise HTTPException(
            status_code=422,
            detail={"code": "INVALID_CHAT_REQUEST", "message": str(exc)},
        ) from exc
    except Exception as exc:
        logger.warning("NEXUS chat provider failed: %s", type(exc).__name__)
        await _append_nexus_chat_audit(
            request, principal, organization_id, project_id,
            outcome="failure", message_count=len(payload.messages),
            file_count=len(payload.workspace_files), mode=payload.mode,
        )
        raise HTTPException(
            status_code=502,
            detail={"code": "NEXUS_CHAT_UNAVAILABLE", "message": "NEXUS chat is temporarily unavailable."},
        ) from exc

    provider_usage = getattr(result, "usage", None)
    if provider_usage is not None:
        usage_store = getattr(request.app.state, "nexus_usage_store", None)
        if usage_store is None:
            raise HTTPException(status_code=503, detail={
                "code": "USAGE_STORE_UNAVAILABLE",
                "message": "NEXUS usage metering storage is not configured.",
            })
        try:
            await usage_store.record_provider_usage(
                request_id=(
                    persisted_user_message["messages"][-1]["message_id"]
                    if persisted_user_message is not None
                    else uuid4().hex
                ),
                organization_id=organization_id,
                project_id=project_id,
                owner_issuer=principal.issuer,
                owner_subject=principal.subject,
                conversation_id=payload.conversation_id or "stateless",
                model=result.model,
                input_tokens=provider_usage["input_tokens"],
                output_tokens=provider_usage["output_tokens"],
                total_tokens=provider_usage["total_tokens"],
            )
        except Exception as exc:
            logger.error("NEXUS provider usage persistence failed (%s)", type(exc).__name__)
            raise HTTPException(status_code=503, detail={
                "code": "USAGE_STORE_UNAVAILABLE",
                "message": "NEXUS could not persist provider usage evidence.",
            }) from exc

    if payload.conversation_id is not None and persisted_user_message is not None:
        try:
            saved = await conversation_store.append(
                organization_id=organization_id, project_id=project_id,
                owner_issuer=principal.issuer, owner_subject=principal.subject,
                conversation_id=payload.conversation_id, role="assistant",
                content=result.answer, mode=payload.mode, expected_version=persisted_user_message["version"],
            )
            if saved is None:
                raise HTTPException(status_code=409, detail={"code": "CONVERSATION_VERSION_CONFLICT", "message": "The conversation changed while NEXUS was responding. Reload history before continuing."})
        except ConversationStoreError as exc:
            raise HTTPException(
                status_code=422,
                detail={"code": "INVALID_CONVERSATION_MESSAGE", "message": str(exc)},
            ) from exc
        except PyMongoError as exc:
            raise HTTPException(status_code=503, detail={"code": "CONVERSATION_STORE_UNAVAILABLE", "message": "NEXUS could not persist its response."}) from exc
    await _append_nexus_chat_audit(
        request, principal, organization_id, project_id,
        outcome="success", message_count=len(model_messages),
        file_count=len(payload.workspace_files), mode=payload.mode, model=result.model,
    )
    return {
        "answer": result.answer,
        "model": result.model,
        "read_only": True,
        "tools_executed": 0,
        "conversation_persisted": payload.conversation_id is not None,
        **({"conversation_id": payload.conversation_id} if payload.conversation_id is not None else {}),
        **({"usage": provider_usage} if provider_usage is not None else {}),
    }
