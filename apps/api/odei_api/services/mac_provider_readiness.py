"""Fail-closed, side-effect-free MAC provider readiness contracts.

The catalog deliberately distinguishes known provider targets from implemented
adapters. A provider is not deployable merely because it appears in the catalog.
Concrete adapters must prove configuration validation, dry-run support,
idempotent retries and a read-only preflight before the worker can use them.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from odei_api.services.mac_environments import (
    MacEnvironmentError,
    validate_environment_config,
)

_PROVIDER_ID = re.compile(r"^[a-z][a-z0-9-]{1,63}$")

# These are requested integration targets, not claims that adapters exist.
_PROVIDER_CATALOG = {
    "vercel": {
        "display_name": "Vercel",
        "integration_state": "adapter_not_implemented",
    },
    "namecheap": {
        "display_name": "Namecheap",
        "integration_state": "adapter_not_implemented",
    },
    "bluehost": {
        "display_name": "Bluehost",
        "integration_state": "adapter_not_implemented",
    },
}


class MacProviderReadinessError(ValueError):
    """Provider readiness input is invalid."""


def provider_catalog() -> list[dict[str, str]]:
    """Return public provider targets without implying operational readiness."""
    return [
        {
            "provider": provider,
            "display_name": metadata["display_name"],
            "integration_state": metadata["integration_state"],
        }
        for provider, metadata in sorted(_PROVIDER_CATALOG.items())
    ]


def assess_provider_readiness(
    provider: str,
    adapter: Any | None,
    config: Mapping[str, Any],
) -> dict[str, Any]:
    """Assess local readiness only; never resolve secrets or contact a provider.

    An adapter must explicitly identify itself, advertise dry-run and stable
    idempotency support, and implement read-only preflight plus dry-run methods.
    The methods are checked for presence only; they are never invoked here.
    """
    if not isinstance(provider, str) or not _PROVIDER_ID.fullmatch(provider):
        raise MacProviderReadinessError("Provider identifier is invalid")
    if not isinstance(config, Mapping):
        raise MacProviderReadinessError("Provider configuration must be an object")

    blockers: list[str] = []
    try:
        safe_config = validate_environment_config(config)
    except MacEnvironmentError:
        safe_config = {}
        blockers.append("configuration_invalid")

    catalog_entry = _PROVIDER_CATALOG.get(provider)
    if catalog_entry is None:
        blockers.append("provider_not_in_catalog")
    elif catalog_entry["integration_state"] != "implemented":
        blockers.append("provider_adapter_not_implemented")

    if adapter is None:
        blockers.append("provider_adapter_missing")
    else:
        if getattr(adapter, "provider_id", None) != provider:
            blockers.append("provider_adapter_identity_mismatch")
        if getattr(adapter, "supports_dry_run", None) is not True:
            blockers.append("dry_run_capability_not_verified")
        if getattr(adapter, "supports_idempotency", None) is not True:
            blockers.append("idempotency_capability_not_verified")
        if not callable(getattr(adapter, "preflight", None)):
            blockers.append("read_only_preflight_missing")
        if not callable(getattr(adapter, "dry_run", None)):
            blockers.append("dry_run_method_missing")

    # The report contains no configuration values, references, credentials or
    # provider response data. It is safe to return to an authenticated operator.
    return {
        "provider": provider,
        "status": "ready" if not blockers else "blocked",
        "blockers": sorted(set(blockers)),
        "configuration_key_count": len(safe_config),
        "secret_values_resolved": False,
        "provider_contacted": False,
    }
