"""Resolve clean NEXUS image references into safe message blocks and provider inputs."""
from __future__ import annotations

import base64
import hashlib
from dataclasses import dataclass
from typing import Any

from odei_api.services.nexus_attachments import (
    MAX_IMAGE_ATTACHMENTS_PER_MESSAGE,
    NexusImageAttachmentRef,
    NexusImageContentBlock,
    validate_image_attachment_batch,
)


class NexusImageResolutionError(ValueError):
    """An image reference is not clean, owned, intact, or usable."""


@dataclass(frozen=True, slots=True)
class ResolvedNexusImages:
    content_blocks: list[dict[str, Any]]
    provider_images: list[dict[str, str]]


async def resolve_clean_image_attachments(
    store: Any,
    attachment_ids: list[str],
    *,
    organization_id: str,
    project_id: str,
    conversation_id: str,
    owner_issuer: str,
    owner_subject: str,
) -> ResolvedNexusImages:
    """Resolve up to eight exact owner-scoped clean images and verify each digest."""
    if not isinstance(attachment_ids, list) or len(attachment_ids) > MAX_IMAGE_ATTACHMENTS_PER_MESSAGE:
        raise NexusImageResolutionError("A message may contain at most eight images")
    if len(attachment_ids) != len(set(attachment_ids)):
        raise NexusImageResolutionError("Duplicate image references are not allowed")
    blocks: list[dict[str, Any]] = []
    provider_images: list[dict[str, str]] = []
    total_bytes = 0
    for attachment_id in attachment_ids:
        scope = {
            "attachment_id": attachment_id,
            "organization_id": organization_id,
            "project_id": project_id,
            "conversation_id": conversation_id,
            "owner_issuer": owner_issuer,
            "owner_subject": owner_subject,
        }
        metadata = await store.get_for_owner(**scope)
        if metadata is None or metadata.get("scan_status") != "clean":
            raise NexusImageResolutionError("One or more images are not verified clean")
        mime_type = metadata.get("mime_type")
        byte_size = metadata.get("byte_size")
        digest = metadata.get("sha256")
        width = metadata.get("decoded_width")
        height = metadata.get("decoded_height")
        if (
            not isinstance(mime_type, str)
            or type(byte_size) is not int
            or not isinstance(digest, str)
            or type(width) is not int
            or type(height) is not int
            or not isinstance(metadata.get("scanner_engine"), str)
            or not metadata.get("scanner_engine")
            or not isinstance(metadata.get("scanner_signature_version"), str)
            or not metadata.get("scanner_signature_version")
        ):
            raise NexusImageResolutionError("Verified image metadata is incomplete")
        stored = await store.get_clean_payload_for_owner(
            **scope, expected_sha256=digest,
        )
        if stored is None or not isinstance(stored.get("payload"), bytes):
            raise NexusImageResolutionError("Verified image bytes are unavailable")
        payload = stored["payload"]
        actual_digest = hashlib.sha256(payload).hexdigest()
        if len(payload) != byte_size or actual_digest != digest:
            raise NexusImageResolutionError("Verified image bytes failed integrity validation")
        total_bytes += len(payload)
        if total_bytes > 20 * 1024 * 1024:
            raise NexusImageResolutionError("Combined image payload exceeds the 20 MiB request limit")
        try:
            reference = NexusImageAttachmentRef(
                attachment_id=attachment_id,
                mime_type=mime_type,
                byte_size=byte_size,
                sha256=digest,
                width=width,
                height=height,
            )
            block = NexusImageContentBlock(attachment=reference)
        except (ValueError, TypeError) as exc:
            raise NexusImageResolutionError("Verified image metadata failed validation") from exc
        blocks.append(block.model_dump(mode="json"))
        provider_images.append({
            "mime_type": mime_type,
            "data_url": "data:" + mime_type + ";base64,"
                + base64.b64encode(payload).decode("ascii"),
        })
    validate_image_attachment_batch([
        NexusImageAttachmentRef.model_validate(item["attachment"])
        for item in blocks
    ])
    return ResolvedNexusImages(content_blocks=blocks, provider_images=provider_images)


async def rehydrate_persisted_image_messages(
    messages: list[dict[str, Any]],
    store: Any,
    *,
    organization_id: str,
    project_id: str,
    conversation_id: str,
    owner_issuer: str,
    owner_subject: str,
) -> dict[int, list[dict[str, str]]]:
    """Rebuild provider image inputs only from exact owner-scoped clean persisted refs.

    Returned indices refer to the supplied message list. Every persisted block is
    revalidated and compared with current clean metadata before any bytes are
    dispatched. The complete history is bounded independently of per-message
    attachment limits.
    """
    if not isinstance(messages, list):
        raise NexusImageResolutionError("Persisted conversation history is invalid")
    resolved_by_index: dict[int, list[dict[str, str]]] = {}
    seen_count = 0
    total_bytes = 0
    for index, message in enumerate(messages):
        if not isinstance(message, dict):
            raise NexusImageResolutionError("Persisted conversation history is invalid")
        raw_blocks = message.get("content_blocks") or []
        if not isinstance(raw_blocks, list):
            raise NexusImageResolutionError("Persisted image blocks are invalid")
        if not raw_blocks:
            continue
        if message.get("role") != "user":
            raise NexusImageResolutionError("Images may only be restored from user messages")
        for raw_block in raw_blocks:
            try:
                block = NexusImageContentBlock.model_validate(raw_block)
            except (ValueError, TypeError) as exc:
                raise NexusImageResolutionError("Persisted image reference is invalid") from exc
            reference = block.attachment
            seen_count += 1
            total_bytes += reference.byte_size
            if seen_count > 8:
                raise NexusImageResolutionError("Conversation image history exceeds the eight-image request limit")
            if total_bytes > 20 * 1024 * 1024:
                raise NexusImageResolutionError("Conversation image history exceeds the 20 MiB request limit")
            if store is None:
                raise NexusImageResolutionError("Verified image storage is unavailable")
            resolved = await resolve_clean_image_attachments(
                store, [reference.attachment_id],
                organization_id=organization_id,
                project_id=project_id,
                conversation_id=conversation_id,
                owner_issuer=owner_issuer,
                owner_subject=owner_subject,
            )
            if not resolved.content_blocks or resolved.content_blocks[0] != block.model_dump(mode="json"):
                raise NexusImageResolutionError("Persisted image reference no longer matches clean attachment metadata")
            resolved_by_index.setdefault(index, []).extend(resolved.provider_images)
    return resolved_by_index
