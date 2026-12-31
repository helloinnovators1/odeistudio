from __future__ import annotations

from fastapi.testclient import TestClient
from pymongo.errors import PyMongoError

from odei_api.main import app
from odei_api.security.auth import Principal, get_current_principal


class Audit:
    def __init__(self, *, fail=False):
        self.fail = fail
        self.events = []

    async def append(self, **event):
        event.pop("session", None)
        if self.fail:
            raise PyMongoError("audit insert failed")
        self.events.append(event)


class ConversationStore:
    def __init__(self, *, exists=True):
        self.exists = exists
        self.called = False
        self.deleted = False

    async def delete_for_owner(self, *, audit_store, audit_event, **_kwargs):
        self.called = True
        if not self.exists:
            return False
        self.deleted = True
        try:
            await audit_store.append(**audit_event, session=object())
        except Exception:
            self.deleted = False
            raise
        return True


def _install(monkeypatch, store, audit):
    previous = {
        key: getattr(app.state, key, None)
        for key in ("conversation_store", "audit_event_store")
    }
    app.state.conversation_store = store
    app.state.audit_event_store = audit

    async def authorize_project(*_args, **_kwargs):
        return {"project_id": "project-1"}

    monkeypatch.setattr(
        "odei_api.services.nexus_conversations._authorize_project",
        authorize_project,
    )
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        subject="owner", issuer="https://identity.example/",
    )
    return previous


def _restore(previous):
    app.dependency_overrides.pop(get_current_principal, None)
    for key, value in previous.items():
        setattr(app.state, key, value)


def _delete():
    return TestClient(app).delete(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/conversation-1",
    )


def test_conversation_delete_commits_success_audit(monkeypatch):
    store, audit = ConversationStore(), Audit()
    previous = _install(monkeypatch, store, audit)
    try:
        response = _delete()
        assert response.status_code == 200, response.text
        assert store.deleted is True
        assert audit.events[-1]["action"] == "nexus.conversation.delete"
        assert audit.events[-1]["target_id"] == "conversation-1"
    finally:
        _restore(previous)


def test_conversation_delete_does_not_commit_when_audit_fails(monkeypatch):
    store, audit = ConversationStore(), Audit(fail=True)
    previous = _install(monkeypatch, store, audit)
    try:
        response = _delete()
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "CONVERSATION_DELETE_FAILED"
        assert store.deleted is False
    finally:
        _restore(previous)


def test_conversation_delete_requires_audit_store_before_mutation(monkeypatch):
    store = ConversationStore()
    previous = _install(monkeypatch, store, Audit())
    app.state.audit_event_store = None
    try:
        response = _delete()
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "AUDIT_STORE_UNAVAILABLE"
        assert store.called is False
    finally:
        _restore(previous)


def test_missing_conversation_records_denied_audit(monkeypatch):
    store, audit = ConversationStore(exists=False), Audit()
    previous = _install(monkeypatch, store, audit)
    try:
        response = _delete()
        assert response.status_code == 404
        assert response.json()["detail"]["code"] == "CONVERSATION_NOT_FOUND"
        assert audit.events[-1]["action"] == "nexus.conversation.delete"
        assert audit.events[-1]["outcome"] == "denied"
    finally:
        _restore(previous)
