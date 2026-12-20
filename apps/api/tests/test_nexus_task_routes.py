import asyncio
import threading
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from odei_api.main import app
from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.conversation_store import ConversationStoreError
from odei_api.services.nexus_tasks import _close_nexus_chat_stream
from odei_api.services.tasks import TaskRecord, TaskStatus, identity_owner_key, transition_task


class FakeAgentLifecycleStore:
    """Explicit test double for routes whose Agent tests exercise model/tool behavior."""
    async def save_continuation(self, *, expected_version, **_kwargs):
        return expected_version + 1

    async def complete_continuation(self, *, expected_version, **_kwargs):
        return expected_version + 1

    async def append_evidence(self, **_kwargs):
        return {"sequence": _kwargs.get("sequence")}

    async def fail_continuation(self, **_kwargs):
        return _kwargs.get("expected_version", 0) + 1

    async def get_pending_stop_request(self, **_kwargs):
        return None

    async def next_evidence_sequence(self, **_kwargs):
        return 1


class Collection:
    def __init__(self, document=None):
        self.document = document
        self.query = None

    async def find_one(self, query):
        self.query = query
        return self.document


class Database:
    def __init__(self):
        self.collections = {
            "organization_memberships": Collection({"status": "active"}),
            "projects": Collection({
                "organization_id": "org-1", "project_id": "project-1",
                "status": "active", "owner_issuer": "https://identity.example/",
                "owner_subject": "user-1",
            }),
            "project_memberships": Collection(None),
            "tasks": Collection(None),
            "task_events": Collection(None),
        }

    def __getitem__(self, name):
        return self.collections[name]


class Audit:
    def __init__(self):
        self.events = []

    async def append(self, **event):
        self.events.append(event)


class UsageStore:
    def __init__(self):
        self.records = []
        self.totals = {
            "request_count": 2, "input_tokens": 130,
            "output_tokens": 30, "total_tokens": 160,
        }

    async def totals_for_owner(self, **scope):
        self.scope = scope
        return dict(self.totals)

    async def record_provider_usage(self, **record):
        self.records.append(record)
        return record


class ConversationStore:
    def __init__(self):
        self.documents = {}
        self.reject_append = False

    async def create(self, *, organization_id, project_id, owner_issuer, owner_subject, title):
        now = datetime.now(timezone.utc)
        document = {
            "conversation_id": uuid4().hex, "organization_id": organization_id,
            "project_id": project_id, "owner_issuer": owner_issuer,
            "owner_subject": owner_subject, "title": title, "messages": [],
            "version": 0, "created_at": now, "updated_at": now,
        }
        self.documents[document["conversation_id"]] = document
        return document

    async def list_for_owner(self, *, organization_id, project_id, owner_issuer, owner_subject, limit=30):
        return [
            item for item in self.documents.values()
            if item["organization_id"] == organization_id
            and item["project_id"] == project_id
            and item["owner_issuer"] == owner_issuer
            and item["owner_subject"] == owner_subject
        ][:limit]

    async def get_for_owner(self, *, organization_id, project_id, owner_issuer, owner_subject, conversation_id):
        item = self.documents.get(conversation_id)
        if not item or item["organization_id"] != organization_id or item["project_id"] != project_id or item["owner_issuer"] != owner_issuer or item["owner_subject"] != owner_subject:
            return None
        return item

    async def delete_for_owner(self, *, organization_id, project_id, owner_issuer, owner_subject, conversation_id):
        item = await self.get_for_owner(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=owner_issuer, owner_subject=owner_subject,
            conversation_id=conversation_id,
        )
        if item is None:
            return False
        del self.documents[conversation_id]
        return True

    async def append(self, *, organization_id, project_id, owner_issuer, owner_subject, conversation_id, role, content, expected_version=None, mode=None, content_blocks=None):
        if self.reject_append:
            raise ConversationStoreError("Conversation message must contain 1 to 16,000 characters")
        item = await self.get_for_owner(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=owner_issuer, owner_subject=owner_subject,
            conversation_id=conversation_id,
        )
        if item is None or (expected_version is not None and item["version"] != expected_version):
            return None
        message = {
            "message_id": uuid4().hex, "role": role, "content": content,
            **({"content_blocks": content_blocks} if content_blocks else {}),
            **({"mode": mode} if mode is not None else {}),
            "created_at": datetime.now(timezone.utc),
        }
        item["messages"].append(message)
        item["version"] += 1
        item["updated_at"] = message["created_at"]
        return item





class PatchProposalStore:
    def __init__(self):
        self.documents = {}

    async def create(self, *, organization_id, project_id, owner_issuer, owner_subject, title, files, proposal_id=None):
        now = datetime.now(timezone.utc)
        item = {
            "proposal_id": proposal_id or uuid4().hex,
            "organization_id": organization_id,
            "project_id": project_id,
            "owner_issuer": owner_issuer,
            "owner_subject": owner_subject,
            "title": title,
            "files": files,
            "status": "pending",
            "version": 0,
            "created_at": now,
            "updated_at": now,
            "decided_by_issuer": None,
            "decided_by_subject": None,
            "decided_at": None,
        }
        self.documents[item["proposal_id"]] = item
        return item


class TaskStore:
    def __init__(self, audit):
        self.tasks = {}
        self.audit = audit

    async def create_planned(self, task, *, plan, audit_event=None):
        current = task
        for status in (TaskStatus.CONTEXT_GATHERING, TaskStatus.PLANNING, TaskStatus.AWAITING_APPROVAL):
            current = transition_task(
                current, status, expected_version=current.version,
                plan=plan if status is TaskStatus.AWAITING_APPROVAL else None,
            )
        self.tasks[current.id] = current
        if audit_event is not None:
            await self.audit.append(**audit_event)
        return current

    async def list_events(self, *, organization_id, task_id, after_version=-1, limit=50):
        task = await self.get(organization_id=organization_id, task_id=task_id)
        if task is None:
            return [], False
        rows = [
            {"event_id": f"event-{version}", "type": "task.status_changed",
             "version": version, "from_status": "planning",
             "to_status": "awaiting_approval", "occurred_at": datetime.now(timezone.utc)}
            for version in range(4) if version > after_version
        ]
        return rows[:limit], len(rows) > limit

    async def get(self, *, organization_id, task_id):
        task = self.tasks.get(task_id)
        return task if task and task.organization_id == organization_id else None

    async def transition(self, *, organization_id, task_id, next_status, expected_version, actor_id=None, audit_event=None):
        current = await self.get(organization_id=organization_id, task_id=task_id)
        if current is None:
            raise KeyError("Task not found")
        updated = transition_task(current, next_status, expected_version=expected_version)
        self.tasks[task_id] = updated
        if audit_event is not None:
            await self.audit.append(**audit_event)
        return updated


@pytest.fixture
def route_state():
    previous = {
        key: getattr(app.state, key, None)
        for key in ("mongo_database", "audit_event_store", "task_store", "conversation_store", "patch_proposal_store", "nexus_attachment_store", "nexus_usage_store", "nexus_agent_lifecycle_store")
    }
    database, audit = Database(), Audit()
    tasks = TaskStore(audit)
    app.state.mongo_database = database
    app.state.audit_event_store = audit
    app.state.task_store = tasks
    conversations = ConversationStore()
    app.state.conversation_store = conversations
    app.state.nexus_usage_store = UsageStore()
    app.state.nexus_agent_lifecycle_store = FakeAgentLifecycleStore()
    proposals = PatchProposalStore()
    app.state.patch_proposal_store = proposals
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        subject="user-1", issuer="https://identity.example/",
    )
    try:
        yield database, audit, tasks, conversations
    finally:
        app.dependency_overrides.pop(get_current_principal, None)
        for key, value in previous.items():
            setattr(app.state, key, value)


def test_project_model_catalog_is_authenticated_project_scoped_and_audited(route_state, monkeypatch):
    _, audit, _, _ = route_state
    monkeypatch.setattr(
        "odei_api.services.nexus_tasks.list_available_models",
        lambda: [{
            "id": "fast", "label": "Fast model", "provider": "openai",
            "model": "model-fast", "is_default": True, "supports_images": False,
        }],
    )
    response = TestClient(app).get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/models",
    )
    assert response.status_code == 200
    assert response.json() == {
        "models": [{
            "id": "fast", "label": "Fast model", "provider": "openai",
            "model": "model-fast", "is_default": True, "supports_images": False,
        }],
        "default_model_id": "fast",
    }
    assert audit.events[-1]["action"] == "nexus.model_catalog.read"
    assert audit.events[-1]["outcome"] == "success"
    assert audit.events[-1]["target_id"] == "project-1"


def test_project_model_catalog_does_not_disclose_models_without_project_access(route_state, monkeypatch):
    database, audit, _, _ = route_state
    database.collections["projects"].document = None
    monkeypatch.setattr(
        "odei_api.services.nexus_tasks.list_available_models",
        lambda: [{"id": "private", "label": "Private", "provider": "openai", "model": "private", "is_default": True}],
    )
    response = TestClient(app).get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/models",
    )
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "PROJECT_NOT_FOUND"
    assert audit.events[-1]["outcome"] == "denied"


def test_project_task_requires_cloud_consent(route_state):
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/tasks",
        json={"task": "Add tests", "cloud_model_consent": False},
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "CLOUD_MODEL_CONSENT_REQUIRED"


def test_project_task_requires_active_project_access(route_state, monkeypatch):
    database, audit, _, _ = route_state
    database.collections["projects"].document = None
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/tasks",
        json={"task": "Add tests", "cloud_model_consent": True},
    )
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "PROJECT_NOT_FOUND"
    assert len(audit.events) == 1
    assert audit.events[0]["action"] == "nexus.project.access"
    assert audit.events[0]["outcome"] == "denied"
    assert audit.events[0]["target_id"] == "project-1"


def test_project_task_is_persisted_for_approval_and_audited(route_state, monkeypatch):
    _, audit, tasks, _ = route_state
    monkeypatch.setattr("odei_api.services.nexus_tasks.get_openai_client", lambda model_id=None: (object(), "model"))
    monkeypatch.setattr(
        "odei_api.services.nexus_tasks.create_task_plan",
        lambda *_args, **_kwargs: SimpleNamespace(text="Inspect, implement, verify", model="model"),
    )
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/tasks",
        json={"task": "Add tests", "cloud_model_consent": True},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "awaiting_approval"
    assert body["version"] == 3
    assert body["plan"] == "Inspect, implement, verify"
    assert tasks.tasks[body["task_id"]].status is TaskStatus.AWAITING_APPROVAL
    assert audit.events[0]["action"] == "nexus.task.create"
    assert audit.events[0]["outcome"] == "success"
    assert "Add tests" not in str(audit.events)


def test_approval_records_approval_without_starting_execution(route_state, monkeypatch):
    _, audit, tasks, _ = route_state
    task = TaskRecord(
        id="task-1", organization_id="org-1", project_id="project-1",
        owner_id=identity_owner_key("https://identity.example/", "user-1"), goal="Add tests", plan="Inspect and test",
        status=TaskStatus.AWAITING_APPROVAL, version=3,
        created_at=datetime.now(timezone.utc),
    )
    tasks.tasks[task.id] = task
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/tasks/task-1/approve",
        json={"expected_version": 3},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "approved"
    assert response.json()["version"] == 4
    assert audit.events[0]["action"] == "nexus.task.approve"


def test_stale_approval_version_returns_conflict(route_state):
    _, _, tasks, _ = route_state
    task = TaskRecord(
        id="task-1", organization_id="org-1", project_id="project-1",
        owner_id=identity_owner_key("https://identity.example/", "user-1"), goal="Add tests", plan="Inspect and test",
        status=TaskStatus.AWAITING_APPROVAL, version=3,
    )
    tasks.tasks[task.id] = task
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/tasks/task-1/approve",
        json={"expected_version": 2},
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "TASK_VERSION_OR_STATE_CONFLICT"

  
def test_project_member_cannot_approve_another_users_task(route_state):
    database, audit, tasks, _ = route_state
    database.collections["projects"].document = {
        "organization_id": "org-1", "project_id": "project-1",
        "status": "active", "owner_issuer": "https://identity.example/",
        "owner_subject": "project-owner",
    }
    database.collections["project_memberships"].document = {"status": "active"}
    task = TaskRecord(
        id="task-2", organization_id="org-1", project_id="project-1",
        owner_id=identity_owner_key("https://identity.example/", "user-1"), goal="Add tests", plan="Inspect and test",
        status=TaskStatus.AWAITING_APPROVAL, version=3,
    )
    tasks.tasks[task.id] = task
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/tasks/task-2/approve",
        json={"expected_version": 3},
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "PROJECT_OWNER_APPROVAL_REQUIRED"
    assert tasks.tasks[task.id].status is TaskStatus.AWAITING_APPROVAL
    assert audit.events[-1]["action"] == "nexus.task.approve"
    assert audit.events[-1]["outcome"] == "denied"
    assert audit.events[-1]["metadata"]["reason"] == "project_owner_approval_required"


def test_same_subject_from_different_issuer_cannot_read_task(route_state):
    database, audit, tasks, _ = route_state
    database.collections["projects"].document = {
        "organization_id": "org-1", "project_id": "project-1",
        "status": "active", "owner_issuer": "https://identity.example/",
        "owner_subject": "project-owner",
    }
    database.collections["project_memberships"].document = {"status": "active"}
    task = TaskRecord(
        id="task-cross-issuer", organization_id="org-1", project_id="project-1",
        owner_id=identity_owner_key("https://issuer-a.example/", "same-subject"),
        goal="Private task", status=TaskStatus.AWAITING_APPROVAL, version=3,
        plan="Inspect and test",
    )
    tasks.tasks[task.id] = task
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        subject="same-subject", issuer="https://issuer-b.example/",
    )
    response = TestClient(app).get(
        "/api/v1/organizations/org-1/projects/project-1/tasks/task-cross-issuer"
    )
    assert response.status_code == 404
    assert audit.events[-1]["action"] == "nexus.task.read"
    assert audit.events[-1]["outcome"] == "denied"
    assert audit.events[-1]["metadata"]["reason"] == "task_owner_required"


def test_task_read_success_is_audited(route_state):
    _, audit, tasks, _ = route_state
    task = TaskRecord(
        id="task-read", organization_id="org-1", project_id="project-1",
        owner_id=identity_owner_key("https://identity.example/", "user-1"),
        goal="Read task", plan="Plan", status=TaskStatus.AWAITING_APPROVAL, version=3,
    )
    tasks.tasks[task.id] = task
    response = TestClient(app).get(
        "/api/v1/organizations/org-1/projects/project-1/tasks/task-read"
    )
    assert response.status_code == 200
    assert audit.events[-1]["action"] == "nexus.task.read"
    assert audit.events[-1]["outcome"] == "success"
    assert audit.events[-1]["metadata"] == {"status": "awaiting_approval"}


def test_task_events_are_project_authorized_and_cursor_paginated(route_state):
    _, audit, tasks, _ = route_state
    task = TaskRecord(
        id="task-1", organization_id="org-1", project_id="project-1",
        owner_id=identity_owner_key("https://identity.example/", "user-1"),
        goal="Task events", plan="Plan", status=TaskStatus.AWAITING_APPROVAL, version=3,
    )
    tasks.tasks[task.id] = task
    response = TestClient(app).get(
        "/api/v1/organizations/org-1/projects/project-1/tasks/task-1/events",
        params={"after_version": 1, "limit": 2},
    )
    assert response.status_code == 200
    body = response.json()
    assert [event["version"] for event in body["events"]] == [2, 3]
    assert body["next_after_version"] == 3
    assert body["has_more"] is False
    assert audit.events[-1]["action"] == "nexus.task.events.read"
    assert audit.events[-1]["outcome"] == "success"
    assert audit.events[-1]["metadata"]["returned_count"] == 2


def test_project_nexus_chat_requires_explicit_cloud_consent(route_state):
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat",
        json={
            "messages": [{"role": "user", "content": "Review this project"}],
            "cloud_model_consent": False,
        },
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "CLOUD_MODEL_CONSENT_REQUIRED"


def test_project_nexus_chat_is_authorized_read_only_and_audited(route_state, monkeypatch):
    _, audit, _, _ = route_state

    class Responses:
        def create(self, **kwargs):
            assert kwargs["store"] is False
            assert "tools" not in kwargs
            return SimpleNamespace(output_text="I reviewed the selected source.")

    monkeypatch.setattr(
        "odei_api.services.nexus_tasks.get_openai_client",
        lambda model_id=None: (SimpleNamespace(responses=Responses()), "test-model"),
    )
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat",
        json={
            "messages": [{"role": "user", "content": "Review this project"}],
            "workspace_files": [{"path": "src/main.py", "content": "print('hello')"}],
            "cloud_model_consent": True,
        },
    )
    assert response.status_code == 200, response.text
    assert response.json() == {
        "answer": "I reviewed the selected source.",
        "model": "test-model",
        "read_only": True,
        "tools_executed": 0,
        "conversation_persisted": False,
    }
    assert [event["outcome"] for event in audit.events] == ["started", "success"]
    assert all("Review this project" not in str(event) for event in audit.events)
    assert audit.events[-1]["action"] == "nexus.chat.request"
    assert audit.events[-1]["metadata"]["workspace_file_count"] == 1


def test_project_nexus_chat_requires_authorized_project(route_state):
    database, audit, _, _ = route_state
    database.collections["projects"].document = None
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat",
        json={
            "messages": [{"role": "user", "content": "Review this project"}],
            "cloud_model_consent": True,
        },
    )
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "PROJECT_NOT_FOUND"
    assert audit.events[-1]["action"] == "nexus.project.access"
    assert audit.events[-1]["outcome"] == "denied"



def test_conversation_create_list_and_get_are_project_and_identity_scoped(route_state):
    _, audit, _, conversations = route_state
    client = TestClient(app)
    created = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations",
        json={"title": "Architecture discussion"},
    )
    assert created.status_code == 200, created.text
    conversation_id = created.json()["conversation_id"]
    listed = client.get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations"
    )
    assert listed.status_code == 200
    assert len(listed.json()["conversations"]) == 1
    assert "messages" not in listed.json()["conversations"][0]
    loaded = client.get(
        f"/api/v1/organizations/org-1/projects/project-1/nexus/conversations/{conversation_id}"
    )
    assert loaded.status_code == 200
    assert loaded.json()["title"] == "Architecture discussion"
    assert [event["action"] for event in audit.events] == [
        "nexus.conversation.create", "nexus.conversation.list", "nexus.conversation.read",
    ]
    assert len(conversations.documents) == 1


def test_conversation_history_cannot_be_read_by_another_identity(route_state):
    _, audit, _, _ = route_state
    client = TestClient(app)
    created = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations",
        json={"title": "Private conversation"},
    ).json()
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        subject="other-user", issuer="https://identity.example/",
    )
    response = client.get(
        f"/api/v1/organizations/org-1/projects/project-1/nexus/conversations/{created['conversation_id']}"
    )
    assert response.status_code == 404
    assert audit.events[-1]["outcome"] == "denied"


def test_nexus_chat_persists_user_and_assistant_turns_in_conversation(route_state, monkeypatch):
    _, _, _, conversations = route_state
    item = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations",
        json={"title": "Persistent chat"},
    ).json()

    class Responses:
        def create(self, **kwargs):
            assert kwargs["store"] is False
            assert kwargs["input"][-1]["content"] == "Remember this conversation"
            return SimpleNamespace(output_text="I will use the saved context.")

    monkeypatch.setattr(
        "odei_api.services.nexus_tasks.get_openai_client",
        lambda model_id=None: (SimpleNamespace(responses=Responses()), "test-model"),
    )
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat",
        json={
            "messages": [{"role": "user", "content": "Remember this conversation"}],
            "conversation_id": item["conversation_id"],
            "cloud_model_consent": True,
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["conversation_persisted"] is True
    assert response.json()["conversation_id"] == item["conversation_id"]
    stored = conversations.documents[item["conversation_id"]]
    assert [message["role"] for message in stored["messages"]] == ["user", "assistant"]
    assert [message["mode"] for message in stored["messages"]] == ["ask", "ask"]
    assert stored["messages"][1]["content"] == "I will use the saved context."



def test_conversation_message_append_and_delete_are_audited(route_state):
    _, audit, _, conversations = route_state
    client = TestClient(app)
    item = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations",
        json={"title": "Message lifecycle"},
    ).json()
    conversation_id = item["conversation_id"]
    appended = client.post(
        f"/api/v1/organizations/org-1/projects/project-1/nexus/conversations/{conversation_id}/messages",
        json={"role": "user", "content": "Hello", "expected_version": 0},
    )
    assert appended.status_code == 200, appended.text
    assert appended.json()["version"] == 1
    assert appended.json()["messages"][0]["content"] == "Hello"
    deleted = client.delete(
        f"/api/v1/organizations/org-1/projects/project-1/nexus/conversations/{conversation_id}"
    )
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True
    assert conversation_id not in conversations.documents
    assert audit.events[-2]["action"] == "nexus.conversation.message.append"
    assert audit.events[-1]["action"] == "nexus.conversation.delete"

def test_nexus_stream_endpoint_persists_and_emits_redacted_sse_deltas(route_state, monkeypatch):
    _, audit, _, conversations = route_state
    item = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations",
        json={"title": "Streaming conversation"},
    ).json()

    class Stream:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def __iter__(self):
            return iter([
                SimpleNamespace(type="response.output_text.delta", delta="Hello "),
                SimpleNamespace(type="response.output_text.delta", delta="api_key=super_secret_token_12345"),
                SimpleNamespace(type="response.output_text.delta", delta=" and welcome."),
                SimpleNamespace(type="response.completed"),
            ])

    class Responses:
        def stream(self, **kwargs):
            assert kwargs["store"] is False
            assert "tools" not in kwargs
            return Stream()

    monkeypatch.setattr(
        "odei_api.services.nexus_tasks.get_openai_client",
        lambda model_id=None: (SimpleNamespace(responses=Responses()), "stream-model"),
    )
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/stream",
        json={
            "messages": [{"role": "user", "content": "Say hello"}],
            "conversation_id": item["conversation_id"],
            "cloud_model_consent": True,
        },
    )
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    assert "event: delta" in response.text
    assert "event: done" in response.text
    assert "super_secret_token_12345" not in response.text
    saved = conversations.documents[item["conversation_id"]]
    assert [message["role"] for message in saved["messages"]] == ["user", "assistant"]
    assert [message["mode"] for message in saved["messages"]] == ["ask", "ask"]
    assert "[REDACTED]" in saved["messages"][-1]["content"]
    assert audit.events[-1]["outcome"] == "success"





class CleanAttachmentStore:
    def __init__(self):
        import hashlib
        self.payload = b"\\x89PNG\\r\\n\\x1a\\n" + b"test-image"
        self.digest = hashlib.sha256(self.payload).hexdigest()

    async def get_for_owner(self, **scope):
        if (
            scope["organization_id"] != "org-1"
            or scope["project_id"] != "project-1"
            or scope["conversation_id"] == ""
            or scope["owner_issuer"] != "https://identity.example/"
            or scope["owner_subject"] != "user-1"
            or scope["attachment_id"] != "a" * 32
        ):
            return None
        return {
            "scan_status": "clean", "mime_type": "image/png",
            "byte_size": len(self.payload), "sha256": self.digest,
            "decoded_width": 2, "decoded_height": 3,
            "scanner_engine": "clamav", "scanner_signature_version": "27801",
            "scanner_signature_updated_at": datetime.now(timezone.utc),
        }

    async def get_clean_payload_for_owner(self, **kwargs):
        if kwargs.get("expected_sha256") != self.digest:
            return None
        return {"payload": self.payload}


def test_stream_chat_persists_clean_image_block_and_dispatches_provider_input(route_state, monkeypatch):
    _, audit, _, conversations = route_state
    client = TestClient(app)
    item = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations",
        json={"title": "Image chat"},
    ).json()
    app.state.nexus_attachment_store = CleanAttachmentStore()
    monkeypatch.setattr("odei_api.services.nexus_tasks.model_supports_images", lambda _model=None: True)
    captured = {}

    def fake_stream(_client, *, images_by_message=None, **_kwargs):
        captured["images_by_message"] = images_by_message
        yield "Image understood."

    monkeypatch.setattr(
        "odei_api.services.nexus_tasks.get_openai_client",
        lambda model_id=None: (object(), "vision-model"),
    )
    monkeypatch.setattr("odei_api.services.nexus_tasks.stream_nexus_chat", fake_stream)
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/stream",
        json={
            "messages": [{"role": "user", "content": "Describe this image."}],
            "conversation_id": item["conversation_id"],
            "attachment_ids": ["a" * 32],
            "cloud_model_consent": True,
        },
    )
    assert response.status_code == 200, response.text
    saved = conversations.documents[item["conversation_id"]]["messages"]
    assert saved[0]["content_blocks"][0]["type"] == "image"
    assert saved[0]["content_blocks"][0]["attachment"]["width"] == 2
    assert captured["images_by_message"][0][0]["data_url"].startswith("data:image/png;base64,")
    assert saved[-1]["role"] == "assistant"
    assert audit.events[-1]["outcome"] == "success"


def test_stream_chat_rejects_image_when_model_capability_is_disabled(route_state, monkeypatch):
    client = TestClient(app)
    item = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations",
        json={"title": "Image capability gate"},
    ).json()
    app.state.nexus_attachment_store = CleanAttachmentStore()
    monkeypatch.setattr("odei_api.services.nexus_tasks.model_supports_images", lambda _model=None: False)
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/stream",
        json={
            "messages": [{"role": "user", "content": "Describe this image."}],
            "conversation_id": item["conversation_id"],
            "attachment_ids": ["a" * 32],
            "cloud_model_consent": True,
        },
    )
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "MODEL_IMAGE_INPUT_UNSUPPORTED"
    assert conversations_message_count(item["conversation_id"], route_state) == 0


def conversations_message_count(conversation_id, route_state):
    return len(route_state[3].documents[conversation_id]["messages"])


def test_nexus_chat_rejects_agent_mode_on_read_only_routes(route_state):
    client = TestClient(app)
    payload = {
        "messages": [{"role": "user", "content": "Inspect files"}],
        "cloud_model_consent": True,
        "mode": "agent",
    }
    for endpoint in (
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat",
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/stream",
    ):
        response = client.post(endpoint, json=payload)
        assert response.status_code == 403
        assert response.json()["detail"]["code"] == "NEXUS_MODE_FORBIDDEN"

def test_nexus_inspection_rejects_non_agent_mode_before_processing(route_state):
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json={"messages": [{"role": "user", "content": "Inspect"}], "workspace_files": [{"path": "a.py", "content": "x"}], "conversation_id": "c", "cloud_model_consent": True, "mode": "ask"},
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "NEXUS_MODE_FORBIDDEN"


def test_nexus_inspection_uses_only_attached_excerpt_tools_and_persists_result(route_state, monkeypatch):
    _, audit, _, conversations = route_state
    client = TestClient(app)
    item = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations",
        json={"title": "Attached file inspection"},
    ).json()
    secret = "sk-proj-" + "A" * 28

    def fake_agent(_client, *, model, task, workspace_tools, cloud_model_consent, prior_messages, **_kwargs):
        assert model == "inspection-model"
        assert task == "Explain this selected file"
        assert cloud_model_consent is True
        assert prior_messages == []
        listed = workspace_tools.execute("list_attached_excerpts", {})
        assert "src/main.py" in listed
        read = workspace_tools.execute("read_attached_excerpt", {"path": "src/main.py"})
        assert "def hello" in read
        assert secret not in read
        return SimpleNamespace(
            answer="The attached file defines hello().",
            model=model,
            tool_calls=2,
            tool_rounds=2,
            tool_names=("list_attached_excerpts", "read_attached_excerpt"),
        )

    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (object(), "inspection-model"),
    )
    monkeypatch.setattr("odei_api.services.nexus_inspection.run_nexus_agent", fake_agent)
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json={
            "messages": [{"role": "user", "content": "Explain this selected file"}],
            "workspace_files": [{"path": "src/main.py", "content": "def hello(): return 'ODEI'\\napi_key=" + secret}],
            "conversation_id": item["conversation_id"],
            "cloud_model_consent": True,
            "mode": "agent",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["tools_executed"] == 2
    assert body["tool_names"] == ["list_attached_excerpts", "read_attached_excerpt"]
    assert body["conversation_persisted"] is True
    stored = conversations.documents[item["conversation_id"]]
    assert [message["role"] for message in stored["messages"]] == ["user", "assistant"]
    assert [message["mode"] for message in stored["messages"]] == ["agent", "agent"]
    assert stored["messages"][-1]["content"] == "The attached file defines hello()."
    assert audit.events[-1]["metadata"]["tool_call_count"] == 2


def test_nexus_inspection_persists_model_generated_patch_for_owner_review(route_state, monkeypatch):
    _, audit, _, _conversations = route_state
    client = TestClient(app)
    item = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations",
        json={"title": "Generate a patch"},
    ).json()
    original = "def greet(): return 'hello'"
    replacement = "def greet(): return 'hello from ODEI'"

    def fake_agent(_client, *, model, task, workspace_tools, cloud_model_consent, prior_messages, **_kwargs):
        assert cloud_model_consent is True
        assert workspace_tools.proposal_base_files == {}
        workspace_tools.execute("propose_attached_file_change", {
            "path": "src/greet.py", "content": replacement,
        })
        return SimpleNamespace(
            answer="I prepared a review-only patch proposal.",
            model=model, tool_calls=1, tool_rounds=1,
            tool_names=("propose_attached_file_change",),
        )

    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (object(), "proposal-model"),
    )
    monkeypatch.setattr("odei_api.services.nexus_inspection.run_nexus_agent", fake_agent)
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json={
            "messages": [{"role": "user", "content": "Change greet"}],
            "workspace_files": [{"path": "src/greet.py", "content": original}],
            "conversation_id": item["conversation_id"],
            "cloud_model_consent": True,
            "mode": "agent",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["patch_proposal"]["status"] == "pending"
    assert body["patch_proposal"]["application_enabled"] is False
    assert body["patch_proposal"]["can_decide"] is True
    stored = app.state.patch_proposal_store.documents[body["patch_proposal"]["proposal_id"]]
    assert stored["files"][0]["content"] == replacement
    assert stored["files"][0]["base_sha256"]
    assert "hello from ODEI" in stored["files"][0]["unified_diff"]
    proposal_events = [event for event in audit.events if event["action"] == "nexus.patch_proposal.create"]
    assert [event["outcome"] for event in proposal_events] == ["started", "success"]
    assert all("prompt" not in event["metadata"] and "source" not in event["metadata"] for event in proposal_events)


def test_nexus_inspection_requires_patch_propose_capability_before_persisting_changes(route_state, monkeypatch):
    from odei_api.services.nexus_capabilities import NexusCapabilityPolicy

    _, _, _, _conversations = route_state
    client = TestClient(app)
    item = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations",
        json={"title": "Denied proposal"},
    ).json()
    original_allows = NexusCapabilityPolicy.allows
    monkeypatch.setattr(
        NexusCapabilityPolicy,
        "allows",
        staticmethod(lambda mode, capability: False
                     if capability == "patch.propose"
                     else original_allows(mode, capability)),
    )

    def fake_agent(_client, *, model, task, workspace_tools, cloud_model_consent, prior_messages, **_kwargs):
        workspace_tools.execute("propose_attached_file_change", {
            "path": "src/greet.py", "content": "def greet(): return 'changed'",
        })
        return SimpleNamespace(
            answer="A proposed change was generated.",
            model=model, tool_calls=1, tool_rounds=1,
            tool_names=("propose_attached_file_change",),
        )

    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: (object(), "proposal-model"),
    )
    monkeypatch.setattr("odei_api.services.nexus_inspection.run_nexus_agent", fake_agent)
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json={
            "messages": [{"role": "user", "content": "Change greet"}],
            "workspace_files": [{"path": "src/greet.py", "content": "def greet(): return 'hello'"}],
            "conversation_id": item["conversation_id"],
            "cloud_model_consent": True,
            "mode": "agent",
        },
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "NEXUS_MODE_CAPABILITY_DENIED"
    assert app.state.patch_proposal_store.documents == {}


def test_nexus_inspection_rejects_unattached_or_unsafe_paths_before_model_call(route_state, monkeypatch):
    _, _, _, conversations = route_state
    item = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations",
        json={"title": "Unsafe attachment"},
    ).json()
    called = []
    monkeypatch.setattr(
        "odei_api.services.nexus_inspection.get_openai_client",
        lambda model_id=None: called.append(True),
    )
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/inspect",
        json={
            "messages": [{"role": "user", "content": "Read outside"}],
            "workspace_files": [{"path": "../outside.txt", "content": "secret"}],
            "conversation_id": item["conversation_id"],
            "cloud_model_consent": True,
            "mode": "agent",
        },
    )
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "INVALID_ATTACHED_EXCERPT"
    assert called == []
    assert conversations.documents[item["conversation_id"]]["messages"] == []

def test_task_cancellation_propagates_to_active_execution_run(route_state):
    _, _audit, tasks, _ = route_state
    task = TaskRecord(
        id="task-active-run", organization_id="org-1", project_id="project-1",
        owner_id=identity_owner_key("https://identity.example/", "user-1"),
        goal="Cancel active run", status=TaskStatus.EXECUTING,
        plan="Approved execution", version=4,
    )
    tasks.tasks[task.id] = task

    class ActiveRuns:
        def __init__(self):
            self.cancelled = []

        async def get_active_for_task(self, **values):
            assert values == {
                "organization_id": "org-1", "project_id": "project-1",
                "task_id": "task-active-run",
            }
            return SimpleNamespace(id="run-active")

        async def request_cancel(self, **values):
            self.cancelled.append(values)
            return SimpleNamespace(status=SimpleNamespace(value="running"))

    previous = getattr(app.state, "execution_run_store", None)
    runs = ActiveRuns()
    app.state.execution_run_store = runs
    try:
        response = TestClient(app).post(
            "/api/v1/organizations/org-1/projects/project-1/tasks/task-active-run/cancel",
            json={"expected_version": 4},
        )
        assert response.status_code == 200, response.text
        assert response.json()["status"] == "cancelled"
        assert len(runs.cancelled) == 1
        assert runs.cancelled[0]["run_id"] == "run-active"
        assert runs.cancelled[0]["actor_id"] == "authenticated-user"
        assert runs.cancelled[0]["audit_event"]["action"] == "nexus.execution.cancel"
        assert tasks.tasks[task.id].status is TaskStatus.CANCELLED
    finally:
        if previous is None:
            delattr(app.state, "execution_run_store")
        else:
            app.state.execution_run_store = previous


def test_nexus_chat_maps_conversation_validation_errors_to_422(route_state):
    _, _, _, conversations = route_state
    client = TestClient(app)
    item = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations",
        json={"title": "Validation boundary"},
    ).json()
    conversations.reject_append = True
    payload = {
        "messages": [{"role": "user", "content": "x" * 16_001}],
        "conversation_id": item["conversation_id"],
        "cloud_model_consent": True,
    }

    for endpoint in (
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat",
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/stream",
    ):
        response = client.post(endpoint, json=payload)
        assert response.status_code == 422
        assert response.json()["detail"]["code"] == "INVALID_CONVERSATION_MESSAGE"



@pytest.mark.asyncio
async def test_stream_cancellation_closes_provider_client_and_waits_for_worker():
    stopped = threading.Event()

    class ProviderClient:
        def close(self):
            stopped.set()

    worker = asyncio.create_task(asyncio.to_thread(stopped.wait, 5))
    await _close_nexus_chat_stream(ProviderClient(), worker)
    assert stopped.is_set()
    assert worker.done()


def test_stream_chat_rehydrates_prior_turn_image_through_authenticated_clean_store(route_state, monkeypatch):
    _, audit, _, conversations = route_state
    client = TestClient(app)
    item = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations",
        json={"title": "Prior-turn image rehydration"},
    ).json()
    store = CleanAttachmentStore()
    app.state.nexus_attachment_store = store
    prior_block = {
        "type": "image",
        "attachment": {
            "attachment_id": "a" * 32,
            "mime_type": "image/png",
            "byte_size": len(store.payload),
            "sha256": store.digest,
            "width": 2,
            "height": 3,
        },
    }
    conversations.documents[item["conversation_id"]]["messages"].append({
        "message_id": "prior-user-message",
        "role": "user",
        "content": "Describe the earlier image.",
        "content_blocks": [prior_block],
        "mode": "ask",
        "created_at": datetime.now(timezone.utc),
    })
    conversations.documents[item["conversation_id"]]["version"] += 1
    monkeypatch.setattr("odei_api.services.nexus_tasks.model_supports_images", lambda _model=None: True)
    captured = {}

    def fake_stream(_client, *, images_by_message=None, **_kwargs):
        captured["images_by_message"] = images_by_message
        yield "I can compare the earlier image."

    monkeypatch.setattr(
        "odei_api.services.nexus_tasks.get_openai_client",
        lambda model_id=None: (object(), "vision-model"),
    )
    monkeypatch.setattr("odei_api.services.nexus_tasks.stream_nexus_chat", fake_stream)
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/stream",
        json={
            "messages": [{"role": "user", "content": "What did I show earlier?"}],
            "conversation_id": item["conversation_id"],
            "cloud_model_consent": True,
        },
    )
    assert response.status_code == 200, response.text
    assert set(captured["images_by_message"]) == {0}
    assert captured["images_by_message"][0][0]["data_url"].startswith("data:image/png;base64,")
    saved = conversations.documents[item["conversation_id"]]["messages"]
    assert saved[-1]["role"] == "assistant"
    assert audit.events[-1]["outcome"] == "success"


def test_stream_chat_rejects_prior_turn_image_for_unsupported_provider(route_state, monkeypatch):
    _, _, _, conversations = route_state
    client = TestClient(app)
    item = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations",
        json={"title": "Unsupported prior image"},
    ).json()
    store = CleanAttachmentStore()
    app.state.nexus_attachment_store = store
    conversations.documents[item["conversation_id"]]["messages"].append({
        "message_id": "prior-user-message",
        "role": "user",
        "content": "Earlier image.",
        "content_blocks": [{
            "type": "image",
            "attachment": {
                "attachment_id": "a" * 32, "mime_type": "image/png",
                "byte_size": len(store.payload), "sha256": store.digest,
                "width": 2, "height": 3,
            },
        }],
        "mode": "ask",
        "created_at": datetime.now(timezone.utc),
    })
    conversations.documents[item["conversation_id"]]["version"] += 1
    monkeypatch.setattr("odei_api.services.nexus_tasks.model_supports_images", lambda _model=None: False)
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/stream",
        json={
            "messages": [{"role": "user", "content": "What did I show earlier?"}],
            "conversation_id": item["conversation_id"],
            "cloud_model_consent": True,
        },
    )
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "MODEL_IMAGE_INPUT_UNSUPPORTED"
    assert len(conversations.documents[item["conversation_id"]]["messages"]) == 1


def test_project_usage_totals_are_authenticated_project_and_owner_scoped(route_state):
    _, audit, _, _ = route_state
    response = TestClient(app).get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/usage",
    )
    assert response.status_code == 200, response.text
    assert response.json() == {
        "source": "provider_response_ledger",
        "request_count": 2, "input_tokens": 130,
        "output_tokens": 30, "total_tokens": 160,
    }
    assert app.state.nexus_usage_store.scope == {
        "organization_id": "org-1", "project_id": "project-1",
        "owner_issuer": "https://identity.example/", "owner_subject": "user-1",
    }
    assert audit.events[-1]["action"] == "nexus.usage.read"
    assert audit.events[-1]["outcome"] == "success"


def test_project_usage_totals_do_not_disclose_without_project_access(route_state):
    database, _, _, _ = route_state
    database.collections["projects"].document = None
    response = TestClient(app).get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/usage",
    )
    assert response.status_code == 404
    assert not hasattr(app.state.nexus_usage_store, "scope")


def test_interrupted_stream_persists_provider_usage_reported_before_failure(route_state, monkeypatch):
    _, _, _, _ = route_state
    client = TestClient(app)
    item = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations",
        json={"title": "Interrupted usage"},
    ).json()
    monkeypatch.setattr(
        "odei_api.services.nexus_tasks.get_openai_client",
        lambda model_id=None: (object(), "test-model"),
    )

    def interrupted_stream(_client, *, on_usage=None, **_kwargs):
        if on_usage:
            on_usage({"input_tokens": 41, "output_tokens": 9, "total_tokens": 50})
        raise RuntimeError("provider interrupted")
        yield "unreachable"

    monkeypatch.setattr("odei_api.services.nexus_tasks.stream_nexus_chat", interrupted_stream)
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/chat/stream",
        json={
            "messages": [{"role": "user", "content": "Continue the work."}],
            "conversation_id": item["conversation_id"],
            "cloud_model_consent": True,
        },
    )
    assert response.status_code == 200
    assert "event: error" in response.text
    records = app.state.nexus_usage_store.records
    assert len(records) == 1
    assert records[0]["conversation_id"] == item["conversation_id"]
    assert records[0]["input_tokens"] == 41
    assert records[0]["output_tokens"] == 9
    assert records[0]["total_tokens"] == 50
    assert records[0]["request_id"] == conversations_message_id(
        app.state.conversation_store.documents[item["conversation_id"]]["messages"][0]
    )


def conversations_message_id(message):
    return message["message_id"]
