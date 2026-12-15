"""Contract tests for isolated parent-run MCP grants."""
from datetime import datetime, timedelta, timezone

import pytest

from odei_api.services.nexus_parent_mcp_grants import (
    MongoParentRunMcpGrantStore,
    ParentMcpGrantError,
)


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows

    def limit(self, count):
        self.rows = self.rows[:count]
        return self

    async def to_list(self, length=None):
        return [dict(row) for row in self.rows[:length]]


class FakeCollection:
    def __init__(self):
        self.rows = []

    async def create_index(self, *_args, **_kwargs):
        return None

    async def insert_one(self, row, session=None):
        self.rows.append(dict(row))

    async def find_one(self, query, projection=None):
        for row in self.rows:
            matched = True
            for key, expected in query.items():
                if isinstance(expected, dict) and "$gt" in expected:
                    matched = matched and row.get(key) is not None and row[key] > expected["$gt"]
                elif key == "$expr":
                    matched = matched and row.get("calls_used", 0) < row.get("max_calls", 0)
                else:
                    matched = matched and row.get(key) == expected
            if matched:
                return {"_id": row["grant_id"]}
        return None

    def find(self, query, projection=None):
        rows = []
        for row in self.rows:
            matched = True
            for key, expected in query.items():
                if isinstance(expected, dict) and "$gt" in expected:
                    matched = matched and row.get(key) is not None and row[key] > expected["$gt"]
                elif key == "$expr":
                    matched = matched and row.get("calls_used", 0) < row.get("max_calls", 0)
                else:
                    matched = matched and row.get(key) == expected
            if matched:
                rows.append(row)
        if projection:
            rows = [{key: value for key, value in row.items() if key != "_id" and projection.get(key, 0)} for row in rows]
        return FakeCursor(rows)

    async def update_many(self, query, update, **_kwargs):
        modified = 0
        for row in self.rows:
            if all(row.get(key) == value for key, value in query.items()):
                row.update(update.get("$set", {}))
                modified += 1
        return type("UpdateResult", (), {"modified_count": modified})()

    async def find_one_and_update(self, query, update, **_kwargs):
        for row in self.rows:
            matched = True
            for key, expected in query.items():
                if isinstance(expected, dict) and "$gt" in expected:
                    matched = matched and row.get(key) is not None and row[key] > expected["$gt"]
                elif key == "$expr":
                    matched = matched and row.get("calls_used", 0) < row.get("max_calls", 0)
                else:
                    matched = matched and row.get(key) == expected
            if matched:
                row.update(update.get("$set", {}))
                for key, amount in update.get("$inc", {}).items():
                    row[key] = row.get(key, 0) + amount
                return dict(row)
        return None


@pytest.fixture
def store():
    return MongoParentRunMcpGrantStore(FakeCollection())


async def create_grant(store, *, run_id="run-1", schema="a" * 64, max_calls=2):
    return await store.grant(
        organization_id="org-1", project_id="project-1",
        parent_task_id="task-1", parent_run_id=run_id,
        actor_issuer="https://identity.example.test", actor_subject="owner|one",
        server_id="docs", tool_name="search_docs", schema_sha256=schema,
        granted_by_issuer="https://identity.example.test", granted_by_subject="owner|one",
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        max_calls=max_calls,
    )


def binding(*, run_id="run-1", schema="a" * 64):
    return {
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": "task-1", "parent_run_id": run_id,
        "actor_issuer": "https://identity.example.test", "actor_subject": "owner|one",
        "server_id": "docs", "tool_name": "search_docs", "schema_sha256": schema,
    }


@pytest.mark.asyncio
async def test_parent_run_grant_binds_exact_tenant_actor_run_tool_and_schema(store):
    await store.initialize()
    await create_grant(store)
    assert await store.authorize(**binding()) is True
    for changed in (
        {"organization_id": "org-2"}, {"project_id": "project-2"},
        {"parent_task_id": "task-2"}, {"parent_run_id": "run-2"},
        {"actor_subject": "other-owner"}, {"tool_name": "write_docs"},
        {"schema_sha256": "b" * 64},
    ):
        assert await store.authorize(**{**binding(), **changed}) is False


@pytest.mark.asyncio
async def test_parent_run_grant_quota_is_atomic_and_expires(store):
    await create_grant(store, max_calls=2)
    scope = binding()
    assert await store.consume(**scope) is True
    assert await store.consume(**scope) is True
    assert await store.consume(**scope) is False
    assert await store.authorize(**scope) is False
    store._collection.rows[0]["expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
    assert await store.consume(**scope) is False


@pytest.mark.asyncio
async def test_parent_run_revoke_blocks_only_the_selected_run(store):
    first = await create_grant(store, run_id="run-1")
    await create_grant(store, run_id="run-2")
    await store.revoke(
        organization_id="org-1", project_id="project-1", parent_task_id="task-1",
        parent_run_id="run-1", grant_id=first["grant_id"],
        revoked_by_issuer="https://identity.example.test",
        revoked_by_subject="owner|one",
    )
    assert await store.authorize(**binding(run_id="run-1")) is False
    assert await store.authorize(**binding(run_id="run-2")) is True
    with pytest.raises(ParentMcpGrantError):
        await store.revoke(
            organization_id="org-1", project_id="project-1", parent_task_id="task-1",
            parent_run_id="run-1", grant_id=first["grant_id"],
            revoked_by_issuer="https://identity.example.test",
            revoked_by_subject="owner|one",
        )


@pytest.mark.asyncio
async def test_parent_run_owner_regrant_refreshes_schema_and_quota(store):
    first = await create_grant(store, max_calls=1)
    assert await store.consume(**binding()) is True
    renewed = await create_grant(store, schema="b" * 64, max_calls=3)
    assert renewed["grant_id"] == first["grant_id"]
    assert renewed["schema_sha256"] == "b" * 64
    assert renewed["calls_used"] == 0
    assert await store.authorize(**binding()) is False
    assert await store.authorize(**binding(schema="b" * 64)) is True


@pytest.mark.asyncio
async def test_parent_run_grant_rejects_invalid_ids_identity_digest_and_expiry(store):
    with pytest.raises(ValueError):
        await create_grant(store, run_id="bad run id")
    with pytest.raises(ValueError):
        await store.grant(
            organization_id="org-1", project_id="project-1",
            parent_task_id="task-1", parent_run_id="run-1",
            actor_issuer="http://identity.example.test", actor_subject="owner",
            server_id="docs", tool_name="search_docs", schema_sha256="a" * 64,
            granted_by_issuer="https://identity.example.test", granted_by_subject="owner",
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        )
    with pytest.raises(ValueError):
        await store.grant(
            organization_id="org-1", project_id="project-1",
            parent_task_id="task-1", parent_run_id="run-1",
            actor_issuer="https://identity.example.test", actor_subject="owner",
            server_id="docs", tool_name="search_docs", schema_sha256="bad",
            granted_by_issuer="https://identity.example.test", granted_by_subject="owner",
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        )
    with pytest.raises(ValueError):
        await store.grant(
            organization_id="org-1", project_id="project-1",
            parent_task_id="task-1", parent_run_id="run-1",
            actor_issuer="https://identity.example.test", actor_subject="owner",
            server_id="docs", tool_name="search_docs", schema_sha256="a" * 64,
            granted_by_issuer="https://identity.example.test", granted_by_subject="owner",
            expires_at=datetime.now(timezone.utc) - timedelta(seconds=1),
        )


@pytest.mark.asyncio
async def test_discarding_parent_run_revokes_all_its_active_grants(store):
    first = await create_grant(store, run_id="run-1")
    second = await create_grant(store, run_id="run-2")
    revoked = await store.revoke_all_for_run(
        organization_id="org-1", project_id="project-1",
        parent_task_id="task-1", parent_run_id="run-1",
        revoked_by_issuer="https://identity.example.test",
        revoked_by_subject="owner|one",
    )
    assert revoked == 1
    assert await store.authorize(**binding(run_id="run-1")) is False
    assert await store.authorize(**binding(run_id="run-2")) is True
    assert first["grant_id"] != second["grant_id"]

@pytest.mark.asyncio
async def test_active_grant_recovery_excludes_expired_exhausted_and_revoked_grants(store):
    active = await create_grant(store, run_id="run-1", max_calls=2)
    await create_grant(store, run_id="run-2", max_calls=1)
    await store.consume(**binding(run_id="run-2"))
    await create_grant(store, run_id="run-3")
    store._collection.rows[-1]["expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
    revoked = await create_grant(store, run_id="run-4")
    await store.revoke(
        organization_id="org-1", project_id="project-1", parent_task_id="task-1",
        parent_run_id="run-4", grant_id=revoked["grant_id"],
        revoked_by_issuer="https://identity.example.test",
        revoked_by_subject="owner|one",
    )
    recovered = await store.list_active_for_run(
        organization_id="org-1", project_id="project-1",
        parent_task_id="task-1", parent_run_id="run-1",
        actor_issuer="https://identity.example.test", actor_subject="owner|one",
    )
    assert [item["grant_id"] for item in recovered] == [active["grant_id"]]
    assert recovered[0]["schema_sha256"] == "a" * 64
    assert await store.list_active_for_run(
        organization_id="org-1", project_id="project-1",
        parent_task_id="task-1", parent_run_id="run-1",
        actor_issuer="https://identity.example.test", actor_subject="different-owner",
    ) == []

