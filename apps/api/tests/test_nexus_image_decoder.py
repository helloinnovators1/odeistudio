from io import BytesIO

import pytest

pytest.importorskip("PIL")

from PIL import Image

from odei_api.services.nexus_attachments import NexusImageAttachmentError
from odei_api.services.nexus_image_decoder import (
    MAX_DECODED_IMAGE_PIXELS,
    decode_image_metadata,
)


def make_image(fmt: str, size: tuple[int, int] = (3, 2)) -> bytes:
    stream = BytesIO()
    Image.new("RGB", size, (12, 34, 56)).save(stream, format=fmt)
    return stream.getvalue()


@pytest.mark.parametrize(
    ("mime", "fmt"),
    [
        ("image/jpeg", "JPEG"),
        ("image/png", "PNG"),
        ("image/webp", "WEBP"),
        ("image/gif", "GIF"),
    ],
)
def test_decoder_returns_server_derived_dimensions(mime: str, fmt: str) -> None:
    metadata = decode_image_metadata(make_image(fmt), mime)
    assert (metadata.width, metadata.height) == (3, 2)
    assert metadata.format == fmt
    assert metadata.frame_count == 1


def test_decoder_rejects_mime_format_mismatch() -> None:
    with pytest.raises(NexusImageAttachmentError, match="MIME"):
        decode_image_metadata(make_image("PNG"), "image/jpeg")


def test_decoder_rejects_truncated_image() -> None:
    payload = make_image("PNG")[:20]
    with pytest.raises(NexusImageAttachmentError, match="safely decoded"):
        decode_image_metadata(payload, "image/png")


def test_decoder_rejects_excessive_decoded_pixels(monkeypatch) -> None:
    # Lower the policy ceiling in the test so no large allocation is needed.
    monkeypatch.setattr(
        "odei_api.services.nexus_image_decoder.MAX_DECODED_IMAGE_PIXELS", 4,
    )
    with pytest.raises(NexusImageAttachmentError, match="dimensions"):
        decode_image_metadata(make_image("PNG", (3, 2)), "image/png")


def test_decoder_policy_has_a_bounded_pixel_ceiling() -> None:
    assert MAX_DECODED_IMAGE_PIXELS <= 40_000_000


def test_decoder_rejects_animated_gif() -> None:
    stream = BytesIO()
    first = Image.new("RGB", (2, 2), (0, 0, 0))
    second = Image.new("RGB", (2, 2), (255, 255, 255))
    first.save(stream, format="GIF", save_all=True, append_images=[second], duration=100, loop=0)
    with pytest.raises(NexusImageAttachmentError, match="Animated"):
        decode_image_metadata(stream.getvalue(), "image/gif")
