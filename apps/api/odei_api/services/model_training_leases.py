"""MongoDB-backed distributed training-worker leases.

Fencing counters are durable per job and are never deleted. Claims are atomic:
only an absent or expired lease can be replaced, and a unique job index turns
concurrent claims against a live lease into a conflict.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError


class TrainingLeaseError(RuntimeError):
    """Lease claim, renewal or fencing validation failed."""


@dataclass(frozen=True)
class TrainingLease:
    job_id: str
    owner_id: str
    fencing_token: int
    expires_at: datetime


def _utc(value: datetime | None) -> datetime:
    if value is None:
        return datetime.now(timezone.utc)
    if value.tzinfo is None:
        raise TrainingLeaseError("lease timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


def _ttl(value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 3600:
        raise TrainingLeaseError("lease TTL must be between 1 and 3600 seconds")


class MongoTrainingLeaseStore:
    """Shared multi-worker lease store; every side effect must validate its token."""

    def __init__(self, collection: Any):
        self.collection = collection

    async def initialize(self) -> None:
        await self.collection.create_index("job_id", unique=True)
        await self.collection.create_index("expires_at")

    async def claim(
        self, *, job_id: str, owner_id: str, ttl_seconds: int = 60,
        now: datetime | None = None,
    ) -> TrainingLease:
        _ttl(ttl_seconds)
        if not job_id or len(job_id) > 128 or not owner_id or len(owner_id) > 128:
            raise TrainingLeaseError("invalid lease identity")
        current = _utc(now)
        expires = current + timedelta(seconds=ttl_seconds)
        try:
            record = await self.collection.find_one_and_update(
                {
                    "job_id": job_id,
                    "$or": [
                        {"expires_at": {"$lte": current}},
                        {"expires_at": {"$exists": False}},
                    ],
                },
                [{
                    "$set": {
                        "job_id": job_id,
                        "owner_id": owner_id,
                        "fencing_token": {
                            "$add": [{"$ifNull": ["$fencing_token", 0]}, 1]
                        },
                        "expires_at": expires,
                        "updated_at": current,
                    }
                }],
                upsert=True,
                return_document=ReturnDocument.AFTER,
            )
        except DuplicateKeyError as exc:
            raise TrainingLeaseError("job already has an active worker lease") from exc
        if not record:
            raise TrainingLeaseError("lease claim did not return a persisted record")
        return TrainingLease(
            job_id=job_id, owner_id=owner_id,
            fencing_token=record["fencing_token"], expires_at=record["expires_at"],
        )

    async def renew(
        self, lease: TrainingLease, *, ttl_seconds: int = 60,
        now: datetime | None = None,
    ) -> TrainingLease:
        _ttl(ttl_seconds)
        current = _utc(now)
        expires = current + timedelta(seconds=ttl_seconds)
        result = await self.collection.update_one(
            {
                "job_id": lease.job_id, "owner_id": lease.owner_id,
                "fencing_token": lease.fencing_token, "expires_at": {"$gt": current},
            },
            {"$set": {"expires_at": expires, "updated_at": current}},
        )
        if result.matched_count != 1:
            raise TrainingLeaseError("lease lost; stale worker is fenced")
        return TrainingLease(
            job_id=lease.job_id, owner_id=lease.owner_id,
            fencing_token=lease.fencing_token, expires_at=expires,
        )

    async def assert_current(
        self, lease: TrainingLease, *, now: datetime | None = None,
    ) -> None:
        current = _utc(now)
        record = await self.collection.find_one(
            {
                "job_id": lease.job_id, "owner_id": lease.owner_id,
                "fencing_token": lease.fencing_token, "expires_at": {"$gt": current},
            },
            {"_id": 1},
        )
        if record is None:
            raise TrainingLeaseError("lease lost; stale worker is fenced")

    async def release(
        self, lease: TrainingLease, *, now: datetime | None = None,
    ) -> None:
        current = _utc(now)
        result = await self.collection.update_one(
            {
                "job_id": lease.job_id, "owner_id": lease.owner_id,
                "fencing_token": lease.fencing_token, "expires_at": {"$gt": current},
            },
            {"$set": {"expires_at": current, "updated_at": current}},
        )
        if result.matched_count != 1:
            raise TrainingLeaseError("cannot release a lease not owned by this worker")
