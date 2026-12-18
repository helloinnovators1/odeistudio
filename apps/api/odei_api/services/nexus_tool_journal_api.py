"""Authenticated NEXUS execution journal inspection and safe run-recovery APIs."""
from __future__ import annotations

import json
from contextlib import suppress
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from pydantic import BaseModel, ConfigDict

from odei_api.config import get_settings
from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.nexus_agent_checkpoint_store import AgentCheckpointStoreError
from odei_api.services.nexus_tasks import _authorize_project
from odei_api.services.secret_redaction import redact_secrets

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



class ReconcileNexusRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: Literal["skip_pending_calls"]


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/agent-runs/{{run_id}}/reconcile",
    tags=["nexus"],
)
async def reconcile_nexus_agent_run(
    payload: ReconcileNexusRunRequest,
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    run_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Explicitly skip ambiguous non-write tool calls; never replay them automatically."""
    await _authorize_project(request, organization_id, project_id, principal)
    checkpoints = getattr(request.app.state, "nexus_agent_checkpoint_store", None)
    journal = getattr(request.app.state, "nexus_tool_execution_journal", None)
    audit = getattr(request.app.state, "audit_event_store", None)
    if checkpoints is None or journal is None or audit is None:
        raise HTTPException(status_code=503, detail={
            "code": "NEXUS_RECOVERY_UNAVAILABLE",
            "message": "NEXUS checkpoint, journal and audit storage are required for recovery.",
        })
    scope = {
        "organization_id": organization_id, "project_id": project_id,
        "owner_issuer": principal.issuer, "owner_subject": principal.subject,
        "run_id": run_id,
    }
    try:
        loaded = await checkpoints.load(**scope, allow_claimed=True)
    except Exception as exc:
        raise HTTPException(status_code=503, detail={
            "code": "NEXUS_CHECKPOINT_UNAVAILABLE",
            "message": "The saved continuation could not be authenticated.",
        }) from exc
    if loaded is None:
        raise HTTPException(status_code=404, detail={
            "code": "NEXUS_CHECKPOINT_NOT_FOUND",
            "message": "The saved NEXUS run was not found for this principal and project.",
        })
    metadata, continuation = loaded
    pending = continuation.get("pending_tool_calls")
    if (
        continuation.get("schema_version") != 1
        or continuation.get("run_id") != run_id
        or continuation.get("phase") != "tool_calls_pending"
        or not isinstance(pending, list) or not pending
    ):
        raise HTTPException(status_code=409, detail={
            "code": "NEXUS_RUN_NOT_AWAITING_RECONCILIATION",
            "message": "This run has no pending tool-call boundary to reconcile.",
        })
    if len(pending) > 12:
        raise HTTPException(status_code=409, detail={
            "code": "NEXUS_PENDING_CALLS_INVALID",
            "message": "The saved pending tool-call list exceeds the safe recovery limit.",
        })
    worker_id = uuid4().hex
    try:
        lease = await checkpoints.claim_for_resume(
            expected_version=metadata["version"], worker_id=worker_id,
            lease_seconds=120, **scope,
        )
    except AgentCheckpointStoreError as exc:
        raise HTTPException(status_code=409, detail={
            "code": "NEXUS_RUN_ALREADY_CLAIMED",
            "message": "Another worker owns this run or its checkpoint changed.",
        }) from exc
    lease_token = lease["lease_token"]
    lease_version = lease["version"]
    saved = False
    released = False
    try:
        await audit.append(
            organization_id=organization_id,
            actor_issuer=principal.issuer,
            actor_subject=principal.subject,
            action="nexus.agent_run.reconcile.started",
            target_type="nexus_agent_run",
            target_id=run_id,
            outcome="started",
            request_id=uuid4().hex,
            metadata={
                "project_id": project_id,
                "decision": payload.decision,
                "pending_call_count": len(pending),
            },
        )
        outputs = []
        reconciliation_outcomes = []
        raw_seen = continuation.get("seen_call_ids", [])
        raw_invoked = continuation.get("invoked_tools", [])
        history = continuation.get("history")
        if (
            not isinstance(history, list) or not isinstance(raw_seen, list)
            or not all(isinstance(item, str) and item for item in raw_seen)
            or len(raw_seen) > 12 or len(set(raw_seen)) != len(raw_seen)
            or not isinstance(raw_invoked, list)
            or not all(isinstance(item, str) and item for item in raw_invoked)
            or len(raw_invoked) > 12
        ):
            raise HTTPException(status_code=409, detail={
                "code": "NEXUS_CONTINUATION_INVALID",
                "message": "The saved continuation metadata cannot be reconciled safely.",
            })
        seen = set(raw_seen)
        invoked = list(raw_invoked)
        pending_ids = [
            call.get("call_id") for call in pending if isinstance(call, dict)
        ]
        if (
            len(pending_ids) != len(pending)
            or not all(isinstance(call_id, str) and call_id for call_id in pending_ids)
            or len(set(pending_ids)) != len(pending_ids)
            or any(call_id in seen for call_id in pending_ids)
        ):
            raise HTTPException(status_code=409, detail={
                "code": "NEXUS_PENDING_CALLS_INVALID",
                "message": "Pending tool-call identities are invalid or already consumed.",
            })
        tool_calls = continuation.get("tool_calls", 0)
        rounds = continuation.get("tool_rounds", 0)
        if (
            isinstance(tool_calls, bool) or not isinstance(tool_calls, int)
            or tool_calls < 0 or tool_calls > 12 or tool_calls != len(seen)
            or len(invoked) > tool_calls or tool_calls + len(pending) > 12
            or isinstance(rounds, bool) or not isinstance(rounds, int)
            or rounds < 0 or rounds >= 6
        ):
            raise HTTPException(status_code=409, detail={
                "code": "NEXUS_PENDING_CALLS_INVALID",
                "message": "The saved tool-call counters cannot be reconciled safely.",
            })
        for call in pending:
            if not isinstance(call, dict):
                raise HTTPException(status_code=409, detail={
                    "code": "NEXUS_PENDING_CALLS_INVALID",
                    "message": "A saved pending tool call is malformed.",
                })
            call_id, tool_name = call.get("call_id"), call.get("name")
            raw_arguments = call.get("arguments")
            if (
                not isinstance(call_id, str) or not call_id or len(call_id) > 128
                or call_id in seen
                or not isinstance(tool_name, str) or not tool_name or len(tool_name) > 128
                or not isinstance(raw_arguments, str) or len(raw_arguments) > 20_000
            ):
                raise HTTPException(status_code=409, detail={
                    "code": "NEXUS_PENDING_CALLS_INVALID",
                    "message": "A saved pending tool call has an invalid identity.",
                })
            try:
                parsed_arguments = json.loads(raw_arguments)
                if not isinstance(parsed_arguments, dict):
                    raise ValueError("tool arguments must be an object")
                expected_digest = journal._digest(tool_name, parsed_arguments)
            except (TypeError, ValueError, UnicodeError, AttributeError) as exc:
                raise HTTPException(status_code=409, detail={
                    "code": "NEXUS_PENDING_CALLS_INVALID",
                    "message": "A saved pending tool call has invalid canonical arguments.",
                }) from exc
            journal_item = await journal.load(tool_call_id=call_id, **scope)
            if journal_item is None:
                outcome = "skipped_missing_intent_ambiguous"
                result_text = '{"error":"No durable tool intent could be authenticated. Whether an external side effect occurred is unknown. This call was not replayed; independently verify external state before continuing."}'
            else:
                journal_metadata, journal_payload = journal_item
                if (
                    journal_metadata.get("tool_name") != tool_name
                    or journal_metadata.get("arguments_sha256") != expected_digest
                    or journal_payload.get("tool_name") != tool_name
                    or journal_payload.get("arguments") != parsed_arguments
                    or journal_payload.get("tool_call_id") != call_id
                ):
                    raise HTTPException(status_code=409, detail={
                        "code": "NEXUS_TOOL_INTENT_MISMATCH",
                        "message": "The saved tool call does not match its durable journal intent.",
                    })
                status = journal_metadata["status"]
                if status == "dispatching":
                    await journal.reconcile_expired_dispatches()
                    journal_item = await journal.load(tool_call_id=call_id, **scope)
                    if journal_item is None:
                        raise HTTPException(status_code=409, detail={
                            "code": "NEXUS_TOOL_JOURNAL_CHANGED",
                            "message": "A pending tool journal record disappeared during recovery.",
                        })
                    journal_metadata, journal_payload = journal_item
                    status = journal_metadata["status"]
                if status == "dispatching":
                    raise HTTPException(status_code=409, detail={
                        "code": "NEXUS_TOOL_DISPATCH_STILL_ACTIVE",
                        "message": "A tool dispatch lease is still active. Refresh after it expires before reconciling.",
                    })
                if status == "succeeded":
                    result_text = journal_payload.get("result")
                    if not isinstance(result_text, str):
                        raise HTTPException(status_code=409, detail={
                            "code": "NEXUS_TOOL_RESULT_INVALID",
                            "message": "A completed tool result could not be authenticated for recovery.",
                        })
                    result_text = redact_secrets(result_text[:16_000])
                    outcome = "reused_completed_result"
                    invoked.append(tool_name)
                elif status == "prepared":
                    await journal.abandon_prepared(tool_call_id=call_id, **scope)
                    outcome = "skipped_undispatched"
                    result_text = '{"error":"The tool call was not dispatched. Operator chose to skip it; it will not be replayed."}'
                elif status == "reconciliation_required":
                    await journal.skip_reconciliation_required(tool_call_id=call_id, **scope)
                    outcome = "skipped_uncertain"
                    result_text = '{"error":"The tool outcome was ambiguous. Operator chose not to replay it; verify any external state independently."}'
                elif status == "failed":
                    outcome = "skipped_failed_ambiguous"
                    result_text = '{"error":"The prior handler reported failure, but partial external side effects cannot be ruled out. This call was not replayed; independently verify external state before continuing."}'
                else:
                    raise HTTPException(status_code=409, detail={
                        "code": "NEXUS_TOOL_JOURNAL_STATE_INVALID",
                        "message": "The tool journal is in an unsupported recovery state.",
                    })
            reconciliation_outcomes.append(outcome)
            seen.add(call_id)
            outputs.append({
                "type": "function_call_output",
                "call_id": call_id,
                "output": result_text,
            })
        continuation["history"].extend(outputs)
        if len(json.dumps(continuation["history"], ensure_ascii=False)) > 80_000:
            raise HTTPException(status_code=409, detail={
                "code": "NEXUS_RECOVERY_CONTEXT_TOO_LARGE",
                "message": "Recovered tool results exceed the safe continuation context limit.",
            })
        continuation["seen_call_ids"] = sorted(seen)
        continuation["invoked_tools"] = invoked
        continuation["tool_calls"] = tool_calls + len(pending)
        continuation["tool_rounds"] = rounds + 1
        continuation["phase"] = "tool_results_recorded"
        continuation.pop("pending_tool_calls", None)
        updated = await checkpoints.save_claimed(
            continuation, lease_token=lease_token,
            expected_version=lease_version, lease_seconds=120, **scope,
        )
        lease_version = updated["version"]
        saved = True
        await audit.append(
            organization_id=organization_id,
            actor_issuer=principal.issuer,
            actor_subject=principal.subject,
            action="nexus.agent_run.reconcile",
            target_type="nexus_agent_run",
            target_id=run_id,
            outcome="success",
            request_id=uuid4().hex,
            metadata={
                "project_id": project_id,
                "decision": payload.decision,
                "pending_call_count": len(pending),
                "tool_call_ids": [call["call_id"] for call in pending],
                "outcomes": {
                    name: reconciliation_outcomes.count(name)
                    for name in sorted(set(reconciliation_outcomes))
                },
                "result_policy": "reuse_authenticated_success_or_skip_without_replay",
            },
        )
        released_checkpoint = await checkpoints.release(
            lease_token=lease_token, expected_version=lease_version,
            status="paused", **scope,
        )
        released = True
        return {
            "run_id": run_id, "status": released_checkpoint["status"],
            "phase": "tool_results_recorded",
            "reconciled_call_count": len(pending),
            "resumable": True,
        }
    except Exception as exc:
        with suppress(Exception):
            await audit.append(
                organization_id=organization_id,
                actor_issuer=principal.issuer,
                actor_subject=principal.subject,
                action="nexus.agent_run.reconcile.failed",
                target_type="nexus_agent_run",
                target_id=run_id,
                outcome="failed",
                request_id=uuid4().hex,
                metadata={
                    "project_id": project_id,
                    "error_type": type(exc).__name__,
                    "checkpoint_updated": saved,
                },
            )
        if not released:
            # If the checkpoint was updated but the audit could not be committed,
            # terminally fail the run rather than expose an unaudited continuation.
            with suppress(Exception):
                await checkpoints.release(
                    lease_token=lease_token, expected_version=lease_version,
                    status="failed" if saved else "paused", **scope,
                )
        raise
