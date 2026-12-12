from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from odei_api.services.project_deletion_cleanup import MongoProjectDeletionCleanupStore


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


def _store(*, project_status="deleting", rows=None, remaining=0):
    projects = MagicMock()
    projects.find_one = AsyncMock(
        return_value={"status": project_status} if project_status else None
    )
    projects.update_one = AsyncMock(return_value=SimpleNamespace(matched_count=1))
    memberships = MagicMock()
    memberships.find = MagicMock(return_value=FakeCursor(rows or []))
    memberships.delete_many = AsyncMock(
        return_value=SimpleNamespace(deleted_count=len(rows or []))
    )
    memberships.count_documents = AsyncMock(return_value=remaining)
    bindings = MagicMock()
    audit = MagicMock()
    audit.append = AsyncMock()
    database = {"projects": projects, "project_memberships": memberships,
                "nexus_repository_bindings": bindings}
    store = MongoProjectDeletionCleanupStore(
        database, SimpleNamespace(start_session=lambda: FakeSession()), audit,
    )
    return store, memberships, projects, audit


@pytest.mark.asyncio
async def test_membership_cleanup_is_bounded_and_audited():
    store, memberships, projects, audit = _store(
        rows=[{"_id": "member-1"}, {"_id": "member-2"}],
        remaining=1,
    )

    result = await store.delete_project_memberships(
        organization_id="org", project_id="project", limit=2,
    )

    assert result == {"deleted": 2, "remaining": 1, "complete": False}
    projects.update_one.assert_awaited_once()
    memberships.delete_many.assert_awaited_once()
    audit.append.assert_awaited_once()
    assert audit.append.await_args.kwargs["action"] == (
        "project.deletion.membership_purge_batch"
    )


@pytest.mark.asyncio
async def test_repository_binding_cleanup_requires_committed_tombstone():
    store, _, projects, audit = _store(project_status="active")

    with pytest.raises(RuntimeError, match="tombstone"):
        await store.delete_repository_binding(
            organization_id="org", project_id="project",
        )

    projects.update_one.assert_not_awaited()
    audit.append.assert_not_awaited()
