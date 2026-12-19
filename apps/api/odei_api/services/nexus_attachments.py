"""Strict, provider-neutral image attachment contracts for NEXUS.

This module validates image bytes and public message metadata only. It does not
store media, authorize a principal, or mint download URLs; those operations
must be performed by an authenticated attachment service before this contract
is wired into the chat endpoint.
"""
from __future__ import annotations

import hashlib
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, model_validator

MAX_IMAGE_ATTACHMENT_BYTES = 10 * 1024 * 1024
MAX_IMAGE_ATTACHMENTS_PER_MESSAGE = 8
MAX_IMAGE_DIMENSION = 8_192

ImageMimeType = Literal["image/jpeg", "image/png", "image/webp", "image/gif"]

_SHA256_PATTERN = re.compile(r"^[a-f0-9]{64}$")
_ATTACHMENT_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{16,128}$")
_SIGNATURES: dict[str, tuple[bytes, ...]] = {
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/webp": (),  # RIFF/WEBP is checked separately.
    "image/gif": (b"GIF87a", b"GIF89a"),
}


class NexusImageAttachmentError(ValueError):
    """Raised when an image attachment violates the NEXUS media contract."""


class NexusImageAttachmentRef(BaseModel):
    """Safe message reference; never contains a storage key or public URL.

    Width and height must be populated by a trusted server-side decoder, never
    copied from browser-supplied metadata.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    attachment_id: StrictStr = Field(min_length=16, max_length=128)
    mime_type: ImageMimeType
    byte_size: StrictInt = Field(ge=1, le=MAX_IMAGE_ATTACHMENT_BYTES)
    sha256: StrictStr
    width: StrictInt = Field(ge=1, le=MAX_IMAGE_DIMENSION)
    height: StrictInt = Field(ge=1, le=MAX_IMAGE_DIMENSION)

    @model_validator(mode="after")
    def validate_identifiers(self) -> "NexusImageAttachmentRef":
        if not _ATTACHMENT_ID_PATTERN.fullmatch(self.attachment_id):
            raise ValueError("attachment_id has an invalid format")
        if not _SHA256_PATTERN.fullmatch(self.sha256):
            raise ValueError("sha256 must be a lowercase SHA-256 hex digest")
        return self


class NexusImageContentBlock(BaseModel):
    """An image block references a separately authorized attachment."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    type: Literal["image"] = "image"
    attachment: NexusImageAttachmentRef


def validate_image_bytes(data: bytes, declared_mime_type: str) -> str:
    """Validate size, supported MIME and file signature; return SHA-256.

    MIME headers alone are untrusted. SVG and unknown formats are deliberately
    excluded because they can carry active content or parser-specific payloads.
    """
    if not isinstance(data, bytes):
        raise NexusImageAttachmentError("Image payload must be bytes")
    if not 1 <= len(data) <= MAX_IMAGE_ATTACHMENT_BYTES:
        raise NexusImageAttachmentError("Image payload is empty or exceeds the 10 MiB limit")
    if not isinstance(declared_mime_type, str) or declared_mime_type not in _SIGNATURES:
        raise NexusImageAttachmentError("Image MIME type is not supported")

    if declared_mime_type == "image/webp":
        matches = (
            len(data) >= 12
            and data[:4] == b"RIFF"
            and data[8:12] == b"WEBP"
        )
    else:
        matches = any(data.startswith(signature) for signature in _SIGNATURES[declared_mime_type])
    if not matches:
        raise NexusImageAttachmentError("Image bytes do not match the declared MIME type")
    return hashlib.sha256(data).hexdigest()


def validate_image_attachment_batch(
    attachments: list[NexusImageAttachmentRef],
) -> list[NexusImageAttachmentRef]:
    """Validate count and uniqueness before resolving references to stored bytes."""
    if not isinstance(attachments, list):
        raise NexusImageAttachmentError("attachments must be a list")
    if len(attachments) > MAX_IMAGE_ATTACHMENTS_PER_MESSAGE:
        raise NexusImageAttachmentError("A message may contain at most 8 images")
    if any(not isinstance(item, NexusImageAttachmentRef) for item in attachments):
        raise NexusImageAttachmentError("Each image attachment must be a validated reference")
    ids = [item.attachment_id for item in attachments]
    if len(ids) != len(set(ids)):
        raise NexusImageAttachmentError("Duplicate image attachment references are not allowed")
    return attachments



def validate_image_reference_matches_payload(
    data: bytes,
    declared_mime_type: str,
    reference: NexusImageAttachmentRef,
) -> None:
    """Bind persisted metadata to the exact bytes before model-side resolution.

    This is an integrity check, not an ownership check or malware scan. Callers
    must separately verify the attachment's tenant/project/conversation/owner
    fields and require a clean scanner verdict.
    """
    if not isinstance(reference, NexusImageAttachmentRef):
        raise NexusImageAttachmentError("A validated image reference is required")
    digest = validate_image_bytes(data, declared_mime_type)
    if (
        reference.mime_type != declared_mime_type
        or reference.byte_size != len(data)
        or reference.sha256 != digest
    ):
        raise NexusImageAttachmentError("Image reference metadata does not match the stored payload")
