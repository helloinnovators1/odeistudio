"""Provider-neutral MAC deployment worker orchestration.

Concrete secret-manager and provider adapters are injected at process startup.
This module never logs resolved secret values or raw provider exception text.
"""
from __future__ import annotations

import asyncio
import math
import re
from collections.abc import Awaitable, Mapping
from typing import Any, Protocol

from odei_api.services.mac_deployments import (
    MacDeploymentConflict,
    MongoMacDeploymentStore,
)
from odei_api.services.mac_provider_readiness import provider_catalog

_DEPLOYMENT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,199}$")

_SECRET_KEY = re.compile(
    r"(?:secret|password|passwd|token|api[_-]?key|access[_-]?key|private[_-]?key|"
    r"signing[_-]?key|encryption[_-]?key|credential)",
    re.IGNORECASE,
)


class MacSecretResolver(Protocol):
    async def resolve(
        self, reference: str, *, environment: str, provider: str,
    ) -> str: ...


class MacProviderAdapter(Protocol):
    """Trusted provider adapter.

    Implementations MUST identify themselves with provider_id and explicitly
    set supports_idempotency=True only when deploy propagates the supplied
    stable key to the provider's native idempotency mechanism. A worker can
    lose its lease after provider success but before receipt persistence; a
    reclaimed attempt therefore invokes deploy again with the same key.
    Adapters that cannot guarantee idempotent retries must not be registered.
    """

    provider_id: str
    supports_idempotency: bool

    async def deploy(
        self, config: Mapping[str, Any], *, environment: str,
        idempotency_key: str,
    ) -> str: ...

    async def verify(self, deployment_id: str, *, environment: str) -> bool: ...


class MacDeploymentWorker:
    """Execute queued attempts using explicitly injected trusted adapters."""

    def __init__(
        self, *, store: MongoMacDeploymentStore, environment_store: Any,
        secret_resolver: MacSecretResolver,
        providers: Mapping[str, MacProviderAdapter], worker_id: str,
        lease_seconds: int = 120, max_attempts: int = 5,
        operation_timeout_seconds: int = 300,
    ):
        if not isinstance(worker_id, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9._:@/-]{0,127}", worker_id
        ):
            raise ValueError("Worker identity is invalid")
        if (
            isinstance(lease_seconds, bool)
            or not isinstance(lease_seconds, int)
            or not 15 <= lease_seconds <= 900
        ):
            raise ValueError("Worker lease must be between 15 and 900 seconds")
        if (
            isinstance(max_attempts, bool)
            or not isinstance(max_attempts, int)
            or not 1 <= max_attempts <= 20
        ):
            raise ValueError("Worker max attempts must be between 1 and 20")
        if isinstance(operation_timeout_seconds, bool) or not isinstance(
            operation_timeout_seconds, int
        ) or not 1 <= operation_timeout_seconds <= 1800:
            raise ValueError("Operation timeout must be between 1 and 1800 seconds")
        if not isinstance(providers, Mapping):
            raise TypeError("Provider adapters must be supplied as a mapping")
        validated_providers: dict[str, MacProviderAdapter] = {}
        for provider_name, adapter in providers.items():
            if (
                not isinstance(provider_name, str)
                or not re.fullmatch(r"[a-z][a-z0-9-]{1,63}", provider_name)
                or getattr(adapter, "provider_id", None) != provider_name
                or getattr(adapter, "supports_idempotency", None) is not True
                or not callable(getattr(adapter, "deploy", None))
                or not callable(getattr(adapter, "verify", None))
            ):
                raise ValueError("Provider adapter identity and idempotency contract are required")

            # Known integrations must retain the catalogued provider domain.
            # In particular, a registrar/DNS adapter must never be registered
            # as a compute deployment adapter merely because it implements
            # deploy() and verify(). Unknown custom providers remain possible
            # only through the deployment-owned factory allowlist.
            catalog_entry = next(
                (item for item in provider_catalog() if item["provider"] == provider_name),
                None,
            )
            if catalog_entry is not None:
                adapter_capabilities = getattr(adapter, "capabilities", None)
                if (
                    getattr(adapter, "provider_kind", None) != catalog_entry["provider_kind"]
                    or not isinstance(adapter_capabilities, (list, tuple, set, frozenset))
                    or not adapter_capabilities
                    or any(not isinstance(item, str) or not item for item in adapter_capabilities)
                    or not set(adapter_capabilities).issubset(set(catalog_entry["capabilities"]))
                    or not set(adapter_capabilities).intersection(
                        {"deployments", "sftp_ssh_file_transfer"}
                    )
                ):
                    raise ValueError("Provider adapter capabilities exceed its deployment domain")
            validated_providers[provider_name] = adapter
        self.store = store
        self.environment_store = environment_store
        self.secret_resolver = secret_resolver
        self.providers = validated_providers
        self.worker_id = worker_id
        self.lease_seconds = lease_seconds
        self.max_attempts = max_attempts
        self.operation_timeout_seconds = operation_timeout_seconds

    async def run_once(self) -> dict[str, Any] | None:
        attempt = await self.store.claim_next(
            worker_id=self.worker_id, lease_seconds=self.lease_seconds,
            max_attempts=self.max_attempts,
        )
        if attempt is None:
            return None
        return await self.execute_claimed(attempt)

    async def _with_heartbeat(self, operation: Awaitable[Any], *, attempt_id: str) -> Any:
        task = asyncio.create_task(operation)
        interval = max(5, self.lease_seconds // 3)
        try:
            while True:
                done, _pending = await asyncio.wait({task}, timeout=interval)
                if done:
                    return await task
                try:
                    await self.store.heartbeat(
                        attempt_id=attempt_id, worker_id=self.worker_id,
                        lease_seconds=self.lease_seconds,
                    )
                except Exception:
                    # Any heartbeat failure makes lease ownership uncertain.
                    # Stop the in-flight provider/secret operation before
                    # propagating the failure; do not leave it running unobserved.
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)
                    raise
        except asyncio.CancelledError:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            raise

    async def _resolve_config(
        self, config: Mapping[str, Any], *, environment: str, provider: str,
        attempt_id: str,
    ) -> dict[str, Any]:
        # Bound the entire recursive traversal and all secret lookups together.
        deadline = asyncio.get_running_loop().time() + self.operation_timeout_seconds
        visited = 0
        config_characters = 0

        async def resolve_value(value: Any, *, key: str | None = None, depth: int = 0) -> Any:
            nonlocal visited, config_characters
            visited += 1
            if visited > 2_000 or depth > 16:
                raise ValueError("Deployment configuration exceeds its safe complexity limit")
            if isinstance(key, str):
                if len(key) > 256:
                    raise ValueError("Deployment configuration key exceeds its size limit")
                config_characters += len(key)
            if isinstance(value, str):
                config_characters += len(value)
            if config_characters > 256_000:
                raise ValueError("Deployment configuration exceeds its aggregate size limit")

            is_secret_reference = isinstance(value, str) and value.startswith("secret://")
            is_sensitive_key = key is not None and _SECRET_KEY.search(key) is not None
            is_credential_group = (
                isinstance(value, (Mapping, list))
                and key is not None
                and key.lower() in {
                    "credentials", "provider_credentials", "database_credentials",
                }
            )
            if is_sensitive_key and not is_secret_reference and not is_credential_group:
                raise ValueError("Sensitive configuration must use a secret reference")

            # Secret URIs are resolved wherever they occur, including array
            # entries and innocuously named fields; never pass a URI through.
            if is_secret_reference:
                remaining = deadline - asyncio.get_running_loop().time()
                if remaining <= 0:
                    raise TimeoutError("Secret resolution exceeded the operation deadline")
                secret = await asyncio.wait_for(
                    self._with_heartbeat(
                        self.secret_resolver.resolve(
                            value, environment=environment, provider=provider,
                        ),
                        attempt_id=attempt_id,
                    ),
                    timeout=remaining,
                )
                if not isinstance(secret, str) or not secret or len(secret) > 16_384:
                    raise ValueError("Secret manager returned an invalid value")
                config_characters += len(secret)
                if config_characters > 256_000:
                    raise ValueError("Resolved deployment configuration exceeds its aggregate size limit")
                return secret

            if isinstance(value, Mapping):
                resolved: dict[str, Any] = {}
                for child_key, child_value in value.items():
                    if not isinstance(child_key, str):
                        raise TypeError("Deployment configuration keys must be strings")
                    resolved[child_key] = await resolve_value(
                        child_value, key=child_key, depth=depth + 1,
                    )
                return resolved
            if isinstance(value, list):
                return [
                    await resolve_value(item, depth=depth + 1)
                    for item in value
                ]
            if value is None or isinstance(value, (bool, str)):
                return value
            if isinstance(value, int) and not isinstance(value, bool):
                if not -(2**63) <= value <= (2**63 - 1):
                    raise ValueError("Deployment configuration integer is outside the supported range")
                return value
            if isinstance(value, float):
                if not math.isfinite(value):
                    raise ValueError("Deployment configuration numbers must be finite")
                return value
            raise TypeError("Deployment configuration contains an unsupported value")

        resolved = await resolve_value(config)
        if not isinstance(resolved, dict):
            raise TypeError("Deployment configuration must be an object")
        return resolved

    async def execute_claimed(self, attempt: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(attempt, Mapping):
            raise MacDeploymentConflict("Claimed deployment attempt must be an object")
        attempt_id = attempt.get("_id")
        environment = attempt.get("environment")
        provider_name = attempt.get("provider")
        revision_number = attempt.get("revision")
        idempotency_key = attempt.get("idempotency_key")
        deployment_id = attempt.get("provider_deployment_id")
        if attempt.get("state") != "running" or attempt.get("worker_id") != self.worker_id:
            raise MacDeploymentConflict("Worker must own a claimed running deployment attempt")
        if (
            not isinstance(attempt_id, str)
            or not re.fullmatch(r"[a-f0-9]{32}", attempt_id)
            or not isinstance(environment, str)
            or environment not in {"development", "staging", "production"}
            or not isinstance(provider_name, str)
            or not re.fullmatch(r"[a-z][a-z0-9-]{1,63}", provider_name)
            or type(revision_number) is not int
            or revision_number < 1
            or not isinstance(idempotency_key, str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{7,127}", idempotency_key)
            or (
                deployment_id is not None
                and (
                    not isinstance(deployment_id, str)
                    or not _DEPLOYMENT_ID.fullmatch(deployment_id)
                )
            )
        ):
            raise MacDeploymentConflict("Claimed deployment attempt contains invalid persisted fields")
        adapter = self.providers.get(provider_name)
        try:
            if adapter is None:
                raise ValueError("No approved provider adapter is configured")
            if deployment_id is None:
                record = await self.environment_store.get(environment)
                if not isinstance(record, Mapping):
                    raise ValueError("Persisted deployment environment record is invalid")
                versions = record.get("versions")
                if not isinstance(versions, list) or len(versions) > 500:
                    raise ValueError("Persisted deployment revision collection is invalid")
                matching_revisions: list[Mapping[str, Any]] = []
                for item in versions:
                    if (
                        not isinstance(item, Mapping)
                        or type(item.get("version")) is not int
                        or item["version"] < 1
                        or not isinstance(item.get("status"), str)
                    ):
                        raise ValueError("Persisted deployment revision is invalid")
                    if item["version"] == revision_number:
                        matching_revisions.append(item)
                if len(matching_revisions) != 1:
                    raise ValueError("Approved configuration revision is unavailable or ambiguous")
                revision = matching_revisions[0]
                if revision["status"] not in {"approved", "promoted"}:
                    raise ValueError("Approved configuration revision is no longer available")
                revision_config = revision.get("config")
                if not isinstance(revision_config, Mapping):
                    raise ValueError("Approved deployment configuration must be an object")
                config = await self._resolve_config(
                    revision_config, environment=environment,
                    provider=provider_name, attempt_id=attempt_id,
                )
                deployment_id = await asyncio.wait_for(
                    self._with_heartbeat(
                        adapter.deploy(
                            config, environment=environment,
                            idempotency_key=idempotency_key,
                        ),
                        attempt_id=attempt_id,
                    ),
                    timeout=self.operation_timeout_seconds,
                )
                if not isinstance(deployment_id, str) or not _DEPLOYMENT_ID.fullmatch(deployment_id):
                    raise ValueError("Provider adapter returned an invalid deployment identifier")
                await self.store.record_provider_deployment(
                    attempt_id=attempt_id, worker_id=self.worker_id,
                    provider_deployment_id=deployment_id,
                )
            try:
                verified = await asyncio.wait_for(
                    self._with_heartbeat(
                        adapter.verify(deployment_id, environment=environment),
                        attempt_id=attempt_id,
                    ),
                    timeout=self.operation_timeout_seconds,
                )
            except asyncio.CancelledError:
                raise
            except MacDeploymentConflict:
                raise
            except Exception:  # noqa: BLE001 - provider error text may contain secrets
                verified = False
            if not isinstance(verified, bool):
                verified = False
            if not verified:
                return await self.store.finish(
                    attempt_id=attempt_id, worker_id=self.worker_id,
                    verified=False, provider_deployment_id=deployment_id,
                    result_summary="Provider health verification failed or could not be completed",
                )
            return await self.store.finish(
                attempt_id=attempt_id, worker_id=self.worker_id,
                verified=True, provider_deployment_id=deployment_id,
                result_summary="Provider health verification passed",
            )
        except asyncio.CancelledError:
            # Leave the lease to expire; another worker can safely reclaim it.
            raise
        except MacDeploymentConflict:
            # A superseded or expired worker must never overwrite the new owner.
            raise
        except Exception:  # noqa: BLE001 - never persist raw provider or secret-manager errors
            # Do not persist provider exception text: it may contain secrets or request data.
            return await self.store.fail(
                attempt_id=attempt_id, worker_id=self.worker_id,
                reason="Provider execution failed; inspect restricted worker diagnostics",
            )
