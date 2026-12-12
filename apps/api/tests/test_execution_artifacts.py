from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock

import pytest

import odei_api.services.execution_artifacts as artifact_module
from odei_api.services import execution_artifacts as artifacts_module
from odei_api.services.execution_artifacts import (
    ExecutionArtifactStoreError,
    MongoExecutionArtifactStore,
)


class _AsyncContext:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return False


class _Session(_AsyncContext):
    async def start_transaction(self):
        return _AsyncContext()


class _Cursor:
    def __init__(self, rows):
        self.rows = rows

    def sort(self, *_args):
        return self

    def limit(self, *_args):
        return self

    async def to_list(self, *, length):
        return self.rows[:length]


@pytest.mark.asyncio
async def test_artifact_retention_fences_project_and_resumes_blob_cleanup(monkeypatch):
    old = datetime.now(timezone.utc) - timedelta(days=60)
    row = {
        "_id": "artifact-1",
        "organization_id": "org-a",
        "project_id": "project-a",
        "run_id": "run-a",
        "stdout_blob_id": "stdout-1",
        "stderr_blob_id": "stderr-1",
        "created_at": old,
        "state": "available",
    }
    metadata = Mock()
    metadata.find.return_value = _Cursor([row])
    metadata.update_one = AsyncMock(return_value=Mock(matched_count=1))
    metadata.delete_one = AsyncMock(return_value=Mock(deleted_count=1))
    runs = Mock()
    runs.find_one = AsyncMock(return_value=None)
    projects = Mock()
    projects.update_one = AsyncMock(return_value=Mock(matched_count=1))
    client = Mock()
    client.start_session = Mock(return_value=_Session())
    database = MagicMock()
    database.__getitem__.side_effect = {
        "execution_artifacts": metadata,
        "execution_artifact_upload_intents": Mock(),
        "execution_runs": runs,
        "projects": projects,
        "audit_events": Mock(),
        "execution_stdout.files": Mock(),
        "execution_stdout.chunks": Mock(),
        "execution_stderr.files": Mock(),
        "execution_stderr.chunks": Mock(),
    }.__getitem__
    monkeypatch.setattr(
        artifact_module, "AsyncGridFSBucket",
        lambda *_args, **_kwargs: SimpleNamespace(delete=AsyncMock()),
    )
    store = MongoExecutionArtifactStore(database)
    store._client = client
    store._stdout.delete = AsyncMock()
    store._stderr.delete = AsyncMock()

    assert await store.delete_expired(retention_days=30, limit=10) == 1

    fence_query, fence_update = projects.update_one.await_args.args[:2]
    assert fence_query == {
        "organization_id": "org-a",
        "project_id": "project-a",
        "status": {"$in": ["active", "deleting"]},
    }
    assert fence_update == {"$inc": {"lifecycle_write_seq": 1}}
    assert metadata.update_one.await_args.kwargs["session"] is not None
    assert metadata.update_one.await_args.args[0]["organization_id"] == "org-a"
    assert metadata.update_one.await_args.args[0]["project_id"] == "project-a"
    assert metadata.update_one.await_args.args[1]["$set"]["state"] == "deleting"
    store._stdout.delete.assert_awaited_once_with("stdout-1")
    store._stderr.delete.assert_awaited_once_with("stderr-1")
    assert metadata.delete_one.await_args.args[0]["state"] == "deleting"


@pytest.mark.asyncio
async def test_artifact_retention_does_not_delete_blobs_for_active_run(monkeypatch):
    old = datetime.now(timezone.utc) - timedelta(days=60)
    row = {
        "_id": "artifact-2",
        "organization_id": "org-b",
        "project_id": "project-b",
        "run_id": "run-b",
        "stdout_blob_id": "stdout-2",
        "stderr_blob_id": "stderr-2",
        "created_at": old,
        "state": "available",
    }
    metadata = Mock()
    metadata.find.return_value = _Cursor([row])
    metadata.update_one = AsyncMock()
    metadata.delete_one = AsyncMock()
    runs = Mock()
    runs.find_one = AsyncMock(return_value={"_id": "run-b", "status": "running"})
    projects = Mock()
    projects.update_one = AsyncMock(return_value=Mock(matched_count=1))
    client = Mock()
    client.start_session = Mock(return_value=_Session())
    database = MagicMock()
    database.__getitem__.side_effect = {
        "execution_artifacts": metadata,
        "execution_artifact_upload_intents": Mock(),
        "execution_runs": runs,
        "projects": projects,
        "audit_events": Mock(),
        "execution_stdout.files": Mock(),
        "execution_stdout.chunks": Mock(),
        "execution_stderr.files": Mock(),
        "execution_stderr.chunks": Mock(),
    }.__getitem__
    monkeypatch.setattr(
        artifact_module, "AsyncGridFSBucket",
        lambda *_args, **_kwargs: SimpleNamespace(delete=AsyncMock()),
    )
    store = MongoExecutionArtifactStore(database)
    store._client = client
    store._stdout.delete = AsyncMock()
    store._stderr.delete = AsyncMock()

    assert await store.delete_expired(retention_days=30, limit=10) == 0
    metadata.update_one.assert_not_awaited()
    metadata.delete_one.assert_not_awaited()
    store._stdout.delete.assert_not_awaited()
    store._stderr.delete.assert_not_awaited()


class FakeTransaction:
    def __init__(self, client):
        self.client = client

    async def __aenter__(self):
        if self.client.fail_before_transaction:
            raise RuntimeError("injected transaction start failure")
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        if (
            exc_type is None and self.client.fail_after_commit
            and self.client.transaction_count == self.client.fail_after_commit_on
        ):
            raise RuntimeError("injected lost commit acknowledgement")
        return False


class FakeSession:
    def __init__(self, client):
        self.client = client

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        return False

    async def start_transaction(self):
        self.client.transaction_count += 1
        return FakeTransaction(self.client)


class FakeClient:
    def __init__(
        self, *, fail_before_transaction=False, fail_after_commit=False,
        fail_after_commit_on=1,
    ):
        self.fail_before_transaction = fail_before_transaction
        self.fail_after_commit = fail_after_commit
        self.fail_after_commit_on = fail_after_commit_on
        self.transaction_count = 0

    def start_session(self):
        return FakeSession(self)


class FakeCollection:
    def __init__(self, *, client=None):
        self.client = client
        self.row = None

    async def create_index(self, *_args, **_kwargs):
        return None

    async def find_one(self, query, **_kwargs):
        if self.row is None:
            return None
        for key, value in query.items():
            if isinstance(value, dict) and "$gt" in value:
                if self.row.get(key) is None or self.row[key] <= value["$gt"]:
                    return None
            elif self.row.get(key) != value:
                return None
        return dict(self.row)

    async def insert_one(self, document, **_kwargs):
        self.row = dict(document)
        return SimpleNamespace(inserted_id=document["_id"])

    async def update_one(self, query, update, **_kwargs):
        if self.row is None or any(
            self.row.get(key) != value
            for key, value in query.items()
            if not isinstance(value, dict)
        ):
            return SimpleNamespace(matched_count=0, modified_count=0)
        for key, value in query.items():
            if (
                isinstance(value, dict) and "$gt" in value
                and (
                    self.row.get(key) is None
                    or self.row[key] <= value["$gt"]
                )
            ):
                return SimpleNamespace(matched_count=0, modified_count=0)
        self.row.update(update.get("$set", {}))
        for key in update.get("$unset", {}):
            self.row.pop(key, None)
        return SimpleNamespace(matched_count=1, modified_count=1)

    async def delete_one(self, query, **_kwargs):
        if self.row and all(self.row.get(key) == value for key, value in query.items()):
            self.row = None
            return SimpleNamespace(deleted_count=1)
        return SimpleNamespace(deleted_count=0)

    async def delete_many(self, *_args, **_kwargs):
        return SimpleNamespace(deleted_count=0)


class FakeProjects:
    async def update_one(self, *_args, **_kwargs):
        return SimpleNamespace(matched_count=1)


class FakeDatabase:
    def __init__(self, client):
        self.client = client
        self.collections = {
            "execution_artifacts": FakeCollection(client=client),
            "execution_artifact_upload_intents": FakeCollection(client=client),
            "execution_runs": FakeCollection(client=client),
            "projects": FakeProjects(),
            "audit_events": FakeCollection(client=client),
            "execution_stdout.files": FakeCollection(client=client),
            "execution_stdout.chunks": FakeCollection(client=client),
            "execution_stderr.files": FakeCollection(client=client),
            "execution_stderr.chunks": FakeCollection(client=client),
        }

    def __getitem__(self, name):
        return self.collections[name]


class FakeBucket:
    def __init__(self, name):
        self.name = name
        self.blobs = {}
        self.deleted = []
        self.before_upload = None

    async def upload_from_stream(self, filename, stream, metadata):
        blob_id = f"{self.name}-{len(self.blobs) + 1}"
        return await self.upload_from_stream_with_id(
            blob_id, filename, stream, metadata,
        )

    async def upload_from_stream_with_id(self, blob_id, filename, stream, metadata):
        if self.before_upload is not None:
            self.before_upload()
        self.blobs[blob_id] = {
            "filename": filename,
            "content": stream.read(),
            "metadata": metadata,
        }
        return blob_id

    async def delete(self, blob_id):
        self.deleted.append(blob_id)
        if blob_id not in self.blobs:
            from gridfs.errors import NoFile
            raise NoFile(blob_id)
        self.blobs.pop(blob_id, None)

    async def open_download_stream(self, blob_id):
        if blob_id not in self.blobs:
            from gridfs.errors import NoFile
            raise NoFile(blob_id)
        return SimpleNamespace(read=lambda: self.blobs[blob_id]["content"])


@pytest.mark.asyncio
async def test_project_artifact_blob_cleanup_reports_real_remaining_counts_when_runs_are_active(monkeypatch):
    client = Mock()
    client.start_session = Mock(return_value=_Session())
    projects = Mock()
    projects.find_one = AsyncMock(return_value={
        "organization_id": "org", "project_id": "project", "status": "deleting",
    })
    projects.update_one = AsyncMock(return_value=Mock(matched_count=1))
    runs = Mock()
    runs.count_documents = AsyncMock(return_value=2)
    intents = Mock()
    intents.count_documents = AsyncMock(side_effect=[0, 0])
    stdout_files = Mock()
    stdout_files.count_documents = AsyncMock(return_value=3)
    stderr_files = Mock()
    stderr_files.count_documents = AsyncMock(return_value=4)
    database = MagicMock()
    database.client = client
    database.__getitem__.side_effect = {
        "execution_artifacts": Mock(),
        "execution_artifact_upload_intents": intents,
        "execution_runs": runs,
        "projects": projects,
        "audit_events": Mock(),
        "execution_stdout.files": stdout_files,
        "execution_stdout.chunks": Mock(),
        "execution_stderr.files": stderr_files,
        "execution_stderr.chunks": Mock(),
    }.__getitem__
    buckets = {
        "execution_stdout": SimpleNamespace(delete=AsyncMock()),
        "execution_stderr": SimpleNamespace(delete=AsyncMock()),
    }
    monkeypatch.setattr(
        artifacts_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: buckets[bucket_name],
    )
    store = MongoExecutionArtifactStore(database)
    store.reconcile_upload_intents = AsyncMock(
        return_value={"committed": 0, "swept": 0, "quarantined": 0, "skipped": 0},
    )

    result = await store.delete_project_blobs_for_deletion(
        organization_id="org", project_id="project", limit=10,
    )

    assert result == {
        "active_runs_remaining": 2,
        "active_uploads_remaining": 0,
        "quarantined_uploads_remaining": 0,
        "stdout_deleted": 0,
        "stderr_deleted": 0,
        "stdout_remaining": 3,
        "stderr_remaining": 4,
        "next_run_id": None,
        "run_scan_complete": False,
        "complete": False,
    }
    buckets["execution_stdout"].delete.assert_not_awaited()
    buckets["execution_stderr"].delete.assert_not_awaited()
    stdout_files.count_documents.assert_awaited_once_with({
        "metadata.organization_id": "org", "metadata.project_id": "project",
    })
    stderr_files.count_documents.assert_awaited_once_with({
        "metadata.organization_id": "org", "metadata.project_id": "project",
    })


@pytest.mark.asyncio
async def test_project_artifact_blob_cleanup_rejects_invalid_tenant_scope_and_bool_limit(monkeypatch):
    client = Mock()
    database = MagicMock()
    database.client = client
    database.__getitem__.side_effect = {
        "execution_artifacts": Mock(),
        "execution_artifact_upload_intents": Mock(),
        "execution_runs": Mock(), "projects": Mock(), "audit_events": Mock(),
        "execution_stdout.files": Mock(), "execution_stdout.chunks": Mock(),
        "execution_stderr.files": Mock(), "execution_stderr.chunks": Mock(),
    }.__getitem__
    monkeypatch.setattr(
        artifacts_module, "AsyncGridFSBucket",
        lambda *_args, **_kwargs: SimpleNamespace(delete=AsyncMock()),
    )
    store = MongoExecutionArtifactStore(database)
    for kwargs in [
        {"organization_id": "org ", "project_id": "project", "limit": 10},
        {"organization_id": "org", "project_id": "project", "limit": True},
    ]:
        with pytest.raises(ValueError, match="arguments are invalid"):
            await store.delete_project_blobs_for_deletion(**kwargs)


def assert_intent_pending(intent):
    assert intent is not None
    assert intent["state"] == "pending"


@pytest.mark.asyncio
async def test_put_preserves_gridfs_blobs_when_metadata_transaction_committed_but_ack_was_lost(monkeypatch):
    client = FakeClient(fail_after_commit=True, fail_after_commit_on=2)
    database = FakeDatabase(client)
    database["execution_runs"].row = {
        "_id": "run", "organization_id": "org", "project_id": "project",
        "task_id": "task", "worker_id": "worker-test", "lease_token": "a" * 32,
        "status": "collecting",
        "lease_expires_at": datetime.now(timezone.utc) + timedelta(minutes=1),
    }
    buckets = {
        "execution_stdout": FakeBucket("stdout"),
        "execution_stderr": FakeBucket("stderr"),
    }
    monkeypatch.setattr(
        artifacts_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: buckets[bucket_name],
    )
    store = MongoExecutionArtifactStore(database)
    await store.initialize()

    buckets["execution_stdout"].before_upload = lambda: assert_intent_pending(
        database["execution_artifact_upload_intents"].row,
    )
    buckets["execution_stderr"].before_upload = lambda: assert_intent_pending(
        database["execution_artifact_upload_intents"].row,
    )
    result = await store.put(
        organization_id="org", project_id="project", task_id="task", run_id="run",
        worker_id="worker-test", lease_token="a" * 32,
        exit_code=0, duration_ms=12, timed_out=False,
        stdout="hello", stderr="warning", stdout_truncated=False, stderr_truncated=False,
    )

    metadata = database["execution_artifacts"].row
    assert result["run_id"] == "run"
    assert metadata is not None
    assert metadata["stdout_blob_id"] in buckets["execution_stdout"].blobs
    assert metadata["stderr_blob_id"] in buckets["execution_stderr"].blobs
    assert buckets["execution_stdout"].blobs[metadata["stdout_blob_id"]]["metadata"] == {
        "organization_id": "org", "project_id": "project", "task_id": "task",
        "run_id": "run", "intent_id": database["execution_artifact_upload_intents"].row["_id"],
        "stream": "stdout",
    }
    assert buckets["execution_stderr"].blobs[metadata["stderr_blob_id"]]["metadata"] == {
        "organization_id": "org", "project_id": "project", "task_id": "task",
        "run_id": "run", "intent_id": database["execution_artifact_upload_intents"].row["_id"],
        "stream": "stderr",
    }
    intent = database["execution_artifact_upload_intents"].row
    assert intent["state"] == "committed"
    assert intent["stdout_blob_id"] == metadata["stdout_blob_id"]
    assert intent["stderr_blob_id"] == metadata["stderr_blob_id"]
    assert buckets["execution_stdout"].deleted == []
    assert buckets["execution_stderr"].deleted == []


@pytest.mark.asyncio
async def test_put_does_not_upload_when_intent_transaction_never_starts(monkeypatch):
    client = FakeClient(fail_before_transaction=True)
    database = FakeDatabase(client)
    database["execution_runs"].row = {
        "_id": "run", "organization_id": "org", "project_id": "project",
        "task_id": "task", "worker_id": "worker-test", "lease_token": "a" * 32,
        "status": "collecting",
        "lease_expires_at": datetime.now(timezone.utc) + timedelta(minutes=1),
    }
    buckets = {
        "execution_stdout": FakeBucket("stdout"),
        "execution_stderr": FakeBucket("stderr"),
    }
    monkeypatch.setattr(
        artifacts_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: buckets[bucket_name],
    )
    store = MongoExecutionArtifactStore(database)
    await store.initialize()

    with pytest.raises(RuntimeError, match="transaction start failure"):
        await store.put(
            organization_id="org", project_id="project", task_id="task", run_id="run",
            worker_id="worker-test", lease_token="a" * 32,
            exit_code=1, duration_ms=12, timed_out=False,
            stdout="hello", stderr="warning", stdout_truncated=False, stderr_truncated=False,
        )

    assert database["execution_artifacts"].row is None
    assert database["execution_artifact_upload_intents"].row is None
    assert buckets["execution_stdout"].blobs == {}
    assert buckets["execution_stderr"].blobs == {}
    assert buckets["execution_stdout"].deleted == []
    assert buckets["execution_stderr"].deleted == []

@pytest.mark.asyncio
async def test_put_rejects_stale_collecting_worker_lease_before_creating_intent(monkeypatch):
    client = FakeClient()
    database = FakeDatabase(client)
    database["execution_runs"].row = {
        "_id": "run", "organization_id": "org", "project_id": "project",
        "task_id": "task", "worker_id": "worker-test", "lease_token": "b" * 32,
        "status": "collecting",
        "lease_expires_at": datetime.now(timezone.utc) + timedelta(minutes=1),
    }
    buckets = {
        "execution_stdout": FakeBucket("stdout"),
        "execution_stderr": FakeBucket("stderr"),
    }
    monkeypatch.setattr(
        artifacts_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: buckets[bucket_name],
    )
    store = MongoExecutionArtifactStore(database)
    await store.initialize()

    with pytest.raises(ExecutionArtifactStoreError, match="current collecting worker lease"):
        await store.put(
            organization_id="org", project_id="project", task_id="task", run_id="run",
            worker_id="worker-test", lease_token="a" * 32,
            exit_code=1, duration_ms=12, timed_out=False,
            stdout="hello", stderr="warning", stdout_truncated=False, stderr_truncated=False,
        )

    assert database["execution_artifacts"].row is None
    assert database["execution_artifact_upload_intents"].row is None
    assert buckets["execution_stdout"].blobs == {}
    assert buckets["execution_stderr"].blobs == {}
    assert buckets["execution_stdout"].deleted == []
    assert buckets["execution_stderr"].deleted == []


@pytest.mark.asyncio
async def test_project_artifact_cleanup_finds_legacy_blobs_by_project_run_cursor(monkeypatch):
    client = Mock()
    client.start_session = Mock(return_value=_Session())
    projects = Mock()
    projects.find_one = AsyncMock(return_value={
        "organization_id": "org", "project_id": "project", "status": "deleting",
    })
    projects.update_one = AsyncMock(return_value=Mock(matched_count=1))
    runs = Mock()
    runs.count_documents = AsyncMock(side_effect=[0, 0])
    runs.find = Mock(return_value=_Cursor([{"_id": "run-1"}]))
    intents = Mock()
    intents.count_documents = AsyncMock(side_effect=[0, 0])
    stdout_files = Mock()
    stdout_files.find = Mock(return_value=_Cursor([{"_id": "stdout-old"}]))
    stdout_files.count_documents = AsyncMock(return_value=0)
    stderr_files = Mock()
    stderr_files.find = Mock(return_value=_Cursor([]))
    stderr_files.count_documents = AsyncMock(return_value=0)
    database = MagicMock()
    database.client = client
    database.__getitem__.side_effect = {
        "execution_artifacts": Mock(),
        "execution_artifact_upload_intents": intents,
        "execution_runs": runs,
        "projects": projects,
        "audit_events": Mock(),
        "execution_stdout.files": stdout_files,
        "execution_stdout.chunks": Mock(),
        "execution_stderr.files": stderr_files,
        "execution_stderr.chunks": Mock(),
    }.__getitem__
    buckets = {
        "execution_stdout": SimpleNamespace(delete=AsyncMock()),
        "execution_stderr": SimpleNamespace(delete=AsyncMock()),
    }
    monkeypatch.setattr(
        artifacts_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: buckets[bucket_name],
    )
    store = MongoExecutionArtifactStore(database)
    store.reconcile_upload_intents = AsyncMock(
        return_value={"committed": 0, "swept": 0, "quarantined": 0, "skipped": 0},
    )

    result = await store.delete_project_blobs_for_deletion(
        organization_id="org", project_id="project", limit=10,
    )

    assert result["complete"] is True
    assert result["run_scan_complete"] is True
    assert result["next_run_id"] == "run-1"
    query = stdout_files.find.call_args.args[0]
    assert query["metadata.organization_id"] == "org"
    assert {"metadata.run_id": {"$in": ["run-1"]}} in query["$or"]
    buckets["execution_stdout"].delete.assert_awaited_once_with("stdout-old")


@pytest.mark.asyncio
async def test_reconcile_upload_intent_removes_partial_files_and_orphan_chunks(monkeypatch):
    from gridfs.errors import NoFile

    old = datetime.now(timezone.utc) - timedelta(minutes=10)
    intent = {
        "_id": "intent-1", "organization_id": "org", "project_id": "project",
        "task_id": "task", "run_id": "run", "stdout_blob_id": "stdout-id",
        "stderr_blob_id": "stderr-id", "state": "pending",
        "lease_expires_at": old, "updated_at": old,
    }
    intents = Mock()
    intents.find = Mock(return_value=_Cursor([intent]))
    intents.update_one = AsyncMock(
        return_value=SimpleNamespace(modified_count=1, matched_count=1),
    )
    metadata = Mock()
    metadata.find_one = AsyncMock(return_value=None)
    audit = Mock()
    audit.insert_one = AsyncMock()
    stdout_chunks = Mock()
    stdout_chunks.delete_many = AsyncMock()
    stderr_chunks = Mock()
    stderr_chunks.delete_many = AsyncMock()
    database = MagicMock()
    database.client.start_session = Mock(return_value=_Session())
    database.__getitem__.side_effect = {
        "execution_artifacts": metadata,
        "execution_artifact_upload_intents": intents,
        "execution_runs": Mock(),
        "projects": Mock(),
        "audit_events": audit,
        "execution_stdout.files": Mock(),
        "execution_stdout.chunks": stdout_chunks,
        "execution_stderr.files": Mock(),
        "execution_stderr.chunks": stderr_chunks,
    }.__getitem__
    stdout = SimpleNamespace(delete=AsyncMock(side_effect=NoFile("stdout-id")))
    stderr = SimpleNamespace(delete=AsyncMock())
    monkeypatch.setattr(
        artifacts_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: {
            "execution_stdout": stdout, "execution_stderr": stderr,
        }[bucket_name],
    )
    store = MongoExecutionArtifactStore(database)

    result = await store.reconcile_upload_intents(limit=10)

    assert result == {"committed": 0, "swept": 1, "quarantined": 0, "skipped": 0}
    stdout.delete.assert_awaited_once_with("stdout-id")
    stdout_chunks.delete_many.assert_awaited_once_with({"files_id": "stdout-id"})
    stderr.delete.assert_awaited_once_with("stderr-id")
    stderr_chunks.delete_many.assert_not_awaited()
    assert intents.update_one.await_count == 2
    audit.insert_one.assert_awaited_once()


@pytest.mark.asyncio
async def test_project_artifact_blob_cleanup_blocks_pending_and_quarantined_upload_intents(monkeypatch):
    client = Mock()
    client.start_session = Mock(return_value=_Session())
    projects = Mock()
    projects.find_one = AsyncMock(return_value={
        "organization_id": "org", "project_id": "project", "status": "deleting",
    })
    projects.update_one = AsyncMock(return_value=Mock(matched_count=1))
    runs = Mock()
    runs.count_documents = AsyncMock(return_value=0)
    intents = Mock()
    intents.count_documents = AsyncMock(side_effect=[1, 0])
    stdout_files = Mock()
    stdout_files.count_documents = AsyncMock(return_value=2)
    stderr_files = Mock()
    stderr_files.count_documents = AsyncMock(return_value=3)
    database = MagicMock()
    database.client = client
    database.__getitem__.side_effect = {
        "execution_artifacts": Mock(),
        "execution_artifact_upload_intents": intents,
        "execution_runs": runs,
        "projects": projects,
        "audit_events": Mock(),
        "execution_stdout.files": stdout_files,
        "execution_stdout.chunks": Mock(),
        "execution_stderr.files": stderr_files,
        "execution_stderr.chunks": Mock(),
    }.__getitem__
    buckets = {
        "execution_stdout": SimpleNamespace(delete=AsyncMock()),
        "execution_stderr": SimpleNamespace(delete=AsyncMock()),
    }
    monkeypatch.setattr(
        artifacts_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: buckets[bucket_name],
    )
    store = MongoExecutionArtifactStore(database)
    store.reconcile_upload_intents = AsyncMock(
        return_value={"committed": 0, "swept": 0, "quarantined": 0, "skipped": 0},
    )

    result = await store.delete_project_blobs_for_deletion(
        organization_id="org", project_id="project", limit=10,
    )

    assert result["active_runs_remaining"] == 0
    assert result["active_uploads_remaining"] == 1
    assert result["quarantined_uploads_remaining"] == 0
    assert result["complete"] is False
    active_query = intents.count_documents.await_args_list[0].args[0]
    assert {
        "state": "deleting", "cleanup_completed_at": {"$exists": False},
    } in active_query["$or"]
    buckets["execution_stdout"].delete.assert_not_awaited()
    buckets["execution_stderr"].delete.assert_not_awaited()
