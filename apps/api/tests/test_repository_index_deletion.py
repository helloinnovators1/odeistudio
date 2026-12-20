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


class Collection:
    def __init__(self, rows=None):
        self.rows = list(rows or [])
        self.queries = []

    async def find_one(self, query, **_kwargs):
        return next(
            (row for row in self.rows if all(row.get(k) == v for k, v in query.items())),
            None,
        )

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
async def test_delete_project_index_can_clean_deleting_project_when_explicitly_allowed():
    database = Database()
    database.collections["projects"].rows[0]["status"] = "deleting"
    store = MongoRepositoryIndexStore(database)

    deleted = await store.delete_project_index(
        organization_id="org-a", project_id="project-a", allow_deleting=True,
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
        await store.delete_project_index(organization_id="", project_id="project-a")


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
@pytest.mark.parametrize("limit", [0, -1, 101, True, 1.5, "10"])
async def test_symbol_search_rejects_unbounded_or_non_integer_limits_before_database_access(limit):
    store = object.__new__(MongoRepositoryIndexStore)
    with pytest.raises(ValueError, match="symbol search limit"):
        await store.search_symbols(
            organization_id="org", project_id="project", name="Widget", limit=limit,
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("limit", [0, -1, 201, True, 1.5, "10"])
async def test_reference_search_rejects_unbounded_or_non_integer_limits_before_database_access(limit):
    store = object.__new__(MongoRepositoryIndexStore)
    with pytest.raises(ValueError, match="reference search limit"):
        await store.search_references(
            organization_id="org", project_id="project", name="Widget", limit=limit,
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("limit", [0, -1, 2001, True, 1.5, "10"])
async def test_dependency_graph_rejects_unbounded_or_non_integer_limits_before_database_access(limit):
    store = object.__new__(MongoRepositoryIndexStore)
    with pytest.raises(ValueError, match="dependency graph limit"):
        await store.dependency_graph(
            organization_id="org", project_id="project", limit=limit,
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ["search_symbols", "search_references"])
@pytest.mark.parametrize("name", ["", "x" * 257, None])
async def test_repository_name_search_rejects_empty_or_oversized_names(method, name):
    store = object.__new__(MongoRepositoryIndexStore)
    with pytest.raises(ValueError, match="name is invalid"):
        await getattr(store, method)(
            organization_id="org", project_id="project", name=name,
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("limit", [0, 51, True, 1.5, "10"])
async def test_semantic_search_rejects_invalid_limits_before_database_access(limit, monkeypatch):
    store = object.__new__(MongoRepositoryIndexStore)

    async def unexpected_database_access(**_kwargs):
        raise AssertionError("invalid semantic-search limits must fail before database access")

    monkeypatch.setattr(store, "get_active_chunks", unexpected_database_access)
    with pytest.raises(ValueError, match="semantic search limit"):
        await store.search_semantic(
            organization_id="org", project_id="project",
            query_embedding=[0.1, 0.2], limit=limit,
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("embedding", [
    [],
    (),
    [True, 0.2],
    [float("nan"), 0.2],
    [float("inf"), 0.2],
    [1_000_001.0, 0.2],
    [10 ** 1000, 0.2],
    [0.1] * 4097,
])
async def test_semantic_search_rejects_invalid_vectors_before_database_access(embedding, monkeypatch):
    store = object.__new__(MongoRepositoryIndexStore)

    async def unexpected_database_access(**_kwargs):
        raise AssertionError("invalid embeddings must fail before database access")

    monkeypatch.setattr(store, "get_active_chunks", unexpected_database_access)
    with pytest.raises(ValueError, match="query embedding"):
        await store.search_semantic(
            organization_id="org", project_id="project", query_embedding=embedding,
        )


@pytest.mark.asyncio
async def test_semantic_search_uses_stable_norm_and_skips_invalid_stored_vectors(monkeypatch):
    store = object.__new__(MongoRepositoryIndexStore)

    async def active_chunks(**_kwargs):
        return [
            {
                "embedding": [True, 0.0], "path": "bad-bool.py",
                "line_start": 1, "text": "invalid", "sha256": "bad",
                "revision": 1, "snapshot_id": "snapshot",
            },
            {
                "embedding": [1_000_001.0, 0.0], "path": "bad-range.py",
                "line_start": 1, "text": "invalid", "sha256": "bad",
                "revision": 1, "snapshot_id": "snapshot",
            },
            {
                "embedding": [3.0, 4.0], "path": "valid.py",
                "line_start": 2, "text": "valid vector", "sha256": "ok",
                "revision": 2, "snapshot_id": "snapshot",
            },
        ]

    monkeypatch.setattr(store, "get_active_chunks", active_chunks)
    results = await store.search_semantic(
        organization_id="org", project_id="project",
        query_embedding=[3.0, 4.0],
    )

    assert len(results) == 1
    assert results[0]["path"] == "valid.py"
    assert results[0]["score"] == 1.0
