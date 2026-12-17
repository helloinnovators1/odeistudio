# MAD runbook: NEXUS specialist workers

## Signals

The internal MAD execution metrics response includes:

- `specialist_workers.state`: `unknown`, `healthy` or `degraded`.
- `specialist_workers.known/fresh/stale/stopping`: aggregate process counts only; no hostnames or tenant identifiers.
- `specialist_queue.queued/running`: durable specialist child counts.
- `specialist_queue.state`: degraded when queued/running work exists but no specialist heartbeat is fresh.

Heartbeats are written to `nexus_specialist_worker_heartbeats`. A worker is fresh when its `idle` or `busy` heartbeat is no older than 60 seconds. The worker publishes liveness while idle and every lease heartbeat while busy. `stopping` is reported during graceful process shutdown.

## Alerts

- `mad.nexus.specialist_worker_pool_unavailable` (critical): specialist children are queued/running and no specialist worker heartbeat is fresh.
- `mad.nexus.specialist_worker_pool_degraded` (warning): specialist work is queued/running and at least one worker is stale or stopping while another worker remains fresh. No warning is raised for an idle queue.

## Test-engineer execution path

Test engineers do not run in the read-only specialist worker. The trusted execution worker claims only children that have been bound by the current project owner to an existing queued plan-step run. It verifies the child lease and exact run/tenant/task/snapshot binding, waits for the run dependency gate, and permits only server-configured test/build/lint profiles.

For a queued test-engineer child that does not progress, inspect both worker pools:

- Specialist child lifecycle and owner consent in the specialist panel/audit timeline.
- Execution worker liveness in `execution_worker_heartbeats`, its process/container logs and restart history.
- The bound run's dependency gate, availability time, cancellation state and terminal status.
- `EXECUTION_PROFILES_JSON` and `NEXUS_CAPABILITY_PROFILES_JSON`; every permitted capability must map to an exact configured profile.
- `EXECUTION_RUNTIME_PATH` and `EXECUTION_WORKSPACE_ROOT`; confirm the pinned OCI runtime is available and the workspace root is private, writable only by the worker, and not a symlink.

Never manually create a run, mark a dependency gate ready, clear a cancellation flag, change a lease token, or modify the specialist/run binding to force progress.

## Triage

1. Confirm the specialist worker service is deployed as a persistent process, not as an API request handler or serverless function.
2. Check container/process status, restart count, logs, and the configured unique `NEXUS_SPECIALIST_WORKER_ID`.
3. Confirm the worker can reach the configured `MONGODB_URI` and the `odei_studio` database. Do not print or copy the URI into logs or issue comments.
4. Confirm `NEXUS_MODELS_JSON` (or the supported provider configuration) and the selected model's secret environment variable are available to the worker. Never put provider credentials in specialist child records.
5. Check whether the parent task remains active, owner consent is unexpired, and the pinned snapshot/index revision is still within its retention window. The worker intentionally fails closed if these bindings are no longer valid.
6. Inspect the owner's specialist lifecycle timeline and audit trail. Do not manually edit lease tokens, child status, consent records, snapshots, index revisions, or proposal base hashes.

## Recovery semantics

- Child lease: 60 seconds; worker heartbeat: 15 seconds; worker liveness freshness threshold: 60 seconds.
- Each worker process runs one child at a time. Add replicas with distinct worker IDs to increase concurrency.
- On SIGTERM, the worker stops issuing new governed operations and waits for an in-flight provider request to unwind under the 120-second agent timeout. Configure the host/container termination grace period to at least 150 seconds. The worker then yields the unfinished lease; another worker can reclaim it after lease expiry.
- A crashed worker leaves the durable lease to expire. Claim attempts are bounded (three). Do not reset attempts or fabricate a successful completion manually.
- If a child exhausts retries or its consent/parent/snapshot is no longer valid, investigate the cause and ask the project owner to grant fresh task-scoped consent and spawn a new child. Existing plans and patch proposals remain review-only artifacts.
- Patch proposals must be reviewed and approved by the current project owner; worker health recovery never authorizes patch application, worktree writes, merge or deployment.

## Security

The worker image runs as UID 10001, has no inbound HTTP listener, and should be deployed with no published ports, least-privilege MongoDB credentials, a secret manager, restricted egress, process restart monitoring and log redaction. The MAD metrics endpoint itself remains protected by its existing operator authentication/scope and access-audit requirements.
