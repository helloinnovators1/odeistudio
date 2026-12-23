"""Replica-set integration tests for NEXUS parallel job orchestration."""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient
from pymongo.errors import PyMongoError

from odei_api.services.audit_store import MongoAuditEventStore
from odei_api.services.execution_runs import (
    ExecutionRun,
    ExecutionRunConflict,
    ExecutionRunStatus,
    MongoExecutionRunStore,
)
from odei_api.services.nexus_parallel_execution import NexusParallelExecutionHandler
from odei_api.services.parallel_job_worker import ParallelJobWorker
from odei_api.services.parallel_jobs import MongoParallelJobStore, ParallelJobConflict


class FailingAuditStore:
    async def append(self, **_event):
        raise PyMongoError("audit write failed")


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
async def test_parallel_worker_orchestrates_real_execution_run_and_cancellation():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_parallel_integration_{uuid4().hex}"
    database = client[database_name]
    audit = MongoAuditEventStore(database["audit_events"])
    runs = MongoExecutionRunStore(
        database["execution_runs"], database["execution_run_events"], client,
        audit_store=audit, projects=database["projects"],
    )
    await database["projects"].insert_one({
        "organization_id": "org-integration",
        "project_id": "project-integration",
        "status": "active",
    })
    jobs = MongoParallelJobStore(
        database["nexus_parallel_jobs"], database["nexus_parallel_job_groups"],
        database["nexus_parallel_job_events"], client, database["projects"],
    )
    tasks, task_events = database["tasks"], database["task_events"]
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await audit.initialize()
        await runs.initialize()
        await jobs.initialize()
        with pytest.raises(PyMongoError, match="audit write failed"):
            await jobs.create_group(
                organization_id="org-integration", project_id="project-integration",
                group_id="audit-failed-group", jobs=[{"job_id": "audit-failed-job"}],
                audit_store=FailingAuditStore(),
                audit_event=_parallel_audit_event(
                    "org-integration", "audit-failed-group", "nexus.parallel_jobs.create",
                ),
            )
        assert await database["nexus_parallel_job_groups"].count_documents({
            "group_id": "audit-failed-group",
        }) == 0
        assert await database["nexus_parallel_jobs"].count_documents({
            "group_id": "audit-failed-group",
        }) == 0
        await tasks.create_index([("_id", 1), ("organization_id", 1)], unique=True)
        await task_events.create_index(
            [("organization_id", 1), ("task_id", 1), ("version", 1)], unique=True,
        )

        organization_id = "org-integration"
        project_id = "project-integration"
        completed_run_id = uuid4().hex
        completed_task_id = uuid4().hex
        await tasks.insert_one({
            "_id": completed_task_id, "organization_id": organization_id,
            "project_id": project_id, "status": "executing", "version": 1,
        })
        completed_run = ExecutionRun(
            id=completed_run_id, organization_id=organization_id,
            project_id=project_id, task_id=completed_task_id,
            requester_issuer="https://identity.example.test/",
            requester_subject="owner", profile_id="python-tests",
            snapshot_sha256="a" * 64, arguments=(),
        )
        await runs.create(
            completed_run,
            audit_event=_audit_event(organization_id, completed_run_id, "nexus.execution.create"),
        )
        claim = await runs.claim_next(worker_id="execution-worker")
        assert claim is not None
        await runs.mark_running(
            organization_id=organization_id, run_id=completed_run_id,
            worker_id="execution-worker", lease_token=claim.lease_token,
        )
        await runs.mark_collecting(
            organization_id=organization_id, run_id=completed_run_id,
            worker_id="execution-worker", lease_token=claim.lease_token,
        )
        await runs.finish(
            organization_id=organization_id, run_id=completed_run_id,
            worker_id="execution-worker", lease_token=claim.lease_token,
            outcome=ExecutionRunStatus.COMPLETED,
            audit_event=_audit_event(organization_id, completed_run_id, "nexus.execution.complete"),
        )

        await jobs.create_group(
            organization_id=organization_id, project_id=project_id,
            group_id="completed-group",
            jobs=[{
                "job_id": "completed-job",
                "payload": {
                    "execution_run_id": completed_run_id,
                    "requested_by_issuer": "https://identity.example.test/",
                    "requested_by_subject": "owner",
                },
            }],
            audit_store=audit,
            audit_event=_parallel_audit_event(
                organization_id, "completed-group", "nexus.parallel_jobs.create",
            ),
        )
        assert await database["audit_events"].count_documents({
            "action": "nexus.parallel_jobs.create",
            "target_id": "completed-group",
            "outcome": "success",
        }) == 1
        handler = NexusParallelExecutionHandler(
            runs=runs, audit=audit, tasks=tasks, task_events=task_events,
            poll_seconds=0.25,
        )
        worker = ParallelJobWorker(
            jobs, worker_id="parallel-worker", handler=handler,
            lease_seconds=30, heartbeat_seconds=5,
        )
        assert await worker.run_once() == "completed"
        completed_job = await jobs.get(
            organization_id=organization_id, project_id=project_id,
            job_id="completed-job",
        )
        assert completed_job is not None and completed_job.status == "completed"
        assert completed_job.checkpoint is not None
        assert completed_job.checkpoint["execution_run_status"] == "completed"

        cancelled_run_id = uuid4().hex
        cancelled_task_id = uuid4().hex
        await tasks.insert_one({
            "_id": cancelled_task_id, "organization_id": organization_id,
            "project_id": project_id, "status": "executing", "version": 1,
        })
        cancelled_run = ExecutionRun(
            id=cancelled_run_id, organization_id=organization_id,
            project_id=project_id, task_id=cancelled_task_id,
            requester_issuer="https://identity.example.test/",
            requester_subject="owner", profile_id="python-tests",
            snapshot_sha256="b" * 64, arguments=(),
        )
        await runs.create(
            cancelled_run,
            audit_event=_audit_event(organization_id, cancelled_run_id, "nexus.execution.create"),
        )
        await jobs.create_group(
            organization_id=organization_id, project_id=project_id,
            group_id="cancelled-group",
            jobs=[{
                "job_id": "cancelled-job",
                "payload": {
                    "execution_run_id": cancelled_run_id,
                    "requested_by_issuer": "https://identity.example.test/",
                    "requested_by_subject": "owner",
                },
            }],
            audit_store=audit,
            audit_event=_parallel_audit_event(
                organization_id, "cancelled-group", "nexus.parallel_jobs.create",
            ),
        )
        with pytest.raises(PyMongoError, match="audit write failed"):
            await jobs.cancel_group(
                organization_id=organization_id, project_id=project_id,
                group_id="cancelled-group",
                audit_store=FailingAuditStore(),
                audit_event=_parallel_audit_event(
                    organization_id, "cancelled-group", "nexus.parallel_jobs.cancel",
                ),
            )
        before_cancel = await database["nexus_parallel_jobs"].find_one({
            "organization_id": organization_id, "job_id": "cancelled-job",
        })
        assert before_cancel is not None
        assert before_cancel.get("cancel_requested") is not True
        await jobs.cancel_group(
            organization_id=organization_id, project_id=project_id,
            group_id="cancelled-group",
            audit_store=audit,
            audit_event=_parallel_audit_event(
                organization_id, "cancelled-group", "nexus.parallel_jobs.cancel",
            ),
        )
        assert await database["audit_events"].count_documents({
            "action": "nexus.parallel_jobs.cancel",
            "target_id": "cancelled-group",
            "outcome": "success",
        }) == 1
        assert await worker.run_once() == "cancelled"
        cancelled_job = await jobs.get(
            organization_id=organization_id, project_id=project_id,
            job_id="cancelled-job",
        )
        cancelled_state = await runs.get(
            organization_id=organization_id, run_id=cancelled_run_id,
        )
        assert cancelled_job is not None and cancelled_job.status == "cancelled"
        assert cancelled_state is not None
        assert cancelled_state.status is ExecutionRunStatus.CANCELLED
    finally:
        await client.drop_database(database_name)
        await client.close()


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
@pytest.mark.parametrize(
    "binding_error",
    [
        "cross_organization",
        "cross_project",
        "wrong_requester",
        "stale_reference",
        "already_claimed",
    ],
)
async def test_execution_dispatch_gate_rejects_stale_or_mismatched_run_bindings(binding_error):
    """A workflow may bind only a queued run owned by the exact tenant, project and requester."""
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_dispatch_gate_binding_{uuid4().hex}"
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
    expected_org, expected_project = "org-binding", "project-binding"
    issuer, subject = "https://identity.example.test/", "authorized-owner"
    run_id, task_id = uuid4().hex, uuid4().hex
    run_org, run_project, run_subject = expected_org, expected_project, subject
    if binding_error == "cross_organization":
        run_org = "org-other-binding"
    elif binding_error == "cross_project":
        run_project = "project-other-binding"
    elif binding_error == "wrong_requester":
        run_subject = "different-owner"
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        project_rows = {
            (expected_org, expected_project),
            (run_org, run_project),
        }
        await database["projects"].insert_many([
            {"organization_id": org, "project_id": project, "status": "active"}
            for org, project in project_rows
        ])
        await audit.initialize()
        await runs.initialize()
        await jobs.initialize()
        if binding_error != "stale_reference":
            await runs.create(
                ExecutionRun(
                    id=run_id, organization_id=run_org, project_id=run_project,
                    task_id=task_id, requester_issuer=issuer, requester_subject=run_subject,
                    profile_id="python-tests", snapshot_sha256="b" * 64, arguments=(),
                ),
                audit_event=_audit_event(run_org, run_id, "nexus.execution.create"),
            )
        if binding_error == "already_claimed":
            claimed = await runs.claim_next(worker_id="claimed-before-gate")
            assert claimed is not None and claimed.id == run_id

        with pytest.raises(ParallelJobConflict):
            await jobs.create_group(
                organization_id=expected_org, project_id=expected_project,
                group_id=f"reject-{binding_error}",
                jobs=[{"job_id": "bound-step", "payload": {
                    "execution_run_id": run_id,
                    "requested_by_issuer": issuer,
                    "requested_by_subject": subject,
                }}],
                audit_store=audit,
                audit_event=_parallel_audit_event(
                    expected_org, f"reject-{binding_error}", "nexus.parallel_jobs.create",
                ),
                execution_runs=database["execution_runs"],
                execution_run_events=database["execution_run_events"],
                requester_issuer=issuer, requester_subject=subject,
            )

        assert await database["nexus_parallel_job_groups"].count_documents({
            "organization_id": expected_org, "project_id": expected_project,
            "group_id": f"reject-{binding_error}",
        }) == 0
        assert await database["nexus_parallel_jobs"].count_documents({
            "organization_id": expected_org, "group_id": f"reject-{binding_error}",
        }) == 0
        stored = await database["execution_runs"].find_one({
            "_id": run_id, "organization_id": run_org,
        })
        if stored is not None:
            assert "dispatch_gate" not in stored
            if binding_error == "already_claimed":
                assert stored["status"] == ExecutionRunStatus.LEASED.value
    finally:
        await client.drop_database(database_name)
        await client.close()


@pytest.mark.asyncio
async def test_execution_dispatch_gate_survives_expired_predecessor_lease_and_worker_restart():
    """A replacement worker may resume the predecessor, never bypass its dependent."""
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_dispatch_gate_restart_{uuid4().hex}"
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
    organization_id, project_id = "org-restart-gate", "project-restart-gate"
    issuer, subject = "https://identity.example.test/", "owner"
    run_ids, task_ids = [uuid4().hex, uuid4().hex], [uuid4().hex, uuid4().hex]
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
        for index, (run_id, task_id) in enumerate(zip(run_ids, task_ids)):
            await tasks.insert_one({
                "_id": task_id, "organization_id": organization_id,
                "project_id": project_id, "status": "executing", "version": 1,
            })
            await runs.create(
                ExecutionRun(
                    id=run_id, organization_id=organization_id, project_id=project_id,
                    task_id=task_id, requester_issuer=issuer, requester_subject=subject,
                    profile_id="python-tests", snapshot_sha256=("a" if index == 0 else "b") * 64,
                    arguments=(),
                ),
                audit_event=_audit_event(organization_id, run_id, "nexus.execution.create"),
            )
        await jobs.create_group(
            organization_id=organization_id, project_id=project_id, group_id="restart-workflow",
            jobs=[
                {"job_id": "restart-parent", "payload": {
                    "execution_run_id": run_ids[0],
                    "requested_by_issuer": issuer, "requested_by_subject": subject,
                }},
                {"job_id": "restart-child", "depends_on": ["restart-parent"], "payload": {
                    "execution_run_id": run_ids[1],
                    "requested_by_issuer": issuer, "requested_by_subject": subject,
                }},
            ],
            audit_store=audit,
            audit_event=_parallel_audit_event(
                organization_id, "restart-workflow", "nexus.parallel_jobs.create",
            ),
            execution_runs=database["execution_runs"],
            execution_run_events=database["execution_run_events"],
            requester_issuer=issuer, requester_subject=subject,
        )

        first = await runs.claim_next(worker_id="worker-before-restart", lease_seconds=5)
        assert first is not None and first.id == run_ids[0]
        await runs.mark_running(
            organization_id=organization_id, run_id=run_ids[0],
            worker_id="worker-before-restart", lease_token=first.lease_token,
        )
        await database["execution_runs"].update_one(
            {"_id": run_ids[0], "organization_id": organization_id},
            {"$set": {"lease_expires_at": datetime.now(timezone.utc) - timedelta(seconds=1)}},
        )

        # Recreate stores to model a fresh API/worker process using durable MongoDB state.
        restarted_runs = MongoExecutionRunStore(
            database["execution_runs"], database["execution_run_events"], client,
            audit_store=audit, projects=database["projects"],
        )
        replacement = await restarted_runs.claim_next(worker_id="worker-after-restart")
        assert replacement is not None and replacement.id == run_ids[0]
        assert replacement.attempts == first.attempts + 1
        assert await restarted_runs.claim_next(worker_id="worker-third") is None

        with pytest.raises(ExecutionRunConflict):
            await restarted_runs.mark_running(
                organization_id=organization_id, run_id=run_ids[0],
                worker_id="worker-before-restart", lease_token=first.lease_token,
            )

        await restarted_runs.mark_running(
            organization_id=organization_id, run_id=run_ids[0],
            worker_id="worker-after-restart", lease_token=replacement.lease_token,
        )
        await restarted_runs.mark_collecting(
            organization_id=organization_id, run_id=run_ids[0],
            worker_id="worker-after-restart", lease_token=replacement.lease_token,
        )
        await restarted_runs.finish(
            organization_id=organization_id, run_id=run_ids[0],
            worker_id="worker-after-restart", lease_token=replacement.lease_token,
            outcome=ExecutionRunStatus.COMPLETED,
            audit_event=_audit_event(organization_id, run_ids[0], "nexus.execution.complete"),
            tasks=tasks, task_events=task_events,
        )
        child = await restarted_runs.claim_next(worker_id="worker-child")
        assert child is not None and child.id == run_ids[1]
    finally:
        await client.drop_database(database_name)
        await client.close()
