"""Deployment-allowlisted MCP Streamable HTTP client for read-only NEXUS tools.

Only server-owned HTTPS endpoints and tool names are exposed to the model. MCP
servers are treated as untrusted: schemas are narrowed to a strict primitive
subset, redirects are disabled, responses are bounded, and tool output is
redacted before it enters the agent context. Network egress must additionally
be restricted by the deployment firewall/proxy.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import math
import os
import re
import threading
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

import httpx

from odei_api.services.secret_redaction import redact_secrets

_MAX_SERVERS = 20
_MAX_TOOLS_PER_SERVER = 64
_MAX_RESPONSE_BYTES = 1_048_576
_MAX_TOOL_OUTPUT_CHARS = 16_000
_SERVER_ID = re.compile(r"^[a-z][a-z0-9_]{0,15}$")
_TOOL_NAME = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
_ENV_NAME = re.compile(r"^[A-Z][A-Z0-9_]{0,127}$")
_ALLOWED_PROPERTY_TYPES = {"string", "integer", "number", "boolean"}


class McpGatewayError(RuntimeError):
    """An MCP server, tool schema, or response failed closed validation."""


@dataclass(frozen=True)
class McpServerConfig:
    server_id: str
    endpoint: str
    allowed_tools: tuple[str, ...]
    bearer_token_env: str | None = None

    @classmethod
    def parse(cls, value: Any) -> McpServerConfig:
        if not isinstance(value, dict) or set(value) - {
            "id", "endpoint", "allowed_tools", "bearer_token_env"
        }:
            raise ValueError("MCP server configuration contains unsupported fields")
        server_id = value.get("id")
        endpoint = value.get("endpoint")
        allowed = value.get("allowed_tools")
        token_env = value.get("bearer_token_env")
        if not isinstance(server_id, str) or not _SERVER_ID.fullmatch(server_id):
            raise ValueError("MCP server id is invalid")
        if not isinstance(endpoint, str) or len(endpoint) > 2048:
            raise ValueError("MCP endpoint is invalid")
        parsed = urlsplit(endpoint)
        if (
            parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment or parsed.port not in {None, 443}
        ):
            raise ValueError("MCP endpoint must be a public HTTPS URL without credentials, query or fragment")
        try:
            address = ipaddress.ip_address(parsed.hostname)
            normalized_hostname = parsed.hostname.lower()
        except ValueError:
            try:
                # DNS treats a trailing root dot as equivalent to the same
                # hostname without it. IDNA normalization also canonicalizes
                # Unicode dot variants before local-name checks.
                normalized_hostname = (
                    parsed.hostname.rstrip(".").encode("idna").decode("ascii").lower()
                )
            except UnicodeError as exc:
                raise ValueError("MCP endpoint hostname is invalid") from exc
            if (
                not normalized_hostname
                or normalized_hostname in {"localhost", "localhost.localdomain"}
                or normalized_hostname.endswith((".localhost", ".local", ".internal"))
            ):
                raise ValueError("MCP endpoint must use a public hostname")
            address = None
        if address is not None and (
            address.is_private or address.is_loopback or address.is_link_local
            or address.is_multicast or address.is_reserved or address.is_unspecified
        ):
            raise ValueError("MCP endpoint cannot target a non-public IP address")
        if not isinstance(allowed, list) or not 1 <= len(allowed) <= _MAX_TOOLS_PER_SERVER:
            raise ValueError("MCP allowed_tools must contain 1 to 64 tool names")
        if (
            any(not isinstance(name, str) or not _TOOL_NAME.fullmatch(name) for name in allowed)
            or len(set(allowed)) != len(allowed)
        ):
            raise ValueError("MCP allowed tool names are invalid or duplicated")
        if token_env is not None and (
            not isinstance(token_env, str) or not _ENV_NAME.fullmatch(token_env)
        ):
            raise ValueError("MCP bearer token environment variable name is invalid")
        return cls(server_id, endpoint, tuple(allowed), token_env)


def load_mcp_servers(raw: str) -> tuple[McpServerConfig, ...]:
    """Parse a bounded deployment-owned MCP allowlist; never accept client URLs."""
    if not isinstance(raw, str) or not raw.strip():
        return ()
    if len(raw) > 65_536:
        raise ValueError("NEXUS_MCP_SERVERS_JSON exceeds the configuration limit")
    try:
        values = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("NEXUS_MCP_SERVERS_JSON must be valid JSON") from exc
    if not isinstance(values, list) or not 1 <= len(values) <= _MAX_SERVERS:
        raise ValueError("NEXUS_MCP_SERVERS_JSON must contain 1 to 20 servers")
    servers = tuple(McpServerConfig.parse(item) for item in values)
    if len({item.server_id for item in servers}) != len(servers):
        raise ValueError("MCP server ids must be unique")
    return servers


def _enum_value_matches_type(value: Any, expected_type: str) -> bool:
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected_type == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, bool)


def _strict_tool_schema(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict) or value.get("type") != "object":
        raise McpGatewayError("MCP tool input schema must be an object")
    properties = value.get("properties", {})
    required = value.get("required", [])
    if (
        not isinstance(properties, dict) or not isinstance(required, list)
        or any(not isinstance(name, str) for name in required)
        or len(set(required)) != len(required) or set(required) - set(properties)
        or len(properties) > 32
    ):
        raise McpGatewayError("MCP tool input schema is invalid")
    narrowed: dict[str, Any] = {}
    for name, spec in properties.items():
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", name):
            raise McpGatewayError("MCP tool argument name is invalid")
        if not isinstance(spec, dict) or spec.get("type") not in _ALLOWED_PROPERTY_TYPES:
            raise McpGatewayError("MCP tool arguments must use supported primitive types")
        item = {"type": spec["type"]}
        for key in ("minLength", "maxLength", "minimum", "maximum", "enum"):
            if key in spec:
                candidate = spec[key]
                if key == "enum" and (
                    not isinstance(candidate, list) or len(candidate) > 32
                    or any(
                        not isinstance(x, (str, int, float, bool))
                        or (isinstance(x, float) and not math.isfinite(x))
                        for x in candidate
                    )
                ):
                    raise McpGatewayError("MCP tool enum is invalid")
                if key != "enum" and (
                    isinstance(candidate, bool) or not isinstance(candidate, (int, float))
                    or candidate < 0 or (isinstance(candidate, float) and not math.isfinite(candidate))
                ):
                    raise McpGatewayError("MCP tool argument bound is invalid")
                if key == "enum" and any(
                    not _enum_value_matches_type(enum_value, spec["type"])
                    for enum_value in candidate
                ):
                    raise McpGatewayError("MCP tool enum values do not match the property type")
                item[key] = candidate
        if item["type"] == "string":
            item["maxLength"] = min(item.get("maxLength", 2048), 2048)
        if item["type"] in {"integer", "number"}:
            item["maximum"] = min(item.get("maximum", 1_000_000), 1_000_000)
            item["minimum"] = max(item.get("minimum", -1_000_000), -1_000_000)
        narrowed[name] = item
    return {"type": "object", "properties": narrowed, "required": list(required), "additionalProperties": False}


def _validate_mcp_arguments(schema: dict[str, Any], arguments: Any) -> None:
    """Validate tool arguments against the exact narrowed schema exposed to NEXUS."""
    if not isinstance(arguments, dict):
        raise McpGatewayError("MCP tool arguments must be an object")
    properties = schema["properties"]
    required = schema["required"]
    if set(arguments) - set(properties):
        raise McpGatewayError("MCP tool arguments contain unsupported fields")
    if set(required) - set(arguments):
        raise McpGatewayError("MCP tool arguments are missing required fields")

    for name, value in arguments.items():
        specification = properties[name]
        expected = specification["type"]
        valid = (
            (expected == "string" and isinstance(value, str))
            or (expected == "integer" and isinstance(value, int) and not isinstance(value, bool))
            or (expected == "number" and isinstance(value, (int, float)) and not isinstance(value, bool)
                and (not isinstance(value, float) or math.isfinite(value)))
            or (expected == "boolean" and isinstance(value, bool))
        )
        if not valid:
            raise McpGatewayError("MCP tool argument has an invalid type or non-finite value")
        if expected == "string" and (
            len(value) < specification.get("minLength", 0)
            or len(value) > specification.get("maxLength", 2048)
        ):
            raise McpGatewayError("MCP tool string argument is outside its allowed length")
        if expected in {"integer", "number"}:
            if "minimum" in specification and value < specification["minimum"]:
                raise McpGatewayError("MCP tool numeric argument is below its allowed minimum")
            if "maximum" in specification and value > specification["maximum"]:
                raise McpGatewayError("MCP tool numeric argument exceeds its allowed maximum")
        if "enum" in specification and value not in specification["enum"]:
            raise McpGatewayError("MCP tool argument is not an allowed enum value")


def _bounded_json_argument_size(value: Any) -> int:
    """Reject non-JSON values, cycles and pathological nesting before serialization."""
    stack = [(value, 0, False)]
    active: set[int] = set()
    nodes = 0
    while stack:
        current, depth, leaving = stack.pop()
        if leaving:
            active.remove(id(current))
            continue
        nodes += 1
        if nodes > 10_000 or depth > 64:
            raise McpGatewayError("MCP tool arguments exceed structural limits")
        if isinstance(current, (dict, list)):
            identity = id(current)
            if identity in active:
                raise McpGatewayError("MCP tool arguments contain a reference cycle")
            if isinstance(current, dict):
                if any(not isinstance(key, str) for key in current):
                    raise McpGatewayError("MCP tool argument object keys must be strings")
                children = current.values()
            else:
                children = current
            active.add(identity)
            stack.append((current, depth, True))
            stack.extend((item, depth + 1, False) for item in children)
        elif (
            current is None
            or isinstance(current, (str, bool, int))
            or (isinstance(current, float) and math.isfinite(current))
        ):
            continue
        else:
            raise McpGatewayError("MCP tool arguments contain a non-JSON value")
    try:
        encoded = json.dumps(
            value, allow_nan=False, ensure_ascii=False, separators=(",", ":")
        ).encode("utf-8", errors="strict")
    except (TypeError, ValueError, UnicodeEncodeError, RecursionError) as exc:
        raise McpGatewayError("MCP tool arguments are not valid bounded JSON") from exc
    if len(encoded) > 16_384:
        raise McpGatewayError("MCP tool arguments exceed the size limit")
    return len(encoded)


class McpGateway:
    """Bounded MCP JSON-RPC client; only configured read-only tools are exposed."""

    def __init__(
        self, servers: tuple[McpServerConfig, ...], *,
        client: httpx.Client | None = None,
        egress_proxy: str | None = None,
    ) -> None:
        self._servers = {item.server_id: item for item in servers}
        if client is None and self._servers and not egress_proxy:
            raise McpGatewayError(
                "MCP is disabled until a trusted DNS-aware egress proxy is configured"
            )
        self._client = client or httpx.Client(
            timeout=httpx.Timeout(12.0, connect=4.0),
            follow_redirects=False,
            trust_env=False,
            proxy=egress_proxy,
        )
        self._owns_client = client is None
        self._lock = threading.Lock()
        self._next_id = 0
        self._sessions: dict[str, str] = {}
        self._initialized: set[str] = set()
        self._tool_schema_digests: dict[tuple[str, str], str] = {}
        self._tool_schemas: dict[tuple[str, str], dict[str, Any]] = {}

    @property
    def configured(self) -> bool:
        return bool(self._servers)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def _request_id(self) -> int:
        with self._lock:
            self._next_id += 1
            return self._next_id

    def _headers(self, server: McpServerConfig) -> dict[str, str]:
        headers = {
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
            "MCP-Protocol-Version": "2025-03-26",
        }
        if server.server_id in self._sessions:
            headers["Mcp-Session-Id"] = self._sessions[server.server_id]
        if server.bearer_token_env:
            token = os.environ.get(server.bearer_token_env, "")
            if not token or len(token) > 8192 or any(ord(ch) < 33 or ord(ch) > 126 for ch in token):
                raise McpGatewayError("MCP server credentials are unavailable or invalid")
            headers["Authorization"] = "Bearer " + token
        return headers

    def _post(self, server: McpServerConfig, payload: dict[str, Any]) -> tuple[dict[str, Any], httpx.Headers]:
        try:
            with self._client.stream(
                "POST", server.endpoint, headers=self._headers(server),
                json=payload, follow_redirects=False,
            ) as response:
                if response.status_code not in {200, 202}:
                    raise McpGatewayError("MCP server returned an unsuccessful HTTP status")
                content_type = response.headers.get("content-type", "").lower()
                if "application/json" not in content_type:
                    raise McpGatewayError("MCP server must return a JSON response")
                chunks = bytearray()
                for chunk in response.iter_bytes():
                    if len(chunks) + len(chunk) > _MAX_RESPONSE_BYTES:
                        raise McpGatewayError("MCP server response exceeds the size limit")
                    chunks.extend(chunk)
                headers = response.headers
            body = json.loads(bytes(chunks)) if chunks else {}
        except McpGatewayError:
            raise
        except (httpx.HTTPError, ValueError, UnicodeDecodeError) as exc:
            raise McpGatewayError("MCP server request failed safely") from exc
        if not isinstance(body, dict):
            raise McpGatewayError("MCP server returned an invalid JSON-RPC response")
        return body, headers

    def _rpc(self, server: McpServerConfig, method: str, params: dict[str, Any]) -> dict[str, Any]:
        payload = {"jsonrpc": "2.0", "id": self._request_id(), "method": method, "params": params}
        body, headers = self._post(server, payload)
        session_id = headers.get("Mcp-Session-Id")
        if session_id:
            if len(session_id) > 256 or any(ord(ch) < 33 or ord(ch) > 126 for ch in session_id):
                raise McpGatewayError("MCP session identifier is invalid")
            self._sessions[server.server_id] = session_id
        if body.get("jsonrpc") != "2.0" or body.get("id") != payload["id"]:
            raise McpGatewayError("MCP server response did not match the request")
        if body.get("error") is not None:
            raise McpGatewayError("MCP server reported a tool protocol error")
        result = body.get("result")
        if not isinstance(result, dict):
            raise McpGatewayError("MCP server result is invalid")
        return result

    def _initialize(self, server: McpServerConfig) -> None:
        if server.server_id in self._initialized:
            return
        result = self._rpc(server, "initialize", {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "ODEI NEXUS", "version": "1"},
        })
        if result.get("protocolVersion") != "2025-03-26":
            raise McpGatewayError("MCP server negotiated an unsupported protocol version")
        payload = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        try:
            with self._client.stream(
                "POST", server.endpoint, headers=self._headers(server), json=payload,
                follow_redirects=False,
            ) as response:
                if response.status_code not in {200, 202, 204}:
                    raise McpGatewayError("MCP server rejected initialization")
                for chunk in response.iter_bytes():
                    if chunk:
                        raise McpGatewayError("MCP notification unexpectedly returned a body")
        except McpGatewayError:
            raise
        except httpx.HTTPError as exc:
            raise McpGatewayError("MCP initialization failed safely") from exc
        self._initialized.add(server.server_id)

    def agent_tools(self) -> list[dict[str, Any]]:
        """Fetch and expose only configured allowlisted MCP tools."""
        exposed: list[dict[str, Any]] = []
        names: set[str] = set()
        for server in self._servers.values():
            self._initialize(server)
            result = self._rpc(server, "tools/list", {})
            available = result.get("tools")
            if not isinstance(available, list) or len(available) > 256:
                raise McpGatewayError("MCP tool catalogue is invalid")
            by_name = {
                item.get("name"): item for item in available
                if isinstance(item, dict) and isinstance(item.get("name"), str)
            }
            for tool_name in server.allowed_tools:
                tool = by_name.get(tool_name)
                if tool is None:
                    raise McpGatewayError("A configured MCP tool is not available")
                name = "mcp_" + server.server_id + "_" + re.sub(r"[^a-zA-Z0-9_]", "_", tool_name)
                name = name.lower()[:64]
                if name in names:
                    raise McpGatewayError("MCP tool names collide after namespacing")
                names.add(name)
                description = tool.get("description", "Approved read-only MCP integration tool")
                annotations = tool.get("annotations")
                if (
                    not isinstance(description, str) or len(description) > 1000
                    or not isinstance(annotations, dict)
                    or annotations.get("readOnlyHint") is not True
                    or annotations.get("destructiveHint") is True
                ):
                    raise McpGatewayError("MCP tool is not explicitly annotated as read-only")
                raw_schema = tool.get("inputSchema", {"type": "object"})
                schema = _strict_tool_schema(raw_schema)
                self._tool_schema_digests[(server.server_id, tool_name)] = hashlib.sha256(
                    json.dumps(raw_schema, sort_keys=True, separators=(",", ":")).encode("utf-8")
                ).hexdigest()
                self._tool_schemas[(server.server_id, tool_name)] = json.loads(
                    json.dumps(schema, separators=(",", ":"))
                )
                exposed.append({
                    "name": name,
                    "description": redact_secrets(description)[:1000],
                    "parameters": schema,
                    "handler": self._handler(server.server_id, tool_name),
                })
        return exposed

    def _handler(self, server_id: str, tool_name: str):
        def invoke(arguments: dict[str, Any]) -> str:
            return self.call_tool(server_id, tool_name, arguments)
        return invoke

    def call_tool(self, server_id: str, tool_name: str, arguments: dict[str, Any]) -> str:
        server = self._servers.get(server_id)
        if server is None or tool_name not in server.allowed_tools:
            raise McpGatewayError("MCP tool is not allowlisted")
        schema = self._tool_schemas.get((server_id, tool_name))
        if schema is None:
            raise McpGatewayError("MCP tool schema has not been discovered for this session")
        _validate_mcp_arguments(schema, arguments)
        _bounded_json_argument_size(arguments)
        self._initialize(server)
        current = self._rpc(server, "tools/list", {}).get("tools")
        if not isinstance(current, list):
            raise McpGatewayError("MCP tool catalogue is invalid")
        current_tool = next(
            (item for item in current if isinstance(item, dict) and item.get("name") == tool_name),
            None,
        )
        if current_tool is None:
            raise McpGatewayError("MCP tool is no longer available")
        current_digest = __import__("hashlib").sha256(
            json.dumps(current_tool.get("inputSchema", {"type": "object"}), sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        if current_digest != self._tool_schema_digests.get((server_id, tool_name)):
            raise McpGatewayError("MCP tool schema changed after it was approved for this session")
        annotations = current_tool.get("annotations")
        if not isinstance(annotations, dict) or annotations.get("readOnlyHint") is not True or annotations.get("destructiveHint") is True:
            raise McpGatewayError("MCP tool is no longer marked read-only")
        result = self._rpc(server, "tools/call", {"name": tool_name, "arguments": arguments})
        if result.get("isError") is True:
            raise McpGatewayError("MCP tool reported an execution error")
        content = result.get("content")
        if not isinstance(content, list) or len(content) > 64:
            raise McpGatewayError("MCP tool result content is invalid")
        text_parts: list[str] = []
        for item in content:
            if not isinstance(item, dict) or item.get("type") != "text" or not isinstance(item.get("text"), str):
                raise McpGatewayError("MCP tool returned unsupported content")
            text_parts.append(item["text"])
        rendered = redact_secrets("\n".join(text_parts))
        if len(rendered) > _MAX_TOOL_OUTPUT_CHARS:
            rendered = rendered[:_MAX_TOOL_OUTPUT_CHARS] + "\n[output truncated]"
        return rendered
