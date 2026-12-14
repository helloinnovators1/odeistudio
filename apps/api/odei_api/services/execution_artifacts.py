"""Durable, bounded, secret-redacted execution result storage."""
from __future__ import annotations

import io
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from gridfs.asynchronous import AsyncGridFSBucket
from gridfs.errors import NoFile

from odei_api.services.project_lifecycle import fence_project_write
from odei_api.services.secret_redaction import redact_secrets

logger = logging.getLogger(__name__)


class ExecutionArtifactStoreError(RuntimeError):
    """Execution result blobs and metadata could not be stored or retrieved."""


class MongoExecutionArtifactStore:
    """Keep bounded redacted stdout/stderr in GridFS with tenant-scoped metadata."""

    def __init__(self, database: Any):
        self._metadata = database["execution_artifacts"]
        self._runs = database["execution_runs"]
        self._projects = database["projects"]
        self._client = database.client
        self._stdout = AsyncGridFSBucket(database, bucket_name="execution_stdout")
        self._stderr = AsyncGridFSBucket(database, bucket_name="execution_stderr")
        self._workspace_changes = AsyncGridFSBucket(database, bucket_name="execution_workspace_changes")

    async def initialize(self) -> None:
        await self._metadata.create_index(
            [("organization_id", 1), ("project_id", 1), ("task_id", 1), ("run_id", 1)],
            unique=True,
        )
        await self._metadata.create_index([("created_at", -1)])

    async def put(
        self, *, organization_id: str, project_id: str, task_id: str,
        run_id: str, exit_code: int, duration_ms: int, timed_out: bool,
        stdout: str, stderr: str, stdout_truncated: bool, stderr_truncated: bool,
        workspace_changes: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if not isinstance(stdout, str) or not isinstance(stderr, str):
            raise TypeError("execution output must be text")
        if len(stdout.encode("utf-8")) > 1_048_576 or len(stderr.encode("utf-8")) > 1_048_576:
            raise ValueError("execution output exceeds its storage limit")
        if not 0 <= duration_ms <= 600_000:
            raise ValueError("execution duration is invalid")
        existing = await self._metadata.find_one({
            "organization_id": organization_id, "project_id": project_id,
            "task_id": task_id, "run_id": run_id,
        })
        if existing is not None:
            return self.public_metadata(existing)
        safe_stdout = redact_secrets(stdout)
        safe_stderr = redact_secrets(stderr)
        changes_blob_id = None
        stdout_id = None
        stderr_id = None
        changes_status = "not_captured"
        if workspace_changes is not None:
            if not isinstance(workspace_changes, dict):
                raise TypeError("workspace changes must be an object")
            original_json = json.dumps(workspace_changes, ensure_ascii=False, separators=(",", ":"))
            safe_changes = self._redact_workspace_value(workspace_changes)
            safe_json = json.dumps(safe_changes, ensure_ascii=False, separators=(",", ":"))
            if len(safe_json.encode("utf-8")) > 12_000_000:
                raise ValueError("workspace change artifact exceeds its storage limit")
            # Redaction can invalidate content hashes. Never publish a misleading diff.
            if safe_json != original_json:
                safe_changes = {
                    "status": "redacted_unreviewable",
                    "changed_file_count": workspace_changes.get("changed_file_count"),
                    "content_bytes": workspace_changes.get("content_bytes"),
                    "snapshot_sha256": workspace_changes.get("snapshot_sha256"),
                }
                safe_json = json.dumps(safe_changes, separators=(",", ":"))
                changes_status = "redacted_unreviewable"
            else:
                changes_status = str(safe_changes.get("status", "unavailable"))
        try:
            if workspace_changes is not None:
                changes_blob_id = await self._workspace_changes.upload_from_stream(
                    f"{run_id}-workspace-changes.json", io.BytesIO(safe_json.encode("utf-8")),
                    metadata={"organization_id": organization_id, "project_id": project_id,
                              "task_id": task_id, "run_id": run_id},
                )
            stdout_id = await self._stdout.upload_from_stream(
                f"{run_id}-stdout.txt", io.BytesIO(safe_stdout.encode("utf-8")),
                metadata={"organization_id": organization_id, "run_id": run_id},
            )
            stderr_id = await self._stderr.upload_from_stream(
                f"{run_id}-stderr.txt", io.BytesIO(safe_stderr.encode("utf-8")),
                metadata={"organization_id": organization_id, "run_id": run_id},
            )
            document = {
                "_id": uuid4().hex, "organization_id": organization_id,
                "project_id": project_id, "task_id": task_id, "run_id": run_id,
                "stdout_blob_id": stdout_id, "stderr_blob_id": stderr_id,
                "workspace_changes_blob_id": changes_blob_id,
                "workspace_changes_status": changes_status,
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
                await self._metadata.insert_one(document, session=session)
            return self.public_metadata(document)
        except Exception as error:
            # A transaction can commit on MongoDB while its acknowledgement is
            # lost to the client. Never delete blobs until the metadata outcome is
            # known: doing so could turn a committed artifact into a broken record.
            try:
                persisted = await self._metadata.find_one({
                    "organization_id": organization_id, "project_id": project_id,
                    "task_id": task_id, "run_id": run_id,
                })
            except Exception as recovery_error:  # noqa: BLE001 - preserve data on an unknown commit outcome
                logger.warning(
                    "Execution artifact commit outcome is unknown (%s); preserving GridFS blobs",
                    type(recovery_error).__name__,
                )
                raise error
            if (
                persisted is not None
                and stdout_id is not None
                and persisted.get("stdout_blob_id") == stdout_id
                and persisted.get("stderr_blob_id") == stderr_id
                and persisted.get("workspace_changes_blob_id") == changes_blob_id
            ):
                return self.public_metadata(persisted)
            for bucket, blob_id in (
                (self._stdout, stdout_id),
                (self._stderr, stderr_id),
                (self._workspace_changes, changes_blob_id),
            ):
                if blob_id is None:
                    continue
                try:
                    await bucket.delete(blob_id)
                except NoFile:
                    continue
                except Exception as cleanup_error:  # noqa: BLE001 - preserve the original storage failure
                    logger.warning(
                        "Uncommitted execution artifact blob cleanup failed (%s)",
                        type(cleanup_error).__name__,
                    )
            raise

    async def list_for_task(
        self, *, organization_id: str, project_id: str,
        task_id: str, run_ids: list[str] | None = None, limit: int = 8,
    ) -> list[dict[str, Any]]:
        """Return bounded metadata for selected task runs; callers authorize each run."""
        if isinstance(limit, bool) or not 1 <= limit <= 8:
            raise ValueError("execution artifact list limit must be between one and eight")
        query = {
            "organization_id": organization_id, "project_id": project_id,
            "task_id": task_id, "state": "available",
        }
        if run_ids is not None:
            if (
                not isinstance(run_ids, list) or len(run_ids) > 8
                or any(not isinstance(run_id, str) or not run_id or len(run_id) > 128 for run_id in run_ids)
                or len(set(run_ids)) != len(run_ids)
            ):
                raise ValueError("execution artifact run ID selection is invalid")
            if not run_ids:
                return []
            query["run_id"] = {"$in": run_ids}
        rows = await self._metadata.find(query).sort(
            [("created_at", -1), ("run_id", 1)]
        ).limit(limit).to_list(length=limit)
        return [self.public_metadata(row) for row in rows]

    async def get_for_tenant(
        self, *, organization_id: str, project_id: str,
        task_id: str, run_id: str, include_workspace_changes: bool = False,
    ) -> dict[str, Any] | None:
        document = await self._metadata.find_one({
            "organization_id": organization_id, "project_id": project_id,
            "task_id": task_id, "run_id": run_id, "state": "available",
        })
        if document is None:
            return None
        try:
            stdout = await (await self._stdout.open_download_stream(document["stdout_blob_id"])).read()
            stderr = await (await self._stderr.open_download_stream(document["stderr_blob_id"])).read()
            workspace_changes = None
            changes_blob_id = document.get("workspace_changes_blob_id")
            if include_workspace_changes and changes_blob_id is not None:
                changes_bytes = await (await self._workspace_changes.open_download_stream(changes_blob_id)).read()
                workspace_changes = json.loads(changes_bytes.decode("utf-8"))
        except NoFile as exc:
            raise ExecutionArtifactStoreError("Execution artifact blob is missing") from exc
        return {
            **self.public_metadata(document),
            "stdout": stdout.decode("utf-8", errors="replace"),
            "stderr": stderr.decode("utf-8", errors="replace"),
            "workspace_changes_status": document.get("workspace_changes_status", "not_captured"),
            **({"workspace_changes": workspace_changes} if include_workspace_changes else {}),
        }

    async def delete_expired(self, *, retention_days: int = 30, limit: int = 100) -> int:
        """Mark expired artifacts before deleting blobs so interrupted cleanup is resumable.

        The project fence serializes retention with project tombstoning and every
        project-scoped writer. A row left in deleting state is retried on the next
        retention pass even if its original retention cutoff has changed.
        """
        if not 1 <= retention_days <= 365 or not 1 <= limit <= 1000:
            raise ValueError("artifact retention policy is invalid")
        cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)
        now = datetime.now(timezone.utc)
        cursor = self._metadata.find({
            "$or": [{"created_at": {"$lte": cutoff}}, {"state": "deleting"}]
        }).sort("created_at", 1).limit(limit)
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
                (self._workspace_changes, row.get("workspace_changes_blob_id")),
            ):
                if blob_id is None:
                    continue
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

    @classmethod
    def _redact_workspace_value(cls, value: Any) -> Any:
        if isinstance(value, str):
            return redact_secrets(value)
        if isinstance(value, list):
            return [cls._redact_workspace_value(item) for item in value]
        if isinstance(value, dict):
            return {str(key): cls._redact_workspace_value(item) for key, item in value.items()}
        if value is None or isinstance(value, (bool, int, float)):
            return value
        raise TypeError("workspace change artifact contains an unsupported value")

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
            "workspace_changes_status": document.get("workspace_changes_status", "not_captured"),
        }
