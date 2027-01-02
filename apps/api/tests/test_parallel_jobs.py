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
        self.server_now = datetime.now(timezone.utc)

    def _value(self, expression, row):
        if expression == "$$NOW":
            return self.server_now
        if isinstance(expression, str) and expression.startswith("$"):
            return row.get(expression[1:])
        if isinstance(expression, dict) and "$add" in expression:
            values = [self._value(value, row) for value in expression["$add"]]
            if isinstance(values[0], datetime):
                return values[0] + timedelta(milliseconds=values[1])
            return sum(values)
        return expression

    def _matches_expression(self, expression, row):
        operator, operands = next(iter(expression.items()))
        left, right = (self._value(value, row) for value in operands)
        if operator == "$gt":
            return left > right
        if operator == "$lte":
            return left <= right
        raise AssertionError(f"unsupported fake MongoDB expression: {operator}")

    def _apply_update(self, row, update):
        if isinstance(update, list):
            for stage in update:
                if "$set" in stage:
                    for key, value in stage["$set"].items():
                        row[key] = self._value(value, row)
                if "$unset" in stage:
                    fields = stage["$unset"]
                    for key in ([fields] if isinstance(fields, str) else fields):
                        row.pop(key, None)
            return
        row.update(update.get("$set", {}))
        for key, amount in update.get("$inc", {}).items():
            row[key] = row.get(key, 0) + amount
        for key in update.get("$unset", {}):
            row.pop(key, None)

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
            if key == "$expr":
                rows = [row for row in rows if self._matches_expression(value, row)]
            elif isinstance(value, dict) and "$lte" in value:
                rows = [r for r in rows if r.get(key) and r[key] <= value["$lte"]]
            elif isinstance(value, dict) and "$in" in value:
                rows = [r for r in rows if r.get(key) in value["$in"]]
            elif isinstance(value, dict) and "$gt" in value:
                rows = [r for r in rows if r.get(key) and r[key] > value["$gt"]]
            elif value is not None and not isinstance(value, dict):
                rows = [r for r in rows if (value in r.get(key, []) if isinstance(r.get(key), list) else r.get(key) == value)]
        return Cursor(rows)
    async def find_one(self, query, **_kwargs):
        rows = await self.find(query).to_list(100)
        return rows[0] if rows else None
    async def find_one_and_update(self, query, update, return_document=None, **_kwargs):
        row = await self.find_one(query)
        if row is None:
            return None
        self._apply_update(row, update)
        return row
    async def update_one(self, query, update, **_kwargs):
        row = await self.find_one(query)
        if row is None:
            return Result(0)
        self._apply_update(row, update)
        return Result()
    async def update_many(self, query, update, **_kwargs):
        rows = await self.find(query).to_list(1000)
        for row in rows:
            self._apply_update(row, update)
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
@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf"), 2**80])
def test_checkpoint_rejects_nonfinite_and_out_of_range_numbers(value):
    from odei_api.services.parallel_jobs import _checkpoint

    with pytest.raises(ValueError, match="non-finite|integer"):
        _checkpoint({"value": value})


@pytest.mark.asyncio
@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
async def test_parallel_job_payload_rejects_nonfinite_numbers(value):
    store = MongoParallelJobStore(
        Collection(), Collection(), Collection(), FakeClient(), FakeProjects()
    )
    with pytest.raises(ValueError, match="finite canonical JSON"):
        await store.create_group(
            organization_id="org", project_id="project", group_id="nonfinite-payload",
            jobs=[{"job_id": "job", "payload": {"value": value}}],
        )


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
    assert second is None
    child = await store.get(
        organization_id="org", project_id="project", job_id="child",
    )
    assert child is not None and child.status == "cancelled"



@pytest.mark.asyncio
@pytest.mark.parametrize("operation", ["checkpoint", "finish", "heartbeat", "retry"])
async def test_lease_expiry_between_read_and_write_fences_mutation(operation):
    jobs, groups, events = Collection(), Collection(), Collection()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), FakeProjects())
    await store.create_group(
        organization_id="org", project_id="project", group_id=f"expiry-race-{operation}",
        jobs=[{"job_id": f"job-{operation}"}],
    )
    claimed = await store.claim_next(worker_id="worker-a")
    row = next(row for row in jobs.rows.values() if row["job_id"] == claimed.id)

    def expire_lease():
        row["lease_expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)

    with pytest.raises(ParallelJobConflict, match="expired|changed|missing"):
        if operation == "heartbeat":
            original_update = jobs.update_one
            async def expire_before_update(query, update, **kwargs):
                expire_lease()
                return await original_update(query, update, **kwargs)
            jobs.update_one = expire_before_update
            await store.heartbeat(organization_id="org", job_id=claimed.id, worker_id="worker-a", lease_token=claimed.lease_token)
        else:
            original_update = jobs.find_one_and_update
            async def expire_before_atomic_update(query, update, **kwargs):
                expire_lease()
                return await original_update(query, update, **kwargs)
            jobs.find_one_and_update = expire_before_atomic_update
            if operation == "checkpoint":
                await store.checkpoint(organization_id="org", job_id=claimed.id, worker_id="worker-a", lease_token=claimed.lease_token, expected_version=claimed.version, checkpoint={"step": 1})
            elif operation == "retry":
                await store.retry(organization_id="org", job_id=claimed.id, worker_id="worker-a", lease_token=claimed.lease_token, expected_version=claimed.version)
            else:
                await store.finish(organization_id="org", job_id=claimed.id, worker_id="worker-a", lease_token=claimed.lease_token, expected_version=claimed.version, outcome="completed")
    assert row["status"] == "leased"
    assert row["version"] == claimed.version
    assert row.get("checkpoint") is None
    assert not any(event.get("event") in {"job.checkpointed", "job.completed", "job.retry_scheduled"} for event in events.rows.values())


@pytest.mark.asyncio
async def test_expired_worker_cannot_read_cancellation_state_before_reclaim():
    jobs, groups, events = Collection(), Collection(), Collection()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), FakeProjects())
    await store.create_group(
        organization_id="org", project_id="project", group_id="expired-cancel",
        jobs=[{"job_id": "expired-job"}],
    )
    claimed = await store.claim_next(worker_id="worker-a")
    row = next(row for row in jobs.rows.values() if row["job_id"] == claimed.id)
    row["lease_expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)

    with pytest.raises(ParallelJobConflict, match="expired"):
        await store.cancellation_requested(
            organization_id="org", job_id=claimed.id, worker_id="worker-a",
            lease_token=claimed.lease_token,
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


@pytest.mark.parametrize("lease_seconds", [True, 4, 601, 5.5, "30", None])
@pytest.mark.asyncio
async def test_parallel_job_claim_rejects_non_integer_or_out_of_range_lease(lease_seconds):
    store = MongoParallelJobStore(None, None, None)
    with pytest.raises(ValueError, match="integer between 5 and 600"):
        await store.claim_next(worker_id="worker-a", lease_seconds=lease_seconds)


@pytest.mark.parametrize("lease_seconds", [True, 4, 601, 5.5, "30", None])
@pytest.mark.asyncio
async def test_parallel_job_heartbeat_rejects_non_integer_or_out_of_range_lease(
    lease_seconds,
):
    store = MongoParallelJobStore(None, None, None)
    with pytest.raises(ValueError, match="integer between 5 and 600"):
        await store.heartbeat(
            organization_id="org-a",
            job_id="job-a",
            worker_id="worker-a",
            lease_token="a" * 32,
            lease_seconds=lease_seconds,
        )


def _install_parallel_worker_clock_skew(monkeypatch, *, days):
    from odei_api.services import parallel_jobs

    class SkewedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return super().now(tz) + timedelta(days=days)

    monkeypatch.setattr(parallel_jobs, "datetime", SkewedDateTime)


@pytest.mark.asyncio
async def test_parallel_job_lease_uses_mongodb_clock_when_worker_clock_is_ahead(monkeypatch):
    _install_parallel_worker_clock_skew(monkeypatch, days=2)
    jobs, groups, events = Collection(), Collection(), Collection()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), FakeProjects())
    await store.create_group(
        organization_id="org", project_id="project", group_id="clock-ahead",
        jobs=[{"job_id": "clock-ahead-job"}],
    )

    claimed = await store.claim_next(worker_id="worker-a", lease_seconds=60)
    assert claimed is not None
    assert claimed.lease_expires_at == jobs.server_now + timedelta(seconds=60)
    assert await store.get_claimed(
        organization_id="org", project_id="project", job_id=claimed.id,
        worker_id="worker-a", lease_token=claimed.lease_token,
    ) is not None

    await store.heartbeat(
        organization_id="org", job_id=claimed.id, worker_id="worker-a",
        lease_token=claimed.lease_token, lease_seconds=90,
    )
    row = next(row for row in jobs.rows.values() if row["job_id"] == claimed.id)
    assert row["lease_expires_at"] == jobs.server_now + timedelta(seconds=90)


@pytest.mark.asyncio
async def test_parallel_job_expiry_uses_mongodb_clock_when_worker_clock_is_behind(monkeypatch):
    _install_parallel_worker_clock_skew(monkeypatch, days=-2)
    jobs, groups, events = Collection(), Collection(), Collection()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), FakeProjects())
    await store.create_group(
        organization_id="org", project_id="project", group_id="clock-behind",
        jobs=[{"job_id": "clock-behind-job"}],
    )
    claimed = await store.claim_next(worker_id="worker-a")
    assert claimed is not None
    row = next(row for row in jobs.rows.values() if row["job_id"] == claimed.id)
    row["lease_expires_at"] = jobs.server_now - timedelta(seconds=1)

    assert await store.get_claimed(
        organization_id="org", project_id="project", job_id=claimed.id,
        worker_id="worker-a", lease_token=claimed.lease_token,
    ) is None
    with pytest.raises(ParallelJobConflict, match="expired|missing"):
        await store.cancellation_requested(
            organization_id="org", job_id=claimed.id, worker_id="worker-a",
            lease_token=claimed.lease_token,
        )
    with pytest.raises(ParallelJobConflict):
        await store.heartbeat(
            organization_id="org", job_id=claimed.id, worker_id="worker-a",
            lease_token=claimed.lease_token,
        )
    with pytest.raises(ParallelJobConflict):
        await store.checkpoint(
            organization_id="org", job_id=claimed.id, worker_id="worker-a",
            lease_token=claimed.lease_token, expected_version=claimed.version,
            checkpoint={"step": 1},
        )
    with pytest.raises(ParallelJobConflict):
        await store.retry(
            organization_id="org", job_id=claimed.id, worker_id="worker-a",
            lease_token=claimed.lease_token, expected_version=claimed.version,
        )
    with pytest.raises(ParallelJobConflict):
        await store.finish(
            organization_id="org", job_id=claimed.id, worker_id="worker-a",
            lease_token=claimed.lease_token, expected_version=claimed.version,
            outcome="completed",
        )


@pytest.mark.asyncio
async def test_expired_final_attempt_cascades_to_blocked_descendants():
    jobs, groups, events = Collection(), Collection(), Collection()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), FakeProjects())
    await store.create_group(
        organization_id="org", project_id="project", group_id="expired-dependency",
        jobs=[
            {"job_id": "root"},
            {"job_id": "child", "depends_on": ["root"]},
            {"job_id": "grandchild", "depends_on": ["child"]},
        ],
    )
    claimed = await store.claim_next(worker_id="worker")
    assert claimed is not None and claimed.id == "root"
    root = next(row for row in jobs.rows.values() if row["job_id"] == "root")
    root["attempt"] = root["max_attempts"]
    root["lease_expires_at"] = jobs.server_now - timedelta(seconds=1)

    assert await store.claim_next(worker_id="replacement-worker") is None

    assert (await store.get(organization_id="org", project_id="project", job_id="root")).status == "failed"
    assert (await store.get(organization_id="org", project_id="project", job_id="child")).status == "cancelled"
    assert (await store.get(organization_id="org", project_id="project", job_id="grandchild")).status == "cancelled"
    terminal_events = [
        event for event in events.events
        if event.get("job_id") in {"root", "child", "grandchild"}
    ]
    assert {event["event"] for event in terminal_events if event["job_id"] == "root"} == {"job.queued", "job.leased", "job.failed"}
    assert {
        (event["job_id"], event["event"], event.get("reason"))
        for event in terminal_events
        if event["job_id"] in {"child", "grandchild"} and event["event"] == "job.cancelled"
    } == {
        ("child", "job.cancelled", "dependency_terminal"),
        ("grandchild", "job.cancelled", "dependency_terminal"),
    }


@pytest.mark.asyncio
async def test_failed_dependency_cascades_cancellation_and_group_summary():
    jobs, groups, events = Collection(), Collection(), Collection()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), FakeProjects())
    await store.create_group(
        organization_id="org", project_id="project", group_id="dependency-failure",
        jobs=[
            {"job_id": "root"},
            {"job_id": "child", "depends_on": ["root"]},
            {"job_id": "grandchild", "depends_on": ["child"]},
        ],
    )
    claimed = await store.claim_next(worker_id="worker")
    assert claimed.id == "root"
    await store.finish(
        organization_id="org", job_id="root", worker_id="worker",
        lease_token=claimed.lease_token, expected_version=claimed.version,
        outcome="failed",
    )

    child = await store.get(organization_id="org", project_id="project", job_id="child")
    grandchild = await store.get(organization_id="org", project_id="project", job_id="grandchild")
    assert child.status == "cancelled"
    assert grandchild.status == "cancelled"
    summary = await store.get_group(
        organization_id="org", project_id="project", group_id="dependency-failure",
    )
    assert summary == {
        "group_id": "dependency-failure", "status": "partially_completed",
        "job_count": 3, "completed_count": 0, "failed_count": 1,
        "cancelled_count": 2, "queued_count": 0, "blocked_count": 0,
        "leased_count": 0, "active_count": 0,
    }
    cancelled_events = [event for event in events.events if event.get("event") == "job.cancelled"]
    assert {event["job_id"] for event in cancelled_events} == {"child", "grandchild"}


@pytest.mark.asyncio
async def test_group_summary_reports_completed_after_all_dependencies_finish():
    jobs, groups, events = Collection(), Collection(), Collection()
    store = MongoParallelJobStore(jobs, groups, events, FakeClient(), FakeProjects())
    await store.create_group(
        organization_id="org", project_id="project", group_id="all-complete",
        jobs=[{"job_id": "first"}, {"job_id": "second", "depends_on": ["first"]}],
    )
    first = await store.claim_next(worker_id="worker-a")
    await store.finish(
        organization_id="org", job_id="first", worker_id="worker-a",
        lease_token=first.lease_token, expected_version=first.version,
        outcome="completed",
    )
    second = await store.claim_next(worker_id="worker-b")
    await store.finish(
        organization_id="org", job_id="second", worker_id="worker-b",
        lease_token=second.lease_token, expected_version=second.version,
        outcome="completed",
    )
    summary = await store.get_group(
        organization_id="org", project_id="project", group_id="all-complete",
    )
    assert summary["status"] == "completed"
    assert summary["completed_count"] == 2
    assert summary["active_count"] == 0
