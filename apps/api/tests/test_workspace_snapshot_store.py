from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from gridfs.errors import NoFile

from odei_api.services import workspace_snapshot_store as snapshot_module
from odei_api.services.workspace_snapshot_store import MongoWorkspaceSnapshotStore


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


def _matches(row, query):
    for key, value in query.items():
        if key == "$or":
            if not any(_matches(row, clause) for clause in value):
                return False
        elif isinstance(value, dict) and "$lte" in value:
            if row.get(key) is None or row[key] > value["$lte"]:
                return False
        elif isinstance(value, dict) and "$gt" in value:
            if row.get(key) is None or row[key] <= value["$gt"]:
                return False
        elif isinstance(value, dict) and "$in" in value:
            if row.get(key) not in value["$in"]:
                return False
        elif row.get(key) != value:
            return False
    return True


class Collection:
    def __init__(self, rows=None):
        self.rows = list(rows or [])

    def find(self, query):
        return Cursor([row for row in self.rows if _matches(row, query)])

    async def find_one(self, query, **_kwargs):
        return next((row for row in self.rows if _matches(row, query)), None)

    async def update_one(self, query, update, **_kwargs):
        row = await self.find_one(query)
        if row is None:
            return SimpleNamespace(matched_count=0, modified_count=0)
        row.update(update.get("$set", {}))
        for key, amount in update.get("$inc", {}).items():
            row[key] = row.get(key, 0) + amount
        return SimpleNamespace(matched_count=1, modified_count=1)

    async def delete_one(self, query, **_kwargs):
        before = len(self.rows)
        self.rows = [row for row in self.rows if not _matches(row, query)]
        return SimpleNamespace(deleted_count=before - len(self.rows))

class Bucket:
    def __init__(self):
        self.deleted = []
        self.fail_next = False

    async def delete(self, blob_id):
        if self.fail_next:
            self.fail_next = False
            raise OSError("injected GridFS delete failure")
        if blob_id in self.deleted:
            raise NoFile("already deleted")
        self.deleted.append(blob_id)


class Database:
    def __init__(self):
        self.client = FakeClient()
        self.collections = {
            "workspace_snapshots": Collection(),
            "execution_runs": Collection(),
            "projects": Collection([
                {"organization_id": "org", "project_id": "project", "status": "active"},
            ]),
        }

    def __getitem__(self, name):
        return self.collections[name]


@pytest.mark.asyncio
async def test_expired_snapshot_cleanup_skips_active_runs_and_deletes_inactive_blobs(monkeypatch):
    database = Database()
    bucket = Bucket()
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    now = datetime.now(timezone.utc)
    database["workspace_snapshots"].rows.extend([
        {"_id": "active-snapshot", "blob_id": "blob-active",
         "organization_id": "org", "project_id": "project", "state": "available",
         "expires_at": now - timedelta(seconds=1)},
        {"_id": "expired-snapshot", "blob_id": "blob-expired",
         "organization_id": "org", "project_id": "project", "state": "available",
         "expires_at": now - timedelta(seconds=1)},
    ])
    database["execution_runs"].rows.append({
        "snapshot_id": "active-snapshot", "status": "running",
    })

    store = MongoWorkspaceSnapshotStore(database)
    deleted = await store.delete_expired(limit=10)

    assert deleted == 1
    assert bucket.deleted == ["blob-expired"]
    assert [row["_id"] for row in database["workspace_snapshots"].rows] == [
        "active-snapshot",
    ]


@pytest.mark.asyncio
async def test_expired_snapshot_cleanup_is_retry_safe_after_blob_was_removed(monkeypatch):
    database = Database()
    bucket = Bucket()
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    expired = {
        "_id": "snapshot-retry", "blob_id": "blob-retry",
        "organization_id": "org", "project_id": "project", "state": "available",
        "expires_at": datetime.now(timezone.utc) - timedelta(seconds=1),
    }
    database["workspace_snapshots"].rows.append(expired)
    bucket.deleted.append("blob-retry")

    store = MongoWorkspaceSnapshotStore(database)
    deleted = await store.delete_expired(limit=10)

    assert deleted == 1
    assert database["workspace_snapshots"].rows == []


@pytest.mark.asyncio
async def test_expired_snapshot_cleanup_resumes_after_gridfs_delete_failure(monkeypatch):
    database = Database()
    bucket = Bucket()
    bucket.fail_next = True
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    row = {
        "_id": "snapshot-fault", "blob_id": "blob-fault",
        "organization_id": "org", "project_id": "project", "state": "available",
        "expires_at": datetime.now(timezone.utc) - timedelta(seconds=1),
    }
    database["workspace_snapshots"].rows.append(row)
    store = MongoWorkspaceSnapshotStore(database)

    with pytest.raises(OSError, match="injected GridFS"):
        await store.delete_expired(limit=10)
    assert database["workspace_snapshots"].rows[0]["state"] == "deleting"
    assert await store.delete_expired(limit=10) == 1
    assert database["workspace_snapshots"].rows == []
    assert bucket.deleted == ["blob-fault"]



@pytest.mark.asyncio
async def test_snapshot_cleanup_resumes_deleting_row_before_expiry(monkeypatch):
    database = Database()
    bucket = Bucket()
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    database["workspace_snapshots"].rows.append({
        "_id": "snapshot-interrupted", "blob_id": "blob-interrupted",
        "organization_id": "org", "project_id": "project", "state": "deleting",
        "expires_at": datetime.now(timezone.utc) + timedelta(days=10),
    })

    store = MongoWorkspaceSnapshotStore(database)
    assert await store.delete_expired(limit=10) == 1
    assert bucket.deleted == ["blob-interrupted"]
    assert database["workspace_snapshots"].rows == []


@pytest.mark.asyncio
async def test_orphan_snapshot_cleanup_deletes_only_old_unreferenced_snapshots(monkeypatch):
    database = Database()
    bucket = Bucket()
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    now = datetime.now(timezone.utc)
    database["workspace_snapshots"].rows.extend([
        {"_id": "orphan", "blob_id": "blob-orphan", "organization_id": "org",
         "project_id": "project", "state": "available",
         "created_at": now - timedelta(hours=2)},
        {"_id": "referenced", "blob_id": "blob-referenced", "organization_id": "org",
         "project_id": "project", "state": "available",
         "created_at": now - timedelta(hours=2)},
        {"_id": "recent", "blob_id": "blob-recent", "organization_id": "org",
         "project_id": "project", "state": "available",
         "created_at": now - timedelta(minutes=10)},
    ])
    database["execution_runs"].rows.append({
        "snapshot_id": "referenced", "status": "completed",
    })

    store = MongoWorkspaceSnapshotStore(database)
    deleted = await store.delete_orphaned(limit=10, grace_seconds=3600)

    assert deleted == 1
    assert bucket.deleted == ["blob-orphan"]
    assert {row["_id"] for row in database["workspace_snapshots"].rows} == {
        "referenced", "recent",
    }


@pytest.mark.asyncio
async def test_orphan_snapshot_cleanup_resumes_interrupted_delete(monkeypatch):
    database = Database()
    bucket = Bucket()
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    database["workspace_snapshots"].rows.append({
        "_id": "orphan-retry", "blob_id": "blob-orphan-retry",
        "organization_id": "org", "project_id": "project", "state": "deleting",
        "created_at": datetime.now(timezone.utc) - timedelta(hours=2),
    })
    store = MongoWorkspaceSnapshotStore(database)
    bucket.fail_next = True

    with pytest.raises(OSError, match="injected GridFS"):
        await store.delete_orphaned(limit=10, grace_seconds=3600)
    assert database["workspace_snapshots"].rows[0]["state"] == "deleting"
    assert await store.delete_orphaned(limit=10, grace_seconds=3600) == 1
    assert database["workspace_snapshots"].rows == []


class DownloadStream:
    def __init__(self, value):
        self.value = value

    async def read(self):
        return self.value


class ReadBucket:
    def __init__(self, value=b"immutable-archive", missing=False):
        self.value = value
        self.missing = missing
        self.requested = []

    async def open_download_stream(self, blob_id):
        self.requested.append(blob_id)
        if self.missing:
            raise NoFile("missing snapshot blob")
        return DownloadStream(self.value)


@pytest.mark.asyncio
async def test_snapshot_archive_read_is_tenant_project_scoped_and_checks_blob_size(monkeypatch):
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: ReadBucket(),
    )
    database = Database()
    now = datetime.now(timezone.utc)
    document = {
        "_id": "snapshot-1", "blob_id": "blob-1",
        "organization_id": "org-1", "project_id": "project-1",
        "state": "available", "expires_at": now + timedelta(days=1),
        "archive_bytes": len(b"immutable-archive"), "sha256": "a" * 64,
    }
    database["workspace_snapshots"].rows.append(document)
    store = MongoWorkspaceSnapshotStore(database)
    bucket = ReadBucket()
    store._bucket = bucket

    result = await store.get_archive_for_tenant(
        organization_id="org-1", project_id="project-1", snapshot_id="snapshot-1",
    )
    assert result is not None
    metadata, archive = result
    assert metadata["_id"] == "snapshot-1"
    assert archive == b"immutable-archive"
    assert bucket.requested == ["blob-1"]

    denied = await store.get_archive_for_tenant(
        organization_id="org-other", project_id="project-1", snapshot_id="snapshot-1",
    )
    assert denied is None
    assert bucket.requested == ["blob-1"]


@pytest.mark.asyncio
async def test_snapshot_archive_read_rejects_missing_blob_and_size_mismatch(monkeypatch):
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: ReadBucket(),
    )
    database = Database()
    now = datetime.now(timezone.utc)
    database["workspace_snapshots"].rows.append({
        "_id": "snapshot-2", "blob_id": "blob-2",
        "organization_id": "org-1", "project_id": "project-1",
        "state": "available", "expires_at": now + timedelta(days=1),
        "archive_bytes": 100, "sha256": "b" * 64,
    })
    store = MongoWorkspaceSnapshotStore(database)
    store._bucket = ReadBucket()
    with pytest.raises(snapshot_module.SnapshotStoreError, match="size does not match"):
        await store.get_archive_for_tenant(
            organization_id="org-1", project_id="project-1", snapshot_id="snapshot-2",
        )
    store._bucket = ReadBucket(missing=True)
    with pytest.raises(snapshot_module.SnapshotStoreError, match="blob is missing"):
        await store.get_archive_for_tenant(
            organization_id="org-1", project_id="project-1", snapshot_id="snapshot-2",
        )
