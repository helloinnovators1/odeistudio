"""Durable tenant-scoped parallel NEXUS jobs with leases and resumable checkpoints."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from pymongo import ReturnDocument

from odei_api.services.project_lifecycle import fence_project_write

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@/-]{0,127}$")
_MAX_CHECKPOINT_BYTES = 256_000
_MAX_JOBS_PER_GROUP = 32
_SECRET_FIELD = re.compile(r"(?:secret|password|passwd|token|api[_-]?key|private[_-]?key|credential)", re.IGNORECASE)
_TERMINAL = frozenset({"completed", "failed", "cancelled"})


class ParallelJobError(RuntimeError):
    """Base error for durable parallel-job operations."""


class ParallelJobConflict(ParallelJobError):
    """The job state or lease changed concurrently."""


@dataclass(frozen=True)
class ParallelJob:
    id: str
    group_id: str
    organization_id: str
    project_id: str
    status: str
    version: int
    attempt: int
    max_attempts: int
    checkpoint: dict[str, Any] | None
    checkpoint_sha256: str | None
    worker_id: str | None
    lease_token: str | None
    lease_expires_at: datetime | None


def _identifier(value: str, field: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError(f"{field} is invalid")
    return value


def _checkpoint(value: dict[str, Any] | None) -> tuple[dict[str, Any] | None, str | None]:
    if value is None:
        return None, None
    if not isinstance(value, dict):
        raise TypeError("checkpoint must be an object")
    def validate(item: Any, *, depth: int = 0) -> None:
        if depth > 12:
            raise ValueError("checkpoint nesting exceeds the limit")
        if isinstance(item, dict):
            if len(item) > 256:
                raise ValueError("checkpoint object exceeds the field limit")
            for key, nested in item.items():
                if not isinstance(key, str) or _SECRET_FIELD.search(key):
                    raise ValueError("checkpoint contains a secret-bearing or invalid field name")
                validate(nested, depth=depth + 1)
        elif isinstance(item, list):
            if len(item) > 1024:
                raise ValueError("checkpoint array exceeds the item limit")
            for nested in item:
                validate(nested, depth=depth + 1)
        elif item is not None and not isinstance(item, (str, int, float, bool)):
            raise ValueError("checkpoint contains a non-JSON value")
    validate(value)
    try:
        encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise ValueError("checkpoint must contain canonical JSON values") from exc
    if len(encoded) > _MAX_CHECKPOINT_BYTES:
        raise ValueError("checkpoint exceeds the size limit")
    return value, hashlib.sha256(encoded).hexdigest()


class MongoParallelJobStore:
    """Mongo-backed job groups; workers coordinate only through atomic leases."""

    def __init__(self, jobs: Any, groups: Any, events: Any, client: Any | None = None, projects: Any | None = None, audit_store: Any | None = None):
        self._jobs, self._groups, self._events = jobs, groups, events
        self._client, self._projects, self._audit_store = client, projects, audit_store

    async def initialize(self) -> None:
        await self._groups.create_index(
            [("organization_id", 1), ("project_id", 1), ("group_id", 1)], unique=True
        )
        await self._jobs.create_index([("organization_id", 1), ("project_id", 1), ("group_id", 1)])
        await self._jobs.create_index([("status", 1), ("available_at", 1), ("lease_expires_at", 1)])
        await self._jobs.create_index([("organization_id", 1), ("job_id", 1)], unique=True)
        await self._events.create_index([("organization_id", 1), ("job_id", 1), ("version", 1)], unique=True)

    async def create_group(
        self, *, organization_id: str, project_id: str, group_id: str,
        jobs: list[dict[str, Any]], max_attempts: int = 3,
        audit_store: Any | None = None,
        audit_event: dict[str, Any] | None = None,
        execution_runs: Any | None = None,
        execution_run_events: Any | None = None,
        requester_issuer: str | None = None,
        requester_subject: str | None = None,
    ) -> list[ParallelJob]:
        if (audit_store is None) != (audit_event is None):
            raise ValueError("parallel-job audit store and event must be provided together")
        if audit_event is not None and not isinstance(audit_event, dict):
            raise ValueError("parallel-job audit event must be an object")
        organization_id = _identifier(organization_id, "organization_id")
        project_id = _identifier(project_id, "project_id")
        group_id = _identifier(group_id, "group_id")
        if not isinstance(jobs, list) or not 1 <= len(jobs) <= _MAX_JOBS_PER_GROUP:
            raise ValueError(f"jobs must contain 1 to {_MAX_JOBS_PER_GROUP} entries")
        if isinstance(max_attempts, bool) or not 1 <= max_attempts <= 10:
            raise ValueError("max_attempts must be between 1 and 10")
        now = datetime.now(timezone.utc)
        group = {
            "_id": f"{organization_id}:{project_id}:{group_id}", "group_id": group_id, "organization_id": organization_id, "project_id": project_id,
            "status": "creating", "job_count": len(jobs), "created_at": now, "updated_at": now,
        }
        documents = []
        for index, item in enumerate(jobs):
            if not isinstance(item, dict) or set(item) - {"job_id", "payload", "depends_on"}:
                raise ValueError("job entries may contain only job_id, payload and depends_on")
            job_id = _identifier(item.get("job_id", f"{group_id}-{index}"), "job_id")
            payload = item.get("payload", {})
            if not isinstance(payload, dict):
                raise TypeError("job payload must be an object")
            encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
            if len(encoded) > 32_768:
                raise ValueError("job payload exceeds the size limit")
            dependencies = item.get("depends_on", [])
            if not isinstance(dependencies, list) or any(not isinstance(dep, str) for dep in dependencies) or len(set(dependencies)) != len(dependencies):
                raise ValueError("depends_on must be a list of job identifiers")
            documents.append({
                "_id": uuid4().hex, "job_id": job_id, "group_id": group_id,
                "organization_id": organization_id, "project_id": project_id,
                "payload": payload, "depends_on": dependencies,
                "status": "staging", "initial_status": "queued" if not dependencies else "blocked",
                "version": 0, "attempt": 0, "max_attempts": max_attempts,
                "checkpoint": None, "checkpoint_sha256": None,
                "worker_id": None, "lease_token": None, "lease_expires_at": None,
                "available_at": now, "created_at": now, "updated_at": now,
            })
        ids = {row["job_id"] for row in documents}
        if len(ids) != len(documents) or any(dep not in ids for row in documents for dep in row["depends_on"]):
            raise ValueError("job identifiers must be unique and dependencies must refer to this group")
        if any(row["job_id"] in row["depends_on"] for row in documents):
            raise ValueError("a job cannot depend on itself")
        # Reject dependency cycles before persisting any rows.
        graph = {row["job_id"]: row["depends_on"] for row in documents}
        visiting: set[str] = set()
        visited: set[str] = set()
        def visit(node: str) -> None:
            if node in visiting:
                raise ValueError("job dependencies contain a cycle")
            if node in visited:
                return
            visiting.add(node)
            for dependency in graph[node]:
                visit(dependency)
            visiting.remove(node)
            visited.add(node)
        for node in graph:
            visit(node)
        if self._client is None or self._projects is None:
            raise RuntimeError("parallel-job writes require transactional project lifecycle fencing")
        run_by_job: dict[str, dict[str, Any]] = {}
        if execution_runs is not None:
            if execution_run_events is None or not requester_issuer or not requester_subject:
                raise ValueError("execution dispatch gates require run events and requester identity")
            if audit_store is None or audit_event is None:
                raise ValueError("execution dispatch gates require an atomic audit event")
            for row in documents:
                payload = row["payload"]
                if set(payload) != {"execution_run_id", "requested_by_issuer", "requested_by_subject"}:
                    raise ValueError("gated jobs must contain exactly one authorized execution-run reference")
                if payload["requested_by_issuer"] != requester_issuer or payload["requested_by_subject"] != requester_subject:
                    raise ValueError("execution run requester does not match the authorized group creator")
                run_id = _identifier(payload["execution_run_id"], "execution_run_id")
                if run_id in {item["_id"] for item in run_by_job.values()}:
                    raise ValueError("an execution run may appear only once in a gated group")
                run = await execution_runs.find_one({
                    "_id": run_id, "organization_id": organization_id,
                    "project_id": project_id, "requester_issuer": requester_issuer,
                    "requester_subject": requester_subject, "status": "queued",
                    "dispatch_gate": {"$exists": False},
                })
                if run is None:
                    raise ParallelJobConflict("every gated execution run must be queued, unclaimed and owned by the requester")
                run_by_job[row["job_id"]] = run
            if len(run_by_job) != len(documents):
                raise ValueError("every job must bind exactly one execution run")
        elif execution_run_events is not None or requester_issuer is not None or requester_subject is not None:
            raise ValueError("execution dispatch gate dependencies must be supplied together")
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            if execution_runs is not None:
                for row in documents:
                    run = run_by_job[row["job_id"]]
                    dependency_run_ids = [
                        run_by_job[dependency]["_id"] for dependency in row["depends_on"]
                    ]
                    gate = {
                        "group_id": group_id, "job_id": row["job_id"],
                        "depends_on_run_ids": dependency_run_ids,
                        "state": "ready" if not dependency_run_ids else "blocked",
                        "created_at": now,
                    }
                    bound = await execution_runs.update_one({
                        "_id": run["_id"], "organization_id": organization_id,
                        "project_id": project_id, "requester_issuer": requester_issuer,
                        "requester_subject": requester_subject, "status": "queued",
                        "version": run["version"], "dispatch_gate": {"$exists": False},
                    }, {"$set": {"dispatch_gate": gate, "updated_at": now},
                        "$inc": {"version": 1}}, session=session)
                    if bound.modified_count != 1:
                        raise ParallelJobConflict("execution run changed while dispatch gates were being created")
                    await execution_run_events.insert_one({
                        "event_id": uuid4().hex, "organization_id": organization_id,
                        "project_id": project_id, "task_id": run["task_id"],
                        "run_id": run["_id"], "actor_id": requester_subject,
                        "type": "execution.dispatch_gate.created",
                        "version": run["version"] + 1, "group_id": group_id,
                        "job_id": row["job_id"], "dependency_run_ids": dependency_run_ids,
                        "occurred_at": now,
                    }, session=session)
            await self._groups.insert_one(group, session=session)
            await self._jobs.insert_many(documents, ordered=True, session=session)
            for row in documents:
                await self._events.insert_one({
                    "organization_id": organization_id, "job_id": row["job_id"], "version": 0,
                    "event": "job.queued" if row["initial_status"] == "queued" else "job.blocked",
                    "group_id": group_id, "occurred_at": now,
                }, session=session)
            for row in documents:
                activated = await self._jobs.update_one(
                    {"organization_id": organization_id, "job_id": row["job_id"], "status": "staging"},
                    {"$set": {"status": row["initial_status"], "updated_at": now},
                     "$unset": {"initial_status": ""}}, session=session,
                )
                if not activated.modified_count:
                    raise ParallelJobConflict("job group activation failed")
            await self._groups.update_one(
                {"_id": group["_id"], "organization_id": organization_id},
                {"$set": {"status": "queued", "updated_at": now}}, session=session,
            )
            if audit_store is not None:
                event = dict(audit_event)
                metadata = dict(event.get("metadata") or {})
                metadata["job_count"] = len(documents)
                event["metadata"] = metadata
                await audit_store.append(**event, session=session)
        for row in documents:
            row["status"] = row["initial_status"]
            row.pop("initial_status", None)
        return [self._from_doc(row) for row in documents]

    async def claim_next(self, *, worker_id: str, lease_seconds: int = 60) -> ParallelJob | None:
        worker_id = _identifier(worker_id, "worker_id")
        if isinstance(lease_seconds, bool) or not 5 <= lease_seconds <= 600:
            raise ValueError("lease_seconds must be between 5 and 600")
        now = datetime.now(timezone.utc)
        # Expired leases are requeued or terminally failed before a fresh claim.
        expired = await self._jobs.find({
            "status": "leased", "lease_expires_at": {"$lte": now},
        }).limit(100).to_list(length=100)
        for row in expired:
            cancelled = bool(row.get("cancel_requested"))
            if self._client is None or self._projects is None:
                raise RuntimeError("parallel-job writes require transactional project lifecycle fencing")
            async with self._client.start_session() as session, await session.start_transaction():
                project = await self._projects.find_one(
                    {"organization_id": row["organization_id"], "project_id": row["project_id"]},
                    session=session,
                )
                if project is None:
                    continue
                retry = (
                    project.get("status") == "active"
                    and row["attempt"] < row["max_attempts"] and not cancelled
                )
                # A cancellation request is durable work in its own right:
                # after lease loss, re-lease it so a replacement worker can
                # propagate cancellation to the linked execution before the
                # parallel job becomes terminal. Keep the cancellation marker.
                next_status = "queued" if cancelled or retry else "failed"
                await fence_project_write(
                    self._projects, organization_id=row["organization_id"],
                    project_id=row["project_id"], session=session, allow_deleting=True,
                )
                update_document = {
                    "$set": {"status": next_status,
                             "worker_id": None, "lease_token": None, "lease_expires_at": None,
                             "available_at": now, "updated_at": now},
                    "$inc": {"version": 1},
                }
                if not cancelled:
                    update_document["$unset"] = {"cancel_requested": ""}
                update = await self._jobs.update_one(
                    {"_id": row["_id"], "version": row["version"], "lease_expires_at": {"$lte": now}},
                    update_document, session=session,
                )
                if update.modified_count:
                    await self._events.insert_one({
                        "organization_id": row["organization_id"], "job_id": row["job_id"],
                        "version": row["version"] + 1,
                        "event": "job.cancel_propagation_pending" if cancelled else "job.retry_scheduled" if retry else "job.failed",
                        "occurred_at": now,
                    }, session=session)
        candidates = await self._jobs.find({
            "status": "queued", "available_at": {"$lte": now},
        }).sort("created_at", 1).limit(100).to_list(length=100)
        for candidate in candidates:
            project_state = await self._projects.find_one({
                "organization_id": candidate["organization_id"],
                "project_id": candidate["project_id"],
            })
            cancellation_handoff = (
                project_state is not None
                and project_state.get("status") == "deleting"
                and bool(candidate.get("cancel_requested"))
            )
            if project_state is None or (
                project_state.get("status") != "active" and not cancellation_handoff
            ):
                # Tombstoning cancels ordinary queued work. The sole exception
                # is a previously signalled cancellation handoff: a replacement
                # worker may lease it only to cancel the linked execution before
                # acknowledging the job. Its worker path must not run user code.
                async with self._client.start_session() as session, await session.start_transaction():
                    pending = await self._jobs.find({
                        "organization_id": candidate["organization_id"],
                        "project_id": candidate["project_id"],
                        "status": {"$in": ["queued", "blocked"]},
                    }, session=session).to_list(length=100)
                    for pending_job in pending:
                        changed = await self._jobs.find_one_and_update(
                            {"_id": pending_job["_id"], "version": pending_job["version"],
                             "status": pending_job["status"]},
                            {"$set": {"status": "cancelled", "cancel_requested": True,
                                      "updated_at": now},
                             "$inc": {"version": 1}},
                            return_document=ReturnDocument.AFTER, session=session,
                        )
                        if changed is not None:
                            await self._events.insert_one({
                                "organization_id": changed["organization_id"],
                                "job_id": changed["job_id"], "version": changed["version"],
                                "event": "job.cancelled", "reason": "project_deletion",
                                "occurred_at": now,
                            }, session=session)
                continue
            dependencies = candidate.get("depends_on", [])
            if dependencies and not candidate.get("cancel_requested", False):
                rows = await self._jobs.find({
                    "organization_id": candidate["organization_id"],
                    "group_id": candidate["group_id"], "job_id": {"$in": dependencies},
                }).to_list(length=len(dependencies))
                if len(rows) != len(dependencies) or any(r["status"] != "completed" for r in rows):
                    if any(r["status"] in {"failed", "cancelled"} for r in rows):
                        async with self._client.start_session() as session, await session.start_transaction():
                            await fence_project_write(
                                self._projects, organization_id=candidate["organization_id"],
                                project_id=candidate["project_id"], session=session,
                            )
                            await self._jobs.update_one(
                                {"_id": candidate["_id"], "version": candidate["version"], "status": "queued"},
                                {"$set": {"status": "cancelled", "updated_at": now}, "$inc": {"version": 1}},
                                session=session,
                            )
                    continue
            token = uuid4().hex
            if self._client is None or self._projects is None:
                raise RuntimeError("parallel-job writes require transactional project lifecycle fencing")
            async with self._client.start_session() as session, await session.start_transaction():
                claimed = await self._jobs.find_one_and_update(
                    {"_id": candidate["_id"], "version": candidate["version"], "status": "queued"},
                    {"$set": {"status": "leased", "worker_id": worker_id, "lease_token": token,
                              "lease_expires_at": now + timedelta(seconds=lease_seconds), "updated_at": now},
                     "$inc": {"attempt": 1, "version": 1}},
                    return_document=ReturnDocument.AFTER, session=session,
                )
                if claimed is not None:
                    await fence_project_write(
                        self._projects, organization_id=claimed["organization_id"],
                        project_id=claimed["project_id"], session=session,
                        allow_deleting=bool(claimed.get("cancel_requested")),
                    )
                    await self._events.insert_one({
                        "organization_id": claimed["organization_id"], "job_id": claimed["job_id"],
                        "version": claimed["version"], "event": "job.leased",
                        "worker_id": worker_id, "occurred_at": now,
                    }, session=session)
            if claimed is not None:
                return self._from_doc(claimed)
        return None

    async def heartbeat(
        self, *, organization_id: str, job_id: str, worker_id: str,
        lease_token: str, lease_seconds: int = 60,
    ) -> None:
        if isinstance(lease_seconds, bool) or not 5 <= lease_seconds <= 600:
            raise ValueError("lease_seconds must be between 5 and 600")
        now = datetime.now(timezone.utc)
        if self._client is None or self._projects is None:
            raise RuntimeError("parallel-job writes require transactional project lifecycle fencing")
        async with self._client.start_session() as session, await session.start_transaction():
            current = await self._jobs.find_one({
                "organization_id": organization_id, "job_id": job_id,
                "worker_id": worker_id, "lease_token": lease_token,
                "status": "leased", "lease_expires_at": {"$gt": now},
                "cancel_requested": {"$ne": True},
            }, session=session)
            if current is None:
                raise ParallelJobConflict("worker lease is missing, expired or no longer owned")
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=current["project_id"], session=session, allow_deleting=True,
            )
            result = await self._jobs.update_one(
                {"organization_id": organization_id, "job_id": job_id,
                 "worker_id": worker_id, "lease_token": lease_token,
                 "status": "leased", "lease_expires_at": {"$gt": now},
                 "cancel_requested": {"$ne": True}},
                {"$set": {"lease_expires_at": now + timedelta(seconds=lease_seconds),
                          "updated_at": now}}, session=session,
            )
            if result.modified_count != 1:
                raise ParallelJobConflict("worker lease is missing, expired or no longer owned")

    async def checkpoint(
        self, *, organization_id: str, job_id: str, worker_id: str,
        lease_token: str, expected_version: int, checkpoint: dict[str, Any],
    ) -> ParallelJob:
        safe, digest = _checkpoint(checkpoint)
        now = datetime.now(timezone.utc)
        if self._client is None or self._projects is None:
            raise RuntimeError("parallel-job writes require transactional project lifecycle fencing")
        async with self._client.start_session() as session, await session.start_transaction():
            current = await self._jobs.find_one({
                "organization_id": organization_id, "job_id": job_id,
                "worker_id": worker_id, "lease_token": lease_token,
                "lease_expires_at": {"$gt": now}, "status": "leased",
                "version": expected_version, "cancel_requested": {"$ne": True},
            }, session=session)
            if current is None:
                raise ParallelJobConflict("job lease expired or checkpoint version changed")
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=current["project_id"], session=session, allow_deleting=True,
            )
            row = await self._jobs.find_one_and_update(
                {"_id": current["_id"], "version": expected_version, "status": "leased",
                 "cancel_requested": {"$ne": True}},
                {"$set": {"checkpoint": safe, "checkpoint_sha256": digest, "updated_at": now},
                 "$inc": {"version": 1}},
                return_document=ReturnDocument.AFTER, session=session,
            )
            if row is None:
                raise ParallelJobConflict("job lease expired or checkpoint version changed")
            await self._events.insert_one({
                "organization_id": organization_id, "job_id": job_id, "version": row["version"],
                "event": "job.checkpointed", "checkpoint_sha256": digest, "occurred_at": now,
            }, session=session)
        return self._from_doc(row)

    async def get_claimed(
        self, *, organization_id: str, project_id: str, job_id: str,
        worker_id: str, lease_token: str,
    ) -> dict[str, Any] | None:
        """Return private execution data only while the exact worker lease is active."""
        now = datetime.now(timezone.utc)
        row = await self._jobs.find_one({
            "organization_id": organization_id, "project_id": project_id,
            "job_id": job_id, "worker_id": worker_id, "lease_token": lease_token,
            "status": "leased", "lease_expires_at": {"$gt": now},
        })
        if row is None:
            return None
        checkpoint = row.get("checkpoint")
        digest = row.get("checkpoint_sha256")
        if checkpoint is not None:
            _, actual_digest = _checkpoint(checkpoint)
            if actual_digest != digest:
                raise ParallelJobConflict("persisted checkpoint integrity verification failed")
        return {
            "payload": row.get("payload", {}),
            "checkpoint": checkpoint,
            "cancel_requested": bool(row.get("cancel_requested", False)),
            "version": row["version"],
        }

    async def retry(
        self, *, organization_id: str, job_id: str, worker_id: str,
        lease_token: str, expected_version: int, delay_seconds: int = 5,
    ) -> ParallelJob:
        """Release a transiently failed job for bounded exponential retry."""
        if isinstance(delay_seconds, bool) or not 0 <= delay_seconds <= 900:
            raise ValueError("retry delay must be between 0 and 900 seconds")
        now = datetime.now(timezone.utc)
        if self._client is None or self._projects is None:
            raise RuntimeError("parallel-job writes require transactional project lifecycle fencing")
        async with self._client.start_session() as session, await session.start_transaction():
            current = await self._jobs.find_one({
                "organization_id": organization_id, "job_id": job_id,
                "worker_id": worker_id, "lease_token": lease_token,
                "status": "leased", "version": expected_version,
                "lease_expires_at": {"$gt": now},
            }, session=session)
            if current is None:
                raise ParallelJobConflict("worker lease changed before retry scheduling")
            project = await self._projects.find_one(
                {"organization_id": organization_id, "project_id": current["project_id"]},
                session=session,
            )
            if project is None:
                raise ParallelJobConflict("project no longer exists")
            # A transient failure is not permission to requeue work after the
            # project tombstone. Release the lease as terminal cancellation so
            # deletion can drain without waiting for lease expiry or restarting
            # this worker into an active-only fence failure.
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=current["project_id"], session=session,
                allow_deleting=True,
            )
            deleting = project.get("status") == "deleting"
            cancelled = bool(current.get("cancel_requested")) or deleting
            retryable = (
                not deleting
                and current["attempt"] < current["max_attempts"]
                and not cancelled
            )
            outcome = "cancelled" if cancelled else "queued" if retryable else "failed"
            updated = await self._jobs.find_one_and_update(
                {"_id": current["_id"], "organization_id": organization_id,
                 "version": expected_version, "worker_id": worker_id,
                 "lease_token": lease_token, "status": "leased",
                 "lease_expires_at": {"$gt": now}},
                {"$set": {"status": outcome, "worker_id": None, "lease_token": None,
                          "lease_expires_at": None,
                          "available_at": now + timedelta(seconds=delay_seconds),
                          "updated_at": now},
                 "$unset": {"cancel_requested": ""},
                 "$inc": {"version": 1}},
                return_document=ReturnDocument.AFTER, session=session,
            )
            if updated is None:
                raise ParallelJobConflict("job changed while retry was being scheduled")
            await self._events.insert_one({
                "organization_id": organization_id, "job_id": job_id,
                "version": updated["version"],
                "event": "job.retry_scheduled" if outcome == "queued" else f"job.{outcome}",
                "attempt": updated["attempt"], "occurred_at": now,
            }, session=session)
        return self._from_doc(updated)

    async def finish(
        self, *, organization_id: str, job_id: str, worker_id: str,
        lease_token: str, expected_version: int, outcome: str,
    ) -> ParallelJob:
        if outcome not in _TERMINAL:
            raise ValueError("outcome must be completed, failed or cancelled")
        now = datetime.now(timezone.utc)
        if self._client is None or self._projects is None:
            raise RuntimeError("parallel-job writes require transactional project lifecycle fencing")
        async with self._client.start_session() as session, await session.start_transaction():
            current = await self._jobs.find_one({
                "organization_id": organization_id, "job_id": job_id,
                "worker_id": worker_id, "lease_token": lease_token,
                "lease_expires_at": {"$gt": now}, "status": "leased",
            }, session=session)
            if current is None:
                raise ParallelJobConflict("job lease expired or job state changed")
            current_version = current.get("version")
            cancellation_advanced = (
                current_version == expected_version + 1
                and bool(current.get("cancel_requested"))
            )
            if current_version != expected_version and not cancellation_advanced:
                raise ParallelJobConflict("job lease expired or job state changed")
            project = await self._projects.find_one(
                {"organization_id": organization_id, "project_id": current["project_id"]},
                session=session,
            )
            if project is None:
                raise ParallelJobConflict("project no longer exists")
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=current["project_id"], session=session, allow_deleting=True,
            )
            # A worker that has already completed before the deletion drain
            # signals cancellation may persist its terminal result. The tombstone
            # still prevents new claims and the blocked dependents are cancelled
            # below; an explicit cancellation request always wins.
            final_outcome = "cancelled" if current.get("cancel_requested") else outcome
            row = await self._jobs.find_one_and_update(
                {"_id": current["_id"], "version": current_version,
                 "worker_id": worker_id, "lease_token": lease_token, "status": "leased"},
                {"$set": {"status": final_outcome, "worker_id": None, "lease_token": None,
                          "lease_expires_at": None, "updated_at": now},
                 "$inc": {"version": 1}},
                return_document=ReturnDocument.AFTER, session=session,
            )
            if row is None:
                raise ParallelJobConflict("job lease expired or job state changed")
            await self._events.insert_one({
                "organization_id": organization_id, "job_id": job_id, "version": row["version"],
                "event": f"job.{final_outcome}", "occurred_at": now,
            }, session=session)
            if final_outcome == "completed":
                if project.get("status") == "active":
                    await self._jobs.update_many(
                        {"organization_id": organization_id, "project_id": row["project_id"],
                         "group_id": row["group_id"], "status": "blocked", "depends_on": job_id},
                        {"$set": {"status": "queued", "available_at": now, "updated_at": now},
                         "$inc": {"version": 1}}, session=session,
                    )
                else:
                    await self._jobs.update_many(
                        {"organization_id": organization_id, "project_id": row["project_id"],
                         "group_id": row["group_id"], "status": "blocked"},
                        {"$set": {"status": "cancelled", "cancel_requested": True,
                                  "updated_at": now}, "$inc": {"version": 1}}, session=session,
                    )
        return self._from_doc(row)

    async def cancel_group(
        self, *, organization_id: str, project_id: str, group_id: str,
        audit_store: Any | None = None,
        audit_event: dict[str, Any] | None = None,
    ) -> int:
        if (audit_store is None) != (audit_event is None):
            raise ValueError("parallel-job audit store and event must be provided together")
        if audit_event is not None and not isinstance(audit_event, dict):
            raise ValueError("parallel-job audit event must be an object")
        now = datetime.now(timezone.utc)
        if self._client is None or self._projects is None:
            raise RuntimeError("parallel-job writes require transactional project lifecycle fencing")
        async with self._client.start_session() as session, await session.start_transaction():
            # Cancellation is a drain operation, not new project work. It
            # must remain available after the project tombstone.
            project = await self._projects.find_one(
                {"organization_id": organization_id, "project_id": project_id},
                session=session,
            )
            if project is None:
                raise ParallelJobConflict("project no longer exists")
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session, allow_deleting=True,
            )
            deleting = project.get("status") == "deleting"
            queued_update = (
                {"$set": {"status": "cancelled", "cancel_requested": True,
                          "updated_at": now}, "$inc": {"version": 1}}
                if deleting else
                {"$set": {"status": "queued", "cancel_requested": True,
                          "available_at": now, "updated_at": now}, "$inc": {"version": 1}}
            )
            queued = await self._jobs.update_many(
                {"organization_id": organization_id, "project_id": project_id,
                 "group_id": group_id, "status": {"$in": ["queued", "blocked"]}},
                queued_update,
                session=session,
            )
            leased = await self._jobs.update_many(
                {"organization_id": organization_id, "project_id": project_id,
                 "group_id": group_id, "status": "leased"},
                {"$set": {"cancel_requested": True, "updated_at": now}},
                session=session,
            )
            cancelled_count = queued.modified_count + leased.modified_count
            if audit_store is not None:
                event = dict(audit_event)
                metadata = dict(event.get("metadata") or {})
                metadata["cancelled_count"] = cancelled_count
                event["metadata"] = metadata
                await audit_store.append(**event, session=session)
        return cancelled_count

    async def cancel_project_for_deletion(
        self, *, organization_id: str, project_id: str, limit: int = 100,
    ) -> dict[str, int]:
        """Boundedly cancel queued work and signal/revoke every project worker lease."""
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 500:
            raise ValueError("project parallel-job drain limit is invalid")
        if self._client is None or self._projects is None or self._audit_store is None:
            raise RuntimeError("parallel-job deletion drain requires transaction, lifecycle and audit stores")
        now = datetime.now(timezone.utc)
        queued_cancelled = 0
        active_signalled = 0
        stale_leases_cancelled = 0
        async with self._client.start_session() as session, await session.start_transaction():
            project = await self._projects.find_one(
                {"organization_id": organization_id, "project_id": project_id},
                session=session,
            )
            if project is None or project.get("status") != "deleting":
                raise ParallelJobConflict("parallel-job deletion drain requires a committed project tombstone")
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session, allow_deleting=True,
            )
            queued_rows = await self._jobs.find({
                "organization_id": organization_id, "project_id": project_id,
                "status": {"$in": ["queued", "blocked"]},
            }, session=session).sort("created_at", 1).limit(limit).to_list(length=limit)
            for current in queued_rows:
                updated = await self._jobs.find_one_and_update(
                    {"_id": current["_id"], "version": current["version"],
                     "status": current["status"]},
                    {"$set": {
                        "status": "cancelled", "cancel_requested": True,
                        "cancel_requested_at": now, "updated_at": now,
                    }, "$inc": {"version": 1}},
                    return_document=ReturnDocument.AFTER, session=session,
                )
                if updated is None:
                    continue
                await self._events.insert_one({
                    "organization_id": organization_id, "job_id": current["job_id"],
                    "version": updated["version"], "event": "job.cancelled",
                    "reason": "project_deletion", "occurred_at": now,
                }, session=session)
                await self._audit_store.append(
                    organization_id=organization_id,
                    actor_issuer="https://odei-studio.internal",
                    actor_subject="project-deletion-worker",
                    action="project.deletion.parallel_job_drain",
                    target_type="nexus_parallel_job", target_id=current["job_id"],
                    outcome="success", request_id=uuid4().hex,
                    metadata={"project_id": project_id, "from_status": current["status"],
                              "to_status": "cancelled", "lease_expired": False},
                    session=session,
                )
                queued_cancelled += 1

            live_rows = await self._jobs.find({
                "organization_id": organization_id, "project_id": project_id,
                "status": "leased", "lease_expires_at": {"$gt": now},
                "cancel_requested": {"$ne": True},
            }, session=session).sort("created_at", 1).limit(limit).to_list(length=limit)
            stale_rows = await self._jobs.find({
                "organization_id": organization_id, "project_id": project_id,
                "status": "leased", "lease_expires_at": {"$lte": now},
            }, session=session).sort("created_at", 1).limit(limit).to_list(length=limit)
            missing_lease_rows = await self._jobs.find({
                "organization_id": organization_id, "project_id": project_id,
                "status": "leased", "lease_expires_at": {"$in": [None]},
            }, session=session).sort("created_at", 1).limit(limit).to_list(length=limit)

            async def signal_or_revoke_lease(current: dict[str, Any], *, terminalize: bool) -> bool:
                updated = await self._jobs.find_one_and_update(
                    {"_id": current["_id"], "version": current["version"],
                     "status": "leased"},
                    {"$set": {
                        "status": "cancelled" if terminalize else "leased",
                        "cancel_requested": True, "cancel_requested_at": now,
                        "updated_at": now,
                        **({
                            "worker_id": None, "lease_token": None,
                            "lease_expires_at": None,
                        } if terminalize else {}),
                    }, "$inc": {"version": 1}},
                    return_document=ReturnDocument.AFTER, session=session,
                )
                if updated is None:
                    return False
                await self._events.insert_one({
                    "organization_id": organization_id, "job_id": current["job_id"],
                    "version": updated["version"],
                    "event": "job.cancelled" if terminalize else "job.cancel_requested",
                    "reason": "project_deletion", "occurred_at": now,
                }, session=session)
                await self._audit_store.append(
                    organization_id=organization_id,
                    actor_issuer="https://odei-studio.internal",
                    actor_subject="project-deletion-worker",
                    action="project.deletion.parallel_job_drain",
                    target_type="nexus_parallel_job", target_id=current["job_id"],
                    outcome="success", request_id=uuid4().hex,
                    metadata={"project_id": project_id, "from_status": "leased",
                              "to_status": "cancelled" if terminalize else "leased",
                              "lease_expired": terminalize},
                    session=session,
                )
                return True

            for current in live_rows:
                if await signal_or_revoke_lease(current, terminalize=False):
                    active_signalled += 1
            stale_ids = {row["_id"] for row in stale_rows}
            for current in (*stale_rows, *(
                row for row in missing_lease_rows if row["_id"] not in stale_ids
            )):
                if await signal_or_revoke_lease(current, terminalize=True):
                    stale_leases_cancelled += 1

            queued_remaining = await self._jobs.count_documents({
                "organization_id": organization_id, "project_id": project_id,
                "status": {"$in": ["queued", "blocked"]},
            }, session=session)
            active_remaining = await self._jobs.count_documents({
                "organization_id": organization_id, "project_id": project_id,
                "status": "leased",
            }, session=session)
            await self._groups.update_many(
                {"organization_id": organization_id, "project_id": project_id},
                {"$set": {
                    "status": "cancelled" if active_remaining == 0 and queued_remaining == 0 else "cancelling",
                    "updated_at": now,
                }},
                session=session,
            )
        return {
            "queued_cancelled": queued_cancelled,
            "active_signalled": active_signalled,
            "stale_leases_cancelled": stale_leases_cancelled,
            "queued_remaining": queued_remaining,
            "active_remaining": active_remaining,
        }

    async def cancellation_requested(
        self, *, organization_id: str, job_id: str, worker_id: str, lease_token: str,
    ) -> bool:
        row = await self._jobs.find_one({
            "organization_id": organization_id, "job_id": job_id,
            "worker_id": worker_id, "lease_token": lease_token, "status": "leased",
        })
        if row is None:
            raise ParallelJobConflict("worker no longer owns this job lease")
        return bool(row.get("cancel_requested", False))

    async def get(self, *, organization_id: str, project_id: str, job_id: str) -> ParallelJob | None:
        row = await self._jobs.find_one({
            "organization_id": organization_id, "project_id": project_id, "job_id": job_id,
        })
        return self._from_doc(row) if row else None

    @staticmethod
    def _from_doc(row: dict[str, Any]) -> ParallelJob:
        return ParallelJob(
            id=row["job_id"], group_id=row["group_id"],
            organization_id=row["organization_id"], project_id=row["project_id"],
            status=row["status"], version=row["version"], attempt=row["attempt"],
            max_attempts=row["max_attempts"], checkpoint=row.get("checkpoint"),
            checkpoint_sha256=row.get("checkpoint_sha256"), worker_id=row.get("worker_id"),
            lease_token=row.get("lease_token"), lease_expires_at=row.get("lease_expires_at"),
        )


    async def delete_project_for_deletion(
        self, *, organization_id: str, project_id: str,
        audit_store: Any | None = None, limit: int = 100,
    ) -> dict[str, int | bool]:
        """Delete terminal parallel-job events, jobs and groups in bounded batches."""
        audit = audit_store or self._audit_store
        if (
            not isinstance(organization_id, str) or not organization_id
            or not isinstance(project_id, str) or not project_id
            or audit is None
            or isinstance(limit, bool) or not isinstance(limit, int)
            or not 1 <= limit <= 500
        ):
            raise ValueError("project parallel-job cleanup arguments are invalid")
        deleted_events = 0
        deleted_jobs = 0
        deleted_groups = 0
        async with self._client.start_session() as session, await session.start_transaction():
            project = await self._projects.find_one(
                {
                    "organization_id": organization_id,
                    "project_id": project_id,
                    "status": "deleting",
                },
                session=session,
            )
            if project is None:
                raise ParallelJobConflict(
                    "parallel-job cleanup requires a committed project tombstone"
                )
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session, allow_deleting=True,
            )
            query = {"organization_id": organization_id, "project_id": project_id}
            active_jobs = await self._jobs.count_documents(
                {**query, "status": {"$nin": list(_TERMINAL)}},
                session=session,
            )
            if active_jobs == 0:
                event_rows = await self._events.find(
                    query, {"_id": 1}, session=session,
                ).sort("_id", 1).limit(limit).to_list(length=limit)
                event_ids = [row["_id"] for row in event_rows]
                if event_ids:
                    result = await self._events.delete_many(
                        {**query, "_id": {"$in": event_ids}}, session=session,
                    )
                    deleted_events = result.deleted_count
            events_remaining = await self._events.count_documents(query, session=session)
            if active_jobs == 0 and events_remaining == 0:
                job_rows = await self._jobs.find(
                    query, {"_id": 1}, session=session,
                ).sort("_id", 1).limit(limit).to_list(length=limit)
                job_ids = [row["_id"] for row in job_rows]
                if job_ids:
                    result = await self._jobs.delete_many(
                        {**query, "_id": {"$in": job_ids}}, session=session,
                    )
                    deleted_jobs = result.deleted_count
            jobs_remaining = await self._jobs.count_documents(query, session=session)
            if active_jobs == 0 and events_remaining == 0 and jobs_remaining == 0:
                group_rows = await self._groups.find(
                    query, {"_id": 1}, session=session,
                ).sort("_id", 1).limit(limit).to_list(length=limit)
                group_ids = [row["_id"] for row in group_rows]
                if group_ids:
                    result = await self._groups.delete_many(
                        {**query, "_id": {"$in": group_ids}}, session=session,
                    )
                    deleted_groups = result.deleted_count
            groups_remaining = await self._groups.count_documents(query, session=session)
            if deleted_events or deleted_jobs or deleted_groups:
                await audit.append(
                    organization_id=organization_id,
                    actor_issuer="https://odei-studio.internal",
                    actor_subject="project-deletion-worker",
                    action="project.deletion.parallel_job_purge_batch",
                    target_type="project", target_id=project_id,
                    outcome="success", request_id=uuid4().hex,
                    metadata={
                        "deleted_events": deleted_events,
                        "events_remaining": events_remaining,
                        "deleted_jobs": deleted_jobs,
                        "jobs_remaining": jobs_remaining,
                        "deleted_groups": deleted_groups,
                        "groups_remaining": groups_remaining,
                        "active_jobs": active_jobs,
                        "limit": limit,
                    },
                    session=session,
                )
        return {
            "deleted_events": deleted_events,
            "events_remaining": events_remaining,
            "deleted_jobs": deleted_jobs,
            "jobs_remaining": jobs_remaining,
            "deleted_groups": deleted_groups,
            "groups_remaining": groups_remaining,
            "active_jobs": active_jobs,
            "complete": (
                active_jobs == 0 and events_remaining == 0
                and jobs_remaining == 0 and groups_remaining == 0
            ),
        }


class GitWorktreeManager:
    """Create isolated Git worktrees under one trusted root without shell execution."""

    def __init__(self, repository: str | Path, worktree_root: str | Path):
        repository_path = Path(repository)
        root_path = Path(worktree_root)
        if repository_path.is_symlink() or root_path.is_symlink():
            raise ValueError("repository and worktree root cannot be symbolic links")
        self.repository = repository_path.resolve(strict=True)
        self.root = root_path.resolve(strict=True)
        if not (self.repository / ".git").exists() or not self.root.is_dir() or self.repository == self.root:
            raise ValueError("repository must be a Git worktree and root must be separate")

    def create(self, *, job_id: str, base_commit: str) -> Path:
        _identifier(job_id, "job_id")
        if not re.fullmatch(r"[a-f0-9]{40,64}", base_commit):
            raise ValueError("base_commit must be a full Git object ID")
        target = (self.root / job_id).resolve()
        if target.parent != self.root or target.exists() or target.is_symlink():
            raise ValueError("worktree target is not a fresh child of the trusted root")
        result = subprocess.run(
            ["git", "-C", str(self.repository), "worktree", "add", "--detach", str(target), base_commit],
            capture_output=True, text=True, timeout=30, check=False,
        )
        if result.returncode:
            raise ParallelJobError("Git could not create an isolated worktree")
        return target

    def remove(self, worktree: str | Path) -> None:
        target = Path(worktree)
        if target.is_symlink() or target.resolve(strict=True).parent != self.root:
            raise ValueError("worktree is outside the trusted root")
        result = subprocess.run(
            ["git", "-C", str(self.repository), "worktree", "remove", "--force", str(target)],
            capture_output=True, text=True, timeout=30, check=False,
        )
        if result.returncode:
            raise ParallelJobError("Git could not remove the isolated worktree")
