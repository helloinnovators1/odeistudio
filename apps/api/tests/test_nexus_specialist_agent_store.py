"""Validation tests for durable NEXUS specialist-agent records."""
from datetime import datetime, timedelta, timezone

import pytest

from odei_api.services.nexus_specialist_agents import (
    SpecialistAgentConflict,
    _active_project_owner_consent,
    _actor_id,
    _grant,
    _id,
    _safe_child_payload,
    _validate_execution_run_binding,
)


def test_specialist_grant_is_sorted_and_deduplicated_only_when_valid():
    assert _grant("investigator", ("workspace.read", "workspace.inspect")) == [
        "workspace.inspect", "workspace.read",
    ]


@pytest.mark.parametrize(
    "role,grant",
    [
        ("unknown", ("workspace.inspect",)),
        ("investigator", ()),
        ("investigator", ["workspace.inspect"]),
        ("investigator", ("",)),
        ("investigator", ("x" * 65,)),
        ("investigator", ("workspace.inspect", "workspace.inspect")),
        ("investigator", ("execution.run",)),
    ],
)
def test_invalid_specialist_grants_fail_closed(role, grant):
    with pytest.raises(ValueError):
        _grant(role, grant)


@pytest.mark.parametrize("value", ["", "../other", "a b", "x" * 129, None])
def test_specialist_resource_ids_reject_path_and_malformed_values(value):
    with pytest.raises(ValueError):
        _id(value, "child_agent_id")


def test_specialist_resource_ids_accept_opaque_safe_ids():
    assert _id("child.agent-01:run_2", "child_agent_id") == "child.agent-01:run_2"



def test_canonical_identity_owner_key_is_accepted():
    owner_key = '["https://issuer.example","subject-123"]'
    assert _actor_id(owner_key) == owner_key


@pytest.mark.parametrize("value", ["", "x" * 1025, "actor\nforged"])
def test_invalid_actor_identity_is_rejected(value):
    with pytest.raises(ValueError):
        _actor_id(value)



def test_specialist_checkpoint_is_bounded_and_secret_fields_are_rejected():
    assert _safe_child_payload({"summary": "safe"}, "checkpoint") == {"summary": "safe"}
    with pytest.raises(ValueError):
        _safe_child_payload({"api_token": "sensitive"}, "checkpoint")
    with pytest.raises(ValueError):
        _safe_child_payload({"bad": object()}, "checkpoint")



def _approved_run():
    return {
        "status": "queued",
        "task_id": "parent-task",
        "snapshot_id": "snapshot-1",
        "plan_step_id": "verify",
        "requester_issuer": "https://issuer.example",
        "requester_subject": "subject-123",
    }


def _queued_child():
    return {
        "status": "queued",
        "parent_task_id": "parent-task",
        "spawned_by": '["https://issuer.example","subject-123"]', "capabilities": ["execution.run"],
    }


def test_specialist_binding_accepts_only_parent_owners_approved_queued_plan_run():
    _validate_execution_run_binding(
        _queued_child(), _approved_run(),
        '["https://issuer.example","subject-123"]',
    )


@pytest.mark.parametrize(
    "run,actor_id",
    [
        ({**_approved_run(), "status": "running"}, '["https://issuer.example","subject-123"]'),
        ({**_approved_run(), "task_id": "other-task"}, '["https://issuer.example","subject-123"]'),
        ({**_approved_run(), "snapshot_id": None}, '["https://issuer.example","subject-123"]'),
        ({**_approved_run(), "plan_step_id": None}, '["https://issuer.example","subject-123"]'),
        ({**_approved_run(), "requester_subject": "other-owner"}, '["https://issuer.example","subject-123"]'),
        (_approved_run(), '["https://issuer.example","other-subject"]'),
    ],
)
def test_specialist_binding_rejects_unapproved_cross_task_or_non_owner_run(run, actor_id):
    with pytest.raises(PermissionError):
        _validate_execution_run_binding(_queued_child(), run, actor_id)


def test_specialist_binding_rejects_already_claimed_child():
    child = {**_queued_child(), "status": "running"}
    with pytest.raises(SpecialistAgentConflict):
        _validate_execution_run_binding(
            child, _approved_run(), '["https://issuer.example","subject-123"]',
        )



class _AsyncContext:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class _Session(_AsyncContext):
    async def start_transaction(self):
        return _AsyncContext()


class _Client:
    def start_session(self):
        return _Session()


class _Collection:
    def __init__(self, row=None):
        self.row = row
        self.updates = []
        self.inserts = []

    async def find_one(self, query, *args, **kwargs):
        return self.row

    async def update_one(self, query, update, *args, **kwargs):
        self.updates.append((query, update))
        return type("UpdateResult", (), {"matched_count": 1, "modified_count": 1})()

    async def find_one_and_update(self, query, update, *args, **kwargs):
        self.updates.append((query, update))
        if self.row is None:
            return None
        self.row.update(update.get("$set", {}))
        for key, amount in update.get("$inc", {}).items():
            self.row[key] = self.row.get(key, 0) + amount
        return dict(self.row)

    async def insert_one(self, document, *args, **kwargs):
        self.inserts.append(document)


class _AuditStore:
    def __init__(self):
        self.events = []

    async def append(self, **event):
        self.events.append(event)


@pytest.mark.asyncio
async def test_specialist_binding_atomically_links_only_existing_owner_approved_run():
    from odei_api.services.nexus_specialist_agents import MongoSpecialistAgentStore

    owner_key = '["https://issuer.example","subject-123"]'
    now = datetime.now(timezone.utc)
    child = {
        "_id": "child-1", "child_agent_id": "child-1",
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": "parent-task", "spawned_by": owner_key,
        "role": "test_engineer", "capabilities": ["workspace.inspect", "execution.run"],
        "grant_version": 1, "status": "queued", "version": 0,
        "execution_run_id": None,
    }
    run = {
        "_id": "run-1", "organization_id": "org-1", "project_id": "project-1",
        "task_id": "parent-task", "requester_issuer": "https://issuer.example",
        "requester_subject": "subject-123", "status": "queued", "version": 0,
        "snapshot_id": "snapshot-1", "plan_step_id": "verify",
    }
    parent = {
        "_id": "parent-task", "organization_id": "org-1", "project_id": "project-1",
        "owner_id": owner_key, "status": "executing",
        "autonomous_continuation_enabled": True,
        "autonomous_continuation_workspace_upload_consent": True,
        "autonomous_continuation_execution_consent": True,
        "autonomous_continuation_granted_by": owner_key,
        "autonomous_continuation_granted_at": now,
        "autonomous_continuation_revoked_at": None,
    }
    project = {
        "organization_id": "org-1", "project_id": "project-1",
        "owner_issuer": "https://issuer.example", "owner_subject": "subject-123",
    }
    agents, events = _Collection(child), _Collection()
    runs, run_events = _Collection(run), _Collection()
    projects, tasks, audit = _Collection(project), _Collection(parent), _AuditStore()
    store = MongoSpecialistAgentStore(
        agents, events, _Client(), projects, tasks, audit, runs, run_events,
    )
    result = await store.bind_approved_execution_run(
        organization_id="org-1", project_id="project-1",
        child_agent_id="child-1", execution_run_id="run-1",
        actor_id=owner_key,
        audit_event={
            "organization_id": "org-1", "actor_issuer": "https://issuer.example",
            "actor_subject": "subject-123", "action": "nexus.specialist.execution.bind",
            "target_type": "nexus_task", "target_id": "run-1",
            "outcome": "success", "request_id": "request-1",
        },
    )
    assert result["execution_run_id"] == "run-1"
    assert result["version"] == 1
    assert agents.updates[0][1]["$set"]["execution_run_id"] == "run-1"
    assert runs.updates[0][1]["$set"]["specialist_agent_id"] == "child-1"
    assert events.inserts[0]["event"] == "specialist.execution_bound"
    assert run_events.inserts[0]["type"] == "execution.specialist.bound"
    assert audit.events[0]["action"] == "nexus.specialist.execution.bind"



def test_specialist_consent_must_match_current_project_owner_and_active_task_grant():
    owner_key = '["https://issuer.example","subject-123"]'
    parent = {
        "owner_id": owner_key, "status": "executing",
        "autonomous_continuation_enabled": True,
        "autonomous_continuation_workspace_upload_consent": True,
        "autonomous_continuation_execution_consent": True,
        "autonomous_continuation_granted_by": owner_key,
        "autonomous_continuation_granted_at": datetime.now(timezone.utc),
        "autonomous_continuation_revoked_at": None,
    }
    project = {
        "owner_issuer": "https://issuer.example",
        "owner_subject": "subject-123",
    }
    assert _active_project_owner_consent(
        parent, project, expected_task_owner=owner_key,
    )
    changed_owner = {**project, "owner_subject": "another-owner"}
    assert not _active_project_owner_consent(
        parent, changed_owner, expected_task_owner=owner_key,
    )
    revoked = {**parent, "autonomous_continuation_revoked_at": datetime.now(timezone.utc)}
    assert not _active_project_owner_consent(
        revoked, project, expected_task_owner=owner_key,
    )



@pytest.mark.asyncio
async def test_cancelling_specialist_atomically_cancels_its_bound_execution_run():
    from odei_api.services.nexus_specialist_agents import MongoSpecialistAgentStore

    owner_key = '["https://issuer.example","subject-123"]'
    child = {
        "_id": "child-1", "child_agent_id": "child-1",
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": "parent-task", "spawned_by": owner_key,
        "role": "test_engineer", "capabilities": ["execution.run"],
        "grant_version": 1, "status": "queued", "version": 2,
        "execution_run_id": "run-1",
    }
    run = {
        "_id": "run-1", "organization_id": "org-1", "project_id": "project-1",
        "task_id": "parent-task", "specialist_agent_id": "child-1",
        "status": "queued", "version": 4,
    }
    agents, events = _Collection(child), _Collection()
    runs, run_events = _Collection(run), _Collection()
    audit = _AuditStore()
    store = MongoSpecialistAgentStore(
        agents, events, _Client(), _Collection(), _Collection(), audit,
        runs, run_events,
    )
    await store.cancel(
        organization_id="org-1", project_id="project-1",
        child_agent_id="child-1", actor_id=owner_key,
        audit_event={
            "organization_id": "org-1", "actor_issuer": "https://issuer.example",
            "actor_subject": "subject-123", "action": "nexus.specialist.cancel",
            "target_type": "nexus_task", "target_id": "parent-task",
            "outcome": "success", "request_id": "request-cancel",
        },
    )
    assert agents.row["status"] == "cancelled"
    assert runs.updates[0][1]["$set"]["status"] == "cancelled"
    assert runs.updates[0][1]["$set"]["cancel_requested"] is True
    assert runs.updates[0][1]["$set"]["lease_token"] is None
    assert run_events.inserts[0]["type"] == "execution.specialist.cancelled"
    assert audit.events[0]["action"] == "nexus.specialist.cancel"



def _finish_consent_fixtures(*, continuation_enabled=True):
    owner_key = '["https://issuer.example","subject-123"]'
    now = datetime.now(timezone.utc)
    child = {
        "_id": "child-1", "child_agent_id": "child-1",
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": "parent-task", "spawned_by": owner_key,
        "role": "investigator", "capabilities": ["workspace.inspect"],
        "grant_version": 1, "status": "running", "version": 2,
        "worker_id": "worker-1", "lease_token": "a" * 32,
        "lease_expires_at": now + timedelta(seconds=60),
        "execution_run_id": None,
    }
    parent = {
        "owner_id": owner_key, "status": "validating",
        "autonomous_continuation_enabled": continuation_enabled,
        "autonomous_continuation_workspace_upload_consent": True,
        "autonomous_continuation_execution_consent": True,
        "autonomous_continuation_granted_by": owner_key,
        "autonomous_continuation_granted_at": now,
        "autonomous_continuation_revoked_at": None,
    }
    project = {"owner_issuer": "https://issuer.example", "owner_subject": "subject-123"}
    return owner_key, child, parent, project


@pytest.mark.asyncio
async def test_specialist_finish_revalidates_consent_while_parent_task_is_validating():
    from odei_api.services.nexus_specialist_agents import MongoSpecialistAgentStore

    _owner_key, child, parent, project = _finish_consent_fixtures()
    agents, events, audit = _Collection(child), _Collection(), _AuditStore()
    store = MongoSpecialistAgentStore(
        agents, events, _Client(), _Collection(project), _Collection(parent), audit,
        _Collection(), _Collection(),
    )
    result = await store.finish(
        organization_id="org-1", project_id="project-1", child_agent_id="child-1",
        worker_id="worker-1", lease_token="a" * 32, expected_version=2,
        outcome="completed", result={"summary": "approved test profile completed"},
    )
    assert result["status"] == "completed"
    assert result["result"]["summary"] == "approved test profile completed"
    assert events.inserts[0]["event"] == "specialist.completed"
    assert audit.events[0]["action"] == "nexus.specialist.completed"


@pytest.mark.asyncio
async def test_specialist_finish_commits_cancellation_when_consent_was_revoked():
    from odei_api.services.nexus_specialist_agents import MongoSpecialistAgentStore

    _owner_key, child, parent, project = _finish_consent_fixtures(continuation_enabled=False)
    agents, events, audit = _Collection(child), _Collection(), _AuditStore()
    store = MongoSpecialistAgentStore(
        agents, events, _Client(), _Collection(project), _Collection(parent), audit,
        _Collection(), _Collection(),
    )
    with pytest.raises(SpecialistAgentConflict, match="consent was revoked"):
        await store.finish(
            organization_id="org-1", project_id="project-1", child_agent_id="child-1",
            worker_id="worker-1", lease_token="a" * 32, expected_version=2,
            outcome="completed", result={"summary": "must not commit"},
        )
    assert agents.row["status"] == "cancelled"
    assert events.inserts[0]["event"] == "specialist.cancelled_consent_revoked"
    assert audit.events[0]["action"] == "nexus.specialist.consent_revoked"



@pytest.mark.asyncio
async def test_expired_specialist_with_exhausted_lease_attempts_is_terminalized():
    from odei_api.services.nexus_specialist_agents import MongoSpecialistAgentStore

    now = datetime.now(timezone.utc)
    child = {
        "_id": "child-exhausted", "child_agent_id": "child-exhausted",
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": "parent-task", "spawned_by": "owner",
        "role": "test_engineer", "capabilities": ["execution.run"],
        "status": "running", "version": 9, "attempt": 4,
        "execution_run_id": None,
        "lease_expires_at": now - timedelta(seconds=1),
    }
    agents, events, audit = _Collection(child), _Collection(), _AuditStore()
    projects = _Collection({"organization_id": "org-1", "project_id": "project-1"})
    store = MongoSpecialistAgentStore(
        agents, events, _Client(), projects, _Collection(), audit,
        _Collection(), _Collection(),
    )
    claimed = await store.claim_next(worker_id="worker-1", lease_seconds=60)
    assert claimed is None
    assert agents.updates[0][1]["$set"]["status"] == "failed"
    assert agents.updates[0][1]["$set"]["lease_token"] is None
    assert agents.updates[0][1]["$inc"]["version"] == 1
    assert events.inserts[0]["event"] == "specialist.failed_lease_attempts_exhausted"
    assert audit.events[0]["action"] == "nexus.specialist.lease_exhausted"
