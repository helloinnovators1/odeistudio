# ODEI Studio for WordPress — Integration Specification

**Status:** Initial architecture and connector foundation  
**Date:** 2026-12-26  
**Implementation branch:** `feat/odei-wordpress-connector-foundation-20261226`

## Product definition

ODEI Studio for WordPress is the official WordPress edge integration for the ODEI Studio AI-native development operating system. WordPress is a managed application surface; ODEI remains the authority for organization identity, project policy, NEXUS orchestration, approvals, execution and audit.

The plugin is not a second agent runtime, a generic page builder, an MCP server replacement, or an unrestricted remote administration tool.

## Strategic research findings

1. WordPress 6.9 introduced the Abilities API: a registry of typed, discoverable capabilities with JSON Schema input/output contracts and permission callbacks. It is the preferred native capability contract when available.
2. The WordPress MCP Adapter bridges Abilities to MCP transports and is separately maintained by the WordPress AI team. It supplies protocol interoperability, not an agent, business workflow or governance layer. ODEI should integrate with it rather than fork or duplicate it.
3. WordPress plugin distribution requires GPL-compatible licensing, human-readable source, meaningful local functionality, transparent external-service behavior and explicit consent for external data transfer. No arbitrary code execution or hidden telemetry.
4. WooCommerce provides a versioned REST API and webhook mechanism; commerce support belongs in an optional adapter with separate least-privilege scopes and transaction-risk controls.
5. Multisite must be treated as multiple site security boundaries, not as one unrestricted network context.

## Architecture

- WordPress plugin: local UI, site capability registration, local capability enforcement, outbound connector lifecycle and minimal event delivery.
- ODEI API: site pairing, credential lifecycle, ODID identity, organization/project/site authorization, policy evaluation, task correlation and audit ingestion.
- NEXUS: plan and explain proposed work; never directly bypass approval or worker governance.
- Governed tool registry: typed, bounded site operations with explicit capability identifiers and schema validation.
- Execution worker: only for approved operations that need isolated execution; WordPress plugin must not execute generated code.
- MAC/MAD: integration configuration references, health, delivery status and incident visibility without exposing secret values.

## Connection modes

1. Direct authenticated REST/MCP: ODEI calls a site endpoint only when reachable and explicitly paired.
2. Outbound relay: plugin polls or maintains an outbound channel to ODEI for private/firewalled hosting. This must use bounded polling or a supported streaming transport, signed short-lived requests, replay protection and revocation.

Both modes must bind every request to ODEI organization, project, site, issuer, subject, operation, expiry and idempotency key.

## Capability model

### P0 — safe foundation
- Site pairing and revocation (future; not in 0.1.0).
- Site identity and minimal technical diagnostics.
- Read-only site inventory with explicit field allowlists.
- Health and compatibility reporting.
- Admin-side NEXUS panel (future).
- Task progress and evidence display (future).

### P1 — governed authoring
- Create content as draft.
- Preview proposed content and diffs.
- Human review and approval.
- Publish/update only through a durable ODEI approval-to-dispatch path.
- Audit evidence and rollback/revision references.

### P2 — extensions
- Gutenberg/Block Editor adapter.
- Optional Elementor adapter.
- WooCommerce read-only analytics, then separately approved mutations.
- SEO, forms, LMS, membership and CRM adapters.
- Multisite fleet management.
- MCP Adapter interoperability.

## Security invariants

- Default deny. Read-only first.
- WordPress capability checks at every local operation and ODEI policy checks at every remote operation.
- Never treat a REST nonce as remote machine authentication.
- Never expose credentials in JavaScript, rendered HTML, logs or REST responses.
- No public MCP exposure by default.
- Treat posts, pages, comments, plugin descriptions, metadata and tool output as untrusted prompt content.
- No arbitrary PHP/JS/shell execution, plugin/theme installation or filesystem writes through NEXUS.
- Draft-first authoring; publish and destructive actions require durable human approval.
- Site, tenant, project, user, task, run, tool and canonical argument binding on approval.
- Replay prevention, expiry, idempotency, audit and crash/recovery evidence for any future writes.
- External communication is opt-in, documented and data-minimized.
- Uninstall must never delete WordPress content. Delete only ODEI-owned data after an explicit retention policy is defined.

**NEXUS release gate:** write-capable operations remain disabled until the existing durable approval-to-execution path is connected to the actual model-tool loop and passes replay, mismatch, expiry, concurrency, process-death, audit-failure and recovery tests.

## Initial implementation

Version 0.1.0 is local-only. It provides:
- Administrator-only status screen.
- Administrator-protected read-only site summary REST endpoint.
- Optional private-by-default Abilities API registration on WordPress 6.9+.
- No outbound requests, telemetry, credential storage, content writes, MCP public exposure or remote execution.

## Release acceptance

- PHP lint and WordPress coding standards.
- WordPress 6.5, 6.6, 6.7, 6.8 and 6.9 compatibility tests; current supported PHP matrix.
- Authenticated admin success and unauthenticated/subscriber denial.
- Multisite isolation and non-disclosure checks.
- Abilities API absent/present tests.
- REST schema, escaping, sanitization and error behavior.
- Static analysis, dependency and secret scanning.
- WordPress Plugin Directory review requirements.
- Exact-head CI and independent security review.
- Separate staging site acceptance before any production integration.

## Research references

- WordPress Abilities API: https://developer.wordpress.org/apis/abilities-api/
- Abilities API getting started: https://developer.wordpress.org/apis/abilities-api/getting-started/
- WordPress MCP Adapter announcement: https://developer.wordpress.org/news/2026/02/from-abilities-to-ai-agents-introducing-the-wordpress-mcp-adapter/
- WordPress MCP Adapter plugin: https://wordpress.org/plugins/mcp-adapter/
- WordPress plugin guidelines: https://developer.wordpress.org/plugins/wordpress.org/detailed-plugin-guidelines/
- WordPress plugin developer FAQ: https://developer.wordpress.org/plugins/wordpress-org/plugin-developer-faq/
- WooCommerce REST API: https://developer.woocommerce.com/docs/apis/rest-api/
- WooCommerce authentication: https://developer.woocommerce.com/docs/apis/rest-api/authentication/
- WooCommerce webhooks: https://developer.woocommerce.com/docs/apis/rest-api/v2/webhooks/
