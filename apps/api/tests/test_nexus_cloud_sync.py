import json
from copy import deepcopy

import httpx
import pytest

from odei_api.config import Settings
from odei_api.services.nexus_cloud_sync import (
    CloudAgentSyncWorker,
    cloud_owner_key,
    enqueue_cloud_sync_event,
)


class OutboxCollection:
    def __init__(self):
        self.documents = []

    async def insert_one(self, document):
        self.documents.append(deepcopy(document))

    async def find_one_and_update(self, query, update, **_kwargs):
        for item in self.documents:
            if item["status"] == "pending" and item["attempts"] < query["attempts"]["$lt"]:
                item.update(deepcopy(update["$set"]))
                item["attempts"] += update["$inc"]["attempts"]
                return deepcopy(item)
        return None

    async def update_one(self, query, update):
        for item in self.documents:
            if (item["sync_id"] == query["sync_id"]
                    and item["status"] == query["status"]
                    and item["worker_id"] == query["worker_id"]
                    and item.get("claim_token") == query["claim_token"]):
                item.update(deepcopy(update["$set"]))
                return SimpleNamespace(matched_count=1, modified_count=1)
        # MongoDB update_one is a no-op when the claim token has been replaced.
        return SimpleNamespace(matched_count=0, modified_count=0)


class FakeDatabase:
    def __init__(self):
        self.outbox = OutboxCollection()

    def __getitem__(self, name):
        assert name == "nexus_cloud_agent_sync_outbox"
        return self.outbox


def settings():
    return Settings(
        nexus_cloud_agent_sync_url="https://cloud.example.com/odei/sync",
        nexus_cloud_agent_sync_token="x" * 48,
    )


@pytest.mark.asyncio
async def test_cloud_sync_outbox_delivers_idempotent_authenticated_event():
    database = FakeDatabase()
    config = settings()
    sync_id = await enqueue_cloud_sync_event(
        database, settings=config, organization_id="org-1", project_id="project-1",
        owner_issuer="https://identity.example", owner_subject="alice",
        event_type="skills.snapshot",
        payload={"schema_version": 1, "skills": [{"skill_id": "review-python"}]},
    )
    assert sync_id
    captured = {}

    def respond(request):
        captured["authorization"] = request.headers["Authorization"]
        captured["idempotency"] = request.headers["Idempotency-Key"]
        captured["payload"] = json.loads(request.content)
        return httpx.Response(204)

    client = httpx.AsyncClient(transport=httpx.MockTransport(respond), follow_redirects=False)
    worker = CloudAgentSyncWorker(database, settings=config, client=client, worker_id="worker-a")
    assert await worker.run_once() is True
    assert database.outbox.documents[0]["status"] == "completed"
    assert captured["authorization"] == "Bearer " + ("x" * 48)
    assert captured["idempotency"] == sync_id
    assert captured["payload"]["event_type"] == "skills.snapshot"
    assert captured["payload"]["owner_key"] == cloud_owner_key(config, "https://identity.example", "alice")
    await client.aclose()


@pytest.mark.asyncio
async def test_stale_cloud_sync_claim_cannot_finish_a_reclaimed_event():
    database = FakeDatabase()
    config = settings()
    sync_id = await enqueue_cloud_sync_event(
        database, settings=config, organization_id="org-1", project_id="project-1",
        owner_issuer="https://identity.example", owner_subject="alice",
        event_type="skills.snapshot", payload={"skills": []},
    )
    row = database.outbox.documents[0]
    row.update({
        "status": "claimed", "worker_id": "shared-worker-id",
        "claim_token": "old-claim-token",
    })
    worker = CloudAgentSyncWorker(
        database, settings=config,
        client=httpx.AsyncClient(transport=httpx.MockTransport(lambda request: httpx.Response(204))),
        worker_id="shared-worker-id",
    )

    # Simulate lease expiry and a second claim by another process that was
    # configured with the same worker ID. The new token fences the old attempt.
    row["claim_token"] = "new-claim-token"
    await worker._finish(sync_id, claim_token="old-claim-token", status="completed")

    assert row["status"] == "claimed"
    assert row["claim_token"] == "new-claim-token"
    await worker._client.aclose()


@pytest.mark.asyncio
async def test_cloud_sync_is_disabled_without_deployment_endpoint():
    database = FakeDatabase()
    sync_id = await enqueue_cloud_sync_event(
        database, settings=Settings(), organization_id="org-1", project_id="project-1",
        owner_issuer="https://identity.example", owner_subject="alice",
        event_type="skills.snapshot", payload={"skills": []},
    )
    assert sync_id is None
    assert database.outbox.documents == []


def test_cloud_sync_owner_keys_are_pseudonymous_and_tenant_user_specific():
    config = settings()
    alice = cloud_owner_key(config, "https://identity.example", "alice")
    bob = cloud_owner_key(config, "https://identity.example", "bob")
    other_issuer = cloud_owner_key(config, "https://other.example", "alice")
    assert len(alice) == 64
    assert alice != bob
    assert alice != other_issuer


def test_cloud_sync_endpoint_requires_public_https_and_long_secret():
    with pytest.raises(ValueError):
        Settings(
            nexus_cloud_agent_sync_url="http://cloud.example.com/sync",
            nexus_cloud_agent_sync_token="x" * 48,
        )
    with pytest.raises(ValueError):
        Settings(
            nexus_cloud_agent_sync_url="https://127.0.0.1/sync",
            nexus_cloud_agent_sync_token="x" * 48,
        )
    with pytest.raises(ValueError):
        Settings(
            nexus_cloud_agent_sync_url="https://cloud.example.com/sync",
            nexus_cloud_agent_sync_token="short",
        )
