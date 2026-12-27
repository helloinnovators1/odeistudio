# ODEI Studio Commerce Integration — WooCommerce

**Decision:** WooCommerce is a first-class optional integration, not a core ODEI dependency.

## Why ODEI supports it

WooCommerce extends the WordPress connector into real business workflows and gives NEXUS governed access to commerce context. It enables ODEI to help developers and agencies build, connect, inspect and operate client stores while ODEI remains the development and governance layer—not a competing store engine.

Expected ecosystem value:
- WordPress: detect and connect a WooCommerce store.
- NEXUS: explain store health, catalogues, inventory and sales; propose bounded actions.
- Growth & Advertising: correlate products, campaigns and conversion analytics.
- MAC/MAD: monitor integration health and surface operational incidents.
- Agencies: manage multiple client stores with strict per-site and per-tenant isolation.

## Capability boundaries

| Stage | Capability | Release boundary |
|---|---|---|
| P0 | Detect WooCommerce active/inactive, version when exposed, HPOS configuration | Local metadata only; no external calls |
| P1 | Products, orders, inventory and aggregate sales insights | Read-only official WooCommerce REST API; owner-selected scopes and explicit pairing |
| P1 | Webhook events | Verify HMAC-SHA256 against raw body, replay defense, idempotency, bounded payloads |
| P2 | Draft product edits, stock updates, coupons and order workflows | Proposed actions first; explicit durable approval at dispatch |
| P3 | Multi-store fleet, agency workflows and cross-platform commerce abstraction | Per-site tenant isolation, audit and policy enforcement |

## Engineering requirements

1. WooCommerce remains optional. The ODEI plugin must work when WooCommerce is absent, inactive or network-activated.
2. Use official WooCommerce REST APIs and webhooks. Do not query WooCommerce tables directly or assume orders are stored as WordPress posts.
3. Support High-Performance Order Storage (HPOS) and legacy storage through WooCommerce APIs.
4. Start with read-only API credentials and least privilege. Never expose keys in browser JavaScript, query strings, prompts or logs.
5. Verify webhook signatures over the exact raw request body with constant-time comparison; reject invalid signatures and deduplicate events.
6. Minimize customer personal data. Product and aggregate analytics scopes must not silently grant customer/order detail access.
7. Do not automate payment capture, refunds, payouts, tax settings or payment configuration in the initial release.
8. Every remote operation is bound to ODEI organization, project, site, issuer, subject, task/run, tool, canonical arguments, expiry and idempotency key.
9. NEXUS write-capable tools remain disabled until the durable approval-to-dispatch and crash-recovery security gate passes.

## Current implementation versus planned

Implemented on the connector workstream: local WordPress plugin foundation, admin-only diagnostics, protected read-only site summary, private-by-default WordPress Ability, and local WooCommerce presence/version/HPOS detection. Detection checks the active plugin list (including network activation on multisite) and the HPOS configuration flag only; it does not call WooCommerce APIs or expose products, orders, customers or payment data.

Not yet implemented: site pairing, credential storage, remote WooCommerce REST calls, product/order/customer data ingestion, webhook receiver/signature validation, commerce analytics, NEXUS commerce tools, write operations, real WordPress runtime acceptance and production deployment.

## Acceptance tests

- Plugin works without WooCommerce.
- Detects inactive and active WooCommerce without fatal errors.
- Correctly reports network activation in multisite.
- Reports HPOS enabled/disabled without requiring WooCommerce classes.
- No product, order, customer or payment data is exposed by local diagnostics.
- REST endpoint and Ability remain administrator-protected and non-public for MCP.
- No outbound network call occurs before explicit pairing.
- Future webhook tests cover invalid signature, body tampering, replay, duplicate delivery and oversized payloads.
