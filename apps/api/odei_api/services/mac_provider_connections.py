"""Persistent MAC provider connection inventory.

Only non-secret connection intent and verified-safe metadata are stored here.
OAuth tokens, API keys and passwords must live in a dedicated vault and are
intentionally not accepted by this store or its API.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pymongo import ASCENDING, DESCENDING

_PROVIDER = re.compile(r"^[a-z][a-z0-9-]{1,63}$")
_LABEL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._:/()-]{0,79}$")
_ACTOR = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@/-]{0,127}$")
_SUPPORTED = frozenset({
    "vercel", "namecheap", "bluehost", "cpanel", "digitalocean",
    "aws", "google-cloud", "cloudflare", "render", "flyio", "railway", "azure",
})


class MacProviderConnectionError(ValueError):
    """Invalid provider connection request."""


class MacProviderConnectionConflict(RuntimeError):
    """Provider connection identity conflicts with existing metadata."""


class MongoMacProviderConnectionStore:
    """Durable inventory of provider connection intents, not provider credentials."""

    def __init__(self, collection: Any):
        self.collection = collection

    async def initialize(self) -> None:
        await self.collection.create_index(
            [("provider", ASCENDING), ("label_normalized", ASCENDING)],
            unique=True, name="mac_provider_label_unique",
        )
        await self.collection.create_index(
            [("connection_state", ASCENDING), ("updated_at", DESCENDING)],
            name="mac_provider_connection_state",
        )

    async def list_connections(self) -> list[dict[str, Any]]:
        cursor = self.collection.find(
            {},
            {"_id": 0, "vault_reference": 0, "access_token": 0, "refresh_token": 0,
             "api_key": 0, "password": 0, "credential": 0},
        ).sort([("provider", ASCENDING), ("created_at", DESCENDING)])
        return [item async for item in cursor]

    async def request_connection(
        self, *, provider: str, label: str, actor: str, session: Any | None = None,
    ) -> dict[str, Any]:
        if not isinstance(provider, str) or provider not in _SUPPORTED:
            raise MacProviderConnectionError("Provider is not in the MAC candidate catalogue")
        if not isinstance(label, str) or not _LABEL.fullmatch(label.strip()):
            raise MacProviderConnectionError("Connection label is invalid")
        if not isinstance(actor, str) or not _ACTOR.fullmatch(actor):
            raise MacProviderConnectionError("Verified operator identity is invalid")
        normalized = label.strip().casefold()
        now = datetime.now(timezone.utc)
        record = {
            "_id": uuid4().hex,
            "provider": provider,
            "label": label.strip(),
            "label_normalized": normalized,
            "connection_state": "authorization_required",
            "adapter_status": "not_verified",
            "capabilities_verified": [],
            "credential_storage": "not_configured",
            "credential_values_stored": False,
            "created_by": actor,
            "created_at": now,
            "updated_at": now,
            "last_validated_at": None,
            "last_error_code": None,
        }
        try:
            await self.collection.insert_one(record, session=session)
        except Exception as exc:
            if type(exc).__name__ == "DuplicateKeyError":
                raise MacProviderConnectionConflict(
                    "A connection with this provider and label already exists"
                ) from exc
            raise
        record.pop("_id", None)
        record.pop("label_normalized", None)
        return record
