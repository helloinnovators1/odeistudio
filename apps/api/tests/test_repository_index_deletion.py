from __future__ import annotations

from types import SimpleNamespace

import pytest

from odei_api.services.repository_index_store import MongoRepositoryIndexStore


class FakeSession:
    async def __aenter__(self):
        return self
    async def __aexit__(self, *_):
        return False
    async def start_transaction(self):
        return self


class FakeClient:
    def start_session(self):
        return FakeSession()


class FakeAuditStore:
    def __init__(self):
        self.events = []

    async def append(self, **event):
        self.events.append(event)


class Collection:
    def __init__(self, rows=None):
        self.rows = list(rows or [])
        self.queries = []

    async def find_one(self, query, **_kwargs):
        for row in self.rows:
            matched = True
            for key, value in query.items():
                if isinstance(value, dict) and "$in" in value:
                    matched = row.get(key) in value["$in"]
                else:
                    matched = row.get(key) == value
                if not matched:
                    break
            if matched:
                return row
        return None

    async def delete_one(self, query, **_kwargs):
        self.queries.append(query)
        before = len(self.rows)
        self.rows = [row for row in self.rows if not all(row.get(k) == v for k, v in query.items())]
        return SimpleNamespace(deleted_count=before-len(self.rows))

    async def delete_many(self, query, **_kwargs):
        self.queries.append(query)
        before = len(self.rows)
        self.rows = [row for row in self.rows if not all(row.get(k) == v for k, v in query.items())]
        return SimpleNamespace(deleted_count=before-len(self.rows))


class Database:
    def __init__(self):
        self.client = FakeClient()
        self.collections = {}
        for name in (
            "repository_index_state", "repository_index_files",
            "repository_index_symbols", "repository_index_references",
            "repository_index_imports", "repository_index_chunks",
        ):
            self.collections[name] = Collection([
                {"organization_id": "org-a", "project_id": "project-a", "revision_id": "old"},
                {"organization_id": "org-a", "project_id": "project-a", "revision_id": "active"},
                {"organization_id": "org-b", "project_id": "project-a", "revision_id": "other-tenant"},
                {"organization_id": "org-a", "project_id": "project-b", "revision_id": "other-project"},
            ])
        self.collections["projects"] = Collection([
            {"organization_id": "org-a", "project_id": "project-a", "status": "active"},
        ])
        self.collections["execution_runs"] = Collection()
        async def update_one(query, update, **_kwargs):
            return SimpleNamespace(matched_count=1)
        self.collections["projects"].update_one = update_one

    def __getitem__(self, name):
        return self.collections[name]


@pytest.mark.asyncio
async def test_delete_project_index_removes_all_revisions_without_cross_tenant_deletion():
    database = Database()
    store = MongoRepositoryIndexStore(database)

    deleted = await store.delete_project_index(organization_id="org-a", project_id="project-a")

    assert deleted == {
        "state": 2, "files": 2, "symbols": 2, "references": 2,
        "imports": 2, "chunks": 2,
    }
    for name, collection in database.collections.items():
        if name == "projects":
            continue
        assert collection.rows == [
            {"organization_id": "org-b", "project_id": "project-a", "revision_id": "other-tenant"},
            {"organization_id": "org-a", "project_id": "project-b", "revision_id": "other-project"},
        ]
        assert collection.queries == [{
            "organization_id": "org-a", "project_id": "project-a",
        }]


@pytest.mark.asyncio
async def test_delete_project_index_is_idempotent():
    database = Database()
    store = MongoRepositoryIndexStore(database)
    first = await store.delete_project_index(organization_id="org-a", project_id="project-a")
    second = await store.delete_project_index(organization_id="org-a", project_id="project-a")
    assert sum(first.values()) == 12
    assert sum(second.values()) == 0


@pytest.mark.asyncio
async def test_delete_project_index_rejects_empty_scope():
    store = MongoRepositoryIndexStore(Database())
    with pytest.raises(ValueError):
        await store.delete_project_index(organization_id="", project_id="project-a")


@pytest.mark.asyncio
async def test_delete_project_index_for_deletion_requires_tombstone_and_execution_drain():
    database = Database()
    database.collections["projects"].rows[0]["status"] = "deleting"
    database.collections["execution_runs"].rows.append({
        "organization_id": "org-a", "project_id": "project-a", "status": "running",
    })
    audit = FakeAuditStore()
    store = MongoRepositoryIndexStore(database)

    blocked = await store.delete_project_index_for_deletion(
        organization_id="org-a", project_id="project-a", audit_store=audit,
    )
    assert blocked["active_runs_remaining"] == 1
    assert sum(blocked.values()) == 1
    assert database.collections["repository_index_state"].rows

    database.collections["execution_runs"].rows.clear()
    deleted = await store.delete_project_index_for_deletion(
        organization_id="org-a", project_id="project-a", audit_store=audit,
    )
    assert deleted == {
        "state": 2, "files": 2, "symbols": 2, "references": 2,
        "imports": 2, "chunks": 2, "active_runs_remaining": 0,
    }
    assert len(audit.events) == 1
    assert audit.events[0]["action"] == "project.deletion.repository_index_purge"
    for name, collection in database.collections.items():
        if name in {"projects", "execution_runs"}:
            continue
        assert len(collection.rows) == 2
        assert all(row["organization_id"] == "org-b" or row["project_id"] == "project-b"
                   for row in collection.rows)

