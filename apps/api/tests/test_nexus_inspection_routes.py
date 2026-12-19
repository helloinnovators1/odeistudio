"""Authenticated NEXUS inspection uses the governed registry and durable audit sink."""
import hashlib
import json
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from odei_api.main import app
from odei_api.security.auth import Principal, get_current_principal


class FakeAuditStore:
    def __init__(self, fail_action=None):
        self.events = []
        self.fail_action = fail_action

    async def append(self, **event):
        if event["action"] == self.fail_action:
            raise RuntimeError("audit unavailable")
        self.events.append(event)
        return event


class FakeCheckpointStore:
    def __init__(self):
        self.records = {}

    async def create(self, continuation, **scope):
        run_id = scope["run_id"]
        record = {
            "continuation": deepcopy(continuation),
            "scope": dict(scope),
            "version": 1,
            "status": "ready",
        }
        self.records[run_id] = record
        return {"run_id": run_id, "version": 1, "status": "ready"}

    async def list_for_owner(self, *, organization_id, project_id, owner_issuer, owner_subject, status=None, limit=100):
        items = []
        for run_id, record in self.records.items():
            expected = {
                "organization_id": organization_id, "project_id": project_id,
                "owner_issuer": owner_issuer, "owner_subject": owner_subject,
                "run_id": run_id,
            }
            if record["scope"] != expected:
                continue
            if record["status"] not in {"ready", "paused", "claimed"}:
                continue
            if status is not None and record["status"] != status:
                continue
            items.append({
                "run_id": run_id, "status": record["status"],
                "phase": record["continuation"].get("phase", "unknown"),
                "conversation_id": record["continuation"].get("conversation_id"),
                "lease_expires_at": record.get("lease_expires_at"),
                "version": record["version"],
                "updated_at": record.get("updated_at", "2026-12-18T00:00:00+00:00"),
                "expires_at": record.get("expires_at", "2026-12-25T00:00:00+00:00"),
            })
        return items[:limit]

    async def load(self, *, organization_id, project_id, owner_issuer, owner_subject, run_id, allow_claimed=False):
        record = self.records.get(run_id)
        if record is None or record["scope"] != {
            "organization_id": organization_id, "project_id": project_id,
            "owner_issuer": owner_issuer, "owner_subject": owner_subject,
            "run_id": run_id,
        }:
            return None
        allowed = {"ready", "paused"} | ({"claimed"} if allow_claimed else set())
        if record["status"] not in allowed:
            return None
        return (
            {"run_id": run_id, "version": record["version"], "status": record["status"]},
            deepcopy(record["continuation"]),
        )

    async def claim_for_resume(self, *, expected_version, worker_id, lease_seconds=360, **scope):
        assert 5 <= lease_seconds <= 360
        record = self.records[scope["run_id"]]
        assert record["version"] == expected_version
        assert record["scope"] == scope
        assert record["status"] in {"ready", "paused"}
        record["status"] = "claimed"
        record["worker_id"] = worker_id
        record["lease_token"] = "checkpoint-lease-token"
        record["version"] += 1
        return {
            "run_id": scope["run_id"], "version": record["version"],
            "status": "claimed", "lease_token": record["lease_token"],
        }

    async def save_claimed(self, continuation, *, lease_token, expected_version, lease_seconds=360, **scope):
        assert 5 <= lease_seconds <= 360
        record = self.records[scope["run_id"]]
        assert record["version"] == expected_version
        assert record["scope"] == scope
        assert record["status"] == "claimed"
        assert record["lease_token"] == lease_token
        record["continuation"] = deepcopy(continuation)
        record["version"] += 1
        return {
            "run_id": scope["run_id"], "version": record["version"],
            "status": "claimed", "lease_token": lease_token,
        }

    async def release(self, *, lease_token, expected_version, status, **scope):
        record = self.records[scope["run_id"]]
        assert record["version"] == expected_version
        assert record["scope"] == scope
        assert record["status"] == "claimed"
        assert record["lease_token"] == lease_token
        record["version"] += 1
        record["status"] = status
        record["lease_token"] = None
        return {"run_id": scope["run_id"], "version": record["version"], "status": status}


class FakeToolExecutionJournal:
    def __init__(self):
        self.records = {}

    @staticmethod
    def _digest(tool_name, arguments):
        encoded = json.dumps(
            {"tool_name": tool_name, "arguments": arguments},
            sort_keys=True, separators=(",", ":"), ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    async def prepare(self, *, tool_call_id, tool_name, arguments, **scope):
        record = self.records.get(tool_call_id)
        if record is not None:
            assert record["tool_name"] == tool_name
            assert record["arguments"] == arguments
            return {"version": record["version"], "status": record["status"]}
        record = {
            "tool_name": tool_name, "arguments": deepcopy(arguments),
            "scope": dict(scope), "status": "prepared", "version": 1,
        }
        self.records[tool_call_id] = record
        return {"version": 1, "status": "prepared"}

    async def begin_dispatch(self, *, tool_call_id, expected_version, **kwargs):
        # Keep the live dispatcher aligned with the journal store contract.
        assert 5 <= kwargs["lease_seconds"] <= 300
        record = self.records[tool_call_id]
        assert record["version"] == expected_version
        record["status"] = "dispatching"
        record["version"] += 1
        record["lease_token"] = "fake-lease-token"
        return {"version": record["version"], "lease_token": record["lease_token"]}

    async def complete(self, *, tool_call_id, lease_token, expected_version, result, **_kwargs):
        record = self.records[tool_call_id]
        assert record["lease_token"] == lease_token
        assert record["version"] == expected_version
        record["status"] = "succeeded"
        record["result"] = result
        record["version"] += 1
        return {"status": record["status"], "version": record["version"]}

    async def fail(self, *, tool_call_id, lease_token, expected_version, **_kwargs):
        record = self.records[tool_call_id]
        assert record["lease_token"] == lease_token
        assert record["version"] == expected_version
        record["status"] = "failed"
        record["version"] += 1
        return {"status": record["status"], "version": record["version"]}


    async def load(self, *, tool_call_id, **_scope):
        record = self.records.get(tool_call_id)
        if record is None:
            return None
        tool_name = record.get("tool_name")
        arguments = record.get("arguments", {})
        return (
            {
                "tool_call_id": tool_call_id, "status": record["status"],
                "tool_name": tool_name,
                "arguments_sha256": self._digest(tool_name, arguments),
            },
            {
                "tool_call_id": tool_call_id, "tool_name": tool_name,
                "arguments": deepcopy(arguments), "result": record.get("result"),
            },
        )

    async def skip_reconciliation_required(self, *, tool_call_id, **_scope):
        record = self.records[tool_call_id]
        assert record["status"] == "reconciliation_required"
        record["status"] = "failed"
        record["error_code"] = "OPERATOR_SKIPPED_UNCERTAIN"
        return {"status": "failed"}

    async def abandon_prepared(self, *, tool_call_id, **_scope):
        record = self.records[tool_call_id]
        assert record["status"] == "prepared"
        record["status"] = "failed"
        return {"status": "failed"}


class FakeConversationStore:
    def __init__(self):
        self.version = 0
        self.messages = []

    async def get_for_owner(self, **_kwargs):
        return {"messages": deepcopy(self.messages), "version": self.version}

    async def append(self, **kwargs):
        self.version += 1
        message = {
            "role": kwargs["role"],
            "content": kwargs["content"],
            "mode": kwargs.get("mode", "agent"),
        }
        if kwargs.get("source_id"):
            message["source_id"] = kwargs["source_id"]
        self.messages.append(message)
        return {"messages": deepcopy(self.messages), "version": self.version}


class FakeCursor:
    def sort(self, *_args, **_kwargs):
        return self

    def limit(self, *_args, **_kwargs):
        return self

    async def to_list(self, length):
        return []


class FakeStateCollection:
    def find(self, *_args, **_kwargs):
        return FakeCursor()

    async def find_one(self, *_args, **_kwargs):
        return None

    async def find_one_and_update(self, *_args, **_kwargs):
        return None

    async def update_one(self, *_args, **_kwargs):
        return SimpleNamespace(modified_count=1)


class FakeQueueCollection:
    def __init__(self):
        self.item = None

    async def find_one_and_update(self, _query, update, **_kwargs):
        if self.item is None or self.item.get("status") not in {"pending", "claimed"}:
            return None
        if self.item.get("status") == "claimed" and self.item.get("lease_expires_at") > datetime.now(timezone.utc):
            return None
        self.item.update(deepcopy(update["$set"]))
        for key, value in update.get("$inc", {}).items():
            self.item[key] = self.item.get(key, 0) + value
        return deepcopy(self.item)

    async def update_one(self, query, update, **_kwargs):
        if self.item is None or self.item.get("queue_id") != query.get("queue_id"):
            return SimpleNamespace(modified_count=0)
        if self.item.get("status") != query.get("status") or self.item.get("worker_id") != query.get("worker_id"):
            return SimpleNamespace(modified_count=0)
        self.item.update(deepcopy(update.get("$set", {})))
        for key, value in update.get("$inc", {}).items():
            self.item[key] = self.item.get(key, 0) + value
        return SimpleNamespace(modified_count=1)


class FakeStateDatabase:
    def __init__(self):
        self.queue = FakeQueueCollection()
        self.generic = FakeStateCollection()

    def __getitem__(self, name):
        return self.queue if name == "nexus_agent_queue" else self.generic


class FakeResponses:
    def __init__(self, responses=None):
        self.calls = 0
        self.requests = []
        self.queued_responses = list(responses or [])

    def create(self, **kwargs):
        self.requests.append(kwargs)
        self.calls += 1
        if self.queued_responses:
            return self.queued_responses.pop(0)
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


@pytest.fixture
def inspection_state(monkeypatch):
    previous = {
        "audit_event_store": getattr(app.state, "audit_event_store", None),
        "conversation_store": getattr(app.state, "conversation_store", None),
        "patch_proposal_store": getattr(app.state, "patch_proposal_store", None),
        "execution_run_store": getattr(app.state, "execution_run_store", None),
        "execution_artifact_store": getattr(app.state, "execution_artifact_store", None),
        "task_store": getattr(app.state, "task_store", None),
        "mongo_database": getattr(app.state, "mongo_database", None),
        "nexus_agent_checkpoint_store": getattr(app.state, "nexus_agent_checkpoint_store", None),
        "nexus_tool_execution_journal": getattr(app.state, "nexus_tool_execution_journal", None),
    }
    audit = FakeAuditStore()
    app.state.audit_event_store = audit
    app.state.conversation_store = FakeConversationStore()
    app.state.mongo_database = FakeStateDatabase()
    app.state.nexus_agent_checkpoint_store = FakeCheckpointStore()
    app.state.nexus_tool_execution_journal = FakeToolExecutionJournal()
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
    checkpoint = next(iter(app.state.nexus_agent_checkpoint_store.records.values()))
    assert checkpoint["status"] == "completed"
    assert checkpoint["worker_id"] is not None
    assert checkpoint["lease_token"] is None
    assert checkpoint["continuation"]["workspace_files"] == _payload()["workspace_files"]
    assert checkpoint["continuation"]["phase"] == "final_answer"
    journal = app.state.nexus_tool_execution_journal.records["read_call_1"]
    assert journal["status"] == "succeeded"
    assert journal["tool_name"] == "read_attached_excerpt"
    assert journal["result"]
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
    checkpoint = next(iter(app.state.nexus_agent_checkpoint_store.records.values()))
    assert checkpoint["status"] == "paused"
    assert checkpoint["lease_token"] is None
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



def _queued_message(*, status="pending", expired=True, queue_id="queue-replay-1"):
    now = datetime.now(timezone.utc)
    return {
        "queue_id": queue_id,
        "organization_id": "org-1",
        "project_id": "project-1",
        "conversation_id": "conversation-1",
        "owner_issuer": "https://identity.example.test/",
        "owner_subject": "user-1",
        "idempotency_key": "queue-idempotency-0001",
        "content": "Please include the queued acceptance test.",
        "behavior": "queue",
        "mode": "agent",
        "status": status,
        "worker_id": "crashed-worker" if status == "claimed" else None,
        "lease_expires_at": now - timedelta(seconds=60) if expired else now + timedelta(seconds=60),
        "attempts": 1 if status == "claimed" else 0,
        "version": 0,
        "created_at": now - timedelta(minutes=1),
        "updated_at": now,
    }


def test_inspection_replays_pending_queue_item_once_before_current_turn(
    inspection_state, monkeypatch,
):
    database = app.state.mongo_database
    database.queue.item = _queued_message()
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
    queued_messages = [
        item for item in app.state.conversation_store.messages
        if item.get("source_id") == "queue-replay-1"
    ]
    assert len(queued_messages) == 1
    assert queued_messages[0]["content"] == "Please include the queued acceptance test."
    assert database.queue.item["status"] == "completed"
    assert database.queue.item["attempts"] == 1


def test_inspection_recovers_expired_queue_lease_without_duplicate_append(
    inspection_state, monkeypatch,
):
    database = app.state.mongo_database
    database.queue.item = _queued_message(status="claimed", expired=True)
    app.state.conversation_store.messages.append({
        "role": "user",
        "content": "Please include the queued acceptance test.",
        "mode": "agent",
        "source_id": "queue-replay-1",
    })
    app.state.conversation_store.version = 1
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
    queued_messages = [
        item for item in app.state.conversation_store.messages
        if item.get("source_id") == "queue-replay-1"
    ]
    assert len(queued_messages) == 1
    assert database.queue.item["status"] == "completed"
    assert database.queue.item["worker_id"] is None



def test_inspection_fails_closed_when_tool_journal_is_unavailable(
    inspection_state, monkeypatch,
):
    fake_client = FakeClient()
    app.state.nexus_tool_execution_journal = None
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json=_payload(),
    )
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "NEXUS_TOOL_JOURNAL_UNAVAILABLE"
    assert fake_client.responses.calls == 0
    # Dependency preflight must not create or claim a durable run.
    assert app.state.nexus_agent_checkpoint_store.records == {}


def test_inspection_resumes_authenticated_replay_safe_checkpoint_without_duplicate_user_turn(
    inspection_state, monkeypatch,
):
    store = app.state.nexus_agent_checkpoint_store
    run_id = "resume-run-1"
    scope = {
        "organization_id": "org-1", "project_id": "project-1",
        "owner_issuer": "https://identity.example.test/",
        "owner_subject": "user-1", "run_id": run_id,
    }
    continuation = {
        "schema_version": 1, "phase": "provider_requested",
        "conversation_id": "conversation-1", "run_id": run_id,
        "mode": "agent", "model": "test-model",
        "workspace_files": [{"path": "src/main.py", "content": "print('ODEI')"}],
        "history": [{"role": "user", "content": "Explain the attached source"}],
        "tool_calls": 0, "tool_rounds": 0,
        "seen_call_ids": [], "invoked_tools": [],
    }
    store.records[run_id] = {
        "continuation": deepcopy(continuation), "scope": scope,
        "version": 4, "status": "paused",
    }
    conversation_store = app.state.conversation_store
    conversation_store.messages = [{
        "role": "user", "content": "Explain the attached source", "mode": "agent",
    }]
    conversation_store.version = 1
    fake_client = FakeClient()
    fake_client.responses = FakeResponses([
        SimpleNamespace(output=[SimpleNamespace(type="message")], output_text="Resumed safely."),
    ])
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )
    payload = _payload()
    payload["messages"] = [{"role": "user", "content": "Resume the interrupted run"}]
    payload["workspace_files"] = []
    payload["resume_run_id"] = run_id
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json=payload,
    )
    assert response.status_code == 200, response.text
    assert response.json()["answer"] == "Resumed safely."
    assert len(conversation_store.messages) == 2
    assert conversation_store.messages[0]["content"] == "Explain the attached source"
    assert conversation_store.messages[1]["content"] == "Resumed safely."
    assert store.records[run_id]["status"] == "completed"
    assert store.records[run_id]["lease_token"] is None


def test_inspection_resume_rejects_pending_tool_call_checkpoint_before_provider_call(
    inspection_state, monkeypatch,
):
    store = app.state.nexus_agent_checkpoint_store
    run_id = "pending-run-1"
    scope = {
        "organization_id": "org-1", "project_id": "project-1",
        "owner_issuer": "https://identity.example.test/",
        "owner_subject": "user-1", "run_id": run_id,
    }
    store.records[run_id] = {
        "continuation": {
            "schema_version": 1, "phase": "tool_calls_pending",
            "conversation_id": "conversation-1", "run_id": run_id,
            "mode": "agent", "model": "test-model",
            "workspace_files": [{"path": "src/main.py", "content": "print('ODEI')"}],
            "history": [{"role": "user", "content": "Explain"}],
            "tool_calls": 0, "tool_rounds": 0,
            "seen_call_ids": [], "invoked_tools": [],
        },
        "scope": scope, "version": 2, "status": "paused",
    }
    fake_client = FakeClient()
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (fake_client, "test-model"),
    )
    payload = _payload()
    payload["resume_run_id"] = run_id
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json=payload,
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "NEXUS_RESUME_RECONCILIATION_REQUIRED"
    assert fake_client.responses.calls == []



def test_agent_run_discovery_returns_only_scoped_checkpoint_metadata(
    inspection_state, monkeypatch,
):
    from odei_api.services import nexus_tool_journal_api

    store = app.state.nexus_agent_checkpoint_store
    run_id = "discoverable-run"
    store.records[run_id] = {
        "continuation": {"secret": "never expose", "conversation_id": "conversation-1"},
        "scope": {
            "organization_id": "org-1", "project_id": "project-1",
            "owner_issuer": "https://identity.example.test/",
            "owner_subject": "user-1", "run_id": run_id,
        },
        "version": 3, "status": "paused",
    }

    async def authorize(*_args, **_kwargs):
        return {
            "project_id": "project-1",
            "owner_issuer": "https://identity.example.test/",
            "owner_subject": "user-1",
        }

    monkeypatch.setattr(nexus_tool_journal_api, "_authorize_project", authorize)
    response = TestClient(app).get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/agent-runs",
        params={"status": "paused"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["items"] == [{
        "run_id": run_id, "status": "paused", "phase": "unknown",
        "conversation_id": "conversation-1", "lease_expires_at": None,
        "version": 3, "updated_at": "2026-12-18T00:00:00+00:00",
        "expires_at": "2026-12-25T00:00:00+00:00",
    }]
    assert "secret" not in response.text



def test_operator_reconciliation_skips_ambiguous_tool_without_replay(
    inspection_state, monkeypatch,
):
    from odei_api.services import nexus_tool_journal_api

    checkpoint_store = app.state.nexus_agent_checkpoint_store
    journal = app.state.nexus_tool_execution_journal
    run_id = "reconcile-run-1"
    scope = {
        "organization_id": "org-1", "project_id": "project-1",
        "owner_issuer": "https://identity.example.test/",
        "owner_subject": "user-1", "run_id": run_id,
    }
    continuation = {
        "schema_version": 1, "phase": "tool_calls_pending",
        "conversation_id": "conversation-1", "run_id": run_id,
        "mode": "agent", "model": "test-model",
        "workspace_files": [{"path": "src/main.py", "content": "print('ODEI')"}],
        "history": [{
            "type": "function_call", "name": "read_attached_excerpt",
            "call_id": "call-success", "arguments": "{}",
        }, {
            "type": "function_call", "name": "read_attached_excerpt",
            "call_id": "call-uncertain", "arguments": "{}",
        }, {
            "type": "function_call", "name": "read_attached_excerpt",
            "call_id": "call-prepared", "arguments": "{}",
        }, {
            "type": "function_call", "name": "read_attached_excerpt",
            "call_id": "call-failed", "arguments": "{}",
        }, {
            "type": "function_call", "name": "read_attached_excerpt",
            "call_id": "call-missing", "arguments": "{}",
        }],
        "pending_tool_calls": [
            {"type": "function_call", "name": "read_attached_excerpt",
             "call_id": "call-success", "arguments": "{}"},
            {"type": "function_call", "name": "read_attached_excerpt",
             "call_id": "call-uncertain", "arguments": "{}"},
            {"type": "function_call", "name": "read_attached_excerpt",
             "call_id": "call-prepared", "arguments": "{}"},
            {"type": "function_call", "name": "read_attached_excerpt",
             "call_id": "call-failed", "arguments": "{}"},
            {"type": "function_call", "name": "read_attached_excerpt",
             "call_id": "call-missing", "arguments": "{}"},
        ],
        "tool_calls": 0, "tool_rounds": 0,
        "seen_call_ids": [], "invoked_tools": [],
    }
    checkpoint_store.records[run_id] = {
        "continuation": deepcopy(continuation), "scope": scope,
        "version": 2, "status": "paused",
    }
    journal.records["call-success"] = {
        "status": "succeeded", "result": '{"items":["src/main.py"]}',
        "tool_name": "read_attached_excerpt", "arguments": {},
        "version": 3,
    }
    journal.records["call-uncertain"] = {
        "status": "reconciliation_required",
        "tool_name": "read_attached_excerpt", "arguments": {}, "version": 4,
    }
    journal.records["call-prepared"] = {
        "status": "prepared",
        "tool_name": "read_attached_excerpt", "arguments": {}, "version": 1,
    }
    journal.records["call-failed"] = {
        "status": "failed",
        "tool_name": "read_attached_excerpt", "arguments": {}, "version": 2,
    }
    # call-missing intentionally has no journal record: this is ambiguous,
    # not proof that an external operation was never dispatched.

    async def authorize(*_args, **_kwargs):
        return {
            "project_id": "project-1",
            "owner_issuer": "https://identity.example.test/",
            "owner_subject": "user-1",
        }

    monkeypatch.setattr(nexus_tool_journal_api, "_authorize_project", authorize)
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/agent-runs/"
        + run_id + "/reconcile",
        json={"decision": "skip_pending_calls"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["phase"] == "tool_results_recorded"
    assert response.json()["reconciled_call_count"] == 5
    saved = checkpoint_store.records[run_id]
    assert saved["status"] == "paused"
    assert saved["continuation"]["tool_calls"] == 5
    assert saved["continuation"]["tool_rounds"] == 1
    assert saved["continuation"]["seen_call_ids"] == ["call-failed", "call-missing", "call-prepared", "call-success", "call-uncertain"]
    assert saved["continuation"]["invoked_tools"] == ["read_attached_excerpt"]
    assert "pending_tool_calls" not in saved["continuation"]
    outputs = saved["continuation"]["history"][-5:]
    assert outputs[0]["output"] == '{"items":["src/main.py"]}'
    assert "The tool outcome was ambiguous" in outputs[1]["output"]
    assert "was not dispatched" in outputs[2]["output"]
    assert "partial external side effects cannot be ruled out" in outputs[3]["output"]
    assert "Whether an external side effect occurred is unknown" in outputs[4]["output"]
    assert journal.records["call-uncertain"]["status"] == "failed"
    assert journal.records["call-prepared"]["status"] == "failed"
    assert any(event["action"] == "nexus.agent_run.reconcile" for event in inspection_state.events)


@pytest.mark.parametrize(
    ("journal_tool_name", "journal_arguments"),
    [
        ("different_tool", {}),
        ("read_attached_excerpt", {"path": "different.py"}),
    ],
)
def test_operator_reconciliation_rejects_mismatched_journal_intent(
    inspection_state, monkeypatch, journal_tool_name, journal_arguments,
):
    from odei_api.services import nexus_tool_journal_api

    run_id = "mismatched-intent-run"
    scope = {
        "organization_id": "org-1", "project_id": "project-1",
        "owner_issuer": "https://identity.example.test/",
        "owner_subject": "user-1", "run_id": run_id,
    }
    continuation = {
        "schema_version": 1, "phase": "tool_calls_pending",
        "conversation_id": "conversation-1", "run_id": run_id,
        "mode": "agent", "model": "test-model",
        "history": [{
            "type": "function_call", "name": "read_attached_excerpt",
            "call_id": "mismatch-call", "arguments": "{}",
        }],
        "pending_tool_calls": [{
            "type": "function_call", "name": "read_attached_excerpt",
            "call_id": "mismatch-call", "arguments": "{}",
        }],
        "tool_calls": 0, "tool_rounds": 0,
        "seen_call_ids": [], "invoked_tools": [],
    }
    app.state.nexus_agent_checkpoint_store.records[run_id] = {
        "continuation": deepcopy(continuation), "scope": scope,
        "version": 2, "status": "paused",
    }
    app.state.nexus_tool_execution_journal.records["mismatch-call"] = {
        "status": "succeeded", "result": '{"secret":"must-not-restore"}',
        "tool_name": journal_tool_name, "arguments": journal_arguments, "version": 3,
    }

    async def authorize(*_args, **_kwargs):
        return {"project_id": "project-1"}

    monkeypatch.setattr(nexus_tool_journal_api, "_authorize_project", authorize)
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/agent-runs/"
        + run_id + "/reconcile",
        json={"decision": "skip_pending_calls"},
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "NEXUS_TOOL_INTENT_MISMATCH"
    assert app.state.nexus_agent_checkpoint_store.records[run_id]["status"] == "paused"


def test_operator_reconciliation_rejects_non_pending_checkpoint(inspection_state, monkeypatch):
    from odei_api.services import nexus_tool_journal_api

    run_id = "not-pending-run"
    scope = {
        "organization_id": "org-1", "project_id": "project-1",
        "owner_issuer": "https://identity.example.test/",
        "owner_subject": "user-1", "run_id": run_id,
    }
    app.state.nexus_agent_checkpoint_store.records[run_id] = {
        "continuation": {"phase": "provider_requested"},
        "scope": scope, "version": 1, "status": "paused",
    }

    async def authorize(*_args, **_kwargs):
        return {"project_id": "project-1"}

    monkeypatch.setattr(nexus_tool_journal_api, "_authorize_project", authorize)
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/agent-runs/"
        + run_id + "/reconcile",
        json={"decision": "skip_pending_calls"},
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "NEXUS_RUN_NOT_AWAITING_RECONCILIATION"
