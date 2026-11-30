from __future__ import annotations

import io
from types import SimpleNamespace

import pytest

from odei_api.services import execution_artifacts as artifacts_module
from odei_api.services.execution_artifacts import MongoExecutionArtifactStore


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

    def start_transaction(self):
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
        return SimpleNamespace(read=lambda: self.blobs[blob_id]["content"])


@pytest.mark.asyncio
async def test_put_preserves_gridfs_blobs_when_metadata_transaction_committed_but_ack_was_lost(monkeypatch):
    client = FakeClient(fail_after_commit=True)
    database = FakeDatabase(client)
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
