# GitHub Reference Register and Extracted Capability Ledger

**Status:** Living reference; compiled 2026-12-08 and reconciled 2026-12-10 against current GitHub PR heads and CI evidence.  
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
  Closed as superseded after its dependency-aware execution dispatch implementation and tests were ported into consolidated PR #200. The source PR was not merged; PR #200 is the active acceptance branch.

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
9. **Build/test before merge/deploy.** The user's standing authorization permits routine implementation, PR reconciliation, merge and deployment once exact-head checks, independent review and applicable release gates are satisfied. Never bypass branch protection or deploy unverified changes.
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


## Current implementation and acceptance reconciliation — 2026-12-10

This continuation supersedes older statements in this ledger where they conflict with the exact-head evidence below. It does not rewrite historical source provenance.

### Current consolidated PRs

- **PR #200 — current-main lifecycle and execution-dispatch acceptance:** https://github.com/helloinnovators1/odeistudio/pull/200  
  Current head at the time of this update: `ebf8a8988c17c4dc4cf5be69cb9da85747b5fd12`. It now consolidates the #169 → #173 → #174 lifecycle chain, bounded project deletion drains from #147, durable companion deletion barriers, snapshot checksum/GridFS upload-intent recovery from #185, dependency-aware execution dispatch from #196, DOMPurify 3.5.1 and the newer web/desktop dependency set. It also preserves quarantined snapshot GridFS blobs/chunks and blocks project cleanup while quarantine remains. On this head, API Container Build passed; Security Scanning was in progress at the time of observation; API CI's MongoDB integration job passed while the Python matrix/web jobs were still running; Desktop Release had Linux passed, Windows in progress and macOS queued. These are in-progress checks, not a complete acceptance claim.
  - Still missing: owner-authorized project deletion coordinator and cross-resource sequencing; wiring and acceptance of all project artifact/snapshot/index cleanup stages; companion acknowledgement; fault-injected end-to-end restart recovery; Windows 10 build 18362.1256 device acceptance; independent review.
  - Public project deletion remains disabled. Do not mark lifecycle deletion as fully operational.
- **PR #201 — protected-main required-check reconciliation:** https://github.com/helloinnovators1/odeistudio/pull/201  
  Ready for review with squash auto-merge enabled. The exact-head API CI, Security Scanning and API Container Build contexts passed on its prior head; the PR was subsequently updated with the latest reconciliation note and its new exact-head checks were queued/in progress. GitHub reports auto-merge blocked pending an independent approving review under the live main ruleset. The author account cannot self-approve; no bypass was attempted.
- **PR #202 — real local NEXUS AI demo:** https://github.com/helloinnovators1/odeistudio/pull/202  
  Exact head `19be8c11ceb456736e11b82d9cda7e133998c8e0`: API CI and Security Scanning passed, including 147 web unit tests, TypeScript/build, browser E2E, Python matrix, MongoDB integration and production smoke. Desktop Linux and Windows packaging passed; macOS remained queued. Local Ollama live-model execution and target-device acceptance remain outstanding. Desktop IPC now streams bounded NDJSON chunks with request IDs, cancellation and a 1 MiB response ceiling. Local Agent remains restricted to explicitly attached excerpts and read-only tools.
- **PR #194 — this reference/capability ledger:** keep historical URLs and provenance intact, but use this continuation as the current implementation evidence. It is documentation plus a dependency set also consolidated into #200/#201; exact-head CI and independent review are still required.

### Superseded PR reconciliation

- PRs #171 and #172 were closed as superseded by #201, not merged.
- PR #203 was closed as superseded by #200, not merged. Its node-gyp 13.2+/tar v8 version detection and regression test were ported into #200; the web dependency/lockfile changes are superseded by the newer package set in #200.
- PR #196's dependency-gated run dispatch implementation and tests are ported into #200; PR #196 is now closed as superseded, not merged.
- Historical PRs #147, #149, #150, #152, #169, #173, #174, #177, #184, #185, #197 and #199 remain closed, unmerged source branches; relevant code is consolidated in #200 but not yet accepted on main.

### Current capability classifications

| Capability | Classification | Evidence / remaining acceptance |
|---|---|---|
| Real AI chat | Partially operational | Local Ollama HTTP/NDJSON streaming is implemented in browser and desktop bridge; local model discovery is implemented. Live Ollama model/version tests, provider health, cloud adapter credentials and staging tests remain. |
| Streaming | Partially operational | Chunk parsing, output limits, abort and desktop IPC streaming exist. Partial streamed answers now checkpoint to IndexedDB every 512 characters and are persisted on disconnect/cancel; fresh E2E recovery test is queued. Reconnect/resume is not supported by Ollama's generation stream and needs an explicit retry/new-run UX. |
| Model selection | Partially operational | Local Ollama models are discovered dynamically; authenticated API model catalog and provider resolver exist. Cloud provider credentials, model availability and routing/fallback acceptance remain. |
| Workspace context | Partially operational | Desktop-selected files and bounded excerpts are supported with sensitive-path filtering and secret redaction. Full repository inspection, ignored-file policy validation and tenant-scoped index retrieval acceptance remain. |
| Conversation history | Partially operational | Local IndexedDB history supports listing, selection, reload restoration and bounded messages. Latest E2E also tests partial-stream recovery after a disconnect; storage quota/corruption and multi-tab conflict acceptance remain. |
| Plan | Partially operational | Authenticated durable task planning and dependency-aware execution are implemented; dispatch-gate changes and replica-set tests are consolidated into #200. End-to-end plan creation, restart recovery, approval and completion evidence remain. |
| Agent | Partially operational | Local Agent can invoke only three bounded read-only tools over explicitly attached files. Governed backend tools, sandboxed write/apply, budgets, provenance and bounded repair acceptance remain. |
| Debug | Partially operational | Local and authenticated inspection paths exist; no verified end-to-end diagnosis → fix → test → evidence loop across supported languages yet. |
| Patch review | Partially operational | Guarded Monaco drafts and readable unified diff review are in #188/#190. Multi-file apply, stale-base rejection, approval binding and rollback across crash/restart need full acceptance. |
| Execution workers | Partially operational | Transactional claims, leases, retry handling, cancellation and dependency propagation are consolidated in #200; exact-head API CI including MongoDB replica-set tests passed. Live worker process restart, contention/load and deletion-drain fault injection remain. |
| Repository intelligence | Partially operational | Tenant-scoped indexing/retrieval and AST symbol inspection foundations exist. Full indexing lifecycle, tenant-safe deletion, retrieval-quality evidence and repository-scale acceptance remain. |
| MAC | Partially operational | Environment draft/review/promote/rollback and ODID enable/disable foundations exist. Complete provider catalog/secret metadata, provider validation, credential rotation and real deployment integrations remain. |
| MAD | Partially operational | Execution telemetry, incidents, rollback and workspace watcher foundations exist in #191. Operational dashboards, alerting, event replay, SLOs and incident drill acceptance remain. |
| Desktop companion | Partially operational | Electron workspace bridge, local model IPC streaming, terminal/browser surfaces and packaging checks exist. Windows 10 build 18362 target-device, crash recovery, signing/update and hostile-path tests remain. |
| MCP/browser | Partially operational | Browser shell and integration foundations exist. Secure OAuth, domain policy, replay protection, quotas, durable sessions and end-to-end automation acceptance remain. |
| Provider integrations | Partially operational | OpenAI-compatible provider and Anthropic adapter/unit tests exist. Live staging acceptance, provider failover, rate limits, metering and credential rotation remain. |
| Tenant/project lifecycle | Partially operational | Project write fencing, tombstones, companion lease/snapshot safeguards and artifact cleanup primitives exist in #200. Owner-authorized deletion coordinator, all-resource drain, restart/fault recovery and deletion completion evidence remain. |
| Production deployment | Not accepted | No production release until independent review, branch-protection checks, authenticated browser/API/ODID config, live provider tests and target-device acceptance pass. |

### Authorization and release posture

The user has granted standing authority for routine code edits, tests, PR creation/update/reconciliation, merges and deployments. This does not override GitHub's live branch protection: the connected author cannot approve their own PR, and no bypass is available. Production deployment remains NO-GO until the applicable exact-head checks, independent review, authenticated browser/API/ODID configuration, tenant lifecycle recovery and target-device acceptance are complete. Production secrets must not be read, copied or exposed.

## Autonomous implementation status — 2026-12-10

- **PR #200 — lifecycle and execution integration:** exact head `630ab69a65cf02c0dcd9f38888c654d1c160293f`; API CI, API Container Build and Security Scanning passed on this exact head. Desktop Release was queued. The branch includes dependency-aware execution-run dispatch bound transactionally to parallel-job groups, terminal outcome propagation, cancellation finalization before sandbox startup, replica-set tests, tenant-scoped artifact cleanup validation and blocker reporting. It remains draft because owner-authorized project deletion coordination and cross-resource crash recovery are not fully accepted.
- **PR #202 — real local NEXUS demo:** exact head `cd604683289329b74805b6be24a0e0019414c56c`; fresh API CI and Security Scanning were pending at the latest check. It contains local Ollama discovery/streaming, constrained desktop IPC, IndexedDB history, bounded explicit-file context, read-only local Agent tools, caller-state immutability, and a new E2E test for partial streamed-answer recovery after disconnect/reload. Previous exact-head API/security and Linux/Windows packaging passed; live Ollama and target-device acceptance remain.
- **PR #201 — ruleset and required-check reconciliation:** exact head `46d7be2150877dd7ef00dfe7ef976de614558e3a`; API CI, container build and security passed; desktop release queued. Squash auto-merge is configured, but GitHub still requires an independent approving review. No bypass or self-approval was attempted.
- **PR #194 — capability ledger:** exact head `e1aed9b067acade41394cd2b936cc9c7a67264c0`; API CI and Security Scanning passed; Desktop Release queued. This commit updates classifications and records latest evidence; its own new checks must pass before merge.
- **PR #187 — Anthropic adapter:** exact head `2a6ec04c008e5246c1759bcd179b6f6fca74f583`; API CI, container build and security passed; desktop queued. Live provider staging remains.
- **PR #188 — guarded Monaco editing:** exact head `7f006fdcb0f269f42f16cfd6b3f21cf03f23f99d`; API CI and security passed; desktop queued.
- **PR #190 — unified diff review:** exact head `df5d539dbd1de0c4da13f0e5fa94eb13469a553e`; API CI/security/desktop checks were queued or pending at last observation.
- **PR #191 — MAD telemetry/workspace watcher:** exact head `e9e7c105763b91c2949f18eeb6f9da726f282d20`; API CI, container and security were pending; desktop queued.
- **PR #192 — Python AST symbols:** exact head `727712a1328e316fe40dd87ce10d71b97c25e534`; API CI, container and security passed; desktop queued.
- **Acceptance boundaries:** no PR has been merged or deployed by this update. CI evidence is tied to exact commits and does not prove live Ollama/cloud credentials, Windows 10 build 18362 target-device acceptance, complete project deletion, or production NEXUS write/repair autonomy.

### Open pull-request inventory — 2026-12-10

The GitHub open-PR query returned exactly 11 open pull requests. This is the complete open set observed in this reconciliation snapshot; check state is exact-head evidence, not a mergeability or production-acceptance claim.

| PR | Feature / purpose | Latest observed head | Exact-head status at snapshot |
|---:|---|---|---|
| #187 | Anthropic provider adapter | `4313d3887b5220c429936cebd89fd0293f10e7c3` | API CI, container build and security passed; desktop queued; live provider staging test remains. |
| #188 | Guarded in-memory Monaco editing | `e32ed9720da76104de92c1fd599edca361ae0e66` | API CI and security passed; desktop queued. |
| #189 | Desktop workspace-agent architecture documentation | `a75d05e16caa0980e79fe5c9a33337a13b0d6600` | API CI and security passed; desktop queued. |
| #190 | Governed code diff review screen | `f83e8c84fd63cf863bfdd5ad9b7da13ce2ba530b` | API CI and security passed; desktop queued. |
| #191 | MAD rollback telemetry and secure workspace watcher | `b190a94c84aac52a229a3a8b298d263d485b9c54` | API CI, container build and security passed; desktop queued. |
| #192 | Bounded Python AST workspace symbol inspection | `0c645ff277d5a72b2c1cf558612041fc9ff5f49f` | API CI, container build and security passed; desktop queued. |
| #193 | Governed NEXUS orchestration-pattern documentation | `69d3aa4ec58677f78c4395e992184e1454d2ff15` | API CI and security passed; desktop queued. |
| #194 | GitHub reference and capability ledger | `518198cfc24c0be2643dfb386bca8a1721671184` | API CI and security passed; desktop queued. |
| #200 | Project lifecycle, deletion-drain and dependency dispatch | `630ab69a65cf02c0dcd9f38888c654d1c160293f` | API CI, container build and security passed; Linux desktop passed, Windows in progress and macOS queued. |
| #201 | Protected-main ruleset and required-check reconciliation | `46d7be2150877dd7ef00dfe7ef976de614558e3a` | API CI, container build and security passed; desktop queued; independent approving review still required. |
| #202 | Real AI chat in local NEXUS demo | `8207ed1a4667a4ad41b13b1c90ab6bc8ee1bf26a` | New IndexedDB reload-persistence E2E test added; fresh API CI, security and desktop checks queued. Previous head passed API/security and Linux/Windows packaging; macOS was queued. |

The older source PRs #196, #203, #171 and #172 are closed as superseded, not merged. Their relevant code or workflow changes were ported to #200/#201. The older #144/#147/#149/#150/#152/#169/#173/#174/#177/#184/#185/#176/#178–#183/#197–#199 set is also closed as superseded after consolidation; preserve their branch history for audit, but do not count them as open work.

**Review and merge constraints:** all exact-head green checks remain subject to the live required-check set, independent review, and feature acceptance. Draft status is intentional for #187–#193, #200 and #202 until their remaining gates are satisfied. No review requirement or branch protection is bypassed.

### Exact-head status refresh — 2026-12-10 10:52 UTC

| PR | Current head | Freshest evidence |
|---:|---|---|
| #187 | `2a6ec04c008e5246c1759bcd179b6f6fca74f583` | API CI, API Container Build and Security Scanning passed; Desktop Release queued. Includes strict Anthropic output-token validation and regression cases. |
| #188 | `7f006fdcb0f269f42f16cfd6b3f21cf03f23f99d` | API CI and Security Scanning passed; Desktop Release queued. Includes the before-unload warning for unsaved in-memory drafts. |
| #190 | `df5d539dbd1de0c4da13f0e5fa94eb13469a553e` | Fresh API CI and Security Scanning pending; Desktop Release queued. Diff renderer now caps output at 10,000 rows / 1 MB and reports truncation; regression tests added. |
| #191 | `e9e7c105763b91c2949f18eeb6f9da726f282d20` | Fresh API CI, API Container Build and Security Scanning pending; Desktop Release queued. Watcher root is revalidated at startup after selection. |
| #192 | `727712a1328e316fe40dd87ce10d71b97c25e534` | API CI, API Container Build and Security Scanning passed; Desktop Release queued. AST parser recursion exhaustion is contained with a structured error. |
| #194 | `84dbd4ac2e32184fe2c50978e42cf6a52a559385` | API CI and Security Scanning passed; Desktop Release queued. |
| #200 | `630ab69a65cf02c0dcd9f38888c654d1c160293f` | API CI passed, including **25/25** MongoDB replica-set integration tests; API Container Build and Security Scanning passed. Linux and Windows desktop packaging passed; macOS queued. |
| #201 | `46d7be2150877dd7ef00dfe7ef976de614558e3a` | API CI, API Container Build and Security Scanning passed; Desktop Release queued. Independent approving review remains required. |
| #202 | `b5c8ac70c1405de352b697941954ee2e1599e49e` | API CI passed: 147 web unit tests, 29 Playwright E2E tests including IndexedDB reload persistence, Python matrix, MongoDB integration and production smoke. Security Scanning passed. Desktop Release queued; live Ollama and target-device acceptance remain outstanding. |

The inventory above supersedes the earlier table's head SHAs/statuses. The open PR count remains 11. Green API/security checks do not waive the remaining desktop platform matrix, independent reviews, live provider staging, project deletion coordination, or target-device acceptance.
