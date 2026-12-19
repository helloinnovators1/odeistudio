import hashlib
from datetime import datetime, timezone

import pytest

from odei_api.services.nexus_image_messages import (
    NexusImageResolutionError,
    rehydrate_persisted_image_messages,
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
        self.return_tampered = False

    async def get_for_owner(self, **scope):
        if scope != self.scope:
            return None
        return {
            "scan_status": self.status, "mime_type": "image/png",
            "byte_size": len(self.payload), "sha256": self.digest,
            "decoded_width": 2, "decoded_height": 2,
            "scanner_engine": "clamav", "scanner_signature_version": "27801",
            "scanner_signature_updated_at": datetime.now(timezone.utc),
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
async def test_prior_turn_images_rehydrate_at_their_original_message_indexes():
    store = CleanImageStore()
    resolved = await resolve_clean_image_attachments(
        store, ["a" * 32],
        organization_id="org", project_id="project",
        conversation_id="conversation", owner_issuer="issuer", owner_subject="subject",
    )
    messages = [
        {"role": "user", "content": "What is in this image?", "content_blocks": resolved.content_blocks},
        {"role": "assistant", "content": "It appears to be a picture."},
        {"role": "user", "content": "Compare it with the previous one.", "content_blocks": resolved.content_blocks},
    ]
    images = await rehydrate_persisted_image_messages(
        messages, store,
        organization_id="org", project_id="project",
        conversation_id="conversation", owner_issuer="issuer", owner_subject="subject",
    )
    assert set(images) == {0, 2}
    assert images[0] == resolved.provider_images
    assert images[2] == resolved.provider_images


@pytest.mark.asyncio
async def test_prior_turn_image_rehydration_fails_closed_for_scope_or_status_mismatch():
    store = CleanImageStore()
    resolved = await resolve_clean_image_attachments(
        store, ["a" * 32],
        organization_id="org", project_id="project",
        conversation_id="conversation", owner_issuer="issuer", owner_subject="subject",
    )
    messages = [{"role": "user", "content": "Look.", "content_blocks": resolved.content_blocks}]
    with pytest.raises(NexusImageResolutionError, match="not verified clean"):
        await rehydrate_persisted_image_messages(
            messages, store,
            organization_id="org", project_id="project",
            conversation_id="conversation", owner_issuer="issuer", owner_subject="other",
        )
    store.status = "quarantined"
    with pytest.raises(NexusImageResolutionError, match="not verified clean"):
        await rehydrate_persisted_image_messages(
            messages, store,
            organization_id="org", project_id="project",
            conversation_id="conversation", owner_issuer="issuer", owner_subject="subject",
        )


@pytest.mark.asyncio
async def test_prior_turn_image_rehydration_rejects_tampered_persisted_reference():
    store = CleanImageStore()
    resolved = await resolve_clean_image_attachments(
        store, ["a" * 32],
        organization_id="org", project_id="project",
        conversation_id="conversation", owner_issuer="issuer", owner_subject="subject",
    )
    tampered = [dict(resolved.content_blocks[0])]
    tampered[0] = {**tampered[0], "attachment": {
        **tampered[0]["attachment"], "sha256": "0" * 64,
    }}
    with pytest.raises(NexusImageResolutionError, match="reference is invalid|no longer matches"):
        await rehydrate_persisted_image_messages(
            [{"role": "user", "content": "Look.", "content_blocks": tampered}], store,
            organization_id="org", project_id="project",
            conversation_id="conversation", owner_issuer="issuer", owner_subject="subject",
        )


@pytest.mark.asyncio
async def test_prior_turn_images_must_belong_to_user_messages_and_stay_bounded():
    store = CleanImageStore()
    resolved = await resolve_clean_image_attachments(
        store, ["a" * 32],
        organization_id="org", project_id="project",
        conversation_id="conversation", owner_issuer="issuer", owner_subject="subject",
    )
    block = resolved.content_blocks[0]
    with pytest.raises(NexusImageResolutionError, match="user messages"):
        await rehydrate_persisted_image_messages(
            [{"role": "assistant", "content": "No.", "content_blocks": [block]}], store,
            organization_id="org", project_id="project",
            conversation_id="conversation", owner_issuer="issuer", owner_subject="subject",
        )
    messages = [{"role": "user", "content": "Look.", "content_blocks": [block]} for _ in range(9)]
    with pytest.raises(NexusImageResolutionError, match="eight-image"):
        await rehydrate_persisted_image_messages(
            messages, store,
            organization_id="org", project_id="project",
            conversation_id="conversation", owner_issuer="issuer", owner_subject="subject",
        )
