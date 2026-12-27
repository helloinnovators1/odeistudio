from dataclasses import FrozenInstanceError

import pytest

from odei_api.services.mac_provider_capabilities import (
    MacProviderCapabilities,
    MacProviderCapabilityError,
)


def adapter(**changes):
    values = {
        "provider": "vercel",
        "adapter_version": "1.0.0",
        "surfaces": frozenset({"frontend", "edge"}),
        "operations": frozenset({"inspect", "plan", "deploy", "verify"}),
        "supports_idempotency": True,
        "supports_dry_run": True,
        "supports_verification": True,
        "supports_audit_receipts": True,
    }
    values.update(changes)
    return MacProviderCapabilities(**values)


def test_manifest_is_immutable_and_deployment_ready():
    manifest = adapter()
    assert manifest.deployment_ready is True
    with pytest.raises(FrozenInstanceError):
        manifest.provider = "other"


@pytest.mark.parametrize(
    "changes",
    [
        {"provider": "Vercel"},
        {"adapter_version": "latest"},
        {"surfaces": frozenset({"unknown-host"})},
        {"operations": frozenset({"run-arbitrary-shell"})},
        {"supports_idempotency": 1},
    ],
)
def test_manifest_rejects_invalid_or_unbounded_claims(changes):
    with pytest.raises(MacProviderCapabilityError):
        adapter(**changes)


def test_unknown_surface_or_operation_fails_closed():
    manifest = adapter()
    with pytest.raises(MacProviderCapabilityError, match="not declared"):
        manifest.authorize(
            surface="database", operation="deploy", environment="staging",
        )
    with pytest.raises(MacProviderCapabilityError, match="not declared"):
        manifest.authorize(
            surface="frontend", operation="run-arbitrary-shell", environment="staging",
        )


def test_production_mutations_require_explicit_approval():
    manifest = adapter()
    with pytest.raises(MacProviderCapabilityError, match="explicit approval"):
        manifest.authorize(
            surface="frontend", operation="deploy", environment="production",
        )
    manifest.authorize(
        surface="frontend", operation="deploy", environment="production",
        approval_granted=True,
    )


def test_incomplete_adapter_cannot_claim_deployment_readiness():
    manifest = adapter(supports_idempotency=False)
    assert manifest.deployment_ready is False
    with pytest.raises(MacProviderCapabilityError, match="safe deployment contract"):
        manifest.authorize(
            surface="frontend", operation="deploy", environment="staging",
        )


def test_operation_must_be_supported_by_the_selected_surface():
    manifest = adapter(
        provider="generic-host",
        surfaces=frozenset({"vps", "dns"}),
        operations=frozenset({"inspect", "plan", "deploy", "verify", "dns-record-delete"}),
    )
    with pytest.raises(MacProviderCapabilityError, match="not supported on this provider surface"):
        manifest.authorize(
            surface="dns", operation="deploy", environment="staging",
        )
    with pytest.raises(MacProviderCapabilityError, match="must be strings"):
        manifest.authorize(
            surface=[], operation="deploy", environment="staging",
        )
    with pytest.raises(MacProviderCapabilityError, match="must be strings"):
        manifest.authorize(
            surface="frontend", operation=[], environment="staging",
        )


@pytest.mark.parametrize(
    "provider,surfaces",
    [
        ("vercel", frozenset({"vps"})),
        ("namecheap", frozenset({"frontend"})),
        ("bluehost-cpanel", frozenset({"registrar"})),
    ],
)
def test_known_provider_profiles_reject_unverified_surfaces(provider, surfaces):
    with pytest.raises(MacProviderCapabilityError, match="verified adapter profile"):
        adapter(provider=provider, surfaces=surfaces)


def test_namecheap_profile_is_limited_to_registrar_and_dns():
    manifest = adapter(
        provider="namecheap",
        surfaces=frozenset({"registrar", "dns"}),
        operations=frozenset({
            "inspect", "plan", "verify", "dns-record-upsert",
            "dns-record-delete",
        }),
    )
    manifest.authorize(
        surface="dns", operation="inspect", environment="staging",
    )


def test_bluehost_hosting_requires_the_cpanel_adapter_surface():
    manifest = adapter(
        provider="bluehost-cpanel",
        surfaces=frozenset({"shared-hosting"}),
        operations=frozenset({"inspect", "plan", "verify"}),
        supports_idempotency=False,
        supports_dry_run=False,
        supports_verification=False,
        supports_audit_receipts=False,
    )
    assert manifest.deployment_ready is False
    manifest.authorize(
        surface="shared-hosting", operation="inspect", environment="staging",
    )


@pytest.mark.parametrize("operation", ["dns-record-upsert", "dns-record-delete"])
def test_production_dns_mutations_require_explicit_approval(operation):
    manifest = adapter(
        provider="namecheap",
        surfaces=frozenset({"dns"}),
        operations=frozenset({"inspect", "plan", "verify", operation}),
    )
    with pytest.raises(MacProviderCapabilityError, match="explicit approval"):
        manifest.authorize(
            surface="dns", operation=operation, environment="production",
        )
    manifest.authorize(
        surface="dns", operation=operation, environment="production",
        approval_granted=True,
    )


def test_resumed_deployment_requires_explicit_verification_support():
    # A reclaimed attempt with an already-persisted provider deployment ID skips
    # the deploy branch, so verification support must be checked independently.
    manifest = adapter(supports_verification=False)
    assert manifest.deployment_ready is False
    with pytest.raises(MacProviderCapabilityError, match="does not support deployment verification"):
        manifest.authorize(
            surface="frontend", operation="verify", environment="staging",
        )
