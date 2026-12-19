import hashlib

import pytest
from pydantic import ValidationError

from odei_api.services.nexus_attachments import (
    NexusImageAttachmentError,
    NexusImageAttachmentRef,
    validate_image_attachment_batch,
    validate_image_bytes,
)


def test_validates_png_signature_and_returns_digest() -> None:
    payload = b"\x89PNG\r\n\x1a\n" + b"test"
    assert validate_image_bytes(payload, "image/png") == hashlib.sha256(payload).hexdigest()


@pytest.mark.parametrize(
    ("payload", "mime"),
    [
        (b"not an image", "image/png"),
        (b"<svg></svg>", "image/svg+xml"),
        (b"GIF89a", "image/jpeg"),
        (b"RIFFxxxxWAVE", "image/webp"),
        (b"", "image/png"),
    ],
)
def test_rejects_mismatched_or_unsupported_image_payload(payload: bytes, mime: str) -> None:
    with pytest.raises(NexusImageAttachmentError):
        validate_image_bytes(payload, mime)


def test_rejects_oversized_image() -> None:
    with pytest.raises(NexusImageAttachmentError, match="10 MiB"):
        validate_image_bytes(b"\x89PNG\r\n\x1a\n" + b"x" * (10 * 1024 * 1024), "image/png")


def make_ref(attachment_id: str) -> NexusImageAttachmentRef:
    return NexusImageAttachmentRef(
        attachment_id=attachment_id,
        mime_type="image/png",
        byte_size=12,
        sha256="a" * 64,
        width=1,
        height=1,
    )


def test_message_reference_rejects_storage_urls_and_extra_fields() -> None:
    with pytest.raises(ValidationError):
        NexusImageAttachmentRef(
            attachment_id="attachment_123456",
            mime_type="image/png",
            byte_size=12,
            sha256="a" * 64,
            width=1,
            height=1,
            url="https://example.invalid/image.png",
        )


def test_message_reference_rejects_invalid_hash_and_dimensions() -> None:
    with pytest.raises(ValidationError):
        NexusImageAttachmentRef(
            attachment_id="attachment_123456",
            mime_type="image/png",
            byte_size=12,
            sha256="not-a-hash",
            width=1,
            height=1,
        )


def test_batch_enforces_unique_ids_and_limit() -> None:
    first = make_ref("attachment_123456")
    with pytest.raises(NexusImageAttachmentError, match="Duplicate"):
        validate_image_attachment_batch([first, first])
    refs = [make_ref(f"attachment_{index:08d}") for index in range(9)]
    with pytest.raises(NexusImageAttachmentError, match="at most 8"):
        validate_image_attachment_batch(refs)


@pytest.mark.parametrize(
    ("payload", "mime"),
    [
        (b"\xff\xd8\xff" + b"jpeg-data", "image/jpeg"),
        (b"RIFF" + b"xxxx" + b"WEBP" + b"webp-data", "image/webp"),
        (b"GIF89a" + b"gif-data", "image/gif"),
    ],
)
def test_accepts_supported_image_signatures(payload: bytes, mime: str) -> None:
    assert validate_image_bytes(payload, mime) == hashlib.sha256(payload).hexdigest()


def test_rejects_non_string_mime_type() -> None:
    with pytest.raises(NexusImageAttachmentError, match="not supported"):
        validate_image_bytes(b"\x89PNG\r\n\x1a\n", ["image/png"])


def test_batch_rejects_unvalidated_items() -> None:
    with pytest.raises(NexusImageAttachmentError, match="validated reference"):
        validate_image_attachment_batch([{"attachment_id": "attachment_123456"}])



def test_reference_must_match_exact_payload_size_mime_and_digest() -> None:
    payload = b"\\x89PNG\\r\\n\\x1a\\n" + b"actual"
    digest = hashlib.sha256(payload).hexdigest()
    from odei_api.services.nexus_attachments import validate_image_reference_matches_payload

    reference = NexusImageAttachmentRef(
        attachment_id="attachment_123456",
        mime_type="image/png",
        byte_size=len(payload),
        sha256=digest,
        width=1,
        height=1,
    )
    validate_image_reference_matches_payload(payload, "image/png", reference)

    with pytest.raises(NexusImageAttachmentError, match="does not match"):
        validate_image_reference_matches_payload(payload + b"x", "image/png", reference)

    with pytest.raises(NexusImageAttachmentError, match="does not match"):
        validate_image_reference_matches_payload(payload, "image/gif", reference)
