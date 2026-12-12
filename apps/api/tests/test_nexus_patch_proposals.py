import hashlib
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from odei_api.main import app
from odei_api.security.auth import Principal, get_current_principal
from odei_api.services.patch_proposals import sha256_text


class FakeCollection:
    def __init__(self, document):
        self.document = document

    async def find_one(self, query):
        if self.document is None:
            return None
        return self.document


class FakeDatabase:
    def __init__(self):
        self.collections = {
            "organization_memberships": FakeCollection({"status": "active"}),
            "projects": FakeCollection({
                "organization_id": "org-1", "project_id": "project-1",
                "status": "active", "owner_issuer": "https://identity.example/",
                "owner_subject": "owner-1",
            }),
            "project_memberships": FakeCollection(None),
        }

    def __getitem__(self, name):
        return self.collections[name]


class FakeAudit:
    def __init__(self):
        self.events = []

    async def append(self, **event):
        self.events.append(event)


class FakePatchStore:
    def __init__(self):
        self.documents = {}

    async def create(self, **values):
        item = {
            "proposal_id": values["proposal_id"],
            "organization_id": values["organization_id"],
            "project_id": values["project_id"],
            "owner_issuer": values["owner_issuer"],
            "owner_subject": values["owner_subject"],
            "title": values["title"],
            "files": values["files"],
            "source_run_id": values.get("source_run_id"),
            "source_kind": values.get("source_kind"),
            "source_artifact_id": values.get("source_artifact_id"),
            "source_snapshot_sha256": values.get("source_snapshot_sha256"),
            "proposal_source": values.get("proposal_source", "cloud_model"),
            "status": "pending",
            "version": 0,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
            "decided_by_issuer": None,
            "decided_by_subject": None,
            "decided_at": None,
        }
        self.documents[item["proposal_id"]] = item
        return item

    async def get_by_source_run(
        self, *, organization_id, project_id, source_run_id, source_kind=None,
    ):
        return next((item for item in self.documents.values()
                     if item["organization_id"] == organization_id
                     and item["project_id"] == project_id
                     and item.get("source_run_id") == source_run_id
                     and (source_kind is None or item.get("source_kind") == source_kind)), None)

    async def list_for_project(self, *, organization_id, project_id, owner_issuer=None, owner_subject=None, limit=30):
        items = [
            item for item in self.documents.values()
            if item["organization_id"] == organization_id and item["project_id"] == project_id
            and (owner_issuer is None or item["owner_issuer"] == owner_issuer)
            and (owner_subject is None or item["owner_subject"] == owner_subject)
        ]
        return sorted(items, key=lambda item: item["updated_at"], reverse=True)[:limit]

    async def get(self, *, organization_id, project_id, proposal_id):
        item = self.documents.get(proposal_id)
        if item and item["organization_id"] == organization_id and item["project_id"] == project_id:
            return item
        return None

    async def decide(self, *, organization_id, project_id, proposal_id, expected_version, decision, actor_issuer, actor_subject):
        item = await self.get(organization_id=organization_id, project_id=project_id, proposal_id=proposal_id)
        if item is None or item["status"] != "pending" or item["version"] != expected_version:
            return None
        item["status"] = decision
        item["version"] += 1
        item["decided_by_issuer"] = actor_issuer
        item["decided_by_subject"] = actor_subject
        item["decided_at"] = datetime.now(timezone.utc)
        item["updated_at"] = item["decided_at"]
        return item


@pytest.fixture
def patch_state():
    previous = {
        key: getattr(app.state, key, None)
        for key in ("mongo_database", "audit_event_store", "patch_proposal_store",
                    "execution_artifact_store", "execution_run_store")
    }
    database, audit, store = FakeDatabase(), FakeAudit(), FakePatchStore()
    app.state.mongo_database = database
    app.state.audit_event_store = audit
    app.state.patch_proposal_store = store
    app.state.execution_artifact_store = None
    app.state.execution_run_store = None
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        subject="owner-1", issuer="https://identity.example/",
    )
    try:
        yield database, audit, store
    finally:
        app.dependency_overrides.pop(get_current_principal, None)
        for key, value in previous.items():
            setattr(app.state, key, value)


def _payload():
    base = "print('old')\n"
    return {
        "title": "Update greeting",
        "base_files": {"src/main.py": base},
        "changes": {"src/main.py": "print('new')\n"},
        "expected_base_hashes": {"src/main.py": sha256_text(base)},
        "cloud_model_consent": True,
        "mode": "agent",
    }


@pytest.mark.parametrize("mode", ["ask", "plan", "debug", "unknown"])
def test_patch_proposal_creation_requires_agent_mode(patch_state, mode):
    payload = _payload()
    payload["mode"] = mode
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals",
        json=payload,
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "NEXUS_MODE_CAPABILITY_DENIED"


def test_patch_proposal_is_persisted_redacted_and_owner_approved(patch_state):
    _, audit, store = patch_state
    client = TestClient(app)
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals",
        json=_payload(),
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "pending"
    assert body["application_enabled"] is False
    assert body["files"][0]["operation"] == "update"
    assert audit.events[0]["metadata"]["mode"] == "agent"
    assert audit.events[1]["metadata"]["mode"] == "agent"
    assert "print('new')" in body["files"][0]["content"]

    listed = client.get(
        "/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals"
    )
    assert listed.status_code == 200
    assert listed.json()["can_decide"] is True
    assert listed.json()["proposals"][0]["proposal_id"] == body["proposal_id"]

    detail = client.get(
        f"/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals/{body['proposal_id']}"
    )
    assert detail.status_code == 200
    assert detail.json()["files"][0]["base_sha256"] == sha256_text("print('old')\n")
    assert detail.json()["can_decide"] is True

    approved = client.post(
        f"/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals/{body['proposal_id']}/approve",
        json={"expected_version": 0},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved"
    assert approved.json()["version"] == 1
    assert approved.json()["application_enabled"] is False
    assert store.documents[body["proposal_id"]]["decided_by_subject"] == "owner-1"
    assert audit.events[-1]["action"] == "nexus.patch_proposal.decision"
    assert audit.events[-1]["outcome"] == "success"


def test_patch_proposal_rejects_stale_base_hash_and_missing_consent(patch_state):
    client = TestClient(app)
    payload = _payload()
    payload["expected_base_hashes"]["src/main.py"] = "0" * 64
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals",
        json=payload,
    )
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "INVALID_PATCH_PROPOSAL"

    payload = _payload()
    payload["cloud_model_consent"] = False
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals",
        json=payload,
    )
    assert response.status_code == 422


def test_local_model_patch_proposal_requires_separate_local_storage_consent(patch_state):
    _, audit, store = patch_state
    client = TestClient(app)
    payload = _payload()
    payload["cloud_model_consent"] = False
    payload["local_model_consent"] = True
    payload["proposal_source"] = "local_model"
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals",
        json=payload,
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "pending"
    assert body["application_enabled"] is False
    assert body["proposal_source"] == "local_model"
    assert audit.events[0]["metadata"]["proposal_source"] == "local_model"
    assert audit.events[1]["metadata"]["proposal_source"] == "local_model"
    assert next(iter(store.documents.values()))["status"] == "pending"
    assert next(iter(store.documents.values()))["proposal_source"] == "local_model"

    # Local-model proposal creation is restricted to Agent mode.
    payload["mode"] = "ask"
    denied_mode = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals",
        json=payload,
    )
    assert denied_mode.status_code == 422
    payload["mode"] = "agent"

    # The server independently rejects local-model creation of new files,
    # even if a caller bypasses the browser client's existing-file guard.
    original_changes = payload["changes"]
    original_hashes = payload["expected_base_hashes"]
    payload["changes"] = {"new.ts": "export const created = true;"}
    payload["expected_base_hashes"] = {"new.ts": None}
    denied_new_file = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals",
        json=payload,
    )
    assert denied_new_file.status_code == 422
    payload["changes"] = original_changes
    payload["expected_base_hashes"] = original_hashes

    # Cloud consent cannot be reused as local-model server-storage consent.
    payload["local_model_consent"] = False
    payload["cloud_model_consent"] = True
    denied = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals",
        json=payload,
    )
    assert denied.status_code == 422

    # Neither consent is not sufficient for either proposal source.
    payload["cloud_model_consent"] = False
    denied = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals",
        json=payload,
    )
    assert denied.status_code == 422


def test_patch_proposal_secret_is_redacted_before_persistence(patch_state):
    _, _, store = patch_state
    client = TestClient(app)
    payload = _payload()
    secret = "sk-proj-" + "A" * 28
    payload["changes"]["src/main.py"] = "api_key = '" + secret + "'\n"
    response = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals",
        json=payload,
    )
    assert response.status_code == 201, response.text
    saved = next(iter(store.documents.values()))
    assert secret not in saved["files"][0]["content"]
    assert "[REDACTED]" in saved["files"][0]["content"]
    assert secret not in saved["files"][0]["unified_diff"]


def test_patch_proposal_decision_requires_project_owner(patch_state, monkeypatch):
    database, _, _ = patch_state
    client = TestClient(app)
    created = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals",
        json=_payload(),
    ).json()
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        subject="member-2", issuer="https://identity.example/",
    )
    database.collections["project_memberships"].document = {
        "status": "active", "role": "developer",
    }
    response = client.post(
        f"/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals/{created['proposal_id']}/approve",
        json={"expected_version": 0},
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "PROJECT_OWNER_REQUIRED"


def test_apply_capability_requires_approved_owner_decision_and_binds_workspace(patch_state, monkeypatch):
    _, audit, _ = patch_state
    client = TestClient(app)
    created = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals",
        json=_payload(),
    ).json()
    path = f"/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals/{created['proposal_id']}/apply-capability"
    request = {
        "expected_version": 0,
        "workspace_id": "workspace_1234567890123456",
        "companion_challenge": "C" * 43,
        "confirm_apply": True,
    }
    pending = client.post(path, json=request)
    assert pending.status_code == 409
    assert pending.json()["detail"]["code"] == "PATCH_PROPOSAL_NOT_APPROVED"

    client.post(
        f"/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals/{created['proposal_id']}/approve",
        json={"expected_version": 0},
    )
    monkeypatch.setattr(
        "odei_api.services.nexus_patch_proposals.issue_patch_apply_capability",
        lambda **kwargs: ("signed-capability", 1_900_000_000, "f" * 64),
    )
    request["expected_version"] = 1
    response = client.post(path, json=request)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["capability"] == "signed-capability"
    assert body["workspace_id"] == request["workspace_id"]
    assert body["proposal_version"] == 1
    assert body["expires_at"] == 1_900_000_000
    assert body["application_enabled"] is False
    assert "signed-capability" not in str(audit.events)
    assert audit.events[-1]["action"] == "nexus.patch_proposal.apply_capability"


def test_apply_capability_requires_project_owner_and_explicit_confirmation(patch_state, monkeypatch):
    database, _, _ = patch_state
    client = TestClient(app)
    created = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals",
        json=_payload(),
    ).json()
    client.post(
        f"/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals/{created['proposal_id']}/approve",
        json={"expected_version": 0},
    )
    path = f"/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals/{created['proposal_id']}/apply-capability"
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        subject="member-2", issuer="https://identity.example/",
    )
    database.collections["project_memberships"].document = {
        "status": "active", "role": "developer",
    }
    response = client.post(path, json={
        "expected_version": 1,
        "workspace_id": "workspace_1234567890123456",
        "companion_challenge": "C" * 43,
        "confirm_apply": True,
    })
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "PROJECT_OWNER_REQUIRED"



def test_apply_capability_fails_closed_without_signing_configuration(patch_state):
    client = TestClient(app)
    created = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals",
        json=_payload(),
    ).json()
    path = f"/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals/{created['proposal_id']}"
    client.post(path + "/approve", json={"expected_version": 0})
    response = client.post(path + "/apply-capability", json={
        "expected_version": 1,
        "workspace_id": "workspace_1234567890123456",
        "companion_challenge": "C" * 43,
        "confirm_apply": True,
    })
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "PATCH_APPROVAL_SIGNING_UNAVAILABLE"

    unconfirmed = client.post(path + "/apply-capability", json={
        "expected_version": 1,
        "workspace_id": "workspace_1234567890123456",
        "confirm_apply": False,
    })
    assert unconfirmed.status_code == 422


def test_multi_file_apply_capability_binds_every_approved_file(patch_state, monkeypatch):
    client = TestClient(app)
    payload = _payload()
    payload["base_files"]["second.py"] = "print('old')"
    payload["changes"]["second.py"] = "print('new')"
    payload["expected_base_hashes"]["second.py"] = hashlib.sha256(b"print('old')").hexdigest()
    created = client.post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals",
        json=payload,
    )
    assert created.status_code == 201, created.text
    proposal = created.json()
    path = f"/api/v1/organizations/org-1/projects/project-1/nexus/patch-proposals/{proposal['proposal_id']}"
    approved = client.post(path + "/approve", json={"expected_version": 0})
    assert approved.status_code == 200, approved.text
    captured = {}

    def issue_for_batch(**kwargs):
        captured.update(kwargs)
        return "signed-capability", 1_900_000_000, "a" * 64

    monkeypatch.setattr(
        "odei_api.services.nexus_patch_proposals.issue_patch_apply_capability",
        issue_for_batch,
    )
    response = client.post(path + "/apply-capability", json={
        "expected_version": 1,
        "workspace_id": "workspace_1234567890123456",
        "companion_challenge": "C" * 43,
        "confirm_apply": True,
    })
    assert response.status_code == 200, response.text
    assert response.json()["capability"] == "signed-capability"
    assert len(captured["files"]) == 2
    assert {item["path"] for item in captured["files"]} == {"src/main.py", "second.py"}



@pytest.mark.parametrize("run_status", ["completed", "failed"])
def test_worker_execution_creates_one_idempotent_review_only_proposal(patch_state, run_status):
    _, audit, _store = patch_state
    base = "print('before')\n"
    snapshot = "e" * 64
    run = SimpleNamespace(
        project_id="project-1", task_id="task-1", snapshot_sha256=snapshot,
        status=run_status,
    )

    class ArtifactStore:
        async def get_for_tenant(self, **_kwargs):
            return {
                "artifact_id": "artifact-1",
                "workspace_changes_status": "ready",
                "workspace_changes": {
                    "status": "ready",
                    "base_files": {"main.py": base},
                    "changes": {"main.py": "print('after')\n"},
                    "expected_base_hashes": {"main.py": sha256_text(base)},
                    "snapshot_sha256": snapshot,
                    "changed_file_count": 1,
                    "content_bytes": 30,
                },
            }

    class RunStore:
        async def get(self, **_kwargs):
            return run

    app.state.execution_artifact_store = ArtifactStore()
    app.state.execution_run_store = RunStore()
    client = TestClient(app)
    url = (
        "/api/v1/organizations/org-1/projects/project-1/nexus/"
        "patch-proposals/from-execution/task-1/run-1"
    )
    first = client.post(url)
    assert first.status_code == 201, first.text
    body = first.json()
    assert body["status"] == "pending"
    assert body["application_enabled"] is False
    assert body["source_run_id"] == "run-1"
    assert body["source_kind"] == "worker_diff"
    assert body["source_snapshot_sha256"] == snapshot
    assert body["files"][0]["content"] == "print('after')\n"

    second = client.post(url)
    assert second.status_code == 201, second.text
    assert second.json()["already_exists"] is True
    assert second.json()["proposal_id"] == body["proposal_id"]
    assert audit.events[-1]["action"] == "nexus.patch_proposal.create_from_execution"


def test_worker_execution_proposal_rejects_snapshot_mismatch(patch_state):
    base = "print('before')\n"

    class ArtifactStore:
        async def get_for_tenant(self, **_kwargs):
            return {
                "artifact_id": "artifact-1",
                "workspace_changes_status": "ready",
                "workspace_changes": {
                    "status": "ready",
                    "base_files": {"main.py": base},
                    "changes": {"main.py": "print('after')\n"},
                    "expected_base_hashes": {"main.py": sha256_text(base)},
                    "snapshot_sha256": "a" * 64,
                },
            }

    class RunStore:
        async def get(self, **_kwargs):
            return SimpleNamespace(
                project_id="project-1", task_id="task-1",
                snapshot_sha256="b" * 64, status="completed",
            )

    app.state.execution_artifact_store = ArtifactStore()
    app.state.execution_run_store = RunStore()
    response = TestClient(app).post(
        "/api/v1/organizations/org-1/projects/project-1/nexus/"
        "patch-proposals/from-execution/task-1/run-2"
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "EXECUTION_CHANGES_NOT_REVIEWABLE"
