"""Route tests for authenticated MAC deployment-readiness preflight."""
import importlib
import json

from fastapi import FastAPI
from fastapi.testclient import TestClient

from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.mac_readiness_api import router


class Audit:
    def __init__(self, fail=False):
        self.events = []
        self.fail = fail

    async def append(self, **event):
        if self.fail:
            raise RuntimeError("audit unavailable")
        self.events.append(event)


class Transaction:
    def __init__(self, app_state):
        self.app_state = app_state

    async def __aenter__(self):
        self.records = list(self.app_state.mac_provider_connection_store.records)
        self.events = list(self.app_state.audit_event_store.events)
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        if exc_type is not None:
            self.app_state.mac_provider_connection_store.records[:] = self.records
            self.app_state.audit_event_store.events[:] = self.events
        return False


class Session:
    def __init__(self, app_state):
        self.app_state = app_state

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    def start_transaction(self):
        return Transaction(self.app_state)


class MongoClient:
    def __init__(self, app_state):
        self.app_state = app_state

    def start_session(self):
        return Session(self.app_state)


def client(monkeypatch, *, roles=("read_only_auditor",), audit=None):
    module = importlib.import_module("odei_api.services.mac_readiness_api")
    principal = Principal(subject="operator-1", issuer="https://identity.example.test/")
    registry = json.dumps([{
        "issuer": principal.issuer, "subject": principal.subject, "roles": list(roles),
    }])
    monkeypatch.setattr(
        module, "get_settings",
        lambda: type("Settings", (), {"mac_platform_operators_json": registry})(),
    )
    app = FastAPI()
    app.include_router(router)
    app.state.audit_event_store = audit or Audit()
    app.state.mac_provider_connection_store = ProviderStore()
    app.state.mongo_client = MongoClient(app.state)
    app.dependency_overrides[get_current_principal] = lambda: principal
    return TestClient(app), app.state.audit_event_store


def test_preflight_is_authenticated_audited_and_does_not_contact_provider(monkeypatch):
    http, audit = client(monkeypatch)
    response = http.post("/api/v1/mac/deployment-readiness/preflight", json={
        "environment": "staging", "service": "api", "provider": "vercel",
        "source_commit": "abcdef0123456789",
    })
    assert response.status_code == 200
    report = response.json()["readiness"]
    assert report["mode"] == "offline_credentialless"
    assert report["provider_account_contacted"] is False
    assert report["deployable"] is False
    assert audit.events[0]["action"] == "mac.deployment_readiness.preflight"
    assert audit.events[0]["outcome"] == "success"


def test_preflight_rejects_unknown_request_fields(monkeypatch):
    http, _audit = client(monkeypatch)
    response = http.post("/api/v1/mac/deployment-readiness/preflight", json={
        "environment": "staging", "service": "api", "provider": "vercel",
        "source_commit": "abcdef0123456789", "credential": "must-not-be-accepted",
    })
    assert response.status_code == 422


def test_preflight_fails_closed_when_audit_storage_is_unavailable(monkeypatch):
    http, _audit = client(monkeypatch, audit=Audit(fail=True))
    response = http.post("/api/v1/mac/deployment-readiness/preflight", json={
        "environment": "staging", "service": "api", "provider": "vercel",
        "source_commit": "abcdef0123456789",
    })
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "MAC_AUDIT_UNAVAILABLE"


def test_provider_catalogue_never_claims_connected_or_operational_adapters(monkeypatch):
    http, audit = client(monkeypatch)
    response = http.get("/api/v1/mac/deployment-readiness/providers/catalogue")
    assert response.status_code == 200
    body = response.json()
    assert body["catalogue_status"] == "candidate_only"
    assert body["operations_enabled"] is False
    providers = {item["provider"]: item for item in body["providers"]}
    assert {"vercel", "namecheap", "bluehost"} <= set(providers)
    assert all(item["connection_state"] == "requires_connection" for item in providers.values())
    assert all(item["adapter_status"] == "not_verified" for item in providers.values())
    assert audit.events[0]["action"] == "mac.provider_catalogue.read"


class ProviderStore:
    def __init__(self):
        self.records = []

    async def list_connections(self):
        return list(self.records)

    async def request_connection(self, *, provider, label, actor, session=None):
        from datetime import datetime, timezone
        if provider not in {"vercel", "namecheap", "bluehost"}:
            from odei_api.services.mac_provider_connections import MacProviderConnectionError
            raise MacProviderConnectionError("Provider is not in the MAC candidate catalogue")
        if any(item["provider"] == provider and item["label"].casefold() == label.casefold()
               for item in self.records):
            from odei_api.services.mac_provider_connections import MacProviderConnectionConflict
            raise MacProviderConnectionConflict("Duplicate")
        record = {
            "provider": provider, "label": label,
            "connection_state": "authorization_required",
            "adapter_status": "not_verified", "credential_values_stored": False,
            "created_by": actor, "created_at": datetime.now(timezone.utc),
        }
        self.records.append(record)
        return record


def test_provider_connection_intent_is_persisted_as_disconnected_and_secretless(monkeypatch):
    http, audit = client(monkeypatch, roles=("infrastructure_admin",))
    response = http.post("/api/v1/mac/deployment-readiness/providers/connections", json={
        "provider": "vercel", "label": "Production Vercel",
    })
    assert response.status_code == 201
    record = response.json()["connection"]
    assert record["connection_state"] == "authorization_required"
    assert record["adapter_status"] == "not_verified"
    assert record["credential_values_stored"] is False
    assert audit.events[0]["action"] == "mac.provider_connection.request"
    assert "Production Vercel" not in audit.events[0]["target_id"]


def test_provider_connection_intent_rolls_back_when_audit_fails(monkeypatch):
    http, audit = client(
        monkeypatch, roles=("infrastructure_admin",), audit=Audit(fail=True)
    )
    response = http.post("/api/v1/mac/deployment-readiness/providers/connections", json={
        "provider": "vercel", "label": "Production Vercel",
    })
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "MAC_PROVIDER_TRANSACTION_UNAVAILABLE"
    assert http.app.state.mac_provider_connection_store.records == []
    assert audit.events == []


def test_provider_connection_request_rejects_credentials_and_unknown_fields(monkeypatch):
    http, _audit = client(monkeypatch, roles=("infrastructure_admin",))
    response = http.post("/api/v1/mac/deployment-readiness/providers/connections", json={
        "provider": "vercel", "label": "Production", "api_key": "never-accept",
    })
    assert response.status_code == 422


def test_read_only_operator_cannot_request_provider_connection(monkeypatch):
    http, audit = client(monkeypatch)
    response = http.post("/api/v1/mac/deployment-readiness/providers/connections", json={
        "provider": "vercel", "label": "Production",
    })
    assert response.status_code == 403
    assert audit.events[0]["outcome"] == "denied"


def test_provider_connection_inventory_is_readable_without_secrets(monkeypatch):
    http, audit = client(monkeypatch)
    response = http.get("/api/v1/mac/deployment-readiness/providers/connections")
    assert response.status_code == 200
    assert response.json()["connections"] == []
    assert audit.events[0]["action"] == "mac.provider_connections.list"
