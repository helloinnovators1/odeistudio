"""Background retention worker for immutable workspace snapshots."""
from __future__ import annotations

import asyncio
import logging
import math
from typing import Any

from pymongo.errors import PyMongoError

logger = logging.getLogger(__name__)


async def run_snapshot_retention(
    snapshot_store: Any, *, interval_seconds: float = 300.0, batch_size: int = 100,
) -> None:
    """Repeatedly delete expired snapshots without interrupting API availability.

    MongoWorkspaceSnapshotStore.delete_expired is idempotent: it tolerates an
    already-missing GridFS blob and leaves snapshots referenced by active runs
    untouched. A failed batch is retried on the next interval.
    """
    if (
        isinstance(interval_seconds, bool)
        or not isinstance(interval_seconds, (int, float))
        or not math.isfinite(interval_seconds)
        or not 0 < interval_seconds <= 86_400
    ):
        raise ValueError("snapshot retention interval must be a finite number in (0, 86400]")
    if isinstance(batch_size, bool) or not isinstance(batch_size, int) or not 1 <= batch_size <= 1000:
        raise ValueError("snapshot retention batch size must be an integer in [1, 1000]")
    if not callable(getattr(snapshot_store, "delete_expired", None)):
        raise TypeError("snapshot store must expose callable delete_expired")

    while True:
        try:
            deleted = await snapshot_store.delete_expired(limit=batch_size)
            if deleted:
                logger.info("Expired workspace snapshot retention removed %d snapshot(s)", deleted)
        except asyncio.CancelledError:
            raise
        except PyMongoError as exc:
            logger.warning(
                "Expired workspace snapshot cleanup failed (%s); it will be retried",
                type(exc).__name__,
            )
        await asyncio.sleep(interval_seconds)
