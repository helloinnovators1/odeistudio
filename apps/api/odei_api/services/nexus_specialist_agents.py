"""Durable, tenant-scoped NEXUS specialist-agent lifecycle primitives.

This store is deliberately not an HTTP authorization boundary. Authenticated routes
must authorize the project and current owner before granting consent, spawning,
joining, or cancelling agents. Child identities and capability ceilings are always
server-generated; model output never supplies identity, tenant scope, or grants.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from pymongo import ReturnDocument

from odei_api.services.nexus_agent_roles import (
    specialist_capabilities,
    specialist_roles,
)
from odei_api.services.project_lifecycle import fence_project_write
from odei_api.services.secret_redaction import redact_secrets
from odei_api.services.tasks import TaskStatus, identity_owner_key

_MAX_CHECKPOINT_BYTES = 128_000
_MAX_ARTIFACTS = 32
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
_SECRET_KEY = re.compile(
    r"(?:secret|password|passwd|token|api[_-]?key|private[_-]?key|credential)",
    re.IGNORECASE,
)
_ACTIVE_PARENT_STATUSES = frozenset({
    TaskStatus.APPROVED.value,
    TaskStatus.EXECUTING.value,
    TaskStatus.VALIDATING.value,
    TaskStatus.REPAIRING.value,
})


class SpecialistAgentError(RuntimeError):
    """A specialist-agent consent, state, or lease operation was rejected."""


def _identifier(value: str, field: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError(f"{field} is invalid")
    return value


def _validate_snapshot_binding(
    *, snapshot_id: str, snapshot_sha256: str,
    index_revision: int, index_revision_id: str,
) -> None:
    """Validate immutable snapshot/index provenance supplied by the authorized API."""
    if not isinstance(snapshot_id, str) or not _ID.fullmatch(snapshot_id):
        raise ValueError("specialist snapshot identity is invalid")
    if not isinstance(snapshot_sha256, str) or not re.fullmatch(r"[a-f0-9]{64}", snapshot_sha256):
        raise ValueError("specialist snapshot digest is invalid")
    if isinstance(index_revision, bool) or not isinstance(index_revision, int) or index_revision < 1:
        raise ValueError("specialist repository index revision is invalid")
    if not isinstance(index_revision_id, str) or not _ID.fullmatch(index_revision_id):
        raise ValueError("specialist repository index revision identity is invalid")


def _canonical_checkpoint(value: dict[str, Any]) -> tuple[dict[str, Any], str]:
    """Validate and hash a bounded, secret-key-free JSON checkpoint."""
    if not isinstance(value, dict):
        raise TypeError("specialist checkpoint must be an object")

    def validate(item: Any, depth: int = 0) -> None:
        if depth > 10:
            raise ValueError("specialist checkpoint nesting exceeds the limit")
        if isinstance(item, dict):
            if len(item) > 128:
                raise ValueError("specialist checkpoint object exceeds the field limit")
            for key, nested in item.items():
                if not isinstance(key, str) or _SECRET_KEY.search(key):
                    raise ValueError("specialist checkpoint contains a secret-bearing field")
                validate(nested, depth + 1)
        elif isinstance(item, list):
            if len(item) > 512:
                raise ValueError("specialist checkpoint array exceeds the item limit")
            for nested in item:
                validate(nested, depth + 1)
        elif isinstance(item, float) and not math.isfinite(item):
            raise ValueError("specialist checkpoint contains a non-finite number")
        elif item is not None and not isinstance(item, (str, int, float, bool)):
            raise ValueError("specialist checkpoint contains a non-JSON value")

    validate(value)
    encoded = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
    ).encode("utf-8")
    if len(encoded) > _MAX_CHECKPOINT_BYTES:
        raise ValueError("specialist checkpoint exceeds the size limit")
    return value, hashlib.sha256(encoded).hexdigest()


class MongoSpecialistAgentStore:
    """Transactional owner-consent, child identity, lease, checkpoint and join store.

    Consent is a separate, expiring record scoped to one parent task. A child spawn
    consumes one unit from that record in the same transaction as child creation.
    """

    def __init__(
        self, *, consents: Any, agents: Any, events: Any, tasks: Any,
        projects: Any, snapshots: Any, index_state: Any, client: Any, audit_store: Any,
        execution_runs: Any | None = None, execution_run_events: Any | None = None,
    ) -> None:
        if any(item is None for item in (consents, agents, events, tasks, projects, snapshots, index_state, client, audit_store)):
            raise ValueError("specialist-agent persistence requires all stores and Mongo client")
        self._consents = consents
        self._agents = agents
        self._events = events
        self._tasks = tasks
        self._projects = projects
        self._snapshots = snapshots
        self._index_state = index_state
        self._client = client
        self._audit = audit_store
        if (execution_runs is None) != (execution_run_events is None):
            raise ValueError("specialist execution binding requires both run and event collections")
        self._execution_runs = execution_runs
        self._execution_run_events = execution_run_events

    async def initialize(self) -> None:
        await self._consents.create_index(
            [("organization_id", 1), ("project_id", 1), ("task_id", 1), ("status", 1)]
        )
        await self._agents.create_index(
            [("organization_id", 1), ("project_id", 1), ("parent_task_id", 1), ("created_at", 1)]
        )
        await self._agents.create_index(
            [("organization_id", 1), ("child_id", 1)], unique=True
        )
        await self._agents.create_index(
            [("status", 1), ("lease_expires_at", 1), ("created_at", 1)]
        )
        if self._execution_runs is not None:
            await self._execution_runs.create_index(
                [("organization_id", 1), ("specialist_agent_id", 1)],
                unique=True, partialFilterExpression={"specialist_agent_id": {"$exists": True}},
            )
        await self._events.create_index(
            [("organization_id", 1), ("child_id", 1), ("version", 1)],
            unique=True, partialFilterExpression={"child_id": {"$exists": True}},
        )
        await self._events.create_index(
            [("organization_id", 1), ("consent_id", 1), ("version", 1)],
            unique=True, partialFilterExpression={"consent_id": {"$exists": True}},
        )
        await self._events.create_index(
            [("organization_id", 1), ("project_id", 1), ("task_id", 1), ("child_id", 1), ("occurred_at", -1)]
        )

    async def grant_consent(
        self, *, organization_id: str, project_id: str, task_id: str,
        expected_task_version: int, owner_issuer: str, owner_subject: str,
        roles: tuple[str, ...], child_limit: int, expires_at: datetime,
        audit_event: dict[str, Any],
    ) -> dict[str, Any]:
        """Record explicit current-project-owner consent for bounded child spawning."""
        organization_id = _identifier(organization_id, "organization_id")
        project_id = _identifier(project_id, "project_id")
        task_id = _identifier(task_id, "task_id")
        owner_id = identity_owner_key(owner_issuer, owner_subject)
        if not isinstance(roles, tuple) or not roles or len(set(roles)) != len(roles):
            raise ValueError("consented specialist roles must be a non-empty unique tuple")
        supported = set(specialist_roles())
        if set(roles) - supported:
            raise ValueError("consent includes an unsupported specialist role")
        if isinstance(child_limit, bool) or not isinstance(child_limit, int) or not 1 <= child_limit <= 8:
            raise ValueError("child_limit must be between one and eight")
        now = datetime.now(timezone.utc)
        if (not isinstance(expires_at, datetime) or expires_at.tzinfo is None
                or expires_at.utcoffset() is None or not now < expires_at <= now + timedelta(hours=8)):
            raise ValueError("specialist consent expiry must be within the next eight hours")
        if not isinstance(audit_event, dict):
            raise TypeError("a durable audit event is required")
        consent_id = uuid4().hex
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            project = await self._projects.find_one({
                "organization_id": organization_id, "project_id": project_id,
            }, session=session)
            task = await self._tasks.find_one({
                "_id": task_id, "organization_id": organization_id,
                "project_id": project_id, "version": expected_task_version,
            }, session=session)
            project_owner_issuer = project.get("owner_issuer") if project else None
            project_owner_subject = project.get("owner_subject") if project else None
            project_owner_matches = (
                isinstance(project_owner_issuer, str) and project_owner_issuer.strip()
                and isinstance(project_owner_subject, str) and project_owner_subject.strip()
                and identity_owner_key(project_owner_issuer, project_owner_subject) == owner_id
            )
            if (not project_owner_matches or task is None
                    or task.get("owner_id") != owner_id
                    or task.get("status") not in _ACTIVE_PARENT_STATUSES):
                raise SpecialistAgentError("only the current project owner may consent for an active approved task")
            document = {
                "_id": consent_id, "organization_id": organization_id,
                "project_id": project_id, "task_id": task_id,
                "owner_issuer": owner_issuer, "owner_subject": owner_subject,
                "roles": list(roles), "child_limit": child_limit,
                "children_spawned": 0, "status": "active",
                "created_at": now, "expires_at": expires_at,
                "parent_task_version": expected_task_version,
            }
            await self._consents.insert_one(document, session=session)
            await self._events.insert_one({
                "organization_id": organization_id, "project_id": project_id,
                "task_id": task_id, "consent_id": consent_id, "version": 0,
                "event": "specialist.consent.granted", "roles": list(roles),
                "child_limit": child_limit, "occurred_at": now,
            }, session=session)
            event = dict(audit_event)
            event["metadata"] = {
                **dict(event.get("metadata") or {}),
                "consent_id": consent_id, "roles": list(roles), "child_limit": child_limit,
            }
            await self._audit.append(**event, session=session)
        return document

    async def _request_bound_run_cancel(
        self, child: dict[str, Any], *, actor_id: str, reason: str,
        now: datetime, session: Any,
    ) -> None:
        """Propagate owner consent revocation to the exact specialist-bound run."""
        run_id = child.get("execution_run_id")
        if not run_id or self._execution_runs is None or self._execution_run_events is None:
            return
        run = await self._execution_runs.find_one({
            "_id": run_id, "organization_id": child["organization_id"],
            "project_id": child["project_id"], "task_id": child["parent_task_id"],
            "specialist_agent_id": child["child_id"],
        }, session=session)
        if run is None or run.get("status") not in {"queued", "leased", "running", "collecting"}:
            return
        terminal = run["status"] == "queued"
        update = {
            "$set": {
                "cancel_requested": True, "cancel_requested_at": now,
                "cancel_reason": reason, "updated_at": now,
            },
            "$inc": {"version": 1},
        }
        if terminal:
            update["$set"].update({
                "status": "cancelled", "worker_id": None,
                "lease_token": None, "lease_expires_at": None,
            })
        changed = await self._execution_runs.update_one({
            "_id": run_id, "version": run["version"],
            "status": run["status"], "specialist_agent_id": child["child_id"],
        }, update, session=session)
        if changed.modified_count != 1:
            return
        await self._execution_run_events.insert_one({
            "event_id": str(uuid4()), "organization_id": child["organization_id"],
            "project_id": child["project_id"], "task_id": child["parent_task_id"],
            "run_id": run_id, "actor_id": actor_id,
            "type": "execution.specialist.cancelled" if terminal
            else "execution.specialist.cancel.requested",
            "version": run["version"] + 1,
            "specialist_agent_id": child["child_id"],
            "reason": reason, "occurred_at": now,
        }, session=session)

    async def revoke_consent(
        self, *, organization_id: str, project_id: str, task_id: str,
        consent_id: str, owner_issuer: str, owner_subject: str,
        audit_event: dict[str, Any],
    ) -> dict[str, Any]:
        """Revoke a consent and fence queued/running children in one transaction."""
        organization_id = _identifier(organization_id, "organization_id")
        project_id = _identifier(project_id, "project_id")
        task_id = _identifier(task_id, "task_id")
        consent_id = _identifier(consent_id, "consent_id")
        identity_owner_key(owner_issuer, owner_subject)
        now = datetime.now(timezone.utc)
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            project = await self._projects.find_one({
                "organization_id": organization_id, "project_id": project_id,
            }, session=session)
            if (project is None or project.get("owner_issuer") != owner_issuer
                    or project.get("owner_subject") != owner_subject):
                raise SpecialistAgentError("only the current project owner may revoke specialist consent")
            consent = await self._consents.find_one_and_update({
                "_id": consent_id, "organization_id": organization_id,
                "project_id": project_id, "task_id": task_id,
                "owner_issuer": owner_issuer, "owner_subject": owner_subject,
                "status": "active",
            }, {"$set": {"status": "revoked", "revoked_at": now}},
                return_document=ReturnDocument.AFTER, session=session)
            if consent is None:
                raise SpecialistAgentError("active specialist consent was not found")
            queued = await self._agents.find({
                "organization_id": organization_id, "project_id": project_id,
                "parent_task_id": task_id, "consent_id": consent_id,
                "status": "queued",
            }, session=session).to_list(length=8)
            for child in queued:
                cancelled = await self._agents.find_one_and_update({
                    "_id": child["_id"], "version": child["version"], "status": "queued",
                }, {"$set": {"status": "cancelled", "updated_at": now},
                    "$inc": {"version": 1}}, return_document=ReturnDocument.AFTER, session=session)
                if cancelled is not None:
                    await self._events.insert_one({
                        "organization_id": organization_id, "project_id": project_id,
                        "task_id": task_id, "child_id": child["child_id"],
                        "version": cancelled["version"], "event": "specialist.cancelled",
                        "reason": "consent_revoked", "occurred_at": now,
                    }, session=session)
                    await self._request_bound_run_cancel(
                        child, actor_id=identity_owner_key(owner_issuer, owner_subject),
                        reason="consent_revoked", now=now, session=session,
                    )
            running = await self._agents.find({
                "organization_id": organization_id, "project_id": project_id,
                "parent_task_id": task_id, "consent_id": consent_id,
                "status": "running", "cancel_requested": {"$ne": True},
            }, session=session).to_list(length=8)
            for child in running:
                flagged = await self._agents.find_one_and_update({
                    "_id": child["_id"], "version": child["version"],
                    "status": "running", "cancel_requested": {"$ne": True},
                }, {"$set": {"cancel_requested": True, "updated_at": now},
                    "$inc": {"version": 1}}, return_document=ReturnDocument.AFTER, session=session)
                if flagged is not None:
                    await self._events.insert_one({
                        "organization_id": organization_id, "project_id": project_id,
                        "task_id": task_id, "child_id": child["child_id"],
                        "version": flagged["version"], "event": "specialist.cancel.requested",
                        "reason": "consent_revoked", "occurred_at": now,
                    }, session=session)
                    await self._request_bound_run_cancel(
                        child, actor_id=identity_owner_key(owner_issuer, owner_subject),
                        reason="consent_revoked", now=now, session=session,
                    )
            event = dict(audit_event)
            event["metadata"] = {
                **dict(event.get("metadata") or {}),
                "consent_id": consent_id, "cancelled_queued": len(queued),
                "cancel_requested_running": len(running),
            }
            await self._audit.append(**event, session=session)
        return consent

    async def spawn(
        self, *, organization_id: str, project_id: str, task_id: str,
        consent_id: str, owner_issuer: str, owner_subject: str,
        role: str, goal: str, snapshot_id: str, snapshot_sha256: str,
        index_revision: int, index_revision_id: str, model_id: str = "default",
        cloud_model_consent: bool = False, local_model_storage_consent: bool = False,
        audit_event: dict[str, Any],
    ) -> dict[str, Any]:
        """Consume owner consent and create a server-identified, least-privilege child."""
        organization_id = _identifier(organization_id, "organization_id")
        project_id = _identifier(project_id, "project_id")
        task_id = _identifier(task_id, "task_id")
        consent_id = _identifier(consent_id, "consent_id")
        if role not in specialist_roles():
            raise ValueError("specialist role is unsupported")
        _validate_snapshot_binding(
            snapshot_id=snapshot_id, snapshot_sha256=snapshot_sha256,
            index_revision=index_revision, index_revision_id=index_revision_id,
        )
        if not isinstance(goal, str) or not goal.strip() or len(goal) > 2_000:
            raise ValueError("specialist goal must contain 1 to 2,000 characters")
        if not isinstance(model_id, str) or not _ID.fullmatch(model_id):
            raise ValueError("specialist model selection is invalid")
        if not isinstance(cloud_model_consent, bool):
            raise TypeError("cloud model context consent must be boolean")
        if not isinstance(local_model_storage_consent, bool):
            raise TypeError("local model proposal storage consent must be boolean")
        owner_id = identity_owner_key(owner_issuer, owner_subject)
        now = datetime.now(timezone.utc)
        child_id = uuid4().hex
        child_subject = f"nexus-specialist:{child_id}"
        capabilities = specialist_capabilities(role)
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            parent = await self._tasks.find_one({
                "_id": task_id, "organization_id": organization_id,
                "project_id": project_id, "owner_id": owner_id,
                "status": {"$in": list(_ACTIVE_PARENT_STATUSES)},
            }, session=session)
            consent = await self._consents.find_one({
                "_id": consent_id, "organization_id": organization_id,
                "project_id": project_id, "task_id": task_id,
                "owner_issuer": owner_issuer, "owner_subject": owner_subject,
                "status": "active", "expires_at": {"$gt": now},
                "roles": role, "$expr": {"$lt": ["$children_spawned", "$child_limit"]},
            }, session=session)
            if parent is None or consent is None:
                raise SpecialistAgentError("active owner consent for this parent task and role is required")
            if parent.get("specialist_children_spawned") is None:
                existing_children = await self._agents.count_documents({
                    "organization_id": organization_id, "project_id": project_id,
                    "parent_task_id": task_id,
                }, session=session)
                if existing_children > 8:
                    raise SpecialistAgentError("parent task specialist child budget is already exceeded")
                await self._tasks.update_one({
                    "_id": task_id, "organization_id": organization_id,
                    "project_id": project_id, "owner_id": owner_id,
                    "specialist_children_spawned": {"$exists": False},
                }, {"$set": {"specialist_children_spawned": existing_children}}, session=session)
            budget = await self._tasks.update_one({
                "_id": task_id, "organization_id": organization_id,
                "project_id": project_id, "owner_id": owner_id,
                "status": {"$in": list(_ACTIVE_PARENT_STATUSES)},
                "specialist_children_spawned": {"$lt": 8},
            }, {"$inc": {"specialist_children_spawned": 1}}, session=session)
            if budget.modified_count != 1:
                raise SpecialistAgentError("parent task has reached its eight-child specialist budget")
            snapshot = await self._snapshots.find_one({
                "_id": snapshot_id, "organization_id": organization_id,
                "project_id": project_id, "task_id": task_id,
                "state": "available", "sha256": snapshot_sha256,
                "expires_at": {"$gt": now},
            }, session=session)
            latest_snapshot = await self._snapshots.find_one({
                "organization_id": organization_id, "project_id": project_id,
                "state": "available", "expires_at": {"$gt": now},
            }, sort=[("created_at", -1)], session=session)
            index = await self._index_state.find_one({
                "organization_id": organization_id, "project_id": project_id,
                "revision": index_revision, "revision_id": index_revision_id,
                "snapshot_id": snapshot_id, "snapshot_sha256": snapshot_sha256,
                "expires_at": {"$gt": now},
            }, session=session)
            if snapshot is None or latest_snapshot is None or latest_snapshot.get("_id") != snapshot_id or index is None:
                raise SpecialistAgentError(
                    "a current, unexpired repository index and immutable task snapshot are required"
                )
            consumed = await self._consents.update_one({
                "_id": consent_id, "status": "active", "expires_at": {"$gt": now},
                "$expr": {"$lt": ["$children_spawned", "$child_limit"]},
            }, {"$inc": {"children_spawned": 1}}, session=session)
            if not consumed.modified_count:
                raise SpecialistAgentError("specialist consent was concurrently exhausted or revoked")
            child = {
                "_id": child_id, "child_id": child_id,
                "child_issuer": owner_issuer, "child_subject": child_subject,
                "organization_id": organization_id, "project_id": project_id,
                "parent_task_id": task_id, "consent_id": consent_id,
                "owner_issuer": owner_issuer, "owner_subject": owner_subject,
                "role": role, "capabilities": sorted(capabilities),
                "goal": redact_secrets(goal), "model_id": model_id,
                "cloud_model_consent": cloud_model_consent,
                "local_model_storage_consent": local_model_storage_consent,
                "snapshot_id": snapshot_id, "snapshot_sha256": snapshot_sha256,
                "index_revision": index_revision, "index_revision_id": index_revision_id,
                "status": "queued", "version": 0, "attempt": 0, "max_attempts": 3,
                "checkpoint": None, "checkpoint_sha256": None,
                "worker_id": None, "lease_token": None, "lease_expires_at": None,
                "artifact_refs": [], "output_summary": None,
                "created_at": now, "updated_at": now,
            }
            await self._agents.insert_one(child, session=session)
            await self._events.insert_one({
                "organization_id": organization_id, "project_id": project_id,
                "task_id": task_id, "child_id": child_id, "version": 0,
                "event": "specialist.spawned", "role": role,
                "capabilities": sorted(capabilities), "occurred_at": now,
            }, session=session)
            event = dict(audit_event)
            event["metadata"] = {
                **dict(event.get("metadata") or {}),
                "child_id": child_id, "role": role, "capabilities": sorted(capabilities),
                "model_id": model_id,
                "cloud_model_consent": cloud_model_consent,
                "local_model_storage_consent": local_model_storage_consent,
                "snapshot_id": snapshot_id, "snapshot_sha256": snapshot_sha256,
                "index_revision": index_revision, "index_revision_id": index_revision_id,
            }
            await self._audit.append(**event, session=session)
        return child

    async def bind_approved_execution_run(
        self, *, organization_id: str, project_id: str, task_id: str, child_id: str,
        execution_run_id: str, owner_issuer: str, owner_subject: str,
        audit_event: dict[str, Any],
    ) -> dict[str, Any]:
        """Bind only a pre-existing owner-approved plan-step run to a test engineer.

        Binding is transactional correlation; it never creates, approves, or
        dispatches a run. The generic worker excludes all bound runs.
        """
        if self._execution_runs is None or self._execution_run_events is None:
            raise SpecialistAgentError("specialist execution-run binding is not configured")
        organization_id = _identifier(organization_id, "organization_id")
        project_id = _identifier(project_id, "project_id")
        task_id = _identifier(task_id, "task_id")
        child_id = _identifier(child_id, "child_id")
        execution_run_id = _identifier(execution_run_id, "execution_run_id")
        owner_id = identity_owner_key(owner_issuer, owner_subject)
        if not isinstance(audit_event, dict):
            raise TypeError("a durable audit event is required")
        now = datetime.now(timezone.utc)
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            child = await self._agents.find_one({
                "organization_id": organization_id, "project_id": project_id,
                "parent_task_id": task_id, "child_id": child_id,
            }, session=session)
            if child is None:
                raise SpecialistAgentError("specialist child does not exist in this project")
            if child.get("role") != "test_engineer" or "execution.run" not in child.get("capabilities", []):
                raise SpecialistAgentError("only a test-engineer child with execution capability can bind a run")
            if (
                child.get("owner_issuer") != owner_issuer
                or child.get("owner_subject") != owner_subject
                or child.get("status") != "queued"
            ):
                raise SpecialistAgentError("specialist child is not eligible for owner execution binding")
            consent = await self._consents.find_one({
                "_id": child.get("consent_id"),
                "organization_id": organization_id, "project_id": project_id,
                "task_id": task_id, "owner_issuer": owner_issuer,
                "owner_subject": owner_subject, "status": "active",
                "expires_at": {"$gt": now}, "roles": "test_engineer",
            }, session=session)
            if consent is None:
                raise SpecialistAgentError("active owner consent for test-engineer execution binding is required")
            run = await self._execution_runs.find_one({
                "_id": execution_run_id, "organization_id": organization_id,
                "project_id": project_id,
            }, session=session)
            if run is None:
                raise SpecialistAgentError("approved execution run was not found in this project")
            if (
                child.get("execution_run_id") == execution_run_id
                and run.get("specialist_agent_id") == child_id
            ):
                event = dict(audit_event)
                event["metadata"] = {
                    **dict(event.get("metadata") or {}),
                    "child_id": child_id, "execution_run_id": execution_run_id,
                    "parent_task_id": task_id, "idempotent_retry": True,
                }
                await self._audit.append(**event, session=session)
                return child
            if child.get("execution_run_id") is not None or run.get("specialist_agent_id") is not None:
                raise SpecialistAgentError("specialist child or execution run is already bound")
            if (
                run.get("status") != "queued"
                or run.get("task_id") != child.get("parent_task_id")
                or run.get("specialist_agent_id") is not None
                or run.get("snapshot_id") != child.get("snapshot_id")
                or run.get("snapshot_sha256") != child.get("snapshot_sha256")
                or not isinstance(run.get("plan_step_id"), str)
                or not run.get("plan_step_id")
                or run.get("requester_issuer") != owner_issuer
                or run.get("requester_subject") != owner_subject
            ):
                raise SpecialistAgentError(
                    "run must be an unbound, queued, owner-requested plan-step execution for this pinned task snapshot"
                )
            parent = await self._tasks.find_one({
                "_id": child["parent_task_id"], "organization_id": organization_id,
                "project_id": project_id, "owner_id": owner_id,
                "status": {"$in": list(_ACTIVE_PARENT_STATUSES)},
            }, session=session)
            project = await self._projects.find_one({
                "organization_id": organization_id, "project_id": project_id,
            }, session=session)
            try:
                project_owner = identity_owner_key(project["owner_issuer"], project["owner_subject"])
            except (KeyError, TypeError, ValueError):
                project_owner = None
            if parent is None or project_owner != owner_id or parent.get("owner_id") != owner_id:
                raise SpecialistAgentError("current project owner and active parent task authorization are required")
            child_update = await self._agents.update_one({
                "_id": child["_id"], "organization_id": organization_id,
                "project_id": project_id, "child_id": child_id,
                "status": "queued", "version": child["version"],
                "execution_run_id": {"$exists": False},
            }, {
                "$set": {
                    "execution_run_id": execution_run_id,
                    "execution_bound_at": now,
                    "execution_bound_by": owner_id,
                    "updated_at": now,
                },
                "$inc": {"version": 1},
            }, session=session)
            if child_update.modified_count != 1:
                raise SpecialistAgentError("specialist changed while binding the execution run")
            run_update = await self._execution_runs.update_one({
                "_id": execution_run_id, "organization_id": organization_id,
                "project_id": project_id, "task_id": child["parent_task_id"],
                "requester_issuer": owner_issuer, "requester_subject": owner_subject,
                "status": "queued", "version": run["version"],
                "specialist_agent_id": {"$exists": False},
                "snapshot_id": child["snapshot_id"],
                "snapshot_sha256": child["snapshot_sha256"],
                "plan_step_id": run["plan_step_id"],
            }, {
                "$set": {
                    "specialist_agent_id": child_id,
                    "specialist_role": child["role"],
                    "specialist_capabilities": list(child["capabilities"]),
                    "specialist_bound_at": now,
                },
                "$inc": {"version": 1},
            }, session=session)
            if run_update.modified_count != 1:
                raise SpecialistAgentError("execution run changed or was bound concurrently")
            await self._events.insert_one({
                "organization_id": organization_id, "project_id": project_id,
                "task_id": child["parent_task_id"], "child_id": child_id,
                "version": child["version"] + 1,
                "event": "specialist.execution_bound",
                "execution_run_id": execution_run_id, "occurred_at": now,
            }, session=session)
            await self._execution_run_events.insert_one({
                "event_id": str(uuid4()), "organization_id": organization_id,
                "project_id": project_id, "task_id": child["parent_task_id"],
                "run_id": execution_run_id, "actor_id": owner_id,
                "type": "execution.specialist.bound", "version": run["version"] + 1,
                "specialist_agent_id": child_id, "specialist_role": child["role"],
                "occurred_at": now,
            }, session=session)
            event = dict(audit_event)
            event["metadata"] = {
                **dict(event.get("metadata") or {}),
                "child_id": child_id, "execution_run_id": execution_run_id,
                "parent_task_id": child["parent_task_id"],
                "specialist_role": child["role"], "plan_step_id": run["plan_step_id"],
            }
            await self._audit.append(**event, session=session)
            child["execution_run_id"] = execution_run_id
            child["version"] += 1
            return child

    async def claim_next(
        self, *, worker_id: str, lease_seconds: int = 60,
        allowed_roles: tuple[str, ...] | None = None,
        require_pinned_context: bool = False,
        require_execution_binding: bool = False,
    ) -> dict[str, Any] | None:
        """Lease one queued or abandoned child; each claim rotates its fencing token."""
        worker_id = _identifier(worker_id, "worker_id")
        if isinstance(lease_seconds, bool) or not 5 <= lease_seconds <= 600:
            raise ValueError("lease_seconds must be between five and 600")
        if allowed_roles is not None and (
            not isinstance(allowed_roles, tuple) or not allowed_roles
            or len(set(allowed_roles)) != len(allowed_roles)
            or set(allowed_roles) - set(specialist_roles())
        ):
            raise ValueError("specialist worker role filter is invalid")
        if not isinstance(require_pinned_context, bool):
            raise TypeError("require_pinned_context must be boolean")
        if not isinstance(require_execution_binding, bool):
            raise TypeError("require_execution_binding must be boolean")
        now = datetime.now(timezone.utc)
        # Exhausted children become terminal instead of remaining stranded with an
        # expired lease forever. The version predicate fences concurrent recovery.
        exhausted_query: dict[str, Any] = {
            "status": "running", "lease_expires_at": {"$lte": now},
            "attempt": {"$gte": 3},
        }
        if allowed_roles is not None:
            exhausted_query["role"] = {"$in": list(allowed_roles)}
        if require_pinned_context:
            exhausted_query.update({
                "snapshot_id": {"$exists": True}, "snapshot_sha256": {"$exists": True},
                "index_revision": {"$exists": True}, "index_revision_id": {"$exists": True},
                "model_id": {"$exists": True}, "cloud_model_consent": {"$exists": True},
            })
        if require_execution_binding:
            exhausted_query["execution_run_id"] = {"$type": "string"}
        exhausted = await self._agents.find(exhausted_query).limit(50).to_list(length=50)
        for row in exhausted:
            async with self._client.start_session() as session, await session.start_transaction():
                await fence_project_write(
                    self._projects, organization_id=row["organization_id"],
                    project_id=row["project_id"], session=session,
                )
                failed = await self._agents.find_one_and_update({
                    "_id": row["_id"], "version": row["version"],
                    "status": "running", "lease_expires_at": {"$lte": now},
                    "attempt": {"$gte": 3},
                }, {"$set": {
                    "status": "failed", "worker_id": None, "lease_token": None,
                    "lease_expires_at": None,
                    "output_summary": "Specialist lease expired after the retry limit.",
                    "updated_at": now,
                }, "$inc": {"version": 1}}, return_document=ReturnDocument.AFTER, session=session)
                if failed is not None:
                    await self._events.insert_one({
                        "organization_id": failed["organization_id"],
                        "project_id": failed["project_id"],
                        "task_id": failed["parent_task_id"], "child_id": failed["child_id"],
                        "version": failed["version"], "event": "specialist.failed",
                        "reason": "lease_retry_limit", "occurred_at": now,
                    }, session=session)
                    await self._request_bound_run_cancel(
                        row, actor_id=worker_id, reason="specialist_lease_retry_limit",
                        now=now, session=session,
                    )
        candidate_query: dict[str, Any] = {
            "$or": [
                {"status": "queued"},
                {"status": "running", "lease_expires_at": {"$lte": now}},
            ],
            "attempt": {"$lt": 3},
        }
        if allowed_roles is not None:
            candidate_query["role"] = {"$in": list(allowed_roles)}
        if require_pinned_context:
            candidate_query.update({
                "snapshot_id": {"$exists": True}, "snapshot_sha256": {"$exists": True},
                "index_revision": {"$exists": True}, "index_revision_id": {"$exists": True},
                "model_id": {"$exists": True}, "cloud_model_consent": {"$exists": True},
            })
        if require_execution_binding:
            candidate_query["execution_run_id"] = {"$type": "string"}
        candidates = await self._agents.find(candidate_query).sort("created_at", 1).limit(50).to_list(length=50)
        for candidate in candidates:
            async with self._client.start_session() as session, await session.start_transaction():
                await fence_project_write(
                    self._projects, organization_id=candidate["organization_id"],
                    project_id=candidate["project_id"], session=session,
                )
                parent = await self._tasks.find_one({
                    "_id": candidate["parent_task_id"],
                    "organization_id": candidate["organization_id"],
                    "project_id": candidate["project_id"],
                    "status": {"$in": list(_ACTIVE_PARENT_STATUSES)},
                }, session=session)
                consent = await self._consents.find_one({
                    "_id": candidate["consent_id"],
                    "organization_id": candidate["organization_id"],
                    "project_id": candidate["project_id"],
                    "task_id": candidate["parent_task_id"],
                    "status": "active", "expires_at": {"$gt": now},
                    "roles": candidate["role"],
                }, session=session)
                project = await self._projects.find_one({
                    "organization_id": candidate["organization_id"],
                    "project_id": candidate["project_id"],
                }, session=session)
                owner_matches = False
                if project is not None and consent is not None:
                    try:
                        consent_owner = identity_owner_key(
                            consent["owner_issuer"], consent["owner_subject"],
                        )
                        owner_matches = (
                            identity_owner_key(
                                project["owner_issuer"], project["owner_subject"],
                            ) == consent_owner
                            and parent is not None and parent.get("owner_id") == consent_owner
                        )
                    except (KeyError, TypeError, ValueError):
                        owner_matches = False
                if parent is None or consent is None or not owner_matches or candidate.get("cancel_requested"):
                    cancelled = await self._agents.find_one_and_update({
                        "_id": candidate["_id"], "version": candidate["version"],
                        "status": candidate["status"],
                    }, {"$set": {
                        "status": "cancelled", "worker_id": None,
                        "lease_token": None, "lease_expires_at": None,
                        "updated_at": now,
                    }, "$inc": {"version": 1}}, return_document=ReturnDocument.AFTER, session=session)
                    if cancelled is not None:
                        await self._events.insert_one({
                            "organization_id": cancelled["organization_id"],
                            "project_id": cancelled["project_id"],
                            "task_id": cancelled["parent_task_id"],
                            "child_id": cancelled["child_id"],
                            "version": cancelled["version"],
                            "event": "specialist.cancelled",
                            "reason": "parent_or_consent_inactive",
                            "occurred_at": now,
                        }, session=session)
                        await self._request_bound_run_cancel(
                            candidate, actor_id=worker_id,
                            reason="parent_or_consent_inactive", now=now, session=session,
                        )
                    continue
                if require_execution_binding:
                    if self._execution_runs is None:
                        raise SpecialistAgentError("execution-run collection is not configured for bound specialist dispatch")
                    bound_run = await self._execution_runs.find_one({
                        "_id": candidate["execution_run_id"],
                        "organization_id": candidate["organization_id"],
                        "project_id": candidate["project_id"],
                        "task_id": candidate["parent_task_id"],
                        "specialist_agent_id": candidate["child_id"],
                    }, session=session)
                    if bound_run is None:
                        cancelled = await self._agents.find_one_and_update({
                            "_id": candidate["_id"], "version": candidate["version"],
                            "status": candidate["status"],
                        }, {"$set": {
                            "status": "cancelled", "worker_id": None,
                            "lease_token": None, "lease_expires_at": None,
                            "output_summary": "The bound approved execution run is missing.",
                            "updated_at": now,
                        }, "$inc": {"version": 1}}, return_document=ReturnDocument.AFTER, session=session)
                        if cancelled is not None:
                            await self._events.insert_one({
                                "organization_id": candidate["organization_id"],
                                "project_id": candidate["project_id"],
                                "task_id": candidate["parent_task_id"],
                                "child_id": candidate["child_id"],
                                "version": cancelled["version"],
                                "event": "specialist.cancelled",
                                "reason": "bound_execution_missing", "occurred_at": now,
                            }, session=session)
                        continue
                    run_status = bound_run.get("status")
                    if run_status == "queued":
                        available_at = bound_run.get("available_at")
                        if isinstance(available_at, datetime) and available_at.tzinfo is None:
                            available_at = available_at.replace(tzinfo=timezone.utc)
                        gate = bound_run.get("dispatch_gate") or {}
                        if "dispatch_gate" in bound_run and gate.get("state") != "ready":
                            continue
                        if not isinstance(available_at, datetime) or available_at > now:
                            continue
                        if bound_run.get("cancel_requested") is True:
                            await self._request_bound_run_cancel(
                                candidate, actor_id=worker_id,
                                reason="execution_cancel_requested", now=now, session=session,
                            )
                            continue
                    elif run_status in {"leased", "running", "collecting"}:
                        run_lease_expiry = bound_run.get("lease_expires_at")
                        if isinstance(run_lease_expiry, datetime) and run_lease_expiry.tzinfo is None:
                            run_lease_expiry = run_lease_expiry.replace(tzinfo=timezone.utc)
                        if isinstance(run_lease_expiry, datetime) and run_lease_expiry > now:
                            continue
                    elif run_status in {"completed", "failed", "cancelled", "expired"}:
                        child_outcome = (
                            "completed" if run_status == "completed"
                            else "cancelled" if run_status == "cancelled"
                            else "failed"
                        )
                        reconciled = await self._agents.find_one_and_update({
                            "_id": candidate["_id"], "version": candidate["version"],
                            "status": candidate["status"],
                        }, {"$set": {
                            "status": child_outcome,
                            "output_summary": f"Reconciled terminal approved execution run: {run_status}.",
                            "worker_id": None, "lease_token": None, "lease_expires_at": None,
                            "updated_at": now,
                        }, "$inc": {"version": 1}}, return_document=ReturnDocument.AFTER, session=session)
                        if reconciled is not None:
                            await self._events.insert_one({
                                "organization_id": candidate["organization_id"],
                                "project_id": candidate["project_id"],
                                "task_id": candidate["parent_task_id"],
                                "child_id": candidate["child_id"],
                                "version": reconciled["version"],
                                "event": f"specialist.{child_outcome}",
                                "reason": "bound_execution_terminal_reconciled",
                                "occurred_at": now,
                            }, session=session)
                        continue
                    else:
                        continue
                claimed = await self._agents.find_one_and_update({
                    "_id": candidate["_id"], "version": candidate["version"],
                    "$or": [
                        {"status": "queued"},
                        {"status": "running", "lease_expires_at": {"$lte": now}},
                    ],
                    "attempt": {"$lt": 3},
                }, {"$set": {
                    "status": "running", "worker_id": worker_id,
                    "lease_token": uuid4().hex,
                    "lease_expires_at": now + timedelta(seconds=lease_seconds),
                    "updated_at": now,
                }, "$inc": {"attempt": 1, "version": 1}},
                    return_document=ReturnDocument.AFTER, session=session)
                if claimed is None:
                    continue
                await self._events.insert_one({
                    "organization_id": claimed["organization_id"],
                    "project_id": claimed["project_id"], "task_id": claimed["parent_task_id"],
                    "child_id": claimed["child_id"], "version": claimed["version"],
                    "event": "specialist.lease.claimed", "worker_id": worker_id,
                    "attempt": claimed["attempt"], "occurred_at": now,
                }, session=session)
            return claimed
        return None

    async def _authorization_active(self, child: dict[str, Any], session: Any, now: datetime) -> bool:
        """Revalidate parent task, unexpired consent and current project-owner identity."""
        parent = await self._tasks.find_one({
            "_id": child["parent_task_id"],
            "organization_id": child["organization_id"],
            "project_id": child["project_id"],
            "status": {"$in": list(_ACTIVE_PARENT_STATUSES)},
        }, session=session)
        consent = await self._consents.find_one({
            "_id": child["consent_id"],
            "organization_id": child["organization_id"],
            "project_id": child["project_id"],
            "task_id": child["parent_task_id"],
            "owner_issuer": child["owner_issuer"],
            "owner_subject": child["owner_subject"],
            "status": "active",
            "expires_at": {"$gt": now},
            "roles": child["role"],
        }, session=session)
        project = await self._projects.find_one({
            "organization_id": child["organization_id"],
            "project_id": child["project_id"],
        }, session=session)
        if parent is None or consent is None or project is None:
            return False
        try:
            consent_owner = identity_owner_key(
                consent["owner_issuer"], consent["owner_subject"],
            )
            current_owner = identity_owner_key(
                project["owner_issuer"], project["owner_subject"],
            )
        except (KeyError, TypeError, ValueError):
            return False
        return consent_owner == current_owner == parent.get("owner_id")

    async def heartbeat(
        self, *, organization_id: str, child_id: str, worker_id: str,
        lease_token: str, expected_version: int, lease_seconds: int = 60,
    ) -> dict[str, Any]:
        """Renew a live child lease without changing its fencing token."""
        if isinstance(lease_seconds, bool) or not 5 <= lease_seconds <= 600:
            raise ValueError("lease_seconds must be between five and 600")
        now = datetime.now(timezone.utc)
        async with self._client.start_session() as session, await session.start_transaction():
            current = await self._agents.find_one({
                "child_id": child_id, "organization_id": organization_id,
                "worker_id": worker_id, "lease_token": lease_token,
                "status": "running",
                "cancel_requested": {"$ne": True},
                "lease_expires_at": {"$gt": now}, "version": expected_version,
            }, session=session)
            if current is None:
                raise SpecialistAgentError("specialist lease expired or was superseded")
            if not await self._authorization_active(current, session, now):
                raise SpecialistAgentError("parent task or current-owner consent is no longer active")
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=current["project_id"], session=session,
            )
            updated = await self._agents.find_one_and_update({
                "_id": current["_id"], "version": expected_version,
                "lease_token": lease_token, "status": "running",
                "cancel_requested": {"$ne": True},
                "lease_expires_at": {"$gt": now},
            }, {"$set": {
                "lease_expires_at": now + timedelta(seconds=lease_seconds),
                "updated_at": now,
            }, "$inc": {"version": 1}}, return_document=ReturnDocument.AFTER, session=session)
            if updated is None:
                raise SpecialistAgentError("specialist heartbeat lost its lease race")
            await self._events.insert_one({
                "organization_id": organization_id, "project_id": current["project_id"],
                "task_id": current["parent_task_id"], "child_id": child_id,
                "version": updated["version"], "event": "specialist.lease.renewed",
                "occurred_at": now,
            }, session=session)
        return updated

    async def save_checkpoint(
        self, *, organization_id: str, child_id: str, worker_id: str,
        lease_token: str, expected_version: int, checkpoint: dict[str, Any],
    ) -> dict[str, Any]:
        """Persist a lease-fenced checkpoint and content digest."""
        checkpoint, digest = _canonical_checkpoint(checkpoint)
        now = datetime.now(timezone.utc)
        async with self._client.start_session() as session, await session.start_transaction():
            current = await self._agents.find_one({
                "child_id": child_id, "organization_id": organization_id,
                "worker_id": worker_id, "lease_token": lease_token,
                "status": "running", "cancel_requested": {"$ne": True},
                "lease_expires_at": {"$gt": now}, "version": expected_version,
            }, session=session)
            if current is None:
                raise SpecialistAgentError("specialist lease expired or was superseded")
            if not await self._authorization_active(current, session, now):
                raise SpecialistAgentError("parent task or current-owner consent is no longer active")
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=current["project_id"], session=session,
            )
            updated = await self._agents.find_one_and_update({
                "_id": current["_id"], "version": expected_version,
                "lease_token": lease_token, "status": "running",
                "cancel_requested": {"$ne": True}, "lease_expires_at": {"$gt": now},
            }, {"$set": {
                "checkpoint": checkpoint, "checkpoint_sha256": digest, "updated_at": now,
            }, "$inc": {"version": 1}}, return_document=ReturnDocument.AFTER, session=session)
            if updated is None:
                raise SpecialistAgentError("specialist checkpoint lost its lease race")
            await self._events.insert_one({
                "organization_id": organization_id, "project_id": current["project_id"],
                "task_id": current["parent_task_id"], "child_id": child_id,
                "version": updated["version"], "event": "specialist.checkpoint.saved",
                "checkpoint_sha256": digest, "occurred_at": now,
            }, session=session)
        return updated

    async def finish(
        self, *, organization_id: str, child_id: str, worker_id: str,
        lease_token: str, expected_version: int, outcome: str,
        output_summary: str, artifact_refs: tuple[str, ...] = (),
    ) -> dict[str, Any]:
        """Complete/fail a child only with its current lease and bounded provenance."""
        if outcome not in {"completed", "failed", "cancelled"}:
            raise ValueError("specialist outcome must be completed or failed")
        if not isinstance(output_summary, str) or not output_summary.strip() or len(output_summary) > 4_000:
            raise ValueError("specialist output summary is invalid")
        if not isinstance(artifact_refs, tuple) or len(artifact_refs) > _MAX_ARTIFACTS:
            raise ValueError("specialist artifact references exceed the limit")
        if any(not isinstance(item, str) or not _ID.fullmatch(item) for item in artifact_refs):
            raise ValueError("specialist artifact reference is invalid")
        now = datetime.now(timezone.utc)
        async with self._client.start_session() as session, await session.start_transaction():
            current = await self._agents.find_one({
                "child_id": child_id, "organization_id": organization_id,
                "worker_id": worker_id, "lease_token": lease_token,
                "status": "running", 
                "lease_expires_at": {"$gt": now}, "version": expected_version,
            }, session=session)
            if current is None:
                raise SpecialistAgentError("specialist lease expired or was superseded")
            if current.get("cancel_requested") is not True and not await self._authorization_active(current, session, now):
                raise SpecialistAgentError("parent task or current-owner consent is no longer active")
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=current["project_id"], session=session,
            )
            updated = await self._agents.find_one_and_update({
                "_id": current["_id"], "version": expected_version,
                "lease_token": lease_token, "status": "running",
                "cancel_requested": True if current.get("cancel_requested") is True else {"$ne": True}, "lease_expires_at": {"$gt": now},
            }, {"$set": {
                "status": outcome, "output_summary": redact_secrets(output_summary),
                "artifact_refs": list(dict.fromkeys(artifact_refs)),
                "worker_id": None, "lease_token": None, "lease_expires_at": None,
                "updated_at": now,
            }, "$inc": {"version": 1}}, return_document=ReturnDocument.AFTER, session=session)
            if updated is None:
                raise SpecialistAgentError("specialist completion lost its lease race")
            await self._events.insert_one({
                "organization_id": organization_id, "project_id": current["project_id"],
                "task_id": current["parent_task_id"], "child_id": child_id,
                "version": updated["version"], "event": f"specialist.{outcome}",
                "artifact_refs": updated["artifact_refs"], "occurred_at": now,
            }, session=session)
        return updated

    async def get(
        self, *, organization_id: str, project_id: str, child_id: str,
    ) -> dict[str, Any] | None:
        """Load one child by its tenant, project and server-generated identity."""
        return await self._agents.find_one({
            "organization_id": organization_id, "project_id": project_id,
            "child_id": child_id,
        })

    async def join(
        self, *, organization_id: str, project_id: str, task_id: str,
    ) -> list[dict[str, Any]]:
        """Return the parent's children in deterministic creation order for authorized routes."""
        rows = await self._agents.find({
            "organization_id": organization_id, "project_id": project_id,
            "parent_task_id": task_id,
        }).sort([("created_at", 1), ("child_id", 1)]).limit(8).to_list(length=8)
        for item in rows:
            consent = await self._consents.find_one({
                "_id": item.get("consent_id"),
                "organization_id": organization_id,
                "project_id": project_id,
                "task_id": task_id,
            }, {"status": 1})
            item["consent_status"] = consent.get("status") if consent else "unavailable"
            events = await self._events.find({
                "organization_id": organization_id,
                "project_id": project_id,
                "task_id": task_id,
                "child_id": item["child_id"],
            }, {
                "_id": 0, "event": 1, "reason": 1, "attempt": 1,
                "checkpoint_sha256": 1, "artifact_refs": 1, "occurred_at": 1,
            }).sort("occurred_at", -1).limit(40).to_list(length=40)
            item["events"] = list(reversed(events))
        return rows
