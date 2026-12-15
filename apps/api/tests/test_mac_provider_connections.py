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
