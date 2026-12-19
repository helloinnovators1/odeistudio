"""Deterministic, credentialless MAC deployment-readiness planning.

This module deliberately treats unavailable evidence as unknown. It never
infers provider connectivity, account ownership, DNS state, prices, secrets,
or deployment success from a provider name or a user-supplied assertion.
"""
from __future__ import annotations

import re
from typing import Any

_PROVIDER_KEY = re.compile(r"^[a-z][a-z0-9-]{1,63}$")
_ENVIRONMENT = re.compile(r"^[a-z][a-z0-9-]{1,31}$")
_COMMIT = re.compile(r"^[0-9a-fA-F]{7,40}$")

_PROVIDER_ROLES: dict[str, tuple[str, ...]] = {
    "vercel": ("frontend_hosting", "deployment", "domains", "environment_metadata"),
    "namecheap": ("domain_registration", "dns"),
    "bluehost": ("hosting", "domains"),
    "cpanel": ("hosting_control_panel",),
    "digitalocean": ("compute", "app_hosting", "databases", "dns"),
    "aws": ("compute", "containers", "storage", "networking", "secrets"),
    "google-cloud": ("compute", "containers", "storage", "networking", "secrets"),
    "cloudflare": ("dns", "edge", "tls", "security"),
    "render": ("app_hosting", "workers"),
    "flyio": ("app_hosting", "compute"),
    "railway": ("app_hosting", "databases", "workers"),
    "azure": ("compute", "containers", "storage", "networking", "secrets"),
}


def _gate(key: str, status: str, summary: str, required_evidence: list[str]) -> dict[str, Any]:
    return {
        "key": key,
        "status": status,
        "summary": summary,
        "required_evidence": required_evidence,
    }


def build_offline_readiness_report(
    *, environment: str, service: str, provider: str, source_commit: str,
) -> dict[str, Any]:
    """Build a safe offline preflight; no external account is contacted."""
    if not isinstance(environment, str) or not _ENVIRONMENT.fullmatch(environment):
        raise ValueError("Environment must be a lowercase deployment identifier")
    if service not in {"frontend", "api", "worker"}:
        raise ValueError("Service must be frontend, api, or worker")
    if not isinstance(provider, str) or not _PROVIDER_KEY.fullmatch(provider):
        raise ValueError("Provider must be a lowercase provider key")
    if not isinstance(source_commit, str) or not _COMMIT.fullmatch(source_commit):
        raise ValueError("Source commit must be a 7–40 character hexadecimal Git SHA")

    roles = _PROVIDER_ROLES.get(provider)
    if roles is None:
        provider_gate = _gate(
            "provider_capability", "unknown",
            "Provider is not in the verified capability catalogue; no adapter capability is assumed.",
            ["official provider API/product documentation", "adapter conformance evidence"],
        )
    else:
        provider_gate = _gate(
            "provider_capability", "unknown",
            "Provider roles are catalogue candidates only; exact product, plan, account scopes and adapter support are not verified.",
            ["connected account product/plan", "granted scopes", "adapter conformance evidence"],
        )

    gates = [
        _gate(
            "source_commit", "unknown",
            "A syntactically valid source commit was supplied, but repository existence, reachability and branch policy have not been verified.",
            ["repository lookup", "exact-head CI and security results"],
        ),
        _gate(
            "build_and_ci", "unknown",
            "Build, test, dependency and security evidence has not been inspected for this exact commit.",
            ["exact-commit build result", "unit/integration tests", "dependency and secret scans"],
        ),
        _gate(
            "artifact", "unknown",
            "No immutable build artifact or OCI digest has been verified.",
            ["artifact URI", "immutable artifact digest", "provenance/attestation"],
        ),
        _gate(
            "provider_connection", "requires_connection",
            "Provider account state and permissions cannot be checked while disconnected.",
            ["user-authorized provider connection", "account/resource identity", "least-privilege scopes"],
        ),
        provider_gate,
        _gate(
            "runtime_compatibility", "unknown",
            "The target runtime, region, plan limits, port, streaming and shutdown behavior are not verified.",
            ["runtime/region/plan metadata", "resource and network compatibility evidence"],
        ),
        _gate(
            "environment_and_secrets", "unknown",
            "Environment-key schema and secret references have not been validated; secret values must never be submitted to this endpoint.",
            ["approved environment revision", "required-key schema", "vault/KMS secret-reference validation"],
        ),
        _gate(
            "database", "unknown",
            "Database connectivity, transaction support, backup and restore evidence are not checked by offline planning.",
            ["database readiness evidence", "replica-set/transaction capability", "backup and restore drill"],
        ),
        _gate(
            "identity", "unknown",
            "Issuer, audience, JWKS, client, callback and required scopes are not verified.",
            ["identity provider configuration", "authenticated staging acceptance"],
        ),
        _gate(
            "network_and_workers", "unknown",
            "Network isolation, egress policy, worker leases, resource limits and restart recovery are not verified.",
            ["network policy", "isolated worker configuration", "lease/recovery tests"],
        ),
        _gate(
            "domains_dns_tls", "unknown",
            "Domain ownership, DNS records, TLS and email-record preservation cannot be checked offline.",
            ["domain/zone ownership evidence", "DNS change plan", "TLS verification"],
        ),
        _gate(
            "verification_and_rollback", "unknown",
            "No provider-side health check, rollback target or restore evidence has been verified.",
            ["provider health verification", "known-good rollback target", "rollback/restore drill"],
        ),
    ]
    if service == "worker":
        gates.append(_gate(
            "worker_isolation", "unknown",
            "Worker isolation is mandatory for worker targets and has not been verified.",
            ["dedicated worker image/runtime", "default-deny egress", "resource limits", "lease fencing and cancellation tests"],
        ))

    statuses = {item["status"] for item in gates}
    overall = "blocked" if "fail" in statuses or "requires_connection" in statuses else (
        "unknown" if "unknown" in statuses else "ready"
    )
    return {
        "schema_version": 1,
        "mode": "offline_credentialless",
        "environment": environment,
        "service": service,
        "provider": provider,
        "provider_roles_candidate": list(roles or ()),
        "source_commit": source_commit.lower(),
        "overall_status": overall,
        "deployable": overall == "ready",
        "provider_account_contacted": False,
        "secret_values_requested": False,
        "gates": gates,
        "next_step": (
            "Connect the provider through MAC to validate account-scoped capabilities."
            if overall == "blocked" else
            "Attach exact-commit and target evidence; unknown gates are not passes."
        ),
    }



def provider_catalogue() -> list[dict[str, Any]]:
    """Return candidate provider roles without claiming adapters are connected."""
    return [
        {
            "provider": key,
            "candidate_roles": list(roles),
            "connection_state": "requires_connection",
            "adapter_status": "not_verified",
            "operations_enabled": False,
            "note": (
                "Catalogue candidate only. Verify the exact provider product, plan, "
                "official API, granted scopes and adapter conformance before enabling operations."
            ),
        }
        for key, roles in sorted(_PROVIDER_ROLES.items())
    ]
