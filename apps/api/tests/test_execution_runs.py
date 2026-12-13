from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from odei_api.services.execution_runs import (
    ExecutionRun,
    ExecutionRunConflict,
    ExecutionRunStatus,
    MongoExecutionRunStore,
    _cancel_unfinished_plan_steps,
    _terminal_task_report,
    validate_execution_request,
)
from odei_api.services.tasks import TaskStatus


def make_run(**overrides):
    values = {"id": "run-1", "organization_id": "org-1", "project_id": "project-1",
        "task_id": "task-1", "requester_issuer": "https://identity.example",
        "requester_subject": "subject-1", "profile_id": "python-tests",
        "snapshot_sha256": "a" * 64, "arguments": ("-q",)}
    values.update(overrides)
    return ExecutionRun(**values)

def test_new_run_is_queued_and_hides_lease_token():
    run = make_run()
    assert run.status is ExecutionRunStatus.QUEUED
    assert run.version == 0 and run.attempts == 0
    assert "lease_token" not in repr(run)

@pytest.mark.parametrize("overrides", [
    {"profile_id": "../python"}, {"snapshot_sha256": "A" * 64},
    {"snapshot_sha256": "not-a-digest"}, {"arguments": "python -m pytest"},
    {"arguments": ("x" + chr(10) + "malicious",)}, {"arguments": ("x" * 1025,)},
    {"arguments": tuple(str(i) for i in range(33))},
    {"organization_id": "../other-tenant"}, {"requester_issuer": "http://identity.example"},
])
def test_new_run_rejects_invalid_or_untrusted_fields(overrides):
    with pytest.raises((ValueError, TypeError)):
        make_run(**overrides)

def test_argument_vector_is_not_shell_joined():
    args = validate_execution_request(profile_id="node-tests", snapshot_sha256="b" * 64,
        arguments=("--runInBand", "path with spaces/test.py"))
    assert args == ("--runInBand", "path with spaces/test.py")

def test_persisted_non_initial_state_can_be_hydrated():
    run = make_run(status=ExecutionRunStatus.LEASED, version=1, attempts=1,
                   worker_id="worker-1", lease_token="f" * 32)
    assert run.status is ExecutionRunStatus.LEASED
    assert run.version == 1
    assert run.attempts == 1
    assert "f" * 32 not in repr(run)



def test_bound_run_pins_repository_identity_and_exact_base():
    run = make_run(
        repository_binding_version=4, repository_id=123,
        repository_node_id="R_kgDOabc", repository_installation_id=77,
        repository_owner="Acme", repository_name="Service",
        repository_default_branch="main", repository_base_sha="b" * 40,
    )
    assert run.repository_binding_version == 4
    assert run.repository_base_sha == "b" * 40


def test_worker_provenance_requires_complete_exact_review_metadata():
    values = {
        "repository_binding_version": 4, "repository_id": 123,
        "repository_node_id": "R_kgDOabc", "repository_installation_id": 77,
        "repository_owner": "Acme", "repository_name": "Service",
        "repository_default_branch": "main", "repository_base_sha": "b" * 40,
        "worker_commit_sha": "c" * 40, "worker_tree_sha": "d" * 40,
        "worker_branch": "odei/nexus/run-1", "worker_pull_request_number": 12,
        "worker_pull_request_url": "https://github.com/Acme/Service/pull/12",
        "worker_provenance_at": datetime.now(timezone.utc),
    }
    run = make_run(**values)
    assert run.worker_commit_sha == "c" * 40
    assert run.worker_pull_request_number == 12
    with pytest.raises(ValueError):
        make_run(repository_binding_version=4)
    with pytest.raises(ValueError):
        make_run(**{**values, "worker_pull_request_url": "https://evil.example/pull/12"})




def test_execution_run_store_requires_project_lifecycle_collection():
    with pytest.raises(TypeError):
        MongoExecutionRunStore(None, None, None)
    with pytest.raises(ValueError, match="Project lifecycle storage is required"):
        MongoExecutionRunStore(None, None, None, projects=None)


def test_execution_cancellation_persists_only_unfinished_plan_steps_as_cancelled():
    now = datetime.now(timezone.utc)
    original = [
        {"id": "done", "status": "succeeded", "updated_at": None},
        {"id": "already-cancelled", "status": "cancelled", "updated_at": None},
        {"id": "ready", "status": "ready", "updated_at": None},
        {"id": "blocked", "status": "blocked", "updated_at": None},
        {"id": "running", "status": "running", "updated_at": None},
        {"id": "validating", "status": "validating", "updated_at": None},
        {"id": "failed", "status": "failed", "updated_at": None},
    ]

    cancelled = _cancel_unfinished_plan_steps(original, now)

    assert [step["status"] for step in cancelled] == [
        "succeeded", "cancelled", "cancelled", "cancelled", "cancelled", "cancelled", "cancelled",
    ]
    assert cancelled[0]["updated_at"] is None
    assert cancelled[1]["updated_at"] is None
    assert all(step["updated_at"] == now for step in cancelled[2:])
    # The helper returns new documents and does not mutate the in-memory source task.
    assert [step["status"] for step in original] == [
        "succeeded", "cancelled", "ready", "blocked", "running", "validating", "failed",
    ]


def test_execution_cancellation_builds_durable_terminal_task_report():
    now = datetime.now(timezone.utc)
    task = {
        "_id": "task-1", "organization_id": "org-1", "project_id": "project-1",
        "owner_id": "owner-1", "goal": "Implement change", "status": "executing",
        "version": 4, "plan_steps": [{
            "id": "verify", "title": "Run tests", "description": "Verify changes",
            "depends_on": [], "acceptance_criteria": ["All tests pass"],
            "status": "ready", "attempts": 0,
        }],
    }
    cancelled_steps = _cancel_unfinished_plan_steps(task["plan_steps"], now)
    report = _terminal_task_report(task, TaskStatus.CANCELLED, cancelled_steps, now)
    assert report is not None
    assert report["outcome"] == "cancelled"
    assert report["steps"][0]["status"] == "cancelled"
    assert report["unresolved_criteria"] == ["verify: All tests pass"]


def test_execution_failure_builds_durable_report_after_repair_budget_exhaustion():
    now = datetime.now(timezone.utc)
    task = {
        "_id": "task-1", "organization_id": "org-1", "project_id": "project-1",
        "owner_id": "owner-1", "goal": "Implement change", "status": "executing",
        "version": 4, "repair_iterations": 3, "plan_steps": [{
            "id": "verify", "title": "Run tests", "description": "Verify changes",
            "depends_on": [], "acceptance_criteria": ["All tests pass"],
            "status": "failed", "attempts": 3,
        }],
    }
    report = _terminal_task_report(task, TaskStatus.FAILED, task["plan_steps"], now)
    assert report is not None
    assert report["outcome"] == "failed"
    assert report["steps"][0]["attempts"] == 3
    assert report["unresolved_criteria"] == ["verify: All tests pass"]


def test_legacy_task_cancellation_without_goal_or_steps_is_safe():
    now = datetime.now(timezone.utc)
    task = {
        "_id": "legacy-task", "organization_id": "org-1",
        "project_id": "project-1", "status": "executing",
    }
    assert _terminal_task_report(task, TaskStatus.CANCELLED, [], now) is None


@pytest.mark.parametrize("steps", ["malformed", [None], [{"id": "bad"}]])
def test_execution_cancellation_rejects_malformed_plan_step_documents(steps):
    with pytest.raises(ExecutionRunConflict, match="malformed"):
        _cancel_unfinished_plan_steps(steps, datetime.now(timezone.utc))


def test_plan_step_run_requires_durable_idempotency_and_round_trips():
    with pytest.raises(ValueError, match="idempotency key"):
        make_run(plan_step_id="inspect")
    run = make_run(plan_step_id="inspect", idempotency_key="nexus:org-1:project-1:task-1:inspect:1")
    document = MongoExecutionRunStore._document(run, datetime.now(timezone.utc))
    restored = MongoExecutionRunStore._from_document(document)
    assert restored.plan_step_id == "inspect"
    assert restored.idempotency_key == "nexus:org-1:project-1:task-1:inspect:1"



class _AsyncTransaction:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class _MongoSession(_AsyncTransaction):
    async def start_transaction(self):
        return _AsyncTransaction()


class _MongoClient:
    def start_session(self):
        return _MongoSession()


class _ProjectFence:
    async def update_one(self, query, update, **kwargs):
        assert query["status"] == "active"
        return type("UpdateResult", (), {"matched_count": 1})()


class _SpecialistRunCollection:
    def __init__(self, row):
        self.row = row

    async def find_one(self, query, **kwargs):
        if query.get("_id") == self.row["_id"]:
            return dict(self.row)
        return None

    async def find_one_and_update(self, query, update, **kwargs):
        assert query["_id"] == self.row["_id"]
        assert query["specialist_agent_id"] == "child-1"
        assert query["specialist_role"] == "test_engineer"
        self.row.update(update["$set"])
        for key, amount in update["$inc"].items():
            self.row[key] += amount
        return dict(self.row)


class _ExecutionEvents:
    def __init__(self):
        self.values = []

    async def insert_one(self, event, **kwargs):
        self.values.append(event)


@pytest.mark.asyncio
async def test_claim_specialist_run_requires_live_child_lease_and_exact_binding():
    now = datetime.now(timezone.utc)
    run = make_run(
        snapshot_id="snapshot-1", plan_step_id="verify", idempotency_key="idem-1",
    )
    row = MongoExecutionRunStore._document(run, now)
    row.update({
        "specialist_agent_id": "child-1",
        "specialist_role": "test_engineer",
        "specialist_grant_version": 1,
        "specialist_capabilities": ["execution.run", "workspace.inspect"],
    })
    runs, events = _SpecialistRunCollection(row), _ExecutionEvents()
    store = MongoExecutionRunStore(
        runs, events, _MongoClient(), projects=_ProjectFence(),
    )
    child = {
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": "task-1", "child_agent_id": "child-1",
        "execution_run_id": "run-1", "role": "test_engineer",
        "grant_version": 1, "capabilities": ["execution.run", "workspace.inspect"],
        "spawned_by": '["https://identity.example","subject-1"]',
        "status": "running", "worker_id": "worker-1", "lease_token": "f" * 32,
        "lease_expires_at": now + timedelta(seconds=60),
    }

    claimed = await store.claim_specialist_run(child=child, worker_id="worker-1")

    assert claimed is not None
    assert claimed.status is ExecutionRunStatus.LEASED
    assert claimed.worker_id == "worker-1"
    assert claimed.lease_token
    assert claimed.attempts == 1
    assert events.values[0]["type"] == "execution.specialist.leased"
    assert events.values[0]["specialist_agent_id"] == "child-1"


@pytest.mark.asyncio
async def test_claim_specialist_run_rejects_expired_or_ungranted_child_lease():
    now = datetime.now(timezone.utc)
    run = make_run(snapshot_id="snapshot-1", plan_step_id="verify", idempotency_key="idem-2")
    row = MongoExecutionRunStore._document(run, now)
    row.update({
        "specialist_agent_id": "child-1", "specialist_role": "test_engineer",
        "specialist_grant_version": 1, "specialist_capabilities": ["execution.run"],
    })
    store = MongoExecutionRunStore(
        _SpecialistRunCollection(row), _ExecutionEvents(), _MongoClient(),
        projects=_ProjectFence(),
    )
    child = {
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": "task-1", "child_agent_id": "child-1",
        "execution_run_id": "run-1", "role": "test_engineer",
        "grant_version": 1, "capabilities": ["execution.run"],
        "spawned_by": '["https://identity.example","subject-1"]',
        "status": "running", "worker_id": "worker-1", "lease_token": "f" * 32,
        "lease_expires_at": now - timedelta(seconds=1),
    }
    with pytest.raises(ExecutionRunConflict, match="approved execution lease"):
        await store.claim_specialist_run(child=child, worker_id="worker-1")
