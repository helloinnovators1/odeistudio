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
        surfaces=frozenset({"frontend", "dns"}),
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
