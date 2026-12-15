# Live API and Autonomous Worker Deployment Evidence

**Audit date:** 2026-12-15  
**Repository:** `helloinnovators1/odeistudio`  
**Audited main baseline:** `aceae134b7eb5acfeaa826aab2ecffd886bc4d06`  
**Release decision:** **NO-GO for authenticated production agent execution.** The web shell is reachable, but the API endpoints are not deployed at the tested public origins and no live worker fleet was demonstrated.

## Executive result

The repository contains a FastAPI service, a non-root API container, API health/readiness routes, MongoDB transaction-topology checks, and separate worker entry points. The configured Vercel ODEI project is a Vite frontend deployment. Requests to the API's actual health paths at the public frontend origins returned Vercel `404 NOT_FOUND`. This is a deployment/routing gap; it does not imply the FastAPI route implementation itself is broken.

No production credentials were read or exposed. No Vercel environment variables, domains, SSO settings, DNS records, or hosting projects were changed. The separate Zuri OS API project was not repointed or used as an ODEI backend.

## Verified source implementation

- `apps/api/odei_api/main.py` owns the FastAPI application and its lifespan.
- `GET /api/v1/health/live` reports process liveness.
- `GET /api/v1/health/ready` checks MongoDB connectivity and transaction-capable topology. A replica set (`setName`) or sharded cluster (`msg=isdbgrid`) is required; standalone MongoDB is not ready for the multi-document transactional stores.
- `apps/api/tests/test_health.py` covers liveness, missing MongoDB, replica-set readiness, sharded readiness, standalone-topology rejection, MongoDB ping failure, fail-closed identity configuration, and safe identity/membership behavior.
- `apps/api/Dockerfile` builds the API from Python 3.12 slim, runs as UID/GID 10001, exposes port 8000, has a liveness healthcheck, and starts `odei_api.container_entrypoint`.
- `apps/api/pyproject.toml` exposes separate commands for the companion, execution worker, parallel worker, and MAC deployment worker. The execution worker requires an approved runtime path, workspace root, configured immutable execution profiles, MongoDB, and the relevant GitHub App integration.
- `apps/api/odei_api/services/mad_telemetry.py` includes worker heartbeats, aggregate execution/worker metrics, and deterministic alert evaluation. The worker runbook explicitly states that it is operational guidance, not evidence of a deployed fleet or alert-delivery integration.

These source files and tests establish repository implementation only. They do not establish a live API, identity issuer, database connection, worker service, sandbox runtime, provider credential, or successful authenticated execution.

## Live endpoint checks

The following actual API paths were requested on 2026-12-15 around 21:21 UTC:

| Origin | Path | Observed result |
|---|---|---|
| `https://odeistudio.vercel.app` | `/api/v1/health/live` | HTTP 404, Vercel `NOT_FOUND` |
| `https://odeistudio.vercel.app` | `/api/v1/health/ready` | HTTP 404, Vercel `NOT_FOUND` |
| `https://odeistudio-50w9fya6t-openpayglobal-5300s-projects.vercel.app` | `/api/v1/health/live` | HTTP 404, Vercel `NOT_FOUND` |
| `https://zurios.vercel.app/odeistudio` | `/api/v1/health/live` (subpath-prefixed) | HTTP 404, Vercel `NOT_FOUND` |
| `https://zurios.vercel.app/odeistudio` | `/api/v1/health/ready` (subpath-prefixed) | HTTP 404, Vercel `NOT_FOUND` |

The static ODEI frontend and asset paths had previously been independently smoke-tested as HTTP 200. A static shell response is not a test of browser authentication, API connectivity, model execution, persistence, or the autonomous agent lifecycle.

## Hosting and integration findings

- The ODEI Vercel project is the Vite frontend project; the audit found no dedicated ODEI API/worker project in the inspected project inventory.
- The separate `zurios-api` Vercel project is connected to the Zuri OS repository, not `helloinnovators1/odeistudio`; its latest inspected deployment was in an error state. It is not an approved substitute for an ODEI API host.
- The ODEI frontend environment inventory previously exposed only the non-secret `VITE_BASE_PATH=/odeistudio/` plus server-side MongoDB/ODID-related configuration metadata. Required public frontend API/ODID settings were not present in that inventory: `VITE_ODEI_API_BASE_URL`, `VITE_ODID_ISSUER`, `VITE_ODID_CLIENT_ID`, `VITE_ODID_API_RESOURCE`, and `VITE_ODID_SCOPES`. The redirect URI key was present. This is an inventory result, not a reason to insert placeholder values.
- No server-side MongoDB URI, API key, ODID secret, GitHub App private key, or metrics token was decrypted or printed.

## Required completion sequence

1. Select and provision a dedicated ODEI API runtime that supports the container and long-running FastAPI service. Configure HTTPS ingress and an explicit, tested frontend-to-API origin. Do not use the Zuri OS API project without an independently approved ownership and contract change.
2. Provision a transaction-capable MongoDB replica set or sharded cluster. Inject `MONGODB_URI` and `MONGODB_DATABASE=odei_studio` server-side through a secret manager; verify least-privilege access, network controls, backups, and restore.
3. Register the production ODID issuer, audience/resource, client IDs, callback URI, scopes, JWKS endpoint and key rotation. Inject API-side `AUTH_ISSUER`, `AUTH_AUDIENCE`, `AUTH_JWKS_URL`, `AUTH_ALLOWED_CLIENT_IDS`, and exact CORS origins. Verify invalid and expired credentials fail closed.
4. Build and deploy the API container; verify `/api/v1/health/live` and `/api/v1/health/ready` from the actual API origin. Verify the browser's configured API base URL reaches that origin without leaking server secrets.
5. Deploy dedicated, isolated, persistent execution-worker capacity separately from the public API. Supply only approved immutable execution profiles, restricted runtime/network policy, durable workspace/artifact storage, GitHub App installation access where needed, heartbeat collection, graceful shutdown, cancellation, and restart reconciliation.
6. Deploy MAC deployment workers as a separate privileged boundary with provider-specific least-privilege credentials. Do not mix deployment credentials with untrusted code execution workers.
7. Deploy and verify MAD metrics, alert delivery, incident workflow, dashboards, retention, and rollback evidence.
8. Run authenticated staging acceptance across at least two test tenants: sign-in; Ask/Plan/Agent/Debug authorization; durable conversation/plan; approval; worker lease and dispatch; sandbox execution; cancellation; process restart/recovery; proposal review; approved companion apply; fresh snapshot; build/test; diagnostic repair proposal; audit evidence; rollback; and tenant-isolation denial.
9. Complete provider/model routing tests, usage/budget controls, local Ollama acceptance on the supported Windows 10 build, and desktop packaging/device acceptance.
10. Attach exact deployment IDs, commit SHAs, health responses, test results, redacted logs, recovery evidence, and independent review to the release record before changing the NO-GO decision.

## Explicit release gates

| Capability | Current evidence classification |
|---|---|
| Static ODEI frontend shell | Operational at the HTTP delivery layer; application-level authenticated acceptance remains separate |
| FastAPI source and health tests | Implemented in repository; deployed API not verified |
| MongoDB transaction/readiness contract | Implemented and CI-tested; production cluster not verified |
| ODID production authentication | Not operationally accepted |
| Durable NEXUS execution stores and worker code | Implemented in repository; live persistent worker fleet not verified |
| Governed MCP and specialist-agent workflows | Feature PR/CI evidence exists; full authenticated live lifecycle not accepted |
| MAC provider deployment workers | Foundation present; provider accounts/adapters and live worker not accepted |
| MAD metrics and alert evaluation | Source foundation present; production telemetry/alert delivery not accepted |
| Universal model provider routing | Partial; live credentials, provider tests and metering not accepted |
| End-to-end autonomous plan/execute/verify/repair/recover | Not accepted in authenticated staging |
| Full product production | **NO-GO** |

## Safety and change record

This audit is documentation-only. It does not create a fake API route, route ODEI traffic to the unrelated Zuri OS backend, add placeholder identity configuration, expose secrets in Vite variables, loosen worker sandbox controls, bypass approvals, or change production settings. External account ownership, credentials, runtime provisioning, and human release acceptance remain explicit dependencies.

## NEXUS parent-run lease and recovery follow-up — 2026-12-15

PR #245 now implements the first durable parent-run crash-recovery controls. The earlier finding that the run record had no lease/heartbeat is superseded by the current PR #245 source:

- Starting a prepared run atomically changes it to `running`, assigns lease generation 1 and a 15-minute lease, and removes the prepared-run TTL expiry.
- The request maintains the lease with a 60-second heartbeat. A lost/expired lease sets the in-process cancellation signal so the agent stops before beginning another provider/tool operation.
- Normal completion, handled failures and request cancellation transition the run to a terminal state, persist a 30-day retention expiry, and revoke its active MCP grants transactionally.
- The owner-authorized conversation recovery endpoint checks running runs. If the lease is expired (or a pre-lease legacy run exceeds the maximum lease window), it atomically marks the run `interrupted`, revokes active grants and appends the audit event in the same MongoDB transaction.
- Parent-run grants remain separately bounded by expiry and atomic invocation quotas; each tool invocation rechecks and consumes the exact grant.

PR #245 now adds autonomous reconciliation source code: a 30-second API-lifespan worker discovers expired leases in bounded batches and transactionally transitions each still-expired run to `interrupted`, revokes its active parent-run grants and appends an audit event. Conditional lease checks ensure a concurrent heartbeat or competing API worker that wins first prevents stale recovery side effects. The worker is cancelled during API shutdown. Unit tests cover successful reconciliation and a lost-race no-op; the existing replica-set integration tests cover concurrent reconciliation and transactional grant revocation.

This is an implementation change on the open PR #245 feature branch, not yet merged or deployed. Exact-head API CI, security scanning and container build are pending. The worker also requires a transaction-capable MongoDB topology; its operation is not established in production.

Remaining acceptance for issue #88: pass exact-head CI and replica-set integration tests; fault-inject API termination after run start, heartbeat loss, stale completion, concurrent recovery requests, grant revocation races and Mongo transaction failure; prove that a stale worker cannot dispatch after lease loss; and verify that periodic recovery is observed across multiple API instances. Do not resume an interrupted run without a new owner-authorized prepared run and fresh grants.

## NEXUS parent-to-specialist delegation gap — 2026-12-15

The specialist-agent foundation is present in the feature stack: role-scoped child identities, owner-consent and grant APIs, durable child lifecycle/checkpoints, specialist UI controls, isolated test-engineer execution, and reviewer/implementer access to bounded same-task/same-snapshot evidence. The current primary Agent does not yet autonomously coordinate those children as one parent-run workflow. Specialist spawning and joining remain a separate explicit owner-controlled flow rather than a parent Agent delegation/tool cycle.

Required integration: expose a narrowly scoped, owner-authorized delegation capability to the parent orchestrator; bind every child to the same organization, project, approved task, immutable repository snapshot/index revision and parent run; enforce role ceilings, consent, quotas, leases, cancellation and revocation; collect bounded child results and evidence; synthesize them through the parent run; and require owner review for every proposed patch and any execution/apply action. Test competing children, partial failures, timeouts, parent cancellation, lease loss, stale snapshot rejection, tenant isolation, prompt injection and restart recovery. No child may inherit parent write, shell, deployment, merge or approval authority.

This is a feature-stack integration gap, not evidence that specialist APIs or UI are absent. Keep the multi-agent capability classified as partially integrated until the parent-to-child orchestration and authenticated staging journey pass.