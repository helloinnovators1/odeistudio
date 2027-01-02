# Canonical ODEI Studio Module Catalog

> **Historical repository reconciliation (2026-12-03):** The module counts and evidence below are a dated snapshot, not a current 2026-12-31 status. Reconcile each module against current mainline code and exact-head checks; open PRs and passing checks are not counted as merged or production accepted. See the [Holistic Ecosystem Documentation Audit](ECOSYSTEM_DOCUMENTATION_AUDIT_2026-12-31.md) for the current audit pointer.

> **2027-01-02 continuation:** Newer branch-level CI and open acceptance gaps are recorded in the audit's [January 2 addendum](ECOSYSTEM_DOCUMENTATION_AUDIT_2026-12-31.md#continuation-addendum--2027-01-02). The module counts below remain a historical snapshot until each module is reconciled against the current merged baseline; draft PRs are not counted as delivered.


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

The 2026-11-30 catalog snapshot and 2026-12-03 reconciliation pointer above are historical. The full 136-file documentation content retrieval and semantic review of all 135 source documents are recorded in [Holistic Ecosystem Documentation Audit](ECOSYSTEM_DOCUMENTATION_AUDIT_2026-12-31.md): 134 files on the audited main baseline plus two audit additions. Markdown semantic review is complete for that audited tree; source-to-code reconciliation, non-Markdown specifications/assets and external-system verification remain active. Do not count open/draft PRs as merged modules. Reconcile each module against current main code, exact-head checks, and external acceptance before changing its status. **Open-PR inventory snapshot (2026-12-31):** A complete four-page GitHub API enumeration returned 356 open pull requests spanning #188–#643: 342 drafts and 14 non-drafts. Title-based categorization: 104 NEXUS/agent, 65 desktop/companion, 33 repository-intelligence, 31 MAC/deployment, 30 frontend/IDE, 24 documentation, 24 MCP/tools, 17 MAD/operations, 6 CI/security and 22 other. These are queue labels, not completion counts. Use the live [open pull request list](https://github.com/helloinnovators1/odeistudio/pulls) for current state; reconcile stacked bases, duplicates and stale branches before merging. This is a large stacked queue spanning NEXUS approval/dispatch, companion journaling and crash recovery, MCP egress/schema controls, repository indexing/retrieval, MAC/MAD deployment and telemetry, frontend/desktop/accessibility, documentation/publication, and partner/finance documentation. None is merged or counts as a completed module. Use the live [open pull request list](https://github.com/helloinnovators1/odeistudio/pulls) rather than this snapshot for current state. Key dependency chains include #634 → #641 → #642 → #638, #634 → #643, #542 → #545 → #584 → #585, and #635 → #636. Reconcile stacked bases, duplicates and exact-head checks before merging any work.
## Exact-head module evidence refresh — 2026-12-31 UTC

The 2026-11-30 inventory above remains a historical module-count baseline. The following open-PR evidence updates the affected modules but does not change any module to Built or production accepted:

| Module | New branch evidence | Status and remaining acceptance |
|---|---|---|
| M05 — Workspace editor, browser and multi-card UI | PR #641 head `fa8d10b31f1f5022dd4aecd77d2957d76d57a2bc`: API CI `53131725884` passed 8/8 and Security `53131725787` passed 5/5. Responsive/short-height browser coverage and the new visible-control accessible-name/image-alt/main-landmark smoke test passed after fixing the hidden home file-picker label. Full authenticated journeys, axe/WCAG, screen-reader/manual keyboard review, deterministic visual baselines, real-device acceptance and hosted frontend preview remain. | Partial. Authenticated product journeys, accessibility scans/screen-reader review, visual baselines, real-device and hosted frontend preview acceptance remain. |
| M12 — Companion-approved local patch apply | PR #645 head `db42b8870a5a4296fd37358f32e2b2a900d546f4`: push/PR API CI and Security passed; PR container build passed. Canonical lowercase SHA-256 workspace-root identity is validated at prepare and persisted receipt/recovery reads. | Partial. Multi-file all-or-nothing transaction semantics, full fault injection, Windows/POSIX crash recovery and device acceptance remain. |
| M13 — Repository indexing, intelligence and retrieval | PR #646 head `7235cafbc668c5ec17394b80897928bea7a50736`: API CI `53131829013` passed 8/8 and Security Scanning `53131828971` passed 5/5 after synchronizing the validated web/desktop dependency manifests and lockfiles. The code adds conservative JS/TS comment/string masking and regression coverage against false symbol/reference edges. Current canonical docs describe tenant/project/revision-scoped files, symbols, references, imports and chunks, stale-snapshot fail-closed behavior, provenance hashes and bounded exact/semantic retrieval. | Partial. Broader language-aware parsing, robust exclusions, deletion propagation, measured retrieval-quality evaluation and authenticated UI provenance acceptance remain. |
| M27 — Authenticated browser QA, accessibility and visual regression | PR #641 exact-head responsive/short-height coverage and the new accessibility smoke test passed (API CI 8/8; Security 5/5). The smoke test found and drove correction of a missing accessible name on the home file picker. | Partial. Full authenticated conversation/task/patch/companion/MAC/MAD journeys, axe-level checks, assistive-technology review and deterministic screenshots remain. |
| M30 — Provider/infrastructure operations and production release | PR #643 head `8a07ff006d6adff2eb21283ba5c59e56d07ecec0`: API CI 8/8, Security 5/5, Container Build 1/1; dependency audits zero vulnerabilities. | Partial. Staging Atlas/load/recovery, live ODID, vault, worker fleet, provider adapters, monitoring, backup/restore and release rollback remain. Vercel/Namecheap/Bluehost compatibility is documented as separate capability-gated adapters; no live provisioning is claimed. |

undefined

Do not infer that any open PR is merged or that CI success means production readiness. Preserve the existing 30-module logical inventory until a full current-source reconciliation justifies changing it.


## Model training and fine-tuning status

The current 30-module catalog does not establish a complete ODEI-native model-training module. NEXUS inference/provider integrations and repository embedding/retrieval foundations are distinct from training. The AI Contribution and Privacy Center is a product/security specification; it explicitly does not prove that contribution ingestion or a training pipeline is implemented.

Treat native dataset management, training/fine-tuning orchestration, checkpoint lineage, evaluation, model registry/promotion, serving and unlearning as **not verified / not delivered** until each has implementation, automated tests and operational acceptance evidence. Do not count model-provider inference or embedding generation as model training. If native model training is approved as a product capability, add it as a separately scoped module with privacy, consent, tenant isolation, compute-cost, safety-evaluation and rollback gates rather than inflating the existing module completion counts.

### Current continuation evidence — 2027-01-01

| Workstream | Exact-head evidence | Remaining boundary |
|---|---|---|
| M05 / M27 — frontend responsiveness and accessibility | PR #641 `fa8d10b31f1f5022dd4aecd77d2957d76d57a2bc`: API CI 8/8 and Security 5/5. | Responsive viewport/short-height and a narrow accessible-name smoke test passed. Authenticated journeys, full WCAG/axe and screen-reader review, visual baselines, physical devices and hosted frontend preview remain. |
| M13 — repository indexing | PR #646 `7235cafbc668c5ec17394b80897928bea7a50736`: API CI 8/8 and Security 5/5. | JavaScript/TypeScript lexical false-positive reduction is a narrow increment, not complete AST parsing, cross-language symbol resolution, incremental indexing or measured retrieval acceptance. |
| M12 — companion journals | PR #645 `db42b8870a5a4296fd37358f32e2b2a900d546f4`: API CI 8/8, Security 5/5 and Container Build 1/1. | Cross-process write fencing, complete fault-injection, Windows/POSIX crash/power-loss acceptance and full UI integration remain. |
| M30 — MongoDB readiness | PR #643 `8a07ff006d6adff2eb21283ba5c59e56d07ecec0`: API CI 8/8, Security 5/5 and Container Build 1/1. | Actual staging Atlas topology, load/pool saturation, p95/p99 latency, primary failover, cancellation and backup/restore remain. |
| Documentation audit | PR #642 latest head `3cd3411aeab6fc2ca7f1e097a09b3ecdcdd40731` includes 4 canonical reconciliation batches and a 12-file CI/deployment config review. Previous audit-branch API CI at `571fa0f57fa3f950130229a1254f3d26543104e9` passed 9/9. Latest head API CI is pending; latest Security Scanning was queued at last poll. | Do not claim latest-head validation or complete audit until its checks finish and remaining docs/source/non-Markdown files are reviewed. |

The audit branch also added weekly Dependabot coverage for apps/desktop and synchronized the web/desktop package manifests and lockfiles from the validated PR #641 dependency baseline. This is a branch-level change; no production deployment or protected-main merge occurred.


## Current acceptance evidence — 2027-01-02

The NEXUS and frontend module statuses below must be read with the following latest branch-level evidence:
- Authenticated conversation lifecycle: PR #654 passes API CI 8/8 and Security Scanning 5/5.
- Authenticated task planning/owner approval: PR #656 passes API CI 8/8 and Security Scanning 5/5; test asserts approval does not dispatch execution.
- Accessible-name parser regression: PR #652 passes API CI 8/8, Security Scanning 5/5, Playwright 34/34 and authenticated ODID 1/1.
- Patch proposal review: PR #657 browser job passes general Playwright 34/34 and authenticated journeys 4/4; API CI and Security Scanning are not yet complete at this snapshot.

These are draft/branch results, not merged-main, staging or production acceptance. Keep issue #64 open until patch apply, companion recovery, MAC/MAD, axe/screen-reader, visual-baseline and real-device journeys pass. Keep write-capable NEXUS tools disabled until durable approval consumption and restart recovery pass.


## Superseding PR #657 validation — 2027-01-02

The earlier pending statement above is superseded: PR #657 exact head `19d5f2b1f4c3db7213666b7f8dbe9b6dae94e5e5` passed API CI 8/8 and Security Scanning 5/5. General Playwright passed 34/34 and authenticated journeys 4/4. The patch review journey exercises project-scoped proposal list/detail, diff review, owner approve/reject and expected-version checks; it asserts no local apply or companion call. This is mocked, draft branch acceptance only. The remaining issue #64 and NEXUS write-tool gates remain open.
