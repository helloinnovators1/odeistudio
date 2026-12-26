"""Mongo-backed MAC-managed synthetic demo-data lifecycle."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pymongo import ASCENDING

from odei_api.services.demo_fixtures import DEMO_FIXTURES, DEMO_MARKER


class DemoDataError(ValueError):
    """Invalid demo data operation."""


class MongoDemoDataStore:
    def __init__(self, settings_collection: Any, fixtures_collection: Any):
        self.settings = settings_collection
        self.fixtures = fixtures_collection

    async def initialize(self) -> None:
        await self.settings.create_index([("_id", ASCENDING)], unique=True)
        await self.fixtures.create_index([("demo_marker", ASCENDING), ("kind", ASCENDING)])

    async def get_state(self, *, session: Any = None) -> dict[str, Any]:
        state = await self.settings.find_one({"_id": "demo-data-settings"}, session=session)
        if state is None:
            state = {"_id": "demo-data-settings", "enabled": False, "hidden": False, "seeded": False, "updated_at": None}
        for field in ("enabled", "hidden"):
            value = state.get(field, False)
            if type(value) is not bool:
                raise DemoDataError(f"The persisted {field} setting is not a Boolean.")
        count = await self.fixtures.count_documents({"demo_marker": DEMO_MARKER}, session=session)
        return {
            "enabled": state.get("enabled", False),
            "hidden": state.get("hidden", False),
            "seeded": count > 0,
            "fixture_count": count,
            "updated_at": state.get("updated_at"),
        }

    async def list_fixtures(self, *, session: Any = None) -> list[dict[str, Any]]:
        cursor = self.fixtures.find({"demo_marker": DEMO_MARKER}, session=session).sort("_id", ASCENDING)
        return await cursor.to_list(length=100)

    async def seed(self, *, session: Any = None) -> int:
        for item in DEMO_FIXTURES:
            await self.fixtures.replace_one({"_id": item["_id"], "demo_marker": DEMO_MARKER}, item, upsert=True, session=session)
        await self.settings.update_one(
            {"_id": "demo-data-settings"},
            {"$set": {"seeded": True, "updated_at": datetime.now(timezone.utc)}},
            upsert=True, session=session,
        )
        return len(DEMO_FIXTURES)

    async def update_settings(self, *, enabled: bool | None, hidden: bool | None, session: Any = None) -> dict[str, Any]:
        if enabled is not None and type(enabled) is not bool:
            raise DemoDataError("The enabled setting must be a Boolean or None.")
        if hidden is not None and type(hidden) is not bool:
            raise DemoDataError("The hidden setting must be a Boolean or None.")

        current = await self.get_state(session=session)
        if enabled is True and not current["seeded"]:
            raise DemoDataError("Seed synthetic demo data before enabling it.")
        updates: dict[str, Any] = {"updated_at": datetime.now(timezone.utc)}
        if enabled is not None:
            updates["enabled"] = enabled
        if hidden is not None:
            updates["hidden"] = hidden
        await self.settings.update_one(
            {"_id": "demo-data-settings"}, {"$set": updates}, upsert=True, session=session,
        )
        return await self.get_state(session=session)

    async def remove(self, *, session: Any = None) -> int:
        result = await self.fixtures.delete_many({"demo_marker": DEMO_MARKER}, session=session)
        await self.settings.update_one(
            {"_id": "demo-data-settings"},
            {"$set": {"enabled": False, "hidden": True, "seeded": False, "updated_at": datetime.now(timezone.utc)}},
            upsert=True, session=session,
        )
        return int(result.deleted_count)
