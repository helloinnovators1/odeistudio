# NEXUS MCP outbound egress security

NEXUS MCP integrations are deployment-owned HTTPS endpoints. Endpoint URL validation, disabled redirects, bounded responses, read-only tool annotations and argument validation are necessary but do **not** prevent DNS rebinding by themselves.

## Mandatory production proxy

When `NEXUS_MCP_SERVERS_JSON` contains one or more servers, configure `NEXUS_MCP_EGRESS_PROXY_URL` with an explicitly managed HTTP or HTTPS forward proxy. API startup fails closed when MCP servers are configured without this proxy. The API's MCP HTTP client has environment proxy discovery disabled and sends requests only through this configured proxy.

The proxy is a security boundary, not a generic relay. Its policy must:

- Resolve the requested hostname itself at connection time and validate **every** A and AAAA answer before opening an upstream socket.
- Reject loopback, private, link-local, multicast, reserved, unspecified, IPv4-mapped private IPv6, and cloud metadata destinations.
- Pin the validated address for the lifetime of the upstream connection; do not perform a second unvalidated DNS lookup.
- Revalidate every new connection, including retries and pooled-connection replacement.
- Deny redirects or ensure redirect destinations are independently revalidated; the MCP client also disables HTTP redirects.
- Restrict CONNECT to approved destination ports (normally TCP 443), deny arbitrary protocols, and prevent proxy chaining.
- Apply connection, header, response-size, and time limits; log policy decisions without logging credentials or MCP payload secrets.
- Be reachable only from trusted API workloads and require authenticated workload identity or equivalent network controls where supported.

A proxy URL setting alone does not prove that these policies are deployed. Network policy must also deny direct API egress to MCP destinations so a future client regression cannot bypass the proxy.

## Configuration

Set `NEXUS_MCP_EGRESS_PROXY_URL` to the forward-proxy origin, for example `http://mcp-egress.internal:3128`. Do not put proxy credentials in this URL; use the deployment's secret-management and workload-identity mechanism. Keep `NEXUS_MCP_SERVERS_JSON` empty until the proxy policy and network egress restrictions have been independently tested.

## Acceptance evidence required

Before enabling MCP integrations in production, retain evidence for:

1. Public hostname resolution and mixed public/private DNS answer rejection.
2. DNS rebinding between validation and connection, including retry and connection-pool replacement.
3. IPv4, IPv6, IPv4-mapped IPv6, loopback, link-local, metadata and alternate numeric address encodings.
4. Redirect, CONNECT, proxy chaining and direct-egress denial.
5. Proxy outage and policy-denial fail-closed behavior.
6. API workload authentication and tenant-specific authorization for MCP credentials.

This application change enforces proxy configuration and routes the production client through it. It does not implement the proxy itself or claim the proxy policy is already deployed.
