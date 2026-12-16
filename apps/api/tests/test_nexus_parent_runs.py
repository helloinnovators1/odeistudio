"""Contract tests for durable, actor-scoped NEXUS parent-agent runs."""
from datetime import timedelta, timezone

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

    async def find_one(self, query, projection=None, sort=None):
        rows = []
        for row in self.rows:
            matched = True
            for key, value in query.items():
                if isinstance(value, dict) and "$gt" in value:
                    matched = matched and row.get(key) is not None and row[key] > value["$gt"]
                elif isinstance(value, dict) and "$lte" in value:
                    matched = matched and row.get(key) is not None and row[key] <= value["$lte"]
                elif isinstance(value, dict) and "$exists" in value:
                    matched = matched and ((key in row) is value["$exists"])
                else:
                    matched = matched and row.get(key) == value
            if matched:
                rows.append(row)
        if sort:
            for key, direction in reversed(sort):
                rows.sort(key=lambda item: item.get(key), reverse=direction < 0)
        return dict(rows[0]) if rows else None

    async def find_one_and_update(self, query, update, **_kwargs):
        for row in self.rows:
            matched = True
            for key, value in query.items():
                if isinstance(value, dict) and "$gt" in value:
                    matched = matched and row.get(key) is not None and row[key] > value["$gt"]
                elif isinstance(value, dict) and "$lte" in value:
                    matched = matched and row.get(key) is not None and row[key] <= value["$lte"]
                elif isinstance(value, dict) and "$exists" in value:
                    matched = matched and ((key in row) is value["$exists"])
                else:
                    matched = matched and row.get(key) == value
            if matched:
                row.update(update.get("$set", {}))
                for key in update.get("$unset", {}):
                    row.pop(key, None)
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
    assert "expires_at" not in started
    recovered_running = await store.find_latest_recoverable_for_owner(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        conversation_id="conversation-1", actor_issuer="https://identity.example.test",
        actor_subject="auth0|owner-1",
    )
    assert recovered_running is not None and recovered_running["run_id"] == "run-1"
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
    started = await store.start(**args)
    generation = started["lease_generation"]
    completed = await store.finish(**args, status="completed", lease_generation=generation)
    assert completed["status"] == "completed"
    assert completed["expires_at"] > completed["finished_at"]
    recovered_terminal = await store.find_latest_recoverable_for_owner(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        conversation_id="conversation-1", actor_issuer="https://identity.example.test",
        actor_subject="owner-1",
    )
    assert recovered_terminal is not None and recovered_terminal["status"] == "completed"
    assert completed["finished_at"].tzinfo is not None
    assert completed["finished_at"].utcoffset() == timezone.utc.utcoffset(completed["finished_at"])
    assert (await store.finish(**args, status="completed", lease_generation=generation))["status"] == "completed"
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
    started = await store.start(**args)
    with pytest.raises(ValueError):
        await store.finish(**args, status="running", lease_generation=started["lease_generation"])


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
        "actor_issuer":"https://identity.example.test", "actor_subject":"owner-1",
    }
    cancelled = await store.cancel(**args)
    assert cancelled["status"] == "cancelled"
    with pytest.raises(ParentAgentRunError):
        await store.start(**args)


@pytest.mark.asyncio
async def test_latest_prepared_run_recovers_only_for_exact_owner_task_and_conversation(store):
    common = {
        "organization_id": "org-1", "project_id": "project-1", "task_id": "task-1",
        "conversation_id": "conversation-1", "actor_issuer": "https://identity.example.test",
        "actor_subject": "owner-1",
    }
    first = await store.create(**common, run_id="run-first")
    store._collection.rows[0]["created_at"] -= timedelta(seconds=1)
    second = await store.create(**common, run_id="run-second")
    recovered = await store.find_latest_prepared_for_owner(**common)
    assert recovered is not None
    assert recovered["run_id"] == second["run_id"]
    assert await store.find_latest_prepared_for_owner(
        **{**common, "actor_subject": "other-owner"},
    ) is None
    assert await store.find_latest_prepared_for_owner(
        **{**common, "conversation_id": "another-conversation"},
    ) is None
    await store.cancel(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        run_id=second["run_id"], actor_issuer=common["actor_issuer"],
        actor_subject=common["actor_subject"],
    )
    recovered_after_cancel = await store.find_latest_prepared_for_owner(**common)
    assert recovered_after_cancel is not None
    assert recovered_after_cancel["run_id"] == first["run_id"]


@pytest.mark.asyncio
async def test_parent_run_lease_heartbeat_and_expired_lease_reconciliation(store):
    run = await store.create(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        conversation_id="conversation-1",
        actor_issuer="https://identity.example.test", actor_subject="owner-1",
        run_id="lease-run",
    )
    args = {
        "organization_id": "org-1", "project_id": "project-1",
        "task_id": "task-1", "run_id": run["run_id"],
        "actor_issuer": "https://identity.example.test", "actor_subject": "owner-1",
    }
    started = await store.start(**args)
    generation = started["lease_generation"]
    assert generation == 1
    assert started["lease_expires_at"] > started["started_at"]

    renewed = await store.heartbeat(**args, lease_generation=generation)
    assert renewed["lease_expires_at"] >= started["lease_expires_at"]

    store._collection.rows[0]["lease_expires_at"] -= timedelta(minutes=20)
    with pytest.raises(ParentAgentRunError):
        await store.finish(**args, status="completed", lease_generation=generation)
    assert store._collection.rows[0]["status"] == "running"
    interrupted = await store.reconcile_expired_lease(**args)
    assert interrupted is not None
    assert interrupted["status"] == "interrupted"
    assert "lease_expires_at" not in interrupted
    assert interrupted["expires_at"] > interrupted["finished_at"]

    with pytest.raises(ParentAgentRunError):
        await store.heartbeat(**args, lease_generation=generation)
    with pytest.raises(ParentAgentRunError):
        await store.finish(**args, status="completed", lease_generation=generation)
    assert await store.reconcile_expired_lease(**args) is None


@pytest.mark.asyncio
async def test_parent_run_reconciles_legacy_running_record_after_lease_window(store):
    run = await store.create(
        organization_id="org-1", project_id="project-1", task_id="task-1",
        conversation_id="conversation-1",
        actor_issuer="https://identity.example.test", actor_subject="owner-1",
        run_id="legacy-run",
    )
    args = {
        "organization_id": "org-1", "project_id": "project-1",
        "task_id": "task-1", "run_id": run["run_id"],
        "actor_issuer": "https://identity.example.test", "actor_subject": "owner-1",
    }
    await store.start(**args)
    legacy = store._collection.rows[0]
    legacy.pop("lease_expires_at")
    legacy.pop("lease_generation")
    legacy["started_at"] -= timedelta(minutes=20)

    interrupted = await store.reconcile_expired_lease(**args)
    assert interrupted is not None
    assert interrupted["status"] == "interrupted"
    assert interrupted["expires_at"] > interrupted["finished_at"]
