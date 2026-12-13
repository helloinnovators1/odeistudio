from __future__ import annotations

from types import SimpleNamespace

import pytest

from odei_api.services.nexus_step_supervisor import NexusStepSupervisor


class FailingSnapshotStore:
    async def delete_for_tenant(self, **_kwargs):
        raise OSError("injected snapshot cleanup failure")


@pytest.mark.asyncio
async def test_uncommitted_snapshot_cleanup_does_not_mask_dispatch_failure(caplog):
    supervisor = NexusStepSupervisor(
        tasks=None,
        task_store=None,
        runs=None,
        artifacts=None,
        worker_id="worker-test",
        snapshots=FailingSnapshotStore(),
    )
    task = SimpleNamespace(organization_id="org-1", project_id="project-1")

    # Cleanup is deliberately best-effort: the original dispatch exception must
    # remain the exception observed by the caller, while the retention sweep retries.
    dispatch_error = RuntimeError("injected run creation failure")
    try:
        raise dispatch_error
    except RuntimeError as original:
        await supervisor._cleanup_uncommitted_snapshot(task, "snapshot-1")
        assert original is dispatch_error

    assert "retention sweep" in caplog.text
    assert "OSError" in caplog.text
    assert "injected snapshot cleanup failure" not in caplog.text
