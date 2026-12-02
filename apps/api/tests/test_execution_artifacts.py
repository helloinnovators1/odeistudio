from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock

import pytest

import odei_api.services.execution_artifacts as artifact_module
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
