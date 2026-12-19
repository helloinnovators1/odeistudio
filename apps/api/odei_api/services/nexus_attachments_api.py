"""Authenticated upload and metadata endpoints for quarantined NEXUS images."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from pymongo.errors import PyMongoError

from odei_api.config import get_settings
from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.nexus_attachments import (
    MAX_IMAGE_ATTACHMENT_BYTES,
    NexusImageAttachmentError,
    validate_image_bytes,
)
from odei_api.services.nexus_conversations import _audit, _context
from odei_api.services.nexus_malware_scanner import MAX_SCANNER_SIGNATURE_AGE_SECONDS

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter()
principal_dependency = Depends(get_current_principal)


def _model_usable(document: dict) -> bool:
    if document.get("scan_status") != "clean":
        return False
    updated_at = document.get("scanner_signature_updated_at")
    if not isinstance(updated_at, datetime):
        return False
    if updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=timezone.utc)
    age = (datetime.now(timezone.utc) - updated_at).total_seconds()
    return -300 <= age <= MAX_SCANNER_SIGNATURE_AGE_SECONDS


async def _conversation(request: Request, organization_id: str, project_id: str,
                        conversation_id: str, principal: Principal):
    store = await _context(request, organization_id, project_id, principal)
    try:
        document = await store.get_for_owner(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            conversation_id=conversation_id,
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "CONVERSATION_READ_FAILED",
            "message": "Conversation authorization is temporarily unavailable.",
        }) from exc
    if document is None:
        raise HTTPException(status_code=404, detail={
            "code": "CONVERSATION_NOT_FOUND", "message": "Conversation was not found.",
        })
    media_store = getattr(request.app.state, "nexus_attachment_store", None)
    if media_store is None:
        raise HTTPException(status_code=503, detail={
            "code": "ATTACHMENT_STORE_UNAVAILABLE",
            "message": "Private attachment storage is not configured.",
        })
    return media_store


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/conversations/{{conversation_id}}/attachments",
    tags=["nexus"],
)
async def upload_image_attachment(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    conversation_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    media_store = await _conversation(
        request, organization_id, project_id, conversation_id, principal,
    )
    content_encoding = request.headers.get("content-encoding", "identity").strip().lower()
    if content_encoding not in ("", "identity"):
        raise HTTPException(status_code=415, detail={
            "code": "UNSUPPORTED_CONTENT_ENCODING",
            "message": "Compressed request bodies are not accepted for image uploads.",
        })
    content_length = request.headers.get("content-length")
    if content_length is not None:
        if not content_length.isascii() or not content_length.isdecimal():
            raise HTTPException(status_code=400, detail={
                "code": "INVALID_CONTENT_LENGTH", "message": "Content-Length is invalid.",
            })
        if int(content_length) > MAX_IMAGE_ATTACHMENT_BYTES:
            raise HTTPException(status_code=413, detail={
                "code": "IMAGE_TOO_LARGE", "message": "Image exceeds the 10 MiB limit.",
            })
    mime_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if mime_type not in {"image/jpeg", "image/png", "image/webp", "image/gif"}:
        raise HTTPException(status_code=415, detail={
            "code": "UNSUPPORTED_IMAGE_TYPE", "message": "Image MIME type is not supported.",
        })
    chunks: list[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > MAX_IMAGE_ATTACHMENT_BYTES:
            raise HTTPException(status_code=413, detail={
                "code": "IMAGE_TOO_LARGE", "message": "Image exceeds the 10 MiB limit.",
            })
        chunks.append(chunk)
    payload = b"".join(chunks)
    if content_length is not None and len(payload) != int(content_length):
        raise HTTPException(status_code=400, detail={
            "code": "CONTENT_LENGTH_MISMATCH",
            "message": "Content-Length does not match the received image bytes.",
        })
    try:
        digest = validate_image_bytes(payload, mime_type)
    except NexusImageAttachmentError as exc:
        raise HTTPException(status_code=422, detail={
            "code": "INVALID_IMAGE", "message": str(exc),
        }) from exc
    attachment_id = uuid4().hex
    try:
        await media_store.create_quarantined(
            attachment_id=attachment_id,
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            mime_type=mime_type, byte_size=len(payload), sha256=digest,
            payload=payload,
        )
    except PyMongoError as exc:
        logger.error("NEXUS attachment persistence failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail={
            "code": "ATTACHMENT_STORE_UNAVAILABLE",
            "message": "Image upload could not be persisted.",
        }) from exc
    await _audit(
        request, principal, organization_id, project_id,
        "nexus.attachment.upload", "success", conversation_id,
        {"attachment_id": attachment_id, "byte_size": len(payload), "mime_type": mime_type,
         "scan_status": "quarantined"},
    )
    return {
        "attachment_id": attachment_id,
        "mime_type": mime_type,
        "byte_size": len(payload),
        "sha256": digest,
        "scan_status": "quarantined",
        "model_usable": False,
    }


@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/conversations/{{conversation_id}}/attachments",
    tags=["nexus"],
)
async def list_image_attachments(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    conversation_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    media_store = await _conversation(
        request, organization_id, project_id, conversation_id, principal,
    )
    try:
        documents = await media_store.list_for_owner(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
            limit=8,
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "ATTACHMENT_LIST_FAILED",
            "message": "Attachment metadata is temporarily unavailable.",
        }) from exc
    return {
        "attachments": [{
            "attachment_id": document["attachment_id"],
            "mime_type": document["mime_type"],
            "byte_size": document["byte_size"],
            "sha256": document["sha256"],
            "scan_status": document["scan_status"],
            "model_usable": _model_usable(document),
            **({
                "width": document["decoded_width"],
                "height": document["decoded_height"],
            } if _model_usable(document) else {}),
        } for document in documents],
    }


@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/conversations/{{conversation_id}}/attachments/{{attachment_id}}",
    tags=["nexus"],
)
async def get_image_attachment_metadata(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    conversation_id: str = Path(min_length=1, max_length=128),
    attachment_id: str = Path(min_length=16, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    media_store = await _conversation(
        request, organization_id, project_id, conversation_id, principal,
    )
    try:
        document = await media_store.get_for_owner(
            attachment_id=attachment_id, organization_id=organization_id,
            project_id=project_id, conversation_id=conversation_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "ATTACHMENT_READ_FAILED",
            "message": "Attachment metadata is temporarily unavailable.",
        }) from exc
    if document is None:
        raise HTTPException(status_code=404, detail={
            "code": "ATTACHMENT_NOT_FOUND", "message": "Attachment was not found.",
        })
    return {
        "attachment_id": document["attachment_id"],
        "mime_type": document["mime_type"],
        "byte_size": document["byte_size"],
        "sha256": document["sha256"],
        "scan_status": document["scan_status"],
        "model_usable": document["scan_status"] == "clean",
        **({
            "width": document["decoded_width"],
            "height": document["decoded_height"],
        } if document["scan_status"] == "clean" else {}),
    }


@router.delete(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/nexus/conversations/{{conversation_id}}/attachments/{{attachment_id}}",
    tags=["nexus"],
)
async def delete_image_attachment(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    conversation_id: str = Path(min_length=1, max_length=128),
    attachment_id: str = Path(min_length=16, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    media_store = await _conversation(
        request, organization_id, project_id, conversation_id, principal,
    )
    try:
        deleted = await media_store.delete_for_owner(
            attachment_id=attachment_id, organization_id=organization_id,
            project_id=project_id, conversation_id=conversation_id,
            owner_issuer=principal.issuer, owner_subject=principal.subject,
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "ATTACHMENT_DELETE_FAILED",
            "message": "Attachment deletion is temporarily unavailable.",
        }) from exc
    if not deleted:
        raise HTTPException(status_code=404, detail={
            "code": "ATTACHMENT_NOT_FOUND", "message": "Attachment was not found.",
        })
    await _audit(
        request, principal, organization_id, project_id,
        "nexus.attachment.delete", "success", conversation_id,
        {"attachment_id": attachment_id},
    )
    return {"attachment_id": attachment_id, "deleted": True}
