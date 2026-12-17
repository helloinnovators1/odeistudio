"""Replica-set acceptance tests for NEXUS durable queue concurrency and recovery."""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient, ReturnDocument

from odei_api.services.conversation_store import MongoConversationStore


@pytest.mark.asyncio
async def test_nexus_queue_claim_is_single_owner_and_expired_lease_recovers_without_duplicate_turn():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_nexus_queue_test_{uuid4().hex}"
    database = client[database_name]
    queue = database["nexus_agent_queue"]
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await queue.create_index(
            [
                ("organization_id", 1), ("project_id", 1),
                ("owner_issuer", 1), ("owner_subject", 1),
                ("idempotency_key", 1),
            ],
            unique=True,
        )
        now = datetime.now(timezone.utc)
        scope = {
            "organization_id": "org-integration",
            "project_id": "project-integration",
            "conversation_id": "conversation-integration",
            "owner_issuer": "https://identity.example.test/",
            "owner_subject": "integration-user",
        }
        queue_id = uuid4().hex
        await queue.insert_one({
            **scope,
            "queue_id": queue_id,
            "idempotency_key": uuid4().hex,
            "content": "Continue the approved task.",
            "behavior": "queue",
            "status": "pending",
            "attempts": 0,
            "version": 0,
            "created_at": now,
            "updated_at": now,
            "lease_expires_at": None,
            "worker_id": None,
        })

        async def claim(worker_id: str):
            claim_time = datetime.now(timezone.utc)
            return await queue.find_one_and_update(
                {
                    **scope,
                    "$or": [
                        {"status": "pending"},
                        {"status": "claimed", "lease_expires_at": {"$lte": claim_time}},
                    ],
                },
                {
                    "$set": {
                        "status": "claimed",
                        "worker_id": worker_id,
                        "claimed_at": claim_time,
                        "lease_expires_at": claim_time + timedelta(seconds=30),
                        "updated_at": claim_time,
                    },
                    "$inc": {"attempts": 1},
                },
                return_document=ReturnDocument.AFTER,
            )

        concurrent = await asyncio.gather(*(claim(f"worker-{index}") for index in range(24)))
        winners = [item for item in concurrent if item is not None]
        assert len(winners) == 1
        first_claim = winners[0]
        assert first_claim["status"] == "claimed"
        assert first_claim["attempts"] == 1

        # Simulate process death after claim; the lease expiry permits a new worker.
        await queue.update_one(
            {"queue_id": queue_id, "status": "claimed", "worker_id": first_claim["worker_id"]},
            {"$set": {"lease_expires_at": datetime.now(timezone.utc) - timedelta(seconds=1)}},
        )
        recovered = await claim("recovery-worker")
        assert recovered is not None
        assert recovered["queue_id"] == queue_id
        assert recovered["worker_id"] == "recovery-worker"
        assert recovered["attempts"] == 2

        await database["projects"].insert_one({
            "organization_id": scope["organization_id"],
            "project_id": scope["project_id"],
            "status": "active",
        })
        conversations = MongoConversationStore(
            database["nexus_conversations"], client, database["projects"],
        )
        await conversations.initialize()
        conversation = await conversations.create(
            organization_id=scope["organization_id"],
            project_id=scope["project_id"],
            owner_issuer=scope["owner_issuer"],
            owner_subject=scope["owner_subject"],
            title="Queue recovery",
            conversation_id=scope["conversation_id"],
        )
        first_append = await conversations.append(
            organization_id=scope["organization_id"],
            project_id=scope["project_id"],
            owner_issuer=scope["owner_issuer"],
            owner_subject=scope["owner_subject"],
            conversation_id=conversation["conversation_id"],
            role="user",
            content=recovered["content"],
            mode="agent",
            source_id=queue_id,
            expected_version=0,
        )
        assert first_append is not None
        duplicate_append = await conversations.append(
            organization_id=scope["organization_id"],
            project_id=scope["project_id"],
            owner_issuer=scope["owner_issuer"],
            owner_subject=scope["owner_subject"],
            conversation_id=conversation["conversation_id"],
            role="user",
            content=recovered["content"],
            mode="agent",
            source_id=queue_id,
            expected_version=1,
        )
        assert duplicate_append is None

        completed = await queue.update_one(
            {"queue_id": queue_id, "status": "claimed", "worker_id": "recovery-worker"},
            {
                "$set": {
                    "status": "completed",
                    "worker_id": None,
                    "lease_expires_at": None,
                    "updated_at": datetime.now(timezone.utc),
                },
                "$inc": {"version": 1},
            },
        )
        assert completed.modified_count == 1
        saved = await conversations.get_for_owner(
            organization_id=scope["organization_id"],
            project_id=scope["project_id"],
            owner_issuer=scope["owner_issuer"],
            owner_subject=scope["owner_subject"],
            conversation_id=scope["conversation_id"],
        )
        assert saved is not None
        assert len([item for item in saved["messages"] if item.get("source_id") == queue_id]) == 1
    finally:
        await client.drop_database(database_name)
        await client.close()


@pytest.mark.asyncio
async def test_nexus_queue_claim_and_cancel_are_mutually_exclusive():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_nexus_queue_race_{uuid4().hex}"
    collection = client[database_name]["nexus_agent_queue"]
    try:
        await client.admin.command("hello")
        now = datetime.now(timezone.utc)
        queue_id = uuid4().hex
        scope = {
            "queue_id": queue_id,
            "organization_id": "org-race",
            "project_id": "project-race",
            "conversation_id": "conversation-race",
            "owner_issuer": "https://identity.example.test/",
            "owner_subject": "race-user",
        }
        await collection.insert_one({
            **scope, "behavior": "queue", "status": "pending",
            "attempts": 0, "version": 0, "created_at": now,
            "updated_at": now, "lease_expires_at": None,
        })

        async def claim():
            return await collection.find_one_and_update(
                {**scope, "status": "pending"},
                {"$set": {"status": "claimed", "worker_id": "worker-a"}},
                return_document=ReturnDocument.AFTER,
            )

        async def cancel():
            return await collection.find_one_and_update(
                {**scope, "status": "pending"},
                {"$set": {"status": "cancelled", "worker_id": None}},
                return_document=ReturnDocument.AFTER,
            )

        claimed, cancelled = await asyncio.gather(claim(), cancel())
        assert (claimed is None) != (cancelled is None)
        stored = await collection.find_one({"queue_id": queue_id})
        assert stored["status"] in {"claimed", "cancelled"}
    finally:
        await client.drop_database(database_name)
        await client.close()
