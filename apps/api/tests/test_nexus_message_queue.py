from copy import deepcopy
from datetime import datetime, timezone

import pytest

from odei_api.services.nexus_message_queue import MongoNexusMessageQueueStore, NexusQueueError


class FakeSession:
    async def __aenter__(self): return self
    async def __aexit__(self, *_args): return False
    async def start_transaction(self): return self


class FakeClient:
    def start_session(self): return FakeSession()


class FakeProjects:
    async def update_one(self, *_args, **_kwargs):
        return type("Result", (), {"matched_count": 1})()


class Cursor:
    def __init__(self, rows): self.rows = rows
    def sort(self, field, direction):
        self.rows.sort(key=lambda row: row[field], reverse=direction < 0)
        return self
    def limit(self, count):
        self.rows = self.rows[:count]
        return self
    async def to_list(self, length): return deepcopy(self.rows[:length])


class Collection:
    def __init__(self): self.rows = []
    async def create_index(self, *_args, **_kwargs): return "index"
    async def find_one(self, query, *_args, **_kwargs):
        return deepcopy(next((row for row in self.rows if all(row.get(k) == v for k, v in query.items())), None))
    async def count_documents(self, query, **_kwargs):
        return sum(1 for row in self.rows if row.get("conversation_id") == query.get("conversation_id") and row.get("status") in query.get("status", {}).get("$in", []))
    async def insert_one(self, document, **_kwargs):
        self.rows.append(deepcopy(document))
    def find(self, query, *_args, **_kwargs):
        return Cursor([deepcopy(row) for row in self.rows if all(row.get(k) == v for k, v in query.items())])
    async def find_one_and_update(self, query, update, sort=None, return_document=None):
        candidates = [row for row in self.rows if row.get("status") == "queued" or (row.get("status") == "claimed" and row.get("lease_expires_at") <= datetime.now(timezone.utc))]
        if not candidates: return None
        row = min(candidates, key=lambda item: item["created_at"])
        row.update(deepcopy(update["$set"]))
        row["attempts"] += update["$inc"]["attempts"]
        return deepcopy(row)
    async def update_one(self, query, update):
        row = next((row for row in self.rows if all(row.get(k) == v for k, v in query.items())), None)
        if row is None: return type("Result", (), {"modified_count": 0})()
        row.update(deepcopy(update["$set"]))
        return type("Result", (), {"modified_count": 1})()


def make_store():
    collection = Collection()
    return MongoNexusMessageQueueStore(collection, FakeClient(), FakeProjects()), collection


@pytest.mark.asyncio
async def test_queue_is_durable_owner_scoped_and_redacts_secrets():
    store, collection = make_store()
    item = await store.enqueue(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://identity.test/", owner_subject="alice",
        conversation_id="chat-a", content="token=super_secret_token_12345",
        mode="agent", action="queue", client_request_id="request-1",
    )
    assert item["status"] == "queued"
    assert "super_secret_token_12345" not in item["content"]
    rows = await store.list_for_owner(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://identity.test/", owner_subject="alice",
        conversation_id="chat-a",
    )
    assert len(rows) == 1
    assert await store.list_for_owner(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://identity.test/", owner_subject="mallory",
        conversation_id="chat-a",
    ) == []


@pytest.mark.asyncio
async def test_queue_rejects_invalid_action_mode_and_oversized_message():
    store, _ = make_store()
    common = dict(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://identity.test/", owner_subject="alice",
        conversation_id="chat-a",
    )
    with pytest.raises(NexusQueueError):
        await store.enqueue(**common, content="hello", mode="root", action="queue")
    with pytest.raises(NexusQueueError):
        await store.enqueue(**common, content="hello", mode="agent", action="unknown")
    with pytest.raises(NexusQueueError):
        await store.enqueue(**common, content="x" * 8_001, mode="agent")


@pytest.mark.asyncio
async def test_queue_claim_uses_expiring_lease_and_finishes_only_for_owner():
    store, _ = make_store()
    await store.enqueue(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://identity.test/", owner_subject="alice",
        conversation_id="chat-a", content="Run tests", mode="agent",
    )
    claimed = await store.claim_next(worker_id="worker-a")
    assert claimed["status"] == "claimed"
    assert claimed["lease_owner"] == "worker-a"
    assert claimed["attempts"] == 1
    assert await store.finish_claim(queue_item_id=claimed["queue_item_id"], worker_id="worker-b", status="completed") is False
    assert await store.finish_claim(queue_item_id=claimed["queue_item_id"], worker_id="worker-a", status="completed") is True


@pytest.mark.asyncio
async def test_control_requests_are_durable_and_validated():
    store, _ = make_store()
    item = await store.request_control(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://identity.test/", owner_subject="alice",
        conversation_id="chat-a", action="interrupt",
    )
    assert item["action"] == "interrupt"
    assert item["status"] == "requested"
    with pytest.raises(NexusQueueError):
        await store.request_control(
            organization_id="org-a", project_id="project-a",
            owner_issuer="https://identity.test/", owner_subject="alice",
            conversation_id="chat-a", action="delete",
        )
