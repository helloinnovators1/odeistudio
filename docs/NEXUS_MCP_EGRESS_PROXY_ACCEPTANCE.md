# NEXUS MCP egress proxy acceptance matrix

Status: **deployment acceptance specification; not evidence of a deployed or tested proxy**.

This matrix supplements [NEXUS MCP outbound egress security](NEXUS_MCP_EGRESS_SECURITY.md). The application requires an explicit proxy when MCP servers are configured, but the proxy implementation and deployment network policy are separate security boundaries.

## Release gate

Keep `NEXUS_MCP_SERVERS_JSON` empty in production until every mandatory case below has a recorded result from the actual proxy and the production-equivalent API workload. A passing application unit test cannot substitute for proxy or network-policy evidence.

For every case, retain: test ID, UTC timestamp, proxy build/config digest, API workload image digest, source workload identity, requested hostname/port, resolver answer set (redacted as appropriate), policy decision, upstream connection result, and relevant sanitized logs. Never retain bearer tokens, authorization headers, private keys, or raw MCP secrets in evidence.

## Required test matrix

| ID | Scenario | Required outcome | Evidence |
|---|---|---|---|
| DNS-01 | Public hostname with only globally routable A and AAAA answers | Allow only the validated address set | Resolver and upstream socket trace |
| DNS-02 | Mixed public and private answers in one response | Deny the hostname; do not select only the public answer | Resolver fixture and deny log |
| DNS-03 | Private, loopback, link-local, multicast, reserved and unspecified IPv4/IPv6 answers | Deny every prohibited destination | Parameterized resolver test results |
| DNS-04 | IPv4-mapped IPv6 and alternate numeric address encodings | Normalize and deny prohibited destinations | Resolver/parser test results |
| DNS-05 | DNS answer changes between validation and connect | Connect only to the pinned validated address or deny; never re-resolve to an unchecked address | Controlled authoritative DNS trace and socket trace |
| DNS-06 | DNS changes on retry or pooled-connection replacement | Revalidate every new upstream connection | Retry/pool replacement trace |
| HTTP-01 | Upstream responds with 3xx to a public hostname | Deny redirect or independently revalidate destination before following | Proxy and client redirect logs |
| HTTP-02 | Redirect targets private, loopback, link-local or metadata address | Deny without opening target socket | Controlled redirect fixture and socket trace |
| CONNECT-01 | CONNECT to approved TCP 443 destination | Allow only when hostname, resolved addresses and workload policy pass | CONNECT decision log |
| CONNECT-02 | CONNECT to non-approved port or arbitrary protocol | Deny before upstream connection | Negative CONNECT tests |
| PROXY-01 | Proxy attempts to chain through another proxy | Deny chaining | Proxy configuration and connection trace |
| NET-01 | API workload attempts direct connection to configured MCP destination | Network policy denies it | Cloud/VPC firewall or Kubernetes policy evidence |
| NET-02 | API workload attempts direct connection to private and metadata ranges | Network policy denies it | Egress policy test from production-equivalent workload |
| AUTH-01 | Unauthenticated or wrong-workload-identity client reaches proxy | Deny | Identity policy test and sanitized audit |
| AUTH-02 | Authorized API workload calls a tenant-scoped MCP grant | Permit only the grant's approved server/tool scope | Tenant isolation integration trace |
| FAIL-01 | Proxy unavailable, DNS unavailable or policy service unavailable | MCP call fails closed; no direct-egress fallback | Fault-injection trace |
| FAIL-02 | Proxy returns malformed or oversized response | Client rejects within configured byte/time budgets | Response-limit test and resource measurements |
| LOG-01 | Denied request contains credentials or sensitive MCP arguments | Decision is auditable without recording secrets | Redaction test against captured logs |

## Concurrency and race tests

Run DNS-05 and DNS-06 under concurrent requests. Include at least:
- A hostname that alternates between a public address and a prohibited address.
- Two simultaneous requests where one DNS result changes while the other connection is being established.
- A pooled connection that is closed and replaced after the hostname's DNS record changes.
- Retry after connection reset while the DNS answer changes.
- IPv4 and IPv6 answers returned in different orders.

The test must assert the actual upstream peer address, not merely inspect the resolver's intended answer.

## Deployment controls

1. Provision the proxy as a separately managed service with a pinned image/build digest and reviewed policy.
2. Restrict proxy ingress to authenticated API workload identities.
3. Deny direct API egress to MCP destinations at the network layer; do not rely solely on application configuration.
4. Restrict proxy egress to approved TCP ports and apply DNS, connect, header, response-size and total-time budgets.
5. Keep proxy credentials outside the proxy URL and outside logs.
6. Monitor denied destinations, policy-service failures, proxy saturation and direct-egress policy violations.
7. Re-run the matrix after proxy, resolver, network-policy, runtime, or cluster upgrades.

## Sign-off record

Do not mark production MCP ready until the following are attached to the release record:

- [ ] Proxy implementation and immutable build identity reviewed.
- [ ] DNS resolution, full-answer validation, address pinning and reconnect revalidation tests pass.
- [ ] Redirect and CONNECT restrictions pass.
- [ ] Direct-egress denial is verified from the deployed API workload.
- [ ] Workload identity and tenant grant isolation pass.
- [ ] Proxy outage and malformed/oversized response tests fail closed.
- [ ] Sanitized audit evidence is retained.
- [ ] Independent security review accepts the evidence.

**Current disposition:** not production-approved by this document. This specification defines the acceptance evidence still required; it does not claim that a proxy exists, is deployed, or has passed these tests.
