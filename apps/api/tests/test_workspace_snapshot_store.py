from __future__ import annotations

import asyncio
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

    def sort(self, key, direction=1):
        self.rows.sort(
            key=lambda row: (
                row.get(key) is not None,
                row.get(key) or datetime.min.replace(tzinfo=timezone.utc),
            ),
            reverse=direction < 0,
        )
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


class Collection:
    def __init__(self, rows=None):
        self.rows = list(rows or [])

    @staticmethod
    def _matches(row, query):
        for key, value in query.items():
            if key == "$or":
                if not any(Collection._matches(row, clause) for clause in value):
                    return False
                continue
            actual = row
            for part in key.split("."):
                actual = actual.get(part) if isinstance(actual, dict) else None
            if isinstance(value, dict) and "$exists" in value:
                if (actual is not None) != value["$exists"]:
                    return False
            elif isinstance(value, dict) and "$in" in value:
                if actual not in value["$in"]:
                    return False
            elif isinstance(value, dict) and "$lte" in value:
                if actual is None or actual > value["$lte"]:
                    return False
            elif isinstance(value, dict) and "$gt" in value:
                if actual is None or actual <= value["$gt"]:
                    return False
            elif actual != value:
                return False
        return True

    def find(self, query, *_args, **_kwargs):
        return Cursor([row for row in self.rows if self._matches(row, query)])

    async def count_documents(self, query, **_kwargs):
        return sum(1 for row in self.rows if self._matches(row, query))

    async def find_one(self, query, **_kwargs):
        return next((row for row in self.rows if self._matches(row, query)), None)

    async def update_one(self, query, update, **_kwargs):
        row = await self.find_one(query)
        if row is None:
            return SimpleNamespace(matched_count=0, modified_count=0)
        row.update(update.get("$set", {}))
        for key, amount in update.get("$inc", {}).items():
            row[key] = row.get(key, 0) + amount
        for key in update.get("$unset", {}):
            row.pop(key, None)
        return SimpleNamespace(matched_count=1, modified_count=1)

    async def insert_one(self, document, **_kwargs):
        self.rows.append(dict(document))
        return SimpleNamespace(inserted_id=document.get("_id"))

    async def delete_one(self, query, **_kwargs):
        before = len(self.rows)
        self.rows = [row for row in self.rows if not self._matches(row, query)]
        return SimpleNamespace(deleted_count=before - len(self.rows))

    async def delete_many(self, query, **_kwargs):
        before = len(self.rows)
        self.rows = [row for row in self.rows if not self._matches(row, query)]
        return SimpleNamespace(deleted_count=before - len(self.rows))


class DownloadStream:
    def __init__(self, archive):
        self.archive = archive

    async def read(self):
        return self.archive


class Bucket:
    def __init__(self, database=None):
        self.database = database
        self.deleted = []
        self.fail_next = False
        self.archives = {}
        self.uploaded = []

    async def upload_from_stream_with_id(self, blob_id, filename, stream, metadata):
        archive = stream.read()
        self.uploaded.append((filename, archive, metadata, blob_id))
        self.archives[blob_id] = archive
        if self.database is not None:
            self.database["workspace_snapshot_blobs.files"].rows.append({
                "_id": blob_id, "length": len(archive), "metadata": dict(metadata),
            })
        return blob_id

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
        if self.database is not None:
            await self.database["workspace_snapshot_blobs.files"].delete_one({"_id": blob_id})
            await self.database["workspace_snapshot_blobs.chunks"].delete_many({"files_id": blob_id})


class Database:
    def __init__(self):
        self.client = FakeClient()
        self.collections = {
            "workspace_snapshots": Collection(),
            "workspace_snapshot_upload_intents": Collection(),
            "workspace_snapshot_blobs.files": Collection(),
            "workspace_snapshot_blobs.chunks": Collection(),
            "execution_runs": Collection(),
            "audit_events": Collection(),
            "projects": Collection([
                {"organization_id": "org", "project_id": "project", "status": "active"},
            ]),
        }

    def __getitem__(self, name):
        return self.collections[name]


@pytest.mark.asyncio
async def test_project_blob_cleanup_waits_for_active_runs_and_upload_leases(monkeypatch):
    database = Database()
    database["projects"].rows[0]["status"] = "deleting"
    now = datetime.now(timezone.utc)
    database["execution_runs"].rows.append({
        "_id": "run-active", "organization_id": "org", "project_id": "project",
        "status": "running",
    })
    database["workspace_snapshot_upload_intents"].rows.append({
        "_id": "upload-active", "organization_id": "org", "project_id": "project",
        "state": "pending", "lease_expires_at": now + timedelta(minutes=1),
        "updated_at": now,
    })
    database["workspace_snapshot_blobs.files"].rows.append({
        "_id": "blob-active", "metadata": {"organization_id": "org", "project_id": "project"},
    })
    bucket = Bucket(database)
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    store = MongoWorkspaceSnapshotStore(database)

    result = await store.delete_project_blobs_for_deletion(
        organization_id="org", project_id="project", limit=10,
    )

    assert result == {
        "active_runs_remaining": 1,
        "active_uploads_remaining": 1,
        "quarantined_uploads_remaining": 0,
        "blobs_deleted": 0,
        "blobs_remaining": 1,
    }
    assert bucket.deleted == []


@pytest.mark.asyncio
async def test_project_blob_cleanup_is_tenant_scoped_and_preserves_upload_tombstones(monkeypatch):
    database = Database()
    database["projects"].rows[0]["status"] = "deleting"
    database["workspace_snapshot_upload_intents"].rows.extend([
        {"_id": "late-upload", "organization_id": "org", "project_id": "project",
         "state": "deleting", "updated_at": datetime.now(timezone.utc)},
        {"_id": "other-tenant-upload", "organization_id": "other-org", "project_id": "project",
         "state": "deleting", "updated_at": datetime.now(timezone.utc)},
    ])
    database["workspace_snapshot_blobs.files"].rows.extend([
        {"_id": "blob-owned", "metadata": {"organization_id": "org", "project_id": "project"}},
        {"_id": "blob-other-tenant", "metadata": {"organization_id": "other-org", "project_id": "project"}},
    ])
    database["workspace_snapshot_blobs.chunks"].rows.extend([
        {"_id": "owned-chunk", "files_id": "blob-owned"},
        {"_id": "other-chunk", "files_id": "blob-other-tenant"},
    ])
    bucket = Bucket(database)
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    store = MongoWorkspaceSnapshotStore(database)

    result = await store.delete_project_blobs_for_deletion(
        organization_id="org", project_id="project", limit=10,
    )

    assert result == {
        "active_runs_remaining": 0,
        "active_uploads_remaining": 0,
        "quarantined_uploads_remaining": 0,
        "blobs_deleted": 1,
        "blobs_remaining": 0,
    }
    assert bucket.deleted == ["blob-owned"]
    assert database["workspace_snapshot_upload_intents"].rows[0]["state"] == "deleting"
    assert database["workspace_snapshot_blobs.files"].rows == [
        {"_id": "blob-other-tenant", "metadata": {"organization_id": "other-org", "project_id": "project"}},
    ]
    assert database["workspace_snapshot_blobs.chunks"].rows == [
        {"_id": "other-chunk", "files_id": "blob-other-tenant"},
    ]


@pytest.mark.asyncio
async def test_project_blob_cleanup_preserves_quarantined_upload_evidence(monkeypatch):
    database = Database()
    database["projects"].rows[0]["status"] = "deleting"
    database["workspace_snapshot_upload_intents"].rows.append({
        "_id": "quarantined-upload", "organization_id": "org", "project_id": "project",
        "state": "quarantined", "updated_at": datetime.now(timezone.utc),
    })
    database["workspace_snapshot_blobs.files"].rows.append({
        "_id": "quarantined-blob",
        "metadata": {"organization_id": "org", "project_id": "project"},
    })
    database["workspace_snapshot_blobs.chunks"].rows.append({
        "_id": "quarantined-chunk", "files_id": "quarantined-blob",
    })
    bucket = Bucket(database)
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    store = MongoWorkspaceSnapshotStore(database)

    result = await store.delete_project_blobs_for_deletion(
        organization_id="org", project_id="project", limit=10,
    )

    assert result == {
        "active_runs_remaining": 0,
        "active_uploads_remaining": 0,
        "quarantined_uploads_remaining": 1,
        "blobs_deleted": 0,
        "blobs_remaining": 1,
    }
    assert bucket.deleted == []
    assert database["workspace_snapshot_blobs.files"].rows[0]["_id"] == "quarantined-blob"
    assert database["workspace_snapshot_blobs.chunks"].rows[0]["files_id"] == "quarantined-blob"


@pytest.mark.asyncio
async def test_project_blob_cleanup_requires_a_committed_tombstone_and_strict_scope(monkeypatch):
    database = Database()
    bucket = Bucket(database)
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    store = MongoWorkspaceSnapshotStore(database)

    with pytest.raises(snapshot_module.SnapshotStoreError, match="committed project tombstone"):
        await store.delete_project_blobs_for_deletion(
            organization_id="org", project_id="project", limit=10,
        )
    for kwargs in [
        {"organization_id": "org ", "project_id": "project", "limit": 10},
        {"organization_id": "org", "project_id": "project", "limit": True},
        {"organization_id": "org", "project_id": "project", "limit": 1001},
    ]:
        with pytest.raises(ValueError, match="arguments are invalid"):
            await store.delete_project_blobs_for_deletion(**kwargs)
    assert bucket.deleted == []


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
async def test_put_persists_intent_before_upload_and_commits_metadata(monkeypatch):
    database = Database()
    bucket = Bucket(database)
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    archive = b"snapshot intent archive"
    store = MongoWorkspaceSnapshotStore(database)

    result = await store.put(
        organization_id="org", project_id="project", task_id="task",
        owner_issuer="https://identity.example.test/", owner_subject="owner",
        archive=archive, sha256=hashlib.sha256(archive).hexdigest(),
        file_count=1, total_bytes=len(archive),
    )

    intent = database["workspace_snapshot_upload_intents"].rows[0]
    assert intent["state"] == "committed"
    assert intent["blob_id"] == bucket.uploaded[0][3]
    assert database["workspace_snapshots"].rows[0]["blob_id"] == bucket.uploaded[0][3]
    assert bucket.uploaded[0][2]["intent_id"] == result["snapshot_id"]


@pytest.mark.asyncio
async def test_upload_intent_reconciles_completed_blob_after_interrupted_commit(monkeypatch):
    database = Database()
    bucket = Bucket(database)
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    archive = b"snapshot recovered after crash"
    store = MongoWorkspaceSnapshotStore(database)
    original_start_session = database.client.start_session
    calls = 0

    def fail_metadata_session():
        nonlocal calls
        calls += 1
        # Session 1 persists the upload intent; session 2 renews its lease.
        # Fail session 3, which starts the metadata publication transaction.
        if calls == 3:
            raise OSError("injected crash before metadata transaction")
        return original_start_session()

    database.client.start_session = fail_metadata_session
    with pytest.raises(OSError, match="injected crash"):
        await store.put(
            organization_id="org", project_id="project", task_id="task",
            owner_issuer="https://identity.example.test/", owner_subject="owner",
            archive=archive, sha256=hashlib.sha256(archive).hexdigest(),
            file_count=1, total_bytes=len(archive),
        )
    database.client.start_session = original_start_session
    intent = database["workspace_snapshot_upload_intents"].rows[0]
    intent["updated_at"] = datetime.now(timezone.utc) - timedelta(hours=1)
    intent["lease_expires_at"] = datetime.now(timezone.utc) - timedelta(hours=1)

    result = await store.reconcile_upload_intents(limit=10)

    assert result == {"recovered": 1, "discarded": 0, "quarantined": 0}
    assert database["workspace_snapshots"].rows[0]["_id"] == intent["_id"]
    assert database["workspace_snapshots"].rows[0]["blob_id"] == intent["blob_id"]
    assert intent["state"] == "committed"


@pytest.mark.asyncio
async def test_upload_intent_reconciliation_filter_is_scoped_to_one_tenant_project(monkeypatch):
    database = Database()
    bucket = Bucket(database)
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    database["workspace_snapshot_upload_intents"].rows.extend([
        {"_id": "owned-intent", "organization_id": "org", "project_id": "project",
         "state": "deleting", "blob_id": "owned-blob", "updated_at": datetime.now(timezone.utc)},
        {"_id": "other-intent", "organization_id": "other-org", "project_id": "project",
         "state": "deleting", "blob_id": "other-blob", "updated_at": datetime.now(timezone.utc)},
    ])
    database["workspace_snapshot_blobs.files"].rows.extend([
        {"_id": "owned-blob"},
        {"_id": "other-blob"},
    ])
    database["workspace_snapshot_blobs.chunks"].rows.extend([
        {"_id": "owned-chunk", "files_id": "owned-blob"},
        {"_id": "other-chunk", "files_id": "other-blob"},
    ])
    store = MongoWorkspaceSnapshotStore(database)

    result = await store.reconcile_upload_intents(
        limit=10, organization_id="org", project_id="project",
    )

    assert result == {"recovered": 0, "discarded": 1, "quarantined": 0}
    assert database["workspace_snapshot_upload_intents"].rows[0]["state"] == "deleting"
    assert database["workspace_snapshot_upload_intents"].rows[1]["state"] == "deleting"
    assert [row["_id"] for row in database["workspace_snapshot_blobs.files"].rows] == ["other-blob"]
    assert [row["_id"] for row in database["workspace_snapshot_blobs.chunks"].rows] == ["other-chunk"]


@pytest.mark.asyncio
async def test_expired_snapshot_cleanup_filter_does_not_delete_other_tenant_blobs(monkeypatch):
    database = Database()
    now = datetime.now(timezone.utc)
    database["workspace_snapshots"].rows.extend([
        {"_id": "owned-expired", "blob_id": "owned-blob",
         "organization_id": "org", "project_id": "project", "state": "available",
         "expires_at": now - timedelta(seconds=1)},
        {"_id": "other-expired", "blob_id": "other-blob",
         "organization_id": "other-org", "project_id": "project", "state": "available",
         "expires_at": now - timedelta(seconds=1)},
    ])
    bucket = Bucket()
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    store = MongoWorkspaceSnapshotStore(database)

    deleted = await store.delete_expired(
        limit=10, organization_id="org", project_id="project",
    )

    assert deleted == 1
    assert bucket.deleted == ["owned-blob"]
    assert [row["_id"] for row in database["workspace_snapshots"].rows] == ["other-expired"]


@pytest.mark.asyncio
async def test_partial_gridfs_chunks_are_swept_after_expired_upload_and_late_resume(monkeypatch):
    database = Database()
    bucket = Bucket(database)
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket", lambda _database, bucket_name: bucket,
    )
    store = MongoWorkspaceSnapshotStore(database)
    now = datetime.now(timezone.utc)
    intent = {
        "_id": "partial-snapshot", "organization_id": "org", "project_id": "project",
        "task_id": "task", "blob_id": "reserved-blob", "state": "pending",
        "updated_at": now - timedelta(hours=1),
        "lease_expires_at": now - timedelta(hours=1),
        "sha256": hashlib.sha256(b"partial").hexdigest(), "archive_bytes": 7,
    }
    database["workspace_snapshot_upload_intents"].rows.append(intent)
    database["workspace_snapshot_blobs.chunks"].rows.append({
        "_id": "chunk-before-recovery", "files_id": "reserved-blob", "n": 0,
    })

    first = await store.reconcile_upload_intents(limit=10)
    assert first["discarded"] == 1
    assert intent["state"] == "deleting"
    assert database["workspace_snapshot_blobs.chunks"].rows == []
    assert await database["workspace_snapshot_blobs.files"].find_one({
        "_id": "reserved-blob",
    }) is None

    # A process paused past its lease may resume and write another chunk after
    # the first sweep. The durable tombstone makes the next pass remove it.
    database["workspace_snapshot_blobs.chunks"].rows.append({
        "_id": "late-chunk", "files_id": "reserved-blob", "n": 1,
    })
    second = await store.reconcile_upload_intents(limit=10)
    assert second["discarded"] == 1
    assert database["workspace_snapshot_blobs.chunks"].rows == []
    assert intent["state"] == "deleting"
    assert intent["cleanup_passes"] == 2


@pytest.mark.asyncio
async def test_upload_lease_loss_cancels_stream_and_prevents_commit(monkeypatch):
    database = Database()
    bucket = Bucket(database)
    monkeypatch.setattr(snapshot_module, "UPLOAD_HEARTBEAT_SECONDS", 0.001)
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket", lambda _database, bucket_name: bucket,
    )
    store = MongoWorkspaceSnapshotStore(database)
    upload_started = asyncio.Event()
    upload_cancelled = asyncio.Event()

    async def stalled_upload(blob_id, filename, stream, metadata):
        upload_started.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            upload_cancelled.set()
            raise

    bucket.upload_from_stream_with_id = stalled_upload
    task = asyncio.create_task(store.put(
        organization_id="org", project_id="project", task_id="task",
        owner_issuer="https://identity.example.test/", owner_subject="owner",
        archive=b"leased archive", sha256=hashlib.sha256(b"leased archive").hexdigest(),
        file_count=1, total_bytes=14,
    ))
    await upload_started.wait()
    database["projects"].rows[0]["status"] = "deleting"
    with pytest.raises(
        snapshot_module.SnapshotStoreError, match="project writes are blocked",
    ):
        await task
    assert upload_cancelled.is_set()
    assert database["workspace_snapshot_upload_intents"].rows[0]["state"] == "pending"
    assert database["workspace_snapshots"].rows == []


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


@pytest.mark.asyncio
async def test_legacy_completed_upload_is_swept_when_project_is_deleting(monkeypatch):
    database = Database()
    database["projects"].rows[0]["status"] = "deleting"
    bucket = Bucket(database)
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    archive = b"legacy completed upload"
    now = datetime.now(timezone.utc)
    digest = hashlib.sha256(archive).hexdigest()
    intent = {
        "_id": "legacy-snapshot",
        "organization_id": "org",
        "project_id": "project",
        "task_id": "task",
        "owner_issuer": "https://identity.example.test/",
        "owner_subject": "owner",
        "sha256": digest,
        "file_count": 1,
        "total_bytes": len(archive),
        "archive_bytes": len(archive),
        "created_at": now - timedelta(hours=2),
        "expires_at": now + timedelta(days=5),
        "state": "pending",
        "updated_at": now - timedelta(hours=1),
        # Legacy intent intentionally has no preallocated blob_id or lease.
    }
    database["workspace_snapshot_upload_intents"].rows.append(intent)
    database["workspace_snapshot_blobs.files"].rows.append({
        "_id": "legacy-gridfs-file",
        "length": len(archive),
        "metadata": {
            "snapshot_id": "legacy-snapshot",
            "intent_id": "legacy-snapshot",
            "organization_id": "org",
            "project_id": "project",
            "task_id": "task",
            "sha256": digest,
        },
    })
    database["workspace_snapshot_blobs.chunks"].rows.append({
        "_id": "legacy-chunk",
        "files_id": "legacy-gridfs-file",
        "n": 0,
    })
    bucket.archives["legacy-gridfs-file"] = archive

    store = MongoWorkspaceSnapshotStore(database)
    result = await store.reconcile_upload_intents(limit=10)

    assert result == {"recovered": 0, "discarded": 1, "quarantined": 0}
    assert intent["state"] == "deleting"
    assert intent["blob_id"] == "legacy-gridfs-file"
    assert intent["cleanup_passes"] == 1
    assert database["workspace_snapshot_blobs.chunks"].rows == []
    assert database["workspace_snapshot_blobs.files"].rows == []
    assert database["workspace_snapshots"].rows == []


@pytest.mark.asyncio
async def test_legacy_upload_with_missing_gridfs_stream_is_swept_by_known_file_id(monkeypatch):
    database = Database()
    bucket = Bucket(database)
    monkeypatch.setattr(
        snapshot_module, "AsyncGridFSBucket",
        lambda _database, bucket_name: bucket,
    )
    archive = b"legacy upload whose stream vanished"
    now = datetime.now(timezone.utc)
    digest = hashlib.sha256(archive).hexdigest()
    intent = {
        "_id": "legacy-missing-stream",
        "organization_id": "org",
        "project_id": "project",
        "task_id": "task",
        "owner_issuer": "https://identity.example.test/",
        "owner_subject": "owner",
        "sha256": digest,
        "file_count": 1,
        "total_bytes": len(archive),
        "archive_bytes": len(archive),
        "created_at": now - timedelta(hours=2),
        "expires_at": now + timedelta(days=5),
        "state": "pending",
        "updated_at": now - timedelta(hours=1),
    }
    database["workspace_snapshot_upload_intents"].rows.append(intent)
    database["workspace_snapshot_blobs.files"].rows.append({
        "_id": "legacy-stream-lost-file",
        "length": len(archive),
        "metadata": {
            "snapshot_id": "legacy-missing-stream",
            "intent_id": "legacy-missing-stream",
            "organization_id": "org",
            "project_id": "project",
            "task_id": "task",
            "sha256": digest,
        },
    })
    database["workspace_snapshot_blobs.chunks"].rows.append({
        "_id": "legacy-stream-lost-chunk",
        "files_id": "legacy-stream-lost-file",
        "n": 0,
    })
    # The .files record was observed, but the download stream is now missing.
    # Bucket.open_download_stream raises NoFile because no readable archive exists.

    store = MongoWorkspaceSnapshotStore(database)
    result = await store.reconcile_upload_intents(limit=10)

    assert result == {"recovered": 0, "discarded": 1, "quarantined": 0}
    assert intent["state"] == "deleting"
    assert intent["blob_id"] == "legacy-stream-lost-file"
    assert intent["cleanup_passes"] == 1
    assert database["workspace_snapshot_blobs.chunks"].rows == []
    assert database["workspace_snapshot_blobs.files"].rows == []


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