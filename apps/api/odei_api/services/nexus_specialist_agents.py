"""Durable, tenant-scoped NEXUS specialist child-agent records.

This store persists authorization provenance and lifecycle state. It deliberately
does not dispatch work: dispatch must consume the child grant and bind a separately
approved execution run in a subsequent integration.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Mapping
from uuid import uuid4

from odei_api.services.project_lifecycle import fence_project_write

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
_ROLES = frozenset({"investigator", "planner", "test_engineer", "reviewer"})
_ROLE_GRANTS = {
    "investigator": frozenset({"workspace.inspect", "workspace.read"}),
    "planner": frozenset({"task.plan"}),
    "test_engineer": frozenset({"workspace.inspect", "tests.run", "build.run", "lint.run"}),
    "reviewer": frozenset({"workspace.inspect", "workspace.read", "repository.review"}),
}
_STATES = frozenset({"queued", "running", "completed", "failed", "cancelled"})


class SpecialistAgentConflict(RuntimeError):
    """A child-agent state or ownership precondition changed."""


def _id(value: str, field: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError(f"{field} is invalid")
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


class MongoSpecialistAgentStore:
    """Mongo persistence for child agents, lifecycle events and project fencing."""

    def __init__(self, agents: Any, events: Any, client: Any, projects: Any, tasks: Any, audit_store: Any):
        if any(value is None for value in (client, projects, tasks, audit_store)):
            raise ValueError("transaction client, projects, parent tasks and audit store are required")
        self._agents, self._events = agents, events
        self._client, self._projects, self._tasks = client, projects, tasks
        self._audit_store = audit_store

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

    async def spawn(
        self, *, organization_id: str, project_id: str, parent_task_id: str,
        child_agent_id: str, role: str, capabilities: tuple[str, ...] | frozenset[str],
        actor_id: str, owner_consent: bool, audit_event: Mapping[str, Any],
    ) -> dict:
        organization_id = _id(organization_id, "organization_id")
        project_id = _id(project_id, "project_id")
        parent_task_id = _id(parent_task_id, "parent_task_id")
        child_agent_id = _id(child_agent_id, "child_agent_id")
        actor_id = _id(actor_id, "actor_id")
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
            "status": "queued", "version": 0,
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
                "autonomous_continuation_enabled": True,
                "autonomous_continuation_execution_consent": True,
            }, session=session)
            if parent is None:
                raise PermissionError(
                    "parent task must be owned by the requester and have explicit execution continuation consent"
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
