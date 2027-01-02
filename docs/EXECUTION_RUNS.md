# NEXUS Durable Execution Runs

## Scope
This increment adds durable run persistence and worker leases on top of the OCI sandbox foundation. It is not a public execution API or production worker deployment. Workers are trusted server-side processes; the model and browser never receive lease tokens or select runtime images or flags.

## Run creation contract
A run binds an organization, project, approved task, server-registered profile identifier, immutable workspace snapshot SHA-256, and bounded argv vector. It starts queued at version zero. Before creating a run, the API must verify active organization and project membership, task ownership and approval, explicit execution approval, snapshot provenance, and profile availability. Those checks are not delegated to this store.

## Worker lease contract
- claim_next atomically leases the oldest available queued run or reclaims a run whose prior lease expired.
- A random 128-bit lease token and worker identity bind each lease. The token remains server-side and must never be returned to browser clients or logged.
- A worker must heartbeat before expiry. Expired leases cannot be renewed or used for state transitions.
- Each lease acquisition increments attempt count and version and appends an ordered event in the same MongoDB transaction.
- Worker state changes compare organization, run, worker, lease token, version, status and unexpired lease.
- Cancellation is durable intent. A running worker must observe it, terminate the sandbox, confirm cleanup, and then finalize as cancelled. A queued run can be cancelled immediately.
- Run events and audit events commit transactionally with state mutations.

## Explicit remaining gates
**Historical storage-only increment note:** the sentence below records what the initial run-store increment did not yet provide. Subsequent sections in this document and [Execution API](EXECUTION_API.md) describe the later authenticated route, snapshot, worker, cancellation, artifact and telemetry integration. Remaining release gates are listed separately below.

This increment does not yet provide HTTP routes, API authorization/approval checks, immutable snapshot ingestion or object storage, worker process/queue deployment, retry exhaustion handling, sandbox cancellation wiring, artifact/log storage, artifact retrieval, output secret redaction, or MAD metrics/alerts. Do not enable user execution until these layers and crash/restart, tenant-isolation, lease-race and cancellation-cleanup tests are complete.


## Snapshot ingestion increment

A bounded ZIP snapshot ingestor is now implemented in services/workspace_snapshots.py. It rejects traversal, absolute and non-portable paths, duplicate normalized paths, symlinks and special files, file/directory conflicts, encrypted or unsupported entries, oversized archives/files and excessive compression ratios. It extracts only to a fresh worker-owned directory, uses exclusive no-follow file creation where supported, and calculates a deterministic content-manifest digest. See WORKSPACE_SNAPSHOTS.md. Authenticated upload, durable object storage, explicit consent and tenant-scoped API integration remain separate gates.


## Authenticated API integration

The execution API now consumes an already project-owner-approved task and atomically transitions it to executing while creating a durable queued run, run event, task event and audit record. Each run binds a durable snapshot object ID. See EXECUTION_API.md. Worker execution and artifact handling remain separate deployment gates.


## Worker completion

Worker terminal transitions now also update an executing task within the same MongoDB transaction: successful sandbox execution advances the task to validating; failure or cancellation advances it to the corresponding task state. Run completion, task event and audit event are committed together. The validating state is not task completion; validation and user acceptance remain separate.
