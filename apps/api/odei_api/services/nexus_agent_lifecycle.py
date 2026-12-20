"""Encrypted, tenant-bound durable state and one-use approvals for NEXUS Agent runs.

This module deliberately contains storage primitives only. Callers must still wire
these primitives into the model/tool loop and keep write-capable tools disabled
until the full lifecycle acceptance suite passes.
"""
from __future__ import annotations

import base64
import hashlib
import json
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import PurePosixPath
from typing import Any
from uuid import uuid4

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import HTTPException
from pymongo import ReturnDocument

from odei_api.services.project_access import require_project_access


class NexusAgentLifecycleError(RuntimeError):
    """Lifecycle state is invalid, unavailable, expired, or outside its owner scope."""


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise NexusAgentLifecycleError("Lifecycle payload is not canonical JSON") from exc


def _scope_aad(*, organization_id: str, project_id: str, conversation_id: str,
               actor_issuer: str, actor_subject: str, run_id: str) -> bytes:
    values = (organization_id, project_id, conversation_id, actor_issuer, actor_subject, run_id)
    if any(not isinstance(value, str) or not value.strip() or len(value) > 512 for value in values):
        raise NexusAgentLifecycleError("Lifecycle identity binding is invalid")
    return _canonical({
        "v": 1, "organization_id": organization_id, "project_id": project_id,
        "conversation_id": conversation_id, "actor_issuer": actor_issuer,
        "actor_subject": actor_subject, "run_id": run_id,
    })


def decode_lifecycle_key(encoded: str | None) -> bytes:
    """Decode an exact 256-bit base64 key; never derive a key from an app secret."""
    if not isinstance(encoded, str) or not encoded:
        raise NexusAgentLifecycleError("NEXUS_AGENT_STATE_KEY is not configured")
    try:
        key = base64.b64decode(encoded, validate=True)
    except (ValueError, TypeError) as exc:
        raise NexusAgentLifecycleError("NEXUS_AGENT_STATE_KEY must be valid base64") from exc
    if len(key) != 32:
        raise NexusAgentLifecycleError("NEXUS_AGENT_STATE_KEY must decode to exactly 32 bytes")
    return key


_MAX_CONTINUATION_BYTES = 1_000_000
_MAX_CONTINUATION_TOOL_ROUNDS = 6
_MAX_CONTINUATION_TOOL_CALLS = 12


def _validate_worker_lease_id(value: str) -> str:
    """Validate a server-issued, unguessable fencing token for one worker."""
    if (not isinstance(value, str) or len(value) != 32
            or any(char not in "0123456789abcdef" for char in value)):
        raise NexusAgentLifecycleError("Continuation worker lease is invalid")
    return value


def _validate_continuation_payload(payload: dict[str, Any]) -> str:
    """Validate the bounded, JSON-safe checkpoint contract before encryption."""
    if not isinstance(payload, dict):
        raise NexusAgentLifecycleError("Continuation payload must be an object")
    allowed_fields = {
        "stage", "history", "tool_rounds", "tool_calls", "seen_call_ids",
        "tool_names", "terminal_result", "model", "mode", "workspace_files",
        "tool_schema_sha256", "execution_context_sha256",
    }
    if set(payload) - allowed_fields:
        raise NexusAgentLifecycleError("Continuation payload contains unsupported fields")
    model = payload.get("model")
    if model is not None and (
        not isinstance(model, str) or not model.strip() or len(model) > 256
    ):
        raise NexusAgentLifecycleError("Continuation model metadata is invalid")
    mode = payload.get("mode")
    if mode is not None and (
        not isinstance(mode, str) or mode not in {"ask", "plan", "agent", "debug"}
    ):
        raise NexusAgentLifecycleError("Continuation mode metadata is invalid")
    tool_schema_sha256 = payload.get("tool_schema_sha256")
    if tool_schema_sha256 is not None and (
        not isinstance(tool_schema_sha256, str)
        or len(tool_schema_sha256) != 64
        or any(character not in "0123456789abcdef" for character in tool_schema_sha256)
    ):
        raise NexusAgentLifecycleError("Continuation tool schema fingerprint is invalid")
    execution_context_sha256 = payload.get("execution_context_sha256")
    if execution_context_sha256 is not None and (
        not isinstance(execution_context_sha256, str)
        or len(execution_context_sha256) != 64
        or any(character not in "0123456789abcdef" for character in execution_context_sha256)
    ):
        raise NexusAgentLifecycleError("Continuation execution context fingerprint is invalid")
    workspace_files = payload.get("workspace_files")
    if workspace_files is not None:
        if not isinstance(workspace_files, list) or not 1 <= len(workspace_files) <= 5:
            raise NexusAgentLifecycleError("Continuation workspace excerpts are invalid")
        seen_paths: set[str] = set()
        excerpt_characters = 0
        for item in workspace_files:
            if not isinstance(item, dict) or set(item) != {"path", "content"}:
                raise NexusAgentLifecycleError("Continuation workspace excerpt shape is invalid")
            path, content = item["path"], item["content"]
            if (
                not isinstance(path, str) or not path or len(path) > 1024
                or "\\" in path or "\x00" in path
                or not isinstance(content, str) or len(content) > 8000
            ):
                raise NexusAgentLifecycleError("Continuation workspace excerpt is invalid")
            candidate = PurePosixPath(path)
            if (
                candidate.is_absolute() or not candidate.parts
                or any(part in {"", ".", ".."} for part in candidate.parts)
                or ":" in candidate.parts[0]
            ):
                raise NexusAgentLifecycleError("Continuation workspace path is unsafe")
            folded = candidate.as_posix().casefold()
            if folded in seen_paths:
                raise NexusAgentLifecycleError("Continuation workspace paths are duplicated")
            seen_paths.add(folded)
            excerpt_characters += len(candidate.as_posix()) + len(content)
        if excerpt_characters > 40_000:
            raise NexusAgentLifecycleError("Continuation workspace excerpts exceed the context limit")
    stage = payload.get("stage")
    if not isinstance(stage, str) or stage not in {
        "before_provider", "provider_response", "tool_round_completed", "run_completed",
    }:
        raise NexusAgentLifecycleError("Continuation stage is invalid")
    history = payload.get("history")
    if not isinstance(history, list):
        raise NexusAgentLifecycleError("Continuation history must be an array")
    if stage == "run_completed":
        terminal_result = payload.get("terminal_result")
        if not isinstance(terminal_result, dict):
            raise NexusAgentLifecycleError("Completed continuation result is invalid")
    elif "terminal_result" in payload:
        raise NexusAgentLifecycleError("Non-terminal continuation cannot contain a terminal result")
    for field, maximum in (
        ("tool_rounds", _MAX_CONTINUATION_TOOL_ROUNDS),
        ("tool_calls", _MAX_CONTINUATION_TOOL_CALLS),
    ):
        value = payload.get(field, 0)
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= maximum:
            raise NexusAgentLifecycleError(f"Continuation {field} is invalid")
    call_ids = payload.get("seen_call_ids", [])
    if (
        not isinstance(call_ids, list) or len(call_ids) > _MAX_CONTINUATION_TOOL_CALLS
        or any(not isinstance(item, str) or not item or len(item) > 256 for item in call_ids)
        or len(set(call_ids)) != len(call_ids)
    ):
        raise NexusAgentLifecycleError("Continuation tool-call identities are invalid")
    tool_names = payload.get("tool_names", [])
    if (
        not isinstance(tool_names, list) or len(tool_names) > _MAX_CONTINUATION_TOOL_CALLS
        or any(not isinstance(item, str) or not item or len(item) > 128 for item in tool_names)
        or len(tool_names) > payload.get("tool_calls", 0)
        or len(call_ids) > payload.get("tool_calls", 0)
    ):
        raise NexusAgentLifecycleError("Continuation tool names or call counters are invalid")
    if len(_canonical(payload)) > _MAX_CONTINUATION_BYTES:
        raise NexusAgentLifecycleError("Continuation payload exceeds the encrypted state size limit")
    return stage


def _is_recoverable_checkpoint(payload: dict[str, Any]) -> bool:
    """Return true only for a complete checkpoint the live runtime can rebuild."""
    try:
        stage = _validate_continuation_payload(payload)
    except NexusAgentLifecycleError:
        return False
    history = payload.get("history")
    try:
        history_size = len(_canonical(history))
    except NexusAgentLifecycleError:
        return False
    history_call_ids = [
        item.get("call_id") for item in history
        if isinstance(item, dict) and item.get("type") == "function_call"
    ]
    # Treat malformed provider-controlled call IDs as an invalid checkpoint.
    # Checking types before constructing a set also avoids TypeError for
    # attacker-controlled list/dict values and keeps recovery fail-closed.
    if any(
        not isinstance(call_id, str) or not call_id or len(call_id) > 256
        for call_id in history_call_ids
    ):
        return False
    if (
        history_size > 80_000
        or len(history_call_ids) != len(set(history_call_ids))
        or set(history_call_ids) != set(payload.get("seen_call_ids", []))
        or (
            stage == "tool_round_completed"
            and (
                not history or not isinstance(history[-1], dict)
                or history[-1].get("type") != "function_call_output"
            )
        )
    ):
        return False
    return (
        stage in {"before_provider", "tool_round_completed"}
        and isinstance(payload.get("model"), str) and bool(payload["model"].strip())
        and payload.get("mode") in {"ask", "plan", "agent", "debug"}
        and isinstance(payload.get("workspace_files"), list)
        and 1 <= len(payload["workspace_files"]) <= 5
        and isinstance(payload.get("tool_schema_sha256"), str)
        and len(payload["tool_schema_sha256"]) == 64
        and isinstance(payload.get("execution_context_sha256"), str)
        and len(payload["execution_context_sha256"]) == 64
    )


class MongoNexusAgentLifecycleStore:
    """Mongo-backed encrypted continuation, atomic approval and evidence records."""

    def __init__(self, *, continuations: Any, approvals: Any, evidence: Any,
                 key: bytes, client: Any, projects: Any, project_memberships: Any | None = None) -> None:
        if not isinstance(key, bytes) or len(key) != 32:
            raise NexusAgentLifecycleError("Lifecycle encryption key must be 256 bits")
        self._continuations = continuations
        self._approvals = approvals
        self._evidence = evidence
        self._cipher = AESGCM(key)
        self._client = client
        self._projects = projects
        self._project_memberships = project_memberships

    async def _authorize_project_scope(
        self, *, organization_id: str, project_id: str,
        actor_issuer: str, actor_subject: str,
    ) -> None:
        """Re-check current project ownership/membership at sensitive state boundaries."""
        if self._project_memberships is None:
            raise NexusAgentLifecycleError(
                "Project membership authorization is unavailable for lifecycle recovery"
            )
        try:
            await require_project_access(
                self._projects, self._project_memberships,
                organization_id=organization_id, project_id=project_id,
                identity_issuer=actor_issuer, identity_subject=actor_subject,
            )
        except HTTPException as exc:
            raise NexusAgentLifecycleError(
                "Project access is no longer authorized for this lifecycle operation"
            ) from exc

    async def initialize(self) -> None:
        await self._continuations.create_index(
            [("organization_id", 1), ("project_id", 1), ("conversation_id", 1),
             ("run_id", 1)], unique=True,
        )
        await self._continuations.create_index([("status", 1), ("expires_at", 1)])
        await self._approvals.create_index(
            [("organization_id", 1), ("project_id", 1), ("approval_id", 1)], unique=True,
        )
        await self._approvals.create_index([("status", 1), ("expires_at", 1)])
        await self._evidence.create_index(
            [("organization_id", 1), ("project_id", 1), ("run_id", 1), ("sequence", 1)],
            unique=True,
        )

    def _encrypt(self, payload: dict[str, Any], aad: bytes) -> dict[str, str]:
        plaintext = _canonical(payload)
        if len(plaintext) > _MAX_CONTINUATION_BYTES:
            raise NexusAgentLifecycleError(
                "Encrypted lifecycle payload exceeds the state size limit"
            )
        nonce = secrets.token_bytes(12)
        ciphertext = self._cipher.encrypt(nonce, plaintext, aad)
        return {
            "nonce": base64.b64encode(nonce).decode("ascii"),
            "ciphertext": base64.b64encode(ciphertext).decode("ascii"),
        }

    def _decrypt(self, envelope: dict[str, str], aad: bytes) -> dict[str, Any]:
        try:
            nonce = base64.b64decode(envelope["nonce"], validate=True)
            ciphertext = base64.b64decode(envelope["ciphertext"], validate=True)
            value = json.loads(self._cipher.decrypt(nonce, ciphertext, aad))
        except Exception as exc:
            raise NexusAgentLifecycleError("Continuation authentication or decryption failed") from exc
        if not isinstance(value, dict):
            raise NexusAgentLifecycleError("Continuation payload is invalid")
        return value

    async def save_continuation(
        self, *, organization_id: str, project_id: str, conversation_id: str,
        actor_issuer: str, actor_subject: str, run_id: str, expected_version: int,
        worker_lease_id: str, payload: dict[str, Any], expires_in_seconds: int = 1800,
    ) -> int:
        worker_lease_id = _validate_worker_lease_id(worker_lease_id)
        await self._authorize_project_scope(
            organization_id=organization_id, project_id=project_id,
            actor_issuer=actor_issuer, actor_subject=actor_subject,
        )
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 0:
            raise NexusAgentLifecycleError("Continuation version is invalid")
        if (
            isinstance(expires_in_seconds, bool)
            or not isinstance(expires_in_seconds, int)
            or not 60 <= expires_in_seconds <= 86_400
        ):
            raise NexusAgentLifecycleError("Continuation expiry is outside the allowed range")
        aad = _scope_aad(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, actor_issuer=actor_issuer,
            actor_subject=actor_subject, run_id=run_id,
        )
        now = datetime.now(timezone.utc)
        stage = _validate_continuation_payload(payload)
        # A checkpoint remains owned by the live worker until an explicit
        # safe suspension makes it claimable by a recovery worker.
        next_status = "completed" if stage == "run_completed" else "running"
        envelope = self._encrypt(payload, aad)
        query = {
            "organization_id": organization_id, "project_id": project_id,
            "conversation_id": conversation_id, "run_id": run_id,
            "actor_issuer": actor_issuer, "actor_subject": actor_subject,
            "version": expected_version, "status": {"$in": ["running", "stopping"]},
            "active_worker_lease_id": worker_lease_id,
            "expires_at": {"$gt": now},
        }
        fields_to_set = {
            "encrypted_state": envelope,
            "updated_at": now,
            "expires_at": now + timedelta(seconds=expires_in_seconds),
        }
        # A worker that has acknowledged a stop request must first finish the
        # current provider/tool round and persist a safe checkpoint. Preserve
        # "stopping" until that same lease holder acknowledges the safe boundary.
        if stage == "run_completed":
            fields_to_set["status"] = "completed"
            fields_to_set["active_worker_lease_id"] = None
        update = {
            "$set": fields_to_set,
            "$inc": {"version": 1},
            "$setOnInsert": {"created_at": now},
        }
        if expected_version == 0:
            query.pop("version")
            query["status"] = {"$exists": False}
            document = {
                "organization_id": organization_id, "project_id": project_id,
                "conversation_id": conversation_id, "run_id": run_id,
                "actor_issuer": actor_issuer, "actor_subject": actor_subject,
                "version": 1, "status": next_status, "encrypted_state": envelope,
                "active_worker_lease_id": worker_lease_id if next_status == "running" else None,
                "created_at": now, "updated_at": now,
                "expires_at": now + timedelta(seconds=expires_in_seconds),
            }
            try:
                await self._continuations.insert_one(document)
            except Exception as exc:
                raise NexusAgentLifecycleError("Continuation already exists or storage is unavailable") from exc
            return 1
        result = await self._continuations.find_one_and_update(
            query, update, return_document=ReturnDocument.AFTER,
        )
        if result is None:
            raise NexusAgentLifecycleError("Continuation version, owner, or status changed")
        return int(result["version"])

    async def load_continuation(
        self, *, organization_id: str, project_id: str, conversation_id: str,
        actor_issuer: str, actor_subject: str, run_id: str,
    ) -> dict[str, Any]:
        await self._authorize_project_scope(
            organization_id=organization_id, project_id=project_id,
            actor_issuer=actor_issuer, actor_subject=actor_subject,
        )
        now = datetime.now(timezone.utc)
        record = await self._continuations.find_one({
            "organization_id": organization_id, "project_id": project_id,
            "conversation_id": conversation_id, "run_id": run_id,
            "actor_issuer": actor_issuer, "actor_subject": actor_subject,
            "status": {"$in": ["running", "waiting"]}, "expires_at": {"$gt": now},
        })
        if record is None:
            raise NexusAgentLifecycleError("Continuation is unavailable, expired, or not owned by this identity")
        aad = _scope_aad(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, actor_issuer=actor_issuer,
            actor_subject=actor_subject, run_id=run_id,
        )
        return {
            "version": record["version"],
            "status": record["status"],
            "state": self._decrypt(record["encrypted_state"], aad),
        }

    async def request_continuation_stop(
        self, *, organization_id: str, project_id: str, conversation_id: str,
        actor_issuer: str, actor_subject: str, run_id: str,
        expected_version: int, worker_id: str, worker_lease_id: str,
    ) -> dict[str, Any]:
        """Request stop only from the worker holding the current fencing token."""
        worker_lease_id = _validate_worker_lease_id(worker_lease_id)
        await self._authorize_project_scope(
            organization_id=organization_id, project_id=project_id,
            actor_issuer=actor_issuer, actor_subject=actor_subject,
        )
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise NexusAgentLifecycleError("Continuation version is invalid")
        if not isinstance(worker_id, str) or not worker_id.strip() or len(worker_id) > 128:
            raise NexusAgentLifecycleError("Continuation worker identity is invalid")
        now = datetime.now(timezone.utc)
        stop_request_id = uuid4().hex
        # Preserve the current checkpoint version while requesting a stop.
        # The active worker may still be finishing an in-flight provider/tool
        # round; it must be able to persist the next safe checkpoint under its
        # existing version while status=stopping. That save advances the version,
        # which the worker then polls before acknowledging suspension.
        record = await self._continuations.find_one_and_update(
            {
                "organization_id": organization_id, "project_id": project_id,
                "conversation_id": conversation_id, "run_id": run_id,
                "actor_issuer": actor_issuer, "actor_subject": actor_subject,
                "version": expected_version, "status": "running",
                "active_worker_lease_id": worker_lease_id,
                "expires_at": {"$gt": now},
            },
            {"$set": {
                "status": "stopping", "stop_request_id": stop_request_id,
                "stop_worker_id": worker_id, "stop_worker_lease_id": worker_lease_id,
                "stop_requested_at": now,
                "updated_at": now,
            }},
            return_document=ReturnDocument.AFTER,
        )
        if record is None:
            raise NexusAgentLifecycleError(
                "Continuation changed before a cooperative stop could be requested"
            )
        return {
            "version": int(record["version"]),
            "status": "stopping",
            "stop_request_id": stop_request_id,
            "worker_id": worker_id,
        }

    async def request_latest_continuation_stop(
        self, *, organization_id: str, project_id: str, conversation_id: str,
        actor_issuer: str, actor_subject: str,
    ) -> dict[str, Any]:
        """Request a cooperative stop for the active run owned by this caller."""
        await self._authorize_project_scope(
            organization_id=organization_id, project_id=project_id,
            actor_issuer=actor_issuer, actor_subject=actor_subject,
        )
        now = datetime.now(timezone.utc)
        scope = {
            "organization_id": organization_id, "project_id": project_id,
            "conversation_id": conversation_id, "actor_issuer": actor_issuer,
            "actor_subject": actor_subject, "status": "running",
            "expires_at": {"$gt": now},
        }
        record = await self._continuations.find_one(scope, sort=[("updated_at", -1)])
        if record is None:
            raise NexusAgentLifecycleError("No active continuation is available to stop")
        aad = _scope_aad(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, actor_issuer=actor_issuer,
            actor_subject=actor_subject, run_id=record["run_id"],
        )
        state = self._decrypt(record["encrypted_state"], aad)
        if state.get("mode") != "agent":
            raise NexusAgentLifecycleError("Only an active Agent-mode continuation can be stopped")
        worker_lease_id = _validate_worker_lease_id(record.get("active_worker_lease_id"))
        requested = await self.request_continuation_stop(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, actor_issuer=actor_issuer,
            actor_subject=actor_subject, run_id=record["run_id"],
            expected_version=int(record["version"]), worker_id=worker_lease_id,
            worker_lease_id=worker_lease_id,
        )
        return {**requested, "run_id": record["run_id"]}

    async def get_latest_waiting_continuation(
        self, *, organization_id: str, project_id: str, conversation_id: str,
        actor_issuer: str, actor_subject: str,
    ) -> dict[str, Any] | None:
        """Return the caller's latest unexpired, safely waiting Agent run."""
        await self._authorize_project_scope(
            organization_id=organization_id, project_id=project_id,
            actor_issuer=actor_issuer, actor_subject=actor_subject,
        )
        record = await self._continuations.find_one({
            "organization_id": organization_id, "project_id": project_id,
            "conversation_id": conversation_id, "actor_issuer": actor_issuer,
            "actor_subject": actor_subject, "status": "waiting",
            "expires_at": {"$gt": datetime.now(timezone.utc)},
        }, sort=[("updated_at", -1)])
        if record is None:
            return None
        aad = _scope_aad(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, actor_issuer=actor_issuer,
            actor_subject=actor_subject, run_id=record["run_id"],
        )
        try:
            state = self._decrypt(record["encrypted_state"], aad)
        except NexusAgentLifecycleError:
            # Status discovery is read-only; a corrupt checkpoint is not advertised
            # as resumable. The atomic claim path records it as interrupted.
            return None
        if state.get("mode") != "agent" or not _is_recoverable_checkpoint(state):
            return None
        return {
            "run_id": record["run_id"],
            "version": int(record["version"]),
            "status": "waiting",
        }

    async def get_pending_stop_request(
        self, *, organization_id: str, project_id: str, conversation_id: str,
        actor_issuer: str, actor_subject: str, run_id: str,
        worker_lease_id: str,
    ) -> dict[str, Any] | None:
        """Poll the durable stop request for the exact active worker lease."""
        worker_lease_id = _validate_worker_lease_id(worker_lease_id)
        await self._authorize_project_scope(
            organization_id=organization_id, project_id=project_id,
            actor_issuer=actor_issuer, actor_subject=actor_subject,
        )
        record = await self._continuations.find_one({
            "organization_id": organization_id, "project_id": project_id,
            "conversation_id": conversation_id, "actor_issuer": actor_issuer,
            "actor_subject": actor_subject, "run_id": run_id,
            "status": "stopping", "active_worker_lease_id": worker_lease_id,
            "stop_worker_lease_id": worker_lease_id,
            "expires_at": {"$gt": datetime.now(timezone.utc)},
        })
        if record is None:
            return None
        return {
            "stop_request_id": record["stop_request_id"],
            "version": int(record["version"]),
            "worker_id": record["stop_worker_id"],
        }

    async def acknowledge_continuation_stop(
        self, *, organization_id: str, project_id: str, conversation_id: str,
        actor_issuer: str, actor_subject: str, run_id: str,
        expected_version: int, worker_id: str, stop_request_id: str,
        worker_lease_id: str,
    ) -> dict[str, Any]:
        """Accept stop acknowledgement only from the active worker lease holder."""
        worker_lease_id = _validate_worker_lease_id(worker_lease_id)
        await self._authorize_project_scope(
            organization_id=organization_id, project_id=project_id,
            actor_issuer=actor_issuer, actor_subject=actor_subject,
        )
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise NexusAgentLifecycleError("Continuation version is invalid")
        if not isinstance(worker_id, str) or not worker_id.strip() or len(worker_id) > 128:
            raise NexusAgentLifecycleError("Continuation worker identity is invalid")
        if not isinstance(stop_request_id, str) or len(stop_request_id) != 32:
            raise NexusAgentLifecycleError("Continuation stop request identity is invalid")
        now = datetime.now(timezone.utc)
        query = {
            "organization_id": organization_id, "project_id": project_id,
            "conversation_id": conversation_id, "run_id": run_id,
            "actor_issuer": actor_issuer, "actor_subject": actor_subject,
            "version": expected_version, "status": "stopping",
            "stop_request_id": stop_request_id, "stop_worker_id": worker_id,
            "stop_worker_lease_id": worker_lease_id,
            "active_worker_lease_id": worker_lease_id,
            "expires_at": {"$gt": now},
        }
        record = await self._continuations.find_one(query)
        if record is None:
            raise NexusAgentLifecycleError(
                "Worker stop acknowledgement is stale, mismatched, or no longer owned"
            )
        aad = _scope_aad(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, actor_issuer=actor_issuer,
            actor_subject=actor_subject, run_id=run_id,
        )
        try:
            state = self._decrypt(record["encrypted_state"], aad)
        except NexusAgentLifecycleError:
            await self._continuations.find_one_and_update(
                query,
                {"$set": {"status": "interrupted", "updated_at": now}},
                return_document=ReturnDocument.AFTER,
            )
            raise
        if state.get("stage") not in {"before_provider", "tool_round_completed"}:
            raise NexusAgentLifecycleError(
                "Worker cannot acknowledge suspension at an unsafe replay boundary"
            )
        if not _is_recoverable_checkpoint(state):
            await self._continuations.find_one_and_update(
                query,
                {"$set": {
                    "status": "interrupted",
                    "active_worker_lease_id": None,
                    "updated_at": now,
                }},
                return_document=ReturnDocument.AFTER,
            )
            raise NexusAgentLifecycleError(
                "Worker checkpoint lacks the runtime context required for safe recovery"
            )
        acknowledged = await self._continuations.find_one_and_update(
            query,
            {"$set": {
                "status": "waiting", "stop_acknowledged_at": now,
                "active_worker_lease_id": None, "updated_at": now,
            }, "$inc": {"version": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if acknowledged is None:
            raise NexusAgentLifecycleError(
                "Continuation changed before the worker stop acknowledgement was committed"
            )
        return {
            "version": int(acknowledged["version"]),
            "status": "waiting",
            "state": state,
            "worker_id": worker_id,
        }

    async def _reap_expired_worker(
        self, *, organization_id: str, project_id: str, conversation_id: str,
        actor_issuer: str, actor_subject: str, run_id: str,
        expected_version: int, now: datetime,
    ) -> int:
        """Release an expired worker only from an authenticated safe checkpoint.

        This is deliberately scoped to the caller's exact continuation. It is
        invoked before an explicit claim, so no background process can broaden
        tenant access or make a live worker's checkpoint claimable.
        """
        scope = {
            "organization_id": organization_id, "project_id": project_id,
            "conversation_id": conversation_id, "actor_issuer": actor_issuer,
            "actor_subject": actor_subject, "run_id": run_id,
        }
        record = await self._continuations.find_one({
            **scope, "status": {"$in": ["running", "stopping"]},
        })
        if record is None:
            return expected_version
        expires_at = record.get("expires_at")
        if not isinstance(expires_at, datetime):
            return expected_version
        # PyMongo returns naive UTC datetimes by default even when the stored
        # BSON date was written with an aware UTC value. Normalize only for the
        # Python comparison; keep the original value for the exact CAS query.
        comparable_expiry = (
            expires_at.replace(tzinfo=timezone.utc)
            if expires_at.tzinfo is None else expires_at
        )
        if comparable_expiry > now:
            return expected_version
        if int(record.get("version", -1)) != expected_version:
            raise NexusAgentLifecycleError("Expired continuation version changed before recovery")

        aad = _scope_aad(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, actor_issuer=actor_issuer,
            actor_subject=actor_subject, run_id=run_id,
        )
        safe_to_resume = False
        try:
            # A checkpoint without a valid fencing token may belong to a legacy
            # worker that this protocol cannot fence. Fail closed rather than
            # assuming that an old process has stopped.
            _validate_worker_lease_id(record.get("active_worker_lease_id"))
            state = self._decrypt(record["encrypted_state"], aad)
            safe_to_resume = _is_recoverable_checkpoint(state)
        except (KeyError, NexusAgentLifecycleError):
            # Missing lease identity, authentication failure, or malformed
            # payload is terminal for this checkpoint.
            safe_to_resume = False

        next_status = "waiting" if safe_to_resume else "interrupted"
        fields = {
            "status": next_status,
            "active_worker_lease_id": None,
            "updated_at": now,
        }
        if safe_to_resume:
            # Give the authenticated owner a bounded window to claim the released
            # checkpoint. This is not a worker lease or a background retry.
            fields["expires_at"] = now + timedelta(seconds=1800)
        released = await self._continuations.find_one_and_update(
            {
                **scope,
                "version": expected_version,
                "status": record["status"],
                "active_worker_lease_id": record.get("active_worker_lease_id"),
                "expires_at": expires_at,
            },
            {"$set": fields, "$inc": {"version": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if released is None:
            raise NexusAgentLifecycleError("Expired worker lease changed during recovery")
        if not safe_to_resume:
            raise NexusAgentLifecycleError(
                "Expired worker checkpoint was unsafe or unauthenticatable and was interrupted"
            )
        return int(released["version"])

    async def claim_continuation(
        self, *, organization_id: str, project_id: str, conversation_id: str,
        actor_issuer: str, actor_subject: str, run_id: str,
        expected_version: int,
    ) -> dict[str, Any]:
        """Atomically claim a waiting continuation and issue a new fencing token."""
        await self._authorize_project_scope(
            organization_id=organization_id, project_id=project_id,
            actor_issuer=actor_issuer, actor_subject=actor_subject,
        )
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise NexusAgentLifecycleError("Continuation version is invalid")
        now = datetime.now(timezone.utc)
        expected_version = await self._reap_expired_worker(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, actor_issuer=actor_issuer,
            actor_subject=actor_subject, run_id=run_id,
            expected_version=expected_version, now=now,
        )
        new_worker_lease_id = uuid4().hex
        record = await self._continuations.find_one_and_update(
            {
                "organization_id": organization_id, "project_id": project_id,
                "conversation_id": conversation_id, "run_id": run_id,
                "actor_issuer": actor_issuer, "actor_subject": actor_subject,
                "version": expected_version, "status": "waiting",
                "expires_at": {"$gt": now},
            },
            {"$set": {"status": "running", "claimed_at": now, "updated_at": now,
                       "active_worker_lease_id": new_worker_lease_id},
             "$inc": {"version": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if record is None:
            raise NexusAgentLifecycleError("Continuation is unavailable, already claimed, expired, or outside this scope")
        aad = _scope_aad(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, actor_issuer=actor_issuer,
            actor_subject=actor_subject, run_id=run_id,
        )
        try:
            state = self._decrypt(record["encrypted_state"], aad)
        except NexusAgentLifecycleError:
            # An unauthenticatable claimed checkpoint must never be replayed.
            await self._continuations.find_one_and_update(
                {
                    "organization_id": organization_id,
                    "project_id": project_id,
                    "conversation_id": conversation_id,
                    "run_id": run_id,
                    "actor_issuer": actor_issuer,
                    "actor_subject": actor_subject,
                    "version": int(record["version"]),
                    "status": "running",
                },
                {"$set": {"status": "interrupted", "active_worker_lease_id": None, "updated_at": datetime.now(timezone.utc)}},
                return_document=ReturnDocument.AFTER,
            )
            raise
        if not _is_recoverable_checkpoint(state):
            await self._continuations.find_one_and_update(
                {
                    "organization_id": organization_id,
                    "project_id": project_id,
                    "conversation_id": conversation_id,
                    "run_id": run_id,
                    "actor_issuer": actor_issuer,
                    "actor_subject": actor_subject,
                    "version": int(record["version"]),
                    "status": "running",
                },
                {"$set": {"status": "interrupted", "active_worker_lease_id": None, "updated_at": datetime.now(timezone.utc)}},
                return_document=ReturnDocument.AFTER,
            )
            raise NexusAgentLifecycleError(
                "Continuation checkpoint is incomplete, unsafe, or incompatible with the current runtime and cannot be resumed"
            )
        return {
            "version": int(record["version"]),
            "status": record["status"],
            "state": state,
            "worker_lease_id": new_worker_lease_id,
        }

    async def complete_continuation(
        self, *, organization_id: str, project_id: str, conversation_id: str,
        actor_issuer: str, actor_subject: str, run_id: str,
        expected_version: int, worker_lease_id: str, result: dict[str, Any],
    ) -> int:
        """Complete only while the caller still holds the active worker lease."""
        worker_lease_id = _validate_worker_lease_id(worker_lease_id)

        await self._authorize_project_scope(
            organization_id=organization_id, project_id=project_id,
            actor_issuer=actor_issuer, actor_subject=actor_subject,
        )
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise NexusAgentLifecycleError("Continuation version is invalid")
        aad = _scope_aad(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, actor_issuer=actor_issuer,
            actor_subject=actor_subject, run_id=run_id,
        )
        now = datetime.now(timezone.utc)
        envelope = self._encrypt({"terminal_result": result}, aad)
        record = await self._continuations.find_one_and_update(
            {
                "organization_id": organization_id, "project_id": project_id,
                "conversation_id": conversation_id, "run_id": run_id,
                "actor_issuer": actor_issuer, "actor_subject": actor_subject,
                "version": expected_version, "status": {"$in": ["running", "stopping"]},
                "active_worker_lease_id": worker_lease_id,
                "expires_at": {"$gt": now},
            },
            {"$set": {"status": "completed", "encrypted_state": envelope,
                      "completed_at": now, "updated_at": now,
                      "active_worker_lease_id": None},
             "$inc": {"version": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if record is None:
            raise NexusAgentLifecycleError("Continuation cannot be completed from its current version or scope")
        return int(record["version"])

    async def fail_continuation(
        self, *, organization_id: str, project_id: str, conversation_id: str,
        actor_issuer: str, actor_subject: str, run_id: str,
        expected_version: int, worker_lease_id: str, failure_code: str,
    ) -> int:
        """Fail an active run only while the caller holds its current lease."""
        worker_lease_id = _validate_worker_lease_id(worker_lease_id)

        await self._authorize_project_scope(
            organization_id=organization_id, project_id=project_id,
            actor_issuer=actor_issuer, actor_subject=actor_subject,
        )
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise NexusAgentLifecycleError("Continuation version is invalid")
        if not isinstance(failure_code, str) or not failure_code or len(failure_code) > 128:
            raise NexusAgentLifecycleError("Continuation failure code is invalid")
        aad = _scope_aad(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, actor_issuer=actor_issuer,
            actor_subject=actor_subject, run_id=run_id,
        )
        now = datetime.now(timezone.utc)
        envelope = self._encrypt({"failure_code": failure_code}, aad)
        record = await self._continuations.find_one_and_update(
            {
                "organization_id": organization_id, "project_id": project_id,
                "conversation_id": conversation_id, "run_id": run_id,
                "actor_issuer": actor_issuer, "actor_subject": actor_subject,
                "version": expected_version, "status": {"$in": ["running", "stopping"]},
                "active_worker_lease_id": worker_lease_id,
                "expires_at": {"$gt": now},
            },
            {"$set": {"status": "failed", "encrypted_state": envelope,
                      "failed_at": now, "updated_at": now,
                      "active_worker_lease_id": None},
             "$inc": {"version": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if record is None:
            raise NexusAgentLifecycleError("Continuation cannot be failed from its current version or scope")
        return int(record["version"])

    async def issue_approval(
        self, *, organization_id: str, project_id: str, conversation_id: str,
        actor_issuer: str, actor_subject: str, run_id: str, tool_name: str,
        arguments_sha256: str, expires_in_seconds: int = 300,
    ) -> str:
        # Validate the caller-supplied scope and immutable tool binding before
        # performing tenant lookups. Invalid identities must fail as input errors,
        # not be masked by an unrelated project-membership denial.
        _scope_aad(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, actor_issuer=actor_issuer,
            actor_subject=actor_subject, run_id=run_id,
        )
        if (
            not isinstance(tool_name, str) or not tool_name.strip()
            or len(tool_name) > 128
            or not isinstance(arguments_sha256, str)
            or len(arguments_sha256) != 64
            or any(character not in "0123456789abcdef" for character in arguments_sha256)
        ):
            raise NexusAgentLifecycleError("Approval tool binding or argument digest is invalid")
        await self._authorize_project_scope(
            organization_id=organization_id, project_id=project_id,
            actor_issuer=actor_issuer, actor_subject=actor_subject,
        )
        if isinstance(expires_in_seconds, bool) or not isinstance(expires_in_seconds, int) or not 1 <= expires_in_seconds <= 600:
            raise NexusAgentLifecycleError("Approval expiry is outside the allowed range")
        approval_id = uuid4().hex
        now = datetime.now(timezone.utc)
        await self._approvals.insert_one({
            "approval_id": approval_id, "organization_id": organization_id,
            "project_id": project_id, "conversation_id": conversation_id,
            "actor_issuer": actor_issuer, "actor_subject": actor_subject,
            "run_id": run_id, "tool_name": tool_name,
            "arguments_sha256": arguments_sha256, "status": "pending",
            "created_at": now, "expires_at": now + timedelta(seconds=expires_in_seconds),
        })
        return approval_id

    async def approve_approval(
        self, *, approval_id: str, organization_id: str, project_id: str,
        conversation_id: str, actor_issuer: str, actor_subject: str,
        approver_issuer: str, approver_subject: str,
    ) -> dict[str, Any]:
        """Record an explicit, project-authorized approval before a tool consumes it."""
        await self._authorize_project_scope(
            organization_id=organization_id, project_id=project_id,
            actor_issuer=approver_issuer, actor_subject=approver_subject,
        )
        now = datetime.now(timezone.utc)
        approved = await self._approvals.find_one_and_update(
            {
                "approval_id": approval_id, "organization_id": organization_id,
                "project_id": project_id, "conversation_id": conversation_id,
                "actor_issuer": actor_issuer, "actor_subject": actor_subject,
                "status": "pending", "expires_at": {"$gt": now},
            },
            {"$set": {
                "status": "approved", "approved_at": now,
                "approved_by_issuer": approver_issuer,
                "approved_by_subject": approver_subject,
            }},
            return_document=ReturnDocument.AFTER,
        )
        if approved is None:
            raise NexusAgentLifecycleError("Approval is no longer pending, has expired, or is invalid.")
        return {
            "approval_id": approval_id, "status": "approved",
            "approved_at": now, "approved_by_issuer": approver_issuer,
            "approved_by_subject": approver_subject,
        }

    async def reject_approval(
        self, *, approval_id: str, organization_id: str, project_id: str,
        conversation_id: str, actor_issuer: str, actor_subject: str,
        approver_issuer: str, approver_subject: str,
    ) -> dict[str, Any]:
        """Record an explicit rejection; rejected approvals cannot be consumed."""
        await self._authorize_project_scope(
            organization_id=organization_id, project_id=project_id,
            actor_issuer=approver_issuer, actor_subject=approver_subject,
        )
        now = datetime.now(timezone.utc)
        rejected = await self._approvals.find_one_and_update(
            {
                "approval_id": approval_id, "organization_id": organization_id,
                "project_id": project_id, "conversation_id": conversation_id,
                "actor_issuer": actor_issuer, "actor_subject": actor_subject,
                "status": "pending", "expires_at": {"$gt": now},
            },
            {"$set": {
                "status": "rejected", "rejected_at": now,
                "rejected_by_issuer": approver_issuer,
                "rejected_by_subject": approver_subject,
            }},
            return_document=ReturnDocument.AFTER,
        )
        if rejected is None:
            raise NexusAgentLifecycleError("Approval is no longer pending, has expired, or is invalid.")
        return {
            "approval_id": approval_id, "status": "rejected",
            "rejected_at": now, "rejected_by_issuer": approver_issuer,
            "rejected_by_subject": approver_subject,
        }

    async def consume_approval(
        self, *, approval_id: str, organization_id: str, project_id: str,
        conversation_id: str, actor_issuer: str, actor_subject: str,
        run_id: str, tool_name: str, arguments_sha256: str,
    ) -> dict[str, Any]:
        await self._authorize_project_scope(
            organization_id=organization_id, project_id=project_id,
            actor_issuer=actor_issuer, actor_subject=actor_subject,
        )
        if (
            not isinstance(approval_id, str) or not approval_id
            or not isinstance(tool_name, str) or not tool_name.strip()
            or len(tool_name) > 128
            or not isinstance(arguments_sha256, str)
            or len(arguments_sha256) != 64
            or any(character not in "0123456789abcdef" for character in arguments_sha256)
        ):
            raise NexusAgentLifecycleError("Approval binding is invalid")
        _scope_aad(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, actor_issuer=actor_issuer,
            actor_subject=actor_subject, run_id=run_id,
        )
        record = await self._approvals.find_one({"approval_id": approval_id})
        if (
            record is None
            or record.get("organization_id") != organization_id
            or record.get("project_id") != project_id
            or record.get("conversation_id") != conversation_id
            or record.get("actor_issuer") != actor_issuer
            or record.get("actor_subject") != actor_subject
            or record.get("run_id") != run_id
            or record.get("tool_name") != tool_name
            or record.get("arguments_sha256") != arguments_sha256
        ):
            raise NexusAgentLifecycleError("Approval binding is invalid or mismatched.")
        if record.get("status") == "pending":
            raise NexusAgentLifecycleError("Approval has not been explicitly approved.")
        if record.get("status") == "rejected":
            raise NexusAgentLifecycleError("Approval was rejected.")
        if record.get("status") == "consumed":
            raise NexusAgentLifecycleError("Approval has already been consumed.")
        if record.get("status") != "approved":
            raise NexusAgentLifecycleError("Approval status is invalid.")
        now = datetime.now(timezone.utc)
        approval = await self._approvals.find_one_and_update(
            {
                "approval_id": approval_id, "organization_id": organization_id,
                "project_id": project_id, "conversation_id": conversation_id,
                "actor_issuer": actor_issuer, "actor_subject": actor_subject,
                "run_id": run_id, "tool_name": tool_name,
                "arguments_sha256": arguments_sha256,
                "status": "approved", "expires_at": {"$gt": now},
            },
            {"$set": {"status": "consumed", "consumed_at": now}},
            return_document=ReturnDocument.AFTER,
        )
        if approval is None:
            raise NexusAgentLifecycleError("Approval is invalid, expired, mismatched, or already consumed")
        return approval

    async def next_evidence_sequence(
        self, *, organization_id: str, project_id: str, conversation_id: str,
        actor_issuer: str, actor_subject: str, run_id: str,
    ) -> int:
        """Return the next monotonic evidence sequence for a resumed run."""
        await self._authorize_project_scope(
            organization_id=organization_id, project_id=project_id,
            actor_issuer=actor_issuer, actor_subject=actor_subject,
        )
        latest = await self._evidence.find_one({
            "organization_id": organization_id, "project_id": project_id,
            "conversation_id": conversation_id, "actor_issuer": actor_issuer,
            "actor_subject": actor_subject, "run_id": run_id,
        }, sort=[("sequence", -1)])
        return int(latest["sequence"]) + 1 if latest is not None else 1

    async def append_evidence(
        self, *, organization_id: str, project_id: str, conversation_id: str,
        actor_issuer: str, actor_subject: str, run_id: str, sequence: int,
        event_type: str, worker_lease_id: str, evidence: dict[str, Any],
    ) -> str:
        worker_lease_id = _validate_worker_lease_id(worker_lease_id)
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1:
            raise NexusAgentLifecycleError("Evidence sequence is invalid")
        if (
            not isinstance(event_type, str) or not event_type.strip()
            or len(event_type) > 64 or not isinstance(evidence, dict)
        ):
            raise NexusAgentLifecycleError("Evidence event or payload is invalid")
        await self._authorize_project_scope(
            organization_id=organization_id, project_id=project_id,
            actor_issuer=actor_issuer, actor_subject=actor_subject,
        )
        aad = _scope_aad(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, actor_issuer=actor_issuer,
            actor_subject=actor_subject, run_id=run_id,
        )
        now = datetime.now(timezone.utc)
        safe_evidence = self._encrypt(evidence, aad)
        digest = hashlib.sha256(_canonical(safe_evidence)).hexdigest()
        active_lease_query = {
            "organization_id": organization_id, "project_id": project_id,
            "conversation_id": conversation_id, "run_id": run_id,
            "actor_issuer": actor_issuer, "actor_subject": actor_subject,
            "status": {"$in": ["running", "stopping"]},
            "active_worker_lease_id": worker_lease_id,
            "expires_at": {"$gt": now},
        }
        # The lease check and evidence insert share one Mongo transaction. The
        # conditional write to the continuation document forces a write conflict
        # with a concurrent stop acknowledgement/recovery claim, so a stale
        # worker cannot pass a read check and insert evidence after lease rotation.
        async with self._client.start_session() as session, await session.start_transaction():
            active = await self._continuations.find_one_and_update(
                active_lease_query,
                {"$set": {"last_evidence_at": now}},
                return_document=ReturnDocument.AFTER,
                session=session,
            )
            if active is None:
                raise NexusAgentLifecycleError(
                    "Evidence writer no longer holds the active worker lease"
                )
            await self._evidence.insert_one({
                "organization_id": organization_id, "project_id": project_id,
                "conversation_id": conversation_id, "actor_issuer": actor_issuer,
                "actor_subject": actor_subject, "run_id": run_id, "sequence": sequence,
                "event_type": event_type, "encrypted_evidence": safe_evidence,
                "evidence_sha256": digest, "created_at": now,
            }, session=session)
        return digest
