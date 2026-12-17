# ODEI global infrastructure, model and autonomous-agent research

**Scope:** MAC infrastructure/deployment control plane, universal model infrastructure, and the NEXUS autonomous agent.  
**Repository:** `helloinnovators1/odeistudio`  
**Status date:** 2026-12-15

This document converts the global provider and open-source research into an implementation and acceptance contract. It is not a claim that disconnected accounts, model endpoints, DNS zones, worker hosts or production deployments are already live.

## 1. Architectural contract

The ecosystem is organized around three control domains with shared identity, policy, audit and readiness records.

1. **MAC (infrastructure control plane):** owns provider accounts, environment-scoped connections, resource discovery, secret references, deployment plans, deployment jobs, provider adapters, health/drift checks, rollback records and operator approvals.
2. **Universal model infrastructure:** owns the model/provider registry, adapter contracts, model capability profiles, credential references, health probes, routing policy, budgets, metering, rate limits, failover and model lifecycle.
3. **NEXUS (autonomous agent):** owns intent understanding, task planning, delegated specialist work, governed tool selection, authorization checkpoints, durable execution, evidence verification, bounded repair and final reporting.

The domains share stable organization/project/environment identifiers and append-only audit events. They do not share unrestricted credentials or authority. A model cannot grant itself a tool; a tool result cannot grant itself trust; a deployment connection does not imply deployment permission.

## 2. MAC: provider-neutral infrastructure and deployment

### 2.1 Required resource model

Represent the following as separate, versioned records:

- provider account identity and tenant ownership;
- provider resource (project, site, VPS, cPanel account, DNS zone, domain or cluster);
- environment-specific credential connection and credential version;
- capability probe result with timestamp, scope, evidence and expiry;
- deployment target profile and immutable build/repository revision;
- deployment attempt, idempotency key, lease, provider receipt and verified state;
- health/drift observation and rollback candidate;
- domain registration, DNS, TLS certificate and hosting attachment as distinct resources.

A provider is **discovered** when its public integration/profile is known; **configured** when an offline manifest passes; **authenticated** when identity is verified; **permission-verified** when the required operation is proven; **deployment-ready** when all component gates pass; and **live** only after a real deployment and external health acceptance. These states must not collapse into one green “connected” badge.

### 2.2 Hosting provider capability boundaries

| Provider / integration | Useful capability | Must not be assumed |
|---|---|---|
| Vercel | Git-backed frontend deployment, previews, production promotion, deployment inspection, project/domain/DNS APIs | A static frontend project is not automatically a persistent FastAPI API, specialist worker fleet or OCI execution host |
| Namecheap | Domain and DNS APIs; hosting products and VPS offerings | Registrar/DNS access does not prove shared-hosting upload access, VPS root access or OCI support; the DNS set-hosts operation replaces the submitted host-record set, so the adapter must read the full zone and preserve every unchanged record |
| Namecheap shared hosting | Static web publishing through the plan's supported file-management interface | Persistent Python API, long-running workers, container runtime or isolated OCI execution |
| Namecheap VPS | Candidate API/worker host when the exact plan and OS support it | Root access, Docker/OCI, persistent supervision, inbound networking and capacity until inspected |
| Bluehost shared hosting | Static web/PHP/cPanel-compatible publishing where enabled | Production FastAPI, durable worker processes or OCI execution |
| Bluehost VPS / cPanel / WHM | Candidate host/control API when the exact product exposes the required interfaces; Bluehost documents WHM/root access on VPS and dedicated offerings with plan-specific management differences | That every plan exposes WHM, UAPI, root, Docker or a supported container runtime; even VPS management scope varies by plan |
| Generic Docker host / Kubernetes | API, persistent worker and isolated execution components when the host policy and runtime are verified | That a generic container host provides durable storage, secure secrets, network isolation or GPU/model capacity by default |

Namecheap's API uses provider-specific commands and account/IP configuration. Treat registrar registration and paid operations as high-impact, approval-gated transactions; DNS mutations require their own diff, TTL/propagation and rollback handling. A domain registration is never an incidental side effect of a deployment.

For cPanel-capable hosting, use the documented cPanel UAPI/WHM interfaces only when the account actually exposes them. Separate website-owner operations from WHM administrator operations. Never infer Bluehost's or Namecheap's control-plane capabilities from the brand name alone.

### 2.3 Provider-specific API constraints discovered in official documentation

**Namecheap:** production API access is not automatically available on every account. Namecheap documents eligibility conditions, requires at least one whitelisted IPv4 address, returns XML responses, and documents API limits of 50 requests/minute, 700/hour and 8,000/day per key. Its DNS `setHosts` operation replaces the host-record set: records omitted from the request are deleted. Therefore a future MAC adapter must use a fixed HTTPS origin, POST where supported, secret-safe request construction, account/IP capability checks, bounded rate limiting, read-before-write record snapshots, full-record-set diffs, explicit owner approval and post-write verification. Never implement DNS changes as a blind append. Domain registration/renewal and other balance-funded operations require explicit billing approval.

**Bluehost/cPanel:** Bluehost documents that Bluehost Cloud hosting does not include cPanel. cPanel API tokens can be disabled by the hosting administrator/feature manager, and cPanel tokens invoke UAPI and cPanel API 2 functions rather than every historical API. Bluehost VPS products also have materially different self-managed, cPanel-managed and fully managed scopes. MAC must first discover the actual product and available access mode; it must not assume a cPanel endpoint or WHM privileges merely because the provider is Bluehost.

### 2.4 Deployment lifecycle

1. Validate the versioned manifest and component graph offline.
2. Resolve provider and resource profile; identify missing capabilities without asking for credentials prematurely.
3. Authenticate through scoped OAuth/API credentials; store credentials encrypted server-side and bind them to organization, owner, environment, provider and resource.
4. Probe the exact permissions needed for the planned operation.
5. Build an immutable artifact and run secret scanning, dependency/security checks, configuration validation and component-specific health checks.
6. Produce a dry-run plan with cost/impact, domain/DNS/TLS changes, data migrations, rollback target and required approvals.
7. Enqueue a durable, idempotent deployment job. Resolve credentials just in time inside the provider worker.
8. Reconcile ambiguous provider outcomes before retry; use provider-native idempotency where available, otherwise a documented read-before-retry strategy with concurrency controls.
9. Verify the actual deployment state and external health. A provider's accepted request or a generated URL is not success.
10. Monitor drift and health; roll back only to a previously verified revision under the environment's approval policy.

**Component separation:** static frontend, API, database, persistent specialist/parallel workers, isolated OCI execution worker, identity/JWKS, secret manager, queue, object/artifact storage, model gateway and telemetry each have separate readiness gates. A shared-hosting ZIP proves only that the static frontend can be uploaded.

## 3. Universal model infrastructure

### 3.1 Adapter taxonomy

Every model route declares an adapter type. The catalog must never imply native feature parity from a shared transport.

- **Native adapter:** uses the provider's official SDK/API and handles provider-specific auth, request/response semantics, streaming and errors.
- **Compatible transport:** speaks a documented common protocol (for example OpenAI Responses-compatible); every required feature still needs a provider/model probe.
- **Gateway adapter:** calls a managed or self-hosted gateway such as LiteLLM, with gateway-level authentication, routing, quotas and observability.
- **Local runtime adapter:** talks to a device-local inference service such as Ollama, LM Studio or llama.cpp; endpoint binding, device availability and local privacy boundary are explicit.
- **Cloud-hosted self-hosted adapter:** vLLM or another inference server behind an operator-controlled endpoint and egress policy.
- **Custom adapter:** disabled by default until its endpoint, TLS, DNS/egress, authentication, schema, capabilities and ownership are approved.

### 3.2 Extensible provider and model discovery

The global AI ecosystem is too large and changes too quickly for a fixed hard-coded provider list to mean "all providers." ODEI must support all providers that implement a registered adapter contract, and all models exposed by each authenticated provider account, without pretending that every provider has the same capabilities.

- Define a versioned `ModelProviderAdapter` contract for account validation, model discovery, capability probing, inference, streaming, cancellation, usage extraction and health.
- Register adapters from a deployment-owned, reviewed allowlist. Do not dynamically import arbitrary code, URLs or plugin packages supplied by a model or browser.
- Support three discovery sources: native provider catalogue APIs, a configured gateway catalogue (such as LiteLLM), and owner-supplied custom model manifests.
- Persist a discovery snapshot with provider account, region, model ID, adapter version, source timestamp, capability evidence and deprecation state. Keep historical snapshots for audit and drift comparison.
- Refresh catalogues on a bounded schedule and on explicit owner request. Respect provider pagination, rate limits, quotas and regional/account scope.
- Treat model names and advertised capabilities as untrusted claims until a canary probe validates the exact endpoint/model/credential combination.
- Permit custom/fine-tuned/private models through a custom adapter only after endpoint ownership, TLS, destination/egress policy, credential storage, data handling and model provenance are verified.
- Unknown model capabilities remain unavailable. A model may be selectable for text chat while tools, vision, audio, embeddings or long-context use remain disabled.
- Maintain a provider compatibility test suite so adapter upgrades cannot silently widen capabilities or alter privacy/cost semantics.

This design provides extensible coverage rather than an impossible promise that a static catalogue contains every model ever published.

### 3.3 Provider coverage and truth labels

| Family | Current ODEI route foundation | Remaining validation |
|---|---|---|
| OpenAI | Native Responses API | Per-model feature, quota, streaming, tool and multimodal acceptance |
| Anthropic | Native Messages adapter | Per-model tool, streaming, context, modality and usage acceptance |
| Gemini / Google Cloud | OpenAI-compatible route may be possible for a documented endpoint | Native Gemini API/Interactions adapter, Google authentication and model-specific acceptance |
| DeepSeek, Groq, Together, Fireworks, Mistral, Azure OpenAI | Shared compatible transport candidates | Exact endpoint/auth/version semantics, tool calling, structured output, streaming, cancellation, quota and model-specific tests |
| LiteLLM / OpenRouter / other gateways | Compatible transport candidate | Gateway authentication, per-key/per-tenant budget, provider routing, logs and pass-through behavior |
| Ollama | Separate device-local runtime foundation | Actual device discovery, model pull/availability, Windows target acceptance, streaming/cancel and local isolation |
| vLLM, LM Studio, llama.cpp | Compatible endpoint candidates | Exact local/remote deployment profile, model capabilities, TLS/egress, capacity and load tests |
| Custom fine-tunes / private endpoints | Catalog candidate only | Owner approval, endpoint allowlist, secret onboarding, capability probe, model provenance and regression evaluation |

A model is enabled for a capability only after that capability is independently accepted. Track at least: chat, streaming, cancellation, structured output, tool calling, context window, image/audio/video input/output, embeddings, reranking, batch, JSON schema behavior, prompt caching, usage/cost accounting, rate limits, privacy/retention, data residency and health/failover. Unknown means disabled, not “probably supported.”

### 3.4 Required model registry fields

Each model record should include stable model ID, display name, provider and adapter type, provider model ID, deployment region, endpoint profile, credential reference (never plaintext), context/output limits, supported capabilities, capability evidence/version, data handling class, cloud-consent requirement, pricing source/effective date, rate/budget policy, health state, default eligibility and deprecation state.

Credentials belong in a server-side secret manager or encrypted MAC connection store. The browser receives safe model metadata only. A configured environment variable or syntactically valid model ID is not evidence that a live model works.

### 3.5 Routing and operational controls

- Prefer explicit user/model selection; otherwise use a deterministic policy based on capability, privacy class, latency/cost budget and health.
- Separate provider-level health from model-level capability health.
- Add per-tenant and per-project token/cost budgets, hard request/output limits, concurrency and rate limits.
- Add circuit breakers, retry budgets, provider-specific backoff and failover only to routes meeting the same privacy and capability policy.
- Record provider request IDs, latency, token usage and cost without logging prompts, secrets or sensitive tool outputs.
- Keep local-only requests local; never silently forward local workspace context to cloud models.
- Run scheduled canary probes and explicit authenticated staging tests before model enablement; revoke or quarantine routes after capability drift.

## 4. NEXUS autonomous agent lifecycle

The canonical lifecycle is:

**Understand → gather authorized context → plan → request approval → dispatch → execute → verify → diagnose → propose repair → approve repair → apply → fresh snapshot → re-test → human acceptance → report.**

Each step is durable, tenant-scoped, versioned and tied to an immutable repository/workspace snapshot. A successful model response is not a successful task. A successful command exit is not verified correctness. A generated patch is not an applied patch. An applied patch is not accepted until a fresh snapshot is tested and reviewed.

### 4.1 Agent roles and boundaries

- Orchestrator: decomposes intent, chooses policy-approved specialist roles and aggregates evidence.
- Researcher: read-only repository/docs/provider research with source provenance.
- Planner: creates dependency-aware task plans; no execution authority.
- Implementer: creates patch proposals against the pinned snapshot; no direct apply.
- Test engineer: runs only owner-approved, deployment-owned build/test/lint profiles in isolated OCI execution.
- Reviewer: independently inspects the exact snapshot, diff and redacted evidence.
- Repair coordinator: creates bounded repair proposals and avoids repeating failed attempts.
- MAC operator agent: can plan and preflight deployment operations but cannot bypass environment approvals.
- Auditor/reporter: summarizes evidence, failures, approvals, costs and outstanding blockers.

### 4.2 Durable execution contract

- Persist task/run/step state and checkpoint before externally visible side effects.
- Use stable idempotency keys and provider-side idempotency where available.
- Bind leases to tenant, task, run, step, worker identity and snapshot digest.
- Re-check authorization, approval scope, grant expiry and cancellation immediately before every tool invocation.
- Persist artifacts and evidence before marking a run complete.
- Recover after worker restart without duplicate deployment, payment, write or message side effects.
- Bound retries, parallelism, wall time, output size, context, token spend and repair iterations.
- Treat model output, repository content, terminal output, remote MCP descriptions/results and browser content as untrusted data.

### 4.3 Approval and MCP safety

Approvals are bound to the exact action, arguments, resource, snapshot, environment, actor, expiry and one-time nonce. Reusing a previous approval for a changed action must fail.

MCP and plugin calls require tenant-scoped grants, tool/schema digest pinning, per-tool allowlists, least-privilege tokens, quotas, revocation and durable audit. The host must enforce approval outside the model. Tool descriptions and results are untrusted; output is minimized/redacted before entering model context. Do not expose a deployment-global MCP tool catalogue to every organization.

### 4.4 Repair and acceptance

Repair is a bounded, evidence-driven cycle:
1. preserve failing output and snapshot digest;
2. classify failure and identify a reproducible test;
3. create a review-only repair proposal;
4. require the relevant owner approval;
5. apply only through hash-checked companion transaction;
6. create a fresh immutable snapshot;
7. rerun the same and regression tests;
8. require independent review and owner acceptance.

If evidence is missing, snapshots differ, approvals expire, tests fail or retry limits are reached, stop and report the blocker. Do not invent success.

## 5. Security requirements shared by all three domains

- Tenant isolation and authorization are checked on every request and again at execution time.
- Use least-privilege provider credentials, encrypted at rest and redacted in responses/logs.
- Enforce network egress at the application and infrastructure layers. For caller-controlled or custom endpoints, validate scheme, hostname, resolved IPv4/IPv6 destinations, redirects and DNS changes; application string validation alone does not prevent DNS rebinding.
- Disable redirects by default for credential-bearing API calls; cap response bytes, timeouts, concurrency and retries.
- Do not allow model-generated shell commands or arbitrary filesystem/network access.
- Isolate execution workers with OCI sandbox profiles, non-root identities, no network by default, resource limits, private workspaces and artifact provenance.
- Require human confirmation for destructive, financial, billing, domain-registration/transfer, production-promotion, data-sharing and privilege-expansion actions.
- Use immutable audit records for credential lifecycle, permission probes, approvals, tool calls, deployments, model usage, policy denials and rollback.
- Treat logs, telemetry, model context and build artifacts as potential secret-leak channels.

## 6. Acceptance matrix — no green status without evidence

| Layer | Minimum acceptance evidence |
|---|---|
| Offline readiness | Manifest/schema validation; missing prerequisites reported; no credentials required |
| Provider connection | Authenticated identity, exact resource binding, least-privilege scope, encrypted storage, redacted response, rotation/revoke |
| Provider adapter | Contract tests, bounded errors/timeouts, no redirect/SSRF escape, idempotency/reconciliation, permission probe |
| Deployment | Immutable artifact/revision, preflight, approval, durable job/lease, verified provider state, external health, rollback drill |
| Model route | Authenticated canary for exact model; streaming/cancel/tool/schema/usage tests; privacy and budget enforcement |
| Local model | Real target device, local network boundary, offline behavior, model availability, streaming/cancel and resource limits |
| NEXUS plan | Tenant/project/snapshot binding, dependency graph, approval, durable recovery |
| Agent execution | Real worker, least-privilege tool invocation, audit, cancellation, quotas, restart recovery, artifact persistence |
| Repair | Reproducible failure, review-only proposal, owner approval, hash-checked apply, fresh snapshot and regression test |
| Production | ODID/JWKS, API, Mongo replica set, secret manager, queue, persistent workers, OCI runtime, CORS/egress, observability, live authenticated end-to-end acceptance |

## 7. Current repository status and known gaps

This branch contains the first MAC provider connection slice for Vercel, offline deployment profiles and static bundle packaging for Vercel/Namecheap/Bluehost, VPS candidate profiles, a model-provider capability matrix, readiness CLI and a provider-neutral deployment manifest. The Vercel account is not connected and no deployment has been performed.

NEXUS contains native OpenAI/Anthropic foundations, compatible-route candidates, local Ollama foundations, governed tools, durable plans, specialist roles, MCP gateway/grants, isolated execution profiles, artifact storage and patch/rollback primitives. The MCP gateway is not yet connected to the main interactive agent tool loop; direct NEXUS chat remains read-only, while specialist grants are a separate path. This is an explicit integration blocker, not an implied capability.

Still required:
- Namecheap domain/DNS and hosting adapters, including real API-IP allowlist and account capability verification;
- Bluehost/cPanel/WHM adapter paths selected from actual plan capabilities, not assumptions;
- generic MAC-managed AI provider credential onboarding and model-route binding;
- Gemini native adapter and per-provider/model capability probes;
- model usage metering, budgets, rate limiting, circuit breakers, failover and drift quarantine;
- robust egress enforcement for custom endpoints and MCP servers;
- interactive NEXUS MCP integration with exact owner/tenant/tool grants and execution-time revalidation;
- complete authenticated plan → approval → worker → test → review/repair → approved apply → fresh snapshot → retest lifecycle;
- live API/worker/ODID/secret-manager/OCI provisioning and target-device acceptance.

## 8. Research references

- [Vercel deployment methods](https://vercel.com/docs/deployments)
- [Vercel REST API](https://vercel.com/docs/rest-api)
- [Namecheap API documentation](https://www.namecheap.com/support/api/)
- [Namecheap domain registration API](https://www.namecheap.com/support/api/methods/domains/create/)\n- [Namecheap DNS API methods](https://www.namecheap.com/support/api/methods/domains-dns/)\n- [Namecheap DNS set-hosts replacement behavior](https://www.namecheap.com/support/api/methods/domains-dns/set-hosts/)\n- [cPanel UAPI introduction](https://api.docs.cpanel.net/cpanel/introduction)\n- [Bluehost VPS support scope](https://www.bluehost.com/help/article/bh-vps-hosting-scope-of-support)\n- [Bluehost WHM overview](https://www.bluehost.com/help/article/whm-overview)
- [Namecheap API access, IPv4 whitelist and rate-limit FAQ](https://www.namecheap.com/support/knowledgebase/article.aspx/9739/63/api-faq/)
- [Namecheap DNS setHosts replacement semantics](https://www.namecheap.com/support/api/methods/domains-dns/set-hosts/)
- [Bluehost cPanel access and Bluehost Cloud limitation](https://www.bluehost.com/help/article/cpanel-access)
- [Bluehost VPS management scope](https://www.bluehost.com/help/article/bh-vps-hosting-scope)
- [cPanel API token permissions and lifecycle](https://docs.cpanel.net/cpanel/security/manage-api-tokens-in-cpanel/)
- [cPanel & WHM Developer Portal](https://api.docs.cpanel.net/)
- [LiteLLM provider catalogue](https://docs.litellm.ai/docs/providers)
- [LiteLLM supported API endpoints and protocol translation](https://docs.litellm.ai/docs/supported_endpoints)
- [Anthropic API overview and authentication](https://platform.claude.com/docs/en/api/overview)
- [Google Gemini API documentation](https://ai.google.dev/gemini-api/docs)
- [Google Cloud Gemini OpenAI compatibility](https://docs.cloud.google.com/gemini/platform/models/start/openai)
- [LangGraph human-in-the-loop interrupts](https://langchain-ai.github.io/langgraph/concepts/breakpoints/)
- [LangGraph fault tolerance and idempotent side effects](https://langchain-ai.github.io/langgraph/concepts/fault-tolerance/)
- [OWASP MCP Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet)
- [OWASP MCP Security Testing Guide](https://github.com/OWASP/MCP-Security-Testing-Guide)
