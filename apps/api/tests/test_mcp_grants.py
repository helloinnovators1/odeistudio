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
                else:
                    matched = matched and actual == expected
            if matched:
                return {"_id": row["grant_id"]}
        return None

    async def find_one_and_update(self, query, update, **kwargs):
        for row in self.rows:
            if all(row.get(key) == value for key, value in query.items()):
                row.update(update["$set"])
                return dict(row)
        return None


@pytest.fixture
def store():
    return MongoMcpGrantStore(FakeCollection())


async def make_grant(store, *, expires_at=None):
    return await store.grant(
        organization_id="org-1", project_id="project-1", parent_task_id="task-1",
        child_id="child-1", actor_issuer="https://identity.example.test",
        actor_subject="nexus-specialist:child-1", server_id="docs",
        tool_name="search_docs", schema_sha256="a" * 64,
        granted_by_issuer="https://identity.example.test",
        granted_by_subject="owner-1",
        expires_at=expires_at or datetime.now(timezone.utc) + timedelta(hours=1),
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
    first = await make_grant(store)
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
    binding = {
        "organization_id": "org-1", "project_id": "project-1",
        "parent_task_id": "task-1", "child_id": "child-1",
        "actor_issuer": "https://identity.example.test",
        "actor_subject": "nexus-specialist:child-1", "server_id": "docs",
        "tool_name": "search_docs",
    }
    assert await store.authorize(**binding, schema_sha256="a" * 64) is False
    assert await store.authorize(**binding, schema_sha256="b" * 64) is True
