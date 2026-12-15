"""Replica-set MongoDB integration tests for parent-run leases and recovery."""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient

from odei_api.services.nexus_parent_mcp_grants import MongoParentRunMcpGrantStore
from odei_api.services.nexus_parent_runs import (
    MongoNexusParentRunStore,
    ParentAgentRunError,
)


@pytest.mark.asyncio
async def test_parent_run_lease_expiry_is_fenced_and_reconciled_atomically():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_parent_run_lease_test_{uuid4().hex}"
    database = client[database_name]
    store = MongoNexusParentRunStore(database["nexus_parent_agent_runs"])
    args = {
        "organization_id": "org-parent-run-integration",
        "project_id": f"project-{uuid4().hex}",
        "task_id": f"task-{uuid4().hex}",
        "actor_issuer": "https://identity.example.test/",
        "actor_subject": "parent-run-owner",
    }
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await store.initialize()

        created = await store.create(
            **args, conversation_id=f"conversation-{uuid4().hex}",
        )
        started = await store.start(**args, run_id=created["run_id"])
        generation = started["lease_generation"]
        assert started["status"] == "running"

        renewed = await store.heartbeat(
            **args, run_id=created["run_id"], lease_generation=generation,
        )
        assert renewed["lease_expires_at"] > started["lease_expires_at"]

        expired_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        await database["nexus_parent_agent_runs"].update_one(
            {"run_id": created["run_id"]},
            {"$set": {"lease_expires_at": expired_at}},
        )
        candidates = await store.list_expired_leases(limit=10)
        assert [item["run_id"] for item in candidates] == [created["run_id"]]
        with pytest.raises(ParentAgentRunError):
            await store.finish(
                **args, run_id=created["run_id"], status="completed",
                lease_generation=generation,
            )

        # Two concurrent supervisors race to reconcile the same abandoned run.
        # The conditional update must allow exactly one to perform the transition.
        results = await asyncio.gather(
            store.reconcile_expired_lease(**args, run_id=created["run_id"]),
            store.reconcile_expired_lease(**args, run_id=created["run_id"]),
        )
        reconciled = [item for item in results if item is not None]
        assert len(reconciled) == 1
        assert reconciled[0]["status"] == "interrupted"
        assert await database["nexus_parent_agent_runs"].count_documents(
            {"run_id": created["run_id"], "status": "interrupted"},
        ) == 1
    finally:
        await client.drop_database(database_name)
        await client.close()


@pytest.mark.asyncio
async def test_parent_run_reconciles_pre_lease_records_after_bounded_grace():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_parent_run_legacy_test_{uuid4().hex}"
    database = client[database_name]
    store = MongoNexusParentRunStore(database["nexus_parent_agent_runs"])
    args = {
        "organization_id": "org-parent-run-integration",
        "project_id": f"project-{uuid4().hex}",
        "task_id": f"task-{uuid4().hex}",
        "actor_issuer": "https://identity.example.test/",
        "actor_subject": "parent-run-owner",
    }
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await store.initialize()
        created = await store.create(
            **args, conversation_id=f"conversation-{uuid4().hex}",
        )
        await store.start(**args, run_id=created["run_id"])
        await database["nexus_parent_agent_runs"].update_one(
            {"run_id": created["run_id"]},
            {
                "$set": {"started_at": datetime.now(timezone.utc) - timedelta(minutes=20)},
                "$unset": {"lease_expires_at": "", "lease_generation": ""},
            },
        )

        recovered = await store.reconcile_expired_lease(
            **args, run_id=created["run_id"],
        )
        assert recovered is not None
        assert recovered["status"] == "interrupted"
        assert recovered["expires_at"] > recovered["finished_at"]
    finally:
        await client.drop_database(database_name)
        await client.close()


@pytest.mark.asyncio
async def test_parent_run_recovery_and_mcp_grant_revocation_share_one_transaction():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_parent_run_grant_tx_test_{uuid4().hex}"
    database = client[database_name]
    run_store = MongoNexusParentRunStore(database["nexus_parent_agent_runs"])
    grant_store = MongoParentRunMcpGrantStore(database["nexus_parent_run_mcp_grants"])
    args = {
        "organization_id": "org-parent-run-integration",
        "project_id": f"project-{uuid4().hex}",
        "task_id": f"task-{uuid4().hex}",
        "actor_issuer": "https://identity.example.test/",
        "actor_subject": "parent-run-owner",
    }
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await run_store.initialize()
        await grant_store.initialize()
        created = await run_store.create(
            **args, conversation_id=f"conversation-{uuid4().hex}",
        )
        await run_store.start(**args, run_id=created["run_id"])
        await grant_store.grant(
            organization_id=args["organization_id"],
            project_id=args["project_id"],
            parent_task_id=args["task_id"],
            parent_run_id=created["run_id"],
            actor_issuer=args["actor_issuer"],
            actor_subject=args["actor_subject"],
            server_id="read-only-repository",
            tool_name="search_files",
            schema_sha256="a" * 64,
            granted_by_issuer=args["actor_issuer"],
            granted_by_subject=args["actor_subject"],
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
            max_calls=3,
        )
        await database["nexus_parent_agent_runs"].update_one(
            {"run_id": created["run_id"]},
            {"$set": {"lease_expires_at": datetime.now(timezone.utc) - timedelta(seconds=1)}},
        )

        async with client.start_session() as session, await session.start_transaction():
            reconciled = await run_store.reconcile_expired_lease(
                **args, run_id=created["run_id"], session=session,
            )
            assert reconciled is not None
            assert reconciled["status"] == "interrupted"
            revoked_count = await grant_store.revoke_all_for_run(
                organization_id=args["organization_id"],
                project_id=args["project_id"],
                parent_task_id=args["task_id"],
                parent_run_id=created["run_id"],
                revoked_by_issuer=args["actor_issuer"],
                revoked_by_subject=args["actor_subject"],
                session=session,
            )
            assert revoked_count == 1

        assert await database["nexus_parent_run_mcp_grants"].count_documents({
            "parent_run_id": created["run_id"], "status": "active",
        }) == 0
        revoked = await database["nexus_parent_run_mcp_grants"].find_one({
            "parent_run_id": created["run_id"], "status": "revoked",
        })
        assert revoked is not None
        assert revoked["revoked_by_subject"] == args["actor_subject"]
    finally:
        await client.drop_database(database_name)
        await client.close()
