"""Server-side NEXUS model catalog and OpenAI-compatible provider routing.

Only public model metadata is returned to browsers. Provider credentials are
resolved from server environment variables and are never serialized.
"""
from __future__ import annotations

import json
import os
import re
from collections.abc import Iterator
from dataclasses import dataclass
from types import SimpleNamespace, TracebackType
from typing import Any
from urllib.parse import urlsplit

from openai import OpenAI
from typing_extensions import Self

from odei_api.config import get_settings


class ModelConfigurationError(RuntimeError):
    """Raised when no configured NEXUS model can serve a request."""


@dataclass(frozen=True)
class ModelRoute:
    id: str
    label: str
    provider: str
    model: str
    api_key: str
    base_url: str | None
    is_default: bool


_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
_ENV_NAME = re.compile(r"^[A-Z][A-Z0-9_]{0,127}$")
_ALLOWED_KEYS = {"id", "label", "provider", "model", "api_key_env", "base_url", "default"}
_COMPATIBLE_PROVIDERS = {
    "openai-responses-compatible", "custom", "deepseek", "groq", "together",
    "fireworks", "mistral", "gemini", "azure-openai", "vllm", "lm-studio",
    "llama-cpp", "litellm",
}


def _secret_for(env_name: str) -> str:
    settings = get_settings()
    if env_name == "OPENAI_API_KEY" and settings.openai_api_key is not None:
        return settings.openai_api_key.get_secret_value()
    return os.environ.get(env_name, "").strip()


def _validate_base_url(value: object) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 2_048:
        raise ModelConfigurationError("A valid HTTPS base_url is required for compatible providers")
    try:
        parsed = urlsplit(value.strip())
        hostname = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise ModelConfigurationError("A provider base_url is invalid") from exc
    loopback = hostname in {"localhost", "127.0.0.1", "::1"}
    if (
        parsed.scheme not in ({"https", "http"} if loopback else {"https"})
        or not parsed.netloc or not hostname
        or parsed.username or parsed.password or parsed.query or parsed.fragment
        or (port is not None and not 1 <= port <= 65_535)
    ):
        raise ModelConfigurationError("Provider base_url must be HTTPS (HTTP only on loopback)")
    return value.strip().rstrip("/")


def _configured_routes() -> list[ModelRoute]:
    settings = get_settings()
    raw = settings.nexus_models_json.strip()
    definitions: list[dict] = []
    if raw:
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ModelConfigurationError("NEXUS model catalog JSON is invalid") from exc
        if not isinstance(parsed, list) or not 1 <= len(parsed) <= 32:
            raise ModelConfigurationError("NEXUS model catalog must contain 1 to 32 entries")
        definitions = parsed
    else:
        if settings.openai_api_key is None or not settings.openai_api_key.get_secret_value():
            return []
        if not settings.openai_model or not settings.openai_model.strip():
            return []
        definitions = [{
            "id": "default",
            "label": settings.openai_model.strip(),
            "provider": "openai",
            "model": settings.openai_model.strip(),
            "api_key_env": "OPENAI_API_KEY",
            "default": True,
        }]

    routes: list[ModelRoute] = []
    seen: set[str] = set()
    defaults = 0
    for item in definitions:
        if not isinstance(item, dict) or set(item) - _ALLOWED_KEYS:
            raise ModelConfigurationError("A NEXUS model catalog entry contains unsupported fields")
        model_id, label, provider, model_name = (
            item.get("id"), item.get("label"), item.get("provider"), item.get("model")
        )
        if (
            not isinstance(model_id, str) or not _ID.fullmatch(model_id)
            or model_id in seen
            or not isinstance(label, str) or not label.strip() or len(label) > 80
            or not isinstance(provider, str)
            or provider not in ({"openai", "anthropic"} | _COMPATIBLE_PROVIDERS)
            or not isinstance(model_name, str) or not model_name.strip() or len(model_name) > 128
        ):
            raise ModelConfigurationError("A NEXUS model catalog entry is invalid")
        seen.add(model_id)
        default_key = "ANTHROPIC_API_KEY" if provider == "anthropic" else "OPENAI_API_KEY"
        key_env = item.get("api_key_env", default_key)
        if not isinstance(key_env, str) or not _ENV_NAME.fullmatch(key_env):
            raise ModelConfigurationError("A NEXUS model api_key_env is invalid")
        base_url = item.get("base_url")
        if provider in _COMPATIBLE_PROVIDERS:
            base_url = _validate_base_url(base_url)
        elif base_url is not None:
            raise ModelConfigurationError("Only compatible providers may specify a custom base_url")
        is_default = item.get("default", False)
        if not isinstance(is_default, bool):
            raise ModelConfigurationError("A NEXUS model default flag must be boolean")
        defaults += int(is_default)
        if defaults > 1:
            raise ModelConfigurationError("Only one NEXUS model may be marked as the default")
        api_key = _secret_for(key_env)
        if api_key:
            routes.append(ModelRoute(
                id=model_id, label=label.strip(), provider=provider,
                model=model_name.strip(), api_key=api_key,
                base_url=base_url, is_default=is_default,
            ))
    return routes


def list_available_models() -> list[dict[str, str | bool]]:
    """Return safe model metadata for an authenticated model picker."""
    routes = _configured_routes()
    if routes and not any(item.is_default for item in routes) and len(routes) == 1:
        routes[0] = ModelRoute(**{**routes[0].__dict__, "is_default": True})
    return [{
        "id": item.id,
        "label": item.label,
        "provider": item.provider,
        "model": item.model,
        "is_default": item.is_default,
        "requires_cloud_consent": (
            item.provider == "openai"
            or urlsplit(item.base_url or "").hostname
            not in {"localhost", "127.0.0.1", "::1"}
        ),
    } for item in routes]


def _create_anthropic_client(api_key: str) -> Any:
    """Import the optional SDK only when an Anthropic route is actually selected."""
    try:
        from anthropic import Anthropic
    except ImportError as exc:
        raise ModelConfigurationError(
            "The Anthropic SDK is not installed in this API environment"
        ) from exc
    return Anthropic(api_key=api_key)


def _anthropic_messages(
    instructions: str,
    input_value: str | list[Any],
) -> tuple[str, list[dict[str, Any]]]:
    system_parts = [instructions] if instructions else []
    messages: list[dict[str, Any]] = []

    def field(item: Any, name: str, default: Any = None) -> Any:
        return item.get(name, default) if isinstance(item, dict) else getattr(item, name, default)

    def append_message(role: str, content: Any) -> None:
        if messages and messages[-1]["role"] == role:
            previous = messages[-1]["content"]
            previous_blocks = previous if isinstance(previous, list) else [{"type": "text", "text": previous}]
            next_blocks = content if isinstance(content, list) else [{"type": "text", "text": content}]
            previous_blocks.extend(next_blocks)
            messages[-1]["content"] = previous_blocks
        else:
            messages.append({"role": role, "content": content})

    if isinstance(input_value, str):
        append_message("user", input_value)
    elif isinstance(input_value, list):
        for item in input_value:
            if not isinstance(item, dict) and not hasattr(item, "type"):
                raise ModelConfigurationError("The model input contains an invalid message")
            item_type = field(item, "type")
            if item_type == "function_call":
                call_id, name, raw_arguments = (
                    field(item, "call_id"), field(item, "name"), field(item, "arguments", "{}"),
                )
                if (
                    not isinstance(call_id, str) or not call_id or len(call_id) > 128
                    or not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name)
                    or not isinstance(raw_arguments, str) or len(raw_arguments) > 16_384
                ):
                    raise ModelConfigurationError("The model input contains an invalid tool call")
                try:
                    arguments = json.loads(raw_arguments)
                except json.JSONDecodeError as exc:
                    raise ModelConfigurationError("The model input contains invalid tool arguments") from exc
                if not isinstance(arguments, dict):
                    raise ModelConfigurationError("Tool arguments must be a JSON object")
                append_message("assistant", [{
                    "type": "tool_use", "id": call_id, "name": name, "input": arguments,
                }])
                continue
            if item_type == "function_call_output":
                call_id, output = field(item, "call_id"), field(item, "output")
                if not isinstance(call_id, str) or not call_id or len(call_id) > 128:
                    raise ModelConfigurationError("The model input contains an invalid tool result ID")
                if not isinstance(output, str) or len(output) > 100_000:
                    raise ModelConfigurationError("The model input contains an invalid tool result")
                append_message("user", [{
                    "type": "tool_result", "tool_use_id": call_id, "content": output,
                }])
                continue
            if item_type == "output_text":
                text = field(item, "text")
                if not isinstance(text, str):
                    raise ModelConfigurationError("The model input contains invalid assistant text")
                append_message("assistant", text)
                continue
            role, content = field(item, "role"), field(item, "content")
            if role == "system":
                if isinstance(content, str) and content:
                    system_parts.append(content)
                continue
            if role not in {"user", "assistant"} or not isinstance(content, str):
                raise ModelConfigurationError("The model input contains an unsupported message")
            append_message(role, content)
    else:
        raise ModelConfigurationError("The model input has an unsupported format")
    if not messages or not any(message["role"] == "user" for message in messages):
        raise ModelConfigurationError("The model input contains no user or tool-result messages")
    return "\n\n".join(system_parts), messages


def _anthropic_tools(tools: Any) -> list[dict[str, Any]]:
    if tools is None:
        return []
    if not isinstance(tools, list) or len(tools) > 64:
        raise ModelConfigurationError("The model tool list is invalid")
    converted: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    for tool in tools:
        if not isinstance(tool, dict) or tool.get("type") != "function":
            raise ModelConfigurationError("Anthropic routes accept only governed function tools")
        name, description, parameters = (
            tool.get("name"), tool.get("description", ""), tool.get("parameters"),
        )
        if (
            not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name)
            or name in seen_names
            or not isinstance(description, str) or len(description) > 4_000
            or not isinstance(parameters, dict) or parameters.get("type") != "object"
        ):
            raise ModelConfigurationError("The model tool schema is invalid")
        seen_names.add(name)
        converted.append({
            "name": name,
            "description": description,
            "input_schema": parameters,
        })
    return converted


def _anthropic_tool_choice(value: Any, tools: list[dict[str, Any]]) -> dict[str, str] | None:
    if not tools or value is None or value == "none":
        return None
    if isinstance(value, str) and value in {"auto", "required"}:
        return {"type": "auto" if value == "auto" else "any"}
    if isinstance(value, dict) and value.get("type") == "function":
        name = value.get("name")
        if isinstance(name, str) and any(tool["name"] == name for tool in tools):
            return {"type": "tool", "name": name}
    raise ModelConfigurationError("The model tool choice is invalid")




class _AnthropicStream:
    """Translate Anthropic streaming events into the Responses event contract."""

    def __init__(self, client: Any, **kwargs: Any):
        self._manager = client.messages.stream(**kwargs)
        self._stream: Any = None

    def __enter__(self) -> Self:
        self._stream = self._manager.__enter__()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None:
        return self._manager.__exit__(exc_type, exc, traceback)

    def __iter__(self) -> Iterator[Any]:
        for event in self._stream:
            event_type = getattr(event, "type", None)
            if event_type == "content_block_delta":
                delta = getattr(event, "delta", None)
                if getattr(delta, "type", None) == "text_delta":
                    yield SimpleNamespace(
                        type="response.output_text.delta",
                        delta=getattr(delta, "text", ""),
                    )
            elif event_type == "message_stop":
                yield SimpleNamespace(type="response.completed")


class _AnthropicResponses:
    """Small Responses-API compatibility layer for the NEXUS planning/chat contracts."""

    def __init__(self, client: Any):
        self._client = client

    @staticmethod
    def _request(
        *,
        model: str,
        instructions: str = "",
        input: str | list[Any],
        max_output_tokens: int = 4_096,
        store: bool = False,
        timeout: float | None = None,
        tools: Any = None,
        tool_choice: Any = None,
    ) -> dict[str, Any]:
        if store is not False:
            raise ModelConfigurationError("NEXUS provider requests must not be stored")
        if (
            isinstance(max_output_tokens, bool)
            or not isinstance(max_output_tokens, int)
            or not 1 <= max_output_tokens <= 32_000
        ):
            raise ModelConfigurationError("The model output token limit is invalid")
        if timeout is not None and (
            isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0
        ):
            raise ModelConfigurationError("The model request timeout is invalid")
        system, messages = _anthropic_messages(instructions, input)
        request: dict[str, Any] = {
            "model": model,
            "max_tokens": max_output_tokens,
            "messages": messages,
        }
        if system:
            request["system"] = system
        if timeout is not None:
            request["timeout"] = timeout
        anthropic_tools = [] if tool_choice == "none" else _anthropic_tools(tools)
        if anthropic_tools:
            request["tools"] = anthropic_tools
            choice = _anthropic_tool_choice(tool_choice, anthropic_tools)
            if choice is not None:
                request["tool_choice"] = choice
        elif tool_choice is not None and tool_choice != "none":
            raise ModelConfigurationError("Tool choice was supplied without function tools")
        return request

    def create(self, **kwargs: Any) -> Any:
        response = self._client.messages.create(**self._request(**kwargs))
        text_parts: list[str] = []
        output_items: list[Any] = []
        for block in getattr(response, "content", []):
            block_type = getattr(block, "type", None)
            if block_type == "text":
                block_text = getattr(block, "text", None)
                if isinstance(block_text, str):
                    text_parts.append(block_text)
                    output_items.append(SimpleNamespace(type="output_text", text=block_text))
            elif block_type == "tool_use":
                call_id = getattr(block, "id", None)
                name = getattr(block, "name", None)
                arguments = getattr(block, "input", None)
                if (
                    not isinstance(call_id, str) or not call_id
                    or not isinstance(name, str)
                    or not isinstance(arguments, dict)
                ):
                    raise ModelConfigurationError("Anthropic returned an invalid tool-use block")
                output_items.append(SimpleNamespace(
                    type="function_call", call_id=call_id, name=name,
                    arguments=json.dumps(arguments, separators=(",", ":"), ensure_ascii=False),
                ))
        return SimpleNamespace(output_text="\n".join(text_parts), output=output_items)

    def stream(self, **kwargs: Any) -> _AnthropicStream:
        return _AnthropicStream(
            self._client,
            **self._request(**kwargs),
        )


class _AnthropicResponsesClient:
    def __init__(self, client: Any):
        self.responses = _AnthropicResponses(client)





def get_openai_client(model_id: str | None = None) -> tuple[Any, str]:
    """Resolve a server-configured provider without accepting client-supplied URLs or keys.

    The historical function name remains for existing callers. Its return contract
    supports the Responses-compatible adapter used by NEXUS model routes.
    """
    routes = _configured_routes()
    if not routes:
        raise ModelConfigurationError("No NEXUS model provider is configured")
    if model_id is not None:
        if not isinstance(model_id, str) or not _ID.fullmatch(model_id):
            raise ModelConfigurationError("The requested NEXUS model is invalid")
        selected = next((item for item in routes if item.id == model_id), None)
        if selected is None:
            raise ModelConfigurationError("The requested NEXUS model is not available")
    else:
        selected = next((item for item in routes if item.is_default), None)
        if selected is None and len(routes) == 1:
            selected = routes[0]
        if selected is None:
            raise ModelConfigurationError("Select a NEXUS model before sending a request")
    if selected.provider == "anthropic":
        return _AnthropicResponsesClient(_create_anthropic_client(selected.api_key)), selected.model
    client = OpenAI(
        api_key=selected.api_key,
        **({"base_url": selected.base_url} if selected.base_url else {}),
    )
    return client, selected.model



def model_route_requires_cloud_consent(model_id: str) -> bool:
    """Return whether a selected server-configured route sends data off loopback."""
    routes = _configured_routes()
    if not isinstance(model_id, str) or not _ID.fullmatch(model_id):
        raise ModelConfigurationError("The requested NEXUS model is invalid")
    selected = next((item for item in routes if item.id == model_id), None)
    if selected is None:
        raise ModelConfigurationError("The requested NEXUS model is not available")
    if selected.provider == "openai":
        return True
    from urllib.parse import urlsplit

    parsed = urlsplit(selected.base_url or "")
    return parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
