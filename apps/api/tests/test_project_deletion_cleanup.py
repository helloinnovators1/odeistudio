from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from odei_api.services.nexus_patch_proposals import MongoPatchProposalStore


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
    collection = MagicMock()
    collection.find = MagicMock(return_value=FakeCursor(rows or []))
    collection.delete_many = AsyncMock(
        return_value=SimpleNamespace(deleted_count=len(rows or []))
    )
    collection.count_documents = AsyncMock(return_value=remaining)
    projects = MagicMock()
    projects.find_one = AsyncMock(
        return_value={"status": project_status} if project_status else None
    )
    projects.update_one = AsyncMock(return_value=SimpleNamespace(matched_count=1))
    audit = MagicMock()
    audit.append = AsyncMock()
    store = MongoPatchProposalStore(collection, FakeSession, projects)
    store._client = SimpleNamespace(start_session=lambda: FakeSession())
    return store, collection, projects, audit


@pytest.mark.asyncio
async def test_patch_proposal_cleanup_deletes_one_bounded_batch_and_audits():
    rows = [{"_id": "proposal-1"}, {"_id": "proposal-2"}]
    store, collection, projects, audit = _store(rows=rows, remaining=1)

    result = await store.delete_project_for_deletion(
        organization_id="org-1", project_id="project-1",
        audit_store=audit, limit=2,
    )

    assert result == {"deleted": 2, "remaining": 1, "complete": False}
    collection.delete_many.assert_awaited_once()
    projects.update_one.assert_awaited_once()
    audit.append.assert_awaited_once()
    assert audit.append.await_args.kwargs["action"] == (
        "project.deletion.patch_proposal_purge_batch"
    )


@pytest.mark.asyncio
async def test_patch_proposal_cleanup_requires_project_tombstone():
    store, collection, projects, audit = _store(project_status=None)

    with pytest.raises(RuntimeError, match="tombstone"):
        await store.delete_project_for_deletion(
            organization_id="org-1", project_id="project-1",
            audit_store=audit,
        )

    collection.delete_many.assert_not_awaited()
    projects.update_one.assert_not_awaited()
