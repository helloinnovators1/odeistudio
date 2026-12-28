"""Background recovery for abandoned NEXUS governed-tool dispatch leases."""
from __future__ import annotations

import asyncio
import logging
import math
from typing import Any

logger = logging.getLogger(__name__)


async def recover_expired_dispatches_once(store: Any, *, limit: int = 100) -> int:
    """Mark expired dispatch leases uncertain; never retry external side effects."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise ValueError("approval recovery limit must be between 1 and 500")
    recovered = await store.recover_expired_dispatches(limit=limit)
    if isinstance(recovered, bool) or not isinstance(recovered, int) or recovered < 0:
        raise RuntimeError("approval recovery store returned an invalid count")
    return recovered


async def run_governed_tool_approval_recovery(
    store: Any, *, interval_seconds: float = 30.0, batch_limit: int = 100,
) -> None:
    """Periodically reconcile expired dispatch leases without replaying operations.

    Multiple API replicas may run this loop: the ledger's version/status compare-
    and-set makes recovery safe under concurrent scans. Failures are retried on
    the next interval and never cause the API process to exit.
    """
    if (
        isinstance(interval_seconds, bool)
        or not isinstance(interval_seconds, (int, float))
        or not math.isfinite(interval_seconds)
        or not 1 <= interval_seconds <= 300
    ):
        raise ValueError("approval recovery interval must be between 1 and 300 seconds")
    if (
        isinstance(batch_limit, bool)
        or not isinstance(batch_limit, int)
        or not 1 <= batch_limit <= 500
    ):
        raise ValueError("approval recovery limit must be between 1 and 500")

    while True:
        try:
            recovered = await recover_expired_dispatches_once(store, limit=batch_limit)
            if recovered:
                logger.warning(
                    "NEXUS governed-tool recovery marked %d expired dispatch(es) uncertain",
                    recovered,
                )
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - background recovery must not crash the API
            logger.warning(
                "NEXUS governed-tool recovery failed (%s); it will retry",
                type(exc).__name__,
            )
        await asyncio.sleep(interval_seconds)
