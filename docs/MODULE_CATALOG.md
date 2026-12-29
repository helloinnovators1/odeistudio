> **Revalidation note (2026-12-28):** The numbered 30-module inventory and its 4/23/3 counts below remain the last reconciled *mainline* snapshot, not a newly completed whole-repository audit. Open feature PRs are not counted as merged modules. Current branch-level evidence includes PR #328 (three-platform desktop package matrix passed; Monaco shipped-bundle runtime proof still open), PR #525 (companion root-identity validation; transaction crash/recovery acceptance still open), PR #547 (MCP schema argument validation), PR #548 (MCP egress proxy requirement; proxy network-policy acceptance still open), PR #545 (NEXUS approval-boundary regression test only), PR #546 (calculation-only partner return primitive), and PR #200 (project lifecycle/dependency gate remains unmerged). Do not update the module counts until each logical module is reconciled against current `main`, exact PR dependencies, tests and issue acceptance. Production remains NO-GO.

# Canonical ODEI Studio Module Catalog

> **Current repository state (2026-12-03):** Module status must be read alongside the latest [PR and Branch Reconciliation](PR_RECONCILIATION_2026-12-03.md); open PRs and passing checks are not counted as merged or production accepted.


**Snapshot date:** 2026-11-30 (branch-local; unmerged changes are identified in the inventory)  
**Audit-start baseline:** repository `main` at `41aeefeb6b3b27a197464e824da366f0e2e6a74c`; current implementation status is reconciled to the 2026-11-29 main snapshot.  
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
