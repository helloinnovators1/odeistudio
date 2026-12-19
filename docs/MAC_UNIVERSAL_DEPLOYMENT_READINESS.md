# MAC Universal Deployment Readiness and Provider Control Plane

**Status:** implementation contract and dependency-ordered delivery plan. This document does not claim that every provider adapter or deployment operation is already implemented.

## Product decision

The Master Admin Console (MAC) is the single ODEI ecosystem control plane for deployment readiness and infrastructure operations. It must support Vercel, Namecheap, Bluehost, and additional hosting, registrar, DNS, cloud, storage, secret-management, and observability providers through capability-aware adapters.

A provider account is **not required** to use the readiness planner. ODEI must be able to inspect the repository, build artifacts, runtime requirements, environment-variable *names and classifications*, deployment topology, health checks, and release gates while all external accounts are disconnected. Connecting an account unlocks only the capabilities that the provider, product, plan, credentials, and granted scopes actually support.

This supersedes the earlier product boundary that kept Vercel outside MAC. Vercel remains a distinct adapter and authorization boundary, but its status, project mapping, deployments, environment metadata, domains, and supported actions are surfaced and governed through MAC. It must not be conflated with the generic hosting adapters.

## Required user experience

MAC exposes one deployment workspace with:

1. **Ecosystem readiness overview** — repository/build health, service inventory, deployment topology, missing configuration, provider connection state, blockers, risk, estimated cost inputs (only when supported), and evidence timestamps.
2. **Provider catalogue** — discoverable provider cards, supported product roles, capability matrix, authentication method, required scopes, regional/plan constraints, and disconnected/connected/degraded/revoked states.
3. **Credentialless planning** — create a deployment target and run preflight without account credentials; show exact missing account, domain, region, secret reference, network, and approval dependencies.
4. **Connection onboarding** — OAuth/delegated authorization or scoped API tokens where supported; validate credentials server-side, discover accounts/resources, test permissions, and store only a vault reference plus non-secret metadata.
5. **Deployment topology** — map frontend, API, NEXUS workers, MAC deployment worker, database, object/artifact storage, secrets/KMS, identity, DNS/TLS, observability, and backups independently.
6. **Environment and secret binding** — map approved MAC environment revisions to service/target/provider; validate required keys and resolve `secret://` references only inside the isolated deployment worker.
7. **Plan / preview / approval / apply** — generate a deterministic change plan, display exact provider actions and impact, require explicit approval, then apply with idempotency and lease fencing.
8. **Verification and rollback** — check provider state, deployed artifact identity, readiness/liveness, TLS, route and authenticated smoke tests; retain rollback target and evidence.
9. **Drift and operations** — compare desired and observed state, surface drift and provider API failures, support safe reconciliation, audit all privileged actions, and feed measured telemetry to MAD.

The UI must label every action as `available`, `requires_connection`, `requires_scope`, `unsupported`, `blocked_by_policy`, or `ready`. Never display a disconnected provider as connected or imply that a plan has changed infrastructure.

## Provider model

Provider identity and capability are separate. A single vendor may provide several roles, and the same role may be supplied by different vendors.

| Provider / adapter | Roles | Credentialless behavior | Connected behavior (only when supported) |
|---|---|---|---|
| Vercel | Frontend hosting, project/deployment metadata, domains, environment metadata | Validate repo build config, output paths, base path, environment-key inventory, API route mapping and release gates | Inspect projects/deployments; manage supported project settings, environment variables, domains, deployment/rollback operations with exact team/project scope |
| Namecheap | Registrar, DNS | Validate domain inventory, required records, TTL/CAA/DNSSEC/email-preservation plan | Domain search/registration/renewal/transfer and DNS operations exposed by the account's actual API permissions |
| Bluehost | Hosting, domain products; sometimes cPanel/WHM-backed hosting | Classify product/plan requirements and mark unsupported runtime needs | Use documented account APIs where available; otherwise use a separately approved cPanel/WHM adapter for accounts that expose it. Never assume a universal Bluehost hosting API |
| cPanel / WHM | Hosting control panel | Check runtime requirements and identify required UAPI/WHM capabilities | Manage only explicitly granted account/server operations; not equivalent to registrar ownership or full host billing access |
| DigitalOcean | App hosting, compute, Kubernetes, database, DNS | Validate deployment artifacts and resource topology | Deploy/manage resources, domains/DNS and health where supported by exact scopes |
| AWS | Compute, container hosting, storage, networking, DNS, secrets/KMS | Produce service-specific infrastructure plan and IAM policy requirements | Use role federation/temporary credentials and service-specific adapters; never require root credentials |
| Google Cloud | Compute, Cloud Run, GKE, storage, DNS, secrets/KMS | Produce service-specific plan and workload identity requirements | Use service accounts/workload identity and narrowly scoped product adapters |
| Cloudflare | DNS, edge, TLS, WAF, security | Validate zone and record plan | Manage only supported zone/record/security capabilities and account-plan features |
| Render / Fly.io / Railway / Azure | API and worker hosting candidates | Validate OCI/runtime/network/streaming/worker fit | Add independent adapters only after official API, scopes, idempotency, health and rollback behavior are verified |
| Other providers | Extensible | Display capability requirements and unsupported gaps | Must implement the common adapter contract and pass provider conformance tests before activation |

A provider catalogue entry is not a working adapter. Capability claims must be evidence-backed and scoped to the actual provider product and account plan.

## Canonical internal model

Persist non-secret metadata in MongoDB using tenant/platform-scoped records:

- `ProviderDefinition`: stable provider key, display metadata, adapter version, supported roles, capability descriptors, documentation references and conformance status.
- `ProviderConnection`: provider key, tenant/platform scope, account/resource identifiers, connection state, granted scopes, vault secret reference, validation timestamp, health and revocation metadata. Never persist raw credentials.
- `DeploymentTarget`: service, environment, provider connection reference (optional for planned targets), region, runtime, build artifact, domain mappings, network profile, resource profile and desired revision.
- `DeploymentPlan`: immutable plan ID, source commit, artifact digest, target, required inputs, capability checks, normalized operations, risk classification, estimated cost data (nullable), and preflight evidence.
- `DeploymentApproval`: exact plan digest, principal, project/environment binding, expiry, approval policy and one-use consumption state.
- `DeploymentAttempt`: existing durable attempt ledger plus plan digest, provider request IDs, artifact digest, observed result, verification evidence, rollback reference and sanitized failure classification.
- `DeploymentDrift`: desired/observed difference, severity, source evidence and remediation plan.

Use unique indexes for provider/account/tenant identity and idempotency. Mutations and success audit records must share a MongoDB transaction. Secret values never enter these records, API responses, logs, traces, model context, or audit metadata.

## Readiness engine

Readiness is a deterministic evaluation, not a provider login check. It has two layers:

### A. Offline / disconnected preflight

Can run with no connected provider account. Inputs include the repository commit, build manifests, Dockerfile/OCI metadata, service declarations, environment-key schema (names only), domain inventory supplied by the operator, and selected deployment topology.

Evaluate:
- build/test/security evidence for the exact source commit;
- frontend output, base path, asset routing and API origin separation;
- API runtime, port, health endpoints, streaming and graceful shutdown;
- worker separation, OCI isolation, resource limits, restricted egress and lease recovery;
- database transaction topology, TLS/private-network assumptions, backup/PITR and restore evidence;
- identity issuer/audience/JWKS/client/callback/scope prerequisites;
- secret references, KMS/workload identity and rotation prerequisites;
- DNS/TLS/CAA/DNSSEC/MX/SPF/DKIM/DMARC preservation;
- observability, alerting, SLO and incident runbooks;
- staging, canary, rollback, restore and authenticated E2E evidence.

Return `ready`, `blocked`, or `unknown` per gate, with evidence source, timestamp, confidence and remediation. Unknown is not pass. Offline readiness must not fabricate live provider values, prices, DNS state, account ownership, regions, credentials or service availability.

### B. Connected provider validation

After authorization, validate the actual account and target:
- provider identity and account/resource ownership;
- exact granted scopes and permission boundaries;
- resource discovery and supported capabilities;
- target region/plan and runtime compatibility;
- secret-reference access without returning secret values;
- deployment API idempotency and request status;
- health, domain, TLS and rollback capabilities.

A successful credential validation is not deployment readiness. A provider connection can be healthy while a specific target remains blocked.

## Normalized adapter contract

Every adapter must declare capabilities before it exposes operations:

- `connect`, `validate_connection`, `disconnect`, `list_accounts`, `list_resources`;
- `inspect_target`, `plan_deployment`, `apply_deployment`, `get_deployment`, `verify_deployment`, `rollback_deployment`;
- `list_environment_metadata`, `sync_environment_references` (never return secret values);
- `list_domains`, `inspect_dns`, `plan_dns_changes`, `apply_dns_changes`, `verify_tls`;
- `get_logs`, `get_metrics`, `get_limits`, `get_cost_estimate` only where provider APIs actually support them.

Each operation returns a normalized result containing status, provider/resource identifiers, request ID, idempotency reference, timestamps, bounded sanitized evidence, and explicit unsupported/permission errors. Adapter methods must not silently emulate unsupported features.

Provider adapter conformance tests must cover authentication, scope denial, rate limits, retry-after, timeouts, ambiguous outcomes, duplicate idempotency keys, lease loss, secret redaction, drift, partial success, health failure and rollback failure.

## Security and execution rules

- MAC is the configuration and governance authority; MAD reads measured state and does not independently mutate it.
- Provider credentials are obtained through user-authorized connection flows. Never ask users to paste account passwords into chat or store them in browser storage.
- Store credentials in a KMS-backed vault or supported external secret manager; MongoDB stores only opaque references and metadata.
- Prefer OAuth/workload identity and short-lived scoped tokens. If a provider only offers long-lived tokens, require least privilege, expiry/rotation policy, revocation instructions and an explicit risk label.
- Keep Vercel's adapter separate from Namecheap/Bluehost/cloud adapters while surfacing all of them in MAC.
- Deployment worker runs separately from public API and NEXUS untrusted-code workers. Use immutable worker images, default-deny egress, per-provider allowlists, resource limits, lease fencing and cancellation.
- Never let NEXUS directly invoke privileged provider writes. NEXUS can draft a plan; MAC policy and approval authorize the deployment worker.
- Production changes require exact plan digest approval, independent approver where policy requires, one-use consumption, idempotency, provider-state verification and audit.
- Destructive actions (domain transfer, DNS deletion, database deletion, resource destruction, credential revocation) require explicit target display and stronger approval.
- Do not automatically create paid resources or incur charges. Show price/plan/region only when provider returns authoritative current data; require approval before billable provisioning.
- Preserve email and domain verification records during DNS changes. Never replace nameservers without exporting and validating the complete zone.
- No secret is ever included in frontend `VITE_*` variables, source control, container layers, build logs or agent prompts.

## API and lifecycle milestones

1. **Catalogue + offline preflight:** provider definitions, capability/status taxonomy, topology inventory, deterministic readiness report and tests; no external credentials required.
2. **Connection registry:** tenant-scoped connection metadata, vault references, server-side credential validation, account discovery, revoke/disconnect and audit.
3. **Target + plan:** bind a service/environment to provider target; deterministic plan and exact diff; cost and unsupported-capability handling.
4. **Approval + worker wiring:** consume approved plan digest; connect the existing durable MAC deployment-attempt ledger and lease-based worker to a dedicated service process.
5. **First provider adapters:** implement Vercel (separate adapter boundary) and Namecheap DNS/registrar surfaces; add cPanel/WHM only for validated accounts. Prioritize adapter conformance tests before additional providers.
6. **Verification + rollback:** provider health, HTTP/API readiness, DNS/TLS and artifact identity; implement provider-specific compensation only where the API supports it.
7. **Additional cloud/hosting adapters:** DigitalOcean, Cloudflare, AWS, Google Cloud and other providers in independently tested increments.
8. **MAD operations:** deployment telemetry, drift, spend, incidents, queue health, failed verification and rollback metrics.

## Acceptance criteria

- An operator can build a complete, evidence-backed deployment plan with every provider disconnected.
- Vercel, Namecheap, Bluehost and other providers appear in the same MAC catalogue with distinct roles and accurate capability/unsupported labels.
- A disconnected account never blocks offline planning, but all account-dependent gates remain visibly blocked or unknown.
- Provider connection never requires exposing a password/token in chat, UI readback, logs or MongoDB plaintext.
- The system can explain which provider/product/plan/API scope is required for each blocked action.
- A target cannot deploy until its source commit, artifact, environment revision, secret references, identity, database, network, worker and rollback requirements pass.
- Only the dedicated deployment worker can execute provider writes after policy approval; all operations are idempotent, fenced, audited and post-verified.
- A queued deployment attempt is never displayed as a successful deployment.
- MAD reflects measured provider state and timestamps, not optimistic UI state.
- Unit, API, MongoDB replica-set integration, provider contract, security and restart-recovery tests pass on the exact release commit.
- Production promotion remains blocked until real staging accounts and full rollback/restore/authenticated acceptance evidence are attached.

## Current implementation baseline and known gaps

The repository already has:
- MAC RBAC and append-only audit foundations;
- versioned environment revisions, author/approver separation, compare-and-set promotion and rollback drafts;
- secret-reference validation (not a production secret resolver);
- durable idempotent deployment attempts with worker leases and crash-recovery fencing;
- a provider-neutral worker orchestration class with injected secret resolver and provider adapter contracts;
- tests for the worker's secret handling, verification, missing adapters, timeouts and retry/idempotency behavior.

The repository does **not yet** establish:
- a complete provider catalogue/connection registry and UI;
- an offline readiness engine with persisted evidence and remediation;
- real provider adapters for Vercel, Namecheap, Bluehost/cPanel, or cloud hosts;
- a production KMS/external secret resolver;
- a running hardened MAC deployment-worker service;
- provider-specific health checks, rollback/compensation and drift reconciliation;
- end-to-end account connection, deployment, DNS/TLS and recovery acceptance.

These are separate delivery gates. Do not mark them complete because an interface, catalogue entry, mock, or queued attempt exists.
