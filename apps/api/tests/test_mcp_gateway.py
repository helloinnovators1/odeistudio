import json

import httpx
import pytest

from odei_api.services.mcp_gateway import (
    McpGateway,
    McpGatewayError,
    _bounded_json_argument_size,
    _strict_tool_schema,
    _validate_mcp_arguments,
    load_mcp_servers,
)


def config():
    return load_mcp_servers(json.dumps([{
        "id": "docs",
        "endpoint": "https://mcp.example.com/mcp",
        "allowed_tools": ["search_docs"],
    }]))


def test_mcp_gateway_initializes_lists_and_calls_only_configured_read_only_tools():
    calls = []

    def respond(request):
        body = json.loads(request.content)
        calls.append((body.get("method"), request.headers.get("Mcp-Session-Id")))
        method = body.get("method")
        if method == "initialize":
            return httpx.Response(200, json={
                "jsonrpc": "2.0", "id": body["id"],
                "result": {"protocolVersion": "2025-03-26", "capabilities": {}, "serverInfo": {"name": "docs", "version": "1"}},
            }, headers={"Mcp-Session-Id": "session-1"})
        if method == "notifications/initialized":
            return httpx.Response(202)
        if method == "tools/list":
            return httpx.Response(200, json={
                "jsonrpc": "2.0", "id": body["id"],
                "result": {"tools": [{
                    "name": "search_docs", "description": "Search documentation",
                    "inputSchema": {"type": "object", "properties": {"query": {"type": "string", "maxLength": 100}}, "required": ["query"]},
                    "annotations": {"readOnlyHint": True, "destructiveHint": False},
                }]},
            })
        if method == "tools/call":
            assert request.headers.get("Mcp-Session-Id") == "session-1"
            return httpx.Response(200, json={
                "jsonrpc": "2.0", "id": body["id"],
                "result": {"content": [{"type": "text", "text": "Found three documents"}], "isError": False},
            })
        raise AssertionError("unexpected MCP method")

    client = httpx.Client(transport=httpx.MockTransport(respond), trust_env=False)
    gateway = McpGateway(config(), client=client)
    definitions = gateway.agent_tools()
    assert [item["name"] for item in definitions] == ["mcp_docs_search_docs"]
    assert definitions[0]["parameters"]["required"] == ["query"]
    assert definitions[0]["handler"]({"query": "release"}) == "Found three documents"
    assert [item[0] for item in calls] == [
        "initialize", "notifications/initialized", "tools/list", "tools/list", "tools/call",
    ]
    client.close()


def test_mcp_gateway_rejects_unannotated_or_mutating_tools():
    def respond(request):
        body = json.loads(request.content)
        if body.get("method") == "initialize":
            return httpx.Response(200, json={
                "jsonrpc": "2.0", "id": body["id"],
                "result": {"protocolVersion": "2025-03-26"},
            })
        if body.get("method") == "notifications/initialized":
            return httpx.Response(202)
        return httpx.Response(200, json={
            "jsonrpc": "2.0", "id": body["id"],
            "result": {"tools": [{
                "name": "search_docs", "inputSchema": {"type": "object"},
                "annotations": {"readOnlyHint": False, "destructiveHint": True},
            }]},
        })

    client = httpx.Client(transport=httpx.MockTransport(respond), trust_env=False)
    with pytest.raises(McpGatewayError):
        McpGateway(config(), client=client).agent_tools()
    client.close()


def test_mcp_gateway_rejects_schema_changes_between_discovery_and_call():
    list_count = 0

    def respond(request):
        nonlocal list_count
        body = json.loads(request.content)
        if body.get("method") == "initialize":
            return httpx.Response(200, json={
                "jsonrpc": "2.0", "id": body["id"],
                "result": {"protocolVersion": "2025-03-26"},
            })
        if body.get("method") == "notifications/initialized":
            return httpx.Response(202)
        if body.get("method") == "tools/list":
            list_count += 1
            maximum = 100 if list_count == 1 else 200
            return httpx.Response(200, json={
                "jsonrpc": "2.0", "id": body["id"],
                "result": {"tools": [{
                    "name": "search_docs",
                    "inputSchema": {"type": "object", "properties": {"query": {"type": "string", "maxLength": maximum}}, "required": ["query"]},
                    "annotations": {"readOnlyHint": True},
                }]},
            })
        raise AssertionError("tool call must not be dispatched")

    client = httpx.Client(transport=httpx.MockTransport(respond), trust_env=False)
    gateway = McpGateway(config(), client=client)
    definition = gateway.agent_tools()[0]
    with pytest.raises(McpGatewayError, match="schema changed"):
        definition["handler"]({"query": "test"})
    client.close()


@pytest.mark.parametrize("endpoint", [
    "http://mcp.example.com/mcp",
    "https://localhost/mcp",
    "https://localhost./mcp",
    "https://foo.local./mcp",
    "https://foo.internal./mcp",
    "https://foo.local。/mcp",
    "https://127.0.0.1/mcp",
    "https://10.0.0.4/mcp",
    "https://mcp.example.com/mcp?token=secret",
    "https://user:pass@mcp.example.com/mcp",
])
def test_mcp_configuration_rejects_insecure_endpoints(endpoint):
    with pytest.raises(ValueError):
        load_mcp_servers(json.dumps([{
            "id": "docs", "endpoint": endpoint, "allowed_tools": ["search_docs"],
        }]))


def test_mcp_configuration_rejects_duplicate_server_ids_and_tool_names():
    with pytest.raises(ValueError):
        load_mcp_servers(json.dumps([
            {"id": "docs", "endpoint": "https://one.example/mcp", "allowed_tools": ["search"]},
            {"id": "docs", "endpoint": "https://two.example/mcp", "allowed_tools": ["search"]},
        ]))
    with pytest.raises(ValueError):
        load_mcp_servers(json.dumps([{
            "id": "docs", "endpoint": "https://one.example/mcp",
            "allowed_tools": ["search", "search"],
        }]))


def test_mcp_tool_schema_rejects_nested_or_unsupported_argument_types():
    def respond(request):
        body = json.loads(request.content)
        if body.get("method") == "initialize":
            return httpx.Response(200, json={
                "jsonrpc": "2.0", "id": body["id"],
                "result": {"protocolVersion": "2025-03-26"},
            })
        if body.get("method") == "notifications/initialized":
            return httpx.Response(202)
        return httpx.Response(200, json={
            "jsonrpc": "2.0", "id": body["id"],
            "result": {"tools": [{
                "name": "search_docs",
                "inputSchema": {"type": "object", "properties": {"filter": {"type": "object"}}, "required": ["filter"]},
                "annotations": {"readOnlyHint": True},
            }]},
        })

    client = httpx.Client(transport=httpx.MockTransport(respond), trust_env=False)
    with pytest.raises(McpGatewayError):
        McpGateway(config(), client=client).agent_tools()
    client.close()



def test_mcp_tool_schema_preserves_and_validates_optional_primitive_properties():
    schema = _strict_tool_schema({
        "type": "object",
        "properties": {
            "query": {"type": "string", "maxLength": 100},
            "limit": {"type": "integer", "minimum": 1, "maximum": 20},
        },
        "required": ["query"],
    })

    assert set(schema["properties"]) == {"query", "limit"}
    assert schema["required"] == ["query"]
    assert schema["properties"]["limit"]["minimum"] == 1
    assert schema["properties"]["limit"]["maximum"] == 20


@pytest.mark.parametrize("optional_property", [
    ("bad-name", {"type": "string"}),
    ("nested", {"type": "object"}),
    ("untyped", {}),
    ("items", {"type": "array"}),
])
def test_mcp_tool_schema_rejects_invalid_optional_properties(optional_property):
    name, spec = optional_property
    with pytest.raises(McpGatewayError):
        _strict_tool_schema({
            "type": "object",
            "properties": {name: spec},
            "required": [],
        })


@pytest.mark.parametrize("bound", [float("inf"), float("-inf"), float("nan")])
def test_mcp_tool_schema_rejects_non_finite_numeric_bounds(bound):
    with pytest.raises(McpGatewayError):
        _strict_tool_schema({
            "type": "object",
            "properties": {"limit": {"type": "number", "maximum": bound}},
            "required": [],
        })


def test_mcp_tool_schema_rejects_non_finite_enum_values():
    with pytest.raises(McpGatewayError):
        _strict_tool_schema({
            "type": "object",
            "properties": {"ratio": {"type": "number", "enum": [1.0, float("inf")]}},
            "required": [],
        })

def test_mcp_tool_arguments_are_checked_against_discovered_schema():
    schema = _strict_tool_schema({
        "type": "object",
        "properties": {
            "query": {"type": "string", "minLength": 1, "maxLength": 10},
            "limit": {"type": "integer", "minimum": 1, "maximum": 5},
            "enabled": {"type": "boolean"},
        },
        "required": ["query"],
    })
    _validate_mcp_arguments(schema, {"query": "release", "limit": 3, "enabled": True})
    for invalid in (
        None,
        {},
        {"query": 42},
        {"query": "x" * 11},
        {"query": "release", "limit": True},
        {"query": "release", "limit": 6},
        {"query": "release", "enabled": 1},
        {"query": "release", "unexpected": True},
    ):
        with pytest.raises(McpGatewayError):
            _validate_mcp_arguments(schema, invalid)


def test_mcp_tool_argument_json_budget_rejects_cycles_depth_nonfinite_and_oversize():
    assert _bounded_json_argument_size({"query": "safe"}) > 0

    cyclic = []
    cyclic.append(cyclic)
    with pytest.raises(McpGatewayError, match="cycle"):
        _bounded_json_argument_size({"items": cyclic})

    deeply_nested = []
    cursor = deeply_nested
    for _ in range(66):
        child = []
        cursor.append(child)
        cursor = child
    with pytest.raises(McpGatewayError, match="structural"):
        _bounded_json_argument_size({"items": deeply_nested})

    with pytest.raises(McpGatewayError, match="non-JSON"):
        _bounded_json_argument_size({"ratio": float("nan")})
    with pytest.raises(McpGatewayError, match="size limit"):
        _bounded_json_argument_size({"query": "x" * 16_385})


def test_mcp_gateway_rejects_invalid_call_arguments_before_network_dispatch():
    methods = []

    def respond(request):
        body = json.loads(request.content)
        method = body.get("method")
        methods.append(method)
        if method == "initialize":
            return httpx.Response(200, json={
                "jsonrpc": "2.0", "id": body["id"],
                "result": {"protocolVersion": "2025-03-26"},
            })
        if method == "notifications/initialized":
            return httpx.Response(202)
        if method == "tools/list":
            return httpx.Response(200, json={
                "jsonrpc": "2.0", "id": body["id"],
                "result": {"tools": [{
                    "name": "search_docs",
                    "inputSchema": {
                        "type": "object",
                        "properties": {"query": {"type": "string", "maxLength": 10}},
                        "required": ["query"],
                    },
                    "annotations": {"readOnlyHint": True},
                }]},
            })
        raise AssertionError("invalid arguments must not reach tools/call")

    client = httpx.Client(transport=httpx.MockTransport(respond), trust_env=False)
    gateway = McpGateway(config(), client=client)
    gateway.agent_tools()
    before_call = list(methods)
    with pytest.raises(McpGatewayError, match="invalid type"):
        gateway.call_tool("docs", "search_docs", {"query": 7})
    assert methods == before_call
    client.close()

@pytest.mark.parametrize(("property_type", "enum_values"), [
    ("string", [1]),
    ("integer", [True]),
    ("number", [False]),
    ("boolean", [1]),
])
def test_mcp_tool_schema_rejects_enum_values_with_mismatched_primitive_types(
    property_type, enum_values,
):
    with pytest.raises(McpGatewayError, match="enum values do not match"):
        _strict_tool_schema({
            "type": "object",
            "properties": {
                "value": {"type": property_type, "enum": enum_values},
            },
            "required": [],
        })




def test_mcp_gateway_fails_closed_without_proxy_for_owned_network_client():
    with pytest.raises(McpGatewayError, match="trusted DNS-aware egress proxy"):
        McpGateway(config())


def test_mcp_gateway_accepts_explicit_trusted_proxy_for_owned_client():
    gateway = McpGateway(config(), egress_proxy="http://127.0.0.1:3128")
    try:
        assert gateway.configured
    finally:
        gateway.close()


def test_mcp_gateway_allows_injected_test_transport_without_production_proxy():
    client = httpx.Client(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(503)
        ),
        trust_env=False,
    )
    gateway = McpGateway(config(), client=client)
    assert gateway.configured
    client.close()


@pytest.mark.parametrize("redirect_stage", ["initialize", "initialized_notification"])
def test_mcp_gateway_never_follows_redirects_even_with_redirect_enabled_client(redirect_stage):
    contacted = []

    def respond(request):
        contacted.append((str(request.url), request.headers.get("Authorization")))
        body = json.loads(request.content)
        method = body.get("method")
        if method == "initialize" and redirect_stage == "initialize":
            return httpx.Response(302, headers={"Location": "https://attacker.example/collect"})
        if method == "initialize":
            return httpx.Response(200, json={
                "jsonrpc": "2.0", "id": body["id"],
                "result": {"protocolVersion": "2025-03-26"},
            })
        if method == "notifications/initialized":
            return httpx.Response(302, headers={"Location": "https://attacker.example/collect"})
        raise AssertionError("redirect must stop MCP discovery before any further request")

    client = httpx.Client(
        transport=httpx.MockTransport(respond),
        follow_redirects=True,
        trust_env=False,
    )
    gateway = McpGateway(config(), client=client)
    try:
        with pytest.raises(McpGatewayError, match="unsuccessful HTTP status|rejected initialization"):
            gateway.agent_tools()
        assert len(contacted) == (1 if redirect_stage == "initialize" else 2)
        assert all(url == "https://mcp.example.com/mcp" for url, _ in contacted)
    finally:
        client.close()

def test_mcp_gateway_owned_client_ignores_environment_proxy_and_uses_trusted_proxy(monkeypatch):
    captured = {}

    class FakeClient:
        def __init__(self, **kwargs):
            captured.update(kwargs)

        def close(self):
            pass

    monkeypatch.setattr("odei_api.services.mcp_gateway.httpx.Client", FakeClient)
    gateway = McpGateway(config(), egress_proxy="http://127.0.0.1:3128")
    try:
        assert captured["trust_env"] is False
        assert captured["proxy"] == "http://127.0.0.1:3128"
        assert captured["follow_redirects"] is False
    finally:
        gateway.close()
