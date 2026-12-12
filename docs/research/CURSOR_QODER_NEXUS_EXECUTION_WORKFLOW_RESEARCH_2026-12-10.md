# Cursor and Qoder Chat-Panel Execution Workflow Research

**Research snapshot:** 2026-12-10  
**Scope:** Publicly documented Cursor and Qoder capabilities and their implications for ODEI Studio NEXUS.  
**Status:** Research and architecture guidance only. Public documentation does not reveal every private implementation detail. A documented capability is not evidence that ODEI has implemented it.

## 1. Executive findings

Both platforms demonstrate that an AI coding chat panel is an execution control surface, not merely a text conversation. A mature workflow connects user intent, trusted context, planning, authorization, tools, execution, verification, review and evidence-backed completion.

- **Cursor's strongest patterns:** the agent harness (instructions + model + tools), repository-aware context, editable Plan Mode, interactive tool execution, long-running/parallel agents, cloud and self-hosted execution, debugging and automated review.
- **Qoder's strongest patterns:** Ask/Agent separation, a plan-before-execution boundary, explicit multi-file change states, granular access modes, task monitoring and steering, worktree isolation, specialist subagents and reusable extension packages.
- **NEXUS should combine these ideas** while retaining ODEI's stronger tenant/project authorization, explicit consent, local companion trust boundaries, durable execution/recovery and MAC/MAD governance.

Do not conflate product surfaces. Cursor IDE, cloud agents, automations and self-hosted workers are related but distinct. Qoder IDE chat, its JetBrains Agentic Chat plugin, Qoder desktop, Qoder CLI and the older Quest experience are also distinct. Qoder Quest has a retirement notice and is not the design target.

## 2. Cursor — chat-panel and execution workflow

### 2.1 User-facing lifecycle

1. **Intent and mode:** the developer submits a goal. Ask supports explanation/exploration; Plan investigates and proposes a sequence; Agent performs authorized work; debug/review workflows diagnose and inspect results.
2. **Context discovery:** repository search, codebase indexing, project instructions/rules and selected context help the agent understand the codebase.
3. **Plan Mode:** for complex work, investigate first, then create an editable Markdown plan with file/path references and steps. The user can refine it before implementation. Plans can be saved under the documented `.cursor/plans/` area.
4. **Agent tool loop:** an agent harness combines instructions, a model and tools. Tools can include file read/edit, search, terminal and connected MCP capabilities. Tool activity is surfaced to the user.
5. **Live steering:** users can watch progress, interrupt, redirect or add instructions during work.
6. **Verification/debugging:** run relevant commands/tests and use debugging-oriented workflows to inspect runtime behavior.
7. **Review:** inspect diffs, ask the agent to find issues, and use source-control/pull-request workflows for handoff.
8. **Long-running/delegated work:** cloud/background agents and multi-agent patterns support work that outlives one interactive turn. Planner/worker/judge-style patterns divide exploration, implementation and evaluation.
9. **Execution location:** cloud agents can use isolated remote environments. Self-hosted machine patterns allow execution in a user's environment while orchestration/inference may remain a separate service boundary. These are different trust and deployment models.

### 2.2 Notable engineering capabilities

- **Agent harness:** instructions, model and tools are the operating pieces. A capable model alone is not a complete agent.
- **Repository indexing:** Cursor engineering material describes incremental indexing using file/directory change structures, syntactic chunking, embeddings and caching. Retrieval is filtered against current repository contents. These are vendor-published design claims, not an independent benchmark or a promise that all content is always indexed.
- **Long-running agents:** planning, task decomposition, worker execution, evaluation and human approval can be coordinated across longer tasks. Parallelism requires task boundaries and ownership.
- **Automations:** event-triggered or scheduled workflows extend work beyond a manually opened chat.
- **Self-hosted execution:** execution on a user's machine is a separate environment boundary; it does not imply that orchestration and inference are entirely local.
- **Review/debug:** issue-finding, review and runtime debugging make verification a first-class phase.

### 2.3 Cursor safety lessons

Cursor documents allowlist/sandbox/classifier-style command and tool controls in some review/auto-run workflows, plus hooks and sandboxed terminals. A model/classifier decision is not a security boundary. NEXUS must enforce authorization and execution policy in trusted server, companion and worker code. Hooks can add audit, redaction and guardrails, but cannot replace server-side policy, process isolation or explicit approval.

## 3. Qoder — chat-panel and execution workflow

### 3.1 Product-surface distinctions

- **Qoder IDE:** coding environment with Ask and Agent modes.
- **Qoder Agentic Chat plugin:** JetBrains-oriented chat integration with its own documented interaction/history behavior.
- **Qoder desktop:** separate task-oriented agent workspace with task creation, monitoring, queued steering and review.
- **Qoder CLI:** terminal-oriented task execution, permission modes and subagent capabilities.
- **Qoder Quest:** older experience with a retirement notice; do not base current NEXUS design on it.

Capabilities in one surface must not be assumed to exist identically in another.

### 3.2 IDE Ask and Agent lifecycle

1. **Ask:** answer questions, explain code and suggest changes without directly modifying project files.
2. **Agent:** accept a coding objective and use repository context, planning, tools, file edits and terminal commands under configured permission policy.
3. **Plan first:** for complex work, investigate and create an editable plan/to-do list. The documented plan boundary prevents file changes and command execution until the user approves the plan.
4. **Tool use:** documented tools include codebase/file/directory search, web search/retrieval, file viewing/modification, terminal and terminal output, code-problem inspection, memory and MCP.
5. **Multi-file change lifecycle:** visible states include Generating, Applying, Applied and Review. Users can accept/reject individual file changes and partially handle changed files.
6. **Terminal visibility:** command execution follows permission policy; commands can require confirmation, and background commands expose running state and later output.
7. **Review/recovery:** JetBrains Agentic Chat documentation describes action history/checkpoints and a revert path for changes in the current conversation. A checkpoint does not reverse arbitrary external side effects.

### 3.3 Qoder desktop task workflow

The separate desktop workflow makes a task a first-class object:

- Create a task with objective, workspace/device, constraints, attachments, selected model/executor and access mode.
- Monitor live to-dos, generated artifacts and Skills/MCP activity.
- Queue, edit, reorder or steer follow-up instructions while work continues.
- Review artifacts and inspect diffs before committing or handing work back.
- Use worktrees to isolate parallel work and make handoff/review explicit.

Documented access choices include ask-every-time/default, auto-approval that asks on potential risk, and full-access modes. Enterprise policy may constrain them. A workspace boundary or worktree is not itself authorization.

### 3.4 Subagents, skills and extensions

Qoder documents specialist subagents with independently configurable prompts, tools, models, permissions, runtime limits and hooks. Supported workflows allow parallel execution with independent contexts and worktree isolation. Plugins can package Skills, MCP servers, Agents, Commands, Rules and Hooks. This suggests a useful distinction: a skill is reusable expertise/instructions; a tool is a separately authorized capability.

### 3.5 Repository intelligence and data boundaries

Qoder documentation describes initial and incremental indexing, ignore-file support (including `.gitignore` and `.qoderignore`) and cross-project indexing. Published limits and data-handling statements may vary by surface/account. Claims about file-count limits, embedding uploads, source-file disposal and retained vectors are vendor statements, not independently audited guarantees. NEXUS must implement its own consent, exclusions, tenant fencing, retention and deletion controls.

## 4. Comparative synthesis

| Dimension | Cursor pattern | Qoder pattern | NEXUS implication |
|---|---|---|---|
| Modes | Ask/Plan/Agent plus debug/review | Ask/Agent with plan-first flow | Server-enforced Ask, Plan, Agent/Build and Debug semantics |
| Planning | Editable repository-aware Markdown plan | Editable plan and live to-dos | Durable plan artifact, acceptance criteria, dependencies and approval barrier |
| Tool loop | Instructions + model + tools | Rich tools with visible policy/command state | Typed scoped registry; every call bound to actor, tenant, project and run |
| Multi-file changes | Live diffs and iteration | Generating → Applying → Applied → Review; per-file decisions | Durable per-file change states and granular review |
| Execution visibility | Interactive tool activity, long-running agents | Task monitor, to-dos, artifacts, queued steering | Durable event timeline, live logs, progress and steering |
| Long-running work | Cloud/background agents and automations | Task-oriented desktop and background subagents | Resumable runs, leases, checkpoints, cancellation and recovery |
| Parallelism | Planner/worker/evaluator patterns | Specialist subagents and worktrees | Isolated worktrees, dependencies, provenance and approved merge-back |
| Permissions | Tool controls, sandboxing, hooks and policy | Ask/auto/full access modes, configurable subagent policy | Default-deny capabilities; explicit approval for consequential effects |
| Repository context | Semantic/indexed retrieval | Initial/incremental and cross-project indexing | Incremental content-hash index, symbols/dependencies, tenant isolation and citations |
| Verification | Debugging, review and issue-finding | Review and artifact/diff inspection | Tests, diagnostics, browser validation and bounded repair with evidence |
| Recovery | Diff/source-control iteration | Checkpoints/history/revert in supported surfaces | Durable before-images/journal, crash recovery and clear side-effect limits |
| Extensibility | MCP, rules, hooks, automations | Skills, MCP, agents, commands, rules, hooks | Governed extensions with versioning, scope, audit and revocation |

## 5. Recommended NEXUS execution lifecycle

Each phase must have a visible state and a trusted backend counterpart.

1. **Compose:** objective, constraints, project/workspace, attachments, model/provider choice and mode.
2. **Route intent/risk:** classify Ask, Plan, Agent/Build, Debug or specialist task. Classification selects a workflow; it never grants permission.
3. **Engineer context:** resolve authenticated tenant/project, repository index, explicit files, rules, conversation history and relevant memory. Enforce exclusions and provenance.
4. **Plan/clarify:** produce requirements, acceptance criteria, file map, dependencies, risks, tasks and editable plan.
5. **Authorize:** server evaluates identity, membership, tool capabilities, consent, policy, quotas and approval requirements. Plan approval is not execution approval.
6. **Orchestrate:** main agent delegates bounded tasks to specialist subagents, MCP tools or skills with independent scopes and budgets.
7. **Execute in isolation:** select local companion, isolated worktree, OCI sandbox or remote worker according to policy and user choice. Never silently cross trust boundaries.
8. **Stream truthful progress:** durable events for queue, start, tool call, command, output, file state, approval, cancellation, failure and completion. Support steering and replay.
9. **Verify/repair:** run policy-approved tests/builds/diagnostics/security checks; allow bounded repair iterations with explicit budgets and retained evidence.
10. **Review changes:** show per-file/per-hunk diffs, provenance, base hashes, approvals, checkpoints and rollback availability.
11. **Deliver through separate gates:** apply, commit, branch, PR, merge and deploy are distinct actions, each separately authorized and audited.
12. **Report evidence:** state what changed, which checks ran and passed/failed, artifacts, approvals and remaining blockers. Agent narration is not proof.

## 6. NEXUS implementation priorities

### P0 — execution semantics and authorization

- Read-only Ask: no write or execution tools.
- Plan: may inspect permitted context and create a plan; cannot mutate files or run commands before explicit plan approval.
- Agent/Build: stateful execution only through server-authorized tools and selected execution environment.
- Debug: diagnostics only through explicitly authorized capabilities; distinguish observation from repair.
- Bind every request, tool, task, event, artifact and approval to verified actor, tenant, project, workspace and run.
- Enforce policy in API/worker/companion; never trust UI state, model output, repository instructions or a classifier as authority.

### P1 — durable live activity

- Persist ordered event timeline with sequence numbers, timestamps, correlation IDs and replay cursors.
- Show queued/running/waiting-for-approval/cancelling/completed/failed/interrupted states.
- Show tool name, purpose, bounded inputs/outputs, command, working directory, exit status and output truncation.
- Support reconnect, refresh and restart without losing authoritative state.
- Queue/steer instructions with clear ordering and cancellation semantics.

### P2 — reliable change lifecycle

- Per-file states: proposed/generating/applying/applied/reviewed/accepted/rejected/failed/recovered.
- File/hunk diff review with path validation, base/result hashes and provenance.
- Durable transaction journal and before-images for multi-file apply.
- Crash-safe prepare/commit/recovery and idempotent rollback.
- Distinguish filesystem rollback from external effects such as network requests, database writes or deployments.

### P3 — autonomous engineering loop

- Specialist agents with independent prompts, context, tools, permissions, model, budgets and runtime limits.
- Isolated worktrees/workspaces, task dependency graph and ownership.
- Bounded test/build/diagnostic/repair cycles.
- Background runs with durable leases, heartbeats, cancellation, retry and recovery.
- Human-approved merge-back and delivery.

### P4 — repository intelligence

- Incremental content-hash indexing and deletion propagation.
- Syntax-aware chunks, symbols, dependency graph and semantic retrieval.
- Tenant/project fencing, ignored/sensitive path exclusions, secret redaction and retrieval provenance.
- Context citations to exact files/locations.
- Retrieval-quality, freshness, isolation and deletion acceptance tests.

### P5 — extensibility and governance

- Versioned skills, MCP servers, specialist agents, commands, rules and hooks.
- Per-tool schemas, capability scopes, quotas, timeouts, output caps, audit and revocation.
- MAC policy management and MAD operational telemetry.
- Extension provenance, approval, sandboxing and compatibility checks.

## 7. Security and reliability principles

1. **Authorization is not a model decision.** Models/classifiers can recommend; trusted code authorizes.
2. **Auto-approval is high risk.** Default to least privilege and explicit approval for writes, shell, network, credentials, package installation, Git push/merge and deployment.
3. **A checkpoint is not universal rollback.** It cannot undo every external side effect.
4. **A worktree is isolation, not identity.** Bind ownership, tenant/project, run and provenance; prevent shared-worktree races.
5. **Cloud indexing crosses a trust boundary.** Require clear consent, exclusions, encryption, retention, deletion and tenant isolation.
6. **Memory is context, not policy.** Retrieved memory must never grant access or override current authorization.
7. **Completion requires evidence.** Tool results, exit codes, test reports, artifact hashes and review decisions are the source of truth.
8. **Cancellation is a lifecycle.** Record intent, stop new work, signal workers, drain/clean resources and report anything that could not be stopped.
9. **Retries must be idempotent or visibly uncertain.** Avoid duplicate writes and external effects.
10. **Fail closed.** If identity, policy, audit persistence, lease ownership, integrity verification or required isolation is unavailable, do not proceed with consequential actions.

## 8. Mapping to current ODEI/NEXUS foundations

- **Chat/streaming:** extend conversation/SSE flows with durable event replay, interruption recovery and truthful lifecycle states.
- **Task planning:** extend task planning into editable plan artifacts and enforce no side effects before approval.
- **Repository intelligence:** evolve explicit bounded attachments toward incremental tenant-fenced indexing with citations; file selection is not repository indexing.
- **Patch proposals:** extend persisted proposals into per-file/per-hunk review and explicit change states.
- **Local companion apply:** add durable multi-file transaction journaling, before-images, crash recovery and rollback before enabling multi-file writes.
- **Execution engine/runs/workers:** integrate governed tool loops with durable leases, isolation, resumability and bounded repair.
- **Parallel jobs:** add worktree isolation, provenance, dependencies and human-approved merge-back.
- **MCP/tool governance:** typed registry with scope, policy, audit, quotas and revocation.
- **MAC/MAD:** centralize policy/capability administration and operational telemetry without leaking sensitive content.
- **Browser QA:** authenticated end-to-end journeys, accessibility and deterministic visual regression.

Canonical related docs: [NEXUS Chat Operationalisation](../NEXUS_CHAT_OPERATIONALIZATION.md), [NEXUS Execution Chat Panel](../NEXUS_EXECUTION_PANEL.md), [NEXUS agent specification](../NEXUS.md), [NEXUS Task Planning](../NEXUS_TASKS.md), [Execution Runs](../EXECUTION_RUNS.md), [Execution Engine](../EXECUTION_ENGINE.md), [Patch Proposals](../PATCH_PROPOSALS.md) and [Complete Project Architecture](../COMPLETE_PROJECT_ARCHITECTURE.md).

### Status discipline

The existing NEXUS specifications record implemented foundations and open gates. Local demo chat is not authenticated cloud NEXUS; explicit file attachment is not whole-repository indexing; task approval is not execution authorization; one-file apply is not transactional multi-file editing; an execution vertical slice is not proof of hostile-code production isolation; and an assistant response is not proof that tests or delivery occurred.

At the time of this research snapshot, PR #202 (local demo runtime) and PR #205 (complete architecture documentation) were open draft PRs when checked. Recheck status before relying on it. This report implies no merge or deployment.

## 9. Primary public source register

Vendor documentation changes; re-check exact product surface and account plan before implementing compatibility claims.

### Cursor
- [Cursor Agent](https://cursor.com/features/agent)
- [Cursor documentation](https://docs.cursor.com/)
- [Agent best practices](https://cursor.com/blog/agent-best-practices)
- [Plan Mode](https://cursor.com/blog/plan-mode)
- [Codebase indexing](https://cursor.com/blog/codebase-indexing)
- [Scaling long-running agents](https://cursor.com/blog/scaling-agents)
- [Long-running agents](https://cursor.com/blog/long-running-agents)
- [Automations](https://cursor.com/features/automations)
- [Self-hosted machines](https://cursor.com/blog/self-hosted-machines)
- [Security and privacy](https://cursor.com/security)
- [Changelog](https://cursor.com/changelog)

### Qoder
- [Qoder product and IDE](https://qoder.com/)
- [Qoder documentation](https://qoder.com/docs)
- [Agent Mode](https://qoder.com/docs/ide/agent-mode)
- [Agentic Chat](https://qoder.com/docs/ide/agentic-chat)
- [Tools](https://qoder.com/docs/ide/tools)
- [Planning](https://qoder.com/docs/ide/plan-mode)
- [Access permissions](https://qoder.com/docs/ide/access-permissions)
- [Codebase indexing](https://qoder.com/docs/ide/codebase-indexing)
- [CLI](https://qoder.com/docs/cli)
- [Desktop](https://qoder.com/docs/desktop)

---

**Decision:** NEXUS should adopt the combined execution lifecycle and acceptance discipline in this report while preserving ODEI's tenant/project authorization, explicit consent, local companion trust boundary, durable transaction/recovery requirements and MAC/MAD governance. The goal is not feature imitation; it is a safer, more observable and more recoverable engineering execution system.


## 10. Implementation status refresh — 2026-12-11

The implementation has advanced since the original research snapshot; the following are branch-level facts, not merged-production claims:

- [PR #202](https://github.com/helloinnovators1/odeistudio/pull/202) adds a device-local Ollama path for real model discovery, streaming Ask/Debug/Plan responses and a bounded read-only local tool loop. Its API CI, container build and security scanning passed; desktop packaging is still being revalidated.
- [PR #208](https://github.com/helloinnovators1/odeistudio/pull/208), stacked on #202, adds durable structured plan-step dispatch, typed capability routing to deployment-owned digest-pinned profiles, run/snapshot/idempotency binding, artifact-backed verification, bounded retry accounting and durable task verification reports. The artifact verifier and recovery supervisor are now implemented in the branch; exact-head CI is still running.
- [PR #200](https://github.com/helloinnovators1/odeistudio/pull/200) includes the dependency dispatch gate: dependent execution runs are not claimable until predecessor runs complete successfully. Its exact-head API CI, security, container and desktop checks passed. It is ready for independent review, not yet merged.
- [PR #187](https://github.com/helloinnovators1/odeistudio/pull/187) adds the native Anthropic provider adapter; its exact-head API, security, container and desktop checks passed and it is ready for independent review.

Current acceptance limits:
- The Chat Panel still advances one dependency-ready step per explicit user dispatch; upload and execution consent are not silently reused.
- Automatic multi-step scheduling, general source-edit/patch-proposal/apply/rollback integration and a complete model-directed repair/reverification loop remain unfinished.
- Automatic acceptance is limited to supported machine-verifiable test/build/lint criteria. Unsupported semantic criteria fail closed for review.
- Live Ollama acceptance on the target Windows 10 build 18362 device, full authenticated cloud Agent acceptance, restart/fault-injection evidence and production deployment remain outstanding.

Do not describe NEXUS as a fully autonomous coding agent until the complete plan → authorization → tool execution → artifact verification → bounded repair → re-verification → review/evidence journey passes on the exact merged head.
