# Canonical ODEI Studio Module Catalog

> **Snapshot date: 2026-12-27.** This catalog is reconciled to the protected `main` branch at the start of this documentation update. Open PRs, branch-local implementations and passing checks on unmerged commits are tracked as work in progress and are not counted as merged capabilities.

**Counting rule:** Modules are logical product/workstream units, not every package, route, file or upstream specification. “Built foundation” means a capability has a merged implementation and baseline tests; it does not mean production-ready. “Partial” means a foundation exists but its complete acceptance contract is unfinished. “Planned” means no complete implementation exists. CI is evidence for a commit, not production acceptance.

## Executive counts

| Status | Modules | Share |
|---|---:|---:|
| Built foundation | 4 | 13.3% |
| Partial / in progress | 24 | 80.0% |
| Planned / not built | 2 | 6.7% |
| **Total** | **30** | **100%** |

No “built foundation” label implies production-ready. Counts describe the mainline inventory, not the sum of all open PRs.

## Module inventory

| ID | Module | Status | Evidence / next acceptance gate |
|---|---|---|---|
| M01 | API service foundation, config and health | Built | FastAPI, config validation, health/readiness; deploy and operations acceptance remains |
| M02 | ODID browser authentication and identity | Partial | PKCE/token lifecycle foundation; real issuer/audience/callback/JWKS staging validation |
| M03 | Organization, project, tenant access and role policy | Partial | Server authorization and project membership; complete route-by-route isolation, provisioning/invitations/transfer |
| M04 | Local companion pairing and bounded read-only workspace | Built | Loopback pairing and bounded native reads; signed installer/device acceptance and identity lifecycle |
| M05 | Workspace editor, browser and multi-card UI | Partial | Initial workspace shell; canonical editor, UX, accessibility and responsive product acceptance |
| M06 | NEXUS chat and streaming | Partial | Authenticated consented chat and SSE; provider production configuration, acceptance and richer capabilities |
| M07 | Durable owner-scoped conversations | Built | Persistence, bounded transcripts and optimistic concurrency; retention/encryption operational proof |
| M08 | Attached-excerpt inspection tools | Partial | Bounded read-only excerpt tools; safe project-wide retrieval and provenance |
| M09 | Durable task records and append-only task events | Built | Mongo-backed task persistence/events; transaction-capable Mongo and full operational acceptance |
| M10 | Task planning, approval and execution lifecycle | Partial | Plan/approval and task foundations; complete execution loop, durable dispatch and failure handling |
| M11 | Patch proposal creation and review | Partial | Persisted bounded proposals; complete multi-file transactional application |
| M12 | Companion-approved local patch apply | Partial | Signed challenge-bound apply and replay protections under active PR review; multi-file transactions, rollback and crash recovery |
| M13 | Repository indexing, intelligence and retrieval | Partial | Indexing/search foundations and semantic validation work under review; owner-approved retrieval-quality benchmark and semantic-provider acceptance |
| M14 | Durable execution runs, events and history | Partial | Persisted runs, leases, cancellation and continuation recovery foundations; full crash/race/recovery acceptance |
| M15 | Isolated OCI execution sandbox | Partial | OCI restrictions and bounded execution; dedicated hardened runtime and hostile-code acceptance |
| M16 | Execution worker lifecycle and fleet operations | Partial | Worker/lease foundations; deployed fleet, monitoring, scale and crash/recovery drills |
| M17 | Parallel jobs/worktree orchestration | Partial | Durable job foundations; end-to-end agent/worktree orchestration |
| M18 | MAC server-enforced platform RBAC | Partial | Server-owned issuer/subject assignments and validation hardening; complete route coverage, operator provisioning and review |
| M19 | MAC environment revisions and approvals | Partial | Draft/revision/two-person approval/promote/rollback foundations; external vault/provider acceptance |
| M20 | MAC deployment ledger and worker | Partial | Deployment attempt/worker foundation and receipt-integrity work; real provider reconciliation, rollback and worker operations |
| M21 | MAD telemetry, incidents and alerting | Partial | Metrics/incident APIs and dashboard foundations; real telemetry, delivery, SLOs and on-call acceptance |
| M22 | MCP gateway and tool governance | Partial | Configured server/schema foundation; provider lifecycle, policy and end-to-end governed tool loop |
| M23 | GitHub App and repository integration | Partial | GitHub App client foundations; production app installation, scopes, webhook and action acceptance |
| M24 | Electron desktop host and privileged bridge | Partial | Desktop host/bridge exists; IPC security, signing, installers and OS acceptance |
| M25 | MAC synthetic demo-data controls | Partial | Lifecycle API/console and bounded fixture preview foundations; product-wide demo filtering/labels and autonomous cross-module test journeys |
| M26 | CI, unit/integration/browser automation and supply-chain checks | Partial | CI/security workflows exist; full coverage, deterministic acceptance, branch protection and platform matrix |
| M27 | Authenticated browser QA, accessibility and visual regression | Partial | Playwright shell and selected authenticated journeys; conversation/task/patch/companion/MAC/MAD journeys, keyboard/screen-reader/axe checks and deterministic visual baselines |
| M28 | Complete autonomous agent loop: tools, verify, repair, review | Partial | Agent runtime, governed inspection and durable stop/resume foundations exist; durable approval-to-write dispatch, independent verification and bounded repair acceptance remain absent |
| M29 | Agents Window, CLI, cloud/background agent experiences | Partial | Read-only CLI prototype and durable Agent run/continuation foundations exist; complete user-facing Agents Window, CLI write governance and production cloud/background runtime remain incomplete |
| M30 | Provider/infrastructure operations and production release | Partial | Deployment matrix/docs and provider foundations; concrete adapters, staging, secrets, storage, monitoring, backup/restore and rollback acceptance |

## Definition of done (applies to every module)

A module is only **Built** after:
1. implementation and source audit are complete for its scope;
2. tests include success, denial, boundary, failure and regression cases appropriate to the risk;
3. exact-head CI and security checks are recorded;
4. documentation and API/UI contracts are synchronized;
5. no unresolved inconsistency or known blocker is hidden;
6. production dependencies and operational acceptance are separately labeled.

## Reconciliation policy

- This file describes the protected `main` snapshot only. A feature in an open PR remains branch-local until merged.
- A PR's passing checks apply only to the exact commit SHA tested. A later commit requires fresh validation.
- “Built foundation” never implies production readiness, complete security acceptance, or permission to enable privileged operations.
- Production release requires independently verified identity, database readiness, security gates, observability, rollback and user-journey acceptance.
- Update this catalog when a material module change lands on `main`; record the source SHA and validation evidence in the PR description or linked audit.

## Current cross-module acceptance blockers

1. NEXUS write-capable tools remain disabled until approval is bound to the exact run, task, issuer/subject, organization/project, tool and argument digest; approval consumption is atomic and one-use; dispatch is durable/idempotent; recovery is restart-safe; and independent verification/evidence are complete.
2. Organization and project tenant isolation must be proven across every relevant route, repository, background job, cache, export and integration—not just helper-level validation.
3. Companion patch application requires durable replay protection plus complete multi-file transaction, rollback and crash-recovery acceptance.
4. Repository intelligence requires project-scoped authorization, bounded indexing/search, provenance and retrieval-quality evaluation.
5. Agents Window and cloud/background agents require user-facing lifecycle controls, durable job orchestration, interruption recovery and governed permissions.
6. Browser QA must cover authenticated end-to-end journeys, keyboard accessibility, screen readers and deterministic responsive visual baselines.
7. MAC/MAD and provider operations require real provider reconciliation, telemetry delivery, incident recovery, backup/restore and rollback drills.
8. Production remains gated on verified MongoDB readiness, identity configuration, security acceptance and exact deployment/preview validation.

