# Global Technical Research and Architecture Decisions

**Research snapshot:** 20 November 2026  
**Purpose:** Record primary-source guidance that materially affects implementation. Recheck provider behavior, pricing, SDK versions and regional availability before production integration.

## 1. OpenAI agent platform

### Findings
- OpenAI recommends the Responses API for new integrations and supports typed output items, built-in tools and custom function calling.
- The API supports tool calls that must be executed by application code; tool outputs are returned using their call identifiers.
- The Agents SDK provides agent, runner, tool, guardrail and handoff abstractions; local shell, apply-patch and computer-use harnesses still run in the application's execution environment.
- The Assistants API sunset on 26 August 2026; do not start new implementation on Assistants API.

### Decisions
- NEXUS model requests use the official OpenAI Python SDK and Responses API.
- Model selection is configuration, not a hard-coded assumption. `OPENAI_API_KEY` and `ODEI_MODEL` are server-side settings.
- Initial planning calls have no tools enabled. Model-generated plans are proposals, not authorization.
- Tool execution remains an ODEI-controlled service with permission checks, validation, audit, timeouts and sandboxing.
- Evaluate the Agents SDK when multi-agent orchestration is implemented; do not add it solely to create an agent label or screen.

### Primary sources
- https://developers.openai.com/api/docs/guides/migrate-to-responses
- https://developers.openai.com/api/docs/guides/tools
- https://developers.openai.com/api/reference/resources/responses/methods/create
- https://openai.github.io/openai-agents-python/agents/
- https://openai.github.io/openai-agents-python/tools/

## 2. GitHub source integration

### Findings
- GitHub's Git Trees API can inspect repository trees and create tree objects; new trees should be based on the existing tree when preserving unrelated paths.
- GitHub App installation tokens support scoped repository access and are preferable to broad personal access tokens for a multi-tenant integration.

### Decisions
- Use GitHub App authorization for customer repositories.
- Verify webhook signatures, installation/repository scope and event replay behavior.
- Keep repository ingestion read-only by default. Branch creation, commits, pushes and PRs are explicit user-approved actions.
- Use content hashes and commit SHAs for provenance and concurrency checks.

### Primary sources
- https://docs.github.com/en/rest/git/trees
- https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/

## 3. Project indexing and ignore behavior

### Findings
- The Python `pathspec` library provides `GitIgnoreSpec` to emulate Git's ignore rules, including important edge cases that differ from simplified glob matching.
- Ignore files can be nested; their patterns are interpreted relative to the directory containing each ignore file.

### Decisions
- NEXUS indexing uses GitIgnoreSpec rather than a custom glob approximation.
- Always exclude known secret paths and dependency/build directories even if ignore rules attempt to include them.
- Apply file-count, total-byte, per-file-byte and result-count budgets.
- Do not follow symbolic links/reparse points outside the selected workspace. The target now has POSIX descriptor-relative traversal and native Windows handle-relative child opens; the local companion exposes only bounded read operations over loopback for explicitly selected roots. Do not expose cloud workspace file APIs until ODID user/tenant binding and authorization are complete.

### Primary sources
- https://python-path-specification.readthedocs.io/en/latest/api.html
- https://python-path-specification.readthedocs.io/en/latest/readme.html

## 4. MongoDB Atlas and secrets

### Findings
- Atlas connection strings are provided for the target cluster/network; application deployments must be allowed by Atlas network access rules.
- MongoDB guidance recommends using environment variables or a secret manager for credentials and separate credentials/configuration for development, staging and production.

### Decisions
- Never commit Atlas connection strings or passwords.
- Store secret values in a managed secret manager/KMS-backed vault; MongoDB stores references and metadata only.
- Use separate least-privilege database users and network rules per environment.
- Rotate any credential that has appeared in chat, source control or shared project documentation.

### Primary sources
- https://www.mongodb.com/docs/atlas/reference/faq/connection-changes/
- https://www.mongodb.com/resources/products/fundamentals/atlas-connection-strings

## 5. MongoDB asynchronous Python driver

### Findings
- MongoDB's supported PyMongo Async API uses `AsyncMongoClient`; network operations are awaited and the client must not be shared across event loops.

### Decisions
- Use PyMongo Async rather than introducing a new Motor dependency for new async services.
- Construct the client lazily from a private Atlas URI; verify connectivity through a bounded ping/health check when lifecycle management is implemented.
- Do not claim database readiness until a live ping succeeds and the server reports a transaction-capable replica-set or sharded topology.

### Primary sources
- https://pymongo.readthedocs.io/en/stable/api/pymongo/asynchronous/index.html
- https://www.mongodb.com/docs/languages/python/pymongo-driver/current/reference/migration/

## 6. FastAPI authorization

### Findings
- FastAPI supports OAuth2 scopes and dependency-based authorization checks; scope requirements can be enforced centrally per route.

### Decisions
- An initial project-scoped NEXUS task API is exposed. It requires a verified bearer principal, active server-side organization membership, an active tenant-matched project and exact project-owner or active project-membership access; task reads are further restricted to the task owner or project owner, and approval is project-owner-only.
- Cloud workspace file APIs and authenticated agent execution routes are not exposed. The local companion is a separate loopback-only read-only prototype and is not yet bound to ODID users or tenants.
- Use server-resolved organization membership and least-privilege scopes; never trust tenant IDs supplied only by the browser. The production ODID issuer/audience/JWKS/client contract and role/scope vocabulary remain unconfirmed.
- CORS is not an authorization mechanism.

### Primary source
- https://fastapi.tiangolo.com/advanced/security/oauth2-scopes/

## 7. Research limitations
This document records architectural research, not completed provider integrations, a legal/compliance assessment, production security certification or an exhaustive survey of every provider product tier. Before enabling a provider action, validate its current official API, account permissions, regional availability, rate limits and product plan. Update the relevant adapter capability matrix and tests with evidence.


## JWT and OIDC verification

- IETF RFC 8725 (JWT Best Current Practices): https://www.rfc-editor.org/rfc/rfc8725.html
- Decision: the initial API verifier pins RS256, verifies the signature against a configured issuer JWKS, validates issuer and audience, requires expiry and subject, and never follows token-provided `jku`/`x5u` URLs. Organization membership is resolved from server-side storage rather than trusting client-supplied tenant IDs or role claims.
- Remaining profile decision: confirm the actual ODID access-token type/claim contract before enforcing `typ`, `azp`, scopes or provider-specific role claims. Do not infer those claims from the browser-local auth UI or local role registry documented upstream.


## Filesystem path and symlink safety

- Python `os` documentation: https://docs.python.org/3/library/os.html (directory descriptors, `dir_fd`, no-follow behavior, and platform support).
- Decision: on supported POSIX systems, project reads traverse each path component relative to an opened workspace directory descriptor and use no-follow flags; the final handle must be a regular file and reads are byte-bounded. Directory/file listing rejects symlinks and detectable reparse points.
- Python documents that `dir_fd` support is platform-dependent and unavailable on Windows. The target therefore uses native Windows `NtCreateFile` child opens relative to retained directory handles with reparse-point inspection, plus handle-based `FileIdBothDirectoryInfo` enumeration. CI exercises Windows junction/path-swap cases. This is a materially stronger containment boundary than path-string revalidation, but it still requires validation on the user's Windows 10 build 18362 device, signed packaging and security review before production use.


## Chrome Local Network Access for the local companion

**Decision:** Use Chrome's current Local Network Access (LNA) permission model for requests from the ODEI Studio web app to the loopback companion. Do not rely on the deprecated Private Network Access preflight mechanism or add `Access-Control-Allow-Private-Network` as a security requirement.

- Serve the ODEI Studio web app from a secure HTTPS origin.
- For a public web origin calling `http://127.0.0.1:<port>`, query the granular `loopback-network` permission where supported; if the state is `prompt`, explain the reason and initiate the first request only from an explicit user gesture.
- Use `Request`/`fetch` with `targetAddressSpace: "loopback"` so Chrome can apply the correct address-space and mixed-content checks.
- Handle permission denial and connection errors with clear browser-site-settings guidance. Do not attempt to bypass the prompt.
- Continue server-side exact Origin/Host validation and standard CORS; LNA is an additional browser control, not a replacement for server authorization.

Official references: [Chrome Local Network Access guidance](https://developer.chrome.com/docs/modern-web-guidance/guides/security/local-network-access), [Chrome LNA launch and security rationale](https://developer.chrome.com/blog/local-network-access), [WICG Local Network Access specification](https://wicg.github.io/local-network-access/). Chrome 142 introduced the LNA permission prompt; Chrome 145 split granular `local-network` and `loopback-network` permissions. The older PNA preflight approach is superseded.


## Identity access-token profile and upstream ODID maturity

**Decision:** ODEI Studio's API expects a strict RFC 9068-style JWT access-token profile and must not accept browser-local role simulations or untyped JWTs as production identity.

- RFC 9068 requires an explicit access-token type (`at+jwt` or `application/at+jwt`) and required claims including `iss`, `exp`, `aud`, `sub`, `client_id`, `iat` and `jti`. The target verifier now enforces the profile, RS256, HTTPS issuer/JWKS, bounded JWKS size/key count, compatible JWK use/key_ops and server-side membership lookup.
- RFC 8725 requires issuer/subject and audience validation and emphasizes preventing token substitution. The explicit type check prevents an OIDC ID token from being accepted as an API access token.
- The imported upstream ODID overview describes a historical OPMS identity seed, heuristic KYC and an MFA flag that was not enforced. The imported production roles document explicitly warns that localStorage roles, demo invite codes and client-side admin redirects are a browser-local simulation without protected server-side 401/403 enforcement. These are not trusted production authorization inputs.
- No production ODID issuer, audience, JWKS endpoint, membership provisioning API or role contract is confirmed in this target repository. The initial authenticated organization/project/task routes are implemented against configured JWT verification and server-side membership records, but production use remains gated on the actual ODID contract, membership provisioning and permission lifecycle. Cloud workspace file routes and execution-agent routes remain unimplemented.

References: https://www.rfc-editor.org/rfc/rfc9068.html ; https://www.rfc-editor.org/rfc/rfc8725.html ; https://www.rfc-editor.org/rfc/rfc8414.html ; docs/upstream/ODEI_IDENTITY_HOLISTIC_SOURCE.md ; docs/upstream/PRODUCTION_ROLES_SOURCE.md.


## Web dependency security and CI

- CI's first npm audit detected the affected ranges for Vite (through 6.4.3), esbuild (through 0.24.2), Vitest (through 4.1.10), and transitive tinypool (through 2.1.1), including critical worker-option prototype-pollution advisories.
- Decision: upgrade the web toolchain to Vite 6.4.4 and Vitest 4.1.12; retain a blocking npm audit job at high severity or above. Keep the audit active so future dependency changes are checked rather than relying on a one-time version pin.
- CI also audits declared Python dependencies with pip-audit, scans repository history/working tree with Gitleaks, and runs CodeQL for Python and JavaScript/TypeScript.

Primary sources: https://github.com/advisories/GHSA-82fw-gwwq-j7x9 ; https://github.com/advisories/GHSA-qxg6-89mg-rqv8 ; https://github.com/advisories/GHSA-67mh-4wv8-2f99 ; https://github.com/advisories/GHSA-5gmw-xhrv-c9v3 ; https://github.com/pypa/pip-audit ; https://docs.github.com/en/code-security/code-scanning/introduction-to-code-scanning/about-code-scanning-with-codeql.


## Responses API state retention and local-code consent

- Responses are stored for at least 30 days by default when `store` is omitted or true. The Responses API supports `store: false` to disable application-state storage; stateless multi-turn flows must replay prior output items rather than depend on persisted response IDs.
- OpenAI API data is not used to train models by default unless the customer opts in. Abuse-monitoring logs may still retain content for up to 30 days by default; Zero Data Retention or Modified Abuse Monitoring eligibility/configuration is a separate account-level control. Do not describe `store=false` as Zero Data Retention.
- Decision: every NEXUS planner/agent call requires an explicit trusted-caller consent flag before task or workspace text is sent to a cloud model. Apply secret redaction to tasks, context, tool results and final output. Keep Responses `store=false` and manually replay bounded tool history. Do not add a browser-controlled consent boolean to a cloud API route without server-side user/session binding and an auditable consent record.

Primary sources: https://developers.openai.com/api/docs/guides/conversation-state ; https://developers.openai.com/api/docs/guides/your-data ; https://developers.openai.com/api/reference/python/resources/responses/methods/create.


## MongoDB transaction integrity for task and audit records

### Findings
- PyMongo Async sessions support start_transaction() as an async context manager; each operation participating in the transaction must receive the same session. An exception aborts the transaction; normal context exit commits.
- MongoDB multi-document transactions provide atomicity across documents and collections, but require a replica-set or sharded-cluster deployment. Standalone MongoDB deployments do not support multi-document transactions.
- A session must be used sequentially; a single AsyncClientSession is not thread-safe and must not be shared across concurrent operations.

### Decisions
- NEXUS task state, ordered task_events and corresponding audit_events are written in one MongoDB transaction for task creation and approve/cancel transitions. If audit insertion fails, task state and lifecycle events roll back.
- MongoAuditEventStore.append accepts an existing session and forwards it to the insert operation; it does not open an independent session.
- Keep a real MongoDB replica-set integration test in CI in addition to fast fake-transaction unit tests. Do not claim the transactional feature is verified against a real server until that job passes.
- Configure production MongoDB as a supported replica set or sharded cluster and include transaction availability in deployment readiness checks.

### Primary sources
- https://pymongo.readthedocs.io/en/stable/api/pymongo/asynchronous/client_session.html
- https://www.mongodb.com/docs/languages/python/pymongo-driver/current/crud/transactions/
- https://www.mongodb.com/docs/manual/core/transactions/
- https://www.mongodb.com/docs/manual/core/transactions-production-consideration/

- Verification update (2026-11-20): the real MongoDB 7.0 replica-set integration test passed in API CI [44794850821](https://github.com/helloinnovators1/odeistudio/actions/runs/44794850821), job `mongodb-integration`. It covered planned-task creation, rollback on simulated audit failure, and successful approval. This is not a substitute for production Atlas connection testing or broader failure/retention testing.

- Implementation update (2026-11-20): `/api/v1/health/ready` now checks both `ping` and `hello`; standalone topology is not ready for the NEXUS task/audit transaction requirement. Tests cover replica set, mongos, standalone and unavailable MongoDB responses.

## Agent harness security and operational research refresh — 2026-12-21

### Current findings

Recent agent-harness and tool-governance research reinforces the existing ODEI architecture decisions:

- **Separate model judgment from deterministic authority.** The model may interpret repository context and propose an action; server-side policy must independently decide whether the principal, tenant, project, resource, tool, arguments, environment and current state authorize it.
- **Treat skills and MCP schemas as interfaces, not authorization.** Tool discovery, prompt instructions and skill descriptions do not grant access. The execution gateway must validate typed/versioned contracts and enforce action-level policy.
- **Use action-level approval and ephemeral authority.** High-impact actions require a human-visible intent/diff, approval bound to canonical arguments and exact identity/resource scope, and short-lived one-use authorization.
- **Make side effects recoverable and auditable.** Persist intent before dispatch, record result/receipt after dispatch, use idempotency and reconciliation for uncertain outcomes, and preserve identity, policy decision, approval, execution ID and artifact digest.
- **Isolate code execution beyond the tool gateway.** Untrusted code should run without ambient credentials and with outbound network denied unless a specific egress policy permits it. Tool authorization does not replace execution isolation.
- **Instrument the whole agent lifecycle.** Trace model requests, tool calls, policy decisions, execution, verification and recovery using OpenTelemetry GenAI conventions; do not put secrets or raw private source content into telemetry.
- **Keep human review and protected release gates.** Agent-produced changes remain reviewable proposals; independent CI/security checks, protected branches and staged rollout remain authoritative.

### ODEI implementation decisions

1. Keep NEXUS write-capable tools disabled until the async trusted approval-to-dispatch bridge is integrated into the actual model-tool loop and passes race, crash-window, restart, tenant-isolation and independent-result-verification tests.
2. Never accept approval IDs, approval objects, tenant IDs, project IDs, identity claims or capability overrides from model-supplied function arguments.
3. Resolve the synchronous GovernedToolRegistry.execute callback versus asynchronous Mongo lifecycle-store boundary in the authenticated API orchestration layer. Do not block the event loop or introduce an untrusted model-controlled approval lookup.
4. Persist an immutable tool-intent record before side effects. For a timeout or process crash after dispatch, mark the outcome uncertain and reconcile using a provider/worker operation ID before retrying; do not blindly repeat a non-idempotent action.
5. Keep provider credentials server-side and inject only scoped, short-lived credentials into the authorized worker boundary.
6. Adopt OpenTelemetry GenAI semantic conventions for spans/metrics/events as an observability contract, with privacy-safe attributes and bounded cardinality.
7. Continue reusing ODEI's MongoDB task/event, tenant authorization, approval, execution-worker and audit architecture; do not add a second competing orchestrator merely to match a vendor workflow.

### Fresh external references

- OWASP GenAI Security Project, **ASI02: Tool Misuse and Exploitation** (2026): https://genai.owasp.org/agentic-applications-2026/asi02-tool-misuse-and-exploitation/
- Microsoft, **Security and governance for agents that execute code**: https://github.com/microsoft/agenticai-design-patterns/blob/main/assets/security-and-governance/agent-security-and-governance/docs/code-execution-governance.md
- OpenTelemetry, **Building an Agent Harness for OTel Instrumentation with GenAI Semantic Conventions and Weaver** (2026-11-12): https://opentelemetry.io/blog/2026/agent-harness-genai-instrumentation/
- OpenTelemetry GenAI Semantic Conventions: https://github.com/open-telemetry/semantic-conventions-genai
- HashiCorp Consul, **Agentic Runtime Fabric**: https://developer.hashicorp.com/consul/docs/agentic-mesh
- Harness, **Official MCP Server**: https://github.com/harness/mcp-server

These references inform design and verification requirements; they do not establish that the corresponding capability is implemented or accepted in ODEI.

## December 2026 agent-harness and supply-chain research update — 2026-12-21

### New evidence

- UNU's July 2026 runtime-layer framework identifies bounded iteration, read-only parallelism, controlled writes, resumable sessions, scoped permissions, trajectory retention and lifecycle hooks as convergent production patterns. This supports treating the harness—not the model alone—as the unit of agent reliability and governance.
- A 2026 systematic review of runtime enforcement reports that enforcement is most commonly placed at tool/action boundaries or inside the runtime/harness, while OS/process-level enforcement is less frequently studied. It highlights durable authorization, multi-agent delegation, partial-effect recovery and standardized evaluation as open research problems.
- Microsoft's November 2026 post-training supply-chain research demonstrates why coding-agent trust cannot rely solely on expected model behavior or evaluation results; independent controls and observability must remain outside the model.
- Vercel's December 10, 2026 agent-harness comparison distinguishes interactive IDE/CLI agents from durable unattended production harnesses and compares model routing, interfaces, isolation and deployment trade-offs. ODEI should preserve a common governed runtime while exposing different user experiences.

### Resulting ODEI decisions

1. Treat the model-harness-environment combination as the evaluation unit. Benchmark task success together with tool correctness, security denials, recovery, evidence quality, latency and cost.
2. Maintain a separate deterministic policy boundary for every consequential action. Model reasoning, retrieved repository instructions, MCP descriptions and skill text never confer authority.
3. Keep read-only inspection and safe parallel analysis distinct from controlled writes. Parallelize read-only indexing, diagnostics and independent review; serialize or transactionally coordinate conflicting writes.
4. Persist bounded trajectory/checkpoint state and explicit intervention records. A resumed run must revalidate identity, project, tool contract, environment fingerprint and approval scope.
5. Treat model/provider supply chain, tool descriptions, skills, MCP servers and generated plans as untrusted inputs. Add provenance and review to provider/model configuration changes and tool-schema updates.
6. Keep the production harness provider-agnostic. Select model routing by task and policy, but keep authorization, durable state, audit, worker isolation and recovery under ODEI control.
7. Expand evaluation from patch correctness to episode-level evidence: original request, plan, context provenance, policy decisions, tool intents/results, test commands/environment/exit codes, repair history, human approvals and final artifact hashes.

### Primary research references

- UNU, **Engineering and Governing the Agent Harness** (2026-07-21): https://unu.edu/publication/engineering-and-governing-agent-harness-technology-and-policy-framework-runtime-layer
- **Beyond Guardrails: Runtime Enforcement for Secure AI Agents** (2026 systematic review): https://www.icck.org/article/abs/jrsc.2026.526903
- Microsoft Security Research, **Trained to betray: How post-training supply chain attacks hijack coding agents** (2026-11-12): https://www.microsoft.com/en-us/security/blog/2026/11/12/trained-to-betray-how-post-training-supply-chain-attacks-hijack-coding-agents/
- Vercel, **9 best agent harnesses in 2026 compared** (2026-12-10): https://vercel.com/i/best-agent-harness
- OpenAI, **Harness engineering: leveraging Codex in an agent-first world**: https://openai.com/index/harness-engineering/

Research is not implementation evidence. The above findings change ODEI's design/evaluation priorities; they do not reclassify a module as built.
