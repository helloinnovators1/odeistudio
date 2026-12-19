"""Real MongoDB acceptance tests for the NEXUS tool execution journal."""
from __future__ import annotations

import asyncio
import base64
import os
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient

from odei_api.services import nexus_agent_checkpoints as checkpoint_crypto
from odei_api.services.nexus_tool_execution_journal import (
    MongoNexusToolExecutionJournal,
    NexusToolJournalError,
)


@pytest.mark.asyncio
async def test_tool_journal_persists_encrypted_results_and_quarantines_crash(monkeypatch):
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    key = base64.b64encode(b"0123456789abcdef0123456789abcdef").decode("ascii")
    monkeypatch.setattr(
        checkpoint_crypto, "get_settings",
        lambda: SimpleNamespace(
            nexus_agent_checkpoint_encryption_key=SimpleNamespace(
                get_secret_value=lambda: key,
            )
        ),
    )
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_tool_journal_test_{uuid4().hex}"
    database = client[database_name]
    journal = MongoNexusToolExecutionJournal(database["nexus_tool_execution_journal"])
    scope = {
        "organization_id": "org-integration",
        "project_id": "project-integration",
        "owner_issuer": "https://identity.example.test/",
        "owner_subject": "integration-user",
        "run_id": uuid4().hex,
    }
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await journal.initialize()

        intent = await journal.prepare(
            tool_call_id="call-success",
            tool_name="workspace.read_file",
            arguments={"path": "src/main.py"},
            **scope,
        )
        stored = await database["nexus_tool_execution_journal"].find_one(
            {"tool_call_id": "call-success"},
        )
        assert "arguments" not in stored
        lease = await journal.begin_dispatch(
            tool_call_id="call-success",
            expected_version=intent["version"],
            worker_id="integration-worker",
            **scope,
        )
        completed = await journal.complete(
            tool_call_id="call-success",
            lease_token=lease["lease_token"],
            expected_version=lease["version"],
            result={"content": "read-only result"},
            **scope,
        )
        assert completed["status"] == "succeeded"
        loaded = await journal.load(tool_call_id="call-success", **scope)
        assert loaded[1]["result"] == {"content": "read-only result"}
        for mismatch in (
            {"organization_id": "other-org"},
            {"project_id": "other-project"},
            {"owner_issuer": "https://other-identity.example.test/"},
            {"owner_subject": "other-user"},
            {"run_id": uuid4().hex},
        ):
            assert await journal.load(
                tool_call_id="call-success", **(scope | mismatch),
            ) is None

        pending = await journal.prepare(
            tool_call_id="call-crash",
            tool_name="workspace.read_file",
            arguments={"path": "src/other.py"},
            **scope,
        )
        in_flight = await journal.begin_dispatch(
            tool_call_id="call-crash",
            expected_version=pending["version"],
            worker_id="worker-that-crashed",
            **scope,
        )
        await database["nexus_tool_execution_journal"].update_one(
            {"tool_call_id": "call-crash"},
            {"$set": {"lease_expires_at": datetime.now(timezone.utc) - timedelta(seconds=1)}},
        )
        assert await journal.reconcile_expired_dispatches() == 1
        quarantined = await journal.load(tool_call_id="call-crash", **scope)
        assert quarantined[0]["status"] == "reconciliation_required"
        with pytest.raises(NexusToolJournalError):
            await journal.complete(
                tool_call_id="call-crash",
                lease_token=in_flight["lease_token"],
                expected_version=in_flight["version"],
                result={"content": "must not be accepted"},
                **scope,
            )

        race_intent = await journal.prepare(
            tool_call_id="call-race",
            tool_name="workspace.read_file",
            arguments={"path": "src/race.py"},
            **scope,
        )
        leases = await asyncio.gather(
            journal.begin_dispatch(
                tool_call_id="call-race",
                expected_version=race_intent["version"],
                worker_id="race-worker-a",
                **scope,
            ),
            journal.begin_dispatch(
                tool_call_id="call-race",
                expected_version=race_intent["version"],
                worker_id="race-worker-b",
                **scope,
            ),
            return_exceptions=True,
        )
        assert sum(isinstance(item, dict) for item in leases) == 1
        assert sum(isinstance(item, NexusToolJournalError) for item in leases) == 1
    finally:
        await client.drop_database(database_name)
        await client.close()
