"""Tenant-, task- and parent-run-scoped durable MCP grants."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pymongo import ReturnDocument

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
_DIGEST = re.compile(r"^[a-f0-9]{64}$")


class ParentMcpGrantError(RuntimeError):
    """A parent-run MCP grant is absent, expired, revoked, or exhausted."""


def _identifier(value: str, field: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError(f"{field} is invalid")
    return value


def _identity(issuer: str, subject: str, *, issuer_field: str) -> None:
    if (
        not isinstance(issuer, str) or not issuer.startswith("https://")
        or len(issuer) > 512 or any(ord(ch) < 33 for ch in issuer)
        or not isinstance(subject, str) or not subject or len(subject) > 512
        or subject != subject.strip()
        or any(ord(ch) < 33 or ord(ch) == 127 for ch in subject)
    ):
        raise ValueError(f"{issuer_field} identity is invalid")


class MongoParentRunMcpGrantStore:
    """Mongo-backed parent-run grants, isolated from specialist-child grant indexes."""

    def __init__(self, collection: Any) -> None:
        if collection is None:
            raise ValueError("parent-run MCP grant collection is required")
        self._collection = collection

    async def initialize(self) -> None:
        await self._collection.create_index([("grant_id", 1)], unique=True)
        await self._collection.create_index([
            ("organization_id", 1), ("project_id", 1), ("parent_task_id", 1),
            ("parent_run_id", 1), ("status", 1), ("expires_at", 1),
        ])
        await self._collection.create_index([
            ("organization_id", 1), ("project_id", 1), ("parent_task_id", 1),
            ("parent_run_id", 1), ("actor_issuer", 1), ("actor_subject", 1),
            ("status", 1), ("expires_at", 1),
        ])
        await self._collection.create_index([("expires_at", 1)], expireAfterSeconds=0)
        await self._collection.create_index(
            [
                ("organization_id", 1), ("project_id", 1), ("parent_task_id", 1),
                ("parent_run_id", 1), ("server_id", 1), ("tool_name", 1),
            ],
            unique=True,
            partialFilterExpression={"status": "active"},
        )

    async def grant(
        self, *, organization_id: str, project_id: str, parent_task_id: str,
        parent_run_id: str, actor_issuer: str, actor_subject: str,
        server_id: str, tool_name: str, schema_sha256: str,
        granted_by_issuer: str, granted_by_subject: str,
        expires_at: datetime, max_calls: int = 100, session: Any | None = None,
    ) -> dict[str, Any]:
        for field, value in (
            ("organization_id", organization_id), ("project_id", project_id),
            ("parent_task_id", parent_task_id), ("parent_run_id", parent_run_id),
            ("server_id", server_id), ("tool_name", tool_name),
        ):
            _identifier(value, field)
        _identity(actor_issuer, actor_subject, issuer_field="actor")
        _identity(granted_by_issuer, granted_by_subject, issuer_field="grantor")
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
                "schema_sha256": schema_sha256, "max_calls": max_calls,
                "calls_used": 0, "granted_by_issuer": granted_by_issuer,
                "granted_by_subject": granted_by_subject, "created_at": now,
                "expires_at": expires_at, "revoked_at": None,
                "revoked_by_issuer": None, "revoked_by_subject": None,
            }},
            return_document=ReturnDocument.AFTER, session=session,
        )
        if existing is not None:
            return existing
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

    async def authorize(self, **binding: Any) -> bool:
        """Check the exact grant and remaining quota before exposing its tool schema."""
        record = await self._collection.find_one({
            **binding, "status": "active",
            "expires_at": {"$gt": datetime.now(timezone.utc)},
            "$expr": {"$lt": ["$calls_used", "$max_calls"]},
        }, {"_id": 1})
        return record is not None

    async def consume(self, **binding: Any) -> bool:
        """Atomically reserve one call; revocation, expiry and quota are rechecked."""
        record = await self._collection.find_one_and_update(
            {
                **binding, "status": "active",
                "expires_at": {"$gt": datetime.now(timezone.utc)},
                "$expr": {"$lt": ["$calls_used", "$max_calls"]},
            },
            {"$inc": {"calls_used": 1}},
            return_document=ReturnDocument.AFTER,
        )
        return record is not None

    async def list_active_for_run(
        self, *, organization_id: str, project_id: str,
        parent_task_id: str, parent_run_id: str,
        actor_issuer: str, actor_subject: str,
    ) -> list[dict[str, Any]]:
        """Return only this actor's non-expired, non-exhausted grant metadata for UI recovery."""
        for field, value in (
            ("organization_id", organization_id), ("project_id", project_id),
            ("parent_task_id", parent_task_id), ("parent_run_id", parent_run_id),
        ):
            _identifier(value, field)
        _identity(actor_issuer, actor_subject, issuer_field="actor")
        cursor = self._collection.find(
            {
                "organization_id": organization_id, "project_id": project_id,
                "parent_task_id": parent_task_id, "parent_run_id": parent_run_id,
                "actor_issuer": actor_issuer, "actor_subject": actor_subject,
                "status": "active", "expires_at": {"$gt": datetime.now(timezone.utc)},
                "$expr": {"$lt": ["$calls_used", "$max_calls"]},
            },
            {
                "_id": 0, "grant_id": 1, "server_id": 1, "tool_name": 1,
                "schema_sha256": 1, "expires_at": 1, "max_calls": 1,
                "calls_used": 1,
            },
        ).limit(128)
        return await cursor.to_list(length=128)

    async def revoke_all_for_run(
        self, *, organization_id: str, project_id: str,
        parent_task_id: str, parent_run_id: str,
        revoked_by_issuer: str, revoked_by_subject: str,
        session: Any | None = None,
    ) -> int:
        """Revoke every still-active grant when its prepared parent run is discarded."""
        for field, value in (
            ("organization_id", organization_id), ("project_id", project_id),
            ("parent_task_id", parent_task_id), ("parent_run_id", parent_run_id),
        ):
            _identifier(value, field)
        _identity(revoked_by_issuer, revoked_by_subject, issuer_field="revoker")
        result = await self._collection.update_many(
            {
                "organization_id": organization_id, "project_id": project_id,
                "parent_task_id": parent_task_id, "parent_run_id": parent_run_id,
                "status": "active",
            },
            {"$set": {
                "status": "revoked", "revoked_at": datetime.now(timezone.utc),
                "revoked_by_issuer": revoked_by_issuer,
                "revoked_by_subject": revoked_by_subject,
            }},
            session=session,
        )
        return int(result.modified_count)

    async def revoke(
        self, *, organization_id: str, project_id: str, parent_task_id: str,
        parent_run_id: str, grant_id: str, revoked_by_issuer: str,
        revoked_by_subject: str, session: Any | None = None,
    ) -> dict[str, Any]:
        for field, value in (
            ("organization_id", organization_id), ("project_id", project_id),
            ("parent_task_id", parent_task_id), ("parent_run_id", parent_run_id),
            ("grant_id", grant_id),
        ):
            _identifier(value, field)
        _identity(revoked_by_issuer, revoked_by_subject, issuer_field="revoker")
        record = await self._collection.find_one_and_update(
            {
                "organization_id": organization_id, "project_id": project_id,
                "parent_task_id": parent_task_id, "parent_run_id": parent_run_id,
                "grant_id": grant_id, "status": "active",
            },
            {"$set": {
                "status": "revoked", "revoked_at": datetime.now(timezone.utc),
                "revoked_by_issuer": revoked_by_issuer,
                "revoked_by_subject": revoked_by_subject,
            }},
            return_document=ReturnDocument.AFTER, session=session,
        )
        if record is None:
            raise ParentMcpGrantError("parent-run MCP grant is not active or does not match this run")
        return record
