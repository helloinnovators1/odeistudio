"""Background retention worker for immutable workspace snapshots."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

logger = logging.getLogger(__name__)


async def run_snapshot_retention(
    snapshot_store: Any, *, interval_seconds: float = 300.0, batch_size: int = 100,
    orphan_grace_seconds: int = 3600,
) -> None:
    """Delete expired and safely identifiable orphan snapshots continuously.

    Expired cleanup preserves active runs. Orphan cleanup additionally preserves
    every snapshot referenced by any execution run, including completed runs,
    and uses a grace period to avoid racing snapshot upload with run creation.
    Failures are retried on the next interval without terminating the worker.
    """
    if (interval_seconds <= 0 or not 1 <= batch_size <= 1000
            or not 300 <= orphan_grace_seconds <= 604800):
        raise ValueError("snapshot retention worker bounds are invalid")
    while True:
        try:
            expired = await snapshot_store.delete_expired(limit=batch_size)
            orphaned = await snapshot_store.delete_orphaned(
                limit=batch_size, grace_seconds=orphan_grace_seconds,
            )
            if expired or orphaned:
                logger.info(
                    "Workspace snapshot retention removed %d expired and %d orphaned snapshot(s)",
                    expired, orphaned,
                )
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - retry storage faults on next interval
            logger.warning(
                "Workspace snapshot cleanup failed (%s); it will be retried",
                type(exc).__name__,
            )
        await asyncio.sleep(interval_seconds)
