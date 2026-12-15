"""Tenant-, project-, task- and child-scoped durable MCP tool grants.

A grant is bound to the exact child identity and approved tool-schema digest.
Authorization is checked immediately before each invocation so revocation and
expiry take effect without waiting for a worker restart.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pymongo import ReturnDocument

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
_DIGEST = re.compile(r"^[a-f0-9]{64}$")


class McpGrantError(RuntimeError):
    """An MCP grant was invalid, absent, expired, or revoked."""


def _identifier(value: str, field: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError(f"{field} is invalid")
    return value


def _identity(value: str, field: str) -> str:
    # OIDC sub values are opaque and may legitimately contain characters such as
    # "|" or "@"; validate bounds/control characters without imposing ID syntax.
    if (not isinstance(value, str) or not value or len(value) > 512
        or value != value.strip() or any(ord(ch) < 33 or ord(ch) == 127 for ch in value)):
        raise ValueError(f"{field} is invalid")
    return value


class MongoMcpGrantStore:
    """Mongo-backed append/revoke grant store with exact invocation binding."""

    def __init__(self, collection: Any) -> None:
        if collection is None:
            raise ValueError("MCP grant collection is required")
        self._collection = collection

    async def initialize(self) -> None:
        await self._collection.create_index([("grant_id", 1)], unique=True)
        await self._collection.create_index(
            [
                ("organization_id", 1), ("project_id", 1), ("parent_task_id", 1),
                ("child_id", 1), ("server_id", 1), ("tool_name", 1),
                ("status", 1), ("expires_at", 1),
            ]
        )
        await self._collection.create_index(
            [
                ("organization_id", 1), ("project_id", 1), ("child_id", 1),
                ("server_id", 1), ("tool_name", 1),
            ],
            unique=True,
            partialFilterExpression={"status": "active", "child_id": {"$exists": True}},
        )
        await self._collection.create_index(
            [
                ("organization_id", 1), ("project_id", 1), ("parent_task_id", 1),
                ("parent_run_id", 1), ("server_id", 1), ("tool_name", 1),
            ],
            unique=True,
            partialFilterExpression={"status": "active", "parent_run_id": {"$exists": True}},
        )

    async def grant(
        self, *, organization_id: str, project_id: str, parent_task_id: str,
        child_id: str, actor_issuer: str, actor_subject: str,
        server_id: str, tool_name: str, schema_sha256: str,
        granted_by_issuer: str, granted_by_subject: str,
        expires_at: datetime, max_calls: int = 100, session: Any | None = None,
    ) -> dict[str, Any]:
        for field, value in (
            ("organization_id", organization_id), ("project_id", project_id),
            ("parent_task_id", parent_task_id), ("child_id", child_id),
            ("server_id", server_id), ("tool_name", tool_name),
        ):
            _identifier(value, field)
        _identity(actor_subject, "actor_subject")
        _identity(granted_by_subject, "granted_by_subject")
        if (
            not isinstance(actor_issuer, str) or not actor_issuer.startswith("https://")
            or len(actor_issuer) > 512 or any(ord(ch) < 33 for ch in actor_issuer)
            or not isinstance(granted_by_issuer, str)
            or not granted_by_issuer.startswith("https://") or len(granted_by_issuer) > 512
            or any(ord(ch) < 33 for ch in granted_by_issuer)
        ):
            raise ValueError("MCP grant issuer is invalid")
        if not isinstance(schema_sha256, str) or not _DIGEST.fullmatch(schema_sha256):
            raise ValueError("MCP tool schema digest is invalid")
        if isinstance(max_calls, bool) or not isinstance(max_calls, int) or not 1 <= max_calls <= 10_000:
            raise ValueError("MCP grant call limit must be between 1 and 10000")
        if (
            not isinstance(expires_at, datetime) or expires_at.tzinfo is None
            or expires_at <= datetime.now(timezone.utc)
        ):
            raise ValueError("MCP grant expiry must be a future timezone-aware timestamp")
        now = datetime.now(timezone.utc)
        record = {
            "grant_id": uuid4().hex,
            "organization_id": organization_id,
            "project_id": project_id,
            "parent_task_id": parent_task_id,
            "child_id": child_id,
            "actor_issuer": actor_issuer,
            "actor_subject": actor_subject,
            "server_id": server_id,
            "tool_name": tool_name,
            "schema_sha256": schema_sha256,
            "max_calls": max_calls,
            "calls_used": 0,
            "granted_by_issuer": granted_by_issuer,
            "granted_by_subject": granted_by_subject,
            "status": "active",
            "created_at": now,
            "expires_at": expires_at,
            "revoked_at": None,
            "revoked_by_issuer": None,
            "revoked_by_subject": None,
        }
        # An explicit owner re-grant renews/rebinds the single active grant for
        # this child/server/tool. Revoked records remain immutable history.
        existing = await self._collection.find_one_and_update(
            {
                "organization_id": organization_id, "project_id": project_id,
                "child_id": child_id, "server_id": server_id,
                "tool_name": tool_name, "status": "active",
            },
            {"$set": {
                "parent_task_id": parent_task_id, "actor_issuer": actor_issuer,
                "actor_subject": actor_subject, "schema_sha256": schema_sha256,
                "max_calls": max_calls, "calls_used": 0,
                "granted_by_issuer": granted_by_issuer,
                "granted_by_subject": granted_by_subject,
                "created_at": now, "expires_at": expires_at,
                "revoked_at": None, "revoked_by_issuer": None,
                "revoked_by_subject": None,
            }},
            return_document=ReturnDocument.AFTER, session=session,
        )
        if existing is not None:
            return existing
        await self._collection.insert_one(record, session=session)
        return record

    async def grant_parent_run(
        self, *, organization_id: str, project_id: str, parent_task_id: str,
        parent_run_id: str, actor_issuer: str, actor_subject: str,
        server_id: str, tool_name: str, schema_sha256: str,
        granted_by_issuer: str, granted_by_subject: str,
        expires_at: datetime, max_calls: int = 100, session: Any | None = None,
    ) -> dict[str, Any]:
        """Create an owner-approved grant bound to one durable parent-agent run."""
        for field, value in (
            ("organization_id", organization_id), ("project_id", project_id),
            ("parent_task_id", parent_task_id), ("parent_run_id", parent_run_id),
            ("server_id", server_id), ("tool_name", tool_name),
        ):
            _identifier(value, field)
        _identity(actor_subject, "actor_subject")
        _identity(granted_by_subject, "granted_by_subject")
        for field, issuer in (("actor_issuer", actor_issuer), ("granted_by_issuer", granted_by_issuer)):
            if (
                not isinstance(issuer, str) or not issuer.startswith("https://")
                or len(issuer) > 512 or any(ord(ch) < 33 for ch in issuer)
            ):
                raise ValueError(f"{field} is invalid")
        if not isinstance(schema_sha256, str) or not _DIGEST.fullmatch(schema_sha256):
            raise ValueError("MCP tool schema digest is invalid")
        if isinstance(max_calls, bool) or not isinstance(max_calls, int) or not 1 <= max_calls <= 10_000:
            raise ValueError("MCP grant call limit must be between 1 and 10000")
        if (
            not isinstance(expires_at, datetime) or expires_at.tzinfo is None
            or expires_at <= datetime.now(timezone.utc)
        ):
            raise ValueError("MCP grant expiry must be a future timezone-aware timestamp")
        now = datetime.now(timezone.utc)
        binding = {
            "organization_id": organization_id, "project_id": project_id,
            "parent_task_id": parent_task_id, "parent_run_id": parent_run_id,
            "actor_issuer": actor_issuer, "actor_subject": actor_subject,
            "server_id": server_id, "tool_name": tool_name,
        }
        existing = await self._collection.find_one_and_update(
            {**binding, "status": "active"},
            {"$set": {
                "schema_sha256": schema_sha256,
                "max_calls": max_calls, "calls_used": 0,
                "granted_by_issuer": granted_by_issuer,
                "granted_by_subject": granted_by_subject,
                "created_at": now, "expires_at": expires_at,
                "revoked_at": None, "revoked_by_issuer": None,
                "revoked_by_subject": None,
            }},
            return_document=ReturnDocument.AFTER, session=session,
        )
        if existing is not None:
            return existing
        # A changed schema or actor is a new authorization record. Never mutate
        # an existing grant's scope to silently broaden a prior approval.
        record = {
            "grant_id": uuid4().hex, **binding,
            "schema_sha256": schema_sha256, "max_calls": max_calls,
            "calls_used": 0, "granted_by_issuer": granted_by_issuer,
            "granted_by_subject": granted_by_subject, "status": "active",
            "created_at": now, "expires_at": expires_at,
            "revoked_at": None, "revoked_by_issuer": None,
            "revoked_by_subject": None,
        }
        await self._collection.insert_one(record, session=session)
        return record

    async def authorize_parent_run(
        self, *, organization_id: str, project_id: str, parent_task_id: str,
        parent_run_id: str, actor_issuer: str, actor_subject: str,
        server_id: str, tool_name: str, schema_sha256: str,
    ) -> bool:
        """Revalidate a parent-run grant immediately before MCP dispatch."""
        record = await self._collection.find_one({
            "organization_id": organization_id, "project_id": project_id,
            "parent_task_id": parent_task_id, "parent_run_id": parent_run_id,
            "actor_issuer": actor_issuer, "actor_subject": actor_subject,
            "server_id": server_id, "tool_name": tool_name,
            "schema_sha256": schema_sha256, "status": "active",
            "expires_at": {"$gt": datetime.now(timezone.utc)},
            "$expr": {"$lt": ["$calls_used", "$max_calls"]},
        }, {"_id": 1})
        return record is not None

    async def consume_parent_run(
        self, *, organization_id: str, project_id: str, parent_task_id: str,
        parent_run_id: str, actor_issuer: str, actor_subject: str,
        server_id: str, tool_name: str, schema_sha256: str,
    ) -> bool:
        """Atomically reserve one invocation within a parent-run grant quota."""
        record = await self._collection.find_one_and_update(
            {
                "organization_id": organization_id, "project_id": project_id,
                "parent_task_id": parent_task_id, "parent_run_id": parent_run_id,
                "actor_issuer": actor_issuer, "actor_subject": actor_subject,
                "server_id": server_id, "tool_name": tool_name,
                "schema_sha256": schema_sha256, "status": "active",
                "expires_at": {"$gt": datetime.now(timezone.utc)},
                "$expr": {"$lt": ["$calls_used", "$max_calls"]},
            },
            {"$inc": {"calls_used": 1}},
            return_document=ReturnDocument.AFTER,
        )
        return record is not None

    async def revoke_parent_run(
        self, *, organization_id: str, project_id: str, parent_task_id: str,
        parent_run_id: str, grant_id: str, revoked_by_issuer: str,
        revoked_by_subject: str, session: Any | None = None,
    ) -> dict[str, Any]:
        """Revoke a parent-run grant without affecting sibling runs or children."""
        for field, value in (
            ("organization_id", organization_id), ("project_id", project_id),
            ("parent_task_id", parent_task_id), ("parent_run_id", parent_run_id),
            ("grant_id", grant_id),
        ):
            _identifier(value, field)
        _identity(revoked_by_subject, "revoked_by_subject")
        if (
            not isinstance(revoked_by_issuer, str)
            or not revoked_by_issuer.startswith("https://")
            or len(revoked_by_issuer) > 512
            or any(ord(ch) < 33 for ch in revoked_by_issuer)
        ):
            raise ValueError("MCP grant revoker issuer is invalid")
        now = datetime.now(timezone.utc)
        record = await self._collection.find_one_and_update(
            {
                "organization_id": organization_id, "project_id": project_id,
                "parent_task_id": parent_task_id, "parent_run_id": parent_run_id,
                "grant_id": grant_id, "status": "active",
            },
            {"$set": {
                "status": "revoked", "revoked_at": now,
                "revoked_by_issuer": revoked_by_issuer,
                "revoked_by_subject": revoked_by_subject,
            }},
            return_document=ReturnDocument.AFTER, session=session,
        )
        if record is None:
            raise McpGrantError("MCP parent-run grant is not active or does not match this run")
        return record

    async def revoke(
        self, *, organization_id: str, project_id: str, child_id: str,
        grant_id: str, revoked_by_issuer: str, revoked_by_subject: str,
        session: Any | None = None,
    ) -> dict[str, Any]:
        for field, value in (
            ("organization_id", organization_id), ("project_id", project_id),
            ("child_id", child_id), ("grant_id", grant_id),
        ):
            _identifier(value, field)
        _identity(revoked_by_subject, "revoked_by_subject")
        if not isinstance(revoked_by_issuer, str) or not revoked_by_issuer.startswith("https://"):
            raise ValueError("MCP grant revoker issuer is invalid")
        now = datetime.now(timezone.utc)
        record = await self._collection.find_one_and_update(
            {
                "organization_id": organization_id, "project_id": project_id,
                "child_id": child_id, "grant_id": grant_id, "status": "active",
            },
            {"$set": {
                "status": "revoked", "revoked_at": now,
                "revoked_by_issuer": revoked_by_issuer,
                "revoked_by_subject": revoked_by_subject,
            }},
            return_document=ReturnDocument.AFTER, session=session,
        )
        if record is None:
            raise McpGrantError("MCP grant is not active or does not belong to this child")
        return record

    async def authorize(
        self, *, organization_id: str, project_id: str, parent_task_id: str,
        child_id: str, actor_issuer: str, actor_subject: str,
        server_id: str, tool_name: str, schema_sha256: str,
    ) -> bool:
        """Re-check the full grant binding at dispatch time; fail closed on mismatch."""
        now = datetime.now(timezone.utc)
        record = await self._collection.find_one({
            "organization_id": organization_id,
            "project_id": project_id,
            "parent_task_id": parent_task_id,
            "child_id": child_id,
            "actor_issuer": actor_issuer,
            "actor_subject": actor_subject,
            "server_id": server_id,
            "tool_name": tool_name,
            "schema_sha256": schema_sha256,
            "status": "active",
            "expires_at": {"$gt": now},
        }, {"_id": 1})
        return record is not None

    async def consume(
        self, *, organization_id: str, project_id: str, parent_task_id: str,
        child_id: str, actor_issuer: str, actor_subject: str,
        server_id: str, tool_name: str, schema_sha256: str,
    ) -> bool:
        """Atomically reserve one invocation against the grant's lifetime quota."""
        now = datetime.now(timezone.utc)
        record = await self._collection.find_one_and_update(
            {
                "organization_id": organization_id,
                "project_id": project_id,
                "parent_task_id": parent_task_id,
                "child_id": child_id,
                "actor_issuer": actor_issuer,
                "actor_subject": actor_subject,
                "server_id": server_id,
                "tool_name": tool_name,
                "schema_sha256": schema_sha256,
                "status": "active",
                "expires_at": {"$gt": now},
                "$expr": {"$lt": ["$calls_used", "$max_calls"]},
            },
            {"$inc": {"calls_used": 1}},
            return_document=ReturnDocument.AFTER,
        )
        return record is not None
