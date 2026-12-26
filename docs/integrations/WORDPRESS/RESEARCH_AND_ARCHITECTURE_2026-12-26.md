# ODEI Studio for WordPress — Global Research and Architecture

**Research date:** 2026-12-26  
**Status:** Research / proposed architecture; no production integration is implied.  
**Product identity:** ODEI Studio / NEXUS. This is an ODEI ecosystem integration, not a separate orchestration platform.

## Executive decision

Build **ODEI Studio for WordPress** as a first-class, independently packaged WordPress integration. The WordPress plugin is a secure site-side connector and administration experience. ODEI remains authoritative for ODID identity, tenant/project policy, NEXUS planning, governed tool routing, approvals, durable execution, audit evidence, MAC configuration and MAD operations.

Do not build a competing generic MCP adapter. Integrate with WordPress Core's Abilities API (WordPress 6.9+) and the canonical WordPress MCP Adapter plugin when installed and compatible. ODEI's differentiated value is governed cross-platform engineering and business workflows—not merely exposing WordPress endpoints to an LLM.

**Recommended initial release:** pair site → inspect bounded site metadata → discover permitted abilities → create a NEXUS task/plan → prepare a draft or change proposal → obtain approval → execute a narrowly scoped operation → verify resulting state → persist audit evidence.

**Initial security posture:** read-only by default; draft creation only under bounded local policy; all live writes require ODEI approval and WordPress capability checks; destructive, privileged, code-execution, plugin-installation, payment and user-role changes disabled.

## 1. Research scope and method

This investigation covers:
- WordPress Core extensibility, REST, Abilities API, MCP and admin UX.
- Plugin Directory licensing, privacy, external-service and executable-code restrictions.
- WordPress and WooCommerce security boundaries.
- WooCommerce REST, webhooks and High-Performance Order Storage (HPOS).
- Multisite tenancy and hosting compatibility.
- Current AI/agent competitors and adjacent products.
- ODEI ecosystem fit, integration boundaries, security threat model, phased roadmap and release acceptance.

Primary-source-first references are listed at the end. Vendor product pages are useful for capability mapping but are marketing claims, not independent performance evidence. Market share, install counts and plan availability can change and must be rechecked before launch.

## 2. WordPress platform findings

### 2.1 Abilities API

WordPress 6.9 introduced the Abilities API. It registers discrete, namespaced capabilities with labels, descriptions, input/output JSON Schemas, categories, execution callbacks and permission callbacks. The API is intended to make functionality discoverable and executable across PHP, JavaScript, REST and agent integrations.

Implementation implications:
- Register ODEI abilities on `wp_abilities_api_init`.
- Use an ODEI namespace, e.g. `odei/read-site-summary`, `odei/list-content`, `odei/create-draft`.
- Define explicit input and output schemas; validate at the WordPress boundary and again in ODEI.
- Declare minimum `required_capabilities`; use input-aware `permission_callback` checks for object-level authorization.
- Return structured `WP_Error` failures, not raw exception details.
- Keep all abilities non-public/non-exposed unless intentionally enabled. Discovery visibility is not authorization.
- Use `meta.public` and channel-specific exposure settings deliberately; do not expose privileged operations merely because MCP is active.

Compatibility: Abilities API is unavailable before WordPress 6.9. Decide whether the first release requires 6.9+ or supports a REST-only compatibility mode. Recommended: support a read-only REST fallback on older WordPress versions only if that can be tested and maintained; gate Abilities/MCP features explicitly.

### 2.2 Canonical MCP Adapter

The official WordPress MCP Adapter bridges registered Abilities to MCP tools, resources and prompts. It supports HTTP and STDIO transports, multiple MCP servers and custom extension points. It became a canonical WordPress.org plugin in October 2026. The current directory listing observed during research reports version 0.7.4, 100,000+ active installations, WordPress 6.9+ and PHP 7.4+; verify current figures and compatibility before release.

Decision:
- Treat `WordPress/mcp-adapter` as the canonical dependency/integration target.
- Do not fork or vendor its implementation.
- Do not assume the adapter is installed, enabled, authenticated, or configured to expose every ability.
- Feature-detect API classes/functions and adapter availability; provide graceful diagnostics.
- Keep ODEI's own authenticated connector/API independent of MCP availability.
- Test against pinned supported adapter versions and the current release; track breaking changes.
- Never confuse an MCP tool being discoverable with permission to execute it.

The old `Automattic/wordpress-mcp` repository is deprecated/archived. Do not use it for new work.

### 2.3 REST API and authentication

WordPress REST API cookie authentication plus REST nonces is appropriate for requests initiated inside an authenticated WordPress admin session. It is not a general-purpose server-to-server OAuth system. Application Passwords are useful for HTTPS API integrations but are long-lived credentials and should not be casually embedded or treated as an ODEI user session.

Recommended design:
- Pairing starts from a logged-in WordPress administrator with a REST nonce and an explicit user action.
- ODEI issues a short-lived, one-time pairing challenge bound to a specific ODEI organization/project and WordPress site identity.
- Complete pairing using a proof-of-possession exchange; issue a site-scoped, revocable credential with minimum scopes.
- Store credential material encrypted at rest using WordPress-supported facilities where possible; never expose secrets in HTML, logs, REST responses, analytics or support diagnostics.
- Prefer asymmetric signing or rotating scoped tokens for outbound events; define rotation and revocation.
- Use HTTPS only. Validate audience, issuer, timestamps, nonce, request body digest, site ID, organization, project, capability and idempotency key.
- Distinguish the WordPress operator identity from the ODEI actor identity. Record both.
- Admin UI requests use WordPress nonces and capability checks; remote API calls use the dedicated pairing credential and ODEI's server-side authorization.
- Avoid using a shared administrator Application Password as a shortcut.

### 2.4 Plugin Directory constraints

The WordPress.org Plugin Directory requires GPL-compatible licensing (GPLv2 or later is recommended), human-readable source, meaningful functionality, transparent external-service use and privacy consent. The guidelines prohibit arbitrary code insertion/execution and plugins that download or execute code from external systems. They also prohibit undocumented external calls/tracking and license-only SaaS services with no substantive remote functionality.

Implications:
- License the plugin GPLv2-or-later unless counsel approves another GPL-compatible option.
- Bundle reviewed dependencies locally and document third-party licenses.
- Disclose the ODEI cloud service, data flows, purposes, retention and links to Terms/Privacy in `readme.txt`.
- Make outbound communication opt-in during pairing, with clear consent and a disconnect path.
- Do not ship a remote code editor, arbitrary PHP/JS execution, remote plugin installer or agent-written executable code runner.
- Remote service must provide real functionality (NEXUS planning, site intelligence, governed workflows, audit/monitoring), not only license validation.
- Use WordPress.org's update mechanism for directory-listed free plugin updates; do not override the built-in updater.
- Submit a complete `readme.txt`, tested stable build and Plugin Check evidence.
- Ask Plugin Review for guidance before relying on borderline management-service patterns.

A managed service may interact with the site, but plugin-directory guidance restricts how executable software is pushed into the site. Keep deployments/code changes outside the plugin's runtime and require a separately governed deployment channel.

## 3. Competitive landscape and differentiation

### 3.1 Direct and adjacent competitors

| Product | Verified positioning from public product material | Implication for ODEI |
|---|---|---|
| WordPress MCP Adapter | Canonical MCP server/transport layer that exposes registered Abilities | Integrate; do not duplicate protocol plumbing |
| Elementor | Visual WordPress builder with AI generation, editable layouts and Elementor MCP integration | Do not compete on page-builder features; interoperate with Elementor and native editors |
| Jetpack AI / AI agents | Connects ChatGPT/Claude and other MCP agents to WordPress for content, design and site operations; permission choices | Content editing and generic AI operations are already crowded |
| 10Web | Agentic AI site/store/app builder with WordPress backend, AI editor and managed hosting | Avoid positioning as another prompt-to-website generator |
| WooCommerce ecosystem | Mature REST API, webhooks and commerce extension platform | Offer governed store operations and cross-platform engineering, not a new commerce engine |

### 3.2 Competitive conclusion

The initial idea of "AI chat inside WordPress" is not sufficiently differentiated. Elementor, Jetpack and 10Web already advertise AI content/design and agentic site management. WordPress MCP now standardizes agent access.

ODEI should differentiate with:
1. Cross-repository + live-site engineering context: connect a WordPress installation to its theme/plugin repositories, deployment environment and ODEI project.
2. Governed end-to-end lifecycle: understand → plan → approve → execute → test → verify → evidence, with durable recovery.
3. Tenant-aware multi-site governance across multiple WordPress installs and environments.
4. Developer-grade diagnosis: plugin/theme compatibility, dependency/security posture, logs/health signals, performance and regression testing.
5. Integration with ODEI MAC/MAD, execution workers, repository intelligence and audit.
6. Provider/model portability through ODEI's existing provider registry, not WordPress-specific model lock-in.

## 4. Product definition and capability map

Product name: **ODEI Studio for WordPress**.  
Agent experience: **NEXUS for WordPress**.  
Connector package: `packages/integrations/wordpress/plugin`.

### P0 — first useful release
- Secure site pairing, site identity, disconnect, credential rotation/revocation.
- Connection and compatibility diagnostics.
- Bounded site summary: WordPress/PHP/database versions, active theme, plugin inventory, environment classification, multisite indicator; redact paths, secrets and personal data.
- Read-only content inventory with pagination and field allowlists.
- Read-only plugin/theme metadata and health checks.
- NEXUS chat/task launch in the admin, or a secure deep link to ODEI Studio if embedded UI is not ready.
- Plan and change proposal presentation.
- Draft-only content creation (posts/pages) after approval policy.
- Audit trail and task status.

### P1 — controlled engineering
- Abilities API registrations and optional MCP Adapter interoperability.
- Draft editing, preview links, revision capture and rollback support.
- Theme/plugin repository linking and code-intelligence handoff.
- Compatibility and vulnerability diagnostics (metadata only; no silent updates).
- Controlled plugin/theme update proposals with backup/restore evidence, but execution remains a separate approval workflow.
- WooCommerce read-only products/orders/reports and webhook ingestion.
- Site health/performance signals.

### P2 — business and enterprise
- WooCommerce bounded operations with explicit order/product scopes.
- Multisite network/site hierarchy and policy inheritance.
- Agency/managed-service multi-customer console.
- MAC environment and deployment integration; MAD telemetry and incident dashboards.
- Scheduled audits and approved recurring automations.
- Builder-specific adapters for Elementor, Gutenberg, supported form/SEO/LMS/CRM plugins.

### Explicitly out of scope for initial releases
- Arbitrary PHP/JavaScript/shell execution.
- Autonomous publishing or destructive writes.
- Installing/updating plugins or themes without separate reviewed workflows.
- Payment capture/refunds, payout settings, user/role changes, secrets changes.
- Direct database write access.
- Replacing Elementor, Gutenberg, WooCommerce, Jetpack or MCP Adapter.
- A second orchestration engine or a new agent framework.

## 5. Target architecture

```
WordPress Admin UI (PHP + local JS)
        |
        +-- Local REST routes / nonce / WP capabilities
        |
ODEI WordPress Connector
  - pairing + scoped credential
  - site identity + environment fingerprint
  - data minimization + redaction
  - ability registry + permission callbacks
  - outbound event/webhook sender
  - audit correlation + idempotency
        |
        +---- WordPress Core REST / Abilities API
        +---- optional canonical MCP Adapter
        +---- optional WooCommerce REST / webhooks
        |
Outbound HTTPS (preferred; no inbound port requirement)
        |
ODEI API
  - ODID actor / organization / project / site binding
  - NEXUS plan and governed tool routing
  - approval and durable execution lifecycle
  - repository intelligence / worker / verification
  - MAC policies / MAD telemetry / audit evidence
```

### Trust boundaries
- WordPress is authoritative for local WordPress capabilities and object access.
- ODID is authoritative for ODEI identity and organization membership.
- ODEI policy is authoritative for whether a requested operation may be proposed or dispatched.
- The NEXUS execution worker is the only execution plane for supported operations; no agent model directly receives site credentials.
- The plugin is a constrained connector, not an autonomous code runner.
- MCP is a protocol adapter, not a trust or authorization boundary.

### Pairing sequence
1. Admin opens ODEI > Connect and explicitly initiates pairing.
2. Plugin requests a short-lived challenge from ODEI using authenticated admin session and site metadata.
3. ODEI user completes organization/project/site association and grants requested scopes.
4. Plugin receives a short-lived pairing completion token; server exchanges it for a site-scoped credential.
5. ODEI verifies site proof, binds site ID to tenant/project, records issuer/subject and policy version.
6. Plugin stores encrypted credential; tests outbound connection and reports exact granted scopes.
7. Admin can revoke locally; ODEI can revoke centrally. Disconnect deletes local credentials and disables event delivery.

### Event flow
- WordPress events are allowlisted, minimized, queued and signed.
- Each event includes unique event ID, site ID, event type, created time, schema version, payload digest and signature.
- ODEI verifies signature, freshness, nonce/idempotency and site/tenant binding.
- Event delivery uses bounded retries and dead-letter visibility; no unbounded synchronous external network calls during page rendering.

## 6. Security threat model

| Threat | Required controls | Acceptance tests |
|---|---|---|
| Unauthorized site pairing | One-time challenge, admin capability, user intent, expiry | Expired/replayed challenge, non-admin pairing denied |
| Cross-tenant/site access | Immutable site/tenant binding, scoped credential | Cross-org/site ID substitution denied |
| WordPress privilege escalation | `current_user_can`, object-level checks, minimum capabilities | Author cannot edit another author's protected content |
| MCP discovery leak | Opt-in exposure, ability-specific permissions | Hidden abilities not discoverable/callable |
| Prompt injection in content | Treat posts/comments/plugin output as untrusted data; no policy instructions from content | Adversarial page/comment cannot widen scopes |
| SSRF / endpoint abuse | Fixed allowlisted ODEI origins, strict URL validation, no user-controlled callback URL | Private IP/redirect/DNS rebinding tests |
| Credential theft | Encryption, no frontend exposure, redacted logs, rotation | DB dump/log/REST response contains no secret |
| Replay / duplicate execution | Timestamp, nonce, digest, idempotency and durable dispatch intent | Replay and concurrent duplicate delivery tests |
| Forged webhook | HMAC/signature verification and secret rotation | Tampered body/signature denied |
| Unsafe HTML/content | WordPress KSES/sanitization and late output escaping | Stored/reflected XSS regression suite |
| Arbitrary code execution | No eval, shell, PHP include from remote, remote executable download | Static scan and malicious payload tests |
| Destructive change | Human approval, explicit diff, snapshot/restore plan | Delete/role/payment actions unavailable in P0 |
| Sensitive data exposure | Field allowlists, redaction, explicit scopes and consent | PII/secret redaction fixtures |
| Worker crash/uncertain outcome | Durable ODEI approval-to-dispatch and idempotent site operation | Kill/restart/uncertain-side-effect recovery |
| Plugin incompatibility | Feature detection, supported matrix, fail-closed diagnostics | WP/PHP/WooCommerce matrix |

**Critical ODEI gate:** the existing NEXUS approval-to-execution lifecycle is not yet fully connected to the live model-tool dispatch loop. The WordPress plugin must not introduce write-capable tools until ODEI's durable, atomic, restart-safe approval consumption and recovery acceptance is complete. This is a hard dependency, not something to work around in PHP.

## 7. WooCommerce-specific engineering

- Use official WooCommerce REST API v3 for supported resources.
- Use official webhooks for events; verify HMAC-SHA256 signatures over the raw request body.
- Respect order/customer/product scopes and redact personal/payment data.
- Support High-Performance Order Storage through WooCommerce CRUD APIs; do not query `wp_posts`/`wp_postmeta` directly for order records.
- Declare HPOS compatibility only after tests with HPOS enabled and compatibility mode states.
- Treat refunds, payment operations, payout/payment settings and customer PII as high-risk and excluded from P0.
- Verify WooCommerce plugin presence/version and gracefully disable extension modules when absent.

## 8. Multisite and hosting strategy

WordPress Multisite shares user accounts but keeps site content in per-site tables. Network admin rights must not silently imply ODEI-wide cross-tenant rights.

Design:
- Distinct immutable ODEI site ID for each WordPress blog/site.
- Network ID plus blog ID mapping; separate per-site scope and event streams.
- Explicit network-admin opt-in to connect multiple sites.
- Policy inheritance can narrow permissions; child site cannot widen parent/ODEI grants.
- Test subdirectory, subdomain and mapped-domain networks.
- Support outbound-only relay for private/firewalled sites; do not require an inbound firewall port.
- Test managed hosts, reverse proxies, caching, WAFs, cron reliability, low-resource shared hosting and disabled loopback requests.
- Avoid long blocking HTTP requests; use Action Scheduler only if dependency is present and compatible, otherwise WordPress cron with bounded jobs and visible retry state.

## 9. Privacy and data governance

- Pairing must explain what data leaves the site, why, which ODEI service receives it, retention, deletion and subprocessors.
- No telemetry or external requests before explicit consent.
- Minimize content transfer: excerpts, IDs and hashes before full content; user-configurable data classes.
- Never transmit passwords, API keys, payment card data, auth cookies or private user metadata.
- Offer per-category scopes (site metadata, content, users, commerce, events) and a clear disconnect/revoke function.
- Define data retention and deletion for site snapshots, conversation context, audit logs and webhook queues.
- Provide privacy policy text and WordPress personal-data exporter/eraser integration where applicable.
- External-service and terms/privacy disclosures must be in `readme.txt`.

## 10. Repository and package structure

```
packages/integrations/wordpress/
  plugin/
    odei-studio.php
    readme.txt
    uninstall.php
    includes/
      class-plugin.php
      class-compatibility.php
      class-pairing.php
      class-credentials.php
      class-api-client.php
      class-site-identity.php
      class-permissions.php
      class-abilities.php
      class-events.php
      class-audit.php
      class-redaction.php
      class-admin.php
      class-rest-controller.php
      class-woocommerce.php
    admin/
      src/
      build/
    languages/
  tests/
    phpunit/
    integration/
    security/
    fixtures/
  docs/
    API_CONTRACT.md
    THREAT_MODEL.md
    COMPATIBILITY.md
    PRIVACY_AND_DATA_FLOWS.md
  composer.json
  package.json
  phpunit.xml.dist
  .wp-env.json
```

Prefer WordPress APIs over direct SQL. Use Composer autoloading only for bundled, license-compatible dependencies; avoid dependency conflicts with MCP Adapter and other plugins. Keep the admin UI assets bundled locally for Plugin Directory compliance.

## 11. API contract proposal

Initial ODEI API routes (names are proposals, not implemented contracts):
- `POST /api/v1/integrations/wordpress/pairing-challenges`
- `POST /api/v1/integrations/wordpress/pairing-completions`
- `POST /api/v1/integrations/wordpress/sites/{site_id}/heartbeat`
- `GET /api/v1/integrations/wordpress/sites/{site_id}/capabilities`
- `POST /api/v1/integrations/wordpress/sites/{site_id}/events`
- `GET /api/v1/integrations/wordpress/sites/{site_id}/tasks/{task_id}`
- `POST /api/v1/integrations/wordpress/sites/{site_id}/proposals`
- `POST /api/v1/integrations/wordpress/sites/{site_id}/proposals/{proposal_id}/approvals`

Contract requirements:
- Versioned JSON schemas and strict unknown-field rejection for sensitive requests.
- Idempotency key and request digest on mutation-like calls.
- Explicit tenant/project/site/actor binding; never trust these IDs solely from client payload.
- Stable error codes, correlation IDs and redacted diagnostics.
- No endpoint dispatches a write until the NEXUS durable approval gate passes.
- OpenAPI schemas generated from server contracts and shared test fixtures; do not independently hand-maintain incompatible PHP/TypeScript definitions.

## 12. Delivery roadmap and gates

### Phase 0 — specification (this document)
Deliver architecture, security model, API contracts, compatibility policy, competitor analysis and decision record.

### Phase 1 — read-only connector foundation
- PHP plugin scaffold and WordPress admin settings.
- Compatibility checks and safe diagnostics.
- Pair/revoke/heartbeat.
- Site identity and read-only site summary.
- No content write abilities.
Gate: PHP unit tests, WordPress integration tests, nonce/capability tests, tenant/site isolation, Plugin Check.

### Phase 2 — NEXUS read-only workflow
- Admin panel/deep link.
- Site context retrieval with redaction.
- Task planning, status, citations/evidence.
- No write-capable model tools.
Gate: authenticated staging end-to-end; adversarial content and cross-tenant tests.

### Phase 3 — draft proposal workflow
- Draft creation only after durable ODEI approval gate is accepted.
- Change diff/preview and WordPress revision linkage.
- Explicit owner confirmation before save/publish.
Gate: replay, expiry, mismatch, concurrency, process death, recovery and audit-failure tests.

### Phase 4 — MCP interoperability
- Optional MCP Adapter integration and ability registration.
- Per-ability public exposure and permission callback tests.
- Version matrix and graceful fallback.
Gate: MCP auth/discovery/execution tests; no implicit public abilities.

### Phase 5 — WooCommerce and multisite
- Read-only store data, signed events, HPOS support.
- Per-site identity and policy.
Gate: WooCommerce HPOS matrix, PII minimization, webhook replay tests, multisite isolation.

### Phase 6 — advanced engineering and enterprise
- Repository linkage, dependency diagnostics, approved update proposals, MAC/MAD dashboards, agency controls.
Gate: backup/restore, deployment approval, worker recovery, audit and operational acceptance.

## 13. Definition of done

The plugin is not complete or production-ready until:
1. Clean install/upgrade/rollback/uninstall works on supported WordPress/PHP versions.
2. Plugin Check and WordPress.org readme validation pass.
3. All external data flows are disclosed and consented.
4. Site pairing and revocation are tested end-to-end.
5. WordPress capability and object-level permission checks are tested.
6. ODEI tenant/project/site isolation is tested against adversarial IDs.
7. Abilities are schema validated and default to non-public exposure.
8. MCP Adapter integration works only when explicitly installed/enabled and is version tested.
9. No arbitrary code execution or remote executable update path exists.
10. WooCommerce HPOS and webhook signatures are tested before commerce claims.
11. Multisite boundaries are tested before multisite support claims.
12. Exact-head CI, security scans and independent review are recorded.
13. Staging operations, monitoring, recovery and rollback evidence exist.
14. User-facing privacy, terms, data retention and support documentation is published.

## 14. Open research questions

- Minimum supported WordPress and PHP versions: require 6.9+ for Abilities, or maintain a REST-only fallback?
- Should the plugin embed a NEXUS panel or deep-link to ODEI Studio for the first release?
- What pairing mechanism best matches ODID's current OAuth/PKCE implementation and production identity provider?
- Which site-level operations have stable WordPress APIs across builders and managed hosts?
- Which MCP Adapter versions/protocol revisions are supported and how are breaking changes handled?
- Which WooCommerce data classes are permitted under the first commerce scope?
- What are the operational guarantees of outbound event delivery on shared hosting?
- What are the exact data retention and regional processing requirements for ODEI customers?

These questions should be resolved through codebase contract audit and staging experiments, not guessed.

## 15. Primary sources

### WordPress Core / AI
- Abilities API: https://developer.wordpress.org/apis/abilities-api/
- Abilities API getting started: https://developer.wordpress.org/apis/abilities-api/getting-started/
- `wp_register_ability`: https://developer.wordpress.org/reference/functions/wp_register_ability/
- WordPress MCP Adapter repository: https://github.com/WordPress/mcp-adapter
- MCP Adapter plugin: https://wordpress.org/plugins/mcp-adapter/
- MCP Adapter releases: https://github.com/WordPress/mcp-adapter/releases
- WordPress AI announcement: https://make.wordpress.org/ai/2026/10/07/the-mcp-adapter-plugin-is-now-available-on-wordpress-org/
- MCP Adapter guide: https://make.wordpress.org/ai/handbook/projects/mcp-adapter/

### Security, distribution and privacy
- Plugin Directory guidelines: https://developer.wordpress.org/plugins/wordpress-org/detailed-plugin-guidelines/
- Plugin developer FAQ: https://developer.wordpress.org/plugins/wordpress-org/plugin-developer-faq/
- Common Plugin Directory issues: https://developer.wordpress.org/plugins/wordpress-org/common-issues/
- WordPress security APIs: https://developer.wordpress.org/apis/security/
- REST API authentication: https://developer.wordpress.org/rest-api/using-the-rest-api/authentication/

### WooCommerce and Multisite
- WooCommerce REST API: https://developer.woocommerce.com/docs/apis/rest-api/
- WooCommerce webhooks: https://developer.woocommerce.com/docs/apis/rest-api/v3/webhooks/
- WooCommerce HPOS: https://developer.woocommerce.com/docs/features/high-performance-order-storage/
- WordPress Multisite: https://developer.wordpress.org/advanced-administration/multisite/

### Competitors / market
- Elementor: https://elementor.com/products/website-builder/
- Jetpack AI: https://jetpack.com/ai/
- 10Web: https://10web.io/wordpress-ai-builder/
- WordPress AI plugin directory: https://wordpress.org/plugins/tags/ai/

---
**Research integrity note:** Product capabilities above are based on official public documentation/product pages observed on 2026-12-26. Vendor claims are not treated as independently verified performance. No plugin code, API route, staging integration or production deployment is claimed to exist as a result of this research document.
