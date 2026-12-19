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
