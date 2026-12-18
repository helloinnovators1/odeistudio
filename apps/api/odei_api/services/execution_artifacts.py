"""Durable, bounded, secret-redacted execution result storage."""
from __future__ import annotations

import asyncio
import io
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from gridfs.asynchronous import AsyncGridFSBucket
from gridfs.errors import NoFile

from odei_api.services.audit_store import MongoAuditEventStore
from odei_api.services.project_lifecycle import fence_project_write
from odei_api.services.secret_redaction import redact_secrets

logger = logging.getLogger(__name__)
UPLOAD_LEASE_SECONDS = 300
UPLOAD_HEARTBEAT_SECONDS = 30


class ExecutionArtifactStoreError(RuntimeError):
    """Execution result blobs and metadata could not be stored or retrieved."""


class MongoExecutionArtifactStore:
    """Keep bounded redacted stdout/stderr in GridFS with tenant-scoped metadata."""

    def __init__(self, database: Any):
        self._metadata = database["execution_artifacts"]
        self._upload_intents = database["execution_artifact_upload_intents"]
        self._runs = database["execution_runs"]
        self._projects = database["projects"]
        self._client = database.client
        self._stdout = AsyncGridFSBucket(database, bucket_name="execution_stdout")
        self._stderr = AsyncGridFSBucket(database, bucket_name="execution_stderr")
        self._stdout_files = database["execution_stdout.files"]
        self._stderr_files = database["execution_stderr.files"]
        self._stdout_chunks = database["execution_stdout.chunks"]
        self._stderr_chunks = database["execution_stderr.chunks"]
        self._audit = MongoAuditEventStore(database["audit_events"])

    async def initialize(self) -> None:
        await self._metadata.create_index(
            [("organization_id", 1), ("project_id", 1), ("task_id", 1), ("run_id", 1)],
            unique=True,
        )
        await self._metadata.create_index([("created_at", -1)])
        await self._upload_intents.create_index(
            [("organization_id", 1), ("project_id", 1), ("task_id", 1), ("run_id", 1)],
            unique=True,
        )
        await self._upload_intents.create_index([("state", 1), ("lease_expires_at", 1)])
        await self._upload_intents.create_index([("state", 1), ("updated_at", 1)])

    async def put(
        self, *, organization_id: str, project_id: str, task_id: str,
        run_id: str, worker_id: str, lease_token: str,
        exit_code: int, duration_ms: int, timed_out: bool,
        stdout: str, stderr: str, stdout_truncated: bool, stderr_truncated: bool,
    ) -> dict[str, Any]:
        if (
            not isinstance(worker_id, str) or not worker_id.strip()
            or not isinstance(lease_token, str)
            or not re.fullmatch(r"[a-f0-9]{32}", lease_token)
        ):
            raise ValueError("execution artifact worker lease is invalid")
        if not isinstance(stdout, str) or not isinstance(stderr, str):
            raise TypeError("execution output must be text")
        if len(stdout.encode("utf-8")) > 1_048_576 or len(stderr.encode("utf-8")) > 1_048_576:
            raise ValueError("execution output exceeds its storage limit")
        if not 0 <= duration_ms <= 600_000:
            raise ValueError("execution duration is invalid")
        identity = {
            "organization_id": organization_id, "project_id": project_id,
            "task_id": task_id, "run_id": run_id,
        }
        existing = await self._metadata.find_one(identity)
        if existing is not None:
            return self.public_metadata(existing)
        now = datetime.now(timezone.utc)
        intent = await self._upload_intents.find_one(identity)
        if intent is not None and (
            intent.get("state") != "pending"
            or intent.get("lease_expires_at") is None
            or intent["lease_expires_at"] <= now
        ):
            raise ExecutionArtifactStoreError(
                "Execution artifact upload intent is being reconciled"
            )
        if intent is None:
            intent = {
                "_id": uuid4().hex,
                **identity,
                "stdout_blob_id": uuid4().hex,
                "stderr_blob_id": uuid4().hex,
                "state": "pending",
                "created_at": now,
                "updated_at": now,
                "lease_expires_at": now + timedelta(seconds=UPLOAD_LEASE_SECONDS),
            }
        stdout_id = intent["stdout_blob_id"]
        stderr_id = intent["stderr_blob_id"]
        safe_stdout = redact_secrets(stdout)
        safe_stderr = redact_secrets(stderr)
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session, allow_deleting=True,
            )
            active_run = await self._runs.find_one(
                {
                    "_id": run_id, "organization_id": organization_id,
                    "project_id": project_id, "task_id": task_id,
                    "worker_id": worker_id, "lease_token": lease_token,
                    "status": "collecting",
                    "lease_expires_at": {"$gt": now},
                },
                session=session,
            )
            if active_run is None:
                raise ExecutionArtifactStoreError(
                    "Execution artifacts require the current collecting worker lease"
                )
            existing_intent = await self._upload_intents.find_one(identity, session=session)
            if existing_intent is None:
                await self._upload_intents.insert_one(intent, session=session)
            else:
                if (
                    existing_intent.get("state") != "pending"
                    or existing_intent.get("lease_expires_at") is None
                    or existing_intent["lease_expires_at"] <= now
                ):
                    raise ExecutionArtifactStoreError(
                        "Execution artifact upload intent is being reconciled"
                    )
                intent = existing_intent
                stdout_id = intent["stdout_blob_id"]
                stderr_id = intent["stderr_blob_id"]
                renewed = await self._upload_intents.update_one(
                    {
                        "_id": intent["_id"], "state": "pending",
                        "lease_expires_at": {"$gt": now},
                    },
                    {"$set": {
                        "updated_at": now,
                        "lease_expires_at": now + timedelta(seconds=UPLOAD_LEASE_SECONDS),
                    }},
                    session=session,
                )
                if renewed.matched_count != 1:
                    raise ExecutionArtifactStoreError(
                        "Execution artifact upload intent lease was lost"
                    )
        try:
            stdout_file = await self._stdout_files.find_one({"_id": stdout_id})
            if (
                stdout_file is not None
                and stdout_file.get("metadata", {}).get("intent_id") != intent["_id"]
            ):
                raise ExecutionArtifactStoreError(
                    "Execution stdout blob ID is owned by another upload intent"
                )
            if stdout_file is None:
                await self._stdout_chunks.delete_many({"files_id": stdout_id})
                await self._upload_with_lease(
                    intent_id=intent["_id"], organization_id=organization_id,
                    project_id=project_id, task_id=task_id, run_id=run_id,
                    worker_id=worker_id, lease_token=lease_token,
                    upload=lambda: self._stdout.upload_from_stream_with_id(
                        stdout_id, f"{run_id}-stdout.txt",
                        io.BytesIO(safe_stdout.encode("utf-8")),
                        metadata={
                            **identity, "intent_id": intent["_id"], "stream": "stdout",
                        },
                    ),
                )
            stderr_file = await self._stderr_files.find_one({"_id": stderr_id})
            if (
                stderr_file is not None
                and stderr_file.get("metadata", {}).get("intent_id") != intent["_id"]
            ):
                raise ExecutionArtifactStoreError(
                    "Execution stderr blob ID is owned by another upload intent"
                )
            if stderr_file is None:
                await self._stderr_chunks.delete_many({"files_id": stderr_id})
                await self._upload_with_lease(
                    intent_id=intent["_id"], organization_id=organization_id,
                    project_id=project_id, task_id=task_id, run_id=run_id,
                    worker_id=worker_id, lease_token=lease_token,
                    upload=lambda: self._stderr.upload_from_stream_with_id(
                        stderr_id, f"{run_id}-stderr.txt",
                        io.BytesIO(safe_stderr.encode("utf-8")),
                        metadata={
                            **identity, "intent_id": intent["_id"], "stream": "stderr",
                        },
                    ),
                )
            document = {
                "_id": uuid4().hex, **identity,
                "stdout_blob_id": stdout_id, "stderr_blob_id": stderr_id,
                "exit_code": exit_code, "duration_ms": duration_ms,
                "timed_out": bool(timed_out),
                "stdout_truncated": bool(stdout_truncated),
                "stderr_truncated": bool(stderr_truncated),
                "stdout_bytes": len(safe_stdout.encode("utf-8")),
                "stderr_bytes": len(safe_stderr.encode("utf-8")),
                "created_at": datetime.now(timezone.utc),
                "state": "available",
            }
            async with self._client.start_session() as session, await session.start_transaction():
                await fence_project_write(
                    self._projects, organization_id=organization_id,
                    project_id=project_id, session=session, allow_deleting=True,
                )
                active_run = await self._runs.find_one(
                    {
                        "_id": run_id, "organization_id": organization_id,
                        "project_id": project_id, "task_id": task_id,
                        "worker_id": worker_id, "lease_token": lease_token,
                        "status": "collecting",
                        "lease_expires_at": {"$gt": datetime.now(timezone.utc)},
                    },
                    session=session,
                )
                if active_run is None:
                    raise ExecutionArtifactStoreError(
                        "Execution artifacts require the current collecting worker lease"
                    )
                claimed = await self._upload_intents.update_one(
                    {
                        "_id": intent["_id"], "state": "pending",
                        "lease_expires_at": {"$gt": datetime.now(timezone.utc)},
                    },
                    {"$set": {
                        "state": "committed",
                        "updated_at": datetime.now(timezone.utc),
                        "committed_at": datetime.now(timezone.utc),
                    }, "$unset": {"lease_expires_at": ""}},
                    session=session,
                )
                if claimed.matched_count != 1:
                    raise ExecutionArtifactStoreError(
                        "Execution artifact upload intent was claimed for recovery"
                    )
                await self._metadata.insert_one(document, session=session)
            return self.public_metadata(document)
        except Exception as error:
            try:
                persisted = await self._metadata.find_one(identity)
            except Exception as recovery_error:  # noqa: BLE001 - preserve data on an unknown commit outcome
                logger.warning(
                    "Execution artifact commit outcome is unknown (%s); preserving GridFS blobs",
                    type(recovery_error).__name__,
                )
                raise error
            if (
                persisted is not None
                and persisted.get("stdout_blob_id") == stdout_id
                and persisted.get("stderr_blob_id") == stderr_id
            ):
                return self.public_metadata(persisted)
            # The durable intent owns both caller-assigned GridFS IDs. A restart
            # reconciler will remove partial files and orphan chunks safely.
            raise

    async def _renew_upload_lease(
        self, *, intent_id: str, organization_id: str, project_id: str,
        task_id: str, run_id: str, worker_id: str, lease_token: str,
    ) -> None:
        now = datetime.now(timezone.utc)
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session, allow_deleting=True,
            )
            active_run = await self._runs.find_one(
                {
                    "_id": run_id, "organization_id": organization_id,
                    "project_id": project_id, "task_id": task_id,
                    "worker_id": worker_id, "lease_token": lease_token,
                    "status": "collecting", "lease_expires_at": {"$gt": now},
                },
                session=session,
            )
            if active_run is None:
                raise ExecutionArtifactStoreError("Execution artifact worker lease was lost")
            renewed = await self._upload_intents.update_one(
                {
                    "_id": intent_id, "state": "pending",
                    "lease_expires_at": {"$gt": now},
                },
                {"$set": {
                    "updated_at": now,
                    "lease_expires_at": now + timedelta(seconds=UPLOAD_LEASE_SECONDS),
                }},
                session=session,
            )
            if renewed.matched_count != 1:
                raise ExecutionArtifactStoreError("Execution artifact upload intent lease was lost")

    async def _upload_with_lease(
        self, *, intent_id: str, organization_id: str, project_id: str,
        task_id: str, run_id: str, worker_id: str, lease_token: str, upload: Any,
    ) -> None:
        task = asyncio.create_task(upload())
        try:
            while True:
                try:
                    await asyncio.wait_for(
                        asyncio.shield(task), timeout=UPLOAD_HEARTBEAT_SECONDS,
                    )
                    return
                except asyncio.TimeoutError:
                    await self._renew_upload_lease(
                        intent_id=intent_id, organization_id=organization_id,
                        project_id=project_id, task_id=task_id, run_id=run_id,
                        worker_id=worker_id, lease_token=lease_token,
                    )
        except (Exception, asyncio.CancelledError):
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            raise

    async def get_for_tenant(
        self, *, organization_id: str, project_id: str,
        task_id: str, run_id: str,
    ) -> dict[str, Any] | None:
        document = await self._metadata.find_one({
            "organization_id": organization_id, "project_id": project_id,
            "task_id": task_id, "run_id": run_id,
        })
        if document is None:
            return None
        try:
            stdout = await (await self._stdout.open_download_stream(document["stdout_blob_id"])).read()
            stderr = await (await self._stderr.open_download_stream(document["stderr_blob_id"])).read()
        except NoFile as exc:
            raise ExecutionArtifactStoreError("Execution artifact blob is missing") from exc
        return {
            **self.public_metadata(document),
            "stdout": stdout.decode("utf-8", errors="replace"),
            "stderr": stderr.decode("utf-8", errors="replace"),
        }

    async def mark_project_for_deletion(
        self, *, organization_id: str, project_id: str, limit: int = 100,
    ) -> dict[str, int]:
        """Mark a bounded batch of inactive-run artifacts for project tombstone cleanup."""
        if (
            not isinstance(organization_id, str) or not organization_id
            or organization_id != organization_id.strip() or len(organization_id) > 128
            or not isinstance(project_id, str) or not project_id
            or project_id != project_id.strip() or len(project_id) > 128
            or isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000
        ):
            raise ValueError("artifact deletion arguments are invalid")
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
                raise ExecutionArtifactStoreError(
                    "artifact deletion requires a committed project tombstone"
                )
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session, allow_deleting=True,
            )
            rows = await self._metadata.find({
                "organization_id": organization_id, "project_id": project_id,
                "state": {"$ne": "deleting"},
            }, session=session).sort("created_at", 1).limit(limit).to_list(length=limit)
            for row in rows:
                active_run = await self._runs.find_one(
                    {"organization_id": organization_id, "project_id": project_id,
                     "_id": row["run_id"],
                     "status": {"$in": ["queued", "leased", "running", "collecting"]}},
                    session=session,
                )
                if active_run is not None:
                    active_references += 1
                    continue
                result = await self._metadata.update_one(
                    {"_id": row["_id"], "organization_id": organization_id,
                     "project_id": project_id, "state": {"$ne": "deleting"}},
                    {"$set": {"state": "deleting", "deleting_at": now}},
                    session=session,
                )
                marked_count += result.modified_count
            remaining = await self._metadata.count_documents({
                "organization_id": organization_id, "project_id": project_id,
                "state": {"$ne": "deleting"},
            }, session=session)
            await self._audit.append(
                organization_id=organization_id,
                actor_issuer="https://odei-studio.internal",
                actor_subject="project-deletion-worker",
                action="project.deletion.execution_artifact_mark",
                target_type="execution_artifact_set", target_id=project_id,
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
        self, *, retention_days: int = 30, limit: int = 100,
        organization_id: str | None = None, project_id: str | None = None,
    ) -> int:
        """Mark expired artifacts before deleting blobs so interrupted cleanup is resumable.

        The project fence serializes retention with project tombstoning and every
        project-scoped writer. A row left in deleting state is retried on the next
        retention pass even if its original retention cutoff has changed.
        """
        if not 1 <= retention_days <= 365 or not 1 <= limit <= 1000:
            raise ValueError("artifact retention policy is invalid")
        if (organization_id is None) != (project_id is None):
            raise ValueError("organization and project filters must be supplied together")
        cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)
        now = datetime.now(timezone.utc)
        query = {"$or": [{"created_at": {"$lte": cutoff}}, {"state": "deleting"}]}
        if organization_id is not None and project_id is not None:
            query.update({"organization_id": organization_id, "project_id": project_id})
        cursor = self._metadata.find(query).sort("created_at", 1).limit(limit)
        rows = await cursor.to_list(length=limit)
        deleted = 0
        for row in rows:
            organization_id = row.get("organization_id")
            project_id = row.get("project_id")
            if (
                not isinstance(organization_id, str) or not organization_id
                or not isinstance(project_id, str) or not project_id
            ):
                continue
            async with self._client.start_session() as session, await session.start_transaction():
                await fence_project_write(
                    self._projects, organization_id=organization_id,
                    project_id=project_id, session=session, allow_deleting=True,
                )
                active_run = await self._runs.find_one({
                    "organization_id": organization_id,
                    "project_id": project_id,
                    "_id": row["run_id"],
                    "status": {"$in": ["queued", "leased", "running", "collecting"]},
                }, session=session)
                if active_run is not None:
                    continue
                marked = await self._metadata.update_one(
                    {
                        "_id": row["_id"],
                        "organization_id": organization_id,
                        "project_id": project_id,
                        "$or": [{"created_at": {"$lte": cutoff}}, {"state": "deleting"}],
                    },
                    {"$set": {"state": "deleting", "deleting_at": now}},
                    session=session,
                )
                if not marked.matched_count:
                    continue
            # GridFS deletion is outside the Mongo transaction. NoFile is
            # success here: a previous interrupted pass may have removed a
            # blob while leaving the metadata tombstone.
            for bucket, blob_id in (
                (self._stdout, row["stdout_blob_id"]),
                (self._stderr, row["stderr_blob_id"]),
            ):
                try:
                    await bucket.delete(blob_id)
                except NoFile:
                    pass
            removed = await self._metadata.delete_one({
                "_id": row["_id"],
                "organization_id": organization_id,
                "project_id": project_id,
                "state": "deleting",
            })
            deleted += removed.deleted_count
        return deleted

    async def reconcile_upload_intents(
        self, *, limit: int = 100,
        organization_id: str | None = None, project_id: str | None = None,
        stale_after_seconds: int = UPLOAD_LEASE_SECONDS,
    ) -> dict[str, int]:
        """Recover stale artifact uploads and sweep their known GridFS IDs/chunks."""
        if (
            isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500
            or isinstance(stale_after_seconds, bool)
            or not isinstance(stale_after_seconds, int)
            or not 60 <= stale_after_seconds <= 3600
            or (organization_id is None) != (project_id is None)
        ):
            raise ValueError("execution artifact upload reconciliation arguments are invalid")
        if organization_id is not None and (
            not isinstance(organization_id, str) or not organization_id
            or organization_id != organization_id.strip()
            or not isinstance(project_id, str) or not project_id
            or project_id != project_id.strip()
        ):
            raise ValueError("execution artifact tenant scope is invalid")
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(seconds=stale_after_seconds)
        query: dict[str, Any] = {
            "$or": [
                {
                    "state": "deleting", "cleanup_completed_at": {"$exists": False},
                    "$or": [
                        {"cleanup_lease_expires_at": {"$lte": now}},
                        {"cleanup_lease_expires_at": {"$exists": False}},
                    ],
                },
                {"state": "pending", "lease_expires_at": {"$lte": now}},
                {"state": "pending", "lease_expires_at": {"$exists": False}},
                {
                    "state": "reconciling",
                    "$or": [
                        {"cleanup_lease_expires_at": {"$lte": now}},
                        {"cleanup_lease_expires_at": {"$exists": False},
                         "updated_at": {"$lte": cutoff}},
                    ],
                },
            ],
        }
        if organization_id is not None and project_id is not None:
            query.update({
                "organization_id": organization_id, "project_id": project_id,
            })
        rows = await self._upload_intents.find(query).sort("updated_at", 1).limit(limit).to_list(
            length=limit,
        )
        result = {"committed": 0, "swept": 0, "quarantined": 0, "skipped": 0}
        for intent in rows:
            identity = {
                "organization_id": intent["organization_id"],
                "project_id": intent["project_id"],
                "task_id": intent["task_id"],
                "run_id": intent["run_id"],
            }
            metadata = await self._metadata.find_one(identity)
            if (
                metadata is not None
                and metadata.get("stdout_blob_id") == intent.get("stdout_blob_id")
                and metadata.get("stderr_blob_id") == intent.get("stderr_blob_id")
            ):
                await self._upload_intents.update_one(
                    {"_id": intent["_id"], "state": {"$in": ["pending", "reconciling", "deleting"]}},
                    {"$set": {
                        "state": "committed", "updated_at": now, "committed_at": now,
                    }, "$unset": {
                        "lease_expires_at": "",
                        "cleanup_lease_token": "",
                        "cleanup_lease_expires_at": "",
                        "cleanup_completed_at": "",
                    }},
                )
                result["committed"] += 1
                continue
            cleanup_token = uuid4().hex
            claimed = await self._upload_intents.update_one(
                {
                    "_id": intent["_id"],
                    "$or": [
                        {
                            "state": "deleting",
                            "cleanup_completed_at": {"$exists": False},
                            "$or": [
                                {"cleanup_lease_expires_at": {"$lte": now}},
                                {"cleanup_lease_expires_at": {"$exists": False}},
                            ],
                        },
                        {"state": "pending", "lease_expires_at": {"$lte": now}},
                        {"state": "pending", "lease_expires_at": {"$exists": False}},
                        {
                            "state": "reconciling",
                            "$or": [
                                {"cleanup_lease_expires_at": {"$lte": now}},
                                {"cleanup_lease_expires_at": {"$exists": False},
                                 "updated_at": {"$lte": cutoff}},
                            ],
                        },
                    ],
                },
                {"$set": {
                    "state": "reconciling",
                    "cleanup_lease_token": cleanup_token,
                    "cleanup_lease_expires_at": now + timedelta(seconds=stale_after_seconds),
                    "updated_at": now,
                }},
            )
            if claimed.modified_count != 1:
                result["skipped"] += 1
                continue
            stage = "claim"
            try:
                stage = "delete_gridfs_blobs"
                for bucket, chunks, blob_id in (
                    (self._stdout, self._stdout_chunks, intent["stdout_blob_id"]),
                    (self._stderr, self._stderr_chunks, intent["stderr_blob_id"]),
                ):
                    try:
                        await bucket.delete(blob_id)
                    except NoFile:
                        await chunks.delete_many({"files_id": blob_id})
                stage = "open_cleanup_session"
                async with self._client.start_session() as session:
                    stage = "open_cleanup_transaction"
                    async with await session.start_transaction():
                        stage = "persist_cleanup_state"
                        updated = await self._upload_intents.update_one(
                            {
                                "_id": intent["_id"], "state": "reconciling",
                                "cleanup_lease_token": cleanup_token,
                            },
                            {"$set": {
                                "state": "deleting", "updated_at": now,
                                "cleanup_completed_at": now,
                            }, "$unset": {
                                "lease_expires_at": "",
                                "cleanup_lease_token": "",
                                "cleanup_lease_expires_at": "",
                            }},
                            session=session,
                        )
                        if updated.matched_count != 1:
                            raise ExecutionArtifactStoreError(
                                "Execution artifact reconciliation lease was lost"
                            )
                        stage = "append_cleanup_audit"
                        await self._audit.append(
                            organization_id=intent["organization_id"],
                            actor_issuer="https://odei-studio.internal",
                            actor_subject="artifact-upload-reconciler",
                            action="execution_artifact.upload_intent_swept",
                            target_type="execution_artifact_upload_intent",
                            target_id=intent["_id"], outcome="success",
                            request_id=uuid4().hex,
                            metadata={"run_id": intent["run_id"], "result": "orphan_blobs_removed"},
                            session=session,
                        )
                result["swept"] += 1
            except Exception as error:  # noqa: BLE001 - quarantine without exposing storage details
                logger.warning(
                    "Execution artifact upload intent quarantined at %s (%s)",
                    stage, type(error).__name__,
                )
                await self._upload_intents.update_one(
                    {
                        "_id": intent["_id"], "state": "reconciling",
                        "cleanup_lease_token": cleanup_token,
                    },
                    {"$set": {
                        "state": "quarantined",
                        "error_code": type(error).__name__,
                        "updated_at": datetime.now(timezone.utc),
                    }, "$unset": {
                        "cleanup_lease_token": "",
                        "cleanup_lease_expires_at": "",
                    }},
                )
                result["quarantined"] += 1
        return result

    async def delete_project_blobs_for_deletion(
        self, *, organization_id: str, project_id: str, limit: int = 100,
        after_run_id: str | None = None, run_scan_complete: bool = False,
    ) -> dict[str, Any]:
        """Sweep project and legacy run-scoped GridFS files with a durable run cursor."""
        if (
            not isinstance(organization_id, str) or not organization_id
            or organization_id != organization_id.strip() or len(organization_id) > 128
            or not isinstance(project_id, str) or not project_id
            or project_id != project_id.strip() or len(project_id) > 128
            or isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000
            or (after_run_id is not None and (
                not isinstance(after_run_id, str) or not after_run_id
                or after_run_id != after_run_id.strip() or len(after_run_id) > 128
            ))
            or not isinstance(run_scan_complete, bool)
        ):
            raise ValueError("project artifact blob cleanup arguments are invalid")
        await self.reconcile_upload_intents(
            limit=min(limit, 500), organization_id=organization_id,
            project_id=project_id,
        )
        base_run_query = {"organization_id": organization_id, "project_id": project_id}
        project_queries = {
            "stdout": {
                "metadata.organization_id": organization_id,
                "metadata.project_id": project_id,
            },
            "stderr": {
                "metadata.organization_id": organization_id,
                "metadata.project_id": project_id,
            },
        }
        run_ids: list[str] = []
        more_runs = False
        async with self._client.start_session() as session, await session.start_transaction():
            project = await self._projects.find_one(
                {"organization_id": organization_id, "project_id": project_id},
                session=session,
            )
            if project is None or project.get("status") != "deleting":
                raise ExecutionArtifactStoreError(
                    "artifact blob cleanup requires a committed project tombstone"
                )
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session, allow_deleting=True,
            )
            active_runs = await self._runs.count_documents(
                {
                    **base_run_query,
                    "status": {"$in": ["queued", "leased", "running", "collecting"]},
                },
                session=session,
            )
            active_uploads = await self._upload_intents.count_documents(
                {
                    **base_run_query,
                    "$or": [
                        {"state": {"$in": ["pending", "reconciling"]}},
                        {
                            "state": "deleting",
                            "cleanup_completed_at": {"$exists": False},
                        },
                    ],
                },
                session=session,
            )
            quarantined_uploads = await self._upload_intents.count_documents(
                {**base_run_query, "state": "quarantined"},
                session=session,
            )
            if active_runs or active_uploads or quarantined_uploads:
                stdout_remaining = await self._stdout_files.count_documents(
                    project_queries["stdout"]
                )
                stderr_remaining = await self._stderr_files.count_documents(
                    project_queries["stderr"]
                )
                return {
                    "active_runs_remaining": active_runs,
                    "active_uploads_remaining": active_uploads,
                    "quarantined_uploads_remaining": quarantined_uploads,
                    "stdout_deleted": 0, "stderr_deleted": 0,
                    "stdout_remaining": stdout_remaining,
                    "stderr_remaining": stderr_remaining,
                    "next_run_id": after_run_id,
                    "run_scan_complete": run_scan_complete,
                    "complete": False,
                }
            if not run_scan_complete:
                run_query = dict(base_run_query)
                if after_run_id is not None:
                    run_query["_id"] = {"$gt": after_run_id}
                run_rows = await self._runs.find(
                    run_query, {"_id": 1}, session=session,
                ).sort("_id", 1).limit(limit).to_list(length=limit)
                run_ids = [str(row["_id"]) for row in run_rows]
                cursor_id = run_ids[-1] if run_ids else after_run_id
                more_query = dict(base_run_query)
                if cursor_id is not None:
                    more_query["_id"] = {"$gt": cursor_id}
                more_runs = await self._runs.count_documents(more_query, session=session) > 0
        deleted = {"stdout_deleted": 0, "stderr_deleted": 0}
        remaining: dict[str, int] = {}
        legacy_remaining = 0
        project_remaining = 0
        for name, bucket, files in (
            ("stdout", self._stdout, self._stdout_files),
            ("stderr", self._stderr, self._stderr_files),
        ):
            project_query = project_queries[name]
            if run_ids:
                legacy_query = {
                    "metadata.organization_id": organization_id,
                    "metadata.run_id": {"$in": run_ids},
                }
                query = {
                    "metadata.organization_id": organization_id,
                    "$or": [
                        {"metadata.project_id": project_id},
                        {"metadata.run_id": {"$in": run_ids}},
                    ],
                }
            else:
                legacy_query = None
                query = project_query
            rows = await files.find(query, {"_id": 1}).limit(limit).to_list(length=limit)
            for row in rows:
                try:
                    await bucket.delete(row["_id"])
                except NoFile:
                    pass
                else:
                    deleted[f"{name}_deleted"] += 1
            remaining[f"{name}_remaining"] = await files.count_documents(query)
            project_remaining += await files.count_documents(project_query)
            if legacy_query is not None:
                legacy_remaining += await files.count_documents(legacy_query)
        if run_scan_complete:
            next_run_id = after_run_id
            scan_complete = True
        elif legacy_remaining:
            next_run_id = after_run_id
            scan_complete = False
        elif more_runs:
            next_run_id = run_ids[-1] if run_ids else after_run_id
            scan_complete = False
        else:
            next_run_id = run_ids[-1] if run_ids else after_run_id
            scan_complete = True
        complete = scan_complete and project_remaining == 0 and legacy_remaining == 0
        return {
            **deleted,
            **remaining,
            "active_runs_remaining": 0,
            "active_uploads_remaining": 0,
            "quarantined_uploads_remaining": 0,
            "legacy_blobs_remaining": legacy_remaining,
            "project_blobs_remaining": project_remaining,
            "next_run_id": next_run_id,
            "run_scan_complete": scan_complete,
            "complete": complete,
        }

    @staticmethod
    def public_metadata(document: dict[str, Any]) -> dict[str, Any]:
        return {
            "artifact_id": document["_id"], "run_id": document["run_id"],
            "exit_code": document["exit_code"], "duration_ms": document["duration_ms"],
            "timed_out": document["timed_out"],
            "stdout_truncated": document["stdout_truncated"],
            "stderr_truncated": document["stderr_truncated"],
            "stdout_bytes": document["stdout_bytes"],
            "stderr_bytes": document["stderr_bytes"],
            "created_at": document["created_at"].isoformat(),
        }
