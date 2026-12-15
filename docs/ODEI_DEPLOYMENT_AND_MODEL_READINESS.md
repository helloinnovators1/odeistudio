# ODEI Studio deployment and model infrastructure readiness

## Purpose and operating contract

ODEI is deployable as a multi-component product, not just a static website.
This readiness kit separates the web shell, authenticated API, durable
background workers, hostile-code execution workers, data services, identity,
secrets, queues and model providers. The manifest is the source of truth for
the component inventory; run the offline checker without connecting any
provider account:

```bash
python scripts/odei_readiness.py
python scripts/odei_readiness.py --provider vercel
python scripts/odei_readiness.py --provider namecheap-shared
python scripts/odei_readiness.py --provider bluehost-shared
python scripts/odei_readiness.py --provider namecheap-vps
python scripts/odei_readiness.py --provider bluehost-vps
python scripts/odei_readiness.py --provider docker-host
python scripts/odei_readiness.py --provider kubernetes
python scripts/odei_readiness.py --models
npm --prefix apps/web ci
npm --prefix apps/web run build
python scripts/package_odei_web.py --provider namecheap-shared --base-path /
python scripts/package_odei_web.py --provider bluehost-shared --base-path /
VITE_BASE_PATH=/odeistudio/ npm --prefix apps/web run build\npython scripts/package_odei_web.py --provider vercel --base-path /odeistudio/
```

The checker reads repository files only. It does not access credentials,
provider accounts, DNS, remote APIs or deployment endpoints. Its status
`packageable-not-publishable` means that a deployment target can be planned
and packaged without a connected account. Publishing, domain changes,
certificate issuance, secret injection and live acceptance remain gated on
explicitly connected and authorized services.

## Online autonomous operations (required product behavior)

ODEI's deployment and model infrastructure must operate online; offline
assessment is a planning fallback, not the product's final operating mode.
The online control plane is the MAC deployment service plus provider-specific
adapters running in the isolated MAC worker. The worker must never receive
browser-submitted credentials or load arbitrary model-selected Python modules.

### Online lifecycle

1. Discover provider accounts, products, regions, project/workspace identifiers,
   quotas and capabilities through authenticated provider APIs or OAuth grants.
2. Bind each connection to an owner, environment, provider, account/project,
   allowed scopes, credential reference and expiry/rotation metadata. Keep
   credential values in a server-side secret manager; browsers receive only
   connection IDs and redacted status.
3. Build an immutable deployment plan from the approved environment revision:
   source commit/artifact digest, target component, provider, region, environment
   variables by secret reference, DNS/TLS prerequisites, cost-impact summary,
   health checks and rollback strategy.
4. Run preflight validation and a dry run where the provider supports it.
   Require an authorized operator approval for production, billing changes,
   domain/nameserver changes, destructive actions and privilege expansion.
5. Enqueue an idempotent deployment attempt. The MAC worker resolves secrets
   just-in-time, executes only an allowlisted provider adapter, renews its
   lease, records a redacted receipt and verifies the deployment's live health.
6. Reconcile asynchronous provider states, rate limits, timeouts and ambiguous
   outcomes before retrying. Never create duplicate resources after a worker
   crash; adapters must implement provider-native idempotency or a reliable
   read-before-retry reconciliation strategy.
7. Monitor health and drift, emit audit/usage/alert events, and roll back only
   to a previously verified revision under the environment's approval policy.

### Online connection and execution security

- OAuth authorization-code/PKCE or provider-supported scoped tokens are
  preferred. Never request account passwords where scoped API access exists.
- A connection is `connected` only after authenticated identity and required
  capabilities have been probed. A saved token or successful HTTP 200 alone is
  not proof that deployment permissions exist.
- Enforce exact provider API origins, TLS, DNS/IP egress controls, response-size
  limits, timeouts, rate limits and redaction. Prevent SSRF through user-supplied
  endpoint URLs and redirects to private/link-local metadata services.
- Keep separate connections and credentials for development, staging and
  production. Never expose secrets in `VITE_*`, logs, prompts, artifacts or
  deployment receipts.
- The agent may autonomously plan, inspect, test, retry and verify within the
  granted capability envelope. It must not bypass explicit approvals for
  production promotion, billing, domain transfer, deletion or other irreversible
  operations.
- Disconnected accounts remain selectable for offline plan generation, but
  execution must stop at a typed `connection_required` state and resume from
  the saved plan once authorization is completed.

### Current implementation boundary

The MAC API already provides authenticated environment revisions, approvals,
promotion, rollback drafts and a durable idempotent deployment-attempt queue.
The MAC worker defines provider and secret-resolver contracts, lease heartbeats
and post-deployment verification. The first MAC Provider Connection Manager
slice is now implemented for Vercel: authenticated API routes, organization
membership checks, platform RBAC, encrypted multi-account credential records,
owner/environment/project binding, account and project discovery, redacted
connection inventory, health probes, credential rotation and revocation. It
does not implement OAuth/PKCE yet; the initial onboarding accepts a scoped
provider token over the authenticated API. Deployment permission is explicitly
reported as unverified until a real, approved deployment succeeds. The web
connection UI is now available in the MAC console for organization selection,
Vercel token onboarding, project binding, health checks, rotation and revocation.
OAuth/PKCE, a pre-deployment provider permission challenge, Namecheap/Bluehost
adapters, deployment preflight and continuous drift monitoring remain open.
Do not label a provider deployment-ready until those gates pass.

### First concrete online adapter: Vercel

`apps/api/odei_api/services/mac_provider_adapters.py` now contains a Vercel
Git-deployment adapter and a narrowly allowlisted environment secret resolver.
The adapter uses the fixed `https://api.vercel.com` origin, bearer authentication,
bounded response bodies/timeouts, no redirects, immutable Git commit references,
deployment metadata carrying the MAC idempotency key, pre-retry reconciliation
against recent project deployments, and a live `READY` state verification. It
also exposes `inspect_account()` for identity and project discovery. The
authenticated `/api/v1/mac/provider-connections/{environment}/vercel` endpoint
accepts a scoped token, verifies identity and visibility of the selected project,
and stores the token only as AES-256-GCM ciphertext in MongoDB. Records are bound
to the verified issuer/subject owner, organization, environment, Vercel account
and selected project. List, health, rotate and revoke endpoints return redacted
metadata only. The MAC console uses the active ODID access token and keeps the
provider token in component memory only until the authenticated API accepts it.
A connection is labelled `authenticated`, not deployment-ready;
`deployment_permission_verified` remains false until an approved deployment
has reached `READY`, after which the worker records the successful permission
verification against that exact organization/project/environment connection. Development and staging map to Vercel Preview; production
maps to Production.

To enable it on a MAC worker, configure the worker deployment (not the web
frontend) with these operator-owned settings:

```bash
ODEI_MAC_PROVIDER_FACTORY=odei_api.services.mac_provider_adapters:create_vercel_provider_factory
MAC_PROVIDER_FACTORY_ALLOWLIST_JSON='["odei_api.services.mac_provider_adapters:create_vercel_provider_factory"]'
ODEI_MAC_SECRET_RESOLVER_FACTORY=odei_api.services.mac_provider_adapters:create_environment_secret_resolver
MAC_SECRET_RESOLVER_FACTORY_ALLOWLIST_JSON='["odei_api.services.mac_provider_adapters:create_environment_secret_resolver"]'
MAC_PROVIDER_CONNECTION_ENCRYPTION_KEY_B64=<base64-encoded-32-byte-key-in-api-and-worker-secret-managers>
```

Generate the encryption key once with
`python -c "import base64,secrets; print(base64.b64encode(secrets.token_bytes(32)).decode())"`
and provision the same value to the API and MAC worker secret managers as
`MAC_PROVIDER_CONNECTION_ENCRYPTION_KEY_B64`. Keep it stable across restarts;
key rotation requires an explicit credential re-encryption migration. Do not
commit or paste the generated value into GitHub.

After creating an authenticated connection, the approved MAC environment
revision can reference its credential as
`api_token: secret://mac/provider-connections/{organization_id}/{connection_id}`
alongside `organization_id`, `provider_connection_id`, `project_id`,
`project_name`, `repository_id`, `git_ref`, and the immutable `commit_sha`;
`team_id` is optional. The worker re-resolves the credential for both deployment
and post-restart verification, and only marks deploy permission after a real
approved deployment verifies `READY`. The worker resolves that
reference only when the connection is active and matches the exact organization,
provider and environment. The legacy `secret://env/ODEI_VERCEL_TOKEN` remains
available for controlled migration. Never put the actual token in a revision,
browser setting, GitHub issue, log or deployment artifact.

This is the first online account-connection and deployment adapter slice, not
a claim that the user's account has been connected or that a deployment has
succeeded. The encryption key and worker/API deployments must be provisioned
and tested on the actual hosts. Pre-retry reconciliation searches the
provider's recent project deployment list for the ODEI marker; live acceptance
must still test provider consistency, concurrent lease expiry, team-scoped
access, deploy permissions, preview/production policy, and rollback. Namecheap, Bluehost, DNS
automation and the other hosting profiles still need their own adapters.

## Hosting provider profiles

| Provider profile | Suitable ODEI component | Offline readiness | Important boundary |
|---|---|---|---|
| Vercel | Vite static web frontend | Build/package profile | A Vercel static project is not the FastAPI API or persistent OCI worker fleet. Host API/workers separately unless a verified compatible runtime is provisioned. |
| Namecheap shared hosting | Static web frontend via file upload | Configuration profile + static bundle | Shared hosting is not the required FastAPI + durable worker + OCI runtime. |
| Namecheap VPS | API and persistent workers, subject to plan/runtime validation | Candidate profile; no account or plan inspected | Verify root access, supported container runtime, durable supervision, networking and isolated OCI execution before selection. |
| Bluehost shared hosting | Static web frontend via file upload | Configuration profile + static bundle | Shared hosting is not the required FastAPI + durable worker + OCI runtime. |
| Bluehost VPS | API and persistent workers, subject to plan/runtime validation | Candidate profile; no account or plan inspected | Verify root access, supported container runtime, durable supervision, networking and isolated OCI execution before selection. |
| Docker host | API and persistent workers | Container package profile | Operator must provision secure networking, storage, secrets, queue, database and OCI isolation. |
| Kubernetes | API and workers | Orchestrated container profile | Cluster policies, workload identity, network policies, storage and isolated execution runtime must be configured and tested. |

Namecheap and Bluehost are registrar/DNS providers as well as hosting brands;
domain registration, DNS, static file hosting and application runtime are
separate capabilities. A DNS account alone does not host ODEI. Shared hosting
may publish the static frontend, but cannot be represented as full NEXUS
production hosting. Do not upload API secrets or server configuration into
public web roots.

## Deployment artifact contract

- Web: `apps/web`, `npm ci && npm run build`, output `apps/web/dist`.
  Configure the correct `VITE_BASE_PATH` for root or subpath hosting and
  `VITE_ODEI_API_BASE_URL` only when a real API origin exists.
- API: `apps/api/Dockerfile`, port 8000, non-root runtime, liveness and
  fail-closed readiness endpoints.
- Workers: specialist and parallel workers require persistent supervision;
  execution workers require a dedicated OCI-capable isolated host. A static
  host or generic serverless function is not a substitute.
- Services: transaction-capable MongoDB, OIDC issuer/JWKS, server-side secret
  manager, durable queue and object storage/GridFS must be provisioned and
  tested independently.
- Security: never put `MONGODB_URI`, provider keys, OIDC server credentials,
  signing keys or worker profiles in `VITE_*`, browser bundles, Docker build
  args or public artifacts.

The static bundle builder writes a provider-labelled ZIP under `artifacts/deploy/`.
It rejects credential-like filenames, private-key/database-URI/token markers, symlinks,
empty builds and missing `index.html`. The bundle contains only public static assets
and a metadata/readme pair; it explicitly records that API, workers and secrets are
not included. Vercel can use Git integration or the static build output; Namecheap
and Bluehost shared-hosting profiles provide document-root upload instructions.
The tool does not connect or upload to those accounts.

The deployment manifest is intentionally credential-free. A disconnected
provider remains a valid planning target. No placeholders should be inserted
for production issuer, audience, API origin, keys, database or image digests.

## AI model/provider infrastructure matrix

NEXUS must separate model identity from provider transport and capabilities.
A model is enabled only after server-side credential resolution and a live
staging probe; UI visibility alone is not operational evidence.

| Provider/model family | Current adapter status | Readiness route | Required acceptance |
|---|---|---|---|
| OpenAI models | Native adapter | OpenAI Responses | Per-model auth, streaming, tool-schema and quota probe |
| Anthropic Claude | Native adapter | Anthropic Messages adapter | Streaming, tool-call translation, token limits and quota probe |
| OpenAI Responses-compatible custom models | Compatible transport adapter available | HTTPS endpoint; loopback HTTP only for local development | Contract probe for streaming, tool calls, structured arguments and cancellation |
| Ollama | Local desktop runtime exists | Local device runtime | Device acceptance, model discovery, streaming and offline behavior; not a cloud API adapter |
| vLLM, LM Studio, llama.cpp, LiteLLM | Compatible transport adapter available; provider validation pending | OpenAI Responses-compatible endpoint only | Compatibility probe and network/security review |
| DeepSeek, Groq, Together, Fireworks, Mistral, Azure OpenAI | Compatible transport adapter available; provider validation pending | Explicit compatible endpoint configuration only | Provider-specific auth, request/response, rate-limit and data handling probe |
| Google Gemini | Native adapter not implemented in this stack | No native route claimed | Implement and test a dedicated adapter before enabling |

“Custom model” means a model identifier and provider endpoint configured by the
operator; it does not imply automatic protocol compatibility. Do not label a
provider as supported merely because it offers an OpenAI-compatible SDK.
The server-side model route registry now accepts native OpenAI and Anthropic
routes plus OpenAI Responses-compatible routes for custom endpoints, DeepSeek,
Groq, Together, Fireworks, Mistral, Azure OpenAI, vLLM, LM Studio, llama.cpp
and LiteLLM. These compatible routes share a transport adapter; this is not a
claim of provider-native integration or successful live validation. Each model
still requires a provisioned server-side credential, exact endpoint configuration
and per-model staging probes before NEXUS may mark it operational.

### Capability dimensions to register and probe per model

- Request protocol and model identifier; server-side credential reference.
- Context and output token limits; supported input modalities.
- Streaming and cancellation behavior.
- Governed function/tool calling and optional-argument schema compatibility.
- Structured JSON output / schema adherence.
- Embeddings and reranking (separate capability; not implied by chat).
- Vision/audio input/output (separate capability; not implied by chat).
- Residency, retention/training controls and provider data processing terms.
- Rate limits, concurrency, cost accounting, per-tenant budgets and fallback policy.
- Health probe, timeout, retry policy, circuit breaker and provider outage behavior.

A capability is **unknown** until probed. Unsupported features must be hidden or
rejected by server policy, not optimistically passed to the model. Provider
fallback must preserve tenant authorization, consent, tool policy and data
handling constraints; never silently route private/local prompts to a cloud
provider.

## Release gates

- [ ] Build the static web artifact and verify root and subpath routing.
- [ ] Build API and worker images from the same reviewed immutable commit.
- [ ] Provision transaction-capable MongoDB and managed secrets; verify startup
  and readiness fail closed.
- [ ] Configure real ODID issuer, client, audience, callback and JWKS trust.
- [ ] Provision durable worker supervision and isolated OCI execution with
  default-deny egress.
- [ ] Configure a real model route using server-side credentials; run chat,
  streaming, tool, cancellation and quota probes for each model ID.
- [ ] Verify custom provider endpoints against SSRF/egress policy; only HTTPS
  public endpoints or explicitly approved loopback development targets.
- [ ] Verify privacy/retention settings and provider data handling.
- [ ] Run authenticated end-to-end plan → approval → execution → verification
  → repair proposal → approval → companion apply → re-test lifecycle.
- [ ] Capture deployment URL, commit, provider, region, config fingerprint,
  health evidence, rollback procedure and independent reviewer sign-off.

## Current status

This kit provides provider-neutral inventory, explicit hosting boundaries and
offline readiness reporting. It does **not** connect accounts, provision
infrastructure, add new model adapters, deploy production or make the NEXUS
authenticated lifecycle production-ready. Current native NEXUS model adapters
remain OpenAI, Anthropic and OpenAI Responses-compatible; other listed model
families are candidates pending compatibility checks or adapter work.
