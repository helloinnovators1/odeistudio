"""Fail-closed capability contracts for MAC provider adapters.

This module describes and validates adapter claims. It does not connect accounts,
resolve credentials, or execute provider operations.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_PROVIDER = re.compile(r"^[a-z][a-z0-9-]{1,63}$")
_VERSION = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+(?:[-+][A-Za-z0-9.-]+)?$")
# Vendor-specific profiles are intentionally narrower than the generic surface
# vocabulary. Bluehost hosting is represented by the cPanel adapter only when
# the selected account exposes cPanel UAPI; it is not a universal Bluehost API.
_PROVIDER_SURFACES = {
    "vercel": frozenset({"frontend", "edge"}),
    "namecheap": frozenset({"dns", "registrar"}),
    "bluehost-cpanel": frozenset({"shared-hosting"}),
}
_SURFACES = frozenset({
    "frontend", "edge", "dns", "registrar", "shared-hosting",
    "vps", "container", "kubernetes", "database", "object-storage",
})
_SURFACE_OPERATIONS = {
    "frontend": frozenset({"inspect", "plan", "deploy", "verify", "rollback"}),
    "edge": frozenset({"inspect", "plan", "deploy", "verify", "rollback"}),
    "dns": frozenset({"inspect", "plan", "verify", "dns-record-upsert", "dns-record-delete"}),
    "registrar": frozenset({"inspect", "plan", "verify"}),
    "shared-hosting": frozenset({"inspect", "plan", "deploy", "verify", "rollback"}),
    "vps": frozenset({"inspect", "plan", "deploy", "verify", "rollback"}),
    "container": frozenset({"inspect", "plan", "deploy", "verify", "rollback"}),
    "kubernetes": frozenset({"inspect", "plan", "deploy", "verify", "rollback"}),
    "database": frozenset({"inspect", "plan", "verify", "database-backup"}),
    "object-storage": frozenset({"inspect", "plan", "verify"}),
}
_OPERATIONS = frozenset({
    "inspect", "plan", "deploy", "verify", "rollback", "dns-record-upsert",
    "dns-record-delete", "secret-reference-attach", "database-backup",
})


class MacProviderCapabilityError(ValueError):
    """A provider manifest is invalid or does not authorize an operation."""


@dataclass(frozen=True)
class MacProviderCapabilities:
    provider: str
    adapter_version: str
    surfaces: frozenset[str]
    operations: frozenset[str]
    supports_idempotency: bool
    supports_dry_run: bool
    supports_verification: bool
    supports_audit_receipts: bool

    def __post_init__(self) -> None:
        if not isinstance(self.provider, str) or not _PROVIDER.fullmatch(self.provider):
            raise MacProviderCapabilityError("Provider identifier is invalid")
        if not isinstance(self.adapter_version, str) or not _VERSION.fullmatch(self.adapter_version):
            raise MacProviderCapabilityError("Adapter version must be semantic version text")
        if not isinstance(self.surfaces, frozenset) or not self.surfaces:
            raise MacProviderCapabilityError("At least one immutable provider surface is required")
        if not self.surfaces <= _SURFACES:
            raise MacProviderCapabilityError("Provider declares an unknown surface")
        provider_surfaces = _PROVIDER_SURFACES.get(self.provider)
        if provider_surfaces is not None and not self.surfaces <= provider_surfaces:
            raise MacProviderCapabilityError(
                "Provider surface is outside the verified adapter profile"
            )
        if not isinstance(self.operations, frozenset) or not self.operations:
            raise MacProviderCapabilityError("At least one immutable operation is required")
        if not self.operations <= _OPERATIONS:
            raise MacProviderCapabilityError("Provider declares an unknown operation")
        for name in (
            "supports_idempotency", "supports_dry_run",
            "supports_verification", "supports_audit_receipts",
        ):
            if type(getattr(self, name)) is not bool:
                raise MacProviderCapabilityError(f"{name} must be boolean")

    @property
    def deployment_ready(self) -> bool:
        """Whether this adapter meets the minimum safe deployment contract."""
        return all((
            "deploy" in self.operations,
            "verify" in self.operations,
            self.supports_idempotency,
            self.supports_dry_run,
            self.supports_verification,
            self.supports_audit_receipts,
        ))

    def authorize(
        self, *, surface: str, operation: str, environment: str,
        approval_granted: bool = False,
    ) -> None:
        """Fail closed unless the exact surface/operation/environment is declared."""
        if not isinstance(surface, str) or not isinstance(operation, str):
            raise MacProviderCapabilityError("Provider surface and operation must be strings")
        if surface not in self.surfaces or operation not in self.operations:
            raise MacProviderCapabilityError("Provider capability is not declared")
        if operation not in _SURFACE_OPERATIONS[surface]:
            raise MacProviderCapabilityError("Operation is not supported on this provider surface")
        if not isinstance(environment, str) or environment not in {"development", "staging", "production"}:
            raise MacProviderCapabilityError("Environment is not supported")
        if (
            operation in {
                "deploy", "rollback", "dns-record-upsert", "dns-record-delete",
                "secret-reference-attach",
            }
            and environment == "production"
            and approval_granted is not True
        ):
            raise MacProviderCapabilityError("Production operation requires explicit approval")
        if operation == "deploy" and not self.deployment_ready:
            raise MacProviderCapabilityError("Provider does not meet the safe deployment contract")
        if operation == "verify" and not self.supports_verification:
            raise MacProviderCapabilityError("Provider does not support deployment verification")
