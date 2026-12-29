import pytest

from odei_api.config import Settings, parse_cors_origins


def test_parse_cors_origins_accepts_explicit_https_and_loopback_http():
    assert parse_cors_origins(
        "https://studio.example.test, http://localhost:3002, http://127.0.0.1:3002"
    ) == [
        "https://studio.example.test",
        "http://localhost:3002",
        "http://127.0.0.1:3002",
    ]


def test_parse_cors_origins_deduplicates_and_ignores_empty_entries():
    assert parse_cors_origins("https://studio.example.test/, ,https://studio.example.test") == [
        "https://studio.example.test"
    ]


@pytest.mark.parametrize(
    "value",
    [
        "*",
        "http://studio.example.test",
        "https://studio.example.test/path",
        "https://user:pass@studio.example.test",
        "https://studio.example.test?x=1",
        "https://studio.example.test#fragment",
        "not-a-url",
    ],
)
def test_parse_cors_origins_rejects_unsafe_or_malformed_origins(value):
    with pytest.raises(ValueError):
        parse_cors_origins(value)



_MCP_SERVERS = '[{"id":"docs","endpoint":"https://mcp.example.test/mcp","allowed_tools":["search"]}]'


def test_mcp_servers_require_explicit_egress_proxy():
    with pytest.raises(ValueError, match="NEXUS_MCP_EGRESS_PROXY_URL is required"):
        Settings(
            _env_file=None,
            nexus_mcp_servers_json=_MCP_SERVERS,
        )


def test_mcp_egress_proxy_accepts_explicit_http_proxy_origin():
    settings = Settings(
        _env_file=None,
        nexus_mcp_servers_json=_MCP_SERVERS,
        nexus_mcp_egress_proxy_url="http://mcp-egress.internal:3128",
    )
    assert settings.nexus_mcp_egress_proxy_url == "http://mcp-egress.internal:3128"

@pytest.mark.parametrize("proxy", [
    "https://mcp-egress.internal:65535/",
    "http://mcp-egress.internal/",
])
def test_mcp_egress_proxy_accepts_valid_origin_and_port_boundaries(proxy):
    settings = Settings(
        _env_file=None,
        nexus_mcp_servers_json=_MCP_SERVERS,
        nexus_mcp_egress_proxy_url=proxy,
    )
    assert settings.nexus_mcp_egress_proxy_url == proxy


@pytest.mark.parametrize("proxy", [
    "ftp://proxy.internal:3128",
    "http://user:pass@proxy.internal:3128",
    "http://proxy.internal:3128/path",
    "http://proxy.internal:3128?token=secret",
    "http://proxy.internal:3128#fragment",
    "http://proxy.internal:0",
    "http://proxy.internal:65536",
    "http://proxy.internal:not-a-port",
    "http://:3128",
    "http://[not-ipv6]:3128",
    "not-a-proxy",
])
def test_mcp_egress_proxy_rejects_ambiguous_or_credential_bearing_urls(proxy):
    with pytest.raises(ValueError):
        Settings(
            _env_file=None,
            nexus_mcp_servers_json=_MCP_SERVERS,
            nexus_mcp_egress_proxy_url=proxy,
        )


def test_mcp_egress_proxy_is_optional_when_mcp_is_not_configured():
    settings = Settings(_env_file=None)
    assert settings.nexus_mcp_egress_proxy_url == ""
