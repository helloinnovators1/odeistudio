"""Durable, tenant-scoped NEXUS specialist lifecycle and approved-run binding.

The store persists authorization provenance and lifecycle state. It binds only
pre-existing owner-approved execution runs; the isolated execution worker owns
sandbox dispatch and must revalidate the child grant and lease before execution.
"""
from __future__ import annotations

import json
import re
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from pymongo import ReturnDocument

from odei_api.services.project_lifecycle import fence_project_write
from odei_api.services.secret_redaction import redact_secrets
from odei_api.services.tasks import identity_owner_key

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
_ROLES = frozenset({"investigator", "planner", "test_engineer", "reviewer"})
_ROLE_GRANTS = {
    "investigator": frozenset({"workspace.inspect", "workspace.read"}),
    "planner": frozenset({"task.plan"}),
    "test_engineer": frozenset({"workspace.inspect", "execution.run", "tests.run", "build.run", "lint.run"}),
    "reviewer": frozenset({"workspace.inspect", "workspace.read", "repository.review"}),
}
_STATES = frozenset({"queued", "running", "completed", "failed", "cancelled"})


_SECRET_FIELD = re.compile(r"(?:secret|password|passwd|token|api[_-]?key|private[_-]?key|credential)", re.IGNORECASE)


def _safe_child_payload(value: dict, field: str) -> dict:
    """Validate, bound and redact child checkpoints/results before persistence."""
    if not isinstance(value, dict):
        raise TypeError(f"{field} must be an object")

    def clean(item: Any, depth: int = 0) -> Any:
        if depth > 12:
            raise ValueError(f"{field} nesting exceeds the limit")
        if isinstance(item, dict):
            if len(item) > 256:
                raise ValueError(f"{field} object exceeds the field limit")
            result = {}
            for key, nested in item.items():
                if not isinstance(key, str) or not key or len(key) > 80:
                    raise ValueError(f"{field} contains an invalid field name")
                if _SECRET_FIELD.search(key):
                    raise ValueError(f"{field} contains a secret-bearing field")
                result[key] = clean(nested, depth + 1)
            return result
        if isinstance(item, list):
            if len(item) > 1024:
                raise ValueError(f"{field} array exceeds the item limit")
            return [clean(nested, depth + 1) for nested in item]
        if item is None or isinstance(item, (bool, int, float)):
            return item
        if isinstance(item, str):
            return redact_secrets(item)
        raise ValueError(f"{field} contains a non-JSON value")

    cleaned = clean(value)
    try:
        encoded = json.dumps(cleaned, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise ValueError(f"{field} must contain canonical JSON values") from exc
    if len(encoded) > 128_000:
        raise ValueError(f"{field} exceeds the size limit")
    return cleaned


class SpecialistAgentConflict(RuntimeError):
    """A child-agent state or ownership precondition changed."""


def _id(value: str, field: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError(f"{field} is invalid")
    return value


def _actor_id(value: str) -> str:
    if (
        not isinstance(value, str) or not value or len(value) > 1024
        or any(ord(char) < 32 or ord(char) == 127 for char in value)
    ):
        raise ValueError("actor_id is invalid")
    return value


def _grant(role: str, capabilities: tuple[str, ...] | frozenset[str]) -> list[str]:
    if role not in _ROLES:
        raise ValueError("specialist role is invalid")
    if not isinstance(capabilities, (tuple, frozenset)) or not capabilities:
        raise ValueError("specialist capability grant must be a non-empty immutable collection")
    if any(not isinstance(item, str) or not item or len(item) > 64 for item in capabilities):
        raise ValueError("specialist capability grant is invalid")
    if not set(capabilities).issubset(_ROLE_GRANTS[role]):
        raise ValueError("specialist capability grant exceeds the role allow-list")
    result = sorted(set(capabilities))
    if len(result) != len(capabilities):
        raise ValueError("specialist capability grant contains duplicates")
    return result


def _active_project_owner_consent(
    parent: Mapping[str, Any] | None,
    project: Mapping[str, Any] | None,
    *,
    expected_task_owner: str,
    allow_finalizing_task: bool = False,
) -> bool:
    """Revalidate explicit continuation consent against the current project owner."""
    if not isinstance(parent, Mapping) or not isinstance(project, Mapping):
        return False
    issuer, subject = project.get("owner_issuer"), project.get("owner_subject")
    granted_by = parent.get("autonomous_continuation_granted_by")
    granted_at = parent.get("autonomous_continuation_granted_at")
    allowed_statuses = {"executing"}
    if allow_finalizing_task:
        allowed_statuses.update({"validating", "repairing", "review_ready", "completed", "failed"})
    if (
        parent.get("owner_id") != expected_task_owner
        or parent.get("status") not in allowed_statuses
        or parent.get("autonomous_continuation_enabled") is not True
        or parent.get("autonomous_continuation_workspace_upload_consent") is not True
        or parent.get("autonomous_continuation_execution_consent") is not True
        or not isinstance(granted_by, str) or not granted_by
        or not isinstance(granted_at, datetime)
        or parent.get("autonomous_continuation_revoked_at") is not None
        or not isinstance(issuer, str) or not issuer.startswith("https://")
        or not isinstance(subject, str) or not subject.strip()
    ):
        return False
    return identity_owner_key(issuer, subject) == granted_by


def _validate_execution_run_binding(child: Mapping[str, Any], run: Mapping[str, Any], actor_id: str) -> None:
    """Require an existing owner-requested queued run for this specialist's parent."""
    if child.get("status") != "queued":
        raise SpecialistAgentConflict("only an unclaimed queued specialist can be bound")
    if "execution.run" not in child.get("capabilities", []):
        raise PermissionError("specialist role does not hold the approved execution capability")
    if (
        run.get("status") != "queued"
        or run.get("task_id") != child.get("parent_task_id")
        or not isinstance(run.get("snapshot_id"), str) or not run.get("snapshot_id")
        or not isinstance(run.get("plan_step_id"), str) or not run.get("plan_step_id")
    ):
        raise PermissionError(
            "execution run must be a queued, snapshot-backed, approved plan-step run for this parent task"
        )
    issuer, subject = run.get("requester_issuer"), run.get("requester_subject")
    if (
        not isinstance(issuer, str) or not issuer.startswith("https://")
        or not isinstance(subject, str) or not subject.strip()
        or identity_owner_key(issuer, subject) != child.get("spawned_by")
        or actor_id != child.get("spawned_by")
    ):
        raise PermissionError("only the parent task owner may bind their own approved execution run")


class MongoSpecialistAgentStore:
    """Mongo persistence for child agents, lifecycle events and project fencing."""

    def __init__(
        self, agents: Any, events: Any, client: Any, projects: Any, tasks: Any,
        audit_store: Any, execution_runs: Any, execution_run_events: Any,
    ):
        if any(value is None for value in (
            client, projects, tasks, audit_store, execution_runs, execution_run_events,
        )):
            raise ValueError("transaction, project, task, execution-run and audit stores are required")
        self._agents, self._events = agents, events
        self._client, self._projects, self._tasks = client, projects, tasks
        self._audit_store = audit_store
        self._execution_runs, self._execution_run_events = execution_runs, execution_run_events

    async def initialize(self) -> None:
        await self._agents.create_index(
            [("organization_id", 1), ("child_agent_id", 1)], unique=True
        )
        await self._agents.create_index(
            [("organization_id", 1), ("project_id", 1), ("parent_task_id", 1), ("created_at", 1)]
        )
        await self._agents.create_index(
            [("organization_id", 1), ("project_id", 1), ("status", 1), ("created_at", 1)]
        )
        await self._events.create_index(
            [("organization_id", 1), ("child_agent_id", 1), ("version", 1)], unique=True
        )

    async def _cancel_bound_execution_run(
        self, child: Mapping[str, Any], *, actor_id: str, reason: str,
        now: datetime, session: Any,
    ) -> None:
        run_id = child.get("execution_run_id")
        if run_id is None:
            return
        if self._execution_runs is None or self._execution_run_events is None:
            return
        run = await self._execution_runs.find_one({
            "_id": run_id, "organization_id": child["organization_id"],
            "project_id": child["project_id"], "task_id": child["parent_task_id"],
            "specialist_agent_id": child["child_agent_id"],
        }, session=session)
        if run is None:
            return
        if run.get("status") not in {"queued", "leased", "running", "collecting"}:
            return
        changed = await self._execution_runs.update_one({
            "_id": run_id, "version": run["version"], "status": run["status"],
            "specialist_agent_id": child["child_agent_id"],
        }, {
            "$set": {
                "status": "cancelled", "cancel_requested": True,
                "cancel_requested_at": now, "cancel_reason": reason,
                "worker_id": None, "lease_token": None,
                "lease_expires_at": None, "updated_at": now,
            },
            "$inc": {"version": 1},
        }, session=session)
        if changed.modified_count != 1:
            return
        await self._execution_run_events.insert_one({
            "event_id": str(uuid4()), "organization_id": child["organization_id"],
            "project_id": child["project_id"], "task_id": child["parent_task_id"],
            "run_id": run_id, "actor_id": actor_id,
            "type": "execution.specialist.cancelled", "version": run["version"] + 1,
            "specialist_agent_id": child["child_agent_id"],
            "reason": reason, "occurred_at": now,
        }, session=session)

    async def spawn(
        self, *, organization_id: str, project_id: str, parent_task_id: str,
        child_agent_id: str, role: str, capabilities: tuple[str, ...] | frozenset[str],
        actor_id: str, owner_consent: bool, audit_event: Mapping[str, Any],
    ) -> dict:
        organization_id = _id(organization_id, "organization_id")
        project_id = _id(project_id, "project_id")
        parent_task_id = _id(parent_task_id, "parent_task_id")
        child_agent_id = _id(child_agent_id, "child_agent_id")
        actor_id = _actor_id(actor_id)
        grants = _grant(role, capabilities)
        if owner_consent is not True:
            raise PermissionError("explicit parent owner consent is required")
        if not isinstance(audit_event, Mapping):
            raise TypeError("audit event is required")
        now = datetime.now(timezone.utc)
        document = {
            "_id": child_agent_id, "child_agent_id": child_agent_id,
            "organization_id": organization_id, "project_id": project_id,
            "parent_task_id": parent_task_id, "role": role,
            "capabilities": grants, "grant_version": 1,
            "spawned_by": actor_id, "owner_consent": True,
            "status": "queued", "version": 0, "attempt": 0,
            "execution_run_id": None, "workspace_id": None,
            "checkpoint": None, "result": None,
            "created_at": now, "updated_at": now,
        }
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            parent = await self._tasks.find_one({
                "_id": parent_task_id, "organization_id": organization_id,
                "project_id": project_id, "owner_id": actor_id,
                "status": "executing",
                "autonomous_continuation_enabled": True,
                "autonomous_continuation_workspace_upload_consent": True,
                "autonomous_continuation_execution_consent": True,
                "autonomous_continuation_granted_by": {"$exists": True},
                "autonomous_continuation_granted_at": {"$exists": True},
                "$or": [
                    {"autonomous_continuation_revoked_at": {"$exists": False}},
                    {"autonomous_continuation_revoked_at": None},
                ],
            }, session=session)
            project = await self._projects.find_one({
                "organization_id": organization_id, "project_id": project_id,
            }, session=session)
            if not _active_project_owner_consent(
                parent, project, expected_task_owner=actor_id,
            ):
                raise PermissionError(
                    "parent task must have active project-owner workspace-upload and execution continuation consent"
                )
            await self._agents.insert_one(document, session=session)
            await self._events.insert_one({
                "organization_id": organization_id, "project_id": project_id,
                "parent_task_id": parent_task_id, "child_agent_id": child_agent_id,
                "version": 0, "event": "specialist.spawned",
                "role": role, "capabilities": grants, "actor_id": actor_id,
                "occurred_at": now,
            }, session=session)
            audit = dict(audit_event)
            audit["metadata"] = {
                **dict(audit.get("metadata") or {}),
                "child_agent_id": child_agent_id, "parent_task_id": parent_task_id,
                "role": role, "capability_count": len(grants),
            }
            await self._audit_store.append(**audit, session=session)
        return document

    async def bind_approved_execution_run(
        self, *, organization_id: str, project_id: str, child_agent_id: str,
        execution_run_id: str, actor_id: str, audit_event: Mapping[str, Any],
    ) -> dict:
        """Bind one owner-requested queued execution run to a specialist atomically.

        This is correlation only: it does not create, approve, dispatch, or broaden
        the run. The run must already be queued by the existing owner-approved task
        execution flow and must belong to the same task, tenant, project and owner.
        """
        organization_id = _id(organization_id, "organization_id")
        project_id = _id(project_id, "project_id")
        child_agent_id = _id(child_agent_id, "child_agent_id")
        execution_run_id = _id(execution_run_id, "execution_run_id")
        actor_id = _actor_id(actor_id)
        if not isinstance(audit_event, Mapping):
            raise TypeError("audit event is required")
        now = datetime.now(timezone.utc)
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            child = await self._agents.find_one({
                "organization_id": organization_id, "project_id": project_id,
                "child_agent_id": child_agent_id,
            }, session=session)
            if child is None:
                raise SpecialistAgentConflict("specialist does not exist in this project")
            run = await self._execution_runs.find_one({
                "_id": execution_run_id, "organization_id": organization_id,
                "project_id": project_id,
            }, session=session)
            if run is None:
                raise SpecialistAgentConflict("approved execution run was not found in this project")
            if (
                child.get("execution_run_id") == execution_run_id
                and run.get("specialist_agent_id") == child_agent_id
            ):
                audit = dict(audit_event)
                audit["metadata"] = {
                    **dict(audit.get("metadata") or {}),
                    "child_agent_id": child_agent_id, "execution_run_id": execution_run_id,
                    "parent_task_id": child["parent_task_id"], "idempotent_retry": True,
                }
                await self._audit_store.append(**audit, session=session)
                return child
            if child.get("execution_run_id") is not None or run.get("specialist_agent_id") is not None:
                raise SpecialistAgentConflict("specialist or execution run is already bound")
            _validate_execution_run_binding(child, run, actor_id)
            parent = await self._tasks.find_one({
                "_id": child["parent_task_id"], "organization_id": organization_id,
                "project_id": project_id, "owner_id": child["spawned_by"],
                "status": "executing",
                "autonomous_continuation_enabled": True,
                "autonomous_continuation_workspace_upload_consent": True,
                "autonomous_continuation_execution_consent": True,
                "autonomous_continuation_granted_by": {"$exists": True},
                "autonomous_continuation_granted_at": {"$exists": True},
                "$or": [
                    {"autonomous_continuation_revoked_at": {"$exists": False}},
                    {"autonomous_continuation_revoked_at": None},
                ],
            }, session=session)
            project = await self._projects.find_one({
                "organization_id": organization_id, "project_id": project_id,
            }, session=session)
            if not _active_project_owner_consent(
                parent, project, expected_task_owner=child["spawned_by"],
            ):
                raise PermissionError("parent owner continuation and workspace consent are no longer active")
            child_update = await self._agents.update_one({
                "_id": child["_id"], "organization_id": organization_id,
                "project_id": project_id, "status": "queued",
                "version": child["version"], "execution_run_id": None,
            }, {
                "$set": {
                    "execution_run_id": execution_run_id,
                    "execution_bound_at": now, "execution_bound_by": actor_id,
                    "updated_at": now,
                }, "$inc": {"version": 1},
            }, session=session)
            if child_update.modified_count != 1:
                raise SpecialistAgentConflict("specialist changed while binding execution")
            run_update = await self._execution_runs.update_one({
                "_id": execution_run_id, "organization_id": organization_id,
                "project_id": project_id, "task_id": child["parent_task_id"],
                "requester_issuer": run["requester_issuer"],
                "requester_subject": run["requester_subject"],
                "status": "queued", "version": run["version"],
                "specialist_agent_id": {"$exists": False},
            }, {
                "$set": {
                    "specialist_agent_id": child_agent_id,
                    "specialist_role": child["role"],
                    "specialist_grant_version": child["grant_version"],
                    "specialist_capabilities": list(child["capabilities"]),
                    "specialist_bound_at": now,
                }, "$inc": {"version": 1},
            }, session=session)
            if run_update.modified_count != 1:
                raise SpecialistAgentConflict("execution run changed or was bound concurrently")
            await self._events.insert_one({
                "organization_id": organization_id, "project_id": project_id,
                "parent_task_id": child["parent_task_id"], "child_agent_id": child_agent_id,
                "version": child["version"] + 1, "event": "specialist.execution_bound",
                "execution_run_id": execution_run_id, "actor_id": actor_id,
                "occurred_at": now,
            }, session=session)
            await self._execution_run_events.insert_one({
                "event_id": str(uuid4()), "organization_id": organization_id,
                "project_id": project_id, "task_id": child["parent_task_id"],
                "run_id": execution_run_id, "actor_id": actor_id,
                "type": "execution.specialist.bound", "version": run["version"] + 1,
                "specialist_agent_id": child_agent_id, "occurred_at": now,
            }, session=session)
            audit = dict(audit_event)
            audit["metadata"] = {
                **dict(audit.get("metadata") or {}),
                "child_agent_id": child_agent_id, "execution_run_id": execution_run_id,
                "parent_task_id": child["parent_task_id"], "specialist_role": child["role"],
            }
            await self._audit_store.append(**audit, session=session)
            child["execution_run_id"] = execution_run_id
            child["version"] += 1
            return child

    async def claim_next(self, *, worker_id: str, lease_seconds: int = 60) -> dict | None:
        """Atomically claim queued or expired child work with a fresh fencing token."""
        worker_id = _id(worker_id, "worker_id")
        if isinstance(lease_seconds, bool) or not 5 <= lease_seconds <= 300:
            raise ValueError("lease_seconds must be between 5 and 300")
        now = datetime.now(timezone.utc)
        token = uuid4().hex
        async with self._client.start_session() as session, await session.start_transaction():
            candidate = await self._agents.find_one(
                {
                    "status": {"$in": ["queued", "running"]},
                    "execution_run_id": {"$type": "string"},
                    "$or": [
                        {"status": "queued", "attempt": {"$lt": 4}},
                        {"status": "running", "lease_expires_at": {"$lte": now}},
                    ],
                },
                sort=[("created_at", 1)], session=session,
            )
            if candidate is None:
                return None
            await fence_project_write(
                self._projects, organization_id=candidate["organization_id"],
                project_id=candidate["project_id"], session=session,
            )
            if candidate.get("attempt", 0) >= 4:
                exhausted = await self._agents.update_one(
                    {"_id": candidate["_id"], "version": candidate["version"],
                     "status": "running", "lease_expires_at": {"$lte": now}},
                    {"$set": {
                        "status": "failed", "lease_token": None,
                        "lease_expires_at": None, "updated_at": now,
                        "failure_reason": "lease_attempts_exhausted",
                    }, "$inc": {"version": 1}},
                    session=session,
                )
                if exhausted.modified_count == 1:
                    await self._cancel_bound_execution_run(
                        candidate, actor_id=worker_id, reason="lease_attempts_exhausted",
                        now=now, session=session,
                    )
                    await self._events.insert_one({
                        "organization_id": candidate["organization_id"],
                        "project_id": candidate["project_id"],
                        "parent_task_id": candidate["parent_task_id"],
                        "child_agent_id": candidate["child_agent_id"],
                        "version": candidate["version"] + 1,
                        "event": "specialist.failed_lease_attempts_exhausted",
                        "worker_id": worker_id, "occurred_at": now,
                    }, session=session)
                    await self._audit_store.append(
                        organization_id=candidate["organization_id"],
                        actor_issuer="https://odei.internal/workers",
                        actor_subject=worker_id,
                        action="nexus.specialist.lease_exhausted",
                        target_type="nexus_task", target_id=candidate["parent_task_id"],
                        outcome="failure", request_id=uuid4().hex,
                        metadata={"child_agent_id": candidate["child_agent_id"],
                                  "attempt": candidate.get("attempt", 0)},
                        occurred_at=now, session=session,
                    )
                return None
            parent = await self._tasks.find_one({
                "_id": candidate["parent_task_id"],
                "organization_id": candidate["organization_id"],
                "project_id": candidate["project_id"],
                "owner_id": candidate["spawned_by"],
                "status": "executing",
                "autonomous_continuation_enabled": True,
                "autonomous_continuation_workspace_upload_consent": True,
                "autonomous_continuation_execution_consent": True,
                "autonomous_continuation_granted_by": {"$exists": True},
                "autonomous_continuation_granted_at": {"$exists": True},
                "$or": [
                    {"autonomous_continuation_revoked_at": {"$exists": False}},
                    {"autonomous_continuation_revoked_at": None},
                ],
            }, session=session)
            project = await self._projects.find_one({
                "organization_id": candidate["organization_id"],
                "project_id": candidate["project_id"],
            }, session=session)
            if not _active_project_owner_consent(
                parent, project, expected_task_owner=candidate["spawned_by"],
            ):
                revoked = await self._agents.update_one(
                    {"_id": candidate["_id"], "version": candidate["version"],
                     "status": candidate["status"]},
                    {"$set": {"status": "cancelled", "lease_token": None,
                              "lease_expires_at": None, "updated_at": now,
                              "cancel_reason": "parent_consent_revoked"},
                     "$inc": {"version": 1}},
                    session=session,
                )
                if revoked.modified_count == 1:
                    await self._cancel_bound_execution_run(
                        candidate, actor_id=worker_id, reason="parent_consent_revoked",
                        now=now, session=session,
                    )
                    await self._events.insert_one({
                        "organization_id": candidate["organization_id"],
                        "project_id": candidate["project_id"],
                        "parent_task_id": candidate["parent_task_id"],
                        "child_agent_id": candidate["child_agent_id"],
                        "version": candidate["version"] + 1,
                        "event": "specialist.cancelled_consent_revoked",
                        "worker_id": worker_id,
                        "occurred_at": now,
                    }, session=session)
                    await self._audit_store.append(
                        organization_id=candidate["organization_id"],
                        actor_issuer="https://odei.internal/workers",
                        actor_subject=worker_id,
                        action="nexus.specialist.consent_revoked",
                        target_type="nexus_task", target_id=candidate["parent_task_id"],
                        outcome="success", request_id=uuid4().hex,
                        metadata={"child_agent_id": candidate["child_agent_id"],
                                  "phase": "claim", "reason": "parent_consent_revoked"},
                        occurred_at=now, session=session,
                    )
                return None
            row = await self._agents.find_one_and_update(
                {
                    "_id": candidate["_id"], "status": candidate["status"],
                    "version": candidate["version"], "attempt": {"$lt": 4},
                    "execution_run_id": candidate["execution_run_id"],
                    "$or": [
                        {"status": "queued"},
                        {"status": "running", "lease_expires_at": {"$lte": now}},
                    ],
                },
                {
                    "$set": {
                        "status": "running", "worker_id": worker_id,
                        "lease_token": token, "lease_expires_at": now + timedelta(seconds=lease_seconds),
                        "updated_at": now,
                    },
                    "$inc": {"version": 1, "attempt": 1},
                },
                return_document=ReturnDocument.AFTER, session=session,
            )
            if row is None:
                raise SpecialistAgentConflict("specialist was claimed concurrently")
            await self._events.insert_one({
                "organization_id": row["organization_id"], "project_id": row["project_id"],
                "parent_task_id": row["parent_task_id"], "child_agent_id": row["child_agent_id"],
                "version": row["version"], "event": "specialist.leased",
                "worker_id": worker_id, "attempt": row["attempt"], "occurred_at": now,
            }, session=session)
            return row

    async def heartbeat(
        self, *, organization_id: str, project_id: str, child_agent_id: str,
        worker_id: str, lease_token: str, lease_seconds: int = 60,
    ) -> datetime:
        now = datetime.now(timezone.utc)
        if isinstance(lease_seconds, bool) or not 5 <= lease_seconds <= 300:
            raise ValueError("lease_seconds must be between 5 and 300")
        expires = now + timedelta(seconds=lease_seconds)
        consent_revoked = False
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=_id(organization_id, "organization_id"),
                project_id=_id(project_id, "project_id"), session=session,
            )
            child = await self._agents.find_one({
                "organization_id": _id(organization_id, "organization_id"),
                "project_id": _id(project_id, "project_id"),
                "child_agent_id": _id(child_agent_id, "child_agent_id"),
                "status": "running", "worker_id": _id(worker_id, "worker_id"),
                "lease_token": lease_token, "lease_expires_at": {"$gt": now},
            }, session=session)
            if child is None:
                raise SpecialistAgentConflict("specialist lease is no longer owned by this worker")
            parent = await self._tasks.find_one({
                "_id": child["parent_task_id"],
                "organization_id": organization_id, "project_id": project_id,
                "owner_id": child["spawned_by"], "status": "executing",
                "autonomous_continuation_enabled": True,
                "autonomous_continuation_workspace_upload_consent": True,
                "autonomous_continuation_execution_consent": True,
                "autonomous_continuation_granted_by": {"$exists": True},
                "autonomous_continuation_granted_at": {"$exists": True},
                "$or": [
                    {"autonomous_continuation_revoked_at": {"$exists": False}},
                    {"autonomous_continuation_revoked_at": None},
                ],
            }, session=session)
            project = await self._projects.find_one({
                "organization_id": organization_id, "project_id": project_id,
            }, session=session)
            if not _active_project_owner_consent(
                parent, project, expected_task_owner=child["spawned_by"],
            ):
                cancelled = await self._agents.update_one(
                    {"_id": child["_id"], "version": child["version"],
                     "lease_token": lease_token, "status": "running"},
                    {"$set": {
                        "status": "cancelled", "lease_token": None,
                        "lease_expires_at": None, "cancel_reason": "parent_consent_revoked",
                        "updated_at": now,
                    }, "$inc": {"version": 1}},
                    session=session,
                )
                if cancelled.modified_count != 1:
                    raise SpecialistAgentConflict("specialist changed while consent revocation was enforced")
                await self._cancel_bound_execution_run(
                    child, actor_id=worker_id, reason="parent_consent_revoked",
                    now=now, session=session,
                )
                await self._events.insert_one({
                    "organization_id": organization_id, "project_id": project_id,
                    "parent_task_id": child["parent_task_id"], "child_agent_id": child_agent_id,
                    "version": child["version"] + 1,
                    "event": "specialist.cancelled_consent_revoked",
                    "worker_id": worker_id, "occurred_at": now,
                }, session=session)
                await self._audit_store.append(
                    organization_id=organization_id,
                    actor_issuer="https://odei.internal/workers",
                    actor_subject=_id(worker_id, "worker_id"),
                    action="nexus.specialist.consent_revoked",
                    target_type="nexus_task", target_id=child["parent_task_id"],
                    outcome="success", request_id=uuid4().hex,
                    metadata={"child_agent_id": child_agent_id},
                    occurred_at=now, session=session,
                )
                consent_revoked = True
            if not consent_revoked:
                result = await self._agents.update_one(
                {"_id": child["_id"], "version": child["version"],
                 "lease_token": lease_token, "status": "running",
                 "lease_expires_at": {"$gt": now}},
                    {"$set": {"lease_expires_at": expires, "updated_at": now}},
                    session=session,
                )
                if result.modified_count != 1:
                    raise SpecialistAgentConflict("specialist lease changed during heartbeat")
        if consent_revoked:
            raise SpecialistAgentConflict("parent consent was revoked; specialist execution was cancelled")
        return expires

    async def save_checkpoint(
        self, *, organization_id: str, project_id: str, child_agent_id: str,
        worker_id: str, lease_token: str, expected_version: int, checkpoint: dict,
    ) -> dict:
        checkpoint = _safe_child_payload(checkpoint, "specialist checkpoint")
        now = datetime.now(timezone.utc)
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=_id(organization_id, "organization_id"),
                project_id=_id(project_id, "project_id"), session=session,
            )
            row = await self._agents.find_one_and_update(
                {
                    "organization_id": _id(organization_id, "organization_id"),
                    "project_id": _id(project_id, "project_id"),
                    "child_agent_id": _id(child_agent_id, "child_agent_id"),
                    "status": "running", "worker_id": _id(worker_id, "worker_id"),
                    "lease_token": lease_token, "lease_expires_at": {"$gt": now},
                    "version": expected_version,
                },
                {"$set": {"checkpoint": checkpoint, "updated_at": now},
                 "$inc": {"version": 1}},
                return_document=ReturnDocument.AFTER, session=session,
            )
            if row is None:
                raise SpecialistAgentConflict("specialist lease or version changed before checkpoint")
            await self._events.insert_one({
                "organization_id": organization_id, "project_id": project_id,
                "parent_task_id": row["parent_task_id"], "child_agent_id": child_agent_id,
                "version": row["version"], "event": "specialist.checkpointed",
                "worker_id": worker_id, "occurred_at": now,
            }, session=session)
            return row

    async def finish(
        self, *, organization_id: str, project_id: str, child_agent_id: str,
        worker_id: str, lease_token: str, expected_version: int,
        outcome: str, result: dict | None = None,
    ) -> dict:
        if outcome not in {"completed", "failed", "cancelled"}:
            raise ValueError("specialist terminal outcome is invalid")
        if result is not None:
            result = _safe_child_payload(result, "specialist result")
        organization_id = _id(organization_id, "organization_id")
        project_id = _id(project_id, "project_id")
        child_agent_id = _id(child_agent_id, "child_agent_id")
        worker_id = _id(worker_id, "worker_id")
        now = datetime.now(timezone.utc)
        child_query = {
            "organization_id": organization_id, "project_id": project_id,
            "child_agent_id": child_agent_id, "status": "running",
            "worker_id": worker_id, "lease_token": lease_token,
            "lease_expires_at": {"$gt": now}, "version": expected_version,
        }
        consent_revoked = False
        row = None
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            child = await self._agents.find_one(child_query, session=session)
            if child is None:
                raise SpecialistAgentConflict("specialist lease or version changed before finalization")
            parent = await self._tasks.find_one({
                "_id": child["parent_task_id"], "organization_id": organization_id,
                "project_id": project_id, "owner_id": child["spawned_by"],
                "autonomous_continuation_enabled": True,
                "autonomous_continuation_workspace_upload_consent": True,
                "autonomous_continuation_execution_consent": True,
                "autonomous_continuation_granted_by": {"$exists": True},
                "autonomous_continuation_granted_at": {"$exists": True},
                "$or": [
                    {"autonomous_continuation_revoked_at": {"$exists": False}},
                    {"autonomous_continuation_revoked_at": None},
                ],
            }, session=session)
            project = await self._projects.find_one({
                "organization_id": organization_id, "project_id": project_id,
            }, session=session)
            if not _active_project_owner_consent(
                parent, project, expected_task_owner=child["spawned_by"],
                allow_finalizing_task=True,
            ):
                cancelled = await self._agents.find_one_and_update(
                    child_query,
                    {"$set": {
                        "status": "cancelled", "cancelled_at": now,
                        "cancelled_reason": "parent_consent_revoked",
                        "lease_token": None, "lease_expires_at": None, "updated_at": now,
                    }, "$inc": {"version": 1}},
                    return_document=ReturnDocument.AFTER, session=session,
                )
                if cancelled is None:
                    raise SpecialistAgentConflict("specialist changed while final consent was enforced")
                await self._cancel_bound_execution_run(
                    child, actor_id=worker_id, reason="parent_consent_revoked",
                    now=now, session=session,
                )
                await self._events.insert_one({
                    "organization_id": organization_id, "project_id": project_id,
                    "parent_task_id": child["parent_task_id"],
                    "child_agent_id": child_agent_id,
                    "version": cancelled["version"],
                    "event": "specialist.cancelled_consent_revoked",
                    "worker_id": worker_id, "occurred_at": now,
                }, session=session)
                await self._audit_store.append(
                    organization_id=organization_id,
                    actor_issuer="https://odei.internal/workers",
                    actor_subject=worker_id,
                    action="nexus.specialist.consent_revoked",
                    target_type="nexus_task", target_id=child["parent_task_id"],
                    outcome="success", request_id=uuid4().hex,
                    metadata={
                        "child_agent_id": child_agent_id,
                        "phase": "finish", "reason": "parent_consent_revoked",
                    },
                    occurred_at=now, session=session,
                )
                consent_revoked = True
            else:
                row = await self._agents.find_one_and_update(
                    child_query,
                    {"$set": {
                        "status": outcome, "result": result, "updated_at": now,
                        "lease_token": None, "lease_expires_at": None,
                    }, "$inc": {"version": 1}},
                    return_document=ReturnDocument.AFTER, session=session,
                )
                if row is None:
                    raise SpecialistAgentConflict("specialist lease or version changed before finalization")
                await self._events.insert_one({
                    "organization_id": organization_id, "project_id": project_id,
                    "parent_task_id": row["parent_task_id"], "child_agent_id": child_agent_id,
                    "version": row["version"], "event": f"specialist.{outcome}",
                    "worker_id": worker_id, "occurred_at": now,
                }, session=session)
                await self._audit_store.append(
                    organization_id=organization_id,
                    actor_issuer="https://odei.internal/workers",
                    actor_subject=worker_id,
                    action=f"nexus.specialist.{outcome}",
                    target_type="nexus_task", target_id=row["parent_task_id"],
                    outcome="success" if outcome == "completed" else "failure",
                    request_id=uuid4().hex,
                    metadata={
                        "child_agent_id": child_agent_id,
                        "execution_run_id": row.get("execution_run_id"),
                        "role": row["role"],
                    },
                    occurred_at=now, session=session,
                )
        if consent_revoked:
            raise SpecialistAgentConflict("parent continuation consent was revoked before specialist finalization")
        return row

    async def cancel(
        self, *, organization_id: str, project_id: str, child_agent_id: str,
        actor_id: str, audit_event: Mapping[str, Any],
    ) -> dict:
        """Cancel queued/running child work and revoke its active lease token."""
        organization_id = _id(organization_id, "organization_id")
        project_id = _id(project_id, "project_id")
        child_agent_id = _id(child_agent_id, "child_agent_id")
        actor_id = _actor_id(actor_id)
        if not isinstance(audit_event, Mapping):
            raise TypeError("audit event is required")
        now = datetime.now(timezone.utc)
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            row = await self._agents.find_one_and_update(
                {
                    "organization_id": organization_id, "project_id": project_id,
                    "child_agent_id": child_agent_id,
                    "status": {"$in": ["queued", "running"]},
                },
                {"$set": {
                    "status": "cancelled", "cancelled_by": _actor_id(actor_id),
                    "cancelled_at": now, "lease_token": None,
                    "lease_expires_at": None, "updated_at": now,
                }, "$inc": {"version": 1}},
                return_document=ReturnDocument.AFTER, session=session,
            )
            if row is None:
                raise SpecialistAgentConflict("specialist is missing or already terminal")
            await self._cancel_bound_execution_run(
                row, actor_id=actor_id, reason="owner_cancelled",
                now=now, session=session,
            )
            await self._events.insert_one({
                "organization_id": organization_id, "project_id": project_id,
                "parent_task_id": row["parent_task_id"], "child_agent_id": child_agent_id,
                "version": row["version"], "event": "specialist.cancelled",
                "actor_id": actor_id, "occurred_at": now,
            }, session=session)
            audit = dict(audit_event)
            audit["metadata"] = {
                **dict(audit.get("metadata") or {}),
                "child_agent_id": child_agent_id, "parent_task_id": row["parent_task_id"],
            }
            await self._audit_store.append(**audit, session=session)
            return row

    async def get(self, *, organization_id: str, project_id: str, child_agent_id: str) -> dict | None:
        return await self._agents.find_one({
            "organization_id": _id(organization_id, "organization_id"),
            "project_id": _id(project_id, "project_id"),
            "child_agent_id": _id(child_agent_id, "child_agent_id"),
        }, {"_id": 0})

    async def list_for_parent(
        self, *, organization_id: str, project_id: str, parent_task_id: str,
        limit: int = 32,
    ) -> list[dict]:
        if isinstance(limit, bool) or not 1 <= limit <= 32:
            raise ValueError("limit must be between one and 32")
        cursor = self._agents.find({
            "organization_id": _id(organization_id, "organization_id"),
            "project_id": _id(project_id, "project_id"),
            "parent_task_id": _id(parent_task_id, "parent_task_id"),
        }, {"_id": 0}).sort("created_at", 1).limit(limit)
        return await cursor.to_list(length=limit)
