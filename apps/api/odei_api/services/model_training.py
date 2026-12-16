"""Governed dataset metadata API for the ODEI model-training platform.

This first slice deliberately registers metadata only: it never downloads data,
starts a training process, or treats chat history as training data.
"""
from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from pydantic import BaseModel, ConfigDict, Field, StrictStr, model_validator
from pymongo.errors import DuplicateKeyError, PyMongoError

from odei_api.config import get_settings
from odei_api.security.auth import Principal, get_current_principal, require_organization_membership
from odei_api.services.project_access import require_project_access

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter()
principal_dependency = Depends(get_current_principal)


class DatasetCreateRequest(BaseModel):
    """Metadata-only registration; data bytes are handled by a separate ingestion worker."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: StrictStr = Field(min_length=1, max_length=120)
    description: StrictStr = Field(default="", max_length=2_000)
    source_kind: Literal["owned", "licensed", "public", "user_contributed"]
    source_reference: StrictStr = Field(min_length=1, max_length=1_024)
    license_id: StrictStr = Field(min_length=1, max_length=128)
    permitted_purposes: list[Literal["training", "validation", "evaluation"]] = Field(min_length=1, max_length=3)
    consent_reference: StrictStr | None = Field(default=None, max_length=256)
    retention_days: int = Field(default=365, ge=1, le=3_650)

    @model_validator(mode="after")
    def require_user_contribution_consent(self):
        if self.source_kind == "user_contributed" and not (
            isinstance(self.consent_reference, str) and self.consent_reference.strip()
        ):
            raise ValueError("user-contributed datasets require an explicit consent reference")
        return self


def _fingerprint_payload(payload: DatasetCreateRequest) -> str:
    # Stable fingerprint of declared provenance metadata, not of dataset contents.
    import json
    canonical = json.dumps(payload.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class MongoTrainingDatasetStore:
    """Tenant/project-scoped metadata store; intentionally no raw-data or artifact writes."""

    def __init__(self, collection):
        self.collection = collection

    async def initialize(self) -> None:
        await self.collection.create_index(
            [("organization_id", 1), ("project_id", 1), ("created_at", -1)]
        )
        await self.collection.create_index(
            [("organization_id", 1), ("dataset_id", 1)], unique=True
        )
        await self.collection.create_index(
            [("organization_id", 1), ("project_id", 1), ("provenance_fingerprint", 1)]
        )

    async def create(self, document: dict) -> dict:
        await self.collection.insert_one(document)
        return document

    async def list_for_project(
        self, *, organization_id: str, project_id: str, limit: int, cursor: str | None
    ) -> list[dict]:
        query = {"organization_id": organization_id, "project_id": project_id}
        if cursor:
            query["dataset_id"] = {"$lt": cursor}
        records = await self.collection.find(query).sort("dataset_id", -1).limit(limit).to_list(length=limit)
        return records


async def _authorize_training_project(
    request: Request, organization_id: str, project_id: str, principal: Principal
) -> None:
    database = getattr(request.app.state, "mongo_database", None)
    if database is None:
        raise HTTPException(status_code=503, detail={
            "code": "MODEL_TRAINING_STORAGE_UNAVAILABLE",
            "message": "Model-training metadata storage is not configured.",
        })
    await require_organization_membership(
        database["organization_memberships"],
        principal=principal,
        organization_id=organization_id,
    )
    await require_project_access(
        database["projects"], database["project_memberships"],
        organization_id=organization_id, project_id=project_id,
        identity_issuer=principal.issuer, identity_subject=principal.subject,
    )


async def _audit_dataset_event(
    request: Request, principal: Principal, organization_id: str,
    dataset_id: str, outcome: str, metadata: dict,
) -> None:
    audit = getattr(request.app.state, "audit_event_store", None)
    if audit is None:
        raise HTTPException(status_code=503, detail={
            "code": "AUDIT_STORE_UNAVAILABLE", "message": "Audit storage is not available."
        })
    await audit.append(
        organization_id=organization_id,
        actor_issuer=principal.issuer,
        actor_subject=principal.subject,
        action="model.dataset.register",
        target_type="model_dataset",
        target_id=dataset_id,
        outcome=outcome,
        request_id=uuid4().hex,
        metadata=metadata,
    )


def _dataset_response(record: dict) -> dict:
    return {
        "dataset_id": record["dataset_id"],
        "organization_id": record["organization_id"],
        "project_id": record["project_id"],
        "name": record["name"],
        "description": record["description"],
        "source_kind": record["source_kind"],
        "license_id": record["license_id"],
        "permitted_purposes": record["permitted_purposes"],
        "retention_days": record["retention_days"],
        "provenance_fingerprint": record["provenance_fingerprint"],
        "status": record["status"],
        "created_at": record["created_at"].isoformat(),
    }


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/model-training/datasets",
    tags=["model-training"],
    status_code=201,
)
async def register_training_dataset(
    payload: DatasetCreateRequest,
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    """Register governed provenance metadata; this does not ingest or train on data."""
    if organization_id != organization_id.strip() or project_id != project_id.strip():
        raise HTTPException(status_code=422, detail={"code": "INVALID_RESOURCE_ID"})
    if len(set(payload.permitted_purposes)) != len(payload.permitted_purposes):
        raise HTTPException(status_code=422, detail={"code": "DUPLICATE_DATASET_PURPOSE"})
    if payload.source_kind == "user_contributed" and not payload.consent_reference:
        raise HTTPException(status_code=422, detail={
            "code": "DATASET_CONSENT_REQUIRED",
            "message": "User-contributed datasets require an explicit consent reference.",
        })
    try:
        await _authorize_training_project(request, organization_id, project_id, principal)
    except PyMongoError as exc:
        logger.warning("Model dataset project authorization failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail={"code": "PROJECT_STORE_UNAVAILABLE"}) from exc

    store = getattr(request.app.state, "model_training_dataset_store", None)
    if store is None:
        raise HTTPException(status_code=503, detail={"code": "MODEL_TRAINING_STORAGE_UNAVAILABLE"})
    now = datetime.now(timezone.utc)
    dataset_id = uuid4().hex
    document = {
        "dataset_id": dataset_id,
        "organization_id": organization_id,
        "project_id": project_id,
        "created_by": {"issuer": principal.issuer, "subject": principal.subject},
        **payload.model_dump(mode="json"),
        "provenance_fingerprint": _fingerprint_payload(payload),
        "status": "draft",
        "schema_version": 1,
        "created_at": now,
        "updated_at": now,
    }
    try:
        await _audit_dataset_event(
            request, principal, organization_id, dataset_id, "started",
            {"project_id": project_id, "source_kind": payload.source_kind,
             "purpose_count": len(payload.permitted_purposes)},
        )
        await store.create(document)
        await _audit_dataset_event(
            request, principal, organization_id, dataset_id, "success",
            {"project_id": project_id, "status": "draft"},
        )
    except HTTPException:
        raise
    except DuplicateKeyError as exc:
        raise HTTPException(status_code=409, detail={"code": "DATASET_ALREADY_EXISTS"}) from exc
    except PyMongoError as exc:
        logger.warning("Model dataset registration failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail={"code": "MODEL_TRAINING_STORAGE_UNAVAILABLE"}) from exc
    return _dataset_response(document)


@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/model-training/datasets",
    tags=["model-training"],
)
async def list_training_datasets(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    limit: int = Query(default=50, ge=1, le=100),
    cursor: str | None = Query(default=None, min_length=1, max_length=64),
    principal: Principal = principal_dependency,
) -> dict:
    """List only datasets belonging to the authorized organization/project."""
    try:
        await _authorize_training_project(request, organization_id, project_id, principal)
        store = getattr(request.app.state, "model_training_dataset_store", None)
        if store is None:
            raise HTTPException(status_code=503, detail={"code": "MODEL_TRAINING_STORAGE_UNAVAILABLE"})
        records = await store.list_for_project(
            organization_id=organization_id, project_id=project_id, limit=limit, cursor=cursor
        )
    except HTTPException:
        raise
    except PyMongoError as exc:
        logger.warning("Model dataset listing failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail={"code": "MODEL_TRAINING_STORAGE_UNAVAILABLE"}) from exc
    return {"items": [_dataset_response(record) for record in records],
            "next_cursor": records[-1]["dataset_id"] if len(records) == limit else None}
