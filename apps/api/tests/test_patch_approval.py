import base64
import time

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from pydantic import SecretStr

from odei_api.config import Settings
from odei_api.services.patch_approval import (
    CapabilityReplayCache,
    DurableCapabilityReplayStore,
    InvalidPatchCapability,
    PatchApprovalError,
    PatchApprovalNotConfigured,
    PatchCapabilityReplay,
    PatchReplayStoreUnavailable,
    canonical_patch_digest,
    issue_patch_apply_capability,
    validate_patch_approval_public_keys,
    verify_patch_apply_capability,
)
from odei_api.services.patch_proposals import sha256_text

CHALLENGE = "C" * 43


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _fixture():
    private = Ed25519PrivateKey.generate()
    private_raw = private.private_bytes(
        serialization.Encoding.Raw,
        serialization.PrivateFormat.Raw,
        serialization.NoEncryption(),
    )
    public_raw = private.public_key().public_bytes(
        serialization.Encoding.Raw,
        serialization.PublicFormat.Raw,
    )
    settings = Settings(
        patch_approval_issuer="https://api.odei.example",
        patch_approval_key_id="test-key-1",
        patch_approval_private_key_b64=SecretStr(_b64(private_raw)),
        patch_approval_ttl_seconds=60,
    )
    content = "print('updated')"
    files = [{
        "path": "src/main.py",
        "operation": "update",
        "base_sha256": "a" * 64,
        "result_sha256": sha256_text(content),
        "content": content,
    }]
    return settings, {"test-key-1": _b64(public_raw)}, files


def test_capability_binds_exact_workspace_proposal_version_and_patch_and_is_one_use():
    settings, public_keys, files = _fixture()
    now = int(time.time())
    token, expires_at, digest = issue_patch_apply_capability(
        settings=settings,
        principal_issuer="https://identity.odei.example",
        principal_subject="user-123",
        organization_id="org-1",
        project_id="project-1",
        workspace_id="workspace_1234567890123456",
        proposal_id="proposal-1",
        proposal_version=2,
        files=files,
        challenge=CHALLENGE,
        now=now,
    )
    assert expires_at == now + 60
    assert digest == canonical_patch_digest(
        workspace_id="workspace_1234567890123456",
        proposal_id="proposal-1", proposal_version=2, files=files,
    )
    replay = CapabilityReplayCache()
    claims = verify_patch_apply_capability(
        token,
        public_keys=public_keys,
        issuer="https://api.odei.example",
        organization_id="org-1", project_id="project-1",
        workspace_id="workspace_1234567890123456",
        proposal_id="proposal-1", proposal_version=2, files=files,
        challenge=CHALLENGE, replay_cache=replay,
    )
    assert claims["sub"] == "user-123"
    with pytest.raises(InvalidPatchCapability):
        verify_patch_apply_capability(
            token,
            public_keys=public_keys,
            issuer="https://api.odei.example",
            organization_id="org-1", project_id="project-1",
            workspace_id="workspace_1234567890123456",
            proposal_id="proposal-1", proposal_version=2, files=files,
            challenge="D" * 43,
            replay_cache=CapabilityReplayCache(),
        )
    with pytest.raises(PatchCapabilityReplay):
        verify_patch_apply_capability(
            token,
            public_keys=public_keys,
            issuer="https://api.odei.example",
            organization_id="org-1", project_id="project-1",
            workspace_id="workspace_1234567890123456",
            proposal_id="proposal-1", proposal_version=2, files=files,
            challenge=CHALLENGE,
            replay_cache=replay,
        )


def test_capability_rejects_changed_content_and_wrong_workspace():
    settings, public_keys, files = _fixture()
    token, _, _ = issue_patch_apply_capability(
        settings=settings,
        principal_issuer="https://identity.odei.example",
        principal_subject="user-123",
        organization_id="org-1", project_id="project-1",
        workspace_id="workspace_1234567890123456",
        proposal_id="proposal-1", proposal_version=2, files=files,
        challenge=CHALLENGE,
    )
    replay = CapabilityReplayCache()
    changed = [dict(files[0], content="different")]
    with pytest.raises(InvalidPatchCapability):
        verify_patch_apply_capability(
            token, public_keys=public_keys, issuer="https://api.odei.example",
            organization_id="org-1", project_id="project-1",
            workspace_id="workspace_1234567890123456",
            proposal_id="proposal-1", proposal_version=2, files=changed,
            challenge=CHALLENGE,
            replay_cache=replay,
        )
    with pytest.raises(InvalidPatchCapability):
        verify_patch_apply_capability(
            token, public_keys=public_keys, issuer="https://api.odei.example",
            organization_id="org-1", project_id="project-1",
            workspace_id="workspace_different123456",
            proposal_id="proposal-1", proposal_version=2, files=files,
            challenge=CHALLENGE, replay_cache=replay,
        )


def test_capability_rejects_untrusted_keys_and_invalid_workspace_or_file_hash():
    _, _, files = _fixture()
    with pytest.raises(PatchApprovalNotConfigured):
        verify_patch_apply_capability(
            "x", public_keys={}, issuer="https://api.odei.example",
            organization_id="org-1", project_id="project-1",
            workspace_id="workspace_1234567890123456",
            proposal_id="proposal-1", proposal_version=2, files=files,
            challenge=CHALLENGE, replay_cache=CapabilityReplayCache(),
        )
    with pytest.raises(PatchApprovalError):
        canonical_patch_digest(
            workspace_id="../escape", proposal_id="proposal-1",
            proposal_version=2, files=files,
        )
    with pytest.raises(PatchApprovalError):
        canonical_patch_digest(
            workspace_id="workspace_1234567890123456", proposal_id="proposal-1",
            proposal_version=2, files=[dict(files[0], result_sha256="0" * 64)],
        )


def test_patch_approval_settings_must_be_configured_as_a_complete_keyset():
    with pytest.raises(ValueError, match="must be configured together"):
        Settings(patch_approval_issuer="https://api.odei.example")


def test_capability_expiry_is_enforced():
    settings, public_keys, files = _fixture()
    expired_at = int(time.time()) - 600
    token, _, _ = issue_patch_apply_capability(
        settings=settings,
        principal_issuer="https://identity.odei.example",
        principal_subject="user-123",
        organization_id="org-1", project_id="project-1",
        workspace_id="workspace_1234567890123456",
        proposal_id="proposal-1", proposal_version=2, files=files,
        challenge=CHALLENGE,
        now=expired_at,
    )
    with pytest.raises(InvalidPatchCapability):
        verify_patch_apply_capability(
            token, public_keys=public_keys, issuer="https://api.odei.example",
            organization_id="org-1", project_id="project-1",
            workspace_id="workspace_1234567890123456",
            proposal_id="proposal-1", proposal_version=2, files=files,
            challenge=CHALLENGE, replay_cache=CapabilityReplayCache(),
        )


def test_pinned_public_key_map_is_validated_before_companion_writes():
    _, public_keys, _ = _fixture()
    validate_patch_approval_public_keys(public_keys)
    with pytest.raises(PatchApprovalNotConfigured):
        validate_patch_approval_public_keys({"untrusted": "not-a-valid-key"})



@pytest.mark.parametrize(
    "paths",
    [
        ("src", "src/main.py"),
        ("src/main.py", "src"),
        ("SRC", "src/main.py"),
        ("src/main.py", "SRC"),
    ],
)
def test_capability_digest_rejects_file_directory_path_collisions(paths):
    content = "new"
    items = [
        {
            "path": path,
            "operation": "create",
            "base_sha256": None,
            "result_sha256": sha256_text(content),
            "content": content,
        }
        for path in paths
    ]
    with pytest.raises(PatchApprovalError, match="file-directory-conflicting"):
        canonical_patch_digest(
            workspace_id="workspace_1234567890123456",
            proposal_id="proposal-hierarchy",
            proposal_version=1,
            files=items,
        )


def test_durable_replay_store_survives_recreation_and_is_atomic(tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    database = tmp_path / "state" / "capability-replays.sqlite3"
    first = DurableCapabilityReplayStore(database, clock=lambda: 1_000)
    assert first.consume("capability-one", 1_100) is True

    restarted = DurableCapabilityReplayStore(database, clock=lambda: 1_000)
    assert restarted.consume("capability-one", 1_100) is False

    competing = [
        DurableCapabilityReplayStore(database, clock=lambda: 1_000)
        for _ in range(8)
    ]
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(
            lambda store: store.consume("capability-race", 1_100), competing
        ))
    assert results.count(True) == 1
    assert results.count(False) == 7


def test_durable_replay_store_rejects_invalid_identifiers_and_expiry(tmp_path):
    store = DurableCapabilityReplayStore(
        tmp_path / "capability-replays.sqlite3", clock=lambda: 1_000
    )
    assert store.consume("", 1_100) is False
    assert store.consume("invalid id", 1_100) is False
    assert store.consume("valid-id", True) is False
    assert store.consume("expired-id", 1_000) is False


def test_durable_replay_store_fails_closed_when_database_is_unavailable(tmp_path):
    blocked_path = tmp_path / "is-a-directory"
    blocked_path.mkdir()
    with pytest.raises(PatchReplayStoreUnavailable):
        DurableCapabilityReplayStore(blocked_path)
