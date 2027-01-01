# Canonical ODEI Studio Module Catalog

> **Historical repository reconciliation (2026-12-03):** The module counts and evidence below are a dated snapshot, not a current 2026-12-31 status. Reconcile each module against current mainline code and exact-head checks; open PRs and passing checks are not counted as merged or production accepted. See the [Holistic Ecosystem Documentation Audit](ECOSYSTEM_DOCUMENTATION_AUDIT_2026-12-31.md) for the current audit pointer.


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
| M11 | Patch proposal creation and review | Partial | Persisted bounded proposals and owner decisions; NEXUS multi-file UI workflow and all-or-nothing filesystem atomicity remain incomplete; companion backend batch service exists |
| M12 | Companion-approved local patch apply | Partial | Bounded signed multi-file companion batches with durable journal/recovery foundation (PRs #111/#116); NEXUS UI still one-file. Mandatory journal/lease enforcement, persisted-manifest validation (PR #634), all-or-nothing filesystem atomicity and target-device recovery acceptance remain open |
| M13 | Repository indexing, intelligence and retrieval | Partial | PR #128 path/index hardening and PR #139 marker-safe deletion/lifecycle cleanup merged; draft PR #632 adds authenticated project-scoped exact search and source citations in the browser. Owner-approved retrieval-quality benchmark and semantic-provider acceptance remain |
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
| M24 | Electron desktop host and privileged bridge | Partial | Desktop host/bridge exists; PR #138 merged IPC origin/path and Git pathspec hardening; signing, installers and OS acceptance remain |
| M25 | MAC synthetic demo-data controls | Partial / in implementation | PR #136 merged lifecycle API/console; PR #137 merged bounded read-only fixture preview. Product-wide demo filtering/labels and autonomous cross-module test journeys remain |
| M26 | CI, unit/integration/browser automation and supply-chain checks | Partial | CI and security workflows exist; full coverage, deterministic acceptance, branch protection and platform matrix |
| M27 | Authenticated browser QA, accessibility and visual regression | Partial | Playwright shell coverage; draft PR #632 adds authenticated ODID project repository-search/citation journey, and PR #633 adds dialog keyboard focus lifecycle. Conversation/task/patch/companion/MAC/MAD journeys, screen-reader/axe checks and deterministic visual baselines remain |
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


## Documentation audit reconciliation — 2026-12-31

The 2026-11-30 catalog snapshot and 2026-12-03 reconciliation pointer above are historical. The full 136-file documentation content retrieval is recorded in [Holistic Ecosystem Documentation Audit](ECOSYSTEM_DOCUMENTATION_AUDIT_2026-12-31.md): 134 files on the audited main baseline plus two audit additions. All 136 contents have been retrieved; line-by-line semantic/source-to-code reconciliation remains active. Do not count open/draft PRs as merged modules. Reconcile each module against current main code, exact-head checks, and external acceptance before changing its status. **Open-PR inventory snapshot (2026-12-31):** A complete four-page GitHub API enumeration returned 356 open pull requests spanning #188–#643: 342 drafts and 14 non-drafts. Title-based categorization: 104 NEXUS/agent, 65 desktop/companion, 33 repository-intelligence, 31 MAC/deployment, 30 frontend/IDE, 24 documentation, 24 MCP/tools, 17 MAD/operations, 6 CI/security and 22 other. These are queue labels, not completion counts. Use the live [open pull request list](https://github.com/helloinnovators1/odeistudio/pulls) for current state; reconcile stacked bases, duplicates and stale branches before merging. This is a large stacked queue spanning NEXUS approval/dispatch, companion journaling and crash recovery, MCP egress/schema controls, repository indexing/retrieval, MAC/MAD deployment and telemetry, frontend/desktop/accessibility, documentation/publication, and partner/finance documentation. None is merged or counts as a completed module. Use the live [open pull request list](https://github.com/helloinnovators1/odeistudio/pulls) rather than this snapshot for current state. Key dependency chains include #634 → #641 → #642 → #638, #634 → #643, #542 → #545 → #584 → #585, and #635 → #636. Reconcile stacked bases, duplicates and exact-head checks before merging any work.
## Exact-head module evidence refresh — 2026-12-31 UTC

The 2026-11-30 inventory above remains a historical module-count baseline. The following open-PR evidence updates the affected modules but does not change any module to Built or production accepted:

| Module | New branch evidence | Status and remaining acceptance |
|---|---|---|
| M05 — Workspace editor, browser and multi-card UI | PR #641 head `b947b035bfd60c00a8056f10f45673497a41bb43`: API CI 8/8, Security 5/5 on push and PR; Web Vitest 141 tests, Playwright 30/30 and ODID auth smoke 1/1. | Partial. Authenticated product journeys, accessibility scans/screen-reader review, visual baselines, real-device and hosted frontend preview acceptance remain. |
| M12 — Companion-approved local patch apply | PR #645 head `db42b8870a5a4296fd37358f32e2b2a900d546f4`: push/PR API CI and Security passed; PR container build passed. Canonical lowercase SHA-256 workspace-root identity is validated at prepare and persisted receipt/recovery reads. | Partial. Multi-file all-or-nothing transaction semantics, full fault injection, Windows/POSIX crash recovery and device acceptance remain. |
| M13 — Repository indexing, intelligence and retrieval | Current canonical docs describe persistent tenant/project/revision-scoped files, symbols, references, imports and chunks, stale-snapshot fail-closed behavior, provenance hashes and bounded exact/semantic retrieval. | Partial. Broader language-aware parsing, robust exclusions, deletion propagation, measured retrieval-quality evaluation and authenticated UI provenance acceptance remain. |
| M27 — Authenticated browser QA, accessibility and visual regression | PR #641 responsive and auth smoke coverage passed as above. | Partial. Full authenticated conversation/task/patch/companion/MAC/MAD journeys, axe-level checks, assistive-technology review and deterministic screenshots remain. |
| M30 — Provider/infrastructure operations and production release | PR #643 head `8a07ff006d6adff2eb21283ba5c59e56d07ecec0`: API CI 8/8, Security 5/5, Container Build 1/1; dependency audits zero vulnerabilities. | Partial. Staging Atlas/load/recovery, live ODID, vault, worker fleet, provider adapters, monitoring, backup/restore and release rollback remain. Vercel/Namecheap/Bluehost compatibility is documented as separate capability-gated adapters; no live provisioning is claimed. |

**Documentation audit:** PR #642 head `c713bcaf2f697b6ef85611533cf1f7e12b84a441` semantically classifies all 47 historical mirror Markdown files and has begun canonical source-to-code review. Its latest exact-head CI was pending/not fully materialized at last poll. Do not mark documentation audit complete until the 136-file retrieval inventory, canonical/non-Markdown source reconciliation and contradictions are resolved.

Do not infer that any open PR is merged or that CI success means production readiness. Preserve the existing 30-module logical inventory until a full current-source reconciliation justifies changing it.


## Model training and fine-tuning status

The current 30-module catalog does not establish a complete ODEI-native model-training module. NEXUS inference/provider integrations and repository embedding/retrieval foundations are distinct from training. The AI Contribution and Privacy Center is a product/security specification; it explicitly does not prove that contribution ingestion or a training pipeline is implemented.

Treat native dataset management, training/fine-tuning orchestration, checkpoint lineage, evaluation, model registry/promotion, serving and unlearning as **not verified / not delivered** until each has implementation, automated tests and operational acceptance evidence. Do not count model-provider inference or embedding generation as model training. If native model training is approved as a product capability, add it as a separately scoped module with privacy, consent, tenant isolation, compute-cost, safety-evaluation and rollback gates rather than inflating the existing module completion counts.
