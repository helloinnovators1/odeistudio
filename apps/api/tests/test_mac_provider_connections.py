import base64
import os

import pytest

from odei_api.services.mac_provider_connections import (
    CredentialCipher,
    ProviderConnectionError,
    owner_fingerprint,
)


def _key():
    return base64.b64encode(os.urandom(32)).decode("ascii")


def test_credential_cipher_round_trips_with_record_bound_associated_data():
    cipher = CredentialCipher(_key())
    envelope = cipher.encrypt(
        "vercel-token-never-return-this",
        associated_data="connection|org|owner|staging|vercel",
    )
    assert "vercel-token-never-return-this" not in envelope
    assert cipher.decrypt(
        envelope, associated_data="connection|org|owner|staging|vercel",
    ) == "vercel-token-never-return-this"


def test_credential_cipher_rejects_ciphertext_replay_across_connection_scope():
    cipher = CredentialCipher(_key())
    envelope = cipher.encrypt("secret-token", associated_data="connection-a|org-a")
    with pytest.raises(ProviderConnectionError):
        cipher.decrypt(envelope, associated_data="connection-b|org-a")


def test_credential_cipher_rejects_tampered_envelope():
    cipher = CredentialCipher(_key())
    envelope = cipher.encrypt("secret-token", associated_data="connection|org")
    raw = bytearray(base64.urlsafe_b64decode(envelope.encode("ascii")))
    raw[-1] ^= 1
    tampered = base64.urlsafe_b64encode(raw).decode("ascii")
    with pytest.raises(ProviderConnectionError):
        cipher.decrypt(tampered, associated_data="connection|org")


def test_credential_cipher_requires_exactly_32_bytes():
    with pytest.raises(ValueError, match="32 bytes"):
        CredentialCipher(base64.b64encode(b"short").decode("ascii"))


def test_owner_fingerprint_is_issuer_scoped():
    assert owner_fingerprint("https://issuer-a.example", "same-user") != owner_fingerprint(
        "https://issuer-b.example", "same-user"
    )


def test_public_connection_projection_never_exposes_credential_fields():
    from datetime import datetime, timezone

    record = {
        "connection_id": "c" * 32,
        "organization_id": "org-1",
        "owner_id": "owner-hash",
        "environment": "staging",
        "provider": "vercel",
        "account_id": "user-1",
        "account_username": "odei",
        "resource_id": "prj_12345678",
        "resource_name": "odei-studio",
        "status": "authenticated",
        "capabilities": ["project_read"],
        "deployment_permission_verified": False,
        "credential_version": 1,
        "credential_envelope": "encrypted-payload",
        "last_health_check": datetime.now(timezone.utc),
        "last_health_error": None,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
        "revoked_at": None,
    }
    from odei_api.services.mac_provider_connections import MongoProviderConnectionStore

    public = MongoProviderConnectionStore.public_record(record)
    assert "credential_envelope" not in public
    assert "owner_id" not in public
    assert public["deployment_permission_verified"] is False



@pytest.mark.asyncio
async def test_connection_store_persists_ciphertext_and_scopes_worker_resolution():
    from copy import deepcopy

    from odei_api.services.mac_provider_connections import (
        MongoProviderConnectionStore,
        ProviderConnectionNotFound,
    )

    class MemoryCollection:
        def __init__(self):
            self.records = []

        async def create_index(self, *_args, **_kwargs):
            return "index"

        async def insert_one(self, record, **_kwargs):
            self.records.append(deepcopy(record))

        async def find_one(self, query, **_kwargs):
            for record in self.records:
                if all(record.get(key) == value for key, value in query.items()):
                    return deepcopy(record)
            return None

    collection = MemoryCollection()
    store = MongoProviderConnectionStore(
        collection, encryption_key_b64=_key(),
    )
    await store.initialize()
    public = await store.create(
        organization_id="org-123", owner_id="owner-hash",
        environment="staging", provider="vercel",
        account_id="user-123", account_username="odei",
        resource_id="prj_12345678", resource_name="odei-studio",
        credential="provider-token-not-plaintext",
        capabilities=["account_identity", "project_read"],
    )
    stored = collection.records[0]
    assert "provider-token-not-plaintext" not in repr(stored)
    assert stored["credential_envelope"] != "provider-token-not-plaintext"
    assert "credential_envelope" not in public
    assert await store.get_worker_credential(
        public["connection_id"], organization_id="org-123",
        environment="staging", provider="vercel",
    ) == "provider-token-not-plaintext"
    with pytest.raises(ProviderConnectionNotFound):
        await store.get_worker_credential(
            public["connection_id"], organization_id="another-org",
            environment="staging", provider="vercel",
        )
    with pytest.raises(ProviderConnectionNotFound):
        await store.get_worker_credential(
            public["connection_id"], organization_id="org-123",
            environment="production", provider="vercel",
        )



def test_provider_connection_api_requires_server_assigned_provider_permission(monkeypatch):
    import json
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from odei_api.security.auth import Principal, get_current_principal
    from odei_api.services import mac_provider_connections_api as api

    principal = Principal(subject="auditor-1", issuer="https://identity.example.test/")
    registry = json.dumps([{
        "issuer": principal.issuer, "subject": principal.subject,
        "roles": ["read_only_auditor"],
    }])
    monkeypatch.setattr(api, "get_settings",
                        lambda: type("Settings", (), {"mac_platform_operators_json": registry})())

    class Audit:
        def __init__(self): self.events = []
        async def append(self, **event): self.events.append(event)

    app = FastAPI()
    app.include_router(api.router)
    audit = Audit()
    app.state.audit_event_store = audit
    app.dependency_overrides[get_current_principal] = lambda: principal
    response = TestClient(app).post(
        "/api/v1/mac/provider-connections/staging/vercel",
        json={"organization_id": "org-123", "credential": "never-store-in-browser",
              "project_id": "prj_12345678"},
    )
    assert response.status_code == 403
    assert audit.events[0]["action"] == "mac.provider_connection.authorization"
    assert audit.events[0]["outcome"] == "denied"


def test_vercel_connection_api_stores_secret_and_returns_redacted_record(monkeypatch):
    import json
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from odei_api.security.auth import Principal, get_current_principal
    from odei_api.services import mac_provider_connections_api as api

    principal = Principal(subject="owner-1", issuer="https://identity.example.test/")
    registry = json.dumps([{
        "issuer": principal.issuer, "subject": principal.subject,
        "roles": ["platform_owner"],
    }])
    monkeypatch.setattr(api, "get_settings",
                        lambda: type("Settings", (), {"mac_platform_operators_json": registry})())

    class Audit:
        def __init__(self): self.events = []
        async def append(self, **event): self.events.append(event)

    class Database:
        def __getitem__(self, _name): return object()

    class Store:
        def __init__(self): self.arguments = None
        async def create(self, **kwargs):
            self.arguments = kwargs
            return {
                "connection_id": "a" * 32, "organization_id": kwargs["organization_id"],
                "environment": kwargs["environment"], "provider": kwargs["provider"],
                "account_id": kwargs["account_id"], "account_username": kwargs["account_username"],
                "resource_id": kwargs["resource_id"], "resource_name": kwargs["resource_name"],
                "status": "authenticated", "capabilities": kwargs["capabilities"],
                "deployment_permission_verified": False, "credential_version": 1,
                "last_health_check": None, "last_health_error": None,
                "created_at": None, "updated_at": None, "revoked_at": None,
            }

    async def probe(_credential, _project_id):
        return {"account_id": "vercel-user", "username": "odei",
                "selected_project": {"id": "prj_12345678", "name": "odei-studio"}}

    async def membership(*_args, **_kwargs):
        return {"organization_id": "org-123", "role": "owner"}

    monkeypatch.setattr(api, "_probe_vercel", probe)
    monkeypatch.setattr(api, "require_organization_membership", membership)
    app = FastAPI()
    app.include_router(api.router)
    audit = Audit()
    store = Store()
    app.state.audit_event_store = audit
    app.state.mac_provider_connection_store = store
    app.state.mongo_database = Database()
    app.dependency_overrides[get_current_principal] = lambda: principal
    secret = "provider-secret-never-return-this"
    response = TestClient(app).post(
        "/api/v1/mac/provider-connections/staging/vercel",
        json={"organization_id": "org-123", "credential": secret,
              "project_id": "prj_12345678"},
    )
    assert response.status_code == 201
    assert store.arguments["credential"] == secret
    assert secret not in response.text
    assert response.json()["connection"]["deployment_permission_verified"] is False
    assert audit.events[-1]["action"] == "mac.provider_connection.create"
    assert audit.events[-1]["outcome"] == "success"



def test_vercel_discovery_returns_projects_without_persisting_credential(monkeypatch):
    import json
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from odei_api.security.auth import Principal, get_current_principal
    from odei_api.services import mac_provider_connections_api as api

    principal = Principal(subject="owner-2", issuer="https://identity.example.test/")
    registry = json.dumps([{
        "issuer": principal.issuer, "subject": principal.subject,
        "roles": ["platform_owner"],
    }])
    monkeypatch.setattr(api, "get_settings",
                        lambda: type("Settings", (), {"mac_platform_operators_json": registry})())

    class Audit:
        def __init__(self): self.events = []
        async def append(self, **event): self.events.append(event)

    class Database:
        def __getitem__(self, _name): return object()

    class Store:
        pass

    class Adapter:
        async def inspect_account(self, credential):
            assert credential == "temporary-provider-token"
            return {
                "account_id": "vercel-user", "username": "odei",
                "projects": [{"id": "prj_12345678", "name": "odei-studio"}],
                "project_inventory_truncated": False,
                "deployment_permission_verified": False,
            }

    monkeypatch.setattr(api, "VercelProviderAdapter", Adapter)
    monkeypatch.setattr(api, "require_organization_membership",
                        lambda *_args, **_kwargs: _membership_result())

    app = FastAPI()
    app.include_router(api.router)
    audit = Audit()
    app.state.audit_event_store = audit
    app.state.mac_provider_connection_store = Store()
    app.state.mongo_database = Database()
    app.dependency_overrides[get_current_principal] = lambda: principal
    response = TestClient(app).post(
        "/api/v1/mac/provider-connections/staging/vercel/discover",
        json={"organization_id": "org-123", "credential": "temporary-provider-token"},
    )
    assert response.status_code == 200
    assert response.json()["projects"] == [{"id": "prj_12345678", "name": "odei-studio"}]
    assert "temporary-provider-token" not in response.text
    assert audit.events[-1]["action"] == "mac.provider_connection.discover"
    assert audit.events[-1]["outcome"] == "success"


async def _membership_result():
    return {"organization_id": "org-123", "role": "owner"}



@pytest.mark.asyncio
async def test_connection_rotation_health_and_revocation_lifecycle():
    from copy import deepcopy
    from types import SimpleNamespace

    from odei_api.services.mac_provider_connections import (
        MongoProviderConnectionStore,
        ProviderConnectionNotFound,
    )

    class MemoryCollection:
        def __init__(self): self.records = []
        async def create_index(self, *_args, **_kwargs): return "index"
        async def insert_one(self, record, **_kwargs): self.records.append(deepcopy(record))
        async def find_one(self, query, **_kwargs):
            for record in self.records:
                matches = True
                for key, expected in query.items():
                    if isinstance(expected, dict) and "$in" in expected:
                        matches = matches and record.get(key) in expected["$in"]
                    else:
                        matches = matches and record.get(key) == expected
                if matches: return deepcopy(record)
            return None
        async def update_one(self, query, update, **_kwargs):
            for record in self.records:
                matches = True
                for key, expected in query.items():
                    if isinstance(expected, dict) and "$in" in expected:
                        matches = matches and record.get(key) in expected["$in"]
                    else:
                        matches = matches and record.get(key) == expected
                if matches:
                    record.update(deepcopy(update["$set"]))
                    return SimpleNamespace(modified_count=1)
            return SimpleNamespace(modified_count=0)

    collection = MemoryCollection()
    store = MongoProviderConnectionStore(collection, encryption_key_b64=_key())
    await store.initialize()
    connection = await store.create(
        organization_id="org-123", owner_id="owner-hash", environment="staging",
        provider="vercel", account_id="user-123", account_username="odei",
        resource_id="prj_12345678", resource_name="odei-studio",
        credential="old-provider-token", capabilities=["project_read"],
    )
    connection_id = connection["connection_id"]
    assert await store.mark_deployment_permission_verified(
        connection_id, organization_id="org-123", environment="staging",
        provider="vercel", credential="old-provider-token",
    )
    rotated = await store.rotate(
        connection_id, organization_id="org-123", owner_id="owner-hash",
        environment="staging", credential="new-provider-token",
        account_id="user-123", resource_id="prj_12345678",
    )
    assert rotated["credential_version"] == 2
    assert rotated["deployment_permission_verified"] is False
    assert await store.mark_deployment_permission_verified(
        connection_id, organization_id="org-123", environment="staging",
        provider="vercel", credential="old-provider-token",
    ) is False
    assert await store.mark_deployment_permission_verified(
        connection_id, organization_id="org-123", environment="staging",
        provider="vercel", credential="new-provider-token",
    )
    assert await store.get_worker_credential(
        connection_id, organization_id="org-123", environment="staging", provider="vercel",
    ) == "new-provider-token"
    degraded = await store.record_health(
        connection_id, organization_id="org-123", owner_id="owner-hash",
        environment="staging", healthy=False, error_code="provider_probe_failed",
    )
    assert degraded["status"] == "degraded"
    assert degraded["deployment_permission_verified"] is False
    assert await store.get_credential(
        connection_id, organization_id="org-123", owner_id="owner-hash",
        environment="staging", provider="vercel",
    ) == "new-provider-token"
    recovered = await store.record_health(
        connection_id, organization_id="org-123", owner_id="owner-hash",
        environment="staging", healthy=True,
    )
    assert recovered["status"] == "authenticated"
    assert recovered["deployment_permission_verified"] is False
    revoked = await store.revoke(
        connection_id, organization_id="org-123", owner_id="owner-hash",
        environment="staging",
    )
    assert revoked["status"] == "revoked"
    assert collection.records[0]["credential_envelope"] is None
    with pytest.raises(ProviderConnectionNotFound):
        await store.get_worker_credential(
            connection_id, organization_id="org-123", environment="staging", provider="vercel",
        )
