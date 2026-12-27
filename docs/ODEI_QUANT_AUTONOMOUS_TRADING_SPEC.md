# ODEI Quant — Autonomous Trading and Performance Contract

**Status:** Engineering acceptance specification; not evidence that trading execution exists or that any strategy is profitable.  
**Scope:** ODEI Quant / CoinCore market intelligence / ODEI Exchange and DEX integration boundaries.  
**Default operating mode:** Research and simulation. Live execution is disabled until every live-trading gate below is independently satisfied.

## 1. Current repository evidence and honest baseline

The current `main` tree contains a historical CoinCore market-intelligence shell document and a historical ecosystem build-order roadmap. The roadmap describes CoinCore as an indexer/product shell, ODEI DEX as a simulated trading shell, and ODEI Exchange as design/paper-only with custody deferred pending legal and treasury readiness. These documents are historical reference material, not proof of a production trading engine.

No ODEI Quant trading engine, broker/exchange execution adapter, backtesting framework, paper-trading ledger, or autonomous position manager was identified in the current `main` tree during this review. This is a bounded repository inspection, not a claim that no implementation exists in any external repository or private deployment.

Consequently:
- Do not advertise autonomous trading as implemented.
- Do not advertise any strategy as profitable.
- Do not enable real-money order placement on the strength of this specification.
- Treat simulated, cached, curated, delayed, and live market data as distinct source classes; never silently relabel one as another.

## 2. System boundaries and core services

ODEI Quant should be decomposed into independently testable services with durable state and explicit ownership:

1. **Market Data & Research:** instrument metadata, price/trade/order-book/candlestick feeds, corporate or token events where relevant, source provenance, freshness, sequence gaps, clock quality and data-quality flags.
2. **Signal Research:** strategy definitions, feature computation, signal generation, confidence/calibration, strategy versioning and reproducible research runs.
3. **Portfolio & Risk:** portfolio exposure, buying power, leverage, concentration, liquidity, volatility, drawdown, correlated exposure, limits and kill-switch state.
4. **Order Management System (OMS):** durable order intents, client order IDs, submit/cancel/replace lifecycle, idempotency, broker acknowledgements and terminal states.
5. **Execution Adapters:** venue-specific authenticated adapters behind a narrow interface; credentials isolated from strategy code and never exposed to model prompts, logs or browser clients.
6. **Position & Cash Ledger:** immutable fill events, fee/funding/borrow records, cash movements, position lots, realized/unrealized P&L and balance snapshots.
7. **Reconciliation:** compare internal intents/orders/fills/positions/balances against venue records; classify discrepancies and block unsafe new exposure.
8. **Supervisor & Recovery:** durable workers, leases/fencing, restart recovery, stale-feed detection, uncertain-submit resolution, circuit breakers, alerts and operator controls.
9. **Performance Evaluation:** walk-forward research, out-of-sample evaluation, paper/live shadow tracking, cost attribution and independently reproducible reports.

Use ODEI's existing tenant isolation, audit and approval patterns. Do not introduce a competing orchestration framework or allow an LLM agent to bypass deterministic risk and OMS controls.

## 3. End-to-end lifecycle contract

Every strategy run must be traceable through these stages:

1. **Research:** define universe, data sources, timestamps, data rights, hypotheses and exclusions.
2. **Generate:** calculate features/signals from point-in-time data; persist strategy version, input window and reproducibility metadata.
3. **Evaluate:** validate signal freshness, confidence/calibration, expected edge after estimated costs, liquidity and portfolio-level impact.
4. **Authorize:** risk engine evaluates hard limits and account/strategy permissions. A model or strategy cannot override a denial.
5. **Create intent:** persist a unique immutable order intent before network submission. Bind tenant, account, strategy/version, instrument, side, quantity, order type, limit/stop constraints and risk decision.
6. **Submit:** use a venue-supported idempotency/client-order key. On timeout, mark outcome **unknown** and reconcile before retrying; never blindly resubmit.
7. **Manage:** consume acknowledgements, partial fills, cancels, rejects, expiries and replacements as append-only events.
8. **Monitor:** continuously evaluate open positions, stops/limits, margin, feed health, venue connectivity and risk drift.
9. **Reconcile:** independently compare orders, fills, fees, funding, balances and positions; maintain a discrepancy queue and halt risk-increasing actions on material mismatch.
10. **Recover:** after restart, recover leases and durable state, query venue truth, deduplicate events, resolve uncertain submissions and resume only after reconciliation.
11. **Close and report:** record all cash flows and costs, calculate realized net P&L, retain evidence and produce an audit-complete run report.

### Durable order state machine

`CREATED → RISK_APPROVED → SUBMITTING → ACKNOWLEDGED → PARTIALLY_FILLED → FILLED`

Alternative terminal or intermediate states: `REJECTED`, `CANCEL_PENDING`, `CANCELLED`, `EXPIRED`, `REPLACE_PENDING`, `UNKNOWN`, `RECONCILIATION_REQUIRED`.

- State transitions must be validated and append-only.
- `UNKNOWN` is not equivalent to failure. Query the venue by client order ID and reconcile before retrying.
- Fills are immutable facts; corrections are compensating events, not destructive edits.
- A cancel acknowledgement does not erase already executed partial fills.
- Every mutation is tenant-, account-, strategy- and order-scoped.

## 4. Non-bypassable risk controls

Risk checks run server-side immediately before every exposure-increasing submission and on relevant order replacements. At minimum:

- Per-order notional and quantity caps.
- Per-instrument, sector/asset-class, strategy and account exposure caps.
- Maximum leverage, margin utilization and concentration.
- Daily loss, rolling drawdown and strategy/account stop thresholds.
- Volatility, spread, market-depth and liquidity constraints.
- Price collars, maximum slippage and stale-price protection.
- Position, open-order and rate limits.
- Funding, borrow, fees and other carrying-cost constraints where applicable.
- Trading-session, venue and instrument eligibility checks.
- Kill switch at account, strategy, tenant and system scope.
- Data-feed, clock-skew, venue-health and reconciliation circuit breakers.
- Explicit handling of shorting, derivatives, liquidation and negative-balance risks; disabled unless specifically supported and reviewed.

Risk limits must be configurable with safe defaults, versioned, audited and fail closed. No model-generated instruction, prompt, strategy plugin or operator convenience path may bypass them. Emergency close/reduce-only behavior must be separately designed and tested; it must not accidentally increase exposure.

## 5. Failure and recovery requirements

The service must handle, with deterministic tests:

- Process death before, during and after order submission.
- Network timeout where venue accepted an order but the response was lost.
- Duplicate webhook, stream event, fill or acknowledgement.
- Out-of-order and delayed venue events.
- Partial fill followed by cancel, reject or replace.
- Expired worker lease and stale worker attempting to write.
- Exchange outage, rate limit, authentication expiry and reconnect.
- Stale or missing market data, sequence gaps and clock drift.
- Database outage, transaction failure and audit-write failure.
- Restart during reconciliation or position management.
- Balance/position disagreement and unknown external/manual orders.

Recovery rules:
- Persist intent and dispatch state before external side effects.
- Use idempotency keys and venue query APIs; never assume exactly-once network delivery.
- Fence every worker mutation by live lease, owner, token, version and expiry in the atomic database update.
- Do not automatically retry an uncertain create-order request until venue state is queried.
- Halt new risk-increasing orders when reconciliation is incomplete or data integrity is uncertain.
- Continue protective monitoring where safely possible; otherwise raise a durable critical incident.
- Require auditable operator resolution for irreconcilable venue discrepancies.

## 6. Performance and profitability evidence contract

A positive backtest alone is insufficient. A strategy may be described as **research-positive** only when a reproducible, leakage-controlled out-of-sample evaluation passes predeclared criteria. It may be described as **forward-tested** only after paper or sufficiently realistic shadow/live observation across a predeclared duration and trade/sample threshold. It may be described as **profitable** only with verified net results and explicit scope, period, venue, instrument universe and risk.

### Required cost model

Net results must include, where applicable:
- Maker/taker commissions and venue fees.
- Bid/ask spread and market impact.
- Realistic slippage, partial fills and rejected/cancelled order effects.
- Funding, borrow, financing and rollover costs.
- Gas, settlement, conversion, custody or withdrawal costs.
- Taxes and other jurisdiction-specific costs where measurable.
- Data, infrastructure and execution costs for strategy economics.

Report gross and net returns separately. Never omit costs because a venue tier, rebate or assumed fill is not verified.

### Research design

- Point-in-time, survivorship-aware and delisted-instrument-aware data.
- No look-ahead, target leakage, future constituent membership or revised data leakage.
- Chronological train/validation/test separation.
- Walk-forward and rolling-window tests across distinct market regimes.
- Purged/embargoed splits where overlapping labels or positions create leakage.
- Strategy selection and parameter tuning isolated from final holdout.
- Multiple-testing and selection-bias controls; retain failed experiments.
- Benchmark against cash/hold and appropriate passive baselines.
- Stress tests for gaps, spread widening, low liquidity, outages and adverse fills.
- Reproducible dataset hashes, code commit, configuration, seeds and run artifacts.

### Mandatory report metrics

- Net total and annualized return, benchmark-relative return.
- Volatility, Sharpe and Sortino with stated sampling and risk-free assumptions.
- Maximum drawdown, drawdown duration and recovery time.
- Calmar ratio and tail loss measures (e.g. expected shortfall).
- Win/loss distribution, profit factor, expectancy and turnover.
- Exposure, leverage, concentration, capacity and liquidity utilization.
- Fees, spread, slippage, funding/borrow and other cost breakdown.
- Trade count, holding period, partial-fill rate, rejection rate and operational error rate.
- Results by instrument, regime, venue and time window, with uncertainty intervals where appropriate.

### Promotion gates

1. **G0 — Research:** reproducible signal and data pipeline; no execution authority.
2. **G1 — Backtest:** leakage and cost controls; untouched out-of-sample holdout; pre-registered acceptance criteria.
3. **G2 — Paper:** live market data, realistic order-book/latency/fee simulation, persistent OMS and reconciliation.
4. **G3 — Shadow:** observe live venue conditions without submitting orders; compare simulated decisions and expected fills with market reality.
5. **G4 — Limited live pilot:** only after legal/compliance, venue, security, operational and risk reviews; explicitly authorized account, low limits, kill switch and human incident escalation.
6. **G5 — Scaled autonomous operation:** only after sustained forward evidence, independent reconciliation, operational resilience and repeatable net performance across regimes.

A gate cannot be skipped because a model is confident or a backtest is attractive. Passing a performance gate does not waive operational, legal or security gates.

## 7. Required evidence and test matrix

| Area | Minimum evidence |
|---|---|
| Market data | Source provenance, freshness, gap detection, replay determinism, timestamp and schema validation |
| Signals | Deterministic replay, strategy versioning, feature parity, no future data, calibration report |
| Risk | Boundary/property tests, concurrency tests, malformed-input denial, limit race tests, kill-switch tests |
| OMS | Idempotency, state-transition, duplicate/out-of-order event, partial-fill and uncertain-submit tests |
| Adapters | Contract tests, sandbox/paper integration, authentication expiry, rate-limit and outage tests |
| Ledger | Immutable fill/cost accounting, duplicate suppression, realized/unrealized P&L reconciliation |
| Recovery | Crash injection at every lifecycle boundary, restart replay, lease fencing and uncertain-submit recovery |
| Reconciliation | Venue-vs-internal orders/fills/balances/positions, discrepancy classification and risk halt |
| Backtesting | Leakage tests, cost model validation, holdout isolation, walk-forward and regime analysis |
| Forward test | Time-stamped paper/shadow logs, realistic fills/costs, uptime and operational incident report |
| Governance | Tenant isolation, RBAC, secrets handling, audit completeness, approvals and kill-switch ownership |

## 8. Explicitly prohibited until gates pass

- Real-money order submission or custody activation.
- Unattended leverage, shorting or derivatives.
- Treating paper fills as actual fills.
- Promoting in-sample or repeatedly tuned results as out-of-sample.
- Calling gross returns net returns.
- Hiding losing strategies, failed periods, fees or operational incidents.
- Retrying unknown submissions without venue reconciliation.
- Allowing LLMs to choose arbitrary account credentials, bypass risk, or directly mutate the ledger.
- Claiming “profitable”, “autonomous”, “production-ready” or “fully reconciled” without corresponding evidence.

## 9. Immediate implementation sequence

Run these as parallel, independently reviewable workstreams while preserving dependencies:

- **A. Market-data contracts:** provenance, freshness, normalized instrument/candle/trade/order-book schemas, deterministic replay.
- **B. Research/backtest harness:** event-driven simulation, point-in-time datasets, realistic costs, leakage checks, walk-forward and report artifacts.
- **C. Risk kernel:** pure deterministic pre-trade checks, portfolio aggregation, configurable hard limits and kill switches.
- **D. OMS + ledger:** durable intent/state machine, idempotent event ingestion, fills and complete cost accounting.
- **E. Venue adapter boundary:** contract-tested paper/sandbox adapter first; live adapter disabled behind explicit configuration and approval.
- **F. Supervisor/reconciliation:** worker lease fencing, restart recovery, unknown-submit resolution, venue-vs-ledger reconciliation.
- **G. Governance/observability:** tenant-scoped permissions, secrets isolation, audit, alerts, incident controls and operator console.
- **H. Strategy evaluation:** strategy registry and versioning, out-of-sample/forward-test evidence and promotion gate automation.

Each workstream must land with tests and evidence. Integration must prove the complete lifecycle; a collection of isolated modules is not sufficient.

## 10. Acceptance definition

ODEI Quant is **autonomous-capable** only when it can research, signal, risk-check, submit, manage, monitor, reconcile and recover through the full durable lifecycle under crash, network, venue and data faults without unsafe duplicate orders or silent ledger divergence.

ODEI Quant is **demonstrably profitable** only when independently reproducible, cost-complete, genuinely out-of-sample and forward-tested evidence shows positive net performance with acceptable risk across predeclared market conditions and periods. No fixed return target or risk threshold is invented by this document; these must be pre-registered by the accountable product/risk owners before the holdout is evaluated.

**Current status:** These are acceptance requirements. This document does not assert that any gate has passed.
