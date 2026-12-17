"""Durable, tenant-scoped NEXUS execution-run lifecycle and worker leasing."""
from __future__ import annotations

import dataclasses
import re
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pymongo import ReturnDocument

from odei_api.services.project_lifecycle import fence_project_write
from odei_api.services.task_store import MongoTaskStore
from odei_api.services.tasks import TaskStatus, build_task_final_report, identity_owner_key

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@/-]{0,127}$")
_PROFILE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
_SHA256 = re.compile(r"^[a-f0-9]{64}$")
_MAX_ARGS = 32
_MAX_ARG_CHARS = 1024

class ExecutionRunError(RuntimeError):
    """Base error for execution-run lifecycle failures."""
class ExecutionRunConflict(ExecutionRunError):
    """A version, state or lease precondition no longer matches."""
class ExecutionRunNotFound(ExecutionRunError):
    """A tenant-scoped execution run does not exist."""

class ExecutionRunStatus(str, Enum):
    QUEUED = "queued"
    LEASED = "leased"
    RUNNING = "running"
    COLLECTING = "collecting"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"

_TERMINAL = {ExecutionRunStatus.COMPLETED, ExecutionRunStatus.FAILED,
             ExecutionRunStatus.CANCELLED, ExecutionRunStatus.EXPIRED}
_TRANSITIONS = {
    ExecutionRunStatus.QUEUED: {ExecutionRunStatus.LEASED, ExecutionRunStatus.CANCELLED, ExecutionRunStatus.EXPIRED},
    ExecutionRunStatus.LEASED: {ExecutionRunStatus.RUNNING, ExecutionRunStatus.QUEUED, ExecutionRunStatus.CANCELLED, ExecutionRunStatus.FAILED},
    ExecutionRunStatus.RUNNING: {ExecutionRunStatus.COLLECTING, ExecutionRunStatus.CANCELLED, ExecutionRunStatus.FAILED},
    ExecutionRunStatus.COLLECTING: {ExecutionRunStatus.COMPLETED, ExecutionRunStatus.CANCELLED, ExecutionRunStatus.FAILED},
    ExecutionRunStatus.COMPLETED: set(), ExecutionRunStatus.FAILED: set(),
    ExecutionRunStatus.CANCELLED: set(), ExecutionRunStatus.EXPIRED: set(),
}

def _terminal_task_report(
    task: Mapping[str, Any], status: TaskStatus,
    plan_steps: list[dict[str, Any]], now: datetime,
) -> dict[str, Any] | None:
    """Build the same durable terminal report used by the task lifecycle store."""
    document = dict(task)
    # Older task records may predate owner/goal fields; terminal cancellation and
    # expiry reporting must remain recoverable for those durable records.
    document.setdefault("owner_id", "system")
    if not isinstance(document.get("goal"), str) or not document["goal"].strip():
        document["goal"] = "Legacy task"
    document["status"] = status.value
    document["plan_steps"] = plan_steps
    document["final_report"] = None
    record = MongoTaskStore._to_record(document)
    report = build_task_final_report(status, record.plan_steps, generated_at=now)
    if report is None:
        return None
    return MongoTaskStore._final_report_document(report)


def _cancel_unfinished_plan_steps(steps: Any, now: datetime) -> list[dict[str, Any]]:
    """Mirror task cancellation semantics when execution-run code finalizes a task."""
    if steps is None:
        return []
    if not isinstance(steps, list):
        raise ExecutionRunConflict("task plan steps are malformed; refusing partial cancellation")
    cancelled: list[dict[str, Any]] = []
    for step in steps:
        if not isinstance(step, Mapping):
            raise ExecutionRunConflict("task plan step is malformed; refusing partial cancellation")
        updated = dict(step)
        if updated.get("status") not in {
            "blocked", "ready", "running", "validating", "succeeded", "failed", "cancelled",
        }:
            raise ExecutionRunConflict("task plan step status is malformed; refusing partial cancellation")
        if updated["status"] not in {"succeeded", "cancelled"}:
            updated["status"] = "cancelled"
            updated["updated_at"] = now
        cancelled.append(updated)
    return cancelled

def _identifier(value: str, field: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError(f"{field} is invalid")
    return value

def validate_execution_request(*, profile_id: str, snapshot_sha256: str,
                                arguments: tuple[str, ...] | list[str]) -> tuple[str, ...]:
    """Validate bounded identifiers and argv; never accept shell command strings."""
    if not isinstance(profile_id, str) or not _PROFILE.fullmatch(profile_id):
        raise ValueError("profile_id is invalid")
    if not isinstance(snapshot_sha256, str) or not _SHA256.fullmatch(snapshot_sha256):
        raise ValueError("snapshot_sha256 must be a lowercase SHA-256 digest")
    if isinstance(arguments, (str, bytes)) or not isinstance(arguments, (tuple, list)):
        raise TypeError("arguments must be a bounded argument vector")
    if len(arguments) > _MAX_ARGS:
        raise ValueError("too many execution arguments")
    result = tuple(arguments)
    if any(not isinstance(arg, str) or not arg or len(arg) > _MAX_ARG_CHARS
           or any(ord(char) < 32 or ord(char) == 127 for char in arg) for arg in result):
        raise ValueError("execution argument is invalid")
    return result

@dataclasses.dataclass(frozen=True)
class ExecutionRun:
    id: str
    organization_id: str
    project_id: str
    task_id: str
    requester_issuer: str
    requester_subject: str
    profile_id: str
    snapshot_sha256: str
    arguments: tuple[str, ...]
    snapshot_id: str | None = None
    idempotency_key: str | None = None
    plan_step_id: str | None = None
    status: ExecutionRunStatus = ExecutionRunStatus.QUEUED
    version: int = 0
    attempts: int = 0
    max_attempts: int = 3
    worker_id: str | None = None
    lease_token: str | None = dataclasses.field(default=None, repr=False, compare=False)
    lease_expires_at: datetime | None = None
    cancel_requested: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None
    repository_binding_version: int | None = None
    repository_id: int | None = None
    repository_node_id: str | None = None
    repository_installation_id: int | None = None
    repository_owner: str | None = None
    repository_name: str | None = None
    repository_default_branch: str | None = None
    repository_base_sha: str | None = None
    worker_commit_sha: str | None = None
    worker_tree_sha: str | None = None
    worker_branch: str | None = None
    worker_pull_request_number: int | None = None
    worker_pull_request_url: str | None = None
    worker_provenance_at: datetime | None = None
    specialist_agent_id: str | None = None
    specialist_role: str | None = None

    def __post_init__(self) -> None:
        for name in ("id", "organization_id", "project_id", "task_id"):
            _identifier(getattr(self, name), name)
        if not isinstance(self.requester_issuer, str) or not self.requester_issuer.startswith("https://"):
            raise ValueError("requester_issuer must be an HTTPS issuer")
        if (not isinstance(self.requester_subject, str) or not self.requester_subject.strip()
                or len(self.requester_subject) > 512
                or any(ord(char) < 32 or ord(char) == 127 for char in self.requester_subject)):
            raise ValueError("requester_subject is invalid")
        if not 1 <= self.max_attempts <= 10 or self.attempts < 0 or self.version < 0:
            raise ValueError("execution run counters are invalid")
        validate_execution_request(profile_id=self.profile_id,
                                   snapshot_sha256=self.snapshot_sha256,
                                   arguments=self.arguments)
        if self.idempotency_key is not None and (
            not isinstance(self.idempotency_key, str) or not self.idempotency_key.strip()
            or len(self.idempotency_key) > 256
            or any(ord(char) < 32 or ord(char) == 127 for char in self.idempotency_key)
        ):
            raise ValueError("idempotency_key must be a bounded non-empty string")
        if self.plan_step_id is not None and (
            not isinstance(self.plan_step_id, str)
            or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", self.plan_step_id)
        ):
            raise ValueError("plan_step_id is invalid")
        if self.plan_step_id is not None and self.idempotency_key is None:
            raise ValueError("plan-step execution requires an idempotency key")
        if (self.specialist_agent_id is None) != (self.specialist_role is None):
            raise ValueError("specialist execution binding metadata must be complete")
        if self.specialist_agent_id is not None:
            _identifier(self.specialist_agent_id, "specialist_agent_id")
            if self.specialist_role != "test_engineer":
                raise ValueError("specialist execution binding role is unsupported")
        repository_fields = (
            self.repository_binding_version, self.repository_id, self.repository_node_id,
            self.repository_installation_id, self.repository_owner, self.repository_name,
            self.repository_default_branch, self.repository_base_sha,
        )
        if any(value is not None for value in repository_fields) and (
                any(value is None for value in repository_fields)
                or isinstance(self.repository_binding_version, bool)
                or not isinstance(self.repository_binding_version, int)
                or self.repository_binding_version < 1
                or isinstance(self.repository_id, bool) or not isinstance(self.repository_id, int)
                or self.repository_id < 1
                or isinstance(self.repository_installation_id, bool)
                or not isinstance(self.repository_installation_id, int)
                or self.repository_installation_id < 1
                or not isinstance(self.repository_node_id, str) or not self.repository_node_id
                or not isinstance(self.repository_owner, str) or not self.repository_owner
                or not isinstance(self.repository_name, str) or not self.repository_name
                or not isinstance(self.repository_default_branch, str) or not self.repository_default_branch
                or not isinstance(self.repository_base_sha, str)
                or not re.fullmatch(r"[0-9a-f]{40}", self.repository_base_sha)
        ):
            raise ValueError("trusted repository execution binding is incomplete or invalid")
        provenance_fields = (
            self.worker_commit_sha, self.worker_tree_sha, self.worker_branch,
            self.worker_pull_request_number, self.worker_pull_request_url,
            self.worker_provenance_at,
        )
        if any(value is not None for value in provenance_fields) and (
                any(value is None for value in provenance_fields)
                or not self.repository_binding_version
                or not isinstance(self.worker_commit_sha, str)
                or not re.fullmatch(r"[0-9a-f]{40}", self.worker_commit_sha)
                or not isinstance(self.worker_tree_sha, str)
                or not re.fullmatch(r"[0-9a-f]{40}", self.worker_tree_sha)
                or self.worker_branch != f"odei/nexus/{self.id}"
                or isinstance(self.worker_pull_request_number, bool)
                or not isinstance(self.worker_pull_request_number, int)
                or self.worker_pull_request_number < 1
                or not isinstance(self.worker_pull_request_url, str)
                or self.worker_pull_request_url.casefold() != f"https://github.com/{self.repository_owner}/{self.repository_name}/pull/{self.worker_pull_request_number}".casefold()
                or not isinstance(self.worker_provenance_at, datetime)
        ):
            raise ValueError("worker repository provenance is incomplete or invalid")

def _event(run: ExecutionRun, *, event_type: str, version: int,
           actor_id: str, **fields: Any) -> dict[str, Any]:
    return {"event_id": str(uuid4()), "organization_id": run.organization_id,
            "project_id": run.project_id, "task_id": run.task_id, "run_id": run.id,
            "actor_id": actor_id, "type": event_type, "version": version,
            "occurred_at": datetime.now(timezone.utc), **fields}

class MongoExecutionRunStore:
    """MongoDB run queue with transactional events and expiring worker leases."""
    def __init__(
        self, runs: Any, events: Any, client: Any,
        audit_store: Any | None = None, *, projects: Any,
        snapshots: Any | None = None,
    ):
        if projects is None:
            raise ValueError("Project lifecycle storage is required for execution-run mutations")
        self._runs, self._events, self._client, self._audit = runs, events, client, audit_store
        self._projects = projects
        self._snapshots = snapshots

    async def initialize(self) -> None:
        await self._runs.create_index([("organization_id", 1), ("_id", 1)], unique=True)
        await self._runs.create_index([("status", 1), ("created_at", 1), ("available_at", 1)])
        await self._runs.create_index([("status", 1), ("lease_expires_at", 1)])
        await self._runs.create_index([("organization_id", 1), ("project_id", 1), ("created_at", -1)])
        await self._runs.create_index([("organization_id", 1), ("project_id", 1), ("status", 1)])
        await self._runs.create_index([
            ("organization_id", 1), ("project_id", 1), ("dispatch_gate.group_id", 1),
        ])
        await self._runs.create_index([
            ("organization_id", 1), ("project_id", 1), ("status", 1),
            ("dispatch_gate.state", 1), ("dispatch_gate.depends_on_run_ids", 1),
        ])
        await self._runs.create_index(
            [("organization_id", 1), ("active_task_id", 1)], unique=True,
            partialFilterExpression={"active_task_id": {"$exists": True}},
        )
        await self._runs.create_index(
            [("organization_id", 1), ("idempotency_key", 1)], unique=True,
            partialFilterExpression={"idempotency_key": {"$type": "string"}},
        )
        await self._events.create_index([("organization_id", 1), ("run_id", 1), ("version", 1)], unique=True)

    async def _audit_in_transaction(self, event: Mapping[str, Any] | None, session: Any) -> None:
        if event is None:
            return
        if self._audit is None:
            raise RuntimeError("Audit storage is required for execution-run mutations")
        await self._audit.append(**dict(event), session=session)

    @staticmethod
    def _document(run: ExecutionRun, now: datetime) -> dict[str, Any]:
        return {"_id": run.id, "organization_id": run.organization_id,
                "project_id": run.project_id, "task_id": run.task_id,
                "requester_issuer": run.requester_issuer, "requester_subject": run.requester_subject,
                "profile_id": run.profile_id, "snapshot_sha256": run.snapshot_sha256,
                "snapshot_id": run.snapshot_id, "arguments": list(run.arguments),
                **({"idempotency_key": run.idempotency_key, "plan_step_id": run.plan_step_id}
                   if run.idempotency_key is not None else {}),
                "status": run.status.value,
                "version": run.version, "attempts": run.attempts, "max_attempts": run.max_attempts,
                "worker_id": None, "lease_token": None, "lease_expires_at": None,
                "cancel_requested": False, "active_task_id": run.task_id,
                "repository_binding_version": run.repository_binding_version,
                "repository_id": run.repository_id,
                "repository_node_id": run.repository_node_id,
                "repository_installation_id": run.repository_installation_id,
                "repository_owner": run.repository_owner,
                "repository_name": run.repository_name,
                "repository_default_branch": run.repository_default_branch,
                "repository_base_sha": run.repository_base_sha,
                "worker_commit_sha": run.worker_commit_sha,
                "worker_tree_sha": run.worker_tree_sha,
                "worker_branch": run.worker_branch,
                "worker_pull_request_number": run.worker_pull_request_number,
                "worker_pull_request_url": run.worker_pull_request_url,
                "worker_provenance_at": run.worker_provenance_at,
                "available_at": now, "created_at": now, "updated_at": now}

    async def create(self, run: ExecutionRun, *, audit_event: Mapping[str, Any] | None = None) -> ExecutionRun:
        if run.status is not ExecutionRunStatus.QUEUED or run.version != 0 or run.attempts != 0:
            raise ValueError("new execution runs must begin queued at version and attempt zero")
        now = datetime.now(timezone.utc)
        document = self._document(run, now)
        async with self._client.start_session() as session, await session.start_transaction():
            if self._projects is not None:
                await fence_project_write(
                    self._projects, organization_id=run.organization_id,
                    project_id=run.project_id, session=session,
                )
            await self._runs.insert_one(document, session=session)
            await self._events.insert_one(_event(run, event_type="execution.queued", version=0,
                                                  actor_id=run.requester_subject), session=session)
            await self._audit_in_transaction(audit_event, session)
        return self._from_document(document)

    async def create_approved_task_run(
        self, run: ExecutionRun, *, tasks: Any, task_events: Any,
        expected_task_version: int, audit_event: Mapping[str, Any],
        require_autonomous_continuation: bool = False,
        dispatch_actor_id: str | None = None,
    ) -> ExecutionRun:
        """Atomically consume an approved/repairable task or owner-consented continuation."""
        if run.status is not ExecutionRunStatus.QUEUED or run.version != 0 or run.attempts != 0:
            raise ValueError("new execution runs must begin queued at version and attempt zero")
        if not run.snapshot_id:
            raise ValueError("approved execution runs must reference a durable workspace snapshot")
        now = datetime.now(timezone.utc)
        document = self._document(run, now)
        async with self._client.start_session() as session, await session.start_transaction():
            if self._projects is not None:
                await fence_project_write(
                    self._projects, organization_id=run.organization_id,
                    project_id=run.project_id, session=session,
                )
            if run.idempotency_key is not None:
                existing = await self._runs.find_one({
                    "organization_id": run.organization_id,
                    "idempotency_key": run.idempotency_key,
                }, session=session)
                if existing is not None:
                    same_request = all((
                        existing.get(field) == expected for field, expected in (
                            ("project_id", run.project_id), ("task_id", run.task_id),
                            ("requester_issuer", run.requester_issuer),
                            ("requester_subject", run.requester_subject),
                            ("profile_id", run.profile_id),
                            ("snapshot_sha256", run.snapshot_sha256),
                            ("snapshot_id", run.snapshot_id),
                            ("plan_step_id", run.plan_step_id),
                        )
                    ))
                    if not same_request:
                        raise ExecutionRunConflict(
                            "idempotency key is already bound to a different execution request"
                        )
                    return self._from_document(existing)
            allowed_task_statuses = ["approved", "repairing"]
            if run.plan_step_id is not None:
                allowed_task_statuses.append("executing")
            task = await tasks.find_one({
                "_id": run.task_id, "organization_id": run.organization_id,
                "project_id": run.project_id, "status": {"$in": allowed_task_statuses},
                "version": expected_task_version,
            }, session=session)
            if task is None:
                raise ExecutionRunConflict("task is not approved, repairable, or eligible for this step, or its version changed")
            prior_status = task["status"]
            if require_autonomous_continuation:
                grant_by = task.get("autonomous_continuation_granted_by")
                grant_at = task.get("autonomous_continuation_granted_at")
                if (task.get("autonomous_continuation_enabled") is not True
                        or not isinstance(grant_by, str) or not grant_by
                        or grant_at is None or task.get("autonomous_continuation_revoked_at") is not None
                        or task.get("autonomous_continuation_workspace_upload_consent") is not True
                        or task.get("autonomous_continuation_execution_consent") is not True
                        or prior_status != "executing"):
                    raise ExecutionRunConflict("durable project-owner continuation consent is not active")
                project = await self._projects.find_one({
                    "organization_id": run.organization_id, "project_id": run.project_id,
                }, session=session)
                owner_issuer = project.get("owner_issuer") if project else None
                owner_subject = project.get("owner_subject") if project else None
                if (not isinstance(owner_issuer, str) or not owner_issuer.strip()
                        or not isinstance(owner_subject, str) or not owner_subject.strip()
                        or identity_owner_key(owner_issuer, owner_subject) != grant_by):
                    raise ExecutionRunConflict("project ownership changed after continuation consent was granted")
            # Snapshot cleanup and run creation must contend on the same metadata
            # document. This transactional write prevents a sweeper from marking an
            # unreferenced snapshot deleting while a new run is attaching to it.
            if self._snapshots is None:
                raise ExecutionRunConflict("workspace snapshot storage is required for execution dispatch")
            snapshot_claim = await self._snapshots.update_one(
                {
                    "_id": run.snapshot_id,
                    "organization_id": run.organization_id,
                    "project_id": run.project_id,
                    "task_id": run.task_id,
                    "sha256": run.snapshot_sha256,
                    "state": "available",
                    "expires_at": {"$gt": now},
                },
                {"$set": {"last_referenced_at": now}},
                session=session,
            )
            if snapshot_claim.matched_count != 1:
                raise ExecutionRunConflict("workspace snapshot is missing, expired, deleting, or mismatched")
            updated_steps = task.get("plan_steps", [])
            if run.plan_step_id is not None:
                if not isinstance(updated_steps, list) or not updated_steps:
                    raise ExecutionRunConflict("plan-step execution requires a structured task plan")
                step_by_id = {item.get("id"): item for item in updated_steps if isinstance(item, Mapping)}
                step = step_by_id.get(run.plan_step_id)
                if step is None or step.get("status") != "ready":
                    raise ExecutionRunConflict("plan step is not ready for execution")
                dependencies = step.get("depends_on", [])
                if not isinstance(dependencies, list) or any(
                    dep not in step_by_id or step_by_id[dep].get("status") != "succeeded"
                    for dep in dependencies
                ):
                    raise ExecutionRunConflict("plan-step dependencies have not all succeeded")
                attempts = step.get("attempts", 0)
                if isinstance(attempts, bool) or not isinstance(attempts, int) or attempts >= 4:
                    raise ExecutionRunConflict("plan-step attempt budget is exhausted")
                step["status"] = "running"
                step["attempts"] = attempts + 1
                step["execution_id"] = run.id
                step["idempotency_key"] = run.idempotency_key
                step["updated_at"] = now
            elif prior_status == "executing":
                raise ExecutionRunConflict("an executing task requires a correlated plan-step dispatch")
            changed = await tasks.update_one({
                "_id": run.task_id, "organization_id": run.organization_id,
                "project_id": run.project_id, "status": prior_status,
                "version": expected_task_version,
            }, {"$set": {"status": "executing", "plan_steps": updated_steps, "updated_at": now},
                "$inc": {"version": 1}}, session=session)
            if changed.modified_count != 1:
                raise ExecutionRunConflict("task changed concurrently before execution")
            await task_events.insert_one({
                "event_id": str(uuid4()), "organization_id": run.organization_id,
                "project_id": run.project_id, "task_id": run.task_id,
                "actor_id": dispatch_actor_id or run.requester_subject,
                "type": ("task.step.execution.started" if run.plan_step_id is not None
                         else "task.execution.started" if prior_status == "approved"
                         else "task.repair.execution.started"),
                "step_id": run.plan_step_id,
                "from_status": prior_status, "to_status": "executing",
                "version": expected_task_version + 1, "occurred_at": now,
            }, session=session)
            await self._runs.insert_one(document, session=session)
            await self._events.insert_one(_event(
                run, event_type="execution.queued", version=0,
                actor_id=dispatch_actor_id or run.requester_subject, task_version=expected_task_version + 1,
            ), session=session)
            await self._audit_in_transaction(audit_event, session)
        return self._from_document(document)

    async def get_by_idempotency_key(
        self, *, organization_id: str, idempotency_key: str,
    ) -> ExecutionRun | None:
        """Resolve a prior dispatch by its tenant-scoped durable idempotency key."""
        _identifier(organization_id, "organization_id")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 256:
            raise ValueError("idempotency_key is invalid")
        row = await self._runs.find_one({
            "organization_id": organization_id, "idempotency_key": idempotency_key,
        })
        return self._from_document(row) if row else None

    async def get_active_for_task(
        self, *, organization_id: str, project_id: str, task_id: str,
    ) -> ExecutionRun | None:
        row = await self._runs.find_one({
            "organization_id": organization_id, "project_id": project_id,
            "task_id": task_id,
            "status": {"$in": ["queued", "leased", "running", "collecting"]},
        })
        return self._from_document(row) if row else None

    async def list_for_project(
        self, *, organization_id: str, project_id: str, limit: int = 50,
        requester_issuer: str | None = None, requester_subject: str | None = None,
        before_created_at: datetime | None = None, before_run_id: str | None = None,
    ) -> tuple[list[ExecutionRun], bool]:
        """Return a stable, bounded project history; optional requester scope limits members to their own runs."""
        _identifier(organization_id, "organization_id")
        _identifier(project_id, "project_id")
        if not 1 <= limit <= 100:
            raise ValueError("execution history page size must be between 1 and 100")
        if (requester_issuer is None) != (requester_subject is None):
            raise ValueError("requester identity must include both issuer and subject")
        query: dict[str, Any] = {
            "organization_id": organization_id, "project_id": project_id,
        }
        if requester_issuer is not None:
            query["requester_issuer"] = requester_issuer
            query["requester_subject"] = requester_subject
        if (before_created_at is None) != (before_run_id is None):
            raise ValueError("execution history cursor requires timestamp and run id")
        if before_created_at is not None and before_run_id is not None:
            _identifier(before_run_id, "before_run_id")
            query["$or"] = [
                {"created_at": {"$lt": before_created_at}},
                {"created_at": before_created_at, "_id": {"$lt": before_run_id}},
            ]
        cursor = self._runs.find(query).sort([("created_at", -1), ("_id", -1)]).limit(limit + 1)
        rows = await cursor.to_list(length=limit + 1)
        return [self._from_document(row) for row in rows[:limit]], len(rows) > limit

    async def get(self, *, organization_id: str, run_id: str) -> ExecutionRun | None:
        _identifier(organization_id, "organization_id")
        _identifier(run_id, "run_id")
        row = await self._runs.find_one({"organization_id": organization_id, "_id": run_id})
        return self._from_document(row) if row else None

    async def claim_next(self, *, worker_id: str, lease_seconds: int = 30) -> ExecutionRun | None:
        """Atomically lease the oldest queued run or reclaim an expired worker lease."""
        _identifier(worker_id, "worker_id")
        if not 5 <= lease_seconds <= 300:
            raise ValueError("lease_seconds must be between 5 and 300")
        now, token = datetime.now(timezone.utc), uuid4().hex
        async with self._client.start_session() as session, await session.start_transaction():
            row = await self._runs.find_one_and_update(
                {
                    "specialist_agent_id": {"$exists": False},
                    "$or": [
                        {"status": ExecutionRunStatus.QUEUED.value, "available_at": {"$lte": now},
                         "$expr": {"$lt": ["$attempts", "$max_attempts"]},
                         "$or": [
                             {"dispatch_gate": {"$exists": False}},
                             {"dispatch_gate.state": "ready"},
                         ]},
                        {"status": {"$in": [ExecutionRunStatus.LEASED.value, ExecutionRunStatus.RUNNING.value, ExecutionRunStatus.COLLECTING.value]},
                         "lease_expires_at": {"$lte": now},
                         "$expr": {"$lt": ["$attempts", "$max_attempts"]}},
                    ],
                },
                {"$set": {"status": ExecutionRunStatus.LEASED.value, "worker_id": worker_id,
                          "lease_token": token, "lease_expires_at": now + timedelta(seconds=lease_seconds),
                          "updated_at": now}, "$inc": {"version": 1, "attempts": 1}},
                sort=[("created_at", 1)], return_document=ReturnDocument.AFTER, session=session)
            if row is None:
                return None
            if self._projects is not None:
                await fence_project_write(
                    self._projects, organization_id=row["organization_id"],
                    project_id=row["project_id"], session=session,
                )
            claimed = self._from_document(row)
            await self._events.insert_one(_event(claimed, event_type="execution.leased",
                version=claimed.version, actor_id=worker_id, attempt=claimed.attempts), session=session)
        return claimed

    async def claim_specialist_run(
        self, *, child: Mapping[str, Any], worker_id: str, lease_seconds: int = 45,
    ) -> ExecutionRun | None:
        """Lease only the exact owner-approved run bound to a live test-engineer child."""
        _identifier(worker_id, "worker_id")
        if isinstance(lease_seconds, bool) or not 5 <= lease_seconds <= 300:
            raise ValueError("lease_seconds must be between 5 and 300")
        now = datetime.now(timezone.utc)
        child_lease_expires_at = child.get("lease_expires_at") if isinstance(child, Mapping) else None
        if isinstance(child_lease_expires_at, datetime) and child_lease_expires_at.tzinfo is None:
            child_lease_expires_at = child_lease_expires_at.replace(tzinfo=timezone.utc)
        if (
            not isinstance(child, Mapping)
            or child.get("status") != "running"
            or child.get("worker_id") != worker_id
            or not isinstance(child.get("lease_token"), str)
            or not child.get("lease_token")
            or not isinstance(child.get("lease_expires_at"), datetime)
            or child_lease_expires_at <= now
            or child.get("role") != "test_engineer"
            or "execution.run" not in child.get("capabilities", [])
            or not isinstance(child.get("execution_run_id"), str)
        ):
            raise ExecutionRunConflict("specialist child does not hold a live approved execution lease")
        async with self._client.start_session() as session, await session.start_transaction():
            candidate = await self._runs.find_one({
                "_id": child["execution_run_id"],
                "organization_id": child["organization_id"],
                "project_id": child["project_id"],
                "task_id": child["parent_task_id"],
                "specialist_agent_id": child["child_id"],
                "specialist_role": "test_engineer",
                "specialist_capabilities": list(child["capabilities"]),
                "snapshot_id": child["snapshot_id"],
                "snapshot_sha256": child["snapshot_sha256"],
                "plan_step_id": {"$type": "string"},
            }, session=session)
            if candidate is None:
                raise ExecutionRunConflict("bound execution run no longer matches specialist provenance")
            try:
                run_owner = identity_owner_key(
                    candidate["requester_issuer"], candidate["requester_subject"],
                )
                child_owner = identity_owner_key(
                    child["owner_issuer"], child["owner_subject"],
                )
            except (KeyError, TypeError, ValueError) as exc:
                raise ExecutionRunConflict("bound execution requester identity is invalid") from exc
            if run_owner != child_owner:
                raise ExecutionRunConflict("bound execution requester no longer matches specialist owner")
            row = await self._runs.find_one_and_update(
                {
                    "_id": child["execution_run_id"],
                    "organization_id": child["organization_id"],
                    "project_id": child["project_id"],
                    "task_id": child["parent_task_id"],
                    "version": candidate["version"],
                    "requester_issuer": candidate["requester_issuer"],
                    "requester_subject": candidate["requester_subject"],
                    "specialist_agent_id": child["child_id"],
                    "specialist_role": "test_engineer",
                    "specialist_capabilities": list(child["capabilities"]),
                    "snapshot_id": child["snapshot_id"],
                    "snapshot_sha256": child["snapshot_sha256"],
                    "plan_step_id": candidate["plan_step_id"],
                    "cancel_requested": {"$ne": True},
                    "$or": [
                        {
                            "status": ExecutionRunStatus.QUEUED.value,
                            "available_at": {"$lte": now},
                            "$or": [
                                {"dispatch_gate": {"$exists": False}},
                                {"dispatch_gate.state": "ready"},
                            ],
                        },
                        {
                            "status": {
                                "$in": [
                                    ExecutionRunStatus.LEASED.value,
                                    ExecutionRunStatus.RUNNING.value,
                                    ExecutionRunStatus.COLLECTING.value,
                                ],
                            },
                            "lease_expires_at": {"$lte": now},
                        },
                    ],
                    "$expr": {"$lt": ["$attempts", "$max_attempts"]},
                },
                {
                    "$set": {
                        "status": ExecutionRunStatus.LEASED.value,
                        "worker_id": worker_id,
                        "lease_token": uuid4().hex,
                        "lease_expires_at": now + timedelta(seconds=lease_seconds),
                        "updated_at": now,
                    },
                    "$inc": {"version": 1, "attempts": 1},
                },
                return_document=ReturnDocument.AFTER,
                session=session,
            )
            if row is None:
                return None
            if self._projects is not None:
                await fence_project_write(
                    self._projects, organization_id=row["organization_id"],
                    project_id=row["project_id"], session=session,
                )
            claimed = self._from_document(row)
            await self._events.insert_one(_event(
                claimed, event_type="execution.specialist.leased",
                version=claimed.version, actor_id=worker_id,
                specialist_agent_id=child["child_id"],
                specialist_role="test_engineer", attempt=claimed.attempts,
            ), session=session)
        return claimed

    async def expire_exhausted(self, *, actor_id: str, limit: int = 50,
                               tasks: Any | None = None, task_events: Any | None = None) -> int:
        """Fail runs whose queue or expired lease exhausted the bounded attempt budget."""
        _identifier(actor_id, "actor_id")
        if not 1 <= limit <= 500:
            raise ValueError("expiry batch limit is invalid")
        now = datetime.now(timezone.utc)
        exhausted = {"$expr": {"$gte": ["$attempts", "$max_attempts"]}}
        query = {"$or": [
            {"status": ExecutionRunStatus.QUEUED.value, **exhausted},
            {"status": {"$in": ["leased", "running", "collecting"]},
             "lease_expires_at": {"$lte": now}, **exhausted},
        ]}
        count = 0
        async with self._client.start_session() as session, await session.start_transaction():
            cursor = self._runs.find(query, session=session).sort("created_at", 1).limit(limit)
            rows = await cursor.to_list(length=limit)
            for row in rows:
                if self._projects is not None:
                    await fence_project_write(
                        self._projects, organization_id=row["organization_id"],
                        project_id=row["project_id"], session=session, allow_deleting=True,
                    )
                status = ExecutionRunStatus(row["status"])
                updated = await self._runs.find_one_and_update(
                    {"_id": row["_id"], "organization_id": row["organization_id"],
                     "version": row["version"], "status": row["status"]},
                    {"$set": {"status": ExecutionRunStatus.FAILED.value,
                              "worker_id": None, "lease_token": None,
                              "lease_expires_at": None, "updated_at": now},
                     "$unset": {"active_task_id": ""},
                     "$inc": {"version": 1}},
                    return_document=ReturnDocument.AFTER, session=session,
                )
                if updated is None:
                    continue
                run = self._from_document(updated)
                await self._events.insert_one(_event(
                    run, event_type="execution.failed", version=run.version,
                    actor_id=actor_id, from_status=status.value,
                    to_status=ExecutionRunStatus.FAILED.value,
                    reason="attempt_budget_exhausted",
                ), session=session)
                if tasks is not None and task_events is not None:
                    task = await tasks.find_one({
                        "_id": run.task_id, "organization_id": run.organization_id,
                        "project_id": run.project_id, "status": "executing",
                    }, session=session)
                    if task is not None:
                        task_set = {"updated_at": now}
                        step_id = run.plan_step_id
                        step = None
                        if step_id is not None:
                            steps = task.get("plan_steps", [])
                            step = next((item for item in steps if item.get("id") == step_id), None)
                            if (step is None or step.get("execution_id") != run.id
                                    or step.get("idempotency_key") != run.idempotency_key
                                    or step.get("status") != "running"):
                                raise ExecutionRunConflict("exhausted plan-step correlation changed before recovery")
                            step["status"] = "failed"
                            step["updated_at"] = now
                            task_set["plan_steps"] = steps
                        terminal_failure = (
                            task.get("repair_iterations", 0) >= 3
                            or (step is not None and step.get("attempts", 0) >= 4)
                        )
                        task_set["status"] = "failed" if terminal_failure else "repairing"
                        if task_set["status"] in {"failed", "repairing"} and task.get("autonomous_continuation_enabled"):
                            task_set["autonomous_continuation_enabled"] = False
                            task_set["autonomous_continuation_revoked_at"] = now
                            task_set["autonomous_continuation_workspace_upload_consent"] = False
                            task_set["autonomous_continuation_execution_consent"] = False
                        if terminal_failure:
                            task_set["final_report"] = _terminal_task_report(
                                task, TaskStatus.FAILED,
                                task_set.get("plan_steps", task.get("plan_steps", [])), now,
                            )
                        task_updated = await tasks.find_one_and_update(
                            {"_id": task["_id"], "organization_id": run.organization_id,
                             "version": task["version"], "status": "executing"},
                            {"$set": task_set, "$inc": {"version": 1}},
                            return_document=ReturnDocument.AFTER, session=session,
                        )
                        if task_updated is None:
                            raise ExecutionRunConflict("task changed while exhausted execution was finalized")
                        await task_events.insert_one({
                            "event_id": str(uuid4()), "organization_id": run.organization_id,
                            "project_id": run.project_id, "task_id": run.task_id,
                            "actor_id": actor_id,
                            "type": "task.step.execution.exhausted" if step_id is not None else "task.status_changed",
                            "step_id": step_id,
                            "from_status": "executing", "to_status": task_set["status"],
                            "version": task_updated["version"], "occurred_at": now,
                        }, session=session)
                await self._propagate_dispatch_gate(
                    completed_run=updated,
                    succeeded=False,
                    actor_id=actor_id,
                    session=session,
                    task_collection=tasks,
                    task_events=task_events,
                )
                await self._audit_in_transaction({
                    "organization_id": run.organization_id,
                    "actor_issuer": "https://odei-studio.internal",
                    "actor_subject": actor_id,
                    "action": "nexus.execution.exhausted",
                    "target_type": "nexus_execution_run",
                    "target_id": run.id,
                    "outcome": "failure",
                    "request_id": uuid4().hex,
                    "metadata": {"attempts": run.attempts, "max_attempts": run.max_attempts},
                }, session)
                count += 1
        return count

    async def heartbeat(self, *, organization_id: str, run_id: str, worker_id: str,
                        lease_token: str, lease_seconds: int = 30) -> datetime:
        now = datetime.now(timezone.utc)
        if not 5 <= lease_seconds <= 300 or not re.fullmatch(r"[a-f0-9]{32}", lease_token or ""):
            raise ValueError("lease heartbeat parameters are invalid")
        expiry = now + timedelta(seconds=lease_seconds)
        async with self._client.start_session() as session, await session.start_transaction():
            current = await self._runs.find_one(
                {"_id": run_id, "organization_id": organization_id,
                 "worker_id": worker_id, "lease_token": lease_token,
                 "status": {"$in": ["leased", "running", "collecting"]},
                 "lease_expires_at": {"$gt": now}},
                session=session,
            )
            if current is None:
                raise ExecutionRunConflict("worker lease is missing, expired or no longer owned")
            if self._projects is not None:
                await fence_project_write(
                    self._projects, organization_id=current["organization_id"],
                    project_id=current["project_id"], session=session, allow_deleting=True,
                )
            result = await self._runs.update_one(
                {"_id": run_id, "organization_id": organization_id,
                 "worker_id": worker_id, "lease_token": lease_token,
                 "status": {"$in": ["leased", "running", "collecting"]},
                 "lease_expires_at": {"$gt": now}},
                {"$set": {"lease_expires_at": expiry, "updated_at": now}},
                session=session,
            )
            if result.modified_count != 1:
                raise ExecutionRunConflict("worker lease is missing, expired or no longer owned")
        return expiry


    async def record_worker_provenance(
        self, *, organization_id: str, run_id: str, worker_id: str,
        lease_token: str, provenance: Mapping[str, Any],
        audit_event: Mapping[str, Any] | None = None,
    ) -> ExecutionRun:
        """Persist verified GitHub commit and PR provenance under the active worker lease."""
        required = {
            "repository_id", "repository_node_id", "installation_id", "binding_version",
            "owner", "name", "default_branch", "base_sha", "commit_sha", "tree_sha",
            "branch", "pull_request_number", "pull_request_url",
        }
        if not isinstance(provenance, Mapping) or not required.issubset(provenance):
            raise ValueError("worker provenance payload is incomplete")
        now = datetime.now(timezone.utc)
        async with self._client.start_session() as session, await session.start_transaction():
            current = await self._runs.find_one({
                "_id": run_id, "organization_id": organization_id,
                "worker_id": worker_id, "lease_token": lease_token,
                "status": ExecutionRunStatus.COLLECTING.value,
                "lease_expires_at": {"$gt": now},
            }, session=session)
            if current is None:
                raise ExecutionRunConflict("worker lease is missing or no longer collecting")
            if self._projects is not None:
                await fence_project_write(
                    self._projects, organization_id=current["organization_id"],
                    project_id=current["project_id"], session=session, allow_deleting=True,
                )
            if (
                current.get("worker_commit_sha") is not None
                or current.get("repository_binding_version") != provenance["binding_version"]
                or current.get("repository_id") != provenance["repository_id"]
                or current.get("repository_node_id") != provenance["repository_node_id"]
                or current.get("repository_installation_id") != provenance["installation_id"]
                or current.get("repository_owner") != provenance["owner"]
                or current.get("repository_name") != provenance["name"]
                or current.get("repository_default_branch") != provenance["default_branch"]
                or current.get("repository_base_sha") != provenance["base_sha"]
            ):
                raise ExecutionRunConflict("worker provenance does not match the run's trusted repository binding")
            updated = await self._runs.find_one_and_update(
                {"_id": run_id, "organization_id": organization_id,
                 "version": current["version"], "worker_id": worker_id,
                 "lease_token": lease_token, "status": ExecutionRunStatus.COLLECTING.value,
                 "lease_expires_at": {"$gt": now}},
                {"$set": {
                    "worker_commit_sha": provenance["commit_sha"],
                    "worker_tree_sha": provenance["tree_sha"],
                    "worker_branch": provenance["branch"],
                    "worker_pull_request_number": provenance["pull_request_number"],
                    "worker_pull_request_url": provenance["pull_request_url"],
                    "worker_provenance_at": now, "updated_at": now,
                }, "$inc": {"version": 1}},
                return_document=ReturnDocument.AFTER, session=session,
            )
            if updated is None:
                raise ExecutionRunConflict("execution run changed while worker provenance was recorded")
            run = self._from_document(updated)
            await self._events.insert_one(_event(
                run, event_type="execution.repository_provenance_recorded",
                version=run.version, actor_id=worker_id,
                repository_id=run.repository_id, commit_sha=run.worker_commit_sha,
                tree_sha=run.worker_tree_sha, pull_request_number=run.worker_pull_request_number,
            ), session=session)
            await self._audit_in_transaction(audit_event, session)
        return run

    async def mark_running(self, *, organization_id: str, run_id: str,
                           worker_id: str, lease_token: str) -> ExecutionRun:
        return await self._worker_transition(organization_id=organization_id, run_id=run_id,
            worker_id=worker_id, lease_token=lease_token, next_status=ExecutionRunStatus.RUNNING)

    async def mark_collecting(self, *, organization_id: str, run_id: str,
                              worker_id: str, lease_token: str) -> ExecutionRun:
        return await self._worker_transition(organization_id=organization_id, run_id=run_id,
            worker_id=worker_id, lease_token=lease_token, next_status=ExecutionRunStatus.COLLECTING)

    async def finish(self, *, organization_id: str, run_id: str, worker_id: str,
                     lease_token: str, outcome: ExecutionRunStatus,
                     audit_event: Mapping[str, Any] | None = None,
                     tasks: Any | None = None, task_events: Any | None = None) -> ExecutionRun:
        if outcome not in {ExecutionRunStatus.COMPLETED, ExecutionRunStatus.FAILED, ExecutionRunStatus.CANCELLED}:
            raise ValueError("execution outcome must be completed, failed or cancelled")
        run = await self.get(organization_id=organization_id, run_id=run_id)
        if run is None:
            raise ExecutionRunNotFound("execution run was not found")
        if outcome is ExecutionRunStatus.CANCELLED and not run.cancel_requested:
            raise ExecutionRunConflict("worker cannot cancel without a cancellation request")
        return await self._worker_transition(organization_id=organization_id, run_id=run_id,
            worker_id=worker_id, lease_token=lease_token, next_status=outcome,
            audit_event=audit_event, task_collection=tasks, task_events=task_events)

    async def _worker_transition(self, *, organization_id: str, run_id: str, worker_id: str,
                                 lease_token: str, next_status: ExecutionRunStatus,
                                 audit_event: Mapping[str, Any] | None = None,
                                 task_collection: Any | None = None,
                                 task_events: Any | None = None) -> ExecutionRun:
        now = datetime.now(timezone.utc)
        async with self._client.start_session() as session, await session.start_transaction():
            current = await self._runs.find_one(
                {"_id": run_id, "organization_id": organization_id, "worker_id": worker_id,
                 "lease_token": lease_token, "lease_expires_at": {"$gt": now},
                 "status": {"$in": ["leased", "running", "collecting"]}}, session=session)
            if current is None:
                raise ExecutionRunConflict("worker lease is missing, expired or no longer owned")
            if self._projects is not None:
                await fence_project_write(
                    self._projects, organization_id=current["organization_id"],
                    project_id=current["project_id"], session=session,
                    allow_deleting=next_status in {
                        ExecutionRunStatus.COLLECTING, ExecutionRunStatus.COMPLETED,
                        ExecutionRunStatus.FAILED, ExecutionRunStatus.CANCELLED,
                    },
                )
            current_status = ExecutionRunStatus(current["status"])
            if current.get("cancel_requested") and next_status is not ExecutionRunStatus.CANCELLED:
                raise ExecutionRunConflict("cancellation has been requested; worker must stop and clean up")
            if next_status not in _TRANSITIONS[current_status]:
                raise ExecutionRunConflict("execution run transition is not allowed")
            updated = await self._runs.find_one_and_update(
                {"_id": run_id, "organization_id": organization_id, "worker_id": worker_id,
                 "lease_token": lease_token, "version": current["version"],
                 "status": current["status"], "lease_expires_at": {"$gt": now}},
                {"$set": {"status": next_status.value, "updated_at": now,
                          "worker_id": None if next_status in _TERMINAL else worker_id,
                          "lease_token": None if next_status in _TERMINAL else lease_token,
                          "lease_expires_at": None if next_status in _TERMINAL else current["lease_expires_at"]},
                 "$inc": {"version": 1},
                 **({"$unset": {"active_task_id": ""}} if next_status in _TERMINAL else {})},
                return_document=ReturnDocument.AFTER, session=session)
            if updated is None:
                raise ExecutionRunConflict("execution run changed concurrently")
            await self._events.insert_one(_event(self._from_document(updated),
                event_type=f"execution.{next_status.value}", version=updated["version"],
                actor_id=worker_id, from_status=current_status.value, to_status=next_status.value),
                session=session)
            if next_status in _TERMINAL and task_collection is not None and task_events is not None:
                target_task_status = {
                    ExecutionRunStatus.COMPLETED: "validating",
                    ExecutionRunStatus.FAILED: "repairing",
                    ExecutionRunStatus.CANCELLED: "cancelled",
                }[next_status]
                if updated.get("plan_step_id") is not None:
                    target_task_status = (
                        "executing" if next_status is ExecutionRunStatus.COMPLETED
                        else "repairing" if next_status is ExecutionRunStatus.FAILED
                        else "cancelled"
                    )
                task = await task_collection.find_one({
                    "_id": updated["task_id"], "organization_id": organization_id,
                    "project_id": updated["project_id"], "status": "executing",
                }, session=session)
                if task is not None:
                    step_id = updated.get("plan_step_id")
                    if next_status is ExecutionRunStatus.FAILED:
                        failed_step = next((item for item in task.get("plan_steps", [])
                                            if item.get("id") == step_id), None) if step_id else None
                        if task.get("repair_iterations", 0) >= 3 or (failed_step and failed_step.get("attempts", 0) >= 4):
                            target_task_status = "failed"
                    task_set = {"status": target_task_status, "updated_at": now}
                    if step_id is not None:
                        steps = task.get("plan_steps", [])
                        step = next((item for item in steps if item.get("id") == step_id), None)
                        if (step is None or step.get("execution_id") != run_id
                                or step.get("idempotency_key") != updated.get("idempotency_key")
                                or step.get("status") != "running"):
                            raise ExecutionRunConflict("plan-step execution correlation changed before worker finalization")
                        step["status"] = (
                            "validating" if next_status is ExecutionRunStatus.COMPLETED
                            else "failed" if next_status is ExecutionRunStatus.FAILED
                            else "cancelled"
                        )
                        step["updated_at"] = now
                        task_set["plan_steps"] = steps
                    if target_task_status in {"cancelled", "failed", "repairing"} and task.get("autonomous_continuation_enabled"):
                        task_set["autonomous_continuation_enabled"] = False
                        task_set["autonomous_continuation_revoked_at"] = now
                        task_set["autonomous_continuation_workspace_upload_consent"] = False
                        task_set["autonomous_continuation_execution_consent"] = False
                    if target_task_status == "cancelled":
                        task_set["plan_steps"] = _cancel_unfinished_plan_steps(
                            task.get("plan_steps", []), now
                        )
                        task_set["final_report"] = _terminal_task_report(
                            task, TaskStatus.CANCELLED, task_set["plan_steps"], now,
                        )
                    elif target_task_status == "failed":
                        task_set["final_report"] = _terminal_task_report(
                            task, TaskStatus.FAILED,
                            task_set.get("plan_steps", task.get("plan_steps", [])), now,
                        )
                    task_updated = await task_collection.find_one_and_update(
                        {"_id": task["_id"], "organization_id": organization_id,
                         "version": task["version"], "status": "executing"},
                        {"$set": task_set, "$inc": {"version": 1}},
                        return_document=ReturnDocument.AFTER, session=session,
                    )
                    if task_updated is None:
                        raise ExecutionRunConflict("task changed while execution was being finalized")
                    await task_events.insert_one({
                        "event_id": str(uuid4()), "organization_id": organization_id,
                        "project_id": updated["project_id"], "task_id": updated["task_id"],
                        "actor_id": worker_id,
                        "type": "task.step.execution.finished" if step_id is not None else "task.status_changed",
                        "step_id": step_id,
                        "from_status": "executing", "to_status": target_task_status,
                        "version": task_updated["version"], "occurred_at": now,
                    }, session=session)
            if next_status in _TERMINAL:
                await self._propagate_dispatch_gate(
                    completed_run=updated,
                    succeeded=next_status is ExecutionRunStatus.COMPLETED,
                    actor_id=worker_id,
                    session=session,
                    task_collection=task_collection,
                    task_events=task_events,
                )
            await self._audit_in_transaction(audit_event, session)
        return self._from_document(updated)

    async def _propagate_dispatch_gate(
        self, *, completed_run: Mapping[str, Any], succeeded: bool,
        actor_id: str, session: Any, task_collection: Any | None,
        task_events: Any | None,
    ) -> None:
        """Release dependent queued runs or fail their descendants atomically."""
        pending: list[tuple[str, bool]] = [(completed_run["_id"], succeeded)]
        visited: set[str] = set()
        now = datetime.now(timezone.utc)
        while pending:
            predecessor_id, predecessor_succeeded = pending.pop(0)
            if predecessor_id in visited:
                continue
            visited.add(predecessor_id)
            dependents = await self._runs.find({
                "organization_id": completed_run["organization_id"],
                "project_id": completed_run["project_id"],
                "status": ExecutionRunStatus.QUEUED.value,
                "dispatch_gate.state": "blocked",
                "dispatch_gate.depends_on_run_ids": predecessor_id,
            }, session=session).limit(100).to_list(length=100)
            for dependent in dependents:
                gate = dependent.get("dispatch_gate") or {}
                predecessor_ids = gate.get("depends_on_run_ids", [])
                if not predecessor_succeeded:
                    failed = True
                else:
                    predecessor_rows = await self._runs.find({
                        "organization_id": dependent["organization_id"],
                        "project_id": dependent["project_id"],
                        "_id": {"$in": predecessor_ids},
                    }, session=session).to_list(length=len(predecessor_ids))
                    by_id = {row["_id"]: row for row in predecessor_rows}
                    failed = (
                        len(by_id) != len(predecessor_ids)
                        or any(row.get("status") in {
                            ExecutionRunStatus.FAILED.value,
                            ExecutionRunStatus.CANCELLED.value,
                            ExecutionRunStatus.EXPIRED.value,
                        } for row in predecessor_rows)
                    )
                    ready = (
                        len(by_id) == len(predecessor_ids)
                        and all(row.get("status") == ExecutionRunStatus.COMPLETED.value
                                for row in predecessor_rows)
                    )
                    if not failed and not ready:
                        continue
                if failed:
                    cancelled = await self._runs.find_one_and_update({
                        "_id": dependent["_id"],
                        "organization_id": dependent["organization_id"],
                        "version": dependent["version"],
                        "status": ExecutionRunStatus.QUEUED.value,
                        "dispatch_gate.state": "blocked",
                    }, {
                        "$set": {
                            "status": ExecutionRunStatus.CANCELLED.value,
                            "cancel_requested": True,
                            "dispatch_gate.state": "failed",
                            "updated_at": now,
                        },
                        "$unset": {"active_task_id": ""},
                        "$inc": {"version": 1},
                    }, return_document=ReturnDocument.AFTER, session=session)
                    if cancelled is None:
                        continue
                    await self._events.insert_one(_event(
                        self._from_document(cancelled),
                        event_type="execution.dependency_blocked",
                        version=cancelled["version"], actor_id=actor_id,
                        predecessor_run_id=predecessor_id,
                        reason="dependency_did_not_complete",
                    ), session=session)
                    if task_collection is not None and task_events is not None:
                        task = await task_collection.find_one({
                            "_id": dependent["task_id"],
                            "organization_id": dependent["organization_id"],
                            "project_id": dependent["project_id"],
                            "status": "executing",
                        }, session=session)
                        if task is not None:
                            task_set = {"status": "repairing", "updated_at": now}
                            if task.get("autonomous_continuation_enabled"):
                                task_set["autonomous_continuation_enabled"] = False
                                task_set["autonomous_continuation_revoked_at"] = now
                                task_set["autonomous_continuation_workspace_upload_consent"] = False
                                task_set["autonomous_continuation_execution_consent"] = False
                            task_updated = await task_collection.find_one_and_update({
                                "_id": task["_id"],
                                "organization_id": dependent["organization_id"],
                                "version": task["version"],
                                "status": "executing",
                            }, {
                                "$set": task_set,
                                "$inc": {"version": 1},
                            }, return_document=ReturnDocument.AFTER, session=session)
                            if task_updated is None:
                                raise ExecutionRunConflict(
                                    "dependent task changed while its execution was blocked"
                                )
                            await task_events.insert_one({
                                "event_id": str(uuid4()),
                                "organization_id": dependent["organization_id"],
                                "project_id": dependent["project_id"],
                                "task_id": dependent["task_id"],
                                "actor_id": actor_id,
                                "type": "task.execution.dependency_blocked",
                                "from_status": "executing", "to_status": "repairing",
                                "version": task_updated["version"], "occurred_at": now,
                            }, session=session)
                    await self._audit_in_transaction({
                        "organization_id": dependent["organization_id"],
                        "actor_issuer": "https://odei-studio.internal",
                        "actor_subject": actor_id,
                        "action": "nexus.execution.dependency_blocked",
                        "target_type": "nexus_execution_run",
                        "target_id": dependent["_id"],
                        "outcome": "failure",
                        "request_id": uuid4().hex,
                        "metadata": {
                            "group_id": gate.get("group_id"),
                            "predecessor_run_id": predecessor_id,
                        },
                    }, session)
                    pending.append((dependent["_id"], False))
                else:
                    released = await self._runs.find_one_and_update({
                        "_id": dependent["_id"],
                        "organization_id": dependent["organization_id"],
                        "version": dependent["version"],
                        "status": ExecutionRunStatus.QUEUED.value,
                        "dispatch_gate.state": "blocked",
                    }, {
                        "$set": {"dispatch_gate.state": "ready", "updated_at": now},
                        "$inc": {"version": 1},
                    }, return_document=ReturnDocument.AFTER, session=session)
                    if released is None:
                        continue
                    await self._events.insert_one(_event(
                        self._from_document(released),
                        event_type="execution.dispatch_gate.released",
                        version=released["version"], actor_id=actor_id,
                        group_id=gate.get("group_id"),
                        dependency_run_ids=predecessor_ids,
                    ), session=session)
                    await self._audit_in_transaction({
                        "organization_id": dependent["organization_id"],
                        "actor_issuer": "https://odei-studio.internal",
                        "actor_subject": actor_id,
                        "action": "nexus.execution.dispatch_gate.release",
                        "target_type": "nexus_execution_run",
                        "target_id": dependent["_id"],
                        "outcome": "success",
                        "request_id": uuid4().hex,
                        "metadata": {
                            "group_id": gate.get("group_id"),
                            "dependency_run_ids": predecessor_ids,
                        },
                    }, session)

    async def request_cancel(self, *, organization_id: str, run_id: str, actor_id: str,
                             audit_event: Mapping[str, Any] | None = None,
                             tasks: Any | None = None, task_events: Any | None = None,
                             task_audit_event: Mapping[str, Any] | None = None) -> ExecutionRun:
        _identifier(actor_id, "actor_id")
        now = datetime.now(timezone.utc)
        async with self._client.start_session() as session, await session.start_transaction():
            current = await self._runs.find_one({"_id": run_id, "organization_id": organization_id}, session=session)
            if current is None:
                raise ExecutionRunNotFound("execution run was not found")
            if self._projects is not None:
                await fence_project_write(
                    self._projects, organization_id=current["organization_id"],
                    project_id=current["project_id"], session=session,
                )
            status = ExecutionRunStatus(current["status"])
            if status is ExecutionRunStatus.CANCELLED and current.get("cancel_requested"):
                return self._from_document(current)
            if status in _TERMINAL:
                raise ExecutionRunConflict("terminal execution runs cannot be cancelled")
            if current.get("cancel_requested"):
                return self._from_document(current)
            target = ExecutionRunStatus.CANCELLED if status is ExecutionRunStatus.QUEUED else status
            updated = await self._runs.find_one_and_update(
                {"_id": run_id, "organization_id": organization_id, "version": current["version"]},
                {"$set": {"status": target.value, "cancel_requested": True, "updated_at": now,
                          "worker_id": None if target is ExecutionRunStatus.CANCELLED else current.get("worker_id"),
                          "lease_token": None if target is ExecutionRunStatus.CANCELLED else current.get("lease_token"),
                          "lease_expires_at": None if target is ExecutionRunStatus.CANCELLED else current.get("lease_expires_at")},
                 "$inc": {"version": 1},
                 **({"$unset": {"active_task_id": ""}} if target is ExecutionRunStatus.CANCELLED else {})},
                return_document=ReturnDocument.AFTER, session=session)
            if updated is None:
                raise ExecutionRunConflict("execution run changed concurrently")
            await self._events.insert_one(_event(self._from_document(updated),
                event_type="execution.cancel_requested", version=updated["version"],
                actor_id=actor_id, from_status=status.value, to_status=target.value), session=session)
            if target is ExecutionRunStatus.CANCELLED and tasks is not None and task_events is not None:
                task = await tasks.find_one({
                    "_id": current["task_id"], "organization_id": organization_id,
                    "project_id": current["project_id"], "status": "executing",
                }, session=session)
                if task is not None:
                    task_set = {
                        "status": "cancelled", "updated_at": now,
                        "plan_steps": _cancel_unfinished_plan_steps(task.get("plan_steps", []), now),
                    }
                    if task.get("autonomous_continuation_enabled"):
                        task_set["autonomous_continuation_enabled"] = False
                        task_set["autonomous_continuation_revoked_at"] = now
                        task_set["autonomous_continuation_workspace_upload_consent"] = False
                        task_set["autonomous_continuation_execution_consent"] = False
                    task_set["final_report"] = _terminal_task_report(
                        task, TaskStatus.CANCELLED, task_set["plan_steps"], now,
                    )
                    task_updated = await tasks.find_one_and_update(
                        {"_id": task["_id"], "organization_id": organization_id,
                         "version": task["version"], "status": "executing"},
                        {"$set": task_set, "$inc": {"version": 1}},
                        return_document=ReturnDocument.AFTER, session=session,
                    )
                    if task_updated is None:
                        raise ExecutionRunConflict("task changed while queued execution was cancelled")
                    await task_events.insert_one({
                        "event_id": str(uuid4()), "organization_id": organization_id,
                        "project_id": current["project_id"], "task_id": current["task_id"],
                        "actor_id": actor_id, "type": "task.cancelled",
                        "from_status": "executing", "to_status": "cancelled",
                        "version": task_updated["version"], "occurred_at": now,
                    }, session=session)
                    await self._audit_in_transaction(task_audit_event, session)
            if target is ExecutionRunStatus.CANCELLED:
                await self._propagate_dispatch_gate(
                    completed_run=updated,
                    succeeded=False,
                    actor_id=actor_id,
                    session=session,
                    task_collection=tasks,
                    task_events=task_events,
                )
            await self._audit_in_transaction(audit_event, session)
        return self._from_document(updated)

    async def list_events(self, *, organization_id: str, run_id: str,
                          after_version: int = -1, limit: int = 50) -> tuple[list[dict[str, Any]], bool]:
        if after_version < -1 or not 1 <= limit <= 100:
            raise ValueError("event cursor or page size is invalid")
        cursor = self._events.find({"organization_id": organization_id, "run_id": run_id,
                                    "version": {"$gt": after_version}}).sort("version", 1).limit(limit + 1)
        rows = await cursor.to_list(length=limit + 1)
        return rows[:limit], len(rows) > limit

    @staticmethod
    def _from_document(row: dict[str, Any]) -> ExecutionRun:
        return ExecutionRun(id=row["_id"], organization_id=row["organization_id"],
            project_id=row["project_id"], task_id=row["task_id"],
            requester_issuer=row["requester_issuer"], requester_subject=row["requester_subject"],
            profile_id=row["profile_id"], snapshot_sha256=row["snapshot_sha256"],
            arguments=tuple(row["arguments"]), snapshot_id=row.get("snapshot_id"),
            idempotency_key=row.get("idempotency_key"), plan_step_id=row.get("plan_step_id"),
            specialist_agent_id=row.get("specialist_agent_id"),
            specialist_role=row.get("specialist_role"),
            status=ExecutionRunStatus(row["status"]),
            version=row["version"], attempts=row["attempts"], max_attempts=row["max_attempts"],
            worker_id=row.get("worker_id"), lease_token=row.get("lease_token"),
            lease_expires_at=row.get("lease_expires_at"), cancel_requested=row.get("cancel_requested", False),
            created_at=row.get("created_at"), updated_at=row.get("updated_at"),
            repository_binding_version=row.get("repository_binding_version"),
            repository_id=row.get("repository_id"), repository_node_id=row.get("repository_node_id"),
            repository_installation_id=row.get("repository_installation_id"),
            repository_owner=row.get("repository_owner"), repository_name=row.get("repository_name"),
            repository_default_branch=row.get("repository_default_branch"),
            repository_base_sha=row.get("repository_base_sha"),
            worker_commit_sha=row.get("worker_commit_sha"), worker_tree_sha=row.get("worker_tree_sha"),
            worker_branch=row.get("worker_branch"),
            worker_pull_request_number=row.get("worker_pull_request_number"),
            worker_pull_request_url=row.get("worker_pull_request_url"),
            worker_provenance_at=row.get("worker_provenance_at"))
