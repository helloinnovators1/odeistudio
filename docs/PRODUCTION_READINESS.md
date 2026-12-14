# Production and Deployment Readiness

## Current NEXUS release snapshot — 2026-12-13

**Candidate branch:** `feat/nexus-real-local-demo-runtime`  
**Candidate commit:** `e11f1fc5a9ac111c2caf9a15f8c99471d1eb30c3`  
**Protected-main PR:** [#202](https://github.com/helloinnovators1/odeistudio/pull/202) — open, not merged.  
**Reviewer evidence integration:** PR [#240](https://github.com/helloinnovators1/odeistudio/pull/240) squash-merged into the candidate branch at `04d678129ed6c57dcf91a3f7ea19a0e0086cc315`. This is not a merge to `main`.

### Exact-head CI observation

The following is a point-in-time GitHub Actions observation for candidate commit `5c7e5ede296f0a2a881978dd3a9ee1171c40e95e`, not a final CI attestation:

- API Container Build: passed (`build-and-smoke`).
- API CI: still running; Ubuntu Python 3.10/3.12, MongoDB integration, desktop security and production smoke script had passed; Windows Python 3.10/3.12 and web browser E2E were still running.
- Security Scanning: still running; web dependency audit, Python dependency audit, secret scanning and desktop dependency audit had passed; CodeQL analysis was still running.
- Desktop Release: still running; Linux and macOS packaging had passed; Windows native application packaging was still running.

Re-query the exact commit's workflow runs before release. Do not infer success from earlier candidate commits or individual completed jobs.

### Latest production smoke regression guard — 2026-12-13

Candidate commit `e11f1fc5a9ac111c2caf9a15f8c99471d1eb30c3` adds assertions that the production smoke regression test requires both ODEI API liveness and readiness checks and rejects the former missing-API pass condition. Exact-head API CI and security workflow runs were still in progress at the latest inspection; completed web, MongoDB integration, Ubuntu Python matrix, Windows Python 3.12, smoke-script and dependency/secret-audit jobs were successful. Do not treat the candidate as fully green until CodeQL and the remaining Windows Python job complete.

### Live authenticated lifecycle acceptance

**Status: NOT ACCEPTED.** The mocked ODID browser journey is a frontend integration test only; it intercepts the issuer, token endpoint, API, companion and model endpoints. It does not demonstrate a real ODID sign-in, production token validation, a live provider request, or an authenticated execution-worker lifecycle.

The release remains blocked until an independently reviewed, deployment-backed run records redacted evidence for: real ODID PKCE login and API JWT verification; tenant-scoped durable conversation create/reload/resume; Ask/Plan/Agent/Debug and provider routing; snapshot-bound owner approval; dispatch to a deployed isolated OCI worker; test-engineer artifact receipts; same-task/snapshot reviewer findings; owner-approved repair proposal; re-verification; append-only audit evidence; cancellation; lease expiry; worker restart/recovery; and cross-tenant denial.

The currently inspected frontend Vercel configuration still lacks the production API origin and complete public ODID client configuration. The API/worker deployment, real ODID trust settings, OCI worker host, approved immutable execution profiles, provider credentials and safe MongoDB credential rotation remain external provisioning/acceptance gates. Do not fill these with placeholders, expose server-side secrets through `VITE_*`, or connect the unrelated Zuri OS API as a substitute.

**Decision remains NO-GO for full product production use.** CI success and feature-branch integration are necessary but not sufficient for production acceptance.


**Assessment date:** 2026-11-29  
**External deployment evidence last reported:** 2026-11-23 (current live status unverified)
**Assessed main baseline:** `1fdaaa2405682ad7839773e3aecbbc0f60349de8`  
**Decision:** **NO-GO for full product production use.** The ODEI web shell was reported deployed on Vercel with `/odeistudio` host rewrites in a 2026-11-23 snapshot; the live deployment has not been independently reverified on 2026-11-29. The API, production identity, database, secret management, hardened workers, staging acceptance, and operational recovery have not been demonstrated. A working static frontend URL is not an accepted production platform.

## Verified repository and provider evidence

- PR [#74](https://github.com/helloinnovators1/odeistudio/pull/74) is merged with MAC/MAD governance and security remediation.
- PR [#76](https://github.com/helloinnovators1/odeistudio/pull/76) is merged with the provider matrix and evidence-based production readiness gates.
- PR [#80](https://github.com/helloinnovators1/odeistudio/pull/80) added the non-root API container, production HTTPX dependency, Vercel/Vite configuration, initial `VITE_BASE_PATH` support and container smoke CI. PR [#81](https://github.com/helloinnovators1/odeistudio/pull/81) then fixed the Vite TypeScript build regression and was merged at `ee1d18e686c8aeca48084f2ad5757388f90f8e02`.
- PR #81 exact-head API CI [45114676030](https://github.com/helloinnovators1/odeistudio/actions/runs/45114676030) passed all six jobs, including Windows Python 3.10/3.12, Ubuntu Python 3.10/3.12, web tests/build and MongoDB integration. Its exact-head Security Scanning [45114676028](https://github.com/helloinnovators1/odeistudio/actions/runs/45114676028) passed all four jobs. API container build/smoke [45113905870](https://github.com/helloinnovators1/odeistudio/actions/runs/45113905870) passed. These are PR-head checks; they are not evidence of a production deployment or post-merge run.
- PR [#82](https://github.com/helloinnovators1/odeistudio/pull/82) merged at the assessed main commit and reconciles this readiness record with the verified repository/Vercel deployment blockers. It is documentation-only and adds no production deployment, infrastructure provisioning or browser acceptance.
- PR #80's initial API CI exposed a Vite TypeScript error from direct `process.env` use. PR #81 replaced this with Vite `loadEnv`, tested both root and `/odeistudio/` builds, and was merged on 2026-11-23 at `ee1d18e686c8aeca48084f2ad5757388f90f8e02`.
- The container runs as UID/GID 10001, with a read-only filesystem, dropped capabilities, bounded resources, successful liveness and fail-closed readiness when MongoDB is absent. This proves container behavior, not production readiness.
- The separate Vercel project `odeistudio` (`prj_NWP3i6HFCJb7UKpbyy79lWOPqnUd`) is now connected to `helloinnovators1/odeistudio`, with production alias `odeistudio.vercel.app`, Vite framework, Node 22 and `VITE_BASE_PATH=/odeistudio/`. Production deployment `dpl_BW8C1zJAJPve2NXeRpxSXDGe5Gc2` is READY at commit `1fdaaa2405682ad7839773e3aecbbc0f60349de8`.
- The public host `https://zurios.vercel.app/odeistudio` returns the ODEI HTML shell and its current JavaScript/CSS assets. The host root still returns the Zuri OS HTML shell. The existing ZURIOS project and SSO settings must not be overwritten or disabled.
- **Vercel configuration rechecked 2026-12-12 (values not decrypted):** the Vite `odeistudio` project has four environment-variable entries: `MONGODB_URI` (Secret, targets production/preview/development; value not retrieved), `MONGODB_DATABASE=odei_studio` (all targets), `VITE_ODID_REDIRECT_URI=https://odeistudio.vercel.app/auth/callback` (production only), and `VITE_BASE_PATH=/odeistudio/` (all targets). It still lacks `VITE_ODEI_API_BASE_URL`, `VITE_ODID_ISSUER`, `VITE_ODID_CLIENT_ID`, `VITE_ODID_API_RESOURCE`, and `VITE_ODID_SCOPES`. It also has no `EXECUTION_PROFILES_JSON` or `NEXUS_CAPABILITY_PROFILES_JSON` entries. The Vercel project is configured as a Vite static frontend; its environment listing is not evidence of a deployed FastAPI API or execution worker. No separate Vercel project matching `odei` other than `odeistudio` was returned. The separate `zurios-api` project is not assumed to be ODEI's API and must not be wired into ODEI without verified ownership and API contract.
- A direct request to `/odeistudio/api/v1/health/live` now returns HTTP 404 with a plain-text Vercel NOT_FOUND response, not the SPA HTML. PR #95 excludes `/api/*` from the frontend fallback. This is an intentional fail-closed result until a dedicated ODEI API origin is deployed and explicitly routed. The live API health endpoint is not yet operational.
- Live smoke evidence on 2026-11-23: `https://zurios.vercel.app/odeistudio` returns HTTP 200 and references `/odeistudio/assets/index-Bn6UXHJR.js` and `/odeistudio/assets/index-DHHSUk2o.css`; `/odeistudio/nexus` returns the ODEI SPA shell; `/odeistudio/api/v1/health/live` and a deliberately missing asset return 404; `https://zurios.vercel.app/` still returns the Zuri OS shell. A repeatable scheduled/manual smoke workflow is being added in PR #97. The static frontend deployment does not prove authenticated NEXUS, database persistence, model execution, MAC/MAD provider operations or agent execution are operational. Production identity, transaction-capable MongoDB, managed secrets/KMS, hardened worker fleet, staging acceptance, backup restoration, target-device acceptance and rollback drills remain unverified. Full product production remains NO-GO.



### NEXUS API and worker deployment verification — 2026-12-12

The Vercel project was queried without decrypting any environment values. The frontend project contains no API origin, no complete ODID public-client configuration, and no digest-pinned execution profile or capability mapping. The repository's API environment template leaves `EXECUTION_PROFILES_JSON` and `NEXUS_CAPABILITY_PROFILES_JSON` empty by default. Therefore the local/cloud Agent code and durable worker continuation primitives remain repository implementations; they are not evidence of a running authenticated API or a production worker fleet. Do not fill these variables with placeholder values: deployment requires a separately selected API/worker host, real OIDC trust configuration, a transaction-capable database connection, immutable profile image digests, and security-reviewed capability-to-profile mappings. The static Vercel frontend must not receive the worker's execution-profile configuration or MongoDB credentials through any `VITE_*` variable.

## Provider landscape

See the [Multi-provider Hosting, Domain and Infrastructure Deployment Matrix](PROVIDER_DEPLOYMENT_MATRIX.md) for the end-to-end provider roles and acceptance gates covering Namecheap, Bluehost, Vercel, API hosting, worker hosting, MongoDB, object storage, secrets/KMS, identity, email, DNS, TLS, observability and safe cutover. It distinguishes registrar/DNS services from application hosting and does not assume that a vendor API integration exists.

## Release-blocking gates

A gate is complete only when its evidence is attached to the release record and independently reviewed. Do not mark a gate complete from a configuration example, unit test, CI pass, or code path alone.

### 1. Identity and access

- [ ] Register the production ODID issuer, client IDs, exact callback URLs, scopes, audience/resource and JWKS endpoint.
- [ ] Verify PKCE S256, state/nonce handling, callback error paths, token expiry/refresh/revocation and key rotation against the real identity provider.
- [ ] Configure API `AUTH_ISSUER`, `AUTH_AUDIENCE`, `AUTH_JWKS_URL`, `AUTH_ALLOWED_CLIENT_IDS`; prove invalid issuer/audience/client, expired token, unknown key and JWKS outage fail closed.
- [ ] Provision and review organization/project memberships and privileged operator identities; require MFA for privileged access.
- [ ] Configure exact HTTPS `CORS_ALLOWED_ORIGINS`; verify production browser origin, cookies/token handling, security headers, rate limits and abuse controls.
- [ ] Exercise cross-tenant denial and role boundaries with at least two real test tenants.

### 2. Database and data protection

- [ ] Provision production MongoDB replica set or sharded cluster with TLS, private network access, least-privilege application identity and encrypted storage.
- [ ] Verify `MONGODB_URI` and `MONGODB_DATABASE` injection from the deployment secret manager; never put credentials in source, images, build args or browser variables.
- [ ] Run migrations/index initialization against a production-like restored copy; capture before/after counts and validation output.
- [ ] Verify task/audit transaction behavior, unique indexes, connection-pool/timeouts and failure behavior under primary stepdown/network interruption.
- [ ] Define retention, deletion, export, data residency and tenant offboarding procedures.
- [ ] Configure automated encrypted backups and point-in-time recovery; restore into an isolated environment and record measured RPO/RTO.

### 3. Secrets and cryptographic material

- [ ] Treat the database credential previously disclosed in project setup material as compromised until rotated. Rotate it at the source, revoke the old credential, inspect access logs and record the rotation evidence.
- [ ] Select and integrate a real managed secret manager/KMS. Validate workload identity, least privilege, secret versioning, rotation, revocation and outage behavior.
- [ ] Configure MAC provider and secret-resolver factories only from deployment-owned exact allowlists; prove unknown, malformed, duplicate and unapproved references fail closed.
- [ ] Generate and store patch-approval signing keys in an approved secret boundary; document key ID rollover, revocation and recovery. Never export private keys to client devices.
- [ ] Keep MAD metrics credentials server-side, high entropy, rotated and restricted by network policy; verify unauthorized requests are rejected.
- [ ] Scan container images, release artifacts, logs, traces and browser bundles for credentials and sensitive configuration.

### 4. API and web deployment

- [ ] Choose and document supported hosting/runtime targets, regions, DNS/TLS, ingress, WAF, request/body limits, timeouts and autoscaling.
- [ ] Build reproducible immutable API and web artifacts from the exact reviewed commit; pin base images by digest and generate an SBOM/provenance record.
- [ ] Run the API as non-root with read-only root filesystem where possible, dropped capabilities, bounded resources and graceful shutdown.
- [ ] Configure production environment variables from a secret manager; validate startup fails safely when mandatory configuration is absent or malformed.
- [ ] Confirm production docs are disabled, debug/dev routes are absent, error responses are non-sensitive, and CORS contains only exact approved origins.
- [ ] Verify liveness and readiness through the real load balancer; readiness must remain 503 until the transaction-capable database is available.
- [ ] Verify frontend API origin, ODID redirect URI and CSP/security headers in the built artifact, not only in local development.
- [ ] Exercise rolling deployment, old/new compatibility, drain behavior, startup failure and rollback on the target platform.

### 5. Execution worker and hostile-code isolation

- [ ] Provision a dedicated Linux worker pool separate from API/web hosts.
- [ ] Use rootless OCI execution plus a stronger hostile multi-tenant isolation boundary (gVisor, Kata Containers, microVM or equivalent); document the threat model and residual risk.
- [ ] Pin verified immutable runtime image digests; prohibit mutable tags in production.
- [ ] Ensure no host, cloud, database, source-control or production credentials enter jobs or containers.
- [ ] Enforce default-deny network egress, filesystem boundaries, non-root UID, seccomp/AppArmor/SELinux policy, PID/memory/CPU/disk/time quotas and bounded output/artifacts.
- [ ] Validate archive traversal, symlink/hardlink, decompression bomb, oversized artifact, malware/content policy and workspace snapshot limits.
- [ ] Test worker crash/restart, lease expiry, duplicate delivery, idempotent provider retry, cancellation races, timeout, cleanup and orphan artifact handling.
- [ ] Demonstrate queue backpressure, worker capacity limits, drain/maintenance mode and emergency execution kill switch.

### 6. MAC/MAD governance and audit

- [ ] Configure separate production requester, approver and operator identities; prove no self-approval and least-privilege access.
- [ ] Connect and test real provider adapters and secret manager adapters; test provider idempotency, timeout, cancellation, partial failure and reconciliation.
- [ ] Run MAC schema migration in staging, validate revision history and execute a tested rollback/recovery procedure.
- [ ] Verify latest-revision-only submit/approve/promote behavior and stale revision rejection against the deployed database.
- [ ] Enforce append-only audit storage permissions at the database level; test that update/delete are denied to application identities.
- [ ] Test audit failure atomicity for every privileged state transition; reconcile any remaining non-transactional conversation/proposal audit paths.
- [ ] Verify MAD telemetry, alert deduplication, incident acknowledge/assign/resolve/reopen, delivery integrations, retention and access control.

### 7. Browser, accessibility and device acceptance

- [ ] Complete authenticated browser E2E for ODID PKCE success/error, organization/project switching, conversation create/load/send/stream/cancel/delete, task approval, execution consent, artifacts, patch lifecycle, companion pairing and MAC/MAD authorization denial.
- [ ] Complete keyboard-only navigation, focus visibility/restoration, dialogs, accessible names/roles/live regions and automated axe (or equivalent) checks.
- [ ] Add deterministic screenshots at mobile/tablet/desktop breakpoints and review visual diffs.
- [ ] Validate companion install, update, signing, pairing, revocation and recovery on the actual supported Windows 10 build 18362.1256 device; CI Windows runners are not a substitute.
- [ ] Validate Chrome loopback Local Network Access permission and HTTPS browser-origin requirements on supported browsers.

### 8. Observability and incident operations

- [ ] Centralize structured logs, traces and metrics with request/correlation IDs and strict secret/PII redaction.
- [ ] Define SLOs and alert thresholds for API availability/latency, auth failures, MongoDB health/replication, queue age, worker failures, execution timeouts, artifact errors and provider failures.
- [ ] Configure paging/on-call ownership, escalation, incident severity, status communications and runbooks.
- [ ] Test credential compromise, tenant isolation incident, malicious execution, provider outage, database outage/data loss and key compromise tabletop scenarios.
- [ ] Verify log/metric access controls, retention, export controls and auditability.

### 9. Release governance and rollback

- [ ] Protect `main`: require independent approving review, dismiss stale approvals, require current CI/security checks, require conversation resolution, and block force pushes/direct pushes.
- [ ] Keep browser E2E/accessibility/visual regression as required checks after issue #64 is implemented.
- [ ] Produce a release manifest containing commit, artifact digests, SBOM, test evidence, migration version, configuration version and approvers.
- [ ] Deploy to staging first; run migration, smoke, tenant isolation, execution safety, browser E2E and rollback tests against production-like services.
- [ ] Obtain explicit release approval and a documented change window.
- [ ] Use canary/rolling rollout with abort thresholds and tested rollback; verify data/schema compatibility before rolling back application code.
- [ ] Record post-deploy smoke results, dashboards, error budget and operator sign-off.

## Configuration inventory (API)

The names below are defined by the current API settings model. Supply values only through the deployment platform or managed secret manager; this document intentionally contains no secret values.

| Setting | Purpose | Production gate |
|---|---|---|
| `ENVIRONMENT` | Runtime environment | Set to `production`; verify docs disabled |
| `MONGODB_URI` | MongoDB connection | Secret manager; TLS/private endpoint; replica set/sharded |
| `MONGODB_DATABASE` | Database name | Explicitly provisioned and least-privilege |
| `AUTH_ISSUER` | ODID issuer | Exact HTTPS issuer |
| `AUTH_AUDIENCE` | API audience/resource | Exact production audience |
| `AUTH_JWKS_URL` | Signing keys | HTTPS, monitored rotation |
| `AUTH_ALLOWED_CLIENT_IDS` | Client allowlist | Explicit production client IDs |
| `CORS_ALLOWED_ORIGINS` | Browser origins | Exact HTTPS origins only |
| `OPENAI_API_KEY`, `OPENAI_MODEL` | Model provider | Server-side secret and approved model |
| `MAD_METRICS_TOKEN` | Internal metrics | 32+ ASCII chars; secret manager + network policy |
| `PATCH_APPROVAL_ISSUER`, `PATCH_APPROVAL_KEY_ID`, `PATCH_APPROVAL_PRIVATE_KEY_B64` | Signed companion approval | Configure all together; private key protected and rotated |
| `MAC_PLATFORM_OPERATORS_JSON` | MAC operator registry | Deployment-owned identity/permission review |
| `MAC_PROVIDER_FACTORY_ALLOWLIST_JSON` | Provider factories | Exact reviewed factory references only |
| `MAC_SECRET_RESOLVER_FACTORY_ALLOWLIST_JSON` | Secret resolver factories | Exact reviewed factory references only |
| `EXECUTION_PROFILES_JSON`, `EXECUTION_RUNTIME_PATH`, `EXECUTION_WORKSPACE_ROOT`, `EXECUTION_WORKER_ID` | Worker runtime | Worker-only deployment; immutable images and sandbox policy |

Confirm any additional settings in the exact release commit's `apps/api/odei_api/config.py` and worker entrypoint before rollout. Do not assume this table is an exhaustive schema for external provider integrations.

## Operational commands and acceptance

- API liveness: `GET /api/v1/health/live` — process alive only; not a readiness signal.
- API readiness: `GET /api/v1/health/ready` — requires reachable MongoDB and transaction-capable topology.
- Internal MAD metrics: `GET /api/v1/internal/mad/execution-metrics` — requires `X-ODEI-MAD-Token` and should additionally be network-restricted.
- Authenticated MAD metrics: `GET /api/v1/mad/execution-metrics` — requires verified identity and operator permission.

A release is **GO** only when every release-blocking gate above has an evidence link, an owner and an approval. Until then, keep production traffic disabled and use isolated development/staging environments with synthetic data.
