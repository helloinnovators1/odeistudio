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

## Current execution boundary

The worker claims `planner`, `researcher`, `implementer` and `reviewer` children. It verifies the child tenant/project/task binding, immutable snapshot manifest and digest, and the exact immutable repository-index revision pinned at spawn. Index revisions have separate expiring manifests; a changed active pointer does not redirect a child to newer content. Missing, expired or inconsistent pinned data fails closed.

The child receives a server-generated identity and a role-ceiling governed registry. Researcher/reviewer children receive bounded repository list/search/read tools. Planner children receive those read tools plus `submit_specialist_plan`, which persists a bounded dependency-aware plan artifact in the child's durable checkpoint for owner review. Implementer children receive the same bounded read tools plus `propose_indexed_repository_file_change`; completed proposals are persisted idempotently as pending owner-review patch proposals using the exact pinned snapshot's base hashes. The NEXUS panel opens the created proposal in the existing owner review UI. Remote implementer models require explicit cloud repository-context consent. Loopback-local implementer models additionally require explicit consent to store the proposal on the ODEI server.

No child receives shell access, execution tools, patch application, direct workspace writes, isolated worktree mutation, or merge-back authority. Proposal creation never applies code; the current project owner must separately review and approve a proposal, and a companion must independently verify the approved base hashes before any apply.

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
