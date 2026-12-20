from dataclasses import dataclass, field
from datetime import datetime, timezone
from io import BytesIO

import pytest

pytest.importorskip("PIL")

from PIL import Image

from odei_api.nexus_image_worker import NexusImageVerificationWorker
from odei_api.services.nexus_image_verification import (
    NexusImageVerificationError,
    retrieve_clean_image_for_owner,
    verify_and_promote_quarantined_image,
)
from odei_api.services.nexus_malware_scanner import MalwareVerdict


def png_bytes():
    stream = BytesIO()
    Image.new("RGB", (4, 3), (10, 20, 30)).save(stream, format="PNG")
    return stream.getvalue()


@dataclass
class Verdict:
    verdict: MalwareVerdict = MalwareVerdict.CLEAN
    engine: str = "clamav"
    signature_version: str = "27801"
    signature_updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class Scanner:
    def __init__(self, verdict=None, error=None):
        self.verdict = verdict or Verdict()
        self.error = error
        self.scanned = None

    async def scan(self, payload):
        self.scanned = payload
        if self.error:
            raise self.error
        return self.verdict


class Store:
    def __init__(self, payload=None):
        import hashlib
        self.payload = payload if payload is not None else png_bytes()
        self.digest = hashlib.sha256(self.payload).hexdigest()
        self.status = "quarantined"
        self.worker_id = "worker-test"
        self.lease_id = "d" * 32
        self.scope = {
            "attachment_id": "a" * 32, "organization_id": "org", "project_id": "project",
            "conversation_id": "conversation", "owner_issuer": "issuer", "owner_subject": "subject",
        }

    async def get_quarantined_payload_for_owner(self, **scope):
        worker_id = scope.pop("worker_id")
        lease_id = scope.pop("lease_id")
        if (scope != self.scope or self.status != "quarantined"
                or worker_id != self.worker_id or lease_id != self.lease_id):
            return None
        return {"payload": self.payload, "mime_type": "image/png",
                "sha256": self.digest, "byte_size": len(self.payload)}

    async def promote_clean_if_quarantined(self, **values):
        worker_id = values.pop("worker_id")
        lease_id = values.pop("lease_id")
        if (self.status != "quarantined" or values["expected_sha256"] != self.digest
                or worker_id != self.worker_id or lease_id != self.lease_id
                or any(values[k] != v for k, v in self.scope.items())):
            return False
        self.status = "clean"
        self.width, self.height = values["width"], values["height"]
        return True

    async def get_clean_payload_for_owner(self, **scope):
        if (self.status != "clean" or scope["expected_sha256"] != self.digest
                or any(scope[k] != v for k, v in self.scope.items())):
            return None
        return {"payload": self.payload}


@pytest.mark.asyncio
async def test_exact_stored_bytes_scanned_decoded_and_atomically_promoted():
    store, scanner = Store(), Scanner()
    result = await verify_and_promote_quarantined_image(
        store, scanner, **store.scope, worker_id=store.worker_id, lease_id=store.lease_id,
    )
    assert scanner.scanned == store.payload
    assert (result.width, result.height) == (4, 3)
    assert store.status == "clean"


@pytest.mark.asyncio
async def test_stale_worker_lease_cannot_read_or_promote_image():
    store, scanner = Store(), Scanner()
    active_lease = store.lease_id
    store.lease_id = "e" * 32
    with pytest.raises(NexusImageVerificationError, match="not found"):
        await verify_and_promote_quarantined_image(
            store, scanner, **store.scope,
            worker_id=store.worker_id, lease_id=active_lease,
        )
    assert scanner.scanned is None
    assert store.status == "quarantined"


@pytest.mark.asyncio
async def test_infected_image_stays_quarantined():
    store = Store()
    scanner = Scanner(Verdict(verdict=MalwareVerdict.INFECTED))
    with pytest.raises(NexusImageVerificationError, match="malware_detected"):
        await verify_and_promote_quarantined_image(
            store, scanner, **store.scope, worker_id=store.worker_id, lease_id=store.lease_id,
        )
    assert store.status == "quarantined"


@pytest.mark.asyncio
async def test_scanner_failure_leaves_quarantine_unchanged():
    store = Store()
    scanner = Scanner(error=RuntimeError("daemon unavailable"))
    with pytest.raises(RuntimeError):
        await verify_and_promote_quarantined_image(
            store, scanner, **store.scope, worker_id=store.worker_id, lease_id=store.lease_id,
        )
    assert store.status == "quarantined"


@pytest.mark.asyncio
async def test_tampered_stored_bytes_are_rejected_before_scan():
    store = Store()
    store.payload += b"tamper"
    scanner = Scanner()
    with pytest.raises(NexusImageVerificationError, match="integrity"):
        await verify_and_promote_quarantined_image(
            store, scanner, **store.scope, worker_id=store.worker_id, lease_id=store.lease_id,
        )
    assert scanner.scanned is None
    assert store.status == "quarantined"


@pytest.mark.asyncio
async def test_clean_retrieval_requires_owner_scope_and_digest():
    store = Store()
    await verify_and_promote_quarantined_image(
        store, Scanner(), **store.scope, worker_id=store.worker_id, lease_id=store.lease_id,
    )
    payload = await retrieve_clean_image_for_owner(
        store, **store.scope, expected_sha256=store.digest,
    )
    assert payload == store.payload
    with pytest.raises(NexusImageVerificationError):
        await retrieve_clean_image_for_owner(
            store, **{**store.scope, "owner_subject": "other"},
            expected_sha256=store.digest,
        )


class LeasedWorkerStore(Store):
    def __init__(self):
        super().__init__()
        self.released = []

    async def claim_next_for_verification(self, **kwargs):
        self.worker_id = kwargs["worker_id"]
        self.lease_id = kwargs["lease_id"]
        return {**self.scope, "scan_attempts": 1, "sha256": self.digest}

    async def release_verification_claim(self, **kwargs):
        self.released.append(kwargs)
        return True

    async def reject_quarantined_image(self, **kwargs):
        self.rejected = kwargs["reason_code"]
        self.status = "rejected"
        return True


@pytest.mark.asyncio
async def test_worker_claims_and_processes_quarantined_image():
    store, scanner = LeasedWorkerStore(), Scanner()
    worker = NexusImageVerificationWorker(
        store=store, scanner=scanner, worker_id="worker-test", poll_seconds=1,
    )
    assert await worker.run_once()
    assert store.status == "clean"
    assert scanner.scanned == store.payload
    assert store.released == []


@pytest.mark.asyncio
async def test_worker_releases_failed_image_for_bounded_retry():
    store = LeasedWorkerStore()
    scanner = Scanner(error=RuntimeError("clamd unavailable"))
    worker = NexusImageVerificationWorker(
        store=store, scanner=scanner, worker_id="worker-test", poll_seconds=1,
    )
    assert await worker.run_once()
    assert store.status == "quarantined"
    assert len(store.released) == 1
    assert store.released[0]["scan_attempts"] == 1


@pytest.mark.asyncio
async def test_worker_rejects_infected_image_without_retrying():
    store = LeasedWorkerStore()
    scanner = Scanner(Verdict(verdict=MalwareVerdict.INFECTED))
    worker = NexusImageVerificationWorker(
        store=store, scanner=scanner, worker_id="worker-test", poll_seconds=1,
    )
    assert await worker.run_once()
    assert store.status == "rejected"
    assert store.rejected == "malware_detected"
    assert store.released == []
