"""Durable, tenant-bound one-use approvals for governed NEXUS tool calls."""
from __future__ import annotations

import re
from urllib.parse import urlsplit
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from pymongo import ReturnDocument

from odei_api.services.project_lifecycle import fence_project_write

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@/-]{0,127}$")
_TOOL_NAME = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


class GovernedToolApprovalConflict(RuntimeError):
    """An approval is invalid, expired, already consumed, or no longer recoverable."""


class MongoGovernedToolApprovalStore:
    """Persist exact-action approvals and atomically consume them across API workers.

    A consumed approval is never returned to pending. Expired in-flight claims are
    moved to recovery_required for an explicit reconciliation workflow; they are
    never automatically re-executed because the side effect may have happened
    before a worker crashed.
    """

    def __init__(self, collection: Any, client: Any, projects: Any) -> None:
        self._approvals = collection
        self._client = client
        self._projects = projects

    async def initialize(self) -> None:
        await self._approvals.create_index(
            [("approval_id", 1)], unique=True,
        )
        await self._approvals.create_index(
            [("organization_id", 1), ("project_id", 1), ("status", 1), ("expires_at", 1)],
        )
        await self._approvals.create_index(
            [("status", 1), ("lease_expires_at", 1)],
        )

    @staticmethod
    def _validate_binding(
        *, organization_id: str, project_id: str, conversation_id: str, task_id: str,
        run_id: str, actor_issuer: str, actor_subject: str,
        tool_name: str, arguments_sha256: str,
    ) -> None:
        for value, field in (
            (organization_id, "organization_id"), (project_id, "project_id"),
            (conversation_id, "conversation_id"), (task_id, "task_id"), (run_id, "run_id"), (actor_subject, "actor_subject"),
        ):
            if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
                raise ValueError(f"{field} is invalid")
        if (
            not isinstance(actor_issuer, str)
            or not actor_issuer
            or len(actor_issuer) > 512
            or actor_issuer != actor_issuer.strip()
            or any(character.isspace() or ord(character) < 32 for character in actor_issuer)
            or "\\" in actor_issuer
            or "?" in actor_issuer
            or "#" in actor_issuer
        ):
            raise ValueError("actor_issuer is invalid")
        try:
            issuer = urlsplit(actor_issuer)
            hostname = issuer.hostname
            port = issuer.port
            if hostname is not None:
                hostname.encode("idna")
        except (UnicodeError, ValueError):
            raise ValueError("actor_issuer is invalid") from None
        if (
            issuer.scheme != "https"
            or not issuer.netloc
            or not hostname
            or issuer.username is not None
            or issuer.password is not None
            or issuer.query
            or issuer.fragment
            or "%" in issuer.netloc
            or (port is not None and not 1 <= port <= 65535)
        ):
            raise ValueError("actor_issuer is invalid")
        if not isinstance(tool_name, str) or not _TOOL_NAME.fullmatch(tool_name):
            raise ValueError("tool_name is invalid")
        if not isinstance(arguments_sha256, str) or not _SHA256.fullmatch(arguments_sha256):
            raise ValueError("arguments_sha256 is invalid")

    async def create(
        self, *, organization_id: str, project_id: str, conversation_id: str, task_id: str,
        run_id: str, actor_issuer: str, actor_subject: str,
        tool_name: str, arguments_sha256: str,
        expires_in_seconds: int = 300,
    ) -> dict[str, Any]:
        self._validate_binding(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, task_id=task_id, run_id=run_id, actor_issuer=actor_issuer,
            actor_subject=actor_subject, tool_name=tool_name,
            arguments_sha256=arguments_sha256,
        )
        if isinstance(expires_in_seconds, bool) or not isinstance(expires_in_seconds, int) or not 30 <= expires_in_seconds <= 600:
            raise ValueError("approval expiry must be between 30 and 600 seconds")
        approval_id = uuid4().hex
        document = {
            "_id": approval_id,
            "approval_id": approval_id,
            "organization_id": organization_id,
            "project_id": project_id,
            "conversation_id": conversation_id,
            "task_id": task_id,
            "run_id": run_id,
            "actor_issuer": actor_issuer,
            "actor_subject": actor_subject,
            "tool_name": tool_name,
            "arguments_sha256": arguments_sha256,
            "status": "pending",
            "version": 1,
            "created_at": None,
            "expires_at": None,
            "consumed_at": None,
            "lease_expires_at": None,
            "finished_at": None,
            "result_sha256": None,
            "failure_code": None,
        }
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            await self._approvals.insert_one(document, session=session)
            created = await self._approvals.find_one_and_update(
                {"_id": approval_id},
                [{
                    "$set": {
                        "created_at": "$NOW",
                        "expires_at": {
                            "$dateAdd": {
                                "startDate": "$NOW",
                                "unit": "second",
                                "amount": expires_in_seconds,
                            }
                        },
                    }
                }],
                return_document=ReturnDocument.AFTER,
                session=session,
            )
        if created is None:
            raise RuntimeError("approval creation timestamp could not be persisted")
        return created

    async def consume(
        self, *, approval_id: str, organization_id: str, project_id: str,
        conversation_id: str, task_id: str, run_id: str, actor_issuer: str, actor_subject: str,
        tool_name: str, arguments_sha256: str, lease_seconds: int = 60,
    ) -> dict[str, Any] | None:
        self._validate_binding(
            organization_id=organization_id, project_id=project_id,
            conversation_id=conversation_id, task_id=task_id, run_id=run_id, actor_issuer=actor_issuer,
            actor_subject=actor_subject, tool_name=tool_name,
            arguments_sha256=arguments_sha256,
        )
        if not isinstance(approval_id, str) or not re.fullmatch(r"[0-9a-f]{32}", approval_id):
            return None
        if isinstance(lease_seconds, bool) or not isinstance(lease_seconds, int) or not 10 <= lease_seconds <= 300:
            raise ValueError("approval claim lease must be between 10 and 300 seconds")
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            return await self._approvals.find_one_and_update(
                {
                    "_id": approval_id,
                    "approval_id": approval_id,
                    "organization_id": organization_id,
                    "project_id": project_id,
                    "conversation_id": conversation_id,
                    "task_id": task_id,
                    "run_id": run_id,
                    "actor_issuer": actor_issuer,
                    "actor_subject": actor_subject,
                    "tool_name": tool_name,
                    "arguments_sha256": arguments_sha256,
                    "status": "pending",
                    "$expr": {"$gt": ["$expires_at", "$$NOW"]},
                },
                [{
                    "$set": {
                        "status": "consuming",
                        "claim_id": uuid4().hex,
                        "consumed_at": "$NOW",
                        "lease_expires_at": {
                            "$dateAdd": {
                                "startDate": "$NOW",
                                "unit": "second",
                                "amount": lease_seconds,
                            }
                        },
                        "version": {"$add": ["$version", 1]},
                    }
                }],
                return_document=ReturnDocument.AFTER,
                session=session,
            )

    async def finish(
        self, *, approval_id: str, claim_id: str, organization_id: str, project_id: str,
        status: str, result_sha256: str | None = None,
        failure_code: str | None = None,
    ) -> dict[str, Any] | None:
        if not isinstance(approval_id, str) or not re.fullmatch(r"[0-9a-f]{32}", approval_id):
            raise ValueError("approval identifier is invalid")
        if not isinstance(claim_id, str) or not re.fullmatch(r"[0-9a-f]{32}", claim_id):
            raise ValueError("approval claim identifier is invalid")
        if not isinstance(status, str) or status not in {"succeeded", "failed"}:
            raise ValueError("approval final status is invalid")
        if result_sha256 is not None and (
            not isinstance(result_sha256, str) or not _SHA256.fullmatch(result_sha256)
        ):
            raise ValueError("result_sha256 is invalid")
        if failure_code is not None and (
            not isinstance(failure_code, str) or not re.fullmatch(r"[A-Z0-9_]{1,64}", failure_code)
        ):
            raise ValueError("failure_code is invalid")
        if status == "succeeded" and result_sha256 is None:
            raise ValueError("successful tool completion requires a result digest")
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session, allow_deleting=True,
            )
            return await self._approvals.find_one_and_update(
                {
                    "approval_id": approval_id,
                    "organization_id": organization_id,
                    "project_id": project_id,
                    "claim_id": claim_id,
                    "status": "consuming",
                    "$expr": {"$gt": ["$lease_expires_at", "$$NOW"]},
                },
                [
                    {
                        "$set": {
                            "status": status,
                            "finished_at": "$NOW",
                            "result_sha256": result_sha256,
                            "failure_code": failure_code,
                            "version": {"$add": ["$version", 1]},
                        }
                    },
                    {"$unset": "lease_expires_at"},
                ],
                return_document=ReturnDocument.AFTER,
                session=session,
            )

    async def mark_expired_claims_for_recovery(self, *, limit: int = 100) -> int:
        """Fence expired in-flight approvals for operator recovery; never requeue them."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("recovery batch limit is invalid")
        cursor = self._approvals.find({
            "status": "consuming",
            "$expr": {"$lte": ["$lease_expires_at", "$$NOW"]},
        }).sort("lease_expires_at", 1).limit(limit)
        identifiers = [row["approval_id"] async for row in cursor]
        if not identifiers:
            return 0
        result = await self._approvals.update_many(
            {
                "approval_id": {"$in": identifiers},
                "status": "consuming",
                "$expr": {"$lte": ["$lease_expires_at", "$$NOW"]},
            },
            [
                {
                    "$set": {
                        "status": "recovery_required",
                        "recovery_required_at": "$NOW",
                        "version": {"$add": ["$version", 1]},
                    }
                },
                {"$unset": "lease_expires_at"},
            ],
        )
        return result.modified_count
