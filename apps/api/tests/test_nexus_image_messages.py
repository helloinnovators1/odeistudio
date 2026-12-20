import hashlib
from datetime import datetime, timedelta, timezone

import pytest

from odei_api.services.nexus_image_messages import (
    NexusImageResolutionError,
    resolve_clean_image_attachments,
)


class CleanImageStore:
    def __init__(self):
        self.payload = b"\x89PNG\r\n\x1a\n" + b"clean-image"
        self.digest = hashlib.sha256(self.payload).hexdigest()
        self.scope = {
            "attachment_id": "a" * 32, "organization_id": "org",
            "project_id": "project", "conversation_id": "conversation",
            "owner_issuer": "issuer", "owner_subject": "subject",
        }
        self.status = "clean"
        self.signature_updated_at = datetime.now(timezone.utc)
        self.return_tampered = False

    async def get_for_owner(self, **scope):
        if scope != self.scope:
            return None
        return {
            "scan_status": self.status, "mime_type": "image/png",
            "byte_size": len(self.payload), "sha256": self.digest,
            "decoded_width": 2, "decoded_height": 2,
            "scanner_engine": "clamav", "scanner_signature_version": "27801",
            "scanner_signature_updated_at": self.signature_updated_at,
        }

    async def get_clean_payload_for_owner(self, **kwargs):
        if any(kwargs.get(key) != value for key, value in self.scope.items()):
            return None
        if kwargs.get("expected_sha256") != self.digest:
            return None
        payload = self.payload + (b"tamper" if self.return_tampered else b"")
        return {"payload": payload}


@pytest.mark.asyncio
async def test_clean_image_resolves_to_provider_data_and_persistable_reference():
    store = CleanImageStore()
    result = await resolve_clean_image_attachments(
        store, ["a" * 32],
        organization_id="org", project_id="project",
        conversation_id="conversation", owner_issuer="issuer", owner_subject="subject",
    )
    assert len(result.content_blocks) == 1
    assert result.content_blocks[0]["type"] == "image"
    assert result.content_blocks[0]["attachment"]["width"] == 2
    assert result.provider_images[0]["data_url"].startswith("data:image/png;base64,")


@pytest.mark.asyncio
async def test_quarantined_image_is_not_resolved_for_model_use():
    store = CleanImageStore()
    store.status = "quarantined"
    with pytest.raises(NexusImageResolutionError, match="not verified clean"):
        await resolve_clean_image_attachments(
            store, ["a" * 32],
            organization_id="org", project_id="project",
            conversation_id="conversation", owner_issuer="issuer", owner_subject="subject",
        )


@pytest.mark.asyncio
async def test_image_resolution_rejects_cross_owner_and_tampered_bytes():
    store = CleanImageStore()
    with pytest.raises(NexusImageResolutionError, match="not verified clean"):
        await resolve_clean_image_attachments(
            store, ["a" * 32],
            organization_id="org", project_id="project",
            conversation_id="conversation", owner_issuer="issuer", owner_subject="other",
        )
    store.return_tampered = True
    with pytest.raises(NexusImageResolutionError, match="integrity"):
        await resolve_clean_image_attachments(
            store, ["a" * 32],
            organization_id="org", project_id="project",
            conversation_id="conversation", owner_issuer="issuer", owner_subject="subject",
        )


@pytest.mark.asyncio
async def test_image_resolution_rejects_duplicate_ids_and_over_limit():
    store = CleanImageStore()
    scope = {
        "organization_id": "org", "project_id": "project", "conversation_id": "conversation",
        "owner_issuer": "issuer", "owner_subject": "subject",
    }
    with pytest.raises(NexusImageResolutionError, match="Duplicate"):
        await resolve_clean_image_attachments(store, ["a" * 32, "a" * 32], **scope)
    with pytest.raises(NexusImageResolutionError, match="at most eight"):
        await resolve_clean_image_attachments(store, ["a" * 32] * 9, **scope)


@pytest.mark.asyncio
async def test_image_dispatch_rejects_stale_scanner_signature_evidence():
    store = CleanImageStore()
    store.signature_updated_at = datetime.now(timezone.utc) - timedelta(days=8)
    with pytest.raises(NexusImageResolutionError, match="signature evidence is stale"):
        await resolve_clean_image_attachments(
            store, ["a" * 32],
            organization_id="org", project_id="project",
            conversation_id="conversation", owner_issuer="issuer", owner_subject="subject",
        )
