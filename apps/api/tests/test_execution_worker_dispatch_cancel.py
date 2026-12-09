from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from odei_api.execution_worker import ExecutionWorker
from odei_api.services.execution_runs import ExecutionRun, ExecutionRunStatus


class Runs:
    def __init__(self, run):
        self.run = run
        self.finished = None

    async def claim_next(self, **_kwargs):
        return self.run

    async def finish(self, **kwargs):
        self.finished = kwargs
        return self.run


class Artifacts:
    def __init__(self):
        self.values = None

    async def put(self, **values):
        self.values = values


class Heartbeats:
    def __init__(self):
        self.values = []

    async def heartbeat(self, **values):
        self.values.append(values)


class Registry:
    def get(self, _profile_id):
        raise AssertionError("cancelled run must not load an execution profile")


class Sandbox:
    async def run(self, *_args, **_kwargs):
        raise AssertionError("cancelled run must not start the sandbox")


@pytest.mark.asyncio
async def test_reclaimed_cancelled_run_is_finalized_before_sandbox_start(tmp_path):
    workspace_root = tmp_path / "worker"
    workspace_root.mkdir()
    run = ExecutionRun(
        id="run-cancelled", organization_id="org-1", project_id="project-1",
        task_id="task-1", requester_issuer="https://identity.example/",
        requester_subject="owner", profile_id="python-tests",
        snapshot_sha256="a" * 64, arguments=(), status=ExecutionRunStatus.LEASED,
        version=2, attempts=2, worker_id="worker-test", lease_token="a" * 32,
        lease_expires_at=datetime.now(timezone.utc), cancel_requested=True,
    )
    runs, artifacts, heartbeats = Runs(run), Artifacts(), Heartbeats()
    worker = ExecutionWorker(
        worker_id="worker-test", runs=runs, snapshots=None,
        artifacts=artifacts, registry=Registry(), sandbox=Sandbox(),
        workspace_root=workspace_root, tasks=object(), task_events=object(),
        heartbeats=heartbeats,
    )
    assert await worker.run_once() is True
    assert runs.finished["outcome"] is ExecutionRunStatus.CANCELLED
    assert runs.finished["audit_event"]["metadata"]["phase"] == "pre_sandbox_reclaim"
    assert artifacts.values is None
    assert list(workspace_root.iterdir()) == []
