import json
from types import SimpleNamespace

import pytest

from odei_api import model_client


def settings(catalog: str):
    return SimpleNamespace(nexus_models_json=catalog, openai_api_key=None, openai_model=None)


class FakeMessages:
    def __init__(self):
        self.create_kwargs = None
        self.stream_kwargs = None

    def create(self, **kwargs):
        self.create_kwargs = kwargs
        return SimpleNamespace(content=[
            SimpleNamespace(type="text", text="A safe plan."),
            SimpleNamespace(type="tool_use", text=None),
        ])

    def stream(self, **kwargs):
        self.stream_kwargs = kwargs
        return FakeStreamManager()


class FakeStreamManager:
    def __enter__(self):
        return iter([
            SimpleNamespace(
                type="content_block_delta",
                delta=SimpleNamespace(type="text_delta", text="Hello "),
            ),
            SimpleNamespace(
                type="content_block_delta",
                delta=SimpleNamespace(type="text_delta", text="NEXUS"),
            ),
            SimpleNamespace(type="message_stop"),
        ])

    def __exit__(self, exc_type, exc, traceback):
        return False


class FakeAnthropic:
    def __init__(self, *, api_key: str):
        self.api_key = api_key
        self.messages = FakeMessages()


def anthropic_catalog(**overrides):
    item = {
        "id": "claude",
        "label": "Claude",
        "provider": "anthropic",
        "model": "claude-sonnet-model",
        "api_key_env": "ANTHROPIC_API_KEY",
        "default": True,
    }
    item.update(overrides)
    return json.dumps([item])


def test_anthropic_route_uses_server_secret_and_native_messages_api(monkeypatch):
    fake = FakeAnthropic(api_key="server-secret")
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(anthropic_catalog()))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "server-secret")
    monkeypatch.setattr(model_client, "_create_anthropic_client", lambda api_key: fake)

    client, model = model_client.get_openai_client("claude")
    response = client.responses.create(
        model=model,
        instructions="Follow system rules.",
        input=[
            {"role": "user", "content": "Create a plan."},
            {"role": "assistant", "content": "I will inspect the request."},
            {"role": "user", "content": "Continue."},
        ],
        max_output_tokens=512,
        store=False,
    )

    assert model == "claude-sonnet-model"
    assert response.output_text == "A safe plan."
    assert fake.api_key == "server-secret"
    assert fake.messages.create_kwargs == {
        "model": "claude-sonnet-model",
        "max_tokens": 512,
        "messages": [
            {"role": "user", "content": "Create a plan."},
            {"role": "assistant", "content": "I will inspect the request."},
            {"role": "user", "content": "Continue."},
        ],
        "system": "Follow system rules.",
    }


def test_anthropic_stream_maps_text_deltas_and_completion(monkeypatch):
    fake = FakeAnthropic(api_key="server-secret")
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(anthropic_catalog()))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "server-secret")
    monkeypatch.setattr(model_client, "_create_anthropic_client", lambda api_key: fake)
    client, model = model_client.get_openai_client("claude")

    with client.responses.stream(
        model=model,
        instructions="Answer safely.",
        input=[{"role": "user", "content": "Hello"}],
        max_output_tokens=128,
        store=False,
    ) as stream:
        events = list(stream)

    assert [event.type for event in events] == [
        "response.output_text.delta",
        "response.output_text.delta",
        "response.completed",
    ]
    assert "".join(event.delta for event in events if hasattr(event, "delta")) == "Hello NEXUS"


def test_anthropic_requires_its_own_server_side_credential(monkeypatch):
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(anthropic_catalog()))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    assert model_client.list_available_models() == []


def test_anthropic_rejects_custom_base_url_and_persisted_requests(monkeypatch):
    monkeypatch.setattr(
        model_client, "get_settings",
        lambda: settings(anthropic_catalog(base_url="https://untrusted.example")),
    )
    monkeypatch.setenv("ANTHROPIC_API_KEY", "server-secret")
    with pytest.raises(model_client.ModelConfigurationError, match="custom base_url"):
        model_client.list_available_models()

    fake = FakeAnthropic(api_key="server-secret")
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(anthropic_catalog()))
    monkeypatch.setattr(model_client, "_create_anthropic_client", lambda api_key: fake)
    client, model = model_client.get_openai_client("claude")
    with pytest.raises(model_client.ModelConfigurationError, match="must not be stored"):
        client.responses.create(
            model=model, input="Do not persist this", max_output_tokens=64, store=True,
        )

@pytest.mark.parametrize("token_limit", [True, False, 0, -1, 32_001, 1.5, "128"])
def test_anthropic_rejects_non_integer_or_out_of_range_output_limits(monkeypatch, token_limit):
    fake = FakeAnthropic(api_key="server-secret")
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(anthropic_catalog()))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "server-secret")
    monkeypatch.setattr(model_client, "_create_anthropic_client", lambda api_key: fake)
    client, model = model_client.get_openai_client("claude")

    with pytest.raises(model_client.ModelConfigurationError, match="output token limit"):
        client.responses.create(
            model=model,
            input="A bounded request.",
            max_output_tokens=token_limit,
            store=False,
        )

    assert fake.messages.create_kwargs is None


def test_anthropic_route_is_always_classified_as_cloud_consent_required(monkeypatch):
    fake = FakeAnthropic(api_key="server-secret")
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(anthropic_catalog()))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "server-secret")
    monkeypatch.setattr(model_client, "_create_anthropic_client", lambda api_key: fake)

    assert model_client.model_route_requires_cloud_consent("claude") is True
    listed = model_client.list_available_models()
    assert listed == [{
        "id": "claude",
        "label": "Claude",
        "provider": "anthropic",
        "model": "claude-sonnet-model",
        "is_default": True,
        "requires_cloud_consent": True,
    }]
