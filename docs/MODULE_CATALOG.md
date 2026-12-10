# Canonical ODEI Studio Module Catalog

> **Current repository state (2026-12-03):** Module status must be read alongside the latest [PR and Branch Reconciliation](PR_RECONCILIATION_2026-12-03.md); open PRs and passing checks are not counted as merged or production accepted.


**Snapshot date:** 2026-12-09 (branch-local; unmerged changes are identified in the inventory)  
**Audit-start baseline:** repository `main` at `aceae134b7eb5acfeaa826aab2ecffd886bc4d06`; this branch-level status includes unmerged lifecycle, companion and governance acceptance PRs and does not count them as merged.  
**Counting rule:** Modules are logical product/workstream units, not every package, route, file or upstream specification. “Built” means a capability has a merged implementation and baseline tests; “Partial” means foundation exists but the complete acceptance contract is unfinished; “Planned” means no complete implementation exists. CI is evidence for a commit, not production acceptance.

## Executive counts

| Status | Modules | Share |
|---|---:|---:|
| Built foundation | 4 | 13.3% |
| Partial / in progress | 23 | 76.7% |
| Planned / not built | 3 | 10.0% |
| **Total** | **30** | **100%** |

No “built foundation” label implies production-ready.

## Module inventory

| ID | Module | Status | Evidence / next acceptance gate |
|---|---|---|---|
| M01 | API service foundation, config and health | Built | FastAPI, config validation, health/readiness; deploy and operations acceptance remains |
| M02 | ODID browser authentication and identity | Partial | PKCE/token lifecycle foundation; real issuer/audience/callback/JWKS staging validation |
| M03 | Organization, project, tenant access and role policy | Partial | Server authorization and project membership; complete route-by-route isolation, provisioning/invitations/transfer |
| M04 | Local companion pairing and bounded read-only workspace | Built | Loopback pairing, native bounded reads; signed installer/device acceptance and identity lifecycle |
| M05 | Workspace editor, browser and multi-card UI | Partial | Initial workspace shell; canonical editor, UX and product parity |
| M06 | NEXUS chat and streaming | Partial | Authenticated consented chat and SSE; provider production configuration, acceptance and richer capabilities |
| M07 | Durable owner-scoped conversations | Built | Persistence, bounded transcripts, optimistic concurrency and tests; retention/encryption operational proof |
| M08 | Attached-excerpt inspection tools | Partial | Bounded read-only excerpt tools; safe project-wide retrieval and provenance |
| M09 | Durable task records and append-only task events | Built | Mongo-backed task persistence/events and workspace snapshot retention cleanup (PR #139); transaction-capable Mongo and full operational acceptance |
| M10 | Task planning, approval and execution lifecycle | Partial | Plan/approval and task foundations; complete execution loop and failure handling |
| M11 | Patch proposal creation and review | Partial | Persisted bounded proposals; complete multi-file transactional application |
| M12 | Companion-approved local patch apply | Partial | Signed challenge-bound single-file apply; journaled multi-file transactions, rollback, crash recovery |
| M13 | Repository indexing, intelligence and retrieval | Partial | PR #128 path/index hardening and PR #139 marker-safe deletion/lifecycle cleanup merged; this branch adds authenticated project-scoped exact search and source citations in the browser. Owner-approved retrieval-quality benchmark and semantic-provider acceptance remain |
| M14 | Durable execution runs, events and history | Partial | Persisted runs, leases, cancellation/history foundations; failure/race/recovery acceptance |
| M15 | Isolated OCI execution sandbox | Partial | OCI restrictions and bounded execution; dedicated hardened runtime and hostile-code acceptance |
| M16 | Execution worker lifecycle and fleet operations | Partial | Worker/lease foundations; deployed fleet, monitoring, scale, crash/recovery drills |
| M17 | Parallel jobs/worktree orchestration | Partial | Durable job foundations; end-to-end agent/worktree orchestration |
| M18 | MAC server-enforced platform RBAC | Partial | Server-owned issuer/subject assignments; operator provisioning, full policy tests and review |
| M19 | MAC environment revisions and approvals | Partial | Draft/revision/two-person approval/promote/rollback draft; external vault/provider acceptance |
| M20 | MAC deployment ledger and worker | Partial | Deployment attempt/worker foundation; real provider reconciliation, rollback and worker operations |
| M21 | MAD telemetry, incidents and alerting | Partial | Metrics/incident APIs and dashboard foundations; real telemetry, delivery, SLOs and on-call acceptance |
| M22 | MCP gateway and tool governance | Partial | Configured server/schema foundation; provider lifecycle, policy and end-to-end governed tool loop |
| M23 | GitHub App and repository integration | Partial | GitHub App client foundations; production app installation, scopes, webhook and action acceptance |
| M24 | Electron desktop host and privileged bridge | Partial | Desktop host/bridge exists; IPC security remediation PR, signing, installers and OS acceptance |
| M25 | MAC synthetic demo-data controls | Partial / in implementation | PR #136 merged lifecycle API/console; PR #137 merged bounded read-only fixture preview. Product-wide demo filtering/labels and autonomous cross-module test journeys remain |
| M26 | CI, unit/integration/browser automation and supply-chain checks | Partial | CI and security workflows exist; full coverage, deterministic acceptance, branch protection and platform matrix |
| M27 | Authenticated browser QA, accessibility and visual regression | Partial | Playwright shell coverage plus this branch's authenticated ODID project repository-search/citation journey; conversation/task/patch/companion/MAC/MAD journeys, keyboard/screen-reader/axe checks and deterministic visual baselines remain |
| M28 | Complete autonomous agent loop: tools, verify, repair, review | Planned | Governed tools, isolated tests, repair loop, approvals and complete audit |
| M29 | Agents Window, CLI, cloud/background agent experiences | Planned | Durable resumable sessions, user-facing UI/CLI and production runtime |
| M30 | Provider/infrastructure operations and production release | Partial | Deployment matrix/docs; concrete adapters, staging, secrets, storage, monitoring, backup/restore and rollback acceptance |

## Current branch-level reconciliation (2026-12-09)

The current-main implementation line is being consolidated in draft PR #200 (targeting `main`). It carries the project-resource audit/lifecycle work from #169, cancellation-before-start from #173, artifact retention from #174, and the unique project-deletion drain behavior preserved from legacy #147. The same branch now includes the durable per-workspace companion deletion barrier and regression coverage previously isolated in #197.

The branch-level implementation now includes:
- Owner-tombstone-gated execution-run draining: queued runs are terminalized, live worker leases receive cancellation signals without unsafe revocation, and expired/missing leases are terminalized with task/event/audit updates.
- Parallel-job draining: queued/blocked jobs are cancelled, live leases are signalled, stale leases are revoked, and group state is reconciled.
- Artifact and snapshot deletion markers with active-run reference checks and resumable cleanup.
- Repository-index purge blocked while active execution runs, parallel jobs or consuming merge approvals remain.
- A per-root durable companion lease barrier that waits for the active filesystem writer, persists the deletion fence and rejects later writes/recovery for that workspace.
- Regression tests for drain batches, cancellation, tenant scoping, index blockers, tombstone cleanup and lease restart persistence.

**Not accepted / not enabled:** this is not a complete deletion coordinator. The owner-authorized project tombstone API/workflow and cross-resource coordinator, active-run/merge drain completion and retry sequencing, end-to-end restart fault injection, Windows 10 build 18362.1256 device acceptance and independent security review remain gates. Snapshot upload-intent/GridFS reconciliation is implemented in this branch but still requires end-to-end deletion fault-injection acceptance. No public deletion endpoint has been enabled.

The consolidated draft PR #200 now includes snapshot checksum/GridFS upload-intent recovery, project deletion drains, durable companion barriers and the dependency/security remediation. Protected-main ruleset/required-check reconciliation remains in draft PR #201. These changes remain unmerged and must not be counted as production-complete.

## Definition of done (applies to every module)

A module is only **Built** after:
1. implementation and source audit are complete for its scope;
2. tests include success, denial, boundary, failure and regression cases appropriate to the risk;
3. exact-head CI and security checks are recorded;
4. documentation and API/UI contracts are synchronized;
5. no unresolved inconsistency or known blocker is hidden;
6. production dependencies and operational acceptance are separately labeled.

## Reconciliation policy

This catalog is the canonical module count/status table. Update it in the same PR as module code, tests and roadmap changes. Historical snapshots are preserved but must be labeled historical and must not override the newest snapshot. Never infer completion from a design doc, PR existence, passing CI alone or a deployment status from an older commit.
