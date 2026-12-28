"""Durable, scope-bound one-use approvals and dispatch recovery for NEXUS.

This store is deliberately not wired into the stateless agent runtime. It is a
persistence boundary for the future authenticated approval/dispatch flow; write
tools remain unavailable until API issuance, UI consent, worker dispatch and
restart/concurrency tests are integrated and reviewed.
"""
from __future__ import annotations

import hashlib
import re
import secrets
from urllib.parse import urlsplit
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from pymongo import ASCENDING, ReturnDocument
from pymongo.errors import DuplicateKeyError

from odei_api.services.project_lifecycle import fence_project_write
from odei_api.services.secret_redaction import redact_secrets

_IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@/-]{0,127}$")
_TOOL_NAME = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_APPROVAL_ID = re.compile(r"^[0-9a-f]{32}$")
_DISPATCH_TOKEN = re.compile(r"^[0-9a-f]{64}$")
_MAX_SUMMARY_CHARS = 1000


def _is_valid_issuer(value: str) -> bool:
    """Require an unambiguous HTTPS issuer URI with a valid authority."""
    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in value)
        or any(char in value for char in ("\\\\", "?", "#"))
    ):
        return False
    try:
        parsed = urlsplit(value)
        _ = parsed.port
    except ValueError:
        return False
    return (
        parsed.scheme.lower() == "https"
        and bool(parsed.netloc)
        and bool(parsed.hostname)
        and parsed.username is None
        and parsed.password is None
        and not parsed.query
        and not parsed.fragment
    )


class GovernedToolApprovalError(RuntimeError):
    """Invalid approval request or durable approval transition."""


class GovernedToolApprovalConflict(GovernedToolApprovalError):
    """An approval was consumed, expired, or changed concurrently."""


class MongoGovernedToolApprovalStore:
    """MongoDB approval ledger with atomic one-use dispatch and uncertainty states.

    Every mutation is transactionally fenced against project deletion. The unique
    invocation key prevents multiple approvals for the same model tool call.
    Consuming an approval moves it to dispatching before side effects begin.
    A crashed/expired dispatch is marked uncertain and must never be replayed
    automatically because the external operation may already have succeeded.
    """

    def __init__(self, collection: Any, client: Any, projects: Any) -> None:
        if client is None or projects is None:
            raise ValueError("Transactional client and project lifecycle storage are required")
        self._approvals = collection
        self._client = client
        self._projects = projects

    async def initialize(self) -> None:
        await self._approvals.create_index(
            [("organization_id", ASCENDING), ("project_id", ASCENDING),
             ("conversation_id", ASCENDING), ("run_id", ASCENDING),
             ("tool_call_id", ASCENDING)],
            unique=True,
            partialFilterExpression={"status": "pending"},
            name="nexus_tool_approval_one_pending_per_invocation",
        )
        await self._approvals.create_index(
            [("organization_id", ASCENDING), ("project_id", ASCENDING),
             ("status", ASCENDING), ("expires_at", ASCENDING)],
            name="nexus_tool_approval_pending_expiry",
        )
        await self._approvals.create_index(
            [("status", ASCENDING), ("dispatch_lease_expires_at", ASCENDING)],
            name="nexus_tool_approval_dispatch_recovery",
        )

    @staticmethod
    def _validate_identity(value: str, field: str) -> str:
        if not isinstance(value, str) or not value.strip() or len(value) > 512:
            raise ValueError(f"{field} is invalid")
        if any(ord(char) < 32 or ord(char) == 127 for char in value):
            raise ValueError(f"{field} is invalid")
        return value

    @staticmethod
    def _validate_scope(**values: str) -> None:
        for field, value in values.items():
            if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
                raise ValueError(f"{field} is invalid")

    async def create_pending(
        self, *, organization_id: str, project_id: str,
        conversation_id: str, run_id: str, tool_name: str,
        tool_call_id: str, arguments_sha256: str,
        requester_issuer: str, requester_subject: str,
        approved_by_issuer: str, approved_by_subject: str,
        expires_in_seconds: int = 300,
    ) -> dict[str, Any]:
        """Persist an approval only after an authenticated human decision."""
        self._validate_scope(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, run_id=run_id,
            tool_call_id=tool_call_id,
        )
        if not isinstance(tool_name, str) or not _TOOL_NAME.fullmatch(tool_name):
            raise ValueError("tool_name is invalid")
        if not isinstance(arguments_sha256, str) or not _SHA256.fullmatch(arguments_sha256):
            raise ValueError("arguments_sha256 must be a lowercase SHA-256 digest")
        for field, value in (
            ("requester_issuer", requester_issuer),
            ("requester_subject", requester_subject),
            ("approved_by_issuer", approved_by_issuer),
            ("approved_by_subject", approved_by_subject),
        ):
            self._validate_identity(value, field)
        if not _is_valid_issuer(requester_issuer) or not _is_valid_issuer(approved_by_issuer):
            raise ValueError("identity issuers must be valid HTTPS issuer URIs")
        if (
            isinstance(expires_in_seconds, bool)
            or not isinstance(expires_in_seconds, int)
            or not 30 <= expires_in_seconds <= 600
        ):
            raise ValueError("approval expiry must be between 30 and 600 seconds")

        now = datetime.now(timezone.utc)
        approval_id = uuid4().hex
        document = {
            "_id": approval_id,
            "approval_id": approval_id,
            "organization_id": organization_id,
            "project_id": project_id,
            "conversation_id": conversation_id,
            "run_id": run_id,
            "tool_name": tool_name,
            "tool_call_id": tool_call_id,
            "arguments_sha256": arguments_sha256,
            "requester_issuer": requester_issuer,
            "requester_subject": requester_subject,
            "approved_by_issuer": approved_by_issuer,
            "approved_by_subject": approved_by_subject,
            "status": "pending",
            "version": 1,
            "created_at": now,
            "expires_at": now + timedelta(seconds=expires_in_seconds),
            "consumed_at": None,
            "dispatch_lease_expires_at": None,
            "finished_at": None,
            "result_summary": None,
            "failure_code": None,
        }
        try:
            async with self._client.start_session() as session:
                async def persist(active_session: Any) -> None:
                    await fence_project_write(
                        self._projects, organization_id=organization_id,
                        project_id=project_id, session=active_session,
                    )
                    invocation = {
                        "organization_id": organization_id,
                        "project_id": project_id,
                        "conversation_id": conversation_id,
                        "run_id": run_id,
                        "tool_call_id": tool_call_id,
                        "status": {"$ne": "expired"},
                    }
                    existing = await self._approvals.find_one(
                        invocation, session=active_session,
                    )
                    if existing is not None:
                        if existing.get("status") != "pending":
                            raise GovernedToolApprovalConflict(
                                "This invocation already has a live or terminal approval record"
                            )
                        existing_expiry = existing.get("expires_at")
                        existing_version = existing.get("version")
                        if (
                            not isinstance(existing_expiry, datetime)
                            or type(existing_version) is not int
                            or existing_version < 1
                        ):
                            raise GovernedToolApprovalConflict(
                                "The persisted approval record is malformed"
                            )
                        # BSON datetimes are decoded as naive UTC unless the
                        # collection uses tz-aware codec options. Normalize before
                        # comparing with this method's aware UTC clock value.
                        if existing_expiry.tzinfo is None:
                            existing_expiry = existing_expiry.replace(tzinfo=timezone.utc)
                        if existing_expiry > now:
                            raise GovernedToolApprovalConflict(
                                "This invocation already has a live or terminal approval record"
                            )
                        await self._approvals.update_one(
                            {
                                "_id": existing["_id"],
                                "status": "pending",
                                "version": existing_version,
                                "expires_at": {"$lte": now},
                            },
                            {
                                "$set": {
                                    "status": "expired",
                                    "finished_at": now,
                                    "failure_code": "APPROVAL_EXPIRED",
                                },
                                "$inc": {"version": 1},
                            },
                            session=active_session,
                        )
                    await self._approvals.insert_one(document, session=active_session)

                await session.with_transaction(persist)
        except DuplicateKeyError as exc:
            raise GovernedToolApprovalConflict(
                "A pending approval already exists for this tool invocation"
            ) from exc
        return document

    async def get(
        self, *, organization_id: str, project_id: str, approval_id: str,
    ) -> dict[str, Any] | None:
        if not isinstance(approval_id, str) or not _APPROVAL_ID.fullmatch(approval_id):
            return None
        return await self._approvals.find_one({
            "_id": approval_id,
            "organization_id": organization_id,
            "project_id": project_id,
        })

    async def consume_for_dispatch(
        self, *, approval_id: str, organization_id: str, project_id: str,
        conversation_id: str, run_id: str, tool_name: str,
        tool_call_id: str, arguments_sha256: str,
        requester_issuer: str, requester_subject: str,
        actor_issuer: str, actor_subject: str,
        dispatch_lease_seconds: int = 120,
    ) -> dict[str, Any] | None:
        """Atomically consume the exact approval and acquire its dispatch lease."""
        self._validate_scope(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, run_id=run_id,
            tool_call_id=tool_call_id,
        )
        if not isinstance(approval_id, str) or not _APPROVAL_ID.fullmatch(approval_id):
            return None
        if not isinstance(tool_name, str) or not _TOOL_NAME.fullmatch(tool_name):
            return None
        if not isinstance(arguments_sha256, str) or not _SHA256.fullmatch(arguments_sha256):
            return None
        self._validate_identity(requester_issuer, "requester_issuer")
        self._validate_identity(requester_subject, "requester_subject")
        self._validate_identity(actor_issuer, "actor_issuer")
        self._validate_identity(actor_subject, "actor_subject")
        if not _is_valid_issuer(actor_issuer):
            return None
        if (
            isinstance(dispatch_lease_seconds, bool)
            or not isinstance(dispatch_lease_seconds, int)
            or not 30 <= dispatch_lease_seconds <= 900
        ):
            raise ValueError("dispatch lease must be between 30 and 900 seconds")

        now = datetime.now(timezone.utc)
        dispatch_token = secrets.token_hex(32)
        async with self._client.start_session() as session:
            async def consume(active_session: Any) -> dict[str, Any] | None:
                await fence_project_write(
                    self._projects, organization_id=organization_id,
                    project_id=project_id, session=active_session,
                )
                return await self._approvals.find_one_and_update(
                    {
                        "_id": approval_id,
                        "organization_id": organization_id,
                        "project_id": project_id,
                        "conversation_id": conversation_id,
                        "run_id": run_id,
                        "tool_name": tool_name,
                        "tool_call_id": tool_call_id,
                        "arguments_sha256": arguments_sha256,
                        "requester_issuer": requester_issuer,
                        "requester_subject": requester_subject,
                        "approved_by_issuer": actor_issuer,
                        "approved_by_subject": actor_subject,
                        "status": "pending",
                        "expires_at": {"$gt": now},
                    },
                    {
                        "$set": {
                            "status": "dispatching",
                            "dispatch_token_sha256": hashlib.sha256(dispatch_token.encode("ascii")).hexdigest(),
                            "consumed_at": now,
                            "dispatch_lease_expires_at": now + timedelta(
                                seconds=dispatch_lease_seconds
                            ),
                        },
                        "$inc": {"version": 1},
                    },
                    return_document=ReturnDocument.AFTER,
                    session=active_session,
                )

            consumed = await session.with_transaction(consume)
        if consumed is not None:
            consumed["dispatch_token"] = dispatch_token
        return consumed

    async def finish_dispatch(
        self, *, approval_id: str, organization_id: str, project_id: str,
        status: str, dispatch_token: str,
        result_summary: str | None = None,
        failure_code: str | None = None,
    ) -> dict[str, Any] | None:
        """Close a dispatch; uncertain is terminal and is never auto-replayed."""
        if not isinstance(status, str) or status not in {"completed", "failed", "uncertain"}:
            raise ValueError("dispatch final status is invalid")
        if result_summary is not None:
            if not isinstance(result_summary, str) or len(result_summary) > _MAX_SUMMARY_CHARS:
                raise ValueError("dispatch result summary is invalid")
            result_summary = redact_secrets(result_summary.strip())[:_MAX_SUMMARY_CHARS]
        if failure_code is not None and (
            not isinstance(failure_code, str)
            or not re.fullmatch(r"[A-Z][A-Z0-9_]{0,63}", failure_code)
        ):
            raise ValueError("failure_code is invalid")
        if not isinstance(approval_id, str) or not _APPROVAL_ID.fullmatch(approval_id):
            return None
        if not isinstance(dispatch_token, str) or not _DISPATCH_TOKEN.fullmatch(dispatch_token):
            return None

        now = datetime.now(timezone.utc)
        async with self._client.start_session() as session:
            async def finish(active_session: Any) -> dict[str, Any] | None:
                await fence_project_write(
                    self._projects, organization_id=organization_id,
                    project_id=project_id, session=active_session,
                    allow_deleting=True,
                )
                return await self._approvals.find_one_and_update(
                    {
                        "_id": approval_id,
                        "organization_id": organization_id,
                        "project_id": project_id,
                        "status": "dispatching",
                        "dispatch_token_sha256": hashlib.sha256(
                            dispatch_token.encode("ascii")
                        ).hexdigest(),
                        "dispatch_lease_expires_at": {"$gt": now},
                    },
                    {
                        "$set": {
                            "status": status,
                            "dispatch_token_sha256": None,
                            "finished_at": now,
                            "dispatch_lease_expires_at": None,
                            "result_summary": result_summary,
                            "failure_code": failure_code,
                        },
                        "$inc": {"version": 1},
                    },
                    return_document=ReturnDocument.AFTER,
                    session=active_session,
                )

            return await session.with_transaction(finish)

    async def recover_expired_dispatches(self, *, limit: int = 100) -> int:
        """Mark abandoned dispatch leases uncertain; never retry possible side effects."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("recovery limit must be between 1 and 500")
        now = datetime.now(timezone.utc)
        cursor = self._approvals.find({
            "status": "dispatching",
            "dispatch_lease_expires_at": {"$lte": now},
        }).sort("dispatch_lease_expires_at", ASCENDING).limit(limit)
        stale = await cursor.to_list(length=limit)
        recovered = 0
        for item in stale:
            async with self._client.start_session() as session:
                async def recover(active_session: Any, item: dict[str, Any] = item) -> int:
                    await fence_project_write(
                        self._projects,
                        organization_id=item["organization_id"],
                        project_id=item["project_id"],
                        session=active_session,
                        allow_deleting=True,
                    )
                    result = await self._approvals.update_one(
                        {
                            "_id": item["_id"],
                            "organization_id": item["organization_id"],
                            "project_id": item["project_id"],
                            "status": "dispatching",
                            "version": item["version"],
                            "dispatch_lease_expires_at": {"$lte": now},
                        },
                        {
                            "$set": {
                                "status": "uncertain",
                                "finished_at": now,
                                "dispatch_lease_expires_at": None,
                                "dispatch_token_sha256": None,
                                "failure_code": "DISPATCH_LEASE_EXPIRED",
                                "result_summary": (
                                    "Dispatch lease expired; external side-effect outcome requires reconciliation"
                                ),
                            },
                            "$inc": {"version": 1},
                        },
                        session=active_session,
                    )
                    return result.modified_count

                recovered += await session.with_transaction(recover)
        return recovered
