"""Fail-closed orchestration for quarantined NEXUS image verification.

This is a worker entrypoint, not a public API handler. Deploy it only inside a
resource-limited worker process/container with a loopback ClamAV daemon. The
API must not call it inline. Every exception leaves the record quarantined.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Protocol

from odei_api.services.nexus_attachments import NexusImageAttachmentError
from odei_api.services.nexus_image_decoder import decode_image_metadata
from odei_api.services.nexus_malware_scanner import (
    MAX_SCANNER_SIGNATURE_AGE_SECONDS,
    MalwareVerdict,
)


class ImageScanner(Protocol):
    async def scan(self, payload: bytes) -> Any: ...


@dataclass(frozen=True, slots=True)
class VerifiedImage:
    attachment_id: str
    sha256: str
    mime_type: str
    byte_size: int
    width: int
    height: int
    decoded_format: str
    scanner_engine: str
    scanner_signature_version: str
    scanner_signature_updated_at: datetime


class NexusImageVerificationError(RuntimeError):
    """An image failed verification or could not be safely promoted."""


class NexusImageRejectedError(NexusImageVerificationError):
    """A definitive integrity, malware, or decode failure; do not retry."""

    def __init__(self, reason_code: str):
        self.reason_code = reason_code
        super().__init__(reason_code)


async def verify_and_promote_quarantined_image(
    store: Any,
    scanner: ImageScanner,
    *,
    attachment_id: str,
    organization_id: str,
    project_id: str,
    conversation_id: str,
    owner_issuer: str,
    owner_subject: str,
    worker_id: str,
    lease_id: str,
) -> VerifiedImage:
    """Scan and decode the exact owner-scoped stored bytes before atomic promotion.

    The caller must execute this function in an isolated worker with enforced
    memory/CPU/time limits. Scanner and decoder failures deliberately do not
    mutate the record to a usable state.
    """
    scope = {
        "attachment_id": attachment_id,
        "organization_id": organization_id,
        "project_id": project_id,
        "conversation_id": conversation_id,
        "owner_issuer": owner_issuer,
        "owner_subject": owner_subject,
    }
    record = await store.get_quarantined_payload_for_owner(
        **scope, worker_id=worker_id, lease_id=lease_id,
    )
    if record is None:
        raise NexusImageVerificationError("Quarantined image was not found for this owner")
    payload = record.get("payload")
    mime_type = record.get("mime_type")
    expected_digest = record.get("sha256")
    if not isinstance(payload, bytes) or not isinstance(mime_type, str):
        raise NexusImageVerificationError("Stored image payload is invalid")
    actual_digest = hashlib.sha256(payload).hexdigest()
    if (
        actual_digest != expected_digest
        or len(payload) != record.get("byte_size")
    ):
        raise NexusImageRejectedError("integrity_failed")

    verdict = await scanner.scan(payload)
    if getattr(verdict, "verdict", None) is not MalwareVerdict.CLEAN:
        if getattr(verdict, "verdict", None) is MalwareVerdict.INFECTED:
            raise NexusImageRejectedError("malware_detected")
        raise NexusImageVerificationError(
            "Image did not receive a definitive clean malware verdict"
        )

    signature_version = getattr(verdict, "signature_version", "")
    signature_updated_at = getattr(verdict, "signature_updated_at", None)
    if (
        not isinstance(signature_version, str) or not signature_version
        or not isinstance(signature_updated_at, datetime)
        or signature_updated_at.tzinfo is None
    ):
        raise NexusImageVerificationError("Fresh scanner signature evidence is missing")
    signature_age = (datetime.now(timezone.utc) - signature_updated_at).total_seconds()
    if signature_age < -300 or signature_age > MAX_SCANNER_SIGNATURE_AGE_SECONDS:
        raise NexusImageVerificationError("Scanner signature evidence is stale")

    try:
        decoded = decode_image_metadata(payload, mime_type)
    except NexusImageAttachmentError as exc:
        raise NexusImageRejectedError("decode_failed") from exc
    promoted = await store.promote_clean_if_quarantined(
        **scope,
        expected_sha256=actual_digest,
        width=decoded.width,
        height=decoded.height,
        decoded_format=decoded.format,
        scanner_engine=getattr(verdict, "engine", ""),
        scanner_signature_version=signature_version,
        scanner_signature_updated_at=signature_updated_at,
        worker_id=worker_id,
        lease_id=lease_id,
    )
    if not promoted:
        raise NexusImageVerificationError("Image changed state before atomic clean promotion")
    return VerifiedImage(
        attachment_id=attachment_id,
        sha256=actual_digest,
        mime_type=mime_type,
        byte_size=len(payload),
        width=decoded.width,
        height=decoded.height,
        decoded_format=decoded.format,
        scanner_engine=verdict.engine,
        scanner_signature_version=signature_version,
        scanner_signature_updated_at=signature_updated_at,
    )


async def retrieve_clean_image_for_owner(
    store: Any,
    *,
    attachment_id: str,
    organization_id: str,
    project_id: str,
    conversation_id: str,
    owner_issuer: str,
    owner_subject: str,
    expected_sha256: str,
) -> bytes:
    """Retrieve verified bytes only for the exact owner scope and clean digest."""
    record = await store.get_clean_payload_for_owner(
        attachment_id=attachment_id,
        organization_id=organization_id,
        project_id=project_id,
        conversation_id=conversation_id,
        owner_issuer=owner_issuer,
        owner_subject=owner_subject,
        expected_sha256=expected_sha256,
    )
    if record is None or not isinstance(record.get("payload"), bytes):
        raise NexusImageVerificationError("Clean image is unavailable")
    payload = record["payload"]
    if hashlib.sha256(payload).hexdigest() != expected_sha256:
        raise NexusImageVerificationError("Clean image digest no longer matches")
    return payload
