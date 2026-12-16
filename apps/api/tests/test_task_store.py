from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace

import pytest

from odei_api.services.audit_store import MongoAuditEventStore
from odei_api.services.task_store import MongoTaskStore
from odei_api.services.tasks import (
    InvalidTaskTransition,
    TaskFinalReport,
    TaskRecord,
    TaskStatus,
    TaskStep,
    TaskStepReport,
    TaskStepStatus,
)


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

    async def find_one(self, query, session=None, sort=None):
        if "_id" in query:
            candidates = [self.documents.get(query["_id"])]
        else:
            candidates = list(self.documents.values())
        matches = [
            document for document in candidates
            if document and all(document.get(key) == value for key, value in query.items())
        ]
        if sort and matches:
            field, direction = sort[0]
            matches.sort(key=lambda row: row.get(field), reverse=direction < 0)
        if matches:
            return deepcopy(matches[0])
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


class FakeProjectCollection(FakeCollection):
    def __init__(self):
        super().__init__()
        self.documents["project-1"] = {
            "organization_id": "org-1", "project_id": "project-1",
            "status": "active", "lifecycle_write_seq": 0,
            "owner_issuer": "issuer", "owner_subject": "owner-1",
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
async def test_task_store_recovers_latest_task_by_exact_saved_conversation_and_owner():
    store, _, _ = make_store()
    task = replace(make_task(), conversation_id="conversation-1")
    created = await store.create_planned(task, plan="Inspect, implement, and verify.")
    recovered = await store.find_latest_for_conversation_owner(
        organization_id="org-1", project_id="project-1",
        conversation_id="conversation-1", owner_id="user-1",
    )
    assert recovered is not None
    assert recovered.id == created.id
    assert recovered.conversation_id == "conversation-1"
    assert await store.find_latest_for_conversation_owner(
        organization_id="org-1", project_id="project-1",
        conversation_id="conversation-1", owner_id="different-owner",
    ) is None
    assert await store.find_latest_for_conversation_owner(
        organization_id="org-2", project_id="project-1",
        conversation_id="conversation-1", owner_id="user-1",
    ) is None


@pytest.mark.asyncio
async def test_task_store_persists_and_revokes_continuation_consent_atomically():
    from odei_api.services.tasks import TaskStep, TaskStepStatus

    store, tasks, events = make_store()
    await store.initialize()
    task = TaskRecord(
        id="task-1", organization_id="org-1", project_id="project-1",
        owner_id="owner-1", goal="Execute plan", status=TaskStatus.CREATED,
        plan_steps=(TaskStep(
            "verify", "Verify", "Run checks", (), ("Checks pass",), TaskStepStatus.READY,
        ),),
    )
    planned = await store.create_planned(task, plan="Run checks", plan_steps=task.plan_steps)
    approved = await store.transition(
        organization_id="org-1", task_id="task-1", next_status=TaskStatus.APPROVED,
        expected_version=planned.version, actor_id="owner-1",
    )
    enabled = await store.set_autonomous_continuation(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        expected_version=approved.version, enabled=True,
        workspace_upload_consent=True, execution_consent=True,
        actor_id='["issuer","owner-1"]',
        audit_event={"organization_id": "org-1", "actor_issuer": "https://identity.example/",
                     "actor_subject": "owner-1", "action": "nexus.task.autonomous_continuation.enable",
                     "target_type": "nexus_task", "target_id": "task-1", "outcome": "success",
                     "request_id": "request-1", "metadata": {}},
    )
    assert enabled.autonomous_continuation_enabled is True
    assert enabled.autonomous_continuation_granted_by == '["issuer","owner-1"]'
    assert enabled.autonomous_continuation_granted_at is not None
    assert tasks.documents["task-1"]["autonomous_continuation_enabled"] is True
    enabled_events = [row for row in events.documents.values()
                      if row.get("type") == "task.autonomous_continuation.enabled"]
    assert len(enabled_events) == 1
    assert enabled_events[0]["version"] == enabled.version
    revoked = await store.set_autonomous_continuation(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        expected_version=enabled.version, enabled=False,
        workspace_upload_consent=False, execution_consent=False,
        actor_id='["issuer","owner-1"]',
        audit_event={"organization_id": "org-1", "actor_issuer": "https://identity.example/",
                     "actor_subject": "owner-1", "action": "nexus.task.autonomous_continuation.revoke",
                     "target_type": "nexus_task", "target_id": "task-1", "outcome": "success",
                     "request_id": "request-2", "metadata": {}},
    )
    assert revoked.autonomous_continuation_enabled is False
    assert revoked.autonomous_continuation_granted_by == '["issuer","owner-1"]'
    assert revoked.autonomous_continuation_revoked_at is not None
    assert revoked.autonomous_continuation_workspace_upload_consent is False
    assert revoked.autonomous_continuation_execution_consent is False
    assert tasks.documents["task-1"]["autonomous_continuation_enabled"] is False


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
async def test_prepare_step_repair_atomically_rearms_step_consumes_budget_and_audits():
    store, tasks, events = make_store()
    await store.create_planned(make_task(), plan="Inspect and repair")
    failed = TaskStep(
        "inspect", "Inspect", "Inspect repository", (), ("Repository inspected",),
        TaskStepStatus.FAILED, attempts=1, execution_id="run-failed-1",
        idempotency_key="nexus:org-1:project-1:task-1:inspect:1",
        capability_id="workspace.inspect", evidence_refs=("execution-artifact://artifact-1/stdout",),
    )
    tasks.documents["task-1"]["status"] = TaskStatus.REPAIRING.value
    tasks.documents["task-1"]["plan_steps"] = [store._step_document(failed)]
    prepared = await store.prepare_step_repair(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        step_id="inspect", expected_version=3, actor_id="user-1",
        max_iterations=3, audit_event=audit_event(),
    )
    assert prepared is not None
    task, iteration = prepared
    assert iteration == 1
    assert task.version == 4
    assert task.repair_iterations == 1
    step = task.plan_steps[0]
    assert step.status is TaskStepStatus.READY
    assert step.attempts == 1
    assert step.execution_id is None
    assert step.idempotency_key is None
    assert step.evidence_refs == ()
    assert tasks.documents["task-1"]["repair_iterations"] == 1
    assert list(events.documents.values())[-1]["type"] == "task.step.repair.prepared"
    audit_rows = list(store._audit_store._collection.documents.values())
    assert audit_rows[-1]["metadata"]["repair_iteration"] == 1


@pytest.mark.asyncio
async def test_prepare_step_repair_rolls_back_when_audit_fails():
    store, tasks, events = make_store(audit_collection=FailingAuditCollection())
    await store.create_planned(make_task(), plan="Inspect and repair")
    failed = TaskStep(
        "inspect", "Inspect", "Inspect repository", (), ("Repository inspected",),
        TaskStepStatus.FAILED, attempts=1, capability_id="workspace.inspect",
    )
    tasks.documents["task-1"]["status"] = TaskStatus.REPAIRING.value
    tasks.documents["task-1"]["plan_steps"] = [store._step_document(failed)]
    original_events = deepcopy(events.documents)
    with pytest.raises(RuntimeError, match="audit store unavailable"):
        await store.prepare_step_repair(
            organization_id="org-1", project_id="project-1", task_id="task-1",
            step_id="inspect", expected_version=3, actor_id="user-1",
            max_iterations=3, audit_event=audit_event(),
        )
    assert tasks.documents["task-1"]["version"] == 3
    assert tasks.documents["task-1"].get("repair_iterations", 0) == 0
    assert tasks.documents["task-1"]["plan_steps"][0]["status"] == "failed"
    assert events.documents == original_events


@pytest.mark.asyncio
async def test_prepare_step_repair_does_not_change_step_when_budget_exhausted():
    store, tasks, _events = make_store()
    await store.create_planned(make_task(), plan="Inspect and repair")
    failed = TaskStep(
        "inspect", "Inspect", "Inspect repository", (), ("Repository inspected",),
        TaskStepStatus.FAILED, attempts=1, capability_id="workspace.inspect",
    )
    tasks.documents["task-1"]["status"] = TaskStatus.REPAIRING.value
    tasks.documents["task-1"]["plan_steps"] = [store._step_document(failed)]
    tasks.documents["task-1"]["repair_iterations"] = 3
    prepared = await store.prepare_step_repair(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        step_id="inspect", expected_version=3, actor_id="user-1",
        max_iterations=3, audit_event=audit_event(),
    )
    assert prepared is None
    assert tasks.documents["task-1"]["plan_steps"][0]["status"] == "failed"
    assert tasks.documents["task-1"]["version"] == 3


def test_task_store_requires_project_lifecycle_collection():
    with pytest.raises(TypeError):
        MongoTaskStore(None, None, None)
    with pytest.raises(ValueError, match="Project lifecycle storage is required"):
        MongoTaskStore(None, None, None, projects=None)


@pytest.mark.asyncio
async def test_structured_plan_steps_persist_and_release_dependents_atomically():
    store, tasks, events = make_store()
    steps = (
        TaskStep("inspect", "Inspect", "Inspect project files", (),
                 ("Relevant files are identified",), TaskStepStatus.READY),
        TaskStep("implement", "Implement", "Implement the change", ("inspect",),
                 ("The change passes tests",), TaskStepStatus.BLOCKED),
    )
    created = await store.create_planned(make_task(), plan="Inspect then implement", plan_steps=steps)
    approved = await store.transition(
        organization_id="org-1", task_id="task-1", next_status=TaskStatus.APPROVED,
        expected_version=3,
    )
    executing = await store.transition(
        organization_id="org-1", task_id="task-1", next_status=TaskStatus.EXECUTING,
        expected_version=approved.version,
    )
    assert created.plan_steps[0].status is TaskStepStatus.READY
    assert created.plan_steps[1].status is TaskStepStatus.BLOCKED
    started = await store.transition_step(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        step_id="inspect", next_status=TaskStepStatus.RUNNING,
        expected_version=executing.version, actor_id="worker-1",
    )
    assert started.plan_steps[0].attempts == 1
    await store.transition_step(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        step_id="inspect", next_status=TaskStepStatus.VALIDATING,
        expected_version=executing.version + 1, actor_id="worker-1",
    )
    completed = await store.transition_step(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        step_id="inspect", next_status=TaskStepStatus.SUCCEEDED,
        expected_version=executing.version + 2, actor_id="worker-1", output_summary="Inspection passed",
        verified_criteria=("Relevant files are identified",),
        evidence_refs=("test://inspection/verified",),
    )
    assert completed.plan_steps[0].output_summary == "Inspection passed"
    assert completed.plan_steps[0].evidence_refs == ("test://inspection/verified",)
    assert tasks.documents["task-1"]["plan_steps"][0]["evidence_refs"] == ["test://inspection/verified"]
    correlated = replace(completed.plan_steps[0], execution_id="run-correlated-1",
                          idempotency_key="nexus:org-1:project-1:task-1:inspect:1")
    tasks.documents["task-1"]["plan_steps"][0] = store._step_document(correlated)
    restored = store._to_record(tasks.documents["task-1"])
    assert restored.plan_steps[0].execution_id == "run-correlated-1"
    assert completed.plan_steps[1].status is TaskStepStatus.READY
    step_events = [row for row in events.documents.values() if row["type"] == "task.step.status_changed"]
    assert [row["version"] for row in step_events] == [executing.version + 1, executing.version + 2, executing.version + 3]
    assert step_events[-1]["released_step_ids"] == ["implement"]
    assert tasks.documents["task-1"]["version"] == executing.version + 3


@pytest.mark.asyncio
async def test_terminal_task_transition_persists_plan_step_cancellation_atomically():
    store, tasks, events = make_store()
    steps = (
        TaskStep("inspect", "Inspect", "Inspect project files", (),
                 ("Relevant files are identified",), TaskStepStatus.READY),
        TaskStep("implement", "Implement", "Implement the change", ("inspect",),
                 ("The change passes tests",), TaskStepStatus.BLOCKED),
    )
    await store.create_planned(
        make_task(), plan="Inspect then implement", plan_steps=steps,
    )
    approved = await store.transition(
        organization_id="org-1", task_id="task-1",
        next_status=TaskStatus.APPROVED, expected_version=3,
    )
    executing = await store.transition(
        organization_id="org-1", task_id="task-1",
        next_status=TaskStatus.EXECUTING, expected_version=approved.version,
    )
    cancelled = await store.transition(
        organization_id="org-1", task_id="task-1",
        next_status=TaskStatus.CANCELLED, expected_version=executing.version,
    )
    raw = await tasks.find_one({"_id": "task-1", "organization_id": "org-1"})
    assert [step.status for step in cancelled.plan_steps] == [
        TaskStepStatus.CANCELLED, TaskStepStatus.CANCELLED,
    ]
    assert [step["status"] for step in raw["plan_steps"]] == [
        "cancelled", "cancelled",
    ]
    assert cancelled.final_report is not None
    assert cancelled.final_report.outcome == "cancelled"
    assert len(cancelled.final_report.unresolved_criteria) == 2
    assert raw["final_report"]["outcome"] == "cancelled"
    assert raw["version"] == executing.version + 1
    assert len(events.documents) == 7


def test_final_report_document_round_trips_all_step_evidence():
    from datetime import datetime, timezone

    report = TaskFinalReport(
        outcome="review_ready", summary="All plan steps passed.",
        generated_at=datetime.now(timezone.utc),
        steps=(TaskStepReport(
            id="verify", title="Run tests", status="succeeded", attempts=1,
            verified_criteria=("All tests pass",),
            evidence_refs=("execution-artifact://artifact-1/stdout",),
            output_summary="4 passed",
        ),),
        evidence_refs=("execution-artifact://artifact-1/stdout",),
    )
    document = MongoTaskStore._final_report_document(report)
    document["generated_at"] = report.generated_at.replace(tzinfo=None)  # PyMongo default UTC decoding
    restored = MongoTaskStore._to_record({
        "_id": "task-1", "organization_id": "org-1", "project_id": "project-1",
        "owner_id": "owner-1", "goal": "Verify", "status": "review_ready",
        "version": 7, "plan_steps": [], "final_report": document,
    })
    assert restored.final_report == report


@pytest.mark.asyncio
async def test_step_verification_and_review_ready_status_commit_in_one_transaction():
    store, tasks, events = make_store()
    steps = (
        TaskStep(
            "verify", "Verify", "Run the approved verification profile", (),
            ("All tests pass",), TaskStepStatus.READY,
        ),
    )
    await store.create_planned(make_task(), plan="Verify changes", plan_steps=steps)
    approved = await store.transition(
        organization_id="org-1", task_id="task-1",
        next_status=TaskStatus.APPROVED, expected_version=3,
    )
    executing = await store.transition(
        organization_id="org-1", task_id="task-1",
        next_status=TaskStatus.EXECUTING, expected_version=approved.version,
    )
    started = await store.transition_step(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        step_id="verify", next_status=TaskStepStatus.RUNNING,
        expected_version=executing.version, actor_id="worker-1",
    )
    validating = await store.transition_step(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        step_id="verify", next_status=TaskStepStatus.VALIDATING,
        expected_version=started.version, actor_id="worker-1",
    )
    from datetime import datetime, timezone

    report = TaskFinalReport(
        outcome="review_ready", summary="All plan steps passed.",
        generated_at=datetime.now(timezone.utc),
        steps=(TaskStepReport(
            id="verify", title="Verify", status="succeeded", attempts=1,
            verified_criteria=("All tests pass",),
            evidence_refs=("execution-artifact://artifact-1/stdout",),
            output_summary="4 passed",
        ),),
        evidence_refs=("execution-artifact://artifact-1/stdout",),
    )
    reviewed = await store.transition_step(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        step_id="verify", next_status=TaskStepStatus.SUCCEEDED,
        expected_version=validating.version, actor_id="worker-1",
        verified_criteria=("All tests pass",),
        evidence_refs=("execution-artifact://artifact-1/stdout",),
        next_task_status=TaskStatus.REVIEW_READY, final_report=report,
    )
    persisted = tasks.documents["task-1"]
    assert reviewed.status is TaskStatus.REVIEW_READY
    assert reviewed.plan_steps[0].status is TaskStepStatus.SUCCEEDED
    assert persisted["status"] == TaskStatus.REVIEW_READY.value
    assert persisted["version"] == reviewed.version
    assert reviewed.final_report == report
    assert persisted["final_report"]["summary"] == report.summary
    reconciliation_events = [
        row for row in events.documents.values()
        if row["type"] == "task.step.reconciled"
    ]
    assert len(reconciliation_events) == 1
    assert reconciliation_events[0]["version"] == reviewed.version
    with pytest.raises(InvalidTaskTransition, match="not allowed"):
        await store.transition(
            organization_id="org-1", task_id="task-1",
            next_status=TaskStatus.EXECUTING, expected_version=reviewed.version,
        )
    assert tasks.documents["task-1"]["final_report"]["outcome"] == "review_ready"
