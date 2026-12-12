from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from odei_api.services.execution_runs import MongoExecutionRunStore
from odei_api.services.parallel_jobs import MongoParallelJobStore


class FakeSession:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return False

    async def start_transaction(self):
        return self


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows

    def sort(self, *_args):
        return self

    def limit(self, count):
        self.rows = self.rows[:count]
        return self

    async def to_list(self, length):
        return self.rows[:length]


def _collection(rows=None, counts=None, deleted=1):
    collection = MagicMock()
    collection.find = MagicMock(return_value=FakeCursor(rows or []))
    collection.count_documents = AsyncMock(side_effect=counts or [0])
    collection.delete_many = AsyncMock(
        return_value=SimpleNamespace(deleted_count=deleted)
    )
    return collection


def _project_state():
    projects = MagicMock()
    projects.find_one = AsyncMock(return_value={"status": "deleting"})
    projects.update_one = AsyncMock(return_value=SimpleNamespace(matched_count=1))
    return projects


@pytest.mark.asyncio
async def test_execution_run_cleanup_deletes_events_before_terminal_runs():
    runs = _collection(
        rows=[{"_id": "run-1"}],
        counts=[0, 0],
    )
    events = _collection(
        rows=[{"event_id": "event-1"}],
        counts=[0],
    )
    client = SimpleNamespace(start_session=lambda: FakeSession())
    audit = MagicMock()
    audit.append = AsyncMock()
    store = MongoExecutionRunStore(
        runs, events, client, audit_store=audit, projects=_project_state(),
    )

    result = await store.delete_project_for_deletion(
        organization_id="org", project_id="project", limit=1,
    )

    assert result == {
        "deleted_events": 1, "events_remaining": 0,
        "deleted_runs": 1, "runs_remaining": 0,
        "active_runs": 0, "complete": True,
    }
    events.delete_many.assert_awaited_once()
    runs.delete_many.assert_awaited_once()
    audit.append.assert_awaited_once()


@pytest.mark.asyncio
async def test_parallel_job_cleanup_deletes_events_jobs_then_groups():
    jobs = _collection(
        rows=[{"_id": "job-1"}],
        counts=[0, 0, 0],
    )
    events = _collection(
        rows=[{"_id": "event-1"}],
        counts=[0],
    )
    groups = _collection(
        rows=[{"_id": "group-1"}],
        counts=[0],
    )
    client = SimpleNamespace(start_session=lambda: FakeSession())
    audit = MagicMock()
    audit.append = AsyncMock()
    store = MongoParallelJobStore(
        jobs, groups, events, client, _project_state(), audit,
    )

    result = await store.delete_project_for_deletion(
        organization_id="org", project_id="project", limit=1,
    )

    assert result == {
        "deleted_events": 1, "events_remaining": 0,
        "deleted_jobs": 1, "jobs_remaining": 0,
        "deleted_groups": 1, "groups_remaining": 0,
        "active_jobs": 0, "complete": True,
    }
    events.delete_many.assert_awaited_once()
    jobs.delete_many.assert_awaited_once()
    groups.delete_many.assert_awaited_once()
    audit.append.assert_awaited_once()


@pytest.mark.asyncio
async def test_parallel_job_cleanup_blocks_while_jobs_are_not_terminal():
    jobs = _collection(counts=[2, 2, 1])
    events = _collection(counts=[3])
    groups = _collection(counts=[1])
    client = SimpleNamespace(start_session=lambda: FakeSession())
    audit = MagicMock()
    audit.append = AsyncMock()
    store = MongoParallelJobStore(
        jobs, groups, events, client, _project_state(), audit,
    )

    result = await store.delete_project_for_deletion(
        organization_id="org", project_id="project", limit=10,
    )

    assert result["active_jobs"] == 2
    assert result["deleted_events"] == 0
    assert result["deleted_jobs"] == 0
    assert result["deleted_groups"] == 0
    assert result["complete"] is False
    events.delete_many.assert_not_awaited()
    jobs.delete_many.assert_not_awaited()
    groups.delete_many.assert_not_awaited()
