# ODEI Studio Implementation Roadmap

> **Historical repository baseline (2026-12-03):** See [PR and Branch Reconciliation](PR_RECONCILIATION_2026-12-03.md) for the latest mainline baseline, outstanding PR dependencies and next implementation order.

> **Current continuation pointer (2027-01-02):** The [Holistic Ecosystem Documentation Audit](ECOSYSTEM_DOCUMENTATION_AUDIT_2026-12-31.md#continuation-addendum--2027-01-02) contains the latest branch-level evidence for responsive frontend work, NEXUS parallel jobs, standalone hosting smoke checks, documentation review and the authenticated conversation test. Historical checklists and PR counts below must not be read as live status. Draft PRs remain unmerged; production remains NO-GO.


This roadmap is dependency ordered. Status is based on merged source and test evidence; a design document, open PR or passing CI alone does not equal completion or production readiness.

## Authoritative status — 2026-11-29

**Historical baseline warning:** the following 2026-11-29 status is retained for audit history. See the 2026-12-31 continuation snapshot above for current PR evidence.

## Current continuation snapshot — 2026-12-31

The 2026-11-29 status block and historical phase checkboxes below are a dated baseline, not a current completion certificate. Current exact-head workstreams:

**Repository queue warning:** the complete four-page 2026-12-31 GitHub open-PR query returned 356 open PRs (#188–#643): 342 drafts and 14 non-drafts. They span NEXUS, companion recovery, MCP, repository indexing, MAC/MAD, frontend/desktop, documentation and partner/finance work. Passing checks on one branch does not make its stacked dependencies mergeable; reconcile the live [open PR list](https://github.com/helloinnovators1/odeistudio/pulls) before any merge.

- PR #633 consolidates Settings dialog keyboard focus containment, Escape handling and opener restoration; API CI, Security Scanning and Desktop Release passed.
- PR #634 carries companion persisted-manifest validation and dependency remediation; exact-head API CI, Security Scanning, API Container Build and Desktop Release passed. It remains open.
- PR #641 contains hosted companion offline UX, responsive-width coverage, removal of conflicting legacy mobile grid rules and short-viewport-height E2E tests. Current #634-based head `34a4ccd018604fe004d2bc57c36106a6a4cbad1a` passes API CI 8/8 and Security Scanning 5/5; the short-height E2E matrix passes. Desktop packaging/security baseline is covered by #634's passing Desktop Release; PR #641 itself changes only web workspace behavior.
- PR #642 retrieved all 136 Markdown-family document contents and corrects cross-document contradictions; current audit-report head `b1496743e87c9a3fa4606f1d0511bca5f55c2b5f` passed API CI 9/9 and Security Scanning 5/5. Exhaustive semantic/source-to-code review remains open.
- PR #638 publishes only docs/public, rejects restricted paths/symlinks and out-of-allowlist or missing local document links, validates the repository/docs root before clearing output, and pins DOMPurify 3.5.2 and Marked 18.4.5. It is synchronized with #642 at merge head `77198c15d96f9fea46299221cd018cb67d5d86c9`; API CI 9/9, Security Scanning 5/5 and public HTML publication 1/1 passed, and GitHub reports mergeable. The PR remains a draft; private/internal documentation is not privately hosted.
- PR #643 adds MongoDB pool limits and bounded readiness/network budgets; API CI, API Container Build and Security Scanning passed on the PR #634 base. Representative staging latency and pool-saturation benchmarks remain unmeasured.
- PR #636 is synchronized with #635 at merge head `310e1519e0a771e53529feb1f2bc2e346a8f0817`; it preserves worker identity validation and provider deployment-ID immutability, and passed API CI 8/8, Security Scanning 5/5 and API Container Build 1/1. GitHub reports mergeable against #635. PR #635's Windows/Linux packaging passed; macOS packaging remains queued.
- PR #585 adds call-bound approval transport and a single-use approval regression; current head `0183b20c33a75c38fce6983644790fb50d3833fe` passed API CI 8/8, Security Scanning 5/5 and API Container Build 1/1. The full durable approval issuance/dispatch/recovery lifecycle remains incomplete and write tools remain disabled.
- PR #635 adds a MAC regression against replacing an already recorded provider deployment identity; API CI 8/8, Security Scanning 5/5 and API Container Build 1/1 passed on head `379f9e7a6e09c96a42e5b2d44b1ec79a3ba4024f`; Desktop Release Windows, Linux and macOS packaging all passed, with release-asset publishing skipped for the PR.
- Vercel's Hobby team hit the `api-deployments-free-per-day` limit (>100 deployments/day). The frontend #641 preview and API #643 preview were not available; the API preview for #641 does not validate the frontend. No quota upgrade or manual preview deployment was attempted. The API production-target deployment is on a feature branch 28 commits behind that branch's tip and needs release-policy reconciliation before cutover.

No PR in this snapshot is treated as merged solely because checks pass. No production deployment, database mutation, secret rotation or traffic cutover is authorized by this status note.

**Audit:** OPEN, ongoing source-by-source. **Production release:** NO-GO.  
**Status snapshot:** 2026-11-29. **Audit-start baseline:** `41aeefeb6b3b27a197464e824da366f0e2e6a74c`.

### Whole-product module status
- **30 logical modules total**
- **4 built foundations**
- **23 partial / in progress**
- **3 planned / not built**

The [Canonical Module Catalog](MODULE_CATALOG.md) is the authoritative, numbered module inventory. It includes every module, status, evidence and next acceptance gate. Status pages and roadmap must be updated together with implementation. Old phase checklists below are historical context; do not let stale dated statements override the current snapshot.

### Built foundation
API foundation; local companion pairing/read-only bounded workspace; durable owner-scoped conversations; durable task/event persistence foundations. These are foundations, not production-ready modules.

### In progress
ODID authentication, tenant/RBAC, workspace editor, NEXUS chat, excerpt inspection, task planning, patch review/application, repository indexing, execution runs/sandbox/workers/parallel jobs, MAC/MAD, MCP/GitHub, Electron desktop, CI/security/QA, and provider/infrastructure operations.

### Planned
Authenticated browser QA/accessibility/visual regression; complete autonomous tool/test/verify/repair/review loop; Agents Window/CLI/cloud/background agent workflows.

### Current implementation branch and open work
- Merged PR #136: deterministic synthetic fixtures, MAC API lifecycle (seed/refresh, ON/OFF, hide/unhide, remove), dedicated MAC Console from View menu and Workspace Settings, tests and documentation/module catalog synchronization. Product-wide query filtering/labels and autonomous cross-module demo journeys remain incomplete.
- **Merged PR #137:** MAC-only read-only synthetic fixture preview API and Console UI; exact-head CI/security passed.
- **Merged PR #138:** Electron IPC origin/path and Git pathspec hardening; CI/security passed.
- **Merged PR #139:** repository index/workspace snapshot cleanup, retaining #128 path hardening, #127 title branding, #136 demo lifecycle and #138 desktop security; CI/security passed.
- Continue comprehensive audits of authorization, stores/migrations, worker concurrency/recovery, frontend, desktop, integrations and operations.

### Demo data policy
Synthetic demo records are deterministic and marked with a reserved marker. MAC is intended to manage:
- Toggle demo data ON/OFF (enabling requires seeding).
- Hide/unhide independently.
- Seed/refresh idempotently.
- Remove only marked demo records; deletion disables and hides by default.

Merged PR #136 adds synthetic fixtures, store, authenticated/audited API, dedicated MAC Console (View menu and Settings entry), and tests. Do not enable demo fixtures in production until visibility/filtering across modules, cross-module autonomous journeys and isolation acceptance are completed.

### Production NO-GO gates
Production ODID registration and tenant acceptance; production Mongo topology/least privilege and restore proof; credential rotation/history review and managed secret storage; concrete provider adapters; hardened worker fleet and hostile-code isolation; staging migration/rollback/fault injection; authenticated E2E/accessibility/visual acceptance; physical target-device acceptance and signed installers; monitoring/on-call/recovery drills; branch protection/independent reviews; reproducible desktop dependency lock and cross-platform packaging.

See [Implementation Status](IMPLEMENTATION_STATUS.md), [Module Catalog](MODULE_CATALOG.md), and [Production Readiness](PRODUCTION_READINESS.md). No production deployment, migration, rotation, or acceptance is claimed.

---

## Phase 0 — Repository and security baseline

- [x] Verify repository access and default branch.
- [x] Establish architecture and initial MAC/provider requirements.
- [x] Add canonical documentation index and ecosystem specifications.
- [x] Audit the upstream Studio/ecosystem source tree and preserve all 68 Markdown/text source documents with provenance (47 path-preserving mirrors and 21 curated snapshots); complete target-repository inventory remains ongoing.
- [ ] Rotate any credential previously exposed in project setup material and verify rotation in the source environment.
- [x] Add linting and GitHub Actions CI (Ruff + pytest) on Ubuntu/Windows and Python 3.10/3.12; pull-request path filters include `apps/web/**` so frontend changes trigger web tests/build.
- [x] Add secret scanning (Gitleaks), Python dependency auditing (pip-audit), web dependency auditing (npm audit) and CodeQL for Python/TypeScript.
- [x] Verify the latest API/web CI on corrected audit-store head: [44776939214](https://github.com/helloinnovators1/odeistudio/actions/runs/44776939214) — Ubuntu/Windows × Python 3.10/3.12 and web tests/build all passed on `b44d732c884475d469527b001d88216feaa0ae05`.
- [x] Verify the latest security workflow on the same head: [44776939169](https://github.com/helloinnovators1/odeistudio/actions/runs/44776939169) — Gitleaks, pip-audit, npm audit and CodeQL Python/TypeScript all passed.
- [ ] Continue reviewing scanner alerts and dependency changes; successful runs are evidence for one commit, not a permanent security certification.

## Phase 1 — NEXUS foundation

- [x] Scaffold Python/FastAPI backend foundation.
- [ ] Select and scaffold the canonical frontend after reconciling the upstream Next.js/Monaco Agents and Editor application. Current React/TypeScript/Vite client is an initial read-only companion workspace, not the full editor.
- [x] Add configuration validation and safe environment handling.
- [x] Implement fail-closed RS256/JWKS verification and protected `/api/v1/auth/me` identity route.
- [ ] Connect a confirmed production ODID issuer/audience/JWKS contract, provision active memberships, and enforce tenant/project ownership and permissions. A protected organization-membership lookup and initial project/task authorization routes exist; production issuer configuration, membership provisioning, ownership transfer, invitations and complete role/permission policy remain open; initial project create/list and owner-managed membership routes now exist.
- [x] Implement read-only project file listing, bounded reads and literal search with .gitignore, path, symlink/reparse-point, binary and size controls.
- [x] Implement native Windows handle-relative opens and FileIdBothDirectoryInfo enumeration; retain selected root handles, reject reparse points and test path-swap/junction cases.
- [x] Implement POSIX descriptor-relative traversal and reads with no-follow/non-blocking controls.
- [x] Implement read-only local companion prototype with native folder selection, loopback-only binding, exact Origin/Host checks, one-time pairing, short-lived read-only sessions, multiple roots and revocation. Add live-handle, hash-checked patch preview for root-level create and existing-file update/delete; no writes or persistence.
- [x] Implement initial Chrome browser pairing UI, explicit loopback permission/request flow, multi-root navigation and read-only preview; bearer tokens remain in memory only.
- [ ] Complete ODID user/tenant binding, explicit consent/audit lifecycle, signed Windows installer and validation on Windows 10 build 18362.
- [x] Implement durable tenant-scoped task records and separate append-only task events with transactional state/event writes (MongoDB replica-set/sharded transaction support required).
- [x] Atomically persist NEXUS task create/approve/cancel audit events in the same MongoDB transaction as task state and lifecycle events; audit failures roll back task mutations. A real MongoDB 7.0 replica-set integration test passed in API CI [44794850821](https://github.com/helloinnovators1/odeistudio/actions/runs/44794850821), job `mongodb-integration` (1 passed). Production Atlas connectivity and broader transaction/failure scenarios remain open.
- [x] Make readiness verify MongoDB ping plus transaction-capable topology (`setName` or `isdbgrid`); standalone MongoDB is not ready for NEXUS task/audit workflows.
- [x] Add bounded read-only NEXUS tool registry with strict schemas, injected workspace identity and unknown-tool rejection. Per-task capability enforcement and approval policy remain unchecked; this is not the complete policy/approval registry.
- [x] Add a fail-closed project authorization service: active tenant-scoped project, exact owner issuer+subject or active project membership; hide absent/unauthorized projects consistently.
- [x] Add tenant-scoped project create/list and owner-managed membership add/remove routes; require active organization membership for creator and target; use unique indexes and transactional audit writes. Ownership transfer, org administration and invitations remain open.
- [x] Add atomic planned-task persistence with ordered created → context_gathering → planning → awaiting_approval events in one MongoDB transaction; integrated project-scoped create/read/events/approve/cancel routes enforce membership/project/task access. Full role policy, project administration and production ODID integration remain open.
- [x] Add pure, bounded multi-file patch proposal validation and a local companion endpoint that re-reads live workspace files, checks SHA-256 base hashes and returns preview-only diffs (no persistence or writes).
- [x] Persist bounded patch proposals and owner decisions; issue signed one-use companion apply capabilities; companion supports bounded journaled multi-file batches (PRs #24, #111 and #116).
- [ ] Add isolated command runner with timeout/resource limits and network/filesystem policy.
- [ ] Add test runner and structured diagnostics.
- [ ] Deliver an end-to-end coding-agent vertical slice with authorized tools, patch review, execution, tests and resumable task state.
- [x] Add the first authenticated NEXUS planning API slice: verified principal + active organization membership + explicit cloud-model consent + bounded/redacted task/context + audit outcome. This is planning only, not an implementation agent.

## Phase 2 — Workspace experience

- [x] Add initial React/TypeScript Monaco workspace shell with read-only companion-backed files, multi-tabs and configurable NEXUS chat panel side (Cmd/Ctrl+I). This is not full IDE parity or an authenticated agent chat.

- [ ] Integrate the upstream React/Next.js/TypeScript/Monaco Agents and Editor experience after settling the canonical service boundary.
- [ ] Deliver full project explorer, editor, tabs and multi-card/multi-tab persistence.
- [x] Initial NEXUS agent chat, task planning and approval UI foundation exists; complete autonomous lifecycle remains partial.
- [x] Add active-file preview-only diff dialog in the IDE, backed by the local companion's live hash-checked proposal endpoint.
- [ ] Integrate the bounded journaled companion multi-file batch into the NEXUS UI; complete all-or-nothing filesystem atomicity, mandatory journal/lease enforcement, crash-recovery acceptance and isolated interactive terminal.
- [ ] Add preview and diagnostics.
- [ ] Add persistent tasks and reconnect/resume behavior.

## Phase 3 — MAC and MAD

- [x] Implement the first MAC platform authorization foundation: deployment-owned exact issuer/subject role registry, permission matrix, audited access endpoint and fail-closed permission guard (PR #41).
- [ ] Implement Studio MAC identity, organizations, role assignment lifecycle and tenant administration.
- [ ] Add secret references and vault integration.
- [ ] Add environment configuration lifecycle.
- [ ] Add provider connection registry and capability discovery.
- [ ] Complete audit log integration across authentication, authorization, companion sessions, approvals and task operations; add privileged approvals and access-controlled audit queries. The insert-only Mongo audit writer is wired to organization-membership outcomes and NEXUS task create/approve/cancel transactions. Companion sessions, authentication outcomes, tool executions, audit query/export and database-level controls remain outstanding. Task and task-event reads, task-not-found/owner denials and project-owner approval denials are now instrumented; full route-by-route coverage review remains open.
- [ ] Add database-level audit writer permissions that deny update/delete, replica-set integration tests, retention/archival, monitoring and access review.
- [x] Implement a first MAD operational alert slice: aggregate-only alert evaluation, stable deduplication keys, worker/queue/failure conditions, runbook references and regression tests (PR #36). Alerts are stateless; incident acknowledgement, assignment, resolution/reopen and delivery are still open.
- [x] Add the ODID-scope-protected `mad:read` operator metrics API with append-only audit records and fail-closed audit behavior (PR #38). Real issuer scope provisioning and staging tests remain external.
- [ ] Implement the MAD dashboard, broad infrastructure telemetry, alert delivery and persisted incident workflow with source, freshness, aggregation, ownership and authorization definitions.

## Phase 4 — Integrations and agent maturity

- [ ] Integrate GitHub App and webhook verification.
- [ ] Integrate ODEI AI gateway, model routing, quotas and cost attribution.
- [ ] Implement provider adapters by verified capability and account/product scope.
- [ ] Add multi-agent orchestration and specialist agents.
- [ ] Add remote isolated workspaces and background tasks.

## Phase 5 — Ecosystem expansion

- [ ] Add website and app generation workflows.
- [ ] Add chatbot and AI integration builder.
- [ ] Add mobile development workflows.
- [ ] Add templates, extension SDK and marketplace.
- [ ] Add enterprise deployment, compliance and support operations.

## Security automation

- [x] Add scheduled/manual/push/PR security workflow for Gitleaks, pip-audit, npm audit and CodeQL for Python plus TypeScript.
- [x] Add weekly Dependabot update proposals for GitHub Actions and Python dependencies.
- [x] Verify all security jobs on the latest corrected audit-store head: [44776939169](https://github.com/helloinnovators1/odeistudio/actions/runs/44776939169).
- [ ] Continue triaging CodeQL and dependency alerts; never treat scanner configuration or a successful run as a clean security certification.

## Release gates

No phase is complete because its screens exist. Each capability needs working behavior, server-side authorization, tests, observability, documentation and failure handling. Production deployment additionally requires backup/restore, incident response, security review, retention controls and operational ownership.

## Latest evidence

- Current evidence commit: `b44d732c884475d469527b001d88216feaa0ae05`.
- API/web CI: [44776939214](https://github.com/helloinnovators1/odeistudio/actions/runs/44776939214) — all five jobs successful.
- Security CI: [44776939169](https://github.com/helloinnovators1/odeistudio/actions/runs/44776939169) — all four jobs successful.
- Audit writer tests include successful append/redaction, invalid identity/action/outcome/timestamp, metadata bounds and index initialization. These tests passed as part of the API CI run.
- Local Desktop folder scanning has not been performed; it requires running the companion locally and explicit folder selection by the user.


## Latest continuation — membership audit integration

- Added Mongo-backed audit index initialization to API startup when a database is configured. Startup fails rather than serving an API without the configured audit collection/indexes; startup cleanup closes the HTTP and Mongo clients if initialization fails.
- Wired the organization-membership route to append success, denial and malformed-record outcomes before returning a result. Audit storage absence or append failure returns 503 (`AUDIT_STORE_UNAVAILABLE`); authorization results are not returned unaudited.
- Added route tests for successful, denied and malformed-record audit events, plus missing/failing audit persistence. These tests passed in API/web CI [44778664819](https://github.com/helloinnovators1/odeistudio/actions/runs/44778664819) on commit `6405e81acbb0c0cec82a7a875ab0ccbf004b544a`.
- This is only a narrow membership authorization audit integration. Authentication failures, companion pairing/revocation, task and tool actions, audit querying/export, database role-level immutability, retention and replica-set integration tests remain open.

- Corrected-head security workflow [44778654256](https://github.com/helloinnovators1/odeistudio/actions/runs/44778654256) passed all four jobs: Gitleaks, pip-audit, npm audit and CodeQL Python/TypeScript.


## Latest NEXUS planning API increment

- Added `POST /api/v1/organizations/{organization_id}/nexus/plan` on the implementation branch. It requires verified identity, active organization membership and explicit cloud-model consent; bounds task/context; invokes the existing server-side Responses planning service off the async event loop; and audits success/failure without persisting user task/context/plan text.
- Verified on commit `97200eba263161595d4bef5193df409acf768dc7`: API Ruff/pytest passed on Ubuntu and Windows with Python 3.10 and 3.12; web tests/build passed; CodeQL, Gitleaks, Python dependency audit and web dependency audit passed. API/web run [44782893597](https://github.com/helloinnovators1/odeistudio/actions/runs/44782893597); security run [44782893818](https://github.com/helloinnovators1/odeistudio/actions/runs/44782893818). The endpoint does not write files, run commands or persist a resumable task; passing CI does not establish production readiness.


## Latest project authorization and planned-task persistence increment

- Added `require_project_access` with tenant-scoped active-project lookup, exact owner identity matching, active project-membership lookup and indistinguishable not-found responses for missing/unauthorized projects.
- Added `MongoTaskStore.create_planned`: it validates the initial task and non-empty plan, persists the approval-ready task and four ordered lifecycle events atomically, and rolls back on any event insert failure.
- Added focused service tests for project authorization and task lifecycle/rollback. The initial project-scoped task HTTP API is now implemented; project administration, patch/write tools and command runner remain unimplemented.


## 2026-11-20 increment — project-scoped NEXUS task API

- [x] Initialize durable task/event indexes during API startup.
- [x] Add project-authorized task creation with explicit cloud-model consent.
- [x] Persist plans as approval-ready tasks and ordered lifecycle events.
- [x] Add task read, explicit approval and cancellation endpoints with optimistic concurrency.
- [x] Add audit append operations and focused route tests.
- [x] Make task persistence, lifecycle events and audit append atomic through one MongoDB transaction; real replica-set integration passed in API CI run 44794850821.
- [x] Add durable ordered task-event retrieval with bounded pagination and a reconnectable version cursor.
- [x] Add project creation and membership administration (initial owner-managed lifecycle API; no ownership transfer or invitation flow).
- [ ] Implement patch proposal/review/apply, isolated execution, validation and bounded repair.
- [ ] Build Monaco-based IDE, agent window, streaming chat, CLI, background workers and cloud agents.


## Latest holistic scan and atomic-audit remediation

- Re-scanned the live branch tree and PR diff: 165 tree entries, 57 changed files versus `main`, 121 commits at the scan head. Confirmed the canonical docs, API, companion, browser prototype, tests and CI workflows exist. Latest scan evidence was branch head `f15df4d4f2edcbb49b24d4283d1a3456f1fc11ed`; implementation commits below supersede that scan head.
- Found a consistency defect: project-scoped task create/approve/cancel persisted task state and lifecycle events before separately appending audit events. An audit failure could therefore return an error after the task mutation had committed.
- Corrected the persistence boundary: `MongoAuditEventStore.append` now accepts an optional Mongo session; `MongoTaskStore.create_planned` and `transition` append audit records inside the same transaction as task state and lifecycle events; API startup injects the shared audit store; NEXUS routes no longer audit those mutations after commit.
- Added tests that prove successful task+audit commits and rollback of task state/lifecycle events when audit insertion fails. The route fakes were updated to exercise the new call contract. The task/task-event read and denial route tests passed in API/web CI [44794668471](https://github.com/helloinnovators1/odeistudio/actions/runs/44794668471) on commit `a907131fe2b03d66b9ff8d0f3ee821e6fda8e595` (Ubuntu 125 passed/4 skipped; Windows 127 passed/2 skipped). Security CI [44794668478](https://github.com/helloinnovators1/odeistudio/actions/runs/44794668478) also passed all four jobs.
- This does not yet provide full audit coverage. Selected task/task-event reads and task authorization denials are instrumented; companion pairing/revocation, authentication outcomes and tool execution remain open. DB-level audit immutability, retention/export and monitoring remain release gates; the real MongoDB replica-set transaction test now passes in CI.

- Extended NEXUS audit coverage to successful task/task-event reads and task-not-found/owner and project-owner approval denials. Added route assertions; these newest route-hook changes await latest-head CI.

- Added `tests/test_task_store_mongodb_integration.py` and a dedicated CI job that starts a disposable MongoDB 7.0 replica set and verifies real task/audit commit and rollback. The workflow run for the integration job is pending; do not mark real-server transaction verification complete until it passes.
- Fixed the API CI pull-request path filter to include `apps/web/**`, so web changes trigger the web tests and production build on PRs.

- Security workflow for the 8fe integration-test commit was cancelled by a later push; do not count it as a pass. A new security scan must complete on the latest branch head.

- Full API CI [44794850821](https://github.com/helloinnovators1/odeistudio/actions/runs/44794850821) passed all six jobs on `8fe8fd1f6f924919cb922e96a5c255017abb5976`: four OS/Python matrix jobs, web tests/build, and real MongoDB 7.0 replica-set integration. The integration test reported `1 passed in 0.24s`.

- Readiness tests passed in API CI [44795590882](https://github.com/helloinnovators1/odeistudio/actions/runs/44795590882) on commit `18b6f31c3c31695d092a0ef5e6a7936f5337f0c1`; the full six-job run passed the four-way Python matrix, web tests/build and MongoDB replica-set integration.

- [x] Emit semantic task lifecycle events for approval, cancellation, completion, failure and expiry; intermediate transitions use `task.status_changed`. Parameterized tests passed in API CI [44796392625](https://github.com/helloinnovators1/odeistudio/actions/runs/44796392625); security CI [44796427460](https://github.com/helloinnovators1/odeistudio/actions/runs/44796427460) passed all four checks.


## Project lifecycle and membership increment (2026-11-20)

- Added `POST/GET /api/v1/organizations/{organization_id}/projects` for tenant-scoped project creation and caller-visible listing. Active organization membership is required; creator becomes project owner.
- Added owner-only `PUT/DELETE /api/v1/organizations/{organization_id}/projects/{project_id}/members`. Targets must already be active organization members; removals are soft status changes; project owner is implicit and cannot be removed or duplicated as a member.
- Added unique project and membership indexes during API startup. Project creation and membership changes append audit records in the same MongoDB transaction as the mutation; authorization denials are audited.
- Added route tests for create/list/add/remove/list and rejection of a target without active organization membership. API CI [44828501275](https://github.com/helloinnovators1/odeistudio/actions/runs/44828501275) passed all six jobs, including MongoDB transaction integration; security CI [44828501029](https://github.com/helloinnovators1/odeistudio/actions/runs/44828501029) passed all four checks.
- Remaining boundaries: no org membership provisioning, project ownership transfer, invitation/acceptance workflow, arbitrary project roles, patch/write API, shell execution, IDE integration or local desktop scan.


## IDE workspace shell increment (2026-11-20)

- Replaced the basic file-preview page with a first Monaco read-only workspace shell, multi-file tabs, activity rail, explorer, bottom Problems/Output/Terminal surfaces and NEXUS panel shell.
- Implemented Command+I (macOS) / Ctrl+I (Windows/Linux) toggle and persisted Left/Right chat-panel setting (default Right); helper tests cover persistence, invalid storage, shortcut recognition and Monaco language mapping.
- Added `docs/IDE_WORKSPACE.md` and linked it from the documentation index.
- API/web CI [44803547712](https://github.com/helloinnovators1/odeistudio/actions/runs/44803547712) passed all six jobs on `d6aa775abd516ea4aa308b43b224fac995c30b30`: four OS/Python matrix jobs, 9 Vitest tests, Vite production build and MongoDB replica-set integration.
- The panel is not an authenticated chat yet; no streaming, patch editing, shell execution, LSP, Git, cloud agents or native desktop package is implied. The editor and companion remain read-only.

- Added owner-only bounded active-member listing to complete the first project membership management surface; route test covers list and audit outcome. Current-head CI pending.

- Owner-only project member listing and full membership lifecycle route tests passed in API CI [44804291266](https://github.com/helloinnovators1/odeistudio/actions/runs/44804291266) on `5f0d390ae13a7df76fd6dc0de88ae32abf32f21b`; all six API/web/MongoDB jobs passed.

## Authenticated NEXUS chat API increment (2026-11-20)

- [x] Implement initial authenticated project-scoped read-only chat API with strict consent, bounded messages/file excerpts, secret redaction and audit metadata.
- [x] Add helper and route tests for authorization, consent, provider call constraints and audit privacy. API CI [44828501275](https://github.com/helloinnovators1/odeistudio/actions/runs/44828501275) and security CI [44828501029](https://github.com/helloinnovators1/odeistudio/actions/runs/44828501029) passed.
- [ ] Integrate ODID browser login/token refresh and connect the IDE NEXUS composer.
- [ ] Add durable conversation records, streaming/reconnect/cancellation and scoped workspace tools.
- [ ] Keep write tools and command execution disabled until safe patch/approval and isolated execution services are complete.


## NEXUS project-wide execution history — implementation increment (2026-11-22)

- Added a bounded project execution-history endpoint at `GET /api/v1/organizations/{organization_id}/projects/{project_id}/executions`.
- The endpoint revalidates active organization membership and project access. Project owners can inspect all project runs; other active project members see only runs requested by their exact verified issuer + subject identity.
- Added stable descending keyset pagination using the pair `before_created_at` + `before_run_id`, with page sizes capped at 100. The API rejects incomplete cursors and returns only the existing public run projection; worker lease tokens and internal execution arguments are not exposed.
- History reads are audited and fail closed if audit storage is unavailable. The Mongo store uses the existing organization/project/created-at index and does not perform unbounded collection scans.
- Added route tests for requester scoping, audit metadata and incomplete-cursor rejection. Exact-head CI and merge are pending; no production deployment or live tenant acceptance is implied.


## NEXUS project execution history — Studio panel integration (2026-11-22)

- Added a typed browser transport for the project-wide execution-history API, including strict page-size checks, stable cursor parameters, response validation, bearer-only requests and abort support.
- Connected the NEXUS panel to load project execution history after authenticated organization/project selection. The panel shows status, profile, task, creation time, run ID and attempt count, with bounded “load older” pagination.
- History state is cleared on project/session changes; in-flight requests are aborted and generation-checked to prevent stale results from a previous project appearing in the current panel.
- Added browser transport tests for authenticated cursor pagination and rejection of invalid limits/incomplete cursors. Exact-head CI is required before merge.


## NEXUS approved local patch application — single-file vertical slice (2026-11-22)

- Connected the Studio panel's approved-proposal action to the local companion's fresh, session-bound apply challenge, the API's short-lived owner-signed capability, and the companion's independent Ed25519 verification before a single local file operation.
- The Studio requires a project-owner-approved proposal, the same approved version, a paired selected workspace, one-file proposal, and an explicit browser confirmation. Capability and challenge are short-lived and bound to proposal/version/workspace/session.
- Corrected the capability response expiry contract to return Unix seconds, matching the browser transport's strict expiry validation.
- The API now refuses to issue a companion capability for multi-file proposals because the current companion endpoint intentionally accepts exactly one file. No partial multi-file writes are attempted.
- The panel reports the companion's durability confirmation separately and does not claim automatic rollback. Atomic multi-file transactions, durable rollback/recovery, and full apply audit/receipt remain outstanding. Production ODID/signing-key configuration and Windows-device acceptance are still external gates.


## Documentation audit reconciliation — 2026-12-31

The 2026-11-29 roadmap snapshot is historical. The 136-file repository documentation retrieval is recorded in [ECOSYSTEM_DOCUMENTATION_AUDIT_2026-12-31.md](ECOSYSTEM_DOCUMENTATION_AUDIT_2026-12-31.md). The current main baseline used by that scan is `aceae134b7eb5acfeaa826aab2ecffd886bc4d06`. Open PRs are not mainline delivery: PR #641 covers optional hosted-companion behavior and desktop packaging; PR #638 adds a public-only docs publication pipeline on top of #642; PR #585 advances NEXUS governed approval transport on its dependency chain. Production release remains NO-GO.
## Parallel engineering continuation — 2026-12-31 UTC

Reconciled exact-head evidence from the active branches (open PRs remain unmerged and module status remains partial):

- **PR #641 — frontend responsiveness / hosted companion optional:** head `b947b035bfd60c00a8056f10f45673497a41bb43`; push and PR API CI **8/8** and Security Scanning **5/5** passed. Web validation: Vitest **20 files / 141 tests**, Playwright **30/30**, ODID auth smoke **1/1**. Added short-height and narrow viewport coverage. Remaining: authenticated conversation/task/patch/companion/MAC/MAD journeys, axe/screen-reader accessibility, deterministic visual baselines, real-device acceptance and hosted frontend preview. Vercel preview remains blocked by Hobby deployment quota; no quota purchase or deployment attempted.
- **PR #642 — holistic documentation audit:** head `c713bcaf2f697b6ef85611533cf1f7e12b84a441`. All 47 Markdown files under `docs/upstream/mirror/` have semantic classifications; 10 canonical Studio documents have entered source-to-code reconciliation. Exact-head push API CI was pending at last poll and the PR-event run had not materialized. Do not claim full canonical documentation audit completion or green checks for this head.
- **PR #643 — MongoDB pool/readiness:** head `8a07ff006d6adff2eb21283ba5c59e56d07ecec0`; PR API CI **8/8**, Security Scanning **5/5**, API Container Build **1/1**, and push Security Scanning passed. Web and desktop dependency audits both report zero vulnerabilities after branch lockfile synchronization. Staging Atlas load, latency, pool-saturation and recovery acceptance remain.
- **PR #645 — companion journal root identity:** head `db42b8870a5a4296fd37358f32e2b2a900d546f4`; push API CI/Security and PR API CI **8/8**, Security **5/5**, Container Build **1/1** passed. This closes canonical root-hash validation at selected journal boundaries only; multi-file atomicity, fault-injected crash recovery and Windows/POSIX device acceptance remain.
- The 2026-12-31 hosting-document reconciliation clarifies that Vercel remains a supported but separate frontend/deployment adapter, while Namecheap and Bluehost expose separate registrar/DNS/hosting capabilities. This corrects older documentation that described Vercel as excluded from the MAC compatibility scope. No provider configuration, DNS, credentials or production deployment changed.

**Release decision remains NO-GO.** No protected-main merge, production traffic change, production DB mutation, secret rotation or paid hosting change is represented by these branch-level results.

## Documentation and verification follow-up — 2026-12-31 UTC

The latest documentation audit branch work after the 01:52 UTC snapshot:
- PR #642's follow-up head `eab208121ab1ffc64f7a943cd6b36d4e7a6c33bb` passed push API CI 9/9, PR API CI 9/9 and Security Scanning 5/5. Its Vercel API check was successful for the `odeistudio-api` project only; this does not verify the frontend host.
- Further documentation commits reconciled contradictory coverage wording and corrected the root README provider roadmap to include Vercel's dedicated adapter alongside separate Namecheap and Bluehost adapters. The web README now distinguishes the existing companion journal foundation from remaining cross-platform crash/fault-injection/device acceptance and gated UI exposure.
- The newest audit branch head is `9f974469cf3941b4801290b4266e87221c9c1adb`. Fresh exact-head workflow results for this newest commit have not yet been returned; do not carry the preceding green results forward as if they validate it.

The Markdown-family semantic review and retrieval are recorded as complete for the 135 source documents / 136 total files, but exhaustive line-by-line review and source-to-code reconciliation remain open. Non-Markdown specs/assets, authenticated browser acceptance, staging performance, provider provisioning and production readiness remain separate unfinished gates. No production deployment, DNS change, credential rotation, provider provisioning or protected-main merge was performed.


## Authenticated NEXUS and frontend acceptance continuation — 2027-01-02

- PR #654: authenticated conversation create/stream/render/history/delete browser journey passes exact-head API CI 8/8 and Security Scanning 5/5.
- PR #656: authenticated task-plan/owner-approval journey passes exact-head API CI 8/8 and Security Scanning 5/5; owner approval is verified not to dispatch execution.
- PR #652: accessibility helper multi-ID `aria-labelledby` parser corrected; exact-head API CI 8/8, Security Scanning 5/5, general Playwright 34/34 and authenticated ODID 1/1 pass.
- PR #657: authenticated patch proposal review journey now tests diff inspection, owner approve/reject with expected-version checks and no local apply/companion calls. Its browser job has passed (general Playwright 34/34 and authenticated journeys 4/4); exact-head API CI and Security Scanning still have Windows Python 3.10 and CodeQL work in progress at this snapshot.

These are draft branch-level CI results. The wider issue #64 remains open for companion pairing/recovery, actual apply, MAC/MAD, full axe/screen-reader, visual baselines and device/staging acceptance. The NEXUS durable approval-to-execution security gate remains open; no write-capable model tools are enabled.


## Superseding acceptance update — 2027-01-02

This section supersedes the earlier pending status for PR #657 above. Exact head `19d5f2b1f4c3db7213666b7f8dbe9b6dae94e5e5` passed API CI **8/8** (run [53286471463](https://github.com/helloinnovators1/odeistudio/actions/runs/53286471463)) and Security Scanning **5/5** (run [53286471742](https://github.com/helloinnovators1/odeistudio/actions/runs/53286471742)). General Playwright passed **34/34** and authenticated browser journeys **4/4**, including patch proposal diff review, approve/reject and proof that approval does not apply files or call the companion.

This remains a draft branch result. Issue #64 remains open for actual apply, companion pairing/recovery, MAC/MAD, full axe/screen-reader, visual baselines and real-device/staging acceptance. Write-capable NEXUS tools remain disabled.
