from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from odei_api.services.project_deletion_jobs import (
    PROJECT_DELETION_PHASES,
    MongoProjectDeletionJobStore,
    ProjectDeletionJobConflict,
)


def _store():
    collection = MagicMock()
    collection.create_index = AsyncMock()
    collection.find_one = AsyncMock()
    collection.find_one_and_update = AsyncMock()
    collection.update_one = AsyncMock(return_value=SimpleNamespace(modified_count=1))
    return MongoProjectDeletionJobStore(
        collection, MagicMock(), MagicMock(), MagicMock(),
    ), collection


@pytest.mark.asyncio
async def test_job_store_initializes_unique_tenant_project_and_idempotency_indexes():
    store, collection = _store()

    await store.initialize()

    assert collection.create_index.await_count == 3
    indexes = [call.args[0] for call in collection.create_index.await_args_list]
    assert [("organization_id", 1), ("project_id", 1)] in indexes
    assert [("organization_id", 1), ("idempotency_key", 1)] in indexes


@pytest.mark.asyncio
async def test_claim_next_assigns_a_fenced_lease_and_increments_attempts():
    store, collection = _store()
    collection.find_one_and_update.return_value = {
        "_id": "job-1", "status": "running", "lease_owner": "worker-a",
        "lease_token": "opaque-token", "attempts": 1,
    }

    job = await store.claim_next(worker_id="worker-a", lease_seconds=45)

    assert job["lease_token"] == "opaque-token"
    query = collection.find_one_and_update.await_args.args[0]
    assert query["$or"][0] == {"status": "queued"}
    update = collection.find_one_and_update.await_args.args[1]
    assert update["$inc"] == {"attempts": 1, "version": 1}
    assert update["$set"]["lease_owner"] == "worker-a"


@pytest.mark.asyncio
async def test_advance_requires_the_exact_next_phase_and_live_worker_lease():
    store, collection = _store()
    collection.find_one_and_update.return_value = {"phase": "drain_parallel_jobs"}

    updated = await store.advance(
        job_id="job-1", organization_id="org", project_id="project",
        worker_id="worker-a", lease_token="opaque-token",
        expected_phase="drain_execution_runs",
        next_phase="drain_parallel_jobs", phase_cursor={"last_id": "run-9"},
        phase_receipt={
            "organization_id": "org", "project_id": "project", "job_id": "job-1",
            "phase": "drain_execution_runs", "complete": True, "active_remaining": 0,
        },
    )

    assert updated["phase"] == "drain_parallel_jobs"
    query = collection.find_one_and_update.await_args.args[0]
    assert query["lease_token"] == "opaque-token"
    assert query["lease_expires_at"]["$gt"] is not None
    assert collection.find_one_and_update.await_args.args[1]["$set"]["phase_cursor"] == {
        "last_id": "run-9",
    }


@pytest.mark.asyncio
async def test_advance_rejects_skipped_or_reversed_phases():
    store, collection = _store()

    with pytest.raises(ValueError):
        await store.advance(
            job_id="job-1", organization_id="org", project_id="project",
            worker_id="worker-a", lease_token="opaque-token",
            expected_phase=PROJECT_DELETION_PHASES[0],
            next_phase=PROJECT_DELETION_PHASES[2],
            phase_receipt={
                "organization_id": "org", "project_id": "project", "job_id": "job-1",
                "phase": PROJECT_DELETION_PHASES[0], "complete": True,
                "active_remaining": 0,
            },
        )

    collection.find_one_and_update.assert_not_awaited()


@pytest.mark.asyncio
async def test_advance_rejects_a_stale_or_replaced_worker_lease():
    store, collection = _store()
    collection.find_one_and_update.return_value = None

    with pytest.raises(ProjectDeletionJobConflict):
        await store.advance(
            job_id="job-1", organization_id="org", project_id="project",
            worker_id="worker-a", lease_token="old-token",
            expected_phase="drain_execution_runs",
            next_phase="drain_parallel_jobs",
            phase_receipt={
                "organization_id": "org", "project_id": "project", "job_id": "job-1",
                "phase": "drain_execution_runs", "complete": True, "active_remaining": 0,
            },
        )


@pytest.mark.asyncio
async def test_completion_is_only_possible_after_reconciliation_phase():
    store, collection = _store()

    completed = await store.complete(
        job_id="job-1", organization_id="org", project_id="project",
        worker_id="worker-a", lease_token="opaque-token",
        reconciliation_receipt={
            "remaining_resources": 0, "audit_receipt": "receipt-1",
            "project_record_deleted": True,
        },
    )

    assert completed is True
    query = collection.update_one.await_args.args[0]
    assert query["phase"] == "finalize"
    assert query["lease_token"] == "opaque-token"
    update = collection.update_one.await_args.args[1]
    assert update["$set"]["status"] == "completed"
    assert update["$set"]["reconciliation_receipt"]["remaining_resources"] == 0


@pytest.mark.asyncio
async def test_completion_rejects_incomplete_reconciliation_receipt():
    store, collection = _store()

    with pytest.raises(ValueError):
        await store.complete(
            job_id="job-1", organization_id="org", project_id="project",
            worker_id="worker-a", lease_token="opaque-token",
            reconciliation_receipt={"remaining_resources": 2, "audit_receipt": "receipt-1"},
        )

    collection.update_one.assert_not_awaited()


@pytest.mark.asyncio
async def test_retry_releases_lease_without_discarding_phase_checkpoint():
    store, collection = _store()

    assert await store.retry(
        job_id="job-1", organization_id="org", project_id="project",
        worker_id="worker-a", lease_token="opaque-token",
        error_code="COMPANION_ACK_PENDING",
    )

    query, update = collection.update_one.await_args.args
    assert query["lease_token"] == "opaque-token"
    assert update["$set"]["status"] == "queued"
    assert update["$set"]["lease_token"] is None
    assert "$unset" not in update


@pytest.mark.asyncio
async def test_completion_rejects_receipt_without_audit_evidence():
    store, collection = _store()

    with pytest.raises(ValueError):
        await store.complete(
            job_id="job-1", organization_id="org", project_id="project",
            worker_id="worker-a", lease_token="opaque-token",
            reconciliation_receipt={"remaining_resources": 0},
        )

    collection.update_one.assert_not_awaited()


@pytest.mark.asyncio
async def test_request_rejects_audit_event_not_bound_to_owner_and_project():
    store, collection = _store()
    store._projects.find_one = AsyncMock()
    collection.find_one.return_value = None

    with pytest.raises(ValueError):
        await store.request_in_transaction(
            organization_id="org", project_id="project",
            owner_issuer="https://identity.example", owner_subject="owner-1",
            idempotency_key="request-key-123",
            audit_event={
                "organization_id": "another-org",
                "actor_issuer": "https://identity.example",
                "actor_subject": "owner-1",
                "action": "project.deletion.request",
                "target_type": "project",
                "target_id": "project",
                "outcome": "success",
            },
            session=object(),
        )

    collection.find_one.assert_awaited_once()
    store._projects.find_one.assert_not_awaited()


@pytest.mark.asyncio
async def test_request_atomically_tombstones_project_persists_job_and_audit():
    store, collection = _store()
    projects = store._projects
    audit = store._audit
    projects.find_one = AsyncMock(return_value={
        "organization_id": "org", "project_id": "project",
        "owner_issuer": "https://identity.example",
        "owner_subject": "owner-1", "status": "active",
    })
    projects.update_one = AsyncMock(return_value=SimpleNamespace(matched_count=1))
    collection.find_one.return_value = None
    collection.insert_one = AsyncMock()
    audit.append = AsyncMock()
    session = object()
    audit_event = {
        "organization_id": "org",
        "actor_issuer": "https://identity.example",
        "actor_subject": "owner-1",
        "action": "project.deletion.request",
        "target_type": "project",
        "target_id": "project",
        "outcome": "success",
        "request_id": "request-123",
    }

    job = await store.request_in_transaction(
        organization_id="org", project_id="project",
        owner_issuer="https://identity.example", owner_subject="owner-1",
        idempotency_key="request-key-123", audit_event=audit_event,
        session=session,
    )

    assert job["status"] == "queued"
    assert job["phase"] == PROJECT_DELETION_PHASES[0]
    projects.update_one.assert_awaited_once()
    assert projects.update_one.await_args.kwargs["session"] is session
    collection.insert_one.assert_awaited_once()
    assert collection.insert_one.await_args.kwargs["session"] is session
    audit.append.assert_awaited_once()
    assert audit.append.await_args.kwargs["session"] is session


@pytest.mark.asyncio
async def test_request_is_idempotent_for_same_key_and_rejects_different_key():
    store, collection = _store()
    store._projects.find_one = AsyncMock()
    existing = {
        "_id": "job-1", "idempotency_key": "request-key-123",
        "requested_by_issuer": "https://identity.example",
        "requested_by_subject": "owner-1",
    }
    collection.find_one.return_value = existing

    result = await store.request_in_transaction(
        organization_id="org", project_id="project",
        owner_issuer="https://identity.example", owner_subject="owner-1",
        idempotency_key="request-key-123",
        audit_event={}, session=object(),
    )

    assert result is existing
    store._projects.find_one.assert_not_awaited()

    with pytest.raises(ProjectDeletionJobConflict):
        await store.request_in_transaction(
            organization_id="org", project_id="project",
            owner_issuer="https://identity.example", owner_subject="owner-1",
            idempotency_key="different-key-456",
            audit_event={}, session=object(),
        )


def test_project_deletion_phases_cover_all_project_owned_data_classes():
    assert PROJECT_DELETION_PHASES == (
        "drain_execution_runs",
        "drain_parallel_jobs",
        "await_companion_barrier",
        "cleanup_snapshots",
        "cleanup_execution_artifacts",
        "cleanup_parallel_jobs",
        "cleanup_execution_runs",
        "cleanup_repository_index",
        "cleanup_merge_approvals",
        "cleanup_patch_proposals",
        "cleanup_conversations",
        "cleanup_tasks",
        "cleanup_repository_binding",
        "cleanup_project_memberships",
        "reconcile_resources",
        "cleanup_project_record",
        "finalize",
    )


@pytest.mark.asyncio
async def test_advance_requires_signed_companion_barrier_evidence():
    store, collection = _store()

    with pytest.raises(ValueError, match="verified companion"):
        await store.advance(
            job_id="job-1", organization_id="org", project_id="project",
            worker_id="worker-a", lease_token="opaque-token",
            expected_phase="await_companion_barrier",
            next_phase="cleanup_snapshots",
            phase_receipt={
                "organization_id": "org", "project_id": "project", "job_id": "job-1",
                "phase": "await_companion_barrier", "complete": True,
                "receipt_id": "receipt-1", "workspace_id": "workspace-1",
                "root_key_sha256": "a" * 64,
            },
        )

    collection.find_one_and_update.assert_not_awaited()


@pytest.mark.asyncio
async def test_advance_rejects_cleanup_receipt_with_remaining_resources():
    store, collection = _store()

    with pytest.raises(ValueError, match="not complete"):
        await store.advance(
            job_id="job-1", organization_id="org", project_id="project",
            worker_id="worker-a", lease_token="opaque-token",
            expected_phase="cleanup_conversations",
            next_phase="cleanup_tasks",
            phase_receipt={
                "organization_id": "org", "project_id": "project", "job_id": "job-1",
                "phase": "cleanup_conversations", "complete": True,
                "remaining_resources": 3,
            },
        )

    collection.find_one_and_update.assert_not_awaited()
