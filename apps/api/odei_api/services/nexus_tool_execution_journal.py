"""Encrypted, idempotent NEXUS tool-call journal with crash reconciliation.

A dispatch left in-flight after its lease expires is never replayed automatically:
it transitions to reconciliation_required for explicit verification.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from odei_api.services.nexus_agent_checkpoints import (
    AgentCheckpointError,
    decrypt_agent_checkpoint,
    encrypt_agent_checkpoint,
)

_RETENTION_DAYS = 30
_MAX_ARGUMENT_BYTES = 16_384
_MAX_RESULT_BYTES = 64 * 1024
_TOOL_NAME = re.compile(r"^[a-z][a-z0-9_.:-]{0,127}$")


class NexusToolJournalError(RuntimeError):
    """A tool intent cannot be safely recorded, dispatched or reconciled."""


class MongoNexusToolExecutionJournal:
    """Scope-bound encrypted intents, leases, results and crash reconciliation."""

    def __init__(self, collection: Any):
        self._collection = collection

    async def initialize(self) -> None:
        await self._collection.create_index(
            [("organization_id", 1), ("project_id", 1), ("owner_issuer", 1),
             ("owner_subject", 1), ("run_id", 1), ("tool_call_id", 1)],
            unique=True, name="nexus_tool_journal_scope_call",
        )
        await self._collection.create_index(
            [("status", 1), ("lease_expires_at", 1), ("updated_at", 1)],
            name="nexus_tool_journal_recovery",
        )
        await self._collection.create_index(
            [("expires_at", 1)], expireAfterSeconds=0,
            name="nexus_tool_journal_ttl",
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
                raise ValueError(f"journal {name} is invalid")
        if not owner_issuer.startswith("https://"):
            raise ValueError("journal owner_issuer must be HTTPS")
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
            raise ValueError("journal run_id is invalid")
        return {**owner, "run_id": run_id}

    @staticmethod
    def _validate_tool_call_id(tool_call_id: Any) -> str:
        if (type(tool_call_id) is not str or not tool_call_id
                or tool_call_id != tool_call_id.strip() or len(tool_call_id) > 128):
            raise ValueError("tool_call_id is invalid")
        return tool_call_id

    @staticmethod
    def _digest(tool_name: str, arguments: dict[str, Any]) -> str:
        if type(tool_name) is not str or not _TOOL_NAME.fullmatch(tool_name):
            raise ValueError("tool_name is invalid")
        if type(arguments) is not dict:
            raise TypeError("tool arguments must be a JSON object")

        def validate_value(value: Any, ancestors: set[int], depth: int = 0) -> None:
            if depth > 100:
                raise ValueError("tool arguments exceed the JSON nesting limit")
            if value is None or type(value) in (str, bool, int):
                return
            if type(value) is float:
                if not math.isfinite(value):
                    raise ValueError("tool arguments contain a non-finite number")
                return
            if type(value) not in (dict, list):
                raise TypeError("tool arguments contain a non-JSON value")
            identity = id(value)
            if identity in ancestors:
                raise ValueError("tool arguments contain a circular reference")
            ancestors.add(identity)
            try:
                if type(value) is dict:
                    for key, child in value.items():
                        if type(key) is not str:
                            raise TypeError("tool argument object keys must be strings")
                        validate_value(child, ancestors, depth + 1)
                else:
                    for child in value:
                        validate_value(child, ancestors, depth + 1)
            finally:
                ancestors.remove(identity)

        try:
            validate_value(arguments, set())
            encoded = json.dumps(
                {"tool_name": tool_name, "arguments": arguments},
                sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                allow_nan=False,
            ).encode("utf-8")
        except (TypeError, ValueError, UnicodeEncodeError) as exc:
            raise ValueError("tool arguments must be canonical JSON") from exc
        if len(encoded) > _MAX_ARGUMENT_BYTES:
            raise ValueError("tool arguments exceed the journal limit")
        return hashlib.sha256(encoded).hexdigest()

    @staticmethod
    def _validate_result(result: Any) -> None:
        """Reject non-JSON or oversized tool results before journal encryption."""
        def validate_value(value: Any, ancestors: set[int], depth: int = 0) -> None:
            if depth > 100:
                raise ValueError("tool result exceeds the JSON nesting limit")
            if value is None or type(value) in (str, bool, int):
                return
            if type(value) is float:
                if not math.isfinite(value):
                    raise ValueError("tool result contains a non-finite number")
                return
            if type(value) not in (dict, list):
                raise TypeError("tool result contains a non-JSON value")
            identity = id(value)
            if identity in ancestors:
                raise ValueError("tool result contains a circular reference")
            ancestors.add(identity)
            try:
                if type(value) is dict:
                    for key, child in value.items():
                        if type(key) is not str:
                            raise TypeError("tool result object keys must be strings")
                        validate_value(child, ancestors, depth + 1)
                else:
                    for child in value:
                        validate_value(child, ancestors, depth + 1)
            finally:
                ancestors.remove(identity)

        try:
            validate_value(result, set())
            encoded = json.dumps(
                result, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                allow_nan=False,
            ).encode("utf-8")
        except (TypeError, ValueError, UnicodeEncodeError, RecursionError) as exc:
            raise ValueError("tool result must be canonical JSON") from exc
        if len(encoded) > _MAX_RESULT_BYTES:
            raise ValueError("tool result exceeds the journal limit")

    def _decrypt(self, document: dict[str, Any], scope: dict[str, str]) -> dict[str, Any]:
        try:
            value = decrypt_agent_checkpoint(document["encrypted_payload"], **scope)
        except (AgentCheckpointError, KeyError, TypeError) as exc:
            raise NexusToolJournalError("tool journal payload failed authentication") from exc
        if (
            type(value) is not dict
            or not {"tool_call_id", "tool_name", "arguments"}.issubset(value)
            or not set(value).issubset({"tool_call_id", "tool_name", "arguments", "result"})
        ):
            raise NexusToolJournalError("tool journal payload shape is invalid")
        try:
            payload_call_id = value.get("tool_call_id")
            indexed_call_id = document.get("tool_call_id")
            indexed_tool_name = document.get("tool_name")
            indexed_digest = document.get("arguments_sha256")
            self._validate_tool_call_id(payload_call_id)
            if type(indexed_call_id) is not str:
                raise NexusToolJournalError("tool journal indexed tool_call_id is invalid")
            self._validate_tool_call_id(indexed_call_id)
            if type(indexed_tool_name) is not str or not _TOOL_NAME.fullmatch(indexed_tool_name):
                raise NexusToolJournalError("tool journal indexed tool name is invalid")
            if type(indexed_digest) is not str or not re.fullmatch(r"[0-9a-f]{64}", indexed_digest):
                raise NexusToolJournalError("tool journal indexed argument digest is invalid")
            if (
                payload_call_id != indexed_call_id
                or value.get("tool_name") != indexed_tool_name
            ):
                raise NexusToolJournalError(
                    "tool journal payload does not match its indexed identity"
                )
            if self._digest(value["tool_name"], value["arguments"]) != indexed_digest:
                raise NexusToolJournalError("tool journal argument digest does not match")
        except NexusToolJournalError:
            raise
        except (KeyError, TypeError, ValueError) as exc:
            raise NexusToolJournalError(
                "tool journal payload metadata is malformed"
            ) from exc
        return value

    async def prepare(self, *, tool_call_id: str, tool_name: str,
                      arguments: dict[str, Any], organization_id: str,
                      project_id: str, owner_issuer: str, owner_subject: str,
                      run_id: str) -> dict[str, Any]:
        self._validate_tool_call_id(tool_call_id)
        scope = self._scope(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=owner_issuer, owner_subject=owner_subject, run_id=run_id,
        )
        digest = self._digest(tool_name, arguments)
        encrypted = encrypt_agent_checkpoint(
            {"tool_call_id": tool_call_id, "tool_name": tool_name, "arguments": arguments},
            **scope,
        )
        now = datetime.now(timezone.utc)
        document = {
            "_id": uuid4().hex, **scope, "tool_call_id": tool_call_id,
            "tool_name": tool_name, "arguments_sha256": digest,
            "encrypted_payload": encrypted, "status": "prepared", "version": 1,
            "lease_token": None, "lease_expires_at": None,
            "created_at": now, "updated_at": now,
            "expires_at": now + timedelta(days=_RETENTION_DAYS),
        }
        try:
            await self._collection.insert_one(document)
            return self._metadata(document)
        except DuplicateKeyError:
            existing = await self._collection.find_one({**scope, "tool_call_id": tool_call_id})
            if existing is None:
                raise NexusToolJournalError("duplicate tool intent could not be recovered")
            if existing["expires_at"] <= now:
                raise NexusToolJournalError("expired tool intent cannot be reused")
            self._decrypt(existing, scope)
            if existing["tool_name"] != tool_name or existing["arguments_sha256"] != digest:
                raise NexusToolJournalError("tool call ID was reused with different arguments")
            return self._metadata(existing)
        except NexusToolJournalError:
            raise
        except Exception as exc:
            raise NexusToolJournalError("tool intent could not be durably recorded") from exc

    async def begin_dispatch(self, *, tool_call_id: str, expected_version: int,
                             worker_id: str, lease_seconds: int = 60,
                             organization_id: str, project_id: str,
                             owner_issuer: str, owner_subject: str,
                             run_id: str) -> dict[str, Any]:
        self._validate_tool_call_id(tool_call_id)
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        if (type(worker_id) is not str or not worker_id
                or worker_id != worker_id.strip() or len(worker_id) > 128):
            raise ValueError("worker_id is invalid")
        if type(lease_seconds) is not int or not 5 <= lease_seconds <= 300:
            raise ValueError("lease_seconds must be between 5 and 300")
        scope = self._scope(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=owner_issuer, owner_subject=owner_subject, run_id=run_id,
        )
        now, token = datetime.now(timezone.utc), uuid4().hex
        row = await self._collection.find_one_and_update(
            {**scope, "tool_call_id": tool_call_id, "version": expected_version,
             "status": "prepared", "expires_at": {"$gt": now}},
            {"$set": {"status": "dispatching", "worker_id": worker_id,
                      "lease_token": token,
                      "lease_expires_at": now + timedelta(seconds=lease_seconds),
                      "updated_at": now,
                      "expires_at": now + timedelta(days=_RETENTION_DAYS)},
             "$inc": {"version": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if row is None:
            raise NexusToolJournalError("tool intent is not prepared or was already dispatched")
        return self._metadata(row, include_lease=True)

    async def complete(self, *, tool_call_id: str, lease_token: str,
                       expected_version: int, result: Any,
                       organization_id: str, project_id: str,
                       owner_issuer: str, owner_subject: str,
                       run_id: str) -> dict[str, Any]:
        self._validate_tool_call_id(tool_call_id)
        if (type(lease_token) is not str or not lease_token
                or lease_token != lease_token.strip() or len(lease_token) > 128):
            raise ValueError("lease_token is invalid")
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        scope = self._scope(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=owner_issuer, owner_subject=owner_subject, run_id=run_id,
        )
        current = await self._collection.find_one({
            **scope, "tool_call_id": tool_call_id, "status": "dispatching",
            "lease_token": lease_token, "version": expected_version,
            "lease_expires_at": {"$gt": datetime.now(timezone.utc)},
        })
        if current is None:
            raise NexusToolJournalError("tool dispatch lease is stale or no longer owned")
        payload = self._decrypt(current, scope)
        self._validate_result(result)
        payload["result"] = result
        encrypted = encrypt_agent_checkpoint(payload, **scope)
        now = datetime.now(timezone.utc)
        row = await self._collection.find_one_and_update(
            {**scope, "tool_call_id": tool_call_id, "status": "dispatching",
             "lease_token": lease_token, "version": expected_version,
             "lease_expires_at": {"$gt": now}},
            {"$set": {"status": "succeeded", "encrypted_payload": encrypted,
                      "lease_token": None, "lease_expires_at": None,
                      "updated_at": now},
             "$inc": {"version": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if row is None:
            raise NexusToolJournalError("tool result could not be committed under its lease")
        return self._metadata(row)

    async def fail(self, *, tool_call_id: str, lease_token: str,
                   expected_version: int, error_code: str,
                   organization_id: str, project_id: str,
                   owner_issuer: str, owner_subject: str,
                   run_id: str) -> dict[str, Any]:
        if type(error_code) is not str or not re.fullmatch(r"[A-Z0-9_]{1,64}", error_code):
            raise ValueError("error_code is invalid")
        self._validate_tool_call_id(tool_call_id)
        if (type(lease_token) is not str or not lease_token
                or lease_token != lease_token.strip() or len(lease_token) > 128):
            raise ValueError("lease_token is invalid")
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        scope = self._scope(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=owner_issuer, owner_subject=owner_subject, run_id=run_id,
        )
        now = datetime.now(timezone.utc)
        row = await self._collection.find_one_and_update(
            {**scope, "tool_call_id": tool_call_id, "status": "dispatching",
             "lease_token": lease_token, "version": expected_version,
             "lease_expires_at": {"$gt": now}},
            {"$set": {"status": "failed", "error_code": error_code,
                      "lease_token": None, "lease_expires_at": None,
                      "updated_at": now},
             "$inc": {"version": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if row is None:
            raise NexusToolJournalError("tool failure could not be committed under its lease")
        return self._metadata(row)

    async def abandon_prepared(
        self, *, tool_call_id: str, organization_id: str, project_id: str,
        owner_issuer: str, owner_subject: str, run_id: str,
    ) -> dict[str, Any]:
        """Explicitly skip a never-dispatched prepared intent during recovery."""
        self._validate_tool_call_id(tool_call_id)
        scope = self._scope(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=owner_issuer, owner_subject=owner_subject, run_id=run_id,
        )
        now = datetime.now(timezone.utc)
        row = await self._collection.find_one_and_update(
            {**scope, "tool_call_id": tool_call_id, "status": "prepared",
             "expires_at": {"$gt": now}},
            {"$set": {"status": "failed", "error_code": "OPERATOR_SKIPPED_UNDISPATCHED",
                      "updated_at": now},
             "$inc": {"version": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if row is None:
            raise NexusToolJournalError("prepared tool intent changed before it could be skipped")
        return self._metadata(row)

    async def skip_reconciliation_required(
        self, *, tool_call_id: str, organization_id: str, project_id: str,
        owner_issuer: str, owner_subject: str, run_id: str,
    ) -> dict[str, Any]:
        """Record an operator decision not to replay an ambiguous in-flight tool."""
        self._validate_tool_call_id(tool_call_id)
        scope = self._scope(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=owner_issuer, owner_subject=owner_subject, run_id=run_id,
        )
        now = datetime.now(timezone.utc)
        row = await self._collection.find_one_and_update(
            {**scope, "tool_call_id": tool_call_id,
             "status": "reconciliation_required",
             "expires_at": {"$gt": now}},
            {"$set": {"status": "failed", "error_code": "OPERATOR_SKIPPED_UNCERTAIN",
                      "updated_at": now},
             "$inc": {"version": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if row is None:
            raise NexusToolJournalError("ambiguous tool intent changed before operator reconciliation")
        return self._metadata(row)

    async def reconcile_expired_dispatches(self) -> int:
        now = datetime.now(timezone.utc)
        result = await self._collection.update_many(
            {"status": "dispatching", "lease_expires_at": {"$lte": now}},
            {"$set": {"status": "reconciliation_required",
                      "lease_token": None, "lease_expires_at": None,
                      "updated_at": now},
             "$inc": {"version": 1}},
        )
        return int(result.modified_count)

    async def list_for_owner(
        self, *, organization_id: str, project_id: str,
        owner_issuer: str, owner_subject: str,
        status: str | None = None, limit: int = 100,
    ) -> list[dict[str, Any]]:
        """List bounded, non-sensitive journal metadata for one authenticated owner."""
        if status is not None and (type(status) is not str or status not in {
            "prepared", "dispatching", "succeeded", "failed", "reconciliation_required",
        }):
            raise ValueError("journal status is invalid")
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("journal limit must be between 1 and 100")
        scope = {
            **self._owner_scope(
                organization_id=organization_id, project_id=project_id,
                owner_issuer=owner_issuer, owner_subject=owner_subject,
            ),
            "expires_at": {"$gt": datetime.now(timezone.utc)},
        }
        if status is not None:
            scope["status"] = status
        cursor = self._collection.find(scope, {"encrypted_payload": 0})
        rows = await cursor.sort("updated_at", -1).limit(limit).to_list(length=limit)
        return [self._metadata(row) for row in rows]

    async def load(self, *, tool_call_id: str, organization_id: str,
                   project_id: str, owner_issuer: str, owner_subject: str,
                   run_id: str) -> tuple[dict[str, Any], dict[str, Any]] | None:
        self._validate_tool_call_id(tool_call_id)
        scope = self._scope(
            organization_id=organization_id, project_id=project_id,
            owner_issuer=owner_issuer, owner_subject=owner_subject, run_id=run_id,
        )
        row = await self._collection.find_one({
            **scope, "tool_call_id": tool_call_id,
            "expires_at": {"$gt": datetime.now(timezone.utc)},
        })
        if row is None:
            return None
        return self._metadata(row), self._decrypt(row, scope)

    @staticmethod
    def _metadata(row: dict[str, Any], *, include_lease: bool = False) -> dict[str, Any]:
        if type(row) is not dict:
            raise NexusToolJournalError("tool journal metadata is malformed")
        string_fields = ("_id", "run_id", "tool_call_id", "tool_name", "status")
        if any(type(row.get(field)) is not str or not row[field]
               for field in string_fields):
            raise NexusToolJournalError("tool journal metadata identity is malformed")
        if row["status"] not in {
            "prepared", "dispatching", "succeeded", "failed", "reconciliation_required",
        }:
            raise NexusToolJournalError("tool journal metadata status is invalid")
        if not _TOOL_NAME.fullmatch(row["tool_name"]):
            raise NexusToolJournalError("tool journal metadata tool name is invalid")
        digest = row.get("arguments_sha256")
        if type(digest) is not str or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise NexusToolJournalError("tool journal metadata digest is invalid")
        version = row.get("version")
        if type(version) is not int or version < 1:
            raise NexusToolJournalError("tool journal metadata version is invalid")
        timestamps = ("created_at", "updated_at", "expires_at")
        if any(type(row.get(field)) is not datetime for field in timestamps):
            raise NexusToolJournalError("tool journal metadata timestamps are invalid")
        lease_token = row.get("lease_token")
        lease_expires_at = row.get("lease_expires_at")
        if row["status"] == "dispatching":
            if (type(lease_token) is not str or not lease_token
                    or lease_token != lease_token.strip() or len(lease_token) > 128
                    or type(lease_expires_at) is not datetime):
                raise NexusToolJournalError("tool journal lease metadata is invalid")
        elif lease_token is not None or lease_expires_at is not None:
            raise NexusToolJournalError("tool journal has lease metadata outside dispatching state")
        result = {
            "journal_id": row["_id"], "run_id": row["run_id"],
            "tool_call_id": row["tool_call_id"], "tool_name": row["tool_name"],
            "arguments_sha256": digest, "status": row["status"], "version": version,
            "created_at": row["created_at"].isoformat(),
            "updated_at": row["updated_at"].isoformat(),
            "expires_at": row["expires_at"].isoformat(),
        }
        if include_lease:
            lease_token = row.get("lease_token")
            lease_expires_at = row.get("lease_expires_at")
            if (row["status"] != "dispatching" or type(lease_token) is not str
                    or not lease_token or type(lease_expires_at) is not datetime):
                raise NexusToolJournalError("tool journal lease metadata is malformed")
            result["lease_token"] = lease_token
            result["lease_expires_at"] = lease_expires_at.isoformat()
        return result
