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

The worker claims `planner`, `researcher`, `implementer` and `reviewer` children. It verifies the child tenant/project/task binding, immutable snapshot manifest and digest, and the exact immutable repository-index revision pinned at spawn. Index revisions have separate expiring manifests; a changed active pointer does not redirect a child to newer content. Missing, expired or inconsistent pinned data fails closed.

The child receives a server-generated identity and a role-ceiling governed registry. Researcher/reviewer children receive bounded repository list/search/read tools. Planner children receive those read tools plus `submit_specialist_plan`, which persists a bounded dependency-aware plan artifact in the child's durable checkpoint for owner review. Implementer children receive the same bounded read tools plus `propose_indexed_repository_file_change`; completed proposals are persisted idempotently as pending owner-review patch proposals using the exact pinned snapshot's base hashes. The NEXUS panel opens the created proposal in the existing owner review UI. Remote implementer models require explicit cloud repository-context consent. Loopback-local implementer models additionally require explicit consent to store the proposal on the ODEI server.

No child receives shell access, execution tools, patch application, direct workspace writes, isolated worktree mutation, or merge-back authority. Proposal creation never applies code; the current project owner must separately review and approve a proposal, and a companion must independently verify the approved base hashes before any apply.

Each child must have an explicit configured model ID. Remote provider routes require the current project owner to explicitly set cloud repository-context consent at spawn. Only compatible model endpoints on loopback are treated as local; remote HTTPS endpoints are treated as cloud routes.

## Operations and recovery

- Worker lease: 60 seconds.
- Heartbeat interval: 15 seconds.
- A child is revalidated against its parent task, active consent, project owner, and task owner on claim and each lease renewal/checkpoint/completion.
- Consent revocation, owner changes, task deactivation, or lease loss prevent further child progress.
- A worker crash leaves the child lease to expire; the durable store fences the next claim and bounds retries. Planner artifacts are checkpointed under the same lease/version fence and survive worker restart for owner review.
- Audit delivery is fail-closed. Child identity, role, selected model, snapshot provenance, tool names, argument digests and created proposal IDs are attributed to append-only audit events.
- Multiple worker processes may run concurrently with distinct worker IDs; MongoDB leases provide the claim fence.

## Production deployment gate

Do not enable this worker in production until a dedicated persistent worker host, MongoDB least-privilege credentials, model-provider connectivity, health monitoring, and restart/fault-injection acceptance tests are configured. The API container build alone does not deploy or start this worker.
