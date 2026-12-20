"""Standalone leased worker for NEXUS image malware scanning and decoding.

Run only in the dedicated resource-limited image-worker container. The worker
shares a network namespace with its ClamAV sidecar so clamd remains loopback-only.
"""
from __future__ import annotations

import asyncio
import logging
import os
import uuid

from odei_api.config import get_settings
from odei_api.mongo_client import create_mongo_client
from odei_api.services.nexus_attachment_store import MongoNexusAttachmentStore
from odei_api.services.nexus_image_verification import (
    NexusImageRejectedError,
    verify_and_promote_quarantined_image,
)
from odei_api.services.nexus_malware_scanner import ClamAVLoopbackScanner

logger = logging.getLogger("odei.nexus.image-worker")


class NexusImageVerificationWorker:
    def __init__(self, *, store, scanner, worker_id: str, poll_seconds: float = 2.0):
        if not worker_id or len(worker_id) > 128:
            raise ValueError("NEXUS image worker ID must be 1 to 128 characters")
        if not 0.1 <= poll_seconds <= 60:
            raise ValueError("NEXUS image worker poll interval is invalid")
        self.store = store
        self.scanner = scanner
        self.worker_id = worker_id
        self.poll_seconds = poll_seconds

    async def run_once(self) -> bool:
        lease_id = uuid.uuid4().hex
        record = await self.store.claim_next_for_verification(
            worker_id=self.worker_id, lease_id=lease_id,
            lease_seconds=300, max_attempts=5,
        )
        if record is None:
            return False
        scope = {
            key: record[key] for key in (
                "attachment_id", "organization_id", "project_id",
                "conversation_id", "owner_issuer", "owner_subject",
            )
        }
        try:
            await verify_and_promote_quarantined_image(
                self.store, self.scanner, **scope,
                worker_id=self.worker_id, lease_id=lease_id,
            )
            logger.info(
                "NEXUS image verification completed for attachment %s",
                scope["attachment_id"],
            )
        except NexusImageRejectedError as exc:
            rejected = await self.store.reject_quarantined_image(
                **scope,
                worker_id=self.worker_id,
                lease_id=lease_id,
                expected_sha256=record["sha256"],
                reason_code=exc.reason_code,
            )
            if not rejected:
                logger.warning("NEXUS image rejection lost its verification lease")
        except Exception as exc:  # noqa: BLE001 - worker boundary must retry and recover
            logger.warning(
                "NEXUS image verification failed for attachment %s (%s)",
                scope["attachment_id"], type(exc).__name__,
            )
            try:
                released = await self.store.release_verification_claim(
                    **scope,
                    worker_id=self.worker_id,
                    lease_id=lease_id,
                    scan_attempts=record.get("scan_attempts", 1),
                    max_attempts=5,
                )
                if not released:
                    logger.warning("NEXUS image verification lease was no longer owned")
            except Exception as release_error:  # noqa: BLE001 - lease expiry recovers storage failures
                logger.error(
                    "NEXUS image verification lease release failed (%s); "
                    "lease expiry will recover it",
                    type(release_error).__name__,
                )
        return True

    async def serve(self) -> None:
        while True:
            try:
                claimed = await self.run_once()
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001 - keep polling and recover on the next lease
                claimed = False
            if not claimed:
                await asyncio.sleep(self.poll_seconds)


async def _main() -> None:
    settings = get_settings()
    if settings.mongodb_uri is None or not settings.mongodb_uri.get_secret_value():
        raise RuntimeError("MONGODB_URI is required for the NEXUS image verification worker")
    client, database_name = create_mongo_client(settings)
    try:
        store = MongoNexusAttachmentStore(client[database_name]["nexus_attachments"])
        await store.initialize()
        scanner = ClamAVLoopbackScanner(
            host="127.0.0.1",
            port=int(os.getenv("CLAMAV_PORT", "3310")),
            timeout_seconds=15,
        )
        worker = NexusImageVerificationWorker(
            store=store,
            scanner=scanner,
            worker_id=os.getenv("NEXUS_IMAGE_WORKER_ID") or f"nexus-image-{uuid.uuid4().hex}",
            poll_seconds=float(os.getenv("NEXUS_IMAGE_WORKER_POLL_SECONDS", "2")),
        )
        logger.info("NEXUS image verification worker started")
        await worker.serve()
    finally:
        await client.close()


def main() -> None:
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    asyncio.run(_main())


if __name__ == "__main__":
    main()
