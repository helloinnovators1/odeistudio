"""Resource-bounded, server-side decoding for quarantined NEXUS images.

This module validates and decodes bytes in-process for tests and controlled
worker use. It does NOT scan for malware, promote quarantine records, or make
attachments model-usable. Production callers must run it in an isolated worker
with OS-level memory/CPU limits and retain the quarantine state on any error.
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass
from io import BytesIO

from PIL import Image, UnidentifiedImageError

from odei_api.services.nexus_attachments import (
    MAX_IMAGE_DIMENSION,
    NexusImageAttachmentError,
    validate_image_bytes,
)

MAX_DECODED_IMAGE_PIXELS = 40_000_000
_FORMAT_BY_MIME = {
    "image/jpeg": "JPEG",
    "image/png": "PNG",
    "image/webp": "WEBP",
    "image/gif": "GIF",
}


@dataclass(frozen=True, slots=True)
class DecodedImageMetadata:
    """Dimensions and canonical format derived from the decoded image."""

    width: int
    height: int
    format: str
    frame_count: int


def decode_image_metadata(payload: bytes, mime_type: str) -> DecodedImageMetadata:
    """Fully decode a bounded image and return trusted server-derived metadata.

    Animated files are rejected for now: the current chat image contract is a
    single still image, and decoding only one frame could hide content in later
    frames. SVG and all non-raster/unknown formats are rejected upstream.
    """
    validate_image_bytes(payload, mime_type)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(payload)) as probe:
                image_format = probe.format
                width, height = probe.size
                frame_count = getattr(probe, "n_frames", 1)
                if image_format != _FORMAT_BY_MIME[mime_type]:
                    raise NexusImageAttachmentError(
                        "Decoded image format does not match the declared MIME type"
                    )
                if (
                    width < 1 or height < 1
                    or width > MAX_IMAGE_DIMENSION
                    or height > MAX_IMAGE_DIMENSION
                    or width * height > MAX_DECODED_IMAGE_PIXELS
                ):
                    raise NexusImageAttachmentError(
                        "Decoded image dimensions exceed the configured safety limit"
                    )
                if frame_count != 1:
                    raise NexusImageAttachmentError(
                        "Animated images are not supported by the still-image decoder"
                    )
                probe.verify()

            # verify() checks structure without fully decoding pixels. Reopen
            # and load to force actual raster decoding after all header limits.
            with Image.open(BytesIO(payload)) as decoded:
                decoded.load()
                if decoded.size != (width, height) or decoded.format != image_format:
                    raise NexusImageAttachmentError(
                        "Image metadata changed during safe decoding"
                    )
        return DecodedImageMetadata(
            width=width, height=height, format=image_format, frame_count=frame_count,
        )
    except NexusImageAttachmentError:
        raise
    except (
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        UnidentifiedImageError,
        OSError,
        SyntaxError,
        ValueError,
    ) as exc:
        raise NexusImageAttachmentError(
            "Image could not be safely decoded"
        ) from exc
