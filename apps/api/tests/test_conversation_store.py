from copy import deepcopy
from datetime import timedelta

import pytest

from odei_api.services.conversation_store import (
    MAX_CONVERSATION_MESSAGES,
    MongoConversationStore,
)


class Cursor:
    def __init__(self, rows):
        self.rows = rows

    def sort(self, field, direction):
        self.rows.sort(key=lambda row: row[field], reverse=direction < 0)
        return self

    def limit(self, count):
        self.rows = self.rows[:count]
        return self

    async def to_list(self, length):
        return deepcopy(self.rows[:length])


class FakeSession:
    async def __aenter__(self):
        return self
    async def __aexit__(self, *_):
        return False
    async def start_transaction(self):
        return self
    async def with_transaction(self, callback):
        return await callback(self)


class FakeClient:
    def start_session(self):
        return FakeSession()


class FakeProjects:
    async def update_one(self, *_args, **_kwargs):
        return type("Result", (), {"matched_count": 1})()


def make_store(collection):
    return MongoConversationStore(collection, FakeClient(), FakeProjects())


class Collection:
    def __init__(self):
        self.documents = {}

    async def create_index(self, *_args, **_kwargs):
        return "index"

    async def insert_one(self, document, **_kwargs):
        self.documents[document["conversation_id"]] = deepcopy(document)

    def find(self, query, _projection=None):
        rows = [
            deepcopy(row) for row in self.documents.values()
            if all(row.get(key) == value for key, value in query.items())
        ]
        return Cursor(rows)

    async def find_one(self, query, _projection=None):
        for row in self.documents.values():
            matched = True
            for key, value in query.items():
                if key == "messages.message_id":
                    matched = any(item.get("message_id") == value for item in row.get("messages", []))
                else:
                    matched = row.get(key) == value
                if not matched:
                    break
            if matched:
                return deepcopy(row)
        return None

    async def delete_one(self, query, **_kwargs):
        key = query["conversation_id"]
        row = self.documents.get(key)
        if row is None or any(row.get(field) != query[field] for field in ("organization_id", "project_id", "owner_issuer", "owner_subject")):
            return type("DeleteResult", (), {"deleted_count": 0})()
        del self.documents[key]
        return type("DeleteResult", (), {"deleted_count": 1})()
    async def update_one(self, query, update, **_kwargs):
        row = self.documents.get(query["conversation_id"])
        if row is None or any(row.get(field) != query[field] for field in ("organization_id", "project_id", "owner_issuer", "owner_subject")):
            return type("UpdateResult", (), {"modified_count": 0})()
        for key, value in query.items():
            if key.startswith("active_turn."):
                actual = row.get("active_turn", {}).get(key.split(".", 1)[1])
                if isinstance(value, dict) and "$gt" in value:
                    if actual is None or not actual > value["$gt"]:
                        return type("UpdateResult", (), {"modified_count": 0})()
                elif actual != value:
                    return type("UpdateResult", (), {"modified_count": 0})()
        if "$unset" in update:
            row.pop("active_turn", None)
            return type("UpdateResult", (), {"modified_count": 1})()
        if "$set" in update:
            for key, value in update["$set"].items():
                if key.startswith("active_turn."):
                    row["active_turn"][key.split(".", 1)[1]] = value
            return type("UpdateResult", (), {"modified_count": 1})()
        return type("UpdateResult", (), {"modified_count": 0})()

    async def find_one_and_update(self, query, update, return_document=None, **_kwargs):
        row = self.documents.get(query["conversation_id"])
        if row is None:
            return None
        for key in ("organization_id", "project_id", "owner_issuer", "owner_subject"):
            if row.get(key) != query[key]:
                return None
        if "version" in query and row["version"] != query["version"]:
            return None
        if "$or" in query:
            expired = query["$or"][1]
            now = expired["active_turn.lease_expires_at"]["$lte"]
            active = row.get("active_turn")
            recovery = expired["$or"]
            recoverable = active is not None and active.get("lease_expires_at") <= now and (
                active.get("turn_id") != recovery[0]["active_turn.turn_id"]["$ne"]
                or active.get("payload_hash") == recovery[1]["active_turn.payload_hash"]
            )
            if active is not None and not recoverable:
                return None
        if "$set" in update and "active_turn" in update["$set"]:
            row["active_turn"] = deepcopy(update["$set"]["active_turn"])
            return deepcopy(row)
        if "messages.message_id" in query and any(
            item.get("message_id") == query["messages.message_id"].get("$ne")
            for item in row.get("messages", [])
        ):
            return None
        if len(row["messages"]) >= MAX_CONVERSATION_MESSAGES:
            return None
        if sum(len(item["content"]) for item in row["messages"]) + len(update["$push"]["messages"]["content"]) > 1_000_000:
            return None
        row["messages"].append(deepcopy(update["$push"]["messages"]))
        row["version"] += update["$inc"]["version"]
        row["updated_at"] = update["$set"]["updated_at"]
        return deepcopy(row)


@pytest.mark.asyncio
async def test_conversation_store_scopes_reads_to_owner_project_and_organization():
    collection = Collection()
    store = make_store(collection)
    await store.initialize()
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="Chat",
    )
    assert await store.get_for_owner(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice",
        conversation_id=created["conversation_id"],
    ) is not None
    assert await store.get_for_owner(
        organization_id="org-b", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice",
        conversation_id=created["conversation_id"],
    ) is None
    assert await store.get_for_owner(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="mallory",
        conversation_id=created["conversation_id"],
    ) is None


@pytest.mark.asyncio
async def test_conversation_append_uses_optimistic_version_and_persists_messages():
    collection = Collection()
    store = make_store(collection)
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="Chat",
    )
    common = {
        "organization_id": "org-a", "project_id": "project-a",
        "owner_issuer": "https://id.example/", "owner_subject": "alice",
        "conversation_id": created["conversation_id"],
    }
    updated = await store.append(**common, role="user", content="Hello", expected_version=0)
    assert updated["version"] == 1
    assert updated["messages"][0]["content"] == "Hello"
    assert await store.append(**common, role="assistant", content="Hi", expected_version=0) is None
    final = await store.append(**common, role="assistant", content="Hi", expected_version=1)
    assert final["version"] == 2
    assert [item["role"] for item in final["messages"]] == ["user", "assistant"]


@pytest.mark.asyncio
async def test_conversation_turn_persists_validated_mode_metadata():
    collection = Collection()
    store = make_store(collection)
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="Mode history",
    )
    common = {
        "organization_id": "org-a", "project_id": "project-a",
        "owner_issuer": "https://id.example/", "owner_subject": "alice",
        "conversation_id": created["conversation_id"],
    }
    saved = await store.append(**common, role="user", content="Debug this", mode="debug", expected_version=0)
    assert saved["messages"][0]["mode"] == "debug"
    with pytest.raises(ValueError, match="mode"):
        await store.append(**common, role="assistant", content="Bad mode", mode="root", expected_version=1)


@pytest.mark.asyncio
async def test_conversation_list_is_owner_scoped_and_bounded():
    collection = Collection()
    store = make_store(collection)
    await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="A",
    )
    await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="bob", title="B",
    )
    rows = await store.list_for_owner(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", limit=10,
    )
    assert len(rows) == 1
    assert rows[0]["title"] == "A"


@pytest.mark.asyncio
async def test_conversation_store_rejects_invalid_title_and_message():
    collection = Collection()
    store = make_store(collection)
    with pytest.raises(ValueError):
        await store.create(
            organization_id="org-a", project_id="project-a",
            owner_issuer="https://id.example/", owner_subject="alice", title=" ",
        )
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="Chat",
    )
    with pytest.raises(ValueError):
        await store.append(
            organization_id="org-a", project_id="project-a",
            owner_issuer="https://id.example/", owner_subject="alice",
            conversation_id=created["conversation_id"], role="system", content="bad",
        )


@pytest.mark.asyncio
async def test_conversation_delete_is_owner_scoped():
    collection = Collection()
    store = make_store(collection)
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="Delete me",
    )
    common = {
        "organization_id": "org-a", "project_id": "project-a",
        "owner_issuer": "https://id.example/",
        "conversation_id": created["conversation_id"],
    }
    assert await store.delete_for_owner(**common, owner_subject="mallory") is False
    assert await store.delete_for_owner(**common, owner_subject="alice") is True


@pytest.mark.asyncio
async def test_conversation_store_redacts_secret_like_titles_and_messages():
    collection = Collection()
    store = make_store(collection)
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice",
        title="api_key=super_secret_token_12345",
    )
    saved = await store.append(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice",
        conversation_id=created["conversation_id"], role="user",
        content="Please inspect api_key=super_secret_token_12345",
        expected_version=0,
    )
    assert "super_secret_token_12345" not in saved["title"]
    assert "super_secret_token_12345" not in saved["messages"][0]["content"]


@pytest.mark.asyncio
async def test_turn_lease_is_exclusive_and_releasable_by_exact_token():
    collection = Collection()
    store = make_store(collection)
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="Lease",
    )
    common = {
        "organization_id": "org-a", "project_id": "project-a",
        "owner_issuer": "https://id.example/", "owner_subject": "alice",
        "conversation_id": created["conversation_id"],
        "turn_id": "client-turn-lease-001", "payload_hash": "a" * 64,
    }
    first = await store.claim_turn_lease(**common)
    assert first and first["lease_token"]
    assert await store.claim_turn_lease(**common) is None
    release_scope = {key: common[key] for key in (
        "organization_id", "project_id", "owner_issuer", "owner_subject", "conversation_id", "turn_id"
    )}
    assert await store.release_turn_lease(**release_scope, lease_token="not-the-owner-token") is False
    assert await store.release_turn_lease(**release_scope, lease_token=first["lease_token"]) is True
    second = await store.claim_turn_lease(**common)
    assert second and second["lease_token"] != first["lease_token"]


@pytest.mark.asyncio
async def test_expired_turn_lease_can_be_reclaimed():
    from datetime import timedelta

    collection = Collection()
    store = make_store(collection)
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="Expired lease",
    )
    common = {
        "organization_id": "org-a", "project_id": "project-a",
        "owner_issuer": "https://id.example/", "owner_subject": "alice",
        "conversation_id": created["conversation_id"],
        "turn_id": "client-turn-lease-003", "payload_hash": "d" * 64,
    }
    first = await store.claim_turn_lease(**common)
    collection.documents[created["conversation_id"]]["active_turn"]["lease_expires_at"] -= timedelta(minutes=5)
    recovered = await store.claim_turn_lease(**common)
    assert recovered and recovered["lease_token"] != first["lease_token"]


@pytest.mark.asyncio
async def test_turn_lease_rejects_reused_turn_id_with_different_payload():
    collection = Collection()
    store = make_store(collection)
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="Lease conflict",
    )
    common = {
        "organization_id": "org-a", "project_id": "project-a",
        "owner_issuer": "https://id.example/", "owner_subject": "alice",
        "conversation_id": created["conversation_id"],
        "turn_id": "client-turn-lease-002", "payload_hash": "b" * 64,
    }
    await store.claim_turn_lease(**common)
    with pytest.raises(ValueError, match="reused"):
        await store.claim_turn_lease(**{**common, "payload_hash": "c" * 64})


@pytest.mark.asyncio
async def test_conversation_append_is_idempotent_for_retried_client_message_id():
    collection = Collection()
    store = make_store(collection)
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="Retry safe",
    )
    common = {
        "organization_id": "org-a", "project_id": "project-a",
        "owner_issuer": "https://id.example/", "owner_subject": "alice",
        "conversation_id": created["conversation_id"],
    }
    first = await store.append(
        **common, role="user", content="Review this change", mode="ask",
        message_id="client-turn-001", expected_version=0,
    )
    replay = await store.append(
        **common, role="user", content="Review this change", mode="ask",
        message_id="client-turn-001", expected_version=0,
    )
    assert replay["version"] == first["version"] == 1
    assert len(replay["messages"]) == 1
    assert replay["messages"][0]["message_id"] == "client-turn-001"


@pytest.mark.asyncio
async def test_assistant_message_persists_model_and_replays_by_deterministic_id():
    collection = Collection()
    store = make_store(collection)
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="Assistant replay",
    )
    common = {
        "organization_id": "org-a", "project_id": "project-a",
        "owner_issuer": "https://id.example/", "owner_subject": "alice",
        "conversation_id": created["conversation_id"],
    }
    first = await store.append(
        **common, role="assistant", content="Saved response", mode="ask",
        message_id="assistant:turn-hash", model="provider/model-v1", expected_version=0,
    )
    replay = await store.append(
        **common, role="assistant", content="Saved response", mode="ask",
        message_id="assistant:turn-hash", model="provider/model-v1", expected_version=0,
    )
    assert first["version"] == replay["version"] == 1
    assert replay["messages"][0]["model"] == "provider/model-v1"
    assert len(replay["messages"]) == 1


@pytest.mark.asyncio
async def test_conversation_append_rejects_message_id_reuse_with_different_payload():
    collection = Collection()
    store = make_store(collection)
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="ID conflict",
    )
    common = {
        "organization_id": "org-a", "project_id": "project-a",
        "owner_issuer": "https://id.example/", "owner_subject": "alice",
        "conversation_id": created["conversation_id"],
    }
    await store.append(
        **common, role="user", content="Original", message_id="client-turn-002",
        expected_version=0,
    )
    with pytest.raises(ValueError, match="reused"):
        await store.append(
            **common, role="user", content="Changed", message_id="client-turn-002",
            expected_version=1,
        )



@pytest.mark.asyncio
async def test_expired_lease_cannot_reuse_turn_id_with_different_payload():
    collection = Collection()
    store = make_store(collection)
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="Expired lease conflict",
    )
    common = {
        "organization_id": "org-a", "project_id": "project-a",
        "owner_issuer": "https://id.example/", "owner_subject": "alice",
        "conversation_id": created["conversation_id"],
        "turn_id": "client-turn-expired-conflict", "payload_hash": "e" * 64,
    }
    await store.claim_turn_lease(**common)
    collection.documents[created["conversation_id"]]["active_turn"]["lease_expires_at"] -= timedelta(minutes=5)
    with pytest.raises(ValueError, match="reused"):
        await store.claim_turn_lease(**{**common, "payload_hash": "f" * 64})



@pytest.mark.asyncio
async def test_turn_lease_renewal_extends_only_live_exact_owner_lease():
    collection = Collection()
    store = make_store(collection)
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="Renew lease",
    )
    scope = {
        "organization_id": "org-a", "project_id": "project-a",
        "owner_issuer": "https://id.example/", "owner_subject": "alice",
        "conversation_id": created["conversation_id"], "turn_id": "renew-turn-001",
        "payload_hash": "a" * 64,
    }
    lease = await store.claim_turn_lease(**scope, lease_seconds=30)
    original_expiry = collection.documents[created["conversation_id"]]["active_turn"]["lease_expires_at"]
    renew_args = {key: value for key, value in scope.items() if key != "payload_hash"}
    assert await store.renew_turn_lease(**renew_args, lease_token="wrong-token") is False
    assert await store.renew_turn_lease(**renew_args, lease_token=lease["lease_token"], lease_seconds=120) is True
    extended = collection.documents[created["conversation_id"]]["active_turn"]["lease_expires_at"]
    assert extended > original_expiry
    collection.documents[created["conversation_id"]]["active_turn"]["lease_expires_at"] -= timedelta(minutes=20)
    assert await store.renew_turn_lease(**renew_args, lease_token=lease["lease_token"]) is False
