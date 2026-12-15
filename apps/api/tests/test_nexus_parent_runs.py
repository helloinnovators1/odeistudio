"""Contract tests for durable, actor-scoped NEXUS parent-agent runs."""
from datetime import datetime, timedelta, timezone

import pytest

from odei_api.services.nexus_parent_runs import (
    MongoNexusParentRunStore,
    ParentAgentRunError,
)


class FakeCollection:
    def __init__(self):
        self.rows = []

    async def create_index(self, *_args, **_kwargs):
        return None

    async def insert_one(self, row):
        if any(item["run_id"] == row["run_id"] for item in self.rows):
            raise ValueError("duplicate run id")
        self.rows.append(dict(row))

    async def find_one(self, query, projection=None):
        for row in self.rows:
            if all(row.get(key) == value for key, value in query.items()):
                return dict(row)
        return None

    async def find_one_and_update(self, query, update, **_kwargs):
        for row in self.rows:
            matched = True
            for key, value in query.items():
                if isinstance(value, dict) and "$gt" in value:
                    matched = matched and row.get(key) is not None and row[key] > value["$gt"]
                else:
                    matched = matched and row.get(key) == value
            if matched:
                row.update(update.get("$set", {}))
                return dict(row)
        return None


@pytest.fixture
def store():
    return MongoNexusParentRunStore(FakeCollection())


@pytest.mark.asyncio
async def test_parent_run_is_persisted_and_read_only_by_exact_owner_scope(store):
    await store.initialize()
    run = await store.create(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        conversation_id="conversation-1",
        actor_issuer="https://identity.example.test",
        actor_subject="auth0|owner-1", run_id="run-1",
    )
    assert run["status"] == "prepared"
    assert await store.get_for_owner(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        run_id="run-1", actor_issuer="https://identity.example.test",
        actor_subject="auth0|owner-1",
    ) is not None
    started = await store.start(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        run_id="run-1", actor_issuer="https://identity.example.test",
        actor_subject="auth0|owner-1",
    )
    assert started["status"] == "running"
    assert await store.get_for_owner(
        organization_id="org-2", project_id="project-1", task_id="task-1",
        run_id="run-1", actor_issuer="https://identity.example.test",
        actor_subject="auth0|owner-1",
    ) is None
    assert await store.get_for_owner(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        run_id="run-1", actor_issuer="https://identity.example.test",
        actor_subject="another-owner",
    ) is None


@pytest.mark.asyncio
async def test_parent_run_terminal_transition_is_monotonic_and_idempotent(store):
    run = await store.create(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        conversation_id="conversation-1",
        actor_issuer="https://identity.example.test", actor_subject="owner-1",
        run_id="run-1",
    )
    args = {
        "organization_id": "org-1", "project_id": "project-1",
        "task_id": "task-1", "run_id": run["run_id"],
        "actor_issuer": "https://identity.example.test", "actor_subject": "owner-1",
    }
    await store.start(**args)
    completed = await store.finish(**args, status="completed")
    assert completed["status"] == "completed"
    assert completed["finished_at"].tzinfo is not None
    assert completed["finished_at"].utcoffset() == timezone.utc.utcoffset(completed["finished_at"])
    assert (await store.finish(**args, status="completed"))["status"] == "completed"
    with pytest.raises(ParentAgentRunError):
        await store.finish(**args, status="failed")


@pytest.mark.asyncio
async def test_parent_run_rejects_invalid_ids_identity_and_terminal_state(store):
    with pytest.raises(ValueError):
        await store.create(
            organization_id="org-1", project_id="project-1", task_id="task-1",
            conversation_id="conversation-1",
            actor_issuer="https://identity.example.test", actor_subject="owner-1",
            run_id="run with spaces",
        )
    with pytest.raises(ValueError):
        await store.create(
            organization_id="org-1", project_id="project-1", task_id="task-1",
            conversation_id="conversation-1",
            actor_issuer="http://identity.example.test", actor_subject="owner-1",
        )
    run = await store.create(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        conversation_id="conversation-1",
        actor_issuer="https://identity.example.test", actor_subject="owner-1",
    )
    args = {
        "organization_id": "org-1", "project_id": "project-1",
        "task_id": "task-1", "run_id": run["run_id"],
        "actor_issuer": "https://identity.example.test", "actor_subject": "owner-1",
    }
    await store.start(**args)
    with pytest.raises(ValueError):
        await store.finish(**args, status="running")


@pytest.mark.asyncio
async def test_cancelling_prepared_parent_run_prevents_start(store):
    run = await store.create(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        conversation_id="conversation-1",
        actor_issuer="https://identity.example.test", actor_subject="owner-1",
        run_id="run-1",
    )
    args = {
        "organization_id": "org-1", "project_id": "project-1",
        "task_id": "task-1", "run_id": run["run_id"],
        "actor_issuer": "https://identity.example.test", "actor_subject": "owner-1",
    }
    cancelled = await store.cancel(**args)
    assert cancelled["status"] == "cancelled"
    with pytest.raises(ParentAgentRunError):
        await store.start(**args)
