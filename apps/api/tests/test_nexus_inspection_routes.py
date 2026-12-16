"""Authenticated NEXUS inspection uses the governed registry and durable audit sink."""
import hashlib
import io
import threading
import time
import zipfile
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from odei_api.main import app
from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.tasks import TaskStepStatus
from odei_api.services.workspace_snapshots import WorkspaceSnapshotIngestor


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
        self.appended = []
        self.messages = []

    async def get_for_owner(self, **_kwargs):
        return {"messages": list(self.messages), "version": self.version}

    async def append(self, **kwargs):
        self.appended.append(kwargs)
        self.version += 1
        self.messages.append({
            "role": kwargs["role"],
            "content": kwargs["content"],
            "mode": kwargs.get("mode", "ask"),
        })
        return {"version": self.version, "messages": list(self.messages)}


class FakeResponses:
    def __init__(self):
        self.calls = 0
        self.requests = []

    def create(self, **kwargs):
        self.requests.append(kwargs)
        self.calls += 1
        if self.calls == 1:
            return SimpleNamespace(
                output=[SimpleNamespace(
                    type="function_call",
                    name="read_attached_excerpt",
                    arguments='{"path":"src/main.py"}',
                    call_id="read_call_1",
                )],
                output_text="",
            )
        return SimpleNamespace(output=[SimpleNamespace(type="message")],
                               output_text="The file prints ODEI.")


class FakeClient:
    def __init__(self):
        self.responses = FakeResponses()


class FakeMcpResponses:
    def __init__(self):
        self.calls = 0
        self.requests = []

    def create(self, **kwargs):
        self.requests.append(kwargs)
        self.calls += 1
        if self.calls == 1:
            return SimpleNamespace(
                output=[SimpleNamespace(
                    type="function_call",
                    name="mcp_docs_search",
                    arguments='{"query":"ODEI"}',
                    call_id="mcp_call_1",
                )],
                output_text="",
            )
        return SimpleNamespace(output=[SimpleNamespace(type="message")],
                               output_text="The approved documentation tool found the ODEI reference.")


class FakeMcpClient:
    def __init__(self):
        self.responses = FakeMcpResponses()


class FakeMcpGateway:
    def __init__(self):
        self.calls = []

    def catalogue(self):
        return [{
            "name": "mcp_docs_search",
            "description": "Search the approved documentation corpus.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "minLength": 1, "maxLength": 200}},
                "required": ["query"],
                "additionalProperties": False,
            },
            "server_id": "docs",
            "tool_name": "search_docs",
            "schema_sha256": "a" * 64,
        }]

    def call_tool(self, server_id, tool_name, arguments):
        self.calls.append((server_id, tool_name, arguments))
        return "Read-only documentation result."


class FakeParentMcpGrantStore:
    def __init__(self):
        self.grants = []
        self.consumed = 0

    async def list_active_for_parent(self, **binding):
        now = datetime.now(timezone.utc)
        return [dict(item) for item in self.grants if
            all(item.get(key) == binding[key] for key in (
                "organization_id", "project_id", "parent_task_id", "child_id",
            ))
            and item.get("status") == "active"
            and item.get("expires_at") > now]

    async def grant(self, **kwargs):
        record = {
            **{key: value for key, value in kwargs.items() if key != "session"},
            "grant_id": "grant-parent-1", "calls_used": 0, "status": "active",
            "created_at": datetime.now(timezone.utc), "revoked_at": None,
        }
        self.grants = [item for item in self.grants if not (
            item.get("organization_id") == record["organization_id"]
            and item.get("project_id") == record["project_id"]
            and item.get("child_id") == record["child_id"]
            and item.get("server_id") == record["server_id"]
            and item.get("tool_name") == record["tool_name"]
            and item.get("status") == "active"
        )]
        self.grants.append(record)
        return dict(record)

    async def revoke(self, **kwargs):
        grant = next((item for item in self.grants if
            item.get("organization_id") == kwargs["organization_id"]
            and item.get("project_id") == kwargs["project_id"]
            and item.get("child_id") == kwargs["child_id"]
            and item.get("grant_id") == kwargs["grant_id"]
            and item.get("status") == "active"), None)
        if grant is None:
            from odei_api.services.mcp_grants import McpGrantError
            raise McpGrantError("not active")
        grant["status"] = "revoked"
        grant["revoked_by_issuer"] = kwargs["revoked_by_issuer"]
        grant["revoked_by_subject"] = kwargs["revoked_by_subject"]
        return dict(grant)

    async def authorize(self, **binding):
        now = datetime.now(timezone.utc)
        return any(item.get("status") == "active"
            and item.get("expires_at") > now
            and all(item.get(key) == binding[key] for key in (
                "organization_id", "project_id", "parent_task_id", "child_id",
                "actor_issuer", "actor_subject", "server_id", "tool_name", "schema_sha256",
            )) for item in self.grants)

    async def consume(self, **binding):
        for item in self.grants:
            if (item.get("status") == "active"
                and item.get("expires_at") > datetime.now(timezone.utc)
                and item.get("calls_used", 0) < item.get("max_calls", 0)
                and all(item.get(key) == binding[key] for key in (
                    "organization_id", "project_id", "parent_task_id", "child_id",
                    "actor_issuer", "actor_subject", "server_id", "tool_name", "schema_sha256",
                ))):
                item["calls_used"] += 1
                self.consumed += 1
                return True
        return False


class FakeTransaction:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return False


class FakeMongoSession:
    async def start_transaction(self):
        return FakeTransaction()


class FakeMongoClient:
    def start_session(self):
        return FakeMongoSessionContext()


class FakeMongoSessionContext:
    async def __aenter__(self):
        return FakeMongoSession()

    async def __aexit__(self, *_args):
        return False


class FakeStream:
    def __init__(self, events):
        self.events = events

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def __iter__(self):
        return iter(self.events)


class FakeStreamingResponses:
    def __init__(self):
        self.requests = []

    def stream(self, **kwargs):
        self.requests.append(kwargs)
        return FakeStream([
            SimpleNamespace(type="response.output_text.delta", delta="A safe streamed answer."),
            SimpleNamespace(type="response.completed"),
        ])


class FakeStreamingClient:
    def __init__(self):
        self.responses = FakeStreamingResponses()


@pytest.fixture
def inspection_state(monkeypatch):
    previous = {
        "audit_event_store": getattr(app.state, "audit_event_store", None),
        "conversation_store": getattr(app.state, "conversation_store", None),
        "patch_proposal_store": getattr(app.state, "patch_proposal_store", None),
        "execution_run_store": getattr(app.state, "execution_run_store", None),
        "execution_artifact_store": getattr(app.state, "execution_artifact_store", None),
        "task_store": getattr(app.state, "task_store", None),
        "repository_index_store": getattr(app.state, "repository_index_store", None),
        "workspace_snapshot_store": getattr(app.state, "workspace_snapshot_store", None),
        "nexus_parent_run_store": getattr(app.state, "nexus_parent_run_store", None),
        "nexus_parent_mcp_grant_store": getattr(app.state, "nexus_parent_mcp_grant_store", None),
        "nexus_mcp_gateway": getattr(app.state, "nexus_mcp_gateway", None),
        "nexus_mcp_grant_store": getattr(app.state, "nexus_mcp_grant_store", None),
        "mongo_client": getattr(app.state, "mongo_client", None),
    }
    audit = FakeAuditStore()
    app.state.audit_event_store = audit
    app.state.conversation_store = FakeConversationStore()
    app.state.nexus_mcp_gateway = None
    app.state.nexus_mcp_grant_store = None
    app.state.mongo_client = None
    app.state.nexus_parent_run_store = None
    app.state.nexus_parent_mcp_grant_store = None
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        subject="user-1", issuer="https://identity.example.test/",
    )

    async def authorize_project(*_args, **_kwargs):
        return {
            "owner_issuer": "https://identity.example.test/",
            "owner_subject": "user-1",
        }

    from odei_api.services import nexus_inspection, nexus_tasks
    monkeypatch.setattr(nexus_inspection, "_authorize_project", authorize_project)
    monkeypatch.setattr(nexus_tasks, "_authorize_project", authorize_project)
    try:
        yield audit
    finally:
        app.dependency_overrides.pop(get_current_principal, None)
        for key, value in previous.items():
            setattr(app.state, key, value)


@pytest.mark.asyncio
async def test_agent_runtime_cancellation_observes_http_client_disconnect(monkeypatch):
    from odei_api.services import nexus_inspection
    from odei_api.services.agent_runtime import AgentRunCancelled

    started = threading.Event()

    def blocking_agent(_client, **kwargs):
        started.set()
        deadline = time.monotonic() + 2
        while not kwargs["cancel_check"]():
            if time.monotonic() >= deadline:
                raise AssertionError("disconnect was not propagated to the agent runtime")
            time.sleep(0.01)
        raise AgentRunCancelled("client disconnected")

    class DisconnectingRequest:
        def __init__(self):
            self.checks = 0

        async def is_disconnected(self):
            self.checks += 1
            return self.checks >= 2

    monkeypatch.setattr(nexus_inspection, "run_nexus_agent", blocking_agent)
    request = DisconnectingRequest()
    with pytest.raises(AgentRunCancelled, match="client disconnected"):
        await nexus_inspection._run_agent_with_disconnect(request, object())
    assert started.is_set()
    assert request.checks >= 2


async def test_agent_runtime_cancellation_observes_lost_parent_run_lease(monkeypatch):
    from odei_api.services import nexus_inspection
    from odei_api.services.agent_runtime import AgentRunCancelled

    started = threading.Event()

    def blocking_agent(_client, **kwargs):
        started.set()
        deadline = time.monotonic() + 2
        while not kwargs["cancel_check"]():
            if time.monotonic() >= deadline:
                raise AssertionError("lease loss was not propagated to the agent runtime")
            time.sleep(0.01)
        raise AgentRunCancelled("parent run lease lost")

    class ConnectedRequest:
        async def is_disconnected(self):
            return False

    monkeypatch.setattr(nexus_inspection, "run_nexus_agent", blocking_agent)
    with pytest.raises(AgentRunCancelled, match="parent run lease lost"):
        await nexus_inspection._run_agent_with_disconnect(
            ConnectedRequest(), object(), external_cancel_check=lambda: True,
        )
    assert started.is_set()


def _payload():
    return {
        "messages": [{"role": "user", "content": "Explain the attached source"}],
        "workspace_files": [{"path": "src/main.py", "content": "print('ODEI')"}],
        "cloud_model_consent": True,
        "conversation_id": "conversation-1",
        "mode": "agent",
    }


def test_streaming_chat_route_persists_turn_and_emits_completion_contract(
    inspection_state, monkeypatch,
):
    audit = inspection_state
    fake_client = FakeStreamingClient()
    monkeypatch.setattr(
        "odei_api.services.nexus_tasks.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )
    payload = {**_payload(), "mode": "ask"}
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/stream",
        json=payload,
    )
    assert response.status_code == 200, response.text
    assert "event: delta\ndata: {\"delta\":\"A safe streamed answer.\"}" in response.text
    assert "event: done" in response.text
    assert "\"conversation_persisted\":true" in response.text
    assert "\"tools_executed\":0" in response.text
    saved = app.state.conversation_store.appended
    assert [item["role"] for item in saved] == ["user", "assistant"]
    assert saved[-1]["content"] == "A safe streamed answer."
    assert fake_client.responses.requests[0]["store"] is False
    assert "tools" not in fake_client.responses.requests[0]
    assert [event["outcome"] for event in audit.events if event["action"] == "nexus.chat.request"] == ["started", "success"]


def test_streaming_chat_route_does_not_persist_assistant_after_provider_failure(
    inspection_state, monkeypatch,
):
    audit = inspection_state
    fake_client = FakeStreamingClient()
    monkeypatch.setattr(
        "odei_api.services.nexus_tasks.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )

    def failed_stream(*_args, **_kwargs):
        raise RuntimeError("provider request failed")

    monkeypatch.setattr(
        "odei_api.services.nexus_tasks.stream_nexus_chat",
        failed_stream,
    )
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/stream",
        json={**_payload(), "mode": "ask"},
    )
    assert response.status_code == 200
    assert "event: error" in response.text
    saved = app.state.conversation_store.appended
    assert [item["role"] for item in saved] == ["user"]
    outcomes = [
        event["outcome"] for event in audit.events
        if event["action"] == "nexus.chat.request"
    ]
    assert outcomes == ["started", "failure"]


def test_streaming_chat_route_rejects_agent_mode_before_provider_call(
    inspection_state, monkeypatch,
):
    fake_client = FakeStreamingClient()
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/stream",
        json=_payload(),
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "NEXUS_MODE_FORBIDDEN"
    assert fake_client.responses.requests == []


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


def test_project_chat_does_not_expose_deployment_global_mcp_tools(
    inspection_state, monkeypatch,
):
    class GlobalMcpGateway:
        configured = True

        def __init__(self):
            self.calls = 0

        def agent_tools(self):
            self.calls += 1
            raise AssertionError("ungranted deployment-global MCP tools must not be exposed")

    gateway = GlobalMcpGateway()
    monkeypatch.setattr(app.state, "nexus_mcp_gateway", gateway, raising=False)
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
    assert gateway.calls == 0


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


def make_repair_task(
    *, status="repairing", repair_iterations=0, step_status=TaskStepStatus.FAILED,
):
    return SimpleNamespace(
        id="task-1", status=status, repair_iterations=repair_iterations,
        plan_steps=(SimpleNamespace(
            id="verify", title="Verify build", status=step_status,
            acceptance_criteria=("Build succeeds",),
            execution_id="run-1", idempotency_key="idem-1",
        ),),
    )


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
    app.state.execution_run_store = FakeExecutionRunStore(SimpleNamespace(
        project_id="project-1", task_id="task-1", status="failed",
        id="run-1", plan_step_id="verify", idempotency_key="idem-1",
    ))
    app.state.execution_artifact_store = FakeExecutionArtifactStore()

    async def authorize_execution(*_args, **_kwargs):
        return (
            None, {"owner_issuer": "https://identity.example.test/"}, make_repair_task(),
        )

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



def test_execution_repair_proposals_do_not_consume_applied_repair_budget(
    inspection_state, monkeypatch,
):
    audit = inspection_state
    previous_run_store = getattr(app.state, "execution_run_store", None)
    previous_artifact_store = getattr(app.state, "execution_artifact_store", None)
    app.state.execution_run_store = FakeExecutionRunStore(SimpleNamespace(
        project_id="project-1", task_id="task-1", status="failed",
        id="run-1", plan_step_id="verify", idempotency_key="idem-1",
    ))
    app.state.execution_artifact_store = FakeExecutionArtifactStore()

    async def authorize_execution(*_args, **_kwargs):
        return (None, {"owner_issuer": "https://identity.example.test/"}, make_repair_task())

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
        for expected in (1, 1, 1):
            response = client.post(
                "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
                json=payload,
            )
            assert response.status_code == 200, response.text
            assert response.json()["repair_iteration"] == expected
        repair_events = [event for event in audit.events if event["action"] == "nexus.execution.repair_context.read"]
        assert [event["metadata"]["repair_iteration"] for event in repair_events] == [1, 1, 1]
    finally:
        app.state.execution_run_store = previous_run_store
        app.state.execution_artifact_store = previous_artifact_store

def test_execution_repair_proposal_is_blocked_when_applied_budget_is_exhausted(
    inspection_state, monkeypatch,
):
    audit = inspection_state
    previous_run_store = getattr(app.state, "execution_run_store", None)
    previous_artifact_store = getattr(app.state, "execution_artifact_store", None)
    app.state.execution_run_store = FakeExecutionRunStore(SimpleNamespace(
        project_id="project-1", task_id="task-1", status="failed",
        id="run-1", plan_step_id="verify", idempotency_key="idem-1",
    ))
    app.state.execution_artifact_store = FakeExecutionArtifactStore()

    async def authorize_execution(*_args, **_kwargs):
        return (
            None, {"owner_issuer": "https://identity.example.test/"},
            make_repair_task(repair_iterations=3),
        )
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
        assert response.status_code == 409
        assert response.json()["detail"]["code"] == "EXECUTION_REPAIR_LIMIT_REACHED"
        assert fake_client.responses.calls == 0
        assert not any(event["action"] == "nexus.execution.repair_context.read" for event in audit.events)
    finally:
        app.state.execution_run_store = previous_run_store
        app.state.execution_artifact_store = previous_artifact_store


def test_stale_failed_run_cannot_generate_repair_after_step_was_rearmed(
    inspection_state, monkeypatch,
):
    previous_run_store = getattr(app.state, "execution_run_store", None)
    previous_artifact_store = getattr(app.state, "execution_artifact_store", None)
    app.state.execution_run_store = FakeExecutionRunStore(SimpleNamespace(
        project_id="project-1", task_id="task-1", status="failed",
        id="run-1", plan_step_id="verify", idempotency_key="idem-1",
    ))
    app.state.execution_artifact_store = FakeExecutionArtifactStore()
    async def authorize_execution(*_args, **_kwargs):
        return (None, {"owner_issuer": "https://identity.example.test/"},
                make_repair_task(step_status=TaskStepStatus.READY))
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
        assert response.status_code == 409
        assert response.json()["detail"]["code"] == "EXECUTION_NOT_CURRENT_FAILED_STEP"
        assert fake_client.responses.calls == 0
    finally:
        app.state.execution_run_store = previous_run_store
        app.state.execution_artifact_store = previous_artifact_store


def test_missing_conversation_does_not_consume_execution_repair_iteration(
    inspection_state, monkeypatch,
):
    audit = inspection_state
    previous_run_store = getattr(app.state, "execution_run_store", None)
    previous_artifact_store = getattr(app.state, "execution_artifact_store", None)
    app.state.execution_run_store = FakeExecutionRunStore(SimpleNamespace(
        project_id="project-1", task_id="task-1", status="failed",
        id="run-1", plan_step_id="verify", idempotency_key="idem-1",
    ))
    app.state.execution_artifact_store = FakeExecutionArtifactStore()

    async def authorize_execution(*_args, **_kwargs):
        return (None, {"owner_issuer": "https://identity.example.test/"}, make_repair_task())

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
        assert not any(
            event["action"] == "nexus.execution.repair_context.read"
            for event in audit.events
        )
    finally:
        app.state.execution_run_store = previous_run_store
        app.state.execution_artifact_store = previous_artifact_store

def test_unconfigured_model_does_not_consume_execution_repair_iteration(
    inspection_state, monkeypatch,
):
    from odei_api.model_client import ModelConfigurationError

    audit = inspection_state
    previous_run_store = getattr(app.state, "execution_run_store", None)
    previous_artifact_store = getattr(app.state, "execution_artifact_store", None)
    app.state.execution_run_store = FakeExecutionRunStore(SimpleNamespace(
        project_id="project-1", task_id="task-1", status="failed",
        id="run-1", plan_step_id="verify", idempotency_key="idem-1",
    ))
    app.state.execution_artifact_store = FakeExecutionArtifactStore()

    async def authorize_execution(*_args, **_kwargs):
        return (None, {"owner_issuer": "https://identity.example.test/"}, make_repair_task())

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
        assert not any(
            event["action"] == "nexus.execution.repair_context.read"
            for event in audit.events
        )
    finally:
        app.state.execution_run_store = previous_run_store
        app.state.execution_artifact_store = previous_artifact_store

def test_nonrepairing_task_cannot_consume_execution_repair_iteration(
    inspection_state, monkeypatch,
):
    audit = inspection_state
    previous_run_store = getattr(app.state, "execution_run_store", None)
    previous_artifact_store = getattr(app.state, "execution_artifact_store", None)
    app.state.execution_run_store = FakeExecutionRunStore(SimpleNamespace(
        project_id="project-1", task_id="task-1", status="failed",
        id="run-1", plan_step_id="verify", idempotency_key="idem-1",
    ))
    app.state.execution_artifact_store = FakeExecutionArtifactStore()

    async def authorize_execution(*_args, **_kwargs):
        return (
            None, {"owner_issuer": "https://identity.example.test/"},
            make_repair_task(status="cancelled"),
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
        assert not any(
            event["action"] == "nexus.execution.repair_context.read"
            for event in audit.events
        )
    finally:
        app.state.execution_run_store = previous_run_store
        app.state.execution_artifact_store = previous_artifact_store




def test_completed_run_with_failed_acceptance_verification_can_prepare_repair_context(
    inspection_state, monkeypatch,
):
    from types import SimpleNamespace

    audit = inspection_state
    previous_run_store = getattr(app.state, "execution_run_store", None)
    previous_artifact_store = getattr(app.state, "execution_artifact_store", None)
    app.state.execution_run_store = FakeExecutionRunStore(SimpleNamespace(
        project_id="project-1", task_id="task-1", status="completed",
        id="run-1", plan_step_id="verify", idempotency_key="idem-1",
    ))

    class CompletedVerificationFailureArtifactStore:
        async def get_for_tenant(self, **_kwargs):
            return {
                "exit_code": 0, "duration_ms": 1200, "timed_out": False,
                "stdout": "FAILED acceptance: Build succeeded but acceptance output is missing",
                "stderr": "",
            }

    app.state.execution_artifact_store = CompletedVerificationFailureArtifactStore()

    async def authorize_execution(*_args, **_kwargs):
        return (
            None, {"owner_issuer": "https://identity.example.test/"}, make_repair_task(),
        )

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
        assert "ACCEPTANCE_VERIFICATION_FAILED" in first_input
        assert "Build succeeded but acceptance output is missing" in first_input
        repair_audit = next(
            event for event in audit.events
            if event["action"] == "nexus.execution.repair_context.read"
        )
        assert repair_audit["metadata"]["category"] == "verification_failed"
    finally:
        app.state.execution_run_store = previous_run_store
        app.state.execution_artifact_store = previous_artifact_store



def test_model_repair_proposal_is_bound_to_failed_execution_provenance(
    inspection_state, monkeypatch,
):
    from datetime import datetime, timezone
    from types import SimpleNamespace

    audit = inspection_state
    previous_run_store = getattr(app.state, "execution_run_store", None)
    previous_artifact_store = getattr(app.state, "execution_artifact_store", None)
    previous_proposal_store = getattr(app.state, "patch_proposal_store", None)
    app.state.execution_run_store = FakeExecutionRunStore(SimpleNamespace(
        project_id="project-1", task_id="task-1", status="completed",
        id="run-1", plan_step_id="verify", idempotency_key="idem-1",
        snapshot_sha256="a" * 64,
    ))

    class RepairArtifactStore:
        async def get_for_tenant(self, **_kwargs):
            return {
                "artifact_id": "artifact-1",
                "exit_code": 0, "duration_ms": 1200, "timed_out": False,
                "stdout": "FAILED acceptance: Build succeeded but acceptance output is missing",
                "stderr": "",
            }

    class ProposalStore:
        async def get_by_source_run(self, **_kwargs):
            return None

        async def create(self, **values):
            now = datetime.now(timezone.utc)
            return {
                **values, "status": "pending", "version": 0,
                "created_at": now, "updated_at": now,
            }

    class RepairResponses:
        def __init__(self):
            self.calls = 0
            self.requests = []

        def create(self, **kwargs):
            self.requests.append(kwargs)
            self.calls += 1
            if self.calls == 1:
                return SimpleNamespace(output=[SimpleNamespace(
                    type="function_call", name="read_attached_excerpt",
                    arguments='{"path":"src/main.py"}', call_id="read-1",
                )], output_text="")
            if self.calls == 2:
                return SimpleNamespace(output=[SimpleNamespace(
                    type="function_call", name="propose_attached_file_change",
                    arguments="{\"path\":\"src/main.py\",\"content\":\"print(\\\"ODEI Studio\\\")\"}",
                    call_id="propose-1",
                )], output_text="")
            return SimpleNamespace(output=[SimpleNamespace(type="message")],
                                   output_text="Prepared a bounded repair proposal.")

    class RepairClient:
        def __init__(self):
            self.responses = RepairResponses()

    app.state.execution_artifact_store = RepairArtifactStore()
    app.state.patch_proposal_store = ProposalStore()

    async def authorize_execution(*_args, **_kwargs):
        return (
            None, {"owner_issuer": "https://identity.example.test/"}, make_repair_task(),
        )

    monkeypatch.setattr(
        "odei_api.services.nexus_inspection._authorize_execution_resource",
        authorize_execution,
    )
    fake_client = RepairClient()
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )
    payload = _payload()
    payload["messages"][-1]["content"] = "Repair the failed build using the attached source and prepare a review-only patch."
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
        proposal = response.json()["patch_proposal"]
        assert proposal["source_run_id"] == "run-1"
        assert proposal["source_kind"] == "agent_repair"
        assert proposal["source_snapshot_sha256"] == "a" * 64
        assert proposal["application_enabled"] is False
        create_event = next(
            event for event in audit.events
            if event["action"] == "nexus.patch_proposal.create"
        )
        assert create_event["metadata"]["source_run_id"] == "run-1"
    finally:
        app.state.execution_run_store = previous_run_store
        app.state.execution_artifact_store = previous_artifact_store
        app.state.patch_proposal_store = previous_proposal_store


class FakeIndexedRepositoryStore:
    async def get_active_file_hashes(self, **_kwargs):
        content = "def require_project_access():\\n    verify_tenant_membership()\\n"
        return {"src/auth.py": hashlib.sha256(content.encode("utf-8")).hexdigest()}

    async def get_active_chunks(self, **_kwargs):
        return [{
            "path": "src/auth.py",
            "line_start": 12,
            "text": "def require_project_access():\\n    verify_tenant_membership()\\n",
            "sha256": "a" * 64,
            "revision": 3,
            "snapshot_id": "snapshot-3",
        }]


class FakeSnapshotStore:
    def __init__(self, archive, digest):
        self.archive = archive
        self.digest = digest

    async def get_archive_for_tenant(self, **_kwargs):
        return ({"sha256": self.digest, "archive_bytes": len(self.archive)}, self.archive)


class FakeIndexedResponses:
    def __init__(self):
        self.calls = 0
        self.requests = []

    def create(self, **kwargs):
        self.requests.append(kwargs)
        self.calls += 1
        if self.calls == 1:
            return SimpleNamespace(
                output=[SimpleNamespace(
                    type="function_call",
                    name="search_indexed_repository",
                    arguments='{"query":"verify_tenant_membership"}',
                    call_id="indexed_search_1",
                )],
                output_text="",
            )
        if self.calls == 2:
            return SimpleNamespace(
                output=[SimpleNamespace(
                    type="function_call",
                    name="read_indexed_repository_file",
                    arguments='{"path":"src/auth.py"}',
                    call_id="indexed_file_1",
                )],
                output_text="",
            )
        return SimpleNamespace(
            output=[SimpleNamespace(type="message")],
            output_text="The indexed repository enforces tenant membership in src/auth.py.",
        )


def test_agent_can_search_and_read_current_index_without_attached_files_after_explicit_consent(
    inspection_state, monkeypatch, tmp_path,
):
    audit = inspection_state
    app.state.repository_index_store = FakeIndexedRepositoryStore()
    source = "def require_project_access():\\n    verify_tenant_membership()\\n"
    archive_stream = io.BytesIO()
    with zipfile.ZipFile(archive_stream, "w", compression=zipfile.ZIP_DEFLATED) as archive_file:
        archive_file.writestr("src/auth.py", source)
    archive_bytes = archive_stream.getvalue()
    manifest_root = tmp_path / "manifest-root"
    manifest_root.mkdir()
    manifest = WorkspaceSnapshotIngestor(manifest_root).ingest(archive_bytes)
    app.state.workspace_snapshot_store = FakeSnapshotStore(archive_bytes, manifest.sha256)

    async def current_index(*_args, **_kwargs):
        return {
            "revision": 3,
            "snapshot_id": "snapshot-3",
            "snapshot_sha256": manifest.sha256,
        }

    monkeypatch.setattr(
        "odei_api.services.nexus_inspection._require_current_index",
        current_index,
    )
    fake_client = SimpleNamespace(responses=FakeIndexedResponses())
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )
    payload = {
        **_payload(),
        "workspace_files": [],
        "cloud_repository_context_consent": True,
    }
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json=payload,
    )
    assert response.status_code == 200, response.text
    assert response.json()["tool_names"] == ["search_indexed_repository", "read_indexed_repository_file"]
    assert "tenant membership" in response.json()["answer"]
    assert any(
        event["action"] == "nexus.repository_context.attach"
        and event["target_id"] == "snapshot-3"
        and event["metadata"]["revision"] == 3
        for event in audit.events
    )
    request_tools = fake_client.responses.requests[0]["tools"]
    assert "search_indexed_repository" in {item["name"] for item in request_tools}
    assert "run_shell" not in {item["name"] for item in request_tools}


class FakeIndexedProposalStore:
    async def create(self, **values):
        now = __import__("datetime").datetime.now(__import__("datetime").timezone.utc)
        return {
            **values,
            "status": "pending",
            "version": 0,
            "created_at": now,
            "updated_at": now,
        }


class FakeIndexedProposalResponses:
    def __init__(self):
        self.calls = 0

    def create(self, **_kwargs):
        self.calls += 1
        if self.calls == 1:
            return SimpleNamespace(
                output=[SimpleNamespace(
                    type="function_call", name="read_indexed_repository_file",
                    arguments='{"path":"src/auth.py"}', call_id="read_for_patch",
                )],
                output_text="",
            )
        if self.calls == 2:
            return SimpleNamespace(
                output=[SimpleNamespace(
                    type="function_call", name="propose_indexed_repository_file_change",
                    arguments='{"path":"src/auth.py","content":"def require_project_access():\\\\n    return verify_tenant_membership()\\\\n"}',
                    call_id="propose_indexed_patch",
                )],
                output_text="",
            )
        return SimpleNamespace(
            output=[SimpleNamespace(type="message")],
            output_text="I prepared a review-only proposal for src/auth.py.",
        )


def test_agent_can_propose_review_only_change_from_indexed_snapshot_file(
    inspection_state, monkeypatch, tmp_path,
):
    audit = inspection_state
    app.state.repository_index_store = FakeIndexedRepositoryStore()
    source = "def require_project_access():\\n    verify_tenant_membership()\\n"
    archive_stream = io.BytesIO()
    with zipfile.ZipFile(archive_stream, "w", compression=zipfile.ZIP_DEFLATED) as archive_file:
        archive_file.writestr("src/auth.py", source)
    archive_bytes = archive_stream.getvalue()
    manifest_root = tmp_path / "proposal-manifest-root"
    manifest_root.mkdir()
    manifest = WorkspaceSnapshotIngestor(manifest_root).ingest(archive_bytes)
    app.state.workspace_snapshot_store = FakeSnapshotStore(archive_bytes, manifest.sha256)
    app.state.patch_proposal_store = FakeIndexedProposalStore()

    async def current_index(*_args, **_kwargs):
        return {
            "revision": 3, "snapshot_id": "snapshot-3",
            "snapshot_sha256": manifest.sha256,
        }

    monkeypatch.setattr(
        "odei_api.services.nexus_inspection._require_current_index",
        current_index,
    )
    fake_client = SimpleNamespace(responses=FakeIndexedProposalResponses())
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json={
            **_payload(),
            "workspace_files": [],
            "cloud_repository_context_consent": True,
        },
    )
    assert response.status_code == 200, response.text
    proposal = response.json()["patch_proposal"]
    assert proposal["status"] == "pending"
    assert proposal["file_count"] == 1
    assert proposal["application_enabled"] is False
    assert proposal["can_decide"] is True
    assert any(event["action"] == "nexus.patch_proposal.create" for event in audit.events)
    assert "I prepared a review-only proposal" in response.json()["answer"]


class FakeTaskPlanResponses:
    def __init__(self):
        self.calls = 0
        self.requests = []

    def create(self, **kwargs):
        self.requests.append(kwargs)
        self.calls += 1
        if self.calls == 1:
            return SimpleNamespace(
                output=[SimpleNamespace(
                    type="function_call",
                    name="create_nexus_execution_plan",
                    arguments='{"task":"Implement the project authorization hardening described in the request"}',
                    call_id="create_plan_1",
                )],
                output_text="",
            )
        return SimpleNamespace(
            output=[SimpleNamespace(type="message")],
            output_text="I created a durable plan and it is awaiting owner approval.",
        )


def test_agent_creates_durable_approval_gated_task_plan_in_chat(
    inspection_state, monkeypatch,
):
    captured = []

    async def create_plan(payload, request, *, organization_id, project_id, principal):
        captured.append({
            "payload": payload,
            "organization_id": organization_id,
            "project_id": project_id,
            "principal": principal,
        })
        return {
            "task_id": "task-agent-plan-1",
            "organization_id": organization_id,
            "project_id": project_id,
            "owner_id": "owner-1",
            "goal": payload.task,
            "status": "awaiting_approval",
            "plan": "Inspect authorization, implement the fix, and verify it.",
            "plan_steps": [{
                "id": "inspect", "capability_id": "workspace.inspect",
                "title": "Inspect authorization", "description": "Inspect relevant code",
                "depends_on": [], "acceptance_criteria": ["Authorization boundary is verified"],
                "status": "ready", "attempts": 0, "output_summary": None,
                "verified_criteria": [], "evidence_refs": [],
                "execution_id": None, "idempotency_key": "plan-1",
                "updated_at": None,
            }],
            "final_report": None, "repair_iterations": 0,
            "autonomous_continuation": {
                "enabled": False, "granted_at": None, "revoked_at": None,
                "workspace_upload_consent": False, "execution_consent": False,
            },
            "version": 0, "created_at": "2026-12-12T00:00:00Z",
            "updated_at": "2026-12-12T00:00:00Z",
        }

    monkeypatch.setattr("odei_api.services.nexus_inspection.create_project_task", create_plan)
    fake_client = SimpleNamespace(responses=FakeTaskPlanResponses())
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json=_payload(),
    )
    assert response.status_code == 200, response.text
    task_plan = response.json()["task_plan"]
    assert task_plan["task_id"] == "task-agent-plan-1"
    assert task_plan["status"] == "awaiting_approval"
    assert task_plan["version"] == 0
    assert captured[0]["payload"].cloud_model_consent is True
    assert captured[0]["payload"].cloud_repository_context_consent is False
    assert "src/main.py" in captured[0]["payload"].project_context
    assert "create_nexus_execution_plan" in response.json()["tool_names"]
    assert "awaiting_project_owner_approval" in str(fake_client.responses.requests[0]["tools"])
    assert "execution_started" in str(fake_client.responses.requests[0]["tools"])


def test_agent_rejects_indexed_context_without_explicit_repository_consent(
    inspection_state, monkeypatch,
):
    fake_client = FakeClient()
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )
    payload = {**_payload(), "workspace_files": []}
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json=payload,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "ATTACHED_EXCERPT_REQUIRED"
    assert fake_client.responses.calls == 0


@pytest.mark.parametrize(
    ("task_conversation_id", "expected_status"),
    [("conversation-1", 200), ("different-conversation", 409)],
)
def test_parent_agent_dispatches_only_owner_granted_mcp_tool_for_prepared_run(
    inspection_state, monkeypatch, task_conversation_id, expected_status,
):
    audit = inspection_state
    calls = []

    class ParentRunStore:
        def __init__(self):
            self.record = {
                "run_id": "parent-run-1", "task_id": "task-1",
                "conversation_id": "conversation-1", "status": "prepared",
            }

        async def get_for_owner(self, **binding):
            if (
                binding["organization_id"] == "org-1"
                and binding["project_id"] == "project-1"
                and binding["task_id"] == "task-1"
                and binding["run_id"] == "parent-run-1"
                and binding["actor_subject"] == "user-1"
            ):
                return dict(self.record)
            return None

        async def start(self, **_binding):
            assert self.record["status"] == "prepared"
            self.record["status"] = "running"
            self.record["lease_generation"] = 1
            return dict(self.record)

        async def finish(self, **binding):
            self.record["status"] = binding["status"]
            return dict(self.record)

    class ParentGrantStore:
        async def authorize(self, **binding):
            return (
                binding["parent_task_id"] == "task-1"
                and binding["parent_run_id"] == "parent-run-1"
                and binding["actor_subject"] == "user-1"
                and binding["schema_sha256"] == "a" * 64
            )

        async def consume(self, **binding):
            calls.append(("consume", binding["tool_name"]))
            return True

        async def revoke_all_for_run(self, **_binding):
            calls.append(("revoke-all", "parent-run"))
            return 1

    class ParentGateway:
        def agent_tools(self):
            return [{
                "name": "mcp_docs_search_docs",
                "description": "Owner-granted read-only documentation search.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "minLength": 1, "maxLength": 100},
                        "limit": {"type": "integer", "minimum": 1, "maximum": 20},
                    },
                    "required": ["query"],
                    "additionalProperties": False,
                },
                "handler": lambda arguments: calls.append(("invoke", arguments["query"])) or "Found docs.",
                "_server_id": "docs",
                "_tool_name": "search_docs",
                "_schema_sha256": "a" * 64,
            }]

    class FakeTransaction:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return False

    class FakeSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return False

        async def start_transaction(self):
            return FakeTransaction()

    class FakeMongoClient:
        def start_session(self):
            return FakeSession()

    class McpResponses:
        def __init__(self):
            self.calls = 0
            self.requests = []

        def create(self, **kwargs):
            self.requests.append(kwargs)
            self.calls += 1
            if self.calls == 1:
                return SimpleNamespace(
                    output=[SimpleNamespace(
                        type="function_call", name="mcp_docs_search_docs",
                        arguments='{"query":"NEXUS policy"}', call_id="mcp-call-1",
                    )],
                    output_text="",
                )
            return SimpleNamespace(
                output=[SimpleNamespace(type="message")],
                output_text="The documentation search found relevant guidance.",
            )

    class McpClient:
        def __init__(self):
            self.responses = McpResponses()

    parent_runs = ParentRunStore()
    fake_client = McpClient()

    class ParentTaskStore:
        async def get(self, **_binding):
            return SimpleNamespace(
                project_id="project-1", status="approved",
                conversation_id=task_conversation_id,
            )

    app.state.task_store = ParentTaskStore()
    app.state.mongo_client = FakeMongoClient()
    app.state.nexus_parent_run_store = parent_runs
    app.state.nexus_parent_mcp_grant_store = ParentGrantStore()
    app.state.nexus_mcp_gateway = ParentGateway()
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )
    payload = {
        **_payload(),
        "parent_task_id": "task-1",
        "parent_run_id": "parent-run-1",
    }
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json=payload,
    )
    assert response.status_code == expected_status, response.text
    if expected_status == 409:
        assert response.json()["detail"]["code"] == "PARENT_AGENT_TASK_CONVERSATION_MISMATCH"
        assert parent_runs.record["status"] == "prepared"
        assert calls == []
        assert fake_client.responses.calls == 0
        return
    assert response.json()["parent_run_id"] == "parent-run-1"
    assert parent_runs.record["status"] == "completed"
    assert calls == [("consume", "search_docs"), ("invoke", "NEXUS policy"), ("revoke-all", "parent-run")]
    assert "mcp_docs_search_docs" in [
        item["name"] for item in fake_client.responses.requests[0]["tools"]
    ]
    assert any(event["action"] == "nexus.tool.completed" for event in audit.events)


def test_parent_agent_run_recovery_returns_only_current_owners_prepared_run_and_grants(
    inspection_state, monkeypatch,
):
    from datetime import datetime, timezone

    from odei_api.services import nexus_specialist_api

    async def authorize_project(*_args, **_kwargs):
        return {
            "owner_issuer": "https://identity.example.test/",
            "owner_subject": "user-1",
        }

    class TaskStore:
        async def get(self, **_kwargs):
            return SimpleNamespace(
                project_id="project-1", status="approved",
                conversation_id="conversation-1",
            )

    class RunStore:
        async def find_latest_recoverable_for_owner(self, **binding):
            assert binding == {
                "organization_id": "org-1", "project_id": "project-1",
                "task_id": "task-1", "conversation_id": "conversation-1",
                "actor_issuer": "https://identity.example.test/",
                "actor_subject": "user-1",
            }
            return {
                "run_id": "parent-run-1", "status": "prepared",
                "expires_at": datetime.now(timezone.utc),
            }

    class GrantStore:
        async def list_active_for_run(self, **binding):
            assert binding["actor_subject"] == "user-1"
            assert binding["parent_run_id"] == "parent-run-1"
            return [{
                "grant_id": "grant-1", "server_id": "docs",
                "tool_name": "search_docs", "schema_sha256": "a" * 64,
                "expires_at": datetime.now(timezone.utc),
            }]

    monkeypatch.setattr(nexus_specialist_api, "_authorize_project", authorize_project)
    app.state.task_store = TaskStore()
    app.state.nexus_parent_run_store = RunStore()
    app.state.nexus_parent_mcp_grant_store = GrantStore()
    response = TestClient(app).get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/tasks/task-1/"
        "agent-runs?conversation_id=conversation-1",
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["run"]["run_id"] == "parent-run-1"
    assert payload["run"]["status"] == "prepared"
    assert payload["active_grants"][0]["grant_id"] == "grant-1"




def test_parent_agent_run_recovery_reconnects_running_run_without_restoring_grants(
    inspection_state, monkeypatch,
):
    from odei_api.services import nexus_specialist_api

    async def authorize_project(*_args, **_kwargs):
        return {
            "owner_issuer": "https://identity.example.test/",
            "owner_subject": "user-1",
        }

    class TaskStore:
        async def get(self, **_kwargs):
            return SimpleNamespace(
                project_id="project-1", status="executing",
                conversation_id="conversation-1",
            )

    class RunStore:
        def __init__(self):
            self.record = {
                "run_id": "parent-run-running", "status": "running",
                "expires_at": None, "lease_expires_at": None,
            }

        async def find_latest_recoverable_for_owner(self, **_binding):
            return dict(self.record)

        async def reconcile_expired_lease(self, **_binding):
            return None

        async def get_for_owner(self, **_binding):
            return dict(self.record)

    class FakeTransaction:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return False

    class FakeSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return False

        async def start_transaction(self):
            return FakeTransaction()

    class FakeMongoClient:
        def start_session(self):
            return FakeSession()

    class GrantStore:
        async def list_active_for_run(self, **_kwargs):
            raise AssertionError("running runs must never restore MCP grants")

    monkeypatch.setattr(nexus_specialist_api, "_authorize_project", authorize_project)
    app.state.task_store = TaskStore()
    app.state.mongo_client = FakeMongoClient()
    app.state.nexus_parent_run_store = RunStore()
    app.state.nexus_parent_mcp_grant_store = GrantStore()
    response = TestClient(app).get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/tasks/task-1/"
        "agent-runs?conversation_id=conversation-1",
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["run"]["status"] == "running"
    assert payload["run"]["expires_at"] is None
    assert payload["run"]["mcp_grants"] == "not_recovered"
    assert payload["active_grants"] == []



def test_parent_agent_run_recovery_reconciles_expired_lease_and_revokes_grants(
    inspection_state, monkeypatch,
):
    from datetime import datetime, timedelta, timezone

    from odei_api.services import nexus_specialist_api

    async def authorize_project(*_args, **_kwargs):
        return {
            "owner_issuer": "https://identity.example.test/",
            "owner_subject": "user-1",
        }

    class TaskStore:
        async def get(self, **_kwargs):
            return SimpleNamespace(
                project_id="project-1", status="executing",
                conversation_id="conversation-1",
            )

    now = datetime.now(timezone.utc)
    class RunStore:
        async def find_latest_recoverable_for_owner(self, **_binding):
            return {
                "run_id": "expired-run", "status": "running",
                "expires_at": None, "lease_expires_at": now - timedelta(minutes=1),
            }

        async def reconcile_expired_lease(self, **binding):
            assert binding["run_id"] == "expired-run"
            assert binding["session"] is not None
            return {
                "run_id": "expired-run", "status": "interrupted",
                "finished_at": now, "expires_at": now + timedelta(days=30),
            }

    class FakeTransaction:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return False

    class FakeSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return False

        async def start_transaction(self):
            return FakeTransaction()

    class FakeMongoClient:
        def start_session(self):
            return FakeSession()

    class GrantStore:
        revoked = False

        async def revoke_all_for_run(self, **binding):
            assert binding["parent_run_id"] == "expired-run"
            assert binding["session"] is not None
            self.revoked = True
            return 2

        async def list_active_for_run(self, **_kwargs):
            raise AssertionError("interrupted runs must never restore MCP grants")

    monkeypatch.setattr(nexus_specialist_api, "_authorize_project", authorize_project)
    grants = GrantStore()
    app.state.task_store = TaskStore()
    app.state.mongo_client = FakeMongoClient()
    app.state.nexus_parent_run_store = RunStore()
    app.state.nexus_parent_mcp_grant_store = grants
    response = TestClient(app).get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/tasks/task-1/"
        "agent-runs?conversation_id=conversation-1",
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["run"]["status"] == "interrupted"
    assert payload["active_grants"] == []
    assert grants.revoked is True
    recovery_events = [
        event for event in inspection_state.events
        if event["action"] == "nexus.parent_run.interrupted"
    ]
    assert len(recovery_events) == 1
    assert recovery_events[0]["metadata"]["revoked_mcp_grants"] == 2


def test_parent_agent_run_recovery_rejects_non_owner(
    inspection_state, monkeypatch,
):
    from odei_api.services import nexus_specialist_api

    async def authorize_project(*_args, **_kwargs):
        return {"owner_issuer": "https://identity.example.test/", "owner_subject": "different-user"}

    monkeypatch.setattr(nexus_specialist_api, "_authorize_project", authorize_project)
    app.state.task_store = object()
    app.state.nexus_parent_run_store = object()
    app.state.nexus_parent_mcp_grant_store = object()
    response = TestClient(app).get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/tasks/task-1/"
        "agent-runs?conversation_id=conversation-1",
    )
    assert response.status_code == 403




def test_parent_mcp_grants_are_owner_scoped_audited_and_revocable(inspection_state):
    audit = inspection_state
    app.state.nexus_mcp_gateway = FakeMcpGateway()
    app.state.nexus_mcp_grant_store = FakeParentMcpGrantStore()
    app.state.mongo_client = FakeMongoClient()
    client = TestClient(app)
    base = "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/conversation-1"

    listed = client.get(base + "/mcp-tools")
    assert listed.status_code == 200, listed.text
    assert listed.json()["tools"][0]["granted"] is False

    created = client.post(base + "/mcp-grants", json={
        "server_id": "docs", "tool_name": "search_docs",
        "schema_sha256": "a" * 64, "expires_in_seconds": 3600, "max_calls": 3,
    })
    assert created.status_code == 201, created.text
    grant_id = created.json()["grant_id"]

    listed = client.get(base + "/mcp-tools")
    assert listed.status_code == 200
    assert listed.json()["tools"][0]["granted"] is True
    assert listed.json()["tools"][0]["grant"]["grant_id"] == grant_id

    revoked = client.post(base + "/mcp-grants/" + grant_id + "/revoke")
    assert revoked.status_code == 200, revoked.text
    assert revoked.json()["status"] == "revoked"
    assert [event["action"] for event in audit.events if event["action"].startswith("nexus.mcp.parent_grant.")] == [
        "nexus.mcp.parent_grant.created", "nexus.mcp.parent_grant.revoked",
    ]


def test_parent_mcp_grant_requires_current_project_owner(inspection_state, monkeypatch):
    from odei_api.services import nexus_inspection

    async def not_owner(*_args, **_kwargs):
        return {
            "owner_issuer": "https://identity.example.test/",
            "owner_subject": "different-owner",
        }

    monkeypatch.setattr(nexus_inspection, "_authorize_project", not_owner)
    app.state.nexus_mcp_gateway = FakeMcpGateway()
    app.state.nexus_mcp_grant_store = FakeParentMcpGrantStore()
    app.state.mongo_client = FakeMongoClient()
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/conversation-1/mcp-grants",
        json={"server_id": "docs", "tool_name": "search_docs", "schema_sha256": "a" * 64},
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "MCP_PARENT_OWNER_REQUIRED"


def test_parent_agent_dispatches_only_explicitly_granted_mcp_tools(inspection_state, monkeypatch):
    from odei_api.services import nexus_inspection

    audit = inspection_state
    gateway = FakeMcpGateway()
    grants = FakeParentMcpGrantStore()
    parent_task_id, child_id = nexus_inspection._parent_mcp_scope("conversation-1")
    grants.grants.append({
        "grant_id": "grant-parent-agent",
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": parent_task_id, "child_id": child_id,
        "actor_issuer": "https://identity.example.test/", "actor_subject": "user-1",
        "server_id": "docs", "tool_name": "search_docs", "schema_sha256": "a" * 64,
        "max_calls": 2, "calls_used": 0,
        "granted_by_issuer": "https://identity.example.test/",
        "granted_by_subject": "user-1", "status": "active",
        "expires_at": datetime.now(timezone.utc) + timedelta(hours=1),
    })
    app.state.nexus_mcp_gateway = gateway
    app.state.nexus_mcp_grant_store = grants
    fake_client = FakeMcpClient()
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )

    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json=_payload(),
    )

    assert response.status_code == 200, response.text
    assert "mcp_docs_search" in response.json()["tool_names"]
    assert gateway.calls == [("docs", "search_docs", {"query": "ODEI"})]
    assert grants.consumed == 1
    assert any(event["action"] == "nexus.mcp.parent_tool.consumed" for event in audit.events)
    tool_schemas = fake_client.responses.requests[0]["tools"]
    assert any(item["name"] == "mcp_docs_search" for item in tool_schemas)


def test_parent_agent_mcp_tool_is_not_exposed_after_grant_revocation(inspection_state, monkeypatch):
    from odei_api.services import nexus_inspection

    gateway = FakeMcpGateway()
    grants = FakeParentMcpGrantStore()
    parent_task_id, child_id = nexus_inspection._parent_mcp_scope("conversation-1")
    grants.grants.append({
        "grant_id": "grant-parent-revoked",
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": parent_task_id, "child_id": child_id,
        "actor_issuer": "https://identity.example.test/", "actor_subject": "user-1",
        "server_id": "docs", "tool_name": "search_docs", "schema_sha256": "a" * 64,
        "max_calls": 2, "calls_used": 0,
        "granted_by_issuer": "https://identity.example.test/",
        "granted_by_subject": "user-1", "status": "revoked",
        "expires_at": datetime.now(timezone.utc) + timedelta(hours=1),
    })
    app.state.nexus_mcp_gateway = gateway
    app.state.nexus_mcp_grant_store = grants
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
    assert gateway.calls == []
    assert grants.consumed == 0
