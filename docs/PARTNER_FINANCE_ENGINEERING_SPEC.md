# ODEI Partner Finance & Autonomous ROI Engineering Specification

**Status:** Target engineering specification; implementation and production readiness are unverified.  
**Parent strategy:** [MONETIZATION_AND_PARTNER_FINANCE.md](./MONETIZATION_AND_PARTNER_FINANCE.md)  
**Date:** 2026-12-28

## 1. Scope

Specify a partner finance subsystem for ODEI Studio / NEXUS covering partner packages, contractual entitlements, contribution verification, revenue attribution, ROI/revenue-share/financing calculations, statements, wallet/bank payouts, ledger accounting, reconciliation, compliance and audit.

This is not a securities offering, financial advice, an offer of investment, or a guarantee of return. Legal and accounting classification is a prerequisite to enabling each instrument.

## 2. Architecture boundaries

Recommended logical components:
- Partner Registry & Due Diligence.
- Agreement Registry & Versioned Terms.
- Contribution/Funding Receipt Service.
- Billing & Settled Revenue Event Ingestion.
- Revenue Attribution and Cost Allocation.
- Financial Ledger (authoritative).
- Contract Rules / Calculation Engine.
- Partner Liability and Statement Service.
- Payout Orchestrator.
- Provider Adapter Interface.
- Reconciliation Service.
- Compliance, Risk and Audit Service.
- Partner and Finance Admin APIs/UIs.

Keep provider-specific logic out of calculation and ledger domains. The calculation engine must be deterministic and replayable. The payout orchestrator must consume authorized payout instructions, not recalculate partner returns.

## 3. Core data contracts

Suggested conceptual records (adapt names to existing ODEI conventions and avoid duplicate domain models):

### Partner
- partner_id, legal_name, display_name, entity_type, jurisdiction.
- verification_status, risk_status, beneficial_owner_refs.
- created_at, updated_at, tenant/org scope.

### PartnerAgreement
- agreement_id, partner_id, legal_entity_id, agreement_type.
- status, version, signed_at, effective_at, expires_at.
- governing_law, dispute_terms, document_ref, signature_evidence_ref.
- immutable agreement version and machine-readable contract_terms.

### ContractTerms
- currency, contribution_type, contribution amount/limit.
- eligible_revenue_streams and excluded streams.
- revenue base definition and attribution policy.
- participation rate / repayment schedule / distribution policy.
- cost allocation, tax handling, reserve policy and priority.
- cap, floor (if lawful), term, payment frequency and due date.
- refund, chargeback, negative-period and carry-forward treatment.
- termination, default and early repayment rules.

### FundingReceipt
- funding_id, partner_id, agreement_id, amount_minor, currency.
- status: pledged, invoiced, initiated, settled, refunded, disputed.
- provider/bank reference, settlement timestamp, source evidence.
- Do not recognize a pledge or payment initiation as settled cash.

### FinancialEvent
- event_id, event_type, source_system, source_event_id.
- tenant/project/product/customer attribution.
- gross_minor, currency, settled_at, status.
- refund/chargeback links, tax metadata, fee metadata.
- idempotency key and provenance.
- Only verified settled eligible events enter distributable calculations.

### CalculationRun
- calculation_run_id, period_start/end, agreement_id/version.
- formula_version, source_event_set/hash, cost_policy_version.
- revenue_minor, deductions_minor by type, distributable_minor.
- result_minor, currency, rounding policy, status, computed_at.
- deterministic input snapshot, validation results and audit reference.

### PartnerLiability
- liability_id, partner_id, agreement_id, calculation_run_id.
- amount_minor, currency, due_at, status.
- ledger journal reference and dispute/hold reason.

### Beneficiary
- beneficiary_id, partner_id, destination_type, provider_id.
- encrypted destination token/reference, verified_name/status.
- country, currency, verification evidence, changed_at.
- Never store unnecessary raw credentials or expose full account identifiers.

### PayoutInstruction
- payout_id, liability_id, beneficiary_id, amount_minor, currency.
- idempotency_key, status, authorization evidence.
- provider reference, submitted_at, settled_at, failure/reversal details.
- A payout instruction is not proof that money settled.

### Ledger records
- LedgerAccount, JournalEntry, JournalLine.
- Posted journal entries are immutable and balanced.
- Correct mistakes by reversal and replacement journal entries.
- Store currency and integer minor units or a rigorously specified decimal representation.

## 4. Calculation contracts

### Revenue-share calculation
For a given agreement and period, determine eligible settled revenue from a stable, auditable set of events. Apply only contractually authorized deductions and cost allocations:

`D = R - F - T - C - O - Q`

`P_i = min(max(D, 0) * s_i, H_i)`

All values use the agreement currency or explicit FX conversion journal entries. Rates are stored as integer basis points or rational fixed precision. Money uses integer minor units. Rounding mode is explicit and versioned. If multiple partners share one pool, allocation and rounding residuals must be deterministic and total allocations cannot exceed the available distributable pool.

### Financing
Use the specific approved instrument and contract terms. The model must support schedule-based repayments or a specifically defined revenue-based financing contract. Keep principal, interest/fees, accrued amounts, paid amounts and outstanding balance separate.

### Equity
Track ownership and approved distribution entitlements. Do not generate a fixed monthly ROI payout for equity. Any dividend/distribution requires lawful approval and available distributable profits.

### ROI metric
For reporting only, a basic realized ROI metric may be:

`ROI (%) = ((cumulative realized distributions - capital contributed) / capital contributed) * 100`

Display the definition, period, cash-flow basis and limitations. Additional contributions and timing may require IRR/XIRR. Do not confuse a reporting metric with a payable liability.

## 5. Payout state machine

Primary flow:
`draft -> calculated -> validated -> authorized -> submitted -> processing -> settled`

Exception states:
`rejected, failed, returned, reversed, cancelled, on_hold, disputed`

Rules:
- State transitions are atomic and validated against current state.
- Use unique idempotency keys for every payout and provider attempt.
- Retry only according to provider semantics and idempotency guarantees.
- Webhooks are signature-verified, deduplicated and replay-protected.
- Provider acceptance/queued status is not settlement.
- Reconcile provider settlement and ledger before marking paid.
- A returned or reversed payout reopens the liability or creates the appropriate reversal journal.
- Beneficiary changes require step-up verification and a cooling-off/risk policy where appropriate.
- Enforce amount, velocity, country, currency and agreement limits.

## 6. API/service operations (illustrative; align with existing API conventions)

- Create/update partner application and due diligence case.
- Register and version an agreement.
- Record funding receipt and verify settlement.
- Ingest billing, refund, chargeback and cost events.
- Preview calculation with full breakdown (no payout side effect).
- Execute deterministic calculation run.
- Validate allocation pool and contractual cap.
- Generate and publish partner statement.
- Create payout instruction from an authorized liability.
- Authorize/submit payout according to policy.
- Receive signed provider webhook.
- Reconcile provider reports and ledger.
- Hold/release/dispute/return/reverse payout with reason and evidence.
- Close/reopen financial period under controlled authorization.
- Export partner and finance audit reports.

Never expose an endpoint that lets an ordinary partner set their own payout amount, modify contractual calculation terms, or bypass authorization.

## 7. Security and reliability

- Enforce tenant, organization, project and partner-level authorization.
- Separate agreement authoring, calculation, approval and payout permissions.
- Encrypt sensitive data at rest and in transit.
- Keep provider secrets in managed secret storage; never commit credentials.
- Verify webhook signatures and timestamp/replay protections.
- Use transactional outbox/inbox patterns or equivalent durable event processing.
- Enforce unique indexes for source event IDs, idempotency keys and provider references.
- Use atomic compare-and-set/state transitions and database transactions where supported.
- Design restart-safe workers and durable job recovery.
- Use immutable audit records with actor, action, timestamp, correlation ID, before/after references and reason.
- Avoid logging raw account numbers, tokens, KYC documents or secrets.
- Apply rate limits, risk holds, anomaly detection and alerting.
- Back up and test restoration of ledger, agreements, calculation snapshots and payout evidence.

## 8. Testing matrix

### Unit tests
- Currency precision, rounding and FX.
- Revenue eligibility and exclusion.
- Refunds, chargebacks, taxes, costs and reserves.
- Caps, participation rates and zero/negative distributable periods.
- Multiple partners and allocation residuals.
- Financing schedules and early repayment.
- ROI reporting with multiple contributions/distributions.

### Integration tests
- Billing event ingestion and deduplication.
- Ledger posting and reversal.
- Agreement versioning.
- Provider sandbox submission, webhooks and reconciliation.
- Beneficiary verification.
- Statements matching ledger.

### Reliability/security tests
- Duplicate event and duplicate payout prevention.
- Concurrent calculation and payout workers.
- Crash before/after provider submission and restart recovery.
- Webhook replay, invalid signatures and out-of-order events.
- Provider timeout with uncertain settlement.
- Returned/reversed payment.
- Unauthorized beneficiary changes and privilege escalation.
- Cross-tenant access attempts.
- Period close/reopen and audit completeness.
- Backup/restore and disaster recovery.

Use sandbox/test funds only. No production payout tests without explicit legal, finance, provider and operational approval.

## 9. Observability and operations

Track:
- Unprocessed/late financial events.
- Calculation failures and reconciliation variance.
- Ledger imbalance (must alert as critical).
- Payout age, pending/failed/returned amounts.
- Provider latency, error rates and webhook lag.
- Liabilities due and overdue.
- Beneficiary verification exceptions.
- Suspicious activity and policy holds.
- Cost and revenue attribution gaps.

Provide runbooks for provider outage, payout uncertainty, duplicate suspicion, ledger discrepancy, breach, dispute, failed reconciliation and financial period close.

## 10. Production gates

Do not enable live partner payouts until:
- Legal classification and agreements are approved for the actual entity and countries.
- Payment provider confirms ODEI's account, product, country, currencies and payout use case.
- Ledger, calculations, concurrency, idempotency, restart and reconciliation tests pass.
- Beneficiary verification and authorization controls are operational.
- Tax/accounting policies and reserves are approved.
- Security review, monitoring, incident response and backup restore tests pass.
- A capped pilot is reconciled end to end.

## 11. Implementation status reporting

For every component, report one of:
- Not started.
- Research/design.
- In progress.
- Implemented but unverified.
- Tested in isolation.
- Integrated in staging.
- Production-ready (only with evidence).

Attach code paths, commit/PR references, test commands/results, provider sandbox evidence and known limitations. Documentation alone is not implementation evidence.


## 12. Supplemental domain invariants and reconciliation details

The following detailed controls preserve the domain-level requirements from the earlier partner-finance research and must be treated as normative when this proposal is translated into implementation.

### Agreement and contribution invariants

- Every query and record is scoped to an authenticated organization; partner-facing access is additionally scoped to the partner principal and its agreements.
- A signed, immutable, effective agreement version is the only authority for a financial entitlement. A package label, admin field or unsigned draft cannot create a payable.
- Donations, grants and non-return sponsorships cannot accrue ROI or repayment entitlements unless a separate, lawful, signed agreement expressly changes the arrangement's classification.
- Cash contributions, in-kind contributions, grants, donations, sponsorships and financing remain distinct classifications. An in-kind valuation is not cash received.
- Only active signed agreement versions inside their effective period may accrue entitlements. Agreement activation must be separately authorized from authoring.

### Money, FX and ledger invariants

- Store money as integer minor units with ISO currency and the applicable currency exponent captured at event time. Never use binary floating point for persisted financial amounts.
- Never combine currencies without a separately recorded, sourced and timestamped FX conversion event and corresponding journal entries.
- Financial history is append-only. Correct errors with reversing/adjusting journal entries and a new calculation run; never edit a settled journal entry or published statement.
- Journal entries are balanced per currency: total debits equal total credits for each currency in each journal.
- A unique source-event/idempotency key prevents duplicate posting. Keep customer revenue, tax payable, refunds/chargebacks, restricted funds, operating cash, partner payable and payout-clearing accounts distinguishable.
- Revenue eligibility is based on settled, reconciled receipts—not invoices, estimates, authorizations, internal transfers or unpaid receivables.
- A calculation must be reproducible from its immutable input snapshot, agreement version, formula version, source watermark and code version. Late refunds or chargebacks create adjustment events and a new run; they do not mutate an earlier run.
- A published statement is immutable. Corrections issue a new statement version linked to an adjustment and preserve the original content digest.

### Beneficiary and payout invariants

- Store only opaque provider beneficiary references and masked destination displays. Do not persist wallet PINs, bank credentials, full card details or unnecessary raw identity evidence in ordinary application documents.
- Destination changes require step-up verification, risk controls/cooling-off where appropriate, notification and immutable audit events.
- Payout idempotency identity must survive retries and worker restarts. A retry must not create a second payable or transfer.
- Use a transactional outbox: reserve the payable and commit a payout-intent event atomically, then dispatch to the provider. Provider webhooks enter a signature-verified, deduplicated inbox with replay protection.
- A timeout or ambiguous provider response is an unknown/pending outcome, not proof of failure and never proof of settlement. Reconcile against provider settlement records before marking a payout settled.
- A failed, returned or reversed transfer restores or adjusts the payable through a compensating journal entry only after provider reconciliation.
- Do not expose generic endpoints that accept a client-supplied ROI percentage, payable amount, arbitrary wallet destination or provider transfer status.

### Additional calculation and recovery acceptance tests

- Contract effective-date boundaries, suspended/expired agreements, threshold and cap exhaustion, prior cumulative entitlement and paid/credited amounts.
- Distinct currency ledgers cannot net without a recorded FX event; journal balancing is enforced per currency.
- Frozen input snapshots reproduce identical integer results and statement digests.
- Two workers closing the same period concurrently cannot create duplicate calculations, statements or liabilities.
- Crash after payable reservation, after provider submission and before webhook acknowledgement recovers without duplicate transfer.
- Unknown provider outcomes reconcile without creating a second payout; failed, returned and reversed payments restore the payable exactly once.
- Signer/approver separation-of-duties violations, unauthorized agreement activation, beneficiary changes and payout approvals are rejected and audited.
- Forged, replayed, stale and out-of-order webhooks are rejected or quarantined without changing settled financial state.
- Sensitive beneficiary and identity data never appear in logs, traces, errors or ordinary audit payloads.
- Provider acceptance evidence explicitly covers the ODEI legal entity, country, settlement currency, recipient country and destination type. Checkout/collection support alone is not evidence of partner-payout support.

These requirements are design and acceptance criteria only. They do not mean that partner accounts, agreements, ledgers, statements, beneficiary records, payout adapters or production finance workflows have been implemented.
