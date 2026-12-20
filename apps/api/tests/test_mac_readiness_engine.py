"""Tests for conservative, credentialless MAC deployment readiness."""
import pytest

from odei_api.services.mac_readiness_engine import build_offline_readiness_report


def test_offline_preflight_works_without_provider_account_and_never_claims_ready():
    report = build_offline_readiness_report(
        environment="production",
        service="frontend",
        provider="vercel",
        source_commit="a" * 40,
    )
    assert report["mode"] == "offline_credentialless"
    assert report["provider_account_contacted"] is False
    assert report["secret_values_requested"] is False
    assert report["deployable"] is False
    assert report["overall_status"] == "blocked"
    assert next(g for g in report["gates"] if g["key"] == "provider_connection")["status"] == "requires_connection"
    assert next(g for g in report["gates"] if g["key"] == "source_commit")["status"] == "unknown"
    assert all(g["status"] != "pass" for g in report["gates"])


def test_unknown_provider_is_not_assigned_invented_capabilities():
    report = build_offline_readiness_report(
        environment="staging", service="api", provider="unknown-host",
        source_commit="abcdef0123456789",
    )
    assert report["provider_roles_candidate"] == []
    gate = next(g for g in report["gates"] if g["key"] == "provider_capability")
    assert gate["status"] == "unknown"
    assert "not in the verified capability catalogue" in gate["summary"]


def test_worker_preflight_includes_isolation_gate():
    report = build_offline_readiness_report(
        environment="staging", service="worker", provider="aws",
        source_commit="abcdef0123456789",
    )
    assert any(g["key"] == "worker_isolation" for g in report["gates"])


@pytest.mark.parametrize("field,value", [
    ("environment", "Production"),
    ("environment", "../prod"),
    ("service", "database"),
    ("provider", "Vercel"),
    ("provider", "provider with spaces"),
    ("source_commit", "not-a-sha"),
    ("source_commit", "123456"),
])
def test_invalid_preflight_inputs_are_rejected(field, value):
    values = {
        "environment": "staging", "service": "api", "provider": "vercel",
        "source_commit": "abcdef0123456789",
    }
    values[field] = value
    with pytest.raises(ValueError):
        build_offline_readiness_report(**values)
