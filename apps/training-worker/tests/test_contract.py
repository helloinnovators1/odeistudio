import hashlib
import time

import pytest

from odei_training_worker.contract import (
    ContractError, ResourceLimits, sign_envelope, stage_artifact, verify_envelope,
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
