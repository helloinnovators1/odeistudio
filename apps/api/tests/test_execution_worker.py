from __future__ import annotations

import asyncio
import io
import zipfile
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import pytest

from odei_api.execution_worker import ExecutionWorker
from odei_api.services.execution_runs import ExecutionRun, ExecutionRunConflict, ExecutionRunStatus
from odei_api.services.execution_sandbox import SandboxResult
from odei_api.services.workspace_snapshots import WorkspaceSnapshotIngestor


def make_archive():
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
        archive.writestr("README.md", b"workspace")
    return stream.getvalue()


class Runs:
    def __init__(self, run):
        self.run = run
        self.available = run
        self.finished = None
        self.provenance = None

    async def record_worker_provenance(self, **kwargs):
        self.provenance = kwargs
        return self.run

    async def claim_next(self, **_kwargs):
        run, self.available = self.available, None
        return run

    async def mark_running(self, **_kwargs):
        return None

    async def mark_collecting(self, **_kwargs):
        pass

    async def heartbeat(self, **_kwargs):
        return datetime.now(timezone.utc)

    async def get(self, **_kwargs):
        return self.run

    async def finish(self, **kwargs):
        self.finished = kwargs
        return self.run


class Snapshots:
    def __init__(self, metadata, archive):
        self.metadata = metadata
        self.archive = archive

    async def get_archive_for_worker(self, **_kwargs):
        return self.metadata, self.archive


class Artifacts:
    def __init__(self):
        self.values = None

    async def put(self, **values):
        self.values = values
        return {"run_id": values["run_id"]}


class Heartbeats:
    def __init__(self):
        self.values = []

    async def heartbeat(self, **values):
        self.values.append(values)

    async def mark_stopped(self, **values):
        self.values.append({**values, "status": "stopping"})


class Registry:
    def get(self, profile_id):
        assert profile_id == "python-tests"
        return object()


class Sandbox:
    async def run(self, profile, workspace, *, arguments):
        assert Path(workspace, "README.md").read_bytes() == b"workspace"
        assert arguments == ()
        return SandboxResult(
            exit_code=0, stdout="passed", stderr="", duration_ms=10,
            timed_out=False, stdout_truncated=False, stderr_truncated=False,
        )


def make_run(digest, *, snapshot_id="snapshot-1", bound=False):
    repository = {
        "repository_binding_version": 4,
        "repository_id": 123,
        "repository_node_id": "R_kgDOabc",
        "repository_installation_id": 77,
        "repository_owner": "Acme",
        "repository_name": "Service",
        "repository_default_branch": "main",
        "repository_base_sha": "b" * 40,
    } if bound else {}
    return ExecutionRun(
        id="run-1", organization_id="org-1", project_id="project-1",
        task_id="task-1", requester_issuer="https://identity.example/",
        requester_subject="owner", profile_id="python-tests",
        snapshot_sha256=digest, snapshot_id=snapshot_id, arguments=(),
        status=ExecutionRunStatus.LEASED, version=1, attempts=1,
        worker_id="worker-test", lease_token="a" * 32,
        lease_expires_at=datetime.now(timezone.utc),
        **repository,
    )


@pytest.mark.asyncio
async def test_worker_verifies_snapshot_runs_sandbox_and_persists_result(tmp_path):
    archive = make_archive()
    digest_root = tmp_path / "digest"
    digest_root.mkdir()
    digest = WorkspaceSnapshotIngestor(digest_root).ingest(archive).sha256
    for child in digest_root.iterdir():
        if child.is_dir():
            import shutil
            shutil.rmtree(child)
    workspace_root = tmp_path / "worker"
    workspace_root.mkdir()
    run = make_run(digest)
    runs, artifacts, heartbeats = Runs(run), Artifacts(), Heartbeats()
    worker = ExecutionWorker(
        worker_id="worker-test", runs=runs,
        snapshots=Snapshots({
            "organization_id": "org-1", "project_id": "project-1",
            "task_id": "task-1", "sha256": digest,
        }, archive),
        artifacts=artifacts, registry=Registry(), sandbox=Sandbox(),
        workspace_root=workspace_root, tasks=object(), task_events=object(),
        heartbeats=heartbeats,
    )
    assert await worker.run_once() is True
    assert runs.finished["outcome"] is ExecutionRunStatus.COMPLETED
    assert runs.finished["tasks"] is worker.tasks
    assert artifacts.values["stdout"] == "passed"
    assert artifacts.values["worker_id"] == "worker-test"
    assert artifacts.values["lease_token"] == "a" * 32
    assert heartbeats.values[0] == {"worker_id": "worker-test", "status": "busy", "active_run_id": "run-1"}
    assert heartbeats.values[-1] == {"worker_id": "worker-test", "status": "idle", "active_run_id": None}
    assert list(workspace_root.iterdir()) == []



class RepositoryBindings:
    async def find_one(self, query):
        assert query["binding_version"] == 4
        return {
            "_id": "org-1:project-1", "organization_id": "org-1",
            "project_id": "project-1", "state": "verified",
            "binding_version": 4, "installation_id": 77,
            "repository_id": 123, "repository_node_id": "R_kgDOabc",
            "owner": "Acme", "name": "Service", "default_branch": "main",
        }


class GitHub:
    async def create_workspace_pull_request(self, *, binding, workspace, run_id, base_sha):
        assert binding["repository_id"] == 123
        assert Path(workspace, "README.md").read_bytes() == b"workspace"
        assert run_id == "run-1"
        assert base_sha == "b" * 40
        return {
            "repository_id": 123, "repository_node_id": "R_kgDOabc",
            "installation_id": 77, "binding_version": 4,
            "owner": "Acme", "name": "Service", "default_branch": "main",
            "base_sha": "b" * 40, "commit_sha": "c" * 40, "tree_sha": "d" * 40,
            "branch": "odei/nexus/run-1", "pull_request_number": 12,
            "pull_request_url": "https://github.com/Acme/Service/pull/12",
        }


@pytest.mark.asyncio
async def test_bound_worker_records_verified_commit_and_review_pr_before_completion(tmp_path):
    archive = make_archive()
    digest_root = tmp_path / "digest"
    digest_root.mkdir()
    digest = WorkspaceSnapshotIngestor(digest_root).ingest(archive).sha256
    for child in digest_root.iterdir():
        if child.is_dir():
            import shutil
            shutil.rmtree(child)
    workspace_root = tmp_path / "worker"
    workspace_root.mkdir()
    run = make_run(digest, bound=True)
    runs, artifacts, heartbeats = Runs(run), Artifacts(), Heartbeats()
    worker = ExecutionWorker(
        worker_id="worker-test", runs=runs,
        snapshots=Snapshots({
            "organization_id": "org-1", "project_id": "project-1",
            "task_id": "task-1", "sha256": digest,
        }, archive),
        artifacts=artifacts, registry=Registry(), sandbox=Sandbox(),
        workspace_root=workspace_root, tasks=object(), task_events=object(),
        heartbeats=heartbeats, github_app=GitHub(),
        repository_bindings=RepositoryBindings(),
    )
    assert await worker.run_once() is True
    assert runs.provenance["provenance"]["commit_sha"] == "c" * 40
    assert runs.provenance["provenance"]["pull_request_number"] == 12
    assert runs.provenance["audit_event"]["action"] == "nexus.execution.repository_provenance"
    assert runs.finished["outcome"] is ExecutionRunStatus.COMPLETED
    assert list(workspace_root.iterdir()) == []


@pytest.mark.asyncio
async def test_worker_fails_closed_when_snapshot_digest_does_not_match(tmp_path):
    archive = make_archive()
    workspace_root = tmp_path / "worker"
    workspace_root.mkdir()
    run = make_run("0" * 64)
    runs, artifacts = Runs(run), Artifacts()
    worker = ExecutionWorker(
        worker_id="worker-test", runs=runs,
        snapshots=Snapshots({
            "organization_id": "org-1", "project_id": "project-1",
            "task_id": "task-1", "sha256": "0" * 64,
        }, archive),
        artifacts=artifacts, registry=Registry(), sandbox=Sandbox(),
        workspace_root=workspace_root, tasks=object(), task_events=object(),
    )
    assert await worker.run_once() is True
    assert runs.finished["outcome"] is ExecutionRunStatus.FAILED
    assert artifacts.values is None
    assert list(workspace_root.iterdir()) == []


@pytest.mark.asyncio
async def test_worker_stops_running_sandbox_when_deletion_revokes_heartbeat(tmp_path):
    archive = make_archive()
    digest_root = tmp_path / "digest"
    digest_root.mkdir()
    digest = WorkspaceSnapshotIngestor(digest_root).ingest(archive).sha256
    for child in digest_root.iterdir():
        if child.is_dir():
            import shutil
            shutil.rmtree(child)
    workspace_root = tmp_path / "worker"
    workspace_root.mkdir()
    run = make_run(digest)

    class CancellationRuns(Runs):
        def __init__(self, current):
            super().__init__(current)
            self.heartbeat_called = asyncio.Event()
            self.cancel_requested = False

        async def heartbeat(self, **_kwargs):
            self.heartbeat_called.set()
            if self.cancel_requested:
                raise ExecutionRunConflict("worker lease was cancelled")
            return datetime.now(timezone.utc)

        async def get(self, **_kwargs):
            return replace(self.run, cancel_requested=self.cancel_requested)

    class BlockingSandbox:
        def __init__(self):
            self.started = asyncio.Event()
            self.cancelled = asyncio.Event()

        async def run(self, profile, workspace, *, arguments):
            self.started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                self.cancelled.set()
                raise

    runs = CancellationRuns(run)
    sandbox = BlockingSandbox()
    artifacts = Artifacts()
    worker = ExecutionWorker(
        worker_id="worker-test", runs=runs,
        snapshots=Snapshots({
            "organization_id": "org-1", "project_id": "project-1",
            "task_id": "task-1", "sha256": digest,
        }, archive),
        artifacts=artifacts, registry=Registry(), sandbox=sandbox,
        workspace_root=workspace_root, tasks=object(), task_events=object(),
    )

    worker_task = asyncio.create_task(worker.run_once())
    await asyncio.wait_for(sandbox.started.wait(), timeout=1)
    runs.cancel_requested = True
    await asyncio.wait_for(runs.heartbeat_called.wait(), timeout=7)
    await asyncio.wait_for(worker_task, timeout=1)

    assert sandbox.cancelled.is_set()
    assert runs.finished["outcome"] is ExecutionRunStatus.CANCELLED
    assert artifacts.values is None
    assert list(workspace_root.iterdir()) == []

@pytest.mark.asyncio
async def test_worker_cancels_after_running_admission_before_sandbox(tmp_path):
    """A cancellation committed after running admission must prevent sandbox launch."""
    archive = make_archive()
    digest_root = tmp_path / "digest"
    digest_root.mkdir()
    digest = WorkspaceSnapshotIngestor(digest_root).ingest(archive).sha256
    for child in digest_root.iterdir():
        if child.is_dir():
            import shutil
            shutil.rmtree(child)
    workspace_root = tmp_path / "worker"
    workspace_root.mkdir()
    run = make_run(digest)

    class CancelledAfterAdmissionRuns(Runs):
        async def get(self, **_kwargs):
            return replace(self.run, cancel_requested=True)

    class NeverLaunchSandbox:
        async def run(self, *_args, **_kwargs):
            raise AssertionError("sandbox must not launch after cancellation is observed")

    runs, artifacts = CancelledAfterAdmissionRuns(run), Artifacts()
    worker = ExecutionWorker(
        worker_id="worker-test", runs=runs,
        snapshots=Snapshots({
            "organization_id": "org-1", "project_id": "project-1",
            "task_id": "task-1", "sha256": digest,
        }, archive),
        artifacts=artifacts, registry=Registry(), sandbox=NeverLaunchSandbox(),
        workspace_root=workspace_root, tasks=object(), task_events=object(),
    )

    assert await worker.run_once() is True
    assert runs.finished["outcome"] is ExecutionRunStatus.CANCELLED
    assert artifacts.values is None
    assert list(workspace_root.iterdir()) == []
