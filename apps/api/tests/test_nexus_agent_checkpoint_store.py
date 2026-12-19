from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from odei_api.services import nexus_agent_checkpoint_store as module
from odei_api.services.nexus_agent_checkpoint_store import (
    AgentCheckpointStoreError,
    MongoAgentCheckpointStore,
)


def _matches(row, query):
    for key, value in query.items():
        if key == "$or":
            if not any(_matches(row, clause) for clause in value):
                return False
        elif isinstance(value, dict):
            actual = row.get(key)
            if "$in" in value and actual not in value["$in"]:
                return False
            if "$lte" in value and (actual is None or actual > value["$lte"]):
                return False
            if "$gt" in value and (actual is None or actual <= value["$gt"]):
                return False
        elif row.get(key) != value:
            return False
    return True


class Cursor:
    def __init__(self, rows):
        self.rows = rows

    def sort(self, key, direction):
        self.rows.sort(key=lambda row: row[key], reverse=direction < 0)
        return self

    def limit(self, count):
        self.rows = self.rows[:count]
        return self

    async def to_list(self, length):
        return self.rows[:length]


class Collection:
    def __init__(self):
        self.rows = []
        self.indexes = []

    async def create_index(self, keys, **kwargs):
        self.indexes.append((keys, kwargs))
        return "index"

    async def insert_one(self, row):
        self.rows.append(dict(row))
        return SimpleNamespace(inserted_id=row["_id"])

    async def find_one(self, query):
        return next((row for row in self.rows if _matches(row, query)), None)

    def find(self, query, projection=None):
        matches = [
            {key: value for key, value in row.items()
             if not (projection or {}).get(key)}
            for row in self.rows if _matches(row, query)
        ]
        return Cursor(matches)

    async def find_one_and_update(self, query, update, return_document=None):
        row = next((row for row in self.rows if _matches(row, query)), None)
        if row is None:
            return None
        row.update(update.get("$set", {}))
        for key, amount in update.get("$inc", {}).items():
            row[key] = row.get(key, 0) + amount
        return dict(row)


@pytest.fixture
def store(monkeypatch):
    monkeypatch.setattr(module, "encrypt_agent_checkpoint",
                        lambda payload, **_scope: {"ciphertext": json.dumps(payload)})
    monkeypatch.setattr(module, "decrypt_agent_checkpoint",
                        lambda encrypted, **_scope: json.loads(encrypted["ciphertext"]))
    return MongoAgentCheckpointStore(Collection())


def scope(**overrides):
    value = {
        "organization_id": "org-1", "project_id": "project-1",
        "owner_issuer": "https://identity.example", "owner_subject": "user-1",
        "run_id": "run-1",
    }
    value.update(overrides)
    return value


@pytest.mark.asyncio
async def test_checkpoint_round_trip_is_bound_to_exact_owner(store):
    await store.create({"messages": [{"role": "user", "content": "hello"}]}, **scope())
    loaded = await store.load(**scope())
    assert loaded is not None
    assert loaded[1] == {"messages": [{"role": "user", "content": "hello"}]}
    assert await store.load(**scope(owner_subject="another-user")) is None


@pytest.mark.asyncio
async def test_checkpoint_claim_save_and_release_are_versioned_and_fenced(store):
    await store.create({"step": 1}, **scope())
    claim = await store.claim_for_resume(expected_version=1, worker_id="worker-a", **scope())
    assert claim["status"] == "claimed"
    assert claim["version"] == 2
    token = claim["lease_token"]

    saved = await store.save_claimed({"step": 2}, lease_token=token, expected_version=claim["version"], **scope())
    assert saved["version"] == 3
    with pytest.raises(AgentCheckpointStoreError):
        await store.save_claimed({"step": "stale"}, lease_token=token, expected_version=claim["version"], **scope())
    released = await store.release(lease_token=token, expected_version=saved["version"], **scope())
    assert released["status"] == "paused"
    assert released["version"] == 4

    with pytest.raises(AgentCheckpointStoreError):
        await store.release(lease_token=token, expected_version=saved["version"], **scope())


@pytest.mark.asyncio
async def test_checkpoint_claim_and_renewal_allow_runtime_safety_margin(store):
    await store.create({"step": 1}, **scope())
    with pytest.raises(ValueError, match="between 5 and 360"):
        await store.claim_for_resume(
            expected_version=1, worker_id="worker-a", lease_seconds=361, **scope()
        )

    claim = await store.claim_for_resume(
        expected_version=1, worker_id="worker-a", lease_seconds=360, **scope()
    )
    with pytest.raises(ValueError, match="between 5 and 360"):
        await store.save_claimed(
            {"step": 2}, lease_token=claim["lease_token"],
            expected_version=claim["version"], lease_seconds=361, **scope()
        )

    renewed = await store.save_claimed(
        {"step": 2}, lease_token=claim["lease_token"],
        expected_version=claim["version"], lease_seconds=360, **scope()
    )
    assert renewed["version"] == claim["version"] + 1


@pytest.mark.asyncio
async def test_checkpoint_compare_and_swap_rejects_stale_versions(store):
    await store.create({"step": 1}, **scope())
    await store.replace({"step": 2}, expected_version=1, **scope())
    with pytest.raises(AgentCheckpointStoreError):
        await store.replace({"step": 3}, expected_version=1, **scope())


@pytest.mark.asyncio
async def test_expired_claim_can_be_recovered_with_new_fencing_token(store):
    await store.create({"step": 1}, **scope())
    first = await store.claim_for_resume(expected_version=1, worker_id="worker-a", **scope())
    row = store._collection.rows[0]
    row["lease_expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)

    second = await store.claim_for_resume(
        expected_version=first["version"], worker_id="worker-b", **scope()
    )
    assert second["lease_token"] != first["lease_token"]
    with pytest.raises(AgentCheckpointStoreError):
        await store.save_claimed({"step": "stale"}, lease_token=first["lease_token"], expected_version=second["version"], **scope())



@pytest.mark.asyncio
async def test_checkpoint_finish_is_version_fenced_and_terminal(store):
    await store.create({"phase": "starting"}, **scope())
    finished = await store.finish(expected_version=1, status="completed", **scope())
    assert finished["status"] == "completed"
    assert finished["version"] == 2
    with pytest.raises(AgentCheckpointStoreError):
        await store.finish(expected_version=1, status="failed", **scope())



@pytest.mark.asyncio
async def test_checkpoint_store_installs_ttl_index_and_excludes_expired_records(store):
    await store.initialize()
    assert any(
        options.get("expireAfterSeconds") == 0
        and options.get("name") == "nexus_agent_checkpoint_ttl"
        for _keys, options in store._collection.indexes
    )
    await store.create({"phase": "starting"}, **scope())
    store._collection.rows[0]["expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
    assert await store.load(**scope()) is None



@pytest.mark.asyncio
async def test_checkpoint_list_is_owner_scoped_and_never_exposes_encrypted_payload(store):
    await store.create({"private": "continuation"}, **scope())
    items = await store.list_for_owner(
        organization_id="org-1", project_id="project-1",
        owner_issuer="https://identity.example", owner_subject="user-1",
        status="ready", limit=10,
    )
    assert len(items) == 1
    assert items[0]["run_id"] == "run-1"
    assert "encrypted_continuation" not in items[0]
    assert "lease_token" not in items[0]
    assert await store.list_for_owner(
        organization_id="org-1", project_id="project-1",
        owner_issuer="https://identity.example", owner_subject="other-user",
    ) == []


@pytest.mark.parametrize("continuation", [
    [],
    {"phase": []},
    {"phase": None},
    {"conversation_id": {}},
])
@pytest.mark.asyncio
async def test_checkpoint_store_rejects_malformed_envelopes_before_persistence(store, continuation):
    with pytest.raises(ValueError):
        await store.create(continuation, **scope())
    assert store._collection.rows == []


@pytest.mark.asyncio
async def test_checkpoint_store_fails_closed_on_malformed_decrypted_envelope(store, monkeypatch):
    await store.create({"phase": "starting"}, **scope())
    monkeypatch.setattr(module, "decrypt_agent_checkpoint", lambda *_args, **_kwargs: [])
    with pytest.raises(AgentCheckpointStoreError, match="authenticated or validated"):
        await store.load(**scope())


@pytest.mark.parametrize(("metadata_field", "continuation"), [
    ("phase", {"phase": "starting", "conversation_id": "conversation-1"}),
    ("conversation_id", {"phase": "starting", "conversation_id": "conversation-1"}),
])
@pytest.mark.asyncio
async def test_checkpoint_load_rejects_index_metadata_drift(store, metadata_field, continuation):
    await store.create(continuation, **scope())
    store._collection.rows[0][metadata_field] = "tampered-index-value"

    with pytest.raises(AgentCheckpointStoreError, match="authenticated or validated"):
        await store.load(**scope())


@pytest.mark.parametrize(("metadata_field", "tampered_value"), [
    ("phase", "forged-phase"),
    ("conversation_id", "forged-conversation"),
])
@pytest.mark.asyncio
async def test_checkpoint_load_rejects_metadata_added_when_continuation_omits_field(
    store, metadata_field, tampered_value
):
    await store.create({}, **scope())
    store._collection.rows[0][metadata_field] = tampered_value

    with pytest.raises(AgentCheckpointStoreError, match="authenticated or validated"):
        await store.load(**scope())


@pytest.mark.parametrize("field,value", [
    ("organization_id", {"$ne": None}),
    ("project_id", True),
    ("owner_issuer", "not-https://identity.example"),
    ("owner_subject", " user-1"),
])
@pytest.mark.asyncio
async def test_checkpoint_owner_listing_rejects_untrusted_scope_values_before_query(
    store, field, value
):
    owner = {
        "organization_id": "org-1", "project_id": "project-1",
        "owner_issuer": "https://identity.example", "owner_subject": "user-1",
    }
    owner[field] = value
    with pytest.raises(ValueError):
        await store.list_for_owner(**owner)


@pytest.mark.asyncio
async def test_checkpoint_listing_fails_closed_on_corrupt_persisted_timestamp(store):
    await store.create({"step": 1}, **scope())
    store._collection.rows[0]["created_at"] = "not-a-timestamp"
    with pytest.raises(AgentCheckpointStoreError, match="timestamps"):
        await store.list_for_owner(
            organization_id="org-1", project_id="project-1",
            owner_issuer="https://identity.example", owner_subject="user-1",
        )


@pytest.mark.asyncio
async def test_checkpoint_metadata_rejects_corrupt_lease_token(store):
    await store.create({"step": 1}, **scope())
    claim = await store.claim_for_resume(expected_version=1, worker_id="worker-a", **scope())
    row = store._collection.rows[0]
    row["lease_token"] = None
    with pytest.raises(AgentCheckpointStoreError, match="lease token"):
        store._metadata(row, include_lease=True)


@pytest.mark.parametrize("status", [[], {}, True])
@pytest.mark.asyncio
async def test_checkpoint_listing_rejects_non_string_status(store, status):
    with pytest.raises(ValueError, match="status"):
        await store.list_for_owner(
            organization_id="org-1", project_id="project-1",
            owner_issuer="https://identity.example", owner_subject="user-1",
            status=status,
        )


@pytest.mark.asyncio
async def test_checkpoint_claim_rejects_whitespace_padded_worker_id(store):
    await store.create({"phase": "starting"}, **scope())
    with pytest.raises(ValueError, match="worker_id"):
        await store.claim_for_resume(
            expected_version=1, worker_id=" worker-a ", **scope(),
        )


@pytest.mark.asyncio
async def test_checkpoint_metadata_rejects_lease_fields_for_unclaimed_state(store):
    await store.create({"phase": "starting"}, **scope())
    with pytest.raises(AgentCheckpointStoreError, match="lease metadata"):
        store._metadata(store._collection.rows[0], include_lease=True)


@pytest.mark.asyncio
async def test_checkpoint_metadata_rejects_lease_expiry_outside_claimed_state(store):
    await store.create({"phase": "starting"}, **scope())
    store._collection.rows[0]["lease_expires_at"] = datetime.now(timezone.utc)
    with pytest.raises(AgentCheckpointStoreError, match="outside claimed state"):
        store._metadata(store._collection.rows[0])


@pytest.mark.asyncio
async def test_checkpoint_metadata_rejects_lease_token_outside_claimed_state(store):
    await store.create({"phase": "starting"}, **scope())
    store._collection.rows[0]["lease_token"] = "stale-worker-token"
    with pytest.raises(AgentCheckpointStoreError, match="outside claimed state"):
        store._metadata(store._collection.rows[0])


@pytest.mark.parametrize("operation", ["save_claimed", "release"])
@pytest.mark.asyncio
async def test_checkpoint_rejects_padded_lease_tokens_before_database_queries(store, operation):
    with pytest.raises(ValueError, match="lease_token"):
        if operation == "save_claimed":
            await store.save_claimed(
                {"phase": "working"}, lease_token=" lease-token ",
                expected_version=1, **scope(),
            )
        else:
            await store.release(
                lease_token=" lease-token ", expected_version=1, **scope(),
            )

@pytest.mark.parametrize("lease_token", [" lease-token", "lease-token ", "x" * 129])
@pytest.mark.asyncio
async def test_checkpoint_metadata_rejects_malformed_persisted_lease_tokens(store, lease_token):
    await store.create({"phase": "working"}, **scope())
    await store.claim_for_resume(expected_version=1, worker_id="worker-a", **scope())
    row = store._collection.rows[0]
    row["lease_token"] = lease_token
    with pytest.raises(AgentCheckpointStoreError, match="lease metadata"):
        store._metadata(row, include_lease=True)

@pytest.mark.asyncio
async def test_checkpoint_listing_validates_claimed_lease_without_exposing_token(store):
    await store.create({"phase": "working"}, **scope())
    await store.claim_for_resume(expected_version=1, worker_id="worker-a", **scope())
    items = await store.list_for_owner(
        organization_id="org-1", project_id="project-1",
        owner_issuer="https://identity.example", owner_subject="user-1",
        status="claimed", limit=10,
    )
    assert len(items) == 1
    assert items[0]["status"] == "claimed"
    assert items[0]["lease_expires_at"] is not None
    assert "lease_token" not in items[0]


class _StringSubclass(str):
    pass


class _DictSubclass(dict):
    pass


@pytest.mark.parametrize("continuation", [
    _DictSubclass({"phase": "starting"}),
    {"phase": _StringSubclass("starting")},
    {"conversation_id": _StringSubclass("conversation-1")},
])
@pytest.mark.asyncio
async def test_checkpoint_store_rejects_custom_json_container_and_string_subclasses(
    store, continuation
):
    with pytest.raises(ValueError):
        await store.create(continuation, **scope())
    assert store._collection.rows == []


@pytest.mark.asyncio
async def test_checkpoint_scope_rejects_string_subclasses_before_persistence(store):
    with pytest.raises(ValueError, match="owner_subject"):
        await store.create(
            {"phase": "starting"},
            **scope(owner_subject=_StringSubclass("user-1")),
        )
    assert store._collection.rows == []


@pytest.mark.asyncio
async def test_checkpoint_listing_rejects_custom_status_string_subclass(store):
    with pytest.raises(ValueError, match="status"):
        await store.list_for_owner(
            organization_id="org-1", project_id="project-1",
            owner_issuer="https://identity.example", owner_subject="user-1",
            status=_StringSubclass("ready"),
        )


@pytest.mark.asyncio
async def test_checkpoint_claim_rejects_custom_worker_id_string_subclass(store):
    await store.create({"phase": "starting"}, **scope())
    with pytest.raises(ValueError, match="worker_id"):
        await store.claim_for_resume(
            expected_version=1, worker_id=_StringSubclass("worker-a"), **scope(),
        )


@pytest.mark.asyncio
async def test_checkpoint_save_rejects_custom_lease_token_string_subclass(store):
    await store.create({"phase": "starting"}, **scope())
    claim = await store.claim_for_resume(
        expected_version=1, worker_id="worker-a", **scope()
    )
    with pytest.raises(ValueError, match="lease_token"):
        await store.save_claimed(
            {"phase": "working"},
            lease_token=_StringSubclass(claim["lease_token"]),
            expected_version=claim["version"],
            **scope(),
        )


@pytest.mark.asyncio
async def test_checkpoint_metadata_rejects_custom_persisted_status_subclass(store):
    await store.create({"phase": "starting"}, **scope())
    row = store._collection.rows[0]
    row["status"] = _StringSubclass("ready")
    with pytest.raises(AgentCheckpointStoreError, match="metadata identity"):
        store._metadata(row)


class _IntSubclass(int):
    pass


class _DateTimeSubclass(datetime):
    pass


@pytest.mark.asyncio
async def test_checkpoint_store_rejects_integer_subclasses_for_limits_and_leases(store):
    await store.create({"phase": "starting"}, **scope())
    with pytest.raises(ValueError, match="limit"):
        await store.list_for_owner(
            organization_id="org-1", project_id="project-1",
            owner_issuer="https://identity.example", owner_subject="user-1",
            limit=_IntSubclass(10),
        )
    with pytest.raises(ValueError, match="expected_version"):
        await store.claim_for_resume(
            expected_version=_IntSubclass(1), worker_id="worker-a", **scope(),
        )
    with pytest.raises(ValueError, match="lease_seconds"):
        await store.claim_for_resume(
            expected_version=1, worker_id="worker-a",
            lease_seconds=_IntSubclass(60), **scope(),
        )
    assert store._collection.rows[0]["status"] == "ready"


@pytest.mark.asyncio
async def test_checkpoint_metadata_rejects_datetime_subclasses(store):
    await store.create({"phase": "starting"}, **scope())
    row = store._collection.rows[0]
    row["created_at"] = _DateTimeSubclass(2026, 12, 19, tzinfo=timezone.utc)
    with pytest.raises(AgentCheckpointStoreError, match="timestamps"):
        store._metadata(row)



def test_checkpoint_document_binding_rejects_noncanonical_metadata_types():
    class CustomString(str):
        pass

    with pytest.raises(ValueError, match="phase binding types"):
        MongoAgentCheckpointStore._validate_document_binding(
            {"phase": CustomString("starting")},
            {"phase": "starting"},
        )
    with pytest.raises(ValueError, match="conversation binding types"):
        MongoAgentCheckpointStore._validate_document_binding(
            {"phase": "starting", "conversation_id": CustomString("conversation-1")},
            {"phase": "starting", "conversation_id": "conversation-1"},
        )
    with pytest.raises(ValueError, match="binding objects"):
        MongoAgentCheckpointStore._validate_document_binding(
            _DictSubclass({"phase": "starting"}),
            {"phase": "starting"},
        )
