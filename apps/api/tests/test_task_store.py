from copy import deepcopy
from types import SimpleNamespace

import pytest

from odei_api.services.audit_store import MongoAuditEventStore
from odei_api.services.task_store import MongoTaskStore
from odei_api.services.tasks import InvalidTaskTransition, TaskRecord, TaskStatus


class FakeTransaction:
    def __init__(self, collections):
        self.collections = collections
        self.snapshots = None

    async def __aenter__(self):
        self.snapshots = [deepcopy(collection.documents) for collection in self.collections]
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        if exc_type is not None and self.snapshots is not None:
            for collection, snapshot in zip(self.collections, self.snapshots):
                collection.documents = snapshot
        return False


class FakeSession:
    def __init__(self, collections):
        self.collections = collections

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def start_transaction(self):
        return FakeTransaction(self.collections)


class FakeClient:
    def __init__(self, collections):
        self.collections = collections

    def start_session(self):
        return FakeSession(self.collections)


class FakeCursor:
    def __init__(self, documents):
        self.documents = documents

    def sort(self, field, direction):
        self.documents.sort(key=lambda row: row[field], reverse=direction < 0)
        return self

    def limit(self, count):
        self.documents = self.documents[:count]
        return self

    async def to_list(self, length):
        return deepcopy(self.documents[:length])


class FakeCollection:
    def __init__(self):
        self.documents = {}

    async def create_index(self, *args, **kwargs):
        return "index"

    async def insert_one(self, document, session=None):
        key = document["_id"] if "_id" in document else document["event_id"]
        self.documents[key] = deepcopy(document)

    def find(self, query):
        minimum = query["version"]["$gt"]
        rows = [
            deepcopy(row) for row in self.documents.values()
            if row.get("organization_id") == query["organization_id"]
            and row.get("task_id") == query["task_id"]
            and row.get("version", -1) > minimum
        ]
        return FakeCursor(rows)

    async def find_one(self, query):
        document = self.documents.get(query["_id"])
        if document and document["organization_id"] == query["organization_id"]:
            return deepcopy(document)
        return None

    async def find_one_and_update(self, query, update, return_document=None, session=None):
        document = self.documents.get(query["_id"])
        if not document:
            return None
        for key, expected in query.items():
            if key == "$or":
                matched = False
                for clause in expected:
                    for field, condition in clause.items():
                        value = document.get(field)
                        if "$lt" in condition and value is not None and value < condition["$lt"]:
                            matched = True
                        if condition.get("$exists") is False and field not in document:
                            matched = True
                if not matched:
                    return None
            elif document.get(key) != expected:
                return None
        for key, value in update.get("$set", {}).items():
            document[key] = deepcopy(value)
        for key, value in update.get("$inc", {}).items():
            document[key] = document.get(key, 0) + value
        return deepcopy(document)



class HistoryCursor:
    def __init__(self, rows):
        self.rows = rows

    def sort(self, fields):
        for field, direction in reversed(fields):
            self.rows.sort(key=lambda row: row[field], reverse=direction < 0)
        return self

    def limit(self, count):
        self.rows = self.rows[:count]
        return self

    async def to_list(self, length):
        return deepcopy(self.rows[:length])


class HistoryCollection:
    def __init__(self, rows):
        self.rows = deepcopy(rows)

    def find(self, query):
        rows = [
            deepcopy(row) for row in self.rows
            if row["organization_id"] == query["organization_id"]
            and row["project_id"] == query["project_id"]
            and ("owner_id" not in query or row["owner_id"] == query["owner_id"])
        ]
        if "$or" in query:
            clauses = query["$or"]
            rows = [
                row for row in rows
                if row["created_at"] < clauses[0]["created_at"]["$lt"]
                or (
                    row["created_at"] == clauses[1]["created_at"]
                    and row["_id"] < clauses[1]["_id"]["$lt"]
                )
            ]
        return HistoryCursor(rows)


class FakeProjectCollection(FakeCollection):
    def __init__(self):
        super().__init__()
        self.documents["project-1"] = {
            "organization_id": "org-1", "project_id": "project-1",
            "status": "active", "lifecycle_write_seq": 0,
        }

    async def update_one(self, query, update, session=None):
        row = self.documents.get(query.get("project_id"))
        if row is None or row.get("organization_id") != query.get("organization_id"):
            return SimpleNamespace(matched_count=0)
        status = query.get("status")
        if isinstance(status, dict):
            allowed = status.get("$in", [])
            if row.get("status") not in allowed:
                return SimpleNamespace(matched_count=0)
        elif row.get("status") != status:
            return SimpleNamespace(matched_count=0)
        row["lifecycle_write_seq"] += update.get("$inc", {}).get("lifecycle_write_seq", 0)
        return SimpleNamespace(matched_count=1)


class FailingEventCollection(FakeCollection):
    async def insert_one(self, document, session=None):
        raise RuntimeError("event store unavailable")


def make_task():
    return TaskRecord(
        id="task-1", organization_id="org-1", project_id="project-1",
        owner_id="user-1", goal="Implement project indexing",
    )


def make_store(events_collection=None, audit_collection=None):
    tasks = FakeCollection()
    events = events_collection or FakeCollection()
    audit_events = audit_collection or FakeCollection()
    projects = FakeProjectCollection()
    client = FakeClient([tasks, events, audit_events, projects])
    audit_store = MongoAuditEventStore(audit_events)
    return MongoTaskStore(
        tasks, events, client, audit_store=audit_store, projects=projects,
    ), tasks, events


@pytest.mark.asyncio
async def test_task_store_scopes_reads_to_organization():
    store, _, _ = make_store()
    await store.initialize()
    await store.create(make_task())
    assert await store.get(organization_id="org-1", task_id="task-1") is not None
    assert await store.get(organization_id="org-other", task_id="task-1") is None


@pytest.mark.asyncio
async def test_task_transition_persists_state_and_separate_event():
    store, tasks, events = make_store()
    await store.initialize()
    await store.create(make_task())
    task = await store.transition(
        organization_id="org-1", task_id="task-1",
        next_status=TaskStatus.CONTEXT_GATHERING, expected_version=0,
    )
    assert task.status is TaskStatus.CONTEXT_GATHERING
    assert task.version == 1
    raw_task = await tasks.find_one({"_id": "task-1", "organization_id": "org-1"})
    assert "events" not in raw_task
    event_rows = list(events.documents.values())
    assert len(event_rows) == 2
    assert event_rows[-1]["to_status"] == "context_gathering"


@pytest.mark.asyncio
async def test_task_create_rolls_back_when_event_insert_fails():
    store, tasks, _ = make_store(FailingEventCollection())
    with pytest.raises(RuntimeError, match="event store unavailable"):
        await store.create(make_task())
    assert tasks.documents == {}


@pytest.mark.asyncio
async def test_task_transition_rejects_wrong_organization():
    store, _, _ = make_store()
    await store.create(make_task())
    with pytest.raises(KeyError, match="not found"):
        await store.transition(
            organization_id="wrong-org", task_id="task-1",
            next_status=TaskStatus.CONTEXT_GATHERING, expected_version=0,
        )


@pytest.mark.asyncio
async def test_task_transition_rejects_stale_version():
    store, _, _ = make_store()
    await store.create(make_task())
    await store.transition(
        organization_id="org-1", task_id="task-1",
        next_status=TaskStatus.CONTEXT_GATHERING, expected_version=0,
    )
    with pytest.raises(InvalidTaskTransition):
        await store.transition(
            organization_id="org-1", task_id="task-1",
            next_status=TaskStatus.PLANNING, expected_version=0,
        )




@pytest.mark.asyncio
async def test_list_for_project_is_owner_scoped_and_stably_cursor_paginated():
    from datetime import datetime, timezone

    now = datetime(2026, 12, 25, tzinfo=timezone.utc)
    rows = [
        {
            "_id": task_id, "organization_id": "org-1", "project_id": "project-1",
            "owner_id": owner, "goal": task_id, "status": "awaiting_approval",
            "plan": "plan", "version": 3, "created_at": now, "updated_at": now,
        }
        for task_id, owner in (
            ("task-c", "owner-a"), ("task-b", "owner-a"), ("task-a", "owner-b"),
        )
    ]
    collection = HistoryCollection(rows)
    store = MongoTaskStore(
        collection, FakeCollection(), FakeClient([]), projects=FakeProjectCollection(),
    )
    first, has_more = await store.list_for_project(
        organization_id="org-1", project_id="project-1", owner_id="owner-a", limit=1,
    )
    assert [task.id for task in first] == ["task-c"]
    assert has_more is True
    second, has_more = await store.list_for_project(
        organization_id="org-1", project_id="project-1", owner_id="owner-a", limit=1,
        before_created_at=first[-1].created_at, before_task_id=first[-1].id,
    )
    assert [task.id for task in second] == ["task-b"]
    assert has_more is False
    all_tasks, _ = await store.list_for_project(
        organization_id="org-1", project_id="project-1", limit=10,
    )
    assert [task.id for task in all_tasks] == ["task-c", "task-b", "task-a"]


@pytest.mark.asyncio
async def test_list_for_project_rejects_partial_or_invalid_cursor():
    store, _, _ = make_store()
    with pytest.raises(ValueError, match="timestamp and task id"):
        await store.list_for_project(
            organization_id="org-1", project_id="project-1",
            before_task_id="task-1",
        )
    with pytest.raises(ValueError, match="page size"):
        await store.list_for_project(
            organization_id="org-1", project_id="project-1", limit=101,
        )


def audit_event():
    return {
        "organization_id": "org-1",
        "actor_issuer": "https://identity.example.test/",
        "actor_subject": "user-1",
        "action": "nexus.task.create",
        "target_type": "nexus_task",
        "target_id": "task-1",
        "outcome": "success",
        "request_id": "req-task-1",
        "metadata": {"project_id": "project-1"},
    }


@pytest.mark.asyncio
async def test_create_planned_atomically_persists_approval_ready_task_lifecycle_and_audit():
    store, tasks, events = make_store()
    await store.initialize()
    result = await store.create_planned(
        make_task(), plan="Inspect, implement, test", audit_event=audit_event()
    )
    assert result.status is TaskStatus.AWAITING_APPROVAL
    assert result.version == 3
    assert result.plan == "Inspect, implement, test"
    rows = sorted(events.documents.values(), key=lambda row: row["version"])
    assert [row["version"] for row in rows] == [0, 1, 2, 3]
    assert [row.get("to_status", row.get("status")) for row in rows] == [
        "created", "context_gathering", "planning", "awaiting_approval",
    ]
    assert rows[-1]["type"] == "task.approval.requested"
    assert tasks.documents["task-1"]["status"] == "awaiting_approval"
    audit_rows = list(store._audit_store._collection.documents.values())
    assert len(audit_rows) == 1
    assert audit_rows[0]["action"] == "nexus.task.create"
    assert audit_rows[0]["target_id"] == "task-1"


@pytest.mark.asyncio
async def test_create_planned_rolls_back_task_and_all_events_on_event_failure():
    store, tasks, events = make_store(FailingEventCollection())
    with pytest.raises(RuntimeError, match="event store unavailable"):
        await store.create_planned(make_task(), plan="Plan")
    assert tasks.documents == {}
    assert events.documents == {}


@pytest.mark.asyncio
async def test_create_planned_rejects_empty_plan():
    store, _, _ = make_store()
    with pytest.raises(ValueError, match="non-empty plan"):
        await store.create_planned(make_task(), plan="  ")



class FailingAuditCollection(FakeCollection):
    async def insert_one(self, document, session=None):
        raise RuntimeError("audit store unavailable")


@pytest.mark.asyncio
async def test_planned_task_and_lifecycle_roll_back_when_audit_insert_fails():
    store, tasks, events = make_store(audit_collection=FailingAuditCollection())
    with pytest.raises(RuntimeError, match="audit store unavailable"):
        await store.create_planned(
            make_task(), plan="Plan", audit_event=audit_event()
        )
    assert tasks.documents == {}
    assert events.documents == {}


@pytest.mark.asyncio
async def test_task_transition_and_event_roll_back_when_audit_insert_fails():
    store, tasks, events = make_store(audit_collection=FailingAuditCollection())
    await store.create(make_task())
    with pytest.raises(RuntimeError, match="audit store unavailable"):
        await store.transition(
            organization_id="org-1", task_id="task-1",
            next_status=TaskStatus.CONTEXT_GATHERING, expected_version=0,
            audit_event=audit_event(),
        )
    assert tasks.documents["task-1"]["status"] == "created"
    assert tasks.documents["task-1"]["version"] == 0
    assert len(events.documents) == 1


@pytest.mark.asyncio
async def test_task_transition_commits_audit_and_state_together():
    store, tasks, events = make_store()
    await store.create(make_task())
    updated = await store.transition(
        organization_id="org-1", task_id="task-1",
        next_status=TaskStatus.CONTEXT_GATHERING, expected_version=0,
        audit_event=audit_event(),
    )
    audit_rows = list(store._audit_store._collection.documents.values())
    assert updated.status is TaskStatus.CONTEXT_GATHERING
    assert tasks.documents["task-1"]["status"] == "context_gathering"
    assert len(events.documents) == 2
    assert len(audit_rows) == 1


@pytest.mark.asyncio
async def test_basic_task_create_commits_audit_with_task_and_event():
    store, tasks, events = make_store()
    await store.create(make_task(), audit_event=audit_event())
    assert tasks.documents["task-1"]["status"] == "created"
    assert len(events.documents) == 1
    audit_rows = list(store._audit_store._collection.documents.values())
    assert len(audit_rows) == 1
    assert audit_rows[0]["action"] == "nexus.task.create"


@pytest.mark.asyncio
async def test_basic_task_create_rolls_back_when_audit_insert_fails():
    store, tasks, events = make_store(audit_collection=FailingAuditCollection())
    with pytest.raises(RuntimeError, match="audit store unavailable"):
        await store.create(make_task(), audit_event=audit_event())
    assert tasks.documents == {}
    assert events.documents == {}


@pytest.mark.asyncio
async def test_task_events_use_ordered_reconnectable_version_cursor():
    store, _, _ = make_store()
    await store.create_planned(make_task(), plan="Plan")
    rows, has_more = await store.list_events(
        organization_id="org-1", task_id="task-1", after_version=-1, limit=2
    )
    assert [row["version"] for row in rows] == [0, 1]
    assert has_more is True
    next_rows, next_has_more = await store.list_events(
        organization_id="org-1", task_id="task-1", after_version=1, limit=2
    )
    assert [row["version"] for row in next_rows] == [2, 3]
    assert next_has_more is False


@pytest.mark.asyncio
async def test_task_events_reject_invalid_cursor_and_limit():
    store, _, _ = make_store()
    with pytest.raises(ValueError, match="cursor or page size"):
        await store.list_events(
            organization_id="org-1", task_id="task-1", after_version=-2
        )
    with pytest.raises(ValueError, match="cursor or page size"):
        await store.list_events(
            organization_id="org-1", task_id="task-1", limit=101
        )



@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("next_status", "expected_event_type"),
    [
        (TaskStatus.APPROVED, "task.approved"),
        (TaskStatus.CANCELLED, "task.cancelled"),
        (TaskStatus.EXPIRED, "task.expired"),
    ],
)
async def test_task_approval_and_cancellation_emit_semantic_event_types(
    next_status, expected_event_type
):
    store, _, events = make_store()
    await store.create_planned(make_task(), plan="Plan")
    await store.transition(
        organization_id="org-1",
        task_id="task-1",
        next_status=next_status,
        expected_version=3,
    )
    ordered = sorted(events.documents.values(), key=lambda row: row["version"])
    assert ordered[-1]["type"] == expected_event_type



@pytest.mark.asyncio
async def test_repair_iterations_are_atomic_audited_and_bounded_per_task():
    store, tasks, _events = make_store()
    await store.initialize()
    await store.create(make_task())
    audit_event = {
        "organization_id": "org-1", "actor_issuer": "https://identity.example/",
        "actor_subject": "user-1", "action": "nexus.execution.repair_context.read",
        "target_type": "nexus_execution_run", "target_id": "run-1",
        "outcome": "success", "request_id": "repair-1",
        "metadata": {"project_id": "project-1", "task_id": "task-1", "repair_iteration": 1},
    }
    for expected in (1, 2, 3):
        iteration = await store.consume_repair_iteration(
            organization_id="org-1", project_id="project-1", task_id="task-1",
            max_iterations=3, audit_event={**audit_event, "request_id": "repair-" + str(expected)},
        )
        assert iteration == expected
    assert await store.consume_repair_iteration(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        max_iterations=3, audit_event={**audit_event, "request_id": "repair-4"},
    ) is None
    raw = await tasks.find_one({"_id": "task-1", "organization_id": "org-1"})
    assert raw["repair_iterations"] == 3
    assert len(store._audit_store._collection.documents) == 3


@pytest.mark.asyncio
async def test_repair_iteration_rolls_back_when_audit_fails():
    store, tasks, _events = make_store(audit_collection=FailingEventCollection())
    await store.create(make_task())
    audit_event = {
        "organization_id": "org-1", "actor_issuer": "https://identity.example/",
        "actor_subject": "user-1", "action": "nexus.execution.repair_context.read",
        "target_type": "nexus_execution_run", "target_id": "run-1",
        "outcome": "success", "request_id": "repair-1", "metadata": {},
    }
    with pytest.raises(RuntimeError, match="event store unavailable"):
        await store.consume_repair_iteration(
            organization_id="org-1", project_id="project-1", task_id="task-1",
            max_iterations=3, audit_event=audit_event,
        )
    raw = await tasks.find_one({"_id": "task-1", "organization_id": "org-1"})
    assert raw.get("repair_iterations", 0) == 0




def test_task_store_requires_project_lifecycle_collection():
    with pytest.raises(TypeError):
        MongoTaskStore(None, None, None)
    with pytest.raises(ValueError, match="Project lifecycle storage is required"):
        MongoTaskStore(None, None, None, projects=None)
