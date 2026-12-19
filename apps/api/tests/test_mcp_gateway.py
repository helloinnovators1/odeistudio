import json

import httpx
import pytest

from odei_api.services.mcp_gateway import (
    McpGateway,
    McpGatewayError,
    _require_read_only_annotations,
    _strict_tool_schema,
    _validate_tool_arguments,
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


def test_mcp_gateway_rechecks_read_only_annotation_before_each_call():
    list_count = 0

    def respond(request):
        nonlocal list_count
        body = json.loads(request.content)
        method = body.get("method")
        if method == "initialize":
            return httpx.Response(200, json={
                "jsonrpc": "2.0", "id": body["id"],
                "result": {"protocolVersion": "2025-03-26"},
            })
        if method == "notifications/initialized":
            return httpx.Response(202)
        if method == "tools/list":
            list_count += 1
            annotations = (
                {"readOnlyHint": True, "destructiveHint": False}
                if list_count == 1
                else {"readOnlyHint": False, "destructiveHint": True}
            )
            return httpx.Response(200, json={
                "jsonrpc": "2.0", "id": body["id"],
                "result": {"tools": [{
                    "name": "search_docs",
                    "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
                    "annotations": annotations,
                }]},
            })
        raise AssertionError("a tool whose read-only annotation changed must not be dispatched")

    client = httpx.Client(transport=httpx.MockTransport(respond), trust_env=False)
    gateway = McpGateway(config(), client=client)
    definition = gateway.agent_tools()[0]
    with pytest.raises(McpGatewayError, match="not explicitly annotated as read-only"):
        definition["handler"]({"query": "test"})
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


def test_mcp_gateway_uses_isolated_per_user_bearer_credential():
    seen = []

    def respond(request):
        seen.append(request.headers.get("Authorization"))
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
                "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
                "annotations": {"readOnlyHint": True},
            }]},
        })

    client = httpx.Client(transport=httpx.MockTransport(respond), trust_env=False)
    gateway = McpGateway(config(), client=client, credential_overrides={"docs": "user-token-0123456789"})
    assert gateway.agent_tools()[0]["name"] == "mcp_docs_search_docs"
    assert seen and all(value == "Bearer user-token-0123456789" for value in seen)
    client.close()


def test_mcp_gateway_rejects_invalid_per_user_bearer_credential():
    client = httpx.Client(transport=httpx.MockTransport(lambda _request: httpx.Response(200)), trust_env=False)
    gateway = McpGateway(config(), client=client, credential_overrides={"docs": "bad token"})
    with pytest.raises(McpGatewayError, match="credentials"):
        gateway.agent_tools()
    client.close()



@pytest.mark.parametrize("annotations", [
    {"readOnlyHint": True, "destructiveHint": "false"},
    {"readOnlyHint": True, "destructiveHint": 0},
    {"readOnlyHint": True, "destructiveHint": 1},
    {"readOnlyHint": True, "destructiveHint": None},
])
def test_mcp_gateway_rejects_malformed_destructive_hint(annotations):
    with pytest.raises(McpGatewayError, match="not explicitly annotated as read-only"):
        _require_read_only_annotations(annotations)


def test_mcp_gateway_accepts_omitted_or_explicit_false_destructive_hint():
    _require_read_only_annotations({"readOnlyHint": True})
    _require_read_only_annotations({
        "readOnlyHint": True,
        "destructiveHint": False,
    })


def test_mcp_gateway_enforces_required_optional_and_unknown_arguments_at_dispatch():
    schema = _strict_tool_schema({
        "type": "object",
        "properties": {
            "query": {"type": "string", "maxLength": 10},
            "limit": {"type": "integer", "minimum": 1, "maximum": 5},
        },
        "required": ["query"],
    })
    assert set(schema["properties"]) == {"query", "limit"}
    _validate_tool_arguments({"query": "docs"}, schema)
    _validate_tool_arguments({"query": "docs", "limit": 3}, schema)
    for arguments in (
        {},
        {"query": "docs", "unexpected": True},
        {"query": "this query is too long"},
        {"query": "docs", "limit": True},
        {"query": "docs", "limit": 0},
        {"query": "docs", "limit": 6},
    ):
        with pytest.raises(McpGatewayError):
            _validate_tool_arguments(arguments, schema)


def test_mcp_gateway_rejects_non_finite_and_non_json_arguments_before_dispatch():
    schema = _strict_tool_schema({
        "type": "object",
        "properties": {"score": {"type": "number"}},
        "required": ["score"],
    })
    for value in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(McpGatewayError):
            _validate_tool_arguments({"score": value}, schema)
    with pytest.raises(McpGatewayError):
        _validate_tool_arguments({"score": object()}, schema)


def test_mcp_gateway_accepts_negative_numeric_bounds_and_enforces_them():
    schema = _strict_tool_schema({
        "type": "object",
        "properties": {"offset": {"type": "number", "minimum": -12.5, "maximum": 4}},
        "required": ["offset"],
    })
    _validate_tool_arguments({"offset": -12.5}, schema)
    _validate_tool_arguments({"offset": 0}, schema)
    with pytest.raises(McpGatewayError):
        _validate_tool_arguments({"offset": -12.6}, schema)


@pytest.mark.parametrize("property_schema", [
    {"type": "string", "minLength": 1.5},
    {"type": "integer", "enum": [True]},
    {"type": "number", "enum": [float("inf")]},
    {"type": "string", "minLength": 8, "maxLength": 2},
    {"type": "number", "minimum": 10, "maximum": -10},
])
def test_mcp_gateway_rejects_invalid_schema_bounds_and_enums(property_schema):
    with pytest.raises(McpGatewayError):
        _strict_tool_schema({
            "type": "object",
            "properties": {"value": property_schema},
            "required": ["value"],
        })
