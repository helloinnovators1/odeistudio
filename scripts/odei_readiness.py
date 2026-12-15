#!/usr/bin/env python3
"""Offline, provider-neutral ODEI deployment and AI-provider readiness report.

This tool validates repository configuration only. It never logs in, deploys,
contacts providers, reads secret values, or claims remote service availability.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "deploy" / "odei-deployment.json"

REQUIRED_SERVER_SECRETS = {
    "MONGODB_URI", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "NEXUS_MODELS_JSON",
    "EXECUTION_PROFILES_JSON", "AUTH_ISSUER", "AUTH_AUDIENCE", "AUTH_JWKS_URL",
    "MAC_PROVIDER_CONNECTION_ENCRYPTION_KEY_B64", "PATCH_APPROVAL_PRIVATE_KEY_B64",
    "GITHUB_APP_PRIVATE_KEY_B64", "MAD_METRICS_TOKEN", "NEXUS_CAPABILITY_PROFILES_JSON",
    "NEXUS_MCP_SERVERS_JSON", "MAC_PLATFORM_OPERATORS_JSON",
    "MAC_PROVIDER_FACTORY_ALLOWLIST_JSON", "MAC_SECRET_RESOLVER_FACTORY_ALLOWLIST_JSON",
}
REQUIRED_SERVER_CONFIGURATION = {
    "ENVIRONMENT", "APP_NAME", "APP_VERSION", "API_PREFIX", "MONGODB_DATABASE",
    "OPENAI_MODEL", "EXECUTION_RUNTIME_PATH", "EXECUTION_WORKSPACE_ROOT",
    "EXECUTION_WORKER_ID", "AUTH_ALLOWED_CLIENT_IDS", "CORS_ALLOWED_ORIGINS",
    "PATCH_APPROVAL_ISSUER", "PATCH_APPROVAL_KEY_ID", "PATCH_APPROVAL_TTL_SECONDS",
    "GITHUB_APP_ID",
}

MODEL_ADAPTERS = {
    "openai": {"status": "native-adapter", "features": ["chat", "streaming", "governed-tools"]},
    "anthropic": {"status": "native-adapter", "features": ["chat", "streaming", "governed-tools"]},
    "openai-responses-compatible": {"status": "compatible-transport-adapter-provider-validation-required", "features": ["chat", "streaming", "governed-tools"]},
    "custom": {"status": "compatible-transport-adapter-provider-validation-required", "features": ["chat", "streaming"]},
    "ollama-desktop": {"status": "local-desktop-runtime", "features": ["local-chat", "streaming"], "not_cloud_api": True},
    "google-gemini": {"status": "adapter-not-implemented", "features": []},
    "mistral": {"status": "compatible-transport-adapter-provider-validation-required", "features": ["chat", "streaming"]},
    "deepseek": {"status": "compatible-transport-adapter-provider-validation-required", "features": ["chat", "streaming"]},
    "groq": {"status": "compatible-transport-adapter-provider-validation-required", "features": ["chat", "streaming"]},
    "together": {"status": "compatible-transport-adapter-provider-validation-required", "features": ["chat", "streaming"]},
    "fireworks": {"status": "compatible-transport-adapter-provider-validation-required", "features": ["chat", "streaming"]},
    "azure-openai": {"status": "compatible-transport-adapter-provider-validation-required", "features": ["chat", "streaming"]},
    "vllm": {"status": "compatible-transport-adapter-provider-validation-required", "features": ["chat", "streaming"]},
    "lm-studio": {"status": "compatible-transport-adapter-provider-validation-required", "features": ["chat", "streaming"]},
    "llama-cpp": {"status": "compatible-transport-adapter-provider-validation-required", "features": ["chat", "streaming"]},
    "litellm": {"status": "compatible-transport-adapter-provider-validation-required", "features": ["chat", "streaming"]}
}

PROVIDER_REQUIREMENTS = {
    "vercel": ["web"],
    "namecheap-shared": ["web"],
    "namecheap-dns": ["domain", "dns"],
    "namecheap-vps": ["web", "api", "workers", "database", "identity", "secrets", "queue", "oci"],
    "bluehost-shared": ["web"],
    "bluehost-cpanel": ["web", "domain", "database"],
    "bluehost-vps": ["web", "api", "workers", "database", "identity", "secrets", "queue", "oci"],
    "bluehost-whm-vps": ["web", "api", "workers", "database", "identity", "secrets", "queue", "oci"],
    "docker-host": ["web", "api", "workers", "database", "identity", "secrets", "queue", "oci"],
    "kubernetes": ["web", "api", "workers", "database", "identity", "secrets", "queue", "oci"]
}


def load_manifest(path: Path = MANIFEST) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Deployment manifest root must be an object")
    if data.get("schema_version") != 1:
        raise ValueError("Unsupported deployment manifest schema_version")
    app = data.get("application")
    if not isinstance(app, dict) or not all(k in app for k in ("web", "api", "workers", "required_services")):
        raise ValueError("Deployment manifest is missing required application components")
    secret_policy = data.get("secrets", {})
    if secret_policy.get("never_expose_as_vite_variables") is not True:
        raise ValueError("Secret boundary must prohibit VITE_* exposure")
    declared_secrets = set(secret_policy.get("server_side_only", []))
    missing_secrets = REQUIRED_SERVER_SECRETS - declared_secrets
    if missing_secrets:
        raise ValueError("Manifest omits server-only secrets: " + ", ".join(sorted(missing_secrets)))
    declared_configuration = set(secret_policy.get("server_configuration_only", []))
    missing_configuration = REQUIRED_SERVER_CONFIGURATION - declared_configuration
    if missing_configuration:
        raise ValueError("Manifest omits server-only configuration: " + ", ".join(sorted(missing_configuration)))
    for component in (app["web"], app["api"]):
        for key in ("working_directory", "dockerfile", "output_directory"):
            value = component.get(key)
            if value:
                candidate = (ROOT / value).resolve()
                if ROOT not in candidate.parents and candidate != ROOT:
                    raise ValueError(f"Manifest path escapes repository: {value}")
                if key != "output_directory" and not candidate.exists():
                    raise ValueError(f"Manifest references missing repository path: {value}")
    for worker in app["workers"]:
        dockerfile = worker.get("dockerfile")
        if not isinstance(dockerfile, str) or not dockerfile.strip():
            raise ValueError(f"Manifest worker {worker.get('name', '<unknown>')} is missing a Dockerfile")
        if not (ROOT / dockerfile).is_file():
            raise ValueError(f"Manifest references missing worker Dockerfile: {dockerfile}")
    return data


def deployment_report(data: dict[str, Any], provider: str) -> dict[str, Any]:
    profiles = data["providers"]
    if provider not in profiles:
        raise ValueError(f"Unknown provider profile: {provider}")
    profile = profiles[provider]
    role = profile["role"]
    checks = [
        {"gate": "web-build-definition", "status": "defined"},
        {"gate": "provider-account", "status": "not-connected", "required_for": "publish"},
        {"gate": "provider-publish", "status": "not-attempted"},
    ]
    if role == "api-and-workers":
        if profile["deployment_mode"] not in {"containers", "orchestrated-containers"}:
            checks.append({"gate": "host-plan-and-container-runtime", "status": "manual-host-validation-required"})
        checks.extend([
            {"gate": "api-container-definition", "status": "defined"},
            {"gate": "persistent-worker-definitions", "status": "defined"},
            {"gate": "isolated-oci-runtime", "status": "requires-host-validation"},
            {"gate": "database-identity-secrets-queue", "status": "external-provisioning-required"},
        ])
    elif role == "domain-and-dns":
        checks.extend([
            {"gate": "domain-ownership-and-zone", "status": "requires-authenticated-provider-discovery"},
            {"gate": "dns-change-diff-and-preservation", "status": "approval-required"},
            {"gate": "api-and-worker-hosting", "status": "separate-provider-required"},
        ])
    else:
        checks.append({"gate": "api-and-worker-hosting", "status": "separate-provider-required"})
    return {
        "provider": provider,
        "role": role,
        "deployment_mode": profile["deployment_mode"],
        "readiness": "configuration-ready-not-publishable",
        "account_connected": False,
        "checks": checks,
        "capabilities": profile["capabilities"],
        "limitations": profile["limitations"],
        "required_services": data["application"]["required_services"],
        "note": "Offline manifest assessment only; no provider API, account, credentials, DNS or deployment was contacted."
    }


def model_report() -> list[dict[str, Any]]:
    return [{"provider": name, **details} for name, details in MODEL_ADAPTERS.items()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=sorted(PROVIDER_REQUIREMENTS), help="deployment target profile")
    parser.add_argument("--models", action="store_true", help="show model-provider adapter readiness")
    parser.add_argument("--manifest", type=Path, default=MANIFEST, help="deployment manifest path")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args()
    try:
        manifest = load_manifest(args.manifest)
        if args.models:
            result: Any = model_report()
        elif args.provider:
            result = deployment_report(manifest, args.provider)
        else:
            result = {
                "application": manifest["application"]["name"],
                "deployment_profiles": sorted(manifest["providers"]),
                "model_provider_count": len(MODEL_ADAPTERS),
                "usage": "Choose --provider PROFILE or --models"
            }
        print(json.dumps(result, indent=2) if args.json else json.dumps(result, indent=2))
        return 0
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        print(f"readiness-error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
