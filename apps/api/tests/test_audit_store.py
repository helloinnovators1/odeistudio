from datetime import datetime, timezone

import pytest

from odei_api.services.audit_store import (
    AuditEventValidationError,
    MongoAuditEventStore,
)


class FakeAuditCursor:
    def __init__(self, documents):
        self.documents = list(documents)

    def sort(self, field, direction):
        self.documents.sort(key=lambda item: item[field], reverse=direction < 0)
        return self

    def limit(self, count):
        self.documents = self.documents[:count]
        return self

    async def to_list(self, length):
        return self.documents[:length]


class FakeAuditCollection:
    def __init__(self):
        self.documents = []
        self.indexes = []
        self.sessions = []

    async def create_index(self, fields, **kwargs):
        self.indexes.append((fields, kwargs))

    async def insert_one(self, document, session=None):
        self.documents.append(document)
        self.sessions.append(session)

    def find(self, query, projection=None):
        def matches(document):
            for key, expected in query.items():
                value = document
                for part in key.split("."):
                    value = value.get(part) if isinstance(value, dict) else None
                if isinstance(expected, dict) and "$in" in expected:
                    if value not in expected["$in"]:
                        return False
                elif value != expected:
                    return False
            return True

        selected = [item for item in self.documents if matches(item)]
        if projection:
            projected = []
            for item in selected:
                result = {}
                for key, include in projection.items():
                    if not include:
                        continue
                    source = item
                    value = item
                    for part in key.split("."):
                        value = value.get(part) if isinstance(value, dict) else None
                    if value is None:
                        continue
                    target = result
                    parts = key.split(".")
                    for part in parts[:-1]:
                        target = target.setdefault(part, {})
                    target[parts[-1]] = value
                projected.append(result)
            selected = projected
        return FakeAuditCursor(selected)


@pytest.mark.asyncio
async def test_audit_store_appends_tenant_scoped_event_and_redacts_metadata():
    collection = FakeAuditCollection()
    store = MongoAuditEventStore(collection)
    occurred_at = datetime(2026, 11, 20, tzinfo=timezone.utc)

    event = await store.append(
        organization_id="org-1",
        actor_issuer="https://identity.example.test/",
        actor_subject="user-1",
        action="organization.membership.read",
        target_type="organization",
        target_id="org-1",
        outcome="success",
        request_id="req-123",
        trace_id="trace-123",
        metadata={
            "role": "developer",
            "api_token": "do-not-store",
            "note": "credential=super-secret-value",
        },
        occurred_at=occurred_at,
    )

    assert collection.documents == [event]
    assert event["organization_id"] == "org-1"
    assert event["actor_subject"] == "user-1"
    assert event["occurred_at"] == occurred_at
    assert event["metadata"]["api_token"] == "[REDACTED]"
    assert "super-secret-value" not in str(event)
    assert event["schema_version"] == 1


@pytest.mark.asyncio
async def test_audit_store_rejects_invalid_identity_action_outcome_and_timestamp():
    collection = FakeAuditCollection()
    store = MongoAuditEventStore(collection)
    base = {
        "organization_id": "org-1",
        "actor_issuer": "https://identity.example.test/",
        "actor_subject": "user-1",
        "action": "organization.membership.read",
        "target_type": "organization",
        "target_id": "org-1",
        "outcome": "success",
        "request_id": "req-123",
    }
    for override in (
        {"organization_id": "../other"},
        {"actor_issuer": "http://identity.example.test/"},
        {"action": "Not An Action"},
        {"outcome": "unknown"},
        {"occurred_at": datetime(2026, 11, 20)},
    ):
        with pytest.raises(AuditEventValidationError):
            await store.append(**(base | override))
    assert collection.documents == []


@pytest.mark.asyncio
async def test_audit_store_bounds_metadata_and_rejects_non_json_values():
    collection = FakeAuditCollection()
    store = MongoAuditEventStore(collection)
    base = {
        "organization_id": "org-1",
        "actor_issuer": "https://identity.example.test/",
        "actor_subject": "user-1",
        "action": "organization.membership.read",
        "target_type": "organization",
        "target_id": "org-1",
        "outcome": "success",
        "request_id": "req-123",
    }
    with pytest.raises(AuditEventValidationError, match="too many fields"):
        await store.append(**base, metadata={str(i): i for i in range(33)})
    with pytest.raises(AuditEventValidationError, match="JSON-compatible"):
        await store.append(**base, metadata={"bad": object()})
    with pytest.raises(AuditEventValidationError, match="nesting"):
        await store.append(**base, metadata={"a": {"b": {"c": {"d": {"e": "x"}}}}})
    assert collection.documents == []


@pytest.mark.asyncio
async def test_audit_store_initializes_tenant_and_time_indexes():
    collection = FakeAuditCollection()
    await MongoAuditEventStore(collection).initialize()
    assert len(collection.indexes) == 4
    assert any(("organization_id", 1) in fields for fields, _ in collection.indexes)



@pytest.mark.asyncio
async def test_audit_store_forwards_existing_transaction_session():
    collection = FakeAuditCollection()
    store = MongoAuditEventStore(collection)
    session = object()
    await store.append(
        organization_id="org-1",
        actor_issuer="https://identity.example.test/",
        actor_subject="user-1",
        action="nexus.task.approve",
        target_type="nexus_task",
        target_id="task-1",
        outcome="success",
        request_id="req-transaction-1",
        session=session,
    )
    assert collection.sessions == [session]



@pytest.mark.asyncio
async def test_audit_store_accepts_started_lifecycle_outcome():
    collection = FakeAuditCollection()
    store = MongoAuditEventStore(collection)
    event = await store.append(
        organization_id="org-1",
        actor_issuer="https://identity.example/",
        actor_subject="user-1",
        action="nexus.chat.request",
        target_type="project",
        target_id="project-1",
        outcome="started",
        request_id="request-started",
        metadata={"message_count": 1},
    )
    assert event["outcome"] == "started"



@pytest.mark.asyncio
async def test_audit_store_lists_bounded_project_scoped_specialist_tool_events():
    collection = FakeAuditCollection()
    store = MongoAuditEventStore(collection)
    base = {
        "organization_id": "org-1",
        "actor_issuer": "https://identity.example.test/",
        "actor_subject": "nexus-specialist:child-1",
        "target_type": "specialist_child",
        "target_id": "child-1",
        "outcome": "success",
        "request_id": "request",
    }
    for index, tool_name in enumerate(("search_indexed_repository", "read_indexed_repository_file", "read_indexed_repository_chunk")):
        await store.append(
            **(base | {"action": "nexus.tool.completed", "request_id": f"tool-{index}"}),
            occurred_at=datetime(2026, 11, 20, 10, index, tzinfo=timezone.utc),
            metadata={
                "project_id": "project-1",
                "parent_task_id": "task-1",
                "tool_name": tool_name,
                "arguments_sha256": f"{index:064x}",
                "tool_arguments": {"secret_path": "not-projected"},
            },
        )
    await store.append(
        **(base | {"target_id": "child-2", "action": "nexus.tool.completed", "request_id": "foreign"}),
        occurred_at=datetime(2026, 11, 20, 10, 5, tzinfo=timezone.utc),
        metadata={
            "project_id": "project-1", "parent_task_id": "task-1",
            "tool_name": "foreign_tool",
        },
    )
    events = await store.list_specialist_tool_events(
        organization_id="org-1", project_id="project-1",
        parent_task_id="task-1", child_id="child-1", limit=2,
    )

    assert [event["metadata"]["tool_name"] for event in events] == [
        "read_indexed_repository_file",
        "read_indexed_repository_chunk",
    ]
    assert all("tool_arguments" not in event["metadata"] for event in events)
    with pytest.raises(ValueError, match="limit"):
        await store.list_specialist_tool_events(
            organization_id="org-1", project_id="project-1",
            parent_task_id="task-1", child_id="child-1", limit=41,
        )
