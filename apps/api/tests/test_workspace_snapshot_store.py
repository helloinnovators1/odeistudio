from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from gridfs.errors import NoFile

from odei_api.services import workspace_snapshot_store as snapshot_module
from odei_api.services.workspace_snapshot_store import MongoWorkspaceSnapshotStore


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


class Collection:
    def __init__(self, rows=None):
        self.rows = list(rows or [])

    @staticmethod
    def _matches(row, query):
        for key, value in query.items():
            if key == "$or":
                if not any(Collection._matches(row, clause) for clause in value):
                    return False
            elif isinstance(value, dict) and "$in" in value:
                if row.get(key) not in value["$in"]:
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

    def find(self, query):
        return Cursor([row for row in self.rows if self._matches(row, query)])

    async def find_one(self, query, **_kwargs):
        return next((row for row in self.rows if self._matches(row, query)), None)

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
        self.rows = [row for row in self.rows if not self._matches(row, query)]
        return SimpleNamespace(deleted_count=before - len(self.rows))


class DownloadStream:
    def __init__(self, archive):
        self.archive = archive

    async def read(self):
        return self.archive


class Bucket:
    def __init__(self):
        self.deleted = []
        self.fail_next = False
        self.archives = {}
        self.uploaded = []

    async def upload_from_stream(self, filename, stream, metadata):
        self.uploaded.append((filename, stream.read(), metadata))
        return f"blob-{len(self.uploaded)}"

    async def open_download_stream(self, blob_id):
        if blob_id not in self.archives:
            raise NoFile("missing blob")
        return DownloadStream(self.archives[blob_id])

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
            "workspace_snapshot_upload_intents": Collection(),
            "workspace_snapshot_blobs.files": Collection(),
            "execution_runs": Collection(),
            "audit_events": Collection(),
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
        "organization_id": "org", "project_id": "project",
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
async def test_snapshot_cleanup_resumes_manual_delete_tombstone_before_expiry(monkeypatch):
    database = Database()
    bucket = Bucket()
    bucket.fail_next = True
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    row = {
        "_id": "snapshot-manual-delete", "blob_id": "blob-manual-delete",
        "organization_id": "org", "project_id": "project", "state": "available",
        "expires_at": datetime.now(timezone.utc) + timedelta(days=5),
    }
    database["workspace_snapshots"].rows.append(row)
    store = MongoWorkspaceSnapshotStore(database)

    with pytest.raises(OSError, match="injected GridFS"):
        await store.delete_for_tenant(
            organization_id="org", project_id="project",
            snapshot_id="snapshot-manual-delete",
        )
    assert row["state"] == "deleting"
    assert await store.delete_expired(limit=10) == 1
    assert database["workspace_snapshots"].rows == []
    assert bucket.deleted == ["blob-manual-delete"]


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
async def test_worker_archive_read_verifies_sha256_before_returning(monkeypatch):
    database = Database()
    bucket = Bucket()
    archive = b"immutable snapshot archive"
    bucket.archives["blob-valid"] = archive
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    database["workspace_snapshots"].rows.append({
        "_id": "snapshot-valid", "blob_id": "blob-valid",
        "organization_id": "org", "project_id": "project", "state": "available",
        "expires_at": datetime.now(timezone.utc) + timedelta(days=1),
        "archive_bytes": len(archive), "sha256": hashlib.sha256(archive).hexdigest(),
    })

    store = MongoWorkspaceSnapshotStore(database)
    document, loaded = await store.get_archive_for_worker(
        organization_id="org", project_id="project", snapshot_id="snapshot-valid",
    )

    assert document["_id"] == "snapshot-valid"
    assert loaded == archive


@pytest.mark.asyncio
async def test_worker_archive_read_rejects_same_size_corrupted_blob(monkeypatch):
    database = Database()
    bucket = Bucket()
    expected = b"immutable snapshot archive"
    corrupted = b"IMmutable snapshot archive"
    assert len(corrupted) == len(expected)
    bucket.archives["blob-corrupt"] = corrupted
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    database["workspace_snapshots"].rows.append({
        "_id": "snapshot-corrupt", "blob_id": "blob-corrupt",
        "organization_id": "org", "project_id": "project", "state": "available",
        "expires_at": datetime.now(timezone.utc) + timedelta(days=1),
        "archive_bytes": len(expected), "sha256": hashlib.sha256(expected).hexdigest(),
    })

    store = MongoWorkspaceSnapshotStore(database)
    with pytest.raises(snapshot_module.SnapshotStoreError, match="checksum"):
        await store.get_archive_for_worker(
            organization_id="org", project_id="project", snapshot_id="snapshot-corrupt",
        )


@pytest.mark.asyncio
async def test_put_rejects_mismatched_digest_before_gridfs_upload(monkeypatch):
    database = Database()
    bucket = Bucket()
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    store = MongoWorkspaceSnapshotStore(database)

    with pytest.raises(ValueError, match="SHA-256"):
        await store.put(
            organization_id="org", project_id="project", task_id="task",
            owner_issuer="https://identity.example.test/", owner_subject="owner",
            archive=b"archive", sha256="a" * 64, file_count=1,
            total_bytes=7,
        )

    assert bucket.uploaded == []
