"""Real MongoDB process-restart recovery tests for NEXUS step verification.

Set MONGODB_TEST_URI to a disposable replica-set URI to enable these tests.
"""
from __future__ import annotations

import os
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient

from odei_api.services.audit_store import MongoAuditEventStore
from odei_api.services.execution_artifacts import MongoExecutionArtifactStore
from odei_api.services.execution_runs import (
    ExecutionRun,
    ExecutionRunStatus,
    MongoExecutionRunStore,
)
from odei_api.services.nexus_step_supervisor import NexusStepSupervisor
from odei_api.services.task_store import MongoTaskStore
from odei_api.services.tasks import (
    TaskRecord,
    TaskStatus,
    TaskStep,
    TaskStepStatus,
)


@pytest.mark.asyncio
async def test_completed_worker_is_verified_after_real_mongodb_client_restart():
    """Persist run/artifact/task, replace every DB adapter, then resume verification."""
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    database_name = f"odei_nexus_restart_{uuid4().hex}"
    organization_id = "org-nexus-restart"
    project_id = "project-nexus-restart"
    owner_id = "integration-owner"
    task_id = uuid4().hex
    run_id = uuid4().hex
    idempotency_key = f"idem-{uuid4().hex}"
    snapshot_id = f"snapshot-{uuid4().hex}"
    digest = "a" * 64

    first_client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database = first_client[database_name]
    second_client = None
    try:
        topology = await first_client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await database["projects"].insert_one({
            "organization_id": organization_id,
            "project_id": project_id,
            "status": "active",
        })

        audit = MongoAuditEventStore(database["audit_events"])
        tasks = MongoTaskStore(
            database["tasks"], database["task_events"], first_client,
            audit_store=audit, projects=database["projects"],
        )
        runs = MongoExecutionRunStore(
            database["execution_runs"], database["execution_run_events"],
            first_client, audit_store=audit, projects=database["projects"],
        )
        artifacts = MongoExecutionArtifactStore(database)
        await audit.initialize()
        await tasks.initialize()
        await runs.initialize()
        await artifacts.initialize()

        step = TaskStep(
            id="verify", title="Run tests",
            description="Verify the approved implementation",
            acceptance_criteria=("All tests pass",),
            capability_id="tests.run",
            status=TaskStepStatus.VALIDATING,
            attempts=1,
            execution_id=run_id,
            idempotency_key=idempotency_key,
        )
        task = TaskRecord(
            id=task_id, organization_id=organization_id,
            project_id=project_id, owner_id=owner_id,
            goal="Recover the verifier handoff after a process restart",
            status=TaskStatus.EXECUTING, plan="Run the approved test profile",
            version=1, plan_steps=(step,),
        )
        await tasks.create(task)

        run = ExecutionRun(
            id=run_id, organization_id=organization_id,
            project_id=project_id, task_id=task_id,
            requester_issuer="https://identity.example.test/",
            requester_subject=owner_id, profile_id="python-tests",
            snapshot_sha256=digest, snapshot_id=snapshot_id,
            arguments=(), idempotency_key=idempotency_key,
            plan_step_id=step.id,
        )
        await runs.create(run)
        # Model the worker's durable completion commit immediately before the
        # original process is interrupted and before the supervisor can run.
        await database["execution_runs"].update_one(
            {"_id": run_id, "organization_id": organization_id,
             "status": ExecutionRunStatus.QUEUED.value},
            {"$set": {"status": ExecutionRunStatus.COMPLETED.value,
                      "worker_id": None, "lease_token": None,
                      "lease_expires_at": None}},
            )
        await artifacts.put(
            organization_id=organization_id, project_id=project_id,
            task_id=task_id, run_id=run_id, exit_code=0, duration_ms=321,
            timed_out=False,
            stdout="================ 5 passed in 0.31s ================",
            stderr="", stdout_truncated=False, stderr_truncated=False,
        )

        # Simulate a process restart: close the original Mongo client and
        # construct all persistence adapters again against the same database.
        await first_client.close()
        second_client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
        restarted_database = second_client[database_name]
        restarted_audit = MongoAuditEventStore(restarted_database["audit_events"])
        restarted_tasks = MongoTaskStore(
            restarted_database["tasks"], restarted_database["task_events"],
            second_client, audit_store=restarted_audit,
            projects=restarted_database["projects"],
        )
        restarted_runs = MongoExecutionRunStore(
            restarted_database["execution_runs"],
            restarted_database["execution_run_events"],
            second_client, audit_store=restarted_audit,
            projects=restarted_database["projects"],
        )
        restarted_artifacts = MongoExecutionArtifactStore(restarted_database)
        await restarted_audit.initialize()
        await restarted_tasks.initialize()
        await restarted_runs.initialize()
        await restarted_artifacts.initialize()

        restarted_supervisor = NexusStepSupervisor(
            tasks=restarted_database["tasks"], task_store=restarted_tasks,
            runs=restarted_runs, artifacts=restarted_artifacts,
            worker_id="worker-after-real-restart",
        )
        assert await restarted_supervisor.reconcile_once() == 1

        recovered = await restarted_tasks.get(
            organization_id=organization_id, task_id=task_id,
        )
        assert recovered is not None
        assert recovered.status is TaskStatus.REVIEW_READY
        assert recovered.plan_steps[0].status is TaskStepStatus.SUCCEEDED
        assert recovered.plan_steps[0].verified_criteria == ("All tests pass",)
        assert recovered.plan_steps[0].execution_id == run_id
        assert recovered.final_report is not None
        assert recovered.final_report.outcome == "review_ready"
        assert recovered.final_report.steps[0].execution_id == run_id

        # A further supervisor pass must not rewrite the persisted report or
        # create another lifecycle/audit transition.
        report = recovered.final_report
        version = recovered.version
        event_count = await restarted_database["task_events"].count_documents(
            {"organization_id": organization_id, "task_id": task_id}
        )
        audit_count = await restarted_database["audit_events"].count_documents(
            {"organization_id": organization_id, "target_id": f"{task_id}:verify"}
        )
        assert await restarted_supervisor.reconcile_once() == 0
        reread = await restarted_tasks.get(
            organization_id=organization_id, task_id=task_id,
        )
        assert reread is not None
        assert reread.version == version
        assert reread.final_report == report
        assert await restarted_database["task_events"].count_documents(
            {"organization_id": organization_id, "task_id": task_id}
        ) == event_count
        assert await restarted_database["audit_events"].count_documents(
            {"organization_id": organization_id, "target_id": f"{task_id}:verify"}
        ) == audit_count
    finally:
        if second_client is not None:
            await second_client.drop_database(database_name)
            await second_client.close()
        else:
            await first_client.drop_database(database_name)
            await first_client.close()
