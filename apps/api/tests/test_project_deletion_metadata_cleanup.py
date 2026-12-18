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


@pytest.mark.asyncio
async def test_project_resource_reconciliation_counts_tenant_records_and_global_orphans():
    projects = MagicMock()
    projects.find_one = AsyncMock(return_value={"status": "deleting"})
    projects.update_one = AsyncMock(return_value=SimpleNamespace(matched_count=1))
    memberships = MagicMock()
    memberships.count_documents = AsyncMock(return_value=1)
    stdout_files = MagicMock()
    stdout_files.count_documents = AsyncMock(return_value=0)
    snapshot_intents = MagicMock()
    snapshot_intents.count_documents = AsyncMock(return_value=0)
    artifact_intents = MagicMock()
    artifact_intents.count_documents = AsyncMock(return_value=0)
    orphan_chunks = MagicMock()
    orphan_chunks.aggregate = MagicMock(
        return_value=FakeCursor([{"orphan_count": 2}])
    )
    audit = MagicMock()
    audit.append = AsyncMock()
    names = [
        "projects", "project_memberships", "execution_stdout.files",
        "execution_stdout.chunks", "workspace_snapshot_upload_intents",
        "execution_artifact_upload_intents", "project_deletion_jobs", "audit_events",
    ]
    database = MagicMock()
    database.list_collection_names = AsyncMock(return_value=names)
    database.__getitem__.side_effect = {
        "projects": projects,
        "project_memberships": memberships,
        "nexus_repository_bindings": MagicMock(),
        "execution_stdout.files": stdout_files,
        "execution_stdout.chunks": orphan_chunks,
        "workspace_snapshot_upload_intents": snapshot_intents,
        "execution_artifact_upload_intents": artifact_intents,
        "project_deletion_jobs": MagicMock(),
        "audit_events": MagicMock(),
    }.__getitem__
    client = SimpleNamespace(start_session=lambda: FakeSession())
    store = MongoProjectDeletionCleanupStore(database, client, audit)

    receipt = await store.reconcile_project_resources(
        organization_id="org", project_id="project",
    )

    assert receipt["resource_counts"] == {"project_memberships": 1}
    assert receipt["global_orphan_chunk_counts"] == {
        "execution_stdout.chunks": 2,
    }
    assert receipt["remaining_resources"] == 3
    assert receipt["complete"] is False
    audit.append.assert_awaited_once()
