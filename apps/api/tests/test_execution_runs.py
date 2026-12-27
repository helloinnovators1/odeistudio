from __future__ import annotations

from datetime import datetime, timezone

import pytest

from odei_api.services.execution_runs import (
    ExecutionRun,
    ExecutionRunStatus,
    MongoExecutionRunStore,
    validate_execution_request,
)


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
    {"arguments": ("x\nmalicious",)}, {"arguments": ("x" * 1025,)},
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


class _GateCursor:
    def __init__(self, rows):
        self.rows = list(rows)

    def sort(self, field, direction):
        self.rows.sort(key=lambda row: row[field], reverse=direction < 0)
        return self

    def limit(self, count):
        self.rows = self.rows[:count]
        return self

    async def to_list(self, length):
        return self.rows[:length]


class _GateCollection:
    def __init__(self, rows=None):
        self.rows = list(rows or [])
        self.inserted = []

    @staticmethod
    def _value(row, key):
        value = row
        for part in key.split("."):
            value = value.get(part) if isinstance(value, dict) else None
        return value

    @classmethod
    def _matches(cls, row, query):
        for key, expected in query.items():
            actual = cls._value(row, key)
            if isinstance(expected, dict):
                if "$in" in expected and actual not in expected["$in"]:
                    return False
                if "$gt" in expected and not (actual is not None and actual > expected["$gt"]):
                    return False
            elif isinstance(actual, list):
                if expected not in actual:
                    return False
            elif actual != expected:
                return False
        return True

    def find(self, query, **_kwargs):
        return _GateCursor([row for row in self.rows if self._matches(row, query)])

    async def find_one_and_update(self, query, update, **_kwargs):
        for row in self.rows:
            if self._matches(row, query):
                for key, value in update.get("$set", {}).items():
                    target = row
                    parts = key.split(".")
                    for part in parts[:-1]:
                        target = target.setdefault(part, {})
                    target[parts[-1]] = value
                for key in update.get("$inc", {}):
                    row[key] = row.get(key, 0) + update["$inc"][key]
                for key in update.get("$unset", {}):
                    parts = key.split(".")
                    target = row
                    for part in parts[:-1]:
                        target = target.get(part, {})
                    if isinstance(target, dict):
                        target.pop(parts[-1], None)
                return dict(row)
        return None

    async def insert_one(self, document, **_kwargs):
        self.inserted.append(document)


class _GateAudit:
    def __init__(self):
        self.events = []

    async def append(self, **event):
        self.events.append(event)


@pytest.mark.asyncio
@pytest.mark.parametrize("succeeded", [True, False])
async def test_dispatch_gate_propagation_processes_all_dependents_beyond_batch_limit(succeeded):
    from odei_api.services.execution_runs import MongoExecutionRunStore

    organization_id = "org-a"
    project_id = "project-a"
    predecessor_id = "run-root"
    now = datetime.now(timezone.utc)

    def run_document(run_id, *, status, gate=None):
        document = {
            "_id": run_id,
            "organization_id": organization_id,
            "project_id": project_id,
            "task_id": f"task-{run_id}",
            "requester_issuer": "https://issuer.example",
            "requester_subject": "subject-a",
            "profile_id": "python",
            "snapshot_sha256": "a" * 64,
            "arguments": [],
            "status": status,
            "version": 0,
            "attempts": 0,
            "max_attempts": 3,
            "created_at": now,
            "updated_at": now,
        }
        if gate is not None:
            document["dispatch_gate"] = gate
        return document

    predecessor = run_document(predecessor_id, status="completed")
    dependents = [
        run_document(
            f"run-child-{index:03d}",
            status="queued",
            gate={
                "state": "blocked",
                "group_id": "group-a",
                "depends_on_run_ids": [predecessor_id],
            },
        )
        for index in range(205)
    ]
    runs = _GateCollection([predecessor, *dependents])
    events = _GateCollection()
    audit = _GateAudit()
    store = MongoExecutionRunStore(
        runs, events, object(), audit_store=audit, projects=object(),
    )

    await store._propagate_dispatch_gate(
        completed_run=predecessor,
        succeeded=succeeded,
        actor_id="worker-a",
        session=object(),
        task_collection=None,
        task_events=None,
    )

    expected_gate = "ready" if succeeded else "failed"
    expected_status = "queued" if succeeded else "cancelled"
    processed = [
        row for row in dependents
        if row["dispatch_gate"]["state"] == expected_gate
    ]
    assert len(processed) == 205
    assert all(row["status"] == expected_status for row in processed)
    assert all(row["version"] == 1 for row in processed)
    assert len(events.inserted) == 205
    assert len(audit.events) == 205
