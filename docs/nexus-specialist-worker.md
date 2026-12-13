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

The first worker release only claims `researcher` and `reviewer` children. It verifies the child tenant/project/task binding, immutable snapshot manifest and digest, and exact active repository-index revision before providing context to a model. If the index pointer has changed, the worker fails closed rather than substituting a newer revision.

The child receives a server-generated identity and a governed registry containing only bounded repository list/search/read tools. It does not receive shell access, execution tools, patch proposal tools, direct workspace writes, isolated worktree mutation, or merge-back authority. Planner and implementer children remain queued until their dedicated safe workflows are implemented.

Each child must have an explicit configured model ID. Remote provider routes require the current project owner to explicitly set cloud repository-context consent at spawn. Only compatible model endpoints on loopback are treated as local; remote HTTPS endpoints are treated as cloud routes.

## Operations and recovery

- Worker lease: 60 seconds.
- Heartbeat interval: 15 seconds.
- A child is revalidated against its parent task, active consent, project owner, and task owner on claim and each lease renewal/checkpoint/completion.
- Consent revocation, owner changes, task deactivation, or lease loss prevent further child progress.
- A worker crash leaves the child lease to expire; the durable store fences the next claim and bounds retries.
- Audit delivery is fail-closed. Child identity, role, selected model, snapshot provenance, tool names, and argument digests are attributed to append-only audit events.
- Multiple worker processes may run concurrently with distinct worker IDs; MongoDB leases provide the claim fence.

## Production deployment gate

Do not enable this worker in production until a dedicated persistent worker host, MongoDB least-privilege credentials, model-provider connectivity, health monitoring, and restart/fault-injection acceptance tests are configured. The API container build alone does not deploy or start this worker.
