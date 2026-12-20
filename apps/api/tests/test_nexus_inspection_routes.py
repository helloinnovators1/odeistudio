"""Authenticated NEXUS inspection uses the governed registry and durable audit sink."""
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from odei_api.main import app
from odei_api.security.auth import Principal, get_current_principal


class FakeAgentLifecycleStore:
    """Explicit test double for routes whose Agent tests exercise model/tool behavior."""
    def __init__(self):
        self.saved_continuations = []
        self.auto_stop = False
        self.stop_acknowledgements = []
        self.failed_continuations = []
        self.waiting_continuation = None

    async def save_continuation(self, *, expected_version, **kwargs):
        self.saved_continuations.append(kwargs)
        return expected_version + 1

    async def get_pending_stop_request(self, **kwargs):
        if not self.auto_stop:
            return None
        return {
            "stop_request_id": "b" * 32,
            "version": 2,
            "worker_id": kwargs["worker_lease_id"],
        }

    async def acknowledge_continuation_stop(self, *, expected_version, **kwargs):
        self.stop_acknowledgements.append({
            "expected_version": expected_version, **kwargs,
        })
        return {
            "version": expected_version + 1,
            "status": "waiting",
            "state": self.saved_continuations[-1]["payload"],
        }

    async def request_latest_continuation_stop(self, **_kwargs):
        return {
            "run_id": "run-stop-route",
            "version": 2,
            "status": "stopping",
            "stop_request_id": "b" * 32,
        }

    async def claim_continuation(self, *, expected_version, **_kwargs):
        return {
            "version": expected_version + 1,
            "worker_lease_id": "6" * 32,
            "state": self.saved_continuations[-1]["payload"],
        }

    async def next_evidence_sequence(self, **_kwargs):
        return 1

    async def get_latest_waiting_continuation(self, **_kwargs):
        return self.waiting_continuation

    async def complete_continuation(self, *, expected_version, **_kwargs):
        return expected_version + 1

    async def append_evidence(self, **_kwargs):
        return {"sequence": _kwargs.get("sequence")}

    async def fail_continuation(self, **kwargs):
        self.failed_continuations.append(kwargs)
        return kwargs.get("expected_version", 0) + 1


class FakeAuditStore:
    def __init__(self, fail_action=None):
        self.events = []
        self.fail_action = fail_action

    async def append(self, **event):
        if event["action"] == self.fail_action:
            raise RuntimeError("audit unavailable")
        self.events.append(event)
        return event


class FakeConversationStore:
    def __init__(self):
        self.version = 0

    async def get_for_owner(self, **_kwargs):
        return {"messages": [], "version": self.version}

    async def append(self, **_kwargs):
        self.version += 1
        return {"version": self.version}


class FakeResponses:
    def __init__(self):
        self.calls = 0
        self.requests = []

    def create(self, **kwargs):
        self.requests.append(kwargs)
        self.calls += 1
        if self.calls == 1:
            # The durable continuation checkpoint serializes provider output
            # items. Real SDK models expose model_dump(); dictionaries exercise
            # the same JSON-safe contract without relying on test-only objects.
            return SimpleNamespace(
                output=[{
                    "type": "function_call",
                    "name": "read_attached_excerpt",
                    "arguments": '{"path":"src/main.py"}',
                    "call_id": "read_call_1",
                }],
                output_text="",
            )
        return SimpleNamespace(
            output=[{"type": "message"}],
            output_text="The file prints ODEI.",
        )


class FakeClient:
    def __init__(self):
        self.responses = FakeResponses()


@pytest.fixture
def inspection_state(monkeypatch):
    previous = {
        "audit_event_store": getattr(app.state, "audit_event_store", None),
        "conversation_store": getattr(app.state, "conversation_store", None),
        "patch_proposal_store": getattr(app.state, "patch_proposal_store", None),
        "execution_run_store": getattr(app.state, "execution_run_store", None),
        "execution_artifact_store": getattr(app.state, "execution_artifact_store", None),
        "task_store": getattr(app.state, "task_store", None),
        "nexus_agent_lifecycle_store": getattr(app.state, "nexus_agent_lifecycle_store", None),
    }
    audit = FakeAuditStore()
    app.state.audit_event_store = audit
    app.state.conversation_store = FakeConversationStore()
    app.state.nexus_agent_lifecycle_store = FakeAgentLifecycleStore()
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        subject="user-1", issuer="https://identity.example.test/",
    )

    async def authorize_project(*_args, **_kwargs):
        return {
            "owner_issuer": "https://identity.example.test/",
            "owner_subject": "user-1",
        }

    monkeypatch.setattr(
        "odei_api.services.nexus_inspection._authorize_project",
        authorize_project,
    )
    try:
        yield audit
    finally:
        app.dependency_overrides.pop(get_current_principal, None)
        for key, value in previous.items():
            setattr(app.state, key, value)


def _payload():
    return {
        "messages": [{"role": "user", "content": "Explain the attached source"}],
        "workspace_files": [{"path": "src/main.py", "content": "print('ODEI')"}],
        "cloud_model_consent": True,
        "conversation_id": "conversation-1",
        "mode": "agent",
    }


def test_inspection_dispatches_tools_through_registry_and_persists_scoped_audit(
    inspection_state, monkeypatch,
):
    audit = inspection_state
    fake_client = FakeClient()
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json=_payload(),
    )
    assert response.status_code == 200, response.text
    assert response.json()["tool_names"] == ["read_attached_excerpt"]
    lifecycle = app.state.nexus_agent_lifecycle_store
    assert lifecycle.saved_continuations
    worker_leases = {checkpoint["worker_lease_id"] for checkpoint in lifecycle.saved_continuations}
    assert len(worker_leases) == 1
    worker_lease_id = next(iter(worker_leases))
    assert len(worker_lease_id) == 32
    assert all(char in "0123456789abcdef" for char in worker_lease_id)
    for checkpoint in lifecycle.saved_continuations:
        persisted = checkpoint["payload"]
        assert persisted["model"] == "test-model"
        assert persisted["mode"] == "agent"
        assert persisted["workspace_files"] == _payload()["workspace_files"]
    assert {item["payload"]["stage"] for item in lifecycle.saved_continuations} >= {
        "before_provider", "provider_response", "tool_round_completed",
    }
    actions = [event["action"] for event in audit.events]
    assert "nexus.tool.started" in actions
    assert "nexus.tool.completed" in actions
    assert "agent.run.started" in actions
    assert "agent.run.completed" in actions
    tool_event = next(event for event in audit.events if event["action"] == "nexus.tool.started")
    assert tool_event["organization_id"] == "org-1"
    assert tool_event["actor_subject"] == "user-1"
    assert tool_event["target_type"] == "nexus_tool"
    assert tool_event["target_id"] == "read_attached_excerpt"
    assert "Explain the attached source" not in str(tool_event)
    assert "print('ODEI')" not in str(tool_event)


def test_inspection_fails_closed_before_tool_dispatch_when_audit_is_unavailable(
    inspection_state, monkeypatch,
):
    audit = inspection_state
    audit.fail_action = "nexus.tool.started"
    fake_client = FakeClient()
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json=_payload(),
    )
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "AUDIT_STORE_UNAVAILABLE"
    # The provider requested a tool, but the governed dispatcher stopped before
    # invoking it when the required durable "started" audit event could not commit.
    assert fake_client.responses.calls == 1
    assert "nexus.tool.completed" not in [event["action"] for event in audit.events]


class FakeExecutionRunStore:
    def __init__(self, run):
        self.run = run

    async def get(self, **_kwargs):
        return self.run




class FakeRepairBudgetStore:
    def __init__(self, audit):
        self.audit = audit
        self.iterations = 0

    async def consume_repair_iteration(
        self, *, organization_id, project_id, task_id, max_iterations, audit_event,
    ):
        if self.iterations >= max_iterations:
            return None
        self.iterations += 1
        event = dict(audit_event)
        event["metadata"] = {**event.get("metadata", {}), "repair_iteration": self.iterations}
        await self.audit.append(**event)
        return self.iterations


class FakeExecutionArtifactStore:
    async def get_for_tenant(self, **_kwargs):
        return {
            "exit_code": 1, "duration_ms": 1200, "timed_out": False,
            "stdout": "", "stderr": "ModuleNotFoundError: No module named 'missing_pkg'",
        }


def test_failed_execution_context_is_authorized_audited_and_proposal_only(
    inspection_state, monkeypatch,
):
    from types import SimpleNamespace

    audit = inspection_state
    previous_run_store = getattr(app.state, "execution_run_store", None)
    previous_artifact_store = getattr(app.state, "execution_artifact_store", None)
    previous_task_store = getattr(app.state, "task_store", None)
    app.state.execution_run_store = FakeExecutionRunStore(SimpleNamespace(
        project_id="project-1", task_id="task-1", status="failed",
    ))
    app.state.execution_artifact_store = FakeExecutionArtifactStore()
    app.state.task_store = FakeRepairBudgetStore(audit)

    async def authorize_execution(*_args, **_kwargs):
        return (None, {"owner_issuer": "https://identity.example.test/"}, SimpleNamespace(id="task-1", status="repairing"))

    monkeypatch.setattr(
        "odei_api.services.nexus_inspection._authorize_execution_resource",
        authorize_execution,
    )
    fake_client = FakeClient()
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )
    payload = _payload()
    payload.update({
        "execution_repair_task_id": "task-1",
        "execution_repair_run_id": "run-1",
        "execution_repair_consent": True,
    })
    try:
        response = TestClient(app).post(
            "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
            json=payload,
        )
        assert response.status_code == 200, response.text
        first_input = fake_client.responses.requests[0]["input"][-1]["content"]
        assert "UNTRUSTED EXECUTION DIAGNOSTICS" in first_input
        assert "ModuleNotFoundError" in first_input
        assert response.json()["read_only"] is True
        assert response.json()["repair_iteration"] == 1
        assert response.json()["max_repair_iterations"] == 3
        repair_audit = next(event for event in audit.events if event["action"] == "nexus.execution.repair_context.read")
        assert repair_audit["target_id"] == "run-1"
        assert repair_audit["metadata"]["category"] == "failed"
        assert repair_audit["metadata"]["repair_iteration"] == 1
        assert "ModuleNotFoundError" not in str(repair_audit)
    finally:
        app.state.execution_run_store = previous_run_store
        app.state.execution_artifact_store = previous_artifact_store
        app.state.task_store = previous_task_store


def test_failure_to_persist_terminal_agent_state_is_reported_as_unavailable(
    inspection_state, monkeypatch,
):
    class ProviderFailure:
        class responses:
            @staticmethod
            def create(**_kwargs):
                raise RuntimeError("provider transport failed")

    lifecycle = app.state.nexus_agent_lifecycle_store
    original_fail = lifecycle.fail_continuation

    async def unavailable_failure_state(**_kwargs):
        raise RuntimeError("lifecycle storage unavailable")

    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (ProviderFailure(), "test-model"),
    )
    monkeypatch.setattr(lifecycle, "fail_continuation", unavailable_failure_state)

    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json=_payload(),
    )
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "NEXUS_CONTINUATION_STATE_UNAVAILABLE"
    monkeypatch.setattr(lifecycle, "fail_continuation", original_fail)


def test_execution_repair_context_requires_explicit_consent(inspection_state):
    payload = _payload()
    payload.update({
        "execution_repair_task_id": "task-1",
        "execution_repair_run_id": "run-1",
    })
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json=payload,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "EXECUTION_REPAIR_CONSENT_REQUIRED"



def test_execution_repair_context_stops_after_three_audited_iterations(
    inspection_state, monkeypatch,
):
    audit = inspection_state
    previous_run_store = getattr(app.state, "execution_run_store", None)
    previous_artifact_store = getattr(app.state, "execution_artifact_store", None)
    previous_task_store = getattr(app.state, "task_store", None)
    app.state.execution_run_store = FakeExecutionRunStore(SimpleNamespace(
        project_id="project-1", task_id="task-1", status="failed",
    ))
    app.state.execution_artifact_store = FakeExecutionArtifactStore()
    app.state.task_store = FakeRepairBudgetStore(audit)

    async def authorize_execution(*_args, **_kwargs):
        return (None, {"owner_issuer": "https://identity.example.test/"}, SimpleNamespace(id="task-1", status="repairing"))

    monkeypatch.setattr(
        "odei_api.services.nexus_inspection._authorize_execution_resource",
        authorize_execution,
    )
    fake_client = FakeClient()
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )
    payload = _payload()
    payload.update({
        "execution_repair_task_id": "task-1",
        "execution_repair_run_id": "run-1",
        "execution_repair_consent": True,
    })
    try:
        client = TestClient(app)
        for expected in (1, 2, 3):
            response = client.post(
                "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
                json=payload,
            )
            assert response.status_code == 200, response.text
            assert response.json()["repair_iteration"] == expected
        provider_calls = fake_client.responses.calls
        blocked = client.post(
            "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
            json=payload,
        )
        assert blocked.status_code == 409
        assert blocked.json()["detail"]["code"] == "EXECUTION_REPAIR_LIMIT_REACHED"
        assert fake_client.responses.calls == provider_calls
        repair_events = [event for event in audit.events if event["action"] == "nexus.execution.repair_context.read"]
        assert [event["metadata"]["repair_iteration"] for event in repair_events] == [1, 2, 3]
    finally:
        app.state.execution_run_store = previous_run_store
        app.state.execution_artifact_store = previous_artifact_store
        app.state.task_store = previous_task_store

def test_missing_conversation_does_not_consume_execution_repair_iteration(
    inspection_state, monkeypatch,
):
    audit = inspection_state
    previous_run_store = getattr(app.state, "execution_run_store", None)
    previous_artifact_store = getattr(app.state, "execution_artifact_store", None)
    previous_task_store = getattr(app.state, "task_store", None)
    app.state.execution_run_store = FakeExecutionRunStore(SimpleNamespace(
        project_id="project-1", task_id="task-1", status="failed",
    ))
    app.state.execution_artifact_store = FakeExecutionArtifactStore()
    budget = FakeRepairBudgetStore(audit)
    app.state.task_store = budget

    async def authorize_execution(*_args, **_kwargs):
        return (None, {"owner_issuer": "https://identity.example.test/"}, SimpleNamespace(id="task-1", status="repairing"))

    async def missing_conversation(**_kwargs):
        return None

    monkeypatch.setattr(
        "odei_api.services.nexus_inspection._authorize_execution_resource",
        authorize_execution,
    )
    monkeypatch.setattr(
        app.state.conversation_store, "get_for_owner", missing_conversation,
    )
    payload = _payload()
    payload.update({
        "execution_repair_task_id": "task-1",
        "execution_repair_run_id": "run-1",
        "execution_repair_consent": True,
    })
    try:
        response = TestClient(app).post(
            "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
            json=payload,
        )
        assert response.status_code == 404
        assert response.json()["detail"]["code"] == "CONVERSATION_NOT_FOUND"
        assert budget.iterations == 0
        assert not any(
            event["action"] == "nexus.execution.repair_context.read"
            for event in audit.events
        )
    finally:
        app.state.execution_run_store = previous_run_store
        app.state.execution_artifact_store = previous_artifact_store
        app.state.task_store = previous_task_store

def test_unconfigured_model_does_not_consume_execution_repair_iteration(
    inspection_state, monkeypatch,
):
    from odei_api.model_client import ModelConfigurationError

    audit = inspection_state
    previous_run_store = getattr(app.state, "execution_run_store", None)
    previous_artifact_store = getattr(app.state, "execution_artifact_store", None)
    previous_task_store = getattr(app.state, "task_store", None)
    app.state.execution_run_store = FakeExecutionRunStore(SimpleNamespace(
        project_id="project-1", task_id="task-1", status="failed",
    ))
    app.state.execution_artifact_store = FakeExecutionArtifactStore()
    budget = FakeRepairBudgetStore(audit)
    app.state.task_store = budget

    async def authorize_execution(*_args, **_kwargs):
        return (None, {"owner_issuer": "https://identity.example.test/"}, SimpleNamespace(id="task-1", status="repairing"))

    def unavailable_model(_model_id=None):
        raise ModelConfigurationError("model provider is not configured")

    monkeypatch.setattr(
        "odei_api.services.nexus_inspection._authorize_execution_resource",
        authorize_execution,
    )
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        unavailable_model,
    )
    payload = _payload()
    payload.update({
        "execution_repair_task_id": "task-1",
        "execution_repair_run_id": "run-1",
        "execution_repair_consent": True,
    })
    try:
        response = TestClient(app).post(
            "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
            json=payload,
        )
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "MODEL_NOT_CONFIGURED"
        assert budget.iterations == 0
        assert not any(
            event["action"] == "nexus.execution.repair_context.read"
            for event in audit.events
        )
    finally:
        app.state.execution_run_store = previous_run_store
        app.state.execution_artifact_store = previous_artifact_store
        app.state.task_store = previous_task_store

def test_nonrepairing_task_cannot_consume_execution_repair_iteration(
    inspection_state, monkeypatch,
):
    audit = inspection_state
    previous_run_store = getattr(app.state, "execution_run_store", None)
    previous_artifact_store = getattr(app.state, "execution_artifact_store", None)
    previous_task_store = getattr(app.state, "task_store", None)
    app.state.execution_run_store = FakeExecutionRunStore(SimpleNamespace(
        project_id="project-1", task_id="task-1", status="failed",
    ))
    app.state.execution_artifact_store = FakeExecutionArtifactStore()
    budget = FakeRepairBudgetStore(audit)
    app.state.task_store = budget

    async def authorize_execution(*_args, **_kwargs):
        return (
            None, {"owner_issuer": "https://identity.example.test/"},
            SimpleNamespace(id="task-1", status="cancelled"),
        )

    monkeypatch.setattr(
        "odei_api.services.nexus_inspection._authorize_execution_resource",
        authorize_execution,
    )
    payload = _payload()
    payload.update({
        "execution_repair_task_id": "task-1",
        "execution_repair_run_id": "run-1",
        "execution_repair_consent": True,
    })
    try:
        response = TestClient(app).post(
            "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
            json=payload,
        )
        assert response.status_code == 409
        assert response.json()["detail"]["code"] == "TASK_NOT_REPAIRABLE"
        assert budget.iterations == 0
        assert not any(
            event["action"] == "nexus.execution.repair_context.read"
            for event in audit.events
        )
    finally:
        app.state.execution_run_store = previous_run_store
        app.state.execution_artifact_store = previous_artifact_store
        app.state.task_store = previous_task_store



def test_authenticated_stop_endpoint_requests_latest_agent_run(inspection_state):
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/conversation-1/stop",
    )
    assert response.status_code == 200, response.text
    assert response.json() == {
        "status": "stopping",
        "run_id": "run-stop-route",
        "continuation_version": 2,
        "stop_requested": True,
    }


def test_inspection_acknowledges_durable_stop_at_safe_checkpoint(
    inspection_state, monkeypatch,
):
    fake_client = FakeClient()
    lifecycle = app.state.nexus_agent_lifecycle_store
    lifecycle.auto_stop = True
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json=_payload(),
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "waiting"
    assert response.json()["resumable"] is True
    assert fake_client.responses.calls == 0
    assert len(lifecycle.stop_acknowledgements) == 1
    acknowledgement = lifecycle.stop_acknowledgements[0]
    assert acknowledgement["expected_version"] == 2
    assert acknowledgement["worker_id"] == acknowledgement["worker_lease_id"]


def test_stopped_agent_resumes_from_authenticated_encrypted_checkpoint(
    inspection_state, monkeypatch,
):
    lifecycle = app.state.nexus_agent_lifecycle_store
    lifecycle.auto_stop = True
    first_client = FakeClient()
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (first_client, "test-model"),
    )
    stopped = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json=_payload(),
    )
    assert stopped.status_code == 200, stopped.text
    assert stopped.json()["status"] == "waiting"
    assert first_client.responses.calls == 0

    class ResumeResponses:
        def __init__(self):
            self.calls = 0
            self.requests = []

        def create(self, **kwargs):
            self.calls += 1
            self.requests.append(kwargs)
            return SimpleNamespace(
                output=[{"type": "message"}],
                output_text="The Agent resumed from its saved checkpoint.",
            )

    resumed_client = SimpleNamespace(responses=ResumeResponses())
    lifecycle.auto_stop = False
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (resumed_client, "test-model"),
    )
    resumed = TestClient(app).post(
        f"/api/v1/organizations/org-1/projects/project-1/nexus/agent-runs/{stopped.json()['run_id']}/resume",
        json={
            "conversation_id": "conversation-1",
            "expected_version": stopped.json()["continuation_version"],
            "cloud_model_consent": True,
        },
    )
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()["resumed"] is True
    assert resumed.json()["run_id"] == stopped.json()["run_id"]
    assert resumed.json()["answer"] == "The Agent resumed from its saved checkpoint."
    assert resumed_client.responses.calls == 1


def test_conversation_continuation_status_is_owner_scoped_and_resumable(inspection_state):
    lifecycle = app.state.nexus_agent_lifecycle_store
    lifecycle.waiting_continuation = {"run_id": "run-waiting", "version": 7, "status": "waiting"}
    response = TestClient(app).get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/conversation-1/continuation",
    )
    assert response.status_code == 200, response.text
    assert response.json() == {
        "status": "waiting",
        "run_id": "run-waiting",
        "continuation_version": 7,
        "conversation_id": "conversation-1",
        "resumable": True,
    }



def test_resumed_agent_lease_is_closed_when_request_aborts_before_runtime(
    inspection_state, monkeypatch,
):
    from fastapi import HTTPException

    lifecycle = app.state.nexus_agent_lifecycle_store
    lifecycle.saved_continuations.append({
        "payload": {
            "stage": "before_provider",
            "history": [{"role": "user", "content": "resume this task"}],
            "tool_rounds": 0,
            "tool_calls": 0,
            "seen_call_ids": [],
            "tool_names": [],
            "model": "test-model",
            "mode": "agent",
            "workspace_files": [{"path": "src/main.py", "content": "print('ODEI')"}],
            "tool_schema_sha256": "a" * 64,
            "execution_context_sha256": "b" * 64,
        },
    })

    def provider_setup_aborts(_model_id=None):
        raise HTTPException(
            status_code=503,
            detail={"code": "MODEL_PROVIDER_UNAVAILABLE", "message": "Provider setup failed."},
        )

    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        provider_setup_aborts,
    )
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json={
            "messages": [{"role": "user", "content": "Continue the saved task"}],
            "cloud_model_consent": True,
            "conversation_id": "conversation-1",
            "mode": "agent",
            "resume_run_id": "run-resume-http-abort",
            "resume_expected_version": 7,
        },
    )

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "MODEL_PROVIDER_UNAVAILABLE"
    assert len(lifecycle.failed_continuations) == 1
    failure = lifecycle.failed_continuations[0]
    assert failure["run_id"] == "run-resume-http-abort"
    assert failure["failure_code"] == "request_aborted"
    assert failure["worker_lease_id"] == "6" * 32


def test_resumed_agent_lease_is_closed_when_saved_checkpoint_is_malformed(
    inspection_state,
):
    lifecycle = app.state.nexus_agent_lifecycle_store
    lifecycle.saved_continuations.append({
        "payload": {
            "stage": "before_provider",
            "history": [{"role": "user", "content": "resume this task"}],
            "tool_rounds": 0,
            "tool_calls": 0,
            "seen_call_ids": [],
            "tool_names": [],
            "model": "test-model",
            "mode": "agent",
            "tool_schema_sha256": "a" * 64,
            "execution_context_sha256": "b" * 64,
        },
    })

    response = TestClient(app, raise_server_exceptions=False).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json={
            "messages": [{"role": "user", "content": "Continue the saved task"}],
            "cloud_model_consent": True,
            "conversation_id": "conversation-1",
            "mode": "agent",
            "resume_run_id": "run-resume-malformed-checkpoint",
            "resume_expected_version": 7,
        },
    )

    assert response.status_code == 500
    assert len(lifecycle.failed_continuations) == 1
    failure = lifecycle.failed_continuations[0]
    assert failure["run_id"] == "run-resume-malformed-checkpoint"
    assert failure["failure_code"] == "resume_initialization_failed"
    assert failure["worker_lease_id"] == "6" * 32

