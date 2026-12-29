# Partner Finance Engine — Engineering Specification

**Status:** Proposed implementation contract. No production billing, partner balance, wallet, or payout capability is implemented by this document.
**Parent strategy:** [Ecosystem monetization and partner ROI](MONETIZATION_AND_PARTNER_FINANCE.md).
**Scope:** Partner onboarding, signed agreement terms, contribution and revenue attribution, deterministic contractual calculations, statements, and controlled third-party payout orchestration.

## 1. Repository audit and implementation boundary

The current API service inventory contains agent, audit, conversation, execution, repository, task, workspace and MAC services. No partner-finance, billing, revenue-metering, or payout service was identified in the inspected `apps/api/odei_api/services` inventory. Treat this as a new bounded subsystem; do not retrofit financial records into task, audit, or execution collections.

The first implementation must be **read-only simulation and ledger primitives**. It must not accept real payments, create stored-value balances, expose a wallet, or send transfers. Provider integrations and live payout execution are later phases behind independent legal, finance, security and provider gates.

## 2. Non-negotiable invariants

1. Every record and query is scoped to an authenticated organization/tenant; partner visibility is further scoped to the partner principal and its agreements.
2. A signed, immutable, effective agreement version is the sole authority for a financial entitlement. A package label or admin UI field is never sufficient.
3. Donations, grants and non-return sponsorships cannot produce ROI. A separate signed, lawful agreement is required to change classification.
4. Money is stored as integer minor units with ISO currency and the currency exponent captured at event time. Never use binary floating point.
5. Different currencies are never added or compared without a separately recorded, sourced and timestamped FX conversion.
6. Financial history is append-only. Corrections use reversing/adjusting journal entries and a new calculation run; never edit a settled journal or statement.
7. Revenue eligibility is based on settled, reconciled receipts—not invoices, estimates, authorizations, internal transfers or unpaid receivables.
8. Every calculation and payout request is idempotent. Retries, worker restarts and concurrent requests must not create duplicate entitlements or transfers.
9. ODEI does not custody partner funds, issue stored value or operate an unlicensed payment service. A properly licensed bank/PSP executes transfers.
10. No payout proceeds while agreement, beneficiary, compliance, liquidity, tax, dispute or provider state is unresolved.

## 3. Domain model and collections

Use organization-scoped collections with explicit schema validation and indexes. Exact field names may follow repository conventions, but the semantic contract must remain.

### `partner_accounts`

- `_id`, `org_id`, `partner_ref` (opaque public identifier), legal/display name, entity type, country, status.
- Authorized contacts and verification state; do not store unnecessary identity evidence in ordinary application documents.
- Partner classification is descriptive only; agreement terms determine financial rights.
- Unique index: `(org_id, partner_ref)`.

### `partner_agreements`

- `_id`, `org_id`, `partner_id`, `agreement_ref`, immutable `version`, `agreement_type`.
- `return_type`: `none | revenue_share | loan_repayment | equity_distribution`.
- Effective/expiry dates, signed-document digest and storage reference, signatories, governing-law metadata, currency, tax treatment reference, reporting interval.
- Revenue-share terms: eligible product/event/region selectors, included/excluded receipt classes, direct-cost policy, reserve policy, share in basis points, threshold, cap, term and true-up rules.
- Loan terms: principal, currency, schedule, rate/fee basis, maturity and repayment priority.
- Equity terms are references to corporate records only; this engine does not calculate or promise fixed equity yields.
- Lifecycle: `draft -> review -> signed -> active -> suspended | expired | terminated`; only `active` signed versions inside their effective period may accrue entitlements.
- Unique index: `(org_id, agreement_ref, version)`; immutable after signed status.

### `partner_contributions`

- `_id`, `org_id`, `partner_id`, optional `agreement_id`, contribution kind, amount/currency or in-kind valuation evidence, received/settled timestamps, restriction tag, source reference, reconciliation status.
- Separate cash, in-kind, grant, donation, sponsor and financing classifications. In-kind valuations must never be represented as cash received.

### `finance_events` and `finance_journal_entries`

- Normalized source events for settled receipts, refunds, chargebacks, processor fees, taxes, approved direct costs, reserves, FX and provider settlements.
- Journal entries are balanced debit/credit lines with account, amount_minor, currency, source-event reference, period, posting timestamp and immutable journal ID.
- Enforce per-currency balance: total debits equal total credits for each currency in each journal.
- Unique source-event/idempotency key prevents duplicate posting.
- Separate customer revenue, tax payable, refunds/chargebacks, restricted funds, operating cash, partner payable and payout-clearing accounts.

### `partner_calculation_runs`

- `_id`, `org_id`, `partner_id`, `agreement_id`, immutable agreement version, period boundaries, formula version, source watermark, input snapshot digest, calculation timestamp and status.
- Store deterministic input totals and each deduction category; record eligible net receipts, distributable base, calculated entitlement, cap consumed, prior paid/credited amounts, and resulting payable amount.
- Persist integer arithmetic and explicit rounding policy. Never silently include discretionary overhead.

### `partner_statements`

- Immutable statement ID, organization/partner/agreement/version, period, calculation-run reference, currency, line items, tax withheld, net payable, dispute deadline, publication timestamp and content digest.
- Reissue through a new statement version with a linked adjustment; never overwrite a published statement.

### `payout_beneficiaries`

- Provider name, opaque provider beneficiary token/reference, recipient type/country/currency, verification status and verification evidence reference.
- Store masked destination display only. Do not persist raw wallet PINs, bank credentials, full card details or provider secrets.
- Destination changes require step-up verification, notification, cooling-off/risk controls and immutable audit events.

### `payout_transfers` and `provider_webhook_events`

- Payout request ID, payable journal reference, beneficiary reference, provider, amount/currency, idempotency key, provider transfer ID, state, submitted/settled timestamps, failure/reversal reason and reconciliation reference.
- Webhook inbox stores provider event ID, signature-verification result, received timestamp, processing status and payload digest. Sensitive payload fields are redacted or encrypted under a documented retention policy.
- Unique indexes on provider event ID and payout idempotency key.

## 4. Calculation contract

For a revenue-share agreement, calculate only from settled and reconciled source events:

`eligible_net_receipts = settled_eligible_receipts - refunds - chargebacks - indirect_taxes - payment_fees - contractually_excluded_receipts`

`distributable_base = max(0, eligible_net_receipts - contractually_allowed_direct_costs - required_reserves)`

`period_entitlement = min(remaining_contract_cap, floor(distributable_base * share_bps / 10000))`

The calculation must also enforce effective dates, period boundaries, threshold, prior cumulative entitlement, prior paid amount, agreement cap, contract-specific attribution and currency. Use integer arithmetic with an explicit rounding rule; the expression above uses floor for a positive amount and must be confirmed against the signed contract.

A calculation run must be reproducible from its immutable input snapshot, agreement version, formula version and code version. Late refunds or chargebacks create adjustment events and a new run; they do not mutate the old run. Loan schedules and equity distributions use separate calculators and separate legal acceptance gates.

## 5. State machines

### Calculation

`queued -> snapshotting -> calculated -> reconciled -> statement_ready -> published`

Any mismatch or missing source data moves the run to `held` with a reason code. A run cannot publish if its source watermark is incomplete or journal balances fail.

### Payout

`eligible -> held | approved -> submitted -> processing -> paid`

Exceptional outcomes: `failed`, `returned`, `reversed`, `cancelled`. A failed or returned transfer restores the payable through a compensating journal entry only after provider reconciliation. A retry reuses the same logical payout and idempotency identity; it must not create a second payable.

Use a transactional outbox: commit payable reservation and payout-intent event atomically, then dispatch to the provider. Verify webhook signatures, reject replays, and reconcile final state against provider settlement records. A timeout is `unknown/pending`, not `failed` and never proof of payment.

## 6. API boundaries

All endpoints require authentication, organization membership, explicit role checks, request validation, audit events and rate limits.

- `POST /v1/partners`: create partner draft; no financial rights.
- `GET /v1/partners` and `GET /v1/partners/{id}`: tenant-scoped list/detail with field-level redaction.
- `POST /v1/partners/{id}/agreements`: create draft agreement; cannot activate or create a payable.
- `POST /v1/agreements/{id}/submit-review` and `POST /v1/agreements/{id}/activate`: independent authorized approval and signed-document verification; activation must be separate from authoring.
- `POST /v1/finance/simulations`: deterministic dry-run using synthetic or explicitly selected reconciled inputs; no ledger posting or transfer.
- `POST /v1/finance/periods/{period}/close`: finance-role controlled snapshot and calculation; idempotent by organization, period and source watermark.
- `GET /v1/partners/{id}/statements`: partner-owned statement access only.
- `POST /v1/payouts/{id}/approve`: dual-control approval where legally and operationally required; cannot change agreement terms.
- Provider webhook endpoints are provider-specific, signature-verified and isolated from browser/user authentication.

Do not expose generic endpoints that accept a client-supplied ROI percentage, payable amount, arbitrary wallet address or provider transfer status.

## 7. Authorization and separation of duties

- Partner users can view only their own partner profile, active agreements and published statements; no ledger administration or beneficiary override.
- Agreement authors cannot be the sole approver of the same agreement or its payout.
- Finance operators can reconcile and prepare calculations but cannot change signed terms.
- A separate authorized approver activates agreements and approves exceptional/high-value payouts.
- Security administrators cannot alter financial amounts.
- All privileged actions emit append-only audit events with actor, tenant, reason, target, before/after digest and correlation ID.
- Enforce tenant scope in database queries and unique indexes, not only route handlers.

## 8. Required tests before each phase

### Domain and arithmetic

- Zero/negative/large amounts, currency exponents, rounding boundaries and overflow.
- Refunds, chargebacks, late settlements, partial captures and fees.
- Contract start/end boundaries, expired/suspended agreements, threshold and cap exhaustion.
- No-return packages never create entitlements.
- Distinct currency ledgers cannot net without a recorded FX event.
- Recalculation is byte-for-byte reproducible from a frozen input snapshot.

### Persistence and concurrency

- Balanced journals, append-only enforcement and compensating entries.
- Duplicate source events, repeated webhooks and repeated calculation requests.
- Two workers closing the same period concurrently.
- Concurrent payouts cannot reserve or transfer more than the payable.
- Crash after payable reservation, after provider submission, and before webhook acknowledgement.
- Unknown provider outcome reconciles without duplicate transfer.
- Failed, returned and reversed payments restore the correct payable once.

### Security and privacy

- Cross-tenant and cross-partner IDOR attempts.
- Unauthorized agreement activation, formula changes, beneficiary changes and payout approvals.
- Signer/approver separation-of-duties violations.
- Forged webhook, replayed webhook, invalid provider signature and stale event.
- Sensitive destination and identity data never appear in logs, traces, errors or audit payloads.
- Rate limiting, idempotency collisions and abuse of simulation endpoints.

### Provider acceptance

- Written evidence that the provider supports the ODEI legal entity's country, settlement currency, recipient country and destination type.
- Sandbox tests for beneficiary verification, transfer creation, status, failure, reversal, webhook signature and reconciliation.
- Confirm fees, FX, limits, settlement times, dispute handling, data-processing terms and support escalation.
- Checkout/collection capability is not evidence of partner payout capability.

## 9. Delivery gates

1. **G0 — Research and legal classification:** market pricing validation, accounting policy, Uganda and target-market counsel, tax treatment, provider eligibility. No live financial capability.
2. **G1 — Pure domain library:** immutable contract models, money types, calculators and property-based arithmetic tests. Synthetic fixtures only.
3. **G2 — Read-only finance ledger:** import reconciled synthetic/test settlements, balanced journal and tenant-scoped finance views. No provider writes.
4. **G3 — Shadow statements:** calculate entitlements without creating payable instructions; independently reconcile a representative sample.
5. **G4 — Provider sandbox:** beneficiary and payout adapter in sandbox only; verified signatures, idempotency, outbox and reconciliation tests.
6. **G5 — Limited live pilot:** only after documented legal, finance, security and provider sign-off; low limits, dual approval, monitored exception queue and rollback/stop controls.
7. **G6 — Scale:** multi-country/currency support, independent financial control review, partner portal and operational monitoring.

A phase is complete only when its code, tests, operational runbook, evidence and approval records exist. Documentation alone does not satisfy implementation acceptance.

## 10. Explicit exclusions

- No public investment offer, guaranteed yield, pooled investment, equity issuance or lending product.
- No custodial wallet, stored value, internal transferable partner balance or unlicensed payment rail.
- No automatic live transfer in G0–G4.
- No use of restricted grant funds outside written grant terms.
- No production provider credentials in source control, tests, fixtures or logs.
- No production database migration or live money movement as part of this specification.
