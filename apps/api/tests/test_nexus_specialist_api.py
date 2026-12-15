"""Contract tests for authenticated NEXUS specialist-agent API routes."""
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from odei_api.services import nexus_specialist_api

from odei_api.config import get_settings
from odei_api.services.nexus_specialist_api import (
    ParentAgentRunPrepareRequest,
    SpecialistConsentRequest,
    SpecialistExecutionBindingRequest,
    SpecialistMcpGrantRequest,
    SpecialistSpawnRequest,
    _canonical_checkpoint,
    _require_specialist_model_consent,
    _safe_plan_artifact,
    _safe_specialist_event,
    _safe_specialist_tool_event,
    _summarize_specialists,
    router,
)


def test_specialist_routes_use_configured_api_prefix():
    prefix = get_settings().api_prefix
    paths = {route.path for route in router.routes}
    assert (
        f"{prefix}/organizations/{{organization_id}}/projects/{{project_id}}/"
        "nexus/tasks/{task_id}/specialists"
    ) in paths
    assert (
        f"{prefix}/organizations/{{organization_id}}/projects/{{project_id}}/"
        "nexus/tasks/{task_id}/specialists/consent"
    ) in paths
    assert any(path.endswith("/specialists/consent/{consent_id}/revoke") for path in paths)
    assert any(path.endswith("/specialists/{child_id}/execution-run") for path in paths)
    assert any(path.endswith("/specialists/{child_id}/mcp-tools") for path in paths)
    assert any(path.endswith("/specialists/{child_id}/mcp-grants") for path in paths)
    assert any(path.endswith("/specialists/{child_id}/mcp-grants/{grant_id}/revoke") for path in paths)


@pytest.mark.parametrize("payload", [
    {"expected_task_version": True, "roles": ["researcher"], "child_limit": 1},
    {"expected_task_version": 0, "roles": ["researcher"], "child_limit": True},
    {"expected_task_version": 0, "roles": ["unknown"], "child_limit": 1},
    {"expected_task_version": 0, "roles": [], "child_limit": 1},
    {"expected_task_version": 0, "roles": ["researcher"], "child_limit": 9},
])
def test_specialist_consent_rejects_invalid_or_non_strict_values(payload):
    with pytest.raises(ValueError):
        SpecialistConsentRequest.model_validate(payload)


def test_specialist_spawn_rejects_extra_authority_fields():
    with pytest.raises(ValueError):
        SpecialistSpawnRequest.model_validate({
            "consent_id": "consent-1",
            "role": "researcher",
            "goal": "Review authentication boundaries",
            "capabilities": ["execution.run"],
        })



@pytest.mark.parametrize("payload", [
    {"consent_id": "consent-1", "role": "researcher", "goal": "Review code", "model_id": "local", "cloud_model_consent": "true"},
    {"consent_id": "consent-1", "role": "researcher", "goal": "Review code", "model_id": "local", "cloud_model_consent": 1},
    {"consent_id": "consent-1", "role": "implementer", "goal": "Propose a patch", "model_id": "local", "local_model_storage_consent": "true"},
    {"consent_id": "consent-1", "role": "researcher", "goal": "Review code", "model_id": "", "cloud_model_consent": False},
])
def test_specialist_spawn_requires_strict_model_and_cloud_consent_fields(payload):
    with pytest.raises(ValueError):
        SpecialistSpawnRequest.model_validate(payload)


def test_specialist_spawn_accepts_explicit_local_model_selection():
    payload = SpecialistSpawnRequest.model_validate({
        "consent_id": "consent-1",
        "role": "researcher",
        "goal": "Review code",
        "model_id": "local-ollama",
        "cloud_model_consent": False,
    })
    assert payload.model_id == "local-ollama"
    assert payload.cloud_model_consent is False



def test_specialist_spawn_model_selection_and_cloud_consent_are_required():
    with pytest.raises(ValueError):
        SpecialistSpawnRequest.model_validate({
            "consent_id": "consent-1",
            "role": "researcher",
            "goal": "Review code",
        })



def test_owner_join_only_exposes_validated_planner_artifacts():
    plan = {
        "title": "Review authentication",
        "summary": "Produce a bounded plan for owner review.",
        "steps": [{
            "id": "inspect",
            "title": "Inspect the current flow",
            "description": "Review the authentication routes and policy checks.",
            "acceptance_criteria": ["Relevant routes and policy checks are identified."],
            "depends_on": [],
        }],
    }
    checkpoint = {"phase": "plan_proposed", "plan_artifact": plan}
    _, digest = _canonical_checkpoint(checkpoint)
    assert _safe_plan_artifact({
        "checkpoint": checkpoint,
        "checkpoint_sha256": digest,
    }) == plan
    assert _safe_plan_artifact({
        "checkpoint": checkpoint,
        "checkpoint_sha256": "0" * 64,
    }) is None
    assert _safe_plan_artifact({
        "checkpoint": {"phase": "context_validation", "plan_artifact": plan},
        "checkpoint_sha256": digest,
    }) is None
    invalid_checkpoint = {
        "phase": "plan_proposed",
        "plan_artifact": {**plan, "shell_command": "unsafe"},
    }
    _, invalid_digest = _canonical_checkpoint(invalid_checkpoint)
    assert _safe_plan_artifact({
        "checkpoint": invalid_checkpoint,
        "checkpoint_sha256": invalid_digest,
    }) is None


def test_specialist_consent_accepts_all_supported_roles():
    consent = SpecialistConsentRequest.model_validate({
        "expected_task_version": 5,
        "roles": ["planner", "researcher", "implementer", "reviewer", "test_engineer"],
        "child_limit": 8,
    })
    assert consent.roles == [
        "planner", "researcher", "implementer", "reviewer", "test_engineer",
    ]


def test_specialist_consent_and_spawn_accept_planner_role():
    consent = SpecialistConsentRequest.model_validate({
        "expected_task_version": 3,
        "roles": ["planner"],
        "child_limit": 1,
    })
    spawn = SpecialistSpawnRequest.model_validate({
        "consent_id": "consent-planner",
        "role": "planner",
        "goal": "Produce a bounded review-only plan.",
        "model_id": "local-model",
        "cloud_model_consent": False,
    })
    assert consent.roles == ["planner"]
    assert spawn.role == "planner"



def test_implementer_spawn_accepts_explicit_local_proposal_storage_consent():
    payload = SpecialistSpawnRequest.model_validate({
        "consent_id": "consent-implementer",
        "role": "implementer",
        "goal": "Prepare a review-only patch",
        "model_id": "local-ollama",
        "cloud_model_consent": False,
        "local_model_storage_consent": True,
    })
    assert payload.local_model_storage_consent is True



def test_cloud_specialist_requires_explicit_repository_context_consent():
    with pytest.raises(HTTPException) as error:
        _require_specialist_model_consent(
            role="implementer", requires_cloud_consent=True,
            cloud_model_consent=False, local_model_storage_consent=False,
        )
    assert error.value.status_code == 403
    _require_specialist_model_consent(
        role="implementer", requires_cloud_consent=True,
        cloud_model_consent=True, local_model_storage_consent=False,
    )


def test_local_implementer_requires_separate_server_storage_consent():
    with pytest.raises(HTTPException) as error:
        _require_specialist_model_consent(
            role="implementer", requires_cloud_consent=False,
            cloud_model_consent=False, local_model_storage_consent=False,
        )
    assert error.value.status_code == 403
    _require_specialist_model_consent(
        role="implementer", requires_cloud_consent=False,
        cloud_model_consent=False, local_model_storage_consent=True,
    )


def test_local_storage_consent_is_rejected_for_remote_model():
    with pytest.raises(HTTPException) as error:
        _require_specialist_model_consent(
            role="implementer", requires_cloud_consent=True,
            cloud_model_consent=True, local_model_storage_consent=True,
        )
    assert error.value.status_code == 422



def test_specialist_lifecycle_event_projection_is_bounded_and_validated():
    occurred_at = datetime.now(timezone.utc)
    event = _safe_specialist_event({
        "event": "specialist.checkpoint.saved",
        "occurred_at": occurred_at,
        "reason": "x" * 200,
        "attempt": True,
        "checkpoint_sha256": "not-a-digest",
        "artifact_refs": ["proposal-1", "", None, "proposal-2"],
        "worker_id": "private-infrastructure-detail",
        "tool_arguments": {"secret": "must-not-be-returned"},
    })

    assert event == {
        "event": "specialist.checkpoint.saved",
        "occurred_at": occurred_at.isoformat(),
        "reason": "x" * 128,
        "artifact_refs": ["proposal-1", "proposal-2"],
    }
    assert _safe_specialist_event({
        "event": "specialist.completed",
        "occurred_at": "not-a-datetime",
    }) is None
    assert _safe_specialist_event({
        "event": "specialist.untrusted_payload",
        "occurred_at": occurred_at,
    }) is None



def test_specialist_tool_event_projection_exposes_only_bounded_audit_metadata():
    occurred_at = datetime.now(timezone.utc)
    event = _safe_specialist_tool_event({
        "action": "nexus.tool.completed",
        "outcome": "success",
        "occurred_at": occurred_at,
        "metadata": {
            "tool_name": "read_indexed_repository_file",
            "arguments_sha256": "a" * 64,
            "tool_arguments": {"path": "private.txt"},
            "worker_id": "private-infrastructure-detail",
        },
    })

    assert event == {
        "action": "nexus.tool.completed",
        "outcome": "success",
        "occurred_at": occurred_at.isoformat(),
        "tool_name": "read_indexed_repository_file",
        "arguments_sha256": "a" * 64,
    }
    assert _safe_specialist_tool_event({
        "action": "nexus.tool.completed",
        "outcome": "success",
        "occurred_at": occurred_at,
        "metadata": {"tool_name": "x"},
    }) is not None
    assert _safe_specialist_tool_event({
        "action": "nexus.tool.unknown",
        "outcome": "success",
        "occurred_at": occurred_at,
        "metadata": {"tool_name": "x"},
    }) is None



def test_test_engineer_consent_and_spawn_are_supported():
    consent = SpecialistConsentRequest.model_validate({
        "expected_task_version": 4,
        "roles": ["test_engineer"],
        "child_limit": 1,
    })
    spawn = SpecialistSpawnRequest.model_validate({
        "consent_id": "consent-test-engineer",
        "role": "test_engineer",
        "goal": "Run the owner-approved test plan step.",
        "model_id": "test-runner",
    })
    assert consent.roles == ["test_engineer"]
    assert spawn.role == "test_engineer"
    _require_specialist_model_consent(
        role="test_engineer", requires_cloud_consent=False,
        cloud_model_consent=False, local_model_storage_consent=False,
    )
    with pytest.raises(HTTPException) as error:
        _require_specialist_model_consent(
            role="test_engineer", requires_cloud_consent=False,
            cloud_model_consent=True, local_model_storage_consent=False,
        )
    assert error.value.status_code == 422


def test_specialist_execution_binding_request_is_strict():
    assert SpecialistExecutionBindingRequest.model_validate({
        "execution_run_id": "run-approved-1",
    }).execution_run_id == "run-approved-1"
    with pytest.raises(ValueError):
        SpecialistExecutionBindingRequest.model_validate({
            "execution_run_id": "run-approved-1", "approved": True,
        })


def test_parent_specialist_summary_aggregates_terminal_and_active_outcomes():
    summary = _summarize_specialists([
        {
            "child_id": "child-1", "role": "researcher", "status": "completed",
            "output_summary": "Found relevant modules.", "artifact_refs": ["artifact-1"],
        },
        {
            "child_id": "child-2", "role": "test_engineer", "status": "running",
            "output_summary": None, "artifact_refs": [],
        },
        {
            "child_id": "child-3", "role": "reviewer", "status": "failed",
            "output_summary": "Stopped safely (ProviderError).", "artifact_refs": [],
        },
    ])

    assert summary["state"] == "running"
    assert summary["total"] == 3
    assert summary["completed"] == 1
    assert summary["running"] == 1
    assert summary["failed"] == 1
    assert summary["successful"] == 1
    assert summary["has_failures"] is True
    assert summary["all_terminal"] is False
    assert summary["outcomes"][0]["artifact_refs"] == ["artifact-1"]


def test_parent_specialist_summary_reports_empty_and_completed_groups():
    assert _summarize_specialists([]) == {
        "state": "idle", "total": 0, "queued": 0, "running": 0,
        "completed": 0, "failed": 0, "cancelled": 0, "successful": 0,
        "has_failures": False, "all_terminal": False, "outcomes": [],
    }
    completed = _summarize_specialists([
        {"child_id": "child-1", "role": "planner", "status": "completed"},
    ])
    assert completed["state"] == "completed"
    assert completed["all_terminal"] is True
    assert completed["has_failures"] is False


@pytest.mark.parametrize("payload", [
    {"server_id": "docs", "tool_name": "search_docs", "schema_sha256": "a" * 64, "max_calls": True},
    {"server_id": "docs", "tool_name": "search_docs", "schema_sha256": "a" * 64, "max_calls": 0},
    {"server_id": "docs", "tool_name": "search_docs", "schema_sha256": "a" * 64, "max_calls": 10001},
    {"server_id": "docs", "tool_name": "search_docs", "schema_sha256": "short"},
])
def test_specialist_mcp_grant_rejects_invalid_or_non_strict_quotas(payload):
    with pytest.raises(ValueError):
        SpecialistMcpGrantRequest.model_validate(payload)


def test_specialist_mcp_grant_accepts_bounded_call_budget():
    payload = SpecialistMcpGrantRequest.model_validate({
        "server_id": "docs",
        "tool_name": "search_docs",
        "schema_sha256": "a" * 64,
        "expires_in_seconds": 1800,
        "max_calls": 250,
    })
    assert payload.max_calls == 250
    assert payload.expires_in_seconds == 1800



def test_parent_agent_run_routes_are_registered():
    prefix = get_settings().api_prefix
    paths = {route.path for route in router.routes}
    root = (
        f"{prefix}/organizations/{{organization_id}}/projects/{{project_id}}/"
        "nexus/tasks/{task_id}/agent-runs"
    )
    assert root in paths
    assert f"{root}/{{run_id}}/mcp-tools" in paths
    assert f"{root}/{{run_id}}/mcp-grants" in paths
    assert f"{root}/{{run_id}}/mcp-grants/{{grant_id}}/revoke" in paths


def test_parent_agent_run_recovery_route_is_registered_as_owner_scoped_get():
    prefix = get_settings().api_prefix
    root = (
        f"{prefix}/organizations/{{organization_id}}/projects/{{project_id}}/"
        "nexus/tasks/{task_id}/agent-runs"
    )
    route = next(item for item in router.routes if item.path == root and "GET" in item.methods)
    assert route.endpoint.__name__ == "recover_prepared_parent_agent_run"


def test_parent_agent_run_prepare_request_is_strict():
    request = ParentAgentRunPrepareRequest.model_validate({
        "conversation_id": "conversation-1",
    })
    assert request.conversation_id == "conversation-1"
    with pytest.raises(ValueError):
        ParentAgentRunPrepareRequest.model_validate({
            "conversation_id": "conversation-1",
            "task_id": "client-selected-task",
        })
    with pytest.raises(ValueError):
        ParentAgentRunPrepareRequest.model_validate({"conversation_id": ""})


@pytest.mark.parametrize("payload", [
    {"server_id": "docs", "tool_name": "search_docs", "schema_sha256": "a" * 64,
     "expires_in_seconds": True},
    {"server_id": "docs", "tool_name": "search_docs", "schema_sha256": "a" * 64,
     "max_calls": True},
    {"server_id": "docs", "tool_name": "search_docs", "schema_sha256": "bad"},
    {"server_id": "docs", "tool_name": "search_docs", "schema_sha256": "a" * 64,
     "max_calls": 10_001},
])
def test_parent_agent_mcp_grants_reject_non_strict_or_unbounded_values(payload):
    with pytest.raises(ValueError):
        SpecialistMcpGrantRequest.model_validate(payload)


@pytest.mark.asyncio
async def test_parent_agent_run_prepare_rejects_task_bound_to_another_conversation(monkeypatch):
    class TaskStore:
        async def get(self, **_kwargs):
            return SimpleNamespace(
                project_id="project-1",
                conversation_id="conversation-owner",
                status="approved",
            )

    class MustNotCreateRun:
        async def create(self, **_kwargs):
            raise AssertionError("a mismatched task must never prepare a parent run")

    class MustNotAudit:
        async def append(self, **_kwargs):
            raise AssertionError("a rejected preparation must not emit a success audit")

    state = SimpleNamespace(
        task_store=TaskStore(),
        conversation_store=object(),
        nexus_parent_run_store=MustNotCreateRun(),
        audit_event_store=MustNotAudit(),
    )
    request = SimpleNamespace(app=SimpleNamespace(state=state))
    principal = SimpleNamespace(
        issuer="https://identity.example.test/",
        subject="owner-1",
    )

    async def authorize(*_args, **_kwargs):
        return {"owner_issuer": principal.issuer, "owner_subject": principal.subject}

    monkeypatch.setattr(nexus_specialist_api, "_authorize_project", authorize)
    monkeypatch.setattr(nexus_specialist_api, "_require_current_owner", lambda *_args: None)

    with pytest.raises(HTTPException) as rejected:
        await nexus_specialist_api.prepare_parent_agent_run(
            ParentAgentRunPrepareRequest(conversation_id="conversation-attacker"),
            request,
            organization_id="org-1",
            project_id="project-1",
            task_id="task-1",
            principal=principal,
        )

    assert rejected.value.status_code == 409
    assert rejected.value.detail["code"] == "PARENT_AGENT_TASK_CONVERSATION_MISMATCH"
