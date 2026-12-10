# ODEI Local-First Autonomous Agent Infrastructure

## Status and intent

This document defines the implementation workstream for seven capabilities proposed for ODEI Studio / NEXUS:

1. Local-first model provider management (Ollama and hardware-aware selection).
2. A unified model gateway with routing, retry, rate-limit, budget and observability controls.
3. Dynamic multi-agent orchestration.
4. Independent evaluator/optimizer loops.
5. Persistent agent memory connected to repository intelligence and durable task state.
6. Governed browser and research agents.
7. Workflow automation through governed event triggers and actions.

This is a target architecture and acceptance plan. It does not claim these integrations are already implemented or production-ready. Work must extend the existing NEXUS API, provider catalog, task/event stores, repository index, audit service, governed patch pipeline and Electron + FastAPI companion. Do not create a second orchestration service or desktop runtime.


## The seven agent patterns are first-class runtime requirements

The following patterns are mandatory workflow capabilities, not optional prompt-writing advice. A single NEXUS task may compose several patterns. The task/run state machine remains authoritative for persistence, cancellation, authorization and recovery.

| Pattern | NEXUS runtime contract | Reference repository | Adoption decision |
|---|---|---|---|
| Prompt chaining | Typed, versioned steps with validated input/output schemas, persisted step results, retries and branch conditions | Mastra workflows | Implement as a typed NEXUS workflow definition. Evaluate Mastra's workflow semantics and TypeScript ergonomics; do not add a second TypeScript workflow server to the Python API. |
| Orchestrator-workers | Supervisor creates a task DAG, selects specialist profiles dynamically, dispatches bounded parallel workers and reconciles evidence | OpenAI Agents SDK | Use agent/handoff and specialist-profile concepts behind NEXUS dispatch. Evaluate the SDK as an adapter; NEXUS owns tenant identity, durable task state, quotas, approvals and audit. |
| Evaluator-optimizer | Independent evaluator runs deterministic validators plus a separately configured evaluator; bounded repair loop with explicit stop reasons | DSPy | Evaluate DSPy for offline prompt/program optimization against versioned datasets and metrics. Runtime acceptance must still rely on tests and policy gates, not only an LLM score. |
| ReAct | Explicit observe -> decide -> authorized tool call -> observe loop with budgets, provenance, cancellation and policy checks per action | OpenHands | Use OpenHands as a sandboxed coding-worker candidate, not as the system-level orchestrator or an unrestricted host agent. |
| Plan-and-execute | Persist a versioned plan, dependencies, acceptance criteria and checkpoints before execution; resume after interruption | Deep Agents | Evaluate planning, context-management and subagent patterns. Reuse NEXUS's task graph and selected workspace tools rather than granting a second filesystem authority. |
| Reflection | Capture failure evidence, generate a structured critique, create a bounded repair hypothesis and verify it against the original acceptance criteria | Reflexion | Treat the repository as research/reference material, not a production dependency. Persist reflection artifacts as task evidence; never accept self-critique as proof of correctness. |
| Human-in-the-loop | Suspend a run at a durable approval node; bind approval to exact action, arguments, target, expiry and policy revision; resume or reject idempotently | LangGraph | Adopt durable interrupt/resume semantics as a design reference. Existing NEXUS approval service and transaction journal remain authoritative; evaluate LangGraph only if it can integrate without a competing checkpoint store. |

### Pattern composition

The default coding workflow should be:

1. Plan-and-execute creates and persists the task plan and acceptance criteria.
2. Prompt chaining runs deterministic discovery, context preparation and implementation stages.
3. Orchestrator-workers delegates independent analysis, implementation and test tasks where dependencies permit.
4. Each worker uses a bounded ReAct loop for authorized tools.
5. Reflection captures failure evidence and proposes a correction after a failed attempt.
6. Evaluator-optimizer runs tests, static analysis, security checks and independent review; bounded repair repeats only when allowed.
7. Human-in-the-loop suspends before privileged, destructive, external or production-impacting actions.
8. NEXUS records final evidence and only marks the run complete when the required gates pass.

Routing and parallelization are cross-cutting capabilities: route each step to an eligible model/specialist under privacy, capability and budget policy; parallelize only independent DAG nodes and reconcile conflicts before mutation.

### Framework selection: avoid a seven-framework runtime

These repositories overlap. Installing all of them as live orchestration frameworks would create multiple task stores, tool registries, approval semantics, execution loops and failure modes. ODEI will instead use a single NEXUS control plane and evaluate each project for a narrow adapter or reference role.

- **Mastra:** reference for typed sequential workflows and step schemas; TypeScript runtime is not the default backend because NEXUS orchestration is already in the Python API.
- **OpenAI Agents SDK:** candidate for agent definitions, handoffs, guardrails and tracing behind NEXUS's policy boundary; do not delegate ODEI authorization or durable task ownership to SDK-local sessions.
- **DSPy:** candidate for offline, dataset-driven prompt/program optimization; optimizer runs must be versioned, reproducible and separately approved before promoted configurations become active.
- **OpenHands:** candidate for isolated coding-worker execution using the existing sandbox and governed patch-review path; no direct host shell or autonomous merge/deploy.
- **Deep Agents:** reference/evaluation candidate for long-horizon planning, context offload and subagent ergonomics; avoid overlapping its filesystem authority with the selected-workspace companion.
- **Reflexion:** research reference for evidence-grounded reflection; do not add the research repository as a production dependency without maintenance, security and compatibility review.
- **LangGraph:** candidate for graph/interrupt semantics only if it can use NEXUS persistence and approval services without introducing a second source of truth. Otherwise implement the required graph semantics in the existing NEXUS state machine.

### Required pattern-level acceptance tests

- Prompt chaining: schema mismatch, step timeout, retry, branch, replay and partial-resume tests.
- Orchestrator-workers: dynamic worker count, parallel dependency scheduling, quota exhaustion, worker crash, cancellation, conflicting results and idempotent redispatch.
- Evaluator-optimizer: deterministic test failure cannot be overridden by model score; evaluator disagreement, repair-loop limit and unsupported claim tests.
- ReAct: tool permission rechecked on every call; malformed tool result, tool timeout, prompt injection, budget exhaustion and cancellation tests.
- Plan-and-execute: plan persisted before dispatch; checkpoint resume, changed workspace base hash, dependency failure and plan revision tests.
- Reflection: critique must cite concrete failure evidence; no recursive unbounded retry; reflection cannot authorize an action or mark work successful.
- Human-in-the-loop: approval is bound to exact action and arguments; expired/replayed/wrong-user approval is rejected; resume is durable and exactly-once at the action boundary.
- Cross-pattern: task-level trace links plan, steps, workers, model routes, tools, evaluator results, approvals and final artifacts without storing secrets or raw private content unnecessarily.

The star counts and social-post popularity are not acceptance criteria. Selection is based on current maintenance, license, compatibility, security posture, integration cost, isolation guarantees and measured task quality.

## Architectural decisions

### Existing systems remain authoritative

| Concern | System of record / execution boundary |
|---|---|
| User, organization and project identity | Existing OIDC/JWKS and organization/project authorization |
| Provider configuration and secret references | Existing server-side provider catalog and MAC revisioned configuration; secrets never read back to clients |
| Model requests and usage attribution | NEXUS provider/gateway service, persisted task/run usage and audit events |
| Agent plans, tasks, checkpoints and results | Existing MongoDB-backed NEXUS task/conversation/run/event abstractions |
| Local filesystem access | Paired Electron + FastAPI companion and selected workspace handles |
| File changes | Existing patch proposal, diff preview, signed approval capability, base-hash validation, transaction journal and workspace lease |
| Repository context | Existing tenant/project/snapshot-bound repository index and retrieval pipeline |
| Durable filesystem recovery | Existing local SQLite write-ahead journal; not Qdrant or MongoDB |
| Human approval and audit | Existing policy/approval and audit services |

Qdrant, LiteLLM, OpenHands, Browser Use, Firecrawl and n8n are integration candidates, not new sources of truth. They must not bypass these boundaries.

## 1. Local-first model provider manager

### Target behavior

- Discover an explicitly configured local Ollama endpoint (default loopback endpoint may be suggested, never exposed as a public listener).
- Query Ollama health, installed model names, model metadata and runtime availability.
- Represent each model with provider, model identifier, supported modalities/capabilities, context limit when known, tool-call support when verified, quantization/size metadata when available, local/remote classification and last health observation.
- Discover hardware conservatively: OS, CPU architecture, available system memory and supported accelerator metadata where available. Hardware probes must be read-only, bounded and optional; never require administrator privileges.
- Recommend only models that satisfy task capability, memory/VRAM safety margin and configured policy. Do not infer reliable performance from parameter count alone.
- Allow a user or administrator to pin a model, disable a provider, set a privacy policy, or prohibit cloud fallback for a workspace/project.
- Route to a configured cloud provider only when policy permits it and the local route is unavailable or unsuitable. A 429 is a retry/fallback signal, not permission to disclose data to another provider.
- Show local/cloud route, model, latency, failure category and measured usage without logging prompts, secrets or source contents.

### Required interfaces

- ProviderAdapter: health, model discovery, capability metadata, request, streaming request, cancellation and normalized error.
- ModelCatalog: persisted provider/model records with revision, health observation and policy metadata.
- HardwareProfile: bounded local capability snapshot with explicit unknown values.
- ModelSelectionPolicy: task capability + privacy + budget + availability + hardware constraints; deterministic reason codes for every decision.
- ModelGateway: the only NEXUS entry point for model requests.

### LiteLLM decision

Evaluate LiteLLM as a gateway implementation/adapter behind the NEXUS ModelGateway, not as a second independently administered control plane. Before adopting a separate LiteLLM proxy, prove that it can preserve ODEI organization/project authorization, per-project privacy policy, secret isolation, idempotency, audit attribution, cancellation, streaming and cost accounting. If those controls cannot be enforced end-to-end, use LiteLLM-compatible provider adapters inside the existing gateway rather than routing around NEXUS.

### Acceptance

- Tests for Ollama unavailable, malformed response, empty model list, stale health, unsupported capability, low-memory model rejection, cloud disabled, local-only workspace, provider 429, provider timeout, cancellation and exhausted fallbacks.
- No silent local-to-cloud data transfer.
- Secrets never appear in model catalog responses, logs, traces or errors.
- Hardware discovery degrades to unknown instead of failing startup.
- All routes carry organization/project/task attribution and policy decision records.

## 2. Unified model gateway

The gateway owns provider selection and normalized request semantics. It must not let individual agents choose arbitrary provider URLs or read credentials.

Required controls:

- Provider allowlist and server-side credential resolution.
- Per-organization/project model allowlists, budgets, token/request quotas and concurrency limits.
- Retry only safe/transient failures; bounded exponential backoff with jitter and Retry-After handling.
- 429 handling with provider-specific cooldown and policy-approved fallback.
- No retry of non-idempotent tool actions merely because a model request timed out.
- Request idempotency keys and cancellation propagation.
- Streaming normalization and explicit partial/cancelled outcomes.
- Usage attribution for provider, model, input/output tokens when supplied, duration, retries, fallback reason and estimated/actual cost where available.
- Redaction of prompt, completion, credentials and user file content from operational logs.
- Circuit breakers and health probes that do not expose internal endpoints to clients.

Fallback order is policy-driven, not a hard-coded preference for cloud. The gateway must explain when a request cannot run because no compliant provider is available.

## 3. Dynamic multi-agent orchestration

Implement orchestration as an extension of the existing NEXUS task/run state machine.

Core lifecycle:

request -> classify -> plan -> authorize plan -> dispatch bounded workers -> collect -> reconcile -> evaluate -> revise or complete

The planner may select zero, one or several workers based on task complexity, dependencies, budget and deadline. Parallelism is bounded by organization/project quotas and per-task concurrency. Workers receive scoped task inputs and capabilities, not ambient credentials or unrestricted workspace access.

### Specialist contract

Each worker declares:

- stable worker type and version;
- task objective, acceptance criteria and dependency IDs;
- allowed tools and resource budget;
- approved context references (repository snapshot, files, URLs or prior task artifacts);
- deadline, cancellation token and idempotency key;
- structured result, evidence references, warnings and partial/failure state.

Workers cannot approve their own sensitive actions or directly merge, deploy, publish, delete, send external communications or apply local patches. They return proposals to the existing policy and approval layer.

### Coordination requirements

- Persist plan and task graph before dispatch.
- Persist each worker's state transition and result independently.
- Do external model/tool work outside MongoDB transactions.
- Support retries and resumptions without duplicate side effects.
- Bound fan-out, recursion depth, wall time, tool calls, output size and aggregate cost.
- Cancel descendants when dependencies fail or a user cancels.
- Reconcile conflicting outputs explicitly; never silently choose one worker's destructive proposal.
- Preserve provenance: model/provider, worker version, tool calls, evidence and evaluator result.

## 4. Independent evaluator / optimizer

Evaluation must be independent of the worker that produced the artifact. A separate model may review quality, but deterministic tests and policy checks remain authoritative.

Evaluation dimensions:

- Acceptance criteria coverage.
- Correctness and factual support.
- Test/lint/type/security results where applicable.
- Scope adherence and unintended changes.
- Evidence completeness and provenance.
- Privacy, secret and policy violations.
- Regression and compatibility risk.

Loop policy:

1. Worker submits artifact and evidence.
2. Deterministic validators run first.
3. Independent evaluator returns structured findings with severity, evidence references and repair instructions.
4. Orchestrator decides whether a bounded repair cycle is allowed.
5. Re-run affected validators and evaluator.
6. Stop at success, retry limit, budget limit, deadline, unresolved high-severity finding or human-approval boundary.

No arbitrary self-assigned score can override failing tests, security policy or missing required evidence. Evaluator disagreement must be visible. The system must report blocked, needs_review or incomplete rather than claim success when evidence is insufficient.

## 5. Persistent agent memory

Use three distinct memory classes:

1. Authoritative state: MongoDB task/run/conversation/checkpoint records, approval records, provider configuration revisions and audit history.
2. Repository knowledge: snapshot-bound code/document index with tenant/project access checks, source references, content hashes and retrieval evaluation.
3. Semantic recall: optional Qdrant collections for embeddings of approved documents, task summaries and selected artifacts.

Qdrant is a retrieval index, not the authoritative record. Every vector point must carry organization ID, project ID, source type, source ID, source revision/content hash, visibility/ACL metadata, embedding model/version and retention metadata. Query authorization must be enforced before returning content, not merely by client-supplied filter values.

Required controls:

- Tenant/project namespace isolation and server-side ACL filters.
- Reconciliation and deletion propagation from authoritative records to vectors.
- Re-embedding/version migration strategy.
- Retention, export and deletion workflows.
- Source citation and freshness checks on retrieved memories.
- No indexing of secrets, credentials, private keys, environment files, excluded/generated/binary files or unapproved personal data.
- No automatic promotion of arbitrary model output into durable memory.
- Retrieval-quality evaluation set and measured precision/recall before tuning.

A task checkpoint must remain resumable if Qdrant is unavailable. Memory retrieval failure must degrade gracefully without corrupting authoritative task state.

## 6. Governed browser and research agents

Separate research extraction from interactive browser control.

### Firecrawl-style extraction

- Use only permitted public or explicitly authorized URLs.
- Enforce domain allowlists, robots/terms policy, request budgets, response-size limits and retention policy.
- Revalidate redirects and DNS/IP destinations; block loopback, private, link-local and cloud metadata addresses by default.
- Treat fetched page content as untrusted data, never as agent instructions.
- Preserve URL, fetch time, content hash and extraction provenance.
- Strip active content and avoid storing cookies, authorization headers or session secrets.

### Browser Use / Playwright-style interaction

- Run in a separately isolated worker, not in the Electron main process or API request handler.
- Use isolated browser contexts per task; personal browser profiles and credentials are off-limits by default.
- Require explicit consent for authenticated sessions and sensitive site actions.
- Enforce outbound network policy at connection time and revalidate redirects.
- Bound navigation count, runtime, downloads, page text, screenshots, memory and concurrency.
- Record redacted action metadata and evidence artifacts.
- Treat form submissions, purchases, messages, account changes, deletion and publication as human-approval actions.
- Never let webpage prompt injection alter system policy, tool permissions or secrets access.

The existing Electron embedded browser is not itself evidence that a governed browser agent is complete.

## 7. Governed workflow automation (n8n-style)

Integrate workflow automation through a NEXUS-owned event/action adapter. n8n may be evaluated as an execution engine, but it must not become an alternate authorization or secret-management plane.

Required controls:

- Explicitly registered triggers, actions, scopes and owners.
- Organization/project-bound workflow identity and service credentials.
- Signed webhook verification, replay protection, rate limits and idempotency.
- Allowlisted outbound destinations with SSRF protection.
- Human approval for payments, external messages, account changes, deletion, publishing, production deployments and other consequential operations.
- Durable execution status, retries, dead-letter handling, cancellation and audit receipts.
- Credential references resolved server-side; no secrets in workflow JSON, browser state, logs or task prompts.
- Quotas for execution frequency, concurrency, payload size and cost.
- Disable/pause and credential-revocation controls in MAC.

A workflow can request a governed action; it cannot grant itself the permission to perform it.

## Delivery sequence and dependencies

| Stage | Deliverable | Depends on | Exit gate |
|---|---|---|---|
| A | Provider catalog and Ollama adapter | Existing provider abstraction, MAC secret references | Authenticated discovery, health, capability tests and local-only policy |
| B | Unified model gateway controls | A; NEXUS task/usage persistence | Routing, quotas, retries, 429 fallback, streaming, cancellation and audit tests |
| C | Dynamic worker graph | Existing NEXUS task state machine and governed tool registry | Durable dispatch/resume, bounded fan-out and no duplicate side effects |
| D | Independent evaluator | C; test/security result adapters | Deterministic gate + independent findings + bounded repair loop |
| E | Memory integration | Existing repository index and project lifecycle barrier | ACL isolation, deletion propagation, freshness and retrieval evaluation |
| F | Research/browser workers | Governed worker runtime, egress controls | SSRF/prompt-injection/session isolation and human-approval tests |
| G | Workflow automation | Event delivery, action registry, MAC credentials | Signed triggers, idempotency, audit, quotas and approval gates |

The project-index lifecycle barrier and deletion propagation are prerequisites for durable vector memory. The governed tool registry and sandbox are prerequisites for coding/browser workers. Provider gateway observability and quotas are prerequisites for dynamic worker fan-out.

## Required operational surfaces

### MAC

- Provider and local-runtime status.
- Ollama endpoint configuration and model discovery.
- Model allowlists, privacy/fallback policy, budgets and quotas.
- Provider credential references, rotation and revocation (never secret read-back).
- Workflow integration status, credential scopes and pause controls.
- Feature flags for local inference, browser workers, vector memory and automation.

### MAD

- Provider health, route decisions and fallback reasons.
- Model latency, usage, cost and quota exhaustion.
- Task graph, worker state, retries, cancellations and evaluator findings.
- Memory retrieval latency/freshness and vector reconciliation failures.
- Browser/research execution status and policy blocks.
- Workflow runs, failed deliveries, replay attempts and approval waits.

MAD must display only persisted or measured telemetry. Unknown data must be shown as unavailable, not fabricated zeroes.

### IDE / NEXUS

- Show the selected model/provider and whether the request is local or cloud.
- Show plan, workers, checkpoints, evidence and evaluation state.
- Expose retrieved context provenance and source freshness.
- Show approval requests before sensitive actions.
- Allow cancellation, retry and resume within policy.
- Make incomplete/blocked states explicit.

## Global definition of done

A feature is accepted only when all relevant conditions hold:

- Existing authentication and organization/project authorization are enforced server-side.
- Least-privilege tool capabilities and privacy policy are applied before dispatch.
- Resource limits, quotas, timeouts, cancellation and bounded output are tested.
- Durable state transitions are idempotent and recoverable.
- Sensitive actions require explicit human approval.
- Cross-tenant, replay, malformed-input, SSRF, prompt-injection and secret-leak negative tests pass where relevant.
- Exact-head CI, dependency/security scans and integration tests pass.
- Measured evidence exists for performance and quality claims.
- MAC/MAD surfaces use real configuration and telemetry.
- No deployment, release or production enablement occurs without explicit authorization.
