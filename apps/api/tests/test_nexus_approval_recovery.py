from __future__ import annotations

import asyncio

import pytest

from odei_api.services.nexus_approval_recovery import (
    recover_expired_dispatches_once,
    run_governed_tool_approval_recovery,
)


@pytest.mark.asyncio
async def test_recovery_once_uses_bounded_batch_and_returns_store_count():
    class Store:
        async def recover_expired_dispatches(self, *, limit):
            assert limit == 17
            return 3

    assert await recover_expired_dispatches_once(Store(), limit=17) == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("limit", [True, 0, 501, 1.5, "10"])
async def test_recovery_once_rejects_invalid_limits_before_store_access(limit):
    class NeverUsed:
        async def recover_expired_dispatches(self, **_kwargs):
            raise AssertionError("invalid bounds must fail before database access")

    with pytest.raises(ValueError, match="recovery limit"):
        await recover_expired_dispatches_once(NeverUsed(), limit=limit)


@pytest.mark.asyncio
@pytest.mark.parametrize("interval", [True, 0, -1, 301, float("inf"), float("nan"), "30"])
async def test_recovery_loop_rejects_invalid_intervals_before_store_access(interval):
    with pytest.raises(ValueError, match="recovery interval"):
        await run_governed_tool_approval_recovery(object(), interval_seconds=interval)


@pytest.mark.asyncio
async def test_recovery_loop_is_cancellable_during_shutdown():
    started = asyncio.Event()

    class Store:
        async def recover_expired_dispatches(self, *, limit):
            started.set()
            return 0

    task = asyncio.create_task(
        run_governed_tool_approval_recovery(Store(), interval_seconds=30),
    )
    await asyncio.wait_for(started.wait(), timeout=1)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
