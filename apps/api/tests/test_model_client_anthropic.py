import json
from types import SimpleNamespace

import pytest

from odei_api import model_client
from odei_api.services.agent_runtime import run_nexus_agent
from odei_api.services.governed_tool_registry import GovernedToolRegistry, ToolDefinition


def settings(catalog: str):
    return SimpleNamespace(nexus_models_json=catalog, openai_api_key=None, openai_model=None)


class FakeMessages:
    def __init__(self):
        self.create_kwargs = None
        self.stream_kwargs = None
        self.response_content = [SimpleNamespace(type="text", text="A safe plan.")]
        self.responses = []
        self.create_calls = []

    def create(self, **kwargs):
        self.create_kwargs = kwargs
        self.create_calls.append(kwargs)
        content = self.responses.pop(0) if self.responses else self.response_content
        return SimpleNamespace(content=content)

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


def test_anthropic_maps_governed_function_tools_and_tool_calls(monkeypatch):
    fake = FakeAnthropic(api_key="server-secret")
    fake.messages.response_content = [
        SimpleNamespace(type="text", text="I will inspect the file."),
        SimpleNamespace(
            type="tool_use", id="call-1", name="read_file",
            input={"path": "README.md"},
        ),
    ]
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(anthropic_catalog()))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "server-secret")
    monkeypatch.setattr(model_client, "_create_anthropic_client", lambda api_key: fake)
    client, model = model_client.get_openai_client("claude")
    tools = [{
        "type": "function", "name": "read_file", "description": "Read a pinned file.",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
            "additionalProperties": False,
        },
    }]

    response = client.responses.create(
        model=model, instructions="Use governed tools only.",
        input=[{"role": "user", "content": "Inspect README."}],
        tools=tools, tool_choice="auto", timeout=12.5,
        max_output_tokens=512, store=False,
    )

    assert response.output_text == "I will inspect the file."
    assert [item.type for item in response.output] == ["output_text", "function_call"]
    assert response.output[1].call_id == "call-1"
    assert response.output[1].name == "read_file"
    assert json.loads(response.output[1].arguments) == {"path": "README.md"}
    assert fake.messages.create_kwargs["timeout"] == 12.5
    assert fake.messages.create_kwargs["tools"] == [{
        "name": "read_file", "description": "Read a pinned file.",
        "input_schema": tools[0]["parameters"],
    }]
    assert fake.messages.create_kwargs["tool_choice"] == {"type": "auto"}


def test_anthropic_replays_function_call_and_tool_result_history(monkeypatch):
    fake = FakeAnthropic(api_key="server-secret")
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(anthropic_catalog()))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "server-secret")
    monkeypatch.setattr(model_client, "_create_anthropic_client", lambda api_key: fake)
    client, model = model_client.get_openai_client("claude")

    client.responses.create(
        model=model,
        input=[
            {"role": "user", "content": "Read README."},
            SimpleNamespace(
                type="function_call", call_id="call-2", name="read_file",
                arguments='{"path":"README.md"}',
            ),
            {
                "type": "function_call_output", "call_id": "call-2",
                "output": json.dumps({"content": "# ODEI Studio"}, separators=(",", ":")),
            },
        ],
        tools=[{
            "type": "function", "name": "read_file", "description": "Read a pinned file.",
            "parameters": {"type": "object", "properties": {"path": {"type": "string"}}},
        }],
        tool_choice="auto", max_output_tokens=512, store=False,
    )

    assert fake.messages.create_kwargs["messages"] == [
        {"role": "user", "content": "Read README."},
        {"role": "assistant", "content": [{
            "type": "tool_use", "id": "call-2", "name": "read_file",
            "input": {"path": "README.md"},
        }]},
        {"role": "user", "content": [{
            "type": "tool_result", "tool_use_id": "call-2",
            "content": '{"content":"# ODEI Studio"}',
        }]},
    ]


@pytest.mark.parametrize("tool_choice,expected", [
    ("required", {"type": "any"}),
    ({"type": "function", "name": "read_file"}, {"type": "tool", "name": "read_file"}),
])
def test_anthropic_maps_required_and_named_tool_choice(monkeypatch, tool_choice, expected):
    fake = FakeAnthropic(api_key="server-secret")
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(anthropic_catalog()))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "server-secret")
    monkeypatch.setattr(model_client, "_create_anthropic_client", lambda api_key: fake)
    client, model = model_client.get_openai_client("claude")

    client.responses.create(
        model=model, input="Call the tool.",
        tools=[{
            "type": "function", "name": "read_file", "description": "Read.",
            "parameters": {"type": "object", "properties": {}},
        }],
        tool_choice=tool_choice, max_output_tokens=128, store=False,
    )

    assert fake.messages.create_kwargs["tool_choice"] == expected


def test_anthropic_tool_calls_complete_a_governed_agent_runtime_round_trip(monkeypatch):
    fake = FakeAnthropic(api_key="server-secret")
    fake.messages.responses = [
        [SimpleNamespace(
            type="tool_use", id="call-agent-1", name="read_file",
            input={"path": "README.md"},
        )],
        [SimpleNamespace(type="text", text="The README describes ODEI Studio.")],
    ]
    monkeypatch.setattr(model_client, "get_settings", lambda: settings(anthropic_catalog()))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "server-secret")
    monkeypatch.setattr(model_client, "_create_anthropic_client", lambda api_key: fake)
    client, model = model_client.get_openai_client("claude")

    audit_events = []
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example.test/",
        actor_subject="owner-1", audit_sink=audit_events.append,
        capability_ceiling=frozenset({"workspace.inspect", "workspace.read"}),
    )
    registry.register(ToolDefinition(
        name="read_file", capability="workspace.read",
        schema={
            "type": "object", "properties": {"path": {"type": "string"}},
            "required": ["path"], "additionalProperties": False,
        },
        handler=lambda arguments: {
            "content": "# ODEI Studio" if arguments == {"path": "README.md"} else "",
        },
        approval_required=False,
        description="Read a pinned file.",
    ))

    class WorkspaceTools:
        def schemas(self):
            return []

        def execute(self, name, arguments):
            raise AssertionError("governed registry must handle the tool call")

    result = run_nexus_agent(
        client, model=model, task="Read the README and summarize it.",
        workspace_tools=WorkspaceTools(), governed_registry=registry,
        workspace_context_is_local=True, mode="agent", timeout_seconds=20,
    )

    assert result.answer == "The README describes ODEI Studio."
    assert result.tool_calls == 1
    assert result.tool_names == ("read_file",)
    assert [event["event"] for event in audit_events] == [
        "nexus.tool.started", "nexus.tool.completed",
    ]
    assert len(fake.messages.create_calls) == 2
    replayed = fake.messages.create_calls[1]["messages"]
    assert replayed[-2]["role"] == "assistant"
    assert replayed[-2]["content"][0]["type"] == "tool_use"
    assert replayed[-1]["role"] == "user"
    assert replayed[-1]["content"][0]["type"] == "tool_result"
