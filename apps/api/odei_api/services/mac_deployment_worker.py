"""Provider-neutral MAC deployment worker orchestration.

Concrete secret-manager and provider adapters are injected at process startup.
This module never logs resolved secret values or raw provider exception text.
"""
from __future__ import annotations

import asyncio
import re
from collections.abc import Awaitable, Mapping
from typing import Any, Protocol

from odei_api.services.mac_deployments import (
    MacDeploymentConflict,
    MongoMacDeploymentStore,
)
from odei_api.services.mac_provider_capabilities import MacProviderCapabilities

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

    Each adapter must expose an immutable, validated capability manifest and
    the exact surface it implements. The worker checks both before provider I/O.

    Implementations MUST pass the supplied stable idempotency_key to the
    provider's native idempotency mechanism. A worker can lose its lease after
    the provider succeeds but before the deployment receipt is persisted; a
    reclaimed attempt therefore invokes deploy again with the same key.
    Adapters that cannot guarantee idempotent retries must not be registered.
    """

    capabilities: MacProviderCapabilities
    surface: str

    async def dry_run(
        self, config: Mapping[str, Any], *, environment: str,
    ) -> bool: ...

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
        if isinstance(operation_timeout_seconds, bool) or not isinstance(
            operation_timeout_seconds, int
        ) or not 1 <= operation_timeout_seconds <= 1800:
            raise ValueError("Operation timeout must be between 1 and 1800 seconds")
        self.store = store
        self.environment_store = environment_store
        self.secret_resolver = secret_resolver
        self.providers = dict(providers)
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
                except BaseException:
                    # A failed heartbeat means this worker cannot prove it still
                    # owns the deployment lease. Stop the in-flight adapter task
                    # before propagating the failure; never leave an orphaned
                    # provider operation running after the worker abandons it.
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
        # One deadline bounds all nested secret lookups collectively.
        deadline = asyncio.get_running_loop().time() + self.operation_timeout_seconds
        visited = 0

        async def resolve_value(value: Any, *, key: str | None = None, depth: int = 0) -> Any:
            nonlocal visited
            visited += 1
            if visited > 2_000 or depth > 16:
                raise ValueError("Deployment configuration exceeds its safe complexity limit")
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
            # Resolve secret references wherever they occur, not only under
            # conventionally named keys; otherwise a secret:// URI could reach
            # an adapter as an unresolved literal.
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
            return value

        result = await resolve_value(config)
        if not isinstance(result, dict):
            raise TypeError("Deployment configuration must be an object")
        return result

    async def execute_claimed(self, attempt: Mapping[str, Any]) -> dict[str, Any]:
        attempt_id = attempt.get("_id")
        environment = attempt.get("environment")
        provider_name = attempt.get("provider")
        revision_number = attempt.get("revision")
        if (
            not isinstance(attempt_id, str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", attempt_id)
            or not isinstance(environment, str)
            or environment not in {"development", "staging", "production"}
            or not isinstance(provider_name, str)
            or not re.fullmatch(r"[a-z][a-z0-9-]{1,63}", provider_name)
        ):
            raise MacDeploymentConflict("Claimed deployment identity is invalid")
        if attempt.get("state") != "running" or attempt.get("worker_id") != self.worker_id:
            raise MacDeploymentConflict("Worker must own a claimed running deployment attempt")
        adapter = self.providers.get(provider_name)
        try:
            if adapter is None:
                raise ValueError("No approved provider adapter is configured")
            capabilities = getattr(adapter, "capabilities", None)
            surface = getattr(adapter, "surface", None)
            if not isinstance(capabilities, MacProviderCapabilities):
                raise TypeError("Provider adapter has no validated capability manifest")
            if capabilities.provider != provider_name:
                raise ValueError("Provider adapter identity does not match its registry key")
            if not isinstance(surface, str) or surface not in capabilities.surfaces:
                raise ValueError("Provider adapter surface is not declared by its manifest")

            deployment_id = attempt.get("provider_deployment_id")
            if deployment_id is not None and (
                not isinstance(deployment_id, str)
                or not 1 <= len(deployment_id) <= 200
                or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,199}", deployment_id)
            ):
                raise ValueError("Persisted provider deployment identifier is invalid")
            if deployment_id is None:
                idempotency_key = attempt.get("idempotency_key")
                if (
                    not isinstance(idempotency_key, str)
                    or not 1 <= len(idempotency_key) <= 200
                    or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,199}", idempotency_key)
                ):
                    raise ValueError("Deployment idempotency key is invalid")
                capabilities.authorize(
                    surface=surface, operation="deploy", environment=environment,
                    approval_granted=attempt.get("production_approval_granted") is True,
                )
            capabilities.authorize(
                surface=surface, operation="verify", environment=environment,
            )
            if deployment_id is None:
                record = await self.environment_store.get(environment)
                revision = next(
                    (item for item in record.get("versions", [])
                     if item.get("version") == revision_number),
                    None,
                )
                if revision is None or revision.get("status") not in {"approved", "promoted"}:
                    raise ValueError("Approved configuration revision is no longer available")
                config = await self._resolve_config(
                    revision.get("config", {}), environment=environment,
                    provider=provider_name, attempt_id=attempt_id,
                )
                capabilities.authorize(
                    surface=surface, operation="plan", environment=environment,
                )
                dry_run_succeeded = await asyncio.wait_for(
                    self._with_heartbeat(
                        adapter.dry_run(config, environment=environment),
                        attempt_id=attempt_id,
                    ),
                    timeout=self.operation_timeout_seconds,
                )
                if dry_run_succeeded is not True:
                    raise ValueError("Provider dry-run did not explicitly succeed")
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
                if (
                    not isinstance(deployment_id, str)
                    or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,199}", deployment_id)
                ):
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
