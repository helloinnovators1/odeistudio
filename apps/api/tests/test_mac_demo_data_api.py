"""Route-level tests for MAC synthetic demo-data governance."""
from __future__ import annotations

import json

from fastapi import FastAPI
from fastapi.testclient import TestClient

from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.demo_fixtures import DEMO_FIXTURES, DEMO_MARKER, validate_demo_fixtures
from odei_api.services.mac_demo_data_api import router

ISSUER = "https://identity.example.test/"


class FakeAudit:
    def __init__(self): self.events = []
    async def append(self, **event): self.events.append(event)


class FakeDemoStore:
    def __init__(self):
        self.state = {"enabled": False, "hidden": False, "seeded": False, "fixture_count": 0, "updated_at": None}
    async def get_state(self, **_kwargs): return dict(self.state)
    async def list_fixtures(self, **_kwargs): return [dict(item) for item in DEMO_FIXTURES] if self.state["seeded"] else []
    async def seed(self, **_kwargs):
        self.state.update({"seeded": True, "fixture_count": 6})
        return 6
    async def update_settings(self, *, enabled, hidden, **_kwargs):
        if enabled is True and not self.state["seeded"]:
            from odei_api.services.demo_data_store import DemoDataError
            raise DemoDataError("Seed synthetic demo data before enabling it.")
        if enabled is not None: self.state["enabled"] = enabled
        if hidden is not None: self.state["hidden"] = hidden
        return dict(self.state)
    async def remove(self, **_kwargs):
        count = self.state["fixture_count"]
        self.state.update({"enabled": False, "hidden": True, "seeded": False, "fixture_count": 0})
        return count


class Session:
    async def __aenter__(self): return self
    async def __aexit__(self, *_args): return False
    async def with_transaction(self, callback): return await callback(self)


class Client:
    def start_session(self): return Session()


def client(monkeypatch, roles):
    principal = Principal(subject="operator", issuer=ISSUER)
    registry = json.dumps([{"issuer": ISSUER, "subject": "operator", "roles": list(roles)}])
    import odei_api.services.mac_demo_data_api as api
    monkeypatch.setattr(api, "get_settings", lambda: type("Settings", (), {"mac_platform_operators_json": registry})())
    app = FastAPI()
    app.include_router(router)
    app.state.demo_data_store = FakeDemoStore()
    app.state.audit_event_store = FakeAudit()
    app.state.mongo_database = type("DB", (), {"client": Client()})()
    app.dependency_overrides[get_current_principal] = lambda: principal
    return TestClient(app), app.state.demo_data_store, app.state.audit_event_store


def test_demo_data_read_and_mutation_are_mac_role_controlled_and_audited(monkeypatch):
    api, store, audit = client(monkeypatch, ["platform_owner"])
    assert api.get("/api/v1/mac/demo-data").status_code == 200
    assert api.post("/api/v1/mac/demo-data/seed").status_code == 200
    assert api.patch("/api/v1/mac/demo-data", json={"enabled": True}).json()["demo_data"]["enabled"]
    assert api.patch("/api/v1/mac/demo-data", json={"hidden": True}).json()["demo_data"]["hidden"]
    validation = api.get("/api/v1/mac/demo-data/validate").json()["demo_data"]
    assert validation["valid"] is True
    assert validation["source"] == "persisted"
    assert validation["fixture_count"] == 6
    assert validation["module_counts"] == {"execution": 1, "incident": 1, "project": 2, "task": 2}
    assert all(check["passed"] for check in validation["checks"])
    preview = api.get("/api/v1/mac/demo-data/fixtures").json()["demo_data"]
    assert len(preview["fixtures"]) == 6
    assert all(item["demo_marker"] == DEMO_MARKER for item in preview["fixtures"])
    assert preview["configured_visible"] is False and preview["enabled"] is True and preview["hidden"] is True
    removed = api.delete("/api/v1/mac/demo-data").json()["demo_data"]
    assert removed["removed_count"] == 6
    assert removed["enabled"] is False and removed["hidden"] is True
    assert store.state["fixture_count"] == 0
    assert [event["action"] for event in audit.events] == [
        "mac.demo_data.read", "mac.demo_data.seed", "mac.demo_data.settings.update",
        "mac.demo_data.settings.update", "mac.demo_data.validate", "mac.demo_data.preview", "mac.demo_data.remove",
    ]


def test_read_only_auditor_cannot_mutate_demo_data(monkeypatch):
    api, _store, audit = client(monkeypatch, ["read_only_auditor"])
    assert api.get("/api/v1/mac/demo-data").status_code == 200
    assert api.get("/api/v1/mac/demo-data/fixtures").status_code == 200
    validation = api.get("/api/v1/mac/demo-data/validate").json()["demo_data"]
    assert validation["valid"] is True and validation["source"] == "template"
    assert api.post("/api/v1/mac/demo-data/seed").status_code == 403
    assert api.patch("/api/v1/mac/demo-data", json={"hidden": True}).status_code == 403
    assert api.delete("/api/v1/mac/demo-data").status_code == 403
    denied = [event for event in audit.events if event["outcome"] == "denied"]
    assert len(denied) == 3
    assert all(event["action"] == "mac.demo_data.authorization" for event in denied)
    assert len(audit.events) == 6  # three successful reads and three denied mutations


def test_enable_requires_seed_and_rejects_empty_settings(monkeypatch):
    api, _store, _audit = client(monkeypatch, ["platform_owner"])
    assert api.patch("/api/v1/mac/demo-data", json={"enabled": True}).status_code == 409
    assert api.patch("/api/v1/mac/demo-data", json={}).status_code == 422
    assert api.patch("/api/v1/mac/demo-data", json={"enabled": "true"}).status_code == 422


def test_fixture_validator_detects_marker_and_relationship_errors():
    invalid = [dict(DEMO_FIXTURES[0]), dict(DEMO_FIXTURES[2])]
    invalid[0]["demo_marker"] = "untrusted-marker"
    invalid[1]["project_id"] = "missing-project"
    invalid[0]["metadata"] = {"api_key": "synthetic-but-forbidden-field"}
    report = validate_demo_fixtures(invalid)
    assert report["valid"] is False
    assert report["fixture_count"] == 2
    assert not report["checks"][0]["passed"]
    assert not report["checks"][4]["passed"]
    assert not report["checks"][6]["passed"]

def test_fixture_validator_fails_closed_on_malformed_unhashable_fields():
    invalid = [dict(DEMO_FIXTURES[0]), dict(DEMO_FIXTURES[2])]
    invalid[0]["_id"] = {"unexpected": "object"}
    invalid[1]["project_id"] = ["not", "a", "project-id"]
    invalid[1]["status"] = ["not", "a", "status"]
    invalid.append({"_id": "demo-malformed", "demo_marker": DEMO_MARKER, "kind": ["task"]})
    report = validate_demo_fixtures(invalid)
    assert report["valid"] is False
    assert not report["checks"][0]["passed"]
    assert not report["checks"][1]["passed"]
    assert not report["checks"][3]["passed"]
    assert not report["checks"][4]["passed"]


def test_fixture_validator_rejects_boolean_execution_duration_and_obfuscated_secret_keys():
    invalid = [dict(item) for item in DEMO_FIXTURES]
    execution = next(item for item in invalid if item["kind"] == "execution")
    execution["duration_seconds"] = True
    invalid[0]["metadata"] = {"nested": [{"refreshToken": "synthetic-secret"}]}
    report = validate_demo_fixtures(invalid)
    assert report["valid"] is False
    assert not report["checks"][5]["passed"]
    assert not report["checks"][6]["passed"]
