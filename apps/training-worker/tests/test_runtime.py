import time

import pytest

from odei_training_worker.contract import ContractError, sign_envelope
from odei_training_worker.leases import LeaseError
from odei_training_worker.runtime import WorkerCoordinator


SECRET = b"w" * 32


def envelope(job_id=None, key="idem-1"):
    now = int(time.time())
    payload = {
        "schema_version": 1,
        "job_id": job_id or "c" * 32,
        "organization_id": "org-1",
        "project_id": "project-1",
        "dataset_fingerprint": "dataset-sha256",
        "base_model_revision": "base-r1",
        "recipe_id": "lora-v1",
        "issued_at": now,
        "expires_at": now + 300,
        "idempotency_key": key,
        "resource_limits": {
            "cpu_cores": 2, "memory_mb": 2048, "gpu_count": 0,
            "disk_mb": 1024, "wall_time_seconds": 60,
        },
    }
    return {**payload, "signature": sign_envelope(payload, SECRET)}


def test_coordinator_admits_once_and_fences_stale_session(tmp_path):
    coordinator = WorkerCoordinator(
        lease_database=tmp_path / "leases.sqlite",
        replay_database=tmp_path / "replay.sqlite",
        signing_secret=SECRET,
    )
    first = coordinator.admit(envelope(), owner_id="worker-a")
    coordinator.assert_current(first)
    coordinator.release(first)
    with pytest.raises(LeaseError):
        coordinator.assert_current(first)
    with pytest.raises(ContractError):
        coordinator.admit(envelope(), owner_id="worker-b")


def test_coordinator_rejects_duplicate_job_admission(tmp_path):
    coordinator = WorkerCoordinator(
        lease_database=tmp_path / "leases.sqlite",
        replay_database=tmp_path / "replay.sqlite",
        signing_secret=SECRET,
    )
    coordinator.admit(envelope(), owner_id="worker-a")
    with pytest.raises(LeaseError):
        coordinator.admit(envelope(job_id="d" * 32), owner_id="worker-b")


def test_coordinator_renews_only_current_session(tmp_path):
    coordinator = WorkerCoordinator(
        lease_database=tmp_path / "leases.sqlite",
        replay_database=tmp_path / "replay.sqlite",
        signing_secret=SECRET,
    )
    session = coordinator.admit(envelope(), owner_id="worker-a")
    coordinator.renew(session, ttl_seconds=90)
    coordinator.assert_current(session)
