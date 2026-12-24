# ODEI Studio Ecosystem Remediation Tracker — 2026-12-22

## Purpose and status semantics

This tracker records the current repository evidence, parallel workstreams, and acceptance gates. It supplements (does not replace) the global ecosystem audit and module catalogue.

- **Foundation**: a working code foundation exists; this is not a production-readiness claim.
- **Partial**: code exists but integration, coverage, operational configuration, or acceptance is incomplete.
- **Planned**: no complete module implementation has been accepted; related components may exist elsewhere.
- **Production accepted**: requires exact-head CI, security and integration evidence, authenticated end-to-end acceptance, operational readiness, and independent review. No module is promoted to this status by this tracker.

The canonical product is **ODEI Studio**, an African-built AI-native development operating system (AI-DOS), powered by ODEI AI. Zuri OS is deployment/integration context only.

## Module inventory (30)

Current catalogue count: **4 foundations, 24 partial, 2 planned**.

| ID | Module | Status | Remaining acceptance focus |
|---|---|---|---|
| M01 | API service, configuration and health | Foundation | Production config, operational readiness and release smoke |
| M02 | ODID authentication and identity | Partial | Issuer/client/resource/scopes, token validation and live authenticated acceptance |
| M03 | Organizations, projects and tenancy | Partial | Cross-tenant isolation, authorization propagation and lifecycle tests |
| M04 | Local Companion and workspace reads | Foundation | Authenticated integration and reliable synchronization |
| M05 | Workspace editor and multi-card UI | Partial | Responsive UX, complete IDE workflow and accessibility |
| M06 | NEXUS chat and streaming | Partial | Live provider lifecycle, cancellation, persistence and governed tools |
| M07 | Durable conversations | Foundation | Recovery, retention and operational acceptance |
| M08 | Context and attached-excerpt tools | Partial | Provenance, bounded context and secret/path exclusion |
| M09 | Durable task records and events | Foundation | Competing-worker, lease expiry, restart and deletion-drain acceptance |
| M10 | Planning, approvals and execution | Partial | Server-owned approval intents, atomic one-use consumption, durable continuation and worker recovery |
| M11 | Patch proposals and review | Partial | Full proposal-to-owner-approval-to-apply journey |
| M12 | Companion patch application | Partial | Hash-checked transactional apply, receipts, rollback and crash recovery |
| M13 | Repository intelligence and retrieval | Partial | Multi-language parsing, references/graphs, incremental updates, deletion propagation and retrieval evaluation |
| M14 | Execution runs and history | Partial | Durable evidence, cancellation, idempotency and owner-visible history |
| M15 | Isolated OCI execution | Partial | Hardened runtime, resource/network/filesystem policy and adversarial tests |
| M16 | Execution worker fleet | Partial | Persistent hosting, fencing, health, restart and production credentials |
| M17 | Parallel agents and worktrees | Partial | Independent worktrees, conflict resolution, aggregation and human-reviewed handoff |
| M18 | MAC platform RBAC | Partial | Tenant/project-scoped roles and permission verification |
| M19 | MAC environment revisions and approvals | Partial | Encrypted revisions, scoped approval and rollback |
| M20 | MAC deployment ledger and workers | Partial | Provider-backed deployment, durable receipts and rollback verification |
| M21 | MAD telemetry and incident management | Partial | Production telemetry, alerting, SLOs and incident/rollback drills |
| M22 | MCP gateway and tool governance | Partial | Tenant/project-scoped grants, pinned schemas, policy and dispatch revalidation |
| M23 | GitHub integration | Partial | Least-privilege auth, webhook/reconciliation and protected-branch acceptance |
| M24 | Electron desktop host | Partial | Full Windows/Linux/macOS packaging and runtime acceptance |
| M25 | MAC synthetic demo-data controls | Partial | Explicit environment separation and non-production-only safeguards |
| M26 | CI/CD and automated testing | Partial | Exact-head required checks, protected-main review and reproducible releases |
| M27 | Browser QA and accessibility | Partial | Authenticated end-to-end coverage, responsive checks and accessibility acceptance |
| M28 | Complete autonomous agent loop | Planned | Full governed plan → approval → worker → proposal → apply → test → repair → human acceptance |
| M29 | Agents Window, CLI and cloud agents | Planned | Authenticated headless/cloud lifecycle, job isolation and operational controls |
| M30 | Provider infrastructure and production release | Partial | Provider credentials/routing, metering, MongoDB readiness and production release gates |

## Current verified repository workstreams

All PRs below are **open and unmerged** at the time of this tracker. Passing branch checks do not imply protected-main integration or production acceptance.

| PR | Workstream | Latest recorded evidence / outstanding item |
|---|---|---|
| #351 | Global ecosystem audit | Open draft; audit document updated through session 60.46 |
| #353 | Module catalogue | Open draft; 30-module classification and follow-up evidence |
| #354 | TypeScript repository indexer hardening | Open draft; exact-head API CI and Security Scanning passed on `33eb723499d1e0cc3c4785220393e67a478a08e5`; CI includes MongoDB integration, browser E2E and desktop-security jobs. The offline indexer is still not a persistent/authorization boundary; multilingual graph, deletion propagation, tenant isolation and authenticated provenance acceptance remain |
| #360 | MCP local read-only capability grants | Open draft; Windows/Linux/macOS package jobs passed on recorded head; grants remain deployment-owned, not tenant/project-scoped |
| #361 | Reject ambiguous remote MCP catalogues | Open; API/security/container checks were previously green on recorded head; recheck exact-head checks before merge |
| #362 | Reject non-finite MCP schema bounds | Open; Security Scanning and API Container Build passed on recorded head; recheck API CI exact head |
| #363 | NEXUS governed tool numeric validation | Open; API CI, Desktop Release, API Container Build and Security Scanning passed on recorded head |
| #364 | NEXUS approval metadata validation | Open draft; API CI and container build passed; earlier security failure was addressed in #365 |
| #365 | Dependency remediation plus approval validation | Open draft; API CI 8/8, Security Scanning 5/5 and API Container Build passed on recorded head. Latest Desktop Release retry has Windows/Linux passing and macOS queued; do not call the desktop matrix green until it succeeds |
| #367 | Ecosystem remediation tracker | Open draft; documentation-only, based on #365 dependency-remediation head so its tree includes the patched web/desktop dependencies. Awaiting exact-head workflow evidence |
| #366 | Ecosystem remediation tracker | Open draft; documentation-only PR. Its first Security Scanning run fails web/desktop dependency audits because its base (`main`) still contains vulnerable DOMPurify, plist and semver dependency resolutions; PR #365 carries the remediation. Secret scanning passed; Python audit and CodeQL were still running at last poll. |

### PR #354 exact-head checks

For head `33eb723499d1e0cc3c4785220393e67a478a08e5`:
- API CI run `51047992658`: all returned jobs succeeded, including desktop security, web unit/build/browser E2E, MongoDB replica-set transaction integration, Python 3.10/3.12 Linux and Windows, and production smoke-script compatibility.
- Security Scanning run `51047993124`: all five returned jobs succeeded, including web/desktop/Python dependency audits, CodeQL Python/TypeScript and secret scanning.
- These results support the indexer PR's branch-level checks only; they do not establish protected-main merge or complete repository-intelligence acceptance.

### PR #365 exact-head checks

For head `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6`:
- API CI run `51038968061`: success.
- Security Scanning run `51038968010`: success.
- API Container Build run `51038968355`: success.
- Desktop Release run `51038968020`: Windows and Linux jobs succeeded; macOS job `157611875662` was cancelled. A targeted rerun was accepted by GitHub; result must be polled before claiming success.
- The dependency remediation includes web DOMPurify and desktop node-gyp/plist/semver compatibility updates. Keep the PR open until the macOS rerun and all required reviews/checks are complete.

## NEXUS security and lifecycle gates

The live inspection route currently registers read/proposal tools and does not wire an approval consumer into a complete write-capable tool lifecycle. The write boundary must remain disabled until the following are implemented and tested:

1. Server-owned approval intent binds exact principal, tenant/organization, project, task/run, tool, policy version and canonical argument digest.
2. Approval is single-use and atomically consumed; duplicate/replayed requests cannot dispatch.
3. Continuation state is encrypted, durable and bound to the exact identity and project.
4. Worker dispatch uses durable leases/fencing, idempotency and restart reconciliation.
5. API, worker and Companion restarts, lease expiry, cancellation, duplicate delivery and audit-sink failures are fault-injected.
6. Worker execution occurs outside the public API/browser process in a hardened boundary with deployment-owned command profiles.
7. Patch application requires an owner-approved immutable proposal and hash-checked Companion apply; successful tool return is not proof of side effect.
8. Fresh workspace snapshot, build/test diagnostics and independently verified evidence are persisted before claiming success.
9. Repair creates a new proposal and repeats approval; there is no automatic patch apply, merge or deploy.
10. Live authenticated staging acceptance covers the complete journey and all evidence is retained.

Related acceptance issues: [#88](https://github.com/helloinnovators1/odeistudio/issues/88), [#89](https://github.com/helloinnovators1/odeistudio/issues/89), [#86](https://github.com/helloinnovators1/odeistudio/issues/86).

## Parallel remediation lanes

These lanes are independent where their code boundaries permit; shared API contracts and schema changes must be coordinated before integration.

- **NEXUS lifecycle (M06/M10/M11/M12/M14/M28):** approval intent/consumer, continuation recovery, one-use consumption, evidence, Companion apply and end-to-end fault injection.
- **Repository intelligence (M08/M13):** preserve exact compiler input snapshot integrity; extend supported language parsing, references/graphs, incremental updates, deletion propagation and retrieval evaluation.
- **MCP governance (M22):** complete tenant/project-bound grants, pinned catalogue/schema identity, duplicate/ambiguous input rejection, strict JSON parsing and dispatch-time revalidation.
- **Execution and multi-agent (M15/M16/M17/M29):** worker isolation, dual lease fencing, persistent worker health, cancellation/restart and independent worktree conflict handling.
- **Identity and MAC (M02/M03/M18/M19/M20):** configure and test ODID issuer/client/resource/scopes; tenant-scoped provider connections, encrypted secrets, environment revisions and deployment approvals.
- **MAD and release engineering (M21/M26/M27/M30):** actionable telemetry, exact-head CI, protected-main reviews, browser acceptance and release evidence.
- **IDE and Companion (M04/M05/M12/M24):** responsive shell, Google Fonts consistency, accessible editor/agent panel, hash-guarded writes, recovery and platform packaging.
- **Training and model infrastructure (M14/M15/M21/M30):** isolate training workloads in workers; signed job envelopes, resource limits, checkpoint/cancel, evaluation and registry evidence.

## Release and operating constraints

- Do not merge or deploy production solely because feature-branch checks pass.
- Do not enable NEXUS write-capable tools until all lifecycle security/recovery gates above pass.
- Verify MongoDB readiness, indexes, replica-set/transaction behavior and data ownership before production traffic changes.
- Keep Vercel Sandbox out of the workflow; respect deployment allowance and do not trigger unnecessary paid deployments.
- Do not move production traffic or alter production secrets/provider credentials without explicit operational authorization and a reviewed plan.
- Preserve Google Fonts as a cross-ecosystem UI requirement.
- Classify work as implemented, partially implemented, planned, blocked or production accepted using evidence—not intent.

## Next acceptance sequence

1. Finish exact-head PR checks and independent review; reconcile stacked branches before merging.
2. Complete the approval-to-execution security and recovery lifecycle while writes remain disabled.
3. Complete repository-index persistence/incrementality and tenant/project isolation.
4. Complete MCP tenant-scoped governance and worker isolation.
5. Verify ODID and MongoDB readiness in staging.
6. Run authenticated end-to-end NEXUS, Companion, MAC/MAD, desktop and browser acceptance.
7. Only then consider protected-main integration and staged production release.


### PR #366 exact-head security finding

For head `5b7e762c7ffabdaeffc047c9b03ec28d66c36748`, Security Scanning run `51119914438` started on the documentation PR's merge ref:
- Secret scanning passed.
- Web dependency audit failed because the merge ref resolves DOMPurify `<=3.4.18` through Monaco; the log reports the two high-severity advisories `GHSA-qm7q-q8h9-jg8q` and `GHSA-hrxw-jjj6-2g2j`.
- Desktop dependency audit failed because the merge ref resolves plist `<5.0.1` and semver `<=7.8.5` through Electron packaging dependencies.
- Python dependency audit and CodeQL were still running at last poll.
- This is a baseline dependency defect on `main`, not a dependency introduced by the documentation file. PR #365 contains the corresponding web/desktop dependency remediation; its exact-head API/security/container checks passed, while its macOS package retry remains queued.

Do not weaken or skip dependency audits to make a documentation-only PR green. Reconcile the tracker PR with the dependency-remediation branch after #365's required checks and review are complete, or refresh its base once the remediation is safely merged.


## Follow-up after stacking tracker on dependency remediation

PR #366 now targets `fix/nexus-and-dependency-audit-20261222` (PR #365 head `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6`) so the dependency fixes are part of its merge base. The earlier PR #366 Security Scanning run `51120085770` completed before the base retarget and therefore tested the old `main` dependency baseline; its DOMPurify/plist/semver failures are not a validation of the retargeted merge ref. A new exact-head/merge-ref security run is required after this synchronization commit.

PR #365's latest Desktop Release rerun has Windows and Linux passing; macOS job `157889099352` is queued. Keep both PRs open until macOS and the refreshed tracker security scan complete.


## Companion transaction foundation — corrected inventory

Issue #87's current source inventory already contains a durable multi-file transaction foundation in:
- `workspace_transaction_journal.py`
- `workspace_patch_apply.py`
- `workspace_handles.py`

The foundation includes bounded manifests and before-images, SQLite WAL/FULL durability, cross-process workspace leases, case-folded duplicate-path and traversal rejection, hash-guarded reverse compensation, restart recovery, and external-edit conflict preservation. Existing tests cover simulated process restart, external-edit conflicts, POSIX flush-boundary faults and Windows native namespace mutation faults.

Related work:
- PR #300 adds a spawn-based multiprocessing test for cross-process lease exclusion; exact-head API CI, container, security and desktop checks passed on `eac93cabc2dba68defd804010ce501ce7eec6a52`.
- PR #343 addresses journal-root key guards; its exact-head API CI, Security Scanning and container checks passed, but GitHub reports the PR branch is not mergeable against its current base.
- PR #346 covers ambiguous journal-finalization recovery; API CI, Security Scanning and container checks passed, but the branch is currently not mergeable.
- PR #350 covers durable lease timeout/termination types; API CI, Security Scanning and container checks passed, but the branch is currently not mergeable.

These PRs and existing tests are scoped increments, not full issue acceptance. Remaining #87 gates include exhaustive fault injection at every journal/write/rename/flush boundary, real multi-process contention and idempotency/replay, Windows reparse/hard-link/case-fold behavior on supported devices, macOS/Linux parity, receipt semantics across retries, exact approval/path/base/result binding and authenticated UI approval.

## Repository intelligence — current acceptance boundary

PR #354 validates the TypeScript compiler-backed offline indexer and exact guarded-source snapshot provenance. It does not yet supply persistent incremental storage, deletion propagation, tenant-scoped persistence/authorization, complete multilingual symbols/references/dependency graphs, semantic-provider configuration/evaluation or authenticated NEXUS UI provenance. Semantic retrieval must remain partial until a real embedding/index provider is configured and tested.

## PR #367 workflow sequencing

PR #367 is intentionally based on PR #365's exact head so the dependency remediation is present in its commit ancestry. The earlier PR #366 was closed as superseded because it was created from `main` and its push-triggered dependency audit evaluated the vulnerable baseline even after its PR base was retargeted. Do not weaken the audit; require green checks on #365 and then the replacement tracker branch.


## Production and CI infrastructure blockers — refreshed 2026-12-22

### MongoDB readiness — issue #265 (P0, open)

The latest recorded Atlas inspection of project ODEI-Studio-Production / cluster ODEICluster found:
- FREE tier, AWS AF_SOUTH_1, MongoDB 8.0.40, state IDLE.
- `odei_studio` reports 41 collections and 139 indexes but zero objects / zero dataSize; direct counts for core collections (projects, conversations, approvals, tasks, execution runs, provider connections, audit events, preferences, skills and repository-index state) also returned zero.
- Atlas network access includes `0.0.0.0/0`.
- Five database users have `readWrite` on `odei_studio`.

This may be a new/unseeded database or a non-canonical production target. It is not safe to assume either. Before traffic cutover, confirm the canonical source and backup, verify migrations/collections/indexes/replica-set transaction support, audit users and narrow network access with a coordinated rollback plan, and run a restore drill. No database changes or traffic changes were performed. Keep production NO-GO.

### Production frontend/API deployment — issue #84 (open)

The latest recorded Vercel inspection found the ODEI project has only `VITE_BASE_PATH=/odeistudio/` in its environment inventory; the API base URL and ODID issuer/client/redirect/resource/scopes are absent. The separate API project has no verified live production deployment, production configuration or worker fleet. A READY standalone frontend does not prove that `https://zurios.vercel.app/odeistudio` serves a functioning authenticated ODEI application. Do not invent credentials or deploy around these missing dependencies.

### GitHub Actions scheduling — issue #269 (open)

GitHub Actions has previously shown workflow runs stuck pending with zero jobs across multiple unrelated PRs. This is a GitHub Actions control-plane/runner scheduling issue, not a successful check and not necessarily an application defect. Current PR #367 Security Scanning run `51127902684` was pending and returned zero jobs at the latest poll; PR #365 Desktop Release has Windows/Linux jobs passed but macOS job `157889099352` queued. Continue to distinguish queued, pending-with-zero-jobs, failed and passed states. Do not weaken protection or mark empty job arrays green. Repository/organization Actions settings, runner assignment and billing/policy telemetry are not available through this connector; escalate to repository/organization administrators or GitHub Support if the empty-job state persists.

### Branch protection — issue #63 (open)

The main branch ruleset is active and requires review plus CI/security contexts, but the exact emitted check-context mapping and independent-review acceptance still need a demonstration PR. Do not bypass the ruleset. Required-check manifests and workflow names must remain synchronized.

### Project deletion and recovery — issue #170 (open)

Project deletion remains disabled/not accepted until execution drain, Companion write barriers, snapshot archive validation, GridFS upload-intent recovery, audit atomicity, tenant isolation and fault-injected process restart are proven together. Preserve older stacked PRs until unique behavior is reconciled; do not merge legacy branches blindly.


## NEXUS approval-consumer retry hardening — PR #368

PR #368 (`fix/nexus-approval-consumer-failure-retry-20261222`, latest head `b3265ad4d73df078662ff472cde441de6d95683a` (initial implementation commit `7bdfb1e550947ba14fa32308207548bf98efa7aa`)) adds a narrow fail-closed correction to `GovernedToolRegistry`:
- Reject a non-callable approval-consumer dependency at construction.
- Serialize approval consumption within a registry instance.
- Call the durable consumer before adding the approval ID to the process-local consumed cache.
- Cache only after durable success; transient false/exception responses no longer poison retries for the process lifetime.
- Convert consumer exceptions to a governed-tool failure and never invoke the handler on that failed attempt.
- Add regression tests for false-return and exception-then-success consumer behavior, concurrent same-approval replay, and non-callable consumer rejection.

This is a reliability fix, not the durable approval system. The live inspection route still does not supply an approval consumer and all registered inspection/MCP tools remain read-only/review-only. The agent runtime currently invokes governed tools without an approval argument; therefore approval-required tools remain unusable until a trusted server-side approval-intent flow is designed and integrated. No write-capable tools were enabled.

PR #368 was created as a draft and was reported mergeable on its initial metadata refresh. At the latest poll, push-triggered API CI run `51128597641` was pending; no PR-triggered run was returned. No test result can be claimed until the exact-head checks complete. PR mergeability refreshed to true.


## Actions scheduling recheck — latest poll

- PR #368 exact-head API CI run `51128597641` and Security Scanning run `51128597662` were both returned as pending; the jobs endpoint returned an empty job list for each at the latest poll. This is not a pass and matches the scheduling symptom tracked by issue #269.
- PR #367 Security Scanning run `51128651586` was pending and also returned an empty jobs list at the latest poll.
- PR #365 Desktop Release still had Linux and Windows completed successfully while macOS job `157889099352` was in progress.
- PR #367 and #368 both refreshed to mergeable=true on the latest metadata poll. This is GitHub mergeability metadata only; neither PR is merged.


## Approval registry validation extension — 2026-12-22

PR #368 latest head: `3725f83f245ccfe97f2c3ae1b0bd469c1c92fb97`.

Additional defense-in-depth checks now reject:
- Boolean, non-numeric, non-finite floating-point, and expired approval expiries.
- Blank, non-string, and overlong approval IDs.

Tests cover NaN, positive/negative infinity, booleans, expired values, blank IDs, null, non-string IDs and oversized IDs. This supplements the transient consumer failure, concurrency and replay tests.

The PR is stacked on PR #365's dependency-remediation branch. Its web manifests/lockfile and desktop overrides now match that audited branch. Fresh exact-head API CI run `51136686714` and Security Scanning run `51136686696` were pending at the last poll, with no jobs yet returned. Previous API CI success applies to an earlier head only. No exact-head pass is claimed.

PR #367 Security Scanning run `51128727481` completed successfully for the tracker branch's previously recorded head. The module catalogue PR #353 has a new Security Scanning run `51136746232` in progress; its latest documentation commit must be verified separately.


## PR restructuring and latest approval hardening — 2026-12-22

PR #368 was closed as superseded after its duplicated dependency-file edits caused a mergeability conflict against the dependency remediation base. No implementation was discarded.

Replacement PR #369:
- URL: https://github.com/helloinnovators1/odeistudio/pull/369
- Branch: `fix/nexus-approval-consumer-retry-on-dependency-base-20261222`
- Head: `408976e2f6582fb3258010327cfecd55f38a3b6a`
- Base: `fix/nexus-and-dependency-audit-20261222` (PR #365)
- Only the NEXUS registry and its tests are changed; audited dependency fixes are inherited from the base.
- PR metadata currently reports mergeable=true.
- Exact-head API CI run `51136934499` and Security Scanning run `51136934530` were pending at the last poll, with no jobs returned yet. Do not claim success until they complete.

PR #368 is closed/unmerged and superseded by #369. Keep PR #365 open until its review and merge requirements are met. The NEXUS write gate remains closed.


### PR #369 Actions scheduling recheck

A subsequent PR-event poll returned active job records (not the earlier empty job lists):
- API CI run `51136961466`: eight jobs queued, including Linux/Windows tests, MongoDB integration, web, desktop security and production smoke.
- Security Scanning run `51136961219`: five jobs queued, including dependency audits, CodeQL and secret scanning.
- API Container Build run `51136961279`: `build-and-smoke` in progress.
- Push-event runs `51136934499` and `51136934530` still reported pending with empty job lists; PR-event jobs are the actionable checks currently being tracked.
No PR #369 workflow is yet reported successful at this point.


## Latest exact-head CI acceptance refresh — 2026-12-22

### PR #369 — NEXUS approval-consumer retry hardening

- Exact head: `408976e2f6582fb3258010327cfecd55f38a3b6a`.
- API CI run `51136934499`: **passed**, all eight jobs successful (Windows Python 3.10/3.12, Ubuntu Python 3.10/3.12, web, MongoDB integration, desktop security and production smoke script).
- Security Scanning run `51136934530`: **passed**, all five jobs successful (CodeQL, desktop dependency audit, web dependency audit, secret scanning and Python dependency audit).
- PR metadata reports mergeable=true. PR #369 remains open, draft and unmerged. It is based on PR #365's dependency remediation branch.
- This confirms the registry-level hardening and its current regression tests pass CI. It does not establish a live durable approval-intent integration or authorize write tools.

### PR #365 — dependency remediation

The recorded exact-head workflows remain successful: API CI, Security Scanning, API Container Build and Desktop Release. The Desktop Release matrix passed macOS, Linux and Windows. PR #365 remains open/unmerged.

### PR #367 — tracker

Security Scanning run `51137123260` passed on latest recorded head `124098b3990ad53acb8cdb96ab193237d1ada352`. PR #367 remains open/unmerged and mergeable according to GitHub metadata.

### Other branch caveats

- PRs #351 and #353 are documentation branches based on the desktop/dependency remediation branch; both are open and reported mergeable. The module catalogue was updated to note the replacement PR #369. Their latest docs commits still require exact-head checks where workflows are required.
- PRs #360, #361 and #362 remain open and mergeable, but #361/#362 are stacked on #360 and must be validated as a coherent dependency chain.
- PR #363 remains open and mergeable; its prior exact-head API, desktop, container and security workflows passed.
- No PR was merged during this session.


## Exact-head verification refresh — 2026-12-22 (latest poll)

This addendum supersedes earlier pending/queued wording above where it refers to the same exact commit SHA. Workflow status below is tied to the recorded head SHA, not inferred from a different branch head.

### Dependency and desktop remediation — PR #365

- Head: `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6`.
- API CI run `51038968061`: completed successfully.
- Security Scanning run `51038968010`: completed successfully.
- API Container Build run `51038968355`: completed successfully.
- Desktop Release run `51038968020`: completed successfully. The recorded platform matrix passed Windows, Linux and macOS.
- PR #365 remains open and draft; it has not been merged. Passing checks do not waive required review or branch protection.

### NEXUS approval-consumer retry hardening — PR #369

- Head: `408976e2f6582fb3258010327cfecd55f38a3b6a`.
- API CI run `51136961466`: completed successfully.
- Security Scanning run `51136961219`: completed successfully.
- API Container Build run `51136961279`: completed successfully.
- PR #369 remains open and draft; it has not been merged.
- Scope is registry-level callback validation, serialized same-registry consumption, retry-safe success caching and malformed expiry/ID validation. This does not provide cross-process atomic one-use approval consumption, durable approval-intent storage, encrypted continuation, live route integration, or verified write execution.

### MCP and governed-tool validation branches

- PR #360 head `ae609533a570efa55f34a00e47a3eec97c319e07`: API CI `51032549706`, API Container Build `51032549783`, Security Scanning `51032549674`, and Desktop Release `51032549838` completed successfully.
- PR #361 head `7bb35a50ac76466368aed13f4d857e4a50fa2ad9`: API CI `51027109310`, API Container Build `51027109350`, and Security Scanning `51027109556` completed successfully.
- PR #362 head `d4f8334d5266dbb3c61e4ce7bbcc001e4b903211`: API CI `51028817352`, API Container Build `51028817426`, and Security Scanning `51028817432` completed successfully.
- PR #363 head `fa82e4e169d5178c74b3b960095a86e3abdfa6ff`: API CI `51030552938`, API Container Build `51030552820`, Security Scanning `51030553611`, and Desktop Release `51030552960` completed successfully.
- These branches remain open and unmerged in the latest PR metadata poll. #361 and #362 depend on #360's MCP grant branch; preserve and validate the ancestry rather than treating each PR as independently deployable.

### Tracker branch

- PR #367 head: `ef2c0fa9e7e75e4a73b9c84f111151b8dd04c9c8`.
- Security Scanning run `51149923350`: completed successfully.
- PR #367 remains open and draft, unmerged, and reported mergeable.

### Live NEXUS route boundary re-confirmed from main

The authenticated attached-excerpt inspection route constructs a `GovernedToolRegistry` with principal issuer/subject, organization and project identifiers, but does not supply an `approval_consumer`. It registers attached-excerpt and MCP tools with `approval_required=False`; attached patch proposals are persisted separately and returned with `application_enabled=False`. The route is therefore read/proposal-only. Registry retry hardening in #369 does not silently change that route into an approval-to-execution system.

Do not enable write-capable tools until a server-owned durable approval-intent store is integrated into the actual NEXUS model-tool loop with exact principal/tenant/project/task/tool/argument binding, atomic cross-process one-use consumption, encrypted continuation, restart recovery, and independently verified execution evidence.

### Safety and production boundary

No PR listed here was merged by this refresh. No production deployment, production database mutation, secret rotation, or NEXUS write-capability enablement was performed. Green CI proves only the tested commit/workflow matrix; it is not a production acceptance certificate.


## 2026-12-22 latest exact-head refresh

- PR #365 remains open/draft/unmerged and reports mergeable. Exact head `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6`: API CI `51038968061`, Security Scanning `51038968010`, API Container Build `51038968355`, and Desktop Release `51038968020` all completed successfully.
- PR #369 remains open/draft/unmerged and reports mergeable. Exact head `408976e2f6582fb3258010327cfecd55f38a3b6a`: API CI `51136961466`, API Container Build `51136961279`, and Security Scanning `51136961219` all completed successfully.
- PR #367 remains open/draft/unmerged and reports mergeable. Latest head `68aad4ba1e365bba52e2decdd6cdfe6bb7fab864`: Security Scanning `51156451236` completed successfully. This is a documentation-only tracker branch.
- PR #351 remains open/draft/unmerged but currently reports non-mergeable after the latest audit-documentation commit; its exact-head workflow lookup returned no runs. Resolve the branch/base conflict and obtain required exact-head checks before merge.
- PR #353 remains open/draft/unmerged and was reported non-mergeable in the latest metadata refresh. Resolve its base conflict and re-run required checks.
- PR #354's most recent recorded green results predate its latest head; fresh exact-head checks are required. PRs #360–#363 remain feature branches with their previously recorded check evidence and dependency ancestry; revalidate exact heads before merge.

No merge, production change, or NEXUS write enablement is authorized by these check results. The #369 registry retry fix remains separate from live route integration and durable approval intent/consumption.


## 2026-12-22 — PR #370 tenant/project-scoped MCP grants

PR #370 (`fix/mcp-tenant-project-scoped-grants-20261222`) is a draft implementation stacked on PR #360. It requires explicit deployment-owned organization/project pairs for configured MCP read-only tools, binds tool exposure to the authenticated NEXUS request scope and rechecks scope at dispatch. Regression tests cover malformed/duplicate scopes, cross-project exposure and dispatch mismatch. Head: `5c20b8d3e481b02b7e02215645ca213b8a794dd0`. The exact-head workflow lookup returned no runs at the time of this update; validation is pending, not passed. This is not a dynamic tenant grant manager and does not enable write tools.


## 2026-12-22 latest scheduling poll

- PR #370 exact head `5c20b8d3e481b02b7e02215645ca213b8a794dd0`: API CI `51161992306`, Security Scanning `51161992282` and API Container Build `51161992307` are queued, not completed.
- PR #351 head `72841b2e7c639775536e508cac8825cbabd30d25` and PR #353 head `8ee7601653965f1c538e6748ccfd64ef1a6eafa8` report mergeable but have no workflow runs returned for their latest documentation commits.
- PR #367 head `3233b1aeab388fd28fee5dd3de66d469db81b9b9` reports non-mergeable and has no workflow runs returned for its latest tracker commit.

Do not merge or claim validation from queued/missing workflows. Resolve ancestry and protected checks before merge.


## PR #370 workflow progress — latest poll

On exact head `5c20b8d3e481b02b7e02215645ca213b8a794dd0`, API CI run `51161992306` remains queued; API Container Build run `51161992307` and Security Scanning run `51161992282` are in progress. None has completed. This supersedes the earlier queued-only snapshot above; no pass is claimed.

 
## 2026-12-22 — Mainline catalogue dependency-audit remediation

PR #371 (mainline catalogue reconciliation) initially failed Security Scanning run 51163033607. The failed Web and Desktop dependency audit logs identified vulnerable DOMPurify <=3.4.18 (via Monaco), plist <5.0.1 and semver <=7.8.5 (via Electron Builder). The branch was updated with the dependency overrides and web lockfile from the validated PR #365 dependency branch:
- DOMPurify 3.5.1 in apps/web/package.json and package-lock.json.
- plist 5.0.1 and semver 7.8.6 in apps/desktop/package.json.
- root and nested node-gyp ^13.2.0 compatibility overrides.
Latest PR #371 head: 76a454715777cb714a08b25b146c6db77dff684a.

Exact-head checks are running. At the latest poll, production-smoke-script passed; web, MongoDB integration, Python matrix, desktop security, dependency audits, CodeQL and packaging jobs were in progress or queued. No complete green result is claimed. Vercel separately reported a build-rate-limit failure, not a successful preview. PR #371 remains open/draft/unmerged.

The NEXUS live route remains read/proposal-only. PR #369's registry retry hardening does not provide durable server-owned approval intents or live consumer integration. Keep write-capable tools disabled. MongoDB/ODID production readiness and deployment remain NO-GO pending evidence.

 
## 2026-12-22 — Desktop packaging compatibility correction

PR #371's API CI and Security Scanning passed on head `76a454715777cb714a08b25b146c6db77dff684a`, but Desktop Release failed on Windows and Linux in `npm run patch:node-gyp`. Both logs showed the old compatibility patcher rejecting the changed `node-gyp install.js` layout. The dependency branch now resolves node-gyp 13.2.0, whose upstream source already supports tar v8; the local patcher still expected the older 13.1.x source pattern.

Corrective stacked PR #372 was opened against PR #371's branch. It detects installed versions, skips the legacy patch for node-gyp 13.2.0+, preserves the legacy path for older versions, and adds tests for both. Head: `c32477d8877a6dc340de66632586f4b012037819`. Exact-head workflow runs had not appeared at the latest poll; validation is pending. Do not count Desktop packaging as passed until the full Windows/macOS/Linux matrix succeeds.

 
## 2026-12-22 — PR #372 exact-head Actions scheduling

Latest PR #372 head: `910214e2925f510890fce5ea4df4b224d4793517`. The compatibility fix now checks node-gyp's nested tar package before the root-hoisted package and tests both upstream node-gyp 13.2.0 + tar 8.0.5 and legacy node-gyp 13.1.0 + tar 8.0.5 behavior.

GitHub created exact-head API CI run 51173140823 and Security Scanning run 51173140867, but both are pending with zero jobs. This matches the Actions scheduling issue #269. No validation pass is claimed until jobs are assigned and complete. PR #372 remains open/draft/mergeable, stacked on PR #371. Desktop packaging is still blocked pending exact-head Windows/Linux/macOS acceptance.

 
## 2026-12-22 — Canonical desktop packaging correction PR

PR #372 was closed unmerged as superseded because its stacked non-main base prevented the Desktop Release workflow (configured for PRs targeting main) from triggering. The same code and tests were moved to mainline-based PR #373:
https://github.com/helloinnovators1/odeistudio/pull/373
Head: `4d7e816112671c24a1267ee8571448c9bab84f9d`.

PR #373 detects node-gyp's actual nested/root-resolved tar version, skips the obsolete patch for node-gyp 13.2+, preserves the legacy patch path for 13.1.x, adds tests for both, and sets the desktop node-gyp override to ^13.2.0. Exact-head API CI and Security Scanning runs were pending; Desktop Release had not appeared at latest poll. No validation pass is claimed.


## 2026-12-22 follow-up: clean-mainline NEXUS approval hardening

- PR #374 was opened directly against `main` from `fix/nexus-approval-consumer-retry-mainline-20261222`.
- Head: `26c9bf3e96c516a88c41ed6ba2484dbe081451cf`.
- Scope: registry-level approval-consumer retry safety, consumer callable validation, finite expiry and approval-ID validation, per-registry serialization, and regression tests for transient failures, exceptions and concurrent replay.
- PR #374 is open/draft and currently mergeable. Exact-head API CI run `51175396658` and Security Scanning run `51175396686` are pending; no passing result is claimed.
- This clean-mainline PR supersedes the same registry-level behavior in stacked PR #369 for reconciliation purposes; do not merge duplicate implementations independently.
- It does not supply durable approval issuance, cross-process atomic consumption, live NEXUS route wiring, encrypted continuation or restart recovery. NEXUS write-capable tools remain disabled.
- PR #373 head `250f69e86f57a998c679a10148f26cfb6c8e08c9` includes the corrected web lockfile, but API CI `51175053490` and Security Scanning `51175053445` remain pending/queued. No exact-head green result is claimed.
- Open acceptance issues #86, #87 and #88 remain open: repository intelligence, durable multi-file Companion transactions, and the complete governed agent loop respectively.
- GitHub Actions scheduling issue #269 remains a control-plane blocker while runs are pending with zero jobs.


## 2026-12-22 live NEXUS route integration audit

- Main source reviewed: `apps/api/odei_api/services/nexus_inspection.py` (blob `f79059c3138e83c27e94b7f50240bdd4b0a49100`).
- The route constructs `GovernedToolRegistry` without an `approval_consumer`.
- Attached-excerpt tools and configured MCP tools are registered with `approval_required=False`, under read/workspace capabilities. Patch proposal creation is a separate persisted review-only path; application remains disabled.
- `apps/api/main.py` initializes task, conversation, patch-proposal, execution-run, repository-index, snapshot and artifact stores, but does not wire a dedicated durable governed-tool approval intent/consumption store into the inspection route.
- This is direct source evidence that the live inspection endpoint is not a governed write-capable approval-to-execution lifecycle. The finding was recorded on issue #88 in comment `7968579254`.
- PR #374 fixes registry-level transient-consumer retry poisoning, but does not close route integration, durable approval intent, atomic cross-process one-use consumption, encrypted continuation or restart recovery.
- Safety decision: keep write-capable tools disabled until approval-to-execution and crash-recovery acceptance is complete.
- Latest check snapshot: PR #374 API CI `51175396658` pending and Security Scanning `51175396686` queued; PR #373 Security Scanning `51175053445` succeeded and API CI `51175053490` in progress; PR #367 Security Scanning `51175707508` in progress. Statuses are head-specific and must be refreshed before merge decisions.


## Workflow refresh — 2026-12-22

- PR #373 exact head `250f69e86f57a998c679a10148f26cfb6c8e08c9`: Security Scanning run `51175053445` completed successfully; API CI run `51175053490` completed successfully. These are exact-head passes, not evidence of merge or release publication.
- PR #374 exact head `26c9bf3e96c516a88c41ed6ba2484dbe081451cf`: API CI run `51175396658` and Security Scanning run `51175396686` were still in progress at refresh time.
- PR #367 exact head `5008c98d0b7b60fa3609771e91a7706fa7ddf62b`: Security Scanning run `51176044861` was in progress at refresh time.
- Keep PR #369 and #374 behavior reconciled; do not independently merge duplicate registry-level retry implementations.
- PR #373's passing checks do not remove the outstanding mainline merge/review requirements or the production blockers recorded in issues #63, #84, #265 and #269.


## Autonomous remediation refresh — 2026-12-22 (latest session)

### NEXUS approval-consumer retry reconciliation

- PR #374 was retargeted from `main` to PR #365's dependency-remediation branch, but GitHub reported a merge conflict because both PRs change `governed_tool_registry.py` and its tests. PR #374 is now closed unmerged as superseded.
- Replacement PR #375: https://github.com/helloinnovators1/odeistudio/pull/375
- Branch: `fix/nexus-approval-consumer-retry-dependency-base-20261222`; base: PR #365 branch `fix/nexus-and-dependency-audit-20261222`.
- Head: `2c19185fa7b6cbdc39f4576c126ebd6f32e2720d`.
- Reconciles strict approval expiry/identifier validation with retry-safe consumer handling: per-registry serialized consumption, cache only after durable consumer success, and fail-closed handling of false/exception results.
- Extends tests for malformed expiry/IDs, retry after false/exception, concurrency and replay.
- Exact-head API CI run `51176763592` and Security Scanning run `51176763480` are queued; API Container Build run `51176763518` is in progress. No green result is claimed.
- Scope remains registry-level only. It does not add durable approval issuance, cross-process atomic consumption, live route integration, encrypted continuation or restart recovery. Keep NEXUS write-capable tools disabled.

### Desktop node-gyp compatibility — PR #373

- Head: `250f69e86f57a998c679a10148f26cfb6c8e08c9`.
- API CI run `51175072926` and Security Scanning run `51175072963` completed successfully.
- Windows and Linux package jobs in Desktop Release run `51175073083` completed successfully; macOS remains queued. Do not call the full platform matrix green until macOS completes.
- PR #373 is open/draft/unmerged. No release assets or production deployment are claimed.

### Tracker and dependency workflow refresh

- PR #367 head `7375932ae58cce1069e2fa1264fdf5cb19dfbb47`: Security Scanning run `51176328975` completed successfully.
- PR #365 head `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6`: API CI, Security Scanning, API Container Build and Desktop Release remain recorded as successful; PR is open/draft/unmerged.
- PR #375 and #373 remain open/unmerged. These branch results do not change mainline module counts or establish production acceptance.


### Durable governed NEXUS approval store — PR #376

- PR: https://github.com/helloinnovators1/odeistudio/pull/376
- Branch: `feat/nexus-durable-governed-approval-store-20261222`
- Latest head: `8914fa303ebddf00546ed2d1e0f98f445dae2943`.
- Adds a MongoDB approval-intent store bound to organization, project, task, run, verified actor issuer/subject, tool name and canonical argument digest.
- Approval consumption is an atomic conditional update inside a transaction with project lifecycle write fencing. Completion is bound to a unique claim ID.
- Expired in-flight claims move to `recovery_required`; they are never automatically requeued because a side effect may have occurred before a crash.
- API lifespan initializes the store when MongoDB is configured; no production DB mutation or traffic change was made.
- Unit tests cover scope mismatch, expiry, one-use consumption, claim-bound completion and stale-claim recovery. Exact-head CI has not yet been returned; no test-pass claim is made.
- This is a store foundation, not live NEXUS approval integration. The inspection route still does not provide an approval consumer to the governed registry. Encrypted continuation, durable dispatch intent, independent side-effect verification, and restart reconciliation remain required. Keep write-capable tools disabled.


### PR #376 validation refresh — 2026-12-22

- Latest PR #376 head: `61474f8a129065c028036aff6a5fa9bade55dade`.
- Added unique claim IDs to bind terminal approval completion to the exact consumer claim, plus tests for concurrent one-use consumption and rejection of completion by a different claim.
- API CI run `51237306884`, API Container Build run `51237306829`, and Security Scanning run `51237306972` are pending and each currently reports zero jobs. This is an Actions scheduling/control-plane blocker, not a test result.
- Escalation recorded on issue #269. Do not mark PR #376 validated until jobs are scheduled and complete.
- PR #376 is open/draft/unmerged. It remains a durable-store foundation only; the live route integration and encrypted continuation/dispatch recovery remain unimplemented.


### PR #376 approval recovery worker update — 2026-12-23 UTC

- Latest PR #376 head: `0e854516a8124356f45bdfd04a99a6cf8639ef67`.
- Added `governed_approval_recovery.py`: bounded periodic stale-claim fencing, transient MongoDB error retry, cancellation propagation and lifecycle-managed shutdown.
- API lifespan starts the recovery worker only when the MongoDB-backed approval store is initialized; it cancels and awaits the task during shutdown.
- Added worker retry/bounds tests in `test_governed_approval_recovery.py`.
- Exact-head API CI run `51237664781`: active; one Windows/Python 3.10 job is in progress and the remaining jobs are queued. API Container Build `51237664826` and Security Scanning `51237664776` are pending with no jobs reported at this poll. No exact-head pass is claimed.
- Live route integration, authenticated approval issuance, encrypted continuation, durable dispatch intent and independent side-effect verification remain outstanding. Write-capable NEXUS tools remain disabled.


### Exact-head validation correction and follow-up — 2026-12-23 UTC

- PR #376 head `0e854516a8124356f45bdfd04a99a6cf8639ef67` had API CI fail because Ruff reported an import-order issue in `apps/api/odei_api/main.py` and an unused `consumed` local in the stale-claim recovery test. The failure was in lint, not a reported runtime or Mongo integration assertion.
- Corrected import order and added an explicit assertion that the test's approval claim entered `consuming` before forcing its lease expiry.
- New PR #376 head: `89ee491012cc81c2a255bd3720a08236498898e5`. Exact-head API CI run `51244575694`, API Container Build run `51244575689`, and Security Scanning run `51244575763` have started; jobs were queued/in progress at the latest poll. No pass is claimed.
- PR #373 Desktop Release run `51175073083`: Windows and Linux packaging succeeded; macOS job was cancelled on the earlier attempt and has been re-queued as job `158288908065`. No full cross-platform pass is claimed until macOS completes.



### Exact-head verification update — 2026-12-23 UTC

This addendum supersedes the earlier pending/queued observations for the exact heads below. All statuses are from GitHub Actions runs queried against the current PR head at this refresh.

#### PR #376 — durable governed approval store

- Exact head: `89ee491012cc81c2a255bd3720a08236498898e5`.
- API CI run [51244575694](https://github.com/helloinnovators1/odeistudio/actions/runs/51244575694): **8/8 jobs passed**, including MongoDB integration, Ubuntu/Windows Python 3.10/3.12, web, desktop security and production smoke script.
- API Container Build run [51244575689](https://github.com/helloinnovators1/odeistudio/actions/runs/51244575689): **passed**.
- Security Scanning run [51244575763](https://github.com/helloinnovators1/odeistudio/actions/runs/51244575763): **5/5 jobs passed**, including CodeQL, secret scanning and Python/Web/Desktop dependency audits.
- PR remains open, draft and unmerged. This validates the approval-store and recovery-worker change on its tested branch head; it does not complete the NEXUS lifecycle.
- Live `nexus_inspection` still constructs `GovernedToolRegistry` without an approval consumer. The current model-tool dispatch path does not provide a trusted `ToolApproval`. Authenticated approval issuance, encrypted continuation, durable dispatch intent, independent side-effect verification and crash reconciliation remain outstanding. **Keep write-capable tools disabled.**

#### PR #373 — desktop node-gyp / tar-v8 compatibility

- Exact head: `250f69e86f57a998c679a10148f26cfb6c8e08c9`.
- API CI run [51175072926](https://github.com/helloinnovators1/odeistudio/actions/runs/51175072926): passed.
- Security Scanning run [51175072963](https://github.com/helloinnovators1/odeistudio/actions/runs/51175072963): passed.
- Desktop Release run [51175073083](https://github.com/helloinnovators1/odeistudio/actions/runs/51175073083): Windows, Linux and macOS packaging jobs all passed. GitHub release-asset publication was skipped as expected for a pull-request validation run.
- PR remains open, draft and unmerged. This is packaging validation, not a published or signed production release.

#### PR #367 — remediation tracker / global research refresh

- Exact head: `db8a5c4c7658d2de55345a6c5bee6ad0df56063b`.
- Security Scanning run [51244640230](https://github.com/helloinnovators1/odeistudio/actions/runs/51244640230): **5/5 jobs passed**, including CodeQL, secret scanning and dependency audits.
- PR remains open, draft and unmerged. It is documentation and research; it does not itself implement the modules it inventories.

#### PR #365 — dependency remediation

- Exact head: `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6`.
- API CI [51038968061](https://github.com/helloinnovators1/odeistudio/actions/runs/51038968061), Security Scanning [51038968010](https://github.com/helloinnovators1/odeistudio/actions/runs/51038968010), API Container Build [51038968355](https://github.com/helloinnovators1/odeistudio/actions/runs/51038968355), and Desktop Release [51038968020](https://github.com/helloinnovators1/odeistudio/actions/runs/51038968020) all passed. Desktop packaging passed on Windows, Linux and macOS; release-asset publishing was skipped for PR validation.
- PR remains open, draft and unmerged.

#### Production and integration boundary

These exact-head CI results do not change the canonical module classification or production readiness. The canonical inventory remains **4 built foundations, 24 partial and 2 planned**. Mainline still requires review and merge of these changes. The known production blockers remain: confirm the canonical MongoDB target and restore/transaction readiness before any data or traffic change; complete ODID/API production configuration; verify deployed worker availability; and perform authenticated end-to-end release, monitoring, backup and rollback acceptance. No production database, secrets, traffic or deployment were modified by this update.



### Follow-up exact-head evidence refresh — 2026-12-23 UTC

#### Research/remediation tracker branch

- Tracker head: `d6b4de5d44438b7c29ef0376a1c113044f02c4b0`.
- Security Scanning run [51253918864](https://github.com/helloinnovators1/odeistudio/actions/runs/51253918864): **passed** after the previous update. This validates the documentation-only tracker commit against the repository security workflow; it does not certify module implementation.

#### MCP hardening PRs

The following exact PR heads were re-queried and their listed workflows all completed successfully:

- PR #360, head `ae609533a570efa55f34a00e47a3eec97c319e07`: API CI [51032549706](https://github.com/helloinnovators1/odeistudio/actions/runs/51032549706), API Container Build [51032549783](https://github.com/helloinnovators1/odeistudio/actions/runs/51032549783), Security Scanning [51032549674](https://github.com/helloinnovators1/odeistudio/actions/runs/51032549674), Desktop Release [51032549838](https://github.com/helloinnovators1/odeistudio/actions/runs/51032549838) passed.
- PR #361, head `7bb35a50ac76466368aed13f4d857e4a50fa2ad9`: API CI [51027109310](https://github.com/helloinnovators1/odeistudio/actions/runs/51027109310), API Container Build [51027109350](https://github.com/helloinnovators1/odeistudio/actions/runs/51027109350), Security Scanning [51027109556](https://github.com/helloinnovators1/odeistudio/actions/runs/51027109556) passed.
- PR #362, head `d4f8334d5266dbb3c61e4ce7bbcc001e4b903211`: API CI [51028817352](https://github.com/helloinnovators1/odeistudio/actions/runs/51028817352), API Container Build [51028817426](https://github.com/helloinnovators1/odeistudio/actions/runs/51028817426), Security Scanning [51028817432](https://github.com/helloinnovators1/odeistudio/actions/runs/51028817432) passed.
- PR #363, head `fa82e4e169d5178c74b3b960095a86e3abdfa6ff`: API CI [51030552938](https://github.com/helloinnovators1/odeistudio/actions/runs/51030552938), API Container Build [51030552820](https://github.com/helloinnovators1/odeistudio/actions/runs/51030552820), Security Scanning [51030553611](https://github.com/helloinnovators1/odeistudio/actions/runs/51030553611), Desktop Release [51030552960](https://github.com/helloinnovators1/odeistudio/actions/runs/51030552960) passed.

These PRs are still open and unmerged. Their validation does not mean the fixes are on main. PR #360 addresses deployment-owned read-only grants; #361 rejects ambiguous remote tool catalogues; #362 rejects non-finite MCP schema constraints; #363 rejects non-finite governed tool values. Tenant/project-scoped MCP grant lifecycle remains a separate governance gap.

#### NEXUS approval PR state

- PR #376 remains open/draft/unmerged at `89ee491012cc81c2a255bd3720a08236498898e5`; its API CI, container build and security scan all passed.
- PR #374 is now closed and should not be treated as an active implementation line; PR #375 is the active retry-hardening line and PR #376 builds the durable store on top.
- Live inspection still does not connect the approval store to the model-tool dispatch route. The security boundary remains unchanged: no write-capable tool enablement.

#### Merge/release status

All PRs listed above remain unmerged. Passing CI is not a substitute for the required independent review, branch protection, integration acceptance or production release gates. Do not report these features as part of mainline or production until merged and verified there.



## NEXUS approval integration contract audit — 2026-12-23 UTC

A focused source-level integration review is recorded in
[`docs/ODEI_NEXUS_APPROVAL_INTEGRATION_GAP_2026-12-23.md`](ODEI_NEXUS_APPROVAL_INTEGRATION_GAP_2026-12-23.md).
This is an additional acceptance artifact, not an implementation claim.

- PR #376 remains open/unmerged at exact head `89ee491012cc81c2a255bd3720a08236498898e5`; API CI (8/8), API Container Build and Security Scanning (5/5) passed on that head.
- The registry's approval consumer is synchronous and accepts a `ToolApproval`; the MongoDB store's consume operation is asynchronous and requires task/run binding. The current runtime tool loop does not resolve a trusted approval object.
- The live inspection route does not supply an approval consumer and still registers read/proposal operations. No live write dispatch is enabled.
- Required next design boundary: authenticated owner-issued approval envelope, encrypted identity-bound continuation, durable dispatch intent, asynchronous dispatcher, worker fencing/idempotency, uncertain-outcome reconciliation and independently verified side-effect evidence.
- A new documentation commit `062f33b55116cca63da7fa23613c2a43001b7b69` adds the integration analysis. Security Scanning run `51285684078` was in progress when queried; no result is claimed here.
- PR #367 remains open/draft/unmerged. NEXUS write-capable tools remain disabled; no production data, configuration, traffic or deployment was changed.



## Parallel dispatch-gate acceptance work — 2026-12-23 UTC

### Existing implementation line: PR #200

- PR [#200](https://github.com/helloinnovators1/odeistudio/pull/200) is open, draft and unmerged; current inspected head `02bf8b5bd6976a9a8ba9f885ea813b4a64462a13`, base `main`.
- The branch implements execution-run dependency gates in the MongoDB transaction that creates parallel job groups. Workers only claim queued runs without a gate or with a `ready` gate. Terminal predecessor completion releases descendants; failed/cancelled predecessor outcomes cancel blocked descendants.
- Exact-head workflows all passed on the current inspected head: API CI [50481402552](https://github.com/helloinnovators1/odeistudio/actions/runs/50481402552), Security Scanning [50481402551](https://github.com/helloinnovators1/odeistudio/actions/runs/50481402551), API Container Build [50481402569](https://github.com/helloinnovators1/odeistudio/actions/runs/50481402569), Desktop Release [50481402554](https://github.com/helloinnovators1/odeistudio/actions/runs/50481402554). This is feature-branch validation, not mainline or production acceptance.
- Issue #195 remains open for competing-worker, lease-expiry/restart, cross-tenant/requester/stale-reference, unknown-commit, cancellation and project-deletion-drain acceptance.

### New acceptance coverage: PR #377

- PR [#377](https://github.com/helloinnovators1/odeistudio/pull/377) adds MongoDB replica-set integration tests on top of #200.
- Test coverage includes rejection of cross-organization, cross-project, wrong-requester, stale and already-claimed execution-run references; rejected group creation must leave no group/job rows and no dispatch gate on the mismatched run.
- A second test simulates an expired predecessor lease and store recreation after process restart. It checks the replacement worker reclaims the predecessor, the dependent remains blocked, the old lease token is fenced, and the dependent becomes claimable only after successful predecessor completion.
- PR #377 current head: `361bc8ec580e477c22059a1c19852eb565675056`; open, draft, unmerged, stacked on #200. API CI run [51286393268](https://github.com/helloinnovators1/odeistudio/actions/runs/51286393268) and API Container Build [51286393241](https://github.com/helloinnovators1/odeistudio/actions/runs/51286393241) were in progress at the time of this tracker update; Security Scanning [51286393249](https://github.com/helloinnovators1/odeistudio/actions/runs/51286393249) was pending. No pass is claimed.
- Because #377 is stacked on #200, it is intentionally not targeted at `main` until the underlying dispatch-gate implementation is merged and independently accepted. Keep #195 open.

### Other NEXUS feature stack

- PR [#202](https://github.com/helloinnovators1/odeistudio/pull/202) remains open, draft and unmerged at `0cfe1dae1f1edd09a7ca532dbd706b28586af93c`; API CI, API Container Build, Security Scanning and Desktop Release passed on that inspected head.
- Issue #88 records a substantial governed multi-agent implementation integrated into the NEXUS runtime feature branch, including child-consent APIs, least-privilege specialist roles, durable jobs/checkpoints, planner/implementer/reviewer/test-engineer paths, isolated execution-worker bridge, and bounded secret-redacted evidence. These are feature-stack capabilities, not protected-main or deployed production acceptance.
- Independent worktrees/conflict resolution, full authenticated patch-apply/retest lifecycle, persistent production worker hosting, live provider/ODID staging and end-to-end human acceptance remain outstanding.

No PR was merged and no production environment, database, secret, deployment or traffic configuration was changed by this work.



### PR #377 exact-head CI result update — 2026-12-23

- PR #377 head remains `361bc8ec580e477c22059a1c19852eb565675056`, open/draft/unmerged and stacked on PR #200.
- API CI [51286393268](https://github.com/helloinnovators1/odeistudio/actions/runs/51286393268) completed successfully: all 8 jobs passed, including web, MongoDB integration, Linux/Windows Python 3.10/3.12, desktop security and production-smoke script.
- API Container Build [51286393241](https://github.com/helloinnovators1/odeistudio/actions/runs/51286393241) passed.
- Security Scanning [51286393249](https://github.com/helloinnovators1/odeistudio/actions/runs/51286393249) failed only in Desktop dependency audit; secret scanning, CodeQL, Python dependency audit and Web dependency audit passed.
- Inspected failing desktop audit job log [158426960895](https://github.com/helloinnovators1/odeistudio/actions/runs/51286393249): its clean install resolved vulnerable `plist <5.0.1` (high severity uncontrolled recursion, GHSA-rwwr-mcmf-whxp) and `semver 7.0.0–7.8.5` (moderate ReDoS, GHSA-rfgr-cjwv-66j6) through the Electron Builder dependency tree. The dependency remediation in PR #365 contains overrides for plist 5.0.1 and semver 7.8.6, but those fixes are not present in the PR #200 base branch tree used by PR #377's merge validation. Do not describe the security workflow as passed. Reconcile the stack so the dependency fixes are inherited before treating #377 as fully green; avoid duplicating lockfile overrides in multiple feature branches.
- PR #200's base was briefly retargeted during dependency-stack investigation and restored to `main`; it remains open/unmerged. Its latest GitHub mergeability calculation returned false and requires a fresh recheck/reconciliation before merge. No merge was attempted.
- No production data, deployment, credentials or traffic were changed.


## Autonomous engineering checkpoint — 2026-12-23 UTC (latest refresh)

### PR #378 — canonical JSON checkpoint hardening

- Exact head: `16c487dc8546354956a161d332ebeb63da744a40`.
- `MongoParallelJobStore.checkpoint` now rejects NaN and positive/negative infinity through `json.dumps(..., allow_nan=False)` before persistence.
- Parameterized tests cover top-level and nested non-finite values and assert checkpoint payload, digest and job version remain unchanged.
- Exact-head API CI [51312285636](https://github.com/helloinnovators1/odeistudio/actions/runs/51312285636), API Container Build [51312285641](https://github.com/helloinnovators1/odeistudio/actions/runs/51312285641), and Security Scanning [51312285556](https://github.com/helloinnovators1/odeistudio/actions/runs/51312285556) all completed successfully.
- PR #378 remains open/draft/unmerged. This is checkpoint serialization hardening, not completion of parallel dispatch/recovery or authorization lifecycle.

### PR #370 — MCP tenant/project scopes and canonical argument hardening

- PR #370 remains open/draft; latest head after this update: `2fff2ea084475fefe72eb71362e295b719baf453`.
- Added dispatch-time canonical JSON encoding for MCP tool arguments with `allow_nan=False`, UTF-8 validation and controlled rejection of unsupported values before network dispatch.
- Added regression cases for NaN, positive infinity, nested negative infinity and unsupported Python values; tests assert no MCP network request occurs.
- Commits: service `3a52ec61617fc780a9e4aa0d758317c310238ebd`; tests `2fff2ea084475fefe72eb71362e295b719baf453`.
- No workflow runs were returned for this new exact head at the time of this refresh. GitHub reported `mergeable=false`; resolve/recheck branch conflicts and require fresh exact-head API CI, Security Scanning and Container Build before treating this change as validated.
- Existing MCP security boundaries remain: deployment-owned static tenant/project allowlist, read-only-only tools, remote schema revalidation and no write-capable dispatch.

### Parallel work and release boundaries

- Issue #86 remains open: TypeScript indexing is still an offline foundation; persistent incremental storage, multilingual parsing, deletion propagation, tenant-scoped storage and evaluated retrieval remain incomplete.
- Issue #87 remains open: multi-file Companion application still needs exhaustive fault injection, cross-platform path/reparse protections, durable receipts and restart acceptance.
- Issue #195 remains open: dependency-gate retry/unknown-commit semantics, broader competing-worker tests, cancellation and project-deletion-drain integration remain outstanding.
- PR #376 remains a durable approval-store foundation only; the live NEXUS tool loop still lacks complete authenticated approval issuance, encrypted continuation, durable dispatch intent, restart recovery and independently verified side-effect evidence.
- NEXUS write-capable tools remain disabled. Production MongoDB, credentials, deployments and traffic were not changed.

- The 30-module catalogue remains 4 built foundations, 24 partial and 2 planned. A green feature-branch workflow does not move a module to production-ready status.

## Latest connected verification — 2026-12-23 (follow-up)

### PR #370 MCP tenant/project scope and canonical argument validation

- Exact head `2fff2ea084475fefe72eb71362e295b719baf453` now has successful exact-head workflows: API CI `51314075095`, API Container Build `51314075136`, Security Scanning `51314075112`.
- The latest commits add strict UTF-8 canonical JSON argument encoding (`allow_nan=False`) and regression tests rejecting NaN, positive/negative infinity and unsupported values before any remote MCP request.
- PR #370 is open/draft/unmerged and stacked on PR #360. GitHub now reports mergeable=true. Its static operator-owned scope allowlist is not a dynamic tenant grant-management system; write-capable MCP tools remain disabled.

### PR #371 desktop validation retry

- Exact head `c9b40cecfbb34ccbe0676eb6035cbc7655a11036`: API CI `51313400114` passed and Security Scanning `51313400139` passed.
- Desktop Release `51313400029`: Windows and Linux packaging passed; macOS job `158518101876` was cancelled. The cancelled macOS job was explicitly re-run; the rerun result was accepted by GitHub, but no completion result is claimed yet.
- PR #371 remains open/unmerged. Do not call the full desktop matrix green until the macOS rerun completes successfully.

### PR #367 tracker state

- Latest tracker head `e7e4e23e36fc9ef72335330276c345c9af6aa7ae` has Security Scanning `51314129451` passed.
- GitHub reports PR #367 mergeable=true at this latest inspection. It remains open/draft/unmerged and is documentation/research tracking, not product implementation.

### Safety boundary unchanged

- PR #378's checkpoint hardening remains validated by API CI `51312285636`, API Container Build `51312285641` and Security Scanning `51312285556`.
- PR #376 remains a durable approval-store foundation, not a live approval-to-dispatch lifecycle.
- NEXUS write-capable tools remain disabled; production database, secrets, deployment and traffic were not changed.

## Live repository refresh — 2026-12-24 UTC

This appendix records a fresh read-only GitHub refresh. It supersedes older status claims in this tracker where the same PR/head is explicitly listed below. All listed PRs remain open and unmerged at the time of this check.

### Exact-head workflow evidence

| PR | Exact head | Latest returned checks | Result |
|---|---|---|---|
| #379 — recursive governed tool schemas, conversation binding and scoped MCP read grants | `36f819972fc579c373e14e6591527bd16ce48513` | API CI, API Container Build, Security Scanning | All 3 succeeded |
| #380 — Companion lease timeout/root-key validation and process-crash release | `48402d409a97efe97b3d433b74c8494e16c5b709` | API CI, API Container Build, Security Scanning | All 3 succeeded |
| #370 — organization/project-scoped read-only MCP grants | `2fff2ea084475fefe72eb71362e295b719baf453` | API CI, API Container Build, Security Scanning | All 3 succeeded |
| #378 — reject non-finite durable checkpoint values | `16c487dc8546354956a161d332ebeb63da744a40` | API CI, API Container Build, Security Scanning | All 3 succeeded |
| #376 — durable approval store with conversation binding | `a538bcd15777e9b46b70c8c37c67f0b776df4a29` | API CI, API Container Build, Security Scanning | All 3 succeeded |
| #377 — stale/mismatched execution dispatch binding tests | `c5679eb7dcf6cb0f3937cdaa5b5b8987db839324` | API CI, API Container Build, Security Scanning | All 3 succeeded |
| #381 — standalone ODEI smoke route independent of hosting root | `3b29d193dcc4ffda155d1a915ca644b0761ea81e` | API CI, Security Scanning, Desktop Release | All 3 succeeded |
| #200 — project deletion/dependency dispatch lifecycle | `02bf8b5bd6976a9a8ba9f885ea813b4a64462a13` | API CI, API Container Build, Security Scanning, Desktop Release | All 4 succeeded |
| #354 — TypeScript compiler-backed repository indexer | `33eb723499d1e0cc3c4785220393e67a478a08e5` | API CI, Security Scanning | Both succeeded |
| #371 — ecosystem catalogue/research documentation | `591a5671b570616bc452dd98c6fcba27dba391ac` | API CI, Security Scanning, Desktop Release | API CI and Security succeeded; Desktop Release concluded failure because the macOS packaging job was cancelled. Windows and Linux packaging jobs succeeded; release publishing was skipped. No cause for the macOS cancellation is inferred. |

A successful feature-branch check is not a merge, a protected-main check, or production acceptance. Recheck the exact current head and merge-ref checks immediately before review/merge.

### Refreshed open issue ledger

The current open issue search returned these 13 issues:

- #195 — workflow dependency gates must block dependent execution-run dispatch.
- #87 — durable multi-file Companion transactions and crash recovery.
- #86 — project-scoped repository indexing and code intelligence.
- #269 — Actions runs pending with zero jobs; investigate runner/scheduling policy without weakening checks.
- #88 — governed NEXUS tool loop and automated verification/repair.
- #175 — DOMPurify dependency remediation from Monaco.
- #84 — production API/ODID/Vercel deployment provisioning.
- #265 — production MongoDB readiness, network restriction, least privilege and restore verification.
- #64 — authenticated browser E2E, accessibility and responsive visual regression.
- #90 — isolated browser automation, MCP lifecycle and event-driven agents.
- #89 — parallel agents, worktrees, durable jobs and resumable sessions.
- #170 — project deletion, Companion lease and GridFS recovery acceptance.
- #63 — protected-main review and required-check acceptance.

### Security and release boundary reaffirmed

- PR #376 is a durable approval-store persistence foundation; it does not by itself connect trusted approval issuance and atomic consumption to the live model-tool dispatch loop.
- PR #379's passing checks validate its scoped schema/conversation/MCP changes; they do not prove complete approval-to-side-effect authorization or production MCP egress hardening.
- PR #380's passing checks validate the lease/root-key slice; they do not complete multi-file transaction fault injection or Windows/POSIX acceptance.
- The live inspection route on the currently fetched default branch still constructs a governed registry without a durable approval consumer. Its attached-excerpt and MCP inspection tools are explicitly registered as non-approval-required review/read capabilities. Do not reinterpret that as authorization for writes.
- The approval-to-execution bridge, encrypted continuation/recovery, exact run/tool/argument binding, worker-side dispatch gate and terminal evidence remain release-blocking.
- Production remains NO-GO pending verified ODID, MongoDB/network/backup/restore, secret rotation, isolated workers, authenticated E2E, independent review and rollback evidence.



## Additional parallel workstream refresh — 2026-12-24

The following exact-head branch checks were re-queried after the previous tracker update. These PRs are still open/draft/unmerged. Results are branch validation only.

| PR | Head SHA | Scope | Returned workflow evidence |
|---|---|---|---|
| #375 | `2c19185fa7b6cbdc39f4576c126ebd6f32e2720d` | NEXUS approval-consumer retry safety | API CI, API Container Build, Security Scanning all succeeded |
| #369 | `408976e2f6582fb3258010327cfecd55f38a3b6a` | Retry-safe approval consumption | API CI, API Container Build, Security Scanning all succeeded |
| #314 | `7f2f58982d7573b4b7066c4375ac5abaa028234f` | Global Google Fonts typography foundation | API CI and Security Scanning succeeded |
| #315 | `f48f8f16d3f472ec5aad371abb4bf7be2ac46b03` | Technical-surface typography token coverage | API CI and Security Scanning succeeded |
| #264 | `8746ef07681ad2f4a03798fdb97b2cc60a21837b` | MAC deployment-readiness control plane | API CI, API Container Build, Security Scanning and Desktop Release succeeded |
| #191 | `025111955599859332b03839b3cbdb71fbdc16d3` | MAD rollback telemetry/workspace watcher | API CI, API Container Build, Security Scanning and Desktop Release succeeded |
| #277 | `6b5fb1d10a76bb1fd1494d0339d39b27d7ef814c` | Quarantined image verification and clean retrieval | API CI, API Container Build and Security Scanning succeeded |
| #255 | `048897d34cbb90a48e30e8b6023354972feae3c3` | Responsive ODEI Studio/NEXUS web layout | API CI, Security Scanning and Desktop Release succeeded |
| #252 | `be1fa32f08264034567a78bdba357af2f10cf55e` | Isolated model-training worker reconciliation | Training Worker CI and Security Scanning succeeded |
| #364 | `1afa28edbbfe4ef9f5e572bf1a72d13ce73b9b98` | Approval expiry/identifier validation | API CI and API Container Build succeeded; Security Scanning failed |

### What these branches do and do not establish

- #375 and #369 improve retry behavior around the registry's durable approval-consumer callback. The durable callback remains an architectural seam; the live route still needs trusted approval issuance, durable binding, async-safe dispatch and restart-safe side-effect reconciliation.
- #314/#315 establish a global typography foundation and technical token coverage on their branches. Full cross-module rendering and accessibility verification remains necessary.
- #264/#191 are control-plane and telemetry foundations; provider-backed production deployment, operational alerts, rollback drills and operator acceptance remain incomplete.
- #277 establishes image quarantine/verification/retrieval increments; it does not complete all upload, safe-decode, malware-scan, model-dispatch and multimodal UX requirements.
- #255's passing responsive-layout checks do not substitute for authenticated end-to-end accessibility and visual-regression acceptance.
- #252 validates an isolated training-worker slice; it does not establish a complete production model-training, evaluation and signed-artifact lifecycle.
- #364 must not be described as fully green because its exact-head Security Scanning workflow failed. Diagnose and resolve that failure before considering it for integration.

### Multi-agent status clarification

Issue #89 documents a substantial NEXUS specialist-agent implementation integrated on a feature branch, including governed researcher/reviewer, planner, implementer and test-engineer capabilities, consent, durable child identities, lease/checkpoint/recovery primitives and an isolated execution-worker bridge. This is significant partial implementation, but it is not protected-main integration or a production service. Independent per-child worktrees, conflict resolution, full parent/child aggregation and end-to-end human-approved handoff remain outstanding.

### CI scheduler issue

Issue #269 remains an infrastructure investigation. Historical runs show pending workflow runs with zero jobs. Do not change branch protection, disable required checks, or treat missing jobs as successful. Repository/organization Actions settings and GitHub service-side runner/policy telemetry require administrator/support visibility not provided by this integration.



## Global research refresh — 2026-12-24

This research update translates current benchmark and security guidance into ODEI engineering requirements. Benchmarks are evaluation references, not ODEI performance claims.

### Long-horizon repository engineering

- **RoadmapBench (2026):** 115 repository-upgrade tasks across 17 repositories and five languages; the paper reports the strongest evaluated model resolving 39.1% of tasks. Implication: evaluate roadmap execution across multiple files and modules, not only isolated issue fixes.
- **Multi-step SWE (2026):** 69 task chains with 5–15 dependent steps; the strongest evaluated model solves 18.5%. Implication: preserve task state, design decisions, dependencies, tests and recovery across successive requests.
- **LoLBench (2026):** 100 proposal-to-implementation tasks over 29 large systems; the best reported agent resolves 14%. Providing file trees and API specifications improved results in the study. Implication: prioritize repository localization, architecture maps, API contracts and provenance before increasing autonomy.
- **E2E-SWE (2026):** 186 whole-repository generation tasks across 11 languages; reported pass@1 varies substantially across evaluated models. Implication: use installable-project and hidden-test evaluation to measure end-to-end correctness, and keep model capability claims evidence-based.
- **NL2Repo-Bench (ICML/PMLR 2026):** long-horizon repository generation from requirements and an empty workspace; the paper reports that even strong agents frequently fail to produce fully correct repositories. Implication: require installability, complete test suites and dependency coherence rather than counting generated files.

### Security and agent governance

- **OWASP AI Agent Security Cheat Sheet:** least privilege per tool, user/admin-controlled policy, explicit high-impact approvals, exact-action binding, replay resistance, fail-closed authorization/audit, bounded loops and adversarial testing.
- **OWASP MCP Security Cheat Sheet:** do not trust server tool annotations or descriptions as authorization; validate every protected request, pin tool definitions, enforce OAuth audience/Origin controls, isolate servers, apply quotas and treat all tool outputs as untrusted.
- **OWASP DevSecOps AI Agent and MCP guidance:** separate agent identity from personal developer credentials; use short-lived scoped credentials; isolate execution; restrict egress; validate every action outside the model; review skills and instruction files as supply-chain inputs.

### Architecture decisions reinforced for ODEI

1. Keep planning and model reasoning separate from policy enforcement and side-effect execution.
2. Bind approval to actor, organization, project, conversation, task/run, tool, canonical arguments, policy version and expiry; consume it atomically at the actual dispatch boundary.
3. Treat ambiguous side-effect outcomes as reconciliation-required, not automatically retryable.
4. Keep external data, repository instructions, issue text, MCP metadata and tool results untrusted.
5. Use isolated workers with deployment-owned command profiles and egress restrictions; never give the public API or browser process arbitrary shell authority.
6. Pin immutable repository snapshots and tool schemas; verify provenance and freshness at retrieval and execution time.
7. Score agents on task correctness, fail-to-pass/pass-to-pass regression, dependency adherence, security, recovery, cost, latency and human review burden.
8. Keep a human approval boundary for merge, deploy, destructive operations, data disclosure, credential changes and production actions.

### Research references

- RoadmapBench: https://arxiv.org/abs/2605.15846
- Multi-step SWE: https://arxiv.org/abs/2611.07166
- LoLBench: https://arxiv.org/abs/2609.37143
- E2E-SWE: https://arxiv.org/abs/2609.38335
- NL2Repo-Bench: https://proceedings.mlr.press/v306/ding26j.html
- OWASP AI Agent Security: https://cheatsheets.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- OWASP MCP Security: https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html
- OWASP DevSecOps AI Agent and MCP: https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/



### PR #364 Security Scanning failure diagnosis — 2026-12-24

The exact-head Security Scanning workflow 51034277780 was inspected at job/log level:
- Python dependency audit passed.
- CodeQL Python/TypeScript passed.
- Secret scanning passed.
- Web dependency audit failed because the tested merge ref resolved DOMPurify <=3.4.18 through Monaco and reported GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j.
- Desktop dependency audit failed because the tested dependency tree still included vulnerable plist and semver versions through Electron packaging dependencies (including @electron/osx-sign, app-builder-lib and related packages).

This is consistent with PR #364 targeting main, which still has the old dependency graph. PR #365 carries the corresponding DOMPurify and desktop dependency overrides, but remains open/unmerged. Do not suppress audits or call #364 green. Rebase/stack it on the reviewed dependency-remediation line only after checking for conflicts and verifying the new merge-ref workflow.


## Companion journal hardening implementation — 2026-12-24

A source-code and regression-test update was committed to the existing PR #380 branch `fix/companion-lease-timeout-mainline-20261223`:

- `apps/api/odei_api/services/workspace_transaction_journal.py`: `finish()` now validates transaction identifiers before SQL use, validates terminal state types without leaking an unhashable-value `TypeError`, requires receipts to be JSON objects, and rejects NaN/Infinity or other non-JSON values using strict JSON serialization. Invalid terminal metadata fails before the pending record is mutated.
- `apps/api/tests/test_workspace_transaction_journal.py`: added regression coverage for malformed transaction identifiers, non-object receipts, nested non-finite values, unsupported Python objects and invalid terminal-state types. Tests assert the pending transaction remains recoverable after rejection.

Commits:
- Journal implementation: `28a12ca74e2cde1e7eb574105b8e52be03cb84f8`
- Regression tests: `c77fa87febd6d18d781bdd3aaac7e220faa456c0`

PR #380 now points to `c77fa87febd6d18d781bdd3aaac7e220faa456c0`. The PR remains open/draft/unmerged. No workflow run was returned for this new head at the time of this update; do not claim the tests passed until CI reports the result. This is a bounded Companion journal hardening increment, not completion of the full multi-file transaction/recovery acceptance issue.


## PR #380 CI feedback and correction — 2026-12-24

The first CI run for the Companion journal hardening change exposed Ruff TRY004 on the receipt-type validation branch. The implementation was corrected to raise `TypeError` for a non-dict receipt, and the regression test now expects `TypeError` for wrong receipt types while retaining `ValueError` for malformed/non-finite JSON values.

Correction commits:
- `f5d7b5913fc9b75e75072216daf759c8e524f47e` — use TypeError for invalid receipt type.
- `d51dd1a963251bc5e9def8137c83adc5056cd188` — align regression test with the type contract.

The latest PR #380 head is `d51dd1a963251bc5e9def8137c83adc5056cd188`. The earlier run at `c77fa87febd6d18d781bdd3aaac7e220faa456c0` had successful API Container Build and MongoDB integration, but Ruff failed in all four Python test matrix jobs on the same TRY004 finding; CodeQL was still running at the time inspected. No workflow run was returned for the corrected head at the time of this note. Verification is therefore pending, not green.


## PR #380 corrected-head verification — 2026-12-24

The corrected Companion journal receipt-type validation and regression expectation were pushed to PR #380. Latest head: `d51dd1a963251bc5e9def8137c83adc5056cd188`.

Exact-head GitHub Actions evidence:
- API CI: success. Jobs successful: MongoDB integration, web, Windows Python 3.10 and 3.12, Ubuntu Python 3.10 and 3.12, desktop security, production smoke script.
- API Container Build: success (`build-and-smoke`).
- Security Scanning: success. Desktop dependency audit, CodeQL Python/TypeScript, web dependency audit, secret scanning and Python dependency audit all succeeded.

This resolves the earlier Ruff TRY004 failure at the prior head. It verifies the corrected PR #380 commit against the listed workflows; it does not establish PR merge, complete Companion multi-file transaction acceptance, or production deployment. PR #380 remains open and draft.


## Global research and module catalogue refresh — 2026-12-24

The ODEI research catalogue PR #371 was extended with current benchmark findings from RoadmapBench (115 multi-file version-upgrade tasks; 39.1% best reported resolution), Multi-step SWE (69 dependent 5–15-step chains; 18.5% strongest reported solve rate), and LoLBench (100 proposal-to-implementation tasks; file-tree/API-spec context improved resolved rates by 16–22 percentage points in the study). OWASP AI Agent and MCP Security guidance was also added for least agency, host-side execution-time authorization, tool/schema integrity, OAuth audience/Origin validation, centralized audit and redirect/egress controls.

PR #371 documentation commits:
- `52b6a7a4b966652f25091554e6ec61775c54e298` — extend global research report.
- `370c2d75b63a46a2a4510a0b8143a5445c1d22ab` — record exact-head PR #380 CI evidence in implementation status.

PR #371 remains open/draft/unmerged. Its earlier exact-head Desktop Release workflow failed while API CI and Security Scanning succeeded; the latest documentation commits require fresh workflow evidence. The prior Desktop Release result must not be represented as passing.


## Exact-head refresh — 2026-12-24 (03:12 PT)

This appendix supersedes older workflow statements above only for the exact heads listed here. Pull requests remain open/draft/unmerged; successful feature-branch checks are not protected-main integration or production acceptance.

| PR | Exact head | Returned workflows | Result |
|---|---|---|---|
| #371 — module catalogue/global research | `370c2d75b63a46a2a4510a0b8143a5445c1d22ab` | API CI, Security Scanning, Desktop Release | All 3 completed successfully |
| #380 — Companion lease/journal hardening | `8626cde9b53334691ae6fa377b7444352c72c2d8` | API CI, Security Scanning, API Container Build | All 3 completed successfully |
| #379 — recursive governed tool schemas and scoped MCP | `36f819972fc579c373e14e6591527bd16ce48513` | API CI, Security Scanning, API Container Build | All 3 completed successfully |
| #376 — durable approval store | `a538bcd15777e9b46b70c8c37c67f0b776df4a29` | API CI, Security Scanning, API Container Build | All 3 completed successfully |
| #377 — dispatch binding regression tests | `c5679eb7dcf6cb0f3937cdaa5b5b8987db839324` | API CI, Security Scanning, API Container Build | All 3 completed successfully |
| #367 — remediation tracker | `40c128dac572d655266980a9d04e2d9425e3f098` | Security Scanning | Success; no API CI or container run was returned for this head |

### Current open acceptance ledger

The latest repository search returned 13 open issues:

- #195 — dependency-gated execution-run dispatch.
- #87 — durable multi-file Companion transactions and crash recovery.
- #86 — project-scoped repository indexing and code intelligence.
- #269 — Actions runs pending with zero jobs; investigate scheduler/runner policy without weakening required checks.
- #88 — governed NEXUS tool loop and automated verification/repair.
- #175 — DOMPurify dependency remediation from Monaco.
- #84 — production API/ODID/Vercel provisioning.
- #265 — MongoDB production readiness, network restriction, least privilege and restore verification.
- #64 — authenticated browser E2E, accessibility and responsive visual regression.
- #90 — isolated browser automation, MCP lifecycle and event-driven agents.
- #89 — parallel agents, worktrees, durable jobs and resumable sessions.
- #170 — project deletion, Companion lease and GridFS recovery acceptance.
- #63 — protected-main review and required-check acceptance.

### Interpretation and gates

- PR #371's fresh exact-head API CI, security and desktop release checks now all succeed. This closes the earlier cancelled macOS packaging result for the *newly queried head*; it does not establish merge or production release.
- PR #380's latest exact-head API CI, security and container workflows all succeed. Its scope is lease timeout/root-key validation, process-termination release and journal validation; issue #87 remains open for exhaustive crash/fault, idempotency, Windows/POSIX and authenticated approval acceptance.
- PR #379's checks validate recursive schema and scoped read-only MCP increments; dynamic grant lifecycle, remote server identity/schema pinning, egress/redirect defenses and full approval-to-side-effect authorization remain incomplete.
- PR #376 and #377 validate durable approval persistence and dispatch-binding test slices. They do not connect trusted approval issuance and atomic consumption to the actual live model-tool dispatch boundary with encrypted continuation and restart-safe side-effect reconciliation.
- PR #367's returned evidence is Security Scanning success only. Do not label its full workflow matrix green without API CI/container evidence.
- Keep all NEXUS write-capable tools disabled until the live dispatch authorization, durable continuation/recovery, worker fencing, terminal evidence and independent verification gates pass.
- Keep production NO-GO pending canonical MongoDB confirmation, restricted network access, backup/restore proof, secret rotation, ODID staging acceptance, isolated workers, authenticated E2E and rollback evidence.
