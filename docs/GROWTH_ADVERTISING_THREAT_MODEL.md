# Growth & Advertising: tenant-isolation threat model

**Status:** Design-stage security review checklist  
**Applies to:** ODEI internal marketing and all customer organizations  
**Companion specification:** [Growth & Advertising Control Plane](GROWTH_ADVERTISING_CONTROL_PLANE.md)

## Assets and trust boundaries

| Asset | Required protection |
|---|---|
| Provider credentials / refresh tokens | Envelope encryption, least privilege, redaction, revocation |
| Provider account identity | Verified ownership, immutable organization binding |
| Campaigns, creatives, audiences and feeds | Organization/project authorization on every access |
| Spend limits and budget proposals | Currency-aware policy, server-side validation, explicit approval |
| Conversion events and customer data | Consent, minimization, retention and tenant isolation |
| Metrics and exports | Tenant-scoped queries, provenance, bounded export authorization |
| Approval and dispatch records | Exact payload binding, atomic one-use consumption, immutable audit |

Trust boundaries:
1. Browser/mobile client to authenticated ODEI API.
2. ODID identity and organization authorization to Growth services.
3. Growth services to MAC secret resolution and policy enforcement.
4. Trusted worker to external advertising provider.
5. WordPress/site connector to conversion and product-feed ingestion.
6. Provider webhooks/reporting ingestion to MAD and audit storage.
7. NEXUS model context to governed tools and campaign data.

## Threat scenarios and controls

### Cross-tenant object reference (IDOR)
**Threat:** An actor changes an organization, connection, campaign, creative, report, feed or export identifier to access another tenant's data.  
**Controls:** Derive organization from authenticated membership; include organization predicates in every repository operation; use tenant-scoped unique indexes; deny missing scope; negative tests across every route and service.

### Tenant context confused deputy
**Threat:** A NEXUS tool, worker, scheduled sync or support operation uses a caller-provided organization identifier or stale context to act with another tenant's authority.  
**Controls:** Bind organization, actor, project, connection, task/run and action to a signed/validated execution context; re-check grants at dispatch; workers cannot widen scope; time-bound audited support grants.

### Credential leakage
**Threat:** Provider secrets leak through API responses, exceptions, logs, traces, metrics labels, audit records, model prompts, crash dumps or build artifacts.  
**Controls:** Secret references only outside trusted worker; centralized redaction; no raw secrets in NEXUS; encrypted storage; log scanning; secret-canary tests; short-lived tokens where supported; rotation and revocation procedures.

### Provider-account reassignment
**Threat:** A provider account ID is linked to multiple organizations or reassigned without verified ownership and cleanup.  
**Controls:** Verified provider identity; uniqueness constraint on provider/account ownership; explicit transfer workflow with dual authorization, revocation and audit; no implicit transfer.

### Approval replay or mutation
**Threat:** A valid approval is replayed, reused by another tenant/actor, or applied to a modified campaign, budget, currency, destination, audience or provider resource.  
**Controls:** Approval digest covers exact canonical payload and all authority dimensions; expiry; atomic one-use consumption at dispatch; actor/organization/resource binding; concurrency and restart tests.

### Budget and currency confusion
**Threat:** Currency mismatch, decimal rounding, timezone or budget-period confusion enables unintended spend.  
**Controls:** Store currency explicitly; use decimal minor-unit arithmetic; reject ambiguous currency; define daily/lifetime and timezone semantics; enforce ceilings again at dispatch; require approval for increases and material edits.

### Duplicate or uncertain provider writes
**Threat:** Worker crash or timeout causes duplicate campaign creation or repeated spend-affecting actions.  
**Controls:** Durable dispatch intent; provider idempotency key where supported; per-action state machine; lease fencing; query/reconcile before retry; manual reconciliation when outcome is unknowable.

### Webhook spoofing and replay
**Threat:** Attacker forges or replays provider events or conversion callbacks.  
**Controls:** Verify provider signatures/timestamps; bounded replay window; idempotent event IDs; validate connection/account binding; rate limits; reject unknown tenant mapping; separate ingestion from authorization.

### Analytics leakage and inference
**Threat:** Aggregates, search, caches, exports or small cohorts reveal another tenant's campaign or customer information.  
**Controls:** Tenant-scoped aggregation and cache keys; no cross-tenant joins; minimum cohort policy where needed; export audit; least-privilege analytics roles; data minimization.

### Prompt injection through campaign/site content
**Threat:** Untrusted WordPress pages, feeds, ad copy, landing pages or provider metadata instruct NEXUS to disclose secrets or bypass policy.  
**Controls:** Treat all external content as untrusted data; separate instructions from retrieved content; tool allowlists; output validation; never expose credentials or cross-tenant retrieval to model context.

### Consent and privacy failure
**Threat:** Conversion tracking or audience ingestion collects personal data without valid notice, consent or retention controls.  
**Controls:** Provider and jurisdiction-specific privacy review; consent-aware event collection; minimize or aggregate data; documented purpose/retention; deletion and withdrawal workflows; no sensitive-category targeting by inference.

### Compromised provider adapter / dependency
**Threat:** A vulnerable or malicious adapter exfiltrates credentials or performs unauthorized actions.  
**Controls:** Narrow typed interface; capability allowlist; dependency pinning and scanning; isolated workers; egress restrictions; code review; contract tests; per-provider kill switch.

## Required adversarial test matrix

- Organization A cannot read, update, list, export, delete or infer Organization B resources by identifier.
- Tenant filters remain present in aggregation pipelines, background jobs, caches, object storage, vector/search indexes and exports.
- Missing organization context, mismatched project, stale membership and revoked grant all fail closed.
- Account ID substitution, duplicate account linking and unauthorized transfer are rejected.
- Credential canaries never appear in API payloads, logs, traces, audit, error strings or model context.
- Approval replay, expiry, actor/tenant mismatch, payload mutation, currency mismatch and budget overrun are rejected.
- Two concurrent dispatches produce at most one accepted provider operation.
- Worker death before and after provider acceptance reconciles without blind duplicate retry.
- Invalid webhook signature, stale timestamp, replayed event and unknown account mapping are rejected.
- Poisoned page/feed/ad content cannot invoke tools, change authorization or cross tenant boundaries.
- Revocation immediately blocks future dispatch and triggers bounded cleanup/reconciliation.

## Release gates

No live provider writes until:
1. Tenant isolation negative tests cover every data path.
2. MAC secret lifecycle and provider ownership verification are operational.
3. Approval-to-dispatch is durable, atomic, replay-resistant and crash-safe.
4. Spend/currency policies are enforced at dispatch.
5. Audit evidence and provider reconciliation are independently verified.
6. Privacy, consent, retention and incident-response reviews are complete.

A passing unit test suite alone is insufficient. Require integration tests against isolated test tenants, adversarial tests, worker restart/fault injection and a reviewed operational runbook.
