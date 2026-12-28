"""Real MongoDB integration coverage for durable NEXUS tool approvals."""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient

from odei_api.services.governed_tool_approvals import (
    GovernedToolApprovalConflict,
    MongoGovernedToolApprovalStore,
)


@pytest.mark.asyncio
async def test_tool_approval_is_scope_bound_single_use_and_restart_recoverable():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_tool_approval_test_{uuid4().hex}"
    database = client[database_name]
    await database["projects"].insert_one({
        "organization_id": "org-integration",
        "project_id": "project-integration",
        "status": "active",
    })
    store = MongoGovernedToolApprovalStore(
        database["nexus_governed_tool_approvals"], client, database["projects"],
    )
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await store.initialize()
        common = {
            "organization_id": "org-integration",
            "project_id": "project-integration",
            "conversation_id": "conversation-integration",
            "run_id": "run-integration",
            "tool_name": "execution_run",
            "tool_call_id": "call-1",
            "arguments_sha256": "a" * 64,
            "requester_issuer": "https://identity.example.test/",
            "requester_subject": "requester",
            "approved_by_issuer": "https://identity.example.test/",
            "approved_by_subject": "approver",
        }
        approval = await store.create_pending(**common)
        assert approval["status"] == "pending"
        assert approval["version"] == 1

        wrong_scope = await store.consume_for_dispatch(
            approval_id=approval["approval_id"],
            organization_id="org-integration",
            project_id="project-integration",
            conversation_id="other-conversation",
            run_id="run-integration",
            tool_name="execution_run",
            tool_call_id="call-1",
            arguments_sha256="a" * 64,
            requester_issuer="https://identity.example.test/",
            requester_subject="requester",
            actor_issuer="https://identity.example.test/",
            actor_subject="approver",
        )
        assert wrong_scope is None

        wrong_requester = await store.consume_for_dispatch(
            approval_id=approval["approval_id"],
            organization_id="org-integration",
            project_id="project-integration",
            conversation_id="conversation-integration",
            run_id="run-integration",
            tool_name="execution_run",
            tool_call_id="call-1",
            arguments_sha256="a" * 64,
            requester_issuer="https://identity.example.test/",
            requester_subject="impostor",
            actor_issuer="https://identity.example.test/",
            actor_subject="approver",
        )
        assert wrong_requester is None

        wrong_approver = await store.consume_for_dispatch(
            approval_id=approval["approval_id"],
            organization_id="org-integration",
            project_id="project-integration",
            conversation_id="conversation-integration",
            run_id="run-integration",
            tool_name="execution_run",
            tool_call_id="call-1",
            arguments_sha256="a" * 64,
            requester_issuer="https://identity.example.test/",
            requester_subject="requester",
            actor_issuer="https://identity.example.test/",
            actor_subject="impostor",
        )
        assert wrong_approver is None

        wrong_arguments = await store.consume_for_dispatch(
            approval_id=approval["approval_id"],
            organization_id="org-integration",
            project_id="project-integration",
            conversation_id="conversation-integration",
            run_id="run-integration",
            tool_name="execution_run",
            tool_call_id="call-1",
            arguments_sha256="b" * 64,
            requester_issuer="https://identity.example.test/",
            requester_subject="requester",
            actor_issuer="https://identity.example.test/",
            actor_subject="approver",
        )
        assert wrong_arguments is None

        consumed = await store.consume_for_dispatch(
            approval_id=approval["approval_id"],
            organization_id="org-integration",
            project_id="project-integration",
            conversation_id="conversation-integration",
            run_id="run-integration",
            tool_name="execution_run",
            tool_call_id="call-1",
            arguments_sha256="a" * 64,
            requester_issuer="https://identity.example.test/",
            requester_subject="requester",
            actor_issuer="https://identity.example.test/",
            actor_subject="approver",
        )
        assert consumed is not None
        assert consumed["status"] == "dispatching"
        assert consumed["version"] == 2

        # A second worker/retry cannot consume the same approval.
        replay = await store.consume_for_dispatch(
            approval_id=approval["approval_id"],
            organization_id="org-integration",
            project_id="project-integration",
            conversation_id="conversation-integration",
            run_id="run-integration",
            tool_name="execution_run",
            tool_call_id="call-1",
            arguments_sha256="a" * 64,
            requester_issuer="https://identity.example.test/",
            requester_subject="requester",
            actor_issuer="https://identity.example.test/",
            actor_subject="approver",
        )
        assert replay is None

        assert len(consumed["dispatch_token"]) == 64
        assert "dispatch_token_sha256" in consumed
        assert "dispatch_token" not in await database[
            "nexus_governed_tool_approvals"
        ].find_one({"_id": approval["approval_id"]})

        wrong_dispatch_token = await store.finish_dispatch(
            approval_id=approval["approval_id"],
            organization_id="org-integration",
            project_id="project-integration",
            status="completed",
            dispatch_token="0" * 64,
        )
        assert wrong_dispatch_token is None

        finished = await store.finish_dispatch(
            approval_id=approval["approval_id"],
            organization_id="org-integration",
            project_id="project-integration",
            status="completed",
            dispatch_token=consumed["dispatch_token"],
            result_summary="Completed with token ghp_abcdefghijklmnopqrstuvwxyz123456",
        )
        assert finished is not None
        assert finished["status"] == "completed"
        assert "[REDACTED]" in finished["result_summary"]
        assert await store.finish_dispatch(
            approval_id=approval["approval_id"],
            organization_id="org-integration",
            project_id="project-integration",
            status="completed",
            dispatch_token=consumed["dispatch_token"],
        ) is None

        expired_invocation = await store.create_pending(**{
            **common,
            "tool_call_id": "call-expired",
        })
        await database["nexus_governed_tool_approvals"].update_one(
            {"_id": expired_invocation["approval_id"]},
            {"$set": {"expires_at": datetime.now(timezone.utc) - timedelta(seconds=1)}},
        )
        replacement_approval = await store.create_pending(**{
            **common,
            "tool_call_id": "call-expired",
        })
        assert replacement_approval["status"] == "pending"
        expired_record = await store.get(
            organization_id="org-integration",
            project_id="project-integration",
            approval_id=expired_invocation["approval_id"],
        )
        assert expired_record is not None
        assert expired_record["status"] == "expired"

        concurrent_approval = await store.create_pending(**{
            **common,
            "tool_call_id": "call-concurrent",
        })

        async def consume_concurrently():
            return await store.consume_for_dispatch(
                approval_id=concurrent_approval["approval_id"],
                organization_id="org-integration",
                project_id="project-integration",
                conversation_id="conversation-integration",
                run_id="run-integration",
                tool_name="execution_run",
                tool_call_id="call-concurrent",
                arguments_sha256="a" * 64,
                requester_issuer="https://identity.example.test/",
                requester_subject="requester",
                actor_issuer="https://identity.example.test/",
                actor_subject="approver",
            )

        concurrent_results = await asyncio.gather(
            consume_concurrently(), consume_concurrently(),
        )
        assert sum(result is not None for result in concurrent_results) == 1

        abandoned = await store.create_pending(**{
            **common,
            "tool_call_id": "call-abandoned",
        })
        abandoned_dispatch = await store.consume_for_dispatch(
            approval_id=abandoned["approval_id"],
            organization_id="org-integration",
            project_id="project-integration",
            conversation_id="conversation-integration",
            run_id="run-integration",
            tool_name="execution_run",
            tool_call_id="call-abandoned",
            arguments_sha256="a" * 64,
            requester_issuer="https://identity.example.test/",
            requester_subject="requester",
            actor_issuer="https://identity.example.test/",
            actor_subject="approver",
            dispatch_lease_seconds=30,
        )
        assert abandoned_dispatch is not None
        await database["nexus_governed_tool_approvals"].update_one(
            {"_id": abandoned["approval_id"]},
            {"$set": {
                "dispatch_lease_expires_at": datetime.now(timezone.utc) - timedelta(seconds=1),
            }},
        )
        restarted_store = MongoGovernedToolApprovalStore(
            database["nexus_governed_tool_approvals"], client, database["projects"],
        )
        assert await restarted_store.recover_expired_dispatches() == 1
        recovered = await restarted_store.get(
            organization_id="org-integration",
            project_id="project-integration",
            approval_id=abandoned["approval_id"],
        )
        assert recovered is not None
        assert recovered["status"] == "uncertain"
        assert recovered["failure_code"] == "DISPATCH_LEASE_EXPIRED"
        assert recovered["dispatch_token_sha256"] is None
        assert await restarted_store.finish_dispatch(
            approval_id=abandoned["approval_id"],
            organization_id="org-integration",
            project_id="project-integration",
            status="completed",
            dispatch_token=abandoned_dispatch["dispatch_token"],
        ) is None
        assert await restarted_store.recover_expired_dispatches() == 0
    finally:
        await client.drop_database(database_name)
        await client.close()


@pytest.mark.asyncio
async def test_approval_store_rejects_malformed_invocation_and_expiry_before_database_use():
    class NeverUsed:
        def start_session(self):
            raise AssertionError("invalid input must fail before database access")

    store = MongoGovernedToolApprovalStore(object(), NeverUsed(), object())
    with pytest.raises(ValueError, match="tool_name"):
        await store.create_pending(
            organization_id="org", project_id="project",
            conversation_id="conversation", run_id="run",
            tool_name="Not_A_Tool", tool_call_id="call",
            arguments_sha256="a" * 64,
            requester_issuer="https://identity.example.test/",
            requester_subject="requester",
            approved_by_issuer="https://identity.example.test/",
            approved_by_subject="approver",
        )
    with pytest.raises(ValueError, match="expiry"):
        await store.create_pending(
            organization_id="org", project_id="project",
            conversation_id="conversation", run_id="run",
            tool_name="execution_run", tool_call_id="call",
            arguments_sha256="a" * 64,
            requester_issuer="https://identity.example.test/",
            requester_subject="requester",
            approved_by_issuer="https://identity.example.test/",
            approved_by_subject="approver",
            expires_in_seconds=True,
        )



@pytest.mark.asyncio
async def test_create_pending_rejects_corrupt_existing_expiry_without_replacing_record():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_tool_approval_corrupt_expiry_{uuid4().hex}"
    database = client[database_name]
    await database["projects"].insert_one({
        "organization_id": "org-integration",
        "project_id": "project-integration",
        "status": "active",
    })
    collection = database["nexus_governed_tool_approvals"]
    store = MongoGovernedToolApprovalStore(collection, client, database["projects"])
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await store.initialize()
        existing_id = uuid4().hex
        await collection.insert_one({
            "_id": existing_id,
            "approval_id": existing_id,
            "organization_id": "org-integration",
            "project_id": "project-integration",
            "conversation_id": "conversation-integration",
            "run_id": "run-integration",
            "tool_name": "execution_run",
            "tool_call_id": "call-corrupt-expiry",
            "arguments_sha256": "a" * 64,
            "requester_issuer": "https://identity.example.test/",
            "requester_subject": "requester",
            "approved_by_issuer": "https://identity.example.test/",
            "approved_by_subject": "approver",
            "status": "pending",
            "version": 1,
            "expires_at": "not-a-bson-datetime",
        })

        with pytest.raises(GovernedToolApprovalConflict, match="persisted approval record is malformed"):
            await store.create_pending(
                organization_id="org-integration",
                project_id="project-integration",
                conversation_id="conversation-integration",
                run_id="run-integration",
                tool_name="execution_run",
                tool_call_id="call-corrupt-expiry",
                arguments_sha256="a" * 64,
                requester_issuer="https://identity.example.test/",
                requester_subject="requester",
                approved_by_issuer="https://identity.example.test/",
                approved_by_subject="approver",
            )

        assert await collection.count_documents({
            "organization_id": "org-integration",
            "project_id": "project-integration",
            "conversation_id": "conversation-integration",
            "run_id": "run-integration",
            "tool_call_id": "call-corrupt-expiry",
        }) == 1
        unchanged = await collection.find_one({"_id": existing_id})
        assert unchanged["status"] == "pending"
        assert unchanged["expires_at"] == "not-a-bson-datetime"
    finally:
        await client.drop_database(database_name)
        await client.close()



@pytest.mark.asyncio
@pytest.mark.parametrize("issuer", [
    "",
    "https://",
    "https:///issuer",
    "http://identity.example.test/",
    "https://user@identity.example.test/",
    "https://user:password@identity.example.test/",
    "https://identity.example.test?tenant=one",
    "https://identity.example.test#fragment",
    "https://identity.example.test:bad/",
    "https://identity.example.test:99999/",
    " https://identity.example.test/",
    "https://identity.example.test\\@attacker.example/",
])
async def test_approval_store_rejects_malformed_issuer_uri_before_database_use(issuer):
    class NeverUsed:
        def start_session(self):
            raise AssertionError("invalid issuer must fail before database access")

    store = MongoGovernedToolApprovalStore(object(), NeverUsed(), object())
    with pytest.raises(ValueError, match="valid HTTPS issuer"):
        await store.create_pending(
            organization_id="org",
            project_id="project",
            conversation_id="conversation",
            run_id="run",
            tool_name="execution_run",
            tool_call_id="call",
            arguments_sha256="a" * 64,
            requester_issuer=issuer,
            requester_subject="requester",
            approved_by_issuer="https://identity.example.test/",
            approved_by_subject="approver",
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("issuer_field", ["requester_issuer", "approved_by_issuer"])
@pytest.mark.parametrize("issuer", ["", "https://", "https://identity.example.test?tenant=one"])
async def test_create_pending_rejects_malformed_requester_and_approver_issuers(issuer_field, issuer):
    class NeverUsed:
        def start_session(self):
            raise AssertionError("invalid issuer must fail before database access")

    store = MongoGovernedToolApprovalStore(object(), NeverUsed(), object())
    arguments = {
        "requester_issuer": "https://identity.example.test/",
        "requester_subject": "requester",
        "approved_by_issuer": "https://identity.example.test/",
        "approved_by_subject": "approver",
    }
    arguments[issuer_field] = issuer
    with pytest.raises(ValueError, match="valid HTTPS issuer"):
        await store.create_pending(
            organization_id="org",
            project_id="project",
            conversation_id="conversation",
            run_id="run",
            tool_name="execution_run",
            tool_call_id="call",
            arguments_sha256="a" * 64,
            **arguments,
        )


@pytest.mark.asyncio
async def test_dispatch_rejects_malformed_actor_issuer_before_database_use():
    class NeverUsed:
        def start_session(self):
            raise AssertionError("invalid actor issuer must fail before database access")

    store = MongoGovernedToolApprovalStore(object(), NeverUsed(), object())
    result = await store.consume_for_dispatch(
        approval_id="a" * 32,
        organization_id="org",
        project_id="project",
        conversation_id="conversation",
        run_id="run",
        tool_name="execution_run",
        tool_call_id="call",
        arguments_sha256="b" * 64,
        requester_issuer="https://identity.example.test/",
        requester_subject="requester",
        actor_issuer="https://",
        actor_subject="approver",
    )
    assert result is None

@pytest.mark.asyncio
@pytest.mark.parametrize("issuer", [
    "",
    "https://",
    "https:///issuer",
    "http://identity.example.test/",
    "https://user@identity.example.test/",
    "https://identity.example.test:bad/",
])
async def test_approval_store_rejects_malformed_approver_issuer_before_database_use(issuer):
    class NeverUsed:
        def start_session(self):
            raise AssertionError("invalid approver issuer must fail before database access")

    store = MongoGovernedToolApprovalStore(object(), NeverUsed(), object())
    with pytest.raises(ValueError, match="valid HTTPS issuer"):
        await store.create_pending(
            organization_id="org",
            project_id="project",
            conversation_id="conversation",
            run_id="run",
            tool_name="execution_run",
            tool_call_id="call",
            arguments_sha256="a" * 64,
            requester_issuer="https://identity.example.test/",
            requester_subject="requester",
            approved_by_issuer=issuer,
            approved_by_subject="approver",
        )


@pytest.mark.asyncio
async def test_dispatch_rejects_malformed_actor_issuer_before_database_use():
    class NeverUsed:
        def start_session(self):
            raise AssertionError("invalid actor issuer must fail before database access")

    store = MongoGovernedToolApprovalStore(object(), NeverUsed(), object())
    result = await store.consume_for_dispatch(
        approval_id=uuid4().hex,
        organization_id="org",
        project_id="project",
        conversation_id="conversation",
        run_id="run",
        tool_name="execution_run",
        tool_call_id="call",
        arguments_sha256="a" * 64,
        requester_issuer="https://identity.example.test/",
        requester_subject="requester",
        actor_issuer="https://user@identity.example.test/",
        actor_subject="approver",
    )
    assert result is None
