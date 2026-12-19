"""Real MongoDB acceptance tests for encrypted NEXUS agent checkpoints."""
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
from odei_api.services.nexus_agent_checkpoint_store import (
    AgentCheckpointStoreError,
    MongoAgentCheckpointStore,
)


@pytest.mark.asyncio
async def test_checkpoint_store_enforces_scope_cas_leases_and_recovery_on_mongodb(monkeypatch):
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    key = base64.b64encode(b"0123456789abcdef0123456789abcdef").decode("ascii")
    monkeypatch.setattr(
        checkpoint_crypto,
        "get_settings",
        lambda: SimpleNamespace(
            nexus_agent_checkpoint_encryption_key=SimpleNamespace(
                get_secret_value=lambda: key,
            )
        ),
    )
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_checkpoint_test_{uuid4().hex}"
    database = client[database_name]
    store = MongoAgentCheckpointStore(database["nexus_agent_checkpoints"])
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
        await store.initialize()

        created = await store.create(
            {"phase": "provider_requested", "history": [{"role": "user", "content": "Inspect"}]},
            **scope,
        )
        assert created["status"] == "ready"
        loaded = await store.load(**scope)
        assert loaded is not None
        assert loaded[1]["phase"] == "provider_requested"
        for mismatch in (
            {"organization_id": "other-org"},
            {"project_id": "other-project"},
            {"owner_issuer": "https://other-identity.example.test/"},
            {"owner_subject": "other-user"},
            {"run_id": uuid4().hex},
        ):
            assert await store.load(**(scope | mismatch)) is None

        claim = await store.claim_for_resume(
            expected_version=created["version"], worker_id="integration-worker",
            **scope,
        )
        saved = await store.save_claimed(
            {"phase": "tool_results_recorded"},
            lease_token=claim["lease_token"],
            expected_version=claim["version"],
            **scope,
        )
        assert saved["version"] == claim["version"] + 1
        with pytest.raises(AgentCheckpointStoreError):
            await store.save_claimed(
                {"phase": "stale-write"},
                lease_token=claim["lease_token"],
                expected_version=claim["version"],
                **scope,
            )
        released = await store.release(
            lease_token=claim["lease_token"],
            expected_version=saved["version"],
            **scope,
        )
        assert released["status"] == "paused"
        assert (await store.load(**scope))[1]["phase"] == "tool_results_recorded"

        recovery_scope = scope | {"run_id": uuid4().hex}
        recovery = await store.create({"phase": "paused"}, **recovery_scope)
        first = await store.claim_for_resume(
            expected_version=recovery["version"], worker_id="worker-old",
            **recovery_scope,
        )
        await database["nexus_agent_checkpoints"].update_one(
            {"run_id": recovery_scope["run_id"]},
            {"$set": {"lease_expires_at": datetime.now(timezone.utc) - timedelta(seconds=1)}},
        )
        second = await store.claim_for_resume(
            expected_version=first["version"], worker_id="worker-recovery",
            **recovery_scope,
        )
        assert second["lease_token"] != first["lease_token"]
        with pytest.raises(AgentCheckpointStoreError):
            await store.save_claimed(
                {"phase": "stale-worker"},
                lease_token=first["lease_token"],
                expected_version=second["version"],
                **recovery_scope,
            )

        race_scope = scope | {"run_id": uuid4().hex}
        race_checkpoint = await store.create({"phase": "paused"}, **race_scope)
        claims = await asyncio.gather(
            store.claim_for_resume(
                expected_version=race_checkpoint["version"],
                worker_id="race-worker-a", **race_scope,
            ),
            store.claim_for_resume(
                expected_version=race_checkpoint["version"],
                worker_id="race-worker-b", **race_scope,
            ),
            return_exceptions=True,
        )
        assert sum(isinstance(item, dict) for item in claims) == 1
        assert sum(isinstance(item, AgentCheckpointStoreError) for item in claims) == 1
    finally:
        await client.drop_database(database_name)
        await client.close()
