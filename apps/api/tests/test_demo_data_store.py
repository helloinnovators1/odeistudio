"""Tests for deterministic, idempotent MAC-managed demo fixture lifecycle."""
from __future__ import annotations

import pytest

from odei_api.services.demo_data_store import DemoDataError, MongoDemoDataStore
from odei_api.services.demo_fixtures import DEMO_FIXTURES, DEMO_MARKER


class FakeCursor:
    def __init__(self, rows): self.rows = list(rows)
    def sort(self, key, direction): self.rows.sort(key=lambda item: item.get(key)); return self
    async def to_list(self, length): return self.rows[:length]


class FakeCollection:
    def __init__(self):
        self.records = {}

    async def create_index(self, *_args, **_kwargs):
        return None

    async def find_one(self, query, **_kwargs):
        return self.records.get(query["_id"])

    def find(self, query, **_kwargs):
        rows = [item for item in self.records.values() if all(item.get(key) == value for key, value in query.items())]
        return FakeCursor(rows)

    async def count_documents(self, query, **_kwargs):
        return sum(1 for item in self.records.values() if item.get("demo_marker") == query.get("demo_marker"))

    async def replace_one(self, query, item, upsert=False, **_kwargs):
        if upsert or query["_id"] in self.records:
            self.records[query["_id"]] = dict(item)

    async def update_one(self, query, update, upsert=False, **_kwargs):
        record = self.records.setdefault(query["_id"], {"_id": query["_id"]}) if upsert else self.records.get(query["_id"])
        if record is not None:
            record.update(update["$set"])

    async def delete_many(self, query, **_kwargs):
        keys = [key for key, item in self.records.items() if item.get("demo_marker") == query.get("demo_marker")]
        for key in keys:
            self.records.pop(key)
        return type("DeleteResult", (), {"deleted_count": len(keys)})()


@pytest.fixture
def store():
    return MongoDemoDataStore(FakeCollection(), FakeCollection())


@pytest.mark.asyncio
async def test_demo_data_disabled_by_default_and_seed_is_repeatable(store):
    state = await store.get_state()
    assert state == {"enabled": False, "hidden": False, "seeded": False, "fixture_count": 0, "updated_at": None}
    assert await store.seed() == len(DEMO_FIXTURES)
    assert await store.seed() == len(DEMO_FIXTURES)
    seeded = await store.get_state()
    assert seeded["fixture_count"] == len(DEMO_FIXTURES)
    assert seeded["seeded"] is True
    assert await store.fixtures.count_documents({"demo_marker": DEMO_MARKER}) == len(DEMO_FIXTURES)


@pytest.mark.asyncio
async def test_enable_requires_seed_and_hide_is_independent(store):
    with pytest.raises(DemoDataError, match="Seed"):
        await store.update_settings(enabled=True, hidden=None)
    await store.seed()
    visible_enabled = await store.update_settings(enabled=True, hidden=False)
    assert visible_enabled["enabled"] is True
    assert visible_enabled["hidden"] is False
    hidden_enabled = await store.update_settings(enabled=None, hidden=True)
    assert hidden_enabled["enabled"] is True
    assert hidden_enabled["hidden"] is True
    disabled = await store.update_settings(enabled=False, hidden=False)
    assert disabled["enabled"] is False
    assert disabled["hidden"] is False


@pytest.mark.asyncio
async def test_remove_deletes_only_marked_demo_records_and_disables(store):
    await store.seed()
    await store.update_settings(enabled=True, hidden=False)
    store.fixtures.records["real-record"] = {"_id": "real-record", "kind": "project"}
    count = await store.remove()
    assert count == len(DEMO_FIXTURES)
    state = await store.get_state()
    assert state["enabled"] is False and state["hidden"] is True
    assert state["fixture_count"] == 0
    assert "real-record" in store.fixtures.records


@pytest.mark.asyncio
async def test_list_fixtures_is_marker_scoped_and_bounded(store):
    await store.seed()
    store.fixtures.records["real-record"] = {"_id": "real-record", "kind": "project"}
    rows = await store.list_fixtures()
    assert len(rows) == len(DEMO_FIXTURES)
    assert all(row["demo_marker"] == DEMO_MARKER for row in rows)
    assert "real-record" not in {row["_id"] for row in rows}


@pytest.mark.parametrize("value", [0, 1, "false", "true", [], {}, object()])
@pytest.mark.asyncio
async def test_update_settings_rejects_non_boolean_enabled_values_before_writes(store, value):
    with pytest.raises(DemoDataError, match="enabled setting"):
        await store.update_settings(enabled=value, hidden=None)
    assert await store.get_state() == {
        "enabled": False,
        "hidden": False,
        "seeded": False,
        "fixture_count": 0,
        "updated_at": None,
    }


@pytest.mark.parametrize("value", [0, 1, "false", "true", [], {}, object()])
@pytest.mark.asyncio
async def test_update_settings_rejects_non_boolean_hidden_values_before_writes(store, value):
    with pytest.raises(DemoDataError, match="hidden setting"):
        await store.update_settings(enabled=None, hidden=value)
    assert await store.get_state() == {
        "enabled": False,
        "hidden": False,
        "seeded": False,
        "fixture_count": 0,
        "updated_at": None,
    }


@pytest.mark.parametrize("field", ["enabled", "hidden"])
@pytest.mark.parametrize("value", [0, 1, "false", "true", [], {}])
@pytest.mark.asyncio
async def test_get_state_fails_closed_on_corrupt_persisted_boolean_settings(store, field, value):
    store.settings.records["demo-data-settings"] = {
        "_id": "demo-data-settings",
        "enabled": False,
        "hidden": False,
        field: value,
    }
    with pytest.raises(DemoDataError, match=f"persisted {field} setting"):
        await store.get_state()
