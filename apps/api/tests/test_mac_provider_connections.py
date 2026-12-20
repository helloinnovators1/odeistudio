"""Tests for the MAC provider connection metadata store."""
from __future__ import annotations

import pytest
from pymongo.errors import DuplicateKeyError

from odei_api.services.mac_provider_connections import (
    MacProviderConnectionConflict,
    MacProviderConnectionError,
    MongoMacProviderConnectionStore,
)


class Cursor:
    def __init__(self, documents):
        self.documents = documents

    def sort(self, _sort):
        return self

    def __aiter__(self):
        self._iterator = iter(self.documents)
        return self

    async def __anext__(self):
        try:
            return next(self._iterator)
        except StopIteration:
            raise StopAsyncIteration


class Collection:
    def __init__(self):
        self.documents = []
        self.indexes = []
        self.projection = None

    async def create_index(self, keys, **kwargs):
        self.indexes.append((keys, kwargs))

    async def insert_one(self, document, session=None):
        if any(
            item["provider"] == document["provider"]
            and item["label_normalized"] == document["label_normalized"]
            for item in self.documents
        ):
            raise DuplicateKeyError("duplicate")
        self.documents.append(dict(document))

    def find(self, _filter, projection):
        self.projection = projection
        safe = [
            {key: value for key, value in document.items()
             if key in projection and projection[key] == 1}
            for document in self.documents
        ]
        return Cursor(safe)


@pytest.mark.asyncio
async def test_store_initializes_unique_provider_label_index():
    collection = Collection()
    store = MongoMacProviderConnectionStore(collection)
    await store.initialize()
    assert collection.indexes[0][1]["unique"] is True
    assert collection.indexes[0][1]["name"] == "mac_provider_label_unique"


@pytest.mark.asyncio
async def test_store_creates_secretless_connection_intent():
    collection = Collection()
    store = MongoMacProviderConnectionStore(collection)
    result = await store.request_connection(
        provider="vercel", label="Production", actor="operator-1"
    )
    assert result["connection_state"] == "authorization_required"
    assert result["adapter_status"] == "not_verified"
    assert result["credential_values_stored"] is False
    assert "label_normalized" not in result
    assert "vault_reference" not in result


@pytest.mark.asyncio
async def test_store_rejects_duplicate_provider_label_case_insensitively():
    store = MongoMacProviderConnectionStore(Collection())
    await store.request_connection(provider="vercel", label="Production", actor="operator-1")
    with pytest.raises(MacProviderConnectionConflict):
        await store.request_connection(
            provider="vercel", label="production", actor="operator-1"
        )


@pytest.mark.asyncio
async def test_store_rejects_unknown_provider_and_invalid_label():
    store = MongoMacProviderConnectionStore(Collection())
    with pytest.raises(MacProviderConnectionError):
        await store.request_connection(
            provider="imaginary-cloud", label="Production", actor="operator-1"
        )
    with pytest.raises(MacProviderConnectionError):
        await store.request_connection(
            provider="vercel", label="Production\\nInjected", actor="operator-1"
        )


@pytest.mark.asyncio
async def test_list_uses_allowlist_projection_to_prevent_future_secret_leaks():
    collection = Collection()
    store = MongoMacProviderConnectionStore(collection)
    await store.request_connection(provider="vercel", label="Production", actor="operator-1")
    collection.documents[0]["client_secret"] = "never-return"
    collection.documents[0]["vault_reference"] = "vault://private"
    records = await store.list_connections()
    assert len(records) == 1
    assert "client_secret" not in records[0]
    assert "vault_reference" not in records[0]
    assert "provider" in collection.projection
    assert collection.projection["provider"] == 1


@pytest.mark.asyncio
async def test_store_does_not_misclassify_unrelated_exception_by_class_name():
    class DuplicateKeyError(Exception):
        """An unrelated exception deliberately sharing PyMongo's class name."""

    class BrokenCollection:
        async def insert_one(self, _document, session=None):
            raise DuplicateKeyError("not a database duplicate")

    store = MongoMacProviderConnectionStore(BrokenCollection())
    with pytest.raises(DuplicateKeyError, match="not a database duplicate"):
        await store.request_connection(
            provider="vercel", label="Production", actor="operator-1"
        )
