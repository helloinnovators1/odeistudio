import asyncio

import pytest

from odei_api.services.mac_deployment_worker import MacDeploymentWorker
from odei_api.services.mac_deployments import MacDeploymentConflict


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
    provider_id = "aws"
    supports_idempotency = True

    def __init__(self, verified=True):
        self.verified = verified
        self.deployed = None
        self.verified_id = None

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


def test_worker_rejects_provider_adapter_identity_mismatch_before_execution():
    class MisidentifiedProvider(FakeProvider):
        provider_id = "vercel"

    with pytest.raises(ValueError, match="identity and idempotency contract"):
        MacDeploymentWorker(
            store=FakeStore(attempt("aws")),
            environment_store=FakeEnvironmentStore(),
            secret_resolver=FakeSecrets(),
            providers={"aws": MisidentifiedProvider()},
            worker_id="worker-invalid-provider",
        )


def test_worker_rejects_adapter_without_explicit_idempotency_guarantee():
    class NonIdempotentProvider(FakeProvider):
        supports_idempotency = False

    with pytest.raises(ValueError, match="identity and idempotency contract"):
        MacDeploymentWorker(
            store=FakeStore(attempt("aws")),
            environment_store=FakeEnvironmentStore(),
            secret_resolver=FakeSecrets(),
            providers={"aws": NonIdempotentProvider()},
            worker_id="worker-non-idempotent",
        )


def test_worker_rejects_adapter_without_idempotency_declaration():
    class UndeclaredProvider:
        async def deploy(self, config, *, environment, idempotency_key):
            return "deployment"

        async def verify(self, deployment_id, *, environment):
            return True

    with pytest.raises(ValueError, match="identity and idempotency contract"):
        MacDeploymentWorker(
            store=FakeStore(attempt("aws")),
            environment_store=FakeEnvironmentStore(),
            secret_resolver=FakeSecrets(),
            providers={"aws": UndeclaredProvider()},
            worker_id="worker-undeclared-idempotency",
        )


@pytest.mark.asyncio
async def test_worker_cancels_inflight_provider_operation_on_transient_heartbeat_error(monkeypatch):
    class FailingHeartbeatStore(FakeStore):
        async def heartbeat(self, **_kwargs):
            raise OSError("temporary MongoDB failure")

    cancelled = asyncio.Event()

    async def pending_provider_operation():
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            cancelled.set()
            raise

    async def operation_wait(tasks, *, timeout):
        # Ensure the operation has started before simulating lease uncertainty.
        await asyncio.sleep(0)
        return set(), set(tasks)

    monkeypatch.setattr(asyncio, "wait", operation_wait)
    worker = MacDeploymentWorker(
        store=FailingHeartbeatStore(None),
        environment_store=FakeEnvironmentStore(),
        secret_resolver=FakeSecrets(),
        providers={},
        worker_id="worker-heartbeat-error",
        lease_seconds=15,
    )

    with pytest.raises(OSError):
        await worker._with_heartbeat(
            pending_provider_operation(), attempt_id="a" * 32,
        )

    assert cancelled.is_set()


def test_worker_rejects_namecheap_registrar_adapter_as_deployment_provider():
    class NamecheapRegistrarAdapter(FakeProvider):
        provider_id = "namecheap"
        provider_kind = "domain_registrar_dns"
        capabilities = ("dns_host_records",)

    with pytest.raises(ValueError, match="capabilities exceed its deployment domain"):
        MacDeploymentWorker(
            store=FakeStore(attempt("namecheap")),
            environment_store=FakeEnvironmentStore(),
            secret_resolver=FakeSecrets(),
            providers={"namecheap": NamecheapRegistrarAdapter()},
            worker_id="worker-namecheap-domain-only",
        )


def test_worker_rejects_known_provider_kind_or_capability_mismatch():
    class MisclassifiedVercelAdapter(FakeProvider):
        provider_id = "vercel"
        provider_kind = "domain_registrar_dns"
        capabilities = ("deployments",)

    with pytest.raises(ValueError, match="capabilities exceed its deployment domain"):
        MacDeploymentWorker(
            store=FakeStore(attempt("vercel")),
            environment_store=FakeEnvironmentStore(),
            secret_resolver=FakeSecrets(),
            providers={"vercel": MisclassifiedVercelAdapter()},
            worker_id="worker-misclassified-vercel",
        )


def test_worker_accepts_catalogued_vercel_deployment_contract():
    class VercelDeploymentAdapter(FakeProvider):
        provider_id = "vercel"
        provider_kind = "deployment_platform"
        capabilities = ("deployments", "deployment_status")

    worker = MacDeploymentWorker(
        store=FakeStore(attempt("vercel")),
        environment_store=FakeEnvironmentStore(),
        secret_resolver=FakeSecrets(),
        providers={"vercel": VercelDeploymentAdapter()},
        worker_id="worker-vercel-contract",
    )
    assert "vercel" in worker.providers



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
    assert "sensitive-runtime-value" not in repr(store.finished)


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
    assert provider.deployed is None
    assert store.failed is not None


@pytest.mark.asyncio
async def test_worker_resolves_secret_uris_under_non_sensitive_keys_and_arrays():
    class NestedEnvironmentStore:
        async def get(self, environment):
            return {"versions": [{
                "version": 3, "status": "approved",
                "config": {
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
        worker_id="worker-resolve-arbitrary-secret-uri",
    )
    result = await worker.run_once()

    assert result["state"] == "succeeded"
    assert provider.deployed[0]["metadata"]["annotation"] == "sensitive-runtime-value"
    assert provider.deployed[0]["metadata"]["references"] == [
        "sensitive-runtime-value", "public-value",
    ]
    assert len(secrets.calls) == 2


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
    assert provider.deployed is None
    assert store.failed is not None


@pytest.mark.asyncio
@pytest.mark.parametrize(("field", "value"), [
    ("_id", []),
    ("environment", []),
    ("provider", {}),
    ("revision", True),
    ("revision", 0),
    ("idempotency_key", None),
    ("idempotency_key", "short"),
    ("provider_deployment_id", {}),
    ("provider_deployment_id", ""),
    ("provider_deployment_id", " deployment-123"),
    ("provider_deployment_id", "deployment-123\n"),
    ("provider_deployment_id", "deployment-123\x00"),
])
async def test_worker_rejects_corrupt_persisted_attempt_fields_before_provider_or_secret_calls(field, value):
    queued = attempt()
    queued[field] = value
    store = FakeStore(queued)
    secrets = FakeSecrets()
    provider = FakeProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=secrets, providers={"aws": provider},
        worker_id="worker-corrupt-attempt",
    )
    with pytest.raises(MacDeploymentConflict, match="persisted fields"):
        await worker.run_once()
    assert provider.deployed is None
    assert secrets.calls == []
    assert store.finished is None
    assert store.failed is None


@pytest.mark.asyncio
@pytest.mark.parametrize("bad_value", [
    float("nan"), float("inf"), float("-inf"), object(), 2**80,
])
async def test_worker_rejects_non_json_and_non_finite_deployment_configuration(bad_value):
    class InvalidEnvironmentStore:
        async def get(self, environment):
            return {"versions": [{
                "version": 3, "status": "approved", "config": {"region": bad_value},
            }]}

    store = FakeStore(attempt())
    provider = FakeProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=InvalidEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={"aws": provider},
        worker_id="worker-invalid-config-value",
    )
    result = await worker.run_once()
    assert result["state"] == "failed"
    assert provider.deployed is None
    assert store.failed is not None


@pytest.mark.asyncio
async def test_worker_rejects_oversized_aggregate_deployment_configuration():
    class OversizedEnvironmentStore:
        async def get(self, environment):
            return {"versions": [{
                "version": 3, "status": "approved", "config": {
                    "first": "x" * 130_000, "second": "y" * 130_000,
                },
            }]}

    store = FakeStore(attempt())
    provider = FakeProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=OversizedEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={"aws": provider},
        worker_id="worker-oversized-config",
    )
    result = await worker.run_once()
    assert result["state"] == "failed"
    assert provider.deployed is None
    assert store.failed is not None

@pytest.mark.asyncio
@pytest.mark.parametrize("record", [
    None,
    [],
    {},
    {"versions": None},
    {"versions": "not-a-list"},
    {"versions": [{"version": True, "status": "approved", "config": {}}]},
    {"versions": [{"version": 3, "status": [], "config": {}}]},
    {"versions": [{"version": 3, "status": "approved", "config": []}]},
    {"versions": [
        {"version": 3, "status": "approved", "config": {"region": "first"}},
        {"version": 3, "status": "approved", "config": {"region": "duplicate"}},
    ]},
])
async def test_worker_rejects_corrupt_or_ambiguous_persisted_environment_revisions(record):
    class CorruptEnvironmentStore:
        async def get(self, environment):
            return record

    store = FakeStore(attempt())
    secrets = FakeSecrets()
    provider = FakeProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=CorruptEnvironmentStore(),
        secret_resolver=secrets, providers={"aws": provider},
        worker_id="worker-corrupt-environment-revision",
    )
    result = await worker.run_once()
    assert result["state"] == "failed"
    assert provider.deployed is None
    assert secrets.calls == []
    assert store.failed is not None


@pytest.mark.asyncio
async def test_worker_rejects_malformed_unselected_persisted_revision():
    class CorruptEnvironmentStore:
        async def get(self, environment):
            return {"versions": [
                {"version": 3, "status": "approved", "config": {"region": "valid"}},
                {"version": True, "status": "draft", "config": {}},
            ]}

    store = FakeStore(attempt())
    provider = FakeProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=CorruptEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={"aws": provider},
        worker_id="worker-corrupt-unselected-revision",
    )
    result = await worker.run_once()
    assert result["state"] == "failed"
    assert provider.deployed is None
    assert store.failed is not None



@pytest.mark.parametrize(("field", "value"), [
    ("lease_seconds", True),
    ("lease_seconds", 14),
    ("lease_seconds", 901),
    ("lease_seconds", 15.0),
    ("max_attempts", True),
    ("max_attempts", 0),
    ("max_attempts", 21),
    ("max_attempts", 1.0),
])
def test_worker_rejects_invalid_lease_and_retry_configuration(field, value):
    options = {"lease_seconds": 120, "max_attempts": 5}
    options[field] = value
    with pytest.raises(ValueError, match="Worker"):
        MacDeploymentWorker(
            store=FakeStore(None),
            environment_store=FakeEnvironmentStore(),
            secret_resolver=FakeSecrets(),
            providers={},
            worker_id="worker-invalid-limits",
            **options,
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("deployment_id", [
    "",
    " deployment-123",
    "deployment-123\\n",
    "deployment-123\\x00",
    "x" * 201,
])
async def test_worker_rejects_malformed_provider_deployment_identifier(deployment_id):
    class MalformedProvider(FakeProvider):
        async def deploy(self, config, *, environment, idempotency_key):
            return deployment_id

    store = FakeStore(attempt())
    provider = MalformedProvider()
    worker = MacDeploymentWorker(
        store=store, environment_store=FakeEnvironmentStore(),
        secret_resolver=FakeSecrets(), providers={"aws": provider},
        worker_id="worker-malformed-provider-id",
    )
    result = await worker.run_once()

    assert result["state"] == "failed"
    assert store.failed is not None
    assert store.finished is None
    assert provider.verified_id is None
