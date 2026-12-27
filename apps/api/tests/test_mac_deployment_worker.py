import asyncio

import pytest

from odei_api.services.mac_deployment_worker import MacDeploymentConflict, MacDeploymentWorker
from odei_api.services.mac_provider_capabilities import MacProviderCapabilities


class FakeStore:
    def __init__(self, attempt):
        self.attempt = attempt
        self.finished = None
        self.failed = None
        self.claimed = None
        self.recorded_provider_id = None

    async def record_provider_deployment(self, **kwargs):
        self.recorded_provider_id = kwargs["provider_deployment_id"]
        return {"provider_deployment_id": self.recorded_provider_id}

    async def claim_next(self, **kwargs):
        self.claimed = kwargs
        if self.attempt is not None:
            self.attempt["state"] = "running"
            self.attempt["worker_id"] = kwargs["worker_id"]
        return self.attempt

    async def finish(self, **kwargs):
        self.finished = kwargs
        return {"state": "succeeded" if kwargs["verified"] else "verification_failed", **kwargs}

    async def fail(self, **kwargs):
        self.failed = kwargs
        return {"state": "failed", **kwargs}


class FakeEnvironmentStore:
    async def get(self, environment):
        return {"versions": [{
            "version": 3, "status": "approved",
            "config": {"region": "eu-west-1", "database_password": "secret://vault/staging/db"},
        }]}


class FakeSecrets:
    def __init__(self):
        self.calls = []

    async def resolve(self, reference, *, environment, provider):
        self.calls.append((reference, environment, provider))
        return "sensitive-runtime-value"


class FakeProvider:
    def __init__(self, verified=True, dry_run_result=True):
        self.verified = verified
        self.dry_run_result = dry_run_result
        self.dry_run_calls = []
        self.deployed = None
        self.verified_id = None
        self.surface = "vps"
        self.capabilities = MacProviderCapabilities(
            provider="aws",
            adapter_version="1.0.0",
            surfaces=frozenset({"vps"}),
            operations=frozenset({"inspect", "plan", "deploy", "verify"}),
            supports_idempotency=True,
            supports_dry_run=True,
            supports_verification=True,
            supports_audit_receipts=True,
        )

    async def dry_run(self, config, *, environment):
        self.dry_run_calls.append((dict(config), environment))
        return self.dry_run_result

    async def deploy(self, config, *, environment, idempotency_key):
        self.deployed = (dict(config), environment, idempotency_key)
        return "provider-deployment-123"

    async def verify(self, deployment_id, *, environment):
        self.verified_id = (deployment_id, environment)
        return self.verified


def attempt(provider="aws"):
    return {
        "_id": "a" * 32, "environment": "staging", "revision": 3,
        "provider": provider, "idempotency_key": "stable-request-123",
    }


@pytest.mark.asyncio
async def test_worker_resolves_secrets_only_in_memory_and_verifies_provider_result():
    store = FakeStore(attempt())
    secrets = FakeSecrets()
    provider = FakeProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=secrets, providers={"aws": provider}, worker_id="worker-1",
    )
    result = await worker.run_once()
    assert result["state"] == "succeeded"
    assert store.claimed["worker_id"] == "worker-1"
    assert provider.deployed[0]["database_password"] == "sensitive-runtime-value"
    assert provider.deployed[0]["region"] == "eu-west-1"
    assert provider.deployed[2] == "stable-request-123"
    assert secrets.calls == [("secret://vault/staging/db", "staging", "aws")]
    assert store.finished["provider_deployment_id"] == "provider-deployment-123"
    assert "sensitive-runtime-value" not in repr(store.finished)
    assert provider.verified_id == ("provider-deployment-123", "staging")


@pytest.mark.asyncio
async def test_worker_records_verification_failure_without_marking_success():
    store = FakeStore(attempt())
    worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={"aws": FakeProvider(False)},
        worker_id="worker-2",
    )
    result = await worker.run_once()
    assert result["state"] == "verification_failed"
    assert store.finished["verified"] is False


@pytest.mark.asyncio
async def test_worker_fails_closed_for_missing_provider_without_leaking_exception_text():
    store = FakeStore(attempt("unknown-cloud"))
    worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={}, worker_id="worker-3",
    )
    result = await worker.run_once()
    assert result["state"] == "failed"
    assert store.failed["reason"] == (
        "Provider execution failed; inspect restricted worker diagnostics"
    )


@pytest.mark.asyncio
async def test_worker_returns_none_when_no_deployment_is_queued():
    store = FakeStore(None)
    worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={}, worker_id="worker-4",
    )
    assert await worker.run_once() is None



@pytest.mark.asyncio
async def test_worker_reclaims_persisted_provider_deployment_and_only_reverifies():
    queued = attempt()
    queued["provider_deployment_id"] = "provider-existing-123"
    store = FakeStore(queued)
    secrets = FakeSecrets()
    provider = FakeProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=secrets, providers={"aws": provider}, worker_id="worker-recovery",
    )
    result = await worker.run_once()
    assert result["state"] == "succeeded"
    assert provider.deployed is None
    assert secrets.calls == []
    assert provider.verified_id == ("provider-existing-123", "staging")
    assert store.finished["provider_deployment_id"] == "provider-existing-123"


@pytest.mark.asyncio
async def test_worker_cancels_secret_resolution_when_operation_deadline_expires():
    class HangingSecrets:
        def __init__(self):
            self.cancelled = False

        async def resolve(self, reference, *, environment, provider):
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                self.cancelled = True
                raise

    store = FakeStore(attempt())
    secrets = HangingSecrets()
    worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=secrets, providers={"aws": FakeProvider()},
        worker_id="worker-secret-timeout", operation_timeout_seconds=1,
    )
    result = await worker.run_once()
    assert result["state"] == "failed"
    assert secrets.cancelled is True
    assert store.failed is not None


@pytest.mark.asyncio
async def test_worker_reuses_provider_idempotency_key_after_crash_before_receipt_persistence():
    class CrashOnceStore(FakeStore):
        def __init__(self, value):
            super().__init__(value)
            self.crash_once = True
            self.record_attempts = []

        async def record_provider_deployment(self, **kwargs):
            self.record_attempts.append(kwargs["provider_deployment_id"])
            if self.crash_once:
                self.crash_once = False
                raise asyncio.CancelledError
            return await super().record_provider_deployment(**kwargs)

    class CountingProvider(FakeProvider):
        def __init__(self):
            super().__init__()
            self.idempotency_keys = []

        async def deploy(self, config, *, environment, idempotency_key):
            self.idempotency_keys.append(idempotency_key)
            return await super().deploy(
                config, environment=environment, idempotency_key=idempotency_key,
            )

    store = CrashOnceStore(attempt())
    provider = CountingProvider()
    first_worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={"aws": provider},
        worker_id="worker-before-crash",
    )
    with pytest.raises(asyncio.CancelledError):
        await first_worker.run_once()

    second_worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={"aws": provider},
        worker_id="worker-after-reclaim",
    )
    result = await second_worker.run_once()

    assert result["state"] == "succeeded"
    assert provider.idempotency_keys == ["stable-request-123", "stable-request-123"]
    assert store.record_attempts == ["provider-deployment-123", "provider-deployment-123"]



@pytest.mark.asyncio
async def test_worker_fails_closed_when_adapter_has_no_capability_manifest():
    store = FakeStore(attempt())
    provider = FakeProvider()
    del provider.capabilities
    worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={"aws": provider},
        worker_id="worker-no-manifest",
    )
    result = await worker.run_once()
    assert result["state"] == "failed"
    assert provider.deployed is None
    assert store.failed is not None


@pytest.mark.asyncio
async def test_worker_requires_explicit_production_approval_before_deploy():
    queued = attempt()
    queued["environment"] = "production"
    store = FakeStore(queued)
    provider = FakeProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={"aws": provider},
        worker_id="worker-production-gate",
    )
    result = await worker.run_once()
    assert result["state"] == "failed"
    assert provider.deployed is None
    assert store.failed is not None


@pytest.mark.asyncio
async def test_worker_accepts_explicit_production_approval_signal():
    queued = attempt()
    queued["environment"] = "production"
    queued["production_approval_granted"] = True
    store = FakeStore(queued)
    provider = FakeProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={"aws": provider},
        worker_id="worker-approved-production",
    )
    result = await worker.run_once()
    assert result["state"] == "succeeded"
    assert provider.deployed is not None


@pytest.mark.asyncio
@pytest.mark.parametrize("deployment_id", ["", "x" * 201, "bad\\nidentifier", 42])
async def test_worker_rejects_malformed_persisted_provider_deployment_id(deployment_id):
    queued = attempt()
    queued["provider_deployment_id"] = deployment_id
    store = FakeStore(queued)
    provider = FakeProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={"aws": provider},
        worker_id="worker-invalid-deployment-id",
    )
    result = await worker.run_once()
    assert result["state"] == "failed"
    assert provider.verified_id is None
    assert provider.deployed is None


@pytest.mark.asyncio
@pytest.mark.parametrize("idempotency_key", ["", "x" * 201, "bad\\nkey", 42, None])
async def test_worker_rejects_malformed_idempotency_key_before_provider_deploy(idempotency_key):
    queued = attempt()
    queued["idempotency_key"] = idempotency_key
    store = FakeStore(queued)
    provider = FakeProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={"aws": provider},
        worker_id="worker-invalid-idempotency-key",
    )
    result = await worker.run_once()
    assert result["state"] == "failed"
    assert provider.deployed is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "field,value",
    [
        ("_id", None),
        ("_id", "bad\\nidentity"),
        ("environment", []),
        ("environment", "production\\n"),
        ("provider", 42),
        ("provider", "AWS"),
    ],
)
async def test_worker_rejects_malformed_claim_identity_before_provider_io(field, value):
    queued = attempt()
    queued[field] = value
    queued["state"] = "running"
    queued["worker_id"] = "worker-invalid-identity"
    store = FakeStore(queued)
    provider = FakeProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={"aws": provider},
        worker_id="worker-invalid-identity",
    )
    with pytest.raises(MacDeploymentConflict, match="identity is invalid"):
        await worker.execute_claimed(queued)
    assert provider.deployed is None
    assert provider.verified_id is None


@pytest.mark.asyncio
@pytest.mark.parametrize("dry_run_result", [False, None, "success", 1])
async def test_worker_requires_explicit_successful_dry_run_before_deploy(dry_run_result):
    store = FakeStore(attempt())
    provider = FakeProvider(dry_run_result=dry_run_result)
    worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={"aws": provider},
        worker_id="worker-dry-run-gate",
    )
    result = await worker.run_once()
    assert result["state"] == "failed"
    assert len(provider.dry_run_calls) == 1
    assert provider.deployed is None


@pytest.mark.asyncio
async def test_worker_runs_dry_run_before_provider_deployment():
    store = FakeStore(attempt())
    provider = FakeProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={"aws": provider},
        worker_id="worker-dry-run-success",
    )
    result = await worker.run_once()
    assert result["state"] == "succeeded"
    assert provider.dry_run_calls == [
        ({"region": "eu-west-1", "database_password": "sensitive-runtime-value"}, "staging")
    ]
    assert provider.deployed is not None


@pytest.mark.asyncio
async def test_worker_resolves_nested_secret_references_in_objects_and_arrays():
    class NestedEnvironmentStore:
        async def get(self, environment):
            return {"versions": [{
                "version": 3, "status": "approved",
                "config": {
                    "region": "africa-east",
                    "database": {
                        "username": "app",
                        "credentials": {"api_key": "secret://vault/db/api-key"},
                    },
                    "replicas": [
                        {"password": "secret://vault/replica/password"},
                        {"name": "read-only"},
                    ],
                },
            }]}

    store = FakeStore(attempt())
    secrets = FakeSecrets()
    provider = FakeProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=NestedEnvironmentStore(),
        secret_resolver=secrets, providers={"aws": provider},
        worker_id="worker-nested-secret-resolution",
    )
    result = await worker.run_once()

    assert result["state"] == "succeeded"
    config = provider.deployed[0]
    assert config["database"]["credentials"]["api_key"] == "sensitive-runtime-value"
    assert config["replicas"][0]["password"] == "sensitive-runtime-value"
    assert config["replicas"][1] == {"name": "read-only"}
    assert len(secrets.calls) == 2
    assert all("sensitive-runtime-value" not in repr(value) for value in store.finished.values())


@pytest.mark.asyncio
async def test_worker_rejects_plaintext_nested_sensitive_configuration():
    class NestedEnvironmentStore:
        async def get(self, environment):
            return {"versions": [{
                "version": 3, "status": "approved",
                "config": {"database": {"private_key": "plaintext-not-allowed"}},
            }]}

    store = FakeStore(attempt())
    provider = FakeProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=NestedEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={"aws": provider},
        worker_id="worker-reject-nested-plaintext",
    )
    result = await worker.run_once()

    assert result["state"] == "failed"
    assert provider.dry_run_calls == []
    assert provider.deployed is None
    assert store.failed is not None


@pytest.mark.asyncio
async def test_worker_rejects_structured_value_under_scalar_secret_key():
    class NestedEnvironmentStore:
        async def get(self, environment):
            return {"versions": [{
                "version": 3, "status": "approved",
                "config": {"api_key": {"value": "plaintext-bypass"}},
            }]}

    store = FakeStore(attempt())
    provider = FakeProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=NestedEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={"aws": provider},
        worker_id="worker-reject-structured-secret",
    )
    result = await worker.run_once()

    assert result["state"] == "failed"
    assert provider.dry_run_calls == []
    assert provider.deployed is None
    assert store.failed is not None


@pytest.mark.asyncio
async def test_worker_resolves_secret_uris_even_under_non_sensitive_keys_and_arrays():
    class NestedEnvironmentStore:
        async def get(self, environment):
            return {"versions": [{
                "version": 3, "status": "approved",
                "config": {
                    "region": "africa-east",
                    "metadata": {
                        "annotation": "secret://vault/metadata/annotation",
                        "references": ["secret://vault/metadata/first", "public-value"],
                    },
                },
            }]}

    store = FakeStore(attempt())
    secrets = FakeSecrets()
    provider = FakeProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=NestedEnvironmentStore(),
        secret_resolver=secrets, providers={"aws": provider},
        worker_id="worker-resolve-all-secret-uris",
    )
    result = await worker.run_once()

    assert result["state"] == "succeeded"
    config = provider.deployed[0]
    assert config["metadata"]["annotation"] == "sensitive-runtime-value"
    assert config["metadata"]["references"] == ["sensitive-runtime-value", "public-value"]
    assert len(secrets.calls) == 2


@pytest.mark.asyncio
async def test_worker_cancels_provider_operation_when_heartbeat_store_fails(monkeypatch):
    class HeartbeatFailureStore(FakeStore):
        async def heartbeat(self, **_kwargs):
            raise OSError("temporary lease store outage")

    store = HeartbeatFailureStore(None)
    worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={}, worker_id="worker-heartbeat-failure",
    )
    cancelled = asyncio.Event()

    async def in_flight_provider_operation():
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            cancelled.set()
            raise

    async def report_pending(task_set, *, timeout):
        # Let the newly-created provider task enter its coroutine before the
        # simulated heartbeat failure cancels it.
        await asyncio.sleep(0)
        return set(), task_set

    monkeypatch.setattr(asyncio, "wait", report_pending)

    with pytest.raises(OSError, match="temporary lease store outage"):
        await worker._with_heartbeat(
            in_flight_provider_operation(), attempt_id="a" * 32,
        )

    assert cancelled.is_set()
