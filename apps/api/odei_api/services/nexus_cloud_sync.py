"""Durable, opt-in cloud-agent skill synchronization outbox worker."""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
from pymongo import ReturnDocument
from pymongo.errors import PyMongoError

from odei_api.config import Settings

logger = logging.getLogger(__name__)
_MAX_PAYLOAD_BYTES = 64_000
_MAX_ATTEMPTS = 10


def cloud_owner_key(settings: Settings, issuer: str, subject: str) -> str:
    if settings.nexus_cloud_agent_sync_token is None:
        raise ValueError("Cloud-agent synchronization is not configured")
    secret = settings.nexus_cloud_agent_sync_token.get_secret_value().encode("ascii")
    identity = (issuer + "\\0" + subject).encode("utf-8")
    return hmac.new(secret, identity, hashlib.sha256).hexdigest()


async def enqueue_cloud_sync_event(
    database,
    *,
    settings: Settings,
    organization_id: str,
    project_id: str,
    owner_issuer: str,
    owner_subject: str,
    event_type: str,
    payload: dict,
) -> str | None:
    """Persist an idempotent delivery event only when cloud sync is configured."""
    if not settings.nexus_cloud_agent_sync_url or not settings.nexus_cloud_agent_sync_token:
        return None
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(encoded) > _MAX_PAYLOAD_BYTES:
        raise ValueError("Cloud-agent synchronization payload exceeds its size limit")
    sync_id = uuid4().hex
    now = datetime.now(timezone.utc)
    await database["nexus_cloud_agent_sync_outbox"].insert_one({
        "sync_id": sync_id,
        "organization_id": organization_id,
        "project_id": project_id,
        "owner_key": cloud_owner_key(settings, owner_issuer, owner_subject),
        "event_type": event_type,
        "payload": payload,
        "status": "pending",
        "attempts": 0,
        "created_at": now,
        "updated_at": now,
        "next_attempt_at": now,
        "lease_expires_at": None,
    })
    return sync_id


class CloudAgentSyncWorker:
    """Leased MongoDB outbox worker with bounded retries and remote idempotency."""

    def __init__(
        self,
        database,
        *,
        settings: Settings,
        client: httpx.AsyncClient | None = None,
        worker_id: str | None = None,
    ) -> None:
        if not settings.nexus_cloud_agent_sync_url or not settings.nexus_cloud_agent_sync_token:
            raise ValueError("Cloud-agent synchronization is not configured")
        self._database = database
        self._settings = settings
        self._client = client or httpx.AsyncClient(
            timeout=httpx.Timeout(15.0, connect=5.0),
            follow_redirects=False,
            trust_env=False,
        )
        self._owns_client = client is None
        self._worker_id = worker_id or uuid4().hex

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def run_once(self) -> bool:
        now = datetime.now(timezone.utc)
        collection = self._database["nexus_cloud_agent_sync_outbox"]
        claim_token = uuid4().hex
        event = await collection.find_one_and_update(
            {
                "attempts": {"$lt": _MAX_ATTEMPTS},
                "$or": [
                    {"status": "pending", "next_attempt_at": {"$lte": now}},
                    {"status": "claimed", "lease_expires_at": {"$lte": now}},
                ],
            },
            {
                "$set": {
                    "status": "claimed", "worker_id": self._worker_id,
                    "claim_token": claim_token,
                    "lease_expires_at": now + timedelta(seconds=45), "updated_at": now,
                },
                "$inc": {"attempts": 1},
            },
            sort=[("created_at", 1)],
            return_document=ReturnDocument.AFTER,
        )
        if event is None:
            return False
        payload = {
            "event_id": event["sync_id"],
            "organization_id": event["organization_id"],
            "project_id": event["project_id"],
            "owner_key": event["owner_key"],
            "event_type": event["event_type"],
            "payload": event["payload"],
        }
        try:
            encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            if len(encoded) > _MAX_PAYLOAD_BYTES:
                raise ValueError("Cloud-agent synchronization payload exceeds its size limit")
            async with self._client.stream(
                "POST", self._settings.nexus_cloud_agent_sync_url,
                headers={
                    "Authorization": "Bearer " + self._settings.nexus_cloud_agent_sync_token.get_secret_value(),
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "Idempotency-Key": event["sync_id"],
                    "X-ODEI-Sync-Version": "1",
                },
                content=encoded,
            ) as response:
                if response.status_code < 200 or response.status_code >= 300:
                    if response.status_code not in {408, 425, 429} and response.status_code < 500:
                        raise _PermanentSyncError("Cloud-agent endpoint rejected the synchronization event")
                    raise httpx.HTTPStatusError(
                        "Cloud-agent endpoint returned a retryable status",
                        request=response.request, response=response,
                    )
                response_bytes = 0
                async for chunk in response.aiter_bytes():
                    response_bytes += len(chunk)
                    if response_bytes > 4_096:
                        raise _PermanentSyncError("Cloud-agent endpoint returned an oversized response")
            await self._finish(event["sync_id"], claim_token=event["claim_token"], status="completed")
        except _PermanentSyncError as exc:
            await self._finish(event["sync_id"], claim_token=event["claim_token"], status="failed", error=type(exc).__name__)
        except (httpx.HTTPError, ValueError) as exc:
            attempts = int(event.get("attempts", 1))
            terminal = attempts >= _MAX_ATTEMPTS
            delay = min(300, 2 ** min(attempts, 8))
            await self._finish(
                event["sync_id"], claim_token=event["claim_token"], status="failed" if terminal else "pending",
                error=type(exc).__name__,
                next_attempt_at=datetime.now(timezone.utc) + timedelta(seconds=delay),
            )
            logger.warning("Cloud-agent sync delivery failed: %s", type(exc).__name__)
        return True

    async def _finish(
        self, sync_id: str, *, claim_token: str, status: str, error: str | None = None,
        next_attempt_at: datetime | None = None,
    ) -> None:
        values = {
            "status": status, "worker_id": None, "claim_token": None, "lease_expires_at": None,
            "updated_at": datetime.now(timezone.utc),
        }
        if error:
            values["last_error"] = error
        if next_attempt_at:
            values["next_attempt_at"] = next_attempt_at
        await self._database["nexus_cloud_agent_sync_outbox"].update_one(
            {"sync_id": sync_id, "status": "claimed", "worker_id": self._worker_id,
             "claim_token": claim_token},
            {"$set": values},
        )

    async def run_forever(self, stop_event: asyncio.Event) -> None:
        while not stop_event.is_set():
            try:
                worked = await self.run_once()
            except (PyMongoError, httpx.HTTPError, ValueError, RuntimeError) as exc:
                logger.warning("Cloud-agent sync worker iteration failed: %s", type(exc).__name__)
                worked = False
            if not worked:
                try:
                    await asyncio.wait_for(stop_event.wait(), timeout=2.0)
                except TimeoutError:
                    pass


class _PermanentSyncError(RuntimeError):
    """A non-retryable remote rejection."""
