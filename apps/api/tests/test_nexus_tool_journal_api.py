from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from odei_api.main import app
from odei_api.security.auth import Principal, get_current_principal


class FakeAudit:
    def __init__(self):
        self.events = []
        self.fail = False

    async def append(self, **event):
        if self.fail:
            raise RuntimeError("audit unavailable")
        self.events.append(event)


class FakeJournal:
    def __init__(self):
        self.calls = []
        self.items = [{
            "journal_id": "journal-1",
            "run_id": "run-1",
            "tool_call_id": "call-1",
            "tool_name": "read_project_file",
            "arguments_sha256": "a" * 64,
            "status": "reconciliation_required",
            "version": 3,
        }]

    async def list_for_owner(self, **scope):
        self.calls.append(scope)
        return list(self.items)


@pytest.fixture
def journal_api_state(monkeypatch):
    previous = {
        "nexus_tool_execution_journal": getattr(app.state, "nexus_tool_execution_journal", None),
        "audit_event_store": getattr(app.state, "audit_event_store", None),
    }
    journal, audit = FakeJournal(), FakeAudit()
    app.state.nexus_tool_execution_journal = journal
    app.state.audit_event_store = audit
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        subject="user-1", issuer="https://identity.example.test/",
    )

    async def authorize_project(*_args, **_kwargs):
        return {"project_id": "project-1"}

    monkeypatch.setattr(
        "odei_api.services.nexus_tool_journal_api._authorize_project",
        authorize_project,
    )
    try:
        yield journal, audit
    finally:
        app.dependency_overrides.pop(get_current_principal, None)
        for key, value in previous.items():
            setattr(app.state, key, value)


def test_tool_journal_list_is_owner_scoped_metadata_only(journal_api_state):
    journal, audit = journal_api_state
    response = TestClient(app).get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/tool-executions",
        params={"status": "reconciliation_required", "limit": 5},
    )
    assert response.status_code == 200
    assert response.json()["items"][0]["tool_call_id"] == "call-1"
    assert "arguments" not in response.json()["items"][0]
    assert journal.calls == [{
        "organization_id": "org-1", "project_id": "project-1",
        "owner_issuer": "https://identity.example.test/",
        "owner_subject": "user-1", "status": "reconciliation_required",
        "limit": 5,
    }]
    assert audit.events[0]["action"] == "nexus.tool_journal.list"


def test_tool_journal_list_rejects_unknown_status_and_unbounded_limit(journal_api_state):
    _journal, _audit = journal_api_state
    base = "/api/v1/organizations/org-1/projects/project-1/nexus/tool-executions"
    assert TestClient(app).get(base, params={"status": "unknown"}).status_code == 422
    assert TestClient(app).get(base, params={"limit": 101}).status_code == 422


def test_tool_journal_list_fails_closed_when_audit_is_unavailable(journal_api_state):
    _journal, audit = journal_api_state
    audit.fail = True
    response = TestClient(app).get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/tool-executions",
    )
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "NEXUS_TOOL_JOURNAL_UNAVAILABLE"
