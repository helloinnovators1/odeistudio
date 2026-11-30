from __future__ import annotations

from types import SimpleNamespace

import pytest

from odei_api.services.repository_index_store import MongoRepositoryIndexStore


class Cursor:
    def __init__(self, rows):
        self.rows = list(rows)

    def limit(self, count):
        self.rows = self.rows[:count]
        return self

    async def to_list(self, length):
        return self.rows[:length]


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
        self.rows = [dict(row) for row in (rows or [])]
        for index, row in enumerate(self.rows):
            row.setdefault("_id", f"row-{index}")
        self.queries = []

    @staticmethod
    def _matches(row, query):
        for key, value in query.items():
            if isinstance(value, dict) and "$in" in value:
                if row.get(key) not in value["$in"]:
                    return False
            elif row.get(key) != value:
                return False
        return True

    async def find_one(self, query, **_kwargs):
        return next((row for row in self.rows if self._matches(row, query)), None)

    def find(self, query, **_kwargs):
        return Cursor([row for row in self.rows if self._matches(row, query)])

    async def count_documents(self, query, **_kwargs):
        return sum(1 for row in self.rows if self._matches(row, query))

    async def delete_one(self, query, **_kwargs):
        self.queries.append(query)
        before = len(self.rows)
        self.rows = [row for row in self.rows if not self._matches(row, query)]
        return SimpleNamespace(deleted_count=before-len(self.rows))

    async def delete_many(self, query, **_kwargs):
        self.queries.append(query)
        before = len(self.rows)
        self.rows = [row for row in self.rows if not self._matches(row, query)]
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
        self.collections["nexus_parallel_jobs"] = Collection()
        self.collections["nexus_repository_merge_approvals"] = Collection()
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
    for name in (
        "repository_index_state", "repository_index_files", "repository_index_symbols",
        "repository_index_references", "repository_index_imports", "repository_index_chunks",
    ):
        collection = database.collections[name]
        assert collection.rows == [
            {"organization_id": "org-b", "project_id": "project-a", "revision_id": "other-tenant", "_id": "row-2"},
            {"organization_id": "org-a", "project_id": "project-b", "revision_id": "other-project", "_id": "row-3"},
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
    assert blocked["files_remaining"] == 2
    assert database.collections["repository_index_state"].rows

    database.collections["execution_runs"].rows.clear()
    database.collections["nexus_parallel_jobs"].rows.append({
        "organization_id": "org-a", "project_id": "project-a", "status": "leased",
    })
    blocked_jobs = await store.delete_project_index_for_deletion(
        organization_id="org-a", project_id="project-a", audit_store=audit,
    )
    assert blocked_jobs["active_jobs_remaining"] == 1
    assert blocked_jobs["files_remaining"] == 2
    database.collections["nexus_parallel_jobs"].rows.clear()
    database.collections["nexus_repository_merge_approvals"].rows.append({
        "organization_id": "org-a", "project_id": "project-a", "status": "consuming",
    })
    blocked_merge = await store.delete_project_index_for_deletion(
        organization_id="org-a", project_id="project-a", audit_store=audit,
    )
    assert blocked_merge["active_merges_remaining"] == 1
    assert blocked_merge["files_remaining"] == 2
    database.collections["nexus_repository_merge_approvals"].rows.clear()

    first_batch = await store.delete_project_index_for_deletion(
        organization_id="org-a", project_id="project-a", audit_store=audit, limit=1,
    )
    assert first_batch["files"] == 1
    assert first_batch["files_remaining"] == 1
    second_batch = await store.delete_project_index_for_deletion(
        organization_id="org-a", project_id="project-a", audit_store=audit, limit=1,
    )
    assert second_batch["files"] == 1
    assert second_batch["files_remaining"] == 0
    assert second_batch["active_runs_remaining"] == 0
    assert len(audit.events) == 2
    assert all(event["action"] == "project.deletion.repository_index_purge_batch" for event in audit.events)
    for name in (
        "repository_index_state", "repository_index_files",
        "repository_index_symbols", "repository_index_references",
        "repository_index_imports", "repository_index_chunks",
    ):
        collection = database.collections[name]
        assert len(collection.rows) == 2
        assert all(row["organization_id"] == "org-b" or row["project_id"] == "project-b"
                   for row in collection.rows)

