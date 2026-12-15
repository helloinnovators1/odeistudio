"""Contract tests for tenant- and child-scoped MCP grants."""
from datetime import datetime, timedelta, timezone

import pytest

from odei_api.services.mcp_grants import McpGrantError, MongoMcpGrantStore


class FakeCollection:
    def __init__(self):
        self.rows = []

    async def create_index(self, *args, **kwargs):
        return None

    async def insert_one(self, row, session=None):
        self.rows.append(dict(row))

    async def find_one(self, query, projection=None):
        for row in self.rows:
            matched = True
            for key, expected in query.items():
                actual = row.get(key)
                if isinstance(expected, dict) and "$gt" in expected:
                    matched = matched and actual is not None and actual > expected["$gt"]
                elif key == "$expr":
                    matched = matched and row.get("calls_used", 0) < row.get("max_calls", 0)
                else:
                    matched = matched and actual == expected
            if matched:
                return {"_id": row["grant_id"]}
        return None

    async def find_one_and_update(self, query, update, **kwargs):
        for row in self.rows:
            matched = True
            for key, expected in query.items():
                if key == "$expr":
                    matched = matched and row.get("calls_used", 0) < row.get("max_calls", 0)
                elif isinstance(expected, dict) and "$gt" in expected:
                    matched = matched and row.get(key) is not None and row[key] > expected["$gt"]
                else:
                    matched = matched and row.get(key) == expected
            if matched:
                if "$set" in update:
                    row.update(update["$set"])
                if "$inc" in update:
                    for key, amount in update["$inc"].items():
                        row[key] = row.get(key, 0) + amount
                return dict(row)
        return None


@pytest.fixture
def store():
    return MongoMcpGrantStore(FakeCollection())


async def make_grant(store, *, expires_at=None, max_calls=100):
    return await store.grant(
        organization_id="org-1", project_id="project-1", parent_task_id="task-1",
        child_id="child-1", actor_issuer="https://identity.example.test",
        actor_subject="nexus-specialist:child-1", server_id="docs",
        tool_name="search_docs", schema_sha256="a" * 64,
        granted_by_issuer="https://identity.example.test",
        granted_by_subject="owner-1",
        expires_at=expires_at or datetime.now(timezone.utc) + timedelta(hours=1),
        max_calls=max_calls,
    )


@pytest.mark.asyncio
async def test_grant_authorizes_only_exact_tenant_actor_tool_and_schema(store):
    await store.initialize()
    await make_grant(store)
    binding = {
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": "task-1", "child_id": "child-1",
        "actor_issuer": "https://identity.example.test",
        "actor_subject": "nexus-specialist:child-1", "server_id": "docs",
        "tool_name": "search_docs", "schema_sha256": "a" * 64,
    }
    assert await store.authorize(**binding) is True
    for key, value in (
        ("organization_id", "org-2"), ("project_id", "project-2"),
        ("parent_task_id", "task-2"), ("child_id", "child-2"),
        ("actor_subject", "other-child"), ("server_id", "other"),
        ("tool_name", "write_docs"), ("schema_sha256", "b" * 64),
    ):
        changed = {**binding, key: value}
        assert await store.authorize(**changed) is False


@pytest.mark.asyncio
async def test_expired_grant_is_not_authorized(store):
    await make_grant(store)
    # Expiry is immutable input validation; simulate the passage of time in
    # storage rather than attempting to issue an already-expired grant.
    store._collection.rows[0]["expires_at"] = (
        datetime.now(timezone.utc) - timedelta(seconds=1)
    )
    binding = {
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": "task-1", "child_id": "child-1",
        "actor_issuer": "https://identity.example.test",
        "actor_subject": "nexus-specialist:child-1", "server_id": "docs",
        "tool_name": "search_docs", "schema_sha256": "a" * 64,
    }
    assert await store.authorize(**binding) is False


@pytest.mark.asyncio
async def test_revocation_immediately_blocks_next_invocation(store):
    grant = await make_grant(store)
    await store.revoke(
        organization_id="org-1", project_id="project-1", child_id="child-1",
        grant_id=grant["grant_id"], revoked_by_issuer="https://identity.example.test",
        revoked_by_subject="owner-1",
    )
    binding = {
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": "task-1", "child_id": "child-1",
        "actor_issuer": "https://identity.example.test",
        "actor_subject": "nexus-specialist:child-1", "server_id": "docs",
        "tool_name": "search_docs", "schema_sha256": "a" * 64,
    }
    assert await store.authorize(**binding) is False
    with pytest.raises(McpGrantError):
        await store.revoke(
            organization_id="org-1", project_id="project-1", child_id="child-1",
            grant_id=grant["grant_id"], revoked_by_issuer="https://identity.example.test",
            revoked_by_subject="owner-1",
        )


@pytest.mark.asyncio
async def test_invalid_schema_digest_and_naive_expiry_are_rejected(store):
    with pytest.raises(ValueError):
        await store.grant(
            organization_id="org-1", project_id="project-1", parent_task_id="task-1",
            child_id="child-1", actor_issuer="https://identity.example.test",
            actor_subject="nexus-specialist:child-1", server_id="docs",
            tool_name="search_docs", schema_sha256="not-a-digest",
            granted_by_issuer="https://identity.example.test", granted_by_subject="owner-1",
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        )
    with pytest.raises(ValueError):
        await make_grant(store, expires_at=datetime.now() + timedelta(hours=1))


@pytest.mark.asyncio
async def test_owner_regrant_rebinds_schema_and_accepts_opaque_oidc_subject(store):
    first = await make_grant(store, max_calls=5)
    binding_for_first = {
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": "task-1", "child_id": "child-1",
        "actor_issuer": "https://identity.example.test",
        "actor_subject": "nexus-specialist:child-1", "server_id": "docs",
        "tool_name": "search_docs", "schema_sha256": "a" * 64,
    }
    assert await store.consume(**binding_for_first) is True
    second = await store.grant(
        organization_id="org-1", project_id="project-1", parent_task_id="task-1",
        child_id="child-1", actor_issuer="https://identity.example.test",
        actor_subject="nexus-specialist:child-1", server_id="docs",
        tool_name="search_docs", schema_sha256="b" * 64,
        granted_by_issuer="https://identity.example.test",
        granted_by_subject="auth0|owner-1",
        expires_at=datetime.now(timezone.utc) + timedelta(hours=2),
    )
    assert second["grant_id"] == first["grant_id"]
    assert second["schema_sha256"] == "b" * 64
    assert second["max_calls"] == 100
    assert second["calls_used"] == 0
    binding = {
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": "task-1", "child_id": "child-1",
        "actor_issuer": "https://identity.example.test",
        "actor_subject": "nexus-specialist:child-1", "server_id": "docs",
        "tool_name": "search_docs",
    }
    assert await store.authorize(**binding, schema_sha256="a" * 64) is False
    assert await store.authorize(**binding, schema_sha256="b" * 64) is True



@pytest.mark.asyncio
async def test_invocation_quota_is_atomic_and_exhausts_grant(store):
    await make_grant(store, max_calls=2)
    binding = {
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": "task-1", "child_id": "child-1",
        "actor_issuer": "https://identity.example.test",
        "actor_subject": "nexus-specialist:child-1", "server_id": "docs",
        "tool_name": "search_docs", "schema_sha256": "a" * 64,
    }
    assert await store.authorize(**binding) is True
    assert await store.consume(**binding) is True
    assert await store.consume(**binding) is True
    assert await store.consume(**binding) is False
    assert store._collection.rows[0]["calls_used"] == 2


@pytest.mark.asyncio
async def test_invocation_quota_rejects_invalid_limits(store):
    with pytest.raises(ValueError):
        await make_grant(store, max_calls=0)
    with pytest.raises(ValueError):
        await make_grant(store, max_calls=True)


@pytest.mark.asyncio
async def test_parent_run_grant_is_bound_to_exact_durable_run_and_actor(store):
    await store.initialize()
    grant = await store.grant_parent_run(
        organization_id="org-1", project_id="project-1",
        parent_task_id="task-1", parent_run_id="run-1",
        actor_issuer="https://identity.example.test",
        actor_subject="owner|opaque-subject", server_id="docs",
        tool_name="search_docs", schema_sha256="a" * 64,
        granted_by_issuer="https://identity.example.test",
        granted_by_subject="owner|opaque-subject",
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        max_calls=2,
    )
    binding = {
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": "task-1", "parent_run_id": "run-1",
        "actor_issuer": "https://identity.example.test",
        "actor_subject": "owner|opaque-subject", "server_id": "docs",
        "tool_name": "search_docs", "schema_sha256": "a" * 64,
    }
    assert grant["parent_run_id"] == "run-1"
    assert await store.authorize_parent_run(**binding) is True
    assert await store.consume_parent_run(**binding) is True
    assert await store.consume_parent_run(**binding) is True
    assert await store.consume_parent_run(**binding) is False
    assert await store.authorize_parent_run(**binding) is False
    assert await store.authorize_parent_run(**{**binding, "parent_run_id": "run-2"}) is False
    assert await store.authorize_parent_run(**{**binding, "actor_subject": "other-user"}) is False


@pytest.mark.asyncio
async def test_parent_run_grant_revocation_is_run_scoped(store):
    first = await store.grant_parent_run(
        organization_id="org-1", project_id="project-1",
        parent_task_id="task-1", parent_run_id="run-1",
        actor_issuer="https://identity.example.test", actor_subject="owner-1",
        server_id="docs", tool_name="search_docs", schema_sha256="a" * 64,
        granted_by_issuer="https://identity.example.test", granted_by_subject="owner-1",
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
    )
    second = await store.grant_parent_run(
        organization_id="org-1", project_id="project-1",
        parent_task_id="task-1", parent_run_id="run-2",
        actor_issuer="https://identity.example.test", actor_subject="owner-1",
        server_id="docs", tool_name="search_docs", schema_sha256="a" * 64,
        granted_by_issuer="https://identity.example.test", granted_by_subject="owner-1",
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
    )
    await store.revoke_parent_run(
        organization_id="org-1", project_id="project-1",
        parent_task_id="task-1", parent_run_id="run-1",
        grant_id=first["grant_id"], revoked_by_issuer="https://identity.example.test",
        revoked_by_subject="owner-1",
    )
    base = {
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": "task-1", "actor_issuer": "https://identity.example.test",
        "actor_subject": "owner-1", "server_id": "docs",
        "tool_name": "search_docs", "schema_sha256": "a" * 64,
    }
    assert await store.authorize_parent_run(**base, parent_run_id="run-1") is False
    assert await store.authorize_parent_run(**base, parent_run_id="run-2") is True
    assert first["grant_id"] != second["grant_id"]


@pytest.mark.asyncio
async def test_parent_run_grant_rejects_invalid_scope_and_expiry(store):
    with pytest.raises(ValueError):
        await store.grant_parent_run(
            organization_id="org-1", project_id="project-1",
            parent_task_id="task-1", parent_run_id="run with spaces",
            actor_issuer="https://identity.example.test", actor_subject="owner-1",
            server_id="docs", tool_name="search_docs", schema_sha256="a" * 64,
            granted_by_issuer="https://identity.example.test", granted_by_subject="owner-1",
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        )
    with pytest.raises(ValueError):
        await store.grant_parent_run(
            organization_id="org-1", project_id="project-1",
            parent_task_id="task-1", parent_run_id="run-1",
            actor_issuer="https://identity.example.test", actor_subject="owner-1",
            server_id="docs", tool_name="search_docs", schema_sha256="a" * 64,
            granted_by_issuer="https://identity.example.test", granted_by_subject="owner-1",
            expires_at=datetime.now(timezone.utc) - timedelta(seconds=1),
        )


@pytest.mark.asyncio
async def test_parent_run_owner_regrant_refreshes_schema_and_quota(store):
    expires = datetime.now(timezone.utc) + timedelta(hours=1)
    first = await store.grant_parent_run(
        organization_id="org-1", project_id="project-1",
        parent_task_id="task-1", parent_run_id="run-1",
        actor_issuer="https://identity.example.test", actor_subject="owner-1",
        server_id="docs", tool_name="search_docs", schema_sha256="a" * 64,
        granted_by_issuer="https://identity.example.test", granted_by_subject="owner-1",
        expires_at=expires, max_calls=1,
    )
    binding = {
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": "task-1", "parent_run_id": "run-1",
        "actor_issuer": "https://identity.example.test", "actor_subject": "owner-1",
        "server_id": "docs", "tool_name": "search_docs", "schema_sha256": "a" * 64,
    }
    assert await store.consume_parent_run(**binding) is True
    renewed = await store.grant_parent_run(
        organization_id="org-1", project_id="project-1",
        parent_task_id="task-1", parent_run_id="run-1",
        actor_issuer="https://identity.example.test", actor_subject="owner-1",
        server_id="docs", tool_name="search_docs", schema_sha256="b" * 64,
        granted_by_issuer="https://identity.example.test", granted_by_subject="owner-1",
        expires_at=datetime.now(timezone.utc) + timedelta(hours=2), max_calls=3,
    )
    assert renewed["grant_id"] == first["grant_id"]
    assert renewed["schema_sha256"] == "b" * 64
    assert renewed["calls_used"] == 0
    assert await store.authorize_parent_run(**binding) is False
    assert await store.authorize_parent_run(**{**binding, "schema_sha256": "b" * 64}) is True
