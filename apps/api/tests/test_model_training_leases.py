# isort: skip_file  # This focused lease test preserves explicit dependency grouping.
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from pymongo.errors import DuplicateKeyError

from odei_api.services.model_training_leases import (
    MongoTrainingLeaseStore,
    TrainingLease,
    TrainingLeaseError,
)


NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


@pytest.mark.asyncio
async def test_claim_uses_atomic_expiry_filter_and_monotonic_pipeline():
    collection = MagicMock()
    collection.create_index = AsyncMock()
    collection.find_one_and_update = AsyncMock(return_value={
        "job_id": "job-1", "owner_id": "worker-a", "fencing_token": 8,
        "expires_at": NOW + timedelta(seconds=60),
    })
    store = MongoTrainingLeaseStore(collection)
    lease = await store.claim(job_id="job-1", owner_id="worker-a", now=NOW)
    assert lease.fencing_token == 8
    args = collection.find_one_and_update.await_args
    assert args.kwargs["upsert"] is True
    assert args.args[0]["$or"][0]["expires_at"]["$lte"] == NOW
    assert args.args[1][0]["$set"]["fencing_token"]["$add"][1] == 1


@pytest.mark.asyncio
async def test_active_lease_conflict_is_reported():
    collection = MagicMock()
    collection.find_one_and_update = AsyncMock(side_effect=DuplicateKeyError("active"))
    store = MongoTrainingLeaseStore(collection)
    with pytest.raises(TrainingLeaseError, match="active"):
        await store.claim(job_id="job-1", owner_id="worker-b", now=NOW)


@pytest.mark.asyncio
async def test_renew_assert_and_release_are_fenced():
    collection = MagicMock()
    collection.update_one = AsyncMock(return_value=MagicMock(matched_count=1))
    collection.find_one = AsyncMock(return_value={"_id": "lease"})
    store = MongoTrainingLeaseStore(collection)
    lease = TrainingLease("job-1", "worker-a", 3, NOW + timedelta(seconds=30))
    renewed = await store.renew(lease, ttl_seconds=90, now=NOW)
    assert renewed.fencing_token == 3
    await store.assert_current(renewed, now=NOW)
    await store.release(renewed, now=NOW)
    assert collection.update_one.await_count == 2


@pytest.mark.asyncio
async def test_stale_lease_cannot_renew_or_release():
    collection = MagicMock()
    collection.update_one = AsyncMock(return_value=MagicMock(matched_count=0))
    store = MongoTrainingLeaseStore(collection)
    lease = TrainingLease("job-1", "worker-old", 2, NOW)
    with pytest.raises(TrainingLeaseError):
        await store.renew(lease, now=NOW)
    with pytest.raises(TrainingLeaseError):
        await store.release(lease, now=NOW)


@pytest.mark.asyncio
async def test_expired_lease_fails_assertion():
    collection = MagicMock()
    collection.find_one = AsyncMock(return_value=None)
    store = MongoTrainingLeaseStore(collection)
    lease = TrainingLease("job-1", "worker-a", 1, NOW)
    with pytest.raises(TrainingLeaseError):
        await store.assert_current(lease, now=NOW + timedelta(seconds=1))


@pytest.mark.asyncio
async def test_invalid_ttl_and_naive_time_rejected():
    store = MongoTrainingLeaseStore(MagicMock())
    with pytest.raises(TrainingLeaseError):
        await store.claim(job_id="job-1", owner_id="worker-a", ttl_seconds=0, now=NOW)
    with pytest.raises(TrainingLeaseError):
        await store.claim(job_id="job-1", owner_id="worker-a", now=datetime(2026, 1, 1))
