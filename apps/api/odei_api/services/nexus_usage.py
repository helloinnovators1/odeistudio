"""Durable, privacy-minimal provider token usage ledger for NEXUS."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pymongo.errors import DuplicateKeyError


class NexusUsageError(ValueError):
    """Usage evidence is invalid or cannot be persisted."""


class MongoNexusUsageStore:
    def __init__(self, collection: Any):
        self._collection = collection

    async def initialize(self) -> None:
        await self._collection.create_index([("request_id", 1)], unique=True)
        await self._collection.create_index([
            ("organization_id", 1), ("project_id", 1),
            ("owner_issuer", 1), ("owner_subject", 1), ("created_at", -1),
        ])

    async def record_provider_usage(
        self, *, request_id: str, organization_id: str, project_id: str,
        owner_issuer: str, owner_subject: str, conversation_id: str,
        model: str, input_tokens: int, output_tokens: int, total_tokens: int,
    ) -> dict[str, Any]:
        counts = (input_tokens, output_tokens, total_tokens)
        if (
            not request_id or len(request_id) > 128
            or not all(isinstance(value, str) and value.strip() for value in (
                organization_id, project_id, owner_issuer, owner_subject,
                conversation_id, model,
            ))
            or any(type(value) is not int or value < 0 for value in counts)
            or total_tokens < input_tokens + output_tokens
        ):
            raise NexusUsageError("Provider usage evidence is invalid")
        document = {
            "request_id": request_id,
            "organization_id": organization_id,
            "project_id": project_id,
            "owner_issuer": owner_issuer,
            "owner_subject": owner_subject,
            "conversation_id": conversation_id,
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "source": "provider_response",
            "created_at": datetime.now(timezone.utc),
        }
        try:
            await self._collection.insert_one(document)
            return document
        except DuplicateKeyError:
            existing = await self._collection.find_one({"request_id": request_id})
            if existing is None or any(
                existing.get(key) != document[key]
                for key in (
                    "organization_id", "project_id", "owner_issuer",
                    "owner_subject", "conversation_id", "model",
                    "input_tokens", "output_tokens", "total_tokens",
                )
            ):
                raise NexusUsageError("Usage request ID conflicts with another owner")
            return existing

    async def list_for_owner(
        self, *, organization_id: str, project_id: str,
        owner_issuer: str, owner_subject: str, limit: int = 50,
    ) -> list[dict[str, Any]]:
        if type(limit) is not int or not 1 <= limit <= 100:
            raise NexusUsageError("Usage page size is invalid")
        cursor = self._collection.find(
            {
                "organization_id": organization_id,
                "project_id": project_id,
                "owner_issuer": owner_issuer,
                "owner_subject": owner_subject,
            },
            {"_id": 0},
        ).sort("created_at", -1).limit(limit)
        return await cursor.to_list(length=limit)


    async def totals_for_owner(
        self, *, organization_id: str, project_id: str,
        owner_issuer: str, owner_subject: str,
    ) -> dict[str, int]:
        """Return unbounded ledger totals for one exact project principal."""
        scope = {
            "organization_id": organization_id,
            "project_id": project_id,
            "owner_issuer": owner_issuer,
            "owner_subject": owner_subject,
        }
        cursor = self._collection.aggregate([
            {"$match": scope},
            {"$group": {
                "_id": None,
                "request_count": {"$sum": 1},
                "input_tokens": {"$sum": "$input_tokens"},
                "output_tokens": {"$sum": "$output_tokens"},
                "total_tokens": {"$sum": "$total_tokens"},
            }},
        ])
        rows = await cursor.to_list(length=1)
        if not rows:
            return {
                "request_count": 0, "input_tokens": 0,
                "output_tokens": 0, "total_tokens": 0,
            }
        row = rows[0]
        totals = {
            key: row.get(key, 0)
            for key in ("request_count", "input_tokens", "output_tokens", "total_tokens")
        }
        if any(type(value) is not int or value < 0 for value in totals.values()):
            raise NexusUsageError("Usage ledger totals are invalid")
        return totals
