# ODEI Growth & Advertising Control Plane

**Status:** Architecture foundation / implementation proposal  
**Date:** 2026-12-26  
**Product:** ODEI Studio (AI-DOS)  
**Initial provider:** OpenAI Ads, behind a provider-neutral adapter boundary

## Product decision

Growth & Advertising is both:
1. An internal ODEI capability for ODEI's own marketing; and
2. A multi-tenant customer capability through which each organization manages only its own advertising accounts, campaigns, assets, conversion sources and reports.

These are two usage modes of the same product, not separate data planes. Internal ODEI marketing must use an explicitly designated ODEI organization/tenant and the same authorization, audit, approval and credential controls as every customer. No global/shared advertiser credential is available to tenant-facing workflows.

## Ecosystem placement

- **ODID / API authorization:** authenticated actor, organization membership, project scope and role checks.
- **Growth workspace:** campaign briefs, provider-neutral campaign drafts, creatives, channel connections, conversion definitions and reporting.
- **NEXUS:** market research, campaign planning, copy/creative proposals, analysis and recommendations. NEXUS is not a privileged route around MAC or approvals.
- **MAC:** provider onboarding, account ownership verification, encrypted organization-scoped credentials, permissions, spending limits, action approvals, connection health, rotation and revocation.
- **MAD:** normalized delivery, spend, conversion and attribution metrics; freshness and source provenance.
- **WordPress connector:** site/landing-page context, optional product feeds and consent-aware conversion events. WordPress site identity is bound to an organization and verified connection.
- **Audit:** append-only records for account linking, credential lifecycle, draft changes, approvals, provider requests, state transitions and reconciliation.
- **Projects:** optional project association; project scope can narrow an organization grant but never broaden it.

## Hard isolation invariants

1. Every persisted resource has an immutable `organization_id`; project-scoped resources also have `project_id`.
2. Every request derives organization membership from the authenticated server-side principal. Never trust a client-supplied organization ID as authorization.
3. Every database read, write, aggregation, background job, cache key, object-storage key and search query is tenant-scoped. Missing tenant scope fails closed.
4. Provider account IDs are unique only within a provider namespace and are mapped to exactly one organization connection unless a documented provider ownership model explicitly permits otherwise.
5. Credentials are encrypted at rest with envelope encryption/KMS-backed key management, scoped to organization + provider + connection, and never returned to clients, logs, traces, NEXUS context or analytics.
6. Workers receive short-lived, least-privilege connection references, not raw credentials. Resolve secrets just-in-time inside a trusted worker boundary.
7. No cross-organization reporting, audience, product-feed, creative, conversion, export or support access by default. Support access requires a separate audited, time-bounded grant.
8. All unique indexes, idempotency keys and leases include organization scope where the logical identity is tenant-local.
9. Deletion, disconnect and revocation are tenant-scoped, auditable and reconcile provider-side state without deleting another tenant's shared resources.
10. Internal ODEI campaigns are not a privileged exception. They use the same tenant and governance path.

## Initial API foundation

The first implementation slice adds `apps/api/odei_api/services/growth_tenancy.py` with an immutable `GrowthOrganizationScope`. It can only be constructed from an active server-resolved membership record, produces MongoDB filters that conjoin the organization predicate outside caller-provided logical operators, and rejects cross-organization resource references. Unit tests cover inactive/missing membership, malformed organization identifiers, query composition and cross-tenant references. This is a reusable guard primitive, not a complete Growth API or proof that every existing repository path is tenant-safe; each future Growth store and route must apply it and add end-to-end negative tests.

## Provider-neutral domain model

Initial logical collections/tables (final names follow existing repository conventions):

- `growth_workspaces`: organization, optional project, owner, settings.
- `ad_provider_connections`: organization, provider, provider account reference, encrypted secret reference, granted scopes, verification and health state.
- `ad_campaign_drafts`: organization, optional project, provider-neutral objective, budget proposal, schedule, destination and lifecycle state.
- `ad_creatives`: organization, draft/campaign association, content, asset references, provenance and review state.
- `ad_campaign_bindings`: organization, connection, provider campaign/group/ad IDs and synchronization cursor.
- `ad_conversion_sources`: organization, source type, consent policy, event mapping and verification state.
- `ad_metric_snapshots`: organization, connection, provider, reporting window, normalized metrics, source timestamp and ingestion metadata.
- `ad_action_approvals`: organization, actor, exact action, provider resource, canonical payload digest, budget ceiling, expiry, one-use state and audit reference.
- `ad_sync_runs`: organization, connection, bounded cursor, idempotency key, lease/fencing data and terminal evidence.
- `ad_audit_events`: organization-scoped append-only event envelope, actor, action, target, correlation ID and redacted evidence.

This is a conceptual model, not authorization to create production collections or indexes before a schema review and migration plan.

## Provider adapter contract

Define a narrow server-side adapter interface with explicit capability discovery:
- `verifyConnection` and `getAccountIdentity`
- `listCampaigns`, `getCampaign`
- `getInsights` / bounded report retrieval
- `validateCampaignDraft`
- `createCampaign`, `updateCampaign`, `pauseCampaign` only when that provider capability is documented and enabled

Each adapter declares supported operations, API version, required scopes, rate limits, pagination semantics, idempotency behavior, regional/account eligibility constraints and data retention constraints. Unsupported operations return an explicit capability error; no provider behavior is inferred from another provider.

## Governed action lifecycle

**Discover → draft → validate → preview → approve → dispatch → reconcile → verify → report**

- Research and drafting can be autonomous within the organization's authorized data boundary.
- Read-only account discovery and reporting require an authenticated, verified organization connection and read scopes.
- Publishing, pausing, editing, budget changes, audience changes and conversion configuration are distinct action classes.
- Approval binds organization, actor/approver, provider connection, provider resource, exact canonical request digest, action class, maximum spend/budget delta, currency and expiry.
- At dispatch, revalidate membership, role, grant, provider connection, current budget ceiling and approval; atomically consume one-use approval and persist an idempotent dispatch intent.
- Reconcile ambiguous provider timeouts before retrying. Never blindly repeat a non-idempotent create or spend-affecting operation.
- Emit terminal evidence and independent verification. Any failure to establish tenant, approval, budget or provider ownership fails closed.

This lifecycle deliberately inherits ODEI's existing governed execution architecture; it does not introduce a second agent orchestrator.

## OpenAI Ads first adapter

OpenAI Ads is the first researched provider, not a hard dependency of the domain model. Before enabling the adapter:
- Confirm official API access, advertiser-account eligibility, account identity and approved scopes.
- Keep account credentials server-side and organization-scoped.
- Implement read-only account verification and reporting first.
- Respect provider-specific country, billing, currency, rate, campaign and conversion constraints.
- Treat API documentation and capabilities as versioned external contracts; add contract tests and recorded sanitized fixtures.
- Do not claim that a user in a particular country is eligible without checking the current official eligibility terms for the advertiser's legal entity and account.

## Rollout gates

### P0 — design and threat model
Approve domain boundaries, tenant invariants, data classification, provider capability matrix and retention policy.

### P1 — safe foundation
Implement organization-scoped models, authorization helpers, repository-level tenant filters, indexes, audit envelopes and cross-tenant negative tests. No provider credentials or live writes.

### P2 — connection and read-only
Implement MAC-managed connection onboarding, encrypted secret references, account ownership verification, health and read-only reporting. Use mock provider tests before a live account.

### P3 — draft and review
Implement campaign drafts, creative assets, previews, validation, budget estimates and approval UX. No live publishing.

### P4 — controlled provider writes
Enable one explicitly approved operation at a time after durable approval-to-dispatch, idempotency, crash recovery, audit and budget tests pass.

### P5 — customer release
Complete tenant isolation testing, privacy/consent review, accessibility, support controls, observability, documentation and operational runbooks.

## Acceptance criteria

- Cross-tenant object access is denied for every read/write/list/export path, including background tasks and cache paths.
- A tenant cannot guess or substitute another tenant's provider account ID.
- Missing or malformed organization context fails closed.
- Credentials never appear in client responses, logs, model prompts, audit payloads or error messages.
- Approval replay, expiry, actor mismatch, organization mismatch, payload mutation, budget overrun and concurrent dispatch are rejected.
- Worker restart and provider timeout cannot cause duplicate campaign creation or unapproved spend.
- Read-only mode is independently enforceable at the adapter and MAC policy layers.
- Metrics are tenant-scoped, provenance-bearing and distinguish missing data from zero.
- ODEI internal marketing and customer workflows pass the same tests.

## Explicit non-goals for the foundation

- No autonomous ad spend, budget increase, campaign publishing or account mutation.
- No shared cross-tenant advertiser accounts or credentials.
- No scraping or bypassing provider restrictions.
- No production secrets, real customer data or live provider writes in tests.
- No deployment or production database mutation as part of this architecture document.
