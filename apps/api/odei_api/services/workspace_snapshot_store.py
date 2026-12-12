"""Tenant-scoped GridFS storage for immutable workspace snapshot archives."""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import io
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from gridfs.asynchronous import AsyncGridFSBucket
from gridfs.errors import NoFile

from odei_api.services.audit_store import MongoAuditEventStore
from odei_api.services.project_lifecycle import fence_project_write


class SnapshotStoreError(RuntimeError):
    """Snapshot object storage is unavailable or inconsistent."""


UPLOAD_LEASE_SECONDS = 300
UPLOAD_HEARTBEAT_SECONDS = 30


class MongoWorkspaceSnapshotStore:
    """Store bounded ZIP archives in GridFS with tenant-scoped metadata."""

    def __init__(self, database: Any):
        self._metadata = database["workspace_snapshots"]
        self._upload_intents = database["workspace_snapshot_upload_intents"]
        self._gridfs_files = database["workspace_snapshot_blobs.files"]
        self._gridfs_chunks = database["workspace_snapshot_blobs.chunks"]
        self._projects = database["projects"]
        self._client = database.client
        self._runs = database["execution_runs"]
        self._bucket = AsyncGridFSBucket(database, bucket_name="workspace_snapshot_blobs")
        self._audit = MongoAuditEventStore(database["audit_events"])

    async def initialize(self) -> None:
        await self._metadata.create_index(
            [("organization_id", 1), ("project_id", 1), ("created_at", -1)]
        )
        await self._metadata.create_index(
            [("organization_id", 1), ("task_id", 1), ("created_at", -1)]
        )
        await self._metadata.create_index([("expires_at", 1)])
        await self._upload_intents.create_index([("state", 1), ("updated_at", 1)])
        await self._upload_intents.create_index([("state", 1), ("lease_expires_at", 1)])
        await self._upload_intents.create_index([("state", 1), ("last_cleanup_at", 1)])
        await self._gridfs_files.create_index([("metadata.intent_id", 1)], unique=True, sparse=True)

    async def put(
        self, *, organization_id: str, project_id: str, task_id: str,
        owner_issuer: str, owner_subject: str, archive: bytes,
        sha256: str, file_count: int, total_bytes: int,
        retention_days: int = 7,
    ) -> dict[str, Any]:
        if not 1 <= retention_days <= 30:
            raise ValueError("snapshot retention must be between 1 and 30 days")
        if (
            not isinstance(sha256, str)
            or len(sha256) != 64
            or not hmac.compare_digest(hashlib.sha256(archive).hexdigest(), sha256)
        ):
            raise ValueError("snapshot SHA-256 must match the archive bytes")
        snapshot_id = uuid4().hex
        blob_id = uuid4().hex
        now = datetime.now(timezone.utc)
        document = {
            "_id": snapshot_id,
            "organization_id": organization_id,
            "project_id": project_id,
            "task_id": task_id,
            "owner_issuer": owner_issuer,
            "owner_subject": owner_subject,
            "blob_id": blob_id,
            "sha256": sha256,
            "file_count": file_count,
            "total_bytes": total_bytes,
            "archive_bytes": len(archive),
            "created_at": now,
            "expires_at": now + timedelta(days=retention_days),
            "state": "available",
        }
        intent = {
            **document,
            "state": "pending",
            "blob_id": blob_id,
            "updated_at": now,
            "lease_expires_at": now + timedelta(seconds=UPLOAD_LEASE_SECONDS),
        }
        # Persist a caller-assigned GridFS ID and an expiring lease before any
        # chunks are written. A stale intent can then be fenced and swept even
        # when GridFS never publishes its .files document.
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            await self._upload_intents.insert_one(intent, session=session)

        async def upload_archive():
            return await self._bucket.upload_from_stream_with_id(
                blob_id, f"{snapshot_id}.zip", io.BytesIO(archive),
                metadata={
                    "snapshot_id": snapshot_id,
                    "intent_id": snapshot_id,
                    "organization_id": organization_id,
                    "project_id": project_id,
                    "task_id": task_id,
                    "sha256": sha256,
                },
            )

        await self._upload_with_lease(snapshot_id, upload_archive)
        try:
            async with self._client.start_session() as session, await session.start_transaction():
                await fence_project_write(
                    self._projects, organization_id=organization_id,
                    project_id=project_id, session=session,
                )
                committed_at = datetime.now(timezone.utc)
                claimed = await self._upload_intents.update_one(
                    {"_id": snapshot_id, "state": "pending",
                     "lease_expires_at": {"$gt": committed_at}},
                    {"$set": {"state": "committed", "blob_id": blob_id,
                              "updated_at": committed_at},
                     "$unset": {"lease_expires_at": ""}},
                    session=session,
                )
                if claimed.matched_count != 1:
                    raise SnapshotStoreError("Snapshot upload intent was claimed for recovery")
                await self._metadata.insert_one(document, session=session)
        except Exception:
            # Do not eagerly delete the blob. A process/transaction failure can
            # occur after GridFS has durably committed; the intent is the recovery
            # record and the reconciler decides whether to finalize or discard it.
            recovered = await self._metadata.find_one({"_id": snapshot_id})
            if recovered is not None and recovered.get("state") == "available":
                return self.public_metadata(recovered)
            raise
        return self.public_metadata(document)

    async def _renew_upload_lease(self, intent_id: str) -> None:
        now = datetime.now(timezone.utc)
        intent = await self._upload_intents.find_one({
            "_id": intent_id, "state": "pending", "lease_expires_at": {"$gt": now},
        })
        if intent is None:
            raise SnapshotStoreError("Snapshot upload lease was lost")
        try:
            async with self._client.start_session() as session, await session.start_transaction():
                # Every lease renewal participates in the project lifecycle write
                # barrier. A project deletion therefore fences a long-running upload
                # instead of allowing its heartbeat to keep the lease alive forever.
                await fence_project_write(
                    self._projects, organization_id=intent["organization_id"],
                    project_id=intent["project_id"], session=session,
                )
                renewed = await self._upload_intents.update_one(
                    {"_id": intent_id, "state": "pending", "lease_expires_at": {"$gt": now}},
                    {"$set": {
                        "updated_at": now,
                        "lease_expires_at": now + timedelta(seconds=UPLOAD_LEASE_SECONDS),
                    }},
                    session=session,
                )
                if renewed.matched_count != 1:
                    raise SnapshotStoreError("Snapshot upload lease was lost")
        except SnapshotStoreError:
            raise
        except Exception as exc:
            raise SnapshotStoreError(
                "Snapshot upload lease was lost because project writes are blocked"
            ) from exc

    async def _heartbeat_upload_lease(self, intent_id: str) -> None:
        while True:
            await asyncio.sleep(UPLOAD_HEARTBEAT_SECONDS)
            await self._renew_upload_lease(intent_id)

    async def _upload_with_lease(self, intent_id: str, upload):
        await self._renew_upload_lease(intent_id)
        upload_task = asyncio.create_task(upload())
        heartbeat_task = asyncio.create_task(self._heartbeat_upload_lease(intent_id))
        try:
            done, _ = await asyncio.wait(
                {upload_task, heartbeat_task}, return_when=asyncio.FIRST_COMPLETED,
            )
            if heartbeat_task in done:
                error = heartbeat_task.exception()
                if error is None:
                    error = SnapshotStoreError("Snapshot upload heartbeat stopped")
                upload_task.cancel()
                await asyncio.gather(upload_task, return_exceptions=True)
                raise error
            return await upload_task
        finally:
            heartbeat_task.cancel()
            await asyncio.gather(heartbeat_task, return_exceptions=True)

    async def _sweep_upload_tombstone(self, intent: dict[str, Any]) -> None:
        blob_id = intent.get("blob_id")
        if blob_id is None:
            return
        # Delete chunks independently of the .files record: GridFS only creates
        # that record when a stream closes successfully. Keep the tombstone so a
        # paused process that resumes late is caught by a later maintenance pass.
        await self._gridfs_chunks.delete_many({"files_id": blob_id})
        await self._gridfs_files.delete_one({"_id": blob_id})
        await self._upload_intents.update_one(
            {"_id": intent["_id"], "state": "deleting"},
            {"$set": {"last_cleanup_at": datetime.now(timezone.utc)},
             "$inc": {"cleanup_passes": 1}},
        )

    async def reconcile_upload_intents(
        self, *, limit: int = 100, stale_after_seconds: int = 300,
        organization_id: str | None = None, project_id: str | None = None,
    ) -> dict[str, int]:
        """Recover completed uploads and repeatedly sweep expired partial uploads.

        New intents have a preallocated GridFS file ID and renewable lease. Once
        a lease expires, the intent is atomically tombstoned before any cleanup.
        Tombstones remain durable so late chunks from a paused uploader are
        removed by subsequent maintenance passes. Legacy intents without a
        preallocated ID retain the previous completed-file-only recovery path.
        """
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("upload-intent reconciliation batch limit is invalid")
        if (isinstance(stale_after_seconds, bool)
                or not isinstance(stale_after_seconds, int)
                or not 60 <= stale_after_seconds <= 86400):
            raise ValueError("upload-intent stale interval is invalid")
        if (
            (organization_id is None) != (project_id is None)
            or (
                organization_id is not None
                and (
                    not isinstance(organization_id, str) or not organization_id
                    or organization_id != organization_id.strip() or len(organization_id) > 128
                    or not isinstance(project_id, str) or not project_id
                    or project_id != project_id.strip() or len(project_id) > 128
                )
            )
        ):
            raise ValueError("organization and project filters must be supplied together and be valid")
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(seconds=stale_after_seconds)
        query = {"$or": [
            {"state": "deleting"},
            {"state": "pending", "lease_expires_at": {"$lte": now}},
            {"state": "reconciling", "updated_at": {"$lte": cutoff}},
            {"state": "pending", "lease_expires_at": {"$exists": False},
             "updated_at": {"$lte": cutoff}},
        ]}
        if organization_id is not None and project_id is not None:
            query.update({"organization_id": organization_id, "project_id": project_id})
        cursor = self._upload_intents.find(query).sort("last_cleanup_at", 1).limit(limit)
        intents = await cursor.to_list(length=limit)
        recovered = discarded = quarantined = 0
        for intent in intents:
            intent_id = intent["_id"]
            if intent.get("state") == "deleting":
                await self._sweep_upload_tombstone(intent)
                discarded += 1
                continue

            state = intent.get("state")
            if state == "pending" and intent.get("lease_expires_at") is not None:
                claim_filter = {
                    "_id": intent_id, "state": "pending",
                    "lease_expires_at": {"$lte": now},
                }
            else:
                claim_filter = {
                    "_id": intent_id, "state": state,
                    "updated_at": {"$lte": cutoff},
                }
            claim_update = {
                "$set": {"state": "reconciling", "updated_at": now},
            }
            if state == "pending":
                claim_update["$unset"] = {"lease_expires_at": ""}
            claim = await self._upload_intents.update_one(claim_filter, claim_update)
            if claim.matched_count != 1:
                continue

            blob_id = intent.get("blob_id")
            file_record = (
                await self._gridfs_files.find_one({"_id": blob_id})
                if blob_id is not None else
                await self._gridfs_files.find_one({"metadata.intent_id": intent_id})
            )
            if file_record is None:
                if blob_id is None:
                    # Legacy records cannot identify orphan chunks safely.
                    await self._upload_intents.update_one(
                        {"_id": intent_id, "state": "reconciling"},
                        {"$set": {"state": "pending", "updated_at": now}},
                    )
                    continue
                tombstoned = await self._upload_intents.update_one(
                    {"_id": intent_id, "state": "reconciling"},
                    {"$set": {"state": "deleting", "deleting_at": now}},
                )
                if tombstoned.matched_count == 1:
                    await self._sweep_upload_tombstone({**intent, "state": "deleting"})
                    discarded += 1
                continue

            metadata = file_record.get("metadata") or {}
            if any(metadata.get(key) != intent.get(source) for key, source in (
                ("snapshot_id", "_id"), ("organization_id", "organization_id"),
                ("project_id", "project_id"), ("task_id", "task_id"),
                ("sha256", "sha256"),
            )) or file_record.get("length") != intent.get("archive_bytes"):
                await self._upload_intents.update_one(
                    {"_id": intent_id, "state": "reconciling"},
                    {"$set": {"state": "quarantined", "updated_at": datetime.now(timezone.utc)}},
                )
                quarantined += 1
                continue
            try:
                stream = await self._bucket.open_download_stream(file_record["_id"])
                archive = await stream.read()
            except NoFile:
                # The files record was observed but the GridFS download stream
                # disappeared before it could be read. Its ID is still known,
                # including for legacy intents, so retain it in a cleanup tombstone
                # rather than retrying forever without a way to sweep orphan chunks.
                tombstoned = await self._upload_intents.update_one(
                    {"_id": intent_id, "state": "reconciling"},
                    {"$set": {
                        "state": "deleting",
                        "blob_id": file_record["_id"],
                        "deleting_at": datetime.now(timezone.utc),
                    }},
                )
                if tombstoned.matched_count == 1:
                    await self._sweep_upload_tombstone({
                        **intent, "state": "deleting", "blob_id": file_record["_id"],
                    })
                    discarded += 1
                continue
            if (
                len(archive) != intent["archive_bytes"]
                or not hmac.compare_digest(hashlib.sha256(archive).hexdigest(), intent["sha256"])
            ):
                await self._upload_intents.update_one(
                    {"_id": intent_id, "state": "reconciling"},
                    {"$set": {"state": "quarantined", "updated_at": datetime.now(timezone.utc)}},
                )
                quarantined += 1
                continue
            project = await self._projects.find_one({
                "organization_id": intent["organization_id"],
                "project_id": intent["project_id"],
            })
            if project is None or project.get("status") not in {"active", "deleting"}:
                await self._upload_intents.update_one(
                    {"_id": intent_id, "state": "reconciling"},
                    {"$set": {"state": "quarantined", "updated_at": datetime.now(timezone.utc)}},
                )
                quarantined += 1
                continue
            if project.get("status") == "deleting":
                tombstoned = await self._upload_intents.update_one(
                    {"_id": intent_id, "state": "reconciling"},
                    {"$set": {
                        "state": "deleting",
                        "blob_id": file_record["_id"],
                        "deleting_at": datetime.now(timezone.utc),
                    }},
                )
                if tombstoned.matched_count == 1:
                    # Legacy intents did not preallocate blob_id. Once a matching
                    # GridFS files record is found, its _id is authoritative and
                    # must be copied into the durable tombstone before sweeping.
                    await self._sweep_upload_tombstone({
                        **intent, "state": "deleting", "blob_id": file_record["_id"],
                    })
                    discarded += 1
                continue
            document = {
                key: intent[key] for key in (
                    "_id", "organization_id", "project_id", "task_id",
                    "owner_issuer", "owner_subject", "sha256", "file_count",
                    "total_bytes", "archive_bytes", "created_at", "expires_at",
                )
            }
            document.update({"blob_id": file_record["_id"], "state": "available"})
            try:
                async with self._client.start_session() as session, await session.start_transaction():
                    await fence_project_write(
                        self._projects, organization_id=intent["organization_id"],
                        project_id=intent["project_id"], session=session,
                    )
                    await self._metadata.insert_one(document, session=session)
                    finalized = await self._upload_intents.update_one(
                        {"_id": intent_id, "state": "reconciling"},
                        {"$set": {"state": "committed", "blob_id": file_record["_id"],
                                  "updated_at": datetime.now(timezone.utc)}},
                        session=session,
                    )
                    if finalized.matched_count != 1:
                        raise SnapshotStoreError("Snapshot upload intent changed during recovery")
                recovered += 1
            except Exception:
                await self._upload_intents.update_one(
                    {"_id": intent_id, "state": "reconciling"},
                    {"$set": {"state": "pending", "updated_at": datetime.now(timezone.utc)}},
                )
                raise
        return {"recovered": recovered, "discarded": discarded, "quarantined": quarantined}

    async def get_for_tenant(
        self, *, organization_id: str, project_id: str, snapshot_id: str,
    ) -> dict[str, Any] | None:
        return await self._metadata.find_one({
            "_id": snapshot_id, "organization_id": organization_id,
            "project_id": project_id, "state": "available",
            "expires_at": {"$gt": datetime.now(timezone.utc)},
        })

    async def get_latest_for_tenant(
        self, *, organization_id: str, project_id: str,
    ) -> dict[str, Any] | None:
        """Return the newest unexpired snapshot for one authorized project."""
        return await self._metadata.find_one(
            {
                "organization_id": organization_id,
                "project_id": project_id,
                "state": "available",
                "expires_at": {"$gt": datetime.now(timezone.utc)},
            },
            sort=[("created_at", -1)],
        )

    async def get_archive_for_worker(
        self, *, organization_id: str, project_id: str, snapshot_id: str,
    ) -> tuple[dict[str, Any], bytes] | None:
        """Load an unexpired archive only inside the owning tenant/project boundary."""
        document = await self._metadata.find_one({
            "_id": snapshot_id, "organization_id": organization_id,
            "project_id": project_id, "state": "available",
            "expires_at": {"$gt": datetime.now(timezone.utc)},
        })
        if document is None:
            return None
        try:
            stream = await self._bucket.open_download_stream(document["blob_id"])
            archive = await stream.read()
        except NoFile as exc:
            raise SnapshotStoreError("Snapshot blob is missing") from exc
        if len(archive) != document["archive_bytes"]:
            raise SnapshotStoreError("Snapshot blob size does not match metadata")
        expected_sha256 = document.get("sha256")
        if (
            not isinstance(expected_sha256, str)
            or len(expected_sha256) != 64
            or not hmac.compare_digest(hashlib.sha256(archive).hexdigest(), expected_sha256)
        ):
            raise SnapshotStoreError("Snapshot blob checksum does not match metadata")
        return document, archive

    async def delete_for_tenant(self, *, organization_id: str, project_id: str, snapshot_id: str) -> bool:
        document = await self._metadata.find_one({
            "_id": snapshot_id, "organization_id": organization_id,
            "project_id": project_id,
        })
        if document is None:
            return False
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session, allow_deleting=True,
            )
            active_run = await self._runs.find_one(
                {"organization_id": organization_id, "project_id": project_id,
                 "snapshot_id": snapshot_id,
                 "status": {"$in": ["queued", "leased", "running", "collecting"]}},
                session=session,
            )
            if active_run is not None:
                return False
            await self._metadata.update_one(
                {"_id": snapshot_id, "organization_id": organization_id,
                 "project_id": project_id},
                {"$set": {"state": "deleting", "deleting_at": datetime.now(timezone.utc)}},
                session=session,
            )
        try:
            await self._bucket.delete(document["blob_id"])
        except NoFile:
            pass
        await self._metadata.delete_one({
            "_id": snapshot_id, "organization_id": organization_id,
            "project_id": project_id, "state": "deleting",
        })
        return True

    async def mark_project_for_deletion(
        self, *, organization_id: str, project_id: str, limit: int = 100,
    ) -> dict[str, int]:
        """Durably mark a bounded batch of unreferenced snapshots for tombstone cleanup."""
        if not 1 <= limit <= 1000:
            raise ValueError("snapshot deletion batch limit is invalid")
        now = datetime.now(timezone.utc)
        marked_count = 0
        active_references = 0
        async with self._client.start_session() as session, await session.start_transaction():
            project = await self._projects.find_one(
                {"organization_id": organization_id, "project_id": project_id,
                 "status": "deleting"},
                session=session,
            )
            if project is None:
                raise SnapshotStoreError("snapshot deletion requires a committed project tombstone")
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session, allow_deleting=True,
            )
            rows = await self._metadata.find({
                "organization_id": organization_id, "project_id": project_id,
                "state": "available",
            }, session=session).sort("created_at", 1).limit(limit).to_list(length=limit)
            for row in rows:
                active_run = await self._runs.find_one(
                    {"organization_id": organization_id, "project_id": project_id,
                     "snapshot_id": row["_id"],
                     "status": {"$in": ["queued", "leased", "running", "collecting"]}},
                    session=session,
                )
                if active_run is not None:
                    active_references += 1
                    continue
                result = await self._metadata.update_one(
                    {"_id": row["_id"], "organization_id": organization_id,
                     "project_id": project_id, "state": "available"},
                    {"$set": {"state": "deleting", "deleting_at": now}},
                    session=session,
                )
                marked_count += result.modified_count
            remaining = await self._metadata.count_documents({
                "organization_id": organization_id, "project_id": project_id,
                "state": "available",
            }, session=session)
            await self._audit.append(
                organization_id=organization_id,
                actor_issuer="https://odei-studio.internal",
                actor_subject="project-deletion-worker",
                action="project.deletion.snapshot_mark",
                target_type="workspace_snapshot_set", target_id=project_id,
                outcome="success", request_id=uuid4().hex,
                metadata={
                    "marked": marked_count, "active_references": active_references,
                    "remaining": remaining,
                }, session=session,
            )
        return {
            "marked": marked_count,
            "active_references": active_references,
            "remaining": remaining,
        }

    async def delete_expired(
        self, *, limit: int = 100,
        organization_id: str | None = None, project_id: str | None = None,
    ) -> int:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("deletion batch limit is invalid")
        if (
            (organization_id is None) != (project_id is None)
            or (
                organization_id is not None
                and (
                    not isinstance(organization_id, str) or not organization_id
                    or organization_id != organization_id.strip() or len(organization_id) > 128
                    or not isinstance(project_id, str) or not project_id
                    or project_id != project_id.strip() or len(project_id) > 128
                )
            )
        ):
            raise ValueError("organization and project filters must be supplied together and be valid")
        now = datetime.now(timezone.utc)
        query = {"$or": [
            {"state": "deleting"},
            {"state": "available", "expires_at": {"$lte": now}},
        ]}
        if organization_id is not None and project_id is not None:
            query.update({"organization_id": organization_id, "project_id": project_id})
        cursor = self._metadata.find(query).limit(limit)
        rows = await cursor.to_list(length=limit)
        deleted = 0
        for row in rows:
            async with self._client.start_session() as session, await session.start_transaction():
                await fence_project_write(
                    self._projects, organization_id=row["organization_id"],
                    project_id=row["project_id"], session=session, allow_deleting=True,
                )
                active_run = await self._runs.find_one(
                    {"organization_id": row["organization_id"],
                     "project_id": row["project_id"],
                     "snapshot_id": row["_id"],
                     "status": {"$in": ["queued", "leased", "running", "collecting"]}},
                    session=session,
                )
                if active_run is not None:
                    continue
                marked = await self._metadata.update_one(
                    {
                        "_id": row["_id"],
                        "$or": [
                            {"state": "deleting"},
                            {"state": "available", "expires_at": {"$lte": now}},
                        ],
                    },
                    {"$set": {"state": "deleting", "deleting_at": now}},
                    session=session,
                )
                if not marked.matched_count:
                    continue
            try:
                await self._bucket.delete(row["blob_id"])
            except NoFile:
                pass
            removed = await self._metadata.delete_one({
                "_id": row["_id"], "organization_id": row["organization_id"],
                "project_id": row["project_id"], "state": "deleting",
            })
            deleted += removed.deleted_count
        return deleted

    async def delete_project_blobs_for_deletion(
        self, *, organization_id: str, project_id: str, limit: int = 100,
    ) -> dict[str, int]:
        """Sweep tenant-scoped snapshot GridFS files after uploads and runs drain.

        Upload-intent tombstones are intentionally retained so the periodic
        reconciler can remove late chunks from a paused uploader after restart.
        """
        if (
            not isinstance(organization_id, str) or not organization_id
            or organization_id != organization_id.strip() or len(organization_id) > 128
            or not isinstance(project_id, str) or not project_id
            or project_id != project_id.strip() or len(project_id) > 128
            or isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000
        ):
            raise ValueError("project snapshot blob cleanup arguments are invalid")
        now = datetime.now(timezone.utc)
        stale_cutoff = now - timedelta(seconds=300)
        async with self._client.start_session() as session, await session.start_transaction():
            project = await self._projects.find_one(
                {"organization_id": organization_id, "project_id": project_id},
                session=session,
            )
            if project is None or project.get("status") != "deleting":
                raise SnapshotStoreError("snapshot blob cleanup requires a committed project tombstone")
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session, allow_deleting=True,
            )
            active_runs = await self._runs.count_documents(
                {"organization_id": organization_id, "project_id": project_id,
                 "status": {"$in": ["queued", "leased", "running", "collecting"]}},
                session=session,
            )
            active_uploads = await self._upload_intents.count_documents({
                "organization_id": organization_id, "project_id": project_id,
                "$or": [
                    {"state": "pending", "lease_expires_at": {"$gt": now}},
                    {"state": "reconciling", "updated_at": {"$gt": stale_cutoff}},
                    {"state": "pending", "lease_expires_at": {"$exists": False},
                     "updated_at": {"$gt": stale_cutoff}},
                ],
            }, session=session)
            quarantined_uploads = await self._upload_intents.count_documents(
                {"organization_id": organization_id, "project_id": project_id,
                 "state": "quarantined"},
                session=session,
            )
        # Quarantined uploads are deliberately retained for operator review;
        # project deletion must not silently erase their forensic evidence.
        if active_runs or active_uploads or quarantined_uploads:
            return {
                "active_runs_remaining": active_runs,
                "active_uploads_remaining": active_uploads,
                "quarantined_uploads_remaining": quarantined_uploads,
                "blobs_deleted": 0,
                "blobs_remaining": await self._gridfs_files.count_documents({
                    "metadata.organization_id": organization_id,
                    "metadata.project_id": project_id,
                }),
            }
        query = {
            "metadata.organization_id": organization_id,
            "metadata.project_id": project_id,
        }
        rows = await self._gridfs_files.find(query, {"_id": 1}).limit(limit).to_list(length=limit)
        deleted = 0
        for row in rows:
            try:
                await self._bucket.delete(row["_id"])
            except NoFile:
                pass
            else:
                deleted += 1
        return {
            "active_runs_remaining": 0,
            "active_uploads_remaining": 0,
            "quarantined_uploads_remaining": quarantined_uploads,
            "blobs_deleted": deleted,
            "blobs_remaining": await self._gridfs_files.count_documents(query),
        }

    @staticmethod
    def public_metadata(document: dict[str, Any]) -> dict[str, Any]:
        return {
            "snapshot_id": document["_id"],
            "organization_id": document["organization_id"],
            "project_id": document["project_id"],
            "task_id": document["task_id"],
            "sha256": document["sha256"],
            "file_count": document["file_count"],
            "total_bytes": document["total_bytes"],
            "archive_bytes": document["archive_bytes"],
            "created_at": document["created_at"].isoformat(),
            "expires_at": document["expires_at"].isoformat(),
        }
