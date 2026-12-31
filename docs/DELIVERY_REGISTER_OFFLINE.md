# ODEI Studio delivery register and offline handoff

**Snapshot date:** 2026-12-02  
**Canonical repository:** [helloinnovators1/odeistudio](https://github.com/helloinnovators1/odeistudio)  
**Active delivery branch:** `feat/standalone-desktop-downloads`  
**Tracking pull request:** [#159 — Bundle ODEI Studio for offline desktop distribution](https://github.com/helloinnovators1/odeistudio/pull/159)  
**Release posture:** draft PR; no merge, deployment, or public release.

**Historical snapshot warning (2026-12-31):** this register records the 2026-12-02 PR #159 state. Its macOS-queued result and branch evidence are stale. Separate predecessor PR #634 produced the recorded Windows/Linux/macOS Desktop Release pass (run `52879741022`). PR #641 is the later hosted-companion/responsive web branch; its exact head `b947b035bfd60c00a8056f10f45673497a41bb43` passed API CI and Security Scanning plus web E2E, but that is not a Desktop Release result for #641. No public signed desktop release or target-device acceptance is established. See the 2026-12-31 ecosystem audit for current PR evidence.

This register distinguishes code present in the repository from CI evidence, device acceptance, and work that is not yet implemented. A checked-in specification or a passing unit test is not proof of end-to-end production capability.

## 1. Deliverables present in the repository

| Deliverable | Repository location | Evidence / status |
|---|---|---|
| Electron desktop host | `apps/desktop/` | Implemented foundation; packaged renderer is loaded from local app resources |
| Packaged web renderer | `apps/web/`, desktop build workflow | Build step and package-content verification are configured |
| Desktop IPC trust boundary | `apps/desktop/security.cjs`, `preload.cjs`, tests | Regression tests cover trusted frame/resource paths and Git path handling |
| Windows installer definition | `apps/desktop/package.json`, workflow | NSIS x64 target configured |
| macOS installer definition | same | DMG x64 and arm64 targets configured |
| Linux installer definition | same | AppImage x64 target configured |
| Cross-platform checksums | `.github/workflows/desktop-release.yml` | Node crypto checksum generation and artifact upload configured |
| In-app Downloads centre | web application Downloads dialog | Reads official public GitHub Releases metadata; no published installers yet |
| Tar v8 / node-gyp compatibility | `apps/desktop/scripts/patch-node-gyp.cjs` | Guarded, idempotent patch with regression test |
| Tenant-scoped project index deletion | API repository index store and tests | Active owner deletion and explicit tombstone-cleanup paths are covered |
| Project lifecycle write fence | `apps/api/odei_api/services/project_lifecycle.py` | Transactional fence/tombstone primitives and MongoDB integration test (requires configured replica set) |
| Engineering/product documentation | `docs/` | Canonical index plus product, API, security, operations, roadmap and upstream source documentation |

## 2. Latest GitHub Actions evidence

Last fully verified code head: `ac80c7c7fdbdaacdb121d632b1c1ea126005dc77`

| Workflow | Latest result | Interpretation |
|---|---|---|
| API CI | Passed | The commit's API CI workflow completed successfully |
| API Container Build | Passed | The commit's API container workflow completed successfully |
| Security Scanning | Passed | The commit's security workflow completed successfully |
| Desktop Release — Windows | Passed | Windows x64 package job completed, including native PTY rebuild, packaged renderer verification and artifact upload |
| Desktop Release — Linux | Passed | Linux x64 package job completed, including native PTY rebuild, packaged renderer verification and artifact upload |
| Desktop Release — macOS | Queued / unverified | The latest recorded attempt had not completed macOS packaging; do not claim a complete cross-platform green matrix |
| Draft release publication | Skipped | Correctly skipped for a pull-request event; no public release was created |

The Windows/Linux results are CI artifacts, not proof of installation or operation on end-user devices. The macOS job remains unverified. Inspect the latest Actions run before relying on this snapshot for later commits.

## 3. Lifecycle and execution priorities — implementation status

### P0 — Project lifecycle safety (#86)

**Additional writer-audit correction (current branch; CI pending):** the standalone execution worker was constructing `MongoExecutionRunStore` without its `projects` collection, leaving its optional fence disabled. The store now requires the project lifecycle collection, rejects an explicit `None`, and the worker supplies `database["projects"]`. `MongoTaskStore` has the same fail-closed constructor contract; its unit-test fixture now supplies a project collection that exercises the lifecycle sequence increment. Production app wiring already supplied this collection. These changes close two configuration-dependent bypasses; they do not complete the inventory of every project-scoped writer.

**Present**
- Tenant/project-scoped repository indexing and explicit index deletion behavior.
- Transactional project write fence and active-to-deleting tombstone primitive.
- Additional regression coverage for tenant/project-scoped drain writes, active-only tombstone transition, UTC tombstone timestamp and rejection of repeated/missing-project deletion transitions (commit `3dcbf0db`).
- Existing service-level fence integration in several project-scoped stores and workers.

**Still required**
- Exercise the new tombstone tests in the current CI run and add concurrent transaction race/fault-injection coverage against a real replica set.
- Complete inventory of every project-scoped writer, scheduled task, queue consumer and worker entry point, with tests proving each is fenced.
- Exhaustive inventory and enforcement of the new cross-process companion lease across every local filesystem mutation entry point; current coverage is selected-workspace patch application and pending-journal recovery.
- Owner-authorized deletion request with audit event, idempotency key and durable deletion job record.
- Resumable deletion coordinator/worker with explicit state transitions, retries, lease recovery and operator visibility.
- Drain/coordination for active execution runs, parallel jobs, child processes and merge-back operations before destructive cleanup.
- Coordinated and idempotent cleanup of project memberships, repository indexes, snapshots, GridFS blobs, conversations, tasks, runs, events, artifacts and derived search data.
- Fault-injection tests for crashes between every cleanup phase, restart recovery, duplicate worker delivery and partial GridFS deletion.
- Retrieval-quality evaluation with repeatable tenant-isolation and relevance evidence.

**Safety rule:** Do not add or enable a project deletion API until the complete write barrier, worker drain, cleanup and recovery gates are implemented and tested. The tombstone helper alone is not a deletion system.

### P1 — Durable execution and recovery (#87)

- Durable patch journal and before-image recovery foundations exist.
- Complete crash/restart acceptance on the target Windows 10 build 18362 device remains open.
- Verify journal replay, rollback, partial writes, filesystem permissions, disk-full behavior and process termination at each transaction boundary.

### P2 — Governed tool execution (#88)

- Approval-controlled execution foundations exist.
- Complete apply/test/diagnostics/repair loop, tool policy registry, provenance, least privilege and end-to-end approval audit remain open.

### P3 — Parallel jobs and worktrees (#89)

- Parallel job/worktree foundations exist.
- Complete worker provenance, cancellation, conflict handling, human-approved merge-back and crash recovery acceptance remain open.

### P4 — Browser, MCP and event automation (#90)

- Partial governed integration exists.
- Complete OAuth isolation, replay protection, quotas, per-tenant authorization, secret handling, recovery and audit acceptance remain open.

### Cross-cutting acceptance

- Authenticated browser journeys, accessibility and visual regression.
- ODID production issuer/client configuration and packaged desktop callback/API-origin verification.
- MAC-governed environment/provider integrations and MAD operational controls.
- Branch protection and independent review.
- Production MongoDB replica-set, secret rotation, backup/restore, monitoring and incident-response drills.
- Real target-device installation, upgrade, rollback and uninstall tests.


### Repository-index orphan cleanup fencing

- A further writer audit found that the failed-refresh orphan cleanup path deleted revision documents outside the project lifecycle transaction.
- It now checks the exact tenant/project fence and active-revision pointer, then removes only that orphan revision's files/symbols/references/imports/chunks in the same transaction.
- A missing/closed project is left to lifecycle reconciliation rather than allowing an unfenced cleanup writer.
- Added tests for tenant-scoped orphan cleanup, active-revision protection, and closed-project fail-closed behavior.

### Companion cross-process write lease

- Added a per-selected-workspace SQLite lease database under the private per-user companion state directory.
- Workspace patch application and pending-journal recovery hold a SQLite write transaction for the complete filesystem operation. Separate companion processes therefore cannot apply conflicting patches to the same native workspace concurrently.
- SQLite releases the lock when a process exits or crashes; the existing write-ahead journal remains the recovery authority and hash-guarded rollback still refuses to overwrite external edits.
- Lease files are keyed by the opaque native workspace identity hash, isolated per workspace, created with private POSIX directory/file permissions, and reject symlink lock databases.
- Added tests for same-root exclusion, independent-root concurrency, process-termination lock release, invalid identities, private state permissions, and registry-to-filesystem integration.
- This closes the cross-process patch-writer serialization gap for the current companion patch entry points. It does not yet implement the cloud project lifecycle deletion coordinator or prove every possible local filesystem writer uses this companion.

### Execution artifact retention hardening

- Artifact retention now fences each candidate against the exact organization/project lifecycle document in the same MongoDB transaction used to mark the artifact as deleting.
- Active execution runs are checked with organization, project and run identifiers before cleanup proceeds.
- GridFS stdout/stderr blobs are removed only after the metadata tombstone commits; a subsequent retention pass retries rows left in deleting state and treats already-missing blobs as completed cleanup.
- Added focused regression coverage for tenant/project fencing, resumable deletion and active-run protection. CI must pass before this increment is considered verified.
- Snapshot retention now also resumes GridFS cleanup for records already marked deleting, even when their normal expiry date is still in the future; this covers a crash after a user-requested snapshot deletion commits its tombstone.
- This is retention hardening, not the complete project-deletion coordinator. Owner-authorized deletion, exhaustive companion-writer lease coverage, full worker drain and whole-project cleanup/recovery remain outstanding.

## 4. Offline distribution and repository handoff

The Git repository is the canonical, version-controlled source of truth. The Electron package is designed to include the web renderer under its local resources directory, so the UI does not need to download the hosted web page at launch.

A local clone can be made available for offline engineering with:

```bash
git clone https://github.com/helloinnovators1/odeistudio.git
cd odeistudio
git switch feat/standalone-desktop-downloads
```

After cloning, fetch dependencies while online once, then use the checked-in lockfiles and local caches for repeatable offline work where the platform's dependencies are already cached. Native Electron modules and platform-specific installers must be built on supported platform runners or equivalent platform environments; a Windows build cannot produce a properly tested macOS package.

**Important offline boundary:** bundling the renderer makes the desktop UI locally available; it does not provide offline AI inference, provider API access, ODID authentication, MongoDB, cloud workers, or connected GitHub operations. Those services require their respective configured local or remote runtimes.

The in-app Downloads centre reads **published** public GitHub Releases. Draft PR artifacts are not public downloads. Until a reviewed release is published, there are no public installer links. CI artifacts are temporary and have retention limits; they are not a permanent distribution channel.

No installer has been attached to this register and no user-device filesystem has been modified by this GitHub work. To keep a local/offline copy, clone the repository and retain the resulting working tree and Git object database on the user's device or an organization-controlled backup.

## 5. Documentation inventory and maintenance rules

The canonical entry point is [`docs/INDEX.md`](INDEX.md). It links to the ecosystem handbook, architecture, implementation status, module catalog, audit reports, roadmap, production readiness, security, identity, NEXUS, IDE, MAC/MAD, API/event contracts, execution, integrations, operations, testing, desktop ingestion, upstream alignment and preserved upstream source-document mirror.

For every behavior or API change:
1. Update the relevant feature/API/operations documentation in the same change.
2. Update the implementation status and acceptance checklist; distinguish implemented, CI-verified, device-verified and production-ready.
3. Update `docs/INDEX.md` when adding or renaming a canonical document.
4. Never put credentials, tokens, private keys, connection strings or customer data in the repository.
5. Do not mark a feature complete based solely on a mock, design, route declaration or unit test.
6. Record the commit SHA and CI run evidence for each verified delivery batch.

## 6. Release and handoff gates

- [ ] Complete macOS packaging CI successfully.
- [ ] Complete all three platform installer acceptance journeys.
- [ ] Verify Windows 10 build 18362 target-device compatibility.
- [ ] Verify signing/notarization with real credentials and OS-level trust checks.
- [ ] Verify checksums after downloading artifacts from the intended distribution channel.
- [ ] Verify packaged ODID sign-in, API origin/CORS and authenticated NEXUS behavior.
- [ ] Complete lifecycle deletion barrier, drain, cleanup and restart-recovery gates before enabling deletion.
- [ ] Complete production security, backup/restore, monitoring and incident-response gates.
- [ ] Review the draft PR and its checks before merge.
- [ ] Publish a release only after explicit maintainer approval.

**Current decision: NOT READY for production release.** Continue implementation and verification on the feature branch; preserve the draft PR and do not merge, deploy or publish as part of routine autonomous implementation.


## Continuation addendum — 2026-12-02

- Added [CONTINUATION_STATUS_2026-12-02.md](CONTINUATION_STATUS_2026-12-02.md) and indexed it in [INDEX.md](INDEX.md).
- Exact-head CI snapshot previously inspected at `209b449002dc9a2db3e57964490f9318d805cdd8`: API CI, API Container Build and Security Scanning passed; Desktop Release was queued.
- Documentation-only PR head after the continuation report: `5a47823adc07aa767d2c2e6d2532d07095deaf90`. The Actions query returned no runs for that SHA at the time of reporting; do not treat prior-head checks as exact-head verification.
- PR #159 remains draft/open/unmerged. No deployment or public release was performed. The latest PR metadata briefly reported mergeable=false; no merge was attempted.
- Priorities #86–#90 remain partial; #63, #64 and #84 remain open. Project deletion must remain disabled until the complete #86 barrier, writer/worker inventory, drain, cleanup and restart-recovery gates pass.
- AI contribution settings remain specification-only: chat ON, coding-session ON, snippets ON with explicit per-snippet selection and confirmation. Runtime consent and collection/export enforcement are not verified.


### Exact-head refresh — 2026-12-02 16:00 UTC

Current PR head at this refresh: `65adda8ae1c902c161d02249ded1fed0efe75efd` (84 commits, 35 changed files). GitHub Actions for this exact head: API CI **pending**, API Container Build **in progress**, Security Scanning **pending**, Desktop Release **queued**. No exact-head check is currently confirmed passed. The continuation status document was refreshed to match. Keep all artifacts and release claims pending until the exact-head jobs complete.


### Follow-up writer audit — critical artifact creation fence mismatch

- Audit document: [PROJECT_LIFECYCLE_WRITER_AUDIT_2026-12-02.md](PROJECT_LIFECYCLE_WRITER_AUDIT_2026-12-02.md).
- Found `MongoExecutionArtifactStore.put` passes `allow_deleting=True` to the lifecycle fence. Artifact creation must be active-only; allowing writes during project deletion can repopulate data after the deletion barrier.
- Required fix: use the default active-only fence for `put`; retain deleting-state allowance only for resumable cleanup; add active-project success and deleting-project rejection tests, including GridFS blob cleanup on transaction failure.
- **Not fixed or tested yet.** The project build-first/offline rule is preserved: no source correction is committed until the local/offline checkout can run the focused and full API tests.
- Whole-project deletion remains disabled. This finding is a new #86 blocker, not a completed remediation.


## Current-head refresh — 2026-12-02 (PR #159)

- Latest inspected branch head: `4dd7f1dfbe438156db8cf10abc6ecea0c975d4e4` (92 commits, 36 changed files).
- PR #159 remains open, draft and unmerged. GitHub currently reports `mergeable=false`; no merge was attempted.
- GitHub Actions returned no pull-request workflow runs for this exact head. Exact-head CI is unverified; older successful workflow results must not be carried forward as current-head evidence.
- Historical artifact-store finding: `MongoExecutionArtifactStore.put` still permits deleting-state writes. The correct remediation is **not** a blanket active-only fence because a pre-existing, live-leased execution run must be able to persist its final output while deletion drains. The current confirmed gap is missing run/tenant/project/task/collecting-state/live-worker-lease binding inside the artifact metadata transaction. See the corrected contract and regression matrix in [EXECUTION_ARTIFACT_LEASE_BINDING_REMEDIATION_2026-12-02.md](EXECUTION_ARTIFACT_LEASE_BINDING_REMEDIATION_2026-12-02.md) and the 2026-12-31 reassessment in [PROJECT_LIFECYCLE_WRITER_AUDIT_2026-12-02.md](PROJECT_LIFECYCLE_WRITER_AUDIT_2026-12-02.md). Project deletion remains disabled.
- The detailed evidence and safe implementation batch are recorded in [PROJECT_LIFECYCLE_WRITER_AUDIT_2026-12-02.md](PROJECT_LIFECYCLE_WRITER_AUDIT_2026-12-02.md).
- No source-code correction has been committed or claimed tested. The build-first/offline constraint is still binding.
- No local/offline clone or downloadable installer bundle was created in this session. A direct GitHub network clone attempt failed because the runtime could not resolve `github.com`; GitHub connector access does not itself create a local offline checkout.
- Project deletion remains disabled; PR remains unmerged; no deployment or public release was performed.


## Holistic continuation — writer/drain and journal audit

- Latest inspected PR #159 head after this documentation batch: `2b84c2306017157ad4619217b3c23398d03451ea` (96 commits, 36 changed files).
- PR remains open/draft/unmerged; GitHub reports `mergeable=false`.
- Exact-head pull-request Actions query returned no workflow runs; combined commit status returned no status checks. CI is unverified, not passed.
- The lifecycle audit now distinguishes new writes from legitimate existing-worker drain. Artifact persistence must be bound to a valid, unexpired worker lease and a collecting run in the same transaction; do not indiscriminately remove deleting-state fences from drain/finalization paths.
- The companion workspace registry's optional journal configuration is an additional #87 concern: production write-enabled patch grants must require the durable journal and lease.
- Snapshot direct-delete retry and scope tests remain outstanding; repository index deletion is a cleanup primitive, not a complete project deletion coordinator.
- No application source or tests were modified. No local build/test was possible from the GitHub connector session, so the source changes remain blocked by the build-first requirement.
- No offline clone, installer bundle or refreshed downloadable report was produced. GitHub is retaining the documentation commits; a complete offline working copy has not been established.
- Project deletion remains disabled. No merge, deployment or release was performed.


## Corrected artifact-creation authorization — 2026-12-02

The earlier note in this register suggesting a blanket active-only fence for `MongoExecutionArtifactStore.put` is superseded by the more precise worker-drain design in [EXECUTION_ARTIFACT_LEASE_BINDING_REMEDIATION_2026-12-02.md](EXECUTION_ARTIFACT_LEASE_BINDING_REMEDIATION_2026-12-02.md).

**Correct requirement:** artifact creation must prove, inside the same MongoDB transaction, that the exact organization/project/task/run is in `collecting`, is owned by the calling worker ID and matching unexpired lease token, and then pass the deleting-aware project fence. This allows only an already-authorized worker to finish draining while preventing arbitrary new artifact writes during deletion. The worker call site must pass its own identity and lease token. Both GridFS blobs must be compensated if authorization or metadata persistence fails.

Do not remove deleting-aware fences from legitimate run heartbeat/provenance/finalization paths. Do not allow project deletion to proceed until active worker leases have drained. This correction remains a source implementation and test task; no code fix or test pass is claimed.
