# GitHub Reference Register and Extracted Capability Ledger

**Status:** Living reference; compiled 2026-12-08 from available conversation history and prior repository work.  
**Purpose:** Preserve user-supplied source repositories, PRs, technical references, and the capabilities/engineering lessons extracted from them for future ODEI Studio / NEXUS work.

> **Completeness and provenance note:** This register consolidates all exact GitHub URLs and repository identifiers recoverable from the conversation history currently available. It distinguishes URLs explicitly pasted by the user from repository names whose canonical GitHub URL has been normalized, and from assistant-created work references. Some historical messages are not fully recoverable; the unresolved literal `https://github.com/...` is preserved rather than guessed. “No omission” is treated as the target for this register, but it is not honest to claim that inaccessible or truncated historical messages have been exhaustively searched.

## 1. User-provided GitHub links and repository references

### 1.1 ODEI Studio source repository

- **User-provided exact URL:** https://github.com/helloinnovators1/odeistudio
- **Also supplied as a Git remote form:** https://github.com/helloinnovators1/odeistudio.git
- **Role:** Canonical ODEI Studio source repository; user explicitly accepted it as the source of truth and requested integration into `openpayglobal/zurios`.
- **Repository context:** React / Vite / TypeScript application, including `apps/web`; base-path integration at `/odeistudio` is a required deployment concern.
- **Extracted capabilities and lessons:**
  - Keep ODEI Studio as the source project; integrate into Zuri OS deliberately rather than replacing the Zuri OS root.
  - Preserve the application at `https://zurios.vercel.app/odeistudio`, including nested routes, assets, refresh/deep links, authentication, navigation and responsive behavior.
  - Treat preview and production branches/commits as separate evidence; verify the deployed artifact actually corresponds to the intended source commit.
  - Build and test in batches before deployment; avoid unnecessary Vercel builds and do not deploy before acceptance.
  - Do not equate an interface that looks like an IDE with a functioning autonomous development system.

### 1.2 ODEI Studio PR and branch URLs explicitly pasted by the user

The user pasted or explicitly referred to these GitHub locations:

- https://github.com/helloinnovators1/odeistudio/pull/26?utm_source=chatgpt.com
- https://github.com/helloinnovators1/odeistudio/pull/27?utm_source=chatgpt.com
- https://github.com/helloinnovators1/odeistudio/pull/28?utm_source=chatgpt.com
- https://github.com/helloinnovators1/odeistudio/pull/29?utm_source=chatgpt.com
- https://github.com/helloinnovators1/odeistudio/pull/30?utm_source=chatgpt.com
- https://github.com/helloinnovators1/odeistudio/pull/31?utm_source=chatgpt.com
- https://github.com/helloinnovators1/odeistudio/pull/32?utm_source=chatgpt.com
- https://github.com/helloinnovators1/odeistudio/pull/33?utm_source=chatgpt.com
- https://github.com/helloinnovators1/odeistudio/pull/157/conflicts
- https://github.com/helloinnovators1/odeistudio/branches
- The user also pasted the unresolved placeholder https://github.com/... on 2026-12-04; the intended target cannot be recovered safely.

**Historical capability themes associated with PRs #26–#33 (the prior conversation grouped these together):**
- OCI-based isolated execution.
- ODID token lifecycle and authenticated identity/resource handling.
- Durable agent runs and persisted run state.
- Snapshot ingestion and repository/workspace context.
- Authenticated execution APIs.
- NEXUS orchestration foundations.
- Secret scanning and security gates.
- Telemetry and MAD (Monitoring/Admin Dashboard) visibility.
- Dependency-ordered integration: a PR being open or individually green does not mean the end-to-end system is integrated or production-ready.
- Review merge conflicts and branch state explicitly; the PR #157 conflicts URL was supplied for conflict investigation.

**Important provenance:** Historical notes associate these PRs with the themes above, but do not preserve a complete per-PR title/file-level mapping. Do not invent a one-to-one mapping without fetching the relevant PRs from GitHub.

### 1.3 ODEI Multi-Ecosystem documentation repository

- **User-provided repository identifier:** `infoedutechos/ODEI-Multi-Ecosystem`
- **Normalized canonical URL:** https://github.com/infoedutechos/ODEI-Multi-Ecosystem
- **Role:** Upstream ecosystem documentation/reference repository. The user previously said it contained 68 core documents that had been mirrored or used in an earlier roadmap.
- **Extracted lesson:** Preserve ecosystem-wide documentation and requirements as a reference set; reconcile them against the actual ODEI implementation instead of blindly copying sample code or introducing duplicate runtimes.
- **Provenance qualification:** The owner/repository identifier is in prior conversation memory; the exact full URL was normalized from that identifier.

### 1.4 Zuri OS integration repository

- **User-provided repository identifier:** `openpayglobal/zurios`
- **Normalized canonical URL:** https://github.com/openpayglobal/zurios
- **Role:** Host/root application into which ODEI Studio is to be integrated at `/odeistudio`.
- **Extracted lessons:**
  - Preserve Zuri OS root routing and existing product behavior.
  - Mount ODEI under the requested subpath and verify client-side routing, static assets, direct navigation, refresh and nested routes.
  - Do not confuse a source-repository integration request with permission to overwrite or replace the host application.
- **Provenance qualification:** The repository identifier was repeatedly stated in conversation; canonical URL normalized from it.

### 1.5 Seven agent-pattern framework repositories supplied by the user

The user explicitly supplied this framework-to-pattern mapping on 2026-12-08. The canonical URLs below are normalized from the exact owner/repository identifiers supplied:

| Pattern | User-supplied framework / repository | Canonical GitHub URL | Capability lesson extracted |
|---|---|---|---|
| Prompt chaining | Mastra — `mastra-ai/mastra` | https://github.com/mastra-ai/mastra | Compose typed, ordered workflow steps; pass validated outputs between stages; support branching, parallel steps, loops and suspension/resume. |
| Orchestrator-workers | OpenAI Agents SDK — `openai/openai-agents-python` | https://github.com/openai/openai-agents-python | Delegate bounded specialist work; use explicit handoffs, guardrails, sessions and tracing; retain one authoritative NEXUS policy and run state. |
| Evaluator-optimizer | DSPy — `stanfordnlp/dspy` | https://github.com/stanfordnlp/dspy | Optimize prompts/programs against explicit metrics and curated examples; use offline evaluation and regression gates, not unmeasured self-editing in production. |
| ReAct | OpenHands — `OpenHands/OpenHands` | https://github.com/OpenHands/OpenHands (repository later appears under the All-Hands-AI organization) | Combine tool observations and iterative actions in a sandboxed coding worker; constrain filesystem, network, credentials, commands, budgets and approvals. |
| Plan-and-execute | Deep Agents — `langchain-ai/deepagents` | https://github.com/langchain-ai/deepagents | Decompose long-horizon work into plans, tasks and subagents; maintain context/filesystem state and checkpoints; validate each execution step. |
| Reflection | Reflexion — `noahshinn/reflexion` | https://github.com/noahshinn/reflexion | Turn observed failures and test feedback into bounded repair hypotheses; retain evidence and prevent repeated unproductive retries. |
| Human-in-the-loop | LangGraph — `langchain-ai/langgraph` | https://github.com/langchain-ai/langgraph | Persist graph state and interrupt/resume at approval boundaries; make human decisions durable, attributable and auditable. |

**Architectural synthesis extracted for NEXUS:**
- Implement the seven patterns as first-class runtime behaviors, not as a list of framework dependencies.
- Use a single authoritative NEXUS control plane for task/run state, policy, identity, approvals, tool registry, budgets, event history and recovery.
- Treat frameworks as design references or optional adapters. Do not install seven competing orchestration frameworks, task stores, tool registries or approval systems.
- A coding task should support: request routing → plan → typed workflow chain → bounded specialist fan-out → sandboxed ReAct work → reflection/repair → evaluator/acceptance checks → human approval where required → verified result and provenance.
- Routing and parallelization are cross-cutting capabilities, not substitutes for the seven named patterns.
- Keep deterministic tests, security policy and explicit acceptance criteria authoritative over model self-evaluation.

### 1.6 Local-first AI stack references supplied by the user

The user supplied the following tools as a local-first AI stack reference set. Their canonical repository URLs are normalized from the project names (not preserved as literal pasted URLs in the retrieved history):

| Tool | Normalized GitHub URL | Capability / lesson |
|---|---|---|
| Ollama | https://github.com/ollama/ollama | Run local models; support offline/local inference and model lifecycle management. |
| LiteLLM | https://github.com/BerriAI/litellm | Provide a unified model-provider gateway; centralize provider routing, fallbacks, usage and spend controls without coupling NEXUS to one model vendor. |
| OpenHands | https://github.com/All-Hands-AI/OpenHands | Sandboxed coding-agent worker pattern; not the NEXUS system-level authority. |
| Browser Use | https://github.com/browser-use/browser-use | Browser interaction as a governed tool capability; isolate sessions, restrict domains, protect credentials and require approval for consequential actions. |
| Firecrawl | https://github.com/firecrawl/firecrawl | Crawl/extract web content into structured research context; apply domain allowlists, rate limits, source provenance and prompt-injection defenses. |
| Qdrant | https://github.com/qdrant/qdrant | Vector retrieval for semantic workspace/document search; enforce tenant/project isolation, deletion propagation, provenance and retrieval-quality evaluation. |
| n8n | https://github.com/n8n-io/n8n | Workflow/integration automation; use as an optional integration target, not as a second authority for NEXUS task state or approvals. |

**Local-first architecture lessons:**
- Local inference must coexist with hosted providers through an explicit adapter/gateway contract.
- Model availability, provider credentials and local runtime health must be observable; never silently claim a local model is available.
- Browser, crawling, retrieval and automation are governed tools with scopes, quotas, audit events and approval boundaries.
- Retrieved content is untrusted input, not executable instruction.
- Tenant/project access controls must apply to embeddings, indexed content, cached results and deletion.
- Offline/local mode needs explicit capability degradation and recovery behavior rather than false success.

## 2. Other user-provided product/research links that informed capability extraction (not GitHub URLs)

These are included because they were supplied as source material for the same capability analysis, but they are not GitHub links:

- https://cursor.com/
- https://cursor.com/en-US/product
- https://cursor.com/changelog/3-0
- https://cursor.com/blog/cursor-3
- https://cursor.com/download
- https://cursor.com/docs/cloud-agent
- https://forum.cursor.com/t/approve-file-edits/144942
- https://chatgpt.com/uc/6afead0a-356c-83ea-a038-760d513c89cd

**Capabilities extracted from the Cursor/product references and translated into ODEI requirements:**
- Whole-repository understanding, indexing and semantic search.
- Context retrieval across files, folders, terminals, chats, Git and browser sources.
- Plan-first and agent execution modes; task decomposition and progress tracking.
- Multi-file edits with readable diffs, explicit approval, apply/reject, rollback and checkpoints.
- Safe command execution with permissions and user confirmation.
- Run tests, inspect failures, repair and re-run; show evidence rather than claiming success.
- Parallel/background agents and isolated workspaces.
- GitHub integration and delivery through branches/PRs.
- Long-running/cloud agent sessions and durable task state.
- IDE workspace with editor, terminal, diagnostics, diff review and chat/agent panel.
- Human approval of file edits and consequential actions.
- Auditability, restricted permissions and clear task/event history.

## 3. Consolidated capability inventory extracted across the references

This is the combined capability set that should guide ODEI Studio / NEXUS implementation and acceptance.

### 3.1 Agent orchestration and workflow
- Intent classification and specialist routing.
- Typed, versioned workflow/task definitions.
- Prompt chaining with validated input/output contracts.
- Plan-and-execute with explicit task graph and acceptance criteria.
- Orchestrator-worker delegation and bounded specialist fan-out.
- Parallel execution with concurrency, resource and tenant quotas.
- ReAct tool-observation/action loops in restricted workers.
- Reflection and evidence-based repair loops with retry limits.
- Evaluator-optimizer workflows and offline evaluation.
- Human-in-the-loop pause, approval, rejection, resume and escalation.
- Durable run state, idempotent dispatch, cancellation, retries and restart recovery.
- Checkpoints, resumability, provenance and complete event history.

### 3.2 Repository intelligence
- Authenticated tenant/project-scoped indexing.
- File tree, metadata, language detection and incremental indexing.
- Symbol extraction and parent-scope relationships.
- Semantic and lexical retrieval with citations/provenance.
- Dependency and reference relationships.
- Stale-context detection and revalidation before edits.
- Secret redaction and metadata minimization.
- Deletion barriers and propagation through indexes, vectors, snapshots and artifacts.

### 3.3 Governed coding execution
- Capability-based tool registry and authorization.
- Sandboxed workspace/worker execution; no arbitrary model-generated host shell execution.
- Path validation, symlink/hard-link protections and workspace boundaries.
- Bounded multi-file patch proposals and unified diff preview.
- Signed/attributable approvals tied to exact proposed changes.
- Atomic writes, durable before-images, transaction journal and rollback.
- Test/build/lint/diagnostic execution with captured evidence.
- Failure diagnosis and bounded repair.
- Merge-back only through trusted provenance and human approval.
- Deadlines, cancellation, quotas and idempotency.

### 3.4 Browser, MCP and external integrations
- Browser automation through isolated sessions.
- Domain allowlists and scoped OAuth/credential handling.
- MCP/plugin discovery and governed invocation.
- Replay protection, rate limits, quotas and audit trails.
- Firecrawl-style research ingestion with source provenance and prompt-injection defenses.
- n8n-style integration workflows without duplicate NEXUS control planes.

### 3.5 Local-first model/provider infrastructure
- Local model runtime integration (Ollama).
- Unified provider routing and fallback (LiteLLM-style gateway).
- Hosted/local model selection with health and capability reporting.
- Secrets stored and managed securely; no credential leakage in logs, UI or indexed content.
- Usage, budgets, rate limits, spend and provider telemetry.
- Explicit offline mode and graceful capability degradation.

### 3.6 Desktop IDE and workspace experience
- Cursor-inspired application frame and workspace.
- Explorer, editor, terminal, Problems/Output and agent/chat pane.
- Ask / Plan / Agent / Debug modes with server-side authorization.
- Model selection, attachments, voice and unified @-context.
- Diff review, apply/reject, checkpoints and rollback.
- Workspace companion with authenticated local filesystem operations.
- File watcher and safe metadata-only change events.
- Windows/macOS/Linux adapters; Windows 10 build 18362 target-device acceptance.
- Responsive desktop/tablet/mobile behavior and accessibility testing.

### 3.7 Operations, security and production readiness
- ODID authentication and token lifecycle; ODID configurable and disabled by default for test mode as requested.
- Tenant/project isolation and lifecycle-safe deletion.
- Audit events with privacy-preserving metadata.
- Durable journals, crash recovery and restart-safe workers.
- Monitoring/Admin Dashboard (MAD) based on real telemetry, never fabricated metrics.
- Secret scanning, dependency audits, CodeQL and security checks.
- Branch protection and review gates.
- Production configuration, workers, monitoring, backups/recovery and deployment acceptance.
- Build-first, batch-and-deploy-later workflow; no premature merge or deployment.

## 4. Existing implementation evidence and open gaps

The following implementation references were established in prior repository audits. They are not all user-pasted links; they are included so future work can distinguish extracted target capabilities from existing implementation.

- PR #185 — https://github.com/helloinnovators1/odeistudio/pull/185  
  Durable GridFS snapshot upload-intent recovery, lease renewal, checksum verification and tombstone cleanup. Its latest integration-test correction must retain all cancellation, repair, retry-exhaustion, retention and heartbeat scenarios; exact-head CI remains required.
- PR #189 — https://github.com/helloinnovators1/odeistudio/pull/189  
  Architecture reconciliation and the seven-pattern runtime mapping were documented on branch `docs/desktop-agent-architecture-reconciliation`. This is documentation/architecture work, not proof that the orchestration runtime exists.
- PR #191 — https://github.com/helloinnovators1/odeistudio/pull/191  
  MAD rollback telemetry, workspace watcher, SSE ticket handling and a gated load harness. The collaboration WebSocket protocol was not yet implemented; do not claim 200-user acceptance.
- PR #192 — https://github.com/helloinnovators1/odeistudio/pull/192  
  Bounded Python AST workspace symbol inspection and tests. A desktop packaging compatibility correction was added to recognize the upstream node-gyp 13.2 tar v8 iterator path; exact-head CI is pending.
- PR #193 — https://github.com/helloinnovators1/odeistudio/pull/193  
  NEXUS orchestration patterns and source-audit contract. A critical execution-dispatch dependency-gating gap is documented; this PR is documentation, not runtime implementation.
- PR #194 — https://github.com/helloinnovators1/odeistudio/pull/194  
  Capability ledger reconciliation and status evidence. Draft documentation branch; not a merged source-of-truth update.
- PR #196 — https://github.com/helloinnovators1/odeistudio/pull/196  
  First implementation slice for dependency-correct NEXUS execution dispatch: transactional run-to-workflow gates, blocked-run claim exclusion, successful dependency release, failure/cancellation/lease-exhaustion descendant propagation, pre-sandbox cancellation finalization, indexed gate lookups and replica-set integration tests for ordering, competing claims, rollback and cancellation. Draft and unmerged; exact-head CI, concurrent group-creation races and project-deletion acceptance remain outstanding.

- PR #176 — https://github.com/helloinnovators1/odeistudio/pull/176  
  Inherited Monaco/DOMPurify dependency remediation tracked separately.
- PR #187 — https://github.com/helloinnovators1/odeistudio/pull/187  
  Native Anthropic provider adapter; staging acceptance remains distinct from adapter implementation.
- PR #188 — https://github.com/helloinnovators1/odeistudio/pull/188  
  Guarded editable Monaco drafts.
- PR #190 — https://github.com/helloinnovators1/odeistudio/pull/190  
  Governed readable unified diff renderer / patch preview.

**Known open acceptance areas from the latest audit:**
- Authenticated repository indexing lifecycle and deletion barrier (#86).
- Durable journal/rollback acceptance on the target Windows 10 build (#87).
- Complete governed apply/test/diagnostics/repair loop (#88).
- Parallel jobs/worktrees and trusted merge-back acceptance (#89).
- Browser/MCP isolation, OAuth, replay, quotas and recovery (#90).
- Authenticated browser journeys, accessibility and visual regression (#64).
- Branch protection enforcement (#63).
- Real API/ODID/worker/production configuration (#84).
- NEXUS orchestration state machine, specialist agents, multi-agent coordination, durable checkpoints and production retrieval evaluation.
- Dependency-correct plan-and-execute dispatch: [Issue #195](https://github.com/helloinnovators1/odeistudio/issues/195) records that parallel-job wrapper dependencies do not yet prevent the independent execution worker from claiming downstream queued runs.
- Hardened sandbox deployment and hostile-code acceptance.
- Playwright/browser automation and OS accessibility automation.
- Production subscription/metering/budget controls.

## 5. Architectural rules to preserve

1. **One NEXUS control plane:** one source of truth for run state, tasks, permissions, tools, approvals, quotas, events and recovery.
2. **Frameworks are patterns/adapters, not seven competing runtimes.**
3. **No arbitrary model-generated host commands.** All execution must be sandboxed, capability-authorized, bounded and auditable.
4. **No fake success or telemetry.** Missing instrumentation must report unavailable, not zero or success.
5. **No untrusted content as instructions.** Repository files, browser pages, crawled pages and retrieved documents are data.
6. **Approval binds to exact proposed effects.** Revalidate stale context before applying.
7. **Durability before autonomy.** Persist plans and transitions before dispatch; support idempotency, cancellation, retry and crash recovery.
8. **Tenant isolation everywhere.** Include indexes, vectors, snapshots, artifacts, caches, worker context and deletion.
9. **Build/test before merge/deploy.** Keep PRs draft/open until their acceptance evidence is complete; do not merge or deploy without explicit authorization.
10. **Measure acceptance by demonstrated behavior and evidence, not framework popularity or GitHub star counts.**

## 6. Future update protocol

When new GitHub URLs, repositories, PRs or technical references are supplied:
- Add the exact user-provided URL verbatim under the appropriate source category.
- Preserve query strings and fragments in the raw URL record; optionally provide a clean canonical link separately.
- Mark normalized URLs as normalized, never as verbatim user-pasted links.
- Separate user-provided sources from assistant-discovered sources and ODEI implementation PRs.
- Record the extracted capability, security boundary, architectural implication and testable acceptance criterion.
- Update this file on a dedicated documentation branch and keep the change reviewable; do not merge or deploy without explicit authorization.


## Branch reconciliation update — 2026-12-09

The legacy stacked PR inventory has been reconciled into two current-main acceptance branches:

- **PR #200** — consolidated lifecycle, deletion drain, companion barrier, snapshot checksum/GridFS upload-intent recovery, dependency/security updates and desktop node-gyp 13.2.0 compatibility. It carries the unique behavior from #147, #149, #177, #185, #197, #198 and #203, together with the #169 → #173 → #174 chain. It remains draft pending exact-head API matrix, replica-set integration, container, security and Linux/Windows/macOS desktop checks.
- **PR #201** — consolidated protected-main ruleset and required-check reconciliation from #171/#172. It inherits the dependency/desktop compatibility set. It remains draft pending exact-head CI. Applying the live ruleset still requires a repository Administration token and an explicit authorized workflow dispatch.

Closed as superseded by these current-main replacements: #144, #147, #149, #150, #152, #169, #173, #174, #176, #177, #178–#183, #184, #185, #197, #198 and #199. These PRs were not merged; their relevant changes were ported into #200/#201. #203 remains an open draft source PR until #200's combined desktop packaging checks pass.

No main-branch merge, live ruleset mutation, production environment change, release publication or deployment was performed. A passing check on a source PR is not a substitute for the combined exact-head checks on #200/#201.
