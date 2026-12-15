import json

import httpx
import pytest

from odei_api.services.mac_provider_adapters import (
    EnvironmentSecretResolver,
    VercelProviderAdapter,
)


@pytest.fixture
def config():
    return {
        "api_token": "server-only-token",
        "project_id": "prj_12345678",
        "project_name": "odei-studio",
        "repository_id": "12345678",
        "git_ref": "main",
        "commit_sha": "a" * 40,
        "team_id": "team_12345678",
    }


@pytest.mark.asyncio
async def test_vercel_adapter_reconciles_existing_deployment_before_create(config):
    calls = []

    async def handler(request):
        calls.append(request)
        assert request.headers["authorization"] == "Bearer server-only-token"
        return httpx.Response(200, json={"deployments": [{
            "uid": "dpl_existing123",
            "projectId": "prj_12345678",
            "meta": {"odei_idempotency_key": "request-12345678"},
        }]})

    adapter = VercelProviderAdapter(transport=httpx.MockTransport(handler))
    result = await adapter.deploy(config, environment="staging",
                                  idempotency_key="request-12345678")
    assert result == "dpl_existing123"
    assert len(calls) == 1
    assert calls[0].url.path == "/v6/deployments"


@pytest.mark.asyncio
async def test_vercel_adapter_creates_from_immutable_git_commit(config):
    calls = []

    async def handler(request):
        calls.append(request)
        if request.method == "GET":
            return httpx.Response(200, json={"deployments": []})
        body = json.loads(request.content)
        assert body["project"] == "prj_12345678"
        assert body["target"] == "production"
        assert body["gitSource"]["sha"] == "a" * 40
        assert body["meta"]["odei_idempotency_key"] == "request-12345678"
        return httpx.Response(200, json={"uid": "dpl_created123"})

    adapter = VercelProviderAdapter(transport=httpx.MockTransport(handler))
    result = await adapter.deploy(config, environment="production",
                                  idempotency_key="request-12345678")
    assert result == "dpl_created123"
    assert [call.method for call in calls] == ["GET", "POST"]


@pytest.mark.asyncio
async def test_vercel_development_and_staging_use_preview_target(config):
    async def handler(request):
        if request.method == "GET":
            return httpx.Response(200, json={"deployments": []})
        assert json.loads(request.content)["target"] == "preview"
        return httpx.Response(200, json={"uid": "dpl_preview123"})

    adapter = VercelProviderAdapter(transport=httpx.MockTransport(handler))
    for environment in ("development", "staging"):
        result = await adapter.deploy(
            config, environment=environment,
            idempotency_key=f"request-{environment}-1234",
        )
        assert result == "dpl_preview123"


@pytest.mark.asyncio
async def test_vercel_adapter_rejects_unknown_environment(config):
    adapter = VercelProviderAdapter(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json={"deployments": []}))
    )
    with pytest.raises(ValueError, match="environment"):
        await adapter.deploy(config, environment="qa", idempotency_key="request-12345678")


@pytest.mark.asyncio
async def test_vercel_account_probe_returns_redacted_identity_and_projects():
    calls = []

    async def handler(request):
        calls.append(request.url.path)
        if request.url.path == "/v2/user":
            return httpx.Response(200, json={"user": {"id": "user_123", "username": "odei"}})
        return httpx.Response(200, json={"projects": [
            {"id": "prj_12345678", "name": "odei-studio"},
            {"id": "invalid", "name": "../unsafe"},
        ]})

    adapter = VercelProviderAdapter(transport=httpx.MockTransport(handler))
    result = await adapter.inspect_account("server-only-token")
    assert calls == ["/v2/user", "/v9/projects"]
    assert result["account_id"] == "user_123"
    assert result["projects"] == [{"id": "prj_12345678", "name": "odei-studio"}]
    assert result["deployment_permission_verified"] is False
    assert "server-only-token" not in json.dumps(result)


@pytest.mark.asyncio
async def test_vercel_adapter_verifies_ready_state(monkeypatch):
    monkeypatch.setenv("ODEI_VERCEL_TOKEN", "server-only-token")

    async def handler(request):
        assert request.url.path == "/v13/deployments/dpl_created123"
        return httpx.Response(200, json={"state": "READY"})

    adapter = VercelProviderAdapter(transport=httpx.MockTransport(handler))
    assert await adapter.verify("dpl_created123", environment="staging") is True


@pytest.mark.asyncio
async def test_secret_resolver_accepts_only_explicit_vercel_reference(monkeypatch):
    monkeypatch.setenv("ODEI_VERCEL_TOKEN", "server-only-token")
    resolver = EnvironmentSecretResolver()
    assert await resolver.resolve(
        "secret://env/ODEI_VERCEL_TOKEN", environment="staging", provider="vercel",
    ) == "server-only-token"
    with pytest.raises(ValueError):
        await resolver.resolve(
            "secret://env/OTHER_SECRET", environment="staging", provider="vercel",
        )



@pytest.mark.asyncio
async def test_secret_resolver_uses_org_environment_bound_connection_reference():
    from odei_api.services.mac_provider_adapters import EnvironmentSecretResolver

    class ConnectionStore:
        def __init__(self):
            self.calls = []

        async def get_worker_credential(self, connection_id, **scope):
            self.calls.append((connection_id, scope))
            return "connection-scoped-token"

    resolver = EnvironmentSecretResolver()
    resolver.connection_store = ConnectionStore()
    result = await resolver.resolve(
        "secret://mac/provider-connections/org-123/0123456789abcdef0123456789abcdef",
        environment="staging", provider="vercel",
    )
    assert result == "connection-scoped-token"
    assert resolver.connection_store.calls == [(
        "0123456789abcdef0123456789abcdef",
        {"organization_id": "org-123", "environment": "staging", "provider": "vercel"},
    )]


@pytest.mark.asyncio
async def test_secret_resolver_rejects_malformed_connection_reference():
    from odei_api.services.mac_provider_adapters import EnvironmentSecretResolver

    resolver = EnvironmentSecretResolver()
    with pytest.raises(ValueError):
        await resolver.resolve(
            "secret://mac/provider-connections/org-123/not-a-connection-id",
            environment="staging", provider="vercel",
        )



@pytest.mark.asyncio
async def test_vercel_verification_uses_resolved_connection_credential(monkeypatch):
    monkeypatch.delenv("ODEI_VERCEL_TOKEN", raising=False)

    async def handler(request):
        assert request.headers["authorization"] == "Bearer connection-scoped-token"
        assert request.url.path == "/v13/deployments/dpl_created123"
        return httpx.Response(200, json={"state": "READY"})

    adapter = VercelProviderAdapter(transport=httpx.MockTransport(handler))
    assert await adapter.verify_with_config(
        "dpl_created123", environment="staging",
        config={"api_token": "connection-scoped-token"},
    ) is True



@pytest.mark.asyncio
async def test_secret_resolver_marks_permission_only_for_exact_resolved_connection():
    from odei_api.services.mac_provider_adapters import EnvironmentSecretResolver

    class ConnectionStore:
        def __init__(self):
            self.marked = []

        async def get_worker_credential(self, connection_id, **scope):
            assert connection_id == "0123456789abcdef0123456789abcdef"
            assert scope == {
                "organization_id": "org-123", "environment": "staging", "provider": "vercel",
            }
            return "resolved-provider-token"

        async def mark_deployment_permission_verified(self, connection_id, **scope):
            self.marked.append((connection_id, scope))
            return True

    resolver = EnvironmentSecretResolver()
    resolver.connection_store = ConnectionStore()
    reference = "secret://mac/provider-connections/org-123/0123456789abcdef0123456789abcdef"
    token = await resolver.resolve(reference, environment="staging", provider="vercel")
    await resolver.mark_deployment_permission_verified(
        {
            "api_token": token,
            "organization_id": "org-123",
            "provider_connection_id": "0123456789abcdef0123456789abcdef",
        },
        environment="staging", provider="vercel",
    )
    assert resolver.connection_store.marked[0][0] == "0123456789abcdef0123456789abcdef"
