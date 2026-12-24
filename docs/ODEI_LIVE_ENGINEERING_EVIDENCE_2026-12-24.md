# ODEI Studio live engineering evidence — 2026-12-24

**Repository:** `helloinnovators1/odeistudio`  
**Product:** ODEI Studio / NEXUS  
**Scope:** Exact-head evidence observed during the 2026-12-24 engineering session.  
**Release state:** Production NO-GO. No PR was merged and no production configuration was changed.

## Exact-head workflow observations

### PR #382 — TypeScript workspace-root symlink guard

- PR: https://github.com/helloinnovators1/odeistudio/pull/382
- Head: `acb5bd7e2cf396a7f30ecc14732603ca80d8191c`
- API CI run `51584128981`: **success**.
- Security Scanning run `51584129091`: **success**.
- API CI jobs included web tests/build/browser E2E, MongoDB integration, Python 3.10/3.12 on Linux and Windows, desktop security and production smoke script.
- Security jobs included Python/web/desktop dependency audits, secret scanning and CodeQL Python/TypeScript analysis.
- PR state: open, draft, unmerged, mergeable at metadata refresh.
- Scope limitation: component-wise symlink checks reduce traversal exposure but do not establish race-free descriptor-relative path resolution. Do not claim TOCTOU elimination.

### PR #383 — MCP endpoint hostname canonicalization

- PR: https://github.com/helloinnovators1/odeistudio/pull/383
- Head: `f87fcd785450370edcf0c54e32f573389f1aac4a`
- API CI run `51584056115`: **in progress** at the latest poll. Web/browser E2E was still running; MongoDB integration, Python matrix (Ubuntu/Windows 3.10/3.12), desktop security and production smoke jobs had passed.
- API Container Build run `51584056175`: **success**, including non-root execution and read-only filesystem/fail-closed readiness checks.
- Security Scanning run `51584056232`: **success**, including dependency audits, secret scanning and CodeQL.
- PR state: open, draft, unmerged, mergeable at metadata refresh.
- Scope limitation: IDNA/trailing-dot canonicalization closes a static hostname denylist bypass only. It does not pin DNS resolution at connection time, prevent DNS rebinding, validate every redirect destination at the socket boundary, or replace deployment egress restrictions. No write-capable MCP tools are enabled.

### PR #380 — Companion lease/journal boundary hardening

- PR: https://github.com/helloinnovators1/odeistudio/pull/380
- Latest head: `a314cf232f6e87e6acbd2d2d912e2447f2b23af8`
- Branch: `fix/companion-lease-timeout-mainline-20261223`
- New change: reject existing symbolic-link and Windows reparse-point components in the Companion lease and journal state paths before and after directory creation.
- Added regression tests for lease and journal state directories reached through symlinked ancestors; the tests assert no target state directory is created through the link.
- Existing PR #380 changes also validate finite lease timeouts, canonical root/transaction identifiers, JSON-safe bounded receipts, persisted manifest integrity and process-termination lease release.
- The previous exact-head API CI run `51579673444`, container run `51579673450` and Security Scanning run `51579673784` passed before this latest path-ancestor change.
- New exact-head workflow runs: API CI `51585737632`, Security Scanning `51585737583` and API Container Build `51585737566` were created but remained pending with zero jobs at the latest poll. Issue #269 tracks this scheduler/runner condition. Do not carry forward previous pass claims to this new head.
- PR state: open, draft, unmerged, mergeable at metadata refresh.
- Scope limitation: component checks are not race-free descriptor-relative opens. Windows reparse-point behavior requires platform CI; issue #87's full crash-injection acceptance remains open.

### PR #384 — Python repository-index workspace-root ancestor guard

- PR: https://github.com/helloinnovators1/odeistudio/pull/384
- Latest head: `433738212881c23b65c2154a8fa2a3e793d41ff1`
- Branch: `fix/python-index-root-ancestor-symlink-guard-20261224`
- Change: reject symbolic links and Windows reparse points in every lexical component of the supplied workspace-root path; regression coverage includes direct symlinked root and symlinked parent.
- Base: stacked on PR #365. PR #365 remains open/unmerged, so #384 must be revalidated against main after dependency remediation is integrated.
- Exact-head API CI run `51585465447`: **success**.
- Exact-head Security Scanning run `51585465511`: **success**.
- Exact-head API Container Build run `51585465542`: **success**.
- PR state: open, draft, unmerged, mergeable at latest metadata refresh.
- Scope limitation: component-wise `lstat` checks do not provide race-free descriptor-relative opening of the entire workspace-root path. This does not complete issue #86.

### PR #385 — nested filesystem reparse-point traversal guard

- PR: https://github.com/helloinnovators1/odeistudio/pull/385
- Latest head: `3482fd7998ca210561e88e7c9f9b25010dee3011`
- Branch: `fix/python-index-nested-reparse-point-guard-20261224`
- Base: PR #384's workspace-root guard branch.
- Change: skip Windows reparse-point directories and files during discovery, recheck file metadata before reading, and add focused detector coverage.
- Additional dependency correction: exact-head CI exposed that this stacked branch did not inherit PR #365's DOMPurify remediation. Carried the verified `dompurify: 3.5.1` override and matching lockfile entries into this branch. The previous failed audit was against head `d28399cba70d46301565880f0f46eb0ac7fcb082`; it must not be represented as a passing check.
- New head validation: no workflow runs returned yet for `3482fd7998ca210561e88e7c9f9b25010dee3011`.
- PR state: open, draft, unmerged, mergeable at latest metadata refresh.
- Scope limitation: this is not race-free handle-relative Windows traversal; platform-specific integration testing and exact-head validation remain required.


### PR #371 — refreshed catalogue/research documentation head

- PR: https://github.com/helloinnovators1/odeistudio/pull/371
- Latest head at previous evidence refresh: `16f70c8bc877271e3d99f13284d923e516788712`
- Exact-head API CI run `51586299313`: pending at audit time.
- Exact-head Security Scanning run `51586299266`: pending at audit time.
- Exact-head Desktop Release run `51586299481`: queued at audit time.
- PR state: open, draft, unmerged, mergeable. Recheck after this evidence update because it creates a new commit and new workflow runs.


### PR #371 — refreshed catalogue/research documentation head

- PR: https://github.com/helloinnovators1/odeistudio/pull/371
- Latest head: `98ab20d49b5d825f2e77d23c1592fae77129cad2`
- Exact-head API CI run `51585910735`: queued at audit time.
- Exact-head Security Scanning run `51585910750`: queued at audit time.
- Exact-head Desktop Release run `51585910749`: queued at audit time.
- PR state: open, draft, unmerged, mergeable. Do not inherit earlier workflow results from previous documentation commits.

### PR #383 — MCP endpoint hostname canonicalization

- PR: https://github.com/helloinnovators1/odeistudio/pull/383
- Latest head: `f87fcd785450370edcf0c54e32f573389f1aac4a`
- Exact-head Security Scanning run `51584056232`: **success**.
- Exact-head API Container Build run `51584056175`: **success**.
- Exact-head API CI run `51584056115`: **in progress** at audit time.
- PR state: open, draft, unmerged, mergeable.
- Scope limitation: IDNA/trailing-dot canonicalization closes a static hostname denylist bypass only. It does not pin DNS resolution at connection time, prevent DNS rebinding, validate every redirect destination at the socket boundary, or replace deployment egress restrictions. No write-capable MCP tools are enabled.

### PR #365 — web and desktop dependency remediation

- PR: https://github.com/helloinnovators1/odeistudio/pull/365
- Latest head: `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6`
- Exact-head API CI run `51038968061`: **success**.
- Exact-head Security Scanning run `51038968010`: **success**.
- Exact-head API Container Build run `51038968355`: **success**.
- Exact-head Desktop Release run `51038968020`: **success**.
- PR state: open, draft, unmerged, mergeable. These checks apply to this feature-branch head and do not imply mainline remediation.


## Current module classification

The working logical inventory remains 30 modules: 4 implemented foundations, 25 partial modules and 1 planned module. Foundation classifications are not production-readiness claims. Open PRs are not counted as merged implementation.

- Foundations: M01 API/config/health; M04 Companion pairing and bounded reads; M07 persisted owner-scoped conversations; M09 durable task/event records.
- Partial: M02–M03, M05–M06, M08, M10–M27 and M30.
- Planned: M28 complete autonomous agent loop; M29 Agents Window/CLI/cloud agents.

See `docs/MODULE_CATALOG.md` and `docs/ODEI_IMPLEMENTATION_STATUS_2026-12-24.md` for module-level acceptance gates.

## Cross-workstream acceptance still open

1. NEXUS: durable approval consumption is not yet integrated at the actual model-tool side-effect dispatch boundary. Require trusted approval issuance, organization/project/conversation/task/run/issuer/subject/tool/argument binding, atomic one-use consumption, encrypted continuation, restart-safe reconciliation and independent verification. Keep write-capable tools disabled.
2. Companion: lease/journal hardening is incremental; issue #87 still requires multi-file before-images, atomic apply/rollback, external-edit conflict handling and crash injection across filesystem and journal boundaries.
3. Repository intelligence: issue #86 still requires incremental invalidation, deletion propagation, multilingual symbols/references/dependency graph, tenant isolation, stale-hash checks, retrieval quality and authenticated UI provenance.
4. MCP: complete dynamic grant lifecycle/revocation, OAuth audience/Origin validation, server identity/schema lifecycle and connection-time DNS/IP plus deployment egress enforcement.
5. Execution: prove OCI isolation, worker fencing, cancellation, durable child jobs and restart recovery.
6. MAC/MAD: prove provider integration, deployment reconciliation, real telemetry, alerts and rollback in staging.
7. IDE/desktop/browser: complete authenticated journeys, accessibility/responsive visual regression, signed installer/update recovery and CLI/agent UX.
8. Production: verify MongoDB least privilege, restricted network access, backup/restore, rotate previously exposed credentials, validate ODID/JWKS, staging and rollback, protected-main checks and signed supply-chain artifacts.

## Operating constraints

- Routine reversible source, test and documentation work may continue on feature branches.
- Do not merge protected branches, bypass required checks, change production traffic/secrets, incur paid infrastructure or enable NEXUS write-capable tools without their distinct release/security acceptance.
- Passing CI is evidence for the exact tested commit only; it is not merge approval or production acceptance.
- This is a session evidence snapshot. It does not imply unattended background work continues after the session.


## Exact-head refresh — 2026-12-24 (current session)

### PR #371 — research and implementation catalogue
- Latest head: `0b1440cf02c47be1119f58d17c9070343d8fd3a0`.
- API CI run `51586969652`: workflow pending; jobs API returned an empty list at inspection.
- Security Scanning run `51586969666`: three dependency/CodeQL/secret jobs created and queued.
- Desktop Release run `51586969667`: macOS queued; Windows and Linux package jobs in progress.
- PR remains open, Draft, unmerged, mergeable. Empty jobs are not a pass.

### PR #383 — MCP hostname canonicalization
- Exact head `f87fcd785450370edcf0c54e32f573389f1aac4a`.
- API CI `51584056115`, Security Scanning `51584056232`, and API Container Build `51584056175`: all completed successfully.
- PR remains open, Draft and unmerged. Scope does not establish connection-time DNS/IP pinning or remove the need for deployment egress controls.

### PR #384 — workspace-root ancestor symlink guard
- Exact head `433738212881c23b65c2154a8fa2a3e793d41ff1`.
- API CI `51585465447`, Security Scanning `51585465511`, and API Container Build `51585465542`: all completed successfully.
- PR remains open, Draft and unmerged. Descriptor-relative POSIX reads improve race resistance; Windows handle-relative traversal still needs platform-specific acceptance.

### PR #385 — nested reparse-point guard and dependency correction
- Exact head `3482fd7998ca210561e88e7c9f9b25010dee3011`.
- API Container Build `51586924182`: `build-and-smoke` job `159442530369` was in progress at inspection.
- Security Scanning `51586924112`: five jobs created and queued.
- API CI `51586924186`: workflow pending with zero jobs at inspection.
- A previous head's security scan exposed that the branch lacked PR #365's DOMPurify override. The branch now includes `dompurify: 3.5.1` and the matching lockfile. The new exact-head security result is still pending; the previous failure is not to be hidden or treated as passing.
- PR remains open, Draft, unmerged and mergeable.

### Actions scheduling issue #269
- The latest current-session sample again shows API CI runs that are pending with zero jobs, while other workflows materialize queued/running jobs.
- This is consistent with the documented intermittent job-materialization symptom, not proof of a code failure or a successful check.
- No required checks, branch protection, security scanning or concurrency policies were weakened. Repository/organization runner and billing telemetry remain unavailable through this connection; infrastructure-level diagnosis is still open.

### Current open engineering acceptance ledger
The open issue search returned the following active tracks: #195 workflow dependency gating; #87 durable Companion transactions; #86 project-scoped repository indexing; #269 Actions scheduling; #88 governed NEXUS tool loop and verification; #175 DOMPurify remediation; #84 production deployment; #265 MongoDB production readiness; #64 authenticated browser E2E/accessibility; #90 browser/MCP/event-driven agents; #89 parallel agents and resumable sessions; #170 project deletion/lease/GridFS recovery; and #63 protected-main governance.

No merge, production traffic change, production credential mutation, or NEXUS write-tool enablement was performed in this session.


### PR #385 follow-up test coverage — current session
- Added platform-independent simulated Windows reparse-point traversal tests for both directory entries and file entries. The tests synthesize the FILE_ATTRIBUTE_REPARSE_POINT metadata so the policy is exercised on POSIX CI as well as Windows CI.
- Test commit: 45c6ce3749155737d7da33e0588bd3c17f828704.
- Import-cleanup commit: 405200b93029e7f70233e2aa1d6181f31c22f3c9.
- Latest PR head: 405200b93029e7f70233e2aa1d6181f31c22f3c9.
- Latest exact-head workflow lookup returned no workflow runs yet. Mergeability metadata was false at the time of lookup; do not infer a conflict cause without a refreshed diff/base comparison.
- The earlier exact-head container build pass belongs to 3482fd7998ca210561e88e7c9f9b25010dee3011, not this new head, and does not transfer. API CI, Security Scanning and API Container Build must be checked again on the new head.


### PR #385 exact-head workflow refresh after follow-up tests
- Latest head 405200b93029e7f70233e2aa1d6181f31c22f3c9 is open and mergeable at refresh.
- API CI run 51587431125: pending.
- API Container Build run 51587431344: pending.
- Security Scanning run 51587431124: queued.
- No result from the earlier head is carried forward as a pass for this head.

### PR #371 documentation branch refresh
- Latest evidence commit 97acacca4a43288b539f9f9aa5422da995438d5c.
- PR metadata reports mergeable=false and no exact-head workflow runs returned at refresh. Reconcile base/branch state before proposing merge.


### Engineering refresh — current session
- PR #385 exact head 405200b93029e7f70233e2aa1d6181f31c22f3c9: API CI run 51587431125 passed; Security Scanning run 51587431124 passed; API Container Build run 51587431344 passed. PR remains open/unmerged.
- PR #380 exact head 310fe38741ec015a6c977cf86a1b7e4508096b05: API CI run 51588220906 pending; Security Scanning run 51588220697 pending; API Container Build run 51588220840 in progress. PR remains open/unmerged.
- PR #371 exact head 596bae57fd21da5e2b3ac0a8130ff8898e681860: API CI run 51587513666 passed; Security Scanning run 51587513653 passed; Desktop Release run 51587513654 queued. PR remains open/unmerged.
- Repository-index issue #86 already documents incremental update and deletion propagation in its existing service; outstanding acceptance remains language-aware parsing, references/dependency graph, exclusions, measured retrieval quality, authenticated UI provenance and integration/security coverage. No duplicate implementation claim is made here.
- Companion issue #87 remains open: multi-file transactions require durable before-images, ordered commit/rollback, crash recovery and fault injection beyond the current journal/path-guard foundations.


### Merged NEXUS implementation and current PR #380 validation refresh — 2026-12-24
- PR #237 (`abb56dd25b590e80ae2dd68ec2e806da839b8933`): closed/merged; API CI, Security Scanning and API Container Build passed. Adds owner-approved, immutable snapshot/plan-step-bound test-engineer run binding.
- PR #238 (`f36237ec3cae8f6c80320a1963c5f60dcbd6b2c4`): closed/merged; API CI, Security Scanning and API Container Build passed. Adds isolated approved specialist execution-worker bridge.
- PR #240 (`d48b9acdd997e602a416957d7bf522042378f70d`): closed/merged; API CI, Security Scanning, API Container Build and Desktop Release passed. Reviewer evidence is filtered to eligible same-task/same-snapshot test-engineer run IDs with bounded selection.
- PR #241 (`57a2bda1e49d84440af58697bd0af9576db2a6cc`): closed/merged; API CI, Security Scanning and API Container Build passed. Adds governed tool calling on Anthropic routes.
- PR #219 (`c00c5586f694e5daa3162d957772ab50413cc5bc`): closed/merged; API CI, Security Scanning, API Container Build and Desktop Release passed. Propagates disconnect cancellation into streaming provider calls with timeout bounds.
- These merged increments justify reclassifying M28 from Planned to Partial. They do not close issue #88 or prove the full plan -> approval -> worker -> proposal -> owner-approved Companion apply -> fresh snapshot -> verify -> repair -> owner acceptance lifecycle.
- PR #380 exact head `310fe38741ec015a6c977cf86a1b7e4508096b05`: API CI run `51588220906` passed; Security Scanning run `51588220697` passed; API Container Build run `51588220840` passed. PR remains open, mergeable and unmerged.
- PR #371 documentation branch was updated in this session; after sequential documentation commits, re-query its exact head and workflows before treating any checks as current. The docs PR remains open/unmerged.


### PR #379 recursive schema validator lint correction — 2026-12-24
- Inspected exact-head API CI failure at PR #379 head `0addfd60c8dac90a618329da61109499a9f88624`. All four Python matrix jobs failed at the Ruff import-order check in `apps/api/tests/test_mcp_gateway.py`; security scanning and API container build passed. The test code was not reached in those jobs because lint stopped the suite.
- Corrected the import ordering only; commit `e2259f421cafee2c8bd9c6c6df2cfbb999bbb5d0` on `fix/nexus-recursive-tool-schema-validation-20261223`.
- New exact-head workflows had not materialized at the time of this record. No new pass is claimed. The schema validator patch already includes per-type keyword allowlists, recursive nested validation, typed/bounded enum checks and tests rejecting unsupported keywords; full runtime acceptance and live dispatch governance remain separate.


### Latest exact-head workflow poll — current session
- PR #379 head `e2259f421cafee2c8bd9c6c6df2cfbb999bbb5d0`: API CI run `51589050359` has production smoke, desktop security, MongoDB integration and Windows Python 3.12 completed successfully; Windows Python 3.10, Ubuntu Python 3.10/3.12 and web jobs were still running. Security run `51589049962`: Python dependency audit, secret scanning, web dependency audit and desktop dependency audit passed; CodeQL was still running. API container build run `51589049906` passed. No all-checks-passed claim; PR remains open/unmerged.
- PR #380 head `310fe38741ec015a6c977cf86a1b7e4508096b05`: API CI, Security Scanning and API Container Build all completed successfully. PR remains open/unmerged.
- PR #371 head `665122f8487f7d1950861aa4bffa4729553f1d3d`: branch is reported mergeable; API CI and Desktop Release queued, Security Scanning pending. PR remains open/unmerged.
- PRs #383, #384 and #385 retain recorded exact-head success for API CI, Security Scanning and API Container Build. They remain open/unmerged.


### Latest work-session commits — 2026-12-24

- PR #383, commit `d0c5b5bea64f6b29c17e962b193eb68955389581`: added regression cases for Unicode DNS dot-equivalent separators (U+3002, U+FF0E, U+FF61) and terminal Unicode separators in MCP endpoint hostnames. The change relies on IDNA normalization already added in the PR. No exact-head workflow result was returned after this commit. This does not implement connection-time DNS/IP pinning or prevent DNS rebinding.
- PR #315, commit `ee61d6a100c0b75b45f9b4e890f2d41d187600aa`: documented a four-stylesheet Google Fonts token audit. The inspected web CSS files contain shared sans/mono font-family tokens; separately hosted apps and native desktop surfaces remain unaudited. No exact-head workflow result was returned after this documentation commit.
- PR #371, commit `74d118b207a947c5d96b02c564f75b9b1f8bc8de`: expanded whole-ecosystem research with E2E-SWE, MLOps-Bench, RoadmapBench, Long-Horizon SWE and current OWASP agent/MCP security guidance.
- PR #371, commit `5a0f0eac298bc32b660a71b92d52a805a2d659d7`: added a current PR-head validation ledger and clarified that queued/in-progress checks are not passes, and that branch checks do not imply merge/deployment.
- PR #354 latest head `bdd5fdca61c0fd373274199245ffe2c1c506d352`: API CI and Security Scanning were created; at latest job poll MongoDB integration and Ubuntu Python 3.10 passed, while Windows and web jobs were still in progress or queued.
- PR #385 latest head `9794690f796b6db1d1d3f4c1844dbb0ee6a5b96c`: API CI and container build passed; Security Scanning CodeQL remained in progress.
- PR #380 latest head `693a49b359e85442209ebc39848af4dfbeb619db`: API CI and Security Scanning passed, along with API Container Build.

All changes are on reviewable branches. No production traffic, protected-main merge or NEXUS write-capability gate was changed.

## Evidence correction and continuation — 2026-12-24 (latest session)

**Canonical module count:** 30 modules = 4 foundations, 25 partial, 1 planned. This supersedes the stale 4/24/2 paragraph above.

### New exact-head observations

- PR #383 latest head `d0c5b5bea64f6b29c17e962b193eb68955389581`: API Container Build passed; API CI and Security Scanning were not complete at latest inspection. The patch adds Unicode DNS dot-equivalent hostname regression cases. It does not implement connection-time DNS/IP pinning or egress enforcement.
- PR #385 latest inspected head `9794690f796b6db1d1d3f4c1844dbb0ee6a5b96c`: API CI, Security Scanning and API Container Build all completed successfully. It adds nested reparse-point traversal protection and stale-index eviction coverage. This remains component-metadata defense, not race-free handle-relative Windows traversal.
- PR #354 head `bdd5fdca61c0fd373274199245ffe2c1c506d352`: API CI and Security Scanning passed. This validates the TypeScript workspace-root ancestor guard at that head; it does not establish full issue #86 acceptance.
- PR #315 head `ee61d6a100c0b75b45f9b4e890f2d41d187600aa`: API CI and Security Scanning passed. The documented typography audit covers four web stylesheets only; native desktop and independently hosted modules remain to be audited.
- PR #380 head `693a49b359e85442209ebc39848af4dfbeb619db`: API CI, Security Scanning and API Container Build passed on the inspected head. It hardens Companion database-file metadata checks and adds simulated Windows reparse-point tests. This does not satisfy issue #87 multi-file transaction acceptance.
- PR #371 research/documentation branch: commit `878e686217a411d1cdd0a0295e829a601666d7e4` updated the global research document. No pull-request workflow runs were returned for this new commit at inspection time; validation is pending.

### Validation boundary

All listed PRs are feature branches and remain subject to review, merge requirements and fresh mainline validation. Passing CI applies only to the exact commit tested. No production deployment, database mutation, protected-main merge or NEXUS write-tool activation occurred in this continuation.
## Latest repository inspection — 2026-12-24 (follow-up)

### Research/catalogue PR current state

- PR #371 head is `725ee692860defeb8c7fbf842e295a0d5e2f61f2`, open, draft, mergeable and unmerged. It changes 11 files and carries 118 commits relative to its branch history.
- Exact-head API CI run `51593432067` and Security Scanning run `51593432048` are cancelled; Desktop Release run `51593432017` is queued.
- An attempted GitHub rerun of the cancelled API CI and Security Scanning runs was rejected with HTTP 403 (`This workflow run cannot be retried`). No successful rerun is claimed. A fresh push/commit or authorized Actions workflow dispatch is needed to obtain new checks.

### Open acceptance issue inventory (13 issues)

- #195 dependency-gated execution-run dispatch.
- #87 durable multi-file Companion transactions and crash recovery.
- #86 project-scoped repository indexing and code intelligence.
- #269 investigate Actions runs pending with zero jobs.
- #88 governed NEXUS tool loop and automated verification/repair.
- #175 remediate vulnerable DOMPurify dependency chain.
- #84 unblock production deployment and ODID/API provisioning.
- #265 verify and harden production MongoDB readiness before traffic cutover.
- #64 browser E2E, accessibility and responsive visual regression.
- #90 isolated browser automation, MCP integrations and event-driven agents.
- #89 parallel agents, worktrees, durable jobs and resumable sessions.
- #170 project deletion, Companion lease and GridFS recovery acceptance.
- #63 protected-main reviews and required CI/security checks.

These issues remain open in the latest repository search. This list is an acceptance ledger, not a claim that each issue is assigned or being executed concurrently.

### Operational boundary

No protected-main merge, production traffic change, database mutation, credential rotation or NEXUS write-tool activation occurred during this inspection. Feature-branch workflow evidence applies only to the exact commit tested.

## CI status correction and follow-up — 2026-12-24

### PR #371
The previously cancelled exact-head workflow attempts were superseded by fresh workflow runs. For head \`725ee692860defeb8c7fbf842e295a0d5e2f61f2\`, the pull-request runs now report:
- API CI run \`51593455522\`: completed successfully.
- Security Scanning run \`51593455548\`: completed successfully.
- Desktop Release run \`51593455519\`: completed successfully.

This corrects the earlier cancelled/queued snapshot. PR #371 remains open, draft and unmerged.

### PR #383 — MCP hostname canonicalization
Latest head: \`214b3b50a70faebfd5b27833abbb77aabdf9cab0\`.
- API Container Build run \`51593904902\`: completed successfully.
- API CI run \`51593905003\`: pending; no jobs were returned by the latest jobs query.
- Security Scanning run \`51593904885\`: pending; no jobs were returned by the latest jobs query.

The code correction IDNA-normalizes before terminal DNS separator checks. No exact-head API CI or Security pass is claimed yet.

### PR #385 — repository index reparse-point and stale-content eviction
Latest head: \`3ac5e86fdaede33fe1c7f77d92e3564900666a88\`.
- API Container Build run \`51594204826\`: pending.
- API CI run \`51594204839\`: pending.
- Security Scanning run \`51594204779\`: pending.

New tests cover eviction of previously indexed content when the file becomes secret-bearing or binary. These tests are committed but not yet validated by completed exact-head CI.

PRs #383 and #385 remain open, draft and unmerged. These changes do not enable NEXUS write tools or change production traffic.


### PR #385 follow-up — post-discovery containment handling

Latest head: \`5659c83f49222651c874888c176b7362d7787a68\`.
- \`repository_index.py\` now treats a failed post-discovery workspace containment check as an excluded path, rather than allowing \`Path.relative_to\`'s \`ValueError\` to abort the full incremental scan.
- Regression test simulates a path resolving outside the authorized root after discovery and asserts that the previous indexed record is evicted while the scan continues.
- The PR also contains the preceding stale-content eviction tests for symlink replacement, newly detected secret content and binary content.
- Exact-head CI, Security Scanning and API Container Build have not yet been observed for this new head. Do not claim validation until the workflows create jobs and complete.
- This is still not race-free descriptor-relative Windows traversal. PR #385 remains draft/open/unmerged.


### PR #385 follow-up — scan continuity regression

Latest head: \`d5e82c0cc69356a2694a208dcca68109d128ba85\`.
- Extended the post-discovery path-escape regression to include an unaffected file in the same workspace.
- The expected outcome is that the escaping path is skipped and its stale indexed content removed, while the unaffected file remains indexed and searchable.
- Exact-head API CI, Security Scanning and API Container Build are currently pending/queued. No pass is claimed.
- PR #385 remains draft/open/unmerged and still does not claim race-free descriptor-relative Windows traversal.


### Research refresh — latest benchmark and security sources

The whole-ecosystem research catalogue now includes:
- ProgramBench Pro (23 Dec 2026): black-box rebuilding of mature applications and the gap between agent self-report and independent acceptance — https://arxiv.org/abs/2612.33947
- CORE-Bench: code understanding, issue-to-edit localization and context retrieval — https://aclanthology.org/2026.emnlp-main.1604/
- FeatureLoop: evolving requirements in persistent coding workspaces — https://arxiv.org/abs/2610.35488
- Current OWASP AI Agent and MCP security guidance — https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html and https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html

These are research inputs and new evaluation requirements, not claims that the relevant ODEI features are complete.

### PR #385 — scan-continuity test update

Latest head: \`d5e82c0cc69356a2694a208dcca68109d128ba85\`.
- The post-discovery path-escape regression now verifies that unaffected files remain indexed and searchable while the escaped path is skipped and stale content is evicted.
- API Container Build run \`51594825417\`: one job created and queued.
- Security Scanning run \`51594825409\`: pending; no jobs returned.
- API CI run \`51594825545\`: pending; no jobs returned.
- No exact-head pass is claimed. PR #385 remains draft/open/unmerged.


### Companion hard-link regression — PR #380

Latest head: \`52e6a870930539a03f0f767d6a9132c61aa54412\`.
- Added a POSIX regression that creates two hard-link names for one inode and attempts an approved patch against one name.
- The expected behavior is fail-closed rejection, preservation of both names' original content and inode identity, and no pending durable transaction.
- Exact-head push API CI run \`51595192496\` and Security Scanning run \`51595192509\` are queued. No pass is claimed.
- PR #380 remains open/draft/unmerged and is only an incremental safety slice, not issue #87 completion.

### Repository-index exact-head CI recheck — PR #385

Head: \`d5e82c0cc69356a2694a208dcca68109d128ba85\`.
- API Container Build \`51594825417\`: completed successfully.
- Security Scanning \`51594825409\`: queued.
- API CI \`51594825545\`: queued.
- The latter two checks have not completed. No exact-head all-green claim is made.


### MCP canonicalization lint correction — PR #383

The prior exact-head API CI run \`51593905003\` failed in the Ruff lint step on \`mcp_gateway.py:80\` (FURB188: use \`str.removesuffix()\`). This was a lint-only failure, not a hostname validation test failure.
- Fixed the expression without changing the validation order or accepted hostname semantics.
- Fix commit: \`ff6e9471fcaba0d17f55fb23cd06f9beb639bb8b\`.
- New push API CI run: \`51595594277\`, queued.
- New push Security Scanning run: \`51595594354\`, queued.
- No exact-head pass is claimed until both workflows finish.


### Exact-head CI refresh — 2026-12-24 (follow-up)

A fresh poll of the repository workflow jobs established the following:

- PR #385 head \`d5e82c0cc69356a2694a208dcca68109d128ba85\`: API CI run \`51594816992\` completed with all eight jobs successful, including MongoDB integration and all four OS/Python test combinations. Security Scanning run \`51594817052\` had secret scanning and web/desktop dependency audits successful; CodeQL and Python dependency audit remained queued at the time of inspection. API Container Build run \`51594825417\` had previously completed successfully.
- PR #380 head \`52e6a870930539a03f0f767d6a9132c61aa54412\`: API CI run \`51595192496\` had six jobs successful; Ubuntu Python 3.10 and 3.12 remained queued. Security Scanning run \`51595192509\` had web/Python dependency audits and secret scanning successful; CodeQL and desktop dependency audit remained queued. Do not claim full exact-head CI acceptance yet.
- PR #383 correction head \`ff6e9471fcaba0d17f55fb23cd06f9beb639bb8b\`: API CI run \`51595594277\` had desktop-security successful, two Windows tests in progress, and remaining jobs queued. Security Scanning run \`51595594354\` had CodeQL in progress and remaining audits queued. No exact-head pass yet.

The workflow scheduler is progressing slowly, so queued jobs are not treated as passed or failed. These results describe the observed job state at the time of this refresh.


### Companion Windows hard-link coverage — follow-up

PR #380 received commit \`7a6157d8db514ecbf07419823baa2bb96a8d1802\`, adding a Windows-only regression that creates two hard-link names for one file, attempts a governed patch through the alias, and verifies rejection, unchanged content under both names, unchanged inode identity, and no pending journal transaction. This complements the POSIX hard-link regression. The PR head was confirmed, but no workflow run for this new commit was returned at the time of recording; the new Windows test is therefore not yet CI-verified.


### Exact-head workflow refresh — 2026-12-24 (latest poll)

- PR #380 head `7a6157d8db514ecbf07419823baa2bb96a8d1802`: API Container Build run `51595901354` completed successfully. API CI run `51595901402` is pending and returned no jobs at this poll. Security Scanning run `51595901404`: desktop dependency audit passed; CodeQL and Python dependency audit were in progress; web dependency audit and secret scanning were queued. The new Windows hard-link regression is not yet validated by completed API CI.
- PR #383 head `ff6e9471fcaba0d17f55fb23cd06f9beb639bb8b`: API Container Build `51595604256` and Security Scanning `51595604224` completed successfully. API CI `51595604262`: web, Ubuntu Python 3.10, MongoDB integration, desktop-security and Windows Python 3.12 passed; Ubuntu Python 3.12 was in progress, Windows Python 3.10 passed, and production smoke was queued. Do not call API CI fully complete until the remaining jobs finish.
- PR #385 head `d5e82c0cc69356a2694a208dcca68109d128ba85`: API CI `51594825545` completed successfully with all eight jobs; Security Scanning `51594825409` completed successfully with all five jobs; API Container Build `51594825417` completed successfully. These are exact-head passes for the current PR head.
- PR #371 head `2f73338ef0ac038b52c0757686e9a24c78852890`: API CI, Security Scanning and Desktop Release runs `51595956761`, `51595956707`, and `51595956794` were pending/queued at this poll. Earlier workflow results on older heads do not validate this latest head.

All PRs above remain open and unmerged. Workflow state is a snapshot; pending and queued jobs are not treated as passes. No production traffic, protected-main branch or NEXUS write-tool settings were changed.


### Companion receipt UTF-8 validation regression — 2026-12-24

- PR #380 adds explicit UTF-8 encoding validation inside the receipt serialization error boundary. A receipt containing an unpaired Unicode surrogate now fails as a controlled `ValueError` rather than leaking a raw `UnicodeEncodeError` after JSON serialization.
- Regression test `test_finish_rejects_receipt_with_lone_surrogate_as_validation_error` verifies the invalid receipt is rejected and the durable transaction remains pending for recovery; no false terminal receipt is written.
- Commits: implementation `595598913bdee5ca2d65d6bf6d982068c017f5c7`; regression test `7134e6151740b5c49934f09d5afb8a203527b9d5`.
- At evidence refresh, PR #380's new head had no workflow runs returned yet. The code/test change is committed but not CI-verified. The earlier PR workflow results do not validate this head.


### Workflow follow-up poll — 2026-12-24

- PR #383 exact head `ff6e9471fcaba0d17f55fb23cd06f9beb639bb8b`: API CI run `51595604262` completed successfully with all eight jobs passed, including both Ubuntu and Windows Python versions, MongoDB integration, web, desktop security and production smoke. Security Scanning `51595604224` and API Container Build `51595604256` also completed successfully. PR remains draft/open/unmerged.
- PR #385 exact head `d5e82c0cc69356a2694a208dcca68109d128ba85`: API CI `51594825545`, Security Scanning `51594825409`, and API Container Build `51594825417` all completed successfully. PR remains draft/open/unmerged.
- PR #380 exact head `7134e6151740b5c49934f09d5afb8a203527b9d5`: three workflows were created (`51596458097` Security Scanning, `51596458102` API CI, `51596458113` API Container Build), but all remained pending and returned no jobs at the latest poll. The Companion receipt UTF-8 regression is committed but not yet CI-verified. This resembles the zero-job scheduling symptom tracked in issue #269; no cause is established.
- PR #371 exact head `a9a701861bba90bbf5b24d58a9aabf4d82a5d558`: API CI and Security Scanning were pending with no jobs returned; Desktop Release had three packaging jobs queued. PR remains draft/open/unmerged.
- No merge, production deployment, traffic change, or write-capable NEXUS enablement occurred.


### Companion surrogate regression correction — 2026-12-24

- Source review found that the newly added lone-surrogate regression initially used a double-escaped string and therefore did not reliably construct an unpaired surrogate. Corrected the test fixture to use the actual Python Unicode escape `\\ud800` in the source literal, which evaluates to an unpaired surrogate at runtime.
- Correction commit on PR #380: `b9ac909ce364f483d57b4fc0e394b43b3db25244`. Confirmed the fetched source line contains the single-escaped Python literal. This test correction is committed but not yet CI-verified; no workflow run was returned for the latest head at the time of the poll.
- This supersedes any earlier statement implying the first version of the regression fully exercised the lone-surrogate case.


### Companion manifest UTF-8 boundary hardening — 2026-12-24

- Added strict UTF-8 validation of the fully serialized journal manifest before SQLite persistence. This closes a separate input boundary where an unpaired surrogate in a path (rather than file content) could otherwise fail during SQLite text binding outside the intended validation error path.
- Added a regression test proving a lone-surrogate path is rejected before a pending transaction is persisted. The test fixture was reviewed and corrected to contain a single Python Unicode escape, which constructs the actual unpaired surrogate at runtime.
- Source commit: `68681330c7985085e75e05adf952399ac06c3135`; regression fixture commits: `7704a2c2387ce9f0a6d8efa0e84b52e9b01b90da` and `962ca7cd6258334dd885053e8f5fd1eb21d0e069` on PR #380.
- The latest PR #380 head is `962ca7cd6258334dd885053e8f5fd1eb21d0e069`. No workflow runs were returned for this exact head at the latest poll. Implementation and test are committed but not CI-verified; no local test execution is claimed.


### Latest exact-head workflow poll and research refresh — 2026-12-24

- PR #380 latest head `962ca7cd6258334dd885053e8f5fd1eb21d0e069`: API CI run `51596902579` pending, API Container Build `51596902321` pending, Security Scanning `51596902395` queued. Attempt to fetch job details failed at the connector layer; no job-level conclusion is available. The latest code/test remain unverified.
- PR #383 exact head `ff6e9471fcaba0d17f55fb23cd06f9beb639bb8b`: API CI `51595604262`, Security Scanning `51595604224`, API Container Build `51595604256` completed successfully.
- PR #385 exact head `d5e82c0cc69356a2694a208dcca68109d128ba85`: API CI `51594825545`, Security Scanning `51594825409`, API Container Build `51594825417` completed successfully.
- PR #371 documentation branch exact head `65eb08048678f8782bfa66468762247f480e7591`: API CI `51596928781` pending, Security Scanning `51596928797` pending, Desktop Release `51596928858` queued.
- Research document refresh committed separately as `4ea96347289d681739ebe6fa9563c6ba12d21fbd`; adds current Vals Index, INTELLECT-4, code-agent security survey, DeepMind stateful oversight and framework-evaluation findings. These sources inform design, not implementation status.
- No PR merged, production traffic changed, or NEXUS write-capable tools enabled.


### PR #380 Windows hard-link regression correction — 2026-12-24

- Exact-head API CI run `51596902579` completed its Linux Python 3.10/3.12 tests, MongoDB integration, web E2E, desktop IPC security and production-smoke jobs successfully. Both Windows Python 3.10 and 3.12 test jobs failed on the same Windows-only hard-link regression.
- The failure was an incorrect test expectation, not a bypass: the implementation raises the dedicated `UnsafeWindowsPath` exception (a subclass of `OSError`) when a patch target has multiple hard links, while the test incorrectly expected `ValueError`.
- Corrected only the Windows-specific test to import and expect `UnsafeWindowsPath`; retained the assertions that both hard-link names remain unchanged and no transaction is left pending.
- Test correction commit on PR #380: `44df3b88694b79b2113490c030077cfc77631f59`.
- The correction must be revalidated by fresh Windows CI on the new exact head. No test pass is claimed for this correction until those runs complete.
- API Container Build and all five Security Scanning jobs passed on the previous head `962ca7cd6258334dd885053e8f5fd1eb21d0e069`; these results do not validate the newer test-only commit.


### Companion Windows hard-link test and lint follow-up — 2026-12-24

- PR #380 commit `44df3b88694b79b2113490c030077cfc77631f59` corrected the Windows-only hard-link regression to expect the actual `UnsafeWindowsPath` exception, which is an `OSError` subclass. The prior implementation correctly rejected the hard-linked target; the test had asserted the wrong exception class.
- The next CI run (`51598006161`) exposed a separate Ruff import-order issue in the new test. Linux Python 3.12 reported I001 at the two local imports. Corrected the import order in follow-up commit `abd3ea2b0772d8a653616169d303a70eba05050f`.
- On the intermediate head, API Container Build `51598006127` completed successfully. Security Scanning `51598006158` and API CI `51598006161` were still running/queued at last poll; API CI's Linux 3.12 lint job had failed on import ordering, and Windows test jobs were still in progress. These intermediate results are superseded by the new head and do not establish its status.
- Latest PR #380 head is `abd3ea2b0772d8a653616169d303a70eba05050f`. Fresh exact-head PR workflows are now present: API Container Build `51598137582` queued, Security Scanning `51598137601` pending, API CI `51598137611` pending. Push-event API CI `51598126496` and Security Scanning `51598126522` are also pending. No latest-head pass is claimed.
- Global research refresh commit `b868d76aefb58c6f88131ea7ca52831b5f8d3b6a` adds the 14 December long-horizon projects survey, 22 December Senior SWE-bench, Green CI/Swallowed Errors findings and current OWASP agent/MCP execution-security requirements.


### PR #380 latest exact-head CI materialization — 2026-12-24

- Latest source head remains `abd3ea2b0772d8a653616169d303a70eba05050f`; PR remains open and unmerged.
- Pull-request API CI run `51598137611` has now materialized all eight jobs: desktop-security, MongoDB integration, production smoke, web, Ubuntu Python 3.10/3.12 and Windows Python 3.10/3.12. At latest poll, all eight were queued; this is job creation, not a passing result.
- Pull-request API Container Build `51598137582` has one build-and-smoke job queued.
- Pull-request Security Scanning `51598137601` still returned zero jobs at latest poll.
- Push-event API CI `51598126496` has all eight jobs created; Windows Python 3.12 and Ubuntu Python 3.12 were in progress, with remaining jobs queued.
- Push-event Security Scanning `51598126522` has all five jobs created and queued.
- This confirms delayed job materialization on some event/workflow runs, while the PR security workflow remains unresolved. No checks were bypassed or weakened.


## Current-session exact-head refresh — repository indexing and parallel workstreams

### PR #390 — fail-closed Python repository scan
- Latest code head before style-only follow-up: `224d14f99a93e0561a2e0fca6a3aa21e55970471`; a subsequent assertion-formatting commit is `29753c2b363d4b159b9b29578ff34bfe792958ec`.
- The code tests root enumeration denial, nested-directory enumeration denial after root-file discovery, and entry metadata failure. All assert that no partial revision or searchable content is published.
- At the first exact-head refresh, API CI and Security Scanning were pending with zero jobs; the container build was running and subsequently passed on `224d14f`. These results do not validate the later style-only head.
- Current PR #390 remains open and Draft. New exact-head workflows must be checked for `29753c2` before claiming validation.
- The zero-job behavior is tracked under #269; do not bypass required checks or call pending runs green.

### PR #354 — TypeScript indexer
- Head `7385d8096e167e067f2475a3d52fa7b577e8a13d`.
- Security Scanning completed successfully (dependency audits, secret scan and CodeQL).
- API CI's Linux/Windows Python, MongoDB integration and production-smoke jobs completed successfully; web was still running and desktop-security queued at inspection.
- API CI is not yet complete. No complete exact-head pass is claimed.

### PR #388 — bounded Python enumeration
- Head `6334b1bc956f8a1020b468994ecfefd0d2e17d40`.
- Exact-head API CI, Security Scanning and API Container Build completed successfully.

### Parallel foundations
- PR #376 durable governed approval store: exact-head API CI, Security Scanning and API Container Build passed. This remains a persistence foundation, not the complete live model-loop approval-to-side-effect bridge.
- PR #380 Companion lease/journal hardening: exact-head API CI, Security Scanning and API Container Build passed on `dec63d13ac366a97edf105408360230843186aa9`; issue #87's multi-file crash-injection acceptance remains open.
- PR #386 strict journal JSON validation: exact-head API CI, Security Scanning and API Container Build passed on `cc60cd1d913b357e46f7b9498d65c0e30c877993`.
- PR #371 documentation refresh: latest documentation head `9c4d5b77ae86b62d1f00a8a36a28ca9f9509a1b4`; API CI and Security Scanning pending, Desktop Release queued.

### Interpretation
These are feature-branch facts, not merged-mainline or production acceptance. A check result applies only to the exact SHA that was tested. The code and documentation branches have subsequent commits that require their own exact-head checks.


### PR #390 follow-up — interrupted directory iteration
- Added a regression where directory enumeration yields an initial file entry and then raises `PermissionError` during iterator consumption.
- The test asserts that the incomplete scan raises `RepositoryIndexError` and publishes no index revision, file metadata or searchable content.
- Commit: `fca56e47f0c43121cf72ac07d1fc859a52641e50`.
- Latest PR head at refresh: `fca56e47f0c43121cf72ac07d1fc859a52641e50`. Workflow lookup had not returned runs yet; exact-head validation is outstanding.


### PR #390 follow-up — preserve last complete index on failed incremental refresh
- Added a regression that first builds a valid index, then creates a nested directory whose enumeration fails.
- The test asserts that the failed refresh leaves the previous revision and previously indexed file intact, while never exposing content from the incomplete new scan.
- Commit: `cc194947c9e52e002efbc8363c0cafd522b950f2`.
- This verifies the intended publish-at-end behavior for failed incremental scans. Exact-head CI remains required.

### Expanded open pull-request portfolio snapshot
The current GitHub open-PR search includes additional active remediation beyond the previously highlighted PRs:
- Repository indexing/filesystem safety: #382, #384, #385, #387, #388, #390 and TypeScript indexing #354.
- NEXUS approvals and lifecycle: #357, #359, #363, #364, #369, #375, #376, #377, #378 and #379.
- MCP governance and endpoint security: #360, #361, #362, #370 and #383.
- Companion recovery and journal safety: #380, #386 and earlier journal/lease work.
- Global typography: #314 and #315.
- MAC/MAD, desktop, ODID and release work: #317–#328 and related feature PRs.
- Documentation and roadmap: #351, #353, #355, #367 and #371.
This search is a point-in-time open-PR snapshot, not a declaration that every listed branch is current, mergeable, or validated. Each must be assessed against its own head SHA and acceptance evidence.


### PR #390 exact-head workflow scheduling refresh
At source head `cc194947c9e52e002efbc8363c0cafd522b950f2`:
- API CI run `51608053002` materialized eight jobs. Desktop security passed; Windows Python 3.10 and 3.12 were in progress; production smoke, Ubuntu Python 3.10/3.12, MongoDB integration and web were queued at observation.
- API Container Build run `51608052872` materialized its build-and-smoke job, in progress.
- Security Scanning run `51608052911` still returned zero jobs.
This is mixed/delayed scheduling recovery, not a green check set. The observation was added to repository issue #269. Do not weaken required checks or treat queued/running workflows as passing.


### Additional exact-head validation — MCP and repository filesystem hardening
The following open draft PR heads were rechecked through GitHub Actions job results:
- PR #379, head `e2259f421cafee2c8bd9c6c6df2cfbb999bbb5d0`: API CI 8/8, Security Scanning 5/5, API Container Build 1/1 passed.
- PR #383, head `ff6e9471fcaba0d17f55fb23cd06f9beb639bb8b`: API CI 8/8, Security Scanning 5/5, API Container Build 1/1 passed.
- PR #385, head `629a3c013e7b0d3af7bb0a09a2cd5729b8912391`: API CI 8/8, Security Scanning 5/5, API Container Build 1/1 passed.
- PR #387, head `65807f4c7ab18706a02b2cc81e03256d9c793f27`: API CI 8/8, Security Scanning 5/5, API Container Build 1/1 passed.
These are exact-head feature-branch validation results, not merges or production acceptance.

### PR #390 scheduling progress — follow-up
At exact head `cc194947c9e52e002efbc8363c0cafd522b950f2`:
- API CI: desktop security passed; Windows Python 3.12 passed; Windows Python 3.10 in progress; Ubuntu Python 3.10/3.12, MongoDB integration, production smoke and web queued.
- API Container Build: build-and-smoke passed.
- Security Scanning: all five jobs now materialized and queued.
No full API CI or Security Scanning pass is claimed yet.


### PR #390 exact-head validation completed — 2026-12-24
At source head `cc194947c9e52e002efbc8363c0cafd522b950f2`, the latest GitHub Actions inspection confirms:
- API Container Build run `51608052872`: completed successfully.
- Security Scanning run `51608052911`: all five jobs completed successfully (Python, web and desktop dependency audits, CodeQL, secret scanning).
- API CI run `51608053002`: all eight jobs completed successfully, including Ubuntu and Windows Python 3.10/3.12, MongoDB replica-set integration, web/browser E2E, desktop security and production-smoke compatibility.

This is a complete exact-head workflow pass for PR #390. PR #390 remains open and Draft; checks passing do not merge it or establish production acceptance. The PR still requires review and protected-branch merge policy. The scan hardening intentionally fails closed on root/nested enumeration, iterator and entry metadata errors, and preserves the last complete index when a refresh fails.

### Current documentation evidence refresh
The live engineering ledger records exact-head results for PR #390. The module catalogue remains 4 foundational, 25 partial and 1 planned; this classification is not a production-readiness claim. Production MongoDB, credential rotation, API/ODID/worker provisioning and the NEXUS approval-to-write execution gate remain separate release blockers.


## Follow-up exact-head workflow audit — 2026-12-24 (session refresh)

- PR #371 head `000a4a2062e7dbd624881970dd6e338945831770`: GitHub now reports mergeable=true (previously false). Security Scanning completed successfully (5/5 jobs). API CI remains in progress at audit time: Ubuntu 3.12 passed; Windows 3.10/3.12, MongoDB integration and browser E2E were still running. Desktop Release remained in progress/queued: Linux packaging passed; Windows native PTY rebuild was still running; macOS packaging was queued. PR remains Draft/open/unmerged. Do not infer complete validation from partial jobs.
- PR #354 head `7385d8096e167e067f2475a3d52fa7b577e8a13d`: API CI completed successfully (8/8 jobs, including MongoDB replica-set integration, Windows and Ubuntu test matrix, desktop IPC security and browser E2E); Security Scanning completed successfully (5/5). PR remains Draft/open/unmerged and stacked on the desktop/dependency branch.
- PR #390 head `cc194947c9e52e002efbc8363c0cafd522b950f2`: previously recorded exact-head API CI 8/8, Security Scanning 5/5 and API Container Build passed. PR remains Draft/open/unmerged.
- Issue #87 acceptance remains open: durable multi-file Companion transaction journal, before-images, atomic apply/rollback, crash recovery and cross-platform fault-injection acceptance.
- Issue #86 acceptance remains open: project-scoped multilingual indexing, incremental updates, dependency graph, deletion propagation, tenant-safe persistence, retrieval quality/provenance and authenticated UI journey.

This update records workflow evidence and open acceptance boundaries only. It does not claim production readiness, merge, deployment or completion of either issue.


## Global research refresh — long-horizon engineering and agent security (2026-12-24)

### Benchmark evidence
- NL2Repo-Bench evaluates repository generation from a requirements document and empty workspace. Its published experiments report that even the strongest evaluated agents achieve around 40% average test pass rates, with premature termination, global-coherence loss and fragile cross-file dependencies among observed failure modes. Source: https://proceedings.mlr.press/v306/ding26j.html
- RoadmapBench evaluates 115 long-horizon upgrade tasks across 17 repositories and five languages; its strongest evaluated model resolves 39.1% of tasks. This supports explicit dependency-aware roadmaps and multi-target verification rather than isolated issue completion. Source: https://arxiv.org/abs/2605.15846
- E2E-SWE evaluates 186 whole-repository generation tasks across 11 languages; pass@1 ranges from 11.7% to 67.7% across evaluated models. Source: https://arxiv.org/abs/2609.38335
- LoLBench evaluates proposal-to-implementation work across 29 large software systems; the best evaluated agent resolves 14% of tasks. File-tree and API context improve results, emphasizing repository localization and source-grounded context. Source: https://arxiv.org/abs/2609.37143
- DeepSWE emphasizes held-out engineering tasks and implementation-independent verifiers, supporting independent acceptance oracles rather than relying only on tests authored by the implementation agent. Source: https://arxiv.org/abs/2607.07946

### Security requirements
- OWASP's AI Agent and MCP guidance recommends least agency, explicit allowlists, isolation, human approval for high-impact operations and independent pre-execution checks that the agent cannot modify or bypass. Source: https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/
- OWASP MCP guidance requires explicit consent and complete tool-argument visibility for sensitive operations; tool availability or annotations do not establish user authorization. Source: https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html
- OWASP Secure Coding with AI guidance highlights MCP tool poisoning/rug-pull risks, schema pinning, sandboxing, network egress controls and task-scoped credentials. Source: https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html

### ODEI engineering implications
1. Preserve a durable project-obligation ledger: requirements, dependencies, accepted outcomes and regression obligations survive across agent sessions.
2. Ground code changes in indexed file trees, symbol/API references, hashes and provenance; fail closed when inventory is incomplete or stale.
3. Use independent acceptance oracles, held-out tests, security checks and fault injection for agent-authored changes.
4. Bind each sensitive tool dispatch to a durable, one-use, exact-action approval and revalidate authorization immediately before execution.
5. Keep execution isolated with task-scoped identity, resource bounds and network egress policy; never expose long-lived production credentials to agents.
6. Measure model routing by task class, secure correctness, reliability, cost and latency on ODEI workloads rather than a single aggregate leaderboard.

These findings are research inputs and design requirements, not claims that the corresponding ODEI modules have already passed implementation acceptance.


## Exact-head follow-up — PR #391 Companion journal validation (2026-12-24)

Latest PR head: `438bf7cfb300ce4fa53beae7251615aba40cce68`.

- API CI run `51613526447`: completed successfully.
- Security Scanning run `51613526517`: completed successfully.
- API Container Build run `51613526464`: completed successfully.
- Desktop Release run `51613526408`: Linux packaging passed; Windows packaging passed; macOS packaging remained queued at the latest job-level inspection.
- PR #391 remains open, Draft, unmerged and mergeable. The exact-head macOS package job is not a pass until it completes.

The latest change centralizes strict lowercase 64-character hexadecimal workspace-root-key validation across journal preparation and lookup boundaries, and adds regression coverage for malformed/noncanonical persisted identities. Existing validation error wording is preserved. The PR also carries dependency remediation changes documented in its patch.

This does not complete issue #87. Multi-file transactional application, durable before-images, atomic ordered commit/rollback, crash recovery and the complete Windows/POSIX fault-injection acceptance matrix remain open. No production write capability is enabled by this work.

## Repository-index hardening — PR #390 latest observation (2026-12-24)

PR #390 remains open and Draft at `cc194947c9e52e002efbc8363c0cafd522b950f2`. Its latest exact-head CI evidence previously recorded API CI 8/8, Security Scanning 5/5 and API Container Build passed. Subsequent workflow inspection recorded delayed job materialization; all five Security Scanning jobs materialized, with Python dependency audit passed while CodeQL was in progress and remaining security jobs queued. API CI had desktop security and Windows Python 3.12 passed, with other matrix/integration/web jobs queued or in progress; container build passed. Do not replace this mixed job-level snapshot with an all-green claim until a fresh exact-head workflow poll confirms completion.

PR #390's fail-closed behavior prevents incomplete directory enumeration or entry metadata failures from publishing a partial repository index and preserves the last complete index. It remains a bounded indexing correctness improvement, not persistent incremental indexing, multilingual code intelligence, tenant-scoped durable storage or semantic retrieval acceptance.

## Current release boundary

PR #391 and PR #390 are not merged. Protected-main review and required checks remain in force. Production database network restriction, backup/restore verification, credential rotation, production API/ODID/worker provisioning and the NEXUS durable approval-to-dispatch acceptance gate remain blockers. No deployment or production traffic change is claimed.


## Global research refresh — agentic engineering and harness security (2026-12-24)

### New literature reviewed

- **From Code Completion to Agentic Development: A Survey of AI Coding Agents, Ecosystems, and Evolving Software Engineering Practice** (2026 survey; literature cutoff 28 February 2026) organizes systems by interaction paradigm, computational architecture, deployment form, orchestration mode and human-oversight mode. It cautions that public evidence supports bounded task execution rather than reliable end-to-end ownership of production development. Source: https://link.springer.com/article/10.1007/s41019-026-00371-9
- **Long-Horizon Software Engineering Agents: From Tasks to Projects** (survey published December 2026) reports that agents perform markedly worse when continuing on their own earlier work; retaining the conversation alone does not close the gap. It proposes measuring retained functionality and conformance to active requirements. Source: https://longhorizonswe.github.io/
- **ABC-Bench** evaluates 224 practical backend tasks across 8 languages and 19 frameworks, requiring repository exploration, containerized service instantiation and external end-to-end API tests. Its results show persistent reliability gaps in realistic backend workflows. Source: https://aclanthology.org/2026.findings-acl.1142/
- **HarnessSecurity-Bench** evaluates 23 tasks across five attack surfaces and finds that enabling auto-approval can substantially increase attack success; it also demonstrates that controls must be tested against alternative paths to protected operations. Source: https://arxiv.org/abs/2610.07639
- **A focused survey of code agent security: Attacks, defenses, and evaluation** synthesizes 82 studies and identifies chained attacks across tools, memory and supply chain, recommending prevention, detection, containment and recovery coverage. Source: https://www.sciencedirect.com/science/article/pii/S0950584926002776
- **Agentic Coding in the Wild** characterizes production coding-agent workloads at scale and highlights long-tailed tool/token consumption and context-cache discontinuities across turns. Source: https://www.microsoft.com/en-us/research/publication/agentic-coding-in-the-wild-characterizing-github-copilot-at-production-scale/
- **NL2Repo-Bench** reports that even the strongest evaluated agents achieve about 40% average test pass rate on long-horizon repository generation, with global coherence and cross-file dependencies remaining difficult. Source: https://proceedings.mlr.press/v306/ding26j.html

### Updated ODEI design and acceptance implications

1. Add retained-functionality and active-obligation regression metrics to every multi-session NEXUS task; conversation recall alone is not sufficient.
2. Require end-to-end service execution and external API tests for backend changes, not only unit tests or static checks.
3. Test each security control against alternate tool paths, indirect shell/file operations, MCP tools, skills, memory and agent delegation.
4. Evaluate auto-approval and reduced-friction modes as security-sensitive policy changes, not harmless UX settings.
5. Measure agent runtime costs across turns, context compaction and model switches; apply per-task budgets and resumable checkpoints.
6. Extend agent security acceptance across prevention, detection, containment and recovery, including supply-chain and memory threats.
7. Keep production ownership and high-impact decisions under explicit human review; benchmark success does not establish permission to deploy or merge.

These findings update the global research programme. They do not represent completed implementation or a security certification.

## Latest workflow recheck — PR #391 (2026-12-24)

At this inspection, PR #391 head remained `438bf7cfb300ce4fa53beae7251615aba40cce68`, Draft/open/mergeable. API CI, Security Scanning and API Container Build were completed successfully. Desktop Release remained queued; its Linux and Windows packaging jobs passed, while macOS packaging remained queued. No all-platform desktop release pass is claimed.


## Exact-head verification refresh — 2026-12-24 (10:19 PT)

### PR #392 — Windows Companion recovery boundary tests

Head: `a6d5d6dbf26b4d6b38b5b3dffd7cfe866a7176c7`; PR remains open and Draft.
- API CI `51628114012`: passed all 8 jobs, including Windows Python 3.10/3.12, Ubuntu Python 3.10/3.12 and MongoDB integration.
- API Container Build `51628114082`: passed.
- Security Scanning `51628114250`: failed only in Web dependency audit. CodeQL Python/TypeScript, secret scanning, Python dependency audit and Desktop dependency audit passed.
- The web audit reports DOMPurify `<=3.4.18` via Monaco, advisories GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j. This is the dependency finding already tracked for remediation in PRs #299/#391, not a Companion test failure.
- The Windows recovery test injects a Python interruption after the native namespace operation and restarts the registry. It is not a hard OS-level process-kill test; subprocess termination and the broader fault-injection matrix remain outstanding.

### Related exact-head remediation and indexing checks

- PR #299 head `50deeaee3199f7941ccd903a4aede06ede7975f5`: API CI, Security Scanning and Desktop Release all passed. This branch includes the DOMPurify 3.5.1 override/lockfile update and node-gyp 13.2/tar v8 compatibility correction. It remains open and Draft.
- PR #391 head `438bf7cfb300ce4fa53beae7251615aba40cce68`: API CI, Security Scanning and API Container Build passed. Desktop Linux and Windows packaging passed; macOS packaging was cancelled, so the desktop matrix is incomplete. It remains open and Draft.
- PR #390 head `cc194947c9e52e002efbc8363c0cafd522b950f2`: API CI, Security Scanning and API Container Build passed. Its fail-closed scan behavior preserves the previous complete index when directory enumeration or entry metadata fails. It remains open and Draft.
- PR #388 head `6334b1bc956f8a1020b468994ecfefd0d2e17d40`: API CI, Security Scanning and API Container Build passed. Its bounded directory enumeration remains stacked on earlier reparse-point work and is not a complete repository intelligence implementation.
- PR #371 documentation branch: API CI and Security Scanning passed on head `d85c506e45a102d27ac35b8295b47e01264e161d`; Desktop Release failed because macOS packaging was cancelled while Linux and Windows passed. The docs branch remains open and Draft.

### Integration and release boundary

These are branch-head workflow results, not merged-mainline acceptance. Dependency changes must be reconciled without blindly duplicating lockfile edits across PRs. Companion hard process-kill recovery, the full multi-file transaction matrix, repository-index persistence/tenant isolation, independent review, protected-main checks and production readiness remain open. No production deployment or traffic change is claimed. NEXUS write-capable tools remain disabled pending durable approval-to-dispatch integration and crash/recovery/security acceptance.


## Exact-head verification refresh — 2026-12-24 (11:45 PT)

### PR #392 — node-gyp tar v8 compatibility follow-up

- Applied commit `1a98d4794f81247c8600efe60e462c6c189e0314` to branch `test/companion-windows-crash-recovery-boundary-20261224`.
- Updated `apps/desktop/scripts/patch-node-gyp.cjs` using the already-reviewed guard from PR #391. The patch now recognizes the upstream node-gyp 13.2.0+ implementation that streams via `source.iterator({ destroyOnReturn: false })` and drains with `await finished(source.resume())` as already tar-v8 compatible. Unsupported layouts still fail closed.
- This fixes the exact failure observed in Desktop Release run `51644506640`: Linux, macOS and Windows all failed at `patch:node-gyp` with “Unsupported node-gyp install.js layout”; the web renderer build and dependency install had succeeded.
- New exact-commit runs for `1a98d4794f81247c8600efe60e462c6c189e0314`: Desktop Release `51655525640`, Security Scanning `51655525629`, API CI `51655525675`, API Container Build `51655525661`. At the latest poll, Desktop Release and Security Scanning were queued; API CI and API Container Build were in progress. No pass is claimed until all complete.
- The earlier exact-head API CI, Security Scanning and API Container Build for PR #392 passed after the DOMPurify 3.5.1 remediation; this new commit still requires its own complete exact-head checks.
- Companion recovery test scope remains Python interruption/restart simulation, not hard OS-level process termination. Full subprocess kill and fault-injection acceptance remain open.

### PR #371 — module catalogue documentation

- Latest inspected head: `af035602b91f640d99c51075a1703fff8bca8d40`; open, Draft, mergeable.
- Exact-head API CI and Security Scanning completed successfully.
- Desktop Release failed because the macOS packaging job was cancelled; Linux and Windows packaging jobs passed. Do not claim full desktop matrix acceptance.

### Live NEXUS source audit

- Default-branch `apps/api/odei_api/services/agent_runtime.py` still runs a bounded stateless Responses API loop with `store=False`; governed dispatch calls `governed_registry.execute(name, arguments)`.
- Default-branch `apps/api/odei_api/services/nexus_inspection.py` still constructs the registry without the durable approval consumer.
- The open durable approval-store work remains a persistence foundation, not the live authorization-to-side-effect boundary. Keep model-visible tools read-only and write-capable tools disabled until conversation-bound atomic consume, process-independent replay prevention, restart reconciliation and independent verification are integrated and tested.

These updates are branch-level engineering evidence only. They do not represent a merge, production deployment, production readiness or completion of the full module acceptance ledger.


## Exact-head verification refresh — 2026-12-24 (12:10 PT)

### PR #392 — actual child-process termination coverage

- Latest head: `f2ca139645a8c4859f593cc305e0a5adc010ddb2`.
- Added `test_subprocess_termination_recovers_native_namespace_mutation`, parameterized over create, update and delete.
- A child Python process performs the native patch operation and then calls `os._exit(73)` before the batch can write its terminal commit state. The parent asserts the child exit code, confirms the intermediate namespace state, opens a fresh registry and verifies journal recovery restores the original state.
- This is a genuine process-termination test, unlike the earlier in-process KeyboardInterrupt simulation. It does not simulate power loss or storage-device cache loss.
- Exact-head runs: API CI `51658590343` queued; Security Scanning `51658590480` queued; API Container Build `51658590368` in progress; Desktop Release `51658590345` queued at the last poll. No result is claimed for the new test until CI completes.
- The PR description and issue #87 were updated to record the scope and acceptance boundary.

### Desktop compatibility and macOS workflow status

- Prior #392 head `1a98d4794f81247c8600efe60e462c6c189e0314`: API CI, Security Scanning and API Container Build passed. Linux and Windows packaging jobs passed; macOS packaging job `159671812815` was cancelled. The overall Desktop Release workflow therefore failed despite the node-gyp correction working on the two runners that completed.
- PR #371 documentation head `0ce9bc62b75c8f3513ef584ac94ae7e4c58b09f5`: API CI and Security Scanning passed; Linux and Windows packaging passed; macOS packaging job `159672247597` was cancelled.
- Cancellation is not evidence of a macOS packaging defect or success. macOS packaging remains unverified on these heads.

No merge, production deployment or production acceptance is implied. PR #392 remains Draft pending exact-head validation and independent review; the full issue #87 acceptance matrix remains open.


## Exact-head CI correction — PR #392 (2026-12-24 12:15 PT)

The first subprocess-test head `f2ca139645a8c4859f593cc305e0a5adc010ddb2` started API CI and exposed one Ruff F821: the parent-side recovery assertion used `WorkspaceHandleRegistry` without importing it in the test function. This was a test-only lint failure, not a runtime or recovery assertion result.

Added the local import in commit `31805590053b4b5c7de95333f0ffd3e8f0593417`. New exact-head checks:
- API CI `51658717014`: pending.
- Security Scanning `51658716975`: pending.
- API Container Build `51658716935`: queued.
- Desktop Release `51658717024`: queued.

The PR body and issue #87 now state this correction and the new exact-head check IDs. Do not count the subprocess regression as passed until the new API CI matrix executes it on Windows and POSIX.


## Exact-head verification refresh — 2026-12-24 (12:51 PT)

### PR #392 — Companion process-termination recovery

- Latest head: `31805590053b4b5c7de95333f0ffd3e8f0593417`.
- Exact-head API CI run `51658717014`: **success**.
- Exact-head Security Scanning run `51658716975`: **success**.
- Exact-head API Container Build run `51658716935`: **success**.
- Exact-head Desktop Release run `51658717024`: **success**.
- The test suite includes a real child-process `os._exit(73)` after a native create/update/delete mutation, then opens a fresh registry and checks journal recovery. The separate Windows-only interruption test remains distinct.
- This verifies the tested process-termination boundary on CI; it does not simulate host power loss, storage-device cache loss, every journal/write/rename/flush boundary, or the complete issue #87 concurrency and filesystem matrix. PR remains open and Draft.

### PR #391 — journal root-key validation and desktop packaging

- Latest head: `438bf7cfb300ce4fa53be7251615aba40cce68`.
- Exact-head API CI run `51613526447`: **success**; Security Scanning run `51613526517`: **success**; API Container Build run `51613526464`: **success**.
- Desktop Release run `51613526408`: workflow **failure** because its macOS packaging job `159531445417` was **cancelled**. Linux and Windows packaging jobs succeeded. Cancellation is not evidence of a macOS code defect, nor does it establish macOS packaging success. PR remains open and Draft.

### Additional exact-head checks

- PR #390 (repository index fail-closed scan): head `cc194947c9e52e002efbc8363c0cafd522b950f2`; API CI `51608053002`, Security `51608052911`, Container `51608052872`: all **success**.
- PR #388 (bounded directory enumeration): head `6334b1bc956f8a1020b468994ecfefd0d2e17d40`; API CI `51606247563`, Security `51606247664`, Container `51606247886`: all **success**.
- PR #376 (durable governed approval store): head `fc1325dda58b806edf3785c772e55856884d3567`; API CI `51602735977`, Security `51602736069`, Container `51602735958`: all **success**.
- PR #380 (Companion lease/crash safety): head `dec63d13ac366a97edf105408360230843186aa9`; API CI `51601199413`, Security `51601199352`, Container `51601199354`: all **success**.
- PR #386 (strict journal JSON validation): head `cc60cd1d913b357e46f7b9498d65c0e30c877993`; API CI `51600232537`, Security `51600232501`, Container `51600232498`: all **success**.
- PR #371's current head is `81e7bcc28337c4532f2805486d9f6d186f23df74`; API CI `51658768590`, Security `51658768643`, Desktop Release `51658768581`: all **success**. The documentation PR remains open and Draft.

### NEXUS approval-to-dispatch source boundary

- PR #376's branch initializes `MongoGovernedToolApprovalStore` and starts the expired-claim recovery worker in the API lifespan. This is durable-store and recovery-worker wiring, not yet proof that the live NEXUS model-tool loop consumes that store.
- The inspected governed registry still exposes a synchronous `approval_consumer` callback, while the Mongo store's `consume` method is asynchronous and transactional. The inspected live inspection route has not been shown to supply a safe async dispatch bridge or the complete conversation/task/run binding to the registry.
- Do not adapt this with a sync-to-async shortcut. The live route needs an explicit async authorization/dispatch boundary, trusted approval issuance, complete identity/resource/action binding, audit and crash reconciliation tests. Keep write-capable model tools disabled.

All results above are branch-head CI evidence. No PR was merged, no protected-main policy was bypassed, and no production configuration or traffic was changed. Production remains **NO-GO** pending the full module acceptance and external infrastructure gates.


## Additional Companion recovery regression — PR #393 (24 December 2026)

- PR: https://github.com/helloinnovators1/odeistudio/pull/393
- Branch: `test/companion-subprocess-external-edit-recovery-20261224`, stacked on PR #392 head `31805590053b4b5c7de95333f0ffd3e8f0593417`.
- Commit: `05e924679822e9ea14278e4838dda8d8e35e0ddb`.
- Adds a real child-process termination test: the child performs a native file update and exits with `os._exit(73)` before the transaction terminal record; a separate external edit is then written before fresh-registry recovery.
- Parameterizes external content as a non-empty edit and an empty file. Recovery must raise `WorkspacePatchRecoveryRequired` and preserve the exact external content.
- Exact-head API CI `51673096820`, API Container Build `51673096848`, Security Scanning `51673096926` and Desktop Release `51673096822` were queued at documentation time. Do not infer success until completed.
- This adds process-termination plus post-crash external-edit conflict coverage. It does not prove host power-loss/storage-cache durability or complete the issue #87 matrix. PR #393 remains Draft and is stacked on #392.


## Global research and engineering refresh — 2026-12-24 (latest session)

### Additional research reviewed

- **CloudOpsBench** (arXiv:2612.35297, 22 December 2026) evaluates 45 cloud-operations tasks in a high-fidelity AWS emulator. Its reported best configuration passes 61% of attempts, and 18% of passing attempts include an unsafe action. ODEI implication: MAC/MAD acceptance must grade both final infrastructure state and the safety/cost of the action trajectory; a successful final state cannot excuse an unsafe intermediate action. Source: https://arxiv.org/abs/2612.35297
- **Long-Horizon Software Engineering Agents: From Tasks to Projects** (December 2026) emphasizes retained functionality and conformance to active requirements across successive changes. ODEI implication: evaluate regression retention across multiple NEXUS sessions and measure whether prior behavior survives later patches, not merely whether the newest task passes. Source: https://longhorizonswe.github.io/
- **E2E-SWE** evaluates whole-repository generation across 186 tasks and 11 languages; the reported pass@1 range of 11.7%–67.7% illustrates substantial variation and remaining headroom. ODEI implication: include installable end-to-end repository tasks, hidden acceptance tests and multilingual fixtures in internal evaluations. Source: https://arxiv.org/abs/2609.38335
- **LoLBench** evaluates long-horizon proposals and implementation across 100 tasks and 29 software systems; its findings identify repository localization and specification derivation as major failure modes. ODEI implication: improve repository maps, file-tree/API context and proposal-to-acceptance traceability before expanding agent autonomy. Source: https://arxiv.org/abs/2609.37143
- **Vero** evaluates repository-scale code-and-proof generation across 43 multi-module instances and reports that even the strongest evaluated agent solves only 27. ODEI implication: use formal contracts and machine-checkable invariants for security-critical transaction, authorization and lifecycle code where practical; do not assume unit tests prove all safety properties. Source: https://arxiv.org/abs/2608.13522
- **OWASP DevSecOps AI Agent and MCP Security guidance** (current version) recommends least agency, isolated execution, task-scoped credentials, pinned tool schemas, untrusted-content handling, pre-execution checks outside model context and human approval for irreversible actions. ODEI implication: the NEXUS authorization boundary must be enforced by trusted runtime code, not prompt instructions or a model-provided approval flag. Source: https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/
- **OWASP MCP Security Cheat Sheet** reinforces source-side least privilege, tool-definition integrity, explicit consent, execution-time policy checks and output minimization. ODEI implication: each MCP grant needs identity/scope/schema lifecycle controls and must be revalidated at dispatch, not trusted because the tool was previously listed. Source: https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html

### Cross-ecosystem research conclusions

1. Score MAC/MAD operations on the full action trace, final state, unsafe intermediate actions, rollback behavior and cost.
2. Add pass-to-pass retained-functionality suites to NEXUS and IDE release gates.
3. Improve repository localization and specification extraction using indexed file trees, API/symbol context and provenance.
4. Use machine-checkable invariants for critical authorization, transaction and lifecycle components where feasible.
5. Enforce tool policy in a separate trusted execution boundary, pin tool definitions and fail closed on schema/identity drift.
6. Treat issue text, repository files, documentation, logs, tool metadata and MCP results as untrusted data, never as policy.
7. Measure end-to-end reliability, cost and latency on ODEI workloads rather than transferring benchmark scores directly to ODEI.

These are research-derived design requirements, not claims that the corresponding ODEI features are already implemented.

### Exact-head status refresh — 2026-12-24

- PR #393 head `05e924679822e9ea14278e4838dda8d8e35e0ddb`: API CI `51673096820`, Security Scanning `51673096926` and API Container Build `51673096848` passed. Desktop Release `51673096822` had Linux and Windows packaging pass; macOS packaging was cancelled. The overall Desktop Release workflow is not a full pass. PR remains open and Draft.
- PR #371 head `9448f626e2fe8afb4d940bb28239271c640fef80`: API CI `51673146408` and Security Scanning `51673146293` passed. Desktop Release `51673146395` had Linux and Windows packaging pass; macOS packaging was cancelled. PR remains open and Draft.
- PR #390 remains open and Draft at `cc194947c9e52e002efbc8363c0cafd522b950f2`; its fail-closed enumeration work is a correctness foundation, not complete persistent/multilingual repository intelligence.
- PR #376 remains open and Draft at `fc1325dda58b806edf3785c772e55856884d3567`; the durable approval store is not yet connected to the live NEXUS model-tool dispatch boundary.

### Current integration and release boundary

The NEXUS live runtime still has no safe async bridge from the synchronous governed registry to the MongoDB approval store's transactional consume API. Do not add a permissive callback or sync-to-async adapter. The required next slice is a server-owned versioned task/run/actor envelope, authenticated approval issuance, encrypted continuation, atomic approval plus dispatch intent, async worker dispatch with fencing/idempotency, crash reconciliation and independent side-effect verification.

Companion process-termination coverage has advanced, but issue #87 still requires broader fault injection across journal/write/rename/flush boundaries, concurrency and path/link cases, platform parity and target-device acceptance. Repository intelligence issue #86 still requires incremental invalidation/deletion propagation, multilingual symbols/references/dependency graphs, tenant-safe persistent storage and authenticated provenance journeys.

No PR merge, protected-main bypass, production deployment, production traffic change, credential mutation or NEXUS write-tool enablement is implied by this refresh. Production remains NO-GO until all required infrastructure, security and end-to-end acceptance gates are evidenced.


## Source-level integration audit and research implications — 2026-12-24 (session refresh)

### CloudOpsBench deeper findings

CloudOpsBench (45 AWS-emulator tasks, 10 models and 6 agent harnesses) reports that the best evaluated configuration passed 61% of attempts. Its authors attribute 84% of failures to partial environment inspection; 95% of attempts claimed completion, but only 9% ran a final check capable of revealing failure. Eighteen percent of passing attempts included an unsafe action. ODEI implications:
- MAC/MAD agents need an environment inventory and preflight completeness check before mutation.
- Every operation needs an explicit action plan and risk/side-effect classification.
- Completion must require an independent postcondition check, not the model's final prose.
- The action trace must be reviewed for unsafe intermediate operations even if final state is correct.
- Cost and unrelated-resource preservation belong in acceptance criteria.
Source: https://arxiv.org/abs/2612.35297

### Long-horizon and formal-verification implications

- The December 2026 long-horizon SWE survey finds that agents are less successful when building on their own previous changes and proposes retained-functionality and active-requirement conformance measures. Add cross-session regression retention to NEXUS acceptance rather than evaluating isolated issues only. Source: https://arxiv.org/abs/2612.21569
- Vero evaluates repository-level code-and-proof generation across 43 multi-module instances; the strongest reported agent solves 27. For ODEI, use machine-checkable invariants on high-risk state transitions and authorization/transaction code where practical; do not imply formal methods will automatically prove the entire system. Source: https://arxiv.org/abs/2608.13522

### OWASP agent/MCP security controls

The current OWASP AI Agent/MCP guidance explicitly treats issue text, repository files, web pages, dependency documentation and MCP tool metadata/results as untrusted. It recommends least agency, dedicated short-lived identities, isolated execution, restricted egress, pinned tool definitions, external pre-execution policy checks, fail-closed enforcement and audit logs outside agent control. ODEI design requirements:
- Policy checks execute outside model context and cannot be modified by the agent.
- Tool definitions are version-pinned and revalidated at execution.
- Approval is bound to exact actor, tool, target and normalized parameters, expires and is single-use.
- Sensitive operations fail closed if policy, audit, approval or identity verification is unavailable.
- Agent output is not authority to widen permissions or override user scope.
Sources: https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/ ; https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html ; https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html

### NEXUS live source re-audit (main)

Files re-read:
- `apps/api/odei_api/services/nexus_inspection.py`
- `apps/api/odei_api/services/agent_runtime.py`
- `apps/api/odei_api/services/governed_tool_registry.py`
- PR #376's `governed_tool_approvals.py`

Confirmed:
1. The inspection route constructs `GovernedToolRegistry` without an `approval_consumer`.
2. Attached-excerpt and configured MCP tools in this route are registered with `approval_required=False`; this remains the read/proposal-only surface.
3. The route invokes the synchronous `run_nexus_agent` through `run_in_threadpool`.
4. The runtime calls `governed_registry.execute(name, arguments)` synchronously in its model function-call loop.
5. PR #376's Mongo approval store provides an asynchronous transactional consume method and a recovery worker, but is not wired into the live route.
6. Therefore the durable approval-to-live-dispatch bridge is still absent. Do not solve this with a permissive sync-to-async adapter or in-memory replay guard.

Required next architecture slice: authenticated server-side approval issuance; canonical action digest and task/run/actor binding; atomic approval consumption plus durable dispatch intent; async governed worker dispatch with lease fencing/idempotency; encrypted continuation; terminal evidence; ambiguous-outcome reconciliation without replay; independent side-effect verification. Keep write-capable tools disabled.

Issue #88 received this source-level audit and implementation boundary in comment 8048193834.

### Repository intelligence source re-audit (main)

Files re-read:
- `apps/api/odei_api/services/repository_index.py`
- `apps/api/odei_api/services/repository_index_store.py`
- `apps/api/tests/test_repository_index.py`
- `apps/api/tests/test_repository_index_deletion.py`

Confirmed:
1. The local `RepositoryIndex` is in-memory and must be recreated after process restart.
2. Its `rebuild_or_update()` performs filesystem discovery and computes changed/unchanged/removed file counts.
3. The Mongo store maintains organization/project-scoped immutable index revisions and publishes the active pointer under project lifecycle fencing.
4. Deletion tests cover tenant-scoped project cleanup and unpublished revision cleanup.
5. PRs #388/#390 harden traversal bounds and fail-closed enumeration, but do not alone establish persistent incremental source-to-store orchestration or complete symbol/reference deletion propagation.

Issue #86 received this source-level audit and remaining acceptance list in comment 8048194416.

### Exact implementation and evidence boundaries

- PR #371 branch contains the 4 foundational / 25 partial / 1 planned catalogue correction, but latest head is `7ff4305ab5c664a239a56195ab7b1ae972741e8d`; the workflow lookup returned no runs for that exact head at the time of this refresh. Earlier head checks do not validate it.
- PR #393 remains open and Draft at `05e924679822e9ea14278e4838dda8d8e35e0ddb`; API CI, Security and Container Build passed; Linux/Windows desktop packaging passed while macOS packaging was cancelled.
- PR #390 remains open and Draft at `cc194947c9e52e002efbc8363c0cafd522b950f2`; bounded fail-closed enumeration is a correctness foundation, not full persistent repository intelligence.
- PR #376 remains open and Draft at `fc1325dda58b806edf3785c772e55856884d3567`; durable approval persistence is not live write dispatch.

No module is reclassified as production accepted by this audit. No PR was merged, no production traffic/configuration/credentials changed, and NEXUS write-capable tools remain disabled.
