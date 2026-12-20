from copy import deepcopy

import pytest
from pymongo.errors import DuplicateKeyError

from odei_api.services.nexus_usage import MongoNexusUsageStore, NexusUsageError


class Cursor:
    def __init__(self, rows):
        self.rows = rows

    def sort(self, *_args):
        return self

    def limit(self, count):
        self.rows = self.rows[:count]
        return self

    async def to_list(self, length):
        return deepcopy(self.rows[:length])


class Collection:
    def __init__(self):
        self.documents = {}
        self.indexes = []

    async def create_index(self, keys, **kwargs):
        self.indexes.append((keys, kwargs))
        return "index"

    async def insert_one(self, document):
        if document["request_id"] in self.documents:
            raise DuplicateKeyError("duplicate")
        self.documents[document["request_id"]] = deepcopy(document)

    async def find_one(self, query):
        return deepcopy(self.documents.get(query["request_id"]))

    def find(self, query, _projection=None):
        return Cursor([
            deepcopy(row) for row in self.documents.values()
            if all(row.get(key) == value for key, value in query.items())
        ])


@pytest.mark.asyncio
async def test_usage_store_records_provider_tokens_without_prompt_content():
    collection = Collection()
    store = MongoNexusUsageStore(collection)
    await store.initialize()
    row = await store.record_provider_usage(
        request_id="request-1", organization_id="org", project_id="project",
        owner_issuer="issuer", owner_subject="subject",
        conversation_id="conversation", model="vision-model",
        input_tokens=120, output_tokens=30, total_tokens=150,
    )
    assert row["total_tokens"] == 150
    assert row["source"] == "provider_response"
    assert "prompt" not in row and "content" not in row
    rows = await store.list_for_owner(
        organization_id="org", project_id="project",
        owner_issuer="issuer", owner_subject="subject",
    )
    assert len(rows) == 1
    assert rows[0]["request_id"] == "request-1"


@pytest.mark.asyncio
async def test_usage_store_is_idempotent_and_rejects_cross_owner_request_reuse():
    collection = Collection()
    store = MongoNexusUsageStore(collection)
    args = {
        "request_id": "request-1", "organization_id": "org", "project_id": "project",
        "owner_issuer": "issuer", "owner_subject": "subject",
        "conversation_id": "conversation", "model": "model",
        "input_tokens": 1, "output_tokens": 2, "total_tokens": 3,
    }
    first = await store.record_provider_usage(**args)
    second = await store.record_provider_usage(**args)
    assert first["request_id"] == second["request_id"]
    with pytest.raises(NexusUsageError, match="conflicts"):
        await store.record_provider_usage(**{**args, "owner_subject": "other"})


@pytest.mark.asyncio
async def test_usage_store_rejects_invalid_token_counts():
    store = MongoNexusUsageStore(Collection())
    with pytest.raises(NexusUsageError, match="invalid"):
        await store.record_provider_usage(
            request_id="request-1", organization_id="org", project_id="project",
            owner_issuer="issuer", owner_subject="subject",
            conversation_id="conversation", model="model",
            input_tokens=-1, output_tokens=1, total_tokens=0,
        )
