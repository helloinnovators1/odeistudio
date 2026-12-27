"""Tenant- and owner-scoped durable NEXUS conversation storage."""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from pymongo import ReturnDocument

from odei_api.services.project_lifecycle import fence_project_write
from odei_api.services.secret_redaction import redact_secrets

MAX_CONVERSATIONS_PAGE = 50
MAX_CONVERSATION_MESSAGES = 200
MAX_CONVERSATION_MESSAGE_CHARS = 16_000
MAX_CONVERSATION_TOTAL_BYTES = 1_000_000
_MESSAGE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")


class ConversationStoreError(ValueError):
    """Conversation data or optimistic concurrency constraint is invalid."""


class MongoConversationStore:
    """Persist conversation records with tenant, project and identity ownership filters."""

    def __init__(self, collection: Any, client: Any, projects: Any):
        self._collection = collection
        self._client = client
        self._projects = projects

    async def initialize(self) -> None:
        await self._collection.create_index(
            [("conversation_id", 1)], unique=True
        )
        await self._collection.create_index(
            [("organization_id", 1), ("project_id", 1), ("owner_issuer", 1),
             ("owner_subject", 1), ("updated_at", -1)]
        )

    async def create(
        self, *, organization_id: str, project_id: str,
        owner_issuer: str, owner_subject: str, title: str,
    ) -> dict:
        title = redact_secrets(title.strip())
        if not title or len(title) > 120:
            raise ConversationStoreError("Conversation title must contain 1 to 120 characters")
        now = datetime.now(timezone.utc)
        document = {
            "conversation_id": uuid4().hex,
            "organization_id": organization_id,
            "project_id": project_id,
            "owner_issuer": owner_issuer,
            "owner_subject": owner_subject,
            "title": title,
            "messages": [],
            "version": 0,
            "created_at": now,
            "updated_at": now,
        }
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            await self._collection.insert_one(document, session=session)
        return document

    async def list_for_owner(
        self, *, organization_id: str, project_id: str,
        owner_issuer: str, owner_subject: str, limit: int = 30,
    ) -> list[dict]:
        if not 1 <= limit <= MAX_CONVERSATIONS_PAGE:
            raise ConversationStoreError("Conversation page limit is invalid")
        cursor = self._collection.find({
            "organization_id": organization_id,
            "project_id": project_id,
            "owner_issuer": owner_issuer,
            "owner_subject": owner_subject,
        }, {"_id": 0}).sort("updated_at", -1).limit(limit)
        return await cursor.to_list(length=limit)

    async def get_for_owner(
        self, *, organization_id: str, project_id: str,
        owner_issuer: str, owner_subject: str, conversation_id: str,
    ) -> dict | None:
        return await self._collection.find_one({
            "conversation_id": conversation_id,
            "organization_id": organization_id,
            "project_id": project_id,
            "owner_issuer": owner_issuer,
            "owner_subject": owner_subject,
        }, {"_id": 0})

    async def delete_for_owner(
        self, *, organization_id: str, project_id: str,
        owner_issuer: str, owner_subject: str, conversation_id: str,
    ) -> bool:
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            result = await self._collection.delete_one({
                "conversation_id": conversation_id,
                "organization_id": organization_id,
                "project_id": project_id,
                "owner_issuer": owner_issuer,
                "owner_subject": owner_subject,
            }, session=session)
        return result.deleted_count == 1

    async def claim_turn_lease(
        self, *, organization_id: str, project_id: str,
        owner_issuer: str, owner_subject: str, conversation_id: str,
        turn_id: str, payload_hash: str, lease_seconds: int = 120,
    ) -> dict | None:
        """Atomically claim a conversation turn; expired leases may be recovered.

        A live lease is never stolen. The caller must treat a missing result as
        another worker owning the turn and must not invoke the model provider.
        """
        if not isinstance(turn_id, str) or not _MESSAGE_ID.fullmatch(turn_id):
            raise ConversationStoreError("Conversation turn ID is invalid")
        if not isinstance(payload_hash, str) or not re.fullmatch(r"[a-f0-9]{64}", payload_hash):
            raise ConversationStoreError("Conversation turn payload hash is invalid")
        if not isinstance(lease_seconds, int) or not 15 <= lease_seconds <= 900:
            raise ConversationStoreError("Conversation turn lease duration is invalid")
        now = datetime.now(timezone.utc)
        lease_token = uuid4().hex
        lease = {
            "turn_id": turn_id, "payload_hash": payload_hash,
            "lease_token": lease_token,
            "lease_expires_at": now + timedelta(seconds=lease_seconds),
            "started_at": now,
        }
        scope = {
            "conversation_id": conversation_id,
            "organization_id": organization_id, "project_id": project_id,
            "owner_issuer": owner_issuer, "owner_subject": owner_subject,
        }
        async def claim_in_transaction(session):
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            return await self._collection.find_one_and_update(
                {
                    **scope,
                    "$or": [
                        {"active_turn": {"$exists": False}},
                        {
                            "active_turn.lease_expires_at": {"$lte": now},
                            "$or": [
                                {"active_turn.turn_id": {"$ne": turn_id}},
                                {"active_turn.payload_hash": payload_hash},
                            ],
                        },
                    ],
                },
                {"$set": {"active_turn": lease}},
                return_document=ReturnDocument.AFTER, session=session,
            )

        async with self._client.start_session() as session:
            claimed = await session.with_transaction(claim_in_transaction)
        if claimed is not None:
            return {"lease_token": lease_token, "lease_expires_at": lease["lease_expires_at"]}
        current = await self._collection.find_one(scope, {"_id": 0, "active_turn": 1})
        active = current.get("active_turn") if current else None
        if active and active.get("turn_id") == turn_id and active.get("payload_hash") != payload_hash:
            raise ConversationStoreError("Conversation turn ID was reused with different content")
        return None

    async def renew_turn_lease(
        self, *, organization_id: str, project_id: str,
        owner_issuer: str, owner_subject: str, conversation_id: str,
        turn_id: str, lease_token: str, lease_seconds: int = 900,
    ) -> bool:
        """Extend a live lease only while its exact owner token remains current."""
        if not isinstance(lease_seconds, int) or not 15 <= lease_seconds <= 900:
            raise ConversationStoreError("Conversation turn lease duration is invalid")
        now = datetime.now(timezone.utc)
        scope = {
            "conversation_id": conversation_id,
            "organization_id": organization_id, "project_id": project_id,
            "owner_issuer": owner_issuer, "owner_subject": owner_subject,
            "active_turn.turn_id": turn_id,
            "active_turn.lease_token": lease_token,
            "active_turn.lease_expires_at": {"$gt": now},
        }
        async def renew_in_transaction(session):
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            return await self._collection.update_one(
                scope,
                {"$set": {"active_turn.lease_expires_at": now + timedelta(seconds=lease_seconds)}},
                session=session,
            )

        async with self._client.start_session() as session:
            result = await session.with_transaction(renew_in_transaction)
        return result.modified_count == 1

    async def release_turn_lease(
        self, *, organization_id: str, project_id: str,
        owner_issuer: str, owner_subject: str, conversation_id: str,
        turn_id: str, lease_token: str,
    ) -> bool:
        """Release only the exact lease token held by this worker."""
        scope = {
            "conversation_id": conversation_id,
            "organization_id": organization_id, "project_id": project_id,
            "owner_issuer": owner_issuer, "owner_subject": owner_subject,
            "active_turn.turn_id": turn_id,
            "active_turn.lease_token": lease_token,
        }
        async def release_in_transaction(session):
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            return await self._collection.update_one(
                scope, {"$unset": {"active_turn": ""}}, session=session,
            )

        async with self._client.start_session() as session:
            result = await session.with_transaction(release_in_transaction)
        return result.modified_count == 1

    async def append(
        self, *, organization_id: str, project_id: str,
        owner_issuer: str, owner_subject: str, conversation_id: str,
        role: str, content: str, expected_version: int | None = None,
        mode: str | None = None, message_id: str | None = None,
        model: str | None = None,
    ) -> dict | None:
        if role not in {"user", "assistant"}:
            raise ConversationStoreError("Conversation message role is invalid")
        if mode is not None and mode not in {"ask", "plan", "agent", "debug"}:
            raise ConversationStoreError("Conversation message mode is invalid")
        if model is not None and (
            role != "assistant" or not isinstance(model, str)
            or not model.strip() or len(model) > 128
        ):
            raise ConversationStoreError("Conversation assistant model metadata is invalid")
        if not isinstance(content, str) or not content.strip() or len(content) > MAX_CONVERSATION_MESSAGE_CHARS:
            raise ConversationStoreError("Conversation message must contain 1 to 16,000 characters")
        content = redact_secrets(content.strip())
        if not content:
            raise ConversationStoreError("Conversation message is empty after secret redaction")
        if expected_version is not None and expected_version < 0:
            raise ConversationStoreError("Conversation version is invalid")
        if message_id is not None and (
            not isinstance(message_id, str) or not _MESSAGE_ID.fullmatch(message_id)
        ):
            raise ConversationStoreError("Conversation message ID is invalid")
        message_id = message_id or uuid4().hex
        scope = {
            "conversation_id": conversation_id,
            "organization_id": organization_id,
            "project_id": project_id,
            "owner_issuer": owner_issuer,
            "owner_subject": owner_subject,
        }
        existing = await self._collection.find_one(
            {**scope, "messages.message_id": message_id}
        )
        if existing is not None:
            prior = next(
                (item for item in existing.get("messages", []) if item.get("message_id") == message_id),
                None,
            )
            if prior is None or (
                prior.get("role") != role or prior.get("content") != content
                or prior.get("mode") != mode or prior.get("model") != model
            ):
                raise ConversationStoreError("Conversation message ID was reused with different content")
            return existing
        query: dict[str, Any] = {
            **scope,
            "messages.message_id": {"$ne": message_id},
            "$expr": {"$and": [
                {"$lt": [{"$size": {"$ifNull": ["$messages", []]}}, MAX_CONVERSATION_MESSAGES]},
                {"$lte": [
                    {"$add": [
                        {"$sum": {"$map": {
                            "input": {"$ifNull": ["$messages", []]},
                            "as": "message",
                            "in": {"$strLenBytes": "$$message.content"},
                        }}},
                        len(content.encode("utf-8")),
                    ]},
                    MAX_CONVERSATION_TOTAL_BYTES,
                ]},
            ]},
        }
        if expected_version is not None:
            query["version"] = expected_version
        now = datetime.now(timezone.utc)
        message = {
            "message_id": message_id,
            "role": role,
            "content": content,
            **({"mode": mode} if mode is not None else {}),
            **({"model": model} if model is not None else {}),
            "created_at": now,
        }
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            updated = await self._collection.find_one_and_update(
                query,
                {"$push": {"messages": message}, "$inc": {"version": 1}, "$set": {"updated_at": now}},
                return_document=ReturnDocument.AFTER, session=session,
            )
        return updated
