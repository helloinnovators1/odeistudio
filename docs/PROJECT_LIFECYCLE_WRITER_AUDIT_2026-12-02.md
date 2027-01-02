# Project lifecycle writer audit — 2026-12-02

**Repository:** `helloinnovators1/odeistudio`  
**Branch:** `feat/standalone-desktop-downloads`  
**Tracking PR:** [#159](https://github.com/helloinnovators1/odeistudio/pull/159)  
**Audit scope:** lifecycle fence helper, execution artifact persistence/retention, execution-run/task store constructor contracts, repository-index cleanup, companion filesystem lease.  
**Disposition:** audit finding recorded; code correction is NOT yet applied or tested. Destructive project deletion must remain disabled.

## 1. Critical finding — execution artifact creation admits writes during deletion

**File:** `apps/api/odei_api/services/execution_artifacts.py`  
**Method:** `MongoExecutionArtifactStore.put`  
**Finding:** the artifact-creation transaction calls `fence_project_write(..., allow_deleting=True)`. The lifecycle helper interprets this as accepting both `active` and `deleting` project states. This is appropriate for carefully scoped cleanup/reconciliation operations, but not for creating new execution artifacts.

**Impact:** if a project has entered its deleting state, an execution artifact write can still pass this fence and insert new metadata. This conflicts with the stated admission barrier and may race project cleanup. The existence of a fence call is not sufficient; its allowed lifecycle state must match the operation.

**Required correction:** remove `allow_deleting=True` from the `put` path so the default active-only fence is used. Keep the deleting-state allowance only for cleanup paths that must resume after the tombstone. Then add a regression test proving that a deleting project rejects artifact creation and that any already-uploaded GridFS blobs are removed on transaction failure. Add a positive test proving active projects can still store artifacts.

**Verification requirement:** run the focused execution-artifact tests and the full API test suite against the actual project test configuration, including MongoDB replica-set integration tests. Run the API CI and security workflows on the resulting commit. Do not describe the correction as complete until those checks pass.

## 2. Existing lifecycle fence contract

`fence_project_write` in `apps/api/odei_api/services/project_lifecycle.py` updates the exact organization/project record inside a MongoDB transaction. By default it matches only `status: active`; with `allow_deleting=True` it matches both `active` and `deleting`. `begin_project_deletion` changes `active` to `deleting` and increments the same lifecycle sequence in a transaction. This establishes a useful transactional primitive, but every call site must select the correct admission policy.

## 3. Audited call-site observations

| Path | Observed behavior | Audit status |
|---|---|---|
| Execution artifact creation (`put`) | Uses `allow_deleting=True` before metadata insert | **Critical correction required** |
| Execution artifact retention (`delete_expired`) | Uses `allow_deleting=True` before marking metadata deleting and removing GridFS blobs | Appropriate in principle for resumable cleanup; test crash/retry behavior |
| Execution run store | Constructor requires project collection and mutation paths use lifecycle fencing | Partial; inventory every method and worker call site |
| Task store | Constructor requires project collection and mutation paths use lifecycle fencing | Partial; inventory every method and worker call site |
| Repository-index orphan cleanup | Checks project fence and active revision within a transaction before removing orphan revision data | Partial; verify all index deletion and rebuild paths |
| Companion filesystem mutation | SQLite lease covers selected workspace patch and pending-journal recovery paths | Partial; audit all local file writers, restore, apply, import and background paths |

## 4. Remaining #86 writer/deletion gates

1. Enumerate every project-scoped API mutation, repository/index writer, conversation/task/run/event/artifact/snapshot writer, scheduled job, queue consumer and standalone worker.
2. For each writer, prove it performs an active-only lifecycle fence in the same transaction as its durable data mutation, or document and test a narrowly scoped cleanup exception.
3. Verify all local companion filesystem mutation paths acquire the same workspace lease and use the transaction journal.
4. Implement the owner-authorized deletion request, durable job record and resumable worker only after the writer inventory is complete.
5. Drain active execution runs, parallel jobs, child processes, worktrees and merge-back operations.
6. Reconcile snapshots, GridFS blobs, repository indexes, tasks, conversations, runs, events, artifacts and derived data idempotently.
7. Add fault injection at every deletion phase, process-restart recovery, duplicate delivery, lease expiry and cross-tenant negative tests.
8. Verify authenticated UI/API deletion journeys, audit events, retry/progress and final absence.

## 5. Verification snapshot

At the last PR inspection, #159 was open, draft, unmerged and mergeable. On inspected head `c56e48f65a8ed22a0bc16f585b09f21d2b75a8a6`, API Container Build and Security Scanning had completed successfully; API CI was pending and Desktop Release was queued. These states do not verify the newly recorded audit correction, because no code correction has been committed.

## 6. Offline-first execution constraint

The GitHub connector provides repository file reads/writes but does not provide a writable local checkout or a local build/test runner in this session. Per the project's build-first rule, this audit finding is documented now, but the source correction must not be committed until it can be built and tested in the offline/local repository environment. Keep the source change and its tests together in one implementation batch, then commit the verified batch to the active branch.

**Safety decision:** whole-project deletion remains NO-GO. The current tombstone/fence helper is not, by itself, a complete deletion coordinator or proof that every writer is fenced.


## 7. Branch-source verification refresh — PR head 7d068c01

The source files were re-read directly from `feat/standalone-desktop-downloads` after the audit was recorded:

- `project_lifecycle.py` confirms that the default fence matches only `status: active`, while `allow_deleting=True` explicitly admits both `active` and `deleting`.
- `execution_artifacts.py` still passes `allow_deleting=True` from `MongoExecutionArtifactStore.put` before inserting new artifact metadata. **The critical defect is therefore still present on the inspected branch head.**
- `apps/api/tests/test_execution_artifacts.py` currently covers retention fencing and active-run retention protection. The inspected test file does not contain the required `put` regression tests for active-project success, deleting-project rejection, or GridFS blob compensation after transaction failure.
- The retention method's deleting-state allowance is a distinct cleanup path and should not be removed indiscriminately; it must retain tests for resumable tombstone cleanup and active-run protection.
- The task-store source was also re-read. The previously documented constructor/fence claims must still be validated against the complete persistence implementation and every worker call site; a partial source excerpt is not an exhaustive writer audit.

**Current-head CI:** GitHub Actions returned zero pull-request workflow runs for inspected PR head `7d068c01da5d641c6dc5e0220a787dd0796610e9`. Current-head CI is **unverified**. Earlier successful runs on older commits are historical evidence only.

**Implementation disposition:** no application source fix or regression test has been committed in this continuation. The GitHub connector currently permits source inspection and documentation updates, but this session has no writable offline checkout or local build/test runner. The build-first requirement remains in force; do not make a source-only GitHub Contents API commit and call it tested.

**Next safe implementation batch:** in the local/offline checkout, change only the artifact `put` fence to active-only; add the three missing `put` regression cases; run focused artifact tests, all API tests, MongoDB replica-set lifecycle tests, API CI and security scans; then commit the tested source+test batch and refresh this audit with the exact commit and workflow run IDs.


## 8. Deeper writer/drain audit — actual call-site and test review

This pass reviewed the complete changed-file inventory for PR #159 and the relevant branch files: execution runs, task store, snapshot store, repository-index store, workspace handle/journal and the standalone execution worker. This is a targeted review of those paths, not yet a proof of every project writer in the entire repository.

### 8.1 Correct interpretation of deleting-state writes

The earlier recommendation to make every artifact write unconditionally active-only needs a more precise implementation contract. The execution worker deliberately performs a drain after tombstoning: an already-leased run may need to heartbeat, record provenance, collect output and transition to a terminal state. The run store explicitly permits deleting-state fences for those worker-owned drain transitions. Rejecting every such write would break safe drain and could strand a run before cleanup.

The defect in `MongoExecutionArtifactStore.put` is therefore not merely that the deleting state is accepted. It is that the method has no proof that the caller is the worker holding the lease for an already-existing run in `collecting` state. Its signature accepts caller-supplied organization/project/task/run identifiers, checks for an existing artifact, uploads two GridFS blobs, then accepts the broad `allow_deleting=True` fence and inserts metadata. The method does not read and validate the run's tenant/project/task binding, worker identity, lease token, lease expiry or collecting state inside the same transaction.

**Required safe correction:** bind artifact persistence to the existing execution-run drain contract. Pass the worker identity and lease token (or an equivalent unforgeable worker authorization object) into `put`; inside the same transaction, read the run using organization, project, task and run identifiers, require `status=collecting`, the same worker and lease token, and a non-expired lease; then apply the deleting-aware fence and insert artifact metadata atomically. New artifact creation without a live, matching run lease must fail. Preserve GridFS compensation for all transaction failures. Add tests for active-project creation, deleting-project creation by a valid draining worker, rejection of missing/mismatched/expired leases, wrong tenant/project/task, and blob cleanup after failed metadata commit. Deletion must wait for the run to become terminal before deleting its artifacts.

### 8.2 Confirmed project mutation fence coverage in reviewed stores

| Store / operation | Observed fence behavior | Current assessment |
|---|---|---|
| Execution run creation | Constructor rejects missing project collection; create uses active-only fence in the same transaction | Good primitive; continue auditing all callers |
| Execution run claim | Active-only fence before lease event and claim transaction completes | Appropriate; verify query/claim atomicity under concurrent tombstone |
| Execution run heartbeat | Requires existing worker ID, lease token, active status and unexpired lease; deleting-aware fence | Intended drain path; requires deletion coordinator to wait for terminal state |
| Worker provenance | Requires collecting status and worker lease; deleting-aware fence | Intended drain path; tests must cover tombstone races |
| Worker transitions/finalization | Requires worker lease; deleting-aware fence for collect/terminal transitions | Intended drain path; verify terminal events and task transition are atomic |
| Exhausted-run finalization | Deleting-aware fence while terminalizing expired attempts | Cleanup/drain path; verify stale worker cannot race finalization |
| Task create/transition/repair counter | Constructor requires project collection; create/repair use active-only fence; terminal transitions allow deleting | Intended drain path for terminal updates; test exact allowed transitions |
| Workspace snapshot create | Active-only fence in metadata transaction; GridFS blob compensation on failure | Good pattern; validate upload failure and tenant-bound metadata |
| Workspace snapshot retention | Deleting-aware fence, active-run check, metadata tombstone then GridFS deletion | Resumable cleanup pattern; fault tests exist for retention retries |
| Workspace snapshot direct delete | Deleting-aware fence and active-run check, tombstone then blob deletion | Verify failure/retry and scope active-run query by org/project |
| Repository index publish | Active-only fence in publication transaction | Good primitive |
| Unpublished revision cleanup | Deleting-aware fence; checks active revision before deleting revision rows | Cleanup exception; verify deletion barrier and revision race |
| Whole project index deletion | Explicit `allow_deleting` argument and transactionally deletes all index collections | Useful cleanup primitive; must be called only by authorized deletion coordinator |

### 8.3 Additional #87 companion journal gap to close

`WorkspaceHandleRegistry` accepts an optional journal. When a registry is created without a journal, patch methods can take the direct non-journaled path; when a journal is present, a durable lease is created by default and recovery is performed under that lease. This means the durable before-image guarantee is configuration-dependent rather than structurally mandatory at the registry boundary.

**Required correction:** production patch-apply grants must fail closed unless both a durable journal and lease are present. Keep a deliberately named test-only or read-only path if needed, but do not allow production write-capable workspace grants to bypass the journal. Add constructor/configuration tests and verify every companion entry point uses the journal-backed registry. Audit Windows native-handle behavior separately on the exact Windows 10 build 18362 target.

### 8.4 Snapshot cleanup test evidence and remaining concern

The inspected snapshot test file includes tests for skipping active runs, retry after blob deletion, resuming after GridFS deletion failure, and resuming an already-deleting row. This is useful coverage for retention cleanup. The direct `delete_for_tenant` path still needs explicit failure/retry and cross-tenant/run-binding tests; its active-run lookup currently uses snapshot ID alone rather than also constraining organization and project.

### 8.5 Test inventory found on this branch

- `test_project_lifecycle.py`: active-only fence, deleting rejection, mandatory transaction session, tombstone-vs-writer transaction behavior, explicit deleting-state drain fence.
- `test_execution_runs.py`: request validation and mandatory project collection constructor check; this file is only 93 lines and does not exercise the full Mongo worker lease/drain lifecycle.
- `test_task_store.py`: task store behavior and mandatory project collection constructor check.
- `test_execution_artifacts.py`: retention and active-run retention checks; no creation-path lease-binding tests.
- `test_workspace_snapshot_store.py`: retention cleanup retry/fault cases; direct deletion still needs dedicated tests.
- `test_repository_index_deletion.py`: tenant-scoped idempotent deletion, deleting-state cleanup and orphan revision cleanup.
- `test_workspace_leases.py`: process-exclusive SQLite lease and patch lease tests; POSIX-only tests are skipped on Windows.

### 8.6 Current implementation decision

Do not make a blanket active-only change to worker drain operations. The safe design is:
1. active-only fences for new user/API work, task/run/snapshot creation, index publication and companion write admission;
2. narrowly scoped deleting-state writes only for already-authorized workers holding a valid lease and completing bounded drain/finalization;
3. cleanup-only deleting-state writes owned by an authorized, resumable deletion/retention worker;
4. a deletion coordinator that waits for all active worker leases, child processes, worktrees and merge-back operations to drain before deleting dependent data.

No application source changes have been made in this pass. The above are source-review findings and implementation requirements, not verified fixes.


## 9. Further companion and snapshot deletion review — 2026-12-02

### 9.1 Single-file companion patch path bypasses the durable journal

The earlier companion lease finding is narrower than the source actually requires:

- `WorkspaceHandleRegistry.apply_patch` calls `apply_single_file_patch` directly. It may hold the SQLite workspace lease, but it does not create a durable before-image journal record.
- `WorkspaceHandleRegistry.apply_patch_batch` calls `apply_file_patch_batch` with `journal=self._journal`. If the registry was constructed without a journal, the batch intentionally runs with compensating rollback only.
- The constructor permits `WorkspaceHandleRegistry(journal=None, lease=None)`; in that configuration it can still issue write-capable grants. The single-file path then bypasses both journal and cross-process lease; the batch path bypasses the durable journal and lease.
- Even when a journal is supplied, the single-file method still does not write a journal record. A lease is not a before-image journal.

**Required #87 correction:** production write-capable grants must require a durable journal and durable lease at construction/registration. Both single-file and batch operations must use a durable journal protocol with before-images persisted before the first filesystem mutation. If single-file operations remain supported, implement a one-file transaction through the same journal prepare/apply/finish/recovery machinery; otherwise disable that write path. Add tests for no-journal/no-lease rejection, single-file crash recovery, batch crash recovery, journal commit-record failure, and Windows-native handle recovery. Keep a separately named read-only/test fixture path rather than silently weakening production writes.

### 9.2 Direct snapshot deletion needs stronger transaction binding

The current `MongoWorkspaceSnapshotStore.delete_for_tenant` performs an initial metadata lookup scoped by organization/project, then checks active runs using only `snapshot_id` and active status. Its metadata tombstone update does not constrain the prior state or check `matched_count` before proceeding to GridFS deletion.

**Required correction:**
1. Bind the active-run check to organization, project, task and snapshot ID (and the exact active run states).
2. In the transaction, update only the expected snapshot row in an allowed state, scoped by organization/project, and require exactly one matched row before proceeding.
3. Make concurrent direct-delete and retention workers converge on the same idempotent tombstone/cleanup protocol.
4. Test cross-tenant/project/task rows, active run for the same snapshot, concurrent deletion, metadata change between initial read and transaction, GridFS failure after tombstone, already-missing blob and retry through retention.

This is a cleanup correctness and availability issue; it is not evidence that a cross-tenant deletion has occurred. The unscoped run query can cause unrelated runs sharing a snapshot identifier to interfere with deletion, while the unchecked update can permit stale cleanup decisions.

### 9.3 Current decision

These are additional source-review findings, not fixes. Do not enable project deletion. The local/offline checkout and test runner remain required before changing source or claiming remediation. Prioritize the single-file journal bypass and lease-bound artifact creation, then snapshot deletion binding/retry tests, then resume the exhaustive project-writer and deletion-coordinator audit.


### 9.3 Additional project-scoped writer routes inspected

The current branch review also covered the following service/route paths:

- `MongoConversationStore.create`, `append` and owner deletion all call the active-only project fence in the same transaction as their conversation mutation. Existing conversation deletion is not a whole-project deletion path.
- Project member add/remove routes authorize the organization member and project owner, then use the active-only project fence in the membership transaction. These paths should remain closed after project tombstoning.
- Parallel-job group creation and worker claiming use active-only project fencing. Lease-owned heartbeat, checkpoint, finish and expired-lease terminalization use deleting-aware fencing to support drain. The worker operations check worker ID/token/expiry before mutating the job; they must remain distinct from new job admission.
- Repository index publication uses active-only fencing. Orphan revision cleanup and explicit project-index deletion use deleting-aware cleanup paths and must be invoked only by a future authorized lifecycle/deletion coordinator.
- The inspected `projects.py` router exposes project creation/listing and project-member operations, but no whole-project deletion route was found. This is consistent with the current decision not to expose destructive deletion before the coordinator exists.

This is a focused service/route inventory, not a proof that every background scheduler, event consumer, integration callback or filesystem mutation has been exhaustively discovered. The full repository audit remains open.


## 10. Artifact upload/retrieval and worker-test gap — second pass

The complete `MongoExecutionArtifactStore.put` implementation and `ExecutionWorker.run_once` call site were reviewed together.

- Artifact idempotency lookup currently happens before the run lease and project fence checks. A caller that supplies the tenant/project/task/run tuple can receive existing public artifact metadata without proving worker ownership. Move lookup after authorization inside the transaction.
- Stdout/stderr GridFS uploads occur before the lifecycle/lease transaction. Exception compensation handles ordinary failures, but a process crash between blob upload and metadata commit can orphan blobs. Introduce a durable upload-intent/finalization/reconciliation protocol, or demonstrate equivalent crash safety with the exact deployed MongoDB/GridFS transaction architecture.
- The worker already has the exact `run.lease_token` and worker ID after claim and calls `mark_collecting` before `put`; the call currently does not pass either credential. The store must independently revalidate both in the database.
- Worker snapshot retrieval uses only snapshot ID at the store query boundary; tenant/project/task/digest checks happen after bytes have been downloaded. Change the storage API to require the claimed run's exact tenant/project/task/digest and reject before opening the blob stream.
- Existing artifact tests cover retention deletion and active-run retention protection, not artifact creation, worker lease binding, idempotency authorization, blob upload crash windows, or GridFS orphan reconciliation.
- Existing snapshot tests cover expiry cleanup retry and active-run retention protection using in-memory fake collections. They do not test direct-delete tenant/task scoping, stale metadata races, or replica-set transaction behavior.
- Existing execution-run tests are primarily model/request validation and constructor validation; they do not exercise the actual worker claim → heartbeat → collecting → artifact → terminalization path with a real transactional database.

**Updated P0 order:** (1) artifact lease binding + idempotency gate + durable upload intent/reconciliation; (2) worker snapshot query tenant binding; (3) mandatory companion before-image journal for single-file and batch writes; (4) snapshot direct-delete tenant/task/run scoping and retry protocol; (5) deletion coordinator and full cleanup/restart recovery. Preserve deleting-aware writes only for verified pre-existing worker leases draining to terminal states.


## Reassessment of artifact creation during project deletion — 2026-12-31

A fresh call-path inspection confirms `MongoExecutionArtifactStore.put()` still uses `fence_project_write(..., allow_deleting=True)`. However, the trusted execution worker calls it after `runs.mark_collecting()` and before `runs.finish()`. Project deletion is intended to drain pre-existing execution runs, so an artifact produced by a still-leased pre-tombstone run may be a legitimate part of that drain. Simply changing the fence to active-only could prevent an existing run from recording its result and block deletion progress.

The actual unresolved boundary is that `put()` does not itself revalidate the run's organization/project/task binding, `collecting` state and live worker lease in the same transaction as artifact metadata creation. Its current signature receives run ID but not worker ID/lease token. Therefore the store cannot independently distinguish a valid draining worker from a stale/duplicate caller once the project is deleting. The appropriate correction is to bind artifact persistence to the existing run and live worker lease (or an equivalent durable drain authorization), while preserving GridFS compensation and unknown-commit recovery. Add tests for active projects, deleting projects with a valid pre-tombstone collecting lease, expired/replaced leases, mismatched tenant/project/task, duplicate artifact IDs and GridFS cleanup.

The earlier required correction to remove `allow_deleting=True` is superseded by this more precise disposition. This is a confirmed missing lease-bound authorization check at the artifact-store boundary, not proof of an arbitrary user-facing writer bypass. Keep project deletion disabled until the lease binding and complete writer inventory are verified. The source change remains uncommitted because a writable build/test checkout is not available in this connected session.
