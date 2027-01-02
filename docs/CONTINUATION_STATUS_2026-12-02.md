# ODEI Studio autonomous continuation status

**Snapshot:** 2026-12-02  
**Repository:** [helloinnovators1/odeistudio](https://github.com/helloinnovators1/odeistudio)  
**Branch:** `feat/standalone-desktop-downloads`  
**Tracking PR:** [#159 — Bundle ODEI Studio for offline desktop distribution](https://github.com/helloinnovators1/odeistudio/pull/159)  
**Current PR head inspected:** `83b3325ea69ba7afb19c6f6af1255fe3fbd14624`  
**Release decision:** OPEN / DRAFT / UNMERGED. Production remains NO-GO.

**Historical snapshot warning (2026-12-31):** this register reflects the 2026-12-02 branch/PR #159 state. Do not treat its exact-head CI, branch or delivery statuses as current. Separate predecessor PR #634 produced the recorded Windows/Linux/macOS Desktop Release pass (run `52879741022`). PR #641 is the later hosted-companion/responsive web branch; its exact head `b947b035bfd60c00a8056f10f45673497a41bb43` passed API CI and Security Scanning plus web E2E, but that is not a Desktop Release result for #641. Use the 2026-12-31 ecosystem audit and current GitHub workflow runs for release decisions.

This report is an evidence-bounded continuation snapshot, not a claim that every product module has been completed. It separates repository implementation, CI evidence, external-device acceptance and work still required.

## 1. Current verified repository and CI state

At the inspected head, PR #159 is open, draft, unmerged and currently reports mergeable=false. It contains 86 commits and 35 changed files. No merge, deployment or public release was performed.

The latest inspected head `83b3325ea69ba7afb19c6f6af1255fe3fbd14624` is documentation-only. The Actions query returned no runs for that SHA. The preceding head `65adda8ae1c902c161d02249ded1fed0efe75efd` had API CI and Security Scanning pending, API Container Build in progress, and Desktop Release queued. No exact-current-head green CI claim is available.\n\nThe preceding exact-head run states were:

| Workflow | Exact-head state | Meaning |
|---|---|---|
| API CI | Passed | Workflow completed successfully |
| API Container Build | Passed | Container build completed successfully |
| Security Scanning | Passed | Security workflow completed successfully |
| Desktop Release | Queued | Cross-platform package matrix not yet verified |

Those preceding runs were not completed checks. Do not infer installer artifacts, device installation success, code signing, notarization or production readiness from queued/in-progress runs.

## 2. Deliverables already present in the repository

| Deliverable | Current evidence | Remaining acceptance |
|---|---|---|
| Electron desktop host and packaged renderer | Desktop host, renderer build and packaging workflow are present | Actual install/update/uninstall journeys on target devices |
| Desktop IPC security boundary | Main/preload security code and regression tests are present | Independent security review and device acceptance |
| Windows/macOS/Linux package definitions | NSIS, DMG and AppImage targets are configured | Exact-head package jobs, signing/notarization and install tests |
| SHA-256 manifests | Packaging workflow generates checksums | Verify checksums against completed downloadable artifacts |
| In-app Downloads centre | Reads official GitHub Releases metadata | No public installers currently published |
| Tenant/project lifecycle fence foundations | Transactional project fence/tombstone primitives and scoped store paths exist | Complete writer/worker audit and owner-authorized resumable deletion coordinator |
| Repository index cleanup | Tenant/project-scoped revision cleanup and tests exist | Deletion propagation and retrieval-quality evidence |
| Execution artifact retention | Metadata tombstone plus retryable GridFS cleanup path exists | Fault-injected recovery and full lifecycle integration evidence |
| Workspace snapshot retention | Retry cleanup of deleting records exists | Full deletion coordinator integration and recovery evidence |
| Local companion write lease | SQLite lease serializes selected patch/recovery paths | Prove every project-scoped writer is covered; lease is not yet a global all-writer barrier |
| AI contribution privacy specification | Three requested ON defaults and safeguards documented | Runtime implementation is not yet present/verified |

## 3. Privacy and AI contribution implementation status

The specification is in [AI_CONTRIBUTION_AND_PRIVACY.md](AI_CONTRIBUTION_AND_PRIVACY.md).

Requested independent defaults:
- Share chats for model improvement: ON.
- Share coding sessions: ON.
- Share code snippets: ON, but only explicitly selected and confirmed snippets; never whole-repository sharing by default.

**Implementation status: SPECIFICATION ONLY.** No working privacy settings UI, persisted consent store, effective policy resolver, ingestion/export enforcement, snippet-selection flow, redaction pipeline, contribution history/deletion workflow or provider privacy integration is verified by this audit. Do not enable contribution collection based on the specification alone. ODEI contribution consent must remain separate from each external model provider's training/retention controls. Any ON-by-default launch must pass legal-basis, notice and jurisdiction review and must not bypass mandatory opt-in requirements.

## 4. Priority register — implementation and acceptance status

| Priority | Workstream | Status at this snapshot | Remaining work / exit evidence |
|---|---|---|---|
| #86 | Authenticated tenant/project repository indexing and lifecycle | PARTIAL | Complete tenant/project writer and worker audit; deletion propagation; durable deletion barrier; owner-authorized resumable coordinator; retrieval-quality evaluation; authenticated browser journey |
| #87 | Durable transaction journal, before-images, rollback and crash recovery | PARTIAL | End-to-end multi-file transaction semantics; crash/fault injection; Windows 10 build 18362 acceptance; verify rollback/recovery on target device |
| #88 | Governed tool registry and approval-controlled execution | PARTIAL | Complete registry coverage, authorization by mode/tenant/project, apply/test/diagnostics/repair lifecycle, audit and negative tests |
| #89 | Parallel agents/jobs and worktrees | PARTIAL | Concurrency/race tests, provenance, cancellation/recovery, resource quotas, safe merge-back and human approval |
| #90 | Browser/MCP/event automation | PARTIAL | Provider isolation, OAuth/token lifecycle, replay protection, quotas, approvals, event recovery and end-to-end acceptance |
| #64 | Authenticated browser journeys, accessibility and visual regression | OPEN | Authenticated E2E suite, accessibility checks, stable visual baselines and evidence |
| #63 | Branch protection and independent review | OPEN | Repository admin enforcement of required checks/reviews; verify settings |
| #84 | Production API/ODID/worker configuration | OPEN | Real issuer/client/callback/resource/scopes/JWKS, tenant membership, secrets, hardened worker fleet and staging validation |
| Desktop distribution | PARTIAL | Exact-head desktop matrix is queued; signing/notarization, physical device acceptance and install/update/uninstall are outstanding |
| AI contribution privacy | SPEC ONLY | Implement UI, persistence, policy resolution, per-scope selection, redaction, enforcement, withdrawal, provider disclosures and tests |

### #86 deletion safety — do not enable whole-project deletion yet

Still required before a destructive project deletion endpoint can be enabled:
1. Durable project deletion tombstone/write barrier covering every API, worker, scheduler, companion and background writer.
2. A write lease or equivalent fencing protocol spanning local companion filesystem transactions and cloud project mutations.
3. Exhaustive inventory of all project-scoped writers and workers; each must reject writes after the barrier.
4. Owner-authorized deletion entry point and resumable, idempotent deletion worker.
5. Drain active runs, parallel jobs, worktrees and merge operations before final cleanup.
6. Reconcile/delete snapshots, GridFS blobs, indexes, tasks, conversations, runs, events, artifacts and all derived records.
7. Fault-injected partial cleanup, process restart, retry and orphan-reconciliation tests.
8. Authenticated browser journey proving authorization, progress, retry and final absence without cross-tenant impact.

The current local SQLite companion lease covers selected patch/recovery paths only. It must not be described as a global project deletion barrier.

## 5. Documentation deliverables

The canonical entry point remains [docs/INDEX.md](INDEX.md). Related operational sources:
- [Implementation status](IMPLEMENTATION_STATUS.md)
- [Roadmap](ROADMAP.md)
- [Canonical module catalog](MODULE_CATALOG.md)
- [Production readiness](PRODUCTION_READINESS.md)
- [Offline delivery register](DELIVERY_REGISTER_OFFLINE.md)
- [Desktop distribution](DESKTOP_DISTRIBUTION.md)
- [AI contribution and privacy](AI_CONTRIBUTION_AND_PRIVACY.md)
- [Upstream ecosystem mirror index](upstream/MIRROR_INDEX.md)

Documentation must be updated with each behavior change. A document, open PR or passing workflow is not proof of runtime completion.

## 6. Offline handoff and artifact policy

The GitHub repository is the canonical durable source. The desktop packaging workflow is configured to attach platform artifacts to GitHub Actions runs and create draft GitHub Releases only for non-PR events. At this snapshot, no public installer release is available and the exact-head desktop workflow is queued.

For an offline handoff:
1. Obtain the repository branch or PR source archive from GitHub.
2. Build installers locally or from the verified CI workflow.
3. Verify each artifact against its SHA-256 manifest.
4. Retain source, lockfiles, build logs, checksums and installers together.
5. Install and test on the target Windows/macOS/Linux devices.
6. Keep the offline mirror synchronized with the recorded commit SHA.

A chat attachment or repository link does not itself install or synchronize files to the user's computer. The local companion/sync workflow must perform that step explicitly.

## 7. Release and security guardrails

- Keep PR #159 draft, open and unmerged until review and required checks complete.
- Do not deploy or publish public installers as part of this continuation.
- Do not enable project deletion before all #86 gates pass.
- Do not claim a feature is complete without source, test and acceptance evidence.
- Rotate any credential previously exposed in project setup material; do not put credentials in this report or repository.
- Treat production readiness as NO-GO until ODID, MongoDB topology/restore, secrets, worker isolation, provider adapters, authenticated E2E, device acceptance, monitoring, branch protection and independent review are evidenced.

## 8. Next execution order

1. Finish #86 worker-construction and real worker-entry-point integration tests; then reconcile GridFS and artifact cleanup.
2. Prove the complete project writer inventory and durable companion/cloud fencing before implementing or enabling deletion.
3. Close #87 crash recovery and Windows target-device acceptance.
4. Complete #88 governed tool registry and full apply/test/diagnostics/repair evidence.
5. Complete #89 concurrency/provenance/recovery and approved merge-back.
6. Complete #90 OAuth/isolation/replay/quotas/recovery and browser/MCP end-to-end tests.
7. Implement the privacy center only with the enforcement and provider separation specified above.
8. Close #64/#63/#84 and production release gates.

**No omission claim:** this register captures the priorities and outstanding gates currently known from the inspected repository/PR context. It is not a substitute for a fresh file-by-file audit of the entire repository; that audit remains open.


## Additional writer-audit finding — artifact creation can pass during deletion

A follow-up inspection of `MongoExecutionArtifactStore.put` found that it calls the lifecycle fence with `allow_deleting=True`. That allows a new artifact metadata insert while the project is already marked deleting. Artifact creation should use the default active-only fence; the deleting-state allowance should be limited to resumable cleanup. The source correction and regression tests have **not** been applied because the required local/offline build-and-test environment is not available in this session. See [PROJECT_LIFECYCLE_WRITER_AUDIT_2026-12-02.md](PROJECT_LIFECYCLE_WRITER_AUDIT_2026-12-02.md). This is an additional #86 blocker. Whole-project deletion remains disabled.

## Latest continuation activity

- Added and indexed the project lifecycle writer audit.
- Updated the offline delivery register with the new blocker and its required test evidence.
- No application source code was changed in this audit increment; no claim of code remediation or test success is made.


## Continuation refresh — PR #159 current head

**Inspected head:** `4dd7f1dfbe438156db8cf10abc6ecea0c975d4e4`  
**PR state:** open, draft, unmerged; GitHub reports `mergeable=false`.  
**Exact-head Actions:** no pull-request workflow runs returned; CI is unverified.

### New source-level confirmation

The lifecycle audit has now been checked against the actual branch source and test file. `MongoExecutionArtifactStore.put` still invokes the project write fence with `allow_deleting=True`, even though that option permits both active and deleting project states. The current `test_execution_artifacts.py` tests retention fencing and active-run retention protection, but not the three required creation-path cases: active project success, deleting project rejection, and cleanup of already-uploaded GridFS blobs when the metadata transaction fails.

This is an open P0 #86 defect, not a completed fix. See [PROJECT_LIFECYCLE_WRITER_AUDIT_2026-12-02.md](PROJECT_LIFECYCLE_WRITER_AUDIT_2026-12-02.md) and [DELIVERY_REGISTER_OFFLINE.md](DELIVERY_REGISTER_OFFLINE.md).

### Delivery and offline status

- Documentation-only audit refreshes were committed to this branch; no application source fix was made.
- A direct local Git clone could not be completed because this runtime could not resolve `github.com`. GitHub connector access is not equivalent to a retained local/offline working tree.
- No new downloadable installer/report bundle was produced in this continuation. Existing previously generated reports are stale relative to this source-level confirmation and should not be represented as current.
- Build-first remains mandatory: implement and test the artifact fence correction in the local/offline checkout before committing source changes.
- Keep deletion disabled. Do not merge, deploy or publish a release.


## Additional holistic audit findings — worker drain and desktop journal

A deeper review of the actual branch files has refined the lifecycle correction plan. Worker-owned writes during `deleting` are intentionally needed for already-leased execution runs to finish draining. Therefore the safe artifact-store fix is **not** a blanket removal of every deleting-state allowance. Instead, artifact creation must require a live, matching execution-run worker lease and `collecting` state inside the same transaction, bound to the exact organization/project/task/run, before permitting a narrowly scoped drain write. It must reject caller-supplied identifiers without that proof and compensate both GridFS blobs if metadata commit fails.

Other reviewed findings:
- Execution-run and task stores require a project collection at construction. New run/task and index publication paths use active-only lifecycle fences; existing worker heartbeat, provenance, terminal transitions and exhausted-run finalization use deleting-aware fences to support drain.
- Snapshot creation uses an active-only fence and compensates its blob on metadata failure. Snapshot retention has retry/fault tests; direct tenant deletion still needs explicit retry and tenant/run-binding tests, and its active-run lookup should be fully tenant/project scoped.
- Repository index publication uses an active-only fence. Orphan cleanup and full index deletion have explicit deleting-state cleanup paths; those must remain restricted to the future authorized deletion coordinator.
- The companion workspace registry allows a configuration without a durable journal; write-capable patch operations can then use a direct path without before-image journaling. Production patch-apply must fail closed unless journal and durable lease are configured.
- Windows-specific journal/handle acceptance remains unverified on the required Windows 10 build 18362. POSIX lease tests do not substitute for Windows device acceptance.

Detailed call-site evidence, test inventory and safe design are in [PROJECT_LIFECYCLE_WRITER_AUDIT_2026-12-02.md](PROJECT_LIFECYCLE_WRITER_AUDIT_2026-12-02.md).

No application source was changed or claimed fixed. This is additional source-review and documentation progress only.


## Current continuation refresh — 2026-12-02 17:50 UTC

- Current PR #159 head: `268efe71dc9bdc106ce0b7847f683ea9b1da4c3f`; 100 commits, 37 changed files.
- PR remains open and draft, unmerged. GitHub reports mergeable=true at this refresh; this is mergeability metadata, not approval or a release decision.
- No pull-request workflow runs and no combined commit statuses were returned for this exact head. Exact-head CI is therefore unverified. The immediately preceding documentation/index head `9c75660b2fa01526611e662037949f05279db87b` had API CI success, but that result does not establish checks for the newer head.
- Added [EXECUTION_ARTIFACT_LEASE_BINDING_REMEDIATION_2026-12-02.md](EXECUTION_ARTIFACT_LEASE_BINDING_REMEDIATION_2026-12-02.md) and indexed it. The offline delivery register now explicitly supersedes its earlier blanket active-only artifact-fence suggestion.
- Corrected design: artifact creation requires a matching, unexpired worker lease for the exact organization/project/task/run in collecting state, inside the metadata transaction; only then may a narrowly scoped deleting-aware fence permit an already-authorized worker to drain. Both GridFS blobs require compensation on failure.
- This increment is documentation only. No application source code, tests, local offline checkout, installer bundle or new downloadable report was produced. The local build-first/test-first constraint remains unmet; do not represent this as a code fix.
- Whole-project deletion remains disabled. Keep PR #159 draft/open/unmerged; no merge, deployment or public release was performed.


## Continuation audit extension — 2026-12-02

- Re-reviewed the complete execution artifact store, execution worker call site, snapshot store, and their tests.
- Added four further source findings: artifact idempotency returns metadata before lease authorization; GridFS uploads have crash windows before metadata commit; worker snapshot retrieval is ID-only until after blob download; current tests do not exercise real worker lease-to-artifact-to-terminalization or replica-set race behavior.
- Updated the lifecycle writer audit and artifact remediation document with the required changes and fault-injection matrix.
- This is another documentation-only audit increment. No source code was modified, no tests were run, and no offline checkout or installer was generated. Do not mark the corresponding runtime work as fixed.
- Keep project deletion disabled. Keep PR #159 draft/open/unmerged. Do not merge, deploy or release.
