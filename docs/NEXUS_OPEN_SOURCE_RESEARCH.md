# NEXUS Open-Source Agent Research and Architecture Decisions

**Status:** Adopted architectural research record  
**Project:** ODEI Studio / NEXUS  
**Repository:** helloinnovators1/odeistudio  
**Last reviewed:** 2026-12-12

## Executive decision

NEXUS is intended to become a full autonomous AI coding, development, and deployment agent, with a workflow comparable to leading coding agents such as Cursor Agent, Claude Code, and OpenHands.

Do not install multiple competing agent frameworks into ODEI. Reuse proven patterns and selectively adopt compatible components while retaining ODEI's existing MongoDB-backed task system, tenant isolation, project-owner approvals, execution worker, local companion, and audit architecture. Competing orchestration engines would duplicate state, permissions, retries, and observability, increasing integration and recovery complexity.

Use one ODEI-owned orchestration lifecycle and one canonical task/run state model. Provider adapters, tool adapters, specialist workers, and optional libraries must integrate through typed, versioned contracts.

## Public projects reviewed

These projects are architectural references and potential sources of reusable components. They are not blanket endorsements to copy code. Before adopting any source code, verify its current license, dependency health, security posture, maintenance status, provenance, and compatibility with ODEI's threat model.

### 1. OpenHands

- Repository: https://github.com/OpenHands/software-agent-sdk
- Related platform: https://github.com/All-Hands-AI/OpenHands
- Reuse lessons: explicit agent/runtime boundary; event-driven agent execution; workspace/runtime abstraction; tool-mediated coding actions; resumable and observable engineering sessions; local and remote execution separation.
- ODEI application: use the agent SDK/runtime boundary as a reference for a governed coding worker, but keep ODEI's worker identity, project authorization, snapshot provenance, and execution policy authoritative.
- Do not allow an upstream agent runtime to bypass ODEI approvals, tenant boundaries, or companion apply controls.

### 2. LangGraph

- Repository: https://github.com/langchain-ai/langgraph
- Reuse lessons: graph/state-machine orchestration; durable checkpoints; resumable execution; interrupt and human-in-the-loop approval; conditional routing; bounded retries; parallel branches with explicit joins.
- ODEI application: model the existing NEXUS lifecycle as a durable state graph. Prefer the existing ODEI supervisor and MongoDB persistence; adopt compatible graph concepts or narrowly scoped libraries only where they reduce implementation cost without creating a second source of truth.
- Preserve idempotency, task version checks, lease ownership, and fail-closed recovery.

### 3. Aider

- Repository: https://github.com/Aider-AI/aider
- Reuse lessons: repository maps; symbol-aware context; architect/editor separation; focused file selection; Git-aware patching; lint/test feedback; iterative code repair.
- ODEI application: implement repository indexing and retrieval with file/symbol/dependency metadata; separate planning/reasoning from patch generation; produce reviewable diffs and preserve provenance against immutable snapshots.
- Do not give a model direct unrestricted filesystem write access.

### 4. SWE-agent

- Repository: https://github.com/SWE-agent/SWE-agent
- Reuse lessons: issue-to-change workflows; constrained agent-computer interface; explicit action/observation cycles; reproducible tool interactions; benchmarkable task acceptance.
- ODEI application: use constrained tool interfaces and repeatable acceptance suites for coding tasks. Treat tool outputs and repository content as untrusted inputs.
- Keep shell and browser actions allowlisted, scoped, resource-limited, audited, and cancellable.

### 5. LiteLLM

- Repository: https://github.com/BerriAI/litellm
- Reuse lessons: unified provider interface; provider/model routing; local and hosted model support; retry/fallback policies; usage and cost accounting.
- ODEI application: maintain a provider-neutral model adapter boundary for Ollama, vLLM, OpenAI-compatible providers, Anthropic, and other approved providers. Route using policy, capability, privacy, latency, availability, and budget.
- Provider fallback must never silently change the privacy boundary: local-only requests remain local unless the user explicitly consents to cloud transmission.

## Additional upstreams to evaluate selectively

- MCP specification and SDKs: https://github.com/modelcontextprotocol
  - Standardize tool discovery and invocation through typed schemas, explicit user/server authorization, scoped credentials, audit events, and capability allowlists.
- OpenAI Agents SDK: https://github.com/openai/openai-agents-python
  - Evaluate handoffs, tracing, guardrails, and tool contracts as patterns; do not introduce a competing task store or bypass ODEI's policy layer.
- AutoGen: https://github.com/microsoft/autogen
  - Evaluate multi-agent conversation and delegation patterns only after the single-agent lifecycle is reliable.
- CrewAI: https://github.com/crewAIInc/crewAI
  - Evaluate role/task decomposition and specialist delegation patterns; avoid a second orchestration state model.
- vLLM: https://github.com/vllm-project/vllm
  - Evaluate self-hosted model serving and throughput when deployment capacity requires it.
- Qdrant: https://github.com/qdrant/qdrant
  - Evaluate vector retrieval only if existing search/index infrastructure cannot meet measured retrieval requirements. Vector search must remain tenant/project scoped and source-cited.

## ODEI target architecture

1. **NEXUS Chat Panel:** Ask, Plan, Agent, Debug, Review, and deployment workflows; streaming and clear action/approval state.
2. **Intent and policy gateway:** classify task, bind authenticated identity and project, resolve consent, apply budgets and capability policy.
3. **Repository intelligence:** safe file inventory, incremental indexing, symbol/dependency extraction, hybrid lexical/vector retrieval, exact-snapshot reads, source provenance and freshness.
4. **Model router:** local-first policy, provider capability registry, structured output/tool calling, streaming, retries, fallback, token/cost accounting and privacy-aware routing.
5. **Durable orchestrator:** one ODEI-owned state machine for planning, dependency scheduling, worker dispatch, checkpointing, cancellation, retry, recovery and completion.
6. **Typed tool gateway:** repository read/search, patch proposal, Git, terminal, build/test, browser, deployment, MCP and integrations. Every tool has a schema, policy, scope, budget, timeout, audit and cancellation contract.
7. **Execution workers:** isolated, digest-pinned environments with filesystem/network/process/resource controls, immutable input snapshots, artifact capture and tenant-bound run leases.
8. **Review and apply:** reviewable patches, explicit project-owner approval, fresh base-hash validation, signed one-use companion challenge, durable journal, rollback and recovery receipt.
9. **Verification and repair:** acceptance criteria mapped to tests/evidence; diagnose failed criteria; bounded repair proposal; approval/apply; fresh snapshot; re-run verification.
10. **Observability and records:** durable conversation/task/run/event/evidence records; privacy-safe audit; checkpoints; final report with unresolved criteria and evidence references.

MongoDB remains the canonical durable task and audit data store. Do not introduce separate authoritative task stores in LangGraph, AutoGen, CrewAI, or another framework.

## Required end-to-end lifecycle

Understand request and workspace -> plan with dependencies and measurable acceptance criteria -> route to model/tools/specialists -> obtain required approvals -> execute in governed worker -> stream typed events -> verify against criteria -> diagnose failures -> prepare bounded repair -> obtain approval and apply through the companion -> create a fresh snapshot -> re-run verification -> persist evidence and final report.

Recovery must resume from a durable checkpoint without duplicating side effects. Each side-effecting operation needs a stable idempotency key, lease/ownership check, authorization revalidation, bounded retries, and auditable outcome.

## Non-negotiable safety and privacy rules

- Models never grant themselves capabilities or authorizations.
- Tenant, organization, project, workspace and run scope are validated server-side for every operation.
- Repository content, tool output, browser content and model output are untrusted data.
- No model-generated shell command is executed without a typed allowlisted operation and policy check.
- No silent full-workspace upload. Context and cloud transmission require explicit, request-scoped consent.
- Local-only model requests never fall back to a cloud provider without fresh explicit consent.
- File writes, commits, deployments, destructive actions, and other consequential operations require their defined approval gates.
- Secrets are not placed in prompts, logs, artifacts, source control or audit payloads.
- Workers enforce time, token, cost, process, memory, disk, network and retry budgets.
- Cancellation and lease expiry stop work and clean up processes; recovery reconciles durable state.
- Final success requires artifact-backed acceptance evidence, not merely a successful model response or process exit.

## Delivery priorities and acceptance

| Priority | Workstream | Acceptance |
|---|---|---|
| P0 | Repair PR #208 exact-head CI | All required checks pass |
| P1 | Integrate PR #202 local runtime | Live Ollama acceptance on target device |
| P2 | Complete durable orchestration | Authenticated end-to-end plan, approval, dispatch, verification and recovery |
| P3 | General coding-agent loop | Repository inspect, patch, build, test, bounded repair, evidence |
| P4 | Terminal/browser/Git/deployment tools | Typed, authorized, isolated, observable, cancellable |
| P5 | Streaming and recovery | Durable event stream and restart/resume acceptance |
| P6 | Specialist agents | Dependency-aware delegation, isolated worktrees, join and cancellation |
| P7 | Patch lifecycle | Review, approval, apply, rollback and recovery receipt |
| P8 | Production hardening | Security drills, load, backups, monitoring, deployment and rollback acceptance |

## Current known gaps to track

The operationalisation tracker in `docs/NEXUS_CHAT_OPERATIONALIZATION.md` remains the source of truth for current implementation status. In particular, do not claim full autonomous coding-agent parity until general model-directed multi-step tools, whole-repository indexing, live terminal streaming, specialist/background agents, cross-platform crash/restart acceptance, live provider/device tests, and production-grade isolation have passed their respective gates.

## Decision record

**Adopt:** OpenHands runtime/agent boundary patterns; LangGraph durable state-machine and checkpoint patterns; Aider repository-map and architect/editor patterns; SWE-agent constrained tool-loop and benchmark patterns; LiteLLM provider abstraction and usage-routing patterns; MCP typed integration patterns.

**Do not adopt:** multiple competing orchestration engines or independent task stores. No upstream component may bypass ODEI identity, tenant/project authorization, owner approvals, execution policy, audit, immutable snapshots, companion apply, or recovery guarantees.

**Implementation principle:** reuse patterns and narrowly selected components; keep ODEI as the product, policy authority, durable system of record, and unified autonomous workflow.

## Product workflow benchmarks: Cursor Agent and Claude Code

These are product/workflow benchmarks, not open-source codebases to copy. Their current official documentation helps define the expected user experience and agent harness.

### Cursor Agent benchmark

- Official engineering guidance: https://cursor.com/blog/agent-best-practices
- Architectural lesson: an agent harness combines instructions, tools, and a selected model; tools include file editing, codebase search, terminal execution and related capabilities.
- UX lessons: show work and diffs while the agent is running; let the user stop/redirect work; provide a separate review pass that inspects proposed edits; iterate against tests and code quality.
- NEXUS acceptance implications: live event stream, inspectable tool timeline, reviewable diffs, stop/cancel, explicit review/fix workflow, repository-aware context, test-driven iteration and model-aware routing.

### Claude Code benchmark

- How it works: https://code.claude.com/docs/en/how-claude-code-works
- Official autonomy guidance: https://www.anthropic.com/news/enabling-claude-code-to-work-more-autonomously
- Workflow lessons: project files and instructions, terminal access, Git state, persistent/resumable sessions, checkpoints, permission modes, MCP integrations, skills, subagents, hooks and background tasks.
- NEXUS acceptance implications: project-level agent instructions; resumable sessions; durable file checkpoints and Git-aware recovery; configurable permission modes; scoped specialist agents; lifecycle hooks for formatting/tests/reviews; background task visibility and cancellation.
- Security caution: hooks and shell integrations can execute powerful commands. NEXUS must enforce server-side capability allowlists, isolated workers and approval policy rather than treating a user-facing permission mode as a security boundary.

### Combined parity checklist

NEXUS should be evaluated against these workflows, not just model response quality:

1. Understand a real repository using instructions, search, symbols, dependencies and relevant file context.
2. Plan multi-file work with dependencies and explicit acceptance criteria.
3. Edit through reviewable diffs while exposing tool activity and streaming output.
4. Run terminal, build, test, Git, browser and deployment actions through typed governed tools.
5. Stop, redirect, resume and recover sessions without losing state or duplicating side effects.
6. Review changes independently, find issues, repair within a bounded budget and rerun acceptance.
7. Delegate scoped specialist work and coordinate background tasks with cancellation and result aggregation.
8. Preserve checkpoints, provenance, audit evidence, cost limits and explicit approval boundaries.
9. Support local-first and cloud model choices without silent privacy-boundary changes.

Cursor and Claude Code establish a useful workflow benchmark; OpenHands provides a particularly relevant open-source implementation reference. ODEI should implement equivalent user-visible capability through its own governed architecture rather than imitate proprietary internals.
