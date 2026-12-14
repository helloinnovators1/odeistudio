from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock

import pytest

import odei_api.services.execution_artifacts as artifact_module
from odei_api.services import execution_artifacts as artifacts_module
from odei_api.services.execution_artifacts import MongoExecutionArtifactStore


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
        "execution_runs": runs,
        "projects": projects,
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
        "execution_runs": runs,
        "projects": projects,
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
        if exc_type is None and self.client.fail_after_commit:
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
        return FakeTransaction(self.client)


class FakeClient:
    def __init__(self, *, fail_before_transaction=False, fail_after_commit=False):
        self.fail_before_transaction = fail_before_transaction
        self.fail_after_commit = fail_after_commit

    def start_session(self):
        return FakeSession(self)


class FakeCollection:
    def __init__(self, *, client=None):
        self.client = client
        self.row = None

    async def create_index(self, *_args, **_kwargs):
        return None

    async def find_one(self, query):
        if self.row is None:
            return None
        if all(self.row.get(key) == value for key, value in query.items()):
            return dict(self.row)
        return None

    async def insert_one(self, document, **_kwargs):
        self.row = dict(document)
        return SimpleNamespace(inserted_id=document["_id"])

    async def delete_one(self, query, **_kwargs):
        if self.row and all(self.row.get(key) == value for key, value in query.items()):
            self.row = None
            return SimpleNamespace(deleted_count=1)
        return SimpleNamespace(deleted_count=0)


class FakeProjects:
    async def update_one(self, *_args, **_kwargs):
        return SimpleNamespace(matched_count=1)


class FakeDatabase:
    def __init__(self, client):
        self.client = client
        self.collections = {
            "execution_artifacts": FakeCollection(client=client),
            "execution_runs": FakeCollection(client=client),
            "projects": FakeProjects(),
        }

    def __getitem__(self, name):
        return self.collections[name]


class FakeBucket:
    def __init__(self, name):
        self.name = name
        self.blobs = {}
        self.deleted = []

    async def upload_from_stream(self, filename, stream, metadata):
        blob_id = f"{self.name}-{len(self.blobs) + 1}"
        self.blobs[blob_id] = {
            "filename": filename,
            "content": stream.read(),
            "metadata": metadata,
        }
        return blob_id

    async def delete(self, blob_id):
        self.deleted.append(blob_id)
        self.blobs.pop(blob_id, None)

    async def open_download_stream(self, blob_id):
        if blob_id not in self.blobs:
            from gridfs.errors import NoFile
            raise NoFile(blob_id)
        async def read():
            return self.blobs[blob_id]["content"]
        return SimpleNamespace(read=read)


@pytest.mark.asyncio
async def test_put_preserves_gridfs_blobs_when_metadata_transaction_committed_but_ack_was_lost(monkeypatch):
    client = FakeClient(fail_after_commit=True)
    database = FakeDatabase(client)
    buckets = {
        "execution_stdout": FakeBucket("stdout"),
        "execution_stderr": FakeBucket("stderr"),
        "execution_workspace_changes": FakeBucket("workspace-changes"),
    }
    monkeypatch.setattr(
        artifacts_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: buckets[bucket_name],
    )
    store = MongoExecutionArtifactStore(database)
    await store.initialize()

    result = await store.put(
        organization_id="org", project_id="project", task_id="task", run_id="run",
        exit_code=0, duration_ms=12, timed_out=False,
        stdout="hello", stderr="warning", stdout_truncated=False, stderr_truncated=False,
    )

    metadata = database["execution_artifacts"].row
    assert result["run_id"] == "run"
    assert metadata is not None
    assert metadata["stdout_blob_id"] in buckets["execution_stdout"].blobs
    assert metadata["stderr_blob_id"] in buckets["execution_stderr"].blobs
    assert buckets["execution_stdout"].deleted == []
    assert buckets["execution_stderr"].deleted == []


@pytest.mark.asyncio
async def test_put_cleans_uncommitted_blobs_when_transaction_never_starts(monkeypatch):
    client = FakeClient(fail_before_transaction=True)
    database = FakeDatabase(client)
    buckets = {
        "execution_stdout": FakeBucket("stdout"),
        "execution_stderr": FakeBucket("stderr"),
        "execution_workspace_changes": FakeBucket("workspace-changes"),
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
            exit_code=1, duration_ms=12, timed_out=False,
            stdout="hello", stderr="warning", stdout_truncated=False, stderr_truncated=False,
        )

    assert database["execution_artifacts"].row is None
    assert buckets["execution_stdout"].blobs == {}
    assert buckets["execution_stderr"].blobs == {}
    assert buckets["execution_stdout"].deleted == ["stdout-1"]
    assert buckets["execution_stderr"].deleted == ["stderr-1"]


@pytest.mark.asyncio
async def test_workspace_change_artifact_is_tenant_bound_redacted_and_retrievable(monkeypatch):
    client = FakeClient()
    database = FakeDatabase(client)
    buckets = {
        "execution_stdout": FakeBucket("stdout"),
        "execution_stderr": FakeBucket("stderr"),
        "execution_workspace_changes": FakeBucket("workspace-changes"),
    }
    monkeypatch.setattr(
        artifacts_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: buckets[bucket_name],
    )
    store = MongoExecutionArtifactStore(database)
    await store.initialize()

    payload = {
        "status": "ready",
        "base_files": {"main.py": "print('before')\n"},
        "changes": {"main.py": "print('after')\n"},
        "expected_base_hashes": {"main.py": "a" * 64},
        "changed_file_count": 1,
        "content_bytes": 30,
        "snapshot_sha256": "b" * 64,
    }
    metadata = await store.put(
        organization_id="org", project_id="project", task_id="task", run_id="run",
        exit_code=0, duration_ms=12, timed_out=False,
        stdout="hello", stderr="warning", stdout_truncated=False, stderr_truncated=False,
        workspace_changes=payload,
    )

    stored = database["execution_artifacts"].row
    blob_id = stored["workspace_changes_blob_id"]
    assert stored["organization_id"] == "org"
    assert stored["project_id"] == "project"
    assert stored["task_id"] == "task"
    assert stored["run_id"] == "run"
    assert blob_id in buckets["execution_workspace_changes"].blobs
    assert metadata["workspace_changes_status"] == "ready"

    ordinary_retrieval = await store.get_for_tenant(
        organization_id="org", project_id="project", task_id="task", run_id="run",
    )
    assert ordinary_retrieval["workspace_changes_status"] == "ready"
    assert "workspace_changes" not in ordinary_retrieval

    retrieved = await store.get_for_tenant(
        organization_id="org", project_id="project", task_id="task", run_id="run",
        include_workspace_changes=True,
    )
    assert retrieved["workspace_changes"] == payload
    assert retrieved["workspace_changes_status"] == "ready"
    assert await store.get_for_tenant(
        organization_id="other-org", project_id="project", task_id="task", run_id="run",
    ) is None


@pytest.mark.asyncio
async def test_workspace_change_secret_redaction_disables_review_payload(monkeypatch):
    client = FakeClient()
    database = FakeDatabase(client)
    buckets = {
        "execution_stdout": FakeBucket("stdout"),
        "execution_stderr": FakeBucket("stderr"),
        "execution_workspace_changes": FakeBucket("workspace-changes"),
    }
    monkeypatch.setattr(
        artifacts_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: buckets[bucket_name],
    )
    store = MongoExecutionArtifactStore(database)
    await store.initialize()

    payload = {
        "status": "ready",
        "base_files": {"settings.py": "TOKEN = 'ghp_abcdefghijklmnopqrstuvwxyz123456'\n"},
        "changes": {"settings.py": "TOKEN = 'ghp_abcdefghijklmnopqrstuvwxyz123456'\n"},
        "expected_base_hashes": {"settings.py": "c" * 64},
        "changed_file_count": 1,
        "content_bytes": 80,
        "snapshot_sha256": "d" * 64,
    }
    await store.put(
        organization_id="org", project_id="project", task_id="task", run_id="run",
        exit_code=0, duration_ms=12, timed_out=False,
        stdout="hello", stderr="", stdout_truncated=False, stderr_truncated=False,
        workspace_changes=payload,
    )
    retrieved = await store.get_for_tenant(
        organization_id="org", project_id="project", task_id="task", run_id="run",
        include_workspace_changes=True,
    )
    assert retrieved["workspace_changes_status"] == "redacted_unreviewable"
    assert retrieved["workspace_changes"]["status"] == "redacted_unreviewable"
    assert "base_files" not in retrieved["workspace_changes"]



@pytest.mark.asyncio
async def test_list_for_task_filters_metadata_to_selected_run_ids(monkeypatch):
    created_at = datetime.now(timezone.utc)
    document = {
        "_id": "artifact-selected", "run_id": "run-selected",
        "exit_code": 0, "duration_ms": 120, "timed_out": False,
        "stdout_truncated": False, "stderr_truncated": False,
        "stdout_bytes": 12, "stderr_bytes": 0, "created_at": created_at,
    }
    metadata = Mock()
    metadata.find.return_value = _Cursor([document])
    database = MagicMock()
    database.__getitem__.side_effect = lambda name: metadata if name == "execution_artifacts" else Mock()
    monkeypatch.setattr(
        artifact_module, "AsyncGridFSBucket",
        lambda *_args, **_kwargs: SimpleNamespace(),
    )
    store = MongoExecutionArtifactStore(database)

    rows = await store.list_for_task(
        organization_id="org-a", project_id="project-a", task_id="task-a",
        run_ids=["run-selected", "run-another"], limit=8,
    )

    assert [row["run_id"] for row in rows] == ["run-selected"]
    metadata.find.assert_called_once_with({
        "organization_id": "org-a", "project_id": "project-a",
        "task_id": "task-a", "state": "available",
        "run_id": {"$in": ["run-selected", "run-another"]},
    })


@pytest.mark.asyncio
async def test_list_for_task_rejects_unbounded_or_invalid_run_id_selections(monkeypatch):
    metadata = Mock()
    database = MagicMock()
    database.__getitem__.side_effect = lambda name: metadata if name == "execution_artifacts" else Mock()
    monkeypatch.setattr(
        artifact_module, "AsyncGridFSBucket",
        lambda *_args, **_kwargs: SimpleNamespace(),
    )
    store = MongoExecutionArtifactStore(database)

    with pytest.raises(ValueError, match="run ID selection"):
        await store.list_for_task(
            organization_id="org-a", project_id="project-a", task_id="task-a",
            run_ids=["run-1"] * 9,
        )
    with pytest.raises(ValueError, match="run ID selection"):
        await store.list_for_task(
            organization_id="org-a", project_id="project-a", task_id="task-a",
            run_ids=["run-1", ""],
        )
    metadata.find.assert_not_called()
