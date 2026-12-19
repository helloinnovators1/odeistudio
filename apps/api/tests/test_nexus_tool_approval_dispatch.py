from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from odei_api.security.auth import Principal
from odei_api.services import nexus_tool_approvals as approvals
from odei_api.services.nexus_tool_approvals import (
    consume_approved_tool_action,
    resolve_approved_tool_action,
)


class Cursor:
    def __init__(self, rows):
        self.rows = rows

    def sort(self, *_args, **_kwargs):
        return self

    def limit(self, count):
        self.rows = self.rows[:count]
        return self

    async def to_list(self, length):
        return self.rows[:length]


class _TransactionSession:
    def __init__(self, collection):
        self.collection = collection

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return False

    async def with_transaction(self, callback):
        import copy
        snapshot = copy.deepcopy(self.collection.rows)
        try:
            return await callback(self)
        except Exception:
            self.collection.rows[:] = snapshot
            raise


class _TransactionClient:
    def __init__(self, collection):
        self.collection = collection

    def start_session(self):
        return _TransactionSession(self.collection)


class Collection:
    def __init__(self, rows):
        from types import SimpleNamespace
        self.rows = rows
        self.last_query = None
        self.database = SimpleNamespace(client=_TransactionClient(self))

    def find(self, query, _projection=None):
        self.last_query = query
        matches = [
            row for row in self.rows
            if all(row.get(key) == value for key, value in query.items()
                   if key not in {"expires_at", "arguments_encrypted"})
            and row["expires_at"] > query["expires_at"]["$gt"]
            and "arguments_encrypted" in row
        ]
        return Cursor(matches)

    async def find_one_and_update(self, query, update, return_document=None, session=None):
        self.last_query = query
        for row in self.rows:
            if (
                all(row.get(key) == value for key, value in query.items()
                    if key not in {"expires_at", "arguments_encrypted"})
                and row["expires_at"] > query["expires_at"]["$gt"]
                and "arguments_encrypted" in row
            ):
                row.update(update["$set"])
                row["version"] += update["$inc"]["version"]
                return dict(row)
        return None


class Audit:
    def __init__(self):
        self.events = []

    async def append(self, **event):
        self.events.append(event)


@pytest.fixture
def principal():
    return Principal(subject="user-1", issuer="https://identity.example.test/")


def _row(principal, *, status="approved", arguments=None):
    arguments = arguments or {"path": "src/main.py"}
    return {
        "organization_id": "org-1", "project_id": "project-1",
        "owner_issuer": principal.issuer, "owner_subject": principal.subject,
        "approval_id": "a" * 32, "tool_name": "workspace.read_file",
        "tool_description": "Read a file",
        "arguments_sha256": approvals._digest("workspace.read_file", arguments),
        "arguments": arguments, "arguments_encrypted": {"ciphertext": "opaque"},
        "status": status, "decision_audited": status == "approved", "version": 2,
        "created_at": datetime.now(timezone.utc),
        "expires_at": datetime.now(timezone.utc) + timedelta(minutes=5),
    }


@pytest.mark.asyncio
async def test_resolver_returns_only_exact_single_approved_tool_action(monkeypatch, principal):
    row = _row(principal)
    collection = Collection([row])
    monkeypatch.setattr(approvals, "_arguments", lambda stored, _principal: stored["arguments"])
    approval = await resolve_approved_tool_action(
        collection, organization_id="org-1", project_id="project-1",
        principal=principal, tool_name="workspace.read_file",
        arguments={"path": "src/main.py"},
    )
    assert approval is not None
    assert approval.approval_id == "a" * 32
    assert approval.arguments_sha256 == row["arguments_sha256"]
    assert collection.last_query["owner_subject"] == "user-1"

    assert await resolve_approved_tool_action(
        collection, organization_id="org-1", project_id="project-1",
        principal=principal, tool_name="workspace.read_file",
        arguments={"path": "src/other.py"},
    ) is None


@pytest.mark.asyncio
async def test_resolver_rejects_ambiguous_duplicate_approvals(monkeypatch, principal):
    rows = [_row(principal), _row(principal)]
    rows[1]["approval_id"] = "b" * 32
    collection = Collection(rows)
    monkeypatch.setattr(approvals, "_arguments", lambda stored, _principal: stored["arguments"])
    assert await resolve_approved_tool_action(
        collection, organization_id="org-1", project_id="project-1",
        principal=principal, tool_name="workspace.read_file",
        arguments={"path": "src/main.py"},
    ) is None


@pytest.mark.asyncio
async def test_consumer_atomically_consumes_and_audits_once(monkeypatch, principal):
    row = _row(principal)
    collection = Collection([row])
    audit = Audit()
    monkeypatch.setattr(approvals, "_arguments", lambda stored, _principal: stored["arguments"])
    approval = await resolve_approved_tool_action(
        collection, organization_id="org-1", project_id="project-1",
        principal=principal, tool_name="workspace.read_file",
        arguments={"path": "src/main.py"},
    )
    assert approval is not None
    assert await consume_approved_tool_action(
        collection, audit, organization_id="org-1", project_id="project-1",
        principal=principal, approval=approval,
    ) is True
    assert collection.rows[0]["status"] == "consumed"
    assert len(audit.events) == 1
    assert await consume_approved_tool_action(
        collection, audit, organization_id="org-1", project_id="project-1",
        principal=principal, approval=approval,
    ) is False
    assert len(audit.events) == 1



@pytest.mark.asyncio
async def test_consumer_rechecks_decrypted_arguments_after_atomic_claim(monkeypatch, principal):
    row = _row(principal)
    collection = Collection([row])
    audit = Audit()
    values = iter([
        {"path": "src/main.py"},
        {"path": "src/changed.py"},
    ])
    monkeypatch.setattr(approvals, "_arguments", lambda _stored, _principal: next(values))
    approval = await resolve_approved_tool_action(
        collection, organization_id="org-1", project_id="project-1",
        principal=principal, tool_name="workspace.read_file",
        arguments={"path": "src/main.py"},
    )
    assert approval is not None
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as mismatch:
        await consume_approved_tool_action(
            collection, audit, organization_id="org-1", project_id="project-1",
            principal=principal, approval=approval,
        )
    assert mismatch.value.status_code == 409
    assert collection.rows[0]["status"] == "approved"
    assert audit.events == []


@pytest.mark.asyncio
async def test_consumer_audit_failure_never_returns_dispatch_authorization(monkeypatch, principal):
    row = _row(principal)
    collection = Collection([row])

    class FailingAudit:
        async def append(self, **_event):
            raise RuntimeError("audit store unavailable")

    monkeypatch.setattr(approvals, "_arguments", lambda stored, _principal: stored["arguments"])
    approval = await resolve_approved_tool_action(
        collection, organization_id="org-1", project_id="project-1",
        principal=principal, tool_name="workspace.read_file",
        arguments={"path": "src/main.py"},
    )
    assert approval is not None

    from fastapi import HTTPException
    with pytest.raises(HTTPException) as failed:
        await consume_approved_tool_action(
            collection, FailingAudit(), organization_id="org-1",
            project_id="project-1", principal=principal, approval=approval,
        )
    assert failed.value.status_code == 503

    # Transaction rollback preserves the approval and prevents dispatch authorization.
    assert collection.rows[0]["status"] == "approved"
    assert await consume_approved_tool_action(
        collection, Audit(), organization_id="org-1", project_id="project-1",
        principal=principal, approval=approval,
    ) is True
    assert row["status"] == "consumed"
