import hashlib
from datetime import datetime, timedelta, timezone

import pytest

from odei_api.services.nexus_attachment_store import (
    MongoNexusAttachmentStore,
    NexusAttachmentStoreError,
)


class FakeUpdateResult:
    def __init__(self, modified_count):
        self.modified_count = modified_count


class FakeDeleteResult:
    def __init__(self, deleted_count):
        self.deleted_count = deleted_count


class FakeAttachmentCursor:
    def __init__(self, documents):
        self.documents = documents
        self.maximum = len(documents)

    def sort(self, *_args):
        return self

    def limit(self, value):
        self.maximum = value
        return self

    async def to_list(self, length):
        return self.documents[:min(length, self.maximum)]


class FakeAttachmentCollection:
    @staticmethod
    def _matches(document, query):
        if document is None:
            return False
        for key, expected in query.items():
            actual = document.get(key)
            if isinstance(expected, dict) and "$gt" in expected:
                if actual is None or not actual > expected["$gt"]:
                    return False
            elif actual != expected:
                return False
        return True

    def __init__(self):
        self.document = None
        self.indexes = []
        self.query = None
        self.projection = None

    async def create_index(self, keys, **kwargs):
        self.indexes.append((keys, kwargs))

    async def insert_one(self, document):
        self.document = document
        return object()

    def find(self, query, projection):
        if not self._matches(self.document, query):
            return FakeAttachmentCursor([])
        document = {key: value for key, value in self.document.items() if projection.get(key, 1) != 0}
        return FakeAttachmentCursor([document])

    async def find_one(self, query, projection):
        self.query = query
        self.projection = projection
        if self.document is None:
            return None
        if self._matches(self.document, query):
            return {
                key: value for key, value in self.document.items()
                if projection.get(key, 1) != 0
            }
        return None

    async def update_many(self, _query, _update):
        return FakeUpdateResult(0)

    async def find_one_and_update(self, query, update, **_kwargs):
        document = self.document
        if document is None or document.get("scan_status") != "quarantined":
            return None
        attempts = document.get("scan_attempts", 0)
        if attempts >= 5:
            return None
        import datetime
        now = datetime.datetime.now(datetime.timezone.utc)
        lease_expiry = document.get("verification_lease_expires_at")
        next_time = document.get("next_verification_at")
        if lease_expiry is not None and lease_expiry > now:
            return None
        if next_time is not None and next_time > now:
            return None
        document.update(update.get("$set", {}))
        for key, amount in update.get("$inc", {}).items():
            document[key] = document.get(key, 0) + amount
        return dict(document)

    async def update_one(self, query, update):
        matched = self._matches(self.document, query)
        if matched:
            self.document.update(update.get("$set", {}))
            for key in update.get("$unset", {}):
                self.document.pop(key, None)
        return FakeUpdateResult(int(matched))

    async def delete_one(self, query):
        matched = self.document is not None and all(
            self.document.get(key) == value for key, value in query.items()
        )
        if matched:
            self.document = None
        return FakeDeleteResult(int(matched))

    async def delete_many(self, query):
        matched = self.document is not None and all(
            self.document.get(key) == value for key, value in query.items()
        )
        if matched:
            self.document = None
        return FakeDeleteResult(int(matched))


@pytest.mark.asyncio
async def test_attachment_store_initializes_owner_and_expiry_indexes():
    collection = FakeAttachmentCollection()
    await MongoNexusAttachmentStore(collection).initialize()

    assert len(collection.indexes) == 3
    assert collection.indexes[0][1]["unique"] is True
    assert collection.indexes[2][1]["expireAfterSeconds"] == 0


@pytest.mark.asyncio
async def test_upload_is_private_quarantined_and_metadata_hides_payload():
    collection = FakeAttachmentCollection()
    store = MongoNexusAttachmentStore(collection)
    payload = b"\x89PNG\r\n\x1a\n" + b"private-image-bytes"

    result = await store.create_quarantined(
        attachment_id="a" * 32,
        organization_id="org-1",
        project_id="project-1",
        conversation_id="conversation-1",
        owner_issuer="https://identity.example.test/",
        owner_subject="user-1",
        mime_type="image/png",
        byte_size=len(payload),
        sha256=hashlib.sha256(payload).hexdigest(),
        payload=payload,
    )

    assert collection.document["payload"] == payload
    assert collection.document["scan_status"] == "quarantined"
    assert result["scan_status"] == "quarantined"
    assert "payload" not in result
    assert result["expires_at"] > datetime.now(timezone.utc)
    assert result["expires_at"] <= datetime.now(timezone.utc) + timedelta(hours=24, minutes=1)


@pytest.mark.asyncio
async def test_attachment_lookup_requires_exact_tenant_project_conversation_and_owner():
    collection = FakeAttachmentCollection()
    store = MongoNexusAttachmentStore(collection)
    payload = b"\x89PNG\r\n\x1a\n" + b"private"

    await store.create_quarantined(
        attachment_id="a" * 32,
        organization_id="org-1",
        project_id="project-1",
        conversation_id="conversation-1",
        owner_issuer="https://identity.example.test/",
        owner_subject="user-1",
        mime_type="image/png",
        byte_size=len(payload),
        sha256=hashlib.sha256(payload).hexdigest(),
        payload=payload,
    )

    found = await store.get_for_owner(
        attachment_id="a" * 32,
        organization_id="org-1",
        project_id="project-1",
        conversation_id="conversation-1",
        owner_issuer="https://identity.example.test/",
        owner_subject="user-1",
    )
    assert found is not None
    assert "payload" not in found
    assert collection.projection["payload"] == 0

    denied = await store.get_for_owner(
        attachment_id="a" * 32,
        organization_id="org-1",
        project_id="other-project",
        conversation_id="conversation-1",
        owner_issuer="https://identity.example.test/",
        owner_subject="user-1",
    )
    assert denied is None


@pytest.mark.asyncio
async def test_attachment_deletion_is_scoped_and_idempotent():
    collection = FakeAttachmentCollection()
    store = MongoNexusAttachmentStore(collection)
    payload = b"\x89PNG\r\n\x1a\n" + b"private"
    kwargs = {
        "attachment_id": "a" * 32,
        "organization_id": "org-1",
        "project_id": "project-1",
        "conversation_id": "conversation-1",
        "owner_issuer": "https://identity.example.test/",
        "owner_subject": "user-1",
        "mime_type": "image/png",
        "byte_size": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "payload": payload,
    }
    await store.create_quarantined(**kwargs)

    assert not await store.delete_for_owner(
        attachment_id="a" * 32,
        organization_id="org-1",
        project_id="project-1",
        conversation_id="conversation-1",
        owner_issuer="https://identity.example.test/",
        owner_subject="another-user",
    )
    assert await store.delete_for_owner(
        attachment_id="a" * 32,
        organization_id="org-1",
        project_id="project-1",
        conversation_id="conversation-1",
        owner_issuer="https://identity.example.test/",
        owner_subject="user-1",
    )
    assert collection.document is None


@pytest.mark.asyncio
async def test_conversation_cleanup_is_scoped():
    collection = FakeAttachmentCollection()
    store = MongoNexusAttachmentStore(collection)
    payload = b"\x89PNG\r\n\x1a\n" + b"private"
    await store.create_quarantined(
        attachment_id="a" * 32,
        organization_id="org-1",
        project_id="project-1",
        conversation_id="conversation-1",
        owner_issuer="https://identity.example.test/",
        owner_subject="user-1",
        mime_type="image/png",
        byte_size=len(payload),
        sha256=hashlib.sha256(payload).hexdigest(),
        payload=payload,
    )

    deleted = await store.delete_for_conversation(
        organization_id="org-1",
        project_id="project-1",
        conversation_id="conversation-1",
        owner_issuer="https://identity.example.test/",
        owner_subject="user-1",
    )
    assert deleted == 1
    assert collection.document is None


@pytest.mark.asyncio
async def test_store_rejects_byte_count_mismatch():
    collection = FakeAttachmentCollection()
    store = MongoNexusAttachmentStore(collection)
    payload = b"\x89PNG\r\n\x1a\n" + b"short"
    with pytest.raises(ValueError, match="byte count or digest"):
        await store.create_quarantined(
            attachment_id="a" * 32,
            organization_id="org-1",
            project_id="project-1",
            conversation_id="conversation-1",
            owner_issuer="https://identity.example.test/",
            owner_subject="user-1",
            mime_type="image/png",
            byte_size=99,
            sha256=hashlib.sha256(payload).hexdigest(),
            payload=payload,
        )


@pytest.mark.asyncio
async def test_store_rejects_digest_mismatch():
    collection = FakeAttachmentCollection()
    store = MongoNexusAttachmentStore(collection)
    payload = b"\x89PNG\r\n\x1a\n" + b"valid"
    with pytest.raises(ValueError, match="byte count or digest"):
        await store.create_quarantined(
            attachment_id="a" * 32,
            organization_id="org-1",
            project_id="project-1",
            conversation_id="conversation-1",
            owner_issuer="https://identity.example.test/",
            owner_subject="user-1",
            mime_type="image/png",
            byte_size=len(payload),
            sha256="0" * 64,
            payload=payload,
        )


@pytest.mark.asyncio
async def test_attachment_store_lists_only_owner_scoped_metadata_without_payload():
    collection = FakeAttachmentCollection()
    store = MongoNexusAttachmentStore(collection)
    payload = b"\x89PNG\r\n\x1a\n" + b"private-payload"
    await store.create_quarantined(
        attachment_id="a" * 32, organization_id="org", project_id="project",
        conversation_id="conversation", owner_issuer="issuer", owner_subject="subject",
        mime_type="image/png", byte_size=len(payload),
        sha256=hashlib.sha256(payload).hexdigest(), payload=payload,
    )
    records = await store.list_for_owner(
        organization_id="org", project_id="project", conversation_id="conversation",
        owner_issuer="issuer", owner_subject="subject",
    )
    assert len(records) == 1
    assert records[0]["attachment_id"] == "a" * 32
    assert "payload" not in records[0]
    assert await store.list_for_owner(
        organization_id="org", project_id="project", conversation_id="other",
        owner_issuer="issuer", owner_subject="subject",
    ) == []


@pytest.mark.asyncio
async def test_quarantine_pipeline_store_methods_require_exact_scope_and_atomic_state():
    collection = FakeAttachmentCollection()
    store = MongoNexusAttachmentStore(collection)
    payload = b"\x89PNG\r\n\x1a\n" + b"verified"
    digest = hashlib.sha256(payload).hexdigest()
    scope = {
        "attachment_id": "b" * 32,
        "organization_id": "org",
        "project_id": "project",
        "conversation_id": "conversation",
        "owner_issuer": "issuer",
        "owner_subject": "subject",
    }
    await store.create_quarantined(
        **scope, mime_type="image/png", byte_size=len(payload),
        sha256=digest, payload=payload,
    )
    claimed = await store.claim_next_for_verification(
        worker_id="worker-1", lease_id="d" * 32,
    )
    assert claimed is not None
    lease = {"worker_id": "worker-1", "lease_id": "d" * 32}
    quarantined = await store.get_quarantined_payload_for_owner(**scope, **lease)
    assert quarantined["payload"] == payload
    assert quarantined["scan_status"] == "quarantined"
    assert await store.get_quarantined_payload_for_owner(
        **scope, worker_id="worker-2", lease_id="e" * 32,
    ) is None
    assert await store.get_quarantined_payload_for_owner(
        **{**scope, "owner_subject": "other"}, **lease,
    ) is None

    evidence = {
        **scope, **lease, "expected_sha256": digest, "width": 4, "height": 3,
        "decoded_format": "PNG", "scanner_engine": "clamav",
        "scanner_signature_version": "27801",
        "scanner_signature_updated_at": datetime.now(timezone.utc),
    }
    assert await store.promote_clean_if_quarantined(**evidence)
    assert collection.document["scan_status"] == "clean"
    assert not await store.promote_clean_if_quarantined(**evidence)
    clean = await store.get_clean_payload_for_owner(
        **scope, expected_sha256=digest,
    )
    assert clean["payload"] == payload
    assert await store.get_clean_payload_for_owner(
        **{**scope, "owner_subject": "other"}, expected_sha256=digest,
    ) is None
    assert await store.get_clean_payload_for_owner(
        **scope, expected_sha256="0" * 64,
    ) is None


@pytest.mark.asyncio
async def test_image_verification_claim_uses_a_lease_and_bounded_retry_state():
    collection = FakeAttachmentCollection()
    store = MongoNexusAttachmentStore(collection)
    payload = b"\x89PNG\r\n\x1a\n" + b"lease"
    digest = hashlib.sha256(payload).hexdigest()
    scope = {
        "attachment_id": "c" * 32, "organization_id": "org",
        "project_id": "project", "conversation_id": "conversation",
        "owner_issuer": "issuer", "owner_subject": "subject",
    }
    await store.create_quarantined(
        **scope, mime_type="image/png", byte_size=len(payload),
        sha256=digest, payload=payload,
    )
    claimed = await store.claim_next_for_verification(
        worker_id="worker-1", lease_id="d" * 32,
    )
    assert claimed["scan_attempts"] == 1
    assert claimed["verification_lease_id"] == "d" * 32
    assert await store.claim_next_for_verification(
        worker_id="worker-2", lease_id="e" * 32,
    ) is None

    assert await store.release_verification_claim(
        **scope, worker_id="worker-1", lease_id="d" * 32,
        scan_attempts=1,
    )
    assert "verification_lease_id" not in collection.document
    assert collection.document["next_verification_at"] is not None


@pytest.mark.asyncio
async def test_expired_image_verification_lease_cannot_read_or_promote():
    collection = FakeAttachmentCollection()
    store = MongoNexusAttachmentStore(collection)
    payload = b"\x89PNG\r\n\x1a\n" + b"lease-expiry"
    digest = hashlib.sha256(payload).hexdigest()
    scope = {
        "attachment_id": "f" * 32, "organization_id": "org",
        "project_id": "project", "conversation_id": "conversation",
        "owner_issuer": "issuer", "owner_subject": "subject",
    }
    await store.create_quarantined(
        **scope, mime_type="image/png", byte_size=len(payload),
        sha256=digest, payload=payload,
    )
    await store.claim_next_for_verification(
        worker_id="worker-1", lease_id="d" * 32,
    )
    collection.document["verification_lease_expires_at"] = (
        datetime.now(timezone.utc) - timedelta(seconds=1)
    )
    assert await store.get_quarantined_payload_for_owner(
        **scope, worker_id="worker-1", lease_id="d" * 32,
    ) is None
    assert not await store.promote_clean_if_quarantined(
        **scope, worker_id="worker-1", lease_id="d" * 32,
        expected_sha256=digest, width=4, height=3, decoded_format="PNG",
        scanner_engine="clamav", scanner_signature_version="db-version",
        scanner_signature_updated_at=datetime.now(timezone.utc),
    )
    assert not await store.release_verification_claim(
        **scope, worker_id="worker-1", lease_id="d" * 32,
        scan_attempts=1,
    )
    assert not await store.reject_quarantined_image(
        **scope, worker_id="worker-1", lease_id="d" * 32,
        expected_sha256=digest, reason_code="malware_detected",
    )
    assert collection.document["scan_status"] == "quarantined"

@pytest.mark.parametrize(
    ("worker_id", "lease_id"),
    [
        (None, "d" * 32),
        ("   ", "d" * 32),
        ("w" * 129, "d" * 32),
        ("worker", None),
        ("worker", "not-a-lease"),
    ],
)
def test_invalid_worker_lease_identity_is_rejected(worker_id, lease_id):
    with pytest.raises(NexusAttachmentStoreError, match="lease identity"):
        MongoNexusAttachmentStore._validate_worker_lease(worker_id, lease_id)

