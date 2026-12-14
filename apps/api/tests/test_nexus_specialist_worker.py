"""Security contract tests for the standalone specialist worker."""
import asyncio

import pytest
from pymongo.errors import DuplicateKeyError, PyMongoError

from odei_api.specialist_agent_worker import (
    _ALLOWED_ROLES,
    _READ_TOOLS,
    SpecialistAgentError,
    SpecialistWorker,
    _canonical_checkpoint,
)


class FakeIndexedTools:
    def schemas(self):
        return [
            {"name": name, "description": "read only", "parameters": {
                "type": "object", "properties": {}, "required": [], "additionalProperties": False,
            }}
            for name in (
                "list_indexed_repository_files",
                "search_indexed_repository",
                "read_indexed_repository_file",
                "read_indexed_repository_chunk",
                "propose_indexed_repository_file_change",
            )
        ]

    def execute(self, name, arguments):
        return "{}"


def test_specialist_worker_only_dispatches_read_only_roles_and_tools():
    worker = SpecialistWorker(
        store=None, snapshots=None, indexes=None, audit=None,
        worker_id="test-worker",
    )
    child = {
        "organization_id": "org-1",
        "project_id": "project-1",
        "child_id": "child-1",
        "child_issuer": "https://identity.example.test/",
        "child_subject": "nexus-specialist:child-1",
        "parent_task_id": "task-1",
        "role": "researcher",
        "model_id": "local",
        "snapshot_id": "snapshot-1",
        "snapshot_sha256": "a" * 64,
        "index_revision": 1,
    }
    loop = asyncio.new_event_loop()
    try:
        registry = worker._registry(child, FakeIndexedTools(), loop, child, asyncio.Lock())
        names = {item["name"] for item in registry.schemas()}
        assert _ALLOWED_ROLES == ("implementer", "planner", "researcher", "reviewer")
        assert names == set(_READ_TOOLS)
        assert "propose_indexed_repository_file_change" not in names
        assert names <= set(_READ_TOOLS)
    finally:
        loop.close()


class FakePinnedIndexStore:
    def __init__(self):
        self.calls = []

    async def get_pinned_chunks(self, **kwargs):
        self.calls.append(("chunks", kwargs))
        return [{"path": "src/main.py", "content": "safe"}]

    async def get_pinned_file_hashes(self, **kwargs):
        self.calls.append(("files", kwargs))
        return {"src/main.py": "a" * 64}

    async def get_state(self, **kwargs):
        raise AssertionError("specialist must not depend on the mutable active index pointer")


def test_specialist_worker_loads_the_exact_pinned_index_after_active_pointer_changes():
    index = FakePinnedIndexStore()
    worker = SpecialistWorker(
        store=None, snapshots=None, indexes=index, audit=None,
        worker_id="test-worker",
    )
    child = {
        "organization_id": "org-1",
        "project_id": "project-1",
        "index_revision": 7,
        "index_revision_id": "revision-seven",
        "snapshot_id": "snapshot-seven",
        "snapshot_sha256": "b" * 64,
    }

    chunks, file_hashes = asyncio.run(worker._load_pinned_index_context(child))

    assert chunks == [{"path": "src/main.py", "content": "safe"}]
    assert file_hashes == {"src/main.py": "a" * 64}
    expected_binding = {
        "organization_id": "org-1",
        "project_id": "project-1",
        "revision": 7,
        "revision_id": "revision-seven",
        "snapshot_id": "snapshot-seven",
        "snapshot_sha256": "b" * 64,
    }
    assert index.calls == [
        ("chunks", {**expected_binding, "limit": 500}),
        ("files", expected_binding),
    ]


def test_planner_worker_has_only_read_context_and_review_only_plan_tool():
    worker = SpecialistWorker(
        store=None, snapshots=None, indexes=None, audit=None,
        worker_id="test-worker",
    )
    child = {
        "organization_id": "org-1",
        "project_id": "project-1",
        "child_id": "child-planner",
        "child_issuer": "https://identity.example.test/",
        "child_subject": "nexus-specialist:child-planner",
        "parent_task_id": "task-1",
        "role": "planner",
        "model_id": "local",
        "snapshot_id": "snapshot-1",
        "snapshot_sha256": "a" * 64,
        "index_revision": 1,
        "index_revision_id": "revision-1",
    }
    loop = asyncio.new_event_loop()
    try:
        registry = worker._registry(child, FakeIndexedTools(), loop, child, asyncio.Lock())
        definitions = registry.schemas()
        names = {item["name"] for item in definitions}
        assert names == set(_READ_TOOLS) | {"submit_specialist_plan"}
        assert registry._tools["submit_specialist_plan"].capability == "task.plan"
        assert registry._tools["submit_specialist_plan"].approval_required is False
    finally:
        loop.close()


def test_planner_artifact_persistence_is_lease_fenced_and_advances_version():
    class FakeStore:
        def __init__(self):
            self.call = None

        async def save_checkpoint(self, **kwargs):
            self.call = kwargs
            return {"version": 9, "checkpoint_sha256": "d" * 64}

    store = FakeStore()
    worker = SpecialistWorker(
        store=store, snapshots=None, indexes=None, audit=None,
        worker_id="test-worker",
    )
    child = {
        "organization_id": "org-1",
        "child_id": "child-planner",
        "lease_token": "lease-token",
    }
    lease = {"version": 8}
    plan = {
        "title": "Review authentication",
        "summary": "Create an owner-reviewable plan.",
        "steps": [{
            "id": "inspect",
            "title": "Inspect routes",
            "description": "Review route and policy boundaries.",
            "acceptance_criteria": ["Relevant boundaries are documented."],
            "depends_on": [],
        }],
    }

    digest = asyncio.run(worker._persist_plan_artifact(
        child, lease, asyncio.Lock(), plan,
    ))

    assert digest == "d" * 64
    assert lease["version"] == 9
    assert store.call["expected_version"] == 8
    assert store.call["worker_id"] == "test-worker"
    assert store.call["checkpoint"] == {"phase": "plan_proposed", "plan_artifact": plan}
    assert child["plan_artifact_saved"] is True

    with pytest.raises(SpecialistAgentError, match="already submitted"):
        asyncio.run(worker._persist_plan_artifact(
            child, lease, asyncio.Lock(), plan,
        ))


def test_implementer_registry_exposes_only_read_tools_and_patch_proposal():
    worker = SpecialistWorker(
        store=None, snapshots=None, indexes=None, audit=None,
        worker_id="test-worker",
    )
    child = {
        "organization_id": "org-1",
        "project_id": "project-1",
        "child_id": "child-implementer",
        "child_issuer": "https://identity.example.test/",
        "child_subject": "nexus-specialist:child-implementer",
        "parent_task_id": "task-1",
        "role": "implementer",
        "model_id": "local",
        "snapshot_id": "snapshot-1",
        "snapshot_sha256": "a" * 64,
        "index_revision": 1,
        "index_revision_id": "revision-1",
    }
    loop = asyncio.new_event_loop()
    try:
        registry = worker._registry(child, FakeIndexedTools(), loop, child, asyncio.Lock())
        names = {item["name"] for item in registry.schemas()}
        assert names == set(_READ_TOOLS) | {"propose_indexed_repository_file_change"}
        assert registry._tools["propose_indexed_repository_file_change"].capability == "patch.propose"
        assert registry._tools["propose_indexed_repository_file_change"].approval_required is False
    finally:
        loop.close()


def test_implementer_proposal_is_persisted_as_owner_review_only_artifact():
    class FakeIndexed:
        def __init__(self):
            self.proposed_changes = {"src/main.py": "print('safe')\\n"}
            self.proposal_base_files = {"src/main.py": "print('old')\\n"}

    class FakeProposalStore:
        def __init__(self):
            self.created = None
            self.existing = None

        async def get_by_source_run(self, **kwargs):
            return self.existing

        async def create(self, **kwargs):
            self.created = kwargs
            return {"proposal_id": "proposal-123"}

    class FakeAudit:
        def __init__(self):
            self.events = []

        async def append(self, **kwargs):
            self.events.append(kwargs)

    class FakeLeaseStore:
        async def heartbeat(self, **kwargs):
            assert kwargs["expected_version"] == 8
            return {"version": 9}

    proposals = FakeProposalStore()
    audit = FakeAudit()
    worker = SpecialistWorker(
        store=FakeLeaseStore(), snapshots=None, indexes=None, audit=audit,
        worker_id="test-worker", proposals=proposals,
    )
    child = {
        "organization_id": "org-1",
        "project_id": "project-1",
        "child_id": "child-implementer",
        "child_issuer": "https://identity.example.test/",
        "child_subject": "nexus-specialist:child-implementer",
        "parent_task_id": "task-1",
        "role": "implementer",
        "model_id": "remote",
        "goal": "Prepare a safe patch proposal",
        "snapshot_id": "snapshot-1",
        "snapshot_sha256": "a" * 64,
        "index_revision": 1,
        "artifact_refs": [],
        "lease_token": "lease-token",
    }
    lease = {"version": 8}

    proposal_id = asyncio.run(worker._persist_implementer_proposal(
        child, FakeIndexed(), lease, asyncio.Lock(), requires_cloud_consent=True,
    ))

    assert proposal_id == "proposal-123"
    assert child["artifact_refs"] == ["proposal-123"]
    assert lease["version"] == 9
    assert proposals.created["proposal_source"] == "cloud_model"
    assert proposals.created["source_run_id"] == child["child_id"]
    assert proposals.created["source_kind"] == "specialist_proposal"
    assert proposals.created["source_snapshot_sha256"] == child["snapshot_sha256"]
    assert proposals.created["owner_subject"] == child["child_subject"]
    assert proposals.created["files"][0]["path"] == "src/main.py"
    assert proposals.created["files"][0]["base_sha256"] == __import__("hashlib").sha256(
        b"print('old')\\n"
    ).hexdigest()
    assert audit.events[0]["action"] == "nexus.specialist.proposal.created"



def test_implementer_proposal_retry_reuses_existing_child_artifact():
    class FakeIndexed:
        def __init__(self):
            self.proposed_changes = {"src/main.py": "print('safe')\\n"}
            self.proposal_base_files = {"src/main.py": "print('old')\\n"}

    class FakeProposalStore:
        def __init__(self):
            self.create_calls = 0

        async def get_by_source_run(self, **kwargs):
            assert kwargs["source_run_id"] == "child-implementer"
            return {
                "proposal_id": "proposal-existing",
                "source_snapshot_sha256": "a" * 64,
                "owner_issuer": "https://identity.example.test/",
                "owner_subject": "nexus-specialist:child-implementer",
                "proposal_source": "cloud_model",
            }

        async def create(self, **kwargs):
            self.create_calls += 1
            raise AssertionError("retry must not create a duplicate proposal")

    class FakeAudit:
        async def append(self, **kwargs):
            return None

    class FakeLeaseStore:
        async def heartbeat(self, **kwargs):
            return {"version": 9}

    proposals = FakeProposalStore()
    worker = SpecialistWorker(
        store=FakeLeaseStore(), snapshots=None, indexes=None, audit=FakeAudit(),
        worker_id="test-worker", proposals=proposals,
    )
    child = {
        "organization_id": "org-1",
        "project_id": "project-1",
        "child_id": "child-implementer",
        "child_issuer": "https://identity.example.test/",
        "child_subject": "nexus-specialist:child-implementer",
        "parent_task_id": "task-1",
        "role": "implementer",
        "model_id": "remote",
        "goal": "Prepare a safe patch proposal",
        "snapshot_id": "snapshot-1",
        "snapshot_sha256": "a" * 64,
        "index_revision": 1,
        "artifact_refs": [],
        "lease_token": "lease-token",
    }
    lease = {"version": 8}

    proposal_id = asyncio.run(worker._persist_implementer_proposal(
        child, FakeIndexed(), lease, asyncio.Lock(), requires_cloud_consent=True,
    ))

    assert proposal_id == "proposal-existing"
    assert child["artifact_refs"] == ["proposal-existing"]
    assert proposals.create_calls == 0



def test_worker_shutdown_cancels_agent_and_yields_lease_for_recovery():
    class FakeStore:
        def __init__(self):
            self.finish_calls = 0

        async def save_checkpoint(self, **kwargs):
            return {"version": kwargs["expected_version"] + 1}

        async def finish(self, **kwargs):
            self.finish_calls += 1
            raise AssertionError("shutdown must leave the lease to expire for recovery")

    class FakeAudit:
        def __init__(self):
            self.actions = []

        async def append(self, **kwargs):
            self.actions.append(kwargs["action"])

    store = FakeStore()
    audit = FakeAudit()
    worker = SpecialistWorker(
        store=store, snapshots=None, indexes=None, audit=audit,
        worker_id="test-worker", lease_seconds=5, heartbeat_seconds=1,
    )

    async def wait_for_cancellation(child, lease, cancelled, lease_lock):
        while not cancelled.is_set():
            await asyncio.sleep(0.001)
        return "interrupted"

    worker._execute = wait_for_cancellation
    child = {
        "organization_id": "org-1",
        "project_id": "project-1",
        "child_id": "child-shutdown",
        "child_issuer": "https://identity.example.test/",
        "child_subject": "nexus-specialist:child-shutdown",
        "parent_task_id": "task-1",
        "role": "researcher",
        "model_id": "local",
        "snapshot_id": "snapshot-1",
        "snapshot_sha256": "a" * 64,
        "index_revision": 1,
        "lease_token": "lease-token",
        "version": 1,
    }

    async def run():
        stop = asyncio.Event()
        task = asyncio.create_task(worker.process(child, stop=stop))
        await asyncio.sleep(0.01)
        stop.set()
        await task

    asyncio.run(run())

    assert store.finish_calls == 0
    assert "nexus.specialist.worker.shutdown_yielded" in audit.actions



def test_specialist_worker_publishes_idle_busy_and_stopping_liveness():
    class FakeHeartbeats:
        def __init__(self):
            self.calls = []

        async def heartbeat(self, **kwargs):
            self.calls.append(kwargs)

    heartbeats = FakeHeartbeats()
    worker = SpecialistWorker(
        store=None, snapshots=None, indexes=None, audit=None,
        worker_id="specialist-worker-test", heartbeats=heartbeats,
    )

    async def publish():
        await worker._publish_worker_heartbeat("idle")
        await worker._publish_worker_heartbeat("busy")
        await worker._publish_worker_heartbeat("stopping")

    asyncio.run(publish())

    assert heartbeats.calls == [
        {"worker_id": "specialist-worker-test", "status": "idle"},
        {"worker_id": "specialist-worker-test", "status": "busy"},
        {"worker_id": "specialist-worker-test", "status": "stopping"},
    ]



def test_specialist_worker_retries_transient_claim_poll_errors_and_marks_stopping():
    class FakeStore:
        def __init__(self):
            self.calls = 0

        async def claim_next(self, **kwargs):
            self.calls += 1
            raise PyMongoError("temporary database outage")

    class FakeHeartbeats:
        def __init__(self):
            self.statuses = []

        async def heartbeat(self, **kwargs):
            self.statuses.append(kwargs["status"])

    store = FakeStore()
    heartbeats = FakeHeartbeats()
    worker = SpecialistWorker(
        store=store, snapshots=None, indexes=None, audit=None,
        worker_id="specialist-worker-test", heartbeats=heartbeats,
    )

    async def run():
        stop = asyncio.Event()
        asyncio.get_running_loop().call_later(0.01, stop.set)
        await worker.serve(stop)

    asyncio.run(run())

    assert store.calls == 1
    assert heartbeats.statuses[0] == "idle"
    assert heartbeats.statuses[-1] == "stopping"



def test_planner_restart_recovers_saved_checkpoint_without_overwriting_or_rerunning():
    plan = {
        "title": "Review authentication",
        "summary": "Create an owner-reviewable plan.",
        "steps": [{
            "id": "inspect",
            "title": "Inspect routes",
            "description": "Review route and policy boundaries.",
            "acceptance_criteria": ["Relevant boundaries are documented."],
            "depends_on": [],
        }],
    }
    checkpoint = {"phase": "plan_proposed", "plan_artifact": plan}
    _, checkpoint_digest = _canonical_checkpoint(checkpoint)

    class FakeStore:
        def __init__(self):
            self.finish_call = None

        async def save_checkpoint(self, **kwargs):
            raise AssertionError("restart must not overwrite the durable plan checkpoint")

        async def finish(self, **kwargs):
            self.finish_call = kwargs
            return {"status": kwargs["outcome"]}

    class FakeAudit:
        def __init__(self):
            self.actions = []

        async def append(self, **kwargs):
            self.actions.append(kwargs["action"])

    store = FakeStore()
    audit = FakeAudit()
    worker = SpecialistWorker(
        store=store, snapshots=None, indexes=None, audit=audit,
        worker_id="test-worker",
    )
    child = {
        "organization_id": "org-1",
        "project_id": "project-1",
        "child_id": "child-planner-restart",
        "child_issuer": "https://identity.example.test/",
        "child_subject": "nexus-specialist:child-planner-restart",
        "parent_task_id": "task-1",
        "role": "planner",
        "model_id": "local",
        "snapshot_id": "snapshot-1",
        "snapshot_sha256": "a" * 64,
        "index_revision": 1,
        "lease_token": "lease-token",
        "version": 8,
        "checkpoint": checkpoint,
        "checkpoint_sha256": checkpoint_digest,
        "artifact_refs": [],
    }

    asyncio.run(worker.process(child))

    assert store.finish_call["expected_version"] == 8
    assert store.finish_call["outcome"] == "completed"
    assert "Recovered" in store.finish_call["output_summary"]
    assert child["checkpoint"] == checkpoint
    assert "nexus.specialist.worker.completed" in audit.actions



def test_implementer_retry_rejects_existing_proposal_with_mismatched_owner_identity():
    class FakeIndexed:
        def __init__(self):
            self.proposed_changes = {"src/main.py": "print('safe')\\n"}
            self.proposal_base_files = {"src/main.py": "print('old')\\n"}

    class FakeProposalStore:
        async def get_by_source_run(self, **kwargs):
            return {
                "proposal_id": "proposal-foreign-owner",
                "source_snapshot_sha256": "a" * 64,
                "owner_issuer": "https://identity.example.test/",
                "owner_subject": "nexus-specialist:another-child",
                "proposal_source": "cloud_model",
            }

        async def create(self, **kwargs):
            raise AssertionError("a mismatched existing proposal must not be replaced")

    class FakeLeaseStore:
        async def heartbeat(self, **kwargs):
            return {"version": 9}

    class FakeAudit:
        async def append(self, **kwargs):
            return None

    worker = SpecialistWorker(
        store=FakeLeaseStore(), snapshots=None, indexes=None, audit=FakeAudit(),
        worker_id="test-worker", proposals=FakeProposalStore(),
    )
    child = {
        "organization_id": "org-1",
        "project_id": "project-1",
        "child_id": "child-implementer",
        "child_issuer": "https://identity.example.test/",
        "child_subject": "nexus-specialist:child-implementer",
        "parent_task_id": "task-1",
        "role": "implementer",
        "model_id": "remote",
        "goal": "Prepare a safe patch proposal",
        "snapshot_id": "snapshot-1",
        "snapshot_sha256": "a" * 64,
        "index_revision": 1,
        "artifact_refs": [],
        "lease_token": "lease-token",
    }

    with pytest.raises(SpecialistAgentError, match="does not match"):
        asyncio.run(worker._persist_implementer_proposal(
            child, FakeIndexed(), {"version": 8}, asyncio.Lock(),
            requires_cloud_consent=True,
        ))



def test_implementer_proposal_duplicate_key_race_reconciles_existing_artifact():
    class FakeIndexed:
        def __init__(self):
            self.proposed_changes = {"src/main.py": "print('safe')\\n"}
            self.proposal_base_files = {"src/main.py": "print('old')\\n"}

    class FakeProposalStore:
        def __init__(self):
            self.lookups = 0

        async def get_by_source_run(self, **kwargs):
            self.lookups += 1
            if self.lookups == 1:
                return None
            return {
                "proposal_id": "proposal-race-winner",
                "source_snapshot_sha256": "a" * 64,
                "owner_issuer": "https://identity.example.test/",
                "owner_subject": "nexus-specialist:child-race",
                "proposal_source": "cloud_model",
            }

        async def create(self, **kwargs):
            raise DuplicateKeyError("unique source-run index won by concurrent worker")

    class FakeLeaseStore:
        async def heartbeat(self, **kwargs):
            return {"version": 9}

    class FakeAudit:
        async def append(self, **kwargs):
            return None

    worker = SpecialistWorker(
        store=FakeLeaseStore(), snapshots=None, indexes=None, audit=FakeAudit(),
        worker_id="test-worker", proposals=FakeProposalStore(),
    )
    child = {
        "organization_id": "org-1",
        "project_id": "project-1",
        "child_id": "child-race",
        "child_issuer": "https://identity.example.test/",
        "child_subject": "nexus-specialist:child-race",
        "parent_task_id": "task-1",
        "role": "implementer",
        "model_id": "remote",
        "goal": "Prepare a safe patch proposal",
        "snapshot_id": "snapshot-1",
        "snapshot_sha256": "a" * 64,
        "index_revision": 1,
        "artifact_refs": [],
        "lease_token": "lease-token",
    }

    proposal_id = asyncio.run(worker._persist_implementer_proposal(
        child, FakeIndexed(), {"version": 8}, asyncio.Lock(),
        requires_cloud_consent=True,
    ))

    assert proposal_id == "proposal-race-winner"
    assert child["artifact_refs"] == ["proposal-race-winner"]



def test_specialist_tool_audit_records_project_scope_and_real_outcome():
    class FakeAudit:
        def __init__(self):
            self.calls = []

        async def append(self, **kwargs):
            self.calls.append(kwargs)

    audit = FakeAudit()
    worker = SpecialistWorker(
        store=None, snapshots=None, indexes=None, audit=audit,
        worker_id="test-worker",
    )
    child = {
        "organization_id": "org-1",
        "project_id": "project-1",
        "child_id": "child-audit",
        "child_issuer": "https://identity.example.test/",
        "child_subject": "nexus-specialist:child-audit",
        "parent_task_id": "task-1",
        "role": "researcher",
        "model_id": "local",
        "snapshot_id": "snapshot-1",
        "snapshot_sha256": "a" * 64,
        "index_revision": 1,
        "artifact_refs": [],
    }

    asyncio.run(worker._audit(child, {
        "event": "nexus.tool.failed",
        "tool_name": "read_indexed_repository_file",
        "arguments_sha256": "b" * 64,
    }))

    event = audit.calls[0]
    assert event["action"] == "nexus.tool.failed"
    assert event["target_type"] == "specialist_child"
    assert event["target_id"] == "child-audit"
    assert event["outcome"] == "failure"
    assert event["metadata"]["project_id"] == "project-1"
    assert event["metadata"]["parent_task_id"] == "task-1"
    assert event["metadata"]["tool_name"] == "read_indexed_repository_file"
    assert event["metadata"]["arguments_sha256"] == "b" * 64


def test_reviewer_registry_exposes_only_same_task_execution_evidence_read_tools():
    worker = SpecialistWorker(
        store=None, snapshots=None, indexes=None, audit=None,
        worker_id="test-worker", execution_runs=object(),
        execution_artifacts=object(),
    )
    child = {
        "organization_id": "org-1", "project_id": "project-1",
        "child_id": "child-reviewer", "child_issuer": "https://identity.example.test/",
        "child_subject": "nexus-specialist:child-reviewer", "parent_task_id": "task-1",
        "role": "reviewer", "model_id": "local", "snapshot_id": "snapshot-1",
        "snapshot_sha256": "a" * 64, "index_revision": 1,
        "capabilities": ["workspace.inspect", "workspace.read", "execution.read"],
        "index_revision_id": "revision-1",
    }
    loop = asyncio.new_event_loop()
    try:
        registry = worker._registry(child, FakeIndexedTools(), loop, child, asyncio.Lock())
        definitions = registry.schemas()
        names = {item["name"] for item in definitions}
        assert names == set(_READ_TOOLS) | {
            "list_task_execution_results", "read_task_execution_output",
        }
        assert registry._tools["list_task_execution_results"].capability == "execution.read"
        assert registry._tools["read_task_execution_output"].capability == "execution.read"
        assert all(
            registry._tools[name].approval_required is False
            for name in ("list_task_execution_results", "read_task_execution_output")
        )
    finally:
        loop.close()


def test_legacy_reviewer_without_stored_execution_consent_gets_no_execution_evidence_tools():
    worker = SpecialistWorker(
        store=None, snapshots=None, indexes=None, audit=None,
        worker_id="test-worker", execution_runs=object(),
        execution_artifacts=object(),
    )
    child = {
        "organization_id": "org-1", "project_id": "project-1",
        "child_id": "child-legacy-reviewer", "child_issuer": "https://identity.example.test/",
        "child_subject": "nexus-specialist:child-legacy-reviewer", "parent_task_id": "task-1",
        "role": "reviewer", "model_id": "local", "snapshot_id": "snapshot-1",
        "snapshot_sha256": "a" * 64, "index_revision": 1,
        "index_revision_id": "revision-1",
        "capabilities": ["workspace.inspect", "workspace.read"],
    }
    loop = asyncio.new_event_loop()
    try:
        registry = worker._registry(child, FakeIndexedTools(), loop, child, asyncio.Lock())
        names = {item["name"] for item in registry.schemas()}
        assert "list_task_execution_results" not in names
        assert "read_task_execution_output" not in names
    finally:
        loop.close()


def test_consenting_implementer_can_read_same_task_execution_evidence_before_proposing_patch():
    worker = SpecialistWorker(
        store=None, snapshots=None, indexes=None, audit=None,
        worker_id="test-worker", execution_runs=object(),
        execution_artifacts=object(),
    )
    child = {
        "organization_id": "org-1", "project_id": "project-1",
        "child_id": "child-implementer-evidence", "child_issuer": "https://identity.example.test/",
        "child_subject": "nexus-specialist:child-implementer-evidence", "parent_task_id": "task-1",
        "role": "implementer", "model_id": "local", "snapshot_id": "snapshot-1",
        "snapshot_sha256": "a" * 64, "index_revision": 1,
        "index_revision_id": "revision-1",
        "capabilities": ["workspace.inspect", "workspace.read", "patch.propose", "execution.read"],
    }
    loop = asyncio.new_event_loop()
    try:
        registry = worker._registry(child, FakeIndexedTools(), loop, child, asyncio.Lock())
        names = {item["name"] for item in registry.schemas()}
        assert names == set(_READ_TOOLS) | {
            "propose_indexed_repository_file_change",
            "list_task_execution_results", "read_task_execution_output",
        }
        assert registry._tools["propose_indexed_repository_file_change"].capability == "patch.propose"
        assert registry._tools["list_task_execution_results"].capability == "execution.read"
    finally:
        loop.close()
