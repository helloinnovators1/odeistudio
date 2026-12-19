# Hosting and Infrastructure Provider Integrations

## Scope
The MAC centrally manages supported hosting and infrastructure providers, including Vercel, Namecheap, Bluehost, and other hosting, cloud, registrar and DNS services. Each provider remains a separate adapter and authorization boundary inside the unified MAC experience. See [MAC Universal Deployment Readiness](MAC_UNIVERSAL_DEPLOYMENT_READINESS.md) for the canonical architecture.

## Initial provider candidates
- Vercel: frontend hosting, project/deployment metadata, environment metadata, domains and supported deployment operations through its dedicated adapter.
- Namecheap: domain registrar, DNS and supported hosting/account functions.
- Bluehost: supported hosting/account/domain functions; capability depends on product and account/API access.
- cPanel / WHM: separate hosting-control-panel adapter for accounts that expose documented UAPI/WHM APIs and grant least-privilege tokens.
- AWS: cloud resources, networking, compute, storage and deployment services.
- Google Cloud: cloud resources, networking, compute and deployment services.
- DigitalOcean: droplets, app platform, databases, DNS and related resources where available.
- Cloudflare: DNS, zones, SSL/TLS, security and edge services.
- Additional providers: Render, Fly.io, Railway, Azure and other vendors where their exact API, product and plan support the required operations.

These are candidate integrations, not claims that every operation is currently implemented or that every product tier exposes a public API. Verify each provider's current official API, authentication model, terms, scopes and product-specific limitations before implementation.

## Adapter design
Define a provider adapter interface with methods/capabilities such as connect, validateConnection, listAccounts, listProjects, listDeployments, getDeployment, configureBuild, listEnvironmentVariables, setEnvironmentVariable, deploy, rollback, getLogs, listDomains, manageDnsRecord and getSslStatus. Implement only methods genuinely supported by each provider; return explicit unsupported-capability responses otherwise.

Provider adapters must expose capabilities before operations are offered. Vercel must retain its own adapter boundary while appearing in the same MAC catalogue, deployment-readiness view, audit trail and approval lifecycle as other providers.

## Disconnected readiness
MAC must support repository and deployment preflight without any connected provider account. It should validate build configuration, service topology, runtime/worker requirements, environment-key inventory (never values), secret-reference requirements, database transaction/backup assumptions, identity configuration, DNS/TLS plans, CI evidence and rollback/restore gates.

A disconnected provider can participate in planning, but account-dependent checks must remain blocked or unknown. The UI must never fabricate live account, region, plan, pricing, DNS, credential or service-health evidence.

## Security
Use OAuth or scoped API tokens where available; prefer short-lived credentials. Store credentials in the secret vault, not browser storage or MongoDB plaintext. Require explicit consent and least-privilege scopes. Log actor, tenant, provider, resource, action, timestamp, outcome and provider request ID, while redacting credentials.

Never ask users to paste provider passwords or tokens into chat. Store only opaque vault references and safe connection metadata. Validate credentials server-side and confirm actual account scopes before showing a connection as healthy.

## Operational safeguards
- Preview changes before applying them to production.
- Require confirmation and, for high-risk actions, a second approver.
- Use idempotency keys and provider request IDs where supported.
- Respect provider rate limits and retry-after guidance.
- Verify provider state after writes instead of assuming success.
- Detect configuration drift and surface sync failures.
- Maintain provider-specific recovery procedures.
- Do not execute privileged provider writes directly from NEXUS; route approved plans through the dedicated MAC deployment worker.
- Never mark a queued attempt as deployed or successful without provider-side verification.
