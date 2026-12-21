import hashlib
import time

import pytest

from odei_training_worker.contract import (
    ContractError, EnvelopeReplayGuard, ResourceLimits, sign_envelope,
    stage_artifact, verify_envelope,
)

SECRET = b"x" * 32


def payload():
    now = int(time.time())
    return {
        "schema_version": 1,
        "job_id": "b" * 32,
        "organization_id": "org-1",
        "project_id": "project-1",
        "dataset_fingerprint": "sha256:dataset",
        "base_model_revision": "model@revision",
        "recipe_id": "lora-v1",
        "issued_at": now,
        "expires_at": now + 300,
        "idempotency_key": "request-1",
        "resource_limits": {
            "cpu_cores": 4, "memory_mb": 4096, "gpu_count": 0,
            "disk_mb": 4096, "wall_time_seconds": 600,
        },
    }


def test_signed_envelope_verifies_and_limits_are_normalized():
    body = payload()
    envelope = {**body, "signature": sign_envelope(body, SECRET)}
    verified = verify_envelope(envelope, SECRET)
    assert verified["job_id"] == body["job_id"]
    assert verified["resource_limits"]["cpu_cores"] == 4


def test_signature_expiry_and_resource_bounds_are_enforced():
    body = payload()
    envelope = {**body, "signature": sign_envelope(body, SECRET)}
    envelope["resource_limits"]["cpu_cores"] = 999
    with pytest.raises(ContractError):
        verify_envelope(envelope, SECRET)


def test_verified_envelope_can_only_be_consumed_once(tmp_path):
    body = payload()
    envelope = {**body, "signature": sign_envelope(body, SECRET)}
    verified = verify_envelope(envelope, SECRET)
    guard = EnvelopeReplayGuard(tmp_path / "replay.sqlite")
    guard.consume(verified)
    with pytest.raises(ContractError):
        guard.consume(verified)


def test_replay_guard_scopes_idempotency_to_organization(tmp_path):
    guard = EnvelopeReplayGuard(tmp_path / "replay.sqlite")
    first = {
        "organization_id": "org-a", "idempotency_key": "same",
        "job_id": "a" * 32, "expires_at": 500,
    }
    second = {
        "organization_id": "org-b", "idempotency_key": "same",
        "job_id": "b" * 32, "expires_at": 500,
    }
    guard.consume(first, now=100)
    guard.consume(second, now=100)


def test_artifact_staging_is_hashed_and_copies_bytes(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "weights.bin").write_bytes(b"adapter")
    staged = stage_artifact(source, "weights.bin", tmp_path / "staged")
    assert staged["sha256"] == hashlib.sha256(b"adapter").hexdigest()
    assert open(staged["artifact_path"], "rb").read() == b"adapter"


def test_artifact_staging_rejects_traversal(tmp_path):
    with pytest.raises(ContractError):
        stage_artifact(tmp_path, "../outside", tmp_path / "staged")


def test_invalid_resource_limit_types_rejected():
    with pytest.raises(ContractError):
        ResourceLimits.parse({
            "cpu_cores": True, "memory_mb": 1024, "gpu_count": 0,
            "disk_mb": 1024, "wall_time_seconds": 60,
        })


@pytest.mark.parametrize("relative_path", ["", ".", "../outside", "/etc/passwd", None])
def test_artifact_staging_rejects_non_relative_or_unnormalized_paths(tmp_path, relative_path):
    source = tmp_path / "source"
    source.mkdir()
    with pytest.raises(ContractError, match="normalized relative path"):
        stage_artifact(source, relative_path, tmp_path / "staged")


def test_artifact_staging_rejects_symlinked_parent_even_when_target_is_inside_root(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    real = source / "real"
    real.mkdir()
    (real / "weights.bin").write_bytes(b"adapter")
    (source / "alias").symlink_to(real, target_is_directory=True)

    with pytest.raises(ContractError, match="non-symlink"):
        stage_artifact(source, "alias/weights.bin", tmp_path / "staged")


@pytest.mark.parametrize("schema_version", [True, 1.0, "1", 2])
def test_signed_envelope_rejects_non_integer_or_unsupported_schema_versions(schema_version):
    body = {**payload(), "schema_version": schema_version}
    envelope = {**body, "signature": sign_envelope(body, SECRET)}
    with pytest.raises(ContractError, match="schema"):
        verify_envelope(envelope, SECRET)


@pytest.mark.parametrize("now", [True, -1, 1.5, "100"])
def test_signed_envelope_rejects_invalid_clock_values(now):
    body = payload()
    envelope = {**body, "signature": sign_envelope(body, SECRET)}
    with pytest.raises(ContractError, match="clock"):
        verify_envelope(envelope, SECRET, now=now)


@pytest.mark.parametrize("max_lifetime", [True, 0, -1, 86_401, 1.5, "900"])
def test_signed_envelope_rejects_invalid_lifetime_policy(max_lifetime):
    body = payload()
    envelope = {**body, "signature": sign_envelope(body, SECRET)}
    with pytest.raises(ContractError, match="lifetime"):
        verify_envelope(envelope, SECRET, max_lifetime_seconds=max_lifetime)


@pytest.mark.parametrize("expires_at", [True, 500.0, "500", 0])
def test_replay_guard_rejects_malformed_expiry_before_database_write(tmp_path, expires_at):
    guard = EnvelopeReplayGuard(tmp_path / "replay-invalid.sqlite")
    with pytest.raises(ContractError, match="expiry"):
        guard.consume({
            "organization_id": "org", "idempotency_key": "request",
            "job_id": "a" * 32, "expires_at": expires_at,
        }, now=100)


def test_replay_guard_rejects_invalid_clock_and_job_identity(tmp_path):
    guard = EnvelopeReplayGuard(tmp_path / "replay-invalid.sqlite")
    valid = {
        "organization_id": "org", "idempotency_key": "request",
        "job_id": "a" * 32, "expires_at": 500,
    }
    for now in (True, -1, 1.5, "100"):
        with pytest.raises(ContractError, match="clock"):
            guard.consume(valid, now=now)
    for job_id in (True, "not-a-job-id", "A" * 32):
        with pytest.raises(ContractError, match="identity"):
            guard.consume({**valid, "job_id": job_id}, now=100)


def test_canonical_json_rejects_non_finite_values():
    from odei_training_worker.contract import canonical_json

    with pytest.raises(ContractError, match="canonical JSON"):
        canonical_json({"metric": float("nan")})
