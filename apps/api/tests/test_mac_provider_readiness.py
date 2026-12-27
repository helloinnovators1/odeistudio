import pytest

from odei_api.services.mac_provider_readiness import (
    MacProviderReadinessError,
    assess_provider_readiness,
    provider_catalog,
)


class ReadyAdapter:
    provider_id = "vercel"
    provider_kind = "deployment_platform"
    capabilities = ("deployments", "deployment_status")
    supports_dry_run = True
    supports_idempotency = True

    async def preflight(self, config, *, environment):
        raise AssertionError("readiness assessment must not invoke provider methods")

    async def dry_run(self, config, *, environment, idempotency_key):
        raise AssertionError("readiness assessment must not invoke provider methods")


def test_catalog_names_targets_without_claiming_adapters_are_implemented():
    catalog = {item["provider"]: item for item in provider_catalog()}
    assert set(catalog) == {"vercel", "namecheap", "bluehost"}
    assert all(item["integration_state"] == "known_target" for item in catalog.values())
    assert catalog["vercel"]["provider_kind"] == "deployment_platform"
    assert catalog["namecheap"]["provider_kind"] == "domain_registrar_dns"
    assert "not_a_compute_deployment_api" in catalog["namecheap"]["constraints"]
    assert catalog["bluehost"]["api_surface"] == "cpanel_uapi_and_sftp_ssh"


def test_complete_adapter_contract_is_reported_without_provider_contact():
    report = assess_provider_readiness(
        "vercel",
        ReadyAdapter(),
        {"region": "iad1", "deployment_token": "secret://vault/vercel/token"},
    )
    assert report["status"] == "contract_ready"
    assert report["blockers"] == []
    assert report["provider_contacted"] is False
    assert report["secret_values_resolved"] is False
    assert "secret://vault/vercel/token" not in repr(report)


def test_readiness_rejects_missing_and_mismatched_capabilities():
    class IncompleteAdapter:
        provider_id = "namecheap"
        supports_dry_run = False
        supports_idempotency = False

    report = assess_provider_readiness("namecheap", IncompleteAdapter(), {"region": "us"})
    assert report["status"] == "blocked"
    assert "read_only_preflight_missing" in report["blockers"]
    assert "dry_run_method_missing" in report["blockers"]
    assert "idempotency_capability_not_verified" in report["blockers"]


def test_adapter_cannot_claim_capabilities_outside_its_provider_domain():
    class MisclassifiedNamecheapAdapter:
        provider_id = "namecheap"
        provider_kind = "deployment_platform"
        capabilities = ("deployments",)
        supports_dry_run = True
        supports_idempotency = True

        async def preflight(self, config, *, environment):
            raise AssertionError("readiness assessment must not invoke provider methods")

        async def dry_run(self, config, *, environment, idempotency_key):
            raise AssertionError("readiness assessment must not invoke provider methods")

    report = assess_provider_readiness(
        "namecheap", MisclassifiedNamecheapAdapter(), {"api_token": "secret://vault/namecheap"},
    )
    assert report["status"] == "blocked"
    assert "provider_kind_mismatch" in report["blockers"]
    assert "unsupported_provider_capability" in report["blockers"]


def test_adapter_must_declare_nonempty_provider_capabilities():
    class UndeclaredAdapter(ReadyAdapter):
        capabilities = ()

    report = assess_provider_readiness("vercel", UndeclaredAdapter(), {"region": "iad1"})
    assert report["status"] == "blocked"
    assert "provider_capability_contract_missing" in report["blockers"]


def test_invalid_secret_config_is_blocked_without_leaking_value():
    secret = "do-not-print-this"
    report = assess_provider_readiness(
        "bluehost", None, {"api_token": secret},
    )
    assert report["status"] == "blocked"
    assert "configuration_invalid" in report["blockers"]
    assert secret not in repr(report)


def test_unknown_provider_is_blocked_and_reported_without_adapter_execution():
    report = assess_provider_readiness("othercloud", None, {"region": "eu"})
    assert report["status"] == "blocked"
    assert "provider_not_in_catalog" in report["blockers"]


@pytest.mark.parametrize("provider", ["", "Vercel", "../vercel", "a"])
def test_invalid_provider_identifier_is_rejected(provider):
    with pytest.raises(MacProviderReadinessError):
        assess_provider_readiness(provider, None, {"region": "iad1"})
