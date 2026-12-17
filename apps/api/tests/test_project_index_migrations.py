"""Tests for safe project identity index migrations."""
from odei_api.services.project_index_migrations import (
    ensure_unique_project_identity_index,
)


KEYS = [("organization_id", 1), ("project_id", 1)]


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows

    async def to_list(self, length):
        return self.rows[:length]


class FakeCollection:
    def __init__(self, indexes=None, duplicates=None):
        self.indexes = indexes or {}
        self.duplicates = duplicates or []
        self.dropped = []
        self.created = []

    async def index_information(self):
        return self.indexes

    async def aggregate(self, _pipeline):
        return FakeCursor(self.duplicates)

    async def drop_index(self, name):
        self.dropped.append(name)
        self.indexes.pop(name, None)

    async def create_index(self, keys, *, unique=False):
        self.created.append((keys, unique))
        return "organization_id_1_project_id_1"


async def test_replaces_legacy_non_unique_project_identity_index():
    collection = FakeCollection({
        "organization_id_1_project_id_1": {"key": KEYS, "unique": False},
    })

    await ensure_unique_project_identity_index(collection)

    assert collection.dropped == ["organization_id_1_project_id_1"]
    assert collection.created == [(KEYS, True)]


@pytest.mark.asyncio
async def test_refuses_to_replace_non_unique_index_when_duplicate_projects_exist():
    collection = FakeCollection(
        {"organization_id_1_project_id_1": {"key": KEYS, "unique": False}},
        duplicates=[{"_id": {"organization_id": "org-1", "project_id": "p-1"}, "count": 2}],
    )

    try:
        await ensure_unique_project_identity_index(collection)
    except RuntimeError as exc:
        assert "duplicate project records" in str(exc)
    else:
        raise AssertionError("Expected duplicate project records to block index migration")

    assert collection.dropped == []
    assert collection.created == []


@pytest.mark.asyncio
async def test_keeps_existing_unique_project_identity_index():
    collection = FakeCollection({
        "custom_project_identity": {"key": KEYS, "unique": True},
    })

    await ensure_unique_project_identity_index(collection)

    assert collection.dropped == []
    assert collection.created == []


@pytest.mark.asyncio
async def test_creates_unique_project_identity_index_when_missing():
    collection = FakeCollection()

    await ensure_unique_project_identity_index(collection)

    assert collection.dropped == []
    assert collection.created == [(KEYS, True)]
