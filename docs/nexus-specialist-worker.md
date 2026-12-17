# NEXUS Specialist Worker

The specialist worker is a separate long-running process. It must not run inside the API request lifecycle or a serverless API instance.

## Start

From `apps/api`, install the API package and run:

```bash
python -m odei_api.specialist_agent_worker
```

or use the installed entry point:

```bash
odei-specialist-worker
```

A dedicated non-HTTP container image is provided. From `apps/api`, build it with:

```bash
docker build -f Dockerfile.specialist-worker -t odei-nexus-specialist-worker:local .
```

Run it as a persistent worker service (not as a request-scoped/serverless function), inject required secrets through the host's secret manager, and do not publish an inbound port:

```bash
docker run --restart unless-stopped --stop-timeout 150 \
  -e MONGODB_URI \
  -e MONGODB_DATABASE=odei_studio \
  -e NEXUS_SPECIALIST_WORKER_ID=specialist-worker-1 \
  odei-nexus-specialist-worker:local
```

The image runs as an unprivileged UID, exposes no HTTP listener, includes a MongoDB ping healthcheck, and receives SIGTERM for shutdown. The healthcheck verifies database reachability; MAD heartbeats separately verify that the worker loop is alive and polling. One process claims and executes one child at a time; scale parallel capacity with multiple replicas using distinct worker IDs. The durable MongoDB lease is the cross-replica claim fence.

Required configuration:

- `MONGODB_URI`: server-side MongoDB connection string with transaction and GridFS access.
- `MONGODB_DATABASE`: the ODEI Studio database name.
- `NEXUS_MODELS_JSON`: server-owned model catalog, or the existing supported OpenAI configuration.
- The environment variable named by each selected model's `api_key_env`.

Optional:

- `NEXUS_SPECIALIST_WORKER_ID`: stable, unique identifier for this worker process. A generated identifier is used when omitted.
- `LOG_LEVEL`: worker logging level.

Never put model credentials, MongoDB credentials, provider URLs, or tool grants in child task payloads.

### Owner-managed MCP read grants

The worker accepts optional `NEXUS_MCP_SERVERS_JSON`, a deployment-owned allowlist of public HTTPS MCP servers and tool names. The same configuration must be present in both the API and specialist-worker process. It contains server endpoints and optional names of secret-manager environment variables; bearer tokens themselves remain server-side.

MCP catalogue visibility is not authorization. The authenticated current-project-owner routes expose the validated catalogue and manage one grant for one specialist child:

- `GET /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/tasks/{task_id}/specialists/{child_id}/mcp-tools`
- `POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/tasks/{task_id}/specialists/{child_id}/mcp-grants`
- `POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/tasks/{task_id}/specialists/{child_id}/mcp-grants/{grant_id}/revoke`

A grant is issued only while its child is queued and binds organization, project, parent task, server-generated child ID, child issuer/subject, server ID, exact tool name, SHA-256 of the server-provided input schema, granting owner and expiry (60 seconds to 8 hours). Each grant also has an owner-selected lifetime invocation budget (1–10,000 calls; default 100), atomically consumed at dispatch. Re-granting resets that budget. A failed remote call still consumes a reservation, preventing retries from bypassing the cap. Grant/revoke and audit events commit in one MongoDB transaction. Only planner, researcher, implementer and reviewer children are eligible; test-engineer execution does not receive MCP tools.

The worker re-fetches and validates the deployment catalogue, exposes only tools with a matching active grant, and re-checks the complete grant before every tool invocation. Expiry, revocation, actor mismatch, tenant mismatch or schema drift denies dispatch. The governed registry still enforces the role capability ceiling and records tool lifecycle events. No grant is inferred from server allowlisting, organization membership, a model response or a previous child.

MCP remains unavailable when MongoDB transactions, the grant store, audit store or deployment allowlist are unavailable. Configure network egress restrictions independently; an HTTPS endpoint allowlist in application configuration is not a substitute for firewall-level egress controls.

## Current execution boundary

The standalone `odei-specialist-worker` claims `planner`, `researcher`, `implementer` and `reviewer` children. It verifies the child tenant/project/task binding, immutable snapshot manifest and digest, and the exact immutable repository-index revision pinned at spawn. Index revisions have separate expiring manifests; a changed active pointer does not redirect a child to newer content. Missing, expired or inconsistent pinned data fails closed.

The child receives a server-generated identity and a role-ceiling governed registry. Researcher/reviewer children receive bounded repository list/search/read tools. Planner children receive those read tools plus `submit_specialist_plan`, which persists a bounded dependency-aware plan artifact in the child's durable checkpoint for owner review. Implementer children receive the same bounded read tools plus `propose_indexed_repository_file_change`; completed proposals are persisted idempotently as pending owner-review patch proposals using the exact pinned snapshot's base hashes. The NEXUS panel opens the created proposal in the existing owner review UI. Remote implementer models require explicit cloud repository-context consent. Loopback-local implementer models additionally require explicit consent to store the proposal on the ODEI server.

### Test-engineer execution is a separate, narrowly bound path

The `test_engineer` role is deliberately not claimed by `odei-specialist-worker`. It is dispatched by the trusted `odei-api` execution worker, which also owns the isolated sandbox lifecycle:

1. The current project owner grants short-lived, task-scoped consent for the `test_engineer` role.
2. The NEXUS panel may select only an existing queued execution run for the same task that has a plan-step ID, immutable snapshot binding and no existing specialist binding.
3. The authenticated `POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/tasks/{task_id}/specialists/{child_id}/execution-run` route binds the child to that existing run. The store revalidates the current project owner, active consent, parent task, requester identity, task/project scope, queued state, plan-step correlation and exact snapshot ID/digest in one MongoDB transaction.
4. The generic execution queue excludes bound runs. The execution worker claims the child only when its bound run's dependency gate is ready, then claims that exact run using the child lease and provenance. It accepts only configured profiles mapped to `tests.run`, `build.run` or `lint.run`.
5. The execution worker renews both leases, verifies the immutable snapshot, runs the configured isolated sandbox profile, records artifacts/audit evidence and reconciles the child with the terminal run state. Consent revocation fences the child and requests cancellation of its bound run.

Binding is correlation, not authorization to create or approve work: a child cannot create an execution run, choose an arbitrary command, approve a plan step, bypass dependency gates, or dispatch an unbound run. The generic execution worker cannot claim specialist-bound runs. The test engineer receives no general shell or workspace-write tool registry; execution is limited to an owner-approved run and server-configured profile allowlist. Cross-tenant/task/owner mismatches and snapshot mismatches fail closed.

No specialist receives direct workspace-write, patch-apply, isolated-worktree mutation, merge-back or deployment authority. Proposal creation never applies code; the current project owner must separately review and approve a proposal, and a companion must independently verify the approved base hashes before any apply.

Each child must have an explicit configured model ID. Remote provider routes require the current project owner to explicitly set cloud repository-context consent at spawn. Only compatible model endpoints on loopback are treated as local; remote HTTPS endpoints are treated as cloud routes.

## Operations and recovery

- Worker lease: 60 seconds.
- Heartbeat interval: 15 seconds.
- A child is revalidated against its parent task, active consent, project owner, and task owner on claim and each lease renewal/checkpoint/completion.
- Consent revocation, owner changes, task deactivation, or lease loss prevent further child progress.
- A worker crash leaves the child lease to expire; the durable store fences the next claim and bounds retries. Planner artifacts are checkpointed under the same lease/version fence. If a worker restarts after the plan checkpoint was committed, the next worker verifies its canonical digest and completes the child from that saved artifact without rerunning the model or overwriting the checkpoint. The owner API independently verifies the digest before displaying the plan.
- SIGTERM sets the agent cancellation flag, stops further governed operations, and allows the in-flight provider call to return under its configured timeout. The worker keeps renewing the lease while that call is unwinding, then deliberately leaves the child running with an expiring lease instead of falsely marking interrupted work complete or failed. Another worker can reclaim it after expiry.
- Audit delivery is fail-closed. Child identity, role, selected model, snapshot provenance, tool names, argument digests and created proposal IDs are attributed to append-only audit events.
- The owner join API returns a bounded, sanitized timeline of the latest 40 child lifecycle events (claim, lease renewal, checkpoint, cancellation, completion/failure) and the latest 40 project/task/child-scoped tool audit events (tool name, started/completed/failed outcome, timestamp and argument digest only). It omits worker infrastructure identifiers, raw tool arguments and raw checkpoint content; the NEXUS panel refreshes these timelines while children are active.
- Multiple worker processes may run concurrently with distinct worker IDs; MongoDB leases provide the claim fence.
- Each process is intentionally sequential (one active child at a time); horizontal replicas provide parallel capacity without unbounded in-process task fan-out.
- The worker container has no HTTP health endpoint. Configure host-level process/container health, restart policy, log collection and alerting before production use. MAD liveness is published to `nexus_specialist_worker_heartbeats`; aggregate specialist worker/queue metrics and alerts are exposed by the existing protected MAD metrics endpoint. See `docs/runbooks/MAD_NEXUS_SPECIALIST_WORKERS.md`. Do not treat a running container as proof that a child is being processed.

## Production deployment gate

Do not enable this worker in production until a dedicated persistent worker host, MongoDB least-privilege credentials, model-provider connectivity, health monitoring, and restart/fault-injection acceptance tests are configured. Building the specialist-worker image does not deploy or start it.
