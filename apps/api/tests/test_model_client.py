import json
from types import SimpleNamespace

import pytest

from odei_api import model_client


class FakeOpenAI:
    def __init__(self, *, api_key: str, base_url: str | None = None):
        self.api_key = api_key
        self.base_url = base_url


def settings(catalog: str, *, key: str | None = None, model: str | None = None):
    from pydantic import SecretStr

    return SimpleNamespace(
        nexus_models_json=catalog,
        openai_api_key=SecretStr(key) if key else None,
        openai_model=model,
    )


def test_catalog_lists_only_models_with_configured_server_credentials(monkeypatch):
    catalog = json.dumps([
        {
            "id": "fast",
            "label": "Fast model",
            "provider": "openai-responses-compatible",
            "model": "vendor/fast",
            "api_key_env": "NEXUS_FAST_KEY",
            "base_url": "https://gateway.example/v1",
            "default": True,
        },
        {
            "id": "missing",
            "label": "Not provisioned",
            "provider": "openai",
            "model": "not-configured",
            "api_key_env": "NEXUS_MISSING_KEY",
        },
    ])
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(catalog))
    monkeypatch.setenv("NEXUS_FAST_KEY", "server-secret")
    monkeypatch.delenv("NEXUS_MISSING_KEY", raising=False)

    assert model_client.list_available_models() == [{
        "id": "fast",
        "label": "Fast model",
        "provider": "openai-responses-compatible",
        "model": "vendor/fast",
        "is_default": True,
    }]


def test_selected_model_uses_server_key_and_configured_gateway(monkeypatch):
    catalog = json.dumps([{
        "id": "fast",
        "label": "Fast model",
        "provider": "openai-responses-compatible",
        "model": "vendor/fast",
        "api_key_env": "NEXUS_FAST_KEY",
        "base_url": "https://gateway.example/v1",
        "default": True,
    }])
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(catalog))
    monkeypatch.setenv("NEXUS_FAST_KEY", "server-secret")
    monkeypatch.setattr(model_client, "OpenAI", FakeOpenAI)

    client, model = model_client.get_openai_client("fast")

    assert isinstance(client, FakeOpenAI)
    assert client.api_key == "server-secret"
    assert client.base_url == "https://gateway.example/v1"
    assert model == "vendor/fast"


def test_client_cannot_select_an_unconfigured_model(monkeypatch):
    catalog = json.dumps([{
        "id": "safe",
        "label": "Safe",
        "provider": "openai",
        "model": "safe-model",
        "api_key_env": "NEXUS_SAFE_KEY",
        "default": True,
    }])
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(catalog))
    monkeypatch.setenv("NEXUS_SAFE_KEY", "server-secret")

    with pytest.raises(model_client.ModelConfigurationError, match="not available"):
        model_client.get_openai_client("attacker-controlled")


def test_invalid_catalog_and_unsafe_provider_urls_fail_closed(monkeypatch):
    monkeypatch.setattr(model_client, "get_settings", lambda: settings("{not-json"))
    with pytest.raises(model_client.ModelConfigurationError, match="JSON is invalid"):
        model_client.list_available_models()

    catalog = json.dumps([{
        "id": "unsafe",
        "label": "Unsafe",
        "provider": "openai-responses-compatible",
        "model": "model",
        "api_key_env": "NEXUS_KEY",
        "base_url": "http://remote.example/v1",
        "default": True,
    }])
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(catalog))
    with pytest.raises(model_client.ModelConfigurationError, match="HTTPS"):
        model_client.list_available_models()


def test_catalog_rejects_non_string_provider_values(monkeypatch):
    catalog = json.dumps([{
        "id": "invalid",
        "label": "Invalid provider",
        "provider": ["openai"],
        "model": "model",
        "api_key_env": "NEXUS_KEY",
        "default": True,
    }])
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(catalog))
    with pytest.raises(model_client.ModelConfigurationError, match="entry is invalid"):
        model_client.list_available_models()


def test_legacy_openai_configuration_remains_the_default(monkeypatch):
    monkeypatch.setattr(
        model_client, "get_settings",
        lambda: settings("", key="legacy-secret", model="legacy-model"),
    )
    monkeypatch.setattr(model_client, "OpenAI", FakeOpenAI)

    models = model_client.list_available_models()
    client, model = model_client.get_openai_client()

    assert models == [{
        "id": "default",
        "label": "legacy-model",
        "provider": "openai",
        "model": "legacy-model",
        "is_default": True,
    }]
    assert client.api_key == "legacy-secret"
    assert client.base_url is None
    assert model == "legacy-model"


def test_multiple_routes_require_an_explicit_or_default_model(monkeypatch):
    catalog = json.dumps([
        {"id": "one", "label": "One", "provider": "openai", "model": "one", "api_key_env": "NEXUS_ONE_KEY"},
        {"id": "two", "label": "Two", "provider": "openai", "model": "two", "api_key_env": "NEXUS_TWO_KEY"},
    ])
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(catalog))
    monkeypatch.setenv("NEXUS_ONE_KEY", "one-secret")
    monkeypatch.setenv("NEXUS_TWO_KEY", "two-secret")

    with pytest.raises(model_client.ModelConfigurationError, match="Select a NEXUS model"):
        model_client.get_openai_client()

@pytest.mark.parametrize("base_url", [
    "http://provider.example/v1",
    "https://user:password@provider.example/v1",
    "https://provider.example/v1?token=secret",
    "https://provider.example/v1#fragment",
    "https://provider.example:99999/v1",
    "//provider.example/v1",
    "file:///etc/passwd",
])
def test_compatible_provider_rejects_unsafe_or_ambiguous_base_urls(monkeypatch, base_url):
    catalog = json.dumps([{
        "id": "custom",
        "label": "Custom",
        "provider": "openai-responses-compatible",
        "model": "model",
        "api_key_env": "NEXUS_CUSTOM_KEY",
        "base_url": base_url,
        "default": True,
    }])
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(catalog))
    with pytest.raises(model_client.ModelConfigurationError):
        model_client.list_available_models()


@pytest.mark.parametrize("base_url", [
    "http://localhost:8080/v1",
    "http://127.0.0.1:11434/v1",
    "http://[::1]:8080/v1",
])
def test_compatible_provider_allows_http_only_for_loopback(monkeypatch, base_url):
    catalog = json.dumps([{
        "id": "local",
        "label": "Local model",
        "provider": "openai-responses-compatible",
        "model": "local-model",
        "api_key_env": "NEXUS_LOCAL_KEY",
        "base_url": base_url,
        "default": True,
    }])
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(catalog))
    monkeypatch.setenv("NEXUS_LOCAL_KEY", "local-secret")
    assert model_client.list_available_models()[0]["id"] == "local"
