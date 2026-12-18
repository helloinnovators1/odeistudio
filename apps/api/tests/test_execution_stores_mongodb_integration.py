"""Real MongoDB replica-set tests for execution runs and GridFS snapshots."""
from __future__ import annotations

import asyncio
import hashlib
import io
import os
import zipfile
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient
from pymongo.errors import DuplicateKeyError

from odei_api.services.audit_store import MongoAuditEventStore
from odei_api.services.execution_artifacts import MongoExecutionArtifactStore
from odei_api.services.execution_runs import (
    ExecutionRun,
    ExecutionRunConflict,
    ExecutionRunStatus,
    MongoExecutionRunStore,
)
from odei_api.services.mad_telemetry import MongoWorkerHeartbeatStore
from odei_api.services.project_lifecycle import begin_project_deletion
from odei_api.services.workspace_snapshot_store import MongoWorkspaceSnapshotStore


def zip_bytes() -> bytes:
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
        archive.writestr("README.md", b"approved workspace")
    return stream.getvalue()


@pytest.mark.asyncio
async def test_snapshot_gridfs_and_approved_task_run_are_tenant_scoped_and_durable(monkeypatch):
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_execution_integration_{uuid4().hex}"
    database = client[database_name]
    audit = MongoAuditEventStore(database["audit_events"])
    snapshots = MongoWorkspaceSnapshotStore(database)
    artifacts = MongoExecutionArtifactStore(database)
    runs = MongoExecutionRunStore(
        database["execution_runs"], database["execution_run_events"], client,
        audit_store=audit, projects=database["projects"],
    )
    task_id, run_id = uuid4().hex, uuid4().hex
    now = datetime.now(timezone.utc)
    archive = zip_bytes()
    digest = hashlib.sha256(archive).hexdigest()
    task = {
        "_id": task_id, "organization_id": "org-integration",
        "project_id": "project-integration", "owner_id": "owner",
        "goal": "execute approved code", "status": "approved",
        "plan": "run the approved test profile", "version": 4,
        "created_at": now, "updated_at": now,
    }
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await database["projects"].insert_one({
            "organization_id": "org-integration",
            "project_id": "project-integration",
            "status": "active",
        })
        await audit.initialize()
        await snapshots.initialize()
        await artifacts.initialize()
        await runs.initialize()
        await database["tasks"].insert_one(task)
        await database["task_events"].create_index(
            [("organization_id", 1), ("task_id", 1), ("version", 1)], unique=True
        )
        snapshot = await snapshots.put(
            organization_id="org-integration", project_id="project-integration",
            task_id=task_id, owner_issuer="https://identity.example.test/",
            owner_subject="owner", archive=archive, sha256=digest,
            file_count=1, total_bytes=len(b"approved workspace"),
        )
        assert snapshot["snapshot_id"]
        stored = await snapshots.get_archive_for_worker(organization_id="org-integration", project_id="project-integration", snapshot_id=snapshot["snapshot_id"])
        assert stored is not None
        assert stored[1] == archive

        run = ExecutionRun(
            id=run_id, organization_id="org-integration",
            project_id="project-integration", task_id=task_id,
            requester_issuer="https://identity.example.test/",
            requester_subject="owner", profile_id="python-tests",
            snapshot_sha256=digest, snapshot_id=snapshot["snapshot_id"],
            arguments=(),
        )
        audit_event = {
            "organization_id": "org-integration",
            "actor_issuer": "https://identity.example.test/",
            "actor_subject": "owner", "action": "nexus.execution.create",
            "target_type": "nexus_execution_run", "target_id": run_id,
            "outcome": "success", "request_id": f"req-{uuid4().hex}",
            "metadata": {"task_id": task_id, "profile_id": "python-tests"},
        }
        created = await runs.create_approved_task_run(
            run, tasks=database["tasks"], task_events=database["task_events"],
            expected_task_version=4, audit_event=audit_event,
        )
        assert created.status is ExecutionRunStatus.QUEUED
        assert created.snapshot_id == snapshot["snapshot_id"]
        changed_task = await database["tasks"].find_one({"_id": task_id})
        assert changed_task["status"] == "executing"
        assert changed_task["version"] == 5
        assert await database["execution_runs"].count_documents({"task_id": task_id}) == 1
        assert await database["audit_events"].count_documents({"target_id": run_id}) == 1

        with pytest.raises(DuplicateKeyError):
            duplicate = ExecutionRun(
                id=uuid4().hex, organization_id="org-integration",
                project_id="project-integration", task_id=task_id,
                requester_issuer="https://identity.example.test/",
                requester_subject="owner", profile_id="python-tests",
                snapshot_sha256=digest, snapshot_id=snapshot["snapshot_id"],
                arguments=(),
            )
            await runs.create(duplicate)

        claimed = await runs.claim_next(worker_id="worker-integration", lease_seconds=30)
        assert claimed is not None and claimed.lease_token
        running = await runs.mark_running(
            organization_id=run.organization_id, run_id=run_id,
            worker_id="worker-integration", lease_token=claimed.lease_token,
        )
        collecting = await runs.mark_collecting(
            organization_id=run.organization_id, run_id=run_id,
            worker_id="worker-integration", lease_token=claimed.lease_token,
        )
        artifact = await artifacts.put(
            organization_id=run.organization_id, project_id=run.project_id,
            task_id=run.task_id, run_id=run.id,
            worker_id="worker-integration", lease_token=claimed.lease_token,
            exit_code=0, duration_ms=123,
            timed_out=False, stdout="api_key=super_secret_value_123456", stderr="",
            stdout_truncated=False, stderr_truncated=False,
        )
        loaded_artifact = await artifacts.get_for_tenant(
            organization_id=run.organization_id, project_id=run.project_id,
            task_id=run.task_id, run_id=run.id,
        )
        assert artifact["run_id"] == run.id
        assert loaded_artifact is not None
        assert "super_secret_value_123456" not in loaded_artifact["stdout"]
        assert "[REDACTED]" in loaded_artifact["stdout"]
        completed = await runs.finish(
            organization_id=run.organization_id, run_id=run_id,
            worker_id="worker-integration", lease_token=claimed.lease_token,
            outcome=ExecutionRunStatus.COMPLETED,
            tasks=database["tasks"], task_events=database["task_events"],
        )
        assert running.status is ExecutionRunStatus.RUNNING
        assert collecting.status is ExecutionRunStatus.COLLECTING
        assert completed.status is ExecutionRunStatus.COMPLETED
        assert completed.lease_token is None
        finalized_task = await database["tasks"].find_one({"_id": task_id})
        assert finalized_task["status"] == "validating"
        assert finalized_task["version"] == 6

        task2_id, run2_id = uuid4().hex, uuid4().hex
        await database["tasks"].insert_one({
            "_id": task2_id, "organization_id": "org-integration",
            "project_id": "project-integration", "owner_id": "owner",
            "goal": "cancel queued run", "status": "executing",
            "plan": "already approved", "version": 5,
            "created_at": now, "updated_at": now,
        })
        snapshot2 = await snapshots.put(
            organization_id="org-integration", project_id="project-integration",
            task_id=task2_id, owner_issuer="https://identity.example.test/",
            owner_subject="owner", archive=archive, sha256=digest,
            file_count=1, total_bytes=len(b"approved workspace"),
        )
        run2 = ExecutionRun(
            id=run2_id, organization_id="org-integration",
            project_id="project-integration", task_id=task2_id,
            requester_issuer="https://identity.example.test/",
            requester_subject="owner", profile_id="python-tests",
            snapshot_sha256=digest, snapshot_id=snapshot2["snapshot_id"],
            arguments=(),
        )
        await runs.create(run2)
        cancelled = await runs.request_cancel(
            organization_id="org-integration", run_id=run2_id,
            actor_id="authenticated-user",
            audit_event=audit_event | {
                "action": "nexus.execution.cancel", "target_id": run2_id,
                "request_id": f"req-{uuid4().hex}",
            },
            tasks=database["tasks"], task_events=database["task_events"],
            task_audit_event=audit_event | {
                "action": "nexus.task.cancel", "target_type": "nexus_task",
                "target_id": task2_id, "request_id": f"req-{uuid4().hex}",
            },
        )
        assert cancelled.status is ExecutionRunStatus.CANCELLED
        cancelled_task = await database["tasks"].find_one({"_id": task2_id})
        assert cancelled_task["status"] == "cancelled"
        assert cancelled_task["version"] == 6


        repair_task_id, repair_run_id = uuid4().hex, uuid4().hex
        await database["tasks"].insert_one({
            "_id": repair_task_id, "organization_id": "org-integration",
            "project_id": "project-integration", "owner_id": "owner",
            "goal": "repair a failed execution", "status": "repairing",
            "plan": "apply an approved repair and rerun tests", "version": 9,
            "created_at": now, "updated_at": now,
        })
        repair_snapshot = await snapshots.put(
            organization_id="org-integration", project_id="project-integration",
            task_id=repair_task_id, owner_issuer="https://identity.example.test/",
            owner_subject="owner", archive=archive, sha256=digest,
            file_count=1, total_bytes=len(b"approved workspace"),
        )
        repair_run = ExecutionRun(
            id=repair_run_id, organization_id="org-integration",
            project_id="project-integration", task_id=repair_task_id,
            requester_issuer="https://identity.example.test/",
            requester_subject="owner", profile_id="python-tests",
            snapshot_sha256=digest, snapshot_id=repair_snapshot["snapshot_id"],
            arguments=(),
        )
        await runs.create_approved_task_run(
            repair_run, tasks=database["tasks"], task_events=database["task_events"],
            expected_task_version=9,
            audit_event=audit_event | {
                "action": "nexus.execution.repair.create", "target_id": repair_run_id,
                "request_id": f"req-{uuid4().hex}",
            },
        )
        repair_task = await database["tasks"].find_one({"_id": repair_task_id})
        assert repair_task["status"] == "executing"
        assert repair_task["version"] == 10
        repair_claim = await runs.claim_next(worker_id="worker-repair", lease_seconds=30)
        assert repair_claim is not None and repair_claim.id == repair_run_id
        await runs.mark_running(
            organization_id=repair_run.organization_id, run_id=repair_run_id,
            worker_id="worker-repair", lease_token=repair_claim.lease_token,
        )
        await runs.mark_collecting(
            organization_id=repair_run.organization_id, run_id=repair_run_id,
            worker_id="worker-repair", lease_token=repair_claim.lease_token,
        )
        failed_repair_run = await runs.finish(
            organization_id=repair_run.organization_id, run_id=repair_run_id,
            worker_id="worker-repair", lease_token=repair_claim.lease_token,
            outcome=ExecutionRunStatus.FAILED,
            tasks=database["tasks"], task_events=database["task_events"],
        )
        repaired_task = await database["tasks"].find_one({"_id": repair_task_id})
        assert failed_repair_run.status is ExecutionRunStatus.FAILED
        assert repaired_task["status"] == "repairing"
        assert repaired_task["version"] == 11

        task3_id, run3_id = uuid4().hex, uuid4().hex
        await database["tasks"].insert_one({
            "_id": task3_id, "organization_id": "org-integration",
            "project_id": "project-integration", "owner_id": "owner",
            "goal": "exhausted run", "status": "executing",
            "plan": "already approved", "version": 8,
            "created_at": now, "updated_at": now,
        })
        await database["execution_runs"].insert_one({
            "_id": run3_id, "organization_id": "org-integration",
            "project_id": "project-integration", "task_id": task3_id,
            "requester_issuer": "https://identity.example.test/",
            "requester_subject": "owner", "profile_id": "python-tests",
            "snapshot_sha256": digest, "snapshot_id": snapshot2["snapshot_id"],
            "arguments": [], "status": "queued", "version": 0,
            "attempts": 3, "max_attempts": 3, "worker_id": None,
            "lease_token": None, "lease_expires_at": None,
            "cancel_requested": False, "active_task_id": task3_id,
            "available_at": now, "created_at": now, "updated_at": now,
        })
        assert await runs.expire_exhausted(
            actor_id="worker-integration", tasks=database["tasks"],
            task_events=database["task_events"],
        ) == 1
        exhausted_run = await runs.get(organization_id="org-integration", run_id=run3_id)
        exhausted_task = await database["tasks"].find_one({"_id": task3_id})
        assert exhausted_run.status is ExecutionRunStatus.FAILED
        assert exhausted_task["status"] == "repairing"
        assert exhausted_task["version"] == 9

        # Project tombstones must still permit drain-only artifact cleanup.
        # Simulate a crash after stdout deletion: the durable marker and
        # idempotent NoFile handling must let the next worker finish stderr.
        await database["projects"].update_one(
            {"organization_id": "org-integration", "project_id": "project-integration"},
            {"$set": {"status": "deleting"}},
        )
        await database["execution_artifacts"].update_one(
            {"organization_id": run.organization_id, "project_id": run.project_id, "run_id": run.id},
            {"$set": {"created_at": datetime.now(timezone.utc) - timedelta(days=2)}},
        )
        delete_stderr = artifacts._stderr.delete
        attempts = 0

        async def fail_stderr_once(blob_id):
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise RuntimeError("injected GridFS interruption")
            return await delete_stderr(blob_id)

        monkeypatch.setattr(artifacts._stderr, "delete", fail_stderr_once)
        with pytest.raises(RuntimeError, match="injected GridFS interruption"):
            await artifacts.delete_expired(retention_days=1, limit=10)
        pending_cleanup = await database["execution_artifacts"].find_one(
            {"organization_id": run.organization_id, "project_id": run.project_id, "run_id": run.id}
        )
        assert pending_cleanup is not None
        assert pending_cleanup["state"] == "deleting"
        assert await artifacts.delete_expired(retention_days=1, limit=10) == 1
        assert await database["execution_artifacts"].count_documents(
            {"organization_id": run.organization_id, "project_id": run.project_id, "run_id": run.id}
        ) == 0

        await database["workspace_snapshots"].update_one(
            {"_id": snapshot["snapshot_id"]},
            {"$set": {"expires_at": datetime.now(timezone.utc) - timedelta(seconds=1)}},
        )
        assert await snapshots.delete_expired(limit=10) == 1
        assert await database["workspace_snapshots"].count_documents(
            {"_id": snapshot["snapshot_id"]}
        ) == 0
    finally:
        await client.drop_database(database_name)
        await client.close()


@pytest.mark.asyncio
async def test_worker_heartbeat_persists_lifecycle_and_ttl_index():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_worker_hb_{uuid4().hex}"
    collection = client[database_name]["execution_worker_heartbeats"]
    store = MongoWorkerHeartbeatStore(collection)
    worker_id = "worker-" + uuid4().hex
    try:
        await store.initialize()
        started = await store.heartbeat(worker_id=worker_id, status="idle")
        idle = await collection.find_one({"_id": worker_id})
        assert idle["status"] == "idle"
        assert abs((idle["started_at"].replace(tzinfo=timezone.utc) - started).total_seconds()) < 0.001
        assert abs((idle["last_seen_at"].replace(tzinfo=timezone.utc) - started).total_seconds()) < 0.001

        busy = await store.heartbeat(
            worker_id=worker_id, status="busy", active_run_id=uuid4().hex,
        )
        running = await collection.find_one({"_id": worker_id})
        assert running["status"] == "busy"
        assert abs((running["last_seen_at"].replace(tzinfo=timezone.utc) - busy).total_seconds()) < 0.001
        assert abs((running["started_at"].replace(tzinfo=timezone.utc) - started).total_seconds()) < 0.001

        stopped = await store.mark_stopped(worker_id=worker_id)
        offline = await collection.find_one({"_id": worker_id})
        assert offline["status"] == "stopping"
        assert abs((offline["last_seen_at"].replace(tzinfo=timezone.utc) - stopped).total_seconds()) < 0.001
        indexes = await collection.index_information()
        assert any(
            index.get("expireAfterSeconds") == 30 * 24 * 60 * 60
            for index in indexes.values()
        )
    finally:
        await client.drop_database(database_name)
        await client.close()


@pytest.mark.asyncio
async def test_project_deletion_cancels_queued_runs_and_signals_live_workers():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_project_run_drain_{uuid4().hex}"
    database = client[database_name]
    audit = MongoAuditEventStore(database["audit_events"])
    runs = MongoExecutionRunStore(
        database["execution_runs"], database["execution_run_events"], client,
        audit_store=audit, projects=database["projects"],
    )
    organization_id = "org-project-drain"
    project_id = "project-being-deleted"
    other_project_id = "unrelated-project"
    task_running, task_queued, task_stale, task_other = (uuid4().hex for _ in range(4))
    run_running, run_queued, run_stale, run_other = (uuid4().hex for _ in range(4))
    now = datetime.now(timezone.utc)

    def task_document(
        task_id: str, target_project: str, status: str = "executing",
    ) -> dict:
        return {
            "_id": task_id, "organization_id": organization_id,
            "project_id": target_project, "owner_id": "owner",
            "goal": "test deletion drain", "status": status,
            "plan": "approved", "version": 1,
            "created_at": now, "updated_at": now,
        }

    def run_document(run_id: str, task_id: str, target_project: str) -> ExecutionRun:
        return ExecutionRun(
            id=run_id, organization_id=organization_id, project_id=target_project,
            task_id=task_id, requester_issuer="https://identity.example.test/",
            requester_subject="owner", profile_id="python-tests",
            snapshot_sha256="a" * 64, arguments=(),
        )

    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await database["projects"].insert_many([
            {"organization_id": organization_id, "project_id": project_id, "status": "active"},
            {"organization_id": organization_id, "project_id": other_project_id, "status": "active"},
        ])
        await database["tasks"].insert_many([
            task_document(task_running, project_id),
            task_document(task_queued, project_id, status="approved"),
            task_document(task_stale, project_id),
            task_document(task_other, other_project_id),
        ])
        await database["task_events"].create_index(
            [("organization_id", 1), ("task_id", 1), ("version", 1)], unique=True
        )
        await audit.initialize()
        await runs.initialize()
        await runs.create(run_document(run_running, task_running, project_id))
        await runs.create(run_document(run_queued, task_queued, project_id))
        await runs.create(run_document(run_stale, task_stale, project_id))
        await runs.create(run_document(run_other, task_other, other_project_id))
        await database["execution_runs"].update_one(
            {"_id": run_stale},
            {"$set": {
                "status": "running", "worker_id": "expired-worker",
                "lease_token": "e" * 32,
                "lease_expires_at": now - timedelta(seconds=1),
            }, "$inc": {"version": 1}},
        )

        claimed = await runs.claim_next(worker_id="drain-worker", lease_seconds=60)
        assert claimed is not None and claimed.id == run_running and claimed.lease_token
        await runs.mark_running(
            organization_id=organization_id, run_id=run_running,
            worker_id="drain-worker", lease_token=claimed.lease_token,
        )
        async with client.start_session() as session, await session.start_transaction():
            await begin_project_deletion(
                database["projects"], organization_id=organization_id,
                project_id=project_id, session=session,
            )

        drained = await runs.cancel_project_for_deletion(
            organization_id=organization_id, project_id=project_id,
            tasks=database["tasks"], task_events=database["task_events"], limit=10,
        )
        assert drained == {
            "queued_cancelled": 1, "active_signalled": 1, "stale_leases_cancelled": 1,
            "active_remaining": 1, "queued_remaining": 0,
        }
        queued = await database["execution_runs"].find_one({"_id": run_queued})
        active = await database["execution_runs"].find_one({"_id": run_running})
        stale = await database["execution_runs"].find_one({"_id": run_stale})
        untouched = await database["execution_runs"].find_one({"_id": run_other})
        assert queued["status"] == "cancelled" and queued["cancel_requested"] is True
        assert queued["lease_token"] is None
        assert active["status"] == "running" and active["cancel_requested"] is True
        assert active["lease_token"] == claimed.lease_token
        # A cancelled worker may finish, but must not keep extending its lease.
        with pytest.raises(ExecutionRunConflict, match="worker lease is missing"):
            await runs.heartbeat(
                organization_id=organization_id, run_id=run_running,
                worker_id="drain-worker", lease_token=claimed.lease_token,
                lease_seconds=60,
            )
        assert stale["status"] == "cancelled" and stale["lease_token"] is None
        assert untouched["status"] == "queued" and untouched["cancel_requested"] is False
        assert (await database["tasks"].find_one({"_id": task_queued}))["status"] == "cancelled"
        queued_task_event = await database["task_events"].find_one({
            "task_id": task_queued, "type": "task.cancelled",
        })
        assert queued_task_event["from_status"] == "approved"
        assert queued_task_event["to_status"] == "cancelled"
        assert (await database["tasks"].find_one({"_id": task_stale}))["status"] == "cancelled"
        assert (await database["tasks"].find_one({"_id": task_running}))["status"] == "executing"
        assert await database["audit_events"].count_documents({
            "action": "project.deletion.execution_drain", "target_type": "nexus_execution_run",
        }) == 3

        # Repeated drain passes are idempotent and do not revoke an active lease.
        repeated = await runs.cancel_project_for_deletion(
            organization_id=organization_id, project_id=project_id,
            tasks=database["tasks"], task_events=database["task_events"], limit=10,
        )
        assert repeated == {
            "queued_cancelled": 0, "active_signalled": 0, "stale_leases_cancelled": 0,
            "active_remaining": 1, "queued_remaining": 0,
        }

        # The already-running worker may finish its cancellation while the
        # project remains tombstoned; final task/run state commits atomically.
        finished = await runs.finish(
            organization_id=organization_id, run_id=run_running,
            worker_id="drain-worker", lease_token=claimed.lease_token,
            outcome=ExecutionRunStatus.CANCELLED,
            tasks=database["tasks"], task_events=database["task_events"],
        )
        assert finished.status is ExecutionRunStatus.CANCELLED
        assert (await database["tasks"].find_one({"_id": task_running}))["status"] == "cancelled"
        final = await runs.cancel_project_for_deletion(
            organization_id=organization_id, project_id=project_id,
            tasks=database["tasks"], task_events=database["task_events"], limit=10,
        )
        assert final["active_remaining"] == 0
        assert final["queued_remaining"] == 0
        assert final["stale_leases_cancelled"] == 0
    finally:
        await client.drop_database(database_name)
        await client.close()

@pytest.mark.asyncio
async def test_project_deletion_drain_counts_expired_leases_across_bounded_batches():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_project_run_drain_batches_{uuid4().hex}"
    database = client[database_name]
    audit = MongoAuditEventStore(database["audit_events"])
    runs = MongoExecutionRunStore(
        database["execution_runs"], database["execution_run_events"], client,
        audit_store=audit, projects=database["projects"],
    )
    organization_id = "org-project-drain-batches"
    project_id = "project-with-expired-runs"
    now = datetime.now(timezone.utc)
    task_ids = [uuid4().hex for _ in range(2)]
    run_ids = [uuid4().hex for _ in range(2)]

    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await database["projects"].insert_one({
            "organization_id": organization_id,
            "project_id": project_id,
            "status": "active",
        })
        await database["tasks"].insert_many([
            {
                "_id": task_id, "organization_id": organization_id,
                "project_id": project_id, "owner_id": "owner",
                "goal": "bounded project deletion drain", "status": "executing",
                "plan": "approved", "version": 1,
                "created_at": now, "updated_at": now,
            }
            for task_id in task_ids
        ])
        await database["task_events"].create_index(
            [("organization_id", 1), ("task_id", 1), ("version", 1)], unique=True
        )
        await audit.initialize()
        await runs.initialize()
        for run_id, task_id in zip(run_ids, task_ids):
            await runs.create(ExecutionRun(
                id=run_id, organization_id=organization_id, project_id=project_id,
                task_id=task_id, requester_issuer="https://identity.example.test/",
                requester_subject="owner", profile_id="python-tests",
                snapshot_sha256="a" * 64, arguments=(),
            ))
            await database["execution_runs"].update_one(
                {"_id": run_id},
                {"$set": {
                    "status": "running", "worker_id": "expired-worker",
                    "lease_token": "e" * 32,
                    "lease_expires_at": now - timedelta(seconds=1),
                }, "$inc": {"version": 1}},
            )
        async with client.start_session() as session, await session.start_transaction():
            await begin_project_deletion(
                database["projects"], organization_id=organization_id,
                project_id=project_id, session=session,
            )

        first = await runs.cancel_project_for_deletion(
            organization_id=organization_id, project_id=project_id,
            tasks=database["tasks"], task_events=database["task_events"], limit=1,
        )
        assert first["stale_leases_cancelled"] == 1
        assert first["active_remaining"] == 1

        second = await runs.cancel_project_for_deletion(
            organization_id=organization_id, project_id=project_id,
            tasks=database["tasks"], task_events=database["task_events"], limit=1,
        )
        assert second["stale_leases_cancelled"] == 1
        assert second["active_remaining"] == 0
    finally:
        await client.drop_database(database_name)
        await client.close()

@pytest.mark.asyncio
async def test_project_deletion_drain_does_not_starve_queued_runs_behind_signalled_live_lease():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_run_drain_fair_{uuid4().hex}"
    database = client[database_name]
    audit = MongoAuditEventStore(database["audit_events"])
    runs = MongoExecutionRunStore(
        database["execution_runs"], database["execution_run_events"], client,
        audit_store=audit, projects=database["projects"],
    )
    organization_id = "org-project-drain-fairness"
    project_id = "project-fairness"
    live_task_id, queued_task_id = uuid4().hex, uuid4().hex
    live_run_id, queued_run_id = uuid4().hex, uuid4().hex
    now = datetime.now(timezone.utc)

    def task_document(task_id: str) -> dict:
        return {
            "_id": task_id, "organization_id": organization_id,
            "project_id": project_id, "owner_id": "owner",
            "goal": "verify bounded deletion drain fairness", "status": "executing",
            "plan": "approved", "version": 1, "created_at": now, "updated_at": now,
        }

    def run_document(run_id: str, task_id: str) -> ExecutionRun:
        return ExecutionRun(
            id=run_id, organization_id=organization_id, project_id=project_id,
            task_id=task_id, requester_issuer="https://identity.example.test/",
            requester_subject="owner", profile_id="python-tests",
            snapshot_sha256="a" * 64, arguments=(),
        )

    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await database["projects"].insert_one({
            "organization_id": organization_id, "project_id": project_id,
            "status": "active",
        })
        await database["tasks"].insert_many([
            task_document(live_task_id), task_document(queued_task_id),
        ])
        await database["task_events"].create_index(
            [("organization_id", 1), ("task_id", 1), ("version", 1)], unique=True
        )
        await audit.initialize()
        await runs.initialize()
        await runs.create(run_document(live_run_id, live_task_id))
        await runs.create(run_document(queued_run_id, queued_task_id))
        await database["execution_runs"].update_one(
            {"_id": live_run_id},
            {"$set": {
                "status": "running", "worker_id": "live-worker",
                "lease_token": "l" * 32,
                "lease_expires_at": now + timedelta(minutes=5),
                "created_at": now - timedelta(seconds=10),
            }, "$inc": {"version": 1}},
        )
        async with client.start_session() as session, await session.start_transaction():
            await begin_project_deletion(
                database["projects"], organization_id=organization_id,
                project_id=project_id, session=session,
            )

        first = await runs.cancel_project_for_deletion(
            organization_id=organization_id, project_id=project_id,
            tasks=database["tasks"], task_events=database["task_events"], limit=1,
        )
        assert first["active_signalled"] == 1
        assert first["active_remaining"] == 1
        assert first["queued_remaining"] == 1

        second = await runs.cancel_project_for_deletion(
            organization_id=organization_id, project_id=project_id,
            tasks=database["tasks"], task_events=database["task_events"], limit=1,
        )
        assert second["queued_cancelled"] == 1
        assert second["active_remaining"] == 1
        assert second["queued_remaining"] == 0
        live = await database["execution_runs"].find_one({"_id": live_run_id})
        queued = await database["execution_runs"].find_one({"_id": queued_run_id})
        assert live["status"] == "running" and live["cancel_requested"] is True
        assert queued["status"] == "cancelled"
    finally:
        await client.drop_database(database_name)
        await client.close()

@pytest.mark.asyncio
async def test_worker_claim_skips_and_cancels_queued_runs_for_tombstoned_projects():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_execution_tombstone_claim_{uuid4().hex}"
    database = client[database_name]
    audit = MongoAuditEventStore(database["audit_events"])
    runs = MongoExecutionRunStore(
        database["execution_runs"], database["execution_run_events"], client,
        audit_store=audit, projects=database["projects"],
    )
    deleting_project_id, active_project_id = "project-deleting", "project-active"
    deleting_run_id, active_run_id = uuid4().hex, uuid4().hex
    organization_id = "org-worker-drain"
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await audit.initialize()
        await runs.initialize()
        await database["projects"].insert_many([
            {"organization_id": organization_id, "project_id": deleting_project_id, "status": "active"},
            {"organization_id": organization_id, "project_id": active_project_id, "status": "active"},
        ])
        for project_id, run_id in [
            (deleting_project_id, deleting_run_id),
            (active_project_id, active_run_id),
        ]:
            await runs.create(
                ExecutionRun(
                    id=run_id, organization_id=organization_id, project_id=project_id,
                    task_id="task-" + run_id,
                    requester_issuer="https://identity.example.test/",
                    requester_subject="owner", profile_id="python-tests",
                    snapshot_sha256=hashlib.sha256(run_id.encode()).hexdigest(),
                    arguments=(),
                ),
                audit_event={
                    "organization_id": organization_id,
                    "actor_issuer": "https://identity.example.test/",
                    "actor_subject": "owner", "action": "nexus.execution.create",
                    "target_type": "nexus_execution_run", "target_id": run_id,
                    "outcome": "success", "request_id": uuid4().hex,
                    "metadata": {"project_id": project_id},
                },
            )
        async with client.start_session() as session, await session.start_transaction():
            await begin_project_deletion(
                database["projects"], organization_id=organization_id,
                project_id=deleting_project_id, session=session,
            )

        claimed = await runs.claim_next(worker_id="worker-after-tombstone", lease_seconds=30)

        assert claimed is not None
        assert claimed.id == active_run_id
        cancelled = await database["execution_runs"].find_one({"_id": deleting_run_id})
        assert cancelled["status"] == ExecutionRunStatus.CANCELLED.value
        assert cancelled["cancel_requested"] is True
        assert cancelled["worker_id"] is None
        assert cancelled["lease_token"] is None
        event = await database["execution_run_events"].find_one({
            "run_id": deleting_run_id, "type": "execution.cancelled",
        })
        assert event is not None
        assert event["reason"] == "project_deletion_or_missing_project"
    finally:
        await client.drop_database(database_name)
        await client.close()


@pytest.mark.asyncio
async def test_execution_dispatch_gate_blocks_unready_runs_until_dependency_release():
    """A worker must never lease a blocked or failed dependent execution run."""
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_dispatch_gate_integration_{uuid4().hex}"
    database = client[database_name]
    runs = MongoExecutionRunStore(
        database["execution_runs"], database["execution_run_events"], client,
        projects=database["projects"],
    )
    organization_id, project_id = "org-dispatch-gate", "project-dispatch-gate"
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await database["projects"].insert_one({
            "organization_id": organization_id,
            "project_id": project_id,
            "status": "active",
        })
        await runs.initialize()
        for run_id, state, predecessor_ids in (
            ("run-ready", "ready", []),
            ("run-blocked", "blocked", ["run-predecessor"]),
            ("run-failed", "failed", ["run-failed-predecessor"]),
        ):
            await runs.create(ExecutionRun(
                id=run_id, organization_id=organization_id, project_id=project_id,
                task_id=f"task-{run_id}", requester_issuer="https://identity.example.test/",
                requester_subject="owner", profile_id="python-tests",
                snapshot_sha256="a" * 64, arguments=(),
            ))
            await database["execution_runs"].update_one(
                {"_id": run_id, "organization_id": organization_id},
                {"$set": {"dispatch_gate": {
                    "group_id": "dispatch-gate-integration",
                    "depends_on_run_ids": predecessor_ids,
                    "state": state,
                }}},
            )

        claimed = await runs.claim_next(worker_id="dispatch-gate-worker", lease_seconds=30)
        assert claimed is not None
        assert claimed.id == "run-ready"

        # A stale worker lease must not bypass a blocked or failed dependency gate.
        expired_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        for run_id in ("run-blocked", "run-failed"):
            await database["execution_runs"].update_one(
                {"_id": run_id, "organization_id": organization_id},
                {"$set": {
                    "status": ExecutionRunStatus.LEASED.value,
                    "worker_id": "crashed-worker",
                    "lease_token": f"expired-{run_id}",
                    "lease_expires_at": expired_at,
                }},
            )
        assert await runs.claim_next(
            worker_id="dispatch-gate-worker-2", lease_seconds=30,
        ) is None
        blocked = await database["execution_runs"].find_one({"_id": "run-blocked"})
        failed = await database["execution_runs"].find_one({"_id": "run-failed"})
        assert blocked["status"] == ExecutionRunStatus.LEASED.value
        assert failed["status"] == ExecutionRunStatus.LEASED.value
        assert blocked["worker_id"] == "crashed-worker"
        assert failed["worker_id"] == "crashed-worker"

        # The only path to eligibility is an explicit server-side gate release.
        await database["execution_runs"].update_one(
            {"_id": "run-blocked", "organization_id": organization_id},
            {"$set": {"dispatch_gate.state": "ready"}},
        )
        concurrent_claims = await asyncio.gather(
            runs.claim_next(worker_id="dispatch-gate-worker-3", lease_seconds=30),
            runs.claim_next(worker_id="dispatch-gate-worker-4", lease_seconds=30),
        )
        winners = [item for item in concurrent_claims if item is not None]
        assert len(winners) == 1
        assert winners[0].id == "run-blocked"
        assert sum(item is None for item in concurrent_claims) == 1
        assert await runs.claim_next(
            worker_id="dispatch-gate-worker-5", lease_seconds=30,
        ) is None
    finally:
        await client.drop_database(database_name)
        await client.close()


@pytest.mark.asyncio
async def test_execution_dispatch_gate_propagates_success_and_failure_atomically():
    """Completed predecessors release dependents; failed ones cancel descendants."""
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_dispatch_propagation_{uuid4().hex}"
    database = client[database_name]
    audit = MongoAuditEventStore(database["audit_events"])
    runs = MongoExecutionRunStore(
        database["execution_runs"], database["execution_run_events"], client,
        audit_store=audit, projects=database["projects"],
    )
    organization_id, project_id = "org-dispatch-propagation", "project-dispatch-propagation"

    async def create_run(run_id: str):
        return await runs.create(ExecutionRun(
            id=run_id, organization_id=organization_id, project_id=project_id,
            task_id=f"task-{run_id}", requester_issuer="https://identity.example.test/",
            requester_subject="owner", profile_id="python-tests",
            snapshot_sha256="b" * 64, arguments=(),
        ))

    async def gate(run_id: str, predecessors: list[str]):
        await database["execution_runs"].update_one(
            {"_id": run_id, "organization_id": organization_id},
            {"$set": {"dispatch_gate": {
                "group_id": "dispatch-propagation",
                "depends_on_run_ids": predecessors,
                "state": "blocked",
            }}},
        )

    async def complete(run_id: str, worker_id: str, outcome: ExecutionRunStatus):
        claimed = await runs.claim_next(worker_id=worker_id, lease_seconds=30)
        assert claimed is not None and claimed.id == run_id
        await runs.mark_running(
            organization_id=organization_id, run_id=run_id,
            worker_id=worker_id, lease_token=claimed.lease_token,
        )
        await runs.mark_collecting(
            organization_id=organization_id, run_id=run_id,
            worker_id=worker_id, lease_token=claimed.lease_token,
        )
        return await runs.finish(
            organization_id=organization_id, run_id=run_id,
            worker_id=worker_id, lease_token=claimed.lease_token,
            outcome=outcome,
        )

    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await database["projects"].insert_one({
            "organization_id": organization_id,
            "project_id": project_id,
            "status": "active",
        })
        await audit.initialize()
        await runs.initialize()
        for run_id in (
            "success-predecessor", "success-dependent",
            "failure-predecessor", "failure-dependent", "failure-grandchild",
        ):
            await create_run(run_id)
        await gate("success-dependent", ["success-predecessor"])
        await gate("failure-dependent", ["failure-predecessor"])
        await gate("failure-grandchild", ["failure-dependent"])

        completed = await complete(
            "success-predecessor", "dispatch-success-worker",
            ExecutionRunStatus.COMPLETED,
        )
        assert completed.status is ExecutionRunStatus.COMPLETED
        released = await database["execution_runs"].find_one({"_id": "success-dependent"})
        assert released["status"] == ExecutionRunStatus.QUEUED.value
        assert released["dispatch_gate"]["state"] == "ready"
        release_event = await database["execution_run_events"].find_one({
            "run_id": "success-dependent",
            "type": "execution.dispatch_gate.released",
        })
        assert release_event is not None
        await complete(
            "success-dependent", "dispatch-dependent-worker",
            ExecutionRunStatus.COMPLETED,
        )

        failed = await complete(
            "failure-predecessor", "dispatch-failure-worker",
            ExecutionRunStatus.FAILED,
        )
        assert failed.status is ExecutionRunStatus.FAILED
        dependent = await database["execution_runs"].find_one({"_id": "failure-dependent"})
        grandchild = await database["execution_runs"].find_one({"_id": "failure-grandchild"})
        assert dependent["status"] == ExecutionRunStatus.CANCELLED.value
        assert dependent["dispatch_gate"]["state"] == "failed"
        assert dependent["cancel_requested"] is True
        assert grandchild["status"] == ExecutionRunStatus.CANCELLED.value
        assert grandchild["dispatch_gate"]["state"] == "failed"
        assert grandchild["cancel_requested"] is True
        assert await runs.claim_next(
            worker_id="dispatch-no-failed-descendants", lease_seconds=30,
        ) is None
        blocked_events = await database["execution_run_events"].count_documents({
            "type": "execution.dependency_blocked",
            "run_id": {"$in": ["failure-dependent", "failure-grandchild"]},
        })
        assert blocked_events == 2
    finally:
        await client.drop_database(database_name)
        await client.close()
