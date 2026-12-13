from __future__ import annotations

import io
from dataclasses import replace
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pytest

from odei_api import execution_worker as execution_worker_module
from odei_api.execution_worker import ExecutionWorker, _create_execution_run_store
from odei_api.services.execution_runs import ExecutionRun, ExecutionRunStatus
from odei_api.services.execution_sandbox import SandboxResult
from odei_api.services.workspace_snapshots import WorkspaceSnapshotIngestor


def test_standalone_worker_run_store_includes_snapshot_claim_collection(monkeypatch):
    class Database:
        def __getitem__(self, name):
            return f"collection:{name}"

    class CapturedStore:
        def __init__(self, *args, **kwargs):
            self.args = args
            self.kwargs = kwargs

    monkeypatch.setattr(execution_worker_module, "MongoExecutionRunStore", CapturedStore)
    store = _create_execution_run_store(Database(), object(), object())
    assert store.kwargs["snapshots"] == "collection:workspace_snapshots"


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
    def __init__(self):
        self.arguments = None

    async def run(self, profile, workspace, *, arguments):
        assert Path(workspace, "README.md").read_bytes() == b"workspace"
        self.arguments = arguments
        return SandboxResult(
            exit_code=0, stdout="passed", stderr="", duration_ms=10,
            timed_out=False, stdout_truncated=False, stderr_truncated=False,
        )


def make_run(digest, *, snapshot_id="snapshot-1", bound=False, arguments=()):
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
        snapshot_sha256=digest, snapshot_id=snapshot_id, arguments=arguments,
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
    run = make_run(digest, arguments=("--strict", "suite"))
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
    assert worker.sandbox.arguments == ("--strict", "suite")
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
async def test_worker_cancels_sandbox_when_lease_heartbeat_fails(tmp_path):
    import asyncio
    import shutil

    archive = make_archive()
    digest_root = tmp_path / "digest-heartbeat"
    digest_root.mkdir()
    digest = WorkspaceSnapshotIngestor(digest_root).ingest(archive).sha256
    for child in digest_root.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
    workspace_root = tmp_path / "worker-heartbeat"
    workspace_root.mkdir()
    run = make_run(digest)

    class LeaseLostRuns(Runs):
        async def heartbeat(self, **_kwargs):
            raise RuntimeError("lease lost")

    class BlockingSandbox(Sandbox):
        def __init__(self):
            super().__init__()
            self.cancelled = False

        async def run(self, profile, workspace, *, arguments):
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                self.cancelled = True
                raise

    runs, sandbox = LeaseLostRuns(run), BlockingSandbox()
    worker = ExecutionWorker(
        worker_id="worker-test", runs=runs,
        snapshots=Snapshots({
            "organization_id": "org-1", "project_id": "project-1",
            "task_id": "task-1", "sha256": digest,
        }, archive),
        artifacts=Artifacts(), registry=Registry(), sandbox=sandbox,
        workspace_root=workspace_root, tasks=object(), task_events=object(),
    )
    assert await worker.run_once() is True
    assert sandbox.cancelled is True
    assert runs.finished["outcome"] is ExecutionRunStatus.FAILED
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



class StopWorkerLoop(Exception):
    """Stop the worker loop after asserting its first recovery pass."""


@pytest.mark.asyncio
async def test_worker_reconciles_persisted_steps_before_claiming_new_execution(tmp_path):
    class WorkerRuns:
        async def expire_exhausted(self, **_kwargs):
            return 0

    class CleanupStore:
        async def delete_expired(self, **_kwargs):
            return 0

    class Supervisor:
        def __init__(self):
            self.calls = []

        async def reconcile_once(self, **kwargs):
            self.calls.append(kwargs)
            return 1

    class StopHeartbeat(Heartbeats):
        async def mark_stopped(self, **values):
            self.values.append({**values, "status": "stopping"})

    workspace_root = tmp_path / "worker-loop"
    workspace_root.mkdir()
    supervisor = Supervisor()
    heartbeats = StopHeartbeat()
    worker = ExecutionWorker(
        worker_id="worker-recovery", runs=WorkerRuns(),
        snapshots=CleanupStore(), artifacts=CleanupStore(),
        registry=Registry(), sandbox=Sandbox(), workspace_root=workspace_root,
        tasks=object(), task_events=object(), heartbeats=heartbeats,
        step_supervisor=supervisor,
    )
    claimed = False

    async def stop_before_claim():
        nonlocal claimed
        claimed = True
        raise StopWorkerLoop()

    worker.run_once = stop_before_claim
    with pytest.raises(StopWorkerLoop):
        await worker.serve(idle_seconds=0)

    assert supervisor.calls == [{"limit": 25}]
    assert claimed is True
    assert heartbeats.values[-1] == {
        "worker_id": "worker-recovery", "status": "stopping",
    }


@pytest.mark.asyncio
async def test_unexpected_reconciliation_error_does_not_stop_execution_worker(tmp_path, caplog):
    class WorkerRuns:
        async def expire_exhausted(self, **_kwargs):
            return 0

    class CleanupStore:
        async def delete_expired(self, **_kwargs):
            return 0

    class BrokenSupervisor:
        async def reconcile_once(self, **_kwargs):
            raise AssertionError("sensitive-provider-token-must-not-be-logged")

    workspace_root = tmp_path / "worker-resilience"
    workspace_root.mkdir()
    worker = ExecutionWorker(
        worker_id="worker-resilience", runs=WorkerRuns(),
        snapshots=CleanupStore(), artifacts=CleanupStore(),
        registry=Registry(), sandbox=Sandbox(), workspace_root=workspace_root,
        tasks=object(), task_events=object(), step_supervisor=BrokenSupervisor(),
    )
    claimed = False

    async def stop_after_reconciliation():
        nonlocal claimed
        claimed = True
        raise StopWorkerLoop()

    worker.run_once = stop_after_reconciliation
    with pytest.raises(StopWorkerLoop):
        await worker.serve(idle_seconds=0)

    assert claimed is True
    assert "AssertionError" in caplog.text
    assert "sensitive-provider-token-must-not-be-logged" not in caplog.text



class SpecialistRuns(Runs):
    async def claim_specialist_run(self, **kwargs):
        child = kwargs["child"]
        assert child["child_agent_id"] == "child-1"
        assert child["role"] == "test_engineer"
        assert "execution.run" in child["capabilities"]
        return self.available


class SpecialistStore:
    def __init__(self):
        self.heartbeats = []
        self.finished = []
        self.child = {"status": "running"}

    async def heartbeat(self, **kwargs):
        self.heartbeats.append(kwargs)

    async def finish(self, **kwargs):
        self.finished.append(kwargs)
        return {"status": kwargs["outcome"]}

    async def get(self, **kwargs):
        return self.child


class ApprovedTestRouter:
    def resolve(self, capability):
        assert capability in {"tests.run", "build.run", "lint.run"}
        return "python-tests"


@pytest.mark.asyncio
async def test_worker_executes_only_bound_test_engineer_run_and_finalizes_child(tmp_path):
    archive = make_archive()
    digest_root = tmp_path / "specialist-digest"
    digest_root.mkdir()
    digest = WorkspaceSnapshotIngestor(digest_root).ingest(archive).sha256
    for child_path in digest_root.iterdir():
        if child_path.is_dir():
            import shutil
            shutil.rmtree(child_path)
    workspace_root = tmp_path / "specialist-worker"
    workspace_root.mkdir()
    run = make_run(digest, arguments=("--strict",))
    runs, artifacts, specialists = SpecialistRuns(run), Artifacts(), SpecialistStore()
    child = {
        "organization_id": "org-1", "project_id": "project-1",
        "child_agent_id": "child-1", "parent_task_id": "task-1",
        "execution_run_id": "run-1", "role": "test_engineer",
        "capabilities": ["execution.run", "workspace.inspect"],
        "grant_version": 1, "status": "running", "version": 2,
        "worker_id": "worker-test", "lease_token": "e" * 32,
    }

    class StepSupervisor:
        tool_router = ApprovedTestRouter()

    worker = ExecutionWorker(
        worker_id="worker-test", runs=runs,
        snapshots=Snapshots({
            "organization_id": "org-1", "project_id": "project-1",
            "task_id": "task-1", "sha256": digest,
        }, archive),
        artifacts=artifacts, registry=Registry(), sandbox=Sandbox(),
        workspace_root=workspace_root, tasks=object(), task_events=object(),
        specialist_store=specialists, step_supervisor=StepSupervisor(),
    )
    assert await worker.run_once(specialist_child=child) is True
    assert runs.finished["outcome"] is ExecutionRunStatus.COMPLETED
    assert specialists.heartbeats
    assert specialists.finished[0]["child_agent_id"] == "child-1"
    assert specialists.finished[0]["outcome"] == "completed"
    assert specialists.finished[0]["expected_version"] == 2
    assert specialists.finished[0]["result"]["execution_run_id"] == "run-1"
    assert list(workspace_root.iterdir()) == []



@pytest.mark.asyncio
async def test_specialist_worker_recovers_expired_execution_as_failed_child(tmp_path):
    workspace_root = tmp_path / "expired-specialist-worker"
    workspace_root.mkdir()
    run = replace(
        make_run("a" * 64, snapshot_id="snapshot-1"),
        status=ExecutionRunStatus.EXPIRED, version=4, attempts=3,
    )

    class ExpiredRuns(Runs):
        async def claim_specialist_run(self, **_kwargs):
            return None

    runs, specialists = ExpiredRuns(run), SpecialistStore()
    child = {
        "organization_id": "org-1", "project_id": "project-1",
        "child_agent_id": "child-1", "parent_task_id": "task-1",
        "execution_run_id": "run-1", "role": "test_engineer",
        "capabilities": ["execution.run"], "grant_version": 1,
        "status": "running", "version": 3,
        "worker_id": "worker-test", "lease_token": "e" * 32,
    }
    worker = ExecutionWorker(
        worker_id="worker-test", runs=runs, snapshots=object(),
        artifacts=object(), registry=object(), sandbox=object(),
        workspace_root=workspace_root, tasks=object(), task_events=object(),
        specialist_store=specialists,
    )

    assert await worker.run_once(specialist_child=child) is True
    assert specialists.finished[0]["outcome"] == "failed"
    assert specialists.finished[0]["result"]["execution_status"] == "expired"
