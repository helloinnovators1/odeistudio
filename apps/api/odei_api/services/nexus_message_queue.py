"""Durable, owner-scoped NEXUS message queue and run-control intents."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from pymongo import ReturnDocument

from odei_api.services.project_lifecycle import fence_project_write
from odei_api.services.secret_redaction import redact_secrets

MAX_QUEUED_MESSAGES = 100
MAX_QUEUE_MESSAGE_CHARS = 8_000
LEASE_SECONDS = 30


class NexusQueueError(ValueError):
    """Queue input, state transition or concurrency conflict is invalid."""


class MongoNexusMessageQueueStore:
    """Mongo-backed queue with owner scope, idempotency and expiring worker leases."""

    def __init__(self, collection: Any, client: Any, projects: Any):
        self._collection = collection
        self._client = client
        self._projects = projects

    async def initialize(self) -> None:
        await self._collection.create_index(
            [("organization_id", 1), ("project_id", 1), ("owner_issuer", 1),
             ("owner_subject", 1), ("conversation_id", 1), ("created_at", 1)]
        )
        await self._collection.create_index(
            [("organization_id", 1), ("project_id", 1), ("owner_issuer", 1),
             ("owner_subject", 1), ("client_request_id", 1)], unique=True,
            partialFilterExpression={"client_request_id": {"$type": "string"}},
        )
        await self._collection.create_index([("status", 1), ("lease_expires_at", 1)])

    def _scope(self, organization_id: str, project_id: str, owner_issuer: str, owner_subject: str) -> dict:
        return {
            "organization_id": organization_id, "project_id": project_id,
            "owner_issuer": owner_issuer, "owner_subject": owner_subject,
        }

    async def enqueue(
        self, *, organization_id: str, project_id: str, owner_issuer: str,
        owner_subject: str, conversation_id: str, content: str, mode: str,
        action: str = "queue", client_request_id: str | None = None,
    ) -> dict:
        if action not in {"queue", "steer", "interrupt"}:
            raise NexusQueueError("Queue action is invalid")
        if mode not in {"ask", "plan", "agent", "debug"}:
            raise NexusQueueError("NEXUS mode is invalid")
        if not isinstance(content, str) or not content.strip() or len(content) > MAX_QUEUE_MESSAGE_CHARS:
            raise NexusQueueError("Message must contain 1 to 8,000 characters")
        if client_request_id is not None and (
            not isinstance(client_request_id, str) or not client_request_id.strip()
            or len(client_request_id) > 128
        ):
            raise NexusQueueError("Client request identifier is invalid")
        clean = redact_secrets(content.strip())
        now = datetime.now(timezone.utc)
        scope = self._scope(organization_id, project_id, owner_issuer, owner_subject)
        if client_request_id:
            existing = await self._collection.find_one({**scope, "client_request_id": client_request_id}, {"_id": 0})
            if existing is not None:
                return existing
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            count = await self._collection.count_documents({
                **scope, "conversation_id": conversation_id,
                "status": {"$in": ["queued", "claimed"]},
            }, session=session)
            if count >= MAX_QUEUED_MESSAGES:
                raise NexusQueueError("Conversation message queue is full")
            document = {
                **scope, "queue_item_id": uuid4().hex,
                "conversation_id": conversation_id, "content": clean,
                "mode": mode, "action": action, "status": "queued",
                "client_request_id": client_request_id,
                "created_at": now, "updated_at": now,
                "attempts": 0, "lease_owner": None, "lease_expires_at": None,
            }
            await self._collection.insert_one(document, session=session)
        return document

    async def request_control(
        self, *, organization_id: str, project_id: str, owner_issuer: str,
        owner_subject: str, conversation_id: str, action: str, content: str = "",
    ) -> dict:
        if action not in {"steer", "interrupt"}:
            raise NexusQueueError("Run control action is invalid")
        if not isinstance(content, str) or len(content) > MAX_QUEUE_MESSAGE_CHARS:
            raise NexusQueueError("Control message exceeds the size limit")
        now = datetime.now(timezone.utc)
        document = {
            **self._scope(organization_id, project_id, owner_issuer, owner_subject),
            "queue_item_id": uuid4().hex, "conversation_id": conversation_id,
            "content": redact_secrets(content.strip()), "mode": "agent", "action": action,
            "status": "requested", "created_at": now, "updated_at": now,
            "attempts": 0, "lease_owner": None, "lease_expires_at": None,
        }
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            await self._collection.insert_one(document, session=session)
        return document

    async def list_for_owner(
        self, *, organization_id: str, project_id: str, owner_issuer: str,
        owner_subject: str, conversation_id: str, limit: int = 50,
    ) -> list[dict]:
        if not 1 <= limit <= 100:
            raise NexusQueueError("Queue page limit is invalid")
        cursor = self._collection.find({
            **self._scope(organization_id, project_id, owner_issuer, owner_subject),
            "conversation_id": conversation_id,
        }, {"_id": 0}).sort("created_at", 1).limit(limit)
        return await cursor.to_list(length=limit)

    async def claim_interrupt_for_owner(
        self, *, organization_id: str, project_id: str, owner_issuer: str,
        owner_subject: str, conversation_id: str, worker_id: str,
    ) -> dict | None:
        """Atomically claim an interrupt intent for one authenticated active run."""
        now = datetime.now(timezone.utc)
        return await self._collection.find_one_and_update(
            {
                **self._scope(organization_id, project_id, owner_issuer, owner_subject),
                "conversation_id": conversation_id, "action": "interrupt",
                "status": "requested",
            },
            {"$set": {
                "status": "claimed", "lease_owner": worker_id,
                "lease_expires_at": now + timedelta(seconds=LEASE_SECONDS),
                "updated_at": now,
            }, "$inc": {"attempts": 1}},
            sort=[("created_at", 1)], return_document=ReturnDocument.AFTER,
        )

    async def claim_next(self, *, worker_id: str) -> dict | None:
        """Claim one queued item; expired leases are reclaimable after worker crashes."""
        if not isinstance(worker_id, str) or not worker_id.strip() or len(worker_id) > 128:
            raise NexusQueueError("Worker identifier is invalid")
        now = datetime.now(timezone.utc)
        return await self._collection.find_one_and_update(
            {"$or": [
                {"status": {"$in": ["queued", "requested"]}},
                {"status": "claimed", "lease_expires_at": {"$lte": now}},
            ]},
            {"$set": {
                "status": "claimed", "lease_owner": worker_id,
                "lease_expires_at": now + timedelta(seconds=LEASE_SECONDS),
                "updated_at": now,
            }, "$inc": {"attempts": 1}},
            sort=[("created_at", 1)], return_document=ReturnDocument.AFTER,
        )

    async def finish_claim(self, *, queue_item_id: str, worker_id: str, status: str) -> bool:
        if status not in {"completed", "cancelled", "failed"}:
            raise NexusQueueError("Queue completion status is invalid")
        now = datetime.now(timezone.utc)
        result = await self._collection.update_one(
            {"queue_item_id": queue_item_id, "status": "claimed", "lease_owner": worker_id},
            {"$set": {"status": status, "updated_at": now, "lease_owner": None, "lease_expires_at": None}},
        )
        return result.modified_count == 1
