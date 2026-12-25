"""Real MongoDB acceptance tests for server-clock approval predicates.

Set ODEI_TEST_MONGODB_URI to a disposable replica-set URI to run these tests.
Transactions are required because approval writes are fenced against project
lifecycle changes in the same transaction.
"""
from __future__ import annotations

import os
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient

from odei_api.services.governed_tool_approvals import MongoGovernedToolApprovalStore


@pytest.mark.asyncio
async def test_server_clock_expiry_and_lease_predicates_on_real_mongodb():
    uri = os.getenv("ODEI_TEST_MONGODB_URI")
    if not uri:
        pytest.skip("ODEI_TEST_MONGODB_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_approval_clock_test_{uuid4().hex}"
    database = client[database_name]
    try:
        await client.admin.command("ping")
        await database.projects.insert_one({
            "organization_id": "org-clock-test",
            "project_id": "project-clock-test",
            "status": "active",
            "lifecycle_write_seq": 0,
        })
        store = MongoGovernedToolApprovalStore(
            database.governed_tool_approvals,
            client,
            database.projects,
        )
        await store.initialize()

        binding = {
            "organization_id": "org-clock-test",
            "project_id": "project-clock-test",
            "conversation_id": "conversation-clock-test",
            "task_id": "task-clock-test",
            "run_id": "run-clock-test",
            "actor_issuer": "https://identity.example/",
            "actor_subject": "user-clock-test",
            "tool_name": "run_diagnostics",
            "arguments_sha256": "a" * 64,
        }

        expired = await store.create(**binding)
        await database.governed_tool_approvals.update_one(
            {"_id": expired["approval_id"]},
            [{
                "$set": {
                    "expires_at": {
                        "$dateSubtract": {
                            "startDate": "$$NOW",
                            "unit": "second",
                            "amount": 1,
                        }
                    }
                }
            }],
        )
        assert await store.consume(
            approval_id=expired["approval_id"], **binding
        ) is None

        active = await store.create(**binding)
        claim = await store.consume(
            approval_id=active["approval_id"], **binding
        )
        assert claim is not None
        assert claim["status"] == "consuming"

        await database.governed_tool_approvals.update_one(
            {"_id": active["approval_id"]},
            [{
                "$set": {
                    "lease_expires_at": {
                        "$dateSubtract": {
                            "startDate": "$$NOW",
                            "unit": "second",
                            "amount": 1,
                        }
                    }
                }
            }],
        )
        assert await store.finish(
            approval_id=active["approval_id"],
            claim_id=claim["claim_id"],
            organization_id=binding["organization_id"],
            project_id=binding["project_id"],
            status="succeeded",
            result_sha256="b" * 64,
        ) is None
        assert await store.mark_expired_claims_for_recovery() == 1
        recovered = await database.governed_tool_approvals.find_one(
            {"_id": active["approval_id"]}
        )
        assert recovered["status"] == "recovery_required"
        # A worker whose lease was fenced by recovery must not complete later.
        assert await store.finish(
            approval_id=active["approval_id"],
            claim_id=claim["claim_id"],
            organization_id=binding["organization_id"],
            project_id=binding["project_id"],
            status="succeeded",
            result_sha256="c" * 64,
        ) is None
        still_recovered = await database.governed_tool_approvals.find_one(
            {"_id": active["approval_id"]}
        )
        assert still_recovered["status"] == "recovery_required"
    finally:
        await client.drop_database(database_name)
        await client.close()
