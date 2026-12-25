from __future__ import annotations

import asyncio

import pytest
from pymongo.errors import AutoReconnect

from odei_api.services.governed_approval_recovery import run_governed_approval_recovery


@pytest.mark.asyncio
async def test_recovery_worker_retries_database_error_and_continues(monkeypatch):
    calls = 0
    slept = asyncio.Event()

    class Store:
        async def mark_expired_claims_for_recovery(self, *, limit):
            nonlocal calls
            calls += 1
            assert limit == 7
            if calls == 1:
                raise AutoReconnect("temporary")
            raise asyncio.CancelledError

    async def fake_sleep(_seconds):
        slept.set()

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)
    with pytest.raises(asyncio.CancelledError):
        await run_governed_approval_recovery(Store(), interval_seconds=1, batch_size=7)
    assert calls == 2
    assert slept.is_set()


@pytest.mark.asyncio
async def test_recovery_worker_rejects_invalid_bounds():
    class Store:
        async def mark_expired_claims_for_recovery(self, *, limit):
            return 0

    with pytest.raises(ValueError):
        await run_governed_approval_recovery(Store(), interval_seconds=0)
    with pytest.raises(ValueError):
        await run_governed_approval_recovery(Store(), batch_size=True)



@pytest.mark.parametrize(
    "interval_seconds",
    [True, float("nan"), float("inf"), float("-inf"), "1", 0, -1, 3601],
)
@pytest.mark.asyncio
async def test_recovery_worker_rejects_nonfinite_or_out_of_range_intervals(interval_seconds):
    class Store:
        async def mark_expired_claims_for_recovery(self, *, limit):
            raise AssertionError("store must not be called for invalid worker bounds")

    with pytest.raises(ValueError, match="worker bounds"):
        await run_governed_approval_recovery(
            Store(), interval_seconds=interval_seconds,
        )
