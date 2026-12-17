"""MongoDB replica-set acceptance tests for dependency-gated execution dispatch."""
from __future__ import annotations

import asyncio
import os
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient

from odei_api.services.audit_store import MongoAuditEventStore
from odei_api.services.execution_runs import (
    ExecutionRun,
    ExecutionRunStatus,
    MongoExecutionRunStore,
)
from odei_api.services.parallel_jobs import MongoParallelJobStore


def _parallel_audit_event(organization_id: str, group_id: str, action: str) -> dict:
    return {
        "organization_id": organization_id,
        "actor_issuer": "https://identity.example.test/",
        "actor_subject": "owner",
        "action": action,
        "target_type": "nexus_parallel_job_group",
        "target_id": group_id,
        "outcome": "success",
        "request_id": uuid4().hex,
        "metadata": {"project_id": "project-integration"},
    }


def _audit_event(organization_id: str, target_id: str, action: str) -> dict:
    return {
        "organization_id": organization_id,
        "actor_issuer": "https://identity.example.test/",
        "actor_subject": "owner",
        "action": action,
        "target_type": "nexus_execution_run",
        "target_id": target_id,
        "outcome": "success",
        "request_id": uuid4().hex,
        "metadata": {"source": "parallel-worker-integration"},
    }


@pytest.mark.asyncio
async def test_execution_dispatch_gate_blocks_dependents_until_predecessor_completes():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_dispatch_gate_integration_{uuid4().hex}"
    database = client[database_name]
    audit = MongoAuditEventStore(database["audit_events"])
    runs = MongoExecutionRunStore(
        database["execution_runs"], database["execution_run_events"], client,
        audit_store=audit, projects=database["projects"],
    )
    jobs = MongoParallelJobStore(
        database["nexus_parallel_jobs"], database["nexus_parallel_job_groups"],
        database["nexus_parallel_job_events"], client, database["projects"],
    )
    tasks, task_events = database["tasks"], database["task_events"]
    organization_id, project_id = "org-gate", "project-gate"
    issuer, subject = "https://identity.example.test/", "owner"
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await database["projects"].insert_one({
            "organization_id": organization_id, "project_id": project_id, "status": "active",
        })
        await audit.initialize()
        await runs.initialize()
        await jobs.initialize()
        await task_events.create_index(
            [("organization_id", 1), ("task_id", 1), ("version", 1)], unique=True,
        )
        run_ids, task_ids = [uuid4().hex, uuid4().hex], [uuid4().hex, uuid4().hex]
        for index, (run_id, task_id) in enumerate(zip(run_ids, task_ids)):
            await tasks.insert_one({
                "_id": task_id, "organization_id": organization_id,
                "project_id": project_id, "status": "executing", "version": 1,
            })
            await runs.create(
                ExecutionRun(
                    id=run_id, organization_id=organization_id, project_id=project_id,
                    task_id=task_id, requester_issuer=issuer, requester_subject=subject,
                    profile_id="python-tests", snapshot_sha256=("c" if index == 0 else "d") * 64,
                    arguments=(),
                ),
                audit_event=_audit_event(organization_id, run_id, "nexus.execution.create"),
            )
        specialist_run_id, specialist_task_id = uuid4().hex, uuid4().hex
        await tasks.insert_one({
            "_id": specialist_task_id, "organization_id": organization_id,
            "project_id": project_id, "status": "executing", "version": 1,
        })
        await runs.create(ExecutionRun(
            id=specialist_run_id, organization_id=organization_id, project_id=project_id,
            task_id=specialist_task_id, requester_issuer=issuer, requester_subject=subject,
            profile_id="python-tests", snapshot_sha256="e" * 64, arguments=(),
        ))
        await database["execution_runs"].update_one(
            {"_id": specialist_run_id, "organization_id": organization_id},
            {"$set": {"specialist_agent_id": "child-test-engineer"}},
        )
        await jobs.create_group(
            organization_id=organization_id, project_id=project_id, group_id="ordered-workflow",
            jobs=[
                {"job_id": "step-one", "payload": {
                    "execution_run_id": run_ids[0],
                    "requested_by_issuer": issuer, "requested_by_subject": subject,
                }},
                {"job_id": "step-two", "depends_on": ["step-one"], "payload": {
                    "execution_run_id": run_ids[1],
                    "requested_by_issuer": issuer, "requested_by_subject": subject,
                }},
            ],
            audit_store=audit,
            audit_event=_parallel_audit_event(
                organization_id, "ordered-workflow", "nexus.parallel_jobs.create",
            ),
            execution_runs=database["execution_runs"],
            execution_run_events=database["execution_run_events"],
            requester_issuer=issuer, requester_subject=subject,
        )

        first_claim, competing_claim = await asyncio.gather(
            runs.claim_next(worker_id="worker-one"),
            runs.claim_next(worker_id="worker-two"),
        )
        first = first_claim or competing_claim
        first_worker = "worker-one" if first_claim is not None else "worker-two"
        assert first is not None and first.id == run_ids[0]
        assert (first_claim is None) != (competing_claim is None)
        assert await runs.claim_next(worker_id="worker-three") is None
        await runs.mark_running(
            organization_id=organization_id, run_id=run_ids[0],
            worker_id=first_worker, lease_token=first.lease_token,
        )
        assert await runs.claim_next(worker_id="worker-two") is None
        await runs.mark_collecting(
            organization_id=organization_id, run_id=run_ids[0],
            worker_id=first_worker, lease_token=first.lease_token,
        )
        await runs.finish(
            organization_id=organization_id, run_id=run_ids[0],
            worker_id=first_worker, lease_token=first.lease_token,
            outcome=ExecutionRunStatus.COMPLETED,
            audit_event=_audit_event(organization_id, run_ids[0], "nexus.execution.complete"),
            tasks=tasks, task_events=task_events,
        )
        second = await runs.claim_next(worker_id="worker-two")
        assert second is not None and second.id == run_ids[1]
        # The generic execution worker must never claim a run reserved for a specialist.
        assert await runs.claim_next(worker_id="worker-three") is None
        events, _ = await runs.list_events(
            organization_id=organization_id, run_id=run_ids[1], limit=100,
        )
        assert any(event["type"] == "execution.dispatch_gate.created" for event in events)
        assert any(event["type"] == "execution.dispatch_gate.released" for event in events)
    finally:
        await client.drop_database(database_name)
        await client.close()


@pytest.mark.asyncio
async def test_failed_predecessor_cancels_blocked_run_and_repairs_its_task():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_dispatch_gate_failure_{uuid4().hex}"
    database = client[database_name]
    audit = MongoAuditEventStore(database["audit_events"])
    runs = MongoExecutionRunStore(
        database["execution_runs"], database["execution_run_events"], client,
        audit_store=audit, projects=database["projects"],
    )
    jobs = MongoParallelJobStore(
        database["nexus_parallel_jobs"], database["nexus_parallel_job_groups"],
        database["nexus_parallel_job_events"], client, database["projects"],
    )
    tasks, task_events = database["tasks"], database["task_events"]
    organization_id, project_id = "org-gate-fail", "project-gate-fail"
    issuer, subject = "https://identity.example.test/", "owner"
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await database["projects"].insert_one({
            "organization_id": organization_id, "project_id": project_id, "status": "active",
        })
        await audit.initialize()
        await runs.initialize()
        await jobs.initialize()
        await task_events.create_index(
            [("organization_id", 1), ("task_id", 1), ("version", 1)], unique=True,
        )
        run_ids, task_ids = [uuid4().hex, uuid4().hex], [uuid4().hex, uuid4().hex]
        for index, (run_id, task_id) in enumerate(zip(run_ids, task_ids)):
            await tasks.insert_one({
                "_id": task_id, "organization_id": organization_id,
                "project_id": project_id, "status": "executing", "version": 1,
            })
            await runs.create(
                ExecutionRun(
                    id=run_id, organization_id=organization_id, project_id=project_id,
                    task_id=task_id, requester_issuer=issuer, requester_subject=subject,
                    profile_id="python-tests", snapshot_sha256=("e" if index == 0 else "f") * 64,
                    arguments=(),
                ),
                audit_event=_audit_event(organization_id, run_id, "nexus.execution.create"),
            )
        await jobs.create_group(
            organization_id=organization_id, project_id=project_id, group_id="failed-workflow",
            jobs=[
                {"job_id": "failed-step", "payload": {
                    "execution_run_id": run_ids[0],
                    "requested_by_issuer": issuer, "requested_by_subject": subject,
                }},
                {"job_id": "blocked-step", "depends_on": ["failed-step"], "payload": {
                    "execution_run_id": run_ids[1],
                    "requested_by_issuer": issuer, "requested_by_subject": subject,
                }},
            ],
            audit_store=audit,
            audit_event=_parallel_audit_event(
                organization_id, "failed-workflow", "nexus.parallel_jobs.create",
            ),
            execution_runs=database["execution_runs"],
            execution_run_events=database["execution_run_events"],
            requester_issuer=issuer, requester_subject=subject,
        )
        first = await runs.claim_next(worker_id="worker-fail")
        assert first is not None and first.id == run_ids[0]
        await runs.mark_running(
            organization_id=organization_id, run_id=run_ids[0],
            worker_id="worker-fail", lease_token=first.lease_token,
        )
        await runs.mark_collecting(
            organization_id=organization_id, run_id=run_ids[0],
            worker_id="worker-fail", lease_token=first.lease_token,
        )
        await runs.finish(
            organization_id=organization_id, run_id=run_ids[0],
            worker_id="worker-fail", lease_token=first.lease_token,
            outcome=ExecutionRunStatus.FAILED,
            audit_event=_audit_event(organization_id, run_ids[0], "nexus.execution.failed"),
            tasks=tasks, task_events=task_events,
        )
        blocked = await runs.get(organization_id=organization_id, run_id=run_ids[1])
        task = await tasks.find_one({"_id": task_ids[1], "organization_id": organization_id})
        assert blocked is not None and blocked.status is ExecutionRunStatus.CANCELLED
        assert task is not None and task["status"] == "repairing"
        assert await runs.claim_next(worker_id="worker-after-failure") is None
    finally:
        await client.drop_database(database_name)
        await client.close()


@pytest.mark.asyncio
async def test_cancelling_a_queued_predecessor_cancels_its_blocked_descendants():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_dispatch_gate_cancel_{uuid4().hex}"
    database = client[database_name]
    audit = MongoAuditEventStore(database["audit_events"])
    runs = MongoExecutionRunStore(
        database["execution_runs"], database["execution_run_events"], client,
        audit_store=audit, projects=database["projects"],
    )
    jobs = MongoParallelJobStore(
        database["nexus_parallel_jobs"], database["nexus_parallel_job_groups"],
        database["nexus_parallel_job_events"], client, database["projects"],
    )
    tasks, task_events = database["tasks"], database["task_events"]
    organization_id, project_id = "org-gate-cancel", "project-gate-cancel"
    issuer, subject = "https://identity.example.test/", "owner"
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await database["projects"].insert_one({
            "organization_id": organization_id, "project_id": project_id, "status": "active",
        })
        await audit.initialize()
        await runs.initialize()
        await jobs.initialize()
        await task_events.create_index(
            [("organization_id", 1), ("task_id", 1), ("version", 1)], unique=True,
        )
        run_ids, task_ids = [uuid4().hex, uuid4().hex], [uuid4().hex, uuid4().hex]
        for index, (run_id, task_id) in enumerate(zip(run_ids, task_ids)):
            await tasks.insert_one({
                "_id": task_id, "organization_id": organization_id,
                "project_id": project_id, "status": "executing", "version": 1,
            })
            await runs.create(
                ExecutionRun(
                    id=run_id, organization_id=organization_id, project_id=project_id,
                    task_id=task_id, requester_issuer=issuer, requester_subject=subject,
                    profile_id="python-tests", snapshot_sha256=("1" if index == 0 else "2") * 64,
                    arguments=(),
                ),
                audit_event=_audit_event(organization_id, run_id, "nexus.execution.create"),
            )
        await jobs.create_group(
            organization_id=organization_id, project_id=project_id, group_id="cancelled-workflow",
            jobs=[
                {"job_id": "cancel-root", "payload": {
                    "execution_run_id": run_ids[0],
                    "requested_by_issuer": issuer, "requested_by_subject": subject,
                }},
                {"job_id": "cancel-child", "depends_on": ["cancel-root"], "payload": {
                    "execution_run_id": run_ids[1],
                    "requested_by_issuer": issuer, "requested_by_subject": subject,
                }},
            ],
            audit_store=audit,
            audit_event=_parallel_audit_event(
                organization_id, "cancelled-workflow", "nexus.parallel_jobs.create",
            ),
            execution_runs=database["execution_runs"],
            execution_run_events=database["execution_run_events"],
            requester_issuer=issuer, requester_subject=subject,
        )
        await runs.request_cancel(
            organization_id=organization_id, run_id=run_ids[0], actor_id=subject,
            audit_event=_audit_event(organization_id, run_ids[0], "nexus.execution.cancel"),
            tasks=tasks, task_events=task_events,
        )
        root = await runs.get(organization_id=organization_id, run_id=run_ids[0])
        child = await runs.get(organization_id=organization_id, run_id=run_ids[1])
        root_task = await tasks.find_one({"_id": task_ids[0], "organization_id": organization_id})
        child_task = await tasks.find_one({"_id": task_ids[1], "organization_id": organization_id})
        assert root is not None and root.status is ExecutionRunStatus.CANCELLED
        assert child is not None and child.status is ExecutionRunStatus.CANCELLED
        assert root_task is not None and root_task["status"] == "cancelled"
        assert child_task is not None and child_task["status"] == "repairing"
        assert await runs.claim_next(worker_id="worker-after-cancel") is None
    finally:
        await client.drop_database(database_name)
        await client.close()




@pytest.mark.asyncio
async def test_dispatch_gate_and_group_creation_roll_back_together_on_event_failure():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_dispatch_gate_atomicity_{uuid4().hex}"
    database = client[database_name]
    audit = MongoAuditEventStore(database["audit_events"])
    runs = MongoExecutionRunStore(
        database["execution_runs"], database["execution_run_events"], client,
        audit_store=audit, projects=database["projects"],
    )
    jobs = MongoParallelJobStore(
        database["nexus_parallel_jobs"], database["nexus_parallel_job_groups"],
        database["nexus_parallel_job_events"], client, database["projects"],
    )
    organization_id, project_id = "org-gate-atomic", "project-gate-atomic"
    issuer, subject = "https://identity.example.test/", "owner"
    run_id, task_id = uuid4().hex, uuid4().hex

    class FailingRunEvents:
        def __init__(self, collection):
            self.collection = collection

        async def insert_one(self, *_args, **_kwargs):
            raise RuntimeError("injected dispatch-gate event write failure")

    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await database["projects"].insert_one({
            "organization_id": organization_id, "project_id": project_id, "status": "active",
        })
        await audit.initialize()
        await runs.initialize()
        await jobs.initialize()
        await runs.create(
            ExecutionRun(
                id=run_id, organization_id=organization_id, project_id=project_id,
                task_id=task_id, requester_issuer=issuer, requester_subject=subject,
                profile_id="python-tests", snapshot_sha256="9" * 64, arguments=(),
            ),
            audit_event=_audit_event(organization_id, run_id, "nexus.execution.create"),
        )
        with pytest.raises(RuntimeError, match="injected dispatch-gate"):
            await jobs.create_group(
                organization_id=organization_id, project_id=project_id,
                group_id="must-rollback",
                jobs=[{"job_id": "atomic-step", "payload": {
                    "execution_run_id": run_id,
                    "requested_by_issuer": issuer, "requested_by_subject": subject,
                }}],
                audit_store=audit,
            audit_event=_parallel_audit_event(
                organization_id, "must-rollback", "nexus.parallel_jobs.create",
            ),
            execution_runs=database["execution_runs"],
                execution_run_events=FailingRunEvents(database["execution_run_events"]),
                requester_issuer=issuer, requester_subject=subject,
            )
        stored_run = await database["execution_runs"].find_one({
            "_id": run_id, "organization_id": organization_id,
        })
        group_count = await database["nexus_parallel_job_groups"].count_documents({
            "organization_id": organization_id, "project_id": project_id,
            "group_id": "must-rollback",
        })
        job_count = await database["nexus_parallel_jobs"].count_documents({
            "organization_id": organization_id, "group_id": "must-rollback",
        })
        assert stored_run is not None
        assert "dispatch_gate" not in stored_run
        assert stored_run["version"] == 0
        assert group_count == 0
        assert job_count == 0
    finally:
        await client.drop_database(database_name)
        await client.close()

@pytest.mark.asyncio
async def test_one_execution_run_cannot_be_bound_to_two_parallel_groups_concurrently():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_dispatch_gate_group_race_{uuid4().hex}"
    database = client[database_name]
    audit = MongoAuditEventStore(database["audit_events"])
    runs = MongoExecutionRunStore(
        database["execution_runs"], database["execution_run_events"], client,
        audit_store=audit, projects=database["projects"],
    )
    jobs = MongoParallelJobStore(
        database["nexus_parallel_jobs"], database["nexus_parallel_job_groups"],
        database["nexus_parallel_job_events"], client, database["projects"],
    )
    organization_id, project_id = "org-gate-race", "project-gate-race"
    issuer, subject = "https://identity.example.test/", "owner"
    run_id, task_id = uuid4().hex, uuid4().hex
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await database["projects"].insert_one({
            "organization_id": organization_id, "project_id": project_id, "status": "active",
        })
        await audit.initialize()
        await runs.initialize()
        await jobs.initialize()
        await runs.create(
            ExecutionRun(
                id=run_id, organization_id=organization_id, project_id=project_id,
                task_id=task_id, requester_issuer=issuer, requester_subject=subject,
                profile_id="python-tests", snapshot_sha256="a" * 64, arguments=(),
            ),
            audit_event=_audit_event(organization_id, run_id, "nexus.execution.create"),
        )

        async def create_group(group_id: str):
            return await jobs.create_group(
                organization_id=organization_id, project_id=project_id,
                group_id=group_id,
                jobs=[{"job_id": f"{group_id}-job", "payload": {
                    "execution_run_id": run_id,
                    "requested_by_issuer": issuer, "requested_by_subject": subject,
                }}],
                audit_store=audit,
                audit_event=_parallel_audit_event(
                    organization_id, group_id, "nexus.parallel_jobs.create",
                ),
                execution_runs=database["execution_runs"],
                execution_run_events=database["execution_run_events"],
                requester_issuer=issuer, requester_subject=subject,
            )

        results = await asyncio.gather(
            create_group("race-group-a"),
            create_group("race-group-b"),
            return_exceptions=True,
        )
        successes = [result for result in results if not isinstance(result, BaseException)]
        failures = [result for result in results if isinstance(result, BaseException)]
        assert len(successes) == 1
        assert len(failures) == 1
        stored_run = await database["execution_runs"].find_one({
            "_id": run_id, "organization_id": organization_id,
            "project_id": project_id,
        })
        assert stored_run is not None
        gate = stored_run.get("dispatch_gate")
        assert gate is not None
        assert gate["group_id"] in {"race-group-a", "race-group-b"}
        assert await database["nexus_parallel_job_groups"].count_documents({
            "organization_id": organization_id, "project_id": project_id,
        }) == 1
        assert await database["nexus_parallel_jobs"].count_documents({
            "organization_id": organization_id, "project_id": project_id,
        }) == 1
    finally:
        await client.drop_database(database_name)
        await client.close()


@pytest.mark.asyncio
async def test_exhausted_predecessor_cancels_blocked_execution_descendants():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_dispatch_gate_exhaustion_{uuid4().hex}"
    database = client[database_name]
    audit = MongoAuditEventStore(database["audit_events"])
    runs = MongoExecutionRunStore(
        database["execution_runs"], database["execution_run_events"], client,
        audit_store=audit, projects=database["projects"],
    )
    jobs = MongoParallelJobStore(
        database["nexus_parallel_jobs"], database["nexus_parallel_job_groups"],
        database["nexus_parallel_job_events"], client, database["projects"],
    )
    organization_id, project_id = "org-gate-expiry", "project-gate-expiry"
    issuer, subject = "https://identity.example.test/", "owner"
    root_id, child_id = uuid4().hex, uuid4().hex
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await database["projects"].insert_one({
            "organization_id": organization_id, "project_id": project_id, "status": "active",
        })
        await audit.initialize()
        await runs.initialize()
        await jobs.initialize()
        for run_id in (root_id, child_id):
            await runs.create(ExecutionRun(
                id=run_id, organization_id=organization_id, project_id=project_id,
                task_id=f"task-{run_id}", requester_issuer=issuer, requester_subject=subject,
                profile_id="python-tests", snapshot_sha256="7" * 64, arguments=(),
            ))
        await jobs.create_group(
            organization_id=organization_id, project_id=project_id, group_id="expiry-workflow",
            jobs=[
                {"job_id": "expiry-root", "payload": {
                    "execution_run_id": root_id,
                    "requested_by_issuer": issuer, "requested_by_subject": subject,
                }},
                {"job_id": "expiry-child", "depends_on": ["expiry-root"], "payload": {
                    "execution_run_id": child_id,
                    "requested_by_issuer": issuer, "requested_by_subject": subject,
                }},
            ],
            audit_store=audit,
            audit_event=_parallel_audit_event(
                organization_id, "expiry-workflow", "nexus.parallel_jobs.create",
            ),
            execution_runs=database["execution_runs"],
            execution_run_events=database["execution_run_events"],
            requester_issuer=issuer, requester_subject=subject,
        )
        await database["execution_runs"].update_one(
            {"_id": root_id, "organization_id": organization_id},
            {"$set": {"attempts": 3}},
        )
        assert await runs.expire_exhausted(actor_id="expiry-worker", limit=10) == 1
        root = await runs.get(organization_id=organization_id, run_id=root_id)
        child = await runs.get(organization_id=organization_id, run_id=child_id)
        assert root is not None and root.status is ExecutionRunStatus.FAILED
        assert child is not None and child.status is ExecutionRunStatus.CANCELLED
        stored_child = await database["execution_runs"].find_one({"_id": child_id})
        assert stored_child["dispatch_gate"]["state"] == "failed"
        assert stored_child["cancel_requested"] is True
        assert await runs.claim_next(worker_id="worker-after-expiry") is None
    finally:
        await client.drop_database(database_name)
        await client.close()
