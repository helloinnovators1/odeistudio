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
