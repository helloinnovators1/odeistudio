# Canonical ODEI Studio Module Catalog

> **Current research-branch inventory (2026-12-25):** The 30 logical modules now classify as 4 built foundations, 26 partial/in progress and 0 wholly unstarted. M29 moved from planned to partial because a read-only CLI prototype now exists on Draft PR #403; the Agents Window and cloud/background-agent runtime remain unimplemented. This is a branch-local work-in-progress classification, not a claim that PR #403 is merged or production accepted. Protected main's current row-level recount is 4 built foundations, 24 partial and 2 planned until its evidence is reconciled and accepted. The live audit is in [Global Ecosystem Audit](https://github.com/helloinnovators1/odeistudio/blob/docs/global-ecosystem-audit-on-remediated-base-20261221/docs/ODEI_GLOBAL_ECOSYSTEM_AUDIT_2026-12-21.md).


**Row-level recount:** 2026-12-25 (30 module rows; 4 built foundations, 26 partial, 0 planned)  
**Audit-start baseline:** repository `main` at `41aeefeb6b3b27a197464e824da366f0e2e6a74c`; current implementation status is reconciled to the 2026-11-29 main snapshot.  
**Counting rule:** Modules are logical product/workstream units, not every package, route, file or upstream specification. “Built” means a capability has a merged implementation and baseline tests; “Partial” means foundation exists but the complete acceptance contract is unfinished; “Planned” means no complete implementation exists. CI is evidence for a commit, not production acceptance.

## Executive counts

| Status | Modules | Share |
|---|---:|---:|
| Built foundation | 4 | 13.3% |
| Partial / in progress | 26 | 86.7% |
| Planned / not built | 0 | 0% |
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
| M10 | Task planning, approval and execution lifecycle | Partial | PR #296 adds durable encrypted continuation, worker fencing and authenticated Stop/Resume on an unmerged branch. PR #357 adds a real-MongoDB concurrent approval-consumption race test on a separate unmerged branch; exact-head API CI passed 8/8, Security Scanning and API Container Build passed. This validates the tested one-use race, not full model-tool-loop integration or restart recovery. Live write-tool approval/atomic consumption integration, independent result verification, heartbeat/sweeper and crash/multi-worker security acceptance remain open. Keep write-capable tools disabled. |
| M11 | Patch proposal creation and review | Partial | Persisted bounded proposals; complete multi-file transactional application |
| M12 | Companion-approved local patch apply | Partial | Signed challenge-bound single-file apply; PRs #346/#350 add scoped journal/lease recovery hardening on unmerged branches. PR #346 exact-head API CI, API Container Build and Security Scanning succeeded; PR #350 exact-head API CI, API Container Build and Security Scanning succeeded. Complete multi-file transaction, before-image rollback, crash recovery and Windows/POSIX acceptance remain open. |
| M13 | Repository indexing, intelligence and retrieval | Partial | Mainline path/index hardening and marker-safe deletion foundations are merged. PR #354 consolidates the TypeScript compiler indexer and guarded file reads/hard-link regression coverage on the dependency-remediation base; exact-head API CI passed 8/8 and Security Scanning passed 5/5. It remains draft/unmerged. Persistent incremental storage, multilingual coverage, deletion propagation, tenant isolation and measured semantic retrieval remain open. |
| M14 | Durable execution runs, events and history | Partial | Persisted runs, leases, cancellation/history foundations; failure/race/recovery acceptance |
| M15 | Isolated OCI execution sandbox | Partial | OCI restrictions and bounded execution; dedicated hardened runtime and hostile-code acceptance |
| M16 | Execution worker lifecycle and fleet operations | Partial | Worker/lease foundations; deployed fleet, monitoring, scale, crash/recovery drills |
| M17 | Parallel agents and worktree orchestration | Partial | Issue #89 records specialist role ceilings, durable owner consent/child identity/leases/checkpoints/revocation, governed read-only workers, planner and review-only implementer, approved test-engineer binding, isolated worker bridge and bounded secret-redacted reviewer evidence integrated in `feat/nexus-real-local-demo-runtime` (PRs #223–#241). Not protected-main/live-service acceptance. Independent child worktrees, concurrent workspace isolation, conflict resolution, parent/child aggregation, production worker hosting and live end-to-end acceptance remain open. |
| M18 | MAC server-enforced platform RBAC | Partial | Server-owned issuer/subject assignments; operator provisioning, full policy tests and review |
| M19 | MAC environment revisions and approvals | Partial | Draft/revision/two-person approval/promote/rollback draft; external vault/provider acceptance |
| M20 | MAC deployment ledger and worker | Partial | Deployment attempt/worker foundation; real provider reconciliation, rollback and worker operations |
| M21 | MAD telemetry, incidents and alerting | Partial | Metrics/incident APIs and dashboard foundations; real telemetry, delivery, SLOs and on-call acceptance |
| M22 | MCP gateway and tool governance | Partial | PR #360 adds operator-owned read-only tool grants and strict config/catalogue checks; PR #370 (draft, unmerged, stacked on #360) adds exact organization/project scope pairs, authenticated request binding and dispatch-time scope recheck. Static deployment-owned scope only; dynamic grant lifecycle, tenant-admin provisioning/revocation and complete governed write-tool loop remain unimplemented. |
| M23 | GitHub App and repository integration | Partial | GitHub App client foundations; production app installation, scopes, webhook and action acceptance |
| M24 | Electron desktop host and privileged bridge | Partial | Desktop host/bridge exists; PR #328 contains the consolidated node-gyp tar-v8 compatibility and DOMPurify 3.5.1 remediation; exact-head API CI, Security Scanning and macOS/Linux/Windows packaging passed. It remains draft/unmerged; signing, installer distribution and OS acceptance |
| M25 | MAC synthetic demo-data controls | Partial / in implementation | PR #136 merged lifecycle API/console; PR #137 merged bounded read-only fixture preview. Product-wide demo filtering/labels and autonomous cross-module test journeys remain |
| M26 | CI, unit/integration/browser automation and supply-chain checks | Partial | CI and security workflows exist; full coverage, deterministic acceptance, branch protection and platform matrix |
| M27 | Authenticated browser QA, accessibility and visual regression | Partial | Playwright shell coverage and the TypeScript indexer branch's browser E2E checks exist; authenticated end-to-end conversation/task/patch/Companion/MAC/MAD journeys, keyboard/screen-reader/axe checks and deterministic visual baselines remain. |
| M28 | Complete autonomous agent loop: tools, verify, repair, review | Partial | Merged specialist execution bridge (#237, #238), reviewer evidence (#240) and governed Anthropic tool calling (#241) advance the agent runtime. Full authenticated plan-to-owner-acceptance lifecycle, durable approval dispatch, Companion apply, independent verification, bounded repair and crash recovery remain incomplete. |
| M29 | Agents Window, CLI, cloud/background agent experiences | Partial | Draft PR #403 adds authenticated read-only task discovery/detail/events and execution-history/profile/run/event CLI commands; it also adds a project-authorized owner-scoped task-history API, stable MongoDB pagination and audit tests. Agents Window, durable session steering/queue/stop/resume, child/background agent discovery and signed cross-platform distribution remain unimplemented; live ODID/API acceptance pending. |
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


## Exact-head evidence refresh — 2026-12-21 (feature branches, not mainline)

- PR #328 head `598b6cab60b1ffcee15bf37557679bff9eb6337a`: API CI, Security Scanning and Desktop Release completed successfully. The desktop workflow packaged macOS, Linux and Windows. PR remains draft/open/unmerged; mainline remediation still requires review, merge and a fresh mainline scan.
- PR #354 head `e0019abb1b19b03afa757f4032287ca6dd6aaedf`: API CI and Security Scanning both completed successfully (8/8 and 5/5 jobs). It remains draft/open/unmerged and does not complete issue #86.
- PR #346 exact current head: API CI, API Container Build and Security Scanning succeeded. PR #350 exact current head: API CI, API Container Build and Security Scanning succeeded. Both remain draft/open/unmerged and do not complete issue #87.
- PR #296 remains an unmerged NEXUS continuation implementation. Issue #88 remains open; no live write-capable tool is authorized.
- The module totals remain 4 built foundations, 25 partial and 1 planned. Passing feature-branch checks do not change these module classifications or establish production readiness.


### NEXUS concurrency regression evidence — 2026-12-21

PR [#357](https://github.com/helloinnovators1/odeistudio/pull/357) adds a real-MongoDB race test for two consumers of the same approved tool intent, asserting exactly one winner and exact persisted authorization bindings. Its exact-head API CI, Security Scanning and API Container Build all passed (runs [50873652751](https://github.com/helloinnovators1/odeistudio/actions/runs/50873652751), [50873652753](https://github.com/helloinnovators1/odeistudio/actions/runs/50873652753), [50873652752](https://github.com/helloinnovators1/odeistudio/actions/runs/50873652752)). The PR is test-only and unmerged; it does not complete M10/issue #88 or enable write-capable tools. The real-MongoDB test must execute with its configured replica-set URI; a skipped integration test is not acceptance.

## Fresh connected source and exact-head audit — 2026-12-21 (session refresh)

### NEXUS live dispatch boundary

Inspection of PR #296 head `09c121241db3e25346882294032bdff601989900` confirms that the bounded `run_nexus_agent` path still calls `governed_registry.execute(name, arguments)` without a trusted `ToolApproval`. The authenticated `/nexus/chat/inspect` route constructs its registry without an `approval_consumer` and registers attached-excerpt/MCP inspection tools with `approval_required=False`. The registry can validate and consume a typed approval when configured, and the Mongo lifecycle store has asynchronous approval issuance/approval/one-use consumption, but these pieces are not wired into this live model-tool dispatch path. The inspect route remains read-only; do not enable write tools by changing tool registration alone.

Issue #88 also records a separate feature-stack test-engineer/worker integration (#237–#241). That progress must not be collapsed into a claim that the entire authenticated plan → approval → proposal → companion apply → fresh snapshot → test → repair → human acceptance journey is complete. Its stated acceptance and fault-injection gates remain open.

### Exact-head workflow refresh

- PR #296 head `09c121241db3e25346882294032bdff601989900`: API CI, Security Scanning and API Container Build completed successfully. This is continuation/stop-fencing validation, not governed write-dispatch acceptance.
- PR #328 head `598b6cab60b1ffcee15bf37557679bff9eb6337a`: API CI, Security Scanning and Desktop Release completed successfully; macOS/Linux/Windows packaging jobs passed. PR remains draft/open/unmerged.
- PR #346 head `ced158f26f2258ff48f31cce17a7b3e8ddcbfe5e` and PR #350 head `b05a7b772b2ae8fe85d46fb9a3a06cf72635ec0b`: API CI, API Container Build and Security Scanning completed successfully for both. Both remain draft/open/unmerged; focused Companion recovery/lease hardening does not complete all multi-file transaction acceptance.
- PR #354 head `e0019abb1b19b03afa757f4032287ca6dd6aaedf`: API CI and Security Scanning passed; the hardened TypeScript indexer remains draft/open/unmerged and still lacks persistent incremental indexing, deletion propagation, tenant isolation and evaluated semantic retrieval.
- PR #357 head `b019815c6495b42b925c849788845765072c9fae`: API CI, Security Scanning and API Container Build completed successfully. It adds concurrent MongoDB one-use approval-consumption coverage; it does not wire approvals into the model-tool loop.
- PR #351 head `1c80a6bdb17589c934a00b3e50752bd418e8ed46` and PR #353 head `1e92d72a6db840af25b1ddcb8d754882420eb84a`: Security Scanning completed successfully for these documentation commits. The new #351 research commit created during this session is newer and must have its own exact-head checks before any green claim.
- PR #355 head `023159d12a8d547b7ffe4992b298504a47ab8e7c`: Security Scanning failed in Web dependency audit. `npm audit --audit-level=high` reports DOMPurify `<=3.4.18` pulled by the inherited Monaco Editor dependency, including GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j. PR #328 contains a remediation branch but is not merged; do not call #355 security-green until the base/dependency state is remediated and exact-head scanning passes.

All listed PRs remain draft/open/unmerged at the time of this audit. Passing feature-branch workflows do not constitute protected-main merge or production acceptance. The catalog remains 4 built foundations, 25 partial and 1 planned.


### NEXUS live-dispatch source recheck — 2026-12-21

A subsequent direct source inspection was performed against PR #296's latest declared source head, `fdc425faecd3da9c27bcae277cb06274b45e326d`, rather than relying only on the earlier `09c121...` snapshot.

- `apps/api/odei_api/services/nexus_inspection.py` still constructs `GovernedToolRegistry` with an audit sink but without `approval_consumer`.
- Attached-excerpt and configured MCP inspection tools are registered with `approval_required=False`; the registered capability is `workspace.read`.
- The live `run_nexus_agent` dispatcher calls `governed_registry.execute(name, arguments)` without supplying a `ToolApproval`.
- `governed_tool_registry.py` supports a typed approval and consumer interface, and `nexus_agent_lifecycle.py` implements asynchronous issuance/decision/atomic one-use consumption primitives. These are not yet connected to this synchronous model-tool dispatch path.
- The inspected route remains bounded/read-only. This is a deliberate safety boundary, not permission to register write-capable tools with `approval_required=False`.

Therefore M10/M28 remain partial. The next implementation slice must introduce a trusted async approval bridge and durable intent/result reconciliation at the actual dispatch boundary, with principal/tenant/project/conversation/run/tool/argument binding. It must not expose an approval consumer to model-controlled arguments, and it must not enable write-capable tools until process-kill, duplicate-dispatch, replay, competing-worker, audit-failure and independent-result-verification tests pass.

PR #357 remains a valuable test-only concurrency slice: its latest declared head `b019815c6495b42b925c849788845765072c9fae` has API CI, Security Scanning and API Container Build passing. This proves the database one-use race test on that PR head, not live dispatcher integration.

This update supersedes the earlier source-head reference for the direct-dispatch finding. It does not change module counts or claim runtime completion.


## Current exact-head status refresh — 2026-12-22

This refresh supplements the 2026-12-21 row-level inventory. It does not change the 4 built-foundation / 25 partial / 1 planned counts because the new work remains on open, unmerged branches.

| PR | Latest inspected head | Evidence / status |
|---|---|---|
| #351 global research | `027b459b0f4e590d1278d53b19847bb12119416b` | Research audit updated with OWASP 2026 agentic security, configuration integrity and MCP least-agency controls. Documentation-only commit; no workflow run returned. Open/unmerged. |
| #353 module status | `4bc5767f1b9a846990612e8eb96fc231fa107978` | DOMPurify 3.5.1 web override and matching lockfile carried into this branch after its prior web dependency audit failed. New API CI run 51026279113 and Security Scanning run 51026279067 were pending. Open/unmerged. |
| #354 repository indexer | `e0019abb1b19b03afa757f4032287ca6dd6aaedf` | Recorded exact-head API CI and Security Scanning succeeded. Open/unmerged; incremental persistence, retrieval quality, tenant isolation and deletion propagation remain incomplete. |
| #359 approval validation | `9a8891f835be5c27bc90ac2cdb28623a6864a14d` | Exact-head API CI run 51018020756 and Security Scanning run 51018020487 succeeded. PR is open/unmerged and currently reported non-mergeable; resolve branch/base conflict before merge. This does not complete the live approval-consumer bridge. |
| #360 MCP grants | `b60594ba6bb7cc91b778529b9dfc835a02952ab7` | Requires operator-owned read-only tool grants, rejects duplicate JSON object keys and tests duplicate server/grant fields. API CI run 51026137113 pending; Security Scanning run 51026137188 had Web dependency audit pass while other jobs remained queued. Open/unmerged. |
| #328 desktop/dependency remediation | `e94d26eca83ed33647a7b45dd65a2bfa30792102` | Latest API CI run 51025360083 had Ubuntu 3.12, Windows 3.12, Mongo integration, desktop security and smoke jobs pass; Ubuntu 3.10/web queued and Windows 3.10 in progress at inspection. Security run 51025359960 still had jobs running/queued. Desktop packaging on this head was not yet fully complete. Open/unmerged. |
| #296 NEXUS worker fencing | `09c121241db3e25346882294032bdff601989900` | Earlier exact-head API CI and Security Scanning succeeded; this is continuation/stop-fencing evidence, not live governed write-dispatch acceptance. Open/unmerged. |
| #357 approval race test | `b019815c6495b42b925c849788845765072c9fae` | Recorded exact-head API CI and Security Scanning succeeded. Test branch remains open/unmerged; integration test execution must be confirmed against configured MongoDB replica set. |

### Newly verified MCP parser control

PR #360 additionally rejects duplicate JSON object keys with a strict `object_pairs_hook` during parsing, preventing ambiguous last-key-wins operator configuration. Regression tests cover duplicate server IDs and duplicate `read_only_tools` keys. The local grants remain deployment-scoped: tenant/project-specific grant administration, emergency revocation and full live dispatch governance are still required.

### Count and release rule

The canonical totals remain **4 built foundations, 25 partial and 1 planned**. No open PR, passing feature-branch check or documentation update is counted as a merged implementation. Production release remains **NO-GO** pending ODID/MongoDB acceptance, live NEXUS governed dispatch and recovery, worker isolation, provider integrations, browser/desktop acceptance, monitoring/backup/rollback and branch protection.


## Exact-head engineering refresh — 2026-12-22 (unmerged branches)

The module totals remain **4 built foundations, 25 partial and 1 planned**. The following evidence is newer than the prior table and does not change mainline status:

- **PR #360 — MCP local read-only capability grants**, head `ae609533a570efa55f34a00e47a3eec97c319e07`: API CI run [51032549706](https://github.com/helloinnovators1/odeistudio/actions/runs/51032549706), API Container Build [51032549783](https://github.com/helloinnovators1/odeistudio/actions/runs/51032549783), and Security Scanning [51032549674](https://github.com/helloinnovators1/odeistudio/actions/runs/51032549674) completed successfully. Desktop Release [51032549838](https://github.com/helloinnovators1/odeistudio/actions/runs/51032549838) was still running at inspection: Linux packaging passed, Windows native PTY rebuild was in progress, and macOS packaging was queued. Do not mark the workflow fully green until all platform jobs finish.
- **PR #363 — governed NEXUS numeric validation**, head `fa82e4e169d5178c74b3b960095a86e3abdfa6ff`: API CI [51030552938](https://github.com/helloinnovators1/odeistudio/actions/runs/51030552938), Desktop Release [51030552960](https://github.com/helloinnovators1/odeistudio/actions/runs/51030552960), API Container Build [51030552820](https://github.com/helloinnovators1/odeistudio/actions/runs/51030552820), and Security Scanning [51030553611](https://github.com/helloinnovators1/odeistudio/actions/runs/51030553611) completed successfully. The change rejects non-finite governed arguments/schema values and validates size constraints. It does not connect the durable approval consumer to the live NEXUS model-tool loop.
- PRs #360 and #363 remain open and unmerged. Their passing checks are exact-head branch evidence only. MCP grants in #360 are deployment-owned rather than tenant/project-scoped; that policy-management gap remains open.
- The live inspection route on main still constructs the governed registry without an approval consumer and registers only read/proposal inspection tools without approval. The full plan → approval → execution → independently verified result → recovery lifecycle remains incomplete. Keep write-capable tools disabled.

No production deployment, production configuration change, or production database operation is represented by this update.


### Desktop workflow follow-up — 2026-12-22 (poll after prior snapshot)

PR #360 exact-head Desktop Release run [51032549838](https://github.com/helloinnovators1/odeistudio/actions/runs/51032549838) has Linux and Windows packaging jobs completed successfully. The macOS packaging job remains queued. Therefore the three non-desktop checks are green, and two of the three platform packaging jobs are green; the complete desktop matrix is not yet green. PR #360 remains open/unmerged.

The module-status PR #353 head is `99e2b654f356e4695fab9d376dc7ad3500e90d83`; GitHub currently reports it mergeable, but it remains draft/open and requires review and required checks. The global audit PR #351 is also currently reported mergeable, draft/open. Neither status implies approval or merge.


## Exact-head status refresh — 2026-12-22 (continued session)

This addendum records the connected-repository refresh performed on 2026-12-22. It does not change the module counts: all listed implementation work remains on open, unmerged PRs, so the inventory remains 4 built foundations, 25 partial and 1 planned.

- PR #351 head `c57b7a8fddfd9f02558a3191942515f17d4de16f`: API CI run 51033752761 and Security Scanning run 51033752775 completed successfully. PR remains draft/open/unmerged.
- PR #353 head `1bea3d17c81df22c6b869c4753912e42f13056ae`: API CI run 51033507099 and Security Scanning run 51033507066 completed successfully. PR remains draft/open/unmerged.
- PR #360 head `ae609533a570efa55f34a00e47a3eec97c319e07`: API CI run 51032549706, API Container Build run 51032549783 and Security Scanning run 51032549674 completed successfully. Desktop Release run 51032549838 was still queued at this refresh; earlier Linux and Windows package jobs had succeeded, while macOS was not yet confirmed.
- PR #359 remains open/draft and GitHub reports it non-mergeable due to a branch conflict. Its approval metadata validation must not be described as integrated into the live NEXUS model-tool loop.
- PRs #361 and #362 remain open and non-draft; PR #363 remains open and non-draft. All three were reported mergeable at this refresh. Their prior exact-head security/container/API evidence must be tracked per commit; PR state alone is not a CI result.

The live NEXUS inspection route remains read-only and does not pass a trusted approval consumer to its model-tool dispatcher. Keep write-capable tools disabled until a principal/project/task/run/tool/argument-bound approval intent is atomically consumed and durable restart/replay/competing-worker/audit-failure/result-verification tests pass. No production deployment or production database change is implied by this documentation refresh.


### Exact-head follow-up — 2026-12-22 (dependency audit and packaging)

PR #364 exact head `1afa28edbbfe4ef9f5e572bf1a72d13ce73b9b98`: API CI and API Container Build passed. Security Scanning failed in Web and Desktop dependency audits: DOMPurify `<=3.4.18` via Monaco, plist `<5.0.1`, and semver `<=7.8.5` via Electron Builder. Python dependency audit, CodeQL and secret scanning passed. PR #365 was created to remediate these transitive dependencies and retain the NEXUS approval metadata validation tests; exact-head API CI, Desktop Release, Security Scanning and API Container Build were queued for head `dd153cd68aeaf2f948346f316db7d59c886e2dc3` at this refresh. PR #360's macOS packaging job was cancelled while Linux/Windows passed; the cancelled job was rerun and remains pending. None of these unmerged changes changes module status or production readiness.


### Exact-head follow-up — 2026-12-22 (desktop compatibility and dependency audit)

- PR #365 head `dd153cd68aeaf2f948346f316db7d59c886e2dc3`: API CI run 51038344001 and API Container Build run 51038344118 passed. Security Scanning run 51038344023 passed, including Web and Desktop dependency audits, Python dependency audit, CodeQL and secret scanning. Desktop Release run 51038344018 failed on Windows, macOS and Linux because the node-gyp compatibility script rejected an upstream `install.js` layout before native packaging. This is a packaging-script failure, not a demonstrated native compilation failure.
- Follow-up commit `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6` makes the tar-v8 compatibility patch conditional: it patches only the exact known legacy layout, treats a fully unfamiliar upstream layout as not requiring that legacy patch, and still fails closed for a partially matching layout. Exact-head API CI and Security Scanning are pending; Desktop Release must be re-run and pass on all supported platforms before packaging is accepted.
- PR #365 remains open/draft/unmerged and GitHub reported it non-mergeable at the latest metadata refresh. Do not infer merge readiness from the passing security scan. Resolve the base conflict and complete exact-head checks before review/merge.
- PR #360 Desktop Release run 51032549838 now has Windows and Linux packaging passed; the macOS job 157579865077 remains queued. The desktop matrix is therefore not fully accepted.
- PR #351 and #353 remain draft/open/unmerged. Their documentation does not change mainline module counts. Canonical status remains 4 built foundations, 25 partial and 1 planned.

No production deployment, production configuration change, or NEXUS write-capability enablement is represented by this refresh.


### Repository-index provenance follow-up — 2026-12-22

PR #354 (M13 repository intelligence) now captures the exact guarded source bytes supplied to the TypeScript compiler and derives file hashes and total-byte accounting from those same bytes. The declaration signature was aligned with runtime and a byte-accounting regression assertion was added. Latest PR head `33eb723499d1e0cc3c4785220393e67a478a08e5` has no newly returned exact-head CI/security runs at the latest poll; prior green checks on `e0019abb1b19b03afa757f4032287ca6dd6aaedf` do not validate this follow-up. M13 remains partial: persistent incremental storage, multilingual indexing, deletion propagation, tenant-scoped authorization and authenticated NEXUS retrieval acceptance remain outstanding.

PR #365 head `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6` passed API CI (8/8), Security Scanning (5/5) and API Container Build. Desktop Windows and Linux package jobs passed; macOS remained queued at the latest poll. PR #360 desktop matrix has since completed successfully on Windows, Linux and macOS. Both PRs remain open/unmerged.


## 2026-12-22 verification addendum

- PR #365 (`d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6`) now has successful exact-head API CI, Security Scanning, API Container Build and Desktop Release workflows. The Desktop Release matrix completed successfully on macOS, Linux and Windows. Release-asset publishing was skipped because this was a validation PR, not a release publication.
- PR #367's latest recorded Security Scanning workflow completed successfully on its then-current head. The PR remains open and unmerged; its exact-head state must be refreshed after any further docs commits.
- PR #368 adds registry-level approval-consumer retry handling, per-registry concurrent replay protection, strict callback validation, finite expiry checks and approval-ID validation. API CI passed on an earlier head, but its latest added approval-validation tests are awaiting exact-head workflow evidence. Its initial security failures were caused by dependency versions on the branch before it carried PR #365's overrides; dependency files were copied from PR #365's branch into #368, and the PR is stacked on that dependency branch. Re-run exact-head security checks before acceptance.
- These PR results do not change module acceptance classifications: NEXUS approval-to-execution remains partial, write tools remain disabled, and production release remains blocked by identity, database, worker and deployment acceptance.


### PR #369 replacement note

The initial approval-registry PR #368 was closed unmerged after dependency-file duplication caused a mergeability conflict against the dependency remediation base. Its code and tests were carried into replacement PR #369, based directly on PR #365's dependency branch. PR #369 changes only the governed registry and its tests; exact-head API CI and Security Scanning are pending. The module remains partial and write-capable NEXUS tools remain disabled.


### 2026-12-22 exact-head verification update

PR #369 (`408976e2f6582fb3258010327cfecd55f38a3b6a`) API CI run `51136934499` passed all eight jobs; Security Scanning run `51136934530` passed all five jobs. It adds retry-safe registry approval consumption, same-registry replay serialization, expiry and approval-ID validation, and regression tests. PR #369 is open/draft/unmerged and based on PR #365. This is not live approval-to-execution acceptance: no durable approval-intent service is wired into the NEXUS inspection route, and write tools remain disabled.

PR #365's exact-head API CI, Security Scanning, API Container Build and Desktop Release workflows passed, including macOS, Linux and Windows. PR #367's latest Security Scanning run `51137123260` passed. These PRs remain open/unmerged. All other module acceptance criteria remain as described in the catalogue; passing branch workflows do not upgrade partially implemented modules to production-ready.


## Evidence refresh — 2026-12-22

The canonical 30-module count remains **4 built foundations / 25 partial / 1 planned**. This is a branch-local status snapshot; no open PR is counted as merged or production accepted.

### Exact-head validation

- PR #365 dependency remediation, head `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6`: API CI, Security Scanning, API Container Build and Desktop Release all completed successfully; Windows, Linux and macOS package jobs passed. PR remains open/draft/unmerged.
- PR #369 approval-consumer retry hardening, head `408976e2f6582fb3258010327cfecd55f38a3b6a`: API CI, Security Scanning and API Container Build completed successfully. PR remains open/draft/unmerged.
- PR #360 MCP local read-only grants, head `ae609533a570efa55f34a00e47a3eec97c319e07`: API CI, API Container Build, Security Scanning and Desktop Release completed successfully.
- PR #361 remote MCP catalogue validation, head `7bb35a50ac76466368aed13f4d857e4a50fa2ad9`: API CI, API Container Build and Security Scanning completed successfully.
- PR #362 MCP schema numeric validation, head `d4f8334d5266dbb3c61e4ce7bbcc001e4b903211`: API CI, API Container Build and Security Scanning completed successfully.
- PR #363 NEXUS governed numeric validation, head `fa82e4e169d5178c74b3b960095a86e3abdfa6ff`: API CI, API Container Build, Security Scanning and Desktop Release completed successfully.
- PR #367 remediation tracker, head `ef2c0fa9e7e75e4a73b9c84f111151b8dd04c9c8`: Security Scanning completed successfully.

### NEXUS live-route boundary

Source review of mainline `nexus_inspection.py` confirms the authenticated attached-excerpt route creates a governed registry with principal, organization and project scope but does not provide an approval consumer. It registers attached-excerpt and MCP tools with `approval_required=False`; the route only creates persisted review proposals and reports `application_enabled=False`. Registry-level retry hardening in PR #369 does not complete the live approval-to-execution lifecycle.

The next release gate remains a server-owned durable approval intent integrated into the actual NEXUS model-tool loop: exact principal/tenant/project/task/tool/argument binding, atomic cross-process one-use consumption, encrypted continuation, restart recovery and independently verified execution evidence. Keep write-capable tools disabled.

### Production boundary

No production deployment, database mutation, secret change or write-capability enablement is included in this documentation refresh. Passing exact-head workflows are scoped validation evidence, not proof of production readiness.


## Mainline reconciliation — 2026-12-22

This catalogue refresh is prepared on a new branch from current `main` to avoid inheriting the non-mergeable ancestry reported for the older catalogue PR. It reconciles the row-level 30-module inventory and records the following latest evidence:

- PR #365 dependency/desktop remediation is open, draft and unmerged. Its exact head `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6` passed API CI, Security Scanning, API Container Build and Desktop Release.
- PR #369 approval-consumer retry hardening is open, draft and unmerged. Its exact head `408976e2f6582fb3258010327cfecd55f38a3b6a` passed API CI, API Container Build and Security Scanning. It does not integrate the consumer into the live NEXUS route or establish durable cross-process approval consumption.
- PR #367 remediation tracker is open, draft and unmerged. Its latest recorded head `68aad4ba1e365bba52e2decdd6cdfe6bb7fab864` passed Security Scanning; the subsequent tracker update requires fresh exact-head checks.
- PR #351 audit documentation and PR #353 previous catalogue documentation are not merged. PR #353 was reported non-mergeable; this branch is based on mainline to provide a clean catalogue update.
- PRs #354 and #360–#363 contain additional indexer/MCP/tool-validation work on feature branches. Their existence and previously passing workflow runs are not mainline acceptance.

### Cross-ecosystem design requirement

All ODEI Studio user interfaces and modules must use Google Fonts consistently through a shared design-token/font-loading strategy. Avoid independent module font stacks that drift from the global design system. Font loading should have resilient fallback stacks and should not block application rendering. This requirement applies to the IDE, NEXUS, MAC, MAD, ODID-facing UI, desktop surfaces and future Agents Window/CLI companion interfaces where typography is rendered.

### Live NEXUS security boundary

Mainline `apps/api/odei_api/services/nexus_inspection.py` creates a governed registry bound to actor and project scope but does not pass an approval consumer. Its attached-excerpt and MCP tool registrations are configured with `approval_required=False`; patch proposals remain review-only and the route reports `application_enabled=False`. Keep write-capable tools disabled until durable approval intents, atomic one-use consumption, encrypted continuation, restart recovery, and independent execution receipts are integrated and tested in the actual model-tool loop.

### Production acceptance

A passing feature-branch workflow is not proof of merged implementation or production readiness. Production remains blocked on canonical MongoDB target/backup/restore and network/user hardening, ODID/API production configuration, worker availability, authenticated end-to-end acceptance, branch protection and release/rollback evidence. No production changes are implied by this documentation update.


## Exact-head and source reconciliation — 2026-12-23

The 30-module count remains **4 built foundations, 25 partial and 1 planned**. None of the feature branches below changes a module's mainline classification until merged and independently accepted.

| PR | Latest inspected head | Current evidence | Classification impact |
|---|---|---|---|
| #365 dependency remediation | `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6` | API CI, Security Scanning, API Container Build and Desktop Release passed on that exact head. PR open/unmerged. | No mainline change. |
| #367 research/remediation | `d0dc0fe8eda4500f91db4eb01e96632e53841659` | Research refresh adds NL2Repo-Bench, RoadmapBench, CORE-Bench, CoQuIR and longitudinal repository-evolution requirements. PR is open/draft and currently reports mergeable=false against its dependency base; no workflow run returned for this latest head. | Documentation/research only; no implementation completion. |
| #373 desktop compatibility | `250f69e86f57a998c679a10148f26cfb6c8e08c9` | API CI, Security Scanning and Desktop Release passed on its own head. PR open/unmerged. | M24 remains partial until merge and release acceptance. |
| #376 durable approval store | `89ee491012cc81c2a255bd3720a08236498898e5` | API CI 51244575694, API Container Build 51244575689 and Security Scanning 51244575763 passed. Mongo-backed bound approval intents, one-use consumption, leases and recovery-required handling are present. PR open/unmerged. Live NEXUS route/async dispatcher/continuation/reconciliation integration is absent. | M10 remains partial; write tools remain disabled. |
| #377 dispatch gate acceptance and payload hardening | `82ec628b112d2f78740a1603b4609b4aae0fcd25` | Adds tenant/requester/stale-run dispatch-gate tests and strict canonical JSON rejection for NaN/+Infinity/-Infinity payload values. At last check API Container Build run 51289953518 passed; API CI run 51289953450 had in-progress and cancelled jobs including MongoDB integration; Security Scanning run 51289953457 was pending with zero jobs returned. | M17 remains partial; issue #195 remains open. No exact-head full validation claim. |
| #371 module catalogue | `76a454715777cb714a08b25b146c6db77dff684a` | API CI and Security Scanning passed on the recorded head; its own Desktop Release run 51167838221 failed. PR remains open/draft. #373's separate desktop pass does not transfer. | Catalog itself remains a proposed unmerged correction. |

### Source-level NEXUS approval contract — rechecked 2026-12-23

On current mainline, `nexus_inspection.py` constructs the governed registry without an approval consumer. Attached-excerpt and configured MCP inspection tools are registered as read-only with `approval_required=False`. The agent runtime calls `governed_registry.execute(name, arguments)` without a trusted approval object. The existing synchronous registry callback contract lacks task/run identifiers, while PR #376's durable Mongo store is asynchronous and requires task/run binding.

This is not safely solved by wiring a callback or copying model-supplied approval IDs. A complete integration needs server-owned task/run authorization context, authenticated owner issuance, encrypted continuation, async dispatch, atomic approval/dispatch state, idempotency and worker fencing, restart reconciliation, and independent side-effect verification. Keep write-capable tools disabled.

### Production and merge gates remain independent

- Issue #265: production MongoDB canonical target, data/backup/restore, transaction support, network allowlists and least-privilege users remain unverified. Production database changes and traffic changes remain NO-GO.
- Issue #84: production API, ODID issuer/client/callback configuration and worker fleet remain unverified.
- Issue #269: GitHub Actions zero-job/pending scheduling continues to affect validation; never bypass required checks.
- Issue #63: verify actual required branch-protection contexts and independent review through a demonstration PR.
- Issue #170: project deletion remains blocked pending execution drain, Companion barriers, archive validation, upload recovery and audit atomicity.

### Current status interpretation

A commit on an open PR is not merged mainline code. Passing feature-branch workflows are not production acceptance. Cancelled, skipped, pending, zero-job or missing workflow results are not passes. This catalog records the evidence visible at the stated inspection time and must be refreshed after each branch update.


## Exact-head evidence refresh — 2026-12-23 (latest connected inspection)

This section supersedes earlier pending/incomplete workflow snapshots for the exact commit SHAs listed below. It does not imply that any PR is merged or that production readiness has changed.

| PR / workstream | Exact head | Latest workflow evidence | Current boundary |
|---|---|---|---|
| #367 global research/remediation | `990b7c0510838d7031fb7e20bac58b9fa0fde2d6` | Security Scanning run 51290693331 completed successfully: CodeQL, Python/Web/Desktop dependency audits and secret scanning all passed. | Research and governance documentation only; not implementation acceptance. PR remains open/draft. |
| #371 module catalogue + desktop compatibility | `1cfff50da2192eeecec8c24b71fd567a4678a6dc` | API CI run 51290597018 passed all 8 jobs. Security Scanning run 51290596750 passed all 5 jobs. Desktop Release run 51290596760: Linux packaging passed; Windows was still in progress and macOS queued at inspection. | Latest desktop patch addresses the upstream node-gyp 13.2+/tar-v8 layout and adds upstream/legacy regression tests. Full three-platform packaging is not yet accepted. |
| #373 desktop compatibility on main base | `250f69e86f57a998c679a10148f26cfb6c8e08c9` | API CI 51175072926, Security Scanning 51175072963 and Desktop Release 51175073083 completed successfully. | Independent main-based validation evidence for the compatibility fix; still open/unmerged. |
| #376 durable governed approval store/recovery worker | `89ee491012cc81c2a255bd3720a08236498898e5` | API CI 51244575694 (8/8), API Container Build 51244575689 and Security Scanning 51244575763 passed. | Durable store and recovery worker are validated on this branch; live NEXUS model-tool-loop integration, authenticated issuance, encrypted continuation, dispatch atomicity and independent side-effect verification remain missing. |
| #377 dispatch-gate tests and canonical payload validation | `c5679eb7dcf6cb0f3937cdaa5b5b8987db839324` | API CI 51290267165 passed all 8 jobs; API Container Build 51290267146 passed; Security Scanning 51290267007 passed all 5 jobs including CodeQL. | Strong feature-branch test evidence. PR remains open and stacked on project-deletion-drain; transaction unknown-commit/retry and broader fault-injection acceptance remain open. |
| #365 dependency remediation | `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6` | API CI 51038968061, Security Scanning 51038968010, API Container Build 51038968355 and Desktop Release 51038968020 passed. | Dependency fixes are on an open/draft branch; mainline dependency state still requires review, merge and fresh mainline scan. |
| #354 TypeScript indexer hardening | `33eb723499d1e0cc3c4785220393e67a478a08e5` | API CI 51047992658 and Security Scanning 51047993124 passed on this exact head. | Compiler byte/hash consistency fix validated; persistent incremental indexing, multilingual support, deletion propagation, tenant persistence and semantic retrieval remain incomplete. |
| #360–#363 MCP/tool hardening | Exact heads recorded in their PRs | #360 API CI, container, security and desktop release passed; #361 and #362 API CI/container/security passed; #363 API CI/container/security/desktop release passed. | Deployment-owned grants are not yet tenant/project-scoped; strict catalogue and numeric validation do not complete the MCP governance model. |
| #375 approval-consumer retry hardening | `2c19185fa7b6cbdc39f4576c126ebd6f32e2720d` | API CI 51176763592, API Container Build 51176763518 and Security Scanning 51176763480 passed. | Registry retry/replay hardening only; it does not implement durable approval issuance or the live dispatcher integration. |

### Current module and release interpretation

1. **M10 (NEXUS approvals/execution) remains partial.** PR #376 proves a durable approval-store/recovery-worker foundation, but the live runtime still calls governed execution without the trusted async approval envelope required by that store. Do not connect a permissive synchronous callback or enable write-capable tools.
2. **M13 (repository intelligence) remains partial.** The TypeScript indexer consistency fix has exact-head green CI/security evidence, but persistent incremental indexing, deletion propagation, tenant-scoped storage and measured retrieval are not complete.
3. **M17 (parallel execution) remains partial.** PR #377's latest API, container and security workflows passed, but transaction ambiguity, retry semantics, deletion-drain composition and wider concurrency/fault-injection remain outstanding.
4. **M22 (MCP governance) remains partial.** Schema/catalogue and read-only capability validation have feature-branch evidence; tenant/project-specific policy, revocation and full authenticated principal propagation remain to be implemented.
5. **M24 (desktop) remains partial.** PR #371's latest API CI and security checks passed; at the latest inspection Windows packaging was in progress and macOS was queued. Do not call its full desktop matrix green until every platform job completes.
6. **Production remains NO-GO.** MongoDB canonical-target/backup/restore/network hardening, production API/ODID/worker configuration, authenticated end-to-end workflows, release rollback and protected-main acceptance remain blockers.

No merge, production deployment, production database mutation, secret change or NEXUS write-authority enablement is represented by this evidence refresh.


## Exact-head verification refresh — 2026-12-23 (02:40 UTC)

This addendum supersedes the earlier pending desktop-matrix note for PR #371 and records the new checkpoint-validation slice. The module count remains **4 built foundations / 25 partial / 1 planned** because these changes are unmerged and do not complete module-level acceptance.

| Workstream | Exact head | Evidence | Boundary |
|---|---|---|---|
| PR #371 module catalogue / desktop compatibility | `8f9ef76a6010fa755dd97e30e7d3a2e17185fc58` | API CI run `51291576488`, Security Scanning `51291576527`, and Desktop Release `51291576466` all completed successfully. This supersedes the earlier queued/in-progress platform snapshot for this exact head. | PR remains draft/open/unmerged. The checks validate this PR head only. |
| PR #376 durable governed approval store | `89ee491012cc81c2a255bd3720a08236498898e5` | API CI `51244575694`, API Container Build `51244575689`, Security Scanning `51244575763` passed. | Store/recovery foundation only; authenticated issuance, live model-tool-loop integration, encrypted continuation, dispatch reconciliation and independent side-effect verification remain incomplete. |
| PR #377 execution dispatch gate / canonical payload validation | `c5679eb7dcf6cb0f3937cdaa5b5b8987db839324` | API CI `51290267165`, API Container Build `51290267146`, Security Scanning `51290267007` passed. | PR remains open and stacked on project-deletion-drain. Transaction ambiguity, competing-worker/fault injection and deletion-drain composition remain open. |
| PR #378 non-finite durable checkpoint validation | `4a2601441cc24f34f61eddd14e8b73fb10a6cecb` | New main-based draft PR adds `allow_nan=False` to checkpoint canonicalization and regression tests for NaN and +/-Infinity proving no checkpoint, digest or version mutation. No workflow runs had been returned at this inspection. | Validation pending. Does not enable write-capable tools or change production authority. |

### Checkpoint serialization boundary

The parallel-job checkpoint serializer previously relied on Python's default JSON behavior, which emits non-standard `NaN` and `Infinity` tokens. Those values are not valid JSON numbers and should not be accepted into durable checkpoints whose digest is intended to identify canonical JSON content. PR #378 rejects them before persistence and asserts the job's checkpoint, digest and version remain unchanged. This is a narrow input-validation correction; it does not close issue #195 or establish the full parallel-execution recovery contract.

### Unchanged safety and production gates

- NEXUS write-capable tools remain disabled until the trusted approval consumer is connected to the actual async dispatch lifecycle and crash/replay/competing-worker/independent-verification tests pass.
- Production MongoDB remains NO-GO pending canonical-target confirmation, backup/restore evidence, transaction capability, least-privilege users and network restrictions.
- Production API/ODID/worker configuration, authenticated staging acceptance, branch-protection demonstration and rollback evidence remain separate release gates.
- Open PRs and passing feature-branch checks are not merged mainline or production acceptance.


## Exact-head verification update — 2026-12-23 (latest inspection)

- PR #378 code head `16c487dc8546354956a161d332ebeb63da744a40` completed all three recorded workflows successfully:
  - API CI `51312285636`: 8/8 jobs passed, including MongoDB integration, Windows/Ubuntu Python 3.10/3.12, web, desktop security and production smoke.
  - API Container Build `51312285641`: build-and-smoke passed.
  - Security Scanning `51312285556`: all 5 jobs passed, including CodeQL, Python/Web/Desktop dependency audits and secret scanning.
  - Scope: strict JSON serialization for durable parallel-job checkpoints plus top-level and nested non-finite-number regression tests. PR #378 remains open/draft/unmerged; these checks do not close issue #195.
- PR #371 documentation head before this update, `2cf1f75be14a5e5444a25d7474bb05b41d058858`, has API CI `51312103805` passed (8/8) and Security Scanning `51312103761` passed (5/5). Desktop Release `51312103831` has Windows and Linux package jobs passed; macOS package job remains queued. Do not mark the complete desktop matrix green until macOS finishes.
- PR #376 durable governed approval store head `89ee491012cc81c2a255bd3720a08236498898e5` remains validated by API CI `51244575694` (8/8), API Container Build `51244575689`, and Security Scanning `51244575763` (5/5). The live NEXUS model-tool-loop integration and recovery lifecycle gaps remain.
- PR #377 execution-dispatch acceptance head `c5679eb7dcf6cb0f3937cdaa5b5b8987db839324` remains validated by API CI `51290267165` (8/8), API Container Build `51290267146`, and Security Scanning `51290267007` (5/5). Transaction ambiguity and full competing-worker/deletion-drain acceptance remain.
- PR #367 research/remediation documentation head `990b7c0510838d7031fb7e20bac58b9fa0fde2d6` has Security Scanning `51290693331` passed (5/5).

All listed PRs remain separate from mainline until reviewed and merged. A green feature-branch workflow is not production readiness.


## Fresh repository evidence refresh — 2026-12-23

This section supersedes earlier workflow-status notes above where the same pull request has a newer exact-head result. It does not change the 30-module classification (4 built foundations, 25 partial, 1 planned), and none of the listed feature branches is counted as merged mainline implementation.

### Latest exact-head checks

- PR #371 catalogue branch head `c9b40cecfbb34ccbe0676eb6035cbc7655a11036`: API CI run [51313400114](https://github.com/helloinnovators1/odeistudio/actions/runs/51313400114) passed; Security Scanning run [51313400139](https://github.com/helloinnovators1/odeistudio/actions/runs/51313400139) passed; Desktop Release run [51313400029](https://github.com/helloinnovators1/odeistudio/actions/runs/51313400029) passed. The run's macOS, Linux and Windows packaging jobs each completed successfully. Release publication was skipped because this was PR validation. PR #371 remains open/draft/unmerged.
- PR #370 head `2fff2ea084475fefe72eb71362e295b719baf453`: API CI, API Container Build and Security Scanning passed. The change adds static operator-configured organization/project scope pairs and dispatch-time scope revalidation for read-only MCP grants. It does not provide dynamic tenant grant lifecycle or authorize write tools. PR remains open/draft/unmerged.
- PR #376 head `89ee491012cc81c2a255bd3720a08236498898e5`: API CI (8 jobs), API Container Build and Security Scanning (5 jobs) passed. The MongoDB-backed approval intent store binds organization, project, task, run, issuer/subject, tool and canonical argument digest; it atomically consumes one-use approvals, fences claim ownership and moves expired uncertain claims to `recovery_required` rather than replaying side effects. This remains a foundation only: live `nexus_inspection` dispatch is not connected to its approval consumer; authenticated approval issuance, encrypted continuation, durable dispatch intent, independent side-effect verification and complete crash reconciliation remain open. Keep write-capable NEXUS tools disabled.
- PR #377 head `c5679eb7dcf6cb0f3937cdaa5b5b8987db839324`: API CI (8 jobs), API Container Build and Security Scanning passed. Its MongoDB replica-set integration evidence includes 34 passing tests for the configured integration suite. The PR remains stacked and unmerged; transaction unknown-commit handling, deletion-drain integration and broader competing-worker/fault-injection acceptance remain open.
- PR #378 head `16c487dc8546354956a161d332ebeb63da744a40`: API CI, API Container Build and Security Scanning passed. It rejects NaN and infinities before durable checkpoint persistence and verifies rejected writes do not mutate checkpoint payload, digest or version. PR remains open/draft/unmerged.

### Current implementation and production boundaries

- The module catalogue remains 4 built foundations, 25 partial and 1 planned. Open PRs and green feature-branch checks do not increase the built count.
- NEXUS write-capable tools remain disabled until the complete authenticated approval-to-dispatch lifecycle, durable continuation/recovery, independent side-effect verification and security/fault-injection acceptance are integrated and proven.
- Production remains NO-GO pending confirmation of the canonical Atlas target, verified backup/restore and migrations, transaction-capable topology, narrowed network/database access, and verified API/ODID/worker configuration. Do not seed or mutate an uncertain production database.
- Desktop Release PR validation proves packaging jobs only; it is not a signed public release or production deployment.


## Connected repository status refresh — 2026-12-23 (live PR and workflow evidence)

This section records a fresh connected-source recheck. These are branch-level facts, not merged-mainline or production acceptance.

### Current active engineering proposals

| PR | Current head | Status | Latest observed validation | Boundary |
|---|---|---|---|---|
| [#365](https://github.com/helloinnovators1/odeistudio/pull/365) | `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6` | Open, draft, unmerged | Prior exact-head API CI 8/8, Security Scanning 5/5, API Container Build and Windows/Linux/macOS packaging passed | Dependency remediation is not on mainline until reviewed and merged; rerun mainline audits after merge. |
| [#367](https://github.com/helloinnovators1/odeistudio/pull/367) | `4383686d40a4e64cdbc119f71f92eb675e6feba5` | Open, draft, unmerged | Security Scanning passed for this exact head | Research/remediation documentation only; not product implementation. |
| [#370](https://github.com/helloinnovators1/odeistudio/pull/370) | `2fff2ea084475fefe72eb71362e295b719baf453` | Open, draft, unmerged | API CI, API Container Build and Security Scanning passed | Adds tenant/project-scoped static MCP grant enforcement and canonical JSON argument checks; dynamic grant lifecycle and production governance remain open. |
| [#371](https://github.com/helloinnovators1/odeistudio/pull/371) | `62144668d03b06b52340515575f9d9f0b5965fd4` | Open, draft, unmerged | API CI, Security Scanning and desktop packaging passed on the recorded head | Documentation/catalogue reconciliation only; this follow-up commit requires its own exact-head validation. |
| [#376](https://github.com/helloinnovators1/odeistudio/pull/376) | `2162994c87dbb868658cf371e4edd7a22a2885de` | Open, draft, unmerged | API Container Build passed; API CI and Security Scanning were still in progress at observation | Adds MongoDB-backed approval intents, atomic claim consumption and recovery fencing. It does not yet wire live NEXUS model-tool dispatch, approval issuance UI/API, encrypted continuation or independent side-effect verification. |
| [#377](https://github.com/helloinnovators1/odeistudio/pull/377) | `c5679eb7dcf6cb0f3937cdaa5b5b8987db839324` | Open, draft, unmerged | API CI 8/8, Security Scanning 5/5 and API Container Build passed | Adds execution dispatch binding/dependency tests and strict JSON payload rejection; does not complete project deletion drain or all worker race acceptance. |
| [#378](https://github.com/helloinnovators1/odeistudio/pull/378) | `16c487dc8546354956a161d332ebeb63da744a40` | Open, draft, unmerged | API CI, API Container Build and Security Scanning passed | Rejects non-finite durable checkpoint values; does not complete parallel-agent orchestration/recovery. |

### Updated module implications

- **M10 — planning, approval and execution:** PR #376 now provides a durable approval store and a recovery fence on an unmerged branch. Exact-head API CI and CodeQL/security checks were still running at this observation. The live inspection route remains read-only and is not connected to the new approval consumer. Keep all write-capable tools disabled.
- **M17 — parallel jobs/worktrees:** PRs #377 and #378 strengthen dispatch binding and checkpoint serialization. These are focused safety improvements, not proof of complete multi-agent worktree orchestration, conflict resolution or restart-safe aggregation.
- **M22 — MCP governance:** PR #370 adds organization/project scope pairs and dispatch-time revalidation on top of the local read-only grant foundation. It remains static deployment-owned configuration; a tenant-admin grant/revoke lifecycle is still absent.
- **M13 — repository intelligence:** PR #354 remains a separate unmerged TypeScript indexer improvement. Persistent incremental indexing, multilingual coverage, deletion propagation, tenant-scoped storage and evaluated semantic retrieval remain open.
- **M12 — Companion transactions:** focused journal/lease branches do not replace the outstanding fault-injection, multi-process, filesystem-edge-case and authenticated approval acceptance for issue #87.

### Release and production blockers remain unchanged

1. Issue #265 remains P0: confirm the canonical Atlas database, backups, migrations, replica-set transaction behavior and access controls before any production traffic or data mutation. The previously observed production database was empty; do not seed or redirect traffic based on assumption.
2. Issue #84 remains open: production frontend/API base URL and ODID issuer/client/callback/audience configuration and authenticated staging proof are not established by a READY frontend deployment.
3. Issue #269 remains open: some Actions runs have been observed pending with zero jobs; a pending workflow is not a passing check.
4. Issue #170 remains open: project deletion remains gated on execution drain, Companion write barriers, snapshot/GridFS recovery, audit atomicity and tenant-isolation fault tests.
5. Issue #63 remains open: protected-main review and required-check mapping must be demonstrated; do not bypass review or branch protection.

### Status accounting rule

The canonical inventory remains 30 modules: 4 built foundations, 25 partial and 1 planned. No module status is upgraded by a draft PR, a documentation change, or a passing feature-branch workflow. Every new code head must be checked at its exact SHA; production acceptance requires a separate staged operational proof.


## Connected repository recheck — 2026-12-23 (current PR heads; not mainline)

This section supersedes older feature-branch evidence where the same PR has a newer head. It does not change the 30-module classification (4 built foundations, 25 partial, 1 planned). All listed PRs below were observed open, draft and unmerged at this recheck; exact-head workflow success is not a merge or production acceptance.

| PR | Exact head | Latest observed validation | Remaining boundary |
|---|---|---|---|
| [#365](https://github.com/helloinnovators1/odeistudio/pull/365) | `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6` | Previously recorded API CI, Security Scanning, API Container Build and Windows/Linux/macOS packaging passed | Dependency remediation remains unmerged; rerun mainline audit after merge |
| [#367](https://github.com/helloinnovators1/odeistudio/pull/367) | `4383686d40a4e64cdbc119f71f92eb675e6feba5` | Latest observed Security Scanning passed; no API CI/container run returned for this head | Research/remediation documentation only; no product implementation |
| [#370](https://github.com/helloinnovators1/odeistudio/pull/370) | `2fff2ea084475fefe72eb71362e295b719baf453` | API CI, API Container Build and Security Scanning passed | Static deployment-owned org/project scope pairs; dynamic grant administration/revocation and governed write lifecycle remain open |
| [#371](https://github.com/helloinnovators1/odeistudio/pull/371) | `cf29c6502803ddd14c632ee181702e748810ae61` | API CI and Security Scanning passed; Desktop Release run `51331010529` was queued, then restarted after a cancelled macOS job and was observed in progress | Await final desktop matrix result; PR is documentation/catalogue reconciliation, not feature code |
| [#376](https://github.com/helloinnovators1/odeistudio/pull/376) | `2162994c87dbb868658cf371e4edd7a22a2885de` | API CI, API Container Build and Security Scanning passed | Durable approval store/recovery foundation only; no live authenticated model-tool dispatch integration, approval issuance UI/API, encrypted continuation or independent side-effect verification |
| [#377](https://github.com/helloinnovators1/odeistudio/pull/377) | `c5679eb7dcf6cb0f3937cdaa5b5b8987db839324` | API CI, API Container Build and Security Scanning passed | Dispatch binding/regression tests and strict JSON payload hardening; transaction unknown-commit and deletion-drain integration remain open |
| [#378](https://github.com/helloinnovators1/odeistudio/pull/378) | `16c487dc8546354956a161d332ebeb63da744a40` | API CI, API Container Build and Security Scanning passed | Checkpoint serialization guard only; no claim of complete worker recovery |

### Current production and safety gates

- Keep NEXUS write-capable tools disabled until authenticated issuance, live dispatch, atomic one-use consumption, restart-safe recovery, independently verified side effects and fault-injected MongoDB concurrency tests are integrated and accepted.
- Do not mutate or seed the reported production Atlas database until its canonical status, backup/restore, migration history, transaction support and access controls are independently verified.
- Do not treat the frontend deployment as production readiness without verified API and ODID issuer/client/audience/callback configuration and authenticated staging journeys.
- Keep project deletion disabled until writer fencing, execution drain, Companion barriers, snapshot/GridFS recovery and audit atomicity pass together.
- A workflow run with no jobs, queued jobs or cancelled jobs is not a pass. Record each platform and job outcome separately.
- The current default-branch catalogue remains older than this branch proposal; this proposal itself is still unmerged. Do not describe the 4/24/2 refresh as already merged to main.



## Connected repository recheck — 2026-12-23 (latest NEXUS schema hardening)

This addendum records new code work and current workflow state. It does not change module counts, merge any PR, or authorize production operations.

### New implementation slice

- **PR #379** — [Recursive governed-tool schema validation](https://github.com/helloinnovators1/odeistudio/pull/379), branch `fix/nexus-recursive-tool-schema-validation-20261223`, exact head `f9c2b76a62fcbbf5d0cc9c7fc449c1eb49ffb863`, stacked on PR #376.
- Adds recursive validation of nested object properties and array items at registration and dispatch; nested objects must require all declared fields and reject additional properties.
- Validates string/numeric/array bounds, enum types, finite numeric values and schema/argument nesting depth. Canonical payload size is checked before recursive argument traversal.
- Adds tests for valid nested values, unknown nested fields, invalid array items, missing nested requirements and malformed nested schemas.
- **Validation state at this recheck:** API CI run `51338227281`, Security Scanning run `51338227223`, and API Container Build run `51338227228` were all pending; each Jobs API query returned an empty job list. This is an Actions scheduling/control-plane blocker, not a test pass or code failure. Track under issue #269 and rerun/verify on the exact head.
- PR #379 remains draft/open/unmerged. It does not wire the durable approval consumer into the live NEXUS model-tool route, issue approvals, enable write-capable tools or change production configuration.

### Latest PR #371 catalogue-branch validation

PR #371 exact head `d2a69105a5af355c1e676ed80abbc30f5a999d53`:
- API CI run `51337435643`: success.
- Security Scanning run `51337435626`: success.
- Desktop Release run `51337435791`: Windows and Linux packaging jobs succeeded; macOS remained queued at observation.
- PR #371 remains draft/open/unmerged. Do not claim the desktop matrix is complete until the macOS job finishes and the exact head is rechecked.

### NEXUS and module impact

- **M10 / M22 / M28:** PR #376 provides the MongoDB-backed approval intent and recovery foundation; its exact-head API CI, API Container Build and Security Scanning passed. PR #379 adds nested governed-tool schema enforcement but its workflows have not started jobs. The live `nexus_inspection` route still does not pass a durable approval consumer to the registry; write-capable tools remain disabled.
- **M17:** PRs #377 and #378 add focused execution dependency/lease and checkpoint serialization protections. Their exact-head API CI, API Container Build and Security Scanning passed; they do not complete independent worktree isolation, parent/child aggregation or production worker hosting.
- **M22:** PR #360/#370 provide deployment-owned local read-only grants and org/project scope enforcement. Dynamic tenant-admin grant provisioning/revocation and the full governed write lifecycle remain open.

### Current production gates — unchanged

- Issue #265: production Atlas target, data/backup state, transaction capability, network access and database-user least privilege remain unverified for cutover. Do not seed or redirect traffic.
- Issue #84: production API and ODID issuer/client/callback/audience configuration plus authenticated staging journeys remain unverified.
- Issue #269: zero-job pending workflows require Actions control-plane investigation; empty job lists are not successful checks.
- Issue #170: project deletion remains disabled pending execution drain, Companion write barriers, snapshot/GridFS recovery, audit atomicity and tenant-isolation fault tests.
- Issue #63: protected-main review and required-check enforcement must be demonstrated; do not bypass branch protection.

The canonical inventory remains **30 modules: 4 built foundations, 25 partial and 1 planned**. Open PRs and green feature-branch checks are not counted as merged/mainline or production-accepted capabilities.



## CI follow-up — PR #379 lint findings and remediation (2026-12-23)

The first API CI attempt for PR #379 head `f9c2b76a62fcbbf5d0cc9c7fc449c1eb49ffb863` started successfully. MongoDB integration, desktop-security, web tests/browser E2E and production-smoke-script jobs passed, but all four Python platform/version jobs stopped at Ruff lint before running unit tests. The three findings were TRY004 (invalid schema type exceptions), SIM102 (nested enum conditional) in `governed_tool_registry.py`.

A follow-up commit `26033c558b7e1536d580e0f9ec55b6b7a8508c4f` changed the invalid-schema exception types and simplified the enum condition to address those exact lint findings. API Container Build and Security Scanning had passed on the preceding code head; they do not substitute for validation of this follow-up commit. At the latest recheck, no workflow runs had yet been returned for `26033c5...`. The current PR #379 head is mergeable=true, draft/open/unmerged. Re-run and inspect exact-head API CI, MongoDB integration, container build and security before acceptance.

This is an example of a useful harness feedback loop: inspect failing job logs, fix the specific cross-platform lint defect, then demand fresh exact-head checks. Do not call the PR green until the rerun completes.


## CI follow-up — PR #379 strict-schema fixture correction (2026-12-23)

A fresh exact-head run for PR #379 commit `e4d00f05725ed2cc026aa4461d7e76d62f90213d` completed:
- API web, MongoDB integration, desktop-security and production-smoke-script jobs passed.
- Security Scanning passed all five jobs (Web dependency audit, CodeQL, secret scanning, Desktop dependency audit and Python dependency audit).
- All four Python test-matrix jobs failed with the same six test failures (686–691 passed depending on platform): five non-finite-value tests registered an incomplete nested object schema, and one empty-array test expected rejection without declaring `minItems`.
- This is a test-fixture/contract mismatch revealed by recursive strict-schema enforcement, not evidence that non-finite payloads were dispatched. The failing assertions confirmed no handler/audit execution for the cases that passed validation; fixtures needed to satisfy registration rules and explicitly declare array bounds.

Follow-up commit `ee8ab72006eb88d2034006ba1d3ba123c25be6c0` updates `apps/api/tests/test_governed_tool_registry.py`:
- Makes the non-finite test's nested object schema complete and strict while preserving NaN/+Infinity/-Infinity at payload depths.
- Declares `minItems: 1` in the test that expects empty arrays to be rejected.
- Exact-head workflows for this correction were not yet returned at the time of this catalogue update. Do not mark PR #379 green until API CI (all four Python jobs and MongoDB integration), API Container Build and Security Scanning pass on this exact commit.

PR #379 remains draft/open/unmerged, stacked on #376. No live approval issuance/consumption route integration, write-capability activation or production changes are included. Module inventory remains 30 (4 built foundations, 25 partial, 1 planned).


## Exact-head validation correction — PR #379 (2026-12-23, rechecked)

The prior section's instruction to wait for exact-head validation is superseded by the completed runs for head `ee8ab72006eb88d2034006ba1d3ba123c25be6c0`.

- API CI run `51349740507`: all eight jobs completed successfully, including Ubuntu and Windows Python 3.10/3.12, MongoDB integration, web, desktop security and production smoke.
- API Container Build run `51349740498`: build-and-smoke succeeded.
- Security Scanning run `51349740516`: all five jobs succeeded — CodeQL Python/TypeScript, secret scanning, Python dependency audit, web dependency audit and desktop dependency audit.

PR #379 remains open, draft, unmerged, and mergeable at the latest check. This is exact-head CI/security evidence for recursive governed-tool schema validation and its regression tests. It does not establish authenticated approval issuance, durable approval consumption in the live `nexus_inspection` route, encrypted continuation, crash-safe dispatch reconciliation, independent side-effect verification, or production acceptance. Do not enable write-capable tools on this basis.

## Parallel workstream revalidation — 2026-12-23

Current PR states rechecked:
- #376 durable governed approval store: open/draft/unmerged; exact-head API CI, container and security checks previously passed. Live route integration remains missing.
- #377 execution dispatch acceptance: open/draft/unmerged; exact-head API CI, container and security checks previously passed. Transaction unknown-commit, competing-worker and deletion-drain acceptance remains open.
- #378 checkpoint serialization: open/draft/unmerged; exact-head API CI, container and security checks previously passed. This is serialization hardening, not complete durable worker recovery.
- #379 recursive schema validation: open/draft/unmerged; all three exact-head workflows now passed as recorded above.

Companion issue #87 remains open. Its acceptance still requires fault injection at every journal/write/rename/flush boundary; concurrent modification, duplicate/case-folded path, traversal, symlink/reparse and hard-link tests; crash recovery before/during/after commit; Windows/POSIX parity; and durable receipt semantics. Existing journal, before-image, lease and recovery foundations are not equivalent to full multi-file transaction acceptance.

Issue #195 remains open for dependency-gated execution dispatch. Existing PR #377 adds cross-tenant/requester/stale-run rejection, lease and dependency tests, but the wider transaction retry/unknown-commit, deletion-drain and competing-worker evidence remains required.

Issue #265 remains P0 and production NO-GO. The previously observed empty database, broad Atlas network rule and database-user privileges must be resolved against the canonical production target before data or traffic changes. No production mutation is authorized by these CI results.


## New clean-mainline Companion work — PR #380 (2026-12-23)

PR #380: https://github.com/helloinnovators1/odeistudio/pull/380

Branch: `fix/companion-lease-timeout-mainline-20261223`  
Latest head: `2c25d2555c49f880de947e8d147ac7cbb954ac95`  
Base: `main`; draft/open/unmerged; GitHub reports mergeable at the latest check.

Changes:
- `DurableWorkspaceLease` now rejects booleans, strings, null, NaN, positive/negative infinity, out-of-range values and oversized integers as invalid timeout configuration.
- The numeric range is checked before calling `math.isfinite`, preventing conversion overflow for arbitrarily large Python integers.
- Invalid configuration is tested to fail before persistent lease-state directory creation.
- Added valid lower/upper boundary tests.
- Added a spawn-based process termination test: a child acquires the workspace SQLite lease, is terminated while holding it, and a new process then successfully acquires the same lease.

This is a clean-mainline port of focused Companion lease hardening previously present on the older stacked PR #350 line. It is intentionally a narrow increment, not full issue #87 acceptance. At the latest check, GitHub had not yet returned workflow runs for the new PR #380 head; no CI pass is claimed. Await exact-head API CI, MongoDB integration where applicable, container and security checks before considering acceptance.

Issue #87 remains open for full transaction-boundary fault injection, restart recovery, path/reparse/hard-link attacks, external-edit conflict preservation, Windows/POSIX parity, idempotent durable receipts and exact approval binding.


## Exact-head engineering evidence refresh — 2026-12-24

This refresh records only evidence observed against the exact commit. It does not promote module status based on open PRs.

| PR | Exact head | Evidence observed | Status boundary |
|---|---|---|---|
| #381 production smoke / desktop remediation | 3b29d193dcc4ffda155d1a915ca644b0761ea81e | API CI run 51512119644 passed all 9 jobs, including production-smoke-script and MongoDB integration; Security Scanning run 51512119649 passed CodeQL, secret scanning and Web/Desktop/Python dependency audits; Desktop Release run 51512119390 passed macOS, Linux and Windows packaging. | Draft/open/unmerged. This is CI and packaging evidence only. It does not establish a healthy production deployment or change M24/M26/M30 to Built. |
| #367 global research refresh | 906f2ca45250d6a108df91f0658419ba4f103dc8 | Security Scanning runs 51512062087 and 51512056350 passed all five jobs. | Draft/open/unmerged documentation. Research updates do not change implementation status. |
| #380 Companion reliability | 027bb4571ce2e8ce966b429580c8f7da916856a6 | API CI, Security Scanning and API Container Build passed on this head (runs 51359231433, 51359231525 and 51359231977). | Draft/open/unmerged. Does not complete multi-file transaction and full recovery acceptance. |

### Production smoke interpretation

The production-smoke-script job validates the shell script and its local test contract. The scheduled Production Smoke workflow on main previously failed against the hosting root. PR #381 removes the incorrect dependency on a separate hosting-root title and checks the configured ODEI application mount instead. A live deployment acceptance run against the intended ODEI origin and mount is still required after merge.

### Current open issue inventory — 2026-12-24

The connected repository search returned 13 open issues. Keep each open until its acceptance contract is met:

- #195 — workflow dependencies gate execution-run dispatch.
- #87 — durable multi-file Companion transactions and crash recovery.
- #86 — project-scoped repository indexing and code intelligence.
- #269 — Actions runs pending with zero jobs.
- #88 — governed NEXUS agent tool loop and automated verification/repair.
- #175 — DOMPurify vulnerability remediation.
- #84 — production deployment acceptance.
- #265 — production MongoDB readiness.
- #64 — browser end-to-end, accessibility and responsive visual regression.
- #90 — isolated browser automation, MCP integrations and event-driven agents.
- #89 — parallel agents, worktrees, durable jobs and resumable sessions.
- #170 — project deletion lifecycle, Companion lease and GridFS recovery.
- #63 — protected main with required reviews and CI/security checks.

The issue list is a point-in-time repository search, not a claim that these are the only possible defects. Continue code, workflow, security, dependency, UX and operational audits. The module count remains 4 built foundations, 25 partial and 1 planned; production readiness remains NO-GO.


## Latest exact-head CI refresh — 2026-12-24 05:30 UTC

### PR #371 — this module catalogue
Head: 7174895da89323df2aacfe41d720beca3df0f93c (draft/open/unmerged).

- API CI run 51517725758: all 9 jobs passed, including production-smoke-script, Python tests, web, desktop-security and MongoDB integration.
- Security Scanning run 51517725803: all 5 jobs passed (secret scanning, web/desktop/Python dependency audits and CodeQL).
- Desktop Release run 51517725828: Windows and Linux packaging passed; macOS packaging job 159213936344 was still queued at the time checked. Do not call the cross-platform release fully green until macOS completes.

### PR #367 — global research refresh
Head: 4b3221f698c0f1b60677daad3e5de659c69230fe (draft/open/unmerged).
Security Scanning runs 51517733445 and 51517725308 passed all 5 jobs, including CodeQL, secret scanning and all dependency audits. API CI and any live deployment checks are not implied by this security result.

### PR #381 — production smoke and desktop remediation
Head: 3b29d193dcc4ffda155d1a915ca644b0761ea81e (draft/open/unmerged).
API CI run 51512119644 passed all 9 jobs; Security Scanning run 51512119649 passed all 5 jobs; Desktop Release run 51512119390 passed Windows, Linux and macOS packaging. The original web dependency audit failure on base SHA aceae134... is fixed by the DOMPurify 3.5.1 override and verified on this PR head. Script validation is not a live production smoke run.

### Production acceptance remains NO-GO

No PR status or CI result changes production readiness. Live ODEI route acceptance, ODID production issuer/JWKS, MongoDB readiness, NEXUS approval dispatch and restart recovery, OCI isolation, Companion transactions, browser E2E, main protection, backup/restore and rollback still require explicit evidence.

## 2026-12-24 research-to-acceptance update

The research refresh now includes NL2Repo-Bench, SWE-Marathon, Doc2Harness and the Long-Horizon Software Engineering Agents survey. Apply these as acceptance design inputs, not as claims of ODEI capability:
- M13/M28/M29: clean-workspace, installable whole-repository generation and cross-file coherence.
- M10/M14/M17/M28: long-horizon dependency execution, retained regression obligations, interruption recovery and independent verification.
- M06/M08/M10/M14/M15/M28: deterministic NEXUS harness conformance tests, including positive controls and explicit forbidden-side-effect assertions.
- M02/M03/M10/M14/M15: governance invariants are hard gates; never average unauthorized effects into an overall benchmark score.

### Latest exact-head evidence observed on 2026-12-24
- Research PR #367 head cbe900aa22e774adca55d66f30602ab407d4af25: Security Scanning runs 51519077764 and 51519066733 passed all five jobs.
- Catalogue PR #371 head dbea7e742ff0a5aadcff978a2f6a9023a3b8ff31: Security Scanning runs 51519065807 and 51519060147 passed all five jobs. API CI run 51519066055 had seven of nine jobs complete successfully, with Windows Python 3.12 still in progress at the last observation. Desktop Release run 51519065978 had Linux passed, Windows in progress and macOS queued at the last observation.
- PR #381 head 3b29d193dcc4ffda155d1a915ca644b0761ea81e: API CI, Security Scanning and all three desktop packaging targets passed on the observed exact head.
All PRs above remain open/unmerged. Newer checks must be re-read before merge. CI is not a live production deployment test; production remains NO-GO until all production gates in this catalogue are independently accepted.
## NEXUS code-review finding — 2026-12-24

Focused review of PR #376 and dependent PR #379 confirms an important acceptance boundary:
- PR #376 adds a MongoDB-backed governed approval store and an expiry recovery worker that fences expired claims to recovery_required rather than automatically replaying potentially completed side effects.
- Its changed-file set does not include the actual NEXUS model-tool loop / run_nexus_agent dispatch integration. API lifespan initialization is not proof that model tool calls consume the durable approval before invoking handlers.
- The new approval record binds organization, project, task, run, issuer, subject, tool and argument digest, but does not include conversation_id. Conversation binding is still required to prevent cross-conversation replay.
- The governed registry still contains process-local consumed-ID tracking and a synchronous approval-consumer contract. The live dispatcher must use the durable atomic Mongo consume path as its authority.
- PR #379 adds recursive schema validation, but schema correctness is not authorization and does not close the dispatch gate.
Review comments were posted to PRs #376 and #379. Write-capable model tools remain disabled until exact model-loop integration, conversation binding, cross-process one-use tests, crash/restart reconciliation and forbidden-side-effect tests pass. Issue #88 remains open.

## Global research and live repository revalidation — 2026-12-24

### Research-to-engineering findings

The latest research review adds four important acceptance requirements:

- **Long-horizon project continuity:** preserve project obligations, decisions, dependency state, regression tests and recovery checkpoints across tasks. A transcript alone is not durable project memory. See the 2026 survey, *Long-Horizon Software Engineering Agents: From Tasks to Projects*: https://longhorizonswe.github.io/
- **Independent, multi-layer verification:** SWE-Marathon reports fewer than 30% pass@1 on its 20 long-horizon tasks for the strongest evaluated configuration; tasks require multiple files and complementary correctness signals, not a single final test. See https://www.swe-marathon.org/ and https://arxiv.org/abs/2606.07682
- **Requirements and planning must be evaluated separately:** SWE-RPG evaluates clarification and implementation planning in addition to patches; its study reports 31.5% average resolution across evaluated agents and identifies requirement recovery as a major bottleneck. See https://arxiv.org/abs/2608.09072
- **Least-agency tool authority:** CapScope research shows why typed, task-scoped capabilities should be enforced outside model context and separately per agent. Approval rules themselves must be narrowly scoped and resistant to malicious repository context. See https://arxiv.org/abs/2609.08371 and https://arxiv.org/abs/2610.22987

Apply these findings to M02/M03/M08/M10/M13/M14/M15/M17/M26/M28/M29. Benchmark results are research evidence, not ODEI performance claims.

### Exact-head repository revalidation — 2026-12-24

The following open PR heads were re-read directly and their workflow runs queried by exact head SHA:

| PR | Exact head | Workflow evidence observed | Boundary |
|---|---|---|---|
| #376 durable governed approvals | `2162994c87dbb868658cf371e4edd7a22a2885de` | API CI, API Container Build, Security Scanning: success | Draft/open/unmerged; no live model-tool-loop integration |
| #379 recursive tool schemas | `ee8ab72006eb88d2034006ba1d3ba123c25be6c0` | API CI, API Container Build, Security Scanning: success | Draft/open/unmerged; validation is not authorization |
| #370 MCP org/project scope | `2fff2ea084475fefe72eb71362e295b719baf453` | API CI, API Container Build, Security Scanning: success | Draft/open/unmerged; deployment-owned grant lifecycle still incomplete |
| #381 ODEI smoke route | `3b29d193dcc4ffda155d1a915ca644b0761ea81e` | API CI, Security Scanning, Desktop Release: success | Draft/open/unmerged; script/CI evidence is not live production smoke acceptance |
| #354 TypeScript indexer | `33eb723499d1e0cc3c4785220393e67a478a08e5` | API CI, Security Scanning: success | Draft/open/unmerged; persistent indexing and tenant-aware retrieval remain incomplete |
| #371 module catalogue | `2ca341be9a9b5f6df6e5fa21e8a0c089ad854a90` | API CI and Security Scanning: success; Desktop Release still in progress | Draft/open/unmerged; do not claim desktop matrix completion |
| #367 global research | `90abae064374f13ea4531388bf8ab390129da2b7` | Security Scanning: success | Draft/open/unmerged; this is not API CI or production acceptance |

PR #380's latest head in the prior repository snapshot is `027bb4571ce2e8ce966b429580c8f7da916856a6`; its API CI, Security Scanning and API Container Build had passed. Recheck that head before merge.

### Direct source review: live NEXUS boundary

Mainline `apps/api/odei_api/services/nexus_inspection.py` constructs `GovernedToolRegistry` without an approval consumer and registers attached-excerpt/MCP inspection tools with `approval_required=False`. The registry's approval consumer interface is synchronous and process-local replay tracking remains present. PR #376 initializes the Mongo approval store and expiry-recovery worker, but its patch does not connect that store to the actual `run_nexus_agent` tool-call dispatch.

The PR #376 approval document also lacks `conversation_id`. Add conversation binding before the lifecycle can be accepted. Required next slice: trusted approval issuance, encrypted continuation, durable atomic consume at the dispatch boundary, process-independent replay rejection, independently verified result persistence and crash reconciliation. No write-capable model tool may be registered until those tests pass.

### Inventory and release decision

The proposed canonical inventory remains 30 modules: **4 built foundations, 25 partial, 1 planned**. This is branch documentation; it does not alter mainline. All PRs above remain unmerged at this revalidation. Production remains **NO-GO** pending identity, MongoDB, approval/recovery, sandbox, Companion, authenticated browser, backup/restore, branch protection and rollback acceptance.


## 2026-12-25 M29 classification update

The research-branch row-level count is now **4 built foundations / 26 partial / 0 planned**. M29 moves from Planned to Partial because PR #403 now contains an actual read-only CLI prototype for task records/events, project execution history, approved execution profiles, run detail and run events. It reuses existing authorization and durable cursors. The PR is still Draft, open and unmerged; this is not a mainline implementation or production-acceptance claim. Agents Window, durable background sessions, steering/queue/stop/resume, child-agent management and signed distribution remain open. Protected-main module counts are unchanged.
