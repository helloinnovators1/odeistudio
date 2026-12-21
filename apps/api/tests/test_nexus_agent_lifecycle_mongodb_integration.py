"""Real MongoDB acceptance tests for NEXUS continuation worker recovery."""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient

from odei_api.services.nexus_agent_lifecycle import (
    MongoNexusAgentLifecycleStore,
    NexusAgentLifecycleError,
)


@pytest.mark.asyncio
async def test_expired_worker_recovery_is_safe_and_claim_is_atomic_on_mongodb():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_nexus_lifecycle_test_{uuid4().hex}"
    database = client[database_name]
    actor_issuer = "https://identity.example.test/"
    actor_subject = "nexus-lifecycle-integration-user"
    organization_id = f"org-{uuid4().hex}"
    project_id = f"project-{uuid4().hex}"
    conversation_id = f"conversation-{uuid4().hex}"
    run_id = f"run-{uuid4().hex}"
    store = MongoNexusAgentLifecycleStore(
        continuations=database["nexus_agent_continuations"],
        approvals=database["nexus_agent_approvals"],
        evidence=database["nexus_agent_evidence"],
        key=os.urandom(32),
        client=client,
        projects=database["projects"],
        project_memberships=database["project_memberships"],
    )
    scope = {
        "organization_id": organization_id,
        "project_id": project_id,
        "conversation_id": conversation_id,
        "actor_issuer": actor_issuer,
        "actor_subject": actor_subject,
        "run_id": run_id,
    }
    old_lease = uuid4().hex
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await database["projects"].insert_one({
            "organization_id": organization_id,
            "project_id": project_id,
            "status": "active",
            "owner_issuer": actor_issuer,
            "owner_subject": actor_subject,
        })
        await store.initialize()
        version = await store.save_continuation(
            **scope,
            expected_version=0,
            worker_lease_id=old_lease,
            payload={
                "stage": "tool_round_completed",
                "history": [
                    {"type": "function_call", "call_id": "call-1", "name": "read_file", "arguments": "{}"},
                    {"type": "function_call_output", "call_id": "call-1", "output": "ready"},
                ],
                "tool_rounds": 1,
                "tool_calls": 1,
                "seen_call_ids": ["call-1"],
                "tool_names": ["read_file"],
                "model": "integration-model",
                "mode": "agent",
                "workspace_files": [{"path": "src/main.py", "content": "print('ready')"}],
                "tool_schema_sha256": "a" * 64,
                "execution_context_sha256": "b" * 64,
            },
        )
        await database["nexus_agent_continuations"].update_one(
            {**scope, "version": version},
            {"$set": {"expires_at": datetime.now(timezone.utc) - timedelta(seconds=1)}},
        )

        attempts = await asyncio.gather(
            store.claim_continuation(**scope, expected_version=version),
            store.claim_continuation(**scope, expected_version=version),
            return_exceptions=True,
        )
        winners = [item for item in attempts if isinstance(item, dict)]
        losers = [item for item in attempts if isinstance(item, Exception)]
        assert len(winners) == 1
        assert len(losers) == 1
        assert isinstance(losers[0], NexusAgentLifecycleError)
        winner = winners[0]
        assert winner["status"] == "running"
        assert winner["version"] == version + 2
        assert winner["worker_lease_id"] != old_lease

        with pytest.raises(NexusAgentLifecycleError, match="active worker lease"):
            await store.append_evidence(
                **scope,
                sequence=1,
                event_type="tool_result",
                worker_lease_id=old_lease,
                evidence={"result_sha256": "d" * 64},
            )

        with pytest.raises(NexusAgentLifecycleError):
            await store.save_continuation(
                **scope,
                expected_version=winner["version"],
                worker_lease_id=old_lease,
                payload={
                    "stage": "before_provider",
                    "history": [{"role": "user", "content": "stale worker"}],
                    "model": "integration-model",
                    "mode": "agent",
                },
            )
        next_version = await store.save_continuation(
            **scope,
            expected_version=winner["version"],
            worker_lease_id=winner["worker_lease_id"],
            payload={
                "stage": "before_provider",
                "history": [{"role": "user", "content": "current worker"}],
                "model": "integration-model",
                "mode": "agent",
            },
        )
        assert next_version == winner["version"] + 1

        unsafe_run_id = f"run-{uuid4().hex}"
        unsafe_scope = scope | {"run_id": unsafe_run_id}
        unsafe_version = await store.save_continuation(
            **unsafe_scope,
            expected_version=0,
            worker_lease_id=uuid4().hex,
            payload={
                "stage": "provider_response",
                "history": [{"role": "user", "content": "provider response in flight"}],
                "model": "integration-model",
                "mode": "agent",
            },
        )
        await database["nexus_agent_continuations"].update_one(
            {**unsafe_scope, "version": unsafe_version},
            {"$set": {"expires_at": datetime.now(timezone.utc) - timedelta(seconds=1)}},
        )
        with pytest.raises(NexusAgentLifecycleError, match="unsafe or unauthenticatable"):
            await store.claim_continuation(**unsafe_scope, expected_version=unsafe_version)
        unsafe_record = await database["nexus_agent_continuations"].find_one(unsafe_scope)
        assert unsafe_record["status"] == "interrupted"
        assert unsafe_record["active_worker_lease_id"] is None

        stop_run_id = f"run-{uuid4().hex}"
        stop_scope = scope | {"run_id": stop_run_id}
        stop_lease = uuid4().hex
        await store.save_continuation(
            **stop_scope,
            expected_version=0,
            worker_lease_id=stop_lease,
            payload={
                "stage": "before_provider",
                "history": [{"role": "user", "content": "finish the current operation"}],
                "model": "integration-model",
                "mode": "agent",
            },
        )
        stop_request = await store.request_latest_continuation_stop(
            organization_id=stop_scope["organization_id"],
            project_id=stop_scope["project_id"],
            conversation_id=stop_scope["conversation_id"],
            actor_issuer=stop_scope["actor_issuer"],
            actor_subject=stop_scope["actor_subject"],
        )
        assert stop_request["run_id"] == stop_run_id
        pending_stop = await store.get_pending_stop_request(
            **stop_scope, worker_lease_id=stop_lease,
        )
        assert pending_stop == {
            "stop_request_id": stop_request["stop_request_id"],
            "version": stop_request["version"],
            "worker_id": stop_lease,
        }
        with pytest.raises(NexusAgentLifecycleError):
            await store.request_continuation_stop(
                **stop_scope,
                expected_version=stop_request["version"],
                worker_id=stop_lease,
                worker_lease_id=stop_lease,
            )
        await store.append_evidence(
            **stop_scope,
            sequence=1,
            event_type="tool_result",
            worker_lease_id=stop_lease,
            evidence={"result_sha256": "c" * 64},
        )
        assert await database["nexus_agent_evidence"].count_documents(stop_scope) == 1
        assert await store.next_evidence_sequence(**stop_scope) == 2
        terminal_version = await store.complete_continuation(
            **stop_scope,
            expected_version=stop_request["version"],
            worker_lease_id=stop_lease,
            result={"answer": "finished safely during stop"},
        )
        assert terminal_version == stop_request["version"] + 1
        terminal_record = await database["nexus_agent_continuations"].find_one(stop_scope)
        assert terminal_record["status"] == "completed"
        assert terminal_record["active_worker_lease_id"] is None
    finally:
        await client.drop_database(database_name)
        await client.close()


@pytest.mark.asyncio
async def test_approval_consumption_allows_exactly_one_concurrent_mongodb_winner():
    """A single approved tool intent cannot be replayed by racing workers."""
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_nexus_approval_race_test_{uuid4().hex}"
    database = client[database_name]
    actor_issuer = "https://identity.example.test/"
    actor_subject = "nexus-approval-race-user"
    organization_id = f"org-{uuid4().hex}"
    project_id = f"project-{uuid4().hex}"
    conversation_id = f"conversation-{uuid4().hex}"
    run_id = f"run-{uuid4().hex}"
    store = MongoNexusAgentLifecycleStore(
        continuations=database["nexus_agent_continuations"],
        approvals=database["nexus_agent_approvals"],
        evidence=database["nexus_agent_evidence"],
        key=os.urandom(32),
        client=client,
        projects=database["projects"],
        project_memberships=database["project_memberships"],
    )
    scope = {
        "organization_id": organization_id,
        "project_id": project_id,
        "conversation_id": conversation_id,
        "actor_issuer": actor_issuer,
        "actor_subject": actor_subject,
        "run_id": run_id,
        "tool_name": "workspace.apply_approved_patch",
        "arguments_sha256": "e" * 64,
    }
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await database["projects"].insert_one({
            "organization_id": organization_id,
            "project_id": project_id,
            "status": "active",
            "owner_issuer": actor_issuer,
            "owner_subject": actor_subject,
        })
        await store.initialize()
        approval_id = await store.issue_approval(**scope)
        await store.approve_approval(
            approval_id=approval_id,
            organization_id=organization_id,
            project_id=project_id,
            conversation_id=conversation_id,
            actor_issuer=actor_issuer,
            actor_subject=actor_subject,
            approver_issuer=actor_issuer,
            approver_subject=actor_subject,
        )

        attempts = await asyncio.gather(
            store.consume_approval(approval_id=approval_id, **scope),
            store.consume_approval(approval_id=approval_id, **scope),
            return_exceptions=True,
        )
        winners = [item for item in attempts if isinstance(item, dict)]
        losers = [item for item in attempts if isinstance(item, Exception)]
        assert len(winners) == 1
        assert winners[0]["status"] == "consumed"
        assert len(losers) == 1
        assert isinstance(losers[0], NexusAgentLifecycleError)

        stored = await database["nexus_agent_approvals"].find_one({
            "approval_id": approval_id,
        })
        assert stored is not None
        assert stored["status"] == "consumed"
        assert stored["organization_id"] == organization_id
        assert stored["project_id"] == project_id
        assert stored["conversation_id"] == conversation_id
        assert stored["actor_issuer"] == actor_issuer
        assert stored["actor_subject"] == actor_subject
        assert stored["run_id"] == run_id
        assert stored["tool_name"] == scope["tool_name"]
        assert stored["arguments_sha256"] == scope["arguments_sha256"]
        assert stored.get("consumed_at") is not None
    finally:
        await client.drop_database(database_name)
        await client.close()
