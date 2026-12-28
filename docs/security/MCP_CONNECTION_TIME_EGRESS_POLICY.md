# MCP connection-time egress policy

## Security status

The NEXUS MCP gateway validates configured HTTPS URLs, rejects non-global IP
literals and legacy numeric host spellings, disables redirects, and does not
inherit ambient proxy settings. These are useful application-layer checks, but
they do **not** prevent DNS rebinding. A hostname that resolves to a public
address during configuration can resolve to a private or metadata address when
the HTTP client connects.

Remote MCP integrations must remain disabled unless the deployment provides
an independently enforced connection-time egress boundary. URL validation is
not a substitute for that boundary.

## Required enforcement

The egress gateway, firewall-aware transport, or service mesh used by the
deployment must:

1. Resolve every A and AAAA record immediately before connection establishment.
2. Reject the destination if any address is not globally routable. Deny loopback,
   private, unique-local, link-local, carrier-grade NAT, multicast, reserved,
   unspecified, IPv4-mapped prohibited IPv6, and cloud metadata ranges.
3. Connect only to an address from the validated resolution result. Do not
   perform a second unconstrained DNS lookup between validation and connect.
4. Preserve the original hostname for TLS SNI and certificate verification;
   validate the certificate against that hostname.
5. Repeat address validation for every new connection and every retry. Connection
   pools must not permit a hostname to be rebound to an unchecked destination.
6. Deny redirects and prohibit direct egress paths that bypass the enforcement
   point, including alternate HTTP clients and background workers.
7. Apply bounded connection/read timeouts, response-size limits, and sanitized
   security telemetry. Never log bearer tokens or full authorization headers.

A proxy is acceptable only when its operator can demonstrate all of the above.
Merely setting an HTTP proxy URL, or trusting a proxy to resolve names, is not
sufficient evidence.

## Deployment acceptance tests

Before enabling any remote MCP server in an environment, test at least:

- A public hostname resolving only to a public IPv4 address.
- A public hostname resolving only to a public IPv6 address.
- A hostname whose answer changes from public to loopback/private between
  configuration and connection.
- Mixed public and prohibited A/AAAA answers.
- DNS answers containing link-local, CGNAT, unique-local and metadata addresses.
- Redirects to private, loopback and metadata destinations.
- DNS changes during retries and after an idle pooled connection expires.
- Attempts to reach prohibited destinations through every worker/runtime path.

The test must prove that the prohibited destination receives no connection.
A unit test of URL parsing alone does not satisfy this requirement.

## Provider readiness

- **Vercel:** Do not infer connection-time destination enforcement from ordinary
  outbound HTTPS support. Enable MCP only after a verified egress gateway or
  equivalent policy is deployed and tested for the specific runtime.
- **Bluehost/cPanel:** Do not assume shared hosting exposes firewall, custom
  resolver, or sidecar controls. If the hosting plan cannot enforce the policy,
  keep remote MCP disabled or route it through a separately controlled egress
  service.
- **Namecheap:** Registrar/DNS services are not an application egress firewall.
  DNS hosting or domain registration does not satisfy this requirement.

## Release gate

NEXUS MCP remains read-only and deployment-gated. Do not enable remote MCP
servers in production until the egress enforcement design, provider-specific
configuration, adversarial DNS tests, and operational monitoring have all been
reviewed and evidenced. No provider calls or production network changes are
authorized by this document.
