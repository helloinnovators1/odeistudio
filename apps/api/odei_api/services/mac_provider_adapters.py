"""Online Vercel deployment adapter for the MAC worker.

Uses only the fixed Vercel API origin. Deployments are tied to an immutable
GitHub commit and carry an ODEI idempotency marker so a reclaimed worker can
reconcile an already-created deployment before attempting another create.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from collections.abc import Mapping
from typing import Any
from urllib.parse import urlencode

import httpx

from odei_api.services.mac_provider_connections import MongoProviderConnectionStore

_API = "https://api.vercel.com"
_TOKEN_REF = "secret://env/ODEI_VERCEL_TOKEN"
_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_SHA = re.compile(r"^[a-f0-9]{40,64}$")


class EnvironmentSecretResolver:
    """Resolve only worker-env or organization/environment-bound MAC credentials."""

    def __init__(self, *, settings: Any | None = None, database: Any | None = None):
        self.connection_store = None
        self._resolved_connection_scopes: dict[tuple[str, str, str], set[tuple[str, str]]] = {}
        key = getattr(settings, "mac_provider_connection_encryption_key_b64", None)
        if database is not None and key is not None:
            self.connection_store = MongoProviderConnectionStore(
                database["mac_provider_connections"],
                encryption_key_b64=key.get_secret_value(),
            )

    async def mark_deployment_permission_verified(
        self, config: Mapping[str, Any], *, environment: str, provider: str,
    ) -> None:
        if self.connection_store is None:
            return
        organization_id = config.get("organization_id")
        connection_id = config.get("provider_connection_id")
        if not isinstance(organization_id, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", organization_id,
        ):
            return
        if not isinstance(connection_id, str) or not re.fullmatch(r"[a-f0-9]{32}", connection_id):
            return
        token = config.get("api_token")
        if not isinstance(token, str) or not token:
            raise ValueError("Resolved provider credential is unavailable for permission recording")
        token_digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
        scope_key = (environment, provider, token_digest)
        resolved_scopes = self._resolved_connection_scopes.get(scope_key, set())
        if (organization_id, connection_id) not in resolved_scopes:
            raise ValueError("Deployment connection metadata does not match the resolved credential")
        resolved_scopes.discard((organization_id, connection_id))
        if not resolved_scopes:
            self._resolved_connection_scopes.pop(scope_key, None)
        marked = await self.connection_store.mark_deployment_permission_verified(
            connection_id, organization_id=organization_id,
            environment=environment, provider=provider,
        )
        if not marked:
            raise ValueError("Verified provider permission could not be recorded")

    async def resolve(self, reference: str, *, environment: str, provider: str) -> str:
        prefix = "secret://mac/provider-connections/"
        if reference.startswith(prefix):
            parts = reference[len(prefix):].split("/")
            if (
                len(parts) != 2
                or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", parts[0])
                or not re.fullmatch(r"[a-f0-9]{32}", parts[1])
                or self.connection_store is None
            ):
                raise ValueError("MAC provider connection reference is invalid or unavailable")
            credential = await self.connection_store.get_worker_credential(
                parts[1], organization_id=parts[0],
                environment=environment, provider=provider,
            )
            token_digest = hashlib.sha256(credential.encode("utf-8")).hexdigest()
            self._resolved_connection_scopes.setdefault(
                (environment, provider, token_digest), set(),
            ).add((parts[0], parts[1]))
            return credential
        if provider != "vercel" or reference != _TOKEN_REF:
            raise ValueError("Secret reference is not allowlisted for this provider")
        value = os.environ.get("ODEI_VERCEL_TOKEN", "")
        if not value or len(value) > 16_384:
            raise ValueError("Vercel credential is unavailable")
        return value


class VercelProviderAdapter:
    """Create and verify Vercel Git deployments using a scoped server-side token."""

    def __init__(self, *, timeout_seconds: float = 25.0, transport: httpx.AsyncBaseTransport | None = None):
        if not 1 <= timeout_seconds <= 120:
            raise ValueError("Vercel API timeout is out of range")
        self.timeout_seconds = timeout_seconds
        self.transport = transport

    @staticmethod
    def _validate(config: Mapping[str, Any]) -> tuple[str, str, str, str, str | None]:
        token = config.get("api_token")
        project_id = config.get("project_id")
        project_name = config.get("project_name")
        repo_id = config.get("repository_id")
        ref = config.get("git_ref")
        commit_sha = config.get("commit_sha")
        team_id = config.get("team_id")
        if not isinstance(token, str) or not token or len(token) > 16_384:
            raise ValueError("Vercel API credential is missing")
        if not isinstance(project_id, str) or not _SAFE_ID.fullmatch(project_id):
            raise ValueError("Vercel project identifier is invalid")
        if not isinstance(project_name, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,99}", project_name):
            raise ValueError("Vercel project name is invalid")
        if not isinstance(repo_id, str) or not _SAFE_ID.fullmatch(repo_id):
            raise ValueError("Git repository identifier is invalid")
        if not isinstance(ref, str) or not re.fullmatch(r"[A-Za-z0-9._/-]{1,128}", ref) or ".." in ref.split("/"):
            raise ValueError("Git reference is invalid")
        if not isinstance(commit_sha, str) or not _SHA.fullmatch(commit_sha):
            raise ValueError("Immutable Git commit SHA is required")
        if team_id is not None and (not isinstance(team_id, str) or not _SAFE_ID.fullmatch(team_id)):
            raise ValueError("Vercel team identifier is invalid")
        return token, project_id, project_name, repo_id, team_id

    async def _request(self, method: str, path: str, *, token: str,
                       params: Mapping[str, str] | None = None,
                       payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        url = _API + path
        if params:
            url += "?" + urlencode(params)
        timeout = httpx.Timeout(self.timeout_seconds, connect=10.0)
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=False, transport=self.transport) as client:
            async with client.stream(
                method, url, headers={"Authorization": f"Bearer {token}",
                                      "Accept": "application/json"},
                json=payload,
            ) as response:
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    body.extend(chunk)
                    if len(body) > 1_048_576:
                        raise ValueError("Vercel API response exceeded the size limit")
                if response.status_code >= 400:
                    # Do not persist or surface remote response text; it may contain
                    # project data or credentials echoed by a provider.
                    raise RuntimeError(f"Vercel API returned HTTP {response.status_code}")
        try:
            value = json.loads(body)
        except (ValueError, UnicodeDecodeError) as exc:
            raise ValueError("Vercel API returned invalid JSON") from exc
        if not isinstance(value, dict):
            raise ValueError("Vercel API returned an unexpected response")
        return value

    async def inspect_account(self, token: str) -> dict[str, Any]:
        """Discover authenticated Vercel identity and a bounded visible-project inventory.

        This probe does not prove deployment permission. It returns only redacted
        identity/project metadata and never returns or persists the bearer token.
        """
        if not isinstance(token, str) or not token or len(token) > 16_384:
            raise ValueError("Vercel API credential is missing")
        identity = await self._request("GET", "/v2/user", token=token)
        user = identity.get("user") if isinstance(identity.get("user"), dict) else identity
        user_id = user.get("id")
        username = user.get("username")
        if not isinstance(user_id, str) or not user_id or len(user_id) > 128:
            raise ValueError("Vercel identity response is incomplete")
        inventory = await self._request(
            "GET", "/v9/projects", token=token, params={"limit": "100"},
        )
        raw_projects = inventory.get("projects", [])
        if not isinstance(raw_projects, list):
            raise ValueError("Vercel project inventory is invalid")
        projects = []
        for project in raw_projects[:100]:
            if not isinstance(project, dict):
                continue
            project_id, project_name = project.get("id"), project.get("name")
            if (
                isinstance(project_id, str) and _SAFE_ID.fullmatch(project_id)
                and isinstance(project_name, str)
                and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,99}", project_name)
            ):
                projects.append({"id": project_id, "name": project_name})
        return {
            "provider": "vercel",
            "account_id": user_id,
            "username": username if isinstance(username, str) else None,
            "projects": projects,
            "project_inventory_truncated": len(raw_projects) > 100,
            "deployment_permission_verified": False,
        }

    async def deploy(self, config: Mapping[str, Any], *, environment: str,
                     idempotency_key: str) -> str:
        token, project_id, project_name, repo_id, team_id = self._validate(config)
        if not isinstance(idempotency_key, str) or not _SAFE_ID.fullmatch(idempotency_key):
            raise ValueError("Deployment idempotency key is invalid")
        ref = str(config["git_ref"])
        commit_sha = str(config["commit_sha"])
        query = {"projectId": project_id, "limit": "100"}
        if team_id:
            query["teamId"] = team_id
        # Reconcile a prior create before retrying after a worker crash.
        existing = await self._request("GET", "/v6/deployments", token=token, params=query)
        deployments = existing.get("deployments", [])
        if isinstance(deployments, list):
            for item in deployments:
                if not isinstance(item, dict):
                    continue
                meta = item.get("meta")
                if (isinstance(meta, dict)
                    and meta.get("odei_idempotency_key") == idempotency_key
                    and item.get("projectId") == project_id):
                    deployment_id = item.get("uid") or item.get("id")
                    if isinstance(deployment_id, str) and 1 <= len(deployment_id) <= 200:
                        return deployment_id
        targets = {"development": "preview", "staging": "preview", "production": "production"}
        target = targets.get(environment)
        if target is None:
            raise ValueError("Deployment environment is not supported by Vercel")
        payload: dict[str, Any] = {
            "name": project_name,
            "project": project_id,
            "target": target,
            "gitSource": {"type": "github", "repoId": repo_id,
                          "ref": ref, "sha": commit_sha},
            "meta": {"odei_idempotency_key": idempotency_key,
                     "odei_environment": environment},
        }
        result = await self._request(
            "POST", "/v13/deployments", token=token, params={"teamId": team_id} if team_id else None,
            payload=payload,
        )
        deployment_id = result.get("uid") or result.get("id")
        if not isinstance(deployment_id, str) or not 1 <= len(deployment_id) <= 200:
            raise ValueError("Vercel did not return a valid deployment identifier")
        return deployment_id

    async def verify_with_config(
        self, deployment_id: str, *, environment: str, config: Mapping[str, Any],
    ) -> bool:
        if not isinstance(deployment_id, str) or not _SAFE_ID.fullmatch(deployment_id):
            return False
        token = config.get("api_token")
        if not isinstance(token, str) or not token or len(token) > 16_384:
            return False
        result = await self._request("GET", f"/v13/deployments/{deployment_id}", token=token)
        return result.get("state") == "READY"

    async def verify(self, deployment_id: str, *, environment: str) -> bool:
        # Backward-compatible fallback for legacy worker environment credentials.
        token = os.environ.get("ODEI_VERCEL_TOKEN", "")
        return await self.verify_with_config(
            deployment_id, environment=environment, config={"api_token": token},
        )


def create_vercel_provider_factory(*, settings: Any, database: Any) -> dict[str, VercelProviderAdapter]:
    """Trusted MAC worker factory; enable only after provider credentials are provisioned."""
    return {"vercel": VercelProviderAdapter()}


def create_environment_secret_resolver(*, settings: Any, database: Any) -> EnvironmentSecretResolver:
    return EnvironmentSecretResolver(settings=settings, database=database)
