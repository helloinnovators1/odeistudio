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
