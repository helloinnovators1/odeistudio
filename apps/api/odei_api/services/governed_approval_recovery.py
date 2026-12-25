"""Background reconciliation fence for expired NEXUS approval claims."""
from __future__ import annotations

import asyncio
import logging
import math
from typing import Any

from pymongo.errors import PyMongoError

logger = logging.getLogger(__name__)


async def run_governed_approval_recovery(
    approval_store: Any, *, interval_seconds: float = 30.0, batch_size: int = 100,
) -> None:
    """Move expired execution claims to operator reconciliation, never replay them."""
    if (
        isinstance(interval_seconds, bool)
        or not isinstance(interval_seconds, (int, float))
        or not math.isfinite(interval_seconds)
        or not 0 < interval_seconds <= 3600
        or isinstance(batch_size, bool)
        or not isinstance(batch_size, int)
        or not 1 <= batch_size <= 1000
    ):
        raise ValueError("governed approval recovery worker bounds are invalid")
    while True:
        try:
            changed = await approval_store.mark_expired_claims_for_recovery(limit=batch_size)
            if changed:
                logger.warning(
                    "NEXUS governed approval recovery fenced %d expired claim(s)",
                    changed,
                )
        except asyncio.CancelledError:
            raise
        except PyMongoError as exc:
            logger.warning(
                "NEXUS governed approval recovery failed (%s); it will retry",
                type(exc).__name__,
            )
        await asyncio.sleep(interval_seconds)
