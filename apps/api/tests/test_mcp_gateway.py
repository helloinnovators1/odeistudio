import json

import httpx
import pytest

from odei_api.services.mcp_gateway import (
    McpGateway,
    McpGatewayError,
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
        if method == "notifications/initialized":
            return httpx.Response(202)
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
    assert definitions[0]["_server_id"] == "docs"
    assert definitions[0]["_tool_name"] == "search_docs"
    assert len(definitions[0]["_schema_sha256"]) == 64
    assert "untrusted reference data" in definitions[0]["description"]
    assert "Search documentation" not in definitions[0]["description"]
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


def test_mcp_gateway_preserves_optional_schema_properties():
    from odei_api.services.mcp_gateway import _strict_tool_schema

    schema = _strict_tool_schema({
        "type": "object",
        "properties": {
            "query": {"type": "string", "maxLength": 100},
            "limit": {"type": "integer", "minimum": 1, "maximum": 25},
        },
        "required": ["query"],
    })

    assert schema["required"] == ["query"]
    assert schema["properties"]["query"]["maxLength"] == 100
    assert schema["properties"]["limit"]["type"] == "integer"
    assert schema["properties"]["limit"]["minimum"] == 1
    assert schema["properties"]["limit"]["maximum"] == 25


def test_mcp_gateway_rejects_unsupported_optional_schema_properties():
    from odei_api.services.mcp_gateway import _strict_tool_schema

    with pytest.raises(McpGatewayError, match="primitive types"):
        _strict_tool_schema({
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "filter": {"type": "object"},
            },
            "required": ["query"],
        })


@pytest.mark.parametrize(
    "arguments",
    [
        {"query": "docs", "unexpected": True},
        {},
        {"query": 42},
        {"query": "x" * 101},
        {"query": "docs", "limit": 0},
        {"query": "docs", "limit": True},
    ],
)
def test_mcp_gateway_rejects_arguments_outside_approved_schema(arguments):
    from odei_api.services.mcp_gateway import _strict_tool_schema, _validate_tool_arguments

    schema = _strict_tool_schema({
        "type": "object",
        "properties": {
            "query": {"type": "string", "maxLength": 100},
            "limit": {"type": "integer", "minimum": 1, "maximum": 25},
        },
        "required": ["query"],
    })
    with pytest.raises(McpGatewayError):
        _validate_tool_arguments(arguments, schema)


def test_mcp_gateway_accepts_valid_optional_arguments():
    from odei_api.services.mcp_gateway import _strict_tool_schema, _validate_tool_arguments

    schema = _strict_tool_schema({
        "type": "object",
        "properties": {
            "query": {"type": "string", "maxLength": 100},
            "limit": {"type": "integer", "minimum": 1, "maximum": 25},
        },
        "required": ["query"],
    })
    _validate_tool_arguments({"query": "docs", "limit": 10}, schema)


def test_mcp_tool_schema_accepts_negative_numeric_bounds():
    from odei_api.services.mcp_gateway import _strict_tool_schema, _validate_tool_arguments

    schema = _strict_tool_schema({
        "type": "object",
        "properties": {"temperature": {"type": "number", "minimum": -40, "maximum": -10}},
        "required": ["temperature"],
    })
    _validate_tool_arguments({"temperature": -20}, schema)
    with pytest.raises(McpGatewayError):
        _validate_tool_arguments({"temperature": -5}, schema)


@pytest.mark.parametrize(
    "property_schema",
    [
        {"type": "number", "minimum": float("nan")},
        {"type": "number", "maximum": float("inf")},
        {"type": "string", "minLength": 1.5},
        {"type": "string", "minLength": 8, "maxLength": 3},
        {"type": "number", "minimum": 10, "maximum": -10},
    ],
)
def test_mcp_tool_schema_rejects_non_finite_or_inconsistent_bounds(property_schema):
    from odei_api.services.mcp_gateway import _strict_tool_schema

    with pytest.raises(McpGatewayError):
        _strict_tool_schema({
            "type": "object",
            "properties": {"value": property_schema},
            "required": ["value"],
        })


@pytest.mark.parametrize(
    "schema",
    [
        {
            "type": "object",
            "properties": {"path": {"type": "string", "pattern": "^docs/"}},
            "required": ["path"],
        },
        {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
            "additionalProperties": True,
        },
        {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
            "oneOf": [{"required": ["query"]}],
        },
    ],
)
def test_mcp_gateway_rejects_constraints_it_cannot_enforce(schema):
    from odei_api.services.mcp_gateway import _strict_tool_schema

    with pytest.raises(McpGatewayError):
        _strict_tool_schema(schema)

@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_mcp_gateway_rejects_non_finite_numeric_arguments(value):
    from odei_api.services.mcp_gateway import _strict_tool_schema, _validate_tool_arguments

    schema = _strict_tool_schema({
        "type": "object",
        "properties": {"score": {"type": "number", "minimum": -10, "maximum": 10}},
        "required": ["score"],
    })
    with pytest.raises(McpGatewayError):
        _validate_tool_arguments({"score": value}, schema)


def test_mcp_gateway_enum_validation_does_not_confuse_booleans_with_numbers():
    from odei_api.services.mcp_gateway import _strict_tool_schema, _validate_tool_arguments

    schema = _strict_tool_schema({
        "type": "object",
        "properties": {"count": {"type": "integer", "enum": [1]}},
        "required": ["count"],
    })
    _validate_tool_arguments({"count": 1}, schema)
    with pytest.raises(McpGatewayError):
        _validate_tool_arguments({"count": True}, schema)

@pytest.mark.parametrize(
    "property_schema",
    [
        {"type": "string", "enum": ["ok", 1]},
        {"type": "integer", "enum": [1, True]},
        {"type": "number", "minimum": 0, "maximum": 5, "enum": [-1, 2]},
        {"type": "string", "minLength": 2, "maxLength": 4, "enum": ["x", "good"]},
    ],
)
def test_mcp_gateway_rejects_enum_values_inconsistent_with_declared_type_or_bounds(property_schema):
    from odei_api.services.mcp_gateway import _strict_tool_schema

    with pytest.raises(McpGatewayError):
        _strict_tool_schema({
            "type": "object",
            "properties": {"value": property_schema},
            "required": ["value"],
        })


def test_mcp_gateway_accepts_enum_values_matching_declared_type_and_bounds():
    from odei_api.services.mcp_gateway import _strict_tool_schema, _validate_tool_arguments

    schema = _strict_tool_schema({
        "type": "object",
        "properties": {
            "label": {"type": "string", "minLength": 2, "maxLength": 4, "enum": ["ok", "good"]},
            "count": {"type": "integer", "minimum": 1, "maximum": 3, "enum": [1, 2, 3]},
            "enabled": {"type": "boolean", "enum": [True, False]},
        },
        "required": ["label", "count", "enabled"],
    })
    _validate_tool_arguments({"label": "ok", "count": 2, "enabled": True}, schema)

@pytest.mark.parametrize(
    "property_schema",
    [
        {"type": "string", "minimum": 1},
        {"type": "integer", "minLength": 1},
        {"type": "boolean", "maxLength": 4},
        {"type": "number", "maxLength": 8},
        {"type": "string", "enum": []},
        {"type": "integer", "enum": []},
    ],
)
def test_mcp_gateway_rejects_empty_enums_and_type_incompatible_constraints(property_schema):
    from odei_api.services.mcp_gateway import _strict_tool_schema

    with pytest.raises(McpGatewayError):
        _strict_tool_schema({
            "type": "object",
            "properties": {"value": property_schema},
            "required": ["value"],
        })



def test_mcp_gateway_accepts_streamable_http_sse_responses():
    def respond(request):
        body = json.loads(request.content)
        method = body.get("method")
        if method == "notifications/initialized":
            return httpx.Response(202)
        if method == "initialize":
            payload = {
                "jsonrpc": "2.0", "id": body["id"],
                "result": {"protocolVersion": "2025-03-26", "capabilities": {}, "serverInfo": {"name": "docs", "version": "1"}},
            }
        elif method == "tools/list":
            payload = {
                "jsonrpc": "2.0", "id": body["id"],
                "result": {"tools": [{
                    "name": "search_docs", "description": "Search documentation",
                    "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
                    "annotations": {"readOnlyHint": True, "destructiveHint": False},
                }]},
            }
        else:
            raise AssertionError("unexpected MCP method")
        return httpx.Response(
            200,
            content=("event: message\ndata: " + json.dumps(payload) + "\n\n").encode(),
            headers={"content-type": "text/event-stream"},
        )

    client = httpx.Client(transport=httpx.MockTransport(respond), trust_env=False)
    gateway = McpGateway(config(), client=client)
    definitions = gateway.agent_tools()
    assert [item["name"] for item in definitions] == ["mcp_docs_search_docs"]
    client.close()


def test_mcp_gateway_rejects_sse_without_matching_json_rpc_response():
    def respond(request):
        body = json.loads(request.content)
        if body.get("method") == "notifications/initialized":
            return httpx.Response(202)
        payload = {"jsonrpc": "2.0", "id": body["id"] + 100, "result": {}}
        return httpx.Response(
            200,
            content=("data: " + json.dumps(payload) + "\n\n").encode(),
            headers={"content-type": "text/event-stream"},
        )

    client = httpx.Client(transport=httpx.MockTransport(respond), trust_env=False)
    with pytest.raises(McpGatewayError, match="exactly one matching response"):
        McpGateway(config(), client=client).agent_tools()
    client.close()
