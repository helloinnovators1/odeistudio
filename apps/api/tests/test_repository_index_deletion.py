from __future__ import annotations

from types import SimpleNamespace

import pytest

from odei_api.services.repository_index_store import MongoRepositoryIndexStore


class Audit:
    def __init__(self):
        self.events = []

    async def append(self, **event):
        self.events.append(event)


def audit_kwargs():
    return {
        "audit_store": Audit(),
        "audit_event": {
            "organization_id": "org-a",
            "actor_issuer": "https://identity.example/",
            "actor_subject": "owner",
            "action": "repository.index.delete",
            "target_type": "project",
            "target_id": "project-a",
            "outcome": "success",
            "request_id": "request-1",
        },
    }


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


class Cursor:
    def __init__(self, rows):
        self.rows = list(rows)

    def limit(self, count):
        self.rows = self.rows[:count]
        return self

    async def to_list(self, length):
        return self.rows[:length]


class Collection:
    def __init__(self, rows=None):
        self.rows = list(rows or [])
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
            "execution_runs", "nexus_parallel_jobs", "nexus_repository_merge_approvals",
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
        async def update_one(query, update, **_kwargs):
            project = self.collections["projects"].rows[0]
            matched = (
                project.get("organization_id") == query.get("organization_id")
                and project.get("project_id") == query.get("project_id")
                and (
                    project.get("status") == query.get("status")
                    if not isinstance(query.get("status"), dict)
                    else project.get("status") in query["status"].get("$in", [])
                )
            )
            if matched:
                project["lifecycle_write_seq"] = project.get("lifecycle_write_seq", 0) + 1
            return SimpleNamespace(matched_count=1 if matched else 0)
        self.collections["projects"].update_one = update_one

    def __getitem__(self, name):
        return self.collections[name]


@pytest.mark.asyncio
async def test_delete_project_index_removes_all_revisions_without_cross_tenant_deletion():
    database = Database()
    store = MongoRepositoryIndexStore(database)

    audit = audit_kwargs()
    deleted = await store.delete_project_index(
        organization_id="org-a", project_id="project-a", **audit,
    )

    assert audit["audit_store"].events[0]["metadata"]["deleted_collections"] == deleted
    assert deleted == {
        "state": 2, "files": 2, "symbols": 2, "references": 2,
        "imports": 2, "chunks": 2,
    }
    index_collection_names = (
        "repository_index_state", "repository_index_files",
        "repository_index_symbols", "repository_index_references",
        "repository_index_imports", "repository_index_chunks",
    )
    for name in index_collection_names:
        collection = database.collections[name]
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
    first = await store.delete_project_index(organization_id="org-a", project_id="project-a", **audit_kwargs())
    second = await store.delete_project_index(organization_id="org-a", project_id="project-a", **audit_kwargs())
    assert sum(first.values()) == 12
    assert sum(second.values()) == 0


@pytest.mark.asyncio
async def test_delete_project_index_can_clean_deleting_project_when_explicitly_allowed():
    database = Database()
    database.collections["projects"].rows[0]["status"] = "deleting"
    store = MongoRepositoryIndexStore(database)

    deleted = await store.delete_project_index(
        organization_id="org-a", project_id="project-a",
        allow_deleting=True, **audit_kwargs(),
    )

    assert sum(deleted.values()) == 12
    for name in (
        "repository_index_state", "repository_index_files",
        "repository_index_symbols", "repository_index_references",
        "repository_index_imports", "repository_index_chunks",
    ):
        assert database.collections[name].rows == [
            {"organization_id": "org-b", "project_id": "project-a", "revision_id": "other-tenant"},
            {"organization_id": "org-a", "project_id": "project-b", "revision_id": "other-project"},
        ]


@pytest.mark.asyncio
async def test_delete_project_index_rejects_empty_scope():
    store = MongoRepositoryIndexStore(Database())
    with pytest.raises(ValueError):
        await store.delete_project_index(organization_id="", project_id="project-a", **audit_kwargs())


@pytest.mark.asyncio
async def test_unpublished_index_revision_cleanup_is_tenant_scoped_and_lifecycle_fenced():
    database = Database()
    database.collections["repository_index_state"].rows = []
    store = MongoRepositoryIndexStore(database)

    await store._cleanup_unpublished_revision("org-a", "project-a", "old")

    project = database.collections["projects"].rows[0]
    assert project["lifecycle_write_seq"] == 1
    for name in (
        "repository_index_files", "repository_index_symbols",
        "repository_index_references", "repository_index_imports",
        "repository_index_chunks",
    ):
        rows = database.collections[name].rows
        assert all(row["revision_id"] != "old" for row in rows)
        assert len(rows) == 3
        assert database.collections[name].queries == [{
            "organization_id": "org-a",
            "project_id": "project-a",
            "revision_id": "old",
        }]


@pytest.mark.asyncio
async def test_unpublished_index_revision_cleanup_skips_active_revision():
    database = Database()
    store = MongoRepositoryIndexStore(database)

    await store._cleanup_unpublished_revision("org-a", "project-a", "old")

    assert database.collections["projects"].rows[0]["lifecycle_write_seq"] == 1
    for name in (
        "repository_index_files", "repository_index_symbols",
        "repository_index_references", "repository_index_imports",
        "repository_index_chunks",
    ):
        assert database.collections[name].queries == []


@pytest.mark.asyncio
async def test_unpublished_index_cleanup_does_not_write_after_project_is_closed():
    database = Database()
    database.collections["projects"].rows[0]["status"] = "deleted"
    database.collections["repository_index_state"].rows = []
    store = MongoRepositoryIndexStore(database)

    await store._cleanup_unpublished_revision("org-a", "project-a", "orphan")

    for name in (
        "repository_index_files", "repository_index_symbols",
        "repository_index_references", "repository_index_imports",
        "repository_index_chunks",
    ):
        assert database.collections[name].queries == []


@pytest.mark.asyncio
async def test_delete_project_index_for_deletion_requires_tombstone_and_execution_drain():
    database = Database()
    for collection_name, collection in database.collections.items():
        if collection_name != "projects":
            for index, row in enumerate(collection.rows):
                row["_id"] = f"{collection_name}-{index}"
    database.collections["projects"].rows[0]["status"] = "deleting"
    database.collections["execution_runs"].rows.clear()
    database.collections["nexus_parallel_jobs"].rows.clear()
    database.collections["nexus_repository_merge_approvals"].rows.clear()
    database.collections["execution_runs"].rows.append({
        "organization_id": "org-a", "project_id": "project-a", "status": "running",
    })
    audit = Audit()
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