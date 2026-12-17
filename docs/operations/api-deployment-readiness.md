# ODEI API deployment readiness and acceptance

**Status checked:** 2026-12-17  
**Project:** Vercel `odeistudio-api`  
**Repository:** `helloinnovators1/odeistudio`

## Observed deployment state

The Vercel project exists and has a verified custom `vercel.app` domain. Its latest deployment was `READY`, but the deployment target was `null` (preview/non-production); the project metadata also reported `live: false`.

The public health endpoints were tested against `https://odeistudio-api.vercel.app`:

| Check | Observed result | Meaning |
|---|---|---|
| `GET /api/v1/health/live` | HTTP 200, `{"status":"alive"}` | Process is running |
| `GET /api/v1/health/ready` | HTTP 503, `mongodb: not_configured` | Service is not ready |

The visible Vercel environment-variable inventory contained `MONGODB_DATABASE` and `CORS_ALLOWED_ORIGINS`; it did not contain `MONGODB_URI` or the OIDC settings. The inventory reported no hidden production variables. No secret values were requested or read.

**Conclusion: API deployment is reachable, but the API is not operationally ready. Do not promote it or mark NEXUS production-ready.**

## Required server-side configuration

Configure these in the Vercel project environment settings, using the correct target(s), and keep secret values server-side:

| Variable | Requirement |
|---|---|
| `MONGODB_URI` | Required secret: Atlas connection URI for the intended ODEI database. Must connect to a replica set or sharded cluster because the API uses transactions. |
| `MONGODB_DATABASE` | `odei_studio` (already present in the observed inventory) |
| `AUTH_ISSUER` | Exact HTTPS issuer that signs ODEI access tokens |
| `AUTH_AUDIENCE` | Exact API audience/resource identifier |
| `AUTH_JWKS_URL` | HTTPS JWKS endpoint for the issuer |
| `AUTH_ALLOWED_CLIENT_IDS` | Comma-separated allowlist of registered client IDs |
| `CORS_ALLOWED_ORIGINS` | Exact registered browser origins; no wildcard |

Optional integrations must be configured only when their credentials and policies are ready: `NEXUS_MODELS_JSON` / provider API keys, `NEXUS_MCP_SERVERS_JSON`, GitHub App credentials, patch-approval signing keys, `MAC_PLATFORM_OPERATORS_JSON`, and `MAD_METRICS_TOKEN`. Do not create placeholder secrets or put credentials in browser-visible `VITE_*` variables.

Before setting production values, verify the Atlas database user has least-privilege permissions and the intended cluster supports transactions. Do not broaden network access or reuse an administrative credential merely to make readiness green.

## Acceptance sequence

1. Configure the server-only database URI in the Vercel project; do not paste it into GitHub issues, PRs, chat, or logs.
2. Configure OIDC issuer, audience, JWKS URL and allowed client IDs from the actual ODID registration. Do not guess identifiers or use a development issuer in production.
3. Confirm CORS contains only the real deployed ODEI Studio origins.
4. Redeploy the API to the intended environment.
5. Run `API_BASE_URL=https://odeistudio-api.vercel.app bash scripts/smoke-odei-api.sh`.
6. Run authenticated acceptance with a short-lived access token: `AUTH_BEARER_TOKEN='<short-lived token>' API_BASE_URL='https://<intended-api-host>' bash scripts/smoke-odei-api.sh`. Never print or persist the token.
7. Exercise a staging NEXUS lifecycle: create conversation, create plan, request approval, dispatch an authorized step, persist events/artifacts, execute tests, verify results, recover after worker restart, and confirm tenant isolation.
8. Promote only after production target, health readiness, OIDC, database transaction, worker and end-to-end acceptance evidence are all recorded.

## Repeatable smoke test

`scripts/smoke-odei-api.sh` checks liveness and strict readiness. It optionally checks `/api/v1/auth/me` with a caller-supplied short-lived bearer token. It intentionally fails on readiness HTTP 503; liveness alone is not sufficient.

## Security and release guardrails

- Never retrieve, display, or commit secret values to prove they exist.
- A Vercel `READY` deployment means the build/deployment completed; it does not mean the API is healthy or production-targeted.
- A 200 liveness response is not database readiness.
- A 200 readiness response is necessary but not sufficient for full NEXUS production acceptance.
- Keep production NO-GO until authenticated end-to-end lifecycle, worker recovery, transaction semantics, tenant isolation, and rollback evidence pass.
