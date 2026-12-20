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

    @staticmethod
    def _validate_worker_lease(worker_id: str, lease_id: str) -> None:
        if (
            not isinstance(worker_id, str) or not worker_id.strip()
            or len(worker_id) > 128
            or not isinstance(lease_id, str)
            or not re.fullmatch(r"[a-f0-9]{32}", lease_id)
        ):
            raise NexusAttachmentStoreError("Image verification lease identity is invalid")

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

    async def claim_next_for_verification(
        self, *, worker_id: str, lease_id: str, lease_seconds: int = 300,
        max_attempts: int = 5,
    ) -> dict[str, Any] | None:
        """Atomically lease the next eligible quarantined attachment."""
        from pymongo import ReturnDocument

        self._validate_worker_lease(worker_id, lease_id)
        if (
            type(lease_seconds) is not int or not 30 <= lease_seconds <= 900
            or type(max_attempts) is not int or not 1 <= max_attempts <= 10
        ):
            raise NexusAttachmentStoreError("Image verification lease configuration is invalid")
        now = datetime.now(timezone.utc)
        await self._collection.update_many(
            {
                "scan_status": "quarantined",
                "scan_attempts": {"$gte": max_attempts},
                "$or": [
                    {"verification_lease_expires_at": {"$exists": False}},
                    {"verification_lease_expires_at": {"$lte": now}},
                ],
            },
            {
                "$set": {
                    "scan_status": "review_required",
                    "verification_failed_at": now,
                },
                "$unset": {
                    "verification_lease_id": "", "verification_lease_owner": "",
                    "verification_lease_expires_at": "", "next_verification_at": "",
                },
            },
        )
        return await self._collection.find_one_and_update(
            {
                "scan_status": "quarantined",
                "$or": [
                    {"scan_attempts": {"$lt": max_attempts}},
                    {"scan_attempts": {"$exists": False}},
                ],
                "$and": [
                    {"$or": [
                        {"verification_lease_expires_at": {"$exists": False}},
                        {"verification_lease_expires_at": {"$lte": now}},
                    ]},
                    {"$or": [
                        {"next_verification_at": {"$exists": False}},
                        {"next_verification_at": {"$lte": now}},
                    ]},
                ],
            },
            {
                "$set": {
                    "verification_lease_id": lease_id,
                    "verification_lease_owner": worker_id,
                    "verification_lease_expires_at": now + timedelta(seconds=lease_seconds),
                },
                "$inc": {"scan_attempts": 1},
            },
            sort=[("created_at", 1)],
            return_document=ReturnDocument.AFTER,
        )

    async def reject_quarantined_image(
        self, *, attachment_id: str, organization_id: str, project_id: str,
        conversation_id: str, owner_issuer: str, owner_subject: str,
        worker_id: str, lease_id: str, expected_sha256: str, reason_code: str,
    ) -> bool:
        """Permanently reject a definitively unsafe payload and clear its lease."""
        self._validate_worker_lease(worker_id, lease_id)
        if (
            not isinstance(expected_sha256, str)
            or not re.fullmatch(r"[a-f0-9]{64}", expected_sha256)
            or reason_code not in {"malware_detected", "decode_failed", "integrity_failed"}
        ):
            raise NexusAttachmentStoreError("Image rejection evidence is invalid")
        result = await self._collection.update_one(
            {
                "attachment_id": attachment_id, "organization_id": organization_id,
                "project_id": project_id, "conversation_id": conversation_id,
                "owner_issuer": owner_issuer, "owner_subject": owner_subject,
                "sha256": expected_sha256, "scan_status": "quarantined",
                "verification_lease_owner": worker_id, "verification_lease_id": lease_id,
                "verification_lease_expires_at": {"$gt": datetime.now(timezone.utc)},
            },
            {"$set": {
                "scan_status": "rejected", "verification_rejection_code": reason_code,
                "verification_failed_at": datetime.now(timezone.utc),
            }, "$unset": {
                "verification_lease_id": "", "verification_lease_owner": "",
                "verification_lease_expires_at": "", "next_verification_at": "",
            }},
        )
        return result.modified_count == 1

    async def release_verification_claim(
        self, *, attachment_id: str, organization_id: str, project_id: str,
        conversation_id: str, owner_issuer: str, owner_subject: str,
        worker_id: str, lease_id: str, scan_attempts: int,
        max_attempts: int = 5,
    ) -> bool:
        """Release a failed lease with bounded exponential retry or manual-review state."""
        self._validate_worker_lease(worker_id, lease_id)
        if type(scan_attempts) is not int or scan_attempts < 1:
            raise NexusAttachmentStoreError("Image verification attempt count is invalid")
        now = datetime.now(timezone.utc)
        query = {
            "attachment_id": attachment_id,
            "organization_id": organization_id,
            "project_id": project_id,
            "conversation_id": conversation_id,
            "owner_issuer": owner_issuer,
            "owner_subject": owner_subject,
            "scan_status": "quarantined",
            "verification_lease_owner": worker_id,
            "verification_lease_id": lease_id,
            "verification_lease_expires_at": {"$gt": now},
        }
        if scan_attempts >= max_attempts:
            update = {
                "$set": {"scan_status": "review_required", "verification_failed_at": now},
                "$unset": {
                    "verification_lease_id": "", "verification_lease_owner": "",
                    "verification_lease_expires_at": "",
                },
            }
        else:
            retry_seconds = min(300, 2 ** min(scan_attempts, 8))
            update = {
                "$set": {"next_verification_at": now + timedelta(seconds=retry_seconds)},
                "$unset": {
                    "verification_lease_id": "", "verification_lease_owner": "",
                    "verification_lease_expires_at": "",
                },
            }
        result = await self._collection.update_one(query, update)
        return result.modified_count == 1

    async def get_quarantined_payload_for_owner(
        self, *, attachment_id: str, organization_id: str, project_id: str,
        conversation_id: str, owner_issuer: str, owner_subject: str,
        worker_id: str, lease_id: str,
    ) -> dict[str, Any] | None:
        """Fetch exact bytes only for the owner and currently valid worker lease."""
        self._validate_worker_lease(worker_id, lease_id)
        return await self._collection.find_one(
            {
                "attachment_id": attachment_id, "organization_id": organization_id,
                "project_id": project_id, "conversation_id": conversation_id,
                "owner_issuer": owner_issuer, "owner_subject": owner_subject,
                "scan_status": "quarantined",
                "verification_lease_owner": worker_id,
                "verification_lease_id": lease_id,
                "verification_lease_expires_at": {"$gt": datetime.now(timezone.utc)},
            },
            {"_id": 0},
        )

    async def promote_clean_if_quarantined(
        self, *, attachment_id: str, organization_id: str, project_id: str,
        conversation_id: str, owner_issuer: str, owner_subject: str,
        expected_sha256: str, width: int, height: int, decoded_format: str,
        scanner_engine: str, scanner_signature_version: str,
        scanner_signature_updated_at: datetime,
        worker_id: str, lease_id: str,
    ) -> bool:
        """Atomically promote one unchanged quarantined record after both gates pass."""
        self._validate_worker_lease(worker_id, lease_id)
        if (
            not isinstance(expected_sha256, str)
            or not re.fullmatch(r"[a-f0-9]{64}", expected_sha256)
            or type(width) is not int or not 1 <= width <= 8192
            or type(height) is not int or not 1 <= height <= 8192
            or decoded_format not in {"JPEG", "PNG", "WEBP", "GIF"}
            or not scanner_engine or not scanner_signature_version
            or not isinstance(scanner_signature_updated_at, datetime)
            or scanner_signature_updated_at.tzinfo is None
            or (datetime.now(timezone.utc) - scanner_signature_updated_at).total_seconds() < -300
            or (datetime.now(timezone.utc) - scanner_signature_updated_at) > timedelta(days=7)
            or not worker_id or len(worker_id) > 128
            or not re.fullmatch(r"[a-f0-9]{32}", lease_id)
        ):
            raise NexusAttachmentStoreError("Clean promotion evidence is invalid")
        result = await self._collection.update_one(
            {
                "attachment_id": attachment_id, "organization_id": organization_id,
                "project_id": project_id, "conversation_id": conversation_id,
                "owner_issuer": owner_issuer, "owner_subject": owner_subject,
                "sha256": expected_sha256, "scan_status": "quarantined",
                "verification_lease_owner": worker_id,
                "verification_lease_id": lease_id,
                "verification_lease_expires_at": {"$gt": datetime.now(timezone.utc)},
            },
            {"$set": {
                "scan_status": "clean", "decoded_width": width,
                "decoded_height": height, "decoded_format": decoded_format,
                "scanner_engine": scanner_engine,
                "scanner_signature_version": scanner_signature_version,
                "scanner_signature_updated_at": scanner_signature_updated_at,
                "verified_at": datetime.now(timezone.utc),
            }, "$unset": {
                "verification_lease_id": "", "verification_lease_owner": "",
                "verification_lease_expires_at": "", "next_verification_at": "",
            }},
        )
        return result.modified_count == 1

    async def get_clean_payload_for_owner(
        self, *, attachment_id: str, organization_id: str, project_id: str,
        conversation_id: str, owner_issuer: str, owner_subject: str,
        expected_sha256: str,
    ) -> dict[str, Any] | None:
        """Return bytes only after clean promotion and a matching digest/scope."""
        if not re.fullmatch(r"[a-f0-9]{64}", expected_sha256):
            return None
        return await self._collection.find_one(
            {
                "attachment_id": attachment_id, "organization_id": organization_id,
                "project_id": project_id, "conversation_id": conversation_id,
                "owner_issuer": owner_issuer, "owner_subject": owner_subject,
                "sha256": expected_sha256, "scan_status": "clean",
            },
            {"_id": 0},
        )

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
