"""Real MongoDB replica-set tests for shared training-worker leases."""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient

from odei_api.services.model_training_leases import (
    MongoTrainingLeaseStore,
    TrainingLeaseError,
)


@pytest.mark.asyncio
async def test_shared_training_leases_are_atomic_durable_and_fenced():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_training_lease_integration_{uuid4().hex}"
    database = client[database_name]
    store = MongoTrainingLeaseStore(database["worker_leases"])
    now = datetime.now(timezone.utc)
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await store.initialize()

        first = await store.claim(job_id="job-1", owner_id="worker-a", ttl_seconds=30, now=now)
        assert first.fencing_token == 1
        await store.assert_current(first, now=now)

        with pytest.raises(TrainingLeaseError):
            await store.claim(job_id="job-1", owner_id="worker-b", now=now)

        renewed = await store.renew(first, ttl_seconds=45, now=now + timedelta(seconds=1))
        assert renewed.fencing_token == first.fencing_token
        await store.release(renewed, now=now + timedelta(seconds=2))

        second = await store.claim(
            job_id="job-1", owner_id="worker-b", ttl_seconds=30,
            now=now + timedelta(seconds=3),
        )
        assert second.fencing_token == first.fencing_token + 1
        with pytest.raises(TrainingLeaseError):
            await store.assert_current(first, now=now + timedelta(seconds=4))
        await store.assert_current(second, now=now + timedelta(seconds=4))

        third = await store.claim(
            job_id="job-2", owner_id="worker-c", ttl_seconds=2, now=now,
        )
        reclaimed = await store.claim(
            job_id="job-2", owner_id="worker-d", ttl_seconds=30,
            now=now + timedelta(seconds=3),
        )
        assert reclaimed.fencing_token == third.fencing_token + 1
    finally:
        await client.drop_database(database_name)
        await client.close()
