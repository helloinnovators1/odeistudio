"""Real MongoDB integration tests for immutable specialist snapshot binding."""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient
from pymongo.errors import PyMongoError

from odei_api.services.audit_store import MongoAuditEventStore
from odei_api.services.execution_runs import ExecutionRunStatus, MongoExecutionRunStore
from odei_api.services.mcp_grants import MongoMcpGrantStore
from odei_api.services.nexus_specialist_agents import (
    MongoSpecialistAgentStore,
    SpecialistAgentError,
)
from odei_api.services.repository_index_store import MongoRepositoryIndexStore
from odei_api.services.tasks import identity_owner_key


@pytest.mark.asyncio
async def test_specialist_spawn_pins_snapshot_and_rejects_stale_index_transactionally():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_specialist_snapshot_test_{uuid4().hex}"
    database = client[database_name]
    organization_id = "org-specialist-integration"
    project_id = f"project-{uuid4().hex}"
    task_id = f"task-{uuid4().hex}"
    owner_issuer = "https://identity.example.test/"
    owner_subject = "specialist-owner"
    owner_id = identity_owner_key(owner_issuer, owner_subject)
    snapshot_id = f"snapshot-{uuid4().hex}"
    snapshot_sha256 = "a" * 64
    index_revision_id = f"revision-{uuid4().hex}"
    now = datetime.now(timezone.utc)
    audit = MongoAuditEventStore(database["audit_events"])
    store = MongoSpecialistAgentStore(
        consents=database["nexus_specialist_consents"],
        agents=database["nexus_specialist_agents"],
        events=database["nexus_specialist_agent_events"],
        tasks=database["tasks"],
        projects=database["projects"],
        snapshots=database["workspace_snapshots"],
        index_state=database["repository_index_state"],
        client=client,
        audit_store=audit,
    )

    def audit_event(action: str) -> dict:
        return {
            "organization_id": organization_id,
            "actor_issuer": owner_issuer,
            "actor_subject": owner_subject,
            "action": action,
            "target_type": "project",
            "target_id": project_id,
            "outcome": "success",
            "request_id": f"request-{uuid4().hex}",
            "metadata": {},
        }

    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await audit.initialize()
        await store.initialize()
        await database["projects"].insert_one({
            "organization_id": organization_id,
            "project_id": project_id,
            "status": "active",
            "owner_issuer": owner_issuer,
            "owner_subject": owner_subject,
        })
        await database["tasks"].insert_one({
            "_id": task_id,
            "organization_id": organization_id,
            "project_id": project_id,
            "owner_id": owner_id,
            "status": "approved",
            "version": 4,
        })
        await database["workspace_snapshots"].insert_one({
            "_id": snapshot_id,
            "organization_id": organization_id,
            "project_id": project_id,
            "task_id": task_id,
            "state": "available",
            "sha256": snapshot_sha256,
            "created_at": now,
            "expires_at": now + timedelta(days=1),
        })
        await database["repository_index_state"].insert_one({
            "organization_id": organization_id,
            "project_id": project_id,
            "revision": 7,
            "revision_id": index_revision_id,
            "snapshot_id": snapshot_id,
            "snapshot_sha256": snapshot_sha256,
            "expires_at": now + timedelta(days=1),
        })

        consent = await store.grant_consent(
            organization_id=organization_id,
            project_id=project_id,
            task_id=task_id,
            expected_task_version=4,
            owner_issuer=owner_issuer,
            owner_subject=owner_subject,
            roles=("researcher",),
            child_limit=1,
            expires_at=now + timedelta(hours=1),
            audit_event=audit_event("nexus.specialist.consent.granted"),
        )

        await database["repository_index_state"].update_one(
            {"organization_id": organization_id, "project_id": project_id},
            {"$set": {"revision": 8}},
        )
        with pytest.raises(SpecialistAgentError, match="current, unexpired repository index"):
            await store.spawn(
                organization_id=organization_id,
                project_id=project_id,
                task_id=task_id,
                consent_id=consent["_id"],
                owner_issuer=owner_issuer,
                owner_subject=owner_subject,
                role="researcher",
                goal="Inspect the approved snapshot",
                snapshot_id=snapshot_id,
                snapshot_sha256=snapshot_sha256,
                index_revision=7,
                index_revision_id=index_revision_id,
                audit_event=audit_event("nexus.specialist.spawned"),
            )
        unchanged_consent = await database["nexus_specialist_consents"].find_one(
            {"_id": consent["_id"]},
        )
        assert unchanged_consent["children_spawned"] == 0
        assert await database["nexus_specialist_agents"].count_documents({}) == 0

        await database["repository_index_state"].update_one(
            {"organization_id": organization_id, "project_id": project_id},
            {"$set": {"revision": 7}},
        )
        child = await store.spawn(
            organization_id=organization_id,
            project_id=project_id,
            task_id=task_id,
            consent_id=consent["_id"],
            owner_issuer=owner_issuer,
            owner_subject=owner_subject,
            role="researcher",
            goal="Inspect the approved snapshot",
            snapshot_id=snapshot_id,
            snapshot_sha256=snapshot_sha256,
            index_revision=7,
            index_revision_id=index_revision_id,
            audit_event=audit_event("nexus.specialist.spawned"),
        )
        assert child["status"] == "queued"
        assert child["snapshot_id"] == snapshot_id
        assert child["snapshot_sha256"] == snapshot_sha256
        assert child["index_revision"] == 7
        assert child["index_revision_id"] == index_revision_id
        assert child["local_model_storage_consent"] is False

        claim_results = await asyncio.gather(
            store.claim_next(
                worker_id="specialist-worker-a",
                allowed_roles=("researcher",),
                require_pinned_context=True,
            ),
            store.claim_next(
                worker_id="specialist-worker-b",
                allowed_roles=("researcher",),
                require_pinned_context=True,
            ),
            return_exceptions=True,
        )
        claims = [item for item in claim_results if isinstance(item, dict)]
        assert len(claims) == 1, "a child lease must be owned by exactly one concurrent worker"
        assert all(
            item is None or isinstance(item, (dict, PyMongoError))
            for item in claim_results
        )
        claimed = claims[0]
        claimed_worker_id = claimed["worker_id"]
        checkpoint = {
            "phase": "context_validation",
            "snapshot_id": snapshot_id,
            "snapshot_sha256": snapshot_sha256,
            "index_revision": 7,
        }
        saved_checkpoint = await store.save_checkpoint(
            organization_id=organization_id,
            child_id=child["child_id"],
            worker_id=claimed_worker_id,
            lease_token=claimed["lease_token"],
            expected_version=claimed["version"],
            checkpoint=checkpoint,
        )
        assert saved_checkpoint["checkpoint_sha256"]
        await database["nexus_specialist_agents"].update_one(
            {"child_id": child["child_id"]},
            {"$set": {"lease_expires_at": now - timedelta(seconds=1)}},
        )
        recovered = await store.claim_next(
            worker_id="specialist-worker-recovery",
            allowed_roles=("researcher",),
            require_pinned_context=True,
        )
        assert recovered is not None
        assert recovered["checkpoint"] == checkpoint
        assert recovered["checkpoint_sha256"] == saved_checkpoint["checkpoint_sha256"]
        claimed = recovered
        claimed_worker_id = recovered["worker_id"]
        await database["projects"].update_one(
            {"organization_id": organization_id, "project_id": project_id},
            {"$set": {"owner_subject": "replacement-owner"}},
        )
        with pytest.raises(SpecialistAgentError, match="current-owner consent"):
            await store.heartbeat(
                organization_id=organization_id,
                child_id=child["child_id"],
                worker_id=claimed_worker_id,
                lease_token=claimed["lease_token"],
                expected_version=claimed["version"],
            )
        await database["nexus_specialist_agents"].update_one(
            {"child_id": child["child_id"]},
            {"$set": {"lease_expires_at": now - timedelta(seconds=1)}},
        )
        assert await store.claim_next(
            worker_id="specialist-worker-b",
            allowed_roles=("researcher",),
            require_pinned_context=True,
        ) is None
        await database["projects"].update_one(
            {"organization_id": organization_id, "project_id": project_id},
            {"$set": {"owner_subject": owner_subject}},
        )

        revoked = await store.revoke_consent(
            organization_id=organization_id,
            project_id=project_id,
            task_id=task_id,
            consent_id=consent["_id"],
            owner_issuer=owner_issuer,
            owner_subject=owner_subject,
            audit_event=audit_event("nexus.specialist.consent.revoked"),
        )
        assert revoked["status"] == "revoked"
        joined = await store.join(
            organization_id=organization_id,
            project_id=project_id,
            task_id=task_id,
        )
        assert len(joined) == 1
        assert joined[0]["status"] == "cancelled"
        assert joined[0]["snapshot_id"] == snapshot_id
        lifecycle_events = [event["event"] for event in joined[0]["events"]]
        assert "specialist.lease.claimed" in lifecycle_events
        assert "specialist.checkpoint.saved" in lifecycle_events
        assert "specialist.cancelled" in lifecycle_events
        assert len(joined[0]["events"]) <= 40
        assert await database["audit_events"].count_documents({
            "target_id": project_id,
            "action": "nexus.specialist.spawned",
        }) == 1
    finally:
        await client.drop_database(database_name)
        await client.close()


@pytest.mark.asyncio
async def test_pinned_index_revision_remains_readable_after_active_pointer_refresh():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_pinned_index_test_{uuid4().hex}"
    database = client[database_name]
    store = MongoRepositoryIndexStore(database)
    organization_id = "org-pinned-index"
    project_id = f"project-{uuid4().hex}"
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(hours=1)
    old_revision = {
        "organization_id": organization_id,
        "project_id": project_id,
        "revision": 7,
        "revision_id": f"revision-{uuid4().hex}",
        "snapshot_id": f"snapshot-{uuid4().hex}",
        "snapshot_sha256": "a" * 64,
        "indexed_at": now,
        "expires_at": expires_at,
        "file_count": 1,
        "chunk_count": 1,
    }
    binding = {
        "organization_id": organization_id,
        "project_id": project_id,
        "revision": old_revision["revision"],
        "revision_id": old_revision["revision_id"],
        "snapshot_id": old_revision["snapshot_id"],
        "snapshot_sha256": old_revision["snapshot_sha256"],
    }

    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await store.initialize()
        await database["repository_index_state"].insert_one(dict(old_revision))
        legacy_document_binding = {
            key: value for key, value in binding.items()
            if key != "snapshot_sha256"
        }
        await database["repository_index_files"].insert_one({
            **legacy_document_binding, "path": "src/main.py", "sha256": "b" * 64,
            "expires_at": expires_at,
        })
        await database["repository_index_chunks"].insert_one({
            **legacy_document_binding, "path": "src/main.py", "chunk_index": 0,
            "line_start": 1, "text": "immutable pinned source",
            "expires_at": expires_at,
        })

        # The active record is the only manifest on pre-migration installations.
        # A pinned read backfills it into the immutable revision collection.
        assert await store.get_pinned_file_hashes(**binding) == {"src/main.py": "b" * 64}
        assert (await store.get_pinned_chunks(**binding))[0]["text"] == "immutable pinned source"

        await database["repository_index_state"].update_one(
            {"organization_id": organization_id, "project_id": project_id},
            {"$set": {
                "revision": 8,
                "revision_id": f"revision-{uuid4().hex}",
                "snapshot_id": f"snapshot-{uuid4().hex}",
                "snapshot_sha256": "c" * 64,
            }},
        )

        # The old immutable revision remains available even though the active
        # pointer now names revision 8.
        assert await store.get_pinned_file_hashes(**binding) == {"src/main.py": "b" * 64}
        assert (await store.get_pinned_chunks(**binding))[0]["text"] == "immutable pinned source"
    finally:
        await client.drop_database(database_name)
        await client.close()


@pytest.mark.asyncio
async def test_test_engineer_binds_only_an_existing_owner_approved_run_idempotently():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_spec_exec_{uuid4().hex}"
    database = client[database_name]
    organization_id = "org-specialist-binding"
    project_id = f"project-{uuid4().hex}"
    task_id = f"task-{uuid4().hex}"
    owner_issuer = "https://identity.example.test/"
    owner_subject = "execution-owner"
    owner_id = identity_owner_key(owner_issuer, owner_subject)
    snapshot_id = f"snapshot-{uuid4().hex}"
    snapshot_sha256 = "b" * 64
    index_revision_id = f"revision-{uuid4().hex}"
    child_id = None
    run_id = f"run-{uuid4().hex}"
    now = datetime.now(timezone.utc)
    audit = MongoAuditEventStore(database["audit_events"])
    store = MongoSpecialistAgentStore(
        consents=database["nexus_specialist_consents"],
        agents=database["nexus_specialist_agents"],
        events=database["nexus_specialist_agent_events"],
        tasks=database["tasks"],
        projects=database["projects"],
        snapshots=database["workspace_snapshots"],
        index_state=database["repository_index_state"],
        client=client,
        audit_store=audit,
        execution_runs=database["execution_runs"],
        execution_run_events=database["execution_run_events"],
    )

    def audit_event(action: str) -> dict:
        return {
            "organization_id": organization_id,
            "actor_issuer": owner_issuer,
            "actor_subject": owner_subject,
            "action": action,
            "target_type": "project",
            "target_id": project_id,
            "outcome": "success",
            "request_id": f"request-{uuid4().hex}",
            "metadata": {},
        }

    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await audit.initialize()
        await store.initialize()
        await database["projects"].insert_one({
            "organization_id": organization_id, "project_id": project_id,
            "status": "active", "owner_issuer": owner_issuer,
            "owner_subject": owner_subject,
        })
        await database["tasks"].insert_one({
            "_id": task_id, "organization_id": organization_id,
            "project_id": project_id, "owner_id": owner_id,
            "status": "approved", "version": 2,
        })
        await database["workspace_snapshots"].insert_one({
            "_id": snapshot_id, "organization_id": organization_id,
            "project_id": project_id, "task_id": task_id,
            "state": "available", "sha256": snapshot_sha256,
            "created_at": now, "expires_at": now + timedelta(days=1),
        })
        await database["repository_index_state"].insert_one({
            "organization_id": organization_id, "project_id": project_id,
            "revision": 3, "revision_id": index_revision_id,
            "snapshot_id": snapshot_id, "snapshot_sha256": snapshot_sha256,
            "expires_at": now + timedelta(days=1),
        })
        consent = await store.grant_consent(
            organization_id=organization_id, project_id=project_id,
            task_id=task_id, expected_task_version=2,
            owner_issuer=owner_issuer, owner_subject=owner_subject,
            roles=("test_engineer",), child_limit=1,
            expires_at=now + timedelta(hours=1),
            audit_event=audit_event("nexus.specialist.consent.granted"),
        )
        child = await store.spawn(
            organization_id=organization_id, project_id=project_id,
            task_id=task_id, consent_id=consent["_id"],
            owner_issuer=owner_issuer, owner_subject=owner_subject,
            role="test_engineer", goal="Run the already-approved test plan step.",
            snapshot_id=snapshot_id, snapshot_sha256=snapshot_sha256,
            index_revision=3, index_revision_id=index_revision_id,
            model_id="test-runner",
            audit_event=audit_event("nexus.specialist.spawned"),
        )
        child_id = child["child_id"]
        await database["execution_runs"].insert_one({
            "_id": run_id, "organization_id": organization_id,
            "project_id": project_id, "task_id": task_id,
            "requester_issuer": owner_issuer, "requester_subject": owner_subject,
            "profile_id": "python-tests", "arguments": [],
            "snapshot_id": snapshot_id, "snapshot_sha256": snapshot_sha256,
            "plan_step_id": "tests-step", "idempotency_key": "tests-step-idempotency",
            "status": "queued", "version": 0, "attempts": 0,
            "max_attempts": 3, "available_at": now,
            "cancel_requested": False, "created_at": now, "updated_at": now,
        })
        # A specialist cannot invent an execution run or bind across task/owner scope.
        with pytest.raises(SpecialistAgentError, match="approved execution run was not found"):
            await store.bind_approved_execution_run(
                organization_id=organization_id, project_id=project_id,
                task_id=task_id, child_id=child_id,
                execution_run_id=f"missing-{uuid4().hex}",
                owner_issuer=owner_issuer, owner_subject=owner_subject,
                audit_event=audit_event("nexus.specialist.execution_bound"),
            )
        with pytest.raises(SpecialistAgentError, match="does not exist in this project"):
            await store.bind_approved_execution_run(
                organization_id=organization_id, project_id=project_id,
                task_id=f"other-{uuid4().hex}", child_id=child_id,
                execution_run_id=run_id,
                owner_issuer=owner_issuer, owner_subject=owner_subject,
                audit_event=audit_event("nexus.specialist.execution_bound"),
            )
        with pytest.raises(SpecialistAgentError, match="not eligible for owner execution binding"):
            await store.bind_approved_execution_run(
                organization_id=organization_id, project_id=project_id,
                task_id=task_id, child_id=child_id, execution_run_id=run_id,
                owner_issuer=owner_issuer, owner_subject="different-owner",
                audit_event=audit_event("nexus.specialist.execution_bound"),
            )

        wrong_snapshot_run_id = f"run-{uuid4().hex}"
        await database["execution_runs"].insert_one({
            "_id": wrong_snapshot_run_id, "organization_id": organization_id,
            "project_id": project_id, "task_id": task_id,
            "requester_issuer": owner_issuer, "requester_subject": owner_subject,
            "profile_id": "python-tests", "arguments": [],
            "snapshot_id": f"snapshot-{uuid4().hex}", "snapshot_sha256": "c" * 64,
            "plan_step_id": "wrong-snapshot-step", "idempotency_key": f"wrong-{uuid4().hex}",
            "status": "queued", "version": 0, "attempts": 0,
            "max_attempts": 3, "available_at": now,
            "cancel_requested": False, "created_at": now, "updated_at": now,
        })
        with pytest.raises(SpecialistAgentError, match="pinned task snapshot"):
            await store.bind_approved_execution_run(
                organization_id=organization_id, project_id=project_id,
                task_id=task_id, child_id=child_id,
                execution_run_id=wrong_snapshot_run_id,
                owner_issuer=owner_issuer, owner_subject=owner_subject,
                audit_event=audit_event("nexus.specialist.execution_bound"),
            )
        assert await database["execution_runs"].count_documents({
            "_id": wrong_snapshot_run_id, "specialist_agent_id": {"$exists": True},
        }) == 0
        unbound_child = await database["nexus_specialist_agents"].find_one({"child_id": child_id})
        assert unbound_child.get("execution_run_id") is None
        # The intentionally invalid queued fixture must not be visible to the
        # generic worker after its binding rejection; remove it before testing
        # the queue-isolation invariant for the real owner-approved run.
        await database["execution_runs"].delete_one({"_id": wrong_snapshot_run_id})

        bound = await store.bind_approved_execution_run(
            organization_id=organization_id, project_id=project_id,
            task_id=task_id, child_id=child_id, execution_run_id=run_id,
            owner_issuer=owner_issuer, owner_subject=owner_subject,
            audit_event=audit_event("nexus.specialist.execution_bound"),
        )
        assert bound["execution_run_id"] == run_id
        assert bound["version"] == child["version"] + 1
        stored_run = await database["execution_runs"].find_one({"_id": run_id})
        assert stored_run["specialist_agent_id"] == child_id
        assert stored_run["specialist_role"] == "test_engineer"
        assert stored_run["specialist_capabilities"] == [
            "build.run", "execution.run", "lint.run", "tests.run",
        ]
        retried = await store.bind_approved_execution_run(
            organization_id=organization_id, project_id=project_id,
            task_id=task_id, child_id=child_id, execution_run_id=run_id,
            owner_issuer=owner_issuer, owner_subject=owner_subject,
            audit_event=audit_event("nexus.specialist.execution_bound"),
        )
        assert retried["execution_run_id"] == run_id
        assert retried["version"] == bound["version"]
        assert await database["execution_run_events"].count_documents({
            "run_id": run_id, "type": "execution.specialist.bound",
        }) == 1
        runs = MongoExecutionRunStore(
            database["execution_runs"], database["execution_run_events"], client,
            projects=database["projects"],
        )
        await runs.initialize()
        assert await runs.claim_next(worker_id="generic-worker") is None
        await database["execution_runs"].update_one(
            {"_id": run_id}, {"$set": {"dispatch_gate": {
                "group_id": "specialist-gate", "depends_on_run_ids": ["run-predecessor"],
                "state": "blocked",
            }}},
        )
        assert await store.claim_next(
            worker_id="test-engineer-worker",
            allowed_roles=("test_engineer",),
            require_pinned_context=True,
            require_execution_binding=True,
        ) is None
        queued_child = await database["nexus_specialist_agents"].find_one({"child_id": child_id})
        assert queued_child["status"] == "queued" and queued_child["attempt"] == 0
        await database["execution_runs"].update_one(
            {"_id": run_id}, {"$set": {"dispatch_gate.state": "ready"}},
        )
        leased_child = await store.claim_next(
            worker_id="test-engineer-worker",
            allowed_roles=("test_engineer",),
            require_pinned_context=True,
            require_execution_binding=True,
        )
        assert leased_child is not None
        assert leased_child["child_id"] == child_id
        await database["execution_runs"].update_one(
            {"_id": run_id}, {"$set": {"dispatch_gate.state": "blocked"}},
        )
        assert await runs.claim_specialist_run(
            child=leased_child, worker_id="test-engineer-worker",
        ) is None
        await database["execution_runs"].update_one(
            {"_id": run_id}, {"$set": {"dispatch_gate.state": "ready"}},
        )
        leased_run = await runs.claim_specialist_run(
            child=leased_child, worker_id="test-engineer-worker",
        )
        assert leased_run is not None
        assert leased_run.status is ExecutionRunStatus.LEASED
        assert await runs.claim_next(worker_id="second-generic-worker") is None
        await store.revoke_consent(
            organization_id=organization_id, project_id=project_id,
            task_id=task_id, consent_id=consent["_id"],
            owner_issuer=owner_issuer, owner_subject=owner_subject,
            audit_event=audit_event("nexus.specialist.consent.revoked"),
        )
        revoked_child = await store.get(
            organization_id=organization_id, project_id=project_id,
            child_id=child_id,
        )
        cancel_requested_run = await runs.get(
            organization_id=organization_id, run_id=run_id,
        )
        assert revoked_child is not None and revoked_child["cancel_requested"] is True
        assert cancel_requested_run is not None and cancel_requested_run.cancel_requested is True
        cancelled_run = await runs.finish(
            organization_id=organization_id, run_id=run_id,
            worker_id="test-engineer-worker", lease_token=leased_run.lease_token,
            outcome=ExecutionRunStatus.CANCELLED,
        )
        assert cancelled_run.status is ExecutionRunStatus.CANCELLED
        await store.finish(
            organization_id=organization_id, child_id=child_id,
            worker_id="test-engineer-worker", lease_token=leased_child["lease_token"],
            expected_version=revoked_child["version"], outcome="cancelled",
            output_summary="Owner revoked specialist execution consent.",
        )
        final_child = await store.get(
            organization_id=organization_id, project_id=project_id,
            child_id=child_id,
        )
        assert final_child is not None and final_child["status"] == "cancelled"
        await database["tasks"].update_one(
            {"_id": task_id}, {"$set": {"specialist_children_spawned": 8}},
        )
        exhausted_consent = await store.grant_consent(
            organization_id=organization_id, project_id=project_id,
            task_id=task_id, expected_task_version=2,
            owner_issuer=owner_issuer, owner_subject=owner_subject,
            roles=("test_engineer",), child_limit=1,
            expires_at=now + timedelta(hours=1),
            audit_event=audit_event("nexus.specialist.consent.granted"),
        )
        with pytest.raises(SpecialistAgentError, match="eight-child"):
            await store.spawn(
                organization_id=organization_id, project_id=project_id,
                task_id=task_id, consent_id=exhausted_consent["_id"],
                owner_issuer=owner_issuer, owner_subject=owner_subject,
                role="test_engineer", goal="Attempt to exceed the task specialist budget.",
                snapshot_id=snapshot_id, snapshot_sha256=snapshot_sha256,
                index_revision=3, index_revision_id=index_revision_id,
                model_id="test-runner",
                audit_event=audit_event("nexus.specialist.spawned"),
            )
    finally:
        await client.drop_database(database_name)
        await client.close()


@pytest.mark.asyncio
async def test_mcp_grant_invocation_quota_is_atomic_under_concurrency():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_mcp_grant_quota_test_{uuid4().hex}"
    database = client[database_name]
    store = MongoMcpGrantStore(database["nexus_mcp_grants"])
    binding = {
        "organization_id": f"org-{uuid4().hex}",
        "project_id": f"project-{uuid4().hex}",
        "parent_task_id": f"task-{uuid4().hex}",
        "child_id": f"child-{uuid4().hex}",
        "actor_issuer": "https://identity.example.test/",
        "actor_subject": "nexus-specialist:quota-test",
        "server_id": "docs",
        "tool_name": "search_docs",
        "schema_sha256": "a" * 64,
    }
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await store.initialize()
        await store.grant(
            **binding,
            granted_by_issuer="https://identity.example.test/",
            granted_by_subject="quota-owner",
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
            max_calls=5,
        )
        results = await asyncio.gather(*(store.consume(**binding) for _ in range(25)))
        assert sum(results) == 5
        persisted = await database["nexus_mcp_grants"].find_one({
            "organization_id": binding["organization_id"],
            "project_id": binding["project_id"],
            "child_id": binding["child_id"],
        })
        assert persisted["calls_used"] == 5
        assert persisted["max_calls"] == 5
    finally:
        await client.drop_database(database_name)
        await client.close()
