from __future__ import annotations

from contextlib import asynccontextmanager

import pytest

from odei_api.services.nexus_parent_run_reconciliation import (
    reconcile_expired_parent_runs_once,
)


class FakeSession:
    async def with_transaction(self, callback):
        return await callback(self)


class FakeMongoClient:
    @asynccontextmanager
    async def start_session(self):
        yield FakeSession()


class FakeRunStore:
    def __init__(self, record):
        self.record = record
        self.calls = []

    async def list_expired_leases(self, *, limit):
        assert limit == 100
        return [{
            "organization_id": "org-a", "project_id": "project-a",
            "task_id": "task-a", "run_id": "run-a",
            "actor_issuer": "https://identity.example.test/",
            "actor_subject": "owner-a",
        }]

    async def reconcile_expired_lease(self, **kwargs):
        self.calls.append(kwargs)
        return self.record


class FakeGrantStore:
    def __init__(self):
        self.calls = []

    async def revoke_all_for_run(self, **kwargs):
        self.calls.append(kwargs)
        return 1


class FakeAuditStore:
    def __init__(self):
        self.calls = []

    async def append(self, **kwargs):
        self.calls.append(kwargs)


@pytest.mark.asyncio
async def test_expired_parent_run_recovery_revokes_grants_and_audits_atomically():
    record = {
        "organization_id": "org-a", "project_id": "project-a",
        "task_id": "task-a", "run_id": "run-a",
        "actor_issuer": "https://identity.example.test/",
        "actor_subject": "owner-a", "status": "interrupted",
    }
    runs, grants, audit = FakeRunStore(record), FakeGrantStore(), FakeAuditStore()
    count = await reconcile_expired_parent_runs_once(
        mongo_client=FakeMongoClient(), run_store=runs,
        grant_store=grants, audit_store=audit,
    )
    assert count == 1
    assert len(grants.calls) == 1
    assert grants.calls[0]["parent_run_id"] == "run-a"
    assert len(audit.calls) == 1
    assert audit.calls[0]["action"] == "nexus.parent_run.reconcile"
    assert audit.calls[0]["session"] is runs.calls[0]["session"] if "session" in runs.calls[0] else audit.calls[0]["session"] is not None


@pytest.mark.asyncio
async def test_lost_race_does_not_revoke_grants_or_emit_recovery_audit():
    runs, grants, audit = FakeRunStore(None), FakeGrantStore(), FakeAuditStore()
    count = await reconcile_expired_parent_runs_once(
        mongo_client=FakeMongoClient(), run_store=runs,
        grant_store=grants, audit_store=audit,
    )
    assert count == 0
    assert grants.calls == []
    assert audit.calls == []
