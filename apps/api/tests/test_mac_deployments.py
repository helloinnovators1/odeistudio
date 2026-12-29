import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient

from odei_api.services.mac_deployments import (
    MacDeploymentConflict,
    MacDeploymentError,
    MongoMacDeploymentStore,
)


class DuplicateKeyError(Exception):
    pass


class Attempts:
    def __init__(self):
        self.items = {}
        self.server_now = datetime.now(timezone.utc)

    def _value(self, expression, row):
        if expression == "$" + "$NOW":
            return self.server_now
        if isinstance(expression, str) and expression.startswith("$"):
            return row.get(expression[1:])
        if isinstance(expression, dict) and "$add" in expression:
            values = [self._value(value, row) for value in expression["$add"]]
            if isinstance(values[0], datetime):
                return values[0] + timedelta(milliseconds=values[1])
            return sum(values)
        return expression

    def _matches_expression(self, expression, row):
        operator, operands = next(iter(expression.items()))
        left, right = (self._value(value, row) for value in operands)
        return left > right if operator == "$gt" else left <= right

    async def create_index(self, *_args, **_kwargs):
        return None

    async def insert_one(self, item, session=None):
        key = (item["environment"], item["idempotency_key"])
        if any((x["environment"], x["idempotency_key"]) == key for x in self.items.values()):
            raise DuplicateKeyError()
        self.items[item["_id"]] = dict(item)

    async def find_one(self, query, session=None):
        return next((dict(item) for item in self.items.values()
                     if all(item.get(k) == v for k, v in query.items())), None)

    async def find_one_and_update(self, query, update, sort=None, return_document=True):
        def matches(candidate, condition):
            for key, value in condition.items():
                if key == "$or":
                    if not any(matches(candidate, branch) for branch in value):
                        return False
                elif key == "$expr":
                    if not self._matches_expression(value, candidate):
                        return False
                elif isinstance(value, dict):
                    actual = candidate.get(key)
                    if "$lt" in value and not (actual is not None and actual < value["$lt"]):
                        return False
                    if "$lte" in value and not (actual is not None and actual <= value["$lte"]):
                        return False
                    if "$gt" in value and not (actual is not None and actual > value["$gt"]):
                        return False
                    if "$gte" in value and not (actual is not None and actual >= value["$gte"]):
                        return False
                elif candidate.get(key) != value:
                    return False
            return True
        candidates = [candidate for candidate in self.items.values() if matches(candidate, query)]
        if sort:
            key, direction = sort[0]
            candidates.sort(key=lambda item: item.get(key), reverse=direction < 0)
        item = candidates[0] if candidates else None
        if item is None:
            return None
        if isinstance(update, list):
            for stage in update:
                for key, value in stage.get("$set", {}).items():
                    item[key] = self._value(value, item)
        else:
            item.update(update.get("$set", {}))
            for key, value in update.get("$inc", {}).items():
                item[key] = item.get(key, 0) + value
        return dict(item)


class Environments:
    def __init__(self, status="approved"):
        self.status = status

    async def get(self, environment, session=None):
        return {"versions": [{"version": 7, "status": self.status, "config": {}}]}



def _install_mac_worker_clock_skew(monkeypatch, *, days):
    from odei_api.services import mac_deployments

    class SkewedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return super().now(tz) + timedelta(days=days)

    monkeypatch.setattr(mac_deployments, "datetime", SkewedDateTime)


@pytest.mark.asyncio
async def test_mac_deployment_worker_lease_uses_database_clock_when_worker_is_ahead(monkeypatch):
    _install_mac_worker_clock_skew(monkeypatch, days=2)
    attempts = Attempts()
    store = MongoMacDeploymentStore(attempts, Environments())
    attempt = await store.create_attempt(
        environment="staging", version=7, provider="aws",
        idempotency_key="clock-ahead-request", actor="oidc-operator",
    )

    claimed = await store.claim(
        attempt_id=attempt["_id"], worker_id="worker-a", lease_seconds=60,
    )
    assert claimed["lease_expires_at"] == attempts.server_now + timedelta(seconds=60)
    heartbeat = await store.heartbeat(
        attempt_id=attempt["_id"], worker_id="worker-a", lease_seconds=90,
    )
    assert heartbeat["lease_expires_at"] == attempts.server_now + timedelta(seconds=90)
    finished = await store.finish(
        attempt_id=attempt["_id"], worker_id="worker-a", verified=True,
        provider_deployment_id="deployment-clock", result_summary="Verified",
    )
    assert finished["finished_at"] == attempts.server_now


@pytest.mark.asyncio
async def test_mac_deployment_expiry_uses_database_clock_when_worker_is_behind(monkeypatch):
    _install_mac_worker_clock_skew(monkeypatch, days=-2)
    attempts = Attempts()
    store = MongoMacDeploymentStore(attempts, Environments())
    attempt = await store.create_attempt(
        environment="staging", version=7, provider="aws",
        idempotency_key="clock-behind-request", actor="oidc-operator",
    )
    await store.claim(
        attempt_id=attempt["_id"], worker_id="worker-a", lease_seconds=15,
    )
    attempts.items[attempt["_id"]]["lease_expires_at"] = attempts.server_now - timedelta(seconds=1)

    with pytest.raises(MacDeploymentConflict, match="expired"):
        await store.heartbeat(
            attempt_id=attempt["_id"], worker_id="worker-a", lease_seconds=30,
        )
    reclaimed = await store.claim(
        attempt_id=attempt["_id"], worker_id="worker-b", lease_seconds=30,
    )
    assert reclaimed["worker_id"] == "worker-b"
    assert reclaimed["attempt_count"] == 2


@pytest.mark.asyncio
async def test_mac_claim_next_uses_database_clock_when_worker_is_ahead(monkeypatch):
    _install_mac_worker_clock_skew(monkeypatch, days=2)
    attempts = Attempts()
    store = MongoMacDeploymentStore(attempts, Environments())
    await store.create_attempt(
        environment="staging", version=7, provider="aws",
        idempotency_key="claim-next-clock-123", actor="oidc-operator",
    )
    claimed = await store.claim_next(worker_id="queue-worker", lease_seconds=45)
    assert claimed is not None
    assert claimed["lease_expires_at"] == attempts.server_now + timedelta(seconds=45)
    assert claimed["started_at"] == attempts.server_now

@pytest.mark.asyncio
async def test_deployment_attempt_is_idempotent_and_only_approved_revisions_are_eligible():
    attempts = Attempts()
    store = MongoMacDeploymentStore(attempts, Environments())
    await store.initialize()
    args = {"environment": "staging", "version": 7, "provider": "aws",
            "idempotency_key": "request-12345678", "actor": "oidc-operator"}
    first = await store.create_attempt(**args)
    second = await store.create_attempt(**args)
    assert first["_id"] == second["_id"]
    assert first["state"] == "queued"
    with pytest.raises(MacDeploymentConflict):
        await store.create_attempt(**{**args, "actor": "oidc-another-operator"})
    with pytest.raises(MacDeploymentConflict):
        await store.create_attempt(**{**args, "provider": "azure"})
    with pytest.raises(MacDeploymentError):
        await MongoMacDeploymentStore(Attempts(), Environments("draft")).create_attempt(**args)


@pytest.mark.asyncio
async def test_only_one_worker_can_claim_and_finish_attempt_and_success_requires_verification():
    store = MongoMacDeploymentStore(Attempts(), Environments())
    attempt = await store.create_attempt(
        environment="production", version=7, provider="aws",
        idempotency_key="request-abcdefgh", actor="oidc-operator",
    )
    running = await store.claim(attempt_id=attempt["_id"], worker_id="worker-1")
    assert running["state"] == "running"
    with pytest.raises(MacDeploymentConflict):
        await store.claim(attempt_id=attempt["_id"], worker_id="worker-2")
    failed_verification = await store.finish(
        attempt_id=attempt["_id"], worker_id="worker-1", verified=False,
        provider_deployment_id="deploy-42", result_summary="Health check failed",
    )
    assert failed_verification["state"] == "verification_failed"
    assert failed_verification["verified"] is False
    with pytest.raises(MacDeploymentConflict):
        await store.finish(
            attempt_id=attempt["_id"], worker_id="worker-1", verified=True,
            provider_deployment_id="deploy-42", result_summary="Retry",
        )


@pytest.mark.asyncio
async def test_worker_ownership_and_bounded_result_are_enforced():
    store = MongoMacDeploymentStore(Attempts(), Environments())
    attempt = await store.create_attempt(
        environment="staging", version=7, provider="aws",
        idempotency_key="request-zyxwvuts", actor="oidc-operator",
    )
    await store.claim(attempt_id=attempt["_id"], worker_id="worker-1")
    with pytest.raises(MacDeploymentConflict):
        await store.fail(attempt_id=attempt["_id"], worker_id="worker-2", reason="no")
    with pytest.raises(MacDeploymentError):
        await store.finish(
            attempt_id=attempt["_id"], worker_id="worker-1", verified=True,
            provider_deployment_id=None, result_summary="x" * 501,
        )



@pytest.mark.asyncio
async def test_worker_lease_heartbeat_expiry_reclaim_and_fencing():
    attempts = Attempts()
    store = MongoMacDeploymentStore(attempts, Environments())
    attempt = await store.create_attempt(
        environment="staging", version=7, provider="aws",
        idempotency_key="lease-request-123", actor="oidc-operator",
    )
    first = await store.claim(
        attempt_id=attempt["_id"], worker_id="worker-1", lease_seconds=15,
    )
    assert first["attempt_count"] == 1
    assert first["lease_expires_at"] > datetime.now(timezone.utc)
    renewed = await store.heartbeat(
        attempt_id=attempt["_id"], worker_id="worker-1", lease_seconds=60,
    )
    assert renewed["lease_expires_at"] > first["lease_expires_at"]
    with pytest.raises(MacDeploymentConflict):
        await store.claim(attempt_id=attempt["_id"], worker_id="worker-2")

    # Simulate a crashed worker by expiring its persisted lease.
    attempts.items[attempt["_id"]]["lease_expires_at"] = (
        datetime.now(timezone.utc) - timedelta(seconds=1)
    )
    second = await store.claim(
        attempt_id=attempt["_id"], worker_id="worker-2", lease_seconds=30,
    )
    assert second["attempt_count"] == 2
    with pytest.raises(MacDeploymentConflict):
        await store.finish(
            attempt_id=attempt["_id"], worker_id="worker-1", verified=True,
            provider_deployment_id="stale-worker", result_summary="Stale completion",
        )
    completed = await store.finish(
        attempt_id=attempt["_id"], worker_id="worker-2", verified=True,
        provider_deployment_id="deployment-2", result_summary="Verified",
    )
    assert completed["state"] == "succeeded"
    assert completed["lease_expires_at"] is None


@pytest.mark.asyncio
async def test_worker_lease_and_retry_limits_reject_invalid_values():
    store = MongoMacDeploymentStore(Attempts(), Environments())
    attempt = await store.create_attempt(
        environment="staging", version=7, provider="aws",
        idempotency_key="lease-request-456", actor="oidc-operator",
    )
    with pytest.raises(MacDeploymentError):
        await store.claim(attempt_id=attempt["_id"], worker_id="worker-1", lease_seconds=True)
    with pytest.raises(MacDeploymentError):
        await store.claim(attempt_id=attempt["_id"], worker_id="worker-1", max_attempts=0)



@pytest.mark.asyncio
async def test_claim_next_reclaims_expired_lease_and_terminalizes_retry_exhaustion():
    attempts = Attempts()
    store = MongoMacDeploymentStore(attempts, Environments())
    queued = await store.create_attempt(
        environment="staging", version=7, provider="aws",
        idempotency_key="queue-recovery-123", actor="oidc-operator",
    )
    first = await store.claim(
        attempt_id=queued["_id"], worker_id="worker-crashed",
        lease_seconds=15, max_attempts=2,
    )
    assert first["attempt_count"] == 1
    attempts.items[queued["_id"]]["lease_expires_at"] = (
        datetime.now(timezone.utc) - timedelta(seconds=1)
    )
    recovered = await store.claim_next(
        worker_id="worker-recovered", lease_seconds=30, max_attempts=2,
    )
    assert recovered["_id"] == queued["_id"]
    assert recovered["attempt_count"] == 2
    assert recovered["worker_id"] == "worker-recovered"

    attempts.items[queued["_id"]]["lease_expires_at"] = (
        datetime.now(timezone.utc) - timedelta(seconds=1)
    )
    exhausted = await store.claim_next(
        worker_id="worker-last", lease_seconds=30, max_attempts=2,
    )
    assert exhausted is None
    terminal = attempts.items[queued["_id"]]
    assert terminal["state"] == "failed"
    assert terminal["verified"] is False
    assert terminal["lease_expires_at"] is None
    assert terminal["attempt_count"] == 2



@pytest.mark.asyncio
@pytest.mark.parametrize("versions", [
    None,
    {},
    [{"version": True, "status": "approved", "config": {}}],
    [{"version": 7, "status": [], "config": {}}],
    [{"version": 7, "status": "approved", "config": []}],
    [
        {"version": 7, "status": "approved", "config": {}},
        {"version": 7, "status": "promoted", "config": {}},
    ],
    [
        {"version": 6, "status": "approved", "config": {}},
        {"version": 7, "status": "approved", "config": {}},
        "corrupt-unselected-revision",
    ],
])
async def test_deployment_request_rejects_corrupt_persisted_revision_history(versions):
    class CorruptEnvironments:
        async def get(self, environment, session=None):
            return {"versions": versions}

    store = MongoMacDeploymentStore(Attempts(), CorruptEnvironments())
    with pytest.raises(MacDeploymentError, match="Persisted environment"):
        await store.create_attempt(
            environment="staging", version=7, provider="aws",
            idempotency_key="corrupt-request-123", actor="oidc-operator",
        )


@pytest.mark.asyncio
async def test_deployment_request_rejects_registrar_only_provider_before_queueing():
    attempts = Attempts()
    store = MongoMacDeploymentStore(attempts, Environments())
    with pytest.raises(MacDeploymentError, match="not a deployment target"):
        await store.create_attempt(
            environment="staging", version=7, provider="namecheap",
            idempotency_key="registrar-request-123", actor="oidc-operator",
        )
    assert attempts.items == {}


@pytest.mark.asyncio
async def test_deployment_request_rejects_non_mapping_environment_record():
    class CorruptEnvironments:
        async def get(self, environment, session=None):
            return ["not", "an", "environment"]

    store = MongoMacDeploymentStore(Attempts(), CorruptEnvironments())
    with pytest.raises(MacDeploymentError, match="environment record"):
        await store.create_attempt(
            environment="staging", version=7, provider="aws",
            idempotency_key="record-request-123", actor="oidc-operator",
        )

@pytest.mark.asyncio
@pytest.mark.parametrize(("method", "kwargs"), [
    ("heartbeat", {"attempt_id": "invalid", "worker_id": "worker-1"}),
    ("record_provider_deployment", {
        "attempt_id": "invalid", "worker_id": "worker-1",
        "provider_deployment_id": "deployment-1",
    }),
    ("finish", {
        "attempt_id": "a" * 32, "worker_id": "bad worker", "verified": True,
        "provider_deployment_id": "deployment-1", "result_summary": "verified",
    }),
    ("fail", {"attempt_id": "invalid", "worker_id": "worker-1", "reason": "failed"}),
    ("get", {"attempt_id": "invalid"}),
])
async def test_worker_ledger_rejects_malformed_attempt_and_worker_identity_before_database(method, kwargs):
    class NeverUsedAttempts:
        def __getattr__(self, name):
            async def fail_if_called(*_args, **_kwargs):
                raise AssertionError(f"database method {name} must not be called")
            return fail_if_called

    store = MongoMacDeploymentStore(NeverUsedAttempts(), Environments())
    with pytest.raises(MacDeploymentError, match="invalid"):
        await getattr(store, method)(**kwargs)


@pytest.mark.asyncio
async def test_targeted_claim_terminalizes_expired_lease_at_retry_ceiling():
    attempts = Attempts()
    store = MongoMacDeploymentStore(attempts, Environments())
    queued = await store.create_attempt(
        environment="staging", version=7, provider="aws",
        idempotency_key="targeted-exhaustion-123", actor="oidc-operator",
    )
    running = await store.claim(
        attempt_id=queued["_id"], worker_id="worker-crashed",
        lease_seconds=15, max_attempts=1,
    )
    assert running["attempt_count"] == 1
    attempts.items[queued["_id"]]["lease_expires_at"] = (
        datetime.now(timezone.utc) - timedelta(seconds=1)
    )

    with pytest.raises(MacDeploymentConflict, match="retry limit"):
        await store.claim(
            attempt_id=queued["_id"], worker_id="worker-retry",
            lease_seconds=15, max_attempts=1,
        )

    terminal = attempts.items[queued["_id"]]
    assert terminal["state"] == "failed"
    assert terminal["verified"] is False
    assert terminal["lease_expires_at"] is None
    assert terminal["attempt_count"] == 1
    assert terminal["finished_at"] is not None

@pytest.mark.asyncio
@pytest.mark.parametrize("worker_clock_skew_days", [2, -2])
async def test_mac_deployment_worker_lease_uses_real_mongodb_clock(
    monkeypatch, worker_clock_skew_days,
):
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    from odei_api.services import mac_deployments

    class SkewedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return super().now(tz) + timedelta(days=worker_clock_skew_days)

    monkeypatch.setattr(mac_deployments, "datetime", SkewedDateTime)
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_mac_clock_{uuid4().hex}"
    database = client[database_name]
    store = MongoMacDeploymentStore(database["attempts"], Environments())
    try:
        await store.initialize()
        attempt = await store.create_attempt(
            environment="staging", version=7, provider="aws",
            idempotency_key=f"clock-skew-{uuid4().hex}",
            actor="oidc-operator",
        )
        await store.claim(
            attempt_id=attempt["_id"], worker_id="clock-worker-a",
            lease_seconds=60,
        )
        row = await database["attempts"].find_one({"_id": attempt["_id"]})
        real_now = datetime.now(timezone.utc)
        assert row is not None
        expiry = row["lease_expires_at"].replace(tzinfo=timezone.utc)
        assert real_now + timedelta(seconds=45) < expiry
        assert expiry < real_now + timedelta(seconds=75)

        if worker_clock_skew_days > 0:
            renewed = await store.heartbeat(
                attempt_id=attempt["_id"], worker_id="clock-worker-a",
                lease_seconds=90,
            )
            renewed_expiry = renewed["lease_expires_at"].replace(tzinfo=timezone.utc)
            renewed_now = datetime.now(timezone.utc)
            assert renewed_now + timedelta(seconds=75) < renewed_expiry
            assert renewed_expiry < renewed_now + timedelta(seconds=105)
        else:
            await database["attempts"].update_one(
                {"_id": attempt["_id"]},
                {"$set": {"lease_expires_at": datetime.now(timezone.utc) - timedelta(seconds=1)}},
            )
            with pytest.raises(MacDeploymentConflict):
                await store.heartbeat(
                    attempt_id=attempt["_id"], worker_id="clock-worker-a",
                )
            reclaimed = await store.claim(
                attempt_id=attempt["_id"], worker_id="clock-worker-b",
                lease_seconds=30,
            )
            assert reclaimed["worker_id"] == "clock-worker-b"
            assert reclaimed["attempt_count"] == 2
    finally:
        await client.drop_database(database_name)
        await client.close()

