# Autonomous Ecosystem Engineering Continuation — 2026-12-28

**Status:** Active coordination register; not a completion certificate.  
**Repository:** `helloinnovators1/odeistudio`  
**Product identity:** ODEI Studio / NEXUS, an African-built AI-native development operating system (AI-DOS).  
**Production posture:** NO-GO until the applicable production-readiness gates are independently evidenced.

## Purpose

Coordinate the remaining planned, partial and in-progress ODEI modules as a parallel engineering programme. This register is intended to prevent duplicate implementation, stale status claims, lost branch work and unsafe cross-module integration. It supplements—not replaces—the canonical module catalog, issue acceptance criteria, PR review requirements and production-readiness documents.

## Repository audit snapshot

A GitHub search on 2026-12-28 returned the first 100 open pull-request results for this repository (the query was capped at 100, so this is a lower bound, not a complete PR count). The results span current security fixes, feature stacks, older compatibility branches and documentation. The open-issue search returned active acceptance work including issues #63, #87, #88, #89, #170 and #269.

The canonical module catalog and roadmap still identify their status snapshots as 2026-12-03 / 2026-11-29. Those dated inventories are useful baseline evidence but are not a verified 2026-12-28 module-count or completion report. Reconcile their status against current main, exact PR heads, issue acceptance criteria and exact-head CI before changing module counts.

### Current evidence anchors

- [Issue #88 — NEXUS governed agent tool loop and automated verification/repair](https://github.com/helloinnovators1/odeistudio/issues/88): end-to-end plan, approval, worker dispatch, durable continuation, patch review/apply, fresh snapshot, test evidence and bounded repair.
- [Issue #87 — durable multi-file companion transactions and crash recovery](https://github.com/helloinnovators1/odeistudio/issues/87): transaction journal, before-images, atomic replacement, rollback, restart recovery and Windows/POSIX parity.
- [Issue #89 — parallel agents, worktrees, durable jobs and resumable sessions](https://github.com/helloinnovators1/odeistudio/issues/89): independent worktrees, conflict resolution, durable worker hosting and resumable sessions.
- [Issue #170 — project deletion, companion lease and GridFS recovery](https://github.com/helloinnovators1/odeistudio/issues/170): deletion fencing, drain, durable companion write barrier, snapshot integrity and restart-safe cleanup.
- [Issue #269 — Actions runs pending with zero jobs](https://github.com/helloinnovators1/odeistudio/issues/269): scheduling/control-plane diagnosis; do not weaken required checks or infer success from an empty job list.
- [Issue #63 — protected-main required checks and review gates](https://github.com/helloinnovators1/odeistudio/issues/63): validate required-check behavior and independent review without bypassing rulesets.

Relevant open implementation candidates observed in the same audit include PR #512 (MCP trust-boundary and URL validation; its recorded API CI, security and container checks passed on the documented head, while DNS-rebinding protection remains a deployment egress gate), #391 (Companion journal root-key validation; its body records API/security/container success and Linux/Windows/macOS package success, but it remains stacked only for the broader #87 acceptance), #394 (a subprocess-exit recovery test stacked on #393, with exact-head API/security/container success recorded in its body), #519 (MongoDB durable NEXUS dispatch ledger, deliberately not wired into the live model/tool loop), #202 (a broad NEXUS feature stack with tenant-scoped MCP grants and a still-incomplete end-to-end live lifecycle), #525 (Companion patch operation validation), #541 (audit metadata validation), #542 (NEXUS execution-capability approval classification), and #543 (monetization and partner ROI documentation). These are examples, not a complete inventory. Some are stacked on other branches and must not be merged directly to main; verify each current head, base branch, dependency and workflow status before relying on it.

## Parallel workstreams and dependency order

| Workstream | Primary scope | Required evidence / blocking dependencies |
|---|---|---|
| NEXUS governed agent lifecycle | Tool registry, capability policy, owner approval, encrypted durable continuation, atomic one-use consumption, worker dispatch, verification, bounded repair and audit | Issue #88 end-to-end journey; cross-worker replay/race/restart tests; no write-capable tool exposure before gates pass |
| Companion transactional writes | Multi-file manifests, hash-bound approval, journal, before-images, atomic staging/commit, rollback and recovery | Issue #87 crash injection at every persistence boundary; Windows/POSIX path and reparse/symlink parity |
| Durable parallel agents | Worktrees, dependency-aware jobs, worker leases, conflict isolation, checkpoint/resume and cancellation | Issue #89 restart/lease/duplicate/concurrency tests; preserve project and tenant fences |
| Repository and execution lifecycle | Snapshot provenance, GridFS intents, project deletion drain, worker fencing and artifact retention | Issue #170; no deletion enablement until all writers and workers are fenced and recovery is proven |
| MCP and external tools | Tenant/subject/project grants, schema binding, quotas, revocation, output trust labels and connection-time egress policy | Existing MCP work must be reconciled; application URL checks do not replace DNS-aware network egress enforcement |
| ODID, tenancy and authorization | Production issuer/audience/JWKS contract, organization membership, project roles, route-by-route isolation and audit | Live staging issuer contract, negative tenant tests, credential lifecycle and independent review |
| MAC and infrastructure providers | Provider-neutral capability discovery, vault references, environment approvals, deployment ledger, receipts, rollback and provider reconciliation | Test provider adapters and failure/replay behavior; Vercel, Namecheap and Bluehost roles must remain distinct and accurately represented |
| MAD and operations | Real telemetry, incident lifecycle, alert delivery, SLOs, operator access and recovery runbooks | Fault-injected alert/incident tests, privacy-safe metrics and on-call/restore drills |
| IDE, desktop and local companion | Full editor/workspace UX, governed chat/approval panel, signed installers, IPC hardening and device compatibility | Authenticated browser E2E, accessibility, visual regression and target-device acceptance |
| CI, security and release engineering | Exact-head workflows, dependency remediation, branch rules, required-check correctness and supply-chain controls | No bypass; resolve zero-job scheduling separately from code failures; independent review |
| Monetization and partner finance | Plans, entitlements, usage metering, billing ledger, partner agreements, ROI statements and regulated-PSP payout adapters | PR #543 is documentation only; inspect existing billing code before implementation; no custody or live money movement without legal/provider/finance gates |

Workstreams may proceed concurrently when their code ownership and dependency boundaries do not conflict. Shared files and stacked feature branches must be serialized or explicitly reconciled to avoid lost updates and incompatible assumptions.


## Exact-head CI reconciliation — 2026-12-28

The following statuses were fetched from GitHub for the PR heads at this audit. These are point-in-time observations; re-fetch before merge/release decisions.

| PR | Exact head | Workflow evidence observed | Remaining caveat |
|---|---|---|---|
| #512 MCP catalogue/schema/transport hardening | `48d877d8ddf23d75160c45c209d1366ba0f981e5` | API CI, Security Scanning and API Container Build: success | DNS rebinding and connection-time private/link-local/metadata egress enforcement remain deployment network-policy gates. |
| #519 durable NEXUS dispatch ledger | `2cfc21bcf248960b5690b2a562ce4b386ed37e85` | API CI, Security Scanning and API Container Build: success | Persistence primitive only; not integrated into the stateless live model/tool loop or authenticated approval UI. Keep write tools disabled. |
| #525 companion patch validation | `8a15be50465cf04a8a7f1056321a800ee697ada4` | Push-triggered API CI and Security Scanning: success | PR is stacked on the DOMPurify security branch; no PR-triggered run was returned for the inspected head. Confirm inherited web/desktop acceptance and dependency stack before integration. |
| #328 desktop + Monaco security remediation | `31568abf61be04d34859a66c9b410a162c3b89c0` | Exact-head API CI `52387607385` running; Security Scanning `52387607366` has all four dependency/secret audits passing with CodeQL in progress; Desktop Release `52387607283` Linux/Windows in progress and macOS queued | A Vitest/Node test-discovery defect on prior head `ed57ad3` was fixed by renaming the Node test file and updating the test script. Do not claim exact-head green until all jobs finish; production bundle and browser sanitizer proof remain required. |
| #541 audit metadata validation | `5b27727de5d270b2820b6079b6ef1e87605b7af4` | API CI, Security Scanning, API Container Build and Desktop Release: success | Release publication was skipped as expected for a PR. |
| #542 execution-capability approval classification | `a8076ae0e7e99c971e9c6583f9ff5025bf28f25e` | API CI, Security Scanning, API Container Build and Desktop Release: success | This preserves the stateless read-only boundary; it does not complete durable dispatch integration. |
| #543 monetization / partner ROI | `61d1307c848d9c4dae513c6655d12a6f3247a56d` | Documentation PR | Proposal only; no billing, wallet, ROI engine or payout implementation. |
| #544 ecosystem continuation register | `7340c436c19494f5f943fabf71a12da260025cd3` | Latest push Security Scanning pending with zero jobs; prior PR run on `c2cb431` failed Web dependency audit and Windows/Linux Desktop Release | Failures are inherited-base blockers: web audit reports vulnerable DOMPurify through Monaco; desktop packaging fails at `patch:node-gyp` with an unsupported installed `install.js` layout. The docs-only PR does not modify either dependency or patch script. |

A passing workflow is not equivalent to issue acceptance, independent review, protected-main merge, staging acceptance or production readiness. Stacked branches must be reconciled against their dependency chain before integration.

## Engineering operating rules

1. **Mainline is the integration baseline.** Start new work from current `main` unless a documented feature-stack dependency requires otherwise. Record the exact base SHA.
2. **One owner per conflicting path.** Do not create parallel PRs that edit the same security-critical file without coordinating the base and intended replacement.
3. **Preserve unique work.** Compare commits and changed files before closing, superseding, rebasing or deleting any branch/PR. Do not force-push shared work.
4. **Fix code with tests.** Each behavioral change includes focused regression tests, failure/denial/boundary cases and applicable integration tests.
5. **Verify exact heads.** Report CI only for the exact current head SHA. Queued, pending, cancelled, skipped or zero-job runs are not passes.
6. **Update canonical docs with behavior.** Synchronize API contracts, module catalog, roadmap, security notes and runbooks when implementation changes. Keep dated historical snapshots clearly labeled.
7. **Keep modules honest.** Planned, partial, merged, CI-verified, staging-accepted and production-ready are distinct states.
8. **No silent security downgrade.** Preserve tenant isolation, explicit consent, approval, audit, sandboxing, egress restrictions and privacy boundaries.
9. **No secret or production mutation.** Do not expose or rotate credentials, change production traffic, mutate production databases, or alter live infrastructure from a code-only task.
10. **No uncontrolled financial activity.** Do not initiate real-money transfers, issue stored value, custody funds, promise investment returns or activate regulated financial services. Partner ROI calculation and payout automation require signed agreements, verified beneficiaries, supported licensed providers, reconciled funds and jurisdiction-specific legal/finance approval.
11. **No automatic protected-main merge.** Open/update PRs and remediate checks autonomously; protected-main merge remains subject to the repository's independent review and required status checks.
12. **Report blockers, not guesses.** If a dependency requires unavailable account settings, secrets, device access, legal approval, external provider onboarding or GitHub Support, document the exact blocker and continue independent work.

## Immediate execution order

1. Reconcile active PR heads and exact-head workflow states; identify superseded or conflicting branches without deleting unique work.
2. Prioritize NEXUS approval-to-dispatch/recovery and companion transactional-write safety because they gate autonomous write capability.
3. Continue parallel-job, project lifecycle and GridFS recovery work without enabling destructive project deletion.
4. Close MCP grant, schema, output-trust and network-egress gaps before broad external-tool exposure.
5. Advance ODID staging, MAC/MAD operational integration, provider adapters, desktop/browser acceptance and accessibility in parallel where independent.
6. Build monetization foundations only after inspecting existing billing/usage/entitlement code; keep the partner finance proposal in PR #543 separate from implemented payment capability.
7. Refresh the module catalog and production-readiness report from verified merged code and exact-head evidence; never infer progress from PR titles.

## Completion reporting template

For every workstream, record:

- **Implemented:** exact files and behavior present on the branch or mainline.
- **Tests:** commands/jobs, results and exact commit SHA.
- **Open gaps:** acceptance criteria not yet satisfied.
- **Dependencies:** named provider/account/device/legal/review dependency.
- **Next action:** smallest safe, independently actionable increment.
- **Release state:** draft PR, review-ready, merged, staging-accepted or production-accepted.

**This register records the coordination approach and audit findings only. It does not claim that the listed modules are complete, that all branches have been reconciled, or that production is ready.**


## CI failure diagnosis — PR #544

Exact-head logs for `c2cb43101a82ab09069d154f9f1f4e791633dd38` identify two pre-existing base-branch issues, not failures in the documentation changes:

1. **Web dependency audit:** `npm audit --audit-level=high` reports two advisories (one moderate, one high); the high advisory is a transitive DOMPurify dependency beneath Monaco. The remediation is already represented in security-fixed feature branches (including #512/#541/#542), but is not present on the `main` base used by this docs-only PR. Do not suppress the audit; integrate the security override through its own reviewed PR.
2. **Desktop packaging:** Windows and Linux fail at `npm run patch:node-gyp` with `Unsupported node-gyp install.js layout; refusing an unsafe partial patch`. The script on `main` recognizes the legacy stream layout but not node-gyp 13.2.0+'s native async-iterator tar extraction layout. Existing PR #328 is the correct current-main-based remediation candidate: it adds a version-aware no-op path for the upstream 13.2.0+ implementation, pins root and nested node-gyp to compatible versions, and includes regression fixtures. Its latest head `e94d26eca83ed33647a7b45dd65a2bfa30792102` has API CI and Security Scanning passed; Linux and Windows packaging passed, while the cancelled macOS job has been rerun and is queued. PR #525 contains a related branch-stacked patch but is not a replacement for validating #328's current-main path. Do not broaden the patch with a permissive fallback.

**Additional Monaco runtime caveat:** Monaco 0.58.0 bundles DOMPurify 3.4.17 in its own distributed code. An npm override can change the dependency graph and make `npm audit` green without changing the vendored sanitizer that Monaco executes. Therefore #328's npm audit remediation must be followed by artifact-level verification of the actual Monaco bundle and browser sanitization tests. Issue #175 now records this separate requirement.

The #544 documentation PR remains useful but is not CI-green on its current base. The two failures must be fixed in their own code changes and then the documentation PR revalidated on a clean, current base. No workflow was disabled, bypassed or marked successful.


## PR #328 follow-up — test-runner fix and live validation — 2026-12-28

PR #328 advanced from `ed57ad3df391f84553c2de0d2d73db795ace80f9` to `31568abf61be04d34859a66c9b410a162c3b89c0`.

- The prior Web test job ran 138 Vitest assertions successfully and the Node-native sanitizer test itself passed, but Vitest also collected the Node-native `.test.mjs` file and failed with "No test suite found".
- Corrected the collision by renaming the Node test to `patch-monaco-dompurify.node-test.mjs`, invoking it explicitly with `node --test`, and deleting the old Vitest-discovered path.
- Exact-head API CI `52387607385`: web, Python matrix and MongoDB integration jobs running; production-smoke and desktop-security jobs passed.
- Exact-head Security Scanning `52387607366`: Web/Python/Desktop dependency audits and secret scanning passed; CodeQL running.
- Exact-head Desktop Release `52387607283`: Linux and Windows package jobs running; macOS queued.
- The new head is not yet green. Continue polling the exact head and inspect any failing job logs. The shipped Monaco bundle still needs a positive artifact assertion proving the executed sanitizer uses DOMPurify 3.5.2+ and browser sanitization tests.

This update does not authorize a protected-main merge or production deployment.


## PR #328 live CI progress — 2026-12-28

On exact head `31568abf61be04d34859a66c9b410a162c3b89c0`:
- API CI Web job passed, including the Node-native sanitizer patch tests, web build and all 27 Playwright tests.
- Ubuntu Python 3.10 and 3.12, MongoDB integration, desktop-security and production-smoke jobs passed.
- Windows Python 3.10 and 3.12 were still running at latest poll.
- Security Scanning passed all five jobs (CodeQL, Web/Python/Desktop dependency audits and secret scanning).
- Desktop Release Linux packaging passed; Windows was running and macOS queued.

The Vitest/Node test-discovery correction is validated. The full matrix and shipped-bundle sanitizer proof are still outstanding; keep PR #328 draft/unmerged.


## PR #328 API matrix completion — 2026-12-28

All eight API CI jobs on exact head `31568abf61be04d34859a66c9b410a162c3b89c0` have completed successfully, including the Web suite (27 Playwright tests plus Node-native sanitizer patch tests), Linux/Windows Python 3.10/3.12, MongoDB integration, desktop-security and production-smoke. Security Scanning also passed all five jobs. Desktop Release remains incomplete: Linux passed; Windows is packaging; macOS is queued. Keep #328 draft pending the remaining platform jobs and shipped-bundle sanitizer proof.


## Fresh parallel-program continuation — 2026-12-28 21:28 UTC

### PR #328 — current security/desktop baseline

Exact head: `31568abf61be04d34859a66c9b410a162c3b89c0`.
- Push API CI `52387599543`: success.
- Push Security Scanning `52387599323`: success.
- PR API CI `52387607385`: all eight jobs succeeded, including Web build, Node-native sanitizer tests and 27 Playwright tests, Linux/Windows Python 3.10/3.12, MongoDB integration, desktop security and production smoke.
- PR Security Scanning `52387607366`: all five jobs succeeded (CodeQL, Web/Python/Desktop dependency audits and secret scanning).
- PR Desktop Release `52387607283`: Linux and Windows package jobs succeeded; macOS job `162043739663` remained queued at the latest poll. Do not claim the three-platform matrix complete until macOS passes.
- Still required: positively verify the actual production bundle's Monaco runtime sanitizer and exercise that exact sanitizer path in browser regression tests. Issue #175 remains open.

### PR #543 — monetization to implementation contract

- PR #543 now contains `docs/PARTNER_FINANCE_ENGINEERING_SPEC.md`, indexed from `docs/INDEX.md`, committed at `09c6c912870e0a1758f0eaac0099a2717f404b70`.
- The new specification defines tenant-scoped partner/agreement/contribution records, immutable balanced journals, deterministic integer-money calculations, statement snapshots, beneficiary references, payout state machines, outbox/idempotency, role separation and a test/rollout matrix.
- Repository service inventory inspection did not identify an existing partner-finance/billing/payout service in the inspected API services directory. This remains a proposed new subsystem; no such feature is claimed implemented.
- Security Scanning push/PR runs `52389150835`, `52389157347` and `52389160640` were pending/in progress at the latest poll. No pass is claimed.
- PR #543 is stacked on PR #328's remediation branch; required order is #328 first, then retarget #543 to main and rerun checks.

### PR #544 — continuation register

- PR #544 is also retargeted to PR #328's remediation branch to avoid validating its documentation against the known vulnerable/unsupported mainline dependency baseline.
- Its previous security failure and queued desktop run predate this base adjustment. No fresh post-adjustment pass is claimed yet; a fresh push/check run is required.
- Merge order remains #328 before #544; retarget to main after #328 is merged and rerun all required checks.

### Additional issue updates

- Issue #88 records current #519 durable-dispatch and #542 execution-tool approval-classification evidence, while explicitly keeping the live approval/dispatch/recovery lifecycle blocked.
- Issue #64 records that 27 Playwright tests pass on #328 but authenticated journeys, accessibility and visual-regression acceptance remain incomplete.
- Issue #175 records the current CI state and keeps the shipped-bundle sanitizer proof as a separate mandatory gate.

These are repository/CI updates only. No protected-main merge, production deployment, production database mutation, financial collection, beneficiary onboarding or live payout occurred.



## Latest autonomous continuation delta — 2026-12-28 (evening)

This section supersedes earlier point-in-time rows above where their exact heads or workflow states differ.

### Security dependency correction
- PR #328's latest branch includes a direct `dompurify: ^3.5.2` dependency and matching lockfile entry, in addition to the Monaco vendor replacement script. The lockfile now resolves `node_modules/dompurify` to 3.5.2.
- The same dependency/lock correction was carried into the stacked #543, #544 and #546 branches so their own push audits do not keep evaluating the stale Monaco dependency graph.
- This is a remediation candidate, not yet an accepted audit pass on the latest head. Exact-head Security Scanning/API CI runs were queued or pending when recorded below. Do not suppress `npm audit` or treat an earlier branch's result as proof for a newer commit.
- PR #328's prior exact-head Desktop Release run `52387607283` subsequently completed Linux, macOS and Windows packaging successfully. Its newer dependency-lock head is being revalidated in fresh workflows.

### New parallel implementation candidates
- [PR #545 — NEXUS runtime approval-boundary regression](https://github.com/helloinnovators1/odeistudio/pull/545): adds a test against the live `run_nexus_agent` path proving an unapproved execution-capability call stops before the handler, audit side effects and a second provider request. Exact head `17c1548f55dbaaaa5afa0cc1f765c47490dc4e39`; API CI, Security Scanning and API Container Build passed on that exact head. Test-only; it does not complete durable approval issuance, continuation, dispatch-time consumption or recovery.
- [PR #546 — deterministic partner-return calculator](https://github.com/helloinnovators1/odeistudio/pull/546): adds a pure calculation primitive using integer minor units, versioned immutable snapshots, basis-point arithmetic, caps and strict validation. It is stacked on #543. It does not create balances, collect funds, issue payables or execute payouts. The branch's latest dependency-alignment commits require fresh exact-head validation.

### Current safety gates
- Keep NEXUS write-capable tools disabled until authenticated owner approval, encrypted durable continuation, atomic one-use dispatch consumption, restart recovery and end-to-end worker verification are integrated and tested together.
- Keep partner finance in calculation/simulation scope until agreements, reconciled settled inputs, double-entry accounting, legal/tax review, licensed provider approval, beneficiary verification and operational controls are accepted.
- Keep protected-main merge, production deployment, production database mutation, secret rotation and live money movement behind their respective independent safeguards.

### Latest exact-head validation queue
- PR #328 latest dependency-alignment head: `e3a2eeea777a7af670cf2f1403c9ce20da8b4aaf`; push API CI and Security Scanning pending, PR API CI/Security/Desktop Release queued at the time of this update.
- PR #543 dependency-alignment head: `223007e4668ceb3657b2e4df22cc856b428b9b29`; push API CI/Security and PR API CI/Security queued or pending.
- PR #544 dependency-alignment head: `491950f3d368f2fb542a99d1fe4b0336f56bf411`; push API CI/Security and PR API CI/Security queued or pending.
- PR #545 exact head above: API CI, Security Scanning and API Container Build passed.
- PR #546 dependency-alignment head: `76e32a7c4a226beaf2b1cedaa8907eeaf9099cea`; push API CI/Security pending; PR checks for the earlier pre-alignment head are not evidence for this newer head.

Re-fetch all runs before changing any row to passed. Pending, queued, cancelled and empty-job runs remain non-passing states.


## Latest exact-head validation delta — 2026-12-28

- PR #328 head `e3a2eeea777a7af670cf2f1403c9ce20da8b4aaf`: PR API CI and Security Scanning passed. Linux and Windows Desktop Release jobs passed; macOS remained queued at the latest job poll. Actual Monaco production-bundle sanitizer verification and browser exercise remain open under issue #175.
- PR #543 head `223007e4668ceb3657b2e4df22cc856b428b9b29`: PR API CI and Security Scanning passed. Push-event checks fail on the isolated head because its web package scripts reference the Monaco patch script supplied by the stacked #328 base; retain this distinction and do not suppress the failures.
- PR #544 head `3d6858e55d15c68ecefead687b23bf708e94fc41`: PR API CI and Security Scanning passed. Its push-event checks likewise need to be interpreted separately from merge-context validation.
- PR #525 head `889876f927aea6d63b10c6c1ed67a62466a36ab5`: added canonical lowercase SHA-256 workspace-root validation across journal prepare, pending lookup and receipt lookup. Exact-head API CI `52392737338` and Security Scanning `52392737300` passed. PR remains dirty against its older base branch; do not merge. Crash recovery, rollback, reparse-point and platform fault-injection acceptance remains open.
- PR #546 head `373f4390fe6e0ae10b8c3cc902ad0de0a0fd0c9e`: added zero-share, zero-cap and immutable/reproducible snapshot tests. Fresh PR API CI `52393815382`, Security Scanning `52393815443` and API Container Build `52393815412` were queued/in progress at the latest poll; no result is claimed until complete. The previous web failure was caused by the earlier merge context missing `apps/web/scripts/patch-monaco-dompurify.mjs`; the PR has since been retargeted to #328's remediation base and requires fresh validation.
- PRs #328, #543, #544, #525 and #546 remain open/unmerged. NEXUS write-capable tools remain disabled pending integrated durable approval/dispatch/recovery acceptance. Partner finance remains calculation-only/simulation-only. No protected-main merge, production deployment, production database mutation, secret rotation or live money movement occurred.



## Autonomous continuation delta — 2026-12-28 (latest)

This section supersedes earlier point-in-time status rows where exact heads or workflow states differ.

### Desktop / Monaco remediation — PR #328
- Exact head: `e3a2eeea777a7af670cf2f1403c9ce20da8b4aaf`.
- Push API CI `52391524674` and Security Scanning `52391524849` passed.
- Desktop Release run `52391524721`: Linux `162087372312`, Windows `162087316941`, and the retried macOS job `162087314721` all completed successfully.
- This closes the three-platform packaging retry gap for this run. It does **not** close issue #175's separate requirement to prove the actual production Monaco bundle executes the patched DOMPurify runtime and exercise that exact path in browser regression tests.
- PR remains draft/open/unmerged.

### MCP runtime egress — PRs #547 and #548
- PR #547 exact head `97dd7b5dcb69ada539e8587d2b9b85685ab557e0`: strict validation of every supplied model argument against the exact discovered MCP schema before remote dispatch. Exact-head push/PR API CI, Security Scanning and API Container Build passed.
- PR #548 exact head `672647c05d714123fecd95f8836a52250b8287d8`: stacked follow-on requiring `NEXUS_MCP_EGRESS_PROXY_URL` for production-created MCP clients when MCP servers are configured. It fails closed when missing, accepts only credential-free HTTPS proxy URLs, disables redirects and ambient proxy environment behavior, and adds regression tests for missing/malformed/valid configuration.
- PR #548 push API CI and Security Scanning were pending at the latest check; PR API CI and API Container Build were in progress and PR Security Scanning queued. Re-fetch before recording any pass.
- **Critical remaining gate:** a required proxy URL does not prove proxy behavior. Before enabling MCP in production, independently configure and test public-destination allowlisting, DNS-rebinding-resistant resolution/connection pinning, private/loopback/link-local/metadata denial, IPv4/IPv6 parity, and redirect/CONNECT policy at the actual proxy/network layer. PR #548 is a fail-closed prerequisite, not a complete SSRF acceptance certificate.

### Parallel programme state
- PR #525 remains draft/open and non-mergeable against its current stacked base; exact-head API CI and Security Scanning passed, but crash/restart recovery, rollback, reparse-point and platform fault-injection acceptance remains incomplete.
- PR #546 remains draft/open and unmerged; its deterministic calculator is calculation-only and does not create balances, payables, wallets or payouts.
- PRs #543/#544 remain draft/open and unmerged; their current exact heads must be re-fetched before any merge/release decision.
- PR #200 remains open/draft/unmerged. Its dispatch dependency gate is on the PR branch, not protected `main`; project deletion remains disabled.
- PR #519/#526/#527/#542/#545 provide durable-ledger, startup/recovery and approval-boundary components/tests, but the actual authenticated owner-approval → encrypted continuation → atomic one-use dispatch → restart-safe worker → verify/repair lifecycle remains unintegrated. Keep all write-capable NEXUS tools disabled.
- No protected-main merge, production traffic change, production DB mutation, secret rotation, external financial collection or live payout occurred.

Continue refreshing exact-head evidence and working independently on the remaining module gaps. A passing CI matrix, draft PR or component primitive is not equivalent to issue acceptance or production readiness.


### Companion journal follow-up — PR #525
- Exact head advanced to `322b22a9b66ac14bb04db5189cfef52c6f4627d6`.
- Pending recovery reads now revalidate persisted patch manifests using the same strict path, operation, hash, UTF-8 and aggregate-size checks as initial journal preparation.
- Receipt reads fail closed on malformed JSON or non-object values; receipt writes reject non-object and non-finite/non-JSON content.
- Regression tests cover tampered traversal manifests, malformed receipts and NaN.
- No workflow run was returned for this exact head at the latest check; no CI pass is claimed. PR remains draft/open and non-mergeable against its current stacked base. Broader crash/restart, rollback, reparse-point and platform fault-injection acceptance remains open.



## Autonomous programme verification refresh — 2026-12-29

This section supersedes earlier point-in-time workflow rows above where exact heads differ. Status was re-fetched from GitHub for the exact PR head SHAs listed below.

### Exact-head workflow evidence

| PR | Exact head | PR-event workflow result | Interpretation / remaining acceptance |
|---|---|---|---|
| #328 desktop / Monaco remediation | `e3a2eeea777a7af670cf2f1403c9ce20da8b4aaf` | API CI: success; Security Scanning: success; Desktop Release: success | CI and Linux/Windows/macOS packaging accepted for this head. Issue #175's actual shipped Monaco sanitizer/runtime proof remains separate. Keep draft until the remaining artifact/browser proof and review are satisfied. |
| #543 monetization / partner finance | `58d717d44544e5fabb1b1303c8072ba364ff9320` | API CI: success; Security Scanning: success | Documentation and proposed finance architecture only. No billing, live ledger, custody or payouts. The branch now also contains an external partnership prospectus; see `docs/ODEI_ECOSYSTEM_PARTNERSHIP_PROSPECTUS.md`. |
| #544 continuation register | `02041f7d7764de3f2d012db26f8e30fdc076c586` | API CI: success; Security Scanning: success | Register is a coordination document, not a module completion certificate. |
| #547 MCP argument validation | `97dd7b5dcb69ada539e8587d2b9b85685ab557e0` | API CI: success; Security Scanning: success; API Container Build: success | Strict discovered-schema validation is covered. Does not satisfy network egress enforcement. |
| #548 MCP egress proxy requirement | `672647c05d714123fecd95f8836a52250b8287d8` | API CI: success; Security Scanning: success; API Container Build: success | Application now requires an explicit HTTPS proxy configuration. Actual proxy/network enforcement (DNS rebinding, destination filtering, metadata/private-address denial, IPv4/IPv6 and CONNECT policy) remains unproven and blocks production MCP enablement. |
| #549 repository-index secret scanner | `8dff782f6cb212950be6399567decdeebccde917` | API CI: success; Security Scanning: success; API Container Build: success | Additional credential-pattern exclusion tests pass. This remains defense-in-depth, not a substitute for repository secret scanning or credential incident response. |
| #550 governed-tool finite JSON validation | `ad077706282b2697b06ad418e018712ae43e52cc` | API CI: success; Security Scanning: success; API Container Build: success | Non-finite values are rejected before governed dispatch/digest use. Does not enable write-capable tools. |
| #551 collapsible workspace navigation | `e2b00c9c4319997dd1387e778ff0954463e44f26` | API CI: success; Security Scanning: failure; Desktop Release: failure | Failure jobs were the known inherited Web DOMPurify audit and Linux/Windows node-gyp packaging steps. PR has been retargeted to #328's remediation branch; new exact-head checks are required after the base change. |
| #552 persistent IDE editor text size | `4e900fa2d5af3bc2818cb2ce01c741835dee9713` | API CI: success; Security Scanning: success | One bounded Settings preference; full Settings acceptance remains open. |
| #553 persistent IDE word wrap | `c1b6e9e1a309e029094b9e26c063348a8ac59b26` | API CI: success; Security Scanning: success | One bounded Settings preference; full Settings acceptance remains open. |
| #554 monetization / partner finance duplicate candidate | `3d505cdf5d0ab0bbff9d78f571769f8061071a5a` | Security Scanning: failure (Web dependency audit); no green exact-head result | Appears to duplicate the monetization/engineering-spec scope already developed in #543. Compare complete file diffs and preserve any unique work before deciding whether to close or consolidate. Do not claim green. |

A workflow result is tied to its exact commit and event. Retargeting a PR changes the merge context; prior green checks are not evidence for the new base. PR #551's previous failure is not a feature-code failure, but its new merge-context workflows must still pass.

### Current parallel execution priorities

1. **NEXUS governed write lifecycle (critical):** finish the real model/tool-loop integration of authenticated owner approval, encrypted continuation, organization/project/conversation/issuer/subject binding, atomic one-use approval consumption at dispatch, restart-safe worker recovery, and end-to-end verification. Existing ledger and boundary PRs are components, not acceptance. Keep write-capable tools disabled.
2. **Companion transactional writes (critical):** continue issue #87's multi-file journal, before-image, atomic commit/rollback, process-death recovery and Windows/POSIX fault-injection matrix. PR #525's strict input validation does not complete transaction recovery.
3. **Project and artifact lifecycle (critical):** continue issue #170's deletion fencing, active-writer drain, companion lease barrier, GridFS integrity and restart-safe cleanup. Destructive project deletion remains disabled until all writers and workers are fenced.
4. **Parallel agents and durable jobs:** continue issue #89's independent worktrees, conflict isolation, durable worker hosting, cancellation/revocation races, checkpoint/resume and parent aggregation.
5. **MCP trust and network controls:** combine schema/argument hardening with tenant grants, revocation, output trust labels and a separately verified egress proxy/network policy. A configured proxy URL is not an SSRF security proof.
6. **ODID and tenant authorization:** complete actual staging issuer/audience/JWKS/client configuration and negative cross-tenant tests; no production identity claim from static contracts alone.
7. **MAC / provider compatibility:** implement provider-neutral adapters and test harnesses while keeping registrar/DNS, frontend hosting, API/worker hosting, storage and identity roles distinct. Vercel, Namecheap and Bluehost compatibility claims require per-provider test evidence.
8. **MAD operational readiness:** add real telemetry and alert lifecycle acceptance, operator authorization, fault injection, recovery drills and privacy-safe observability.
9. **IDE, desktop and accessibility:** continue authenticated browser journeys, settings persistence, keyboard/axe coverage, responsive visual baselines, signed packaging and target-device tests.
10. **Monetization / partner finance:** advance pure calculation and synthetic-ledger foundations only after reviewing current billing/usage/entitlement code. Do not accept funds or execute partner payouts without legal, accounting, licensed-provider, beneficiary and security gates.

### Immediate evidence-based actions completed in this refresh

- Re-fetched the exact PR heads and PR-event workflows for #328, #543, #544, #547–#553 and #554.
- Retargeted #551 onto #328's remediation branch because its failed Security/desktop jobs were the inherited DOMPurify and node-gyp baseline defects; fresh checks are still required.
- Added `docs/ODEI_ECOSYSTEM_PARTNERSHIP_PROSPECTUS.md` to #543 and indexed it. It is intended for external prospective partners and is distinct from the shorter participation/onboarding brief.
- No PR was merged, no production traffic or database was changed, no credentials were rotated, no external funds were collected and no live payment was initiated.

### Status language

Use the following states consistently: **planned**, **in progress**, **implemented on a branch**, **exact-head CI-verified**, **reviewed**, **merged to protected main**, **staging-accepted**, and **production-accepted**. These states are not interchangeable. This refresh does not certify the ecosystem as complete or production-ready.


## Additional parallel engineering commits — 2026-12-29

### Partner finance calculation hardening — PR #546
- Extended the deterministic partner-return calculator's input validation to the signed 64-bit minor-unit range used by BSON/SQL-compatible persistence.
- Bounded the combined deductions aggregate before storing it in the immutable result snapshot.
- Added regression coverage for a single out-of-range amount, aggregate deduction overflow, and the maximum valid signed 64-bit amount.
- Clarified the currency contract: the calculation primitive checks a three-letter uppercase token; callers must validate ISO 4217 membership and supply amounts at the currency's minor-unit exponent. The primitive performs no conversion or currency metadata lookup.
- Latest head: `d97fac35d24ef1c9c0a7498993828c1569672b6b`. API Container Build is in progress; Security Scanning jobs have materialized but remain queued; API CI is still pending with zero jobs. No exact-head pass is claimed.

### MAD alert timestamp regression coverage — PR #532
- Added parameterized tests for naive/aware combinations of `oldest_queued_at` and `observed_at`, preserving the established rule that timezone-naive ISO timestamps are interpreted as UTC.
- Latest head: `560711966cce84e3bb39d1b743c7212ce64d5a07`. API Container Build passed; API CI has eight jobs created and is running; Security Scanning has two jobs passed and remaining jobs queued/running. No full exact-head pass is claimed.

### CI scheduling issue — #269
- Added the PR #546 exact-head run/job observation to the open CI scheduling issue. The latest poll showed a pending API CI run with zero jobs, queued Security Scanning jobs, and an active API Container Build. This is a scheduling observation, not a code failure or a pass.

### Programme controls
- Both code changes remain on their existing PR branches and unmerged.
- No production services, databases, credentials, payment providers or deployment traffic were changed.
- Keep the existing gates: exact-head checks, review, integration, and production acceptance are separate states.


## Companion journal state-transition hardening — 2026-12-29

PR #525 received an additional write-ahead journal integrity fix:

- `DurableWorkspaceJournal.finish()` now validates transaction ID type and length before database access.
- The SQL state transition now permits only `pending` → (`committed` | `recovered` | `conflict`). Existing terminal records are immutable through this API; a conflict receipt cannot be rewritten as a success receipt by calling `finish()` again.
- Parameterized tests cover all terminal states and invalid/oversized transaction IDs.
- Latest PR #525 head: `6685f21e6247cd212af581c08f459fb4715ef65a`. Fresh push API CI run `52464774530` and Security Scanning run `52464774515` exist but have not materialized jobs at the latest poll. No exact-head pass is claimed. PR remains draft/open/unmerged and GitHub reports `mergeable=false` against its stacked base.

This is a journal API state-transition safeguard, not proof of complete companion recovery acceptance. Continue requiring real crash/restart, rollback, Windows/POSIX and integrated native-handle tests before enabling governed writes.


## MAC targeted worker retry-exhaustion parity — 2026-12-29

PR #529 identified a lifecycle inconsistency between the two worker claim APIs. `claim_next()` already terminalized expired running attempts when the retry ceiling was reached; targeted `claim()` only rejected the next claim, leaving the expired record stuck in `running`. The targeted path now performs the same atomic terminal transition (`failed`, lease cleared, `verified=false`, terminal timestamp and bounded reason) before returning the retry-limit conflict. A regression test covers the expired targeted attempt at `max_attempts=1`.

Latest PR #529 head: `b8e53aa5a99a6e72ec3c1b3addeac05fe46a2b5c`. Push API CI `52465142098` and Security Scanning `52465142062` are pending; no jobs materialized at latest poll. No exact-head pass is claimed. No provider call or deployment was performed.


## NEXUS recovery candidate-ID validation — 2026-12-29

PR #527 received an additional fail-closed validation in `MongoGovernedToolApprovalStore.recover_expired_dispatches()`: a recovery candidate's persisted `_id` must match the exact 32-character lowercase hexadecimal approval identifier format before tenant/project fencing and compare-and-set mutation. The MongoDB corruption integration fixture now includes a malformed string ID with otherwise valid organization, project, version and expired lease fields; the valid candidate in the same batch must still be marked `uncertain`, malformed candidates remain untouched, and the call surfaces an operator-review warning.

Latest PR #527 head: `598be83ea18e8d489260f471a4e2a3a442074ace`. API CI push run `52465386815` is pending and has not materialized jobs at latest poll. No exact-head pass is claimed. PR #527 remains draft/open/unmerged and stacked on the approval-ledger lifecycle branch. This is recovery-ledger hardening only; the real NEXUS model/tool-loop approval dispatch remains incomplete and write-capable tools remain disabled.


## Monetization documentation consolidation — 2026-12-28

### PR #554 and #543 overlap review

- PR #554 (`3d505cdf5d0ab0bbff9d78f571769f8061071a5a`) is the main-based comprehensive strategy/specification candidate. It has expanded portfolio monetization, six partner support categories, onboarding, ROI/revenue-share/financing distinctions, partner and finance dashboards, accounting, compliance, unit economics, phased delivery and a detailed engineering contract.
- PR #543 (`ce1baed13da9f5838cd53cba0dc1827391855d60`) contains the distinct external-facing `ODEI_ECOSYSTEM_PARTNERSHIP_PROSPECTUS.md`, which was not present in #554, plus additional research material in its strategy/specification files. The two strategy files are overlapping but not byte-equivalent or demonstrably interchangeable; do not close #543 or discard its unique research until a section-level reconciliation is completed.
- Created draft PR #555, based on #554, to port the unique partner-facing prospectus and add it to `docs/INDEX.md`. This isolates the distinct outward-facing artifact from the overlapping strategy/specification files.
- PR #555 latest head: `9cd9f8b4991a9b5a274a3add576834719da9b368`; changed files are only `docs/INDEX.md` and `docs/ODEI_ECOSYSTEM_PARTNERSHIP_PROSPECTUS.md`. It is stacked on #554 and is not mergeable independently of its base.
- Exact-head workflow snapshot for #555: After the base retarget and final index clarification, fresh PR Security Scanning `52471314364` and push Security Scanning `52471305628` were pending; no completed result was available. The earlier PR Security Scanning `52471121921` failed Web dependency audit against the pre-retarget merge base; its log identified DOMPurify <=3.4.18 through Monaco. That run does not validate the new base. No completed result or API CI run was returned at the time of inspection. Do not claim CI green.
- No partner funds, payment provider, wallet, payout, production database or deployment was touched. The prospectus remains a discussion document, not an investment offer or payment request.

### Next consolidation action

Complete a section-level diff of #543's strategy and engineering specification against #554. Port only genuinely unique research or contract requirements onto the #554 line with source/provenance preserved; then decide whether #543 can be closed as superseded. Keep #543 open until that review and #555's dependency chain are complete.


### Finance documentation stack — latest source and CI clarification

- PR #554 latest head is `ac9cf076191e60c92f91a11577867a7ff16acb34`, based on #328's remediation branch. It now includes the Uganda-first compliance diligence, provider qualification and pricing validation additions in the strategy, plus detailed agreement, contribution, ledger, FX, beneficiary, payout, webhook and recovery invariants in the engineering specification.
- PR #554 push Security Scanning run `52471583013` was pending with no jobs materialized at the latest poll. No exact-head result is claimed.
- PR #555 remains head `9cd9f8b4991a9b5a274a3add576834719da9b368`, based on the #554 branch. Its previously completed Security Scanning run `52471314364` failed the Web dependency audit, but the downloaded job log shows it checked out stale merge commit `fd1a63f` with the old #554 base head `3d505cdf5d0ab0bbff9d78f571769f8061071a5a`. It therefore does not validate the subsequently retargeted/advanced #554 dependency chain. A fresh post-base-update merge-context check is still required; do not mark #555 green or treat the stale failure as proof of the new base's status.
- The #555 Security Scanning run did pass Desktop/Python dependency audits, secret scanning and CodeQL; only Web dependency audit failed on that stale merge context. Desktop Release from the earlier run was still queued/running at the last observed poll.
- #543 remains open as the source branch while #554/#555 complete review and exact-head validation. No unique strategy or prospectus content was discarded. No finance implementation or live money movement is claimed.


## Exact-head CI refresh — 2026-12-28

The following current PR heads were re-queried after the previous programme update:

- **PR #527** `598be83ea18e8d489260f471a4e2a3a442074ace`: PR API CI `52465394125`, Security Scanning `52465394282` and API Container Build `52465394076` all completed successfully. This closes the pending Web job from the prior poll. Recovery candidate-ID validation is CI-verified on this head, but the integrated NEXUS approval-to-dispatch lifecycle remains incomplete.
- **PR #529** `b8e53aa5a99a6e72ec3c1b3addeac05fe46a2b5c`: PR API CI `52465151118`, Security Scanning `52465151121` and API Container Build `52465151170` all completed successfully.
- **PR #532** `560711966cce84e3bb39d1b743c7212ce64d5a07`: PR API CI `52464457957`, Security Scanning `52464459135` and API Container Build `52464457948` all completed successfully.
- **PR #546** `d97fac35d24ef1c9c0a7498993828c1569672b6b`: PR API CI `52464420894`, Security Scanning `52464420944` and API Container Build `52464420897` all completed successfully.
- **PR #525** `6685f21e6247cd212af581c08f459fb4715ef65a`: no PR-event workflow runs were returned for this exact head; its push API CI `52464774530` and Security Scanning `52464774515` completed successfully. The PR remains non-mergeable against its stacked base and broader crash/recovery acceptance is outstanding.

These results are exact-head CI evidence only. They do not constitute independent review, protected-main merge, issue acceptance, staging acceptance or production readiness.


### PR #555 latest prospectus increment

- Advanced PR #555 to `fce50f0d011f05a224873d43f982a764d8d26df8` with an additional partner-safety clarification: in-kind contributions must record ownership, permitted use, valuation basis, access scope/expiry, security responsibilities and return/disposal obligations; partner support does not grant production/customer-data/credential/agent-execution access.
- PR #555 remains stacked on #554. The current PR fetch reports mergeable=true after GitHub recalculation; the base branch's latest strategy/specification head is `ac9cf076191e60c92f91a11577867a7ff16acb34`.
- No workflow run was returned for the new #555 head at the latest query. Do not carry forward the old stale-merge-context failure as a current-head result, and do not claim the new head is CI-verified. Fresh workflow evidence is still required.


## Companion workspace lease contention follow-up — 2026-12-29

- PR [#556](https://github.com/helloinnovators1/odeistudio/pull/556) adds platform-neutral regression tests for the durable SQLite-backed workspace lease: independent root isolation, same-root contention across separate lease objects, release/reacquisition, and malformed root-key rejection before lock-file creation.
- Latest branch head: `2ae6e65e546ccd07dd3c7ccb536ee0d3e84567dc`; PR #556 remains draft/open and stacked on PR #525.
- Initial push run `52495073903` failed Ruff `SIM117` in the first test draft before test execution. The nested context managers were corrected in `d4e4f855f633208013a13e7534546cc96f6d0bdc`; follow-up test coverage was added in the current head.
- Exact-head workflow query for `2ae6e65e546ccd07dd3c7ccb536ee0d3e84567dc` returned no push or pull-request runs. No validation pass is claimed. Do not infer success from the earlier run or from the corrected source alone.
- This test-only follow-up does not establish process-death recovery, full multi-process Windows/POSIX acceptance, atomic multi-file rollback, or project-deletion fencing. Keep issue #87 open and write/delete capabilities gated until its complete acceptance matrix passes.


## Parallel engineering follow-up — 2026-12-29 (PRs #556 and #557)

### Companion workspace lease regression coverage
- PR [#556](https://github.com/helloinnovators1/odeistudio/pull/556) extends #525 with tests for same-root contention across independent lease objects, independent-root concurrency, release/reacquisition, and malformed root-key rejection before lock-file creation.
- Current head: `48a0ee87ab07df2319d4cc2badbdf3beee888abd`. Initial exact-head API CI run `52495263673` failed Ruff `SIM117` before the Python test matrix ran; both nested context-manager patterns have been corrected. No workflow run has yet materialized for the current head. Keep #87 open; process-death recovery, rollback/fault injection and Windows/POSIX native filesystem acceptance remain outstanding.

### MCP numeric validation hardening
- PR [#557](https://github.com/helloinnovators1/odeistudio/pull/557), stacked on #547, fixes arbitrary-precision integer handling in MCP numeric schema bounds, numeric enums and tool argument validation. Python `math.isfinite(int)` can raise `OverflowError` for sufficiently large integers because it attempts float conversion. The code now checks finiteness only for float instances, preserving NaN/infinity rejection while allowing integers to proceed to bounded range validation.
- Current head: `2301ebcec5b15849ba3766271abd30f3a9034bfc`. PR-event API CI `52495571430`, Security Scanning `52495571431`, and API Container Build `52495571426` are running; Web dependency audit and desktop-security jobs have completed successfully, but the remaining jobs are not yet complete. No overall pass is claimed.
- MCP tools remain read-only and production enablement remains blocked on independently verified network-level egress enforcement.

Neither PR is merged. No production deployment, database mutation, production access grant or security-gate relaxation occurred.


### MCP large-integer test correction — 2026-12-29
- Initial PR #557 API CI on `2301ebcec5b15849ba3766271abd30f3a9034bfc` reported 659 passed, 26 skipped, 1 failed. The failure was a test-fixture expectation, not an implementation exception: an extremely large minimum is correctly clamped to the gateway's existing maximum bound and therefore becomes inconsistent.
- The test now uses an extremely large maximum (which should narrow to 1,000,000) and separately verifies a huge model argument is rejected by range validation without leaking `OverflowError`.
- Current PR #557 head: `bf692737cd63a317270ff1df254898c2ff341371`. No exact-head workflow run has yet appeared; do not treat the earlier run as validation of this corrected head.


## Exact-head CI refresh — 2026-12-29

- PR #556 current head `48a0ee87ab07df2319d4cc2badbdf3beee888abd`: API CI `52495615375` is running (Linux Python 3.12 passed; MongoDB, Linux Python 3.10, Windows 3.10/3.12, web and smoke jobs remain in progress); Security Scanning `52495615205` is queued with no jobs yet; API Container Build `52495615316` passed. Do not claim overall CI success until every required job completes.
- PR #557 current head `bf692737cd63a317270ff1df254898c2ff341371`: API CI `52495766706` is pending with no jobs materialized; Security Scanning `52495766760` is pending with no jobs materialized; API Container Build `52495766741` is queued with its job queued. No exact-head pass is claimed.


## CI progress update — 2026-12-29 (latest observed)

- PR #556 head `48a0ee87ab07df2319d4cc2badbdf3beee888abd`: API CI `52495615375` has passed Linux Python 3.12 and 3.10, MongoDB integration, production smoke and desktop-security jobs. Web and both Windows Python matrix jobs remain in progress. API Container Build `52495615316` passed. Security Scanning `52495615205` remains queued with no jobs materialized. Overall required checks are not complete.
- PR #557 head `bf692737cd63a317270ff1df254898c2ff341371`: API CI `52495766706` jobs are queued; API Container Build `52495766741` job is queued; Security Scanning `52495766760` has CodeQL in progress and the other jobs queued. No overall pass is claimed.
- Register history: #556/#557 work and earlier CI/test corrections are recorded in this file. Latest register update commit is being added after this snapshot.


## Exact-head CI and companion lease follow-up — 2026-12-29

### PR #556 — durable workspace lease contention
- Head: `48a0ee87ab07df2319d4cc2badbdf3beee888abd`.
- API CI run `52495615375`: all returned jobs succeeded, including Linux/Windows Python 3.10/3.12, web/browser E2E, MongoDB integration, production smoke and desktop security.
- API Container Build `52495615316`: `build-and-smoke` succeeded, including non-root/read-only container checks and fail-closed readiness.
- Security Scanning `52495615205`: CodeQL, secret scanning and Python/Web/Desktop dependency audits all succeeded.
- PR remains draft/open/unmerged. This validates the new lease contention tests on the exact head; it does not complete issue #87's process-death, full rollback, Windows reparse-point and native filesystem acceptance.

### PR #557 — MCP arbitrary-precision numeric validation
- Head: `bf692737cd63a317270ff1df254898c2ff341371`.
- API CI `52495766706`: all returned jobs succeeded, including Linux/Windows Python 3.10/3.12, web/browser E2E, MongoDB integration, production smoke and desktop security.
- API Container Build `52495766741`: `build-and-smoke` succeeded.
- Security Scanning `52495766760`: CodeQL, secret scanning and Python/Web/Desktop dependency audits all succeeded.
- PR remains draft/open/unmerged. Numeric validation hardening is not a substitute for the wider MCP tenant-grant, revocation, output-trust and network-egress acceptance.

### PR #558 — durable lease failure-release tests
- Stacked on PR #556; branch `test/companion-lease-exception-release-20261229`.
- Head: `e5d1158365c24a32f7522ce2df9b84b80408a9ee`.
- Adds tests for releasing the SQLite workspace lock after an exception and rejecting invalid timeout values before directory creation.
- Push API CI run `52513591542` is queued; Security Scanning `52513591611` is pending. No PR-event run was returned and no validation pass is claimed.
- PR #558 is draft/open/unmerged. It changes tests only.

No protected-main merge, production deployment/traffic change, production database mutation, secret operation, project deletion enablement, write-capable NEXUS tool enablement, or live financial transaction was performed.


### PR #558 lint follow-up
The first push API CI run `52513591542` created all eight API CI jobs, but Linux Python 3.10 and 3.12 failed Ruff `SIM117` in the new exception-release test before test execution. Combined the nested exception/lease context managers in commit `c9db916514c6ba245b7c13d57a6007d92ea9c8c9`. Fresh exact-head push/PR workflow queries returned no runs at the time of this update; no pass is claimed. Security run `52513591611` was pending with zero jobs at the prior poll. Re-query the corrected exact head before treating PR #558 as validated.

The corrected PR #558 head `c9db916514c6ba245b7c13d57a6007d92ea9c8c9` now has fresh push workflows `52513722299` (Security Scanning) and `52513722348` (API CI), both pending at the latest poll. Job materialization and exact-head results are still unconfirmed; do not infer success from pending workflow state.


### PR #558 corrected-head CI — 2026-12-29
- Exact head: `c9db916514c6ba245b7c13d57a6007d92ea9c8c9`.
- API CI run `52513722348`: all 8 jobs succeeded — Linux Python 3.10/3.12, Windows Python 3.10/3.12, MongoDB integration, production smoke, desktop security and web/browser E2E.
- Security Scanning run `52513722299`: all 5 jobs succeeded — secret scanning, Python dependency audit, CodeQL Python/TypeScript, desktop dependency audit and web dependency audit.
- This resolves the initial Ruff SIM117 test-lint defect. PR #558 remains draft/open/unmerged and is stacked on #556/#525. No API Container Build workflow was present in the returned exact-head workflow inventory, so container-build success is not claimed for #558.
- These test additions do not satisfy the complete issue #87 transaction-journal, before-image, atomic rollback, process-death recovery, Windows reparse-point and POSIX descriptor-relative acceptance criteria.


## Additional exact-head validation — 2026-12-29

### PR #558 — companion lease failure release
- Corrected head `c9db916514c6ba245b7c13d57a6007d92ea9c8c9`.
- API CI `52513722348`: all 8 jobs passed (Linux/Windows Python 3.10/3.12, MongoDB integration, production smoke, desktop security and web/browser E2E).
- Security Scanning `52513722299`: all 5 jobs passed (CodeQL, secret scanning, Python/web/desktop dependency audits).
- No exact-head API Container Build run was returned; no container pass is claimed.
- PR remains draft/open/unmerged; broader issue #87 acceptance remains open.

### PR #545 — NEXUS runtime approval-boundary regression
- Exact head `17c1548f55dbaaaa5afa0cc1f765c47490dc4e39`.
- PR API CI `52390355647`: all 8 jobs passed, including Linux/Windows Python 3.10/3.12, MongoDB integration, web/browser E2E, production smoke and desktop security.
- API Container Build `52390355881`: `build-and-smoke` passed.
- Security Scanning `52390355721`: all 5 jobs passed (CodeQL, secret scanning, Python/web/desktop dependency audits).
- Push API CI `52390338184` and Security Scanning `52390337642` also passed.
- PR remains draft/open/unmerged, stacked on #542. The regression proves an unapproved execution-capability request is blocked before handler/audit/provider follow-up. It does not complete authenticated approval issuance, encrypted durable continuation, atomic one-use dispatch consumption or restart recovery. Keep write-capable tools disabled.


## Repository indexing hardening increment — 2026-12-29

### PR #559 — bound NEXUS repository regex execution
- Branch: `fix/nexus-index-regex-timeout-20261229`.
- Exact head: `6f972e9c9a03e68084a40f4458d645b89d82ba15`, based directly on current `main` at PR creation.
- Replaces stdlib regex matching in `RepositoryIndex.search()` with the already-declared `regex` dependency and a 20 ms timeout per line. A timeout is translated into `RepositoryIndexError`; literal search, case sensitivity, result limits and provenance are preserved.
- Adds a regression test for pathological nested alternation `(a|aa)+$` against a long near-match.
- Push API CI `52516177741` and Security Scanning `52516177684` are pending and currently report zero materialized jobs. No CI pass is claimed; re-query exact-head workflows and investigate zero-job behavior under issue #269 if it persists.
- PR #559 remains draft/open/unmerged. This is one bounded-search hardening increment for issue #86, not completion of repository indexing, multi-language symbol analysis, stale provenance, tenant isolation, or retrieval-quality acceptance.

No branch protection, production deployment, production database, NEXUS write capability, or project deletion controls were changed.

### PR #559 CI diagnosis and correction — 2026-12-29
- Initial head `6f972e9c9a03e68084a40f4458d645b89d82ba15` produced API CI run `52516193856`, Security Scanning run `52516193873`, and API Container Build run `52516193905`; all three failed.
- API CI logs identified the code regression: `repository_index.py` still uses stdlib `re` for secret-pattern detection, but the initial change removed its import. Ruff also reported import ordering. MongoDB integration collection and API container startup failed on the resulting `NameError`.
- Security Scanning's Python audit passed; CodeQL, secret scanning and desktop dependency audit passed. Web dependency audit failed on the inherited mainline Monaco/DOMPurify high-severity advisory. This is tracked separately through the existing #328 remediation chain and must not be suppressed or misrepresented as fixed by #559.
- Corrected the import block on the PR branch, preserving stdlib `re` for secret scanning and using the separately imported `regex` package only for bounded search. Correction commit: `6d47fe92403e74dfdccdc89f89fcb46d7115970a`.
- Push API CI run `52521157420` was queued at the latest query. No PR-event run had materialized and no corrected-head pass is claimed. Re-query and inspect all jobs on this exact corrected head before acceptance.
- PR #559 remains draft/open/unmerged. Repository intelligence remains partial: multi-language parsing, references/dependency graph, semantic provider/index integration, stale-provenance handling, tenant isolation and retrieval-quality/browser acceptance remain open.

### PR #559 follow-up lint correction — 2026-12-29
- The first correction commit `6d47fe92403e74dfdccdc89f89fcb46d7115970a` restored stdlib `re`, resolving the undefined-name/import failure, but the exact-head push API CI `52521157420` then reported Ruff import-order (I001) on the third-party `regex` import. Linux Python 3.10/3.12 lint failed; MongoDB, Windows and browser jobs were still running at the poll. Do not count that run as passing.
- Moved `import regex as bounded_regex` below the standard-library import block in follow-up commit `e9360e1a53806fbb8e6e14eecbdfd001ffdf26ed`. This preserves stdlib `re` for secret scanning and follows Ruff's required import grouping.
- Workflow runs for `e9360e1a53806fbb8e6e14eecbdfd001ffdf26ed` had not materialized at the latest query. Re-query push and PR events; no validation pass is claimed.

### PR #559 latest CI and base dependency — 2026-12-29
- Latest source head remains `e9360e1a53806fbb8e6e14eecbdfd001ffdf26ed`. Exact-head PR API CI `52521293314` and Security Scanning `52521293274` were created. API CI had Ubuntu Python 3.10/3.12, production smoke and desktop-security passed; Windows Python 3.10/3.12, MongoDB integration and web were still running at the last poll. Security had Python/Desktop audits, secret scanning passed; CodeQL was running and Web dependency audit failed because this workflow run started against the pre-retarget mainline base and still resolved Monaco's vulnerable DOMPurify.
- Retargeted PR #559 to stack on PR #328 branch `fix/desktop-node-gyp-native-tar8-and-dompurify-audit-20261221` (base head `e3a2eeea777a7af670cf2f1403c9ce20da8b4aaf`). PR #328's exact-head API CI `52391524674`, Security Scanning `52391524849`, and Desktop Release `52391524721` passed; Linux, Windows and macOS package jobs passed. Independent review and merge remain outstanding.
- The above PR #559 runs began before the base retarget; they do not validate the combined base. A fresh post-retarget Security Scanning/API CI run is still required. PR #559 currently reports mergeable=true, but remains draft/open/unmerged.
- GitHub's Vercel integration automatically attempted an API preview after the PR update and reported `api-deployments-free-per-day` (over 100 deployments/day). No manual deployment, quota bypass, paid upgrade or production action was initiated. Preview status is not a release acceptance signal.

### PR #559 post-retarget validation — 2026-12-29
- Added test `test_bounded_regex_search_preserves_literal_and_case_insensitive_behavior` in commit `d7446a42eba8967f66cce3e17ff9505cf9250121`, covering unchanged literal search, case-insensitive regex semantics and expected line result.
- Previous head `e9360e1a53806fbb8e6e14eecbdfd001ffdf26ed`: API CI `52521293314` passed 8/8 and API Container Build `52521293267` passed. Security Scanning `52521293274` failed Web dependency audit because its run began before PR #559 was retargeted to PR #328's patched dependency branch; Python audit, CodeQL, secret scanning and desktop audit passed.
- Fresh post-retarget exact-head runs for `d7446a42eba8967f66cce3e17ff9505cf9250121`: API CI `52521950517`, API Container Build `52521950502`, Security Scanning `52521950518`. Jobs were created and queued/in progress at the latest poll. Re-query all three; no result claimed yet.

### PR #559 semantic-preservation test correction — 2026-12-29
- On head `d7446a42eba8967f66cce3e17ff9505cf9250121`, post-retarget Web dependency audit passed and API Container Build passed. Security scanning's remaining CodeQL and other jobs were in progress. API test matrix exposed a newly added test-fixture error: the regex pattern was over-escaped and therefore did not match whitespace; Linux and Windows Python 3.12 reported the same assertion failure.
- Corrected the fixture to the intended regex whitespace token in commit `623b50220f09b210cf72c0bc8f6aff2a12928912`. The correction is test-only. Fresh exact-head API CI, Security Scanning and Container Build are required; no corrected-head pass claimed.

### Partnership prospectus ROI clarification — 2026-12-29
- PR #555 head `20d2d4793a6c2489c529fd1598a31d2c848a742a` adds evidence-based partner ROI/outcome measurement: signed-agreement entitlements, settled cash vs gross/unsettled values, baseline/counterfactual and attribution, separate in-kind valuation, actual/accrued/forecast/unrealized reporting, and traceable statement corrections. No return or performance is promised.
- Security Scanning push run `52522135554` and PR run `52522145913` were queued at the latest poll. No result claimed.

### PR #559 corrected-head security/build validation — 2026-12-29
- Exact head `623b50220f09b210cf72c0bc8f6aff2a12928912`: Security Scanning PR run `52522201058` passed all 5 jobs, including the post-retarget Web dependency audit, CodeQL, secret scanning and Python/Desktop audits. API Container Build `52522201131` passed.
- API CI PR run `52522200972` created all 8 jobs; desktop-security and production-smoke passed while web, MongoDB integration and Linux/Windows Python matrix jobs were still running at latest poll. No full API CI pass claimed.
- The corrected test-only commit fixed the over-escaped whitespace pattern. This exact head is now the acceptance target.

### PR #554/#555 stacked finance branch synchronization — 2026-12-29
- Updated parent finance branch `docs/monetization-partner-finance-strategy` with the exact `apps/web/package.json` and `apps/web/package-lock.json` content from PR #328's patched dependency base (`9f54d16d2dbc3335cd0ee16ed5aff2af8f51aa9e`, `a7764fe6e42c94db1c21a79f80fc1295e781ed2e`). This makes the stacked #555 merge-ref dependency graph inherit patched DOMPurify instead of 3.4.17 without suppressing the audit.
- Parent PR #554 exact-head API CI `52522415211` and Security Scanning `52522415141` have jobs created and queued/in progress; no pass claimed.
- PR #555 prospectus/index head `c21ee1f5096d219e57ceca59da1b800fd9ea1c87` now inherits the synchronized parent branch. Security Scanning PR run `52522445842` was queued at latest poll; no result claimed.

### Finance stacked-branch dependency correction — 2026-12-29 follow-up
- Parent PR #554 branch `docs/monetization-partner-finance-strategy` was synchronized with the exact patched Monaco/DOMPurify package manifest and lockfile from PR #328's base in commits `9f54d16d2dbc3335cd0ee16ed5aff2af8f51aa9e` and `a7764fe6e42c94db1c21a79f80fc1295e781ed2e`. This avoids the nested stacked-PR merge-ref issue where #555 previously audited stale DOMPurify 3.4.17. No new package version was selected; content is copied from the existing remediation branch.
- Parent PR #554 exact-head Security Scanning `52522415141`: Web dependency audit, desktop audit and secret scanning passed; Python audit and CodeQL were still running. API CI `52522415211`: desktop security and production smoke passed; Windows tests were running, Ubuntu/MongoDB/web jobs queued. No complete validation claimed.
- Child PR #555 prospectus head `c21ee1f5096d219e57ceca59da1b800fd9ea1c87` inherits the synchronized parent branch. Security Scanning push run `52522445842` had Web audit and CodeQL in progress; secret scanning and Python audit passed; Desktop audit queued. No full result claimed.
- PR #555 includes the prospectus ROI section and updated docs index description; no guaranteed financial return is implied.

### PR #559 exact-head acceptance — 2026-12-29
- Latest head `623b50220f09b210cf72c0bc8f6aff2a12928912` is fully validated on PR events: API CI `52522200972` passed all 8 jobs (web/Playwright, Linux/Windows Python 3.10/3.12, MongoDB integration, production smoke, desktop security); Security Scanning `52522201058` passed all 5 jobs (CodeQL, secret scan, Python/Web/Desktop audits); API Container Build `52522201131` passed.
- Bounded regex execution and semantic-preservation tests now pass on Linux/Windows and MongoDB integration. This closes only the bounded regex slice of issue #86; semantic indexing, language-aware symbols/references, tenant isolation, persistence and retrieval quality remain outstanding.

### PR #555 child-head audit dependency correction — 2026-12-29
- The first post-parent-sync PR #555 Security Scanning run `52522454559` still failed Web audit because the workflow checked out the child PR head, which retained the old lockfile even though the parent branch had been updated.
- Copied the exact patched `apps/web/package.json` and `apps/web/package-lock.json` from the synchronized parent branch onto the child branch in commits `e5fbab3a734539729ac77eb997d4675f53cf1ad9` and `30e718ccc5a15c6ef7b0d653aa65950902faf899`. Verified the child branch lockfile now resolves `dompurify@3.5.2`. Parent and child content are identical, so this should not introduce a distinct dependency change relative to the parent PR branch.
- Fresh child-head PR API CI `52522795598`, Security Scanning `52522795665`, and push API CI `52522790369` / Security `52522790255` were created and pending/queued at the latest poll. Re-query and inspect the exact-head Web audit; no pass claimed.
- PR #559 latest head `623b50220f09b210cf72c0bc8f6aff2a12928912` is now fully green on PR events: API CI `52522200972` 8/8, Security Scanning `52522201058` 5/5, API Container Build `52522201131` passed.

### PR #554 parent finance branch exact-head validation — 2026-12-29
- Exact head `a7764fe6e42c94db1c21a79f80fc1295e781ed2e`: API CI `52522415211` passed all 8 jobs; Security Scanning `52522415141` passed all 5 jobs, including Web dependency audit, CodeQL and secret scanning. The branch's copied package manifest/lock content matches PR #328's patched DOMPurify base.
- PR #555 child head `30e718ccc5a15c6ef7b0d653aa65950902faf899` now carries the same patched manifest and lock (`dompurify@3.5.2`). Its PR API CI `52522795598` has all 8 jobs created and is in progress. Security Scanning PR run `52522795665` and push API/Security runs `52522790369`/`52522790255` were pending with zero jobs at the latest poll; do not count empty job arrays as passes. Fresh PR-event Security job creation and completion remain required.

### PR #555 inherited sanitizer source correction — 2026-12-29
- The child PR API CI Web job on head `30e718ccc5a15c6ef7b0d653aa65950902faf899` failed at `npm ci` because the copied `package.json` invoked `scripts/patch-monaco-dompurify.mjs`, but the child branch did not yet contain the script. This was a stacked-branch source-inheritance gap, not an npm audit finding.
- Added the exact sanitizer patch implementation and its Node test from PR #328's remediation branch to the child branch: `77695a10478f87b2d8923b42e3e7b5e34fd4127e` and `96ed2ba80913518686fe7380ded9fe06a1ab15cb`.
- New child-head PR API CI `52523019321` and Security Scanning `52523019137` were pending at the latest poll. The new head is the acceptance target; no pass claimed.

### PR #554/#555 sanitizer source alignment — 2026-12-29
- To avoid repeating inherited-source omissions in stacked PR validation, added the exact Monaco sanitizer patch and Node test files from PR #328 to the parent finance branch `docs/monetization-partner-finance-strategy` (`b550cf5e53a18bb166ee286b9cafed8b742198dd`, `99db6b878d63e38c7ed98671b988e11a84a3e92c`). This content matches the existing PR #328 base; it is not a new sanitizer implementation.
- Parent PR #554 head is now `99db6b878d63e38c7ed98671b988e11a84a3e92c`; prior head `a7764fe...` had API 8/8 and Security 5/5, but those passes do not validate the new source-sync commits. Fresh checks for the new parent head are required.
- Child PR #555 head remains `96ed2ba80913518686fe7380ded9fe06a1ab15cb` and contains the same package manifest, lockfile, patch script and Node test. Its API CI `52523019321` has all 8 jobs created (production smoke passed; others queued); Security Scanning `52523019137` remains pending with zero jobs at latest poll. No current-head security pass claimed.

### Latest PR #554/#555 workflow scheduling refresh — 2026-12-29
- Parent #554 latest head `99db6b878d63e38c7ed98671b988e11a84a3e92c`: PR API CI `52523144879` and Security Scanning `52523144963` now have jobs created. API smoke and desktop-security passed; remaining API matrix/MongoDB/web and security audit/CodeQL jobs are queued or running. No complete parent-head pass claimed.
- Child #555 latest head `96ed2ba80913518686fe7380ded9fe06a1ab15cb`: PR API CI `52523019321` has all eight jobs created (production smoke passed; remaining matrix/MongoDB/web/desktop jobs queued or running). Security Scanning `52523019137` has now created all five jobs, currently queued; no pass claimed.

## Parallel engineering continuation — 2026-12-29 (late update)

### PR #560 — companion durable journal receipt integrity
- Corrected head `0711a8e82ba11ce89f17682f3ada34214f241400` passed exact-head API CI `52530307954` (8/8), Security Scanning `52530307934` (5/5 including CodeQL), and API Container Build `52530307924`.
- Initial CI caught decoded JSON `null` accepted for a terminal receipt; corrected by requiring object receipts for all terminal states. PR #560 remains draft/open/unmerged. It is only a receipt-integrity increment; full issue #87 atomicity, process-death recovery and Windows/POSIX parity remain outstanding.

### PR #561 — repository semantic vector integer overflow
- Added draft PR #561, initially head `a268a58cca40ed8d2449440d8aa2946279b9f840`, stacked on PR #413. Fixes `math.isfinite()` coercion overflow for arbitrary-precision Python/JSON integer vector components and adds a 10,001-digit query-vector regression.
- First exact-head PR API CI `52531458138` reached all Linux jobs, Web, MongoDB and desktop security successfully; Windows Python 3.10 was still running at last poll. First Security Scanning `52531458296` failed only Web dependency audit because the PR merge ref inherited vulnerable Monaco DOMPurify from its base branch. Other security jobs and CodeQL passed.
- Synchronized the exact four web remediation files from PR #328's validated head onto the child branch, commit `f14fa91ad98dbdcaee5ea357a4fe4d00bf4d2670`. Fresh exact-head runs: API CI `52531848383` queued; Security Scanning `52531848389` Web audit passed and CodeQL running, other audits queued; API Container Build `52531848395` running. No complete pass claimed yet.

### PR #562 — MAD incident version overflow
- Added draft PR #562, branch `fix/mad-incident-bson-version-overflow-20261229`, latest head `7d0e702e1d1e771fc772a39def4b0e122ec6e6d1`, stacked on PR #521.
- Constrains persisted aggregate/history versions to signed BSON int64, rejects corrupt out-of-range versions, and blocks alert reopen/metadata updates and operator transitions that would increment the maximum value. Tests assert no state mutation on overflow.
- Exact-head PR API CI `52531691564` and Security Scanning `52531691523` were in progress at latest poll; API Container Build `52531691447` passed. API matrix/Web/MongoDB and CodeQL were still running; no complete pass claimed.

### Repository intelligence and MAD scope
- PR #561 is a bounded correctness fix only. Issue #86 still requires language-aware symbol/reference extraction, incremental indexing, secret/vendor exclusion, tenant isolation, stale provenance, deletion propagation, retrieval-quality measurement and authenticated browser provenance.
- PR #562 is a bounded persistence-boundary fix only. MAD operational telemetry, operator authorization, alert lifecycle integration and recovery drills remain outstanding.
- No PR was merged, no protected branch changed, no production data/deployment altered, and no write-capable NEXUS tool was enabled.

### PR #562 exact-head validation completion — 2026-12-29
- Head `7d0e702e1d1e771fc772a39def4b0e122ec6e6d1`: API CI `52531691564` passed all 8 jobs (Web, production smoke, MongoDB integration, desktop security, Linux/Windows Python 3.10/3.12); Security Scanning `52531691523` passed all 5 jobs including CodeQL and all dependency/secret audits; API Container Build `52531691447` passed.
- PR #562 remains draft/open/unmerged and stacked on PR #521. This validates only MAD BSON int64 version overflow guards; it does not establish operational telemetry, operator authorization, alert delivery or recovery-drill readiness.

### PR #561 fresh exact-head validation — pending
- Latest child head `f14fa91ad98dbdcaee5ea357a4fe4d00bf4d2670` includes the exact four Monaco/DOMPurify remediation files from PR #328 after the first Web dependency audit exposed an inherited vulnerable dependency in the merge ref.
- PR API CI `52531848383`: Web, MongoDB, Windows Python 3.10/3.12, production smoke and remaining matrix jobs queued/running at latest poll; no complete result.
- Security Scanning `52531848389`: Web audit and secret scanning passed; CodeQL and remaining dependency audits running/queued. API Container Build `52531848395` passed.
- The earlier head's Web audit failure is an inherited dependency issue, not a semantic-vector test failure. Fresh exact-head validation is required before claiming green.


## Parallel engineering continuation — 2026-12-29 (verified refresh)

### Exact-head workflow results

- **PR #561**, head `f14fa91ad98dbdcaee5ea357a4fe4d00bf4d2670`: API CI `52531848383` passed 8/8; Security Scanning `52531848389` passed 5/5 including CodeQL and Web/Desktop/Python dependency audits and secret scanning; API Container Build `52531848395` passed. This validates the arbitrary-precision integer-vector guard and exact synchronized dependency files only. PR remains Draft/open/unmerged and stacked on #413.
- **PR #562**, head `7d0e702e1d1e771fc772a39def4b0e122ec6e6d1`: API CI `52531691564` passed 8/8; Security Scanning `52531691523` passed 5/5; API Container Build `52531691447` passed. This validates the BSON signed-int64 incident-version guard only. PR remains Draft/open/unmerged and stacked on #521.
- **PR #554**, head `99db6b878d63e38c7ed98671b988e11a84a3e92c`: API CI `52523144879` passed 8/8; Security Scanning `52523144963` passed 5/5. Strategy/specification documentation only; no live billing, custody or payout capability.
- **PR #555**, head `96ed2ba80913518686fe7380ded9fe06a1ab15cb`: API CI `52523019321` passed 8/8; Security Scanning `52523019137` passed 5/5. Prospectus/ROI documentation consolidation only; no promised returns or live financial activity.

Exact-head validation comments were added to all four PRs. All four remain Draft/open/unmerged. These checks do not authorize mainline integration or production release.

### Programme-wide blockers reconfirmed

- **NEXUS governed execution (#88):** approval classification and unapproved-runtime denial tests exist in the feature stack; the durable dispatch ledger is still not integrated into the live `run_nexus_agent` loop. Authenticated owner approval issuance, encrypted continuation, tenant/issuer/subject binding, atomic one-use dispatch consumption, restart-safe recovery and the full apply/test/repair journey remain required. Keep write-capable tools disabled.
- **Companion transactions (#87):** PRs #525/#556/#558/#560/#560-series receipt/lease primitives are incremental; multi-file atomic commit/rollback, process-death recovery and Windows/POSIX parity remain open.
- **Project deletion (#170):** deletion tombstone, writer/worker drain, companion barrier, GridFS intent recovery and full restart/fault-injection acceptance remain required. Destructive deletion remains disabled.
- **Repository intelligence (#86):** bounded regex timeout (#559) and arbitrary-precision vector validation (#561) are verified slices; language-aware symbol/reference graphs, incremental indexing, secret/vendor exclusions, tenant isolation, stale provenance, deletion propagation, measured retrieval quality and authenticated UI provenance remain open.
- **MAD:** BSON version overflow protection (#562) is verified; live telemetry, operator authorization, alert delivery and recovery drills remain open.
- **Partner finance:** #554/#555 are strategy/prospectus documents. Legal, accounting, tax, licensed-provider, beneficiary and security gates precede any live fund movement.

### Next parallel execution priorities

1. Continue the #88 approval-to-dispatch integration as a separately gated security workstream; preserve the read-only runtime until restart/replay acceptance is complete.
2. Advance #87 multi-file journal and crash-recovery tests without conflating single-file receipt hardening with transactional completion.
3. Reconcile #170's current-main lifecycle fencing with legacy companion/GridFS branches file-by-file; do not merge stale stacks or enable deletion.
4. Continue #86 repository indexing increments with exact provenance, tenant and exclusion tests.
5. Refresh #64 authenticated browser/accessibility/responsive acceptance and #175 artifact-level Monaco sanitizer proof independently of npm audit.
6. Keep provider compatibility work scoped to evidenced Vercel hosting, Namecheap registrar/DNS and Bluehost hosting capabilities; do not imply a live integration without credentials, provider tests and deploy evidence.

**Release posture:** production NO-GO. This register is an evidence snapshot, not a completion certificate. No protected-main merge, production deployment/traffic change, production database mutation, secret rotation, financial operation, write-capability enablement or destructive deletion was performed.


## Parallel engineering continuation — 2026-12-29 (verified 05:56 PST)

### Exact-head CI reconciliation

- **PR #561** — head `f14fa91ad98dbdcaee5ea357a4e4d00bf4d2670`: API CI run `52531848383` completed **8/8 passed** (MongoDB integration, Web, production smoke, desktop security, Ubuntu/Windows Python 3.10 and 3.12); Security Scanning `52531848389` completed **5/5 passed** (Web/Desktop/Python dependency audits, CodeQL, secret scanning); API Container Build `52531848395` passed. The PR remains Draft/open/unmerged and stacked on #413. It closes the arbitrary-precision integer-vector validation defect only.
- **PR #562** — head `7d0e702e1d1e771fc772a39def4b0e122ec6e6d1`: API CI `52531691564` completed **8/8 passed**; Security Scanning `52531691523` completed **5/5 passed**; API Container Build `52531691447` passed. The PR remains Draft/open/unmerged and stacked on #521. It closes the signed BSON int64 incident-version overflow slice only.
- **PR #560** — head `0711a8e82ba11ce89f17682f3ada34214f241400`: API CI `52530307954` passed 8/8; Security Scanning `52530307934` passed 5/5; API Container Build `52530307924` passed. This is terminal receipt-object integrity only; full multi-file transaction recovery remains open.
- **PR #559** — head `623b50220f09b210cf72c0bc8f6aff2a12928912`: API CI `52522200972` passed 8/8; Security Scanning `52522201058` passed 5/5; API Container Build `52522201131` passed. This is bounded regex execution only; broader indexing and retrieval acceptance remains open.
- **PR #554/#555** — strategy/prospectus documentation heads `99db6b878d63e38c7ed98671b988e11a84a3e92c` and `96ed2ba80913518686fe7380ded9fe06a1ab15cb`: API CI 8/8 and Security Scanning 5/5 passed on the documented heads. No live billing, custody, payout or guaranteed return is authorized.
- All listed PRs remain Draft/open/unmerged. Exact-head CI success is not independent review, merge authorization, production acceptance or proof of whole-module completion.

### Current open acceptance inventory observed

GitHub search on 2026-12-29 returned these open work items:
- #86 repository indexing/code intelligence; #87 durable multi-file companion transactions; #88 governed agent loop and verification/repair; #89 parallel agents/worktrees/durable jobs; #90 isolated browser automation/MCP/event-driven agents.
- #170 project deletion fencing, companion lease barrier and GridFS recovery; #195 workflow dependency dispatch gating; #269 Actions pending/zero-job scheduling investigation.
- #64 browser E2E/accessibility/responsive visual regression; #175 artifact-level Monaco DOMPurify runtime proof; #63 protected-main reviews and required checks.
- #265 production MongoDB readiness and #84 deployment remediation remain production-gated. Do not change production traffic until database and deployment acceptance are independently evidenced.

### New verified operational constraint

A Vercel integration comment on PR #561 reported the API preview deployment was rejected with `api-deployments-free-per-day` (more than 100 deployments in 24 hours). No quota bypass, paid upgrade, manual deployment or production action was taken. Avoid triggering unnecessary preview deployments; continue repository CI and local/test evidence while the provider quota window resets. A Vercel preview failure caused by quota is not a code validation failure and is not a release signal.

### Next parallel execution order

1. #88: continue authenticated approval-to-dispatch integration, encrypted continuation binding, atomic one-use consumption and restart/replay tests; keep write-capable tools disabled until the complete lifecycle passes.
2. #87: advance multi-file journal/before-image/stage/commit/rollback and process-death fault injection; retain Windows/POSIX parity as a blocking gate.
3. #170: reconcile writer/worker fencing, deletion drain and GridFS recovery; destructive deletion stays disabled.
4. #86: continue language-aware symbol/reference indexing, incremental revision provenance, secret/vendor exclusion, tenant isolation and retrieval-quality measurement.
5. #64/#175: add authenticated mocked browser journeys, keyboard/focus/dialog/live-region and axe checks; verify the actual built Monaco runtime sanitizer path rather than relying on package audit alone.
6. #269: continue tracking exact workflow IDs and delayed job materialization. Existing evidence shows jobs can materialize later; no branch-protection or workflow security weakening.
7. MAC/MAD and IDE settings: continue provider adapter/receipt integrity, operational telemetry/authorization and incremental settings/accessibility coverage; validate Vercel, Namecheap and Bluehost roles separately.
8. Finance: keep #554/#555 as policy/documentation and deterministic synthetic calculations only until legal, accounting, tax, licensed-provider, beneficiary and security gates are approved.

### Release and safety posture

Production remains **NO-GO**. No protected-main merge, production deployment/traffic change, production database mutation, secret rotation, spending, live financial operation, destructive deletion or write-capable NEXUS enablement was performed. This update is a continuation register, not a completion certificate.


### IDE settings exact-head validation refresh — 2026-12-29

- **PR #552** — head `4e900fa2d5af3bc2818cb2ce01c741835dee9713`: API CI `52413825979` passed 8/8; Security Scanning `52413825952` passed 5/5, including CodeQL, all dependency audits and secret scanning. Validates the bounded persistent editor font-size preference only.
- **PR #553** — head `c1b6e9e1a309e029094b9e26c063348a8ac59b26`: API CI `52414406253` passed 8/8; Security Scanning `52414406310` passed 5/5. Validates the bounded persistent editor word-wrap preference only.
- Both remain Draft/open/unmerged. These settings increments do not complete account-wide settings, model registry, permission/approval controls, MCP/skills, queueing, voice, cloud sync or issue #64's authenticated browser/accessibility acceptance.
- This continuation-register update itself created exact-head API CI `52535849115` and Security Scanning `52535849028`; at the latest poll their jobs were queued/in progress, so no pass is claimed for the documentation commit.


### Parallel engineering continuation — 2026-12-29 (verified 2026-12-29)

#### Additional exact-head CI reconciliation

- **PR #468 — Companion patch capability/challenge ordering:** head `239b94485e22067d478dae757debb305eea9398d`; API CI, Security Scanning, API Container Build and Desktop Release passed. A prior superseded Desktop Release run failed; the later PR-event run for the current head passed. This validates challenge-consumption ordering only, not multi-file transaction recovery.
- **PR #467 — NEXUS task-version strictness:** head `7d60c17513c5572154440b54eca3c62e17a434e2`; API CI, Security Scanning, API Container Build and Desktop Release passed. A previous Desktop Release run failed on an older run; current exact-head PR run passed.
- **PR #453 — capability policy fail-closed:** head `2d8781b073c6d914e03bc1e09acf108dcb759aaf`; API CI, Security Scanning, API Container Build and Desktop Release passed.
- **PR #456 — strict parallel retry count:** head `dbbffb4409235f9787be18698f1e6024f649d180`; API CI, Security Scanning, API Container Build and Desktop Release passed.
- **PR #548 — governed MCP egress proxy requirement:** head `672647c05d714123fecd95f8836a52250b8287d8`; API CI, Security Scanning and API Container Build passed. A mandatory proxy URL is not proof of proxy-side destination filtering, DNS-rebinding resistance, metadata/private-address denial or CONNECT policy.
- **PR #549 — repository-index credential exclusions:** head `8dff782f6cb212950be6399567decdeebccde917`; API CI, Security Scanning and API Container Build passed. Pattern coverage is defense-in-depth, not a guarantee of secret detection.
- **PR #550 — finite governed-tool arguments:** head `ad077706282b2697b06ad418e018712ae43e52cc`; API CI, Security Scanning and API Container Build passed. This preserves strict JSON approval digest inputs; it does not close durable approval-to-dispatch.
- **PR #557 — MCP arbitrary-precision integer handling:** head `bf692737cd63a317270ff1df254898c2ff341371`; API CI 8/8, Security Scanning 5/5 and API Container Build passed.
- **PR #527 — expired governed-tool dispatch lease recovery:** head `598be83ea18e8d489260f471a4e2a3a442074ace`; API CI, Security Scanning and API Container Build passed. This marks expired ambiguous dispatches uncertain and does not authorize retries or side-effect replay; dispatcher integration and authenticated approval issuance remain outstanding.
- **PR #529 — MAC deployment revision validation:** head `b8e53aa5a99a6e72ec3c1b3addeac05fe46a2b5c`; API CI, Security Scanning and API Container Build passed. This validates persisted revision fencing only, not a live provider deployment.

All listed PRs remain open/draft and unmerged. Exact-head workflow success is scoped evidence, not full module acceptance or release authorization.

#### Current parallel gates retained

1. #88/#195: connect durable approval ledger, dispatch lease recovery and dependency gating into the actual agent/tool dispatch path; preserve no-write default until restart, replay, tenant-binding and crash/concurrency tests pass.
2. #87: continue multi-file journal, before-image, atomic commit/rollback and fault-injection recovery; current JSON/receipt hardening is only a prerequisite.
3. #90: MCP egress and schema validation have advanced; isolated browser worker, per-tenant OAuth/grant revocation, webhook replay protection, quotas and background scheduler remain open.
4. #86: secret exclusion and numeric stability have advanced; language-aware symbol/reference indexing, incremental provenance, tenant isolation and retrieval evaluation remain open.
5. #170/#265/#84: production deletion, MongoDB readiness and deployment remain NO-GO pending independent lifecycle and infrastructure evidence.
6. #64/#175: keep browser accessibility/authenticated journeys and runtime Monaco sanitizer execution as distinct acceptance gates.
7. #269: continue exact workflow-ID tracking; pending runs with zero jobs are not passes.

Production remains **NO-GO**. No protected-main merge, production deployment/traffic change, production database mutation, secret rotation, spending, financial operation, destructive deletion or write-capable NEXUS enablement was performed.


### Monaco browser acceptance result — 2026-12-29

- PR #564 head `3a3cc57fca22bebed7f11f21ed56badce87dd4d7`: API CI 8/8 and Security Scanning 5/5 passed. Web logs confirm the vendored Monaco sanitizer was replaced with npm DOMPurify 3.5.2, local Monaco runtime/editor API/worker chunks were emitted, 20 Vitest files / 138 tests and 6 patch-script Node tests passed, and the pre-existing Playwright suite passed 27/27.
- PR #567 head `169a4a6e87d6251986fbd5bf6932e2fef4dc5e81`: API CI 8/8 and Security Scanning 5/5 passed. The new read-only Companion-to-Monaco browser journey passed; total Playwright suite 28/28. It asserts the editor renders source text and rejects external Monaco loader/editor requests.
- PR #567 is stacked on #564 and both remain Draft/open/unmerged. Browser render/self-hosted loading is now evidenced; direct adversarial-payload execution of Monaco's internal patched sanitizer remains outstanding before #175 can close.



### Monaco sanitizer runtime acceptance and worker lease-clock follow-up — 2026-12-29

- **PR #567 exact head** `ab89e37c865d603d230e858a675a31646dfffc69`: API CI `52580529051` passed 8/8; Security Scanning `52580529011` passed 5/5. Web job `162696930314` passed 20 Vitest files / 138 tests and Playwright 29/29. The browser journey opens a workspace file in the self-hosted Monaco runtime and rejects external Monaco loader/editor requests. A separate browser fixture imports Monaco's exact vendored sanitizer entry and executes patched DOMPurify 3.5.2 against hostile HTML, verifying unsafe event-handler/javascript URL removal and no payload execution. This closes the targeted browser-rendering and sanitizer-runtime acceptance for the #564 → #567 stack; preserve PR dependency order and retain independent review/merge requirements.
- **PR #564 exact head** `3a3cc57fca22bebed7f11f21ed56badce87dd4d7`: API CI 8/8 and Security Scanning 5/5 passed. Its production build graph proves the patched npm sanitizer module is emitted and reachable from the Monaco consumer. The direct browser execution evidence is supplied by #567, not inferred from the build graph alone.
- **PR #457 parallel-worker lease audit:** its current exact head passed API CI, Security Scanning, API Container Build and Desktop Release. A follow-up source audit confirms expiry cutoffs and active-lease predicates in `parallel_jobs.py` still use app-process `datetime.now(timezone.utc)`, not MongoDB server time. Atomic lease-token/version fencing remains valuable, but does not eliminate cross-host clock skew. Issue #89 now requires server-time predicates/deadline writes (e.g. MongoDB `$$NOW`/date arithmetic) and replica-set integration tests with deliberately skewed worker clocks plus reclaim/heartbeat/checkpoint/finish races.
- **PR #551 collapsible workspace navigation:** its recorded API CI passed, but the Security Scanning and Desktop Release failures (DOMPurify audit and node-gyp tar-v8 patch) belong to the earlier validation run before the PR was retargeted onto PR #328's remediation branch. The current base is `fix/desktop-node-gyp-native-tar8-and-dompurify-audit-20261221` at `e3a2eeea777a7af670cf2f1403c9ce20da8b4aaf`; no fresh exact-head PR-event workflow was found after that base alignment. Do not treat the old failures as current code failures or as passing checks. Fresh exact-head validation is still required.

All of the above remains branch-scoped. Protected-main merge, production deployment, write-capable NEXUS enablement, project deletion, live MCP egress, production worker hosting and production database changes remain independently gated.


### Parallel engineering evidence refresh — 2026-12-29 (latest verified)

#### Exact-head CI reconciliation

- **PR #585 — NEXUS trusted call-bound approval transport**, head `3c6fa248559741035d148a48c1e7cb1a6b64c881`: API CI run `52614774481` passed **8/8** (Ubuntu/Windows Python 3.10/3.12, MongoDB integration, Web/browser E2E, desktop security and production-smoke); Security Scanning run `52614774442` passed **5/5** (CodeQL, Python/Web/Desktop dependency audits and secret scanning); API Container Build run `52614774353` passed. The runtime now accepts trusted opaque approvals keyed by the exact provider function-call ID and forwards only the matching approval to the governed registry. Positive and wrong-call-ID negative runtime regressions are included. This is transport only: it does not issue/sign approvals, encrypt or restore continuation state, or prove the full dispatch lifecycle. PR remains Draft/open/unmerged and stacked on #584.
- **PR #584 — governed denial and audit-failure handling**, head `71732ecbbe9e43934a8f9941c50d38dbb1092bd6`: API CI 8/8, Security Scanning 5/5 and API Container Build passed on the recorded exact head. Safe governed denials are surfaced to the model loop; audit delivery failure remains fail-closed.
- **PR #583 — governed approval replay race regression**: API CI 8/8, Security Scanning 5/5 and API Container Build passed on its recorded exact head. Concurrent reuse permits exactly one handler dispatch; durable-consumer rejection stops before audit-start and handler execution.
- **PR #582 — MCP direct-call schema validation**, head `24be075254479227f00123e53686809af2aae92c`: API CI 8/8, Security Scanning 5/5 and API Container Build passed; Python 672 passed / 26 skipped, Ruff passed, Vitest 20 files / 138 tests and Playwright 27/27. Direct calls are validated against narrowed discovered schemas before network dispatch. Proxy DNS rebinding/private metadata/redirect/CONNECT and OAuth isolation remain open.
- **PR #581 — repository-index Windows reparse-point protection**, head `ea58719cb163f39ba58927ce4d45de7386e816ca`: API CI 8/8, Security Scanning 5/5 and API Container Build passed; Python 652 passed / 31 skipped and Ruff passed. This is a traversal hardening slice, not complete incremental indexing/provenance/retrieval acceptance.
- **PR #580 — Companion cross-process workspace lease recovery**, head `e256d6d211c1e7b0d5c9507655fa2e1797b651c6`: API CI 8/8, Security Scanning 5/5 and API Container Build passed; Python 720 passed / 26 skipped and Ruff passed. Spawned-process coverage proves a competing process cannot acquire an active lease and that process termination releases the SQLite lock. Full multi-file transaction/rollback crash-boundary and Windows/POSIX acceptance remain open.

#### NEXUS approval lifecycle boundary

The #519 durable MongoDB ledger, #526 API lifespan initialization, #527 expired-dispatch recovery, #542 execution-capability approval classification, #583 replay/concurrency regression, #584 denial handling and #585 call-bound transport are separate feature-stack increments. The live runtime still lacks the complete integrated, authenticated approval issuance and encrypted continuation lifecycle bound to organization, project, conversation, requester/approver issuer and subject, exact run/tool/call/argument digest, atomic dispatch-time one-use consumption, restart-safe continuation recovery and end-to-end proposal/apply/test/repair evidence. Expired ambiguous dispatches become `uncertain`; never auto-replay them. **Keep all write-capable NEXUS tools disabled** until the integrated lifecycle passes cross-process MongoDB crash/concurrency/restart tests and the full authenticated acceptance journey.

#### Programme-wide status

- Companion: cross-process lease recovery is stronger, but full multi-file atomic commit/rollback and crash recovery remain open.
- MCP: direct schema and endpoint validation are stronger, but connection-time DNS-aware egress controls, private/metadata denial, redirect/CONNECT policy, tenant-scoped OAuth grants and isolated browser workers remain open.
- Repository intelligence: Windows reparse-point traversal is rejected; incremental indexing, provenance, tenant isolation, conflict handling and measured retrieval quality remain open.
- Web/IDE: PR #579's shared Google Fonts Inter loading is validated on its recorded exact head; broader ecosystem typography and authenticated/accessibility workflows remain open.
- Release posture remains **production NO-GO**. These PRs are branch-scoped and Draft/open/unmerged. No protected-main merge, production deployment/traffic change, production database mutation, secret rotation, spending, destructive deletion or write-capability enablement is authorized by these CI results.
