from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from odei_api.main import app
from odei_api.security.auth import Principal, get_current_principal


class FakeCollection:
    def __init__(self, value):
        self.value = value

    async def find_one(self, _query):
        return self.value


class FakeDatabase:
    def __init__(self):
        self.collections = {
            "organization_memberships": FakeCollection({
                "organization_id": "org-1",
                "identity_issuer": "https://identity.example.test/",
                "identity_subject": "user-1",
                "status": "active",
                "role": "developer",
            }),
            "projects": FakeCollection({
                "organization_id": "org-1",
                "project_id": "project-1",
                "status": "active",
                "owner_issuer": "https://identity.example.test/",
                "owner_subject": "user-1",
            }),
            "project_memberships": FakeCollection(None),
        }

    def __getitem__(self, name):
        return self.collections[name]


class FakeConversationStore:
    async def get_for_owner(self, **kwargs):
        if kwargs["owner_subject"] != "user-1":
            return None
        return {
            "conversation_id": kwargs["conversation_id"],
            "organization_id": kwargs["organization_id"],
            "project_id": kwargs["project_id"],
        }


class FakeAuditStore:
    def __init__(self):
        self.events = []

    async def append(self, **event):
        self.events.append(event)
        return event


class FakeAttachmentStore:
    def __init__(self):
        self.records = {}

    async def create_quarantined(self, **record):
        record["scan_status"] = "quarantined"
        self.records[record["attachment_id"]] = record
        return {
            "attachment_id": record["attachment_id"],
            "scan_status": "quarantined",
        }

    async def get_for_owner(self, **query):
        record = self.records.get(query["attachment_id"])
        if record is None:
            return None
        if any(record.get(key) != value for key, value in query.items()):
            return None
        return {key: value for key, value in record.items() if key != "payload"}

    async def list_for_owner(self, **query):
        return [
            {key: value for key, value in record.items() if key != "payload"}
            for record in self.records.values()
            if all(record.get(key) == value for key, value in query.items() if key != "limit")
        ][:query.get("limit", 8)]

    async def delete_for_owner(self, **query):
        record = await self.get_for_owner(**query)
        if record is None:
            return False
        self.records.pop(query["attachment_id"], None)
        return True

    async def delete_for_conversation(self, **query):
        ids = [
            key for key, record in self.records.items()
            if all(record.get(field) == value for field, value in query.items())
        ]
        for key in ids:
            self.records.pop(key, None)
        return len(ids)


@pytest.fixture
def attachment_api_state():
    previous = {
        key: getattr(app.state, key, None)
        for key in ("mongo_database", "conversation_store", "audit_event_store", "nexus_attachment_store")
    }
    app.state.mongo_database = FakeDatabase()
    app.state.conversation_store = FakeConversationStore()
    app.state.audit_event_store = FakeAuditStore()
    app.state.nexus_attachment_store = FakeAttachmentStore()
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        subject="user-1", issuer="https://identity.example.test/",
    )
    try:
        yield app.state.nexus_attachment_store
    finally:
        app.dependency_overrides.pop(get_current_principal, None)
        for key, value in previous.items():
            setattr(app.state, key, value)


def test_upload_image_stores_only_in_quarantine(attachment_api_state):
    client = TestClient(app)
    payload = b"\x89PNG\r\n\x1a\n" + b"png-payload"
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/conversation-1/attachments",
        content=payload,
        headers={"Content-Type": "image/png"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["scan_status"] == "quarantined"
    assert body["model_usable"] is False
    stored = attachment_api_state.records[body["attachment_id"]]
    assert stored["payload"] == payload


def test_upload_rejects_mime_spoofing(attachment_api_state):
    client = TestClient(app)
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/conversation-1/attachments",
        content=b"<svg></svg>",
        headers={"Content-Type": "image/png"},
    )
    assert response.status_code == 422
    assert attachment_api_state.records == {}


def test_metadata_route_never_returns_image_bytes(attachment_api_state):
    client = TestClient(app)
    payload = b"\x89PNG\r\n\x1a\n" + b"png-payload"
    uploaded = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/conversation-1/attachments",
        content=payload,
        headers={"Content-Type": "image/png"},
    ).json()
    response = client.get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/conversation-1/attachments/"
        + uploaded["attachment_id"],
    )
    assert response.status_code == 200
    assert "payload" not in response.json()
    assert response.json()["scan_status"] == "quarantined"
    assert response.json()["model_usable"] is False



def test_attachment_list_exposes_model_usable_only_after_clean_promotion(attachment_api_state):
    client = TestClient(app)
    payload = b"\x89PNG\r\n\x1a\n" + b"verified"
    uploaded = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/conversation-1/attachments",
        content=payload, headers={"Content-Type": "image/png"},
    ).json()
    stored = attachment_api_state.records[uploaded["attachment_id"]]
    stored.update({
        "scan_status": "clean", "decoded_width": 2, "decoded_height": 3,
        "scanner_engine": "clamav", "scanner_signature_version": "27801",
        "scanner_signature_updated_at": datetime.now(timezone.utc),
    })
    response = client.get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/conversation-1/attachments",
    )
    assert response.status_code == 200
    item = response.json()["attachments"][0]
    assert item["scan_status"] == "clean"
    assert item["model_usable"] is True
    assert (item["width"], item["height"]) == (2, 3)
    assert "payload" not in item

    stored["scanner_signature_updated_at"] = datetime.now(timezone.utc) - timedelta(days=8)
    stale = client.get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/conversation-1/attachments",
    ).json()["attachments"][0]
    assert stale["scan_status"] == "clean"
    assert stale["model_usable"] is False
    assert "width" not in stale


def test_upload_rejects_compressed_request_bodies(attachment_api_state):
    client = TestClient(app)
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/conversation-1/attachments",
        content=b"compressed-or-encoded-data",
        headers={"Content-Type": "image/png", "Content-Encoding": "gzip"},
    )
    assert response.status_code == 415
    assert response.json()["detail"]["code"] == "UNSUPPORTED_CONTENT_ENCODING"
    assert attachment_api_state.records == {}


def test_upload_rejects_unsupported_mime_before_persisting(attachment_api_state):
    client = TestClient(app)
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/conversation-1/attachments",
        content=b"<svg></svg>",
        headers={"Content-Type": "image/svg+xml"},
    )
    assert response.status_code == 415
    assert response.json()["detail"]["code"] == "UNSUPPORTED_IMAGE_TYPE"
    assert attachment_api_state.records == {}



def test_upload_rejects_malformed_content_length(attachment_api_state):
    client = TestClient(app)
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/conversation-1/attachments",
        content=b"\x89PNG\r\n\x1a\n" + b"payload",
        headers={"Content-Type": "image/png", "Content-Length": "1.5"},
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "INVALID_CONTENT_LENGTH"
    assert attachment_api_state.records == {}


def test_upload_rejects_oversized_declared_content_length_before_reading(attachment_api_state):
    client = TestClient(app)
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/conversation-1/attachments",
        content=b"",
        headers={"Content-Type": "image/png", "Content-Length": str(10 * 1024 * 1024 + 1)},
    )
    assert response.status_code == 413
    assert response.json()["detail"]["code"] == "IMAGE_TOO_LARGE"
    assert attachment_api_state.records == {}


def test_upload_rejects_content_length_mismatch(attachment_api_state):
    client = TestClient(app)
    payload = b"\x89PNG\r\n\x1a\n" + b"payload"
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/conversation-1/attachments",
        content=payload,
        headers={"Content-Type": "image/png", "Content-Length": str(len(payload) + 1)},
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "CONTENT_LENGTH_MISMATCH"
    assert attachment_api_state.records == {}


def test_list_route_returns_only_owner_scoped_quarantined_metadata(attachment_api_state):
    client = TestClient(app)
    payload = b"\x89PNG\r\n\x1a\n" + b"private-payload"
    uploaded = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/chat-1/attachments",
        content=payload, headers={"Authorization": "Bearer test", "Content-Type": "image/png"},
    )
    assert uploaded.status_code == 200
    response = client.get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/conversations/chat-1/attachments",
        headers={"Authorization": "Bearer test"},
    )
    assert response.status_code == 200
    body = response.json()
    assert len(body["attachments"]) == 1
    assert body["attachments"][0]["attachment_id"] == uploaded.json()["attachment_id"]
    assert body["attachments"][0]["scan_status"] == "quarantined"
    assert body["attachments"][0]["model_usable"] is False
    assert "payload" not in response.text
