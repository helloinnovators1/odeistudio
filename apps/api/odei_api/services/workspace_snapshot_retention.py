"""Background retention worker for immutable workspace snapshots."""
from __future__ import annotations

import asyncio
import logging
import math
from typing import Any

from pymongo.errors import PyMongoError

logger = logging.getLogger(__name__)


async def run_snapshot_retention(
    snapshot_store, *, interval_seconds: float = 300.0, batch_size: int = 100,
) -> None:
    """Repeatedly delete expired snapshots without interrupting API availability.

    Upload-intent reconciliation runs before expiry cleanup so a completed GridFS
    upload interrupted before its metadata transaction is not left orphaned.
    Both operations are bounded and retried on the next interval after failure.
    """
    if interval_seconds <= 0 or not 1 <= batch_size <= 1000:
        raise ValueError("snapshot retention worker bounds are invalid")
    while True:
        try:
            reconciled = await snapshot_store.reconcile_upload_intents(limit=batch_size)
            if any(reconciled.values()):
                logger.info(
                    "Workspace snapshot upload intents reconciled: recovered=%d discarded=%d quarantined=%d",
                    reconciled["recovered"], reconciled["discarded"], reconciled["quarantined"],
                )
            deleted = await snapshot_store.delete_expired(limit=batch_size)
            if deleted:
                logger.info("Expired workspace snapshot retention removed %d snapshot(s)", deleted)
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - keep the long-lived supervisor alive
            # The retention task is a long-lived supervisor. A lifecycle conflict,
            # transient database error, or unexpected batch fault must not silently
            # terminate reconciliation for the lifetime of the API process.
            logger.warning(
                "Workspace snapshot maintenance failed (%s); it will be retried",
                type(exc).__name__,
            )
        await asyncio.sleep(interval_seconds)

async def run_execution_artifact_retention(
    artifact_store: Any, *, interval_seconds: float = 300.0, batch_size: int = 100,
) -> None:
    """Repeatedly remove expired execution artifacts in bounded, retryable batches."""
    if (
        isinstance(interval_seconds, bool)
        or not isinstance(interval_seconds, (int, float))
        or interval_seconds <= 0
        or interval_seconds > 86400
        or not math.isfinite(interval_seconds)
        or isinstance(batch_size, bool)
        or not isinstance(batch_size, int)
        or not 1 <= batch_size <= 1000
    ):
        raise ValueError("execution artifact retention worker bounds are invalid")
    while True:
        try:
            deleted = await artifact_store.delete_expired(
                retention_days=30, limit=batch_size,
            )
            if deleted:
                logger.info("Execution artifact retention removed %d artifact(s)", deleted)
        except asyncio.CancelledError:
            raise
        except PyMongoError as exc:
            logger.warning(
                "Execution artifact cleanup failed (%s); it will be retried",
                type(exc).__name__,
            )
        except Exception as exc:
            logger.exception(
                "Unexpected execution artifact cleanup failure (%s); it will be retried",
                type(exc).__name__,
            )
        await asyncio.sleep(interval_seconds)
