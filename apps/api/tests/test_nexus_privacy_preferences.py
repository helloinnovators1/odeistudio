from __future__ import annotations

import asyncio
from types import SimpleNamespace

from fastapi import HTTPException
from fastapi.testclient import TestClient

from odei_api.main import app
from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.nexus_privacy_preferences import (
    MongoNexusPrivacyPreferenceStore,
    NexusPrivacyPreferenceConflict,
    _authorize_organization,
)


class FakeCollection:
    def __init__(self):
        self.documents = []

    async def create_index(self, *_args, **_kwargs):
        return "index"

    async def find_one(self, query):
        return next((doc for doc in self.documents if all(doc.get(k) == v for k, v in query.items())), None)

    async def insert_one(self, document):
        if any(all(doc.get(k) == document.get(k) for k in (
            "organization_id", "identity_issuer", "identity_subject"
        )) for doc in self.documents):
            from pymongo.errors import DuplicateKeyError
            raise DuplicateKeyError("duplicate identity")
        self.documents.append(dict(document))
        return SimpleNamespace(inserted_id=len(self.documents))

    async def update_one(self, query, update):
        document = await self.find_one(query)
        if document is None:
            return SimpleNamespace(matched_count=0)
        document.update(update.get("$set", {}))
        for key, amount in update.get("$inc", {}).items():
            document[key] = document.get(key, 0) + amount
        return SimpleNamespace(matched_count=1)


class FakeAudit:
    def __init__(self):
        self.events = []

    async def append(self, **event):
        self.events.append(event)


class FakeMembershipDatabase:
    def __getitem__(self, _key):
        return object()


def _payload(version=0, **overrides):
    return {
        "expected_version": version,
        "share_chats": False,
        "share_coding_sessions": False,
        "share_code_snippets": False,
        **overrides,
    }


def _setup():
    previous = {
        key: getattr(app.state, key, None)
        for key in ("mongo_database", "nexus_privacy_preference_store", "audit_event_store")
    }
    collection = FakeCollection()
    store = MongoNexusPrivacyPreferenceStore(collection)
    audit = FakeAudit()
    app.state.mongo_database = FakeMembershipDatabase()
    app.state.nexus_privacy_preference_store = store
    app.state.audit_event_store = audit
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        subject="user-1", issuer="https://identity.example.test/",
    )
    return previous, collection, audit


def _teardown(previous):
    app.dependency_overrides.pop(get_current_principal, None)
    for key, value in previous.items():
        setattr(app.state, key, value)


def test_privacy_preferences_default_off_and_disclose_no_active_collection(monkeypatch):
    previous, _collection, audit = _setup()
    async def authorize(*_args, **_kwargs):
        return None
    monkeypatch.setattr(
        "odei_api.services.nexus_privacy_preferences._authorize_organization", authorize,
    )
    try:
        response = TestClient(app).get(
            "/api/v1/organizations/org-1/nexus/privacy-preferences",
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["preferences"] == {
            "share_chats": False,
            "share_coding_sessions": False,
            "share_code_snippets": False,
        }
        assert body["version"] == 0
        assert body["saved"] is False
        assert body["collection_active"] is False
        assert body["collection_status"] == "not_implemented"
        assert audit.events[-1]["action"] == "nexus.privacy_preferences.read"
    finally:
        _teardown(previous)


def test_privacy_preferences_are_versioned_identity_scoped_and_audited(monkeypatch):
    previous, collection, audit = _setup()
    async def authorize(*_args, **_kwargs):
        return None
    monkeypatch.setattr(
        "odei_api.services.nexus_privacy_preferences._authorize_organization", authorize,
    )
    client = TestClient(app)
    try:
        saved = client.put(
            "/api/v1/organizations/org-1/nexus/privacy-preferences",
            json=_payload(0, share_chats=True),
        )
        assert saved.status_code == 200, saved.text
        assert saved.json()["version"] == 1
        assert saved.json()["preferences"]["share_chats"] is True
        assert saved.json()["collection_active"] is False
        assert len(collection.documents) == 1
        assert "identity_subject" not in saved.json()
        assert audit.events[-1]["action"] == "nexus.privacy_preferences.update"
        assert audit.events[-1]["metadata"]["share_chats"] is True
        assert audit.events[-1]["metadata"]["notice_version"] == "2026-12-10"

        stale = client.put(
            "/api/v1/organizations/org-1/nexus/privacy-preferences",
            json=_payload(0, share_chats=False),
        )
        assert stale.status_code == 409
        assert stale.json()["detail"]["code"] == "PRIVACY_PREFERENCE_CONFLICT"
        assert collection.documents[0]["share_chats"] is True
    finally:
        _teardown(previous)


def test_privacy_preferences_reject_non_boolean_and_unknown_fields(monkeypatch):
    previous, _collection, _audit = _setup()
    async def authorize(*_args, **_kwargs):
        return None
    monkeypatch.setattr(
        "odei_api.services.nexus_privacy_preferences._authorize_organization", authorize,
    )
    try:
        response = TestClient(app).put(
            "/api/v1/organizations/org-1/nexus/privacy-preferences",
            json=_payload(0, share_chats="yes"),
        )
        assert response.status_code == 422
        extra = _payload(0, unexpected=True)
        response = TestClient(app).put(
            "/api/v1/organizations/org-1/nexus/privacy-preferences", json=extra,
        )
        assert response.status_code == 422
    finally:
        _teardown(previous)


def test_privacy_store_keeps_users_and_organizations_separate():
    collection = FakeCollection()
    store = MongoNexusPrivacyPreferenceStore(collection)
    first = Principal(subject="user-1", issuer="https://identity.example.test/")
    second = Principal(subject="user-2", issuer="https://identity.example.test/")
    import asyncio
    asyncio.run(store.save_for_identity(
        organization_id="org-1", principal=first, expected_version=0,
        preferences={"share_chats": True, "share_coding_sessions": False, "share_code_snippets": False},
    ))
    asyncio.run(store.save_for_identity(
        organization_id="org-1", principal=second, expected_version=0,
        preferences={"share_chats": False, "share_coding_sessions": True, "share_code_snippets": False},
    ))
    asyncio.run(store.save_for_identity(
        organization_id="org-2", principal=first, expected_version=0,
        preferences={"share_chats": False, "share_coding_sessions": False, "share_code_snippets": True},
    ))
    assert len(collection.documents) == 3


def test_privacy_store_rejects_invalid_expected_version():
    collection = FakeCollection()
    store = MongoNexusPrivacyPreferenceStore(collection)
    principal = Principal(subject="user-1", issuer="https://identity.example.test/")
    import asyncio
    async def scenario():
        await store.save_for_identity(
            organization_id="org-1", principal=principal, expected_version=0,
            preferences={"share_chats": False, "share_coding_sessions": False, "share_code_snippets": False},
        )
        try:
            await store.save_for_identity(
                organization_id="org-1", principal=principal, expected_version=0,
                preferences={"share_chats": True, "share_coding_sessions": False, "share_code_snippets": False},
            )
        except NexusPrivacyPreferenceConflict:
            return
        raise AssertionError("stale version should conflict")
    asyncio.run(scenario())


def test_organization_membership_is_required_for_privacy_preferences():
    principal = Principal(subject="user-1", issuer="https://identity.example.test/")

    class MembershipCollection:
        def __init__(self, membership):
            self.membership = membership
            self.query = None

        async def find_one(self, query):
            self.query = query
            return self.membership

    class Database:
        def __init__(self, collection):
            self.collection = collection

        def __getitem__(self, _key):
            return self.collection

    async def scenario():
        collection = MembershipCollection({
            "organization_id": "org-1",
            "identity_issuer": principal.issuer,
            "identity_subject": principal.subject,
            "status": "active",
        })
        request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(
            mongo_database=Database(collection),
        )))
        await _authorize_organization(request, "org-1", principal)
        assert collection.query == {
            "organization_id": "org-1",
            "identity_issuer": principal.issuer,
            "identity_subject": principal.subject,
            "status": "active",
        }
        request.app.state.mongo_database = Database(MembershipCollection(None))
        try:
            await _authorize_organization(request, "org-1", principal)
        except HTTPException as exc:
            assert exc.status_code == 403
        else:
            raise AssertionError("inactive or absent organization membership must be denied")

    asyncio.run(scenario())


def test_corrupt_persisted_preference_values_fail_closed():
    import asyncio
    from datetime import datetime, timezone
    from odei_api.services.nexus_privacy_preferences import NexusPrivacyPreferenceCorrupt

    collection = FakeCollection()
    collection.documents.append({
        "organization_id": "org-1",
        "identity_issuer": "https://identity.example.test/",
        "identity_subject": "user-1",
        "share_chats": "false",
        "share_coding_sessions": False,
        "share_code_snippets": False,
        "version": 1,
        "notice_version": "2026-12-10",
        "updated_at": datetime.now(timezone.utc),
    })
    store = MongoNexusPrivacyPreferenceStore(collection)
    principal = Principal(subject="user-1", issuer="https://identity.example.test/")
    async def scenario():
        try:
            await store.get_for_identity(organization_id="org-1", principal=principal)
        except NexusPrivacyPreferenceCorrupt:
            return
        raise AssertionError("corrupt preference data must fail closed, not coerce to a boolean")
    asyncio.run(scenario())
