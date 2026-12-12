from copy import deepcopy

import pytest
from pymongo.errors import PyMongoError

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
    def __init__(self):
        self.failed = False
        self.pending = []
        self.pending_deletes = set()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, _exc, _tb):
        self.failed = exc_type is not None
        if exc_type is None:
            for operation in self.pending:
                operation()
        self.pending.clear()
        return False

    async def start_transaction(self):
        return self


class FakeClient:
    def __init__(self):
        self.session = None

    def start_session(self):
        self.session = FakeSession()
        return self.session


class FakeAudit:
    def __init__(self, *, fail=False):
        self.fail = fail
        self.events = []
        self.session = None

    async def append(self, **event):
        self.session = event.pop("session")
        if self.fail:
            raise PyMongoError("audit insert failed")
        self.events.append(event)


class FakeProjects:
    async def find_one(self, *_args, **_kwargs):
        return {"status": "deleting"}

    async def update_one(self, *_args, **_kwargs):
        return type("Result", (), {"matched_count": 1})()


def make_store(collection):
    return MongoConversationStore(collection, FakeClient(), FakeProjects())


class Collection:
    def __init__(self):
        self.documents = {}

    async def create_index(self, *_args, **_kwargs):
        return "index"

    async def insert_one(self, document, **kwargs):
        stored = deepcopy(document)
        session = kwargs.get("session")
        if session is None:
            self.documents[document["conversation_id"]] = stored
        else:
            session.pending.append(
                lambda: self.documents.__setitem__(document["conversation_id"], stored)
            )

    def find(self, query, _projection=None, **_kwargs):
        rows = [
            deepcopy(row) for row in self.documents.values()
            if all(row.get(key) == value for key, value in query.items())
        ]
        return Cursor(rows)

    async def find_one(self, query, _projection=None):
        for row in self.documents.values():
            if all(row.get(key) == value for key, value in query.items()):
                return deepcopy(row)
        return None

    async def delete_many(self, query, **kwargs):
        id_field = "_id" if "_id" in query else "conversation_id"
        ids = set(query[id_field]["$in"])
        matches = [
            key for key, row in self.documents.items()
            if row.get(id_field, key) in ids and all(
                row.get(field) == value
                for field, value in query.items() if field != id_field
            )
        ]
        session = kwargs.get("session")
        if session is None:
            for key in matches:
                self.documents.pop(key, None)
        else:
            session.pending_deletes.update(matches)
            session.pending.append(
                lambda: [self.documents.pop(key, None) for key in matches]
            )
        return type("DeleteResult", (), {"deleted_count": len(matches)})()

    async def count_documents(self, query, **kwargs):
        session = kwargs.get("session")
        pending = session.pending_deletes if session is not None else set()
        return sum(
            1 for key, row in self.documents.items()
            if key not in pending and all(row.get(field) == value for field, value in query.items())
        )

    async def delete_one(self, query, **kwargs):
        key = query["conversation_id"]
        row = self.documents.get(key)
        if row is None or any(row.get(field) != query[field] for field in ("organization_id", "project_id", "owner_issuer", "owner_subject")):
            return type("DeleteResult", (), {"deleted_count": 0})()
        session = kwargs.get("session")
        if session is None:
            del self.documents[key]
        else:
            session.pending.append(lambda: self.documents.pop(key, None))
        return type("DeleteResult", (), {"deleted_count": 1})()
    async def find_one_and_update(self, query, update, return_document=None, **kwargs):
        row = self.documents.get(query["conversation_id"])
        if row is None:
            return None
        for key in ("organization_id", "project_id", "owner_issuer", "owner_subject"):
            if row.get(key) != query[key]:
                return None
        if "version" in query and row["version"] != query["version"]:
            return None
        if len(row["messages"]) >= MAX_CONVERSATION_MESSAGES:
            return None
        if sum(len(item["content"]) for item in row["messages"]) + len(update["$push"]["messages"]["content"]) > 1_000_000:
            return None
        updated = deepcopy(row)
        updated["messages"].append(deepcopy(update["$push"]["messages"]))
        updated["version"] += update["$inc"]["version"]
        updated["updated_at"] = update["$set"]["updated_at"]
        session = kwargs.get("session")
        if session is None:
            self.documents[query["conversation_id"]] = updated
        else:
            session.pending.append(
                lambda: self.documents.__setitem__(query["conversation_id"], updated)
            )
        return deepcopy(updated)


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
async def test_conversation_delete_is_owner_scoped_and_audited_in_transaction():
    collection = Collection()
    client = FakeClient()
    store = MongoConversationStore(collection, client, FakeProjects())
    audit = FakeAudit()
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="Delete me",
    )
    common = {
        "organization_id": "org-a", "project_id": "project-a",
        "owner_issuer": "https://id.example/",
        "conversation_id": created["conversation_id"],
        "audit_store": audit,
        "audit_event": {
            "organization_id": "org-a",
            "actor_issuer": "https://id.example/",
            "actor_subject": "alice",
            "action": "nexus.conversation.delete",
            "target_type": "nexus_conversation",
            "target_id": created["conversation_id"],
            "outcome": "success",
            "request_id": "request-1",
        },
    }
    assert await store.delete_for_owner(**common, owner_subject="mallory") is False
    assert audit.events == []
    assert await store.delete_for_owner(**common, owner_subject="alice") is True
    assert len(audit.events) == 1
    assert audit.session is client.session


@pytest.mark.asyncio
async def test_conversation_delete_rolls_back_when_audit_insert_fails():
    collection = Collection()
    client = FakeClient()
    store = MongoConversationStore(collection, client, FakeProjects())
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="Keep me",
    )
    audit = FakeAudit(fail=True)
    with pytest.raises(PyMongoError, match="audit insert failed"):
        await store.delete_for_owner(
            organization_id="org-a", project_id="project-a",
            owner_issuer="https://id.example/", owner_subject="alice",
            conversation_id=created["conversation_id"],
            audit_store=audit,
            audit_event={
                "organization_id": "org-a",
                "actor_issuer": "https://id.example/",
                "actor_subject": "alice",
                "action": "nexus.conversation.delete",
                "target_type": "nexus_conversation",
                "target_id": created["conversation_id"],
                "outcome": "success",
                "request_id": "request-2",
            },
        )
    assert client.session.failed is True
    assert await store.get_for_owner(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice",
        conversation_id=created["conversation_id"],
    ) is not None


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
async def test_conversation_create_commits_audit_in_same_transaction():
    collection = Collection()
    client = FakeClient()
    store = MongoConversationStore(collection, client, FakeProjects())
    audit = FakeAudit()
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice",
        title="Audited create", audit_store=audit,
        audit_event={
            "organization_id": "org-a",
            "actor_issuer": "https://id.example/",
            "actor_subject": "alice",
            "action": "nexus.conversation.create",
            "target_type": "nexus_conversation",
            "target_id": "conversation-a",
            "outcome": "success",
            "request_id": "request-create",
        },
        conversation_id="conversation-a",
    )
    assert created["conversation_id"] == "conversation-a"
    assert audit.session is client.session
    assert audit.events[0]["target_id"] == created["conversation_id"]
    assert await store.get_for_owner(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice",
        conversation_id="conversation-a",
    ) is not None


@pytest.mark.asyncio
async def test_conversation_create_rolls_back_when_audit_insert_fails():
    collection = Collection()
    client = FakeClient()
    store = MongoConversationStore(collection, client, FakeProjects())
    with pytest.raises(PyMongoError, match="audit insert failed"):
        await store.create(
            organization_id="org-a", project_id="project-a",
            owner_issuer="https://id.example/", owner_subject="alice",
            title="Do not persist", audit_store=FakeAudit(fail=True),
            audit_event={
                "organization_id": "org-a",
                "actor_issuer": "https://id.example/",
                "actor_subject": "alice",
                "action": "nexus.conversation.create",
                "target_type": "nexus_conversation",
                "target_id": "conversation-b",
                "outcome": "success",
                "request_id": "request-create-fail",
            },
            conversation_id="conversation-b",
        )
    assert client.session.failed is True
    assert collection.documents == {}


@pytest.mark.asyncio
async def test_conversation_append_commits_audit_in_same_transaction():
    collection = Collection()
    client = FakeClient()
    store = MongoConversationStore(collection, client, FakeProjects())
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="Audited append",
    )
    audit = FakeAudit()
    updated = await store.append(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice",
        conversation_id=created["conversation_id"], role="user",
        content="Persist with audit", expected_version=0,
        audit_store=audit,
        audit_event={
            "organization_id": "org-a",
            "actor_issuer": "https://id.example/",
            "actor_subject": "alice",
            "action": "nexus.conversation.message.append",
            "target_type": "nexus_conversation",
            "target_id": created["conversation_id"],
            "outcome": "success",
            "request_id": "request-append",
            "metadata": {"project_id": "project-a"},
        },
    )
    assert updated["version"] == 1
    assert audit.session is client.session
    assert audit.events[0]["metadata"]["version"] == 1


@pytest.mark.asyncio
async def test_conversation_append_rolls_back_when_audit_insert_fails():
    collection = Collection()
    client = FakeClient()
    store = MongoConversationStore(collection, client, FakeProjects())
    created = await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="Append rollback",
    )
    with pytest.raises(PyMongoError, match="audit insert failed"):
        await store.append(
            organization_id="org-a", project_id="project-a",
            owner_issuer="https://id.example/", owner_subject="alice",
            conversation_id=created["conversation_id"], role="user",
            content="Must roll back", expected_version=0,
            audit_store=FakeAudit(fail=True),
            audit_event={
                "organization_id": "org-a",
                "actor_issuer": "https://id.example/",
                "actor_subject": "alice",
                "action": "nexus.conversation.message.append",
                "target_type": "nexus_conversation",
                "target_id": created["conversation_id"],
                "outcome": "success",
                "request_id": "request-append-fail",
            },
        )
    persisted = await store.get_for_owner(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice",
        conversation_id=created["conversation_id"],
    )
    assert client.session.failed is True
    assert persisted["version"] == 0
    assert persisted["messages"] == []



@pytest.mark.asyncio
async def test_project_deletion_conversation_cleanup_is_bounded_and_audited():
    collection = Collection()
    store = make_store(collection)
    audit = FakeAudit()
    for title in ("One", "Two", "Three"):
        await store.create(
            organization_id="org-a", project_id="project-a",
            owner_issuer="https://id.example/", owner_subject="alice", title=title,
        )

    first = await store.delete_project_for_deletion(
        organization_id="org-a", project_id="project-a",
        audit_store=audit, limit=2,
    )

    assert first == {"deleted": 2, "remaining": 1, "complete": False}
    assert len(collection.documents) == 1
    assert audit.events[0]["action"] == "project.deletion.conversation_purge_batch"
    assert audit.events[0]["metadata"]["remaining"] == 1

    second = await store.delete_project_for_deletion(
        organization_id="org-a", project_id="project-a",
        audit_store=audit, limit=2,
    )

    assert second == {"deleted": 1, "remaining": 0, "complete": True}
    assert collection.documents == {}


@pytest.mark.asyncio
async def test_project_deletion_conversation_cleanup_requires_tombstone():
    collection = Collection()
    store = make_store(collection)

    class ActiveProject:
        async def find_one(self, *_args, **_kwargs):
            return {"status": "active"}

        async def update_one(self, *_args, **_kwargs):
            return type("Result", (), {"matched_count": 1})()

    store._projects = ActiveProject()

    with pytest.raises(ValueError, match="tombstone"):
        await store.delete_project_for_deletion(
            organization_id="org-a", project_id="project-a",
            audit_store=FakeAudit(),
        )


@pytest.mark.asyncio
async def test_project_deletion_conversation_cleanup_rolls_back_when_audit_fails():
    collection = Collection()
    store = make_store(collection)
    await store.create(
        organization_id="org-a", project_id="project-a",
        owner_issuer="https://id.example/", owner_subject="alice", title="Keep on rollback",
    )

    with pytest.raises(PyMongoError):
        await store.delete_project_for_deletion(
            organization_id="org-a", project_id="project-a",
            audit_store=FakeAudit(fail=True),
        )

    assert len(collection.documents) == 1
