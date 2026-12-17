"""Real MongoDB process-restart recovery tests for NEXUS step verification.

Set MONGODB_TEST_URI to a disposable replica-set URI to enable these tests.
"""
from __future__ import annotations

import asyncio
import io
import json
import os
import shutil
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient

from odei_api.execution_worker import ExecutionWorker
from odei_api.services.audit_store import MongoAuditEventStore
from odei_api.services.execution_artifacts import MongoExecutionArtifactStore
from odei_api.services.execution_runs import (
    ExecutionRun,
    ExecutionRunConflict,
    ExecutionRunStatus,
    MongoExecutionRunStore,
)
from odei_api.services.execution_sandbox import SandboxResult
from odei_api.services.nexus_step_supervisor import NexusStepSupervisor
from odei_api.services.task_store import MongoTaskStore
from odei_api.services.tasks import (
    TaskRecord,
    TaskStatus,
    TaskStep,
    TaskStepStatus,
    identity_owner_key,
)
from odei_api.services.workspace_snapshot_store import MongoWorkspaceSnapshotStore
from odei_api.services.workspace_snapshots import WorkspaceSnapshotIngestor


@pytest.mark.asyncio
async def test_completed_worker_is_verified_by_a_new_process_after_mongodb_restart():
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
    verification_client = None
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
            audit_store=audit, projects=database["projects"], snapshots=database["workspace_snapshots"],
        )
        runs = MongoExecutionRunStore(
            database["execution_runs"], database["execution_run_events"],
            first_client, audit_store=audit, projects=database["projects"], snapshots=database["workspace_snapshots"],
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

        # End the original process's database session, then run reconciliation
        # in a genuinely separate Python process with newly constructed adapters.
        await first_client.close()
        child = r"""
import asyncio
import json
import os
from pymongo import AsyncMongoClient
from odei_api.services.audit_store import MongoAuditEventStore
from odei_api.services.execution_artifacts import MongoExecutionArtifactStore
from odei_api.services.execution_runs import MongoExecutionRunStore
from odei_api.services.nexus_step_supervisor import NexusStepSupervisor
from odei_api.services.task_store import MongoTaskStore

async def main():
    client = AsyncMongoClient(os.environ["MONGODB_TEST_URI"], serverSelectionTimeoutMS=5000)
    database = client[os.environ["NEXUS_RESTART_DATABASE"]]
    audit = MongoAuditEventStore(database["audit_events"])
    tasks = MongoTaskStore(database["tasks"], database["task_events"], client,
                           audit_store=audit, projects=database["projects"])
    runs = MongoExecutionRunStore(database["execution_runs"],
                                   database["execution_run_events"], client,
                                   audit_store=audit, projects=database["projects"],
                                   snapshots=database["workspace_snapshots"])
    artifacts = MongoExecutionArtifactStore(database)
    await audit.initialize()
    await tasks.initialize()
    await runs.initialize()
    await artifacts.initialize()
    supervisor = NexusStepSupervisor(
        tasks=database["tasks"], task_store=tasks, runs=runs,
        artifacts=artifacts, worker_id="worker-in-new-process")
    reconciled = await supervisor.reconcile_once()
    print(json.dumps({"reconciled": reconciled}))
    await client.close()

asyncio.run(main())
"""
        child_env = os.environ.copy()
        child_env["NEXUS_RESTART_DATABASE"] = database_name
        child_process = await asyncio.create_subprocess_exec(
            sys.executable, "-c", child, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE, env=child_env,
        )
        child_stdout, child_stderr = await asyncio.wait_for(child_process.communicate(), timeout=45)
        assert child_process.returncode == 0, child_stderr.decode()
        child_result_payload = json.loads(child_stdout.decode().strip().splitlines()[-1])
        assert child_result_payload["reconciled"] == 1
        # A second fresh process must observe the finalized task and leave its
        # report and lifecycle records untouched.
        second_process = await asyncio.create_subprocess_exec(
            sys.executable, "-c", child, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE, env=child_env,
        )
        second_stdout, second_stderr = await asyncio.wait_for(second_process.communicate(), timeout=45)
        assert second_process.returncode == 0, second_stderr.decode()
        assert json.loads(second_stdout.decode().strip().splitlines()[-1])["reconciled"] == 0

        verification_client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
        restarted_database = verification_client[database_name]
        restarted_tasks = MongoTaskStore(
            restarted_database["tasks"], restarted_database["task_events"],
            verification_client,
            audit_store=MongoAuditEventStore(restarted_database["audit_events"]),
            projects=restarted_database["projects"],
        )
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

        # Verify the second process pass did not rewrite the durable report or
        # create another lifecycle/audit transition.
        report = recovered.final_report
        version = recovered.version
        event_count = await restarted_database["task_events"].count_documents(
            {"organization_id": organization_id, "task_id": task_id}
        )
        audit_count = await restarted_database["audit_events"].count_documents(
            {"organization_id": organization_id, "target_id": f"{task_id}:verify"}
        )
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
        if verification_client is not None:
            await verification_client.drop_database(database_name)
            await verification_client.close()
        else:
            await first_client.drop_database(database_name)
            await first_client.close()



@pytest.mark.asyncio
async def test_real_worker_persists_run_and_artifact_before_new_process_verifies():
    """Exercise the real worker claim/run/artifact path before process-restart recovery."""
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    database_name = f"odei_nexus_live_worker_{uuid4().hex}"
    organization_id = "org-nexus-live-worker"
    project_id = "project-nexus-live-worker"
    owner_id = "integration-owner"
    task_id = uuid4().hex
    run_id = uuid4().hex
    idempotency_key = f"idem-{uuid4().hex}"
    snapshot_root = Path(os.getenv("TMPDIR", "/tmp")) / f"odei-snapshot-{uuid4().hex}"
    worker_root = Path(os.getenv("TMPDIR", "/tmp")) / f"odei-worker-{uuid4().hex}"
    snapshot_root.mkdir(mode=0o700)
    worker_root.mkdir(mode=0o700)

    first_client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database = first_client[database_name]
    verification_client = None
    try:
        topology = await first_client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await database["projects"].insert_one({
            "organization_id": organization_id,
            "project_id": project_id,
            "status": "active",
        })
        archive_buffer = io.BytesIO()
        with zipfile.ZipFile(archive_buffer, "w", compression=zipfile.ZIP_STORED) as archive_file:
            archive_file.writestr("README.md", b"workspace for real worker")
        archive = archive_buffer.getvalue()
        snapshot_record = WorkspaceSnapshotIngestor(snapshot_root).ingest(archive)
        digest = snapshot_record.sha256

        audit = MongoAuditEventStore(database["audit_events"])
        tasks = MongoTaskStore(
            database["tasks"], database["task_events"], first_client,
            audit_store=audit, projects=database["projects"], snapshots=database["workspace_snapshots"],
        )
        runs = MongoExecutionRunStore(
            database["execution_runs"], database["execution_run_events"],
            first_client, audit_store=audit, projects=database["projects"], snapshots=database["workspace_snapshots"],
        )
        artifacts = MongoExecutionArtifactStore(database)
        snapshots = MongoWorkspaceSnapshotStore(database)
        await audit.initialize()
        await tasks.initialize()
        await runs.initialize()
        await artifacts.initialize()
        await snapshots.initialize()
        await snapshots.put(
            organization_id=organization_id, project_id=project_id, task_id=task_id,
            owner_issuer="https://identity.example.test/", owner_subject=owner_id,
            archive=archive, sha256=digest, file_count=1,
            total_bytes=len(b"workspace for real worker"),
        )

        step = TaskStep(
            id="verify", title="Run tests",
            description="Execute the approved verification profile",
            acceptance_criteria=("All tests pass",),
            capability_id="tests.run", status=TaskStepStatus.RUNNING,
            attempts=1, execution_id=run_id, idempotency_key=idempotency_key,
        )
        task = TaskRecord(
            id=task_id, organization_id=organization_id,
            project_id=project_id, owner_id=owner_id,
            goal="Run a real worker and recover verifier handoff after process restart",
            status=TaskStatus.EXECUTING, plan="Run the approved test profile",
            version=1, plan_steps=(step,),
        )
        await tasks.create(task)
        run = ExecutionRun(
            id=run_id, organization_id=organization_id,
            project_id=project_id, task_id=task_id,
            requester_issuer="https://identity.example.test/",
            requester_subject=owner_id, profile_id="python-tests",
            snapshot_sha256=digest,
            snapshot_id=(await database["workspace_snapshots"].find_one(
                {"organization_id": organization_id, "task_id": task_id}
            ))["_id"],
            arguments=(), idempotency_key=idempotency_key,
            plan_step_id="verify",
        )
        await runs.create(run)

        class ProfileRegistry:
            def get(self, profile_id):
                assert profile_id == "python-tests"
                return object()

        class SuccessfulSandbox:
            async def run(self, profile, workspace, *, arguments):
                assert Path(workspace, "README.md").read_bytes() == b"workspace for real worker"
                assert arguments == ()
                return SandboxResult(
                    exit_code=0, stdout="================ 5 passed in 0.31s ================", stderr="", duration_ms=10,
                    timed_out=False, stdout_truncated=False, stderr_truncated=False,
                )

        worker = ExecutionWorker(
            worker_id="worker-live-integration", runs=runs, snapshots=snapshots,
            artifacts=artifacts, registry=ProfileRegistry(), sandbox=SuccessfulSandbox(),
            workspace_root=worker_root, tasks=database["tasks"],
            task_events=database["task_events"],
        )
        assert await worker.run_once() is True
        completed_run = await runs.get(organization_id=organization_id, run_id=run_id)
        assert completed_run is not None
        assert completed_run.status is ExecutionRunStatus.COMPLETED
        durable_artifact = await artifacts.get_for_tenant(
            organization_id=organization_id, project_id=project_id,
            task_id=task_id, run_id=run_id,
        )
        assert durable_artifact is not None
        assert durable_artifact["run_id"] == run_id
        assert durable_artifact["exit_code"] == 0
        validating_task = await tasks.get(organization_id=organization_id, task_id=task_id)
        assert validating_task is not None
        assert validating_task.plan_steps[0].status is TaskStepStatus.VALIDATING

        # The real worker has committed both run and artifact. A different process
        # now reconstructs all verifier adapters and must complete the handoff.
        await first_client.close()
        child = r"""
import asyncio
import json
import os
from pymongo import AsyncMongoClient
from odei_api.services.audit_store import MongoAuditEventStore
from odei_api.services.execution_artifacts import MongoExecutionArtifactStore
from odei_api.services.execution_runs import MongoExecutionRunStore
from odei_api.services.nexus_step_supervisor import NexusStepSupervisor
from odei_api.services.task_store import MongoTaskStore

async def main():
    client = AsyncMongoClient(os.environ["MONGODB_TEST_URI"], serverSelectionTimeoutMS=5000)
    database = client[os.environ["NEXUS_RESTART_DATABASE"]]
    audit = MongoAuditEventStore(database["audit_events"])
    tasks = MongoTaskStore(database["tasks"], database["task_events"], client,
                           audit_store=audit, projects=database["projects"])
    runs = MongoExecutionRunStore(database["execution_runs"],
                                   database["execution_run_events"], client,
                                   audit_store=audit, projects=database["projects"],
                                   snapshots=database["workspace_snapshots"])
    artifacts = MongoExecutionArtifactStore(database)
    await audit.initialize()
    await tasks.initialize()
    await runs.initialize()
    await artifacts.initialize()
    supervisor = NexusStepSupervisor(
        tasks=database["tasks"], task_store=tasks, runs=runs,
        artifacts=artifacts, worker_id="worker-after-real-process-restart")
    reconciled = await supervisor.reconcile_once()
    print(json.dumps({"reconciled": reconciled}))
    await client.close()

asyncio.run(main())
"""
        child_env = os.environ.copy()
        child_env["NEXUS_RESTART_DATABASE"] = database_name
        child_process = await asyncio.create_subprocess_exec(
            sys.executable, "-c", child, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE, env=child_env,
        )
        child_stdout, child_stderr = await asyncio.wait_for(
            child_process.communicate(), timeout=60,
        )
        assert child_process.returncode == 0, child_stderr.decode()
        assert json.loads(child_stdout.decode().strip().splitlines()[-1])["reconciled"] == 1

        verification_client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
        restarted_database = verification_client[database_name]
        verification_tasks = MongoTaskStore(
            restarted_database["tasks"], restarted_database["task_events"],
            verification_client,
            audit_store=MongoAuditEventStore(restarted_database["audit_events"]),
            projects=restarted_database["projects"],
        )
        recovered = await verification_tasks.get(
            organization_id=organization_id, task_id=task_id,
        )
        assert recovered is not None
        assert recovered.status is TaskStatus.REVIEW_READY
        assert recovered.plan_steps[0].status is TaskStepStatus.SUCCEEDED
        assert recovered.plan_steps[0].verified_criteria == ("All tests pass",)
        assert recovered.plan_steps[0].execution_id == run_id
        assert recovered.final_report is not None
        assert recovered.final_report.outcome == "review_ready"
    finally:
        if verification_client is not None:
            await verification_client.drop_database(database_name)
            await verification_client.close()
        else:
            await first_client.drop_database(database_name)
            await first_client.close()
        shutil.rmtree(snapshot_root, ignore_errors=True)
        shutil.rmtree(worker_root, ignore_errors=True)


@pytest.mark.asyncio
async def test_worker_restart_dispatches_owner_consented_ready_step_with_fresh_snapshot():
    """A new worker process resumes a persisted ready step without a browser session."""
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    database_name = f"odei_nexus_continue_{uuid4().hex}"
    organization_id = "org-nexus-continue"
    project_id = "project-nexus-continue"
    owner_issuer = "https://identity.example.test/"
    owner_subject = "continuation-owner"
    task_id = uuid4().hex
    run_id = uuid4().hex
    now = datetime.now(timezone.utc)
    first_client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    verification_client = None
    try:
        topology = await first_client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        database = first_client[database_name]
        await database["projects"].insert_one({
            "organization_id": organization_id, "project_id": project_id,
            "status": "active", "owner_issuer": owner_issuer,
            "owner_subject": owner_subject,
        })
        with tempfile.TemporaryDirectory(prefix="odei-nexus-continuation-") as temporary:
            snapshot_root = Path(temporary)
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive_file:
                archive_file.writestr("README.md", b"unchanged workspace")
            archive = buffer.getvalue()
            record = WorkspaceSnapshotIngestor(snapshot_root).ingest(archive)

            audit = MongoAuditEventStore(database["audit_events"])
            tasks = MongoTaskStore(
                database["tasks"], database["task_events"], first_client,
                audit_store=audit, projects=database["projects"], snapshots=database["workspace_snapshots"],
            )
            runs = MongoExecutionRunStore(
                database["execution_runs"], database["execution_run_events"],
                first_client, audit_store=audit, projects=database["projects"], snapshots=database["workspace_snapshots"],
            )
            snapshots = MongoWorkspaceSnapshotStore(database)
            artifacts = MongoExecutionArtifactStore(database)
            await audit.initialize()
            await tasks.initialize()
            await runs.initialize()
            await snapshots.initialize()
            await artifacts.initialize()

            snapshot = await snapshots.put(
                organization_id=organization_id, project_id=project_id, task_id=task_id,
                owner_issuer=owner_issuer, owner_subject=owner_subject,
                archive=archive, sha256=record.sha256,
                file_count=record.file_count, total_bytes=record.total_bytes,
            )
            previous_step = TaskStep(
                id="verify", title="Verify", description="Run passing tests",
                acceptance_criteria=("All tests pass",), capability_id="tests.run",
                status=TaskStepStatus.SUCCEEDED, attempts=1,
                verified_criteria=("All tests pass",),
                evidence_refs=("execution-artifact://previous/stdout",),
                execution_id=run_id, idempotency_key="idem-previous", updated_at=now,
            )
            ready_step = TaskStep(
                id="next", title="Next", description="Run the next dependency-ready checks",
                depends_on=("verify",), acceptance_criteria=("Next checks pass",),
                capability_id="tests.run", status=TaskStepStatus.READY,
            )
            task = TaskRecord(
                id=task_id, organization_id=organization_id, project_id=project_id,
                owner_id=identity_owner_key(owner_issuer, owner_subject),
                goal="Resume the approved plan after worker restart",
                status=TaskStatus.EXECUTING, plan="Verify then continue", version=7,
                plan_steps=(previous_step, ready_step),
                autonomous_continuation_enabled=True,
                autonomous_continuation_granted_by=identity_owner_key(owner_issuer, owner_subject),
                autonomous_continuation_granted_at=now,
                autonomous_continuation_workspace_upload_consent=True,
                autonomous_continuation_execution_consent=True,
            )
            await tasks.create(task)
            previous_run = ExecutionRun(
                id=run_id, organization_id=organization_id, project_id=project_id,
                task_id=task_id, requester_issuer=owner_issuer,
                requester_subject=owner_subject, profile_id="python-tests",
                snapshot_sha256=record.sha256, snapshot_id=snapshot["snapshot_id"],
                arguments=(), idempotency_key="idem-previous", plan_step_id="verify",
            )
            await runs.create(previous_run)
            await database["execution_runs"].update_one(
                {"_id": run_id, "organization_id": organization_id},
                {"$set": {"status": ExecutionRunStatus.COMPLETED.value}},
            )
            await artifacts.put(
                organization_id=organization_id, project_id=project_id,
                task_id=task_id, run_id=run_id, exit_code=0, duration_ms=12,
                timed_out=False,
                stdout="================ 4 passed in 0.20s ================",
                stderr="", stdout_truncated=False, stderr_truncated=False,
                workspace_changes={
                    "status": "unchanged", "changed_file_count": 0,
                    "content_bytes": 0, "snapshot_sha256": record.sha256,
                    "base_files": {}, "changes": {}, "expected_base_hashes": {},
                },
            )

        # A fresh process/client resumes from durable task/run/artifact/snapshot records.
        await first_client.close()
        verification_client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
        restarted = verification_client[database_name]
        audit = MongoAuditEventStore(restarted["audit_events"])
        tasks = MongoTaskStore(
            restarted["tasks"], restarted["task_events"], verification_client,
            audit_store=audit, projects=restarted["projects"], snapshots=restarted["workspace_snapshots"],
        )
        runs = MongoExecutionRunStore(
            restarted["execution_runs"], restarted["execution_run_events"],
            verification_client, audit_store=audit, projects=restarted["projects"], snapshots=restarted["workspace_snapshots"],
        )
        snapshots = MongoWorkspaceSnapshotStore(restarted)
        artifacts = MongoExecutionArtifactStore(restarted)
        await audit.initialize()
        await tasks.initialize()
        await runs.initialize()
        await snapshots.initialize()
        await artifacts.initialize()

        class ProfileRegistry:
            def get(self, profile_id):
                assert profile_id == "python-tests"
                return object()

        class ToolRouter:
            def resolve(self, capability_id):
                assert capability_id == "tests.run"
                return "python-tests"

        supervisor = NexusStepSupervisor(
            tasks=restarted["tasks"], task_store=tasks, runs=runs,
            artifacts=artifacts, worker_id="worker-after-restart-a",
            snapshots=snapshots, registry=ProfileRegistry(),
            tool_router=ToolRouter(), task_events=restarted["task_events"],
        )
        competing_supervisor = NexusStepSupervisor(
            tasks=restarted["tasks"], task_store=tasks, runs=runs,
            artifacts=artifacts, worker_id="worker-after-restart-b",
            snapshots=snapshots, registry=ProfileRegistry(),
            tool_router=ToolRouter(), task_events=restarted["task_events"],
        )
        # Two independently constructed supervisors race over the same durable
        # READY step. The task-version/snapshot-claim transaction must allow only
        # one dispatch; the loser must observe the optimistic fence and exit.
        outcomes = await asyncio.gather(
            supervisor.reconcile_once(),
            competing_supervisor.reconcile_once(),
        )
        assert sum(outcomes) == 1
        resumed = await tasks.get(organization_id=organization_id, task_id=task_id)
        assert resumed is not None
        assert resumed.status is TaskStatus.EXECUTING
        next_step = next(item for item in resumed.plan_steps if item.id == "next")
        assert next_step.status is TaskStepStatus.RUNNING
        assert next_step.attempts == 1
        assert next_step.execution_id is not None
        dispatched = await runs.get(organization_id=organization_id, run_id=next_step.execution_id)
        assert dispatched is not None
        assert dispatched.status is ExecutionRunStatus.QUEUED
        assert dispatched.plan_step_id == "next"
        assert dispatched.idempotency_key == "nexus:org-nexus-continue:project-nexus-continue:" + task_id + ":next:1"
        assert dispatched.snapshot_id != snapshot["snapshot_id"]
        fresh_snapshot = await snapshots.get_for_tenant(
            organization_id=organization_id, project_id=project_id,
            snapshot_id=dispatched.snapshot_id,
        )
        assert fresh_snapshot is not None
        assert fresh_snapshot["sha256"] == record.sha256

        # Continue beyond dispatch: a real worker claims the newly-created run,
        # consumes the persisted snapshot, stores its artifact, and a supervisor
        # verifies the dependent step. This closes the dispatch-only acceptance gap.
        class SuccessfulSandbox:
            async def run(self, profile, workspace, *, arguments):
                assert Path(workspace, "README.md").read_bytes() == b"unchanged workspace"
                assert arguments == ()
                return SandboxResult(
                    exit_code=0,
                    stdout="================ 3 passed in 0.15s ================",
                    stderr="",
                    duration_ms=15,
                    timed_out=False,
                    stdout_truncated=False,
                    stderr_truncated=False,
                )

        with tempfile.TemporaryDirectory(prefix="odei-nexus-resumed-worker-") as worker_directory:
            worker = ExecutionWorker(
                worker_id="worker-resumed-dependent-step",
                runs=runs,
                snapshots=snapshots,
                artifacts=artifacts,
                registry=ProfileRegistry(),
                sandbox=SuccessfulSandbox(),
                workspace_root=Path(worker_directory),
                tasks=restarted["tasks"],
                task_events=restarted["task_events"],
            )
            assert await worker.run_once() is True

        completed = await runs.get(
            organization_id=organization_id, run_id=dispatched.id,
        )
        assert completed is not None
        assert completed.status is ExecutionRunStatus.COMPLETED
        artifact = await artifacts.get_for_tenant(
            organization_id=organization_id, project_id=project_id,
            task_id=task_id, run_id=dispatched.id,
        )
        assert artifact is not None
        assert artifact["exit_code"] == 0
        validating = await tasks.get(
            organization_id=organization_id, task_id=task_id,
        )
        assert validating is not None
        assert next(item for item in validating.plan_steps if item.id == "next").status is TaskStepStatus.VALIDATING
        assert await supervisor.reconcile_once() == 1
        finalized = await tasks.get(
            organization_id=organization_id, task_id=task_id,
        )
        assert finalized is not None
        assert finalized.status is TaskStatus.REVIEW_READY
        assert next(item for item in finalized.plan_steps if item.id == "next").status is TaskStepStatus.SUCCEEDED
    finally:
        if verification_client is not None:
            await verification_client.drop_database(database_name)
            await verification_client.close()
        else:
            await first_client.drop_database(database_name)
            await first_client.close()

@pytest.mark.asyncio
async def test_expired_worker_lease_is_reclaimed_once_and_old_worker_is_fenced():
    """A restarted worker can reclaim an expired lease; the former owner is fenced."""
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    database_name = f"odei_nexus_lease_{uuid4().hex}"
    organization_id = "org-nexus-lease"
    project_id = "project-nexus-lease"
    run_id = uuid4().hex
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        database = client[database_name]
        await database["projects"].insert_one({
            "organization_id": organization_id,
            "project_id": project_id,
            "status": "active",
        })
        audit = MongoAuditEventStore(database["audit_events"])
        runs = MongoExecutionRunStore(
            database["execution_runs"], database["execution_run_events"],
            client, audit_store=audit, projects=database["projects"],
            snapshots=database["workspace_snapshots"],
        )
        await audit.initialize()
        await runs.initialize()
        await runs.create(ExecutionRun(
            id=run_id, organization_id=organization_id, project_id=project_id,
            task_id=uuid4().hex,
            requester_issuer="https://identity.example.test/",
            requester_subject="lease-owner", profile_id="python-tests",
            snapshot_sha256="a" * 64, arguments=(),
            idempotency_key=f"lease-{uuid4().hex}",
        ))

        first = await runs.claim_next(worker_id="worker-before-restart", lease_seconds=5)
        assert first is not None and first.id == run_id
        assert first.lease_token
        old_token = first.lease_token

        # Simulate elapsed wall-clock lease without sleeping in a CI job.
        await database["execution_runs"].update_one(
            {"_id": run_id, "organization_id": organization_id,
             "lease_token": old_token},
            {"$set": {"lease_expires_at": datetime(2000, 1, 1, tzinfo=timezone.utc)}},
        )
        reclaimed = await runs.claim_next(
            worker_id="worker-after-restart", lease_seconds=5,
        )
        assert reclaimed is not None and reclaimed.id == run_id
        assert reclaimed.worker_id == "worker-after-restart"
        assert reclaimed.lease_token and reclaimed.lease_token != old_token
        assert reclaimed.attempts == 2

        with pytest.raises(ExecutionRunConflict):
            await runs.heartbeat(
                organization_id=organization_id, run_id=run_id,
                worker_id="worker-before-restart", lease_token=old_token,
                lease_seconds=5,
            )
        with pytest.raises(ExecutionRunConflict):
            await runs.finish(
                organization_id=organization_id, run_id=run_id,
                worker_id="worker-before-restart", lease_token=old_token,
                outcome=ExecutionRunStatus.FAILED,
            )

        # A third claimant cannot steal the newly renewed, unexpired lease.
        assert await runs.claim_next(
            worker_id="worker-third", lease_seconds=5,
        ) is None
    finally:
        await client.drop_database(database_name)
        await client.close()

