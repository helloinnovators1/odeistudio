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
_SCOPE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_ALLOWED_PROPERTY_TYPES = {"string", "integer", "number", "boolean"}


class McpGatewayError(RuntimeError):
    """An MCP server, tool schema, or response failed closed validation."""


@dataclass(frozen=True)
class McpServerConfig:
    server_id: str
    endpoint: str
    allowed_tools: tuple[str, ...]
    read_only_tools: tuple[str, ...]
    scopes: tuple[tuple[str, str], ...]
    bearer_token_env: str | None = None

    @classmethod
    def parse(cls, value: Any) -> McpServerConfig:
        if not isinstance(value, dict) or set(value) - {
            "id", "endpoint", "allowed_tools", "read_only_tools", "scopes", "bearer_token_env"
        }:
            raise ValueError("MCP server configuration contains unsupported fields")
        server_id = value.get("id")
        endpoint = value.get("endpoint")
        allowed = value.get("allowed_tools")
        read_only = value.get("read_only_tools")
        raw_scopes = value.get("scopes")
        token_env = value.get("bearer_token_env")
        if not isinstance(server_id, str) or not _SERVER_ID.fullmatch(server_id):
            raise ValueError("MCP server id is invalid")
        if not isinstance(endpoint, str) or len(endpoint) > 2048:
            raise ValueError("MCP endpoint is invalid")
        parsed = urlsplit(endpoint)
        hostname = parsed.hostname
        if not isinstance(hostname, str) or not hostname:
            raise ValueError("MCP endpoint hostname is invalid")
        # IDNA maps all DNS dot-equivalent Unicode separators to ASCII dots.
        # Normalize first, then permit exactly one terminal root dot. Stripping
        # before IDNA leaves a Unicode terminal separator intact and can bypass
        # special-use suffix checks (for example, "service.internal。").
        try:
            normalized_hostname = hostname.encode("idna").decode("ascii").lower()
        except UnicodeError as exc:
            raise ValueError("MCP endpoint hostname is invalid") from exc
        if normalized_hostname.endswith(".."):
            raise ValueError("MCP endpoint hostname is invalid")
        if normalized_hostname.endswith("."):
            normalized_hostname = normalized_hostname[:-1]
        if (
            parsed.scheme != "https" or parsed.username or parsed.password
            or parsed.query or parsed.fragment or parsed.port not in {None, 443}
            or normalized_hostname in {"localhost", "localhost.localdomain"}
            or normalized_hostname.endswith((".localhost", ".local", ".internal"))
        ):
            raise ValueError("MCP endpoint must be a public HTTPS URL without credentials, query or fragment")
        try:
            address = ipaddress.ip_address(normalized_hostname)
        except ValueError:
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
        if (
            not isinstance(read_only, list)
            or any(not isinstance(name, str) or not _TOOL_NAME.fullmatch(name) for name in read_only)
            or len(set(read_only)) != len(read_only)
            or set(allowed) != set(read_only)
        ):
            raise ValueError(
                "MCP read_only_tools must exactly match the configured allowed read-only tools"
            )
        if (
            not isinstance(raw_scopes, list) or not 1 <= len(raw_scopes) <= 256
        ):
            raise ValueError("MCP scopes must contain 1 to 256 organization/project pairs")
        scopes: list[tuple[str, str]] = []
        for scope in raw_scopes:
            if (
                not isinstance(scope, dict) or set(scope) != {"organization_id", "project_id"}
                or not isinstance(scope.get("organization_id"), str)
                or not _SCOPE_ID.fullmatch(scope["organization_id"])
                or not isinstance(scope.get("project_id"), str)
                or not _SCOPE_ID.fullmatch(scope["project_id"])
            ):
                raise ValueError("MCP scope must contain valid organization_id and project_id")
            pair = (scope["organization_id"], scope["project_id"])
            if pair in scopes:
                raise ValueError("MCP organization/project scopes must be unique")
            scopes.append(pair)
        if token_env is not None and (
            not isinstance(token_env, str) or not _ENV_NAME.fullmatch(token_env)
        ):
            raise ValueError("MCP bearer token environment variable name is invalid")
        return cls(server_id, endpoint, tuple(allowed), tuple(read_only), tuple(scopes), token_env)


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject ambiguous duplicate keys in operator-owned MCP configuration."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("NEXUS_MCP_SERVERS_JSON contains duplicate object keys")
        result[key] = value
    return result


def _tool_definition_digest(tool: dict[str, Any]) -> str:
    """Pin the complete model-visible MCP tool definition, not only its input schema."""
    try:
        canonical = json.dumps(
            tool, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
        ).encode("utf-8", errors="strict")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise McpGatewayError("MCP tool definition is not canonical JSON") from exc
    if len(canonical) > _MAX_RESPONSE_BYTES:
        raise McpGatewayError("MCP tool definition exceeds the size limit")
    return hashlib.sha256(canonical).hexdigest()


def load_mcp_servers(raw: str) -> tuple[McpServerConfig, ...]:
    """Parse a bounded deployment-owned MCP allowlist; never accept client URLs."""
    if not isinstance(raw, str) or not raw.strip():
        return ()
    if len(raw) > 65_536:
        raise ValueError("NEXUS_MCP_SERVERS_JSON exceeds the configuration limit")
    try:
        values = json.loads(raw, object_pairs_hook=_reject_duplicate_json_keys)
    except json.JSONDecodeError as exc:
        raise ValueError("NEXUS_MCP_SERVERS_JSON must be valid JSON") from exc
    if not isinstance(values, list) or not 1 <= len(values) <= _MAX_SERVERS:
        raise ValueError("NEXUS_MCP_SERVERS_JSON must contain 1 to 20 servers")
    servers = tuple(McpServerConfig.parse(item) for item in values)
    if len({item.server_id for item in servers}) != len(servers):
        raise ValueError("MCP server ids must be unique")
    return servers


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
            if key not in spec:
                continue
            candidate = spec[key]
            if key == "enum":
                if (
                    not isinstance(candidate, list) or not candidate or len(candidate) > 32
                    or any(type(x) not in (str, int, float, bool) for x in candidate)
                    or any(isinstance(x, float) and not math.isfinite(x) for x in candidate)
                ):
                    raise McpGatewayError("MCP tool enum is invalid")
            elif key in {"minLength", "maxLength"}:
                if type(candidate) is not int or candidate < 0 or candidate > 2048:
                    raise McpGatewayError("MCP tool argument bound is invalid")
            elif (
                isinstance(candidate, bool) or not isinstance(candidate, (int, float))
                or not math.isfinite(candidate)
            ):
                raise McpGatewayError("MCP tool argument bound is invalid")
            item[key] = candidate
        if item["type"] == "string":
            item["maxLength"] = min(item.get("maxLength", 2048), 2048)
            if item.get("minLength", 0) > item["maxLength"]:
                raise McpGatewayError("MCP tool string bounds are inconsistent")
        if item["type"] in {"integer", "number"}:
            item["maximum"] = min(item.get("maximum", 1_000_000), 1_000_000)
            item["minimum"] = max(item.get("minimum", -1_000_000), -1_000_000)
            if item["minimum"] > item["maximum"]:
                raise McpGatewayError("MCP tool numeric bounds are inconsistent")
        narrowed[name] = item
    return {"type": "object", "properties": narrowed, "required": list(required), "additionalProperties": False}


def _validate_tool_arguments(arguments: dict[str, Any], schema: dict[str, Any]) -> None:
    """Enforce the discovered, pinned JSON schema again at the dispatch boundary."""
    properties = schema["properties"]
    if set(arguments) - set(properties) or set(schema["required"]) - set(arguments):
        raise McpGatewayError("MCP tool arguments do not match the approved schema")
    for name, value in arguments.items():
        spec = properties[name]
        kind = spec["type"]
        valid_type = (
            isinstance(value, str) if kind == "string"
            else type(value) is int if kind == "integer"
            else type(value) in (int, float) and math.isfinite(value) if kind == "number"
            else type(value) is bool if kind == "boolean"
            else False
        )
        if not valid_type:
            raise McpGatewayError("MCP tool argument type does not match the approved schema")
        if (
            kind == "string"
            and (len(value) < spec.get("minLength", 0) or len(value) > spec.get("maxLength", 2048))
        ):
            raise McpGatewayError("MCP tool string argument is outside approved bounds")
        if (
            kind in {"integer", "number"}
            and (value < spec.get("minimum", -1_000_000) or value > spec.get("maximum", 1_000_000))
        ):
            raise McpGatewayError("MCP tool numeric argument is outside approved bounds")
        if "enum" in spec and not any(type(value) is type(choice) and value == choice for choice in spec["enum"]):
            raise McpGatewayError("MCP tool argument is outside its approved enum")


class McpGateway:
    """Bounded MCP JSON-RPC client; only configured read-only tools are exposed."""

    def __init__(
        self, servers: tuple[McpServerConfig, ...], *,
        client: httpx.Client | None = None,
    ) -> None:
        self._servers = {item.server_id: item for item in servers}
        self._client = client or httpx.Client(
            timeout=httpx.Timeout(12.0, connect=4.0),
            follow_redirects=False,
            trust_env=False,
        )
        self._owns_client = client is None
        self._lock = threading.Lock()
        self._next_id = 0
        self._sessions: dict[str, str] = {}
        self._initialized: set[str] = set()
        self._tool_definition_digests: dict[tuple[str, str], str] = {}
        self._tool_argument_schemas: dict[tuple[str, str], dict[str, Any]] = {}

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
                "POST", server.endpoint, headers=self._headers(server), json=payload,
                follow_redirects=False,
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

    def agent_tools(self, *, organization_id: str, project_id: str) -> list[dict[str, Any]]:
        """Expose tools only to an explicitly configured organization/project pair."""
        if (
            not isinstance(organization_id, str) or not _SCOPE_ID.fullmatch(organization_id)
            or not isinstance(project_id, str) or not _SCOPE_ID.fullmatch(project_id)
        ):
            raise McpGatewayError("MCP caller organization/project scope is invalid")
        exposed: list[dict[str, Any]] = []
        names: set[str] = set()
        for server in self._servers.values():
            if (organization_id, project_id) not in server.scopes:
                continue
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
                if tool_name not in server.read_only_tools:
                    raise McpGatewayError("MCP tool has no operator-owned read-only capability grant")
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
                self._tool_definition_digests[(server.server_id, tool_name)] = _tool_definition_digest(tool)
                self._tool_argument_schemas[(server.server_id, tool_name)] = schema
                exposed.append({
                    "name": name,
                    "description": redact_secrets(description)[:1000],
                    "parameters": schema,
                    "handler": self._handler(server.server_id, tool_name, organization_id, project_id),
                })
        return exposed

    def _handler(self, server_id: str, tool_name: str, organization_id: str, project_id: str):
        def invoke(arguments: dict[str, Any]) -> str:
            return self.call_tool(
                server_id, tool_name, arguments,
                organization_id=organization_id, project_id=project_id,
            )
        return invoke

    def call_tool(
        self, server_id: str, tool_name: str, arguments: dict[str, Any], *,
        organization_id: str, project_id: str,
    ) -> str:
        server = self._servers.get(server_id)
        if server is None or tool_name not in server.allowed_tools:
            raise McpGatewayError("MCP tool is not allowlisted")
        if tool_name not in server.read_only_tools:
            raise McpGatewayError("MCP tool has no operator-owned read-only capability grant")
        if (organization_id, project_id) not in server.scopes:
            raise McpGatewayError("MCP tool has no grant for this organization/project")
        if not isinstance(arguments, dict):
            raise McpGatewayError("MCP tool arguments must be a JSON object")
        try:
            encoded_arguments = json.dumps(
                arguments, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
            ).encode("utf-8")
        except (TypeError, ValueError, UnicodeEncodeError) as exc:
            raise McpGatewayError("MCP tool arguments must contain canonical JSON values") from exc
        if len(encoded_arguments) > 16_384:
            raise McpGatewayError("MCP tool arguments exceed the size limit")
        approved_schema = self._tool_argument_schemas.get((server_id, tool_name))
        if approved_schema is None:
            raise McpGatewayError("MCP tool has not been discovered and approved in this session")
        _validate_tool_arguments(arguments, approved_schema)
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
        current_digest = _tool_definition_digest(current_tool)
        if current_digest != self._tool_definition_digests.get((server_id, tool_name)):
            raise McpGatewayError("MCP tool definition changed after it was approved for this session")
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
