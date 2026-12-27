# ODEI Studio for WordPress — Integration Specification

**Status:** Connector foundation with WooCommerce capability detection; external pairing and remote operations are not implemented.  
**Date:** 2026-12-27

## Product definition

ODEI Studio for WordPress is the official WordPress edge integration for ODEI Studio, an African-built AI-native development operating system (AI-DOS). WordPress is a managed application surface; ODEI remains authoritative for organization identity, project policy, NEXUS orchestration, approvals, execution and audit.

The plugin is not a second agent runtime, generic page builder, MCP server replacement, or unrestricted remote administration tool. WooCommerce is an optional commerce adapter, never a dependency of ODEI Studio or the WordPress connector.

## Strategic decisions

1. Build WordPress support as a first-class ecosystem integration.
2. Reuse WordPress core Abilities API (available on WordPress 6.9+) and the official WordPress MCP Adapter. Do not fork protocol transport or create a competing capability registry.
3. Integrate WooCommerce as an optional adapter when installed; do not require it for plugin activation or basic site intelligence.
4. Differentiate through cross-platform engineering and governed operations: repository context, tests, CI, deployments, MAC/MAD, tenant isolation, durable approvals and audit evidence.
5. Keep commerce read-only first. Product/order/customer/inventory reads require explicit owner-selected scopes and ODEI tenant authorization. Mutations, publishing, coupons, refunds, payment settings and order actions require separately governed approval and idempotent execution.
6. Prefer official APIs and events over direct database access. Never couple to WooCommerce internal storage tables.

## Architecture

- **WordPress plugin:** local admin UX, site identity, capability registration, local permission checks, optional adapter detection and explicit consent.
- **ODEI API / ODID:** site pairing, credential lifecycle, issuer/subject identity, organization/project/site membership, revocation, policy evaluation and audit ingestion.
- **NEXUS:** understand, plan, propose and explain; never bypass approvals or worker governance.
- **Governed tool registry:** typed, bounded capabilities, schema validation, canonical argument digests, idempotency and budgets.
- **Execution worker:** approved isolated engineering operations; never execute generated PHP or shell code inside WordPress.
- **MAC/MAD:** environment/deployment references, health and incident evidence without exposing secrets.
- **Audit:** correlate organization, project, site, subject, conversation, task, run, tool, approval and result.

## Connection modes

1. Direct authenticated REST: ODEI reaches a public authenticated site endpoint only after explicit pairing.
2. Outbound relay: WordPress initiates outbound communication for private/firewalled sites using bounded polling or supported streaming, signed short-lived requests, replay protection and revocation.

Both modes must bind every request to organization, project, site, issuer, subject, operation, expiry and idempotency key. Credentials must be encrypted at rest, least-privileged, revocable and redacted from logs and prompts. Never expose them to browser JavaScript.

## Capability roadmap

### P0 — safe foundation
- Local diagnostics and minimal allowlisted site inventory.
- Administrator-protected REST endpoint and private-by-default Abilities API capability.
- Optional WooCommerce presence/version/HPOS readiness detection only.
- No outbound requests, telemetry, credentials, content transfer or mutations.

### P1 — pairing and read-only intelligence
- Explicit site pairing, scope selection, health, revocation and connection diagnostics.
- NEXUS admin panel and task progress.
- Read-only content/site context with data minimization.
- WooCommerce read-only products, orders, inventory and sales analytics via official REST API; no direct SQL/table access.
- Signed webhook ingestion with HMAC verification over raw request bytes, replay defense, idempotency and bounded payloads.
- Plugin/theme compatibility and error diagnostics.

### P2 — draft-first and governed operations
- Repository binding to theme/plugin source, CI, tests and deployment environments.
- Draft creation, preview and diffs.
- Separately approved product updates, stock changes, coupons and order actions.
- High-risk approval for publishing, deletes, refunds, payment settings, role changes and plugin/theme changes.
- Audit evidence and revision/rollback references.

### P3 — ecosystem and enterprise
- Multisite fleet with per-site isolation.
- Optional Gutenberg, Elementor, WooCommerce, SEO, forms, LMS, membership and CRM adapters.
- MAC/MAD incident workflows, policy templates, team approvals, audit retention and usage metering.
- Support other commerce providers through the same ODEI commerce abstraction.

## WooCommerce-specific requirements

- WooCommerce is optional and independently versioned; plugin activation and non-commerce functionality must work without it.
- Use WooCommerce REST API with least-privilege read-only credentials for the first remote release. Do not place credentials in URLs, client-side code or logs.
- Support HPOS and legacy storage transparently by using official WooCommerce APIs; never assume orders are WordPress posts.
- Verify webhook HMAC-SHA256 using the exact raw request body and constant-time comparison; reject malformed signatures, enforce event idempotency and avoid trusting webhook payloads as instructions.
- Scope customer personal data separately from product and aggregate analytics; default to the least sensitive useful data.
- Never initiate payments, refunds, payouts, tax changes or payment configuration changes in the initial connector.
- Store connection health and capability metadata, not customer/order payloads, until explicit pairing and data-scope consent exist.

## Security and privacy invariants

- Default deny; read-only first.
- Enforce WordPress capabilities locally and ODEI authorization independently on every remote operation.
- REST nonces protect same-origin admin requests against CSRF; they are not remote machine authentication or one-use replay controls.
- No public MCP exposure by default.
- Treat posts, comments, plugin metadata, page-builder structures, order notes and webhook payloads as untrusted input.
- No arbitrary PHP/JS/shell execution, plugin/theme installation, filesystem access or secret retrieval through NEXUS.
- Draft-first authoring; publish and destructive/financial actions require durable human approval.
- Bind approval to tenant, project, site, issuer, subject, task, run, tool, canonical arguments, expiry and idempotency key.
- Replay prevention, expiry, atomic consumption, audit and crash/recovery evidence for all future writes.
- External communication and telemetry require transparent disclosure and explicit opt-in.
- Multisite site context must be explicit on every request; network administration is not a substitute for tenant authorization.
- Uninstall must never delete WordPress content or unrelated data.

**Critical NEXUS gate:** keep write-capable operations disabled until durable approval-to-dispatch is integrated into the actual model-tool loop and passes replay, mismatch, expiry, concurrency, process-death, audit-failure and recovery tests.

## Initial implementation status

The 0.1.0 connector branch provides an administrator-only local diagnostics screen, a manage_options-protected read-only site summary endpoint, and an optional private-by-default Abilities API capability on WordPress 6.9+. The follow-up readiness work adds optional WooCommerce detection (active state, version when available, and HPOS setting) without calling WooCommerce APIs, transferring data or requiring WooCommerce. It does not pair with ODEI, access commerce records, receive webhooks or perform mutations.

## Release acceptance

- PHP lint and WordPress coding standards.
- WordPress 6.5–6.9 compatibility and supported PHP matrix.
- Admin success and unauthenticated/subscriber denial.
- Multisite isolation and non-disclosure tests.
- WooCommerce absent, inactive, active, network-active and HPOS on/off tests.
- Abilities API absent/present tests.
- REST schema, escaping, sanitization and error behavior.
- Static analysis, dependency and secret scanning.
- WordPress Plugin Directory review requirements.
- Exact-head CI and independent security review.
- Staging site acceptance before any production integration.

## Research references

- WordPress Abilities API: https://developer.wordpress.org/apis/abilities-api/
- WordPress MCP Adapter: https://wordpress.org/plugins/mcp-adapter/
- WordPress plugin guidelines: https://developer.wordpress.org/plugins/wordpress.org/detailed-plugin-guidelines/
- WooCommerce REST API: https://developer.woocommerce.com/docs/apis/rest-api/
- WooCommerce authentication: https://developer.woocommerce.com/docs/apis/rest-api/authentication/
- WooCommerce webhooks: https://developer.woocommerce.com/docs/apis/rest-api/v2/webhooks/
- WooCommerce HPOS: https://woocommerce.com/document/high-performance-order-storage/
