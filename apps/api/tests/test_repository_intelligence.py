from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from pymongo.errors import PyMongoError

from odei_api.services.repository_analysis import analyze_repository
from odei_api.services.repository_index_store import MongoRepositoryIndexStore


def test_python_symbols_references_and_import_edges_are_extracted():
    result = analyze_repository([
        {
            "path": "src/service.py",
            "content": "import os\n\nclass Worker:\n    def run(self):\n        return build()\n",
        },
        {
            "path": "src/build.py",
            "content": "def build():\n    return 'ready'\n",
        },
    ])
    symbols = {(item["name"], item["kind"], item["path"]) for item in result["symbols"]}
    assert ("Worker", "class", "src/service.py") in symbols
    assert ("run", "function", "src/service.py") in symbols
    assert ("build", "function", "src/build.py") in symbols
    assert any(
        item["name"] == "build" and item["path"] == "src/service.py"
        for item in result["references"]
    )
    assert {"path": "src/service.py", "module": "os"} in result["imports"]


def test_javascript_symbols_imports_and_cross_file_references_are_extracted():
    result = analyze_repository([
        {
            "path": "src/worker.js",
            "content": "export function startWorker() { return true; }\n",
        },
        {
            "path": "src/main.js",
            "content": "import { startWorker } from './worker.js';\nstartWorker();\n",
        },
    ])
    assert any(
        item["name"] == "startWorker" and item["kind"] == "function"
        and item["path"] == "src/worker.js"
        for item in result["symbols"]
    )
    assert {"path": "src/main.js", "module": "./worker.js"} in result["imports"]
    assert any(
        item["name"] == "startWorker" and item["path"] == "src/main.js"
        and item["line"] == 2
        for item in result["references"]
    )


def test_retrieval_chunks_are_bounded_and_report_truncation():
    result = analyze_repository([
        {"path": "a.py", "content": "\n".join(f"line_{i}" for i in range(1, 40))},
        {"path": "b.py", "content": "\n".join(f"other_{i}" for i in range(1, 40))},
    ], max_chunks=1)
    assert len(result["chunks"]) == 1
    assert result["chunk_limit_reached"] is True
    assert result["chunks"][0]["line_start"] == 1


class Cursor:
    def __init__(self, rows):
        self.rows = list(rows)

    def sort(self, *_args):
        return self

    def limit(self, count):
        self.rows = self.rows[:count]
        return self

    async def to_list(self, length):
        return self.rows[:length]


class Collection:
    def __init__(self, rows=None):
        self.rows = list(rows or [])
        self.last_query = None

    async def find_one(self, query):
        self.last_query = query
        for row in self.rows:
            if all(
                row.get(key) > value["$gt"] if isinstance(value, dict) and "$gt" in value
                else row.get(key) == value
                for key, value in query.items()
            ):
                return row
        return None

    def find(self, query, *_args):
        self.last_query = query
        return Cursor([
            row for row in self.rows
            if all(row.get(key) == value for key, value in query.items())
        ])


class Database:
    def __init__(self, collections):
        self.collections = collections
        self.client = object()
        self.collections.setdefault("projects", Collection())

    def __getitem__(self, key):
        return self.collections.setdefault(key, Collection())


async def test_semantic_search_is_revision_and_tenant_scoped():
    expires = datetime.now(timezone.utc) + timedelta(days=1)
    database = Database({
        "repository_index_state": Collection([{
            "organization_id": "org-a", "project_id": "project-a",
            "revision": 4, "revision_id": "revision-a", "expires_at": expires,
        }]),
        "repository_index_chunks": Collection([
            {
                "organization_id": "org-a", "project_id": "project-a",
                "revision_id": "revision-a", "path": "src/a.py",
                "chunk_index": 0, "line_start": 3, "text": "closest",
                "embedding": [1.0, 0.0], "sha256": "a" * 64,
                "revision": 4, "snapshot_id": "snapshot-a",
            },
            {
                "organization_id": "org-a", "project_id": "project-a",
                "revision_id": "revision-a", "path": "src/b.py",
                "chunk_index": 0, "line_start": 1, "text": "orthogonal",
                "embedding": [0.0, 1.0], "sha256": "b" * 64,
                "revision": 4, "snapshot_id": "snapshot-a",
            },
            {
                "organization_id": "org-b", "project_id": "project-a",
                "revision_id": "revision-a", "path": "private.py",
                "chunk_index": 0, "line_start": 1, "text": "other tenant",
                "embedding": [1.0, 0.0], "sha256": "c" * 64,
                "revision": 4, "snapshot_id": "snapshot-b",
            },
        ]),
    })
    store = MongoRepositoryIndexStore(database)
    results = await store.search_semantic(
        organization_id="org-a", project_id="project-a",
        query_embedding=[1.0, 0.0], limit=2,
    )
    assert [item["path"] for item in results] == ["src/a.py", "src/b.py"]
    assert results[0]["score"] == 1.0
    assert database["repository_index_chunks"].last_query == {
        "organization_id": "org-a", "project_id": "project-a",
        "revision_id": "revision-a",
    }


def test_cross_file_reference_analysis_has_a_repository_wide_cap():
    call_lines = "target()\n" * 5_000
    files = [{"path": "defs.py", "content": "def target():\n    return None\n"}]
    files.extend(
        {"path": f"caller_{index}.py", "content": call_lines}
        for index in range(11)
    )
    result = analyze_repository(files)
    assert len(result["references"]) == 50_000
    assert result["analysis_truncated"] is True

class Transaction:
    def __init__(self):
        self.failed = False

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, _exc, _tb):
        self.failed = exc_type is not None
        return False


class Session:
    def __init__(self):
        self.transaction = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, _exc_type, _exc, _tb):
        return False

    async def start_transaction(self):
        self.transaction = Transaction()
        return self.transaction


class Client:
    def __init__(self):
        self.session = None

    def start_session(self):
        self.session = Session()
        return self.session


class DeletionCollection:
    def __init__(self, client, name):
        self.client = client
        self.name = name
        self.sessions = []

    async def update_one(self, _query, _update, *, session):
        self.sessions.append(session)
        return SimpleNamespace(matched_count=1)

    async def delete_one(self, _query, *, session):
        self.sessions.append(session)
        return SimpleNamespace(deleted_count=1)

    async def delete_many(self, _query, *, session):
        self.sessions.append(session)
        return SimpleNamespace(deleted_count=2)


class DeletionDatabase:
    def __init__(self):
        self.client = Client()
        self.collections = {
            name: DeletionCollection(self.client, name)
            for name in (
                "projects", "repository_index_state", "repository_index_files",
                "repository_index_symbols", "repository_index_references",
                "repository_index_imports", "repository_index_chunks",
                "execution_runs", "nexus_parallel_jobs",
                "nexus_repository_merge_approvals",
            )
        }

    def __getitem__(self, key):
        return self.collections[key]


class TransactionalAudit:
    def __init__(self, *, fail=False):
        self.fail = fail
        self.session = None
        self.event = None

    async def append(self, **event):
        self.session = event.pop("session")
        self.event = event
        if self.fail:
            raise PyMongoError("audit insert failed")


@pytest.mark.asyncio
async def test_repository_index_delete_commits_audit_in_same_transaction():
    database = DeletionDatabase()
    store = MongoRepositoryIndexStore(database)
    audit = TransactionalAudit()
    deleted = await store.delete_project_index(
        organization_id="org-1", project_id="project-1",
        audit_store=audit,
        audit_event={
            "organization_id": "org-1",
            "actor_issuer": "https://identity.example/",
            "actor_subject": "owner",
            "action": "repository.index.delete",
            "target_type": "project",
            "target_id": "project-1",
            "outcome": "success",
            "request_id": "request-1",
            "metadata": {"scope": "all_revisions"},
        },
    )
    session = database.client.session
    assert audit.session is session
    assert audit.event["metadata"]["deleted_collections"] == deleted
    touched_collections = (
        "projects", "repository_index_state", "repository_index_files",
        "repository_index_symbols", "repository_index_references",
        "repository_index_imports", "repository_index_chunks",
    )
    assert all(
        call_session is session
        for name in touched_collections
        for call_session in database.collections[name].sessions
    )
    assert session.transaction.failed is False


@pytest.mark.asyncio
async def test_repository_index_delete_aborts_when_audit_insert_fails():
    database = DeletionDatabase()
    store = MongoRepositoryIndexStore(database)
    audit = TransactionalAudit(fail=True)
    with pytest.raises(PyMongoError, match="audit insert failed"):
        await store.delete_project_index(
            organization_id="org-1", project_id="project-1",
            audit_store=audit,
            audit_event={
                "organization_id": "org-1",
                "actor_issuer": "https://identity.example/",
                "actor_subject": "owner",
                "action": "repository.index.delete",
                "target_type": "project",
                "target_id": "project-1",
                "outcome": "success",
                "request_id": "request-2",
                "metadata": {"scope": "all_revisions"},
            },
        )
    assert audit.session is database.client.session
    assert database.client.session.transaction.failed is True

