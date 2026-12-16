"""Durable, tenant-scoped model-training job metadata and guarded transitions.

This service schedules metadata only. It does not execute training or provision compute.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from pydantic import BaseModel, ConfigDict, Field, StrictStr
from pymongo import ReturnDocument
from pymongo.errors import PyMongoError

from odei_api.config import get_settings
from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.model_training import _authorize_training_project, _audit_dataset_event

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter()
principal_dependency = Depends(get_current_principal)

JobState = Literal[
    "draft", "validating", "queued", "provisioning", "running",
    "checkpointing", "completed", "failed", "cancelled", "expired",
    "budget_exceeded", "interrupted",
]
_ALLOWED_TRANSITIONS = {
    "draft": {"validating", "cancelled"},
    "validating": {"queued", "failed", "cancelled"},
    "queued": {"provisioning", "cancelled", "expired", "budget_exceeded"},
    "provisioning": {"running", "failed", "cancelled", "interrupted", "budget_exceeded"},
    "running": {"checkpointing", "completed", "failed", "cancelled", "interrupted", "budget_exceeded"},
    "checkpointing": {"running", "failed", "cancelled", "interrupted"},
    "interrupted": {"queued", "cancelled", "expired"},
}
_TERMINAL_STATES = {"completed", "failed", "cancelled", "expired", "budget_exceeded"}


class TrainingJobCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    dataset_id: StrictStr = Field(min_length=1, max_length=64)
    base_model_id: StrictStr = Field(min_length=1, max_length=256)
    base_model_revision: StrictStr = Field(min_length=1, max_length=256)
    method: Literal["lora_sft", "qlora_sft"]
    recipe_id: StrictStr = Field(min_length=1, max_length=128)
    max_runtime_minutes: int = Field(default=60, ge=1, le=1_440)
    max_cost_usd: float = Field(default=5.0, gt=0, le=10_000)
    requested_accelerator: Literal["cpu", "cuda", "rocm", "auto"] = "auto"


class TrainingJobTransitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target_state: Literal["validating", "queued", "cancelled"]
    expected_version: int = Field(ge=1)


class MongoTrainingJobStore:
    def __init__(self, collection):
        self.collection = collection

    async def initialize(self) -> None:
        await self.collection.create_index(
            [("organization_id", 1), ("project_id", 1), ("created_at", -1)]
        )
        await self.collection.create_index(
            [("organization_id", 1), ("job_id", 1)], unique=True
        )
        await self.collection.create_index(
            [("organization_id", 1), ("project_id", 1), ("state", 1), ("created_at", 1)]
        )

    async def create(self, record: dict) -> None:
        await self.collection.insert_one(record)

    async def get(self, organization_id: str, project_id: str, job_id: str) -> dict | None:
        return await self.collection.find_one({
            "organization_id": organization_id,
            "project_id": project_id,
            "job_id": job_id,
        })

    async def list(self, organization_id: str, project_id: str, limit: int, cursor: str | None) -> list[dict]:
        query = {"organization_id": organization_id, "project_id": project_id}
        if cursor:
            query["job_id"] = {"$lt": cursor}
        return await self.collection.find(query).sort("job_id", -1).limit(limit).to_list(length=limit)

    async def transition(
        self, *, organization_id: str, project_id: str, job_id: str,
        expected_version: int, from_states: list[str], target_state: str,
        updated_at: datetime,
    ) -> dict | None:
        return await self.collection.find_one_and_update(
            {
                "organization_id": organization_id,
                "project_id": project_id,
                "job_id": job_id,
                "version": expected_version,
                "state": {"$in": from_states},
            },
            {"$set": {"state": target_state, "updated_at": updated_at},
             "$inc": {"version": 1}},
            return_document=ReturnDocument.AFTER,
        )


def _job_response(record: dict) -> dict:
    return {
        "job_id": record["job_id"],
        "organization_id": record["organization_id"],
        "project_id": record["project_id"],
        "dataset_id": record["dataset_id"],
        "base_model_id": record["base_model_id"],
        "base_model_revision": record["base_model_revision"],
        "method": record["method"],
        "recipe_id": record["recipe_id"],
        "resource_request": record["resource_request"],
        "budget": record["budget"],
        "state": record["state"],
        "version": record["version"],
        "created_at": record["created_at"].isoformat(),
        "updated_at": record["updated_at"].isoformat(),
    }


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/model-training/jobs",
    tags=["model-training"], status_code=201,
)
async def create_training_job(
    payload: TrainingJobCreateRequest, request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    await _authorize_training_project(request, organization_id, project_id, principal)
    database = request.app.state.mongo_database
    dataset = await database["model_training_datasets"].find_one({
        "organization_id": organization_id, "project_id": project_id,
        "dataset_id": payload.dataset_id, "status": "draft",
        "permitted_purposes": "training",
    })
    if dataset is None:
        raise HTTPException(status_code=422, detail={"code": "TRAINING_DATASET_NOT_FOUND_OR_NOT_AUTHORIZED"})
    store = getattr(request.app.state, "model_training_job_store", None)
    audit = getattr(request.app.state, "audit_event_store", None)
    if store is None or audit is None:
        raise HTTPException(status_code=503, detail={"code": "MODEL_TRAINING_STORAGE_UNAVAILABLE"})
    now = datetime.now(timezone.utc)
    job_id = uuid4().hex
    record = {
        "job_id": job_id, "organization_id": organization_id, "project_id": project_id,
        "dataset_id": payload.dataset_id,
        "base_model_id": payload.base_model_id,
        "base_model_revision": payload.base_model_revision,
        "method": payload.method, "recipe_id": payload.recipe_id,
        "resource_request": {"accelerator": payload.requested_accelerator},
        "budget": {"max_runtime_minutes": payload.max_runtime_minutes, "max_cost_usd": payload.max_cost_usd},
        "requested_by": {"issuer": principal.issuer, "subject": principal.subject},
        "state": "draft", "version": 1, "schema_version": 1,
        "created_at": now, "updated_at": now,
    }
    try:
        await store.create(record)
        await audit.append(
            organization_id=organization_id, actor_issuer=principal.issuer,
            actor_subject=principal.subject, action="model.job.create",
            target_type="model_training_job", target_id=job_id, outcome="success",
            request_id=uuid4().hex,
            metadata={"project_id": project_id, "dataset_id": payload.dataset_id, "method": payload.method},
        )
    except PyMongoError as exc:
        logger.warning("Training job creation failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail={"code": "MODEL_TRAINING_STORAGE_UNAVAILABLE"}) from exc
    return _job_response(record)


@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/model-training/jobs",
    tags=["model-training"],
)
async def list_training_jobs(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    limit: int = Query(default=50, ge=1, le=100),
    cursor: str | None = Query(default=None, min_length=1, max_length=64),
    principal: Principal = principal_dependency,
) -> dict:
    await _authorize_training_project(request, organization_id, project_id, principal)
    store = getattr(request.app.state, "model_training_job_store", None)
    if store is None:
        raise HTTPException(status_code=503, detail={"code": "MODEL_TRAINING_STORAGE_UNAVAILABLE"})
    records = await store.list(organization_id, project_id, limit, cursor)
    return {"items": [_job_response(item) for item in records],
            "next_cursor": records[-1]["job_id"] if len(records) == limit else None}


@router.post(
    f"{settings.api_prefix}/organizations/{{organization_id}}/projects/{{project_id}}/model-training/jobs/{{job_id}}/transitions",
    tags=["model-training"],
)
async def transition_training_job(
    payload: TrainingJobTransitionRequest, request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    project_id: str = Path(min_length=1, max_length=128),
    job_id: str = Path(min_length=1, max_length=64),
    principal: Principal = principal_dependency,
) -> dict:
    await _authorize_training_project(request, organization_id, project_id, principal)
    store = getattr(request.app.state, "model_training_job_store", None)
    audit = getattr(request.app.state, "audit_event_store", None)
    if store is None or audit is None:
        raise HTTPException(status_code=503, detail={"code": "MODEL_TRAINING_STORAGE_UNAVAILABLE"})
    current = await store.get(organization_id, project_id, job_id)
    if current is None:
        raise HTTPException(status_code=404, detail={"code": "TRAINING_JOB_NOT_FOUND"})
    current_state = current["state"]
    if payload.target_state not in _ALLOWED_TRANSITIONS.get(current_state, set()):
        raise HTTPException(status_code=409, detail={
            "code": "INVALID_TRAINING_JOB_TRANSITION", "current_state": current_state,
            "target_state": payload.target_state,
        })
    updated = await store.transition(
        organization_id=organization_id, project_id=project_id, job_id=job_id,
        expected_version=payload.expected_version, from_states=[current_state],
        target_state=payload.target_state, updated_at=datetime.now(timezone.utc),
    )
    if updated is None:
        raise HTTPException(status_code=409, detail={"code": "TRAINING_JOB_VERSION_CONFLICT"})
    try:
        await audit.append(
            organization_id=organization_id, actor_issuer=principal.issuer,
            actor_subject=principal.subject, action="model.job.transition",
            target_type="model_training_job", target_id=job_id, outcome="success",
            request_id=uuid4().hex,
            metadata={"project_id": project_id, "from_state": current_state,
                      "to_state": payload.target_state, "version": updated["version"]},
        )
    except PyMongoError as exc:
        logger.error("Training job transitioned but audit append failed for %s", job_id)
        raise HTTPException(status_code=503, detail={"code": "TRAINING_JOB_AUDIT_INCOMPLETE"}) from exc
    return _job_response(updated)
