import io
import tempfile
import zipfile
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from odei_api.services.execution_runs import ExecutionRunStatus
from odei_api.services.nexus_step_supervisor import (
    NexusStepSupervisor,
    verify_execution_artifact,
)
from odei_api.services.tasks import (
    TaskRecord,
    TaskStatus,
    TaskStep,
    TaskStepStatus,
    transition_task,
    transition_task_step,
)
from odei_api.services.workspace_snapshots import WorkspaceSnapshotIngestor


def make_step(*, capability="tests.run", criteria=("All tests pass",)):
    return TaskStep(
        id="verify", title="Verify", description="Verify the change",
        acceptance_criteria=criteria, capability_id=capability,
    )


def make_artifact(**overrides):
    return {
        "artifact_id": "artifact-1", "run_id": "run-1",
        "exit_code": 0, "timed_out": False,
        "stdout_truncated": False, "stderr_truncated": False,
        "stdout": "================ 4 passed in 0.20s ================",
        "stderr": "",
        **overrides,
    }


def test_test_capability_requires_real_passing_test_summary_and_returns_artifact_refs():
    verified, refs, diagnostic = verify_execution_artifact(make_step(), make_artifact())
    assert verified == ("All tests pass",)
    assert refs == (
        "execution-artifact://artifact-1/stdout",
        "execution-artifact://artifact-1/stderr",
    )
    assert "passed" in diagnostic


@pytest.mark.parametrize("output", [
    "0 passed in 0.01s",
    "0 tests passed",
    "no tests passed",
    "Test Suites: 0 passed, 0 total",
    "Tests: 0 passed, 0 total",
    "OK (0 tests)",
])
def test_test_capability_rejects_empty_test_suite_as_success(output):
    verified, refs, diagnostic = verify_execution_artifact(
        make_step(), make_artifact(stdout=output),
    )
    assert verified == ()
    assert refs
    assert "no recognized passing test summary" in diagnostic

def test_test_capability_does_not_accept_exit_zero_without_test_summary():
    verified, refs, diagnostic = verify_execution_artifact(
        make_step(), make_artifact(stdout="No tests were discovered"),
    )
    assert verified == ()
    assert refs
    assert "no recognized passing test summary" in diagnostic


def test_test_capability_rejects_failure_markers_even_when_exit_code_is_zero():
    verified, _refs, diagnostic = verify_execution_artifact(
        make_step(), make_artifact(stdout="4 passed, 1 failed"),
    )
    assert verified == ()
    assert "failure marker" in diagnostic


def test_truncated_artifacts_are_never_accepted():
    verified, refs, diagnostic = verify_execution_artifact(
        make_step(), make_artifact(stdout_truncated=True),
    )
    assert verified == ()
    assert refs
    assert "truncated" in diagnostic


def test_unknown_criteria_fail_closed_instead_of_being_marked_verified():
    verified, refs, diagnostic = verify_execution_artifact(
        make_step(criteria=("The application behaves correctly",)),
        make_artifact(),
    )
    assert verified == ()
    assert refs
    assert "not covered" in diagnostic


def test_build_criteria_require_successful_worker_exit_and_typed_capability():
    verified, refs, diagnostic = verify_execution_artifact(
        make_step(capability="build.run", criteria=("Production build succeeds",)),
        make_artifact(stdout="Build completed successfully"),
    )
    assert verified == ("Production build succeeds",)
    assert refs
    assert "All supported" in diagnostic


def test_build_capability_requires_a_success_marker_in_actual_output():
    verified, refs, diagnostic = verify_execution_artifact(
        make_step(capability="build.run", criteria=("Production build succeeds",)),
        make_artifact(stdout="Process exited with code 0"),
    )
    assert verified == ()
    assert refs
    assert "no trusted success marker" in diagnostic


def test_lint_capability_requires_a_clean_result_in_actual_output():
    verified, refs, diagnostic = verify_execution_artifact(
        make_step(capability="lint.run", criteria=("Lint passes cleanly",)),
        make_artifact(stdout="Checked 42 files: 0 errors"),
    )
    assert verified == ("Lint passes cleanly",)
    assert refs
    assert "All supported" in diagnostic


def test_lint_capability_rejects_reported_errors_even_with_success_marker():
    verified, refs, diagnostic = verify_execution_artifact(
        make_step(capability="lint.run", criteria=("Lint passes cleanly",)),
        make_artifact(stdout="Lint passed with 2 errors"),
    )
    assert verified == ()
    assert refs
    assert "reported errors" in diagnostic


def test_workspace_inspection_is_not_auto_accepted_without_review_policy():
    verified, refs, diagnostic = verify_execution_artifact(
        make_step(capability="workspace.inspect", criteria=("Repository inspected",)),
        make_artifact(),
    )
    assert verified == ()
    assert refs
    assert "human review" in diagnostic



class Cursor:
    def __init__(self, rows):
        self.rows = rows

    def limit(self, _limit):
        return self

    async def to_list(self, length):
        return self.rows[:length]


class TasksCollection:
    def __init__(self, rows):
        self.rows = rows

    def find(self, _query):
        return Cursor(self.rows)


class TaskStore:
    def __init__(self, task):
        self.task = task

    async def get(self, **_kwargs):
        return self.task

    async def transition_step(self, *, step_id, next_status, expected_version, **kwargs):
        self.task = transition_task_step(
            self.task, step_id, next_status, expected_version=expected_version,
            output_summary=kwargs.get("output_summary"),
            verified_criteria=kwargs.get("verified_criteria"),
            evidence_refs=kwargs.get("evidence_refs"),
        )
        next_task_status = kwargs.get("next_task_status")
        if next_task_status is not None:
            self.task = transition_task(
                self.task, next_task_status, expected_version=self.task.version,
            )
        if kwargs.get("final_report") is not None:
            self.task = replace(self.task, final_report=kwargs["final_report"])
        return self.task

    async def transition(self, *, next_status, expected_version, **_kwargs):
        self.task = transition_task(self.task, next_status, expected_version=expected_version)
        return self.task


class RunsStore:
    def __init__(self, status=ExecutionRunStatus.COMPLETED, missing=False, mismatch=False):
        self.status = status
        self.missing = missing
        self.mismatch = mismatch

    async def get(self, **_kwargs):
        if self.missing:
            return None
        return SimpleNamespace(
            id="run-1", project_id="other-project" if self.mismatch else "project-1",
            task_id="task-1", plan_step_id="verify", idempotency_key="idem-1",
            status=self.status,
        )


class ArtifactStore:
    def __init__(self, artifact):
        self.artifact = artifact

    async def get_for_tenant(self, **_kwargs):
        return self.artifact


def make_validating_task():
    step = TaskStep(
        id="verify", title="Run tests", description="Run the approved test profile",
        acceptance_criteria=("All tests pass",), capability_id="tests.run",
        status=TaskStepStatus.VALIDATING, attempts=1,
        execution_id="run-1", idempotency_key="idem-1",
    )
    return TaskRecord(
        id="task-1", organization_id="org-1", project_id="project-1",
        owner_id="owner-1", goal="Verify implementation",
        status=TaskStatus.EXECUTING, plan="Run tests", version=4,
        plan_steps=(step,),
    )


class ContinuationRunsStore:
    def __init__(self, snapshot_sha256):
        self.created = []
        self.previous = SimpleNamespace(
            id="run-1", project_id="project-1", task_id="task-1",
            plan_step_id="verify", idempotency_key="idem-verify",
            status=ExecutionRunStatus.COMPLETED,
            requester_issuer="https://identity.example", requester_subject="owner-1",
            snapshot_id="snapshot-1", snapshot_sha256=snapshot_sha256,
        )

    async def get(self, **_kwargs):
        return self.previous

    async def get_by_idempotency_key(self, **_kwargs):
        return None

    async def create_approved_task_run(self, run, **kwargs):
        self.created.append((run, kwargs))
        return run


class ContinuationSnapshots:
    def __init__(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive_file:
            archive_file.writestr("README.md", b"unchanged continuation workspace")
        self.archive = buffer.getvalue()
        with tempfile.TemporaryDirectory(prefix="odei-nexus-test-snapshot-") as temporary:
            self.record = WorkspaceSnapshotIngestor(Path(temporary)).ingest(self.archive)

    async def get_archive_for_worker(self, *, snapshot_id):
        assert snapshot_id == "snapshot-1"
        return ({
            "organization_id": "org-1", "project_id": "project-1",
            "task_id": "task-1", "sha256": self.record.sha256,
            "file_count": self.record.file_count, "total_bytes": self.record.total_bytes,
        }, self.archive)

    async def put(self, **kwargs):
        assert kwargs["archive"] == self.archive
        assert kwargs["sha256"] == self.record.sha256
        return {"snapshot_id": "snapshot-next"}

    async def delete_for_tenant(self, **_kwargs):
        return True


class ContinuationArtifacts:
    def __init__(self, snapshot_sha256):
        self.snapshot_sha256 = snapshot_sha256

    async def get_for_tenant(self, **kwargs):
        return {
            **make_artifact(run_id=kwargs.get("run_id", "run-1")),
            "workspace_changes_status": "unchanged",
            "workspace_changes": {"status": "unchanged", "changed_file_count": 0,
                                  "snapshot_sha256": self.snapshot_sha256},
        }


class ContinuationRegistry:
    def get(self, profile_id):
        assert profile_id == "python-tests"
        return object()


class ContinuationRouter:
    def resolve(self, capability_id):
        assert capability_id == "tests.run"
        return "python-tests"


@pytest.mark.asyncio
async def test_supervisor_resumes_owner_consented_ready_step_without_browser_session():
    now = datetime.now(timezone.utc)
    verified = TaskStep(
        id="verify", title="Verify", description="Run tests",
        acceptance_criteria=("Tests pass",), capability_id="tests.run",
        status=TaskStepStatus.SUCCEEDED, attempts=1,
        verified_criteria=("Tests pass",), evidence_refs=("execution-artifact://artifact-1/stdout",),
        execution_id="run-1", idempotency_key="idem-verify", updated_at=now,
    )
    next_step = TaskStep(
        id="next", title="Next", description="Run next checks", depends_on=("verify",),
        acceptance_criteria=("Next checks pass",), capability_id="tests.run",
        status=TaskStepStatus.READY,
    )
    task = TaskRecord(
        id="task-1", organization_id="org-1", project_id="project-1",
        owner_id="owner-1", goal="Run the complete plan", status=TaskStatus.EXECUTING,
        plan="Two verified steps", version=7, plan_steps=(verified, next_step),
        autonomous_continuation_enabled=True,
        autonomous_continuation_granted_by='["https://identity.example","owner-1"]',
        autonomous_continuation_granted_at=now,
        autonomous_continuation_workspace_upload_consent=True,
        autonomous_continuation_execution_consent=True,
    )
    store = TaskStore(task)
    snapshots = ContinuationSnapshots()
    runs = ContinuationRunsStore(snapshots.record.sha256)
    supervisor = NexusStepSupervisor(
        tasks=TasksCollection([{"_id": task.id, "organization_id": task.organization_id}]),
        task_store=store, runs=runs, artifacts=ContinuationArtifacts(snapshots.record.sha256),
        worker_id="worker-1", snapshots=snapshots,
        registry=ContinuationRegistry(), tool_router=ContinuationRouter(),
        task_events=object(),
    )
    assert await supervisor.reconcile_once() == 1
    assert len(runs.created) == 1
    created, options = runs.created[0]
    assert created.plan_step_id == "next"
    assert created.profile_id == "python-tests"
    assert created.snapshot_id == "snapshot-next"
    assert created.snapshot_sha256 == snapshots.record.sha256
    assert created.idempotency_key == "nexus:org-1:project-1:task-1:next:1"
    assert options["require_autonomous_continuation"] is True
    assert options["dispatch_actor_id"] == "worker-1"

    class ChangedArtifacts:
        async def get_for_tenant(self, **_kwargs):
            return {
                **make_artifact(), "workspace_changes_status": "ready",
                "workspace_changes": {"status": "ready", "changed_file_count": 1},
            }

    blocked_runs = ContinuationRunsStore(snapshots.record.sha256)
    blocked = NexusStepSupervisor(
        tasks=TasksCollection([{"_id": task.id, "organization_id": task.organization_id}]),
        task_store=store, runs=blocked_runs, artifacts=ChangedArtifacts(),
        worker_id="worker-2", snapshots=snapshots, registry=ContinuationRegistry(),
        tool_router=ContinuationRouter(), task_events=object(),
    )
    assert await blocked.reconcile_once() == 0
    assert blocked_runs.created == []


@pytest.mark.asyncio
async def test_supervisor_uses_ready_steps_direct_dependency_snapshot_not_latest_unrelated_step():
    now = datetime.now(timezone.utc)
    dependency = TaskStep(
        id="dependency", title="Required dependency", description="Verified prerequisite",
        acceptance_criteria=("Dependency checks pass",), capability_id="tests.run",
        status=TaskStepStatus.SUCCEEDED, attempts=1,
        verified_criteria=("Dependency checks pass",),
        evidence_refs=("execution-artifact://dependency/stdout",),
        execution_id="run-dependency", idempotency_key="idem-dependency",
        updated_at=now,
    )
    unrelated = TaskStep(
        id="unrelated", title="Unrelated branch", description="Independent branch",
        acceptance_criteria=("Independent checks pass",), capability_id="tests.run",
        status=TaskStepStatus.SUCCEEDED, attempts=1,
        verified_criteria=("Independent checks pass",),
        evidence_refs=("execution-artifact://unrelated/stdout",),
        execution_id="run-unrelated", idempotency_key="idem-unrelated",
        updated_at=now.replace(year=now.year + 1),
    )
    next_step = TaskStep(
        id="next", title="Dependent step", description="Continue dependency branch",
        depends_on=("dependency",), acceptance_criteria=("Next checks pass",),
        capability_id="tests.run", status=TaskStepStatus.READY,
    )
    task = TaskRecord(
        id="task-1", organization_id="org-1", project_id="project-1",
        owner_id="owner-1", goal="Respect dependency provenance",
        status=TaskStatus.EXECUTING, plan="DAG continuation", version=8,
        plan_steps=(dependency, unrelated, next_step),
        autonomous_continuation_enabled=True,
        autonomous_continuation_granted_by='["https://identity.example","owner-1"]',
        autonomous_continuation_granted_at=now,
        autonomous_continuation_workspace_upload_consent=True,
        autonomous_continuation_execution_consent=True,
    )

    class TrackingRuns(ContinuationRunsStore):
        def __init__(self, digest):
            super().__init__(digest)
            self.requested_run_ids = []

        async def get(self, *, run_id, **_kwargs):
            self.requested_run_ids.append(run_id)
            values = vars(self.previous).copy()
            values.update(
                id=run_id,
                plan_step_id=run_id.removeprefix("run-"),
                idempotency_key=f"idem-{run_id.removeprefix('run-')}",
            )
            return SimpleNamespace(**values)

    snapshots = ContinuationSnapshots()
    runs = TrackingRuns(snapshots.record.sha256)
    supervisor = NexusStepSupervisor(
        tasks=TasksCollection([{"_id": task.id, "organization_id": task.organization_id}]),
        task_store=TaskStore(task), runs=runs,
        artifacts=ContinuationArtifacts(snapshots.record.sha256),
        worker_id="worker-dag", snapshots=snapshots,
        registry=ContinuationRegistry(), tool_router=ContinuationRouter(),
        task_events=object(),
    )
    assert await supervisor.reconcile_once() == 1
    assert runs.requested_run_ids == ["run-dependency"]
    assert len(runs.created) == 1
    assert runs.created[0][0].plan_step_id == "next"


@pytest.mark.asyncio
async def test_supervisor_refuses_dependency_frontier_with_divergent_workspace_snapshots():
    now = datetime.now(timezone.utc)
    first = TaskStep(
        id="first", title="First prerequisite", description="First branch",
        acceptance_criteria=("First checks pass",), capability_id="tests.run",
        status=TaskStepStatus.SUCCEEDED, attempts=1,
        verified_criteria=("First checks pass",),
        evidence_refs=("execution-artifact://first/stdout",),
        execution_id="run-first", idempotency_key="idem-first", updated_at=now,
    )
    second = replace(
        first, id="second", title="Second prerequisite",
        execution_id="run-second", idempotency_key="idem-second",
    )
    next_step = TaskStep(
        id="join", title="Join branches", description="Requires both branches",
        depends_on=("first", "second"), acceptance_criteria=("Joined checks pass",),
        capability_id="tests.run", status=TaskStepStatus.READY,
    )
    task = TaskRecord(
        id="task-1", organization_id="org-1", project_id="project-1",
        owner_id="owner-1", goal="Do not silently merge divergent workspaces",
        status=TaskStatus.EXECUTING, plan="DAG join", version=9,
        plan_steps=(first, second, next_step),
        autonomous_continuation_enabled=True,
        autonomous_continuation_granted_by='["https://identity.example","owner-1"]',
        autonomous_continuation_granted_at=now,
        autonomous_continuation_workspace_upload_consent=True,
        autonomous_continuation_execution_consent=True,
    )

    class DivergentRuns(ContinuationRunsStore):
        async def get(self, *, run_id, **_kwargs):
            values = vars(self.previous).copy()
            values.update(
                id=run_id,
                plan_step_id=run_id.removeprefix("run-"),
                idempotency_key=f"idem-{run_id.removeprefix('run-')}",
                snapshot_sha256=("a" * 64 if run_id == "run-first" else "b" * 64),
                snapshot_id=f"snapshot-{run_id}",
            )
            return SimpleNamespace(**values)

    class BranchArtifacts:
        async def get_for_tenant(self, *, run_id, **_kwargs):
            digest = "a" * 64 if run_id == "run-first" else "b" * 64
            return {
                **make_artifact(), "run_id": run_id,
                "workspace_changes_status": "unchanged",
                "workspace_changes": {"status": "unchanged", "changed_file_count": 0,
                                      "snapshot_sha256": digest},
            }

    snapshots = ContinuationSnapshots()
    runs = DivergentRuns(snapshots.record.sha256)
    supervisor = NexusStepSupervisor(
        tasks=TasksCollection([{"_id": task.id, "organization_id": task.organization_id}]),
        task_store=TaskStore(task), runs=runs, artifacts=BranchArtifacts(),
        worker_id="worker-dag", snapshots=snapshots,
        registry=ContinuationRegistry(), tool_router=ContinuationRouter(),
        task_events=object(),
    )
    assert await supervisor.reconcile_once() == 0
    assert runs.created == []


@pytest.mark.asyncio
async def test_supervisor_reconciles_worker_artifact_and_advances_fully_verified_task():
    task = make_validating_task()
    store = TaskStore(task)
    supervisor = NexusStepSupervisor(
        tasks=TasksCollection([{"_id": task.id, "organization_id": task.organization_id}]),
        task_store=store, runs=RunsStore(), artifacts=ArtifactStore(make_artifact()),
        worker_id="worker-1",
    )
    assert await supervisor.reconcile_once() == 1
    assert store.task.status is TaskStatus.REVIEW_READY
    step = store.task.plan_steps[0]
    assert step.status is TaskStepStatus.SUCCEEDED
    assert step.verified_criteria == ("All tests pass",)
    assert step.evidence_refs == (
        "execution-artifact://artifact-1/stdout",
        "execution-artifact://artifact-1/stderr",
    )
    assert store.task.final_report is not None
    assert store.task.final_report.outcome == "review_ready"
    assert store.task.final_report.steps[0].id == "verify"
    assert store.task.final_report.evidence_refs == step.evidence_refs


@pytest.mark.asyncio
async def test_supervisor_fails_closed_when_correlated_execution_run_is_missing():
    task = make_validating_task()
    store = TaskStore(task)
    supervisor = NexusStepSupervisor(
        tasks=TasksCollection([{"_id": task.id, "organization_id": task.organization_id}]),
        task_store=store, runs=RunsStore(missing=True),
        artifacts=ArtifactStore(make_artifact()), worker_id="worker-1",
    )
    assert await supervisor.reconcile_once() == 1
    assert store.task.status is TaskStatus.REPAIRING
    step = store.task.plan_steps[0]
    assert step.status is TaskStepStatus.FAILED
    assert "execution run that is missing" in step.output_summary


@pytest.mark.asyncio
async def test_supervisor_fails_closed_when_run_provenance_does_not_match_step():
    task = make_validating_task()
    store = TaskStore(task)
    supervisor = NexusStepSupervisor(
        tasks=TasksCollection([{"_id": task.id, "organization_id": task.organization_id}]),
        task_store=store, runs=RunsStore(mismatch=True),
        artifacts=ArtifactStore(make_artifact()), worker_id="worker-1",
    )
    assert await supervisor.reconcile_once() == 1
    assert store.task.status is TaskStatus.REPAIRING
    step = store.task.plan_steps[0]
    assert step.status is TaskStepStatus.FAILED
    assert "does not match this task" in step.output_summary


@pytest.mark.parametrize(
    "run_status",
    [
        ExecutionRunStatus.FAILED,
        ExecutionRunStatus.CANCELLED,
        ExecutionRunStatus.EXPIRED,
    ],
)
@pytest.mark.asyncio
async def test_supervisor_reconciles_terminal_worker_run_into_bounded_repair(run_status):
    task = make_validating_task()
    store = TaskStore(task)
    supervisor = NexusStepSupervisor(
        tasks=TasksCollection([{"_id": task.id, "organization_id": task.organization_id}]),
        task_store=store, runs=RunsStore(run_status),
        artifacts=ArtifactStore(make_artifact()), worker_id="worker-1",
    )
    assert await supervisor.reconcile_once() == 1
    assert store.task.status is TaskStatus.REPAIRING
    step = store.task.plan_steps[0]
    assert step.status is TaskStepStatus.FAILED
    assert step.execution_id == "run-1"
    assert run_status.value in step.output_summary


@pytest.mark.asyncio
async def test_supervisor_finalizes_task_when_terminal_worker_run_exhausts_repair_budget():
    task = replace(make_validating_task(), repair_iterations=3)
    store = TaskStore(task)
    supervisor = NexusStepSupervisor(
        tasks=TasksCollection([{"_id": task.id, "organization_id": task.organization_id}]),
        task_store=store, runs=RunsStore(ExecutionRunStatus.FAILED),
        artifacts=ArtifactStore(make_artifact()), worker_id="worker-1",
    )
    assert await supervisor.reconcile_once() == 1
    assert store.task.status is TaskStatus.FAILED
    assert store.task.final_report is not None
    assert store.task.final_report.outcome == "failed"


@pytest.mark.asyncio
async def test_supervisor_fails_closed_when_completed_run_has_no_durable_artifact():
    task = make_validating_task()
    store = TaskStore(task)
    supervisor = NexusStepSupervisor(
        tasks=TasksCollection([{"_id": task.id, "organization_id": task.organization_id}]),
        task_store=store, runs=RunsStore(),
        artifacts=ArtifactStore(None), worker_id="worker-1",
    )
    assert await supervisor.reconcile_once() == 1
    assert store.task.status is TaskStatus.REPAIRING
    step = store.task.plan_steps[0]
    assert step.status is TaskStepStatus.FAILED
    assert "no matching tenant-scoped artifact" in step.output_summary


@pytest.mark.asyncio
async def test_supervisor_fails_task_with_final_report_after_last_repair_attempt():
    task = replace(make_validating_task(), repair_iterations=3)
    store = TaskStore(task)
    supervisor = NexusStepSupervisor(
        tasks=TasksCollection([{"_id": task.id, "organization_id": task.organization_id}]),
        task_store=store, runs=RunsStore(),
        artifacts=ArtifactStore(make_artifact(stdout="No tests were discovered")),
        worker_id="worker-1",
    )
    assert await supervisor.reconcile_once() == 1
    assert store.task.status is TaskStatus.FAILED
    assert store.task.final_report is not None
    assert store.task.final_report.outcome == "failed"
    assert store.task.final_report.unresolved_criteria == ("verify: All tests pass",)


@pytest.mark.asyncio
async def test_supervisor_fails_task_when_step_attempt_limit_is_exhausted():
    task = make_validating_task()
    step = replace(task.plan_steps[0], attempts=4)
    task = replace(task, plan_steps=(step,), repair_iterations=2)
    store = TaskStore(task)
    supervisor = NexusStepSupervisor(
        tasks=TasksCollection([{"_id": task.id, "organization_id": task.organization_id}]),
        task_store=store, runs=RunsStore(),
        artifacts=ArtifactStore(make_artifact(stdout="No tests were discovered")),
        worker_id="worker-1",
    )
    assert await supervisor.reconcile_once() == 1
    assert store.task.status is TaskStatus.FAILED
    assert store.task.final_report is not None
    assert store.task.final_report.outcome == "failed"


@pytest.mark.asyncio
async def test_supervisor_routes_failed_acceptance_to_repair_state():
    task = make_validating_task()
    store = TaskStore(task)
    supervisor = NexusStepSupervisor(
        tasks=TasksCollection([{"_id": task.id, "organization_id": task.organization_id}]),
        task_store=store, runs=RunsStore(),
        artifacts=ArtifactStore(make_artifact(stdout="No tests were discovered")),
        worker_id="worker-1",
    )
    assert await supervisor.reconcile_once() == 1
    assert store.task.status is TaskStatus.REPAIRING
    assert store.task.plan_steps[0].status is TaskStepStatus.FAILED
    assert not store.task.plan_steps[0].verified_criteria



@pytest.mark.asyncio
async def test_supervisor_restart_resumes_completed_worker_to_verifier_handoff():
    """A fresh supervisor process must reconcile persisted run and artifact state.

    The worker has already committed its completed run and immutable artifact, but the
    original API/worker process stopped before verification updated the task. Rebuild
    every adapter around the persisted records to model a process restart.
    """
    interrupted_task = make_validating_task()
    persisted_run = RunsStore(status=ExecutionRunStatus.COMPLETED)
    persisted_artifact = ArtifactStore(make_artifact())

    # New adapter instances represent the restarted process reading durable records.
    restarted_store = TaskStore(interrupted_task)
    restarted_supervisor = NexusStepSupervisor(
        tasks=TasksCollection([{
            "_id": interrupted_task.id,
            "organization_id": interrupted_task.organization_id,
        }]),
        task_store=restarted_store,
        runs=RunsStore(status=persisted_run.status),
        artifacts=ArtifactStore(persisted_artifact.artifact),
        worker_id="worker-after-restart",
    )

    assert await restarted_supervisor.reconcile_once() == 1
    assert restarted_store.task.status is TaskStatus.REVIEW_READY
    assert restarted_store.task.plan_steps[0].status is TaskStepStatus.SUCCEEDED
    assert restarted_store.task.final_report is not None
    assert restarted_store.task.final_report.outcome == "review_ready"
    assert restarted_store.task.final_report.steps[0].execution_id == "run-1"

    # A second process/reconciliation pass must not duplicate or rewrite the report.
    report = restarted_store.task.final_report
    second_supervisor = NexusStepSupervisor(
        tasks=TasksCollection([{
            "_id": restarted_store.task.id,
            "organization_id": restarted_store.task.organization_id,
        }]),
        task_store=restarted_store,
        runs=RunsStore(status=ExecutionRunStatus.COMPLETED),
        artifacts=ArtifactStore(persisted_artifact.artifact),
        worker_id="worker-restarted-again",
    )
    assert await second_supervisor.reconcile_once() == 0
    assert restarted_store.task.final_report == report
