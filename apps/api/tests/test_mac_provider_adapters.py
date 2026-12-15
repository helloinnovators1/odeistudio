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
