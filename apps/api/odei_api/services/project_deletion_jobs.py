"""Durable, tenant-scoped project-deletion job state and worker leases."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from pymongo import ReturnDocument

from odei_api.services.project_lifecycle import begin_project_deletion

PROJECT_DELETION_PHASES = (
    "drain_execution_runs",
    "drain_parallel_jobs",
    "await_companion_barrier",
    "cleanup_snapshots",
    "cleanup_execution_artifacts",
    "cleanup_parallel_jobs",
    "cleanup_execution_runs",
    "cleanup_repository_index",
    "cleanup_merge_approvals",
    "cleanup_patch_proposals",
    "cleanup_conversations",
    "cleanup_tasks",
    "cleanup_repository_binding",
    "cleanup_project_memberships",
    "reconcile_resources",
    "cleanup_project_record",
    "finalize",
)


class ProjectDeletionJobConflict(RuntimeError):
    """A deletion request or worker transition no longer matches durable state."""


class MongoProjectDeletionJobStore:
    """Persist idempotent deletion requests, phase cursors, and fenced worker leases."""

    def __init__(self, collection: Any, client: Any, projects: Any, audit_store: Any):
        self._jobs = collection
        self._client = client
        self._projects = projects
        self._audit = audit_store

    async def initialize(self) -> None:
        await self._jobs.create_index(
            [("organization_id", 1), ("project_id", 1)], unique=True,
        )
        await self._jobs.create_index(
            [("organization_id", 1), ("idempotency_key", 1)], unique=True,
        )
        await self._jobs.create_index(
            [("status", 1), ("lease_expires_at", 1), ("requested_at", 1)],
        )

    async def request_in_transaction(
        self, *, organization_id: str, project_id: str,
        owner_issuer: str, owner_subject: str, idempotency_key: str,
        audit_event: dict[str, Any], session: Any,
    ) -> dict[str, Any]:
        """Tombstone project + persist job + audit atomically in caller transaction.

        Owner authorization is repeated in the transactional project read. An
        existing job is returned unchanged, making retries safe. The caller
        must resolve duplicate-key races by re-reading the tenant/project job.
        """
        if (
            not isinstance(organization_id, str) or not organization_id
            or organization_id != organization_id.strip() or len(organization_id) > 128
            or not isinstance(project_id, str) or not project_id
            or project_id != project_id.strip() or len(project_id) > 128
            or not isinstance(owner_issuer, str) or not owner_issuer
            or not isinstance(owner_subject, str) or not owner_subject
            or not isinstance(idempotency_key, str) or not 8 <= len(idempotency_key) <= 128
            or idempotency_key != idempotency_key.strip()
            or session is None
        ):
            raise ValueError("project deletion request arguments are invalid")
        existing = await self._jobs.find_one(
            {"organization_id": organization_id, "project_id": project_id},
            session=session,
        )
        if existing is not None:
            if (
                existing.get("idempotency_key") != idempotency_key
                or existing.get("requested_by_issuer") != owner_issuer
                or existing.get("requested_by_subject") != owner_subject
            ):
                raise ProjectDeletionJobConflict("project deletion is already requested")
            return existing

        if (
            not isinstance(audit_event, dict)
            or audit_event.get("organization_id") != organization_id
            or audit_event.get("actor_issuer") != owner_issuer
            or audit_event.get("actor_subject") != owner_subject
            or audit_event.get("action") != "project.deletion.request"
            or audit_event.get("target_type") != "project"
            or audit_event.get("target_id") != project_id
            or audit_event.get("outcome") != "success"
        ):
            raise ValueError("project deletion audit event is not bound to the verified owner")

        project = await self._projects.find_one(
            {"organization_id": organization_id, "project_id": project_id,
             "owner_issuer": owner_issuer, "owner_subject": owner_subject,
             "status": "active"},
            session=session,
        )
        if project is None:
            raise ProjectDeletionJobConflict("active project ownership could not be verified")
        await begin_project_deletion(
            self._projects, organization_id=organization_id,
            project_id=project_id, session=session,
        )
        now = datetime.now(timezone.utc)
        job = {
            "_id": uuid4().hex,
            "organization_id": organization_id,
            "project_id": project_id,
            "requested_by_issuer": owner_issuer,
            "requested_by_subject": owner_subject,
            "idempotency_key": idempotency_key,
            "status": "queued",
            "phase": PROJECT_DELETION_PHASES[0],
            "phase_cursor": None,
            "attempts": 0,
            "lease_owner": None,
            "lease_token": None,
            "lease_expires_at": None,
            "heartbeat_at": None,
            "last_error_code": None,
            "requested_at": now,
            "updated_at": now,
            "completed_at": None,
            "version": 1,
        }
        await self._jobs.insert_one(job, session=session)
        await self._audit.append(**audit_event, session=session)
        return job

    async def get(self, *, organization_id: str, project_id: str) -> dict[str, Any] | None:
        return await self._jobs.find_one({
            "organization_id": organization_id, "project_id": project_id,
        }, {"_id": 0, "lease_token": 0})

    async def claim_next(
        self, *, worker_id: str, lease_seconds: int = 60,
    ) -> dict[str, Any] | None:
        if (
            not isinstance(worker_id, str) or not worker_id
            or worker_id != worker_id.strip() or len(worker_id) > 128
            or isinstance(lease_seconds, bool) or not isinstance(lease_seconds, int)
            or not 10 <= lease_seconds <= 300
        ):
            raise ValueError("project deletion worker lease arguments are invalid")
        now = datetime.now(timezone.utc)
        token = uuid4().hex
        job = await self._jobs.find_one_and_update(
            {
                "$or": [
                    {"status": "queued"},
                    {"status": "running", "lease_expires_at": {"$lte": now}},
                    {"status": "running", "lease_expires_at": None},
                ],
            },
            {
                "$set": {
                    "status": "running", "lease_owner": worker_id,
                    "lease_token": token,
                    "lease_expires_at": now + timedelta(seconds=lease_seconds),
                    "heartbeat_at": now, "updated_at": now,
                },
                "$inc": {"attempts": 1, "version": 1},
            },
            sort=[("requested_at", 1)],
            return_document=ReturnDocument.AFTER,
        )
        return job

    async def heartbeat(
        self, *, job_id: str, organization_id: str, project_id: str,
        worker_id: str, lease_token: str, lease_seconds: int = 60,
    ) -> bool:
        if (
            isinstance(lease_seconds, bool) or not isinstance(lease_seconds, int)
            or not 10 <= lease_seconds <= 300
        ):
            raise ValueError("project deletion worker lease duration is invalid")
        now = datetime.now(timezone.utc)
        result = await self._jobs.update_one(
            {
                "_id": job_id, "organization_id": organization_id,
                "project_id": project_id, "status": "running",
                "lease_owner": worker_id, "lease_token": lease_token,
                "lease_expires_at": {"$gt": now},
            },
            {"$set": {
                "heartbeat_at": now,
                "lease_expires_at": now + timedelta(seconds=lease_seconds),
                "updated_at": now,
            }, "$inc": {"version": 1}},
        )
        return result.modified_count == 1

    async def advance(
        self, *, job_id: str, organization_id: str, project_id: str,
        worker_id: str, lease_token: str, expected_phase: str,
        next_phase: str, phase_receipt: dict[str, Any],
        phase_cursor: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if (
            expected_phase not in PROJECT_DELETION_PHASES
            or next_phase not in PROJECT_DELETION_PHASES
            or PROJECT_DELETION_PHASES.index(next_phase)
                != PROJECT_DELETION_PHASES.index(expected_phase) + 1
            or (phase_cursor is not None and not isinstance(phase_cursor, dict))
        ):
            raise ValueError("project deletion phase transition is invalid")
        if (
            not isinstance(phase_receipt, dict)
            or phase_receipt.get("organization_id") != organization_id
            or phase_receipt.get("project_id") != project_id
            or phase_receipt.get("job_id") != job_id
            or phase_receipt.get("phase") != expected_phase
            or phase_receipt.get("complete") is not True
        ):
            raise ValueError("project deletion phase receipt is not bound to this job")
        if expected_phase in {"drain_execution_runs", "drain_parallel_jobs"}:
            if type(phase_receipt.get("active_remaining")) is not int:
                raise ValueError("project deletion drain receipt is incomplete")
            if phase_receipt["active_remaining"] != 0:
                raise ValueError("project deletion cannot advance while work remains active")
        elif expected_phase == "await_companion_barrier":
            root_hash = phase_receipt.get("root_key_sha256")
            if (
                phase_receipt.get("signature_verified") is not True
                or not isinstance(phase_receipt.get("receipt_id"), str)
                or not phase_receipt["receipt_id"].strip()
                or not isinstance(phase_receipt.get("workspace_id"), str)
                or not phase_receipt["workspace_id"].strip()
                or not isinstance(root_hash, str) or len(root_hash) != 64
                or any(char not in "0123456789abcdef" for char in root_hash)
            ):
                raise ValueError("a verified companion deletion-barrier receipt is required")
        elif expected_phase == "reconcile_resources":
            if (
                type(phase_receipt.get("remaining_resources")) is not int
                or phase_receipt["remaining_resources"] != 0
                or not isinstance(phase_receipt.get("audit_receipt"), str)
                or not phase_receipt["audit_receipt"].strip()
            ):
                raise ValueError("zero-resource reconciliation evidence is required")
        elif expected_phase == "cleanup_project_record":
            if phase_receipt.get("project_record_deleted") is not True:
                raise ValueError("project tombstone deletion evidence is required")
        elif (
            type(phase_receipt.get("remaining_resources")) is not int
            or phase_receipt["remaining_resources"] != 0
        ):
            raise ValueError("project deletion cleanup phase is not complete")
        now = datetime.now(timezone.utc)
        updated = await self._jobs.find_one_and_update(
            {
                "_id": job_id, "organization_id": organization_id,
                "project_id": project_id, "status": "running",
                "phase": expected_phase, "lease_owner": worker_id,
                "lease_token": lease_token, "lease_expires_at": {"$gt": now},
            },
            {"$set": {
                "phase": next_phase, "phase_cursor": phase_cursor,
                f"phase_receipts.{expected_phase}": phase_receipt,
                "heartbeat_at": now, "updated_at": now,
            }, "$inc": {"version": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if updated is None:
            raise ProjectDeletionJobConflict("worker lease or phase changed before checkpoint")
        return updated

    async def retry(
        self, *, job_id: str, organization_id: str, project_id: str,
        worker_id: str, lease_token: str, error_code: str,
    ) -> bool:
        if (
            not isinstance(error_code, str) or not error_code.isascii()
            or not error_code.isupper() or not 1 <= len(error_code) <= 64
        ):
            raise ValueError("project deletion error code is invalid")
        now = datetime.now(timezone.utc)
        result = await self._jobs.update_one(
            {
                "_id": job_id, "organization_id": organization_id,
                "project_id": project_id, "status": "running",
                "lease_owner": worker_id, "lease_token": lease_token,
                "lease_expires_at": {"$gt": now},
            },
            {"$set": {
                "status": "queued", "lease_owner": None, "lease_token": None,
                "lease_expires_at": None, "heartbeat_at": now,
                "last_error_code": error_code, "updated_at": now,
            }, "$inc": {"version": 1}},
        )
        return result.modified_count == 1

    async def complete(
        self, *, job_id: str, organization_id: str, project_id: str,
        worker_id: str, lease_token: str, reconciliation_receipt: dict[str, Any],
    ) -> bool:
        if (
            not isinstance(reconciliation_receipt, dict)
            or type(reconciliation_receipt.get("remaining_resources")) is not int
            or reconciliation_receipt["remaining_resources"] != 0
            or not isinstance(reconciliation_receipt.get("audit_receipt"), str)
            or not reconciliation_receipt["audit_receipt"].strip()
            or reconciliation_receipt.get("project_record_deleted") is not True
        ):
            raise ValueError("a zero-resource reconciliation and audit receipt are required")
        now = datetime.now(timezone.utc)
        result = await self._jobs.update_one(
            {
                "_id": job_id, "organization_id": organization_id,
                "project_id": project_id, "status": "running",
                "phase": "finalize", "lease_owner": worker_id,
                "lease_token": lease_token, "lease_expires_at": {"$gt": now},
            },
            {"$set": {
                "status": "completed", "reconciliation_receipt": reconciliation_receipt,
                "completed_at": now, "updated_at": now,
                "lease_owner": None, "lease_token": None, "lease_expires_at": None,
            }, "$inc": {"version": 1}},
        )
        return result.modified_count == 1
