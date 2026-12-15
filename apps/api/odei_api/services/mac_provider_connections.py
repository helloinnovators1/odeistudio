"""Encrypted, owner-scoped MAC provider connection inventory.

Provider credentials are envelope-encrypted with a deployment-owned 256-bit
AES-GCM key. API responses never include ciphertext or plaintext credentials.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from pymongo import ASCENDING


class ProviderConnectionError(ValueError):
    """Invalid provider connection operation."""


class ProviderConnectionNotFound(LookupError):
    """Connection is absent, revoked, or not owned by the caller."""


class CredentialCipher:
    """AES-256-GCM credential envelope with record-bound associated data."""

    def __init__(self, key_b64: str):
        try:
            key = base64.b64decode(key_b64, validate=True)
        except (ValueError, TypeError) as exc:
            raise ValueError("MAC connection encryption key must be valid base64") from exc
        if len(key) != 32:
            raise ValueError("MAC connection encryption key must decode to exactly 32 bytes")
        self._cipher = AESGCM(key)

    def encrypt(self, plaintext: str, *, associated_data: str) -> str:
        if not isinstance(plaintext, str) or not plaintext or len(plaintext) > 16_384:
            raise ProviderConnectionError("Provider credential is missing or too large")
        nonce = os.urandom(12)
        ciphertext = self._cipher.encrypt(nonce, plaintext.encode("utf-8"), associated_data.encode())
        return base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii")

    def decrypt(self, envelope: str, *, associated_data: str) -> str:
        try:
            raw = base64.urlsafe_b64decode(envelope.encode("ascii"))
            if len(raw) < 29:
                raise ValueError("short envelope")
            return self._cipher.decrypt(raw[:12], raw[12:], associated_data.encode()).decode("utf-8")
        except Exception as exc:
            raise ProviderConnectionError("Stored provider credential could not be decrypted") from exc


def owner_fingerprint(issuer: str, subject: str) -> str:
    return hashlib.sha256(f"{issuer}\0{subject}".encode("utf-8")).hexdigest()


class MongoProviderConnectionStore:
    """Mongo-backed encrypted credentials and redacted connection metadata."""

    def __init__(self, collection: Any, *, encryption_key_b64: str):
        self.collection = collection
        self.cipher = CredentialCipher(encryption_key_b64)

    async def initialize(self) -> None:
        await self.collection.create_index(
            [("connection_id", ASCENDING)], unique=True,
            name="mac_provider_connection_id",
        )
        await self.collection.create_index(
            [("organization_id", ASCENDING), ("owner_id", ASCENDING),
             ("environment", ASCENDING), ("provider", ASCENDING),
             ("account_id", ASCENDING), ("resource_id", ASCENDING)],
            unique=True, name="mac_provider_connection_scope",
            partialFilterExpression={"status": {"$in": ["authenticated", "degraded"]}},
        )
        await self.collection.create_index(
            [("organization_id", ASCENDING), ("owner_id", ASCENDING),
             ("environment", ASCENDING), ("status", ASCENDING)],
            name="mac_provider_connection_owner_status",
        )

    @staticmethod
    def _aad(record: dict[str, Any]) -> str:
        return "|".join((record["connection_id"], record["organization_id"],
                         record["owner_id"], record["environment"], record["provider"],
                         record["account_id"], record["resource_id"],
                         str(record["credential_version"])))

    @staticmethod
    def public_record(record: dict[str, Any]) -> dict[str, Any]:
        return {
            "connection_id": record["connection_id"],
            "organization_id": record["organization_id"],
            "environment": record["environment"],
            "provider": record["provider"],
            "account_id": record["account_id"],
            "account_username": record.get("account_username"),
            "resource_id": record["resource_id"],
            "resource_name": record["resource_name"],
            "status": record["status"],
            "capabilities": list(record.get("capabilities", [])),
            "deployment_permission_verified": bool(record.get("deployment_permission_verified")),
            "deployment_permission_verified_at": record.get("deployment_permission_verified_at"),
            "credential_version": record["credential_version"],
            "last_health_check": record.get("last_health_check"),
            "last_health_error": record.get("last_health_error"),
            "created_at": record["created_at"],
            "updated_at": record["updated_at"],
            "revoked_at": record.get("revoked_at"),
        }

    async def create(
        self, *, organization_id: str, owner_id: str, environment: str,
        provider: str, account_id: str, account_username: str | None,
        resource_id: str, resource_name: str, credential: str,
        capabilities: list[str], session: Any | None = None,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        record = {
            "_id": uuid4().hex,
            "connection_id": uuid4().hex,
            "organization_id": organization_id,
            "owner_id": owner_id,
            "environment": environment,
            "provider": provider,
            "account_id": account_id,
            "account_username": account_username,
            "resource_id": resource_id,
            "resource_name": resource_name,
            "status": "authenticated",
            "capabilities": sorted(set(capabilities)),
            "deployment_permission_verified": False,
            "credential_version": 1,
            "credential_envelope": None,
            "last_health_check": now,
            "last_health_error": None,
            "created_at": now,
            "updated_at": now,
            "revoked_at": None,
        }
        record["credential_envelope"] = self.cipher.encrypt(
            credential, associated_data=self._aad(record),
        )
        await self.collection.insert_one(record, session=session)
        return self.public_record(record)

    async def _owned(
        self, connection_id: str, *, organization_id: str, owner_id: str,
        environment: str, session: Any | None = None,
    ) -> dict[str, Any]:
        record = await self.collection.find_one({
            "connection_id": connection_id,
            "organization_id": organization_id,
            "owner_id": owner_id,
            "environment": environment,
        }, session=session)
        if record is None or record.get("status") == "revoked":
            raise ProviderConnectionNotFound("Provider connection does not exist")
        return record

    async def get_worker_credential(
        self, connection_id: str, *, organization_id: str,
        environment: str, provider: str,
    ) -> str:
        """Resolve a connection only for its bound org, provider and environment."""
        record = await self.collection.find_one({
            "connection_id": connection_id,
            "organization_id": organization_id,
            "environment": environment,
            "provider": provider,
            "status": "authenticated",
        })
        if record is None:
            raise ProviderConnectionNotFound("Provider connection is not available to this deployment")
        return self.cipher.decrypt(
            record["credential_envelope"], associated_data=self._aad(record),
        )

    async def get_credential(
        self, connection_id: str, *, organization_id: str,
        owner_id: str, environment: str, provider: str,
    ) -> str:
        record = await self._owned(
            connection_id, organization_id=organization_id,
            owner_id=owner_id, environment=environment,
        )
        if record.get("provider") != provider or record.get("status") not in {"authenticated", "degraded"}:
            raise ProviderConnectionNotFound("Provider connection is not available")
        return self.cipher.decrypt(
            record["credential_envelope"], associated_data=self._aad(record),
        )

    async def list_owned(
        self, *, organization_id: str, owner_id: str, environment: str,
    ) -> list[dict[str, Any]]:
        cursor = self.collection.find({
            "organization_id": organization_id, "owner_id": owner_id,
            "environment": environment,
        }).sort("created_at", -1).limit(100)
        records = await cursor.to_list(length=100)
        return [self.public_record(item) for item in records]

    async def rotate(
        self, connection_id: str, *, organization_id: str, owner_id: str,
        environment: str, credential: str, account_id: str, resource_id: str,
    ) -> dict[str, Any]:
        record = await self._owned(
            connection_id, organization_id=organization_id,
            owner_id=owner_id, environment=environment,
        )
        if record["account_id"] != account_id or record["resource_id"] != resource_id:
            raise ProviderConnectionError("Rotated credential does not match the bound account and project")
        now = datetime.now(timezone.utc)
        version = int(record["credential_version"]) + 1
        envelope = self.cipher.encrypt(
            credential,
            associated_data=self._aad({**record, "credential_version": version}),
        )
        result = await self.collection.update_one(
            {"connection_id": connection_id, "organization_id": organization_id,
             "owner_id": owner_id, "environment": environment,
             "credential_version": record["credential_version"], "status": {"$in": ["authenticated", "degraded"]}},
            {"$set": {"credential_envelope": envelope, "credential_version": version,
                      "status": "authenticated", "deployment_permission_verified": False,
                      "deployment_permission_verified_at": None,
                      "last_health_check": now, "last_health_error": None, "updated_at": now}},
        )
        if result.modified_count != 1:
            raise ProviderConnectionError("Provider credential changed concurrently; retry")
        updated = await self._owned(
            connection_id, organization_id=organization_id,
            owner_id=owner_id, environment=environment,
        )
        return self.public_record(updated)

    async def mark_deployment_permission_verified(
        self, connection_id: str, *, organization_id: str,
        environment: str, provider: str, credential: str,
    ) -> bool:
        """Atomically bind READY evidence to the exact current credential version."""
        record = await self.collection.find_one({
            "connection_id": connection_id, "organization_id": organization_id,
            "environment": environment, "provider": provider, "status": "authenticated",
        })
        if record is None or not isinstance(credential, str) or not credential:
            return False
        current = self.cipher.decrypt(
            record["credential_envelope"], associated_data=self._aad(record),
        )
        if not hmac.compare_digest(current, credential):
            return False
        now = datetime.now(timezone.utc)
        result = await self.collection.update_one(
            {"connection_id": connection_id, "organization_id": organization_id,
             "environment": environment, "provider": provider, "status": "authenticated",
             "credential_version": record["credential_version"]},
            {"$set": {"deployment_permission_verified": True,
                      "deployment_permission_verified_at": now, "updated_at": now}},
        )
        return result.modified_count == 1

    async def record_health(
        self, connection_id: str, *, organization_id: str, owner_id: str,
        environment: str, healthy: bool, error_code: str | None = None,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        updates = {
            "status": "authenticated" if healthy else "degraded",
            "last_health_check": now,
            "last_health_error": None if healthy else error_code,
            "updated_at": now,
        }
        if not healthy:
            updates["deployment_permission_verified"] = False
            updates["deployment_permission_verified_at"] = None
        result = await self.collection.update_one(
            {"connection_id": connection_id, "organization_id": organization_id,
             "owner_id": owner_id, "environment": environment, "status": {"$in": ["authenticated", "degraded"]}},
            {"$set": updates},
        )
        if result.modified_count != 1:
            raise ProviderConnectionNotFound("Provider connection does not exist")
        record = await self._owned(
            connection_id, organization_id=organization_id,
            owner_id=owner_id, environment=environment,
        )
        return self.public_record(record)

    async def revoke(
        self, connection_id: str, *, organization_id: str,
        owner_id: str, environment: str,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        result = await self.collection.update_one(
            {"connection_id": connection_id, "organization_id": organization_id,
             "owner_id": owner_id, "environment": environment, "status": {"$in": ["authenticated", "degraded"]}},
            {"$set": {"status": "revoked", "credential_envelope": None,
                      "deployment_permission_verified": False,
                      "deployment_permission_verified_at": None,
                      "revoked_at": now, "updated_at": now}},
        )
        if result.modified_count != 1:
            raise ProviderConnectionNotFound("Provider connection does not exist")
        record = await self.collection.find_one({"connection_id": connection_id})
        return self.public_record(record)
