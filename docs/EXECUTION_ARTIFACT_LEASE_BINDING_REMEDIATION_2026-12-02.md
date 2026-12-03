# Execution artifact lease-binding remediation — 2026-12-02

**Scope:** P0 project lifecycle safety (#86), artifact creation during worker drain.  
**Repository:** [helloinnovators1/odeistudio](https://github.com/helloinnovators1/odeistudio)  
**Branch:** `feat/standalone-desktop-downloads`  
**Status:** source defect confirmed; implementation and tests not yet changed.

## 1. Corrected security finding

`MongoExecutionArtifactStore.put` currently uploads stdout/stderr to GridFS, then inserts metadata inside a transaction after calling `fence_project_write(..., allow_deleting=True)`. It does not bind that write to a currently authorized execution worker lease.

This is unsafe because any caller that can invoke this store method with tenant/project/task/run identifiers can attempt artifact creation while the project is deleting. The lifecycle fence alone proves only that the project is active or deleting; it does not prove that the caller owns the run being drained.

A blanket change to active-only fencing is also incorrect: an already-leased worker must be able to persist its final output while a project is deleting, so that the run can be terminalized and the deletion coordinator can safely drain it.

## 2. Required implementation contract

Change the artifact creation boundary so it requires worker authorization, not caller-supplied identifiers alone.

1. Require `worker_id` and `lease_token` on artifact creation. Do not provide a legacy/default unauthenticated path.
2. Start a MongoDB transaction and load the run using the exact tuple: organization, project, task and run ID.
3. Require run status `collecting`, exact worker identity and exact lease token, with `lease_expires_at > now`.
4. In that same transaction, apply the lifecycle fence with deleting-state allowance. This is a narrowly scoped worker-drain write, not general admission for new project work.
5. Insert the unique artifact metadata row in the same transaction.
6. If authorization, lifecycle fencing, uniqueness or transaction commit fails, delete both previously uploaded GridFS blobs. Treat compensation failures as a surfaced/observable cleanup condition; do not silently lose track of orphan blob IDs.
7. Keep deletion/retention cleanup separate. A future project deletion coordinator must wait for all active run leases to terminate before removing artifact metadata and blobs.

The worker call site must pass its own `self.worker_id` and the lease token returned by `claim_next`. The token must never be logged, returned in public metadata or written to audit payloads.

## 3. Required regression tests

| Case | Expected result |
|---|---|
| Active project + matching collecting run + live worker lease | Artifact metadata and both blobs persist |
| Deleting project + matching collecting run + live worker lease | Drain artifact persists; this is the only deleting-state creation case |
| Deleting project + missing run | Reject; compensate both blobs |
| Deleting project + wrong organization/project/task/run tuple | Reject; compensate both blobs |
| Wrong worker ID or lease token | Reject; compensate both blobs |
| Expired lease | Reject; compensate both blobs |
| Run not in collecting state | Reject; compensate both blobs |
| Metadata transaction fails after both uploads | Compensate both blobs |
| Duplicate artifact metadata | Return/handle existing artifact only after authorization is proven; do not let an unauthorized caller use idempotency as an information oracle |
| Deletion races artifact creation | Transactional project fence and run lease checks must serialize correctly; deletion drain must not pass an active run |

Use a real MongoDB replica set for transaction/race coverage. Unit mocks alone do not prove transactional serialization.

## 4. Adjacent lifecycle findings to retain

- Execution-run heartbeat, provenance, collection and terminalization have deleting-aware paths to support already-authorized worker drain. Do not remove those allowances indiscriminately.
- New task/run creation, snapshot creation, repository-index publication and companion write admission must remain active-only.
- Snapshot direct deletion still needs tenant/project/run-bound active-run checks and explicit retry/failure tests.
- The workspace handle registry's optional journal configuration remains a separate #87 fail-open risk: production write grants must require a durable journal and lease.
- Project deletion remains disabled until every writer/worker is fenced, active runs/jobs/merge-back are drained, all dependent data is cleaned idempotently, and restart/fault-injection recovery passes.

## 5. Current verification boundary

The branch source and worker call site were inspected on 2026-12-02. The current artifact test file covers retention cleanup and active-run retention protection, but does not cover creation-path worker lease binding.

No application source change or test result is claimed in this document. The build-first rule remains in force: implement the source correction in a writable local/offline checkout, run focused artifact/run/lifecycle tests and the complete API suite, then commit the tested batch. GitHub connector edits are not a substitute for a local build/test environment.

**Decision:** keep project deletion disabled; keep PR #159 draft/open/unmerged; do not deploy or publish.


## 6. Additional creation and retrieval boundary findings

A second pass through the complete artifact store and worker call site found additional issues that belong in the same remediation batch:

### 6.1 Idempotency lookup precedes worker authorization

`put` currently queries existing metadata and returns its public metadata before opening a transaction or checking project lifecycle/run ownership. Even though the lookup is tenant/project/task/run keyed, the caller has not proved it owns the worker lease for that run. Move the idempotency lookup inside the transaction after the exact live lease check. An unauthorized caller must not be able to probe whether an artifact exists or obtain its public metadata.

### 6.2 GridFS writes precede the lifecycle and lease transaction

Both blobs are uploaded before the project fence and metadata transaction. Compensation is attempted if the later transaction fails, but the write is not admitted atomically with the lifecycle barrier, and a process crash between upload and metadata commit can leave untracked blobs.

Prefer a durable upload-intent/reconciliation protocol: create a lease-authorized artifact intent with tenant/project/task/run binding and an expiry/recovery marker, upload blobs tagged with the intent ID, then transactionally finalize metadata while rechecking the exact lease and project fence. A reconciler must delete expired unfinalized uploads idempotently. If a transactional GridFS strategy is used instead, prove its semantics with the supported MongoDB/GridFS deployment; do not assume GridFS upload participates in the metadata transaction.

### 6.3 Worker snapshot retrieval is ID-only at the storage boundary

`get_archive_for_worker(snapshot_id=...)` queries by globally unique snapshot ID and available/expiry state, then the worker validates organization/project/task/digest after reading the blob. The post-read validation is useful defence-in-depth, but the storage query itself should accept and require organization, project, task and expected digest from the claimed run. Reject mismatches before downloading bytes. Add tests for wrong tenant, project, task, digest, expired snapshot and missing blob.

### 6.4 Worker call-site requirements

The worker already holds `run.lease_token` and calls `mark_collecting` before artifact persistence. Pass the exact worker ID and token to the artifact store. The store must independently verify the run in the database; the worker's in-memory run object is not authorization by itself.

### 6.5 Required crash-recovery coverage

Inject process/operation failures after stdout upload, after stderr upload, before intent finalization, after metadata insert but before transaction commit, and during orphan reconciliation. Verify that every blob is either referenced by exactly one authorized metadata row or eventually removed, and that no live lease's valid artifact is accidentally removed.
