# ODEI Studio Global Ecosystem Research and Engineering Map

**Research refresh:** 2026-12-25  
**Repository:** `helloinnovators1/odeistudio`  
**Product:** ODEI Studio, an African-built AI-native development operating system (AI-DOS), powered by ODEI AI. NEXUS is its autonomous engineering system.  
**Release status:** Production NO-GO. This research is an engineering map, not a release certification.

## Executive direction

Build ODEI as one coherent product with an ODEI-owned control plane and durable task model. Learn from external products and research, but do not introduce competing orchestration frameworks as ODEI's runtime. Preserve the MongoDB-backed task/run/event/lease model, organization/project authorization, Companion boundary, governed approvals, worker isolation, and audit architecture.

The most important engineering distinction is between an agent that can propose work and a system that can safely carry work through execution, verification, recovery and accountable completion. NEXUS must progress through:

1. Understand the request and authorized project context.
2. Produce a dependency-aware plan with explicit acceptance criteria.
3. Route only to capabilities granted to the requesting principal and project.
4. Pause for explicit approval of sensitive/write operations.
5. Consume the exact approval atomically at dispatch.
6. Execute in a bounded, isolated worker or Companion capability.
7. Independently verify the result and preserve evidence.
8. Repair only within bounded policy and budget.
9. Recover deterministically after interruption, process death or worker replacement.
10. Return a reviewable diff, test evidence, audit trail and human acceptance decision.

## 1. Global research domains and ODEI design implications

| Domain | Systems and patterns to study | ODEI target and design constraint |
|---|---|---|
| AI-native IDE | Cursor, Claude Code, GitHub Copilot, Continue | Responsive desktop/tablet/mobile Studio shell; Explorer, editor, terminal, problems/output, project context and integrated NEXUS. Avoid making the chat panel a detached product. |
| Autonomous software engineering | OpenHands, SWE-agent, Aider, coding-agent harness research | Repository-aware plan/implement/test/repair/review loop. Preserve evidence, bounded retries, diffs and explicit user control. |
| Durable orchestration | LangGraph, durable workflow engines, event-sourced systems | Borrow checkpointing, resumability, deterministic state transitions and human interrupts. Implement these in ODEI's own task/run state machine rather than adding a competing orchestration core. |
| Agent decomposition | OpenHands SDK, multi-agent coding research, specialist reviewer patterns | Planner, implementer, test engineer and reviewer with role ceilings, isolated workspaces, parent/child identity, leases and explicit handoffs. Parallelism must not bypass approvals. |
| Model routing | OpenAI, Anthropic, Gemini, DeepSeek, Groq, Together, Fireworks, Mistral, Azure | Provider-neutral registry, capability metadata, context limits, routing policy, budgets, retries, health and usage reconciliation. |
| Local inference | Ollama, LM Studio, vLLM, llama.cpp | Local provider discovery, health checks, model/context metadata and explicit local-vs-cloud routing. No silent privacy downgrade. |
| Repository intelligence | Tree-sitter, language servers, compiler APIs, ASTs, embeddings, Qdrant patterns | Project-scoped file/symbol/import/reference/dependency indexes; incremental refresh, deletion propagation, provenance and retrieval evaluation. |
| Tool and extension ecosystem | MCP, skills, GitHub App, browser automation | Typed/versioned schemas, exact capability grants, tenant/project scope, least privilege, per-client consent, revocation and dispatch-time rechecks. |
| Identity and tenancy | OIDC, OAuth 2.1, PKCE, JWKS, RBAC/ABAC | ODID issuer/client/audience/scope lifecycle; exact callback validation; server-side membership and role authorization on every sensitive route. |
| Execution isolation | OCI, rootless containers, gVisor, Kata, microVMs, worktrees | Dedicated workers, immutable images, default-deny egress, resource quotas, workspace isolation, bounded artifacts and kill switches. |
| Local desktop bridge | Electron security, IPC capability design, code signing and update systems | Pairing, origin/path validation, OS-handle-relative reads/writes, signed one-use capabilities, journaled apply and recoverable installers. |
| Cloud and deployment control plane | Vercel, VPS, Docker, Kubernetes, cloud APIs | MAC-owned provider adapters, environment revisions, approvals, secret references, deployment ledger, reconciliation and rollback. |
| Operations and observability | OpenTelemetry, SLOs, incident response, audit systems | MAD telemetry, correlated audit events, alert delivery, MTTR, operational runbooks and tested rollback. |
| Data and persistence | MongoDB transactions, indexes, change streams, backup/PITR | Keep one canonical task/run/event store; use transaction-capable topology, idempotency, bounded queries, restore testing and tenant isolation. |
| Automation | Durable queues, schedulers, idempotency, event triggers | Persistent jobs, retry policy, deduplication, cancellation, lease fencing and restart recovery. |
| Training and evaluation | Dataset lineage, isolated training jobs, model registries, benchmark suites | Signed job envelopes, isolated workers, quotas, checkpoints, provenance, evaluation and gated promotion. Training execution remains disabled until isolation is accepted. |
| Multimodal | Image understanding, speech/dictation, realtime voice, video and screen capture | Consent-led staged rollout: image/screenshot, dictation, live voice, video upload, camera/screen share. Validate upload scanning, safe decoding, retention and model routing. |
| Product design and accessibility | IDE interaction models, responsive design, WCAG practices | Shared design tokens and Google Fonts across modules; keyboard/focus/screen-reader coverage, reduced motion and deterministic viewport testing. |
| CI/CD and supply chain | GitHub Actions, CodeQL, dependency audit, SBOM and provenance | Exact-head required checks, reproducible builds, signed artifacts, dependency remediation, independent review and protected-main governance. |
| Evaluation and benchmarks | SWE-bench family, E2E-SWE, OmniCode, CodeScaleBench, AgentSWE, retrieval/security benchmarks | Evaluate task completion, patch correctness, regression rate, retrieval precision, tool misuse resistance, recovery, latency and cost. Never infer benchmark success from a demo. |

## 2. External research: lessons to adopt, not frameworks to copy

### OpenHands
OpenHands separates the user-facing workspace from the agent server, automation services and execution environment. Its current ecosystem supports local, self-hosted and hosted backends, schedules/events, skills, plugins and MCP. ODEI should preserve the same separation of responsibilities: Studio renders and steers; NEXUS plans and governs; workers execute; Companion mediates local workspace access. Do not let the browser UI become an execution authority.

### LangGraph and durable workflow patterns
LangGraph documents durable execution, streaming, persistence and human-in-the-loop interrupts. The transferable lesson is explicit state, checkpoints and resumable transitions. ODEI should implement these semantics in its own MongoDB-backed lifecycle, with transactionally persisted state and versioned events, rather than adopting LangGraph as a second task engine.

### Aider and repository maps
Aider's repository map provides symbol-level context and its edit loop can run linters/tests and use failures to guide repairs. ODEI should combine language-aware symbol maps with strict context budgets, provenance and test evidence. Retrieval should be measurable and incremental, not a one-time file dump.

### MCP and tool security
The MCP specification emphasizes user consent and control, privacy and tool safety. MCP security guidance adds client-specific consent, exact redirect validation and single-use state; OWASP recommends least privilege, scoped credentials and full parameter review for sensitive operations. ODEI must treat tool descriptions and model-generated arguments as untrusted. Authorization must be server-enforced and bound to the exact tool, canonical arguments, principal, organization, project, conversation and run.

### MongoDB and durable events
MongoDB change streams provide event-driven observation of collection/database changes on replica sets and sharded clusters. They can support operational notifications and projections, but do not replace ODEI's transactional task state, idempotency, lease fencing or explicit recovery logic. Production acceptance also requires backup/PITR and restore drills.

### Vercel deployment environments
Vercel distinguishes Preview from Production: previews support QA without changing the live production domain; production deployments update user-facing domains. ODEI's release flow must validate an exact preview build and browser behavior before production promotion. A READY build alone is not proof that production traffic is served by that deployment.

## 3. Current 30-module inventory

The row-level catalog is authoritative for the exact per-module evidence and gates: [Canonical Module Catalog](MODULE_CATALOG.md).

**Protected-main evidence classification:** 4 built foundations, 24 partial/in progress, 2 planned/not built.  
**Research-branch classification:** 4 built foundations, 26 partial/in progress, 0 wholly unstarted. M29 is partial there because a read-only CLI prototype exists on unmerged PR #403; the Agents Window and cloud/background runtime are not implemented. These counts are branch-specific and must not be mixed.

| ID | Module | Current classification |
|---|---|---|
| M01 | API service foundation, config and health | Built foundation |
| M02 | ODID browser authentication and identity | Partial |
| M03 | Organization, project, tenant access and role policy | Partial |
| M04 | Local Companion pairing and bounded read-only workspace | Built foundation |
| M05 | Workspace editor, browser and multi-card UI | Partial |
| M06 | NEXUS chat and streaming | Partial |
| M07 | Durable owner-scoped conversations | Built foundation |
| M08 | Attached-excerpt inspection tools | Partial |
| M09 | Durable task records and append-only task events | Built foundation |
| M10 | Task planning, approval and execution lifecycle | Partial |
| M11 | Patch proposal creation and review | Partial |
| M12 | Companion-approved local patch apply | Partial |
| M13 | Repository indexing, intelligence and retrieval | Partial |
| M14 | Durable execution runs, events and history | Partial |
| M15 | Isolated OCI execution sandbox | Partial |
| M16 | Execution worker lifecycle and fleet operations | Partial |
| M17 | Parallel agents and worktree orchestration | Partial |
| M18 | MAC server-enforced platform RBAC | Partial |
| M19 | MAC environment revisions and approvals | Partial |
| M20 | MAC deployment ledger and worker | Partial |
| M21 | MAD telemetry, incidents and alerting | Partial |
| M22 | MCP gateway and tool governance | Partial |
| M23 | GitHub App and repository integration | Partial |
| M24 | Electron desktop host and privileged bridge | Partial |
| M25 | MAC synthetic demo-data controls | Partial |
| M26 | CI, unit/integration/browser automation and supply-chain checks | Partial |
| M27 | Authenticated browser QA, accessibility and visual regression | Partial |
| M28 | Complete autonomous agent loop: tools, verify, repair, review | Partial |
| M29 | Agents Window, CLI, cloud/background agent experiences | Planned on protected main; partial prototype on research branch |
| M30 | Provider/infrastructure operations and production release | Partial |

Built foundations are deliberately narrow. They do not imply production-ready product modules.

## 4. Evidence-backed engineering snapshot — 2026-12-25

### Implemented foundations
- FastAPI service configuration and health/readiness foundations.
- Local Companion pairing and bounded read-only workspace access.
- Owner-scoped durable conversations with bounded transcripts and optimistic concurrency.
- MongoDB-backed task/event persistence foundations.

### Implemented increments on unmerged branches
- NEXUS continuation/stop-resume and worker fencing primitives; live governed dispatch remains incomplete.
- MongoDB durable governed approval store and concurrency tests; approval issuance/consumption is not yet connected to the actual model-tool loop.
- Strict recursive tool-schema validation, non-finite JSON rejection and negative-path tests.
- Companion multi-file journal/recovery hardening and crash-injection test branches.
- Repository index path-budget, symlink/reparse-point and incomplete-scan fail-closed hardening.
- Tenant/project-scoped MCP grant and endpoint validation work.
- Read-only CLI for task/event/run/history inspection and package entry point.
- Responsive Studio/IDE stylesheet and expanded viewport tests in PR #406.

### Current active PR evidence (all unmerged unless explicitly stated)
- **#399** dependency remediation: DOMPurify override/lockfile and node-gyp/tar-v8 compatibility. Exact-head API CI, Security Scanning and Desktop Release all passed.
- **#400** separate node-gyp compatibility slice: API CI and Desktop Release passed; its Security Scanning fails against the vulnerable mainline web dependency baseline. #399 already carries the combined fix.
- **#401** governed tool argument canonicalization rejects NaN/infinity; exact-head API CI, Security Scanning and API Container Build passed.
- **#402** live model-tool-loop regression proving an unapproved governed tool is rejected before handler dispatch; exact-head workflows passed.
- **#403** read-only NEXUS CLI and owner-scoped task-history API; API CI 9/9, Security Scanning 5/5, container build passed.
- **#404** installable read-only CLI package; API CI 9/9, Security Scanning 5/5, container build passed.
- **#405** README/module count reconciliation; exact-head Security Scanning passed.
- **#406** responsive Studio/IDE correction: web build and 28 Playwright tests passed; CodeQL, secret scanning, Python and desktop dependency audits passed. Its web dependency audit fails because it is based directly on main and inherits the Monaco -> DOMPurify advisory. Desktop Release was queued at the last refresh. No preview deployment was created due Vercel free daily API deployment quota.
- **#376** durable governed approval store; **#377** dispatch binding negative-path tests; **#378–#380** checkpoint/schema/Companion lease hardening; **#381–#398** additional smoke, MCP, repository-index, Companion crash-recovery and catalog reconciliation slices. Check each exact PR head before treating its checks as current.

A PR, branch or passing workflow is not merged implementation and is not production acceptance.

## 5. Parallel workstreams and acceptance gates

| Priority | Workstream | Immediate engineering sequence | Exit evidence |
|---|---|---|---|
| P0 | NEXUS governed dispatch | Connect the durable approval consumer to the real model-tool dispatcher; canonicalize and bind exact arguments and actor/tenant/project/conversation/run; atomic one-use consumption; durable result/evidence reconciliation; process-kill and competing-worker tests. | Mongo replica-set tests prove exactly one dispatch; replay/mismatch/expiry/audit-failure denial; restart recovery; independently verified output. |
| P0 | Dependency and desktop release | Land the reviewed DOMPurify override and node-gyp/tar-v8 compatibility through the dependency PR; rerun all exact-head audits and packaging; remove redundant/conflicting dependency branches. | Web audit clean; Linux/Windows/macOS packaging; no audit suppression; signed artifact provenance later. |
| P0 | Responsive production frontend | Keep responsive changes isolated; test exact preview across phone/tablet/desktop and authenticated routes; verify no horizontal overflow. | Exact preview URL, viewport/browser evidence, accessibility checks; production promotion only through release gate. |
| P1 | Companion transactions | Continue fault injection before/after every journal, fsync, namespace mutation, external edit and receipt boundary; ensure rollback preserves external edits. | Deterministic subprocess crash recovery and Windows/POSIX parity, idempotent terminal receipts. |
| P1 | Repository intelligence | Finish bounded enumeration and fail-closed behavior; integrate language-aware symbol/reference index; incremental invalidation and provenance. | Fixture corpus with retrieval precision/recall, deletion propagation, resource-budget and tenant-isolation tests. |
| P1 | MCP and GitHub integrations | Complete exact scope-pair authorization, tenant-admin grant lifecycle, revocation and dispatch-time rechecks; production GitHub App/webhook acceptance. | Denial tests for wrong org/project/client, stale grants, replay, token expiry and malicious endpoint/redirect inputs. |
| P1 | ODID and tenant policy | Complete production OIDC/PKCE/JWKS validation, invitation/provisioning/transfer lifecycle, route-by-route isolation tests. | Two-tenant staging E2E; issuer/audience/client/key rotation and outage fail-closed evidence. |
| P1 | MAC/MAD operations | Complete provider and secret-manager adapters, revision approvals, idempotent deploy/reconcile/rollback, telemetry and incident delivery. | Non-production provider acceptance, audit atomicity, alert/SLO/MTTR and rollback drill. |
| P1 | Worker and parallel agents | Integrate isolated worktrees, durable child identity, role ceilings, leases/checkpoints, DAG gates and cancellation into the ODEI task model. | Worker crash/reclaim, workspace isolation, duplicate delivery, cancellation and parent-child evidence tests. |
| P2 | Agents Window and CLI | Extend read-only CLI after live ODID acceptance; build Agents Window, session discovery, steering/queue/stop/resume and signed distribution. | Authenticated browser journeys and signed Windows/macOS/Linux release artifacts. |
| P2 | Multimodal | Harden image ingestion, then dictation, realtime voice, video and camera/screen sharing in staged increments. | Malware/safe-decode, privacy disclosure, retention, cancellation and provider-routing tests. |
| P2 | Training | Design signed training job envelopes, isolated dataset/workers, lineage, quotas, checkpoints and evaluation registry. | Reproducible isolated jobs and independent evaluation/promotion gates before execution is enabled. |
| P2 | UX, accessibility and design system | Consolidate shared tokens/Google Fonts, settings, keyboard/focus/screen-reader support and deterministic visual snapshots. | WCAG-oriented automated/manual review and viewport matrix. |
| P0 | Production readiness | Verify canonical MongoDB source, secret rotation, ODID, dedicated API/workers, object storage, backups/PITR, monitoring, WAF, staging and rollback. | Signed release manifest, restore drill, tenant isolation, staging E2E, canary and explicit release decision. |

## 6. Security and release invariants

- No write-capable NEXUS tool until the real dispatch path consumes a trusted, exact, one-use approval and survives replay, process death, concurrency and audit failure.
- No model-controlled tool arguments can mint or alter authorization.
- No production database cutover until canonical data source, access controls and restore path are confirmed.
- No credentials in source, browser bundles, model context or audit logs.
- No untrusted code execution on the API/web host; workers require hardened isolation and default-deny egress.
- No training execution before isolation, quota, lineage and evaluation acceptance.
- No MCP connection or local command configuration without clear user consent and scoped authorization.
- No PR/CI result is treated as a merge or production release.
- No production promotion until an exact preview or staging build has been tested and a documented release decision is recorded.
- Preserve the ODEI Studio product identity; Zuri OS is only a separate integration/deployment-host context.

## 7. Research references

- [OpenHands documentation: architecture and product boundaries](https://docs.openhands.dev/overview/introduction)
- [OpenHands Agent Canvas architecture](https://github.com/OpenHands/OpenHands/blob/main/docs/architecture.md)
- [LangGraph overview: durable execution, streaming and human-in-the-loop](https://langchain-ai.github.io/langgraphjs/)
- [LangGraph interrupts and checkpointing](https://langchain-ai.github.io/langgraph/concepts/human_in_the_loop/)
- [Aider repository map](https://aider.chat/docs/repomap.html)
- [Aider linting and testing loop](https://aider.chat/docs/usage/lint-test.html)
- [MCP specification: security and trust & safety](https://modelcontextprotocol.io/specification/2025-06-18)
- [MCP security best practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices)
- [OWASP MCP Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html)
- [MongoDB Change Streams](https://www.mongodb.com/docs/manual/changestreams/)
- [Vercel deployment environments](https://vercel.com/docs/deployments/environments)
- [Vercel deployment lifecycle](https://vercel.com/docs/deployments)
- [SWE Atlas research](https://scale.com/blog/swe-atlas-complete)
- [E2E-SWE benchmark](https://arxiv.org/abs/2609.38335)
- [OmniCode benchmark](https://arxiv.org/abs/2602.02262)
- [CodeScaleBench technical report](https://github.com/sourcegraph/CodeScaleBench/blob/public/docs/technical_reports/TECHNICAL_REPORT.md)
- [AgentSWE](https://github.com/VectorSpaceLab/AgentSWE)
- [Agent Retrieval Bench](https://github.com/eyuansu62/agent-retrieval-bench)
- [SecureVibeBench](https://aclanthology.org/2026.acl-long.1107/)
- [ABC-Bench](https://aclanthology.org/2026.findings-acl.1142/)

Research sources are design inputs, not evidence that ODEI implements or passes those systems' capabilities.
