"""Security contract tests for the current NEXUS parallel execution bridge."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from odei_api.services.execution_runs import ExecutionRunStatus
from odei_api.services.nexus_parallel_execution import NexusParallelExecutionHandler
from odei_api.services.parallel_jobs import ParallelJob


def _job() -> ParallelJob:
    return ParallelJob(
        id="job-1", group_id="group-1", organization_id="org-1",
        project_id="project-1", status="leased", version=1, attempt=1,
        max_attempts=3, checkpoint=None, checkpoint_sha256=None,
        worker_id="worker-1", lease_token="lease-1", lease_expires_at=None,
    )


def _run(**overrides):
    values = {
        "id": "run-1", "organization_id": "org-1", "project_id": "project-1",
        "requester_issuer": "https://identity.example.test/",
        "requester_subject": "owner-1", "status": ExecutionRunStatus.COMPLETED,
        "version": 4, "cancel_requested": False, "task_id": "task-1",
    }
    values.update(overrides)
    return SimpleNamespace(**values)


class _RunStore:
    def __init__(self, run):
        self.run = run
    async def get(self, *, organization_id, run_id):
        assert organization_id == "org-1"
        assert run_id == "run-1"
        return self.run


async def _never_cancel():
    return False


async def _save(_checkpoint):
    raise AssertionError("completed run should not need a checkpoint")


@pytest.mark.asyncio
async def test_parallel_bridge_accepts_only_server_stamped_execution_reference():
    handler = NexusParallelExecutionHandler(
        runs=_RunStore(_run()), audit=None, tasks=None, task_events=None,
        poll_seconds=0.25,
    )
    result = await handler(
        _job(),
        {
            "execution_run_id": "run-1",
            "requested_by_issuer": "https://identity.example.test/",
            "requested_by_subject": "owner-1",
        },
        None, _save, _never_cancel,
    )
    assert result == {"outcome": "completed", "execution_run_id": "run-1"}


@pytest.mark.asyncio
@pytest.mark.parametrize("payload", [
    {"execution_run_id": "run-1", "requested_by_issuer": "https://identity.example.test/",
     "requested_by_subject": "owner-1", "shell_command": "echo unsafe"},
    {"execution_run_id": "run-1", "requested_by_issuer": "https://identity.example.test/"},
    {"execution_run_id": "../other", "requested_by_issuer": "https://identity.example.test/",
     "requested_by_subject": "owner-1"},
])
async def test_parallel_bridge_rejects_unapproved_or_malformed_payloads(payload):
    handler = NexusParallelExecutionHandler(
        runs=_RunStore(_run()), audit=None, tasks=None, task_events=None,
    )
    with pytest.raises(ValueError):
        await handler(_job(), payload, None, _save, _never_cancel)


@pytest.mark.asyncio
@pytest.mark.parametrize("run", [
    _run(project_id="another-project"),
    _run(organization_id="another-org"),
    _run(requester_subject="another-owner"),
    _run(requester_issuer="https://another-issuer.example/"),
])
async def test_parallel_bridge_rejects_cross_tenant_project_or_requester_run(run):
    handler = NexusParallelExecutionHandler(
        runs=_RunStore(run), audit=None, tasks=None, task_events=None,
    )
    payload = {
        "execution_run_id": "run-1",
        "requested_by_issuer": "https://identity.example.test/",
        "requested_by_subject": "owner-1",
    }
    with pytest.raises(ValueError, match="outside this project|another requester"):
        await handler(_job(), payload, None, _save, _never_cancel)


@pytest.mark.asyncio
async def test_parallel_bridge_rejects_checkpoint_for_different_execution_run():
    handler = NexusParallelExecutionHandler(
        runs=_RunStore(_run()), audit=None, tasks=None, task_events=None,
    )
    payload = {
        "execution_run_id": "run-1",
        "requested_by_issuer": "https://identity.example.test/",
        "requested_by_subject": "owner-1",
    }
    with pytest.raises(ValueError, match="checkpoint"):
        await handler(_job(), payload, {"execution_run_id": "other-run"}, _save, _never_cancel)
