"""Private, tenant-scoped quarantine storage for NEXUS image uploads.

Bytes are persisted in MongoDB and never returned by this store's public
metadata methods. Uploads remain quarantined until a separately configured
scanner and trusted decoder can attest to them.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any

from odei_api.services.nexus_attachments import NexusImageAttachmentError, validate_image_bytes


class NexusAttachmentStoreError(ValueError):
    """Attachment metadata or ownership constraint is invalid."""


class MongoNexusAttachmentStore:
    def __init__(self, collection: Any):
        self._collection = collection

    async def initialize(self) -> None:
        await self._collection.create_index(
            [("attachment_id", 1)], unique=True,
        )
        await self._collection.create_index(
            [
                ("organization_id", 1), ("project_id", 1),
                ("conversation_id", 1), ("owner_issuer", 1),
                ("owner_subject", 1), ("created_at", -1),
            ],
        )
        await self._collection.create_index(
            [("expires_at", 1)], expireAfterSeconds=0,
        )

    async def create_quarantined(
        self, *, attachment_id: str, organization_id: str, project_id: str,
        conversation_id: str, owner_issuer: str, owner_subject: str,
        mime_type: str, byte_size: int, sha256: str, payload: bytes,
    ) -> dict[str, Any]:
        if not isinstance(attachment_id, str) or not re.fullmatch(r"[a-f0-9]{32}", attachment_id):
            raise NexusAttachmentStoreError("Attachment identifier is invalid")
        if not all(isinstance(value, str) and value.strip() for value in (
            organization_id, project_id, conversation_id, owner_issuer, owner_subject,
        )):
            raise NexusAttachmentStoreError("Attachment ownership fields are required")
        try:
            actual_digest = validate_image_bytes(payload, mime_type)
        except NexusImageAttachmentError as exc:
            raise NexusAttachmentStoreError(str(exc)) from exc
        if len(payload) != byte_size or actual_digest != sha256:
            raise NexusAttachmentStoreError("Attachment byte count or digest does not match payload")
        now = datetime.now(timezone.utc)
        document = {
            "attachment_id": attachment_id,
            "schema_version": 1,
            "organization_id": organization_id,
            "project_id": project_id,
            "conversation_id": conversation_id,
            "owner_issuer": owner_issuer,
            "owner_subject": owner_subject,
            "mime_type": mime_type,
            "byte_size": byte_size,
            "sha256": sha256,
            "payload": payload,
            "scan_status": "quarantined",
            "created_at": now,
            "expires_at": now + timedelta(hours=24),
        }
        await self._collection.insert_one(document)
        return self._metadata(document)

    @staticmethod
    def _metadata(document: dict[str, Any]) -> dict[str, Any]:
        return {
            key: document[key]
            for key in (
                "attachment_id", "organization_id", "project_id",
                "conversation_id", "mime_type", "byte_size", "sha256",
                "scan_status", "created_at", "expires_at",
            )
        }

    async def get_for_owner(
        self, *, attachment_id: str, organization_id: str, project_id: str,
        conversation_id: str, owner_issuer: str, owner_subject: str,
    ) -> dict[str, Any] | None:
        document = await self._collection.find_one(
            {
                "attachment_id": attachment_id,
                "organization_id": organization_id,
                "project_id": project_id,
                "conversation_id": conversation_id,
                "owner_issuer": owner_issuer,
                "owner_subject": owner_subject,
            },
            {"_id": 0, "payload": 0},
        )
        return document

    async def list_for_owner(
        self, *, organization_id: str, project_id: str, conversation_id: str,
        owner_issuer: str, owner_subject: str, limit: int = 8,
    ) -> list[dict[str, Any]]:
        if type(limit) is not int or not 1 <= limit <= 32:
            raise NexusAttachmentStoreError("Attachment list limit is invalid")
        cursor = self._collection.find(
            {
                "organization_id": organization_id,
                "project_id": project_id,
                "conversation_id": conversation_id,
                "owner_issuer": owner_issuer,
                "owner_subject": owner_subject,
            },
            {"_id": 0, "payload": 0},
        ).sort("created_at", -1).limit(limit)
        documents = await cursor.to_list(length=limit)
        return [self._metadata(document) for document in documents]

    async def delete_for_owner(
        self, *, attachment_id: str, organization_id: str, project_id: str,
        conversation_id: str, owner_issuer: str, owner_subject: str,
    ) -> bool:
        result = await self._collection.delete_one(
            {
                "attachment_id": attachment_id,
                "organization_id": organization_id,
                "project_id": project_id,
                "conversation_id": conversation_id,
                "owner_issuer": owner_issuer,
                "owner_subject": owner_subject,
            }
        )
        return result.deleted_count == 1

    async def delete_for_conversation(
        self, *, organization_id: str, project_id: str,
        conversation_id: str, owner_issuer: str, owner_subject: str,
    ) -> int:
        result = await self._collection.delete_many(
            {
                "organization_id": organization_id,
                "project_id": project_id,
                "conversation_id": conversation_id,
                "owner_issuer": owner_issuer,
                "owner_subject": owner_subject,
            }
        )
        return result.deleted_count
