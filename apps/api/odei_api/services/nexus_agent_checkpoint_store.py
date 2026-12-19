"""MongoDB persistence and fenced leases for encrypted NEXUS continuations."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from pymongo import ReturnDocument

from odei_api.services.nexus_agent_checkpoints import (
    AgentCheckpointError,
    decrypt_agent_checkpoint,
    encrypt_agent_checkpoint,
)

_CHECKPOINT_RETENTION_DAYS = 7


class AgentCheckpointStoreError(RuntimeError):
    """A checkpoint operation failed or its preconditions no longer hold."""


class MongoAgentCheckpointStore:
    """Tenant/principal-bound encrypted checkpoints with CAS and worker leases."""

    def __init__(self, collection: Any):
        self._collection = collection

    async def initialize(self) -> None:
        await self._collection.create_index(
            [("organization_id", 1), ("project_id", 1), ("owner_issuer", 1),
             ("owner_subject", 1), ("run_id", 1)],
            unique=True, name="nexus_agent_checkpoint_scope_run",
        )
        await self._collection.create_index(
            [("status", 1), ("lease_expires_at", 1), ("updated_at", 1)],
            name="nexus_agent_checkpoint_recovery",
        )
        await self._collection.create_index(
            [("expires_at", 1)], expireAfterSeconds=0,
            name="nexus_agent_checkpoint_ttl",
        )

    @staticmethod
    def _owner_scope(*, organization_id: str, project_id: str,
                     owner_issuer: str, owner_subject: str) -> dict[str, str]:
        values = {
            "organization_id": organization_id, "project_id": project_id,
            "owner_issuer": owner_issuer, "owner_subject": owner_subject,
        }
        for name, value in values.items():
            if (type(value) is not str or not value
                    or value != value.strip() or len(value) > 512):
                raise ValueError(f"checkpoint {name} is invalid")
        if not owner_issuer.startswith("https://"):
            raise ValueError("checkpoint owner_issuer must be HTTPS")
        return values

    @classmethod
    def _scope(cls, *, organization_id: str, project_id: str, owner_issuer: str,
               owner_subject: str, run_id: str) -> dict[str, str]:
        owner = cls._owner_scope(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=owner_issuer, owner_subject=owner_subject,
        )
        if (type(run_id) is not str or not run_id
                or run_id != run_id.strip() or len(run_id) > 512):
            raise ValueError("checkpoint run_id is invalid")
        return {**owner, "run_id": run_id}

    @staticmethod
    def _validate_continuation(continuation: Any) -> dict[str, Any]:
        if type(continuation) is not dict:
            raise ValueError("continuation must be a JSON object")
        phase = continuation.get("phase")
        if "phase" in continuation and type(phase) is not str:
            raise ValueError("continuation phase must be a string when provided")
        conversation_id = continuation.get("conversation_id")
        if conversation_id is not None and type(conversation_id) is not str:
            raise ValueError("continuation conversation_id must be a string")
        return continuation

    async def create(self, continuation: dict[str, Any], *, organization_id: str,
                     project_id: str, owner_issuer: str, owner_subject: str,
                     run_id: str) -> dict[str, Any]:
        continuation = self._validate_continuation(continuation)
        scope = self._scope(organization_id=organization_id, project_id=project_id,
                            owner_issuer=owner_issuer, owner_subject=owner_subject,
                            run_id=run_id)
        encrypted = encrypt_agent_checkpoint(continuation, **scope)
        now = datetime.now(timezone.utc)
        document = {"_id": uuid4().hex, **scope, "encrypted_continuation": encrypted,
                    "phase": continuation.get("phase", "unknown"),
                    "conversation_id": continuation.get("conversation_id"),
                    "status": "ready", "version": 1, "lease_token": None,
                    "lease_expires_at": None, "created_at": now, "updated_at": now,
                    "expires_at": now + timedelta(days=_CHECKPOINT_RETENTION_DAYS)}
        try:
            await self._collection.insert_one(document)
        except Exception as exc:
            raise AgentCheckpointStoreError("checkpoint could not be created") from exc
        return self._metadata(document)

    async def list_for_owner(
        self, *, organization_id: str, project_id: str,
        owner_issuer: str, owner_subject: str,
        status: str | None = None, limit: int = 100,
    ) -> list[dict[str, Any]]:
        """List resumable checkpoint metadata without exposing continuation payloads."""
        if status is not None and (type(status) is not str or status not in {"ready", "paused", "claimed"}):
            raise ValueError("checkpoint status is invalid")
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("checkpoint limit must be between 1 and 100")
        scope = {
            **self._owner_scope(
                organization_id=organization_id, project_id=project_id,
                owner_issuer=owner_issuer, owner_subject=owner_subject,
            ),
            "status": {"$in": ["ready", "paused", "claimed"]},
            "expires_at": {"$gt": datetime.now(timezone.utc)},
        }
        if status is not None:
            scope["status"] = status
        cursor = self._collection.find(
            scope, {"encrypted_continuation": 0},
        )
        rows = await cursor.sort("updated_at", -1).limit(limit).to_list(length=limit)
        return [self._metadata(row) for row in rows]

    @staticmethod
    def _validate_document_binding(document: dict[str, Any],
                                   continuation: dict[str, Any]) -> None:
        # The encrypted continuation is authoritative. Indexed metadata is
        # duplicated for efficient discovery, so reject drift rather than
        # returning a misleading phase/conversation to recovery callers.
        if type(document) is not dict or type(continuation) is not dict:
            raise ValueError("checkpoint binding objects are malformed")
        document_phase = document.get("phase", "unknown")
        continuation_phase = continuation.get("phase", "unknown")
        document_conversation = document.get("conversation_id")
        continuation_conversation = continuation.get("conversation_id")
        if type(document_phase) is not str or type(continuation_phase) is not str:
            raise ValueError("checkpoint phase binding types are invalid")
        if (document_conversation is not None and type(document_conversation) is not str) or (
            continuation_conversation is not None and type(continuation_conversation) is not str
        ):
            raise ValueError("checkpoint conversation binding types are invalid")
        if document_phase != continuation_phase:
            raise ValueError("checkpoint phase metadata does not match its continuation")
        if document_conversation != continuation_conversation:
            raise ValueError("checkpoint conversation metadata does not match its continuation")

    async def load(self, *, organization_id: str, project_id: str,
                   owner_issuer: str, owner_subject: str, run_id: str,
                   allow_claimed: bool = False) -> tuple[dict[str, Any], dict[str, Any]] | None:
        scope = self._scope(organization_id=organization_id, project_id=project_id,
                            owner_issuer=owner_issuer, owner_subject=owner_subject,
                            run_id=run_id)
        states = ["ready", "paused"] + (["claimed"] if allow_claimed else [])
        now = datetime.now(timezone.utc)
        document = await self._collection.find_one({**scope, "status": {"$in": states},
                                                     "expires_at": {"$gt": now}})
        if document is None:
            return None
        try:
            continuation = decrypt_agent_checkpoint(document["encrypted_continuation"], **scope)
            continuation = self._validate_continuation(continuation)
            self._validate_document_binding(document, continuation)
        except (AgentCheckpointError, KeyError, TypeError, ValueError) as exc:
            raise AgentCheckpointStoreError("checkpoint could not be authenticated or validated") from exc
        return self._metadata(document), continuation

    async def replace(self, continuation: dict[str, Any], *, expected_version: int,
                      organization_id: str, project_id: str, owner_issuer: str,
                      owner_subject: str, run_id: str) -> dict[str, Any]:
        continuation = self._validate_continuation(continuation)
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        scope = self._scope(organization_id=organization_id, project_id=project_id,
                            owner_issuer=owner_issuer, owner_subject=owner_subject,
                            run_id=run_id)
        encrypted = encrypt_agent_checkpoint(continuation, **scope)
        now = datetime.now(timezone.utc)
        row = await self._collection.find_one_and_update(
            {**scope, "version": expected_version, "status": {"$in": ["ready", "paused"]},
             "expires_at": {"$gt": now}},
            {"$set": {"encrypted_continuation": encrypted,
                      "phase": continuation.get("phase", "unknown"),
                      "conversation_id": continuation.get("conversation_id"),
                      "status": "ready", "updated_at": now,
                      "lease_token": None, "lease_expires_at": None,
                      "expires_at": now + timedelta(days=_CHECKPOINT_RETENTION_DAYS)},
             "$inc": {"version": 1}}, return_document=ReturnDocument.AFTER)
        if row is None:
            raise AgentCheckpointStoreError("checkpoint version or state changed")
        return self._metadata(row)

    async def claim_for_resume(self, *, expected_version: int, worker_id: str,
                               lease_seconds: int = 60, organization_id: str,
                               project_id: str, owner_issuer: str,
                               owner_subject: str, run_id: str) -> dict[str, Any]:
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        if (type(worker_id) is not str or not worker_id
                or worker_id != worker_id.strip() or len(worker_id) > 128):
            raise ValueError("worker_id is invalid")
        if type(lease_seconds) is not int or not 5 <= lease_seconds <= 360:
            raise ValueError("lease_seconds must be between 5 and 360")
        scope = self._scope(organization_id=organization_id, project_id=project_id,
                            owner_issuer=owner_issuer, owner_subject=owner_subject,
                            run_id=run_id)
        now, token = datetime.now(timezone.utc), uuid4().hex
        row = await self._collection.find_one_and_update(
            {**scope, "version": expected_version,
             "status": {"$in": ["ready", "paused", "claimed"]},
             "expires_at": {"$gt": now},
             "$or": [{"lease_expires_at": None}, {"lease_expires_at": {"$lte": now}}]},
            {"$set": {"status": "claimed", "worker_id": worker_id,
                      "lease_token": token,
                      "lease_expires_at": now + timedelta(seconds=lease_seconds),
                      "updated_at": now,
                      "expires_at": now + timedelta(days=_CHECKPOINT_RETENTION_DAYS)},
             "$inc": {"version": 1}}, return_document=ReturnDocument.AFTER)
        if row is None:
            raise AgentCheckpointStoreError("checkpoint is unavailable or already claimed")
        return self._metadata(row, include_lease=True)

    async def save_claimed(self, continuation: dict[str, Any], *, lease_token: str,
                           expected_version: int, organization_id: str, project_id: str, owner_issuer: str,
                           owner_subject: str, run_id: str,
                           lease_seconds: int = 60) -> dict[str, Any]:
        """Persist a safe continuation boundary and renew its current live lease."""
        continuation = self._validate_continuation(continuation)
        if (type(lease_token) is not str or not lease_token
                or lease_token != lease_token.strip() or len(lease_token) > 128):
            raise ValueError("lease_token is invalid")
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        if type(lease_seconds) is not int or not 5 <= lease_seconds <= 360:
            raise ValueError("lease_seconds must be between 5 and 360")
        scope = self._scope(organization_id=organization_id, project_id=project_id,
                            owner_issuer=owner_issuer, owner_subject=owner_subject,
                            run_id=run_id)
        encrypted, now = encrypt_agent_checkpoint(continuation, **scope), datetime.now(timezone.utc)
        row = await self._collection.find_one_and_update(
            {**scope, "status": "claimed", "lease_token": lease_token,
             "version": expected_version,
             "lease_expires_at": {"$gt": now}, "expires_at": {"$gt": now}},
            {"$set": {"encrypted_continuation": encrypted,
                      "phase": continuation.get("phase", "unknown"),
                      "conversation_id": continuation.get("conversation_id"),
                      "lease_expires_at": now + timedelta(seconds=lease_seconds),
                      "updated_at": now,
                      "expires_at": now + timedelta(days=_CHECKPOINT_RETENTION_DAYS)},
             "$inc": {"version": 1}}, return_document=ReturnDocument.AFTER)
        if row is None:
            raise AgentCheckpointStoreError("checkpoint lease is stale or no longer owned")
        return self._metadata(row, include_lease=True)

    async def release(self, *, lease_token: str, expected_version: int, organization_id: str,
                      project_id: str, owner_issuer: str, owner_subject: str,
                      run_id: str, status: str = "paused") -> dict[str, Any]:
        if type(status) is not str or status not in {"paused", "completed", "failed", "cancelled"}:
            raise ValueError("checkpoint terminal state is invalid")
        if (type(lease_token) is not str or not lease_token
                or lease_token != lease_token.strip() or len(lease_token) > 128):
            raise ValueError("lease_token is invalid")
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        scope = self._scope(organization_id=organization_id, project_id=project_id,
                            owner_issuer=owner_issuer, owner_subject=owner_subject,
                            run_id=run_id)
        now = datetime.now(timezone.utc)
        row = await self._collection.find_one_and_update(
            {**scope, "status": "claimed", "lease_token": lease_token,
             "version": expected_version,
             "lease_expires_at": {"$gt": now}, "expires_at": {"$gt": now}},
            {"$set": {"status": status, "lease_token": None,
                      "lease_expires_at": None, "updated_at": now},
             "$inc": {"version": 1}}, return_document=ReturnDocument.AFTER)
        if row is None:
            raise AgentCheckpointStoreError("checkpoint lease is stale or no longer owned")
        return self._metadata(row)

    async def finish(self, *, expected_version: int, status: str,
                     organization_id: str, project_id: str, owner_issuer: str,
                     owner_subject: str, run_id: str) -> dict[str, Any]:
        """Close an unclaimed run checkpoint with a version-fenced terminal state."""
        if type(status) is not str or status not in {"completed", "failed", "cancelled"}:
            raise ValueError("checkpoint terminal state is invalid")
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        scope = self._scope(organization_id=organization_id, project_id=project_id,
                            owner_issuer=owner_issuer, owner_subject=owner_subject,
                            run_id=run_id)
        now = datetime.now(timezone.utc)
        row = await self._collection.find_one_and_update(
            {**scope, "version": expected_version, "status": {"$in": ["ready", "paused"]},
             "expires_at": {"$gt": now}},
            {"$set": {"status": status, "updated_at": now},
             "$inc": {"version": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if row is None:
            raise AgentCheckpointStoreError("checkpoint version or state changed before completion")
        return self._metadata(row)

    @staticmethod
    def _metadata(document: dict[str, Any], *, include_lease: bool = False) -> dict[str, Any]:
        if type(document) is not dict:
            raise AgentCheckpointStoreError("checkpoint metadata is malformed")
        string_fields = ("_id", "run_id", "status")
        if any(type(document.get(field)) is not str or not document[field]
               for field in string_fields):
            raise AgentCheckpointStoreError("checkpoint metadata identity is malformed")
        if document["status"] not in {
            "ready", "paused", "claimed", "completed", "failed", "cancelled",
        }:
            raise AgentCheckpointStoreError("checkpoint metadata status is invalid")
        version = document.get("version")
        if type(version) is not int or version < 1:
            raise AgentCheckpointStoreError("checkpoint metadata version is invalid")
        phase = document.get("phase", "unknown")
        conversation_id = document.get("conversation_id")
        if type(phase) is not str or (
            conversation_id is not None and type(conversation_id) is not str
        ):
            raise AgentCheckpointStoreError("checkpoint metadata continuation fields are invalid")
        timestamps = ("created_at", "updated_at", "expires_at")
        if any(type(document.get(field)) is not datetime for field in timestamps):
            raise AgentCheckpointStoreError("checkpoint metadata timestamps are invalid")
        lease_token = document.get("lease_token")
        lease_expires_at = document.get("lease_expires_at")
        if document["status"] == "claimed":
            if (type(lease_token) is not str or not lease_token
                    or lease_token != lease_token.strip() or len(lease_token) > 128
                    or type(lease_expires_at) is not datetime):
                raise AgentCheckpointStoreError("checkpoint lease metadata is invalid")
        elif lease_token is not None or lease_expires_at is not None:
            raise AgentCheckpointStoreError("checkpoint has lease metadata outside claimed state")
        result = {
            "checkpoint_id": document["_id"], "run_id": document["run_id"],
            "status": document["status"], "phase": phase,
            "conversation_id": conversation_id, "version": version,
            "created_at": document["created_at"].isoformat(),
            "updated_at": document["updated_at"].isoformat(),
            "expires_at": document["expires_at"].isoformat(),
            "lease_expires_at": (
                lease_expires_at.isoformat() if lease_expires_at is not None else None
            ),
        }
        if include_lease:
            lease_token = document.get("lease_token")
            if (document["status"] != "claimed" or type(lease_token) is not str
                    or not lease_token or type(lease_expires_at) is not datetime):
                raise AgentCheckpointStoreError("checkpoint lease metadata is malformed")
            result["lease_token"] = lease_token
        return result
