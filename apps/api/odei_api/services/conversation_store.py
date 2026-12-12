"""Tenant- and owner-scoped durable NEXUS conversation storage."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pymongo import ReturnDocument

from odei_api.services.project_lifecycle import fence_project_write
from odei_api.services.secret_redaction import redact_secrets

MAX_CONVERSATIONS_PAGE = 50
MAX_CONVERSATION_MESSAGES = 200
MAX_CONVERSATION_MESSAGE_CHARS = 16_000
MAX_CONVERSATION_TOTAL_BYTES = 1_000_000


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
        audit_store: Any | None = None,
        audit_event: dict[str, Any] | None = None,
        conversation_id: str | None = None,
    ) -> dict:
        if (audit_store is None) != (audit_event is None):
            raise ValueError("audit store and event must be provided together")
        if audit_event is not None and not isinstance(audit_event, dict):
            raise ValueError("conversation creation audit event must be an object")
        title = redact_secrets(title.strip())
        if not title or len(title) > 120:
            raise ConversationStoreError("Conversation title must contain 1 to 120 characters")
        now = datetime.now(timezone.utc)
        document = {
            "conversation_id": conversation_id or uuid4().hex,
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
            if audit_store is not None:
                await audit_store.append(**audit_event, session=session)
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
        audit_store: Any, audit_event: dict[str, Any],
    ) -> bool:
        if audit_store is None or not isinstance(audit_event, dict):
            raise ValueError("an audit store and event are required for conversation deletion")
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
            if result.deleted_count == 1:
                await audit_store.append(**audit_event, session=session)
        return result.deleted_count == 1

    async def delete_project_for_deletion(
        self, *, organization_id: str, project_id: str,
        audit_store: Any, limit: int = 100,
    ) -> dict[str, int | bool]:
        """Delete one bounded conversation batch after the project tombstone commits."""
        if (
            not isinstance(organization_id, str) or not organization_id
            or not isinstance(project_id, str) or not project_id
            or audit_store is None
            or isinstance(limit, bool) or not isinstance(limit, int)
            or not 1 <= limit <= 500
        ):
            raise ValueError("project conversation cleanup arguments are invalid")
        deleted_count = 0
        async with self._client.start_session() as session, await session.start_transaction():
            project = await self._projects.find_one(
                {
                    "organization_id": organization_id,
                    "project_id": project_id,
                    "status": "deleting",
                },
                session=session,
            )
            if project is None or project.get("status") != "deleting":
                raise ConversationStoreError(
                    "conversation cleanup requires a committed project tombstone"
                )
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session, allow_deleting=True,
            )
            query = {"organization_id": organization_id, "project_id": project_id}
            rows = await self._collection.find(
                query, {"conversation_id": 1}, session=session,
            ).sort("conversation_id", 1).limit(limit).to_list(length=limit)
            ids = [row["conversation_id"] for row in rows]
            if ids:
                result = await self._collection.delete_many(
                    {**query, "conversation_id": {"$in": ids}}, session=session,
                )
                deleted_count = result.deleted_count
            remaining = await self._collection.count_documents(query, session=session)
            if deleted_count:
                await audit_store.append(
                    organization_id=organization_id,
                    actor_issuer="https://odei-studio.internal",
                    actor_subject="project-deletion-worker",
                    action="project.deletion.conversation_purge_batch",
                    target_type="project", target_id=project_id,
                    outcome="success", request_id=uuid4().hex,
                    metadata={
                        "deleted": deleted_count, "remaining": remaining, "limit": limit,
                    },
                    session=session,
                )
        return {
            "deleted": deleted_count,
            "remaining": remaining,
            "complete": remaining == 0,
        }

    async def append(
        self, *, organization_id: str, project_id: str,
        owner_issuer: str, owner_subject: str, conversation_id: str,
        role: str, content: str, expected_version: int | None = None,
        mode: str | None = None,
        audit_store: Any | None = None,
        audit_event: dict[str, Any] | None = None,
    ) -> dict | None:
        if (audit_store is None) != (audit_event is None):
            raise ValueError("audit store and event must be provided together")
        if audit_event is not None and not isinstance(audit_event, dict):
            raise ValueError("conversation message audit event must be an object")
        if role not in {"user", "assistant"}:
            raise ConversationStoreError("Conversation message role is invalid")
        if mode is not None and mode not in {"ask", "plan", "agent", "debug"}:
            raise ConversationStoreError("Conversation message mode is invalid")
        if not isinstance(content, str) or not content.strip() or len(content) > MAX_CONVERSATION_MESSAGE_CHARS:
            raise ConversationStoreError("Conversation message must contain 1 to 16,000 characters")
        content = redact_secrets(content.strip())
        if not content:
            raise ConversationStoreError("Conversation message is empty after secret redaction")
        if expected_version is not None and expected_version < 0:
            raise ConversationStoreError("Conversation version is invalid")
        query: dict[str, Any] = {
            "conversation_id": conversation_id,
            "organization_id": organization_id,
            "project_id": project_id,
            "owner_issuer": owner_issuer,
            "owner_subject": owner_subject,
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
            "message_id": uuid4().hex,
            "role": role,
            "content": content,
            **({"mode": mode} if mode is not None else {}),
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
            if updated is not None and audit_store is not None:
                event = dict(audit_event)
                metadata = dict(event.get("metadata") or {})
                metadata["version"] = updated["version"]
                event["metadata"] = metadata
                await audit_store.append(**event, session=session)
        return updated
