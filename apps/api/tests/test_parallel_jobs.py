import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from odei_api.services.nexus_parallel_execution import NexusParallelExecutionHandler
from odei_api.services.parallel_job_worker import (
    ParallelJobWorker,
    RetryableParallelJobError,
)
from odei_api.services.parallel_jobs import (
    GitWorktreeManager,
    MongoParallelJobStore,
    ParallelJob,
    ParallelJobConflict,
)


class Result:
    def __init__(self, modified_count=1):
        self.modified_count = modified_count
        self.matched_count = modified_count


class Cursor:
    def __init__(self, rows):
        self.rows = rows
    def sort(self, *_):
        return self
    def limit(self, _):
        return self
    async def to_list(self, length=None):
        return self.rows[:length]


class FakeSession:
    async def __aenter__(self):
        return self
    async def __aexit__(self, *_):
        return False
    async def start_transaction(self):
        return self


class FakeClient:
    def start_session(self):
        return FakeSession()


class FakeAuditStore:
    def __init__(self):
        self.events = []

    async def append(self, **event):
        self.events.append(event)


class FakeProjects:
    def __init__(self, status="active"):
        self.status = status
    async def find_one(self, *_args, **_kwargs):
        return {"status": self.status}
    async def update_one(self, *_args, **_kwargs):
        return Result(1)


class Collection:
    def __init__(self):
        self.rows = {}
        self.events = []
    async def create_index(self, *_args, **_kwargs):
        return None
    async def insert_one(self, row, **_kwargs):
        self.rows[row.get("_id", row.get("job_id"))] = dict(row)
        self.events.append(dict(row))
    async def insert_many(self, rows, ordered=True, **_kwargs):
        for row in rows:
            self.rows[row["_id"]] = dict(row)
    async def delete_one(self, query, **_kwargs):
        self.rows.pop(query["_id"], None)
    def find(self, query, **_kwargs):
        rows = list(self.rows.values())
        for key, value in query.items():
            if isinstance(value, dict) and "$lte" in value:
                rows = [r for r in rows if r.get(key) and r[key] <= value["$lte"]]
            elif isinstance(value, dict) and "$in" in value:
                rows = [r for r in rows if r.get(key) in value["$in"]]
            elif isinstance(value, dict) and "$gt" in value:
                rows = [r for r in rows if r.get(key) and r[key] > value["$gt"]]
            elif isinstance(value, dict) and "$ne" in value:
                rows = [r for r in rows if r.get(key) != value["$ne"]]
            elif value is not None and not isinstance(value, dict):
                rows = [r for r in rows if (value in r.get(key, []) if isinstance(r.get(key), list) else r.get(key) == value)]
        return Cursor(rows)
    async def find_one(self, query, **_kwargs):
        rows = await self.find(query).to_list(100)
        return rows[0] if rows else None
    async def count_documents(self, query, **_kwargs):
        return len(await self.find(query).to_list(10000))
    async def find_one_and_update(self, query, update, return_document=None, **_kwargs):
        row = await self.find_one(query)
        if row is None:
            return None
        row.update(update.get("$set", {}))
        for key, amount in update.get("$inc", {}).items():
            row[key] = row.get(key, 0) + amount
        return row
    async def update_one(self, query, update, **_kwargs):
        row = await self.find_one(query)
        if row is None:
            return Result(0)
        row.update(update.get("$set", {}))
        for key, amount in update.get("$inc", {}).items():
            row[key] = row.get(key, 0) + amount
        return Result()
    async def update_many(self, query, update, **_kwargs):
        rows = await self.find(query).to_list(1000)
        for row in rows:
            row.update(update.get("$set", {}))
            for key, amount in update.get("$inc", {}).items():
                row[key] = row.get(key, 0) + amount
        return Result(len(rows))


@pytest.mark.asyncio
async def test_parallel_jobs_claim_checkpoint_and_resume_with_lease():
    jobs, groups, events = Collection(), Collection(), Collection()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), FakeProjects())
    await store.initialize()
    await store.create_group(
        organization_id="org", project_id="project", group_id="group",
        jobs=[{"job_id": "one"}, {"job_id": "two", "depends_on": ["one"]}],
    )
    claimed = await store.claim_next(worker_id="worker-a")
    assert claimed.id == "one" and claimed.attempt == 1
    saved = await store.checkpoint(
        organization_id="org", job_id="one", worker_id="worker-a",
        lease_token=claimed.lease_token, expected_version=claimed.version,
        checkpoint={"step": 2, "cursor": "abc"},
    )
    assert saved.checkpoint_sha256
    done = await store.finish(
        organization_id="org", job_id="one", worker_id="worker-a",
        lease_token=claimed.lease_token, expected_version=saved.version, outcome="completed",
    )
    assert done.status == "completed"
    next_job = await store.claim_next(worker_id="worker-b")
    assert next_job.id == "two"


@pytest.mark.asyncio
async def test_checkpoint_rejects_stale_lease_and_bounds_payload():
    jobs, groups, events = Collection(), Collection(), Collection()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), FakeProjects())
    await store.create_group(
        organization_id="org", project_id="project", group_id="g",
        jobs=[{"job_id": "job"}],
    )
    job = await store.claim_next(worker_id="worker")
    with pytest.raises(ParallelJobConflict):
        await store.checkpoint(
            organization_id="org", job_id="job", worker_id="other",
            lease_token=job.lease_token, expected_version=job.version,
            checkpoint={"step": 1},
        )
    with pytest.raises(ValueError, match="size limit"):
        await store.checkpoint(
            organization_id="org", job_id="job", worker_id="worker",
            lease_token=job.lease_token, expected_version=job.version,
            checkpoint={"data": "x" * 300_000},
        )
    with pytest.raises(ValueError, match="secret-bearing"):
        await store.checkpoint(
            organization_id="org", job_id="job", worker_id="worker",
            lease_token=job.lease_token, expected_version=job.version,
            checkpoint={"session_token": "should-not-be-persisted"},
        )

@pytest.mark.asyncio
@pytest.mark.parametrize(
    "checkpoint",
    [
        {"measurement": float("nan")},
        {"series": [{"value": float("inf")}]},
        {"nested": {"values": [float("-inf")]}},
    ],
)
async def test_checkpoint_rejects_non_finite_numbers_at_any_depth(checkpoint):
    jobs, groups, events = Collection(), Collection(), Collection()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), FakeProjects())
    await store.create_group(
        organization_id="org", project_id="project", group_id="finite-checkpoint",
        jobs=[{"job_id": "finite-job"}],
    )
    job = await store.claim_next(worker_id="worker")
    with pytest.raises(ValueError, match="non-finite number"):
        await store.checkpoint(
            organization_id="org", job_id=job.id, worker_id="worker",
            lease_token=job.lease_token, expected_version=job.version,
            checkpoint=checkpoint,
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("non_finite", [float("nan"), float("inf"), float("-inf")])
async def test_parallel_job_payload_rejects_non_finite_numbers_before_persisting(non_finite):
    jobs, groups, events = Collection(), Collection(), Collection()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), FakeProjects())

    with pytest.raises(ValueError, match="canonical JSON"):
        await store.create_group(
            organization_id="org", project_id="project", group_id="non-finite-payload",
            jobs=[{
                "job_id": "invalid-payload",
                "payload": {"diagnostics": {"measurement": non_finite}},
            }],
        )

    assert jobs.rows == {}
    assert groups.rows == {}
    assert events.rows == {}


@pytest.mark.asyncio
async def test_dependency_cycles_and_unknown_dependencies_are_rejected():
    store = MongoParallelJobStore(Collection(), Collection(), Collection(), FakeClient(), FakeProjects())
    with pytest.raises(ValueError, match="dependencies"):
        await store.create_group(
            organization_id="org", project_id="project", group_id="g",
            jobs=[{"job_id": "a", "depends_on": ["b"]}],
        )
    with pytest.raises(ValueError, match="cycle"):
        await store.create_group(
            organization_id="org", project_id="project", group_id="g",
            jobs=[{"job_id": "a", "depends_on": ["b"]}, {"job_id": "b", "depends_on": ["a"]}],
        )


def test_worktree_manager_requires_safe_repository_and_base_commit(tmp_path):
    import subprocess
    repository = tmp_path / "repo"
    root = tmp_path / "worktrees"
    repository.mkdir()
    root.mkdir()
    subprocess.run(["git", "init", str(repository)], check=True, capture_output=True)
    (repository / "README.md").write_text("hello", encoding="utf-8")
    subprocess.run(["git", "-C", str(repository), "add", "."], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(repository), "-c", "user.name=Test", "-c",
         "user.email=test@example.com", "commit", "-m", "init"],
        check=True, capture_output=True,
    )
    commit = subprocess.check_output(["git", "-C", str(repository), "rev-parse", "HEAD"], text=True).strip()
    manager = GitWorktreeManager(repository, root)
    worktree = manager.create(job_id="job-1", base_commit=commit)
    assert (worktree / "README.md").read_text(encoding="utf-8") == "hello"
    manager.remove(worktree)
    with pytest.raises(ValueError):
        manager.create(job_id="../escape", base_commit=commit)

@pytest.mark.asyncio
async def test_worker_can_renew_only_its_current_lease():
    jobs, groups, events = Collection(), Collection(), Collection()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), FakeProjects())
    await store.create_group(
        organization_id="org", project_id="project", group_id="lease-group",
        jobs=[{"job_id": "lease-job"}],
    )
    job = await store.claim_next(worker_id="worker-a")
    await store.heartbeat(
        organization_id="org", job_id=job.id, worker_id="worker-a",
        lease_token=job.lease_token, lease_seconds=90,
    )
    with pytest.raises(ParallelJobConflict):
        await store.heartbeat(
            organization_id="org", job_id=job.id, worker_id="worker-b",
            lease_token=job.lease_token, lease_seconds=90,
        )


@pytest.mark.asyncio
async def test_parallel_worker_restores_checkpoint_and_persists_new_progress():
    initial = ParallelJob(
        id="resume-job", group_id="resume-group", organization_id="org",
        project_id="project", status="leased", version=4, attempt=2,
        max_attempts=3, checkpoint={"step": 2}, checkpoint_sha256=None,
        worker_id="worker-a", lease_token="lease-token",
        lease_expires_at=datetime.now(timezone.utc),
    )

    class JobRows:
        async def find_one(self, query):
            assert query["lease_token"] == "lease-token"
            return {
                "payload": {"task": "continue safely"},
                "checkpoint": {"step": 2},
                "checkpoint_sha256": __import__("hashlib").sha256(
                    b'{"step":2}'
                ).hexdigest(),
            }

    class Store:
        _jobs = JobRows()

        def __init__(self):
            self.saved = None
            self.finished = None

        async def claim_next(self, **kwargs):
            assert kwargs["worker_id"] == "worker-a"
            return initial

        async def get_claimed(self, **kwargs):
            return {"payload": {"task": "continue safely"}, "checkpoint": {"step": 2}, "version": 4}

        async def checkpoint(self, **kwargs):
            self.saved = kwargs["checkpoint"]
            return ParallelJob(
                **{**initial.__dict__, "version": kwargs["expected_version"] + 1,
                   "checkpoint": kwargs["checkpoint"]}
            )

        async def cancellation_requested(self, **kwargs):
            return False

        async def finish(self, **kwargs):
            self.finished = kwargs

        async def heartbeat(self, **kwargs):
            return None

    seen = {}
    async def handler(job, payload, checkpoint, save_checkpoint, is_cancelled):
        seen.update(payload=payload, checkpoint=checkpoint)
        assert await is_cancelled() is False
        await save_checkpoint({"step": 3, "result": "partial"})

    store = Store()
    worker = ParallelJobWorker(
        store, worker_id="worker-a", handler=handler,
        lease_seconds=30, heartbeat_seconds=5,
    )
    assert await worker.run_once() == "completed"
    assert seen == {
        "payload": {"task": "continue safely"},
        "checkpoint": {"step": 2},
    }
    assert store.saved == {"step": 3, "result": "partial"}
    assert store.finished["expected_version"] == 5
    assert store.finished["outcome"] == "completed"


def test_safe_worktree_merge_back_uses_expected_base_compare_and_swap(tmp_path):
    import subprocess

    from odei_api.services.safe_worktree_merge import (
        SafeWorktreeMerger,
        WorktreeMergeConflict,
    )

    repository = tmp_path / "merge-repo"
    repository.mkdir()
    subprocess.run(["git", "init", "-b", "main", str(repository)], check=True, capture_output=True)
    (repository / "README.md").write_text("base\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repository), "add", "."], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(repository), "-c", "user.name=Test", "-c",
         "user.email=test@example.com", "commit", "-m", "base"],
        check=True, capture_output=True,
    )
    base = subprocess.check_output(
        ["git", "-C", str(repository), "rev-parse", "HEAD"], text=True,
    ).strip()
    worktree = tmp_path / "worker"
    subprocess.run(
        ["git", "-C", str(repository), "worktree", "add", "--detach", str(worktree), base],
        check=True, capture_output=True,
    )
    (worktree / "feature.txt").write_text("isolated change\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(worktree), "add", "."], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(worktree), "-c", "user.name=Test", "-c",
         "user.email=test@example.com", "commit", "-m", "worker change"],
        check=True, capture_output=True,
    )
    worker_commit = subprocess.check_output(
        ["git", "-C", str(worktree), "rev-parse", "HEAD"], text=True,
    ).strip()

    merger = SafeWorktreeMerger(repository)
    merge_commit = merger.merge_back(
        target_branch="main", expected_base_commit=base,
        worker_commit=worker_commit,
    )
    assert subprocess.check_output(
        ["git", "-C", str(repository), "rev-parse", "main"], text=True,
    ).strip() == merge_commit
    merged_content = subprocess.check_output(
        ["git", "-C", str(repository), "show", f"{merge_commit}:feature.txt"],
        text=True,
    )
    assert merged_content == "isolated change\n"
    author = subprocess.check_output(
        ["git", "-C", str(repository), "show", "-s", "--format=%an <%ae>", merge_commit],
        text=True,
    ).strip()
    assert author == "ODEI NEXUS <nexus@odei.invalid>"
    with pytest.raises(WorktreeMergeConflict, match="moved"):
        merger.merge_back(
            target_branch="main", expected_base_commit=base,
            worker_commit=worker_commit,
        )


@pytest.mark.asyncio
async def test_parallel_job_retry_is_bounded_and_respects_cancellation():
    jobs, groups, events = Collection(), Collection(), Collection()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), FakeProjects())
    await store.create_group(
        organization_id="org", project_id="project", group_id="retry-group",
        jobs=[{"job_id": "retry-job"}], max_attempts=2,
    )
    first = await store.claim_next(worker_id="worker-a")
    retried = await store.retry(
        organization_id="org", job_id=first.id, worker_id="worker-a",
        lease_token=first.lease_token, expected_version=first.version,
        delay_seconds=0,
    )
    assert retried.status == "queued"
    assert retried.attempt == 1
    second = await store.claim_next(worker_id="worker-b")
    terminal = await store.retry(
        organization_id="org", job_id=second.id, worker_id="worker-b",
        lease_token=second.lease_token, expected_version=second.version,
        delay_seconds=0,
    )
    assert terminal.status == "failed"


@pytest.mark.asyncio
async def test_parallel_job_retry_becomes_terminal_cancelled_after_project_tombstone():
    jobs, groups, events = Collection(), Collection(), Collection()
    projects = FakeProjects()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), projects)
    await store.create_group(
        organization_id="org", project_id="project", group_id="delete-retry-group",
        jobs=[{"job_id": "delete-retry-job"}], max_attempts=3,
    )
    claimed = await store.claim_next(worker_id="worker-delete")
    assert claimed is not None and claimed.status == "leased"

    projects.status = "deleting"
    drained = await store.retry(
        organization_id="org", job_id=claimed.id, worker_id="worker-delete",
        lease_token=claimed.lease_token, expected_version=claimed.version,
        delay_seconds=30,
    )

    assert drained.status == "cancelled"
    assert drained.worker_id is None
    assert drained.lease_token is None
    assert jobs.rows[next(iter(jobs.rows))]["status"] == "cancelled"
    assert events.events[-1]["event"] == "job.cancelled"


@pytest.mark.asyncio
async def test_project_deletion_cancels_queued_jobs_and_flags_leased_jobs():
    jobs, groups, events = Collection(), Collection(), Collection()
    projects = FakeProjects()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), projects)
    await store.create_group(
        organization_id="org", project_id="project", group_id="delete-group",
        jobs=[
            {"job_id": "leased-job"},
            {"job_id": "blocked-job", "depends_on": ["leased-job"]},
        ],
    )
    leased = await store.claim_next(worker_id="worker-delete")
    assert leased is not None and leased.id == "leased-job"

    projects.status = "deleting"
    changed = await store.cancel_group(
        organization_id="org", project_id="project", group_id="delete-group",
    )

    assert changed == 2
    rows = {row["job_id"]: row for row in jobs.rows.values()}
    assert rows["blocked-job"]["status"] == "cancelled"
    assert rows["leased-job"]["status"] == "leased"
    assert rows["leased-job"]["cancel_requested"] is True
    finished = await store.finish(
        organization_id="org", job_id="leased-job", worker_id="worker-delete",
        lease_token=leased.lease_token, expected_version=leased.version,
        outcome="cancelled",
    )
    assert finished.status == "cancelled"


@pytest.mark.asyncio
async def test_nexus_parallel_handler_resumes_existing_execution_run():
    from odei_api.services.execution_runs import ExecutionRunStatus

    class Runs:
        def __init__(self):
            self.reads = 0

        async def get(self, *, organization_id, run_id):
            self.reads += 1
            status = (
                ExecutionRunStatus.QUEUED
                if self.reads == 1 else ExecutionRunStatus.COMPLETED
            )
            return SimpleNamespace(
                id=run_id, organization_id=organization_id, project_id="project",
                task_id="task", requester_issuer="https://identity.example",
                requester_subject="subject-1", status=status, version=self.reads,
                cancel_requested=False,
            )

    saved = []
    async def save_checkpoint(value):
        saved.append(value)

    async def not_cancelled():
        return False

    job = ParallelJob(
        id="orchestrator-job", group_id="group", organization_id="org",
        project_id="project", status="leased", version=1, attempt=1,
        max_attempts=3, checkpoint=None, checkpoint_sha256=None,
        worker_id="worker", lease_token="lease",
        lease_expires_at=datetime.now(timezone.utc),
    )
    handler = NexusParallelExecutionHandler(
        runs=Runs(), audit=object(), tasks=object(), task_events=object(),
        poll_seconds=0.25,
    )
    result = await handler(
        job,
        {
            "execution_run_id": "execution-1",
            "requested_by_issuer": "https://identity.example",
            "requested_by_subject": "subject-1",
        },
        None, save_checkpoint, not_cancelled,
    )
    assert result == {"outcome": "completed", "execution_run_id": "execution-1"}
    assert saved == [
        {
            "execution_run_id": "execution-1",
            "execution_run_version": 1,
            "execution_run_status": "queued",
        },
        {
            "execution_run_id": "execution-1",
            "execution_run_version": 2,
            "execution_run_status": "completed",
        },
    ]


@pytest.mark.asyncio
async def test_nexus_parallel_handler_rejects_cross_project_and_requester_runs():
    from odei_api.services.execution_runs import ExecutionRunStatus

    class Runs:
        async def get(self, *, organization_id, run_id):
            return SimpleNamespace(
                id=run_id, organization_id=organization_id, project_id="other-project",
                task_id="task", requester_issuer="https://identity.example",
                requester_subject="subject-1", status=ExecutionRunStatus.QUEUED,
                version=1, cancel_requested=False,
            )

    async def save_checkpoint(_):
        return None

    async def not_cancelled():
        return False

    job = ParallelJob(
        id="scoped-job", group_id="group", organization_id="org",
        project_id="project", status="leased", version=1, attempt=1,
        max_attempts=3, checkpoint=None, checkpoint_sha256=None,
        worker_id="worker", lease_token="lease",
        lease_expires_at=datetime.now(timezone.utc),
    )
    handler = NexusParallelExecutionHandler(
        runs=Runs(), audit=object(), tasks=object(), task_events=object(),
    )
    with pytest.raises(ValueError, match="outside this project"):
        await handler(
            job,
            {
                "execution_run_id": "execution-1",
                "requested_by_issuer": "https://identity.example",
                "requested_by_subject": "subject-1",
            },
            None, save_checkpoint, not_cancelled,
        )


@pytest.mark.asyncio
async def test_nexus_parallel_handler_propagates_job_cancellation_to_execution_run():
    from odei_api.services.execution_runs import ExecutionRunStatus

    class Runs:
        def __init__(self):
            self.status = ExecutionRunStatus.RUNNING
            self.cancelled = False

        async def get(self, *, organization_id, run_id):
            return SimpleNamespace(
                id=run_id, organization_id=organization_id, project_id="project",
                task_id="task", requester_issuer="https://identity.example",
                requester_subject="subject-1", status=self.status, version=2,
                cancel_requested=self.cancelled,
            )

        async def request_cancel(self, **kwargs):
            self.cancelled = True
            self.status = ExecutionRunStatus.CANCELLED

    runs = Runs()
    async def save_checkpoint(_):
        return None

    async def is_cancelled():
        return True

    job = ParallelJob(
        id="cancel-job", group_id="group", organization_id="org",
        project_id="project", status="leased", version=1, attempt=1,
        max_attempts=3, checkpoint=None, checkpoint_sha256=None,
        worker_id="worker", lease_token="lease",
        lease_expires_at=datetime.now(timezone.utc),
    )
    handler = NexusParallelExecutionHandler(
        runs=runs, audit=object(), tasks=object(), task_events=object(),
    )
    result = await handler(
        job,
        {
            "execution_run_id": "execution-1",
            "requested_by_issuer": "https://identity.example",
            "requested_by_subject": "subject-1",
        },
        None, save_checkpoint, is_cancelled,
    )
    assert runs.cancelled is True
    assert result == {"outcome": "cancelled", "execution_run_id": "execution-1"}


@pytest.mark.asyncio
async def test_worker_schedules_retry_for_transient_nexus_state_failure():
    initial = ParallelJob(
        id="transient-job", group_id="group", organization_id="org",
        project_id="project", status="leased", version=1, attempt=1,
        max_attempts=3, checkpoint=None, checkpoint_sha256=None,
        worker_id="worker-a", lease_token="lease-token",
        lease_expires_at=datetime.now(timezone.utc),
    )

    class Store:
        def __init__(self):
            self.retry_args = None

        async def claim_next(self, **kwargs):
            return initial

        async def get_claimed(self, **kwargs):
            return {"payload": {"execution_run_id": "run"}, "checkpoint": None, "version": 1}

        async def heartbeat(self, **kwargs):
            return None

        async def retry(self, **kwargs):
            self.retry_args = kwargs

        async def finish(self, **kwargs):
            raise AssertionError("transient errors must not be finalized as failed")

    async def handler(*_args):
        raise RetryableParallelJobError("temporary database outage")

    store = Store()
    worker = ParallelJobWorker(
        store, worker_id="worker-a", handler=handler,
        lease_seconds=30, heartbeat_seconds=5, retry_base_seconds=0,
    )
    assert await worker.run_once() == "retry_scheduled"
    assert store.retry_args["expected_version"] == 1
    assert store.retry_args["delay_seconds"] == 0


@pytest.mark.asyncio
async def test_group_cancellation_makes_dependency_blocked_jobs_claimable_for_cleanup():
    jobs, groups, events = Collection(), Collection(), Collection()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), FakeProjects())
    await store.create_group(
        organization_id="org", project_id="project", group_id="cancel-dependencies",
        jobs=[
            {"job_id": "parent"},
            {"job_id": "child", "depends_on": ["parent"]},
        ],
    )
    assert await store.cancel_group(
        organization_id="org", project_id="project", group_id="cancel-dependencies",
    ) == 2
    first = await store.claim_next(worker_id="worker-a")
    assert first is not None and first.id == "parent"
    assert await store.cancellation_requested(
        organization_id="org", job_id=first.id, worker_id="worker-a",
        lease_token=first.lease_token,
    )
    await store.finish(
        organization_id="org", job_id=first.id, worker_id="worker-a",
        lease_token=first.lease_token, expected_version=first.version,
        outcome="cancelled",
    )
    second = await store.claim_next(worker_id="worker-b")
    assert second is not None and second.id == "child"
    assert await store.cancellation_requested(
        organization_id="org", job_id=second.id, worker_id="worker-b",
        lease_token=second.lease_token,
    )


@pytest.mark.asyncio
async def test_project_deletion_drains_completed_job_without_unblocking_dependents():
    jobs, groups, events = Collection(), Collection(), Collection()
    projects = FakeProjects()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), projects)
    await store.create_group(
        organization_id="org", project_id="project", group_id="drain",
        jobs=[{"job_id": "first"}, {"job_id": "second", "depends_on": ["first"]}],
    )
    claimed = await store.claim_next(worker_id="worker")
    projects.status = "deleting"
    completed = await store.finish(
        organization_id="org", job_id="first", worker_id="worker",
        lease_token=claimed.lease_token, expected_version=claimed.version,
        outcome="completed",
    )
    assert completed.status == "completed"
    assert next(row for row in jobs.rows.values() if row["job_id"] == "second")["status"] == "cancelled"
    assert await store.claim_next(worker_id="another-worker") is None


@pytest.mark.asyncio
async def test_expired_parallel_lease_is_not_requeued_during_project_deletion():
    jobs, groups, events = Collection(), Collection(), Collection()
    projects = FakeProjects()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), projects)
    await store.create_group(
        organization_id="org", project_id="project", group_id="expired",
        jobs=[{"job_id": "job"}],
    )
    await store.claim_next(worker_id="worker")
    row = next(row for row in jobs.rows.values() if row["job_id"] == "job")
    row["lease_expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
    projects.status = "deleting"
    assert await store.claim_next(worker_id="replacement") is None
    assert row["status"] == "failed"

@pytest.mark.asyncio
async def test_nexus_parallel_handler_cancel_before_start_cancels_only_owned_run():
    from odei_api.services.execution_runs import ExecutionRunStatus

    class Runs:
        def __init__(self):
            self.status = ExecutionRunStatus.QUEUED
            self.cancelled = False
            self.request = None

        async def get(self, *, organization_id, run_id):
            return SimpleNamespace(
                id=run_id, organization_id=organization_id, project_id="project",
                task_id="task", requester_issuer="https://identity.example",
                requester_subject="subject-1", status=self.status,
                version=3, cancel_requested=self.cancelled,
            )

        async def request_cancel(self, **kwargs):
            self.request = kwargs
            self.cancelled = True
            self.status = ExecutionRunStatus.CANCELLED

    runs = Runs()
    tasks, task_events = object(), object()
    handler = NexusParallelExecutionHandler(
        runs=runs, audit=object(), tasks=tasks, task_events=task_events,
    )
    job = ParallelJob(
        id="cancel-before-start", group_id="group", organization_id="org",
        project_id="project", status="leased", version=2, attempt=1,
        max_attempts=3, checkpoint=None, checkpoint_sha256=None,
        worker_id="worker", lease_token="lease",
        lease_expires_at=datetime.now(timezone.utc),
    )
    await handler.cancel_before_start(job, {
        "execution_run_id": "run-1",
        "requested_by_issuer": "https://identity.example",
        "requested_by_subject": "subject-1",
    }, None)
    assert runs.cancelled is True
    assert runs.request["tasks"] is tasks
    assert runs.request["task_events"] is task_events
    assert runs.request["audit_event"]["action"] == "nexus.execution.cancel"
    assert runs.request["task_audit_event"]["target_id"] == "task"


@pytest.mark.asyncio
async def test_nexus_parallel_handler_cancel_before_start_rejects_wrong_owner_or_checkpoint():
    from odei_api.services.execution_runs import ExecutionRunStatus

    class Runs:
        async def get(self, *, organization_id, run_id):
            return SimpleNamespace(
                id=run_id, organization_id=organization_id, project_id="project",
                task_id="task", requester_issuer="https://identity.example",
                requester_subject="different-subject", status=ExecutionRunStatus.QUEUED,
                version=1, cancel_requested=False,
            )

        async def request_cancel(self, **kwargs):
            raise AssertionError("a mismatched requester must never be cancelled")

    handler = NexusParallelExecutionHandler(
        runs=Runs(), audit=object(), tasks=object(), task_events=object(),
    )
    job = ParallelJob(
        id="cancel-owner-check", group_id="group", organization_id="org",
        project_id="project", status="leased", version=1, attempt=1,
        max_attempts=3, checkpoint=None, checkpoint_sha256=None,
        worker_id="worker", lease_token="lease",
        lease_expires_at=datetime.now(timezone.utc),
    )
    payload = {
        "execution_run_id": "run-1",
        "requested_by_issuer": "https://identity.example",
        "requested_by_subject": "subject-1",
    }
    with pytest.raises(ValueError, match="another requester"):
        await handler.cancel_before_start(job, payload, None)
    with pytest.raises(ValueError, match="checkpoint"):
        await handler.cancel_before_start(job, payload, {"execution_run_id": "other-run"})


@pytest.mark.asyncio
async def test_nexus_parallel_handler_cancel_before_start_retries_transient_store_failure():
    from pymongo.errors import AutoReconnect

    class Runs:
        async def get(self, **kwargs):
            raise AutoReconnect("temporary database outage")

    handler = NexusParallelExecutionHandler(
        runs=Runs(), audit=object(), tasks=object(), task_events=object(),
    )
    job = ParallelJob(
        id="cancel-retry", group_id="group", organization_id="org",
        project_id="project", status="leased", version=1, attempt=1,
        max_attempts=3, checkpoint=None, checkpoint_sha256=None,
        worker_id="worker", lease_token="lease",
        lease_expires_at=datetime.now(timezone.utc),
    )
    with pytest.raises(RetryableParallelJobError):
        await handler.cancel_before_start(job, {
            "execution_run_id": "run-1",
            "requested_by_issuer": "https://identity.example",
            "requested_by_subject": "subject-1",
        }, None)


@pytest.mark.asyncio
async def test_worker_finishes_prestart_cancellation_without_running_handler():
    initial = ParallelJob(
        id="prestart-cancel", group_id="group", organization_id="org",
        project_id="project", status="leased", version=2, attempt=1,
        max_attempts=3, checkpoint=None, checkpoint_sha256=None,
        worker_id="worker-a", lease_token="lease-token",
        lease_expires_at=datetime.now(timezone.utc),
    )

    class Store:
        def __init__(self):
            self.finish_args = None

        async def claim_next(self, **kwargs):
            return initial

        async def get_claimed(self, **kwargs):
            return {
                "payload": {"execution_run_id": "run-1"},
                "checkpoint": None, "cancel_requested": True, "version": 2,
            }

        async def finish(self, **kwargs):
            self.finish_args = kwargs

    class Handler:
        async def cancel_before_start(self, job, payload, checkpoint):
            assert job.id == "prestart-cancel"
            assert payload["execution_run_id"] == "run-1"

        async def __call__(self, *_args):
            raise AssertionError("cancelled work must never invoke the normal handler")

    store = Store()
    worker = ParallelJobWorker(
        store, worker_id="worker-a", handler=Handler(),
        lease_seconds=30, heartbeat_seconds=5,
    )
    assert await worker.run_once() == "cancelled"
    assert store.finish_args["outcome"] == "cancelled"
    assert store.finish_args["expected_version"] == 2


@pytest.mark.asyncio
async def test_worker_keeps_polling_cancellation_after_heartbeat_stops():
    initial = ParallelJob(
        id="active-cancel", group_id="group", organization_id="org",
        project_id="project", status="leased", version=1, attempt=1,
        max_attempts=3, checkpoint=None, checkpoint_sha256=None,
        worker_id="worker-a", lease_token="lease-token",
        lease_expires_at=datetime.now(timezone.utc),
    )

    class Store:
        def __init__(self):
            self.finish_args = None
            self.checkpoints = 0
            self.heartbeat_failed = asyncio.Event()

        async def claim_next(self, **kwargs):
            return initial

        async def get_claimed(self, **kwargs):
            return {"payload": {}, "checkpoint": None, "cancel_requested": False, "version": 1}

        async def heartbeat(self, **kwargs):
            self.heartbeat_failed.set()
            raise ParallelJobConflict("cancellation stopped the lease heartbeat")

        async def cancellation_requested(self, **kwargs):
            return True

        async def checkpoint(self, **kwargs):
            self.checkpoints += 1
            raise AssertionError("no checkpoint may be written after cancellation")

        async def finish(self, **kwargs):
            self.finish_args = kwargs

    async def handler(job, payload, checkpoint, save_checkpoint, is_cancelled):
        # The event is set immediately before heartbeat raises; the heartbeat
        # task handles the conflict and sets the worker stop flag before this
        # task resumes, avoiding a wall-clock race on Python 3.10.
        await store.heartbeat_failed.wait()
        assert await is_cancelled() is True
        await save_checkpoint({"step": "cancelled"})
        return {"outcome": "cancelled"}

    store = Store()
    worker = ParallelJobWorker(
        store, worker_id="worker-a", handler=handler,
        lease_seconds=5, heartbeat_seconds=1,
    )
    assert await worker.run_once() == "cancelled"
    assert store.finish_args["outcome"] == "cancelled"
    assert store.checkpoints == 0


@pytest.mark.asyncio
async def test_expired_prestart_cancellation_is_released_for_recovery_during_deletion():
    jobs, groups, events = Collection(), Collection(), Collection()
    projects = FakeProjects()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), projects)
    await store.create_group(
        organization_id="org", project_id="project", group_id="cancel-recovery",
        jobs=[{"job_id": "linked-execution"}],
    )
    first = await store.claim_next(worker_id="worker-before-crash")
    assert first is not None
    row = next(row for row in jobs.rows.values() if row["job_id"] == "linked-execution")
    row["cancel_requested"] = True
    row["lease_expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
    projects.status = "deleting"

    replacement = await store.claim_next(worker_id="worker-after-restart")

    assert replacement is not None
    assert replacement.id == "linked-execution"
    assert replacement.status == "leased"
    claimed = await store.get_claimed(
        organization_id="org", project_id="project", job_id="linked-execution",
        worker_id="worker-after-restart", lease_token=replacement.lease_token,
    )
    assert claimed is not None
    assert claimed["cancel_requested"] is True
    assert any(event["event"] == "job.cancel_propagation_pending" for event in events.events)

@pytest.mark.asyncio
async def test_worker_does_not_acknowledge_prestart_cancel_when_linked_run_rejected():
    initial = ParallelJob(
        id="prestart-cancel-rejected", group_id="group", organization_id="org",
        project_id="project", status="leased", version=2, attempt=1,
        max_attempts=3, checkpoint=None, checkpoint_sha256=None,
        worker_id="worker-a", lease_token="lease-token",
        lease_expires_at=datetime.now(timezone.utc),
    )

    class Store:
        def __init__(self):
            self.finish_args = None

        async def claim_next(self, **kwargs):
            return initial

        async def get_claimed(self, **kwargs):
            return {
                "payload": {
                    "execution_run_id": "run-1",
                    "requested_by_issuer": "https://identity.example",
                    "requested_by_subject": "mismatched-subject",
                },
                "checkpoint": None, "cancel_requested": True, "version": 2,
            }

        async def finish(self, **kwargs):
            self.finish_args = kwargs

    class Handler:
        async def cancel_before_start(self, job, payload, checkpoint):
            raise ValueError("linked execution requester mismatch")

        async def __call__(self, *_args):
            raise AssertionError("a rejected cancellation must not start user code")

    store = Store()
    worker = ParallelJobWorker(
        store, worker_id="worker-a", handler=Handler(),
        lease_seconds=30, heartbeat_seconds=5,
    )

    assert await worker.run_once() == "failed"
    assert store.finish_args["outcome"] == "failed"
    assert store.finish_args["expected_version"] == 2

@pytest.mark.asyncio
async def test_worker_does_not_acknowledge_prestart_cancel_with_non_object_payload():
    initial = ParallelJob(
        id="prestart-cancel-invalid-payload", group_id="group", organization_id="org",
        project_id="project", status="leased", version=2, attempt=1,
        max_attempts=3, checkpoint=None, checkpoint_sha256=None,
        worker_id="worker-a", lease_token="lease-token",
        lease_expires_at=datetime.now(timezone.utc),
    )

    class Store:
        def __init__(self):
            self.finish_args = None

        async def claim_next(self, **kwargs):
            return initial

        async def get_claimed(self, **kwargs):
            return {
                "payload": None, "checkpoint": None,
                "cancel_requested": True, "version": 2,
            }

        async def finish(self, **kwargs):
            self.finish_args = kwargs

    class Handler:
        async def cancel_before_start(self, *_args):
            raise AssertionError("non-object payload must be rejected before dispatch")

        async def __call__(self, *_args):
            raise AssertionError("cancelled work must never start")

    store = Store()
    worker = ParallelJobWorker(
        store, worker_id="worker-a", handler=Handler(),
        lease_seconds=30, heartbeat_seconds=5,
    )

    assert await worker.run_once() == "failed"
    assert store.finish_args["outcome"] == "failed"

@pytest.mark.asyncio
async def test_worker_does_not_acknowledge_linked_cancel_without_propagation_handler():
    initial = ParallelJob(
        id="prestart-cancel-no-handler", group_id="group", organization_id="org",
        project_id="project", status="leased", version=3, attempt=1,
        max_attempts=3, checkpoint=None, checkpoint_sha256=None,
        worker_id="worker-a", lease_token="lease-token",
        lease_expires_at=datetime.now(timezone.utc),
    )

    class Store:
        def __init__(self):
            self.finish_args = None

        async def claim_next(self, **kwargs):
            return initial

        async def get_claimed(self, **kwargs):
            return {
                "payload": {"execution_run_id": "durable-run-1"},
                "checkpoint": None, "cancel_requested": True, "version": 3,
            }

        async def finish(self, **kwargs):
            self.finish_args = kwargs

    async def handler(*_args):
        raise AssertionError("a linked cancellation must not start normal work")

    store = Store()
    worker = ParallelJobWorker(
        store, worker_id="worker-a", handler=handler,
        lease_seconds=30, heartbeat_seconds=5,
    )

    assert await worker.run_once() == "failed"
    assert store.finish_args["outcome"] == "failed"
    assert store.finish_args["expected_version"] == 3


@pytest.mark.asyncio
async def test_heartbeat_stop_event_interrupts_wait_without_extra_renewal():
    class Store:
        def __init__(self):
            self.renewals = 0

        async def heartbeat(self, **kwargs):
            self.renewals += 1

    async def unused_handler(*_args):
        raise AssertionError("heartbeat test must not invoke the job handler")

    store = Store()
    worker = ParallelJobWorker(
        store, worker_id="worker-a", handler=unused_handler,
        lease_seconds=60, heartbeat_seconds=30,
    )
    stopped = asyncio.Event()
    job = SimpleNamespace(id="job-1", organization_id="org-1")
    heartbeat_task = asyncio.create_task(worker._heartbeat(job, "lease-1", stopped))

    await asyncio.sleep(0)
    stopped.set()
    await asyncio.wait_for(heartbeat_task, timeout=1)

    assert store.renewals == 0


@pytest.mark.asyncio
async def test_heartbeat_external_cancellation_propagates_and_cleans_waiter():
    class Store:
        async def heartbeat(self, **kwargs):
            raise AssertionError("heartbeat interval has not elapsed")

    async def unused_handler(*_args):
        raise AssertionError("heartbeat test must not invoke the job handler")

    worker = ParallelJobWorker(
        Store(), worker_id="worker-a", handler=unused_handler,
        lease_seconds=60, heartbeat_seconds=30,
    )
    stopped = asyncio.Event()
    job = SimpleNamespace(id="job-1", organization_id="org-1")
    heartbeat_task = asyncio.create_task(worker._heartbeat(job, "lease-1", stopped))

    await asyncio.sleep(0)
    heartbeat_task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await heartbeat_task

    # The stop waiter is an implementation-owned child task and must not
    # survive cancellation of its parent heartbeat task.
    await asyncio.sleep(0)
    pending = [
        task for task in asyncio.all_tasks()
        if task is not asyncio.current_task() and not task.done()
    ]
    assert pending == []


@pytest.mark.asyncio
async def test_worker_finishes_tombstoned_claim_without_running_job_handler():
    initial = ParallelJob(
        id="cancel-before-start", group_id="group", organization_id="org",
        project_id="project", status="leased", version=2, attempt=1,
        max_attempts=3, checkpoint=None, checkpoint_sha256=None,
        worker_id="worker-a", lease_token="lease-token",
        lease_expires_at=datetime.now(timezone.utc),
    )

    class Store:
        def __init__(self):
            self.finish_args = None

        async def claim_next(self, **kwargs):
            return initial

        async def get_claimed(self, **kwargs):
            return {
                "payload": {"should_not_execute": True},
                "checkpoint": None, "cancel_requested": True, "version": 2,
            }

        async def finish(self, **kwargs):
            self.finish_args = kwargs

    async def handler(*_args):
        raise AssertionError("a tombstoned job payload must not execute")

    store = Store()
    worker = ParallelJobWorker(
        store, worker_id="worker-a", handler=handler,
        lease_seconds=30, heartbeat_seconds=5,
    )
    assert await worker.run_once() == "cancelled"
    assert store.finish_args["outcome"] == "cancelled"
    assert store.finish_args["expected_version"] == 2

@pytest.mark.asyncio
async def test_claim_loop_cancels_queued_parallel_jobs_after_project_tombstone():
    jobs, groups, events = Collection(), Collection(), Collection()
    projects = FakeProjects()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), projects)
    await store.create_group(
        organization_id="org", project_id="project", group_id="queued-delete",
        jobs=[{"job_id": "queued-job"},
              {"job_id": "blocked-child", "depends_on": ["queued-job"]}],
    )
    projects.status = "deleting"

    assert await store.claim_next(worker_id="replacement-worker") is None
    queued = next(row for row in jobs.rows.values() if row["job_id"] == "queued-job")
    blocked = next(row for row in jobs.rows.values() if row["job_id"] == "blocked-child")
    assert queued["status"] == "cancelled" and queued["cancel_requested"] is True
    assert blocked["status"] == "cancelled" and blocked["cancel_requested"] is True
    assert queued["worker_id"] is None
    assert sum(
        event.get("event") == "job.cancelled"
        and event.get("reason") == "project_deletion"
        for event in events.rows.values()
    ) == 2

@pytest.mark.asyncio
async def test_project_wide_parallel_drain_cancels_queue_signals_workers_and_reaps_expired_leases():
    jobs, groups, events = Collection(), Collection(), Collection()
    projects = FakeProjects()
    audit = FakeAuditStore()
    store = MongoParallelJobStore(
        jobs, groups, events, FakeClient(), projects, audit_store=audit,
    )
    await store.create_group(
        organization_id="org", project_id="project", group_id="project-drain",
        jobs=[
            {"job_id": "live-job"},
            {"job_id": "queued-job"},
            {"job_id": "blocked-child", "depends_on": ["live-job"]},
            {"job_id": "stale-job"},
            {"job_id": "missing-lease-job"},
        ],
    )
    claimed = await store.claim_next(worker_id="worker")
    assert claimed is not None and claimed.id == "live-job"
    stale = next(row for row in jobs.rows.values() if row["job_id"] == "stale-job")
    stale.update({
        "status": "leased", "worker_id": "dead-worker",
        "lease_token": "d" * 32,
        "lease_expires_at": datetime.now(timezone.utc) - timedelta(seconds=1),
    })
    missing = next(row for row in jobs.rows.values() if row["job_id"] == "missing-lease-job")
    missing.update({
        "status": "leased", "worker_id": "orphaned-worker",
        "lease_token": "m" * 32, "lease_expires_at": None,
    })
    projects.status = "deleting"

    drained = await store.cancel_project_for_deletion(
        organization_id="org", project_id="project", limit=20,
    )
    assert drained == {
        "queued_cancelled": 2, "active_signalled": 1,
        "stale_leases_cancelled": 2,
        "queued_remaining": 0, "active_remaining": 1,
    }
    live = next(row for row in jobs.rows.values() if row["job_id"] == "live-job")
    queued = next(row for row in jobs.rows.values() if row["job_id"] == "queued-job")
    blocked = next(row for row in jobs.rows.values() if row["job_id"] == "blocked-child")
    stale = next(row for row in jobs.rows.values() if row["job_id"] == "stale-job")
    missing = next(row for row in jobs.rows.values() if row["job_id"] == "missing-lease-job")
    assert live["status"] == "leased" and live["cancel_requested"] is True
    assert live["version"] == claimed.version + 1
    assert queued["status"] == "cancelled" and blocked["status"] == "cancelled"
    assert stale["status"] == "cancelled" and stale["lease_token"] is None
    assert missing["status"] == "cancelled" and missing["lease_token"] is None
    assert sum(
        event.get("event") in {"job.cancelled", "job.cancel_requested"}
        and event.get("reason") == "project_deletion"
        for event in events.rows.values()
    ) == 5
    assert len(audit.events) == 5
    assert all(event["action"] == "project.deletion.parallel_job_drain" for event in audit.events)

    # A live worker holding the pre-cancellation version can still finalize
    # exactly the cancellation version, but cannot complete the deleted work.
    finished = await store.finish(
        organization_id="org", job_id="live-job", worker_id="worker",
        lease_token=claimed.lease_token, expected_version=claimed.version,
        outcome="completed",
    )
    assert finished.status == "cancelled"
    repeated = await store.cancel_project_for_deletion(
        organization_id="org", project_id="project", limit=20,
    )
    assert repeated == {
        "queued_cancelled": 0, "active_signalled": 0,
        "stale_leases_cancelled": 0,
        "queued_remaining": 0, "active_remaining": 0,
    }
    group = next(row for row in groups.rows.values() if row["group_id"] == "project-drain")
    assert group["status"] == "cancelled"

@pytest.mark.asyncio
async def test_parallel_worker_cannot_renew_or_checkpoint_after_cancellation():
    jobs, groups, events = Collection(), Collection(), Collection()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), FakeProjects())
    await store.create_group(
        organization_id="org", project_id="project", group_id="cancel-lease",
        jobs=[{"job_id": "leased-job"}],
    )
    claimed = await store.claim_next(worker_id="worker")
    assert claimed is not None
    await store.cancel_group(
        organization_id="org", project_id="project", group_id="cancel-lease",
    )

    with pytest.raises(ParallelJobConflict, match="worker lease is missing"):
        await store.heartbeat(
            organization_id="org", job_id=claimed.id, worker_id="worker",
            lease_token=claimed.lease_token,
        )
    with pytest.raises(ParallelJobConflict, match="checkpoint version changed"):
        await store.checkpoint(
            organization_id="org", job_id=claimed.id, worker_id="worker",
            lease_token=claimed.lease_token, expected_version=claimed.version,
            checkpoint={"step": "late"},
        )

    finished = await store.finish(
        organization_id="org", job_id=claimed.id, worker_id="worker",
        lease_token=claimed.lease_token, expected_version=claimed.version,
        outcome="completed",
    )
    assert finished.status == "cancelled"