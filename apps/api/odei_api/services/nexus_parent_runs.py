"""Durable parent-agent run identities used by owner-scoped MCP grants."""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from pymongo import ReturnDocument

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")


class ParentAgentRunError(RuntimeError):
    """A parent-agent run could not be created, found, or transitioned safely."""


def _validate_id(value: str, field: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError(f"{field} is invalid")
    return value


def _validate_identity(issuer: str, subject: str) -> None:
    if (
        not isinstance(issuer, str) or not issuer.startswith("https://")
        or len(issuer) > 512 or any(ord(ch) < 33 for ch in issuer)
        or not isinstance(subject, str) or not subject or len(subject) > 512
        or subject != subject.strip()
        or any(ord(ch) < 33 or ord(ch) == 127 for ch in subject)
    ):
        raise ValueError("parent-agent actor identity is invalid")


class MongoNexusParentRunStore:
    """Persist run identity and terminal state without storing prompts or model output."""

    _LEASE_DURATION = timedelta(minutes=15)
    _TERMINAL_RETENTION = timedelta(days=30)

    def __init__(self, collection: Any) -> None:
        if collection is None:
            raise ValueError("parent-agent run collection is required")
        self._collection = collection

    async def initialize(self) -> None:
        await self._collection.create_index([("run_id", 1)], unique=True)
        await self._collection.create_index([
            ("organization_id", 1), ("project_id", 1), ("task_id", 1),
            ("actor_issuer", 1), ("actor_subject", 1), ("created_at", -1),
        ])
        await self._collection.create_index([
            ("organization_id", 1), ("project_id", 1), ("task_id", 1),
            ("conversation_id", 1), ("actor_issuer", 1), ("actor_subject", 1),
            ("status", 1), ("created_at", -1),
        ])
        await self._collection.create_index([("expires_at", 1)], expireAfterSeconds=0)
        await self._collection.create_index([
            ("status", 1), ("lease_expires_at", 1), ("started_at", 1),
        ])

    async def list_expired_leases(self, *, limit: int = 100) -> list[dict[str, Any]]:
        """Return a bounded batch of expired running runs for autonomous recovery."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("parent-agent reconciliation limit must be between 1 and 500")
        now = datetime.now(timezone.utc)
        cursor = self._collection.find(
            {
                "status": "running",
                "$or": [
                    {"lease_expires_at": {"$lte": now}},
                    {
                        "lease_expires_at": {"$exists": False},
                        "started_at": {"$lte": now - self._LEASE_DURATION},
                    },
                ],
            },
            {
                "_id": 0, "organization_id": 1, "project_id": 1,
                "task_id": 1, "run_id": 1, "actor_issuer": 1,
                "actor_subject": 1, "lease_expires_at": 1, "started_at": 1,
            },
        ).sort([("lease_expires_at", 1), ("started_at", 1)]).limit(limit)
        return await cursor.to_list(length=limit)

    async def create(
        self, *, organization_id: str, project_id: str, task_id: str,
        conversation_id: str, actor_issuer: str, actor_subject: str,
        run_id: str | None = None,
    ) -> dict[str, Any]:
        for field, value in (
            ("organization_id", organization_id), ("project_id", project_id),
            ("task_id", task_id), ("conversation_id", conversation_id),
        ):
            _validate_id(value, field)
        _validate_identity(actor_issuer, actor_subject)
        identifier = _validate_id(run_id or uuid4().hex, "run_id")
        now = datetime.now(timezone.utc)
        record = {
            "run_id": identifier, "organization_id": organization_id,
            "project_id": project_id, "task_id": task_id,
            "conversation_id": conversation_id,
            "actor_issuer": actor_issuer, "actor_subject": actor_subject,
            "status": "prepared", "created_at": now, "expires_at": now + timedelta(minutes=30), "started_at": None, "finished_at": None,
        }
        await self._collection.insert_one(record)
        return record

    async def find_latest_prepared_for_owner(
        self, *, organization_id: str, project_id: str, task_id: str,
        conversation_id: str, actor_issuer: str, actor_subject: str,
    ) -> dict[str, Any] | None:
        """Recover the newest unexpired prepared run for this exact owner and conversation."""
        for field, value in (
            ("organization_id", organization_id), ("project_id", project_id),
            ("task_id", task_id), ("conversation_id", conversation_id),
        ):
            _validate_id(value, field)
        _validate_identity(actor_issuer, actor_subject)
        return await self._collection.find_one(
            {
                "organization_id": organization_id, "project_id": project_id,
                "task_id": task_id, "conversation_id": conversation_id,
                "actor_issuer": actor_issuer, "actor_subject": actor_subject,
                "status": "prepared", "expires_at": {"$gt": datetime.now(timezone.utc)},
            },
            sort=[("created_at", -1)],
        )

    async def find_latest_recoverable_for_owner(
        self, *, organization_id: str, project_id: str, task_id: str,
        conversation_id: str, actor_issuer: str, actor_subject: str,
    ) -> dict[str, Any] | None:
        """Find the latest prepared or running run without expiring an active execution."""
        for field, value in (
            ("organization_id", organization_id), ("project_id", project_id),
            ("task_id", task_id), ("conversation_id", conversation_id),
        ):
            _validate_id(value, field)
        _validate_identity(actor_issuer, actor_subject)
        scope = {
            "organization_id": organization_id, "project_id": project_id,
            "task_id": task_id, "conversation_id": conversation_id,
            "actor_issuer": actor_issuer, "actor_subject": actor_subject,
        }
        candidates = [await self._collection.find_one(
            {**scope, "status": status}, sort=[("created_at", -1)],
        ) for status in ("running", "completed", "failed", "cancelled", "interrupted")]
        prepared = await self.find_latest_prepared_for_owner(**scope)
        candidates = [item for item in candidates if item is not None]
        if prepared is not None:
            candidates.append(prepared)
        return max(candidates, key=lambda item: item.get("created_at")) if candidates else None

    async def get_for_owner(
        self, *, organization_id: str, project_id: str, task_id: str,
        run_id: str, actor_issuer: str, actor_subject: str,
    ) -> dict[str, Any] | None:
        for field, value in (
            ("organization_id", organization_id), ("project_id", project_id),
            ("task_id", task_id), ("run_id", run_id),
        ):
            _validate_id(value, field)
        _validate_identity(actor_issuer, actor_subject)
        return await self._collection.find_one({
            "organization_id": organization_id, "project_id": project_id,
            "task_id": task_id, "run_id": run_id,
            "actor_issuer": actor_issuer, "actor_subject": actor_subject,
        })

    async def start(
        self, *, organization_id: str, project_id: str, task_id: str,
        run_id: str, actor_issuer: str, actor_subject: str,
    ) -> dict[str, Any]:
        """Atomically consume a prepared run before any model or tool dispatch."""
        for field, value in (
            ("organization_id", organization_id), ("project_id", project_id),
            ("task_id", task_id), ("run_id", run_id),
        ):
            _validate_id(value, field)
        _validate_identity(actor_issuer, actor_subject)
        record = await self._collection.find_one_and_update(
            {
                "organization_id": organization_id, "project_id": project_id,
                "task_id": task_id, "run_id": run_id,
                "actor_issuer": actor_issuer, "actor_subject": actor_subject,
                "status": "prepared", "expires_at": {"$gt": datetime.now(timezone.utc)},
            },
            {
                "$set": {"status": "running", "started_at": datetime.now(timezone.utc),
                         "lease_generation": 1,
                         "lease_expires_at": datetime.now(timezone.utc) + self._LEASE_DURATION},
                "$unset": {"expires_at": ""},
            },
            return_document=ReturnDocument.AFTER,
        )
        if record is None:
            raise ParentAgentRunError("parent-agent run is absent, already started, or outside this actor scope")
        return record

    async def cancel(
        self, *, organization_id: str, project_id: str, task_id: str,
        run_id: str, actor_issuer: str, actor_subject: str,
        session: Any | None = None,
    ) -> dict[str, Any]:
        """Cancel a prepared run before it can be started."""
        for field, value in (
            ("organization_id", organization_id), ("project_id", project_id),
            ("task_id", task_id), ("run_id", run_id),
        ):
            _validate_id(value, field)
        _validate_identity(actor_issuer, actor_subject)
        record = await self._collection.find_one_and_update(
            {
                "organization_id": organization_id, "project_id": project_id,
                "task_id": task_id, "run_id": run_id,
                "actor_issuer": actor_issuer, "actor_subject": actor_subject,
                "status": "prepared",
            },
            {"$set": {"status": "cancelled", "finished_at": datetime.now(timezone.utc)}},
            return_document=ReturnDocument.AFTER, session=session,
        )
        if record is None:
            raise ParentAgentRunError("parent-agent run is not prepared or is outside this actor scope")
        return record

    async def heartbeat(
        self, *, organization_id: str, project_id: str, task_id: str,
        run_id: str, actor_issuer: str, actor_subject: str,
        lease_generation: int,
    ) -> dict[str, Any]:
        """Extend only the current, unexpired execution lease."""
        for field, value in (
            ("organization_id", organization_id), ("project_id", project_id),
            ("task_id", task_id), ("run_id", run_id),
        ):
            _validate_id(value, field)
        _validate_identity(actor_issuer, actor_subject)
        if isinstance(lease_generation, bool) or not isinstance(lease_generation, int) or lease_generation < 1:
            raise ParentAgentRunError("parent-agent lease generation is invalid")
        now = datetime.now(timezone.utc)
        record = await self._collection.find_one_and_update(
            {
                "organization_id": organization_id, "project_id": project_id,
                "task_id": task_id, "run_id": run_id,
                "actor_issuer": actor_issuer, "actor_subject": actor_subject,
                "status": "running", "lease_generation": lease_generation,
                "lease_expires_at": {"$gt": now},
            },
            {"$set": {"lease_expires_at": now + self._LEASE_DURATION}},
            return_document=ReturnDocument.AFTER,
        )
        if record is None:
            raise ParentAgentRunError("parent-agent execution lease expired or is no longer owned")
        return record

    async def reconcile_expired_lease(
        self, *, organization_id: str, project_id: str, task_id: str,
        run_id: str, actor_issuer: str, actor_subject: str,
        session: Any | None = None,
    ) -> dict[str, Any] | None:
        """Fence an abandoned running record and make it visible as interrupted."""
        for field, value in (
            ("organization_id", organization_id), ("project_id", project_id),
            ("task_id", task_id), ("run_id", run_id),
        ):
            _validate_id(value, field)
        _validate_identity(actor_issuer, actor_subject)
        now = datetime.now(timezone.utc)
        scope = {
            "organization_id": organization_id, "project_id": project_id,
            "task_id": task_id, "run_id": run_id,
            "actor_issuer": actor_issuer, "actor_subject": actor_subject,
            "status": "running",
        }
        update = {"$set": {
            "status": "interrupted", "finished_at": now,
            "expires_at": now + self._TERMINAL_RETENTION,
        }, "$unset": {"lease_expires_at": ""}}
        record = await self._collection.find_one_and_update(
            {**scope, "lease_expires_at": {"$lte": now}},
            update, return_document=ReturnDocument.AFTER, session=session,
        )
        if record is not None:
            return record
        # Backward compatibility: running records created before lease rollout
        # have no lease_expires_at. Reconcile only after the maximum lease window
        # measured from their durable started_at timestamp.
        return await self._collection.find_one_and_update(
            {
                **scope, "lease_expires_at": {"$exists": False},
                "started_at": {"$lte": now - self._LEASE_DURATION},
            },
            update, return_document=ReturnDocument.AFTER, session=session,
        )

    async def finish(
        self, *, organization_id: str, project_id: str, task_id: str,
        run_id: str, actor_issuer: str, actor_subject: str,
        status: str, lease_generation: int | None = None,
        session: Any | None = None,
    ) -> dict[str, Any]:
        for field, value in (
            ("organization_id", organization_id), ("project_id", project_id),
            ("task_id", task_id), ("run_id", run_id),
        ):
            _validate_id(value, field)
        _validate_identity(actor_issuer, actor_subject)
        if status not in {"completed", "failed", "cancelled"}:
            raise ValueError("parent-agent run terminal status is invalid")
        if lease_generation is not None and (
            isinstance(lease_generation, bool)
            or not isinstance(lease_generation, int)
            or lease_generation < 1
        ):
            raise ValueError("parent-agent lease generation is invalid")
        if lease_generation is None:
            existing = await self.get_for_owner(
                organization_id=organization_id, project_id=project_id,
                task_id=task_id, run_id=run_id,
                actor_issuer=actor_issuer, actor_subject=actor_subject,
            )
            if existing is not None and existing.get("status") == status:
                return existing
            raise ParentAgentRunError(
                "parent-agent run completion requires its current lease generation"
            )
        now = datetime.now(timezone.utc)
        query = {
            "organization_id": organization_id, "project_id": project_id,
            "task_id": task_id, "run_id": run_id,
            "actor_issuer": actor_issuer, "actor_subject": actor_subject,
            "status": "running",
        }
        query["lease_generation"] = lease_generation
        query["lease_expires_at"] = {"$gt": now}
        record = await self._collection.find_one_and_update(
            query,
            {"$set": {
                "status": status, "finished_at": now,
                "expires_at": now + self._TERMINAL_RETENTION,
            }, "$unset": {"lease_expires_at": ""}},
            return_document=ReturnDocument.AFTER, session=session,
        )
        if record is not None:
            return record
        existing = await self.get_for_owner(
            organization_id=organization_id, project_id=project_id,
            task_id=task_id, run_id=run_id,
            actor_issuer=actor_issuer, actor_subject=actor_subject,
        )
        if existing is not None and existing.get("status") == status:
            return existing
        raise ParentAgentRunError("parent-agent run is absent, terminal, or outside this actor scope")
