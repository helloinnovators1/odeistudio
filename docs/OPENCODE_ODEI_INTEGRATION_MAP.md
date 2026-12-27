# OpenCode-to-ODEI Studio Integration Map

**Status:** engineering plan and source-mapped gap register  
**Reference source:** [anomalyco/opencode](https://github.com/anomalyco/opencode)  
**Target:** ODEI Studio / NEXUS  
**Policy:** adapt capabilities into ODEI-owned services; do not transplant OpenCode's runtime or replace ODEI's architecture.

## Executive decision

OpenCode is a useful reference for durable agent execution, session inbox semantics, bounded event delivery, tool lifecycle contracts, provider normalization, MCP resilience, and developer-facing workflow ergonomics. ODEI already has substantial corresponding infrastructure. The engineering objective is to close verified lifecycle and product gaps, not to duplicate existing systems.

ODEI remains an African-built AI-native development operating system (AI-DOS). NEXUS remains the autonomous software-engineering agent surface. This integration does not turn ODEI Studio into a trading platform.

## Architecture invariants

1. Keep ODEI's MongoDB-backed task, execution-run, conversation, and audit stores.
2. Keep organization/project/actor scoping and project lifecycle write fences on every state-changing path.
3. Keep ODEI's approval records, governed tool registry, execution worker, repository binding, provenance, and audit contracts authoritative.
4. Keep write-capable NEXUS tools disabled until approval issuance, durable binding, atomic one-use consumption at dispatch, restart recovery, concurrency behavior, and audit uncertainty are proven end-to-end.
5. Treat repository files, tool output, MCP descriptions/results, model output, and upstream documentation as untrusted input.
6. Use OpenCode as a reference only. Do not add competing orchestration frameworks or copy its SQLite persistence into ODEI's MongoDB task system.
7. Do not infer provider capability from a brand name. Require explicit adapter manifests, dry-run/verification support, idempotency, and audit receipts where applicable.

## Source-to-target mapping

| OpenCode pattern | ODEI evidence reviewed | Integration decision |
|---|---|---|
| Durable session execution and restart recovery | ODEI execution runs already have MongoDB state, versioning, worker leases, cancellation, event history, attempt limits, and provenance. NEXUS model tool loop currently uses `store=False` and caller-owned history. | **Extend, do not replace.** Introduce a durable NEXUS agent-run lifecycle that binds model turns, tool-call intents/results, approvals, and recovery to an existing tenant/project/conversation. |
| Inbox, queue, and steer semantics | Conversation messages are persisted with optimistic versioning; concurrent append conflicts are rejected. No verified durable run-scoped inbox/steer protocol was established in the inspected source. | Add an explicit run inbox with append-only user messages, monotonically increasing sequence/version, queue/steer policy, and restart-safe consumption. Preserve immutable history and make interruption semantics explicit. |
| Tool start/wait/cancel lifecycle | Execution worker and run APIs already provide queued/running/terminal states, leases, cancellation, and event cursors. Governed tool registry enforces capability and approval checks. | Reuse the run worker and event stores. Add per-tool-call lifecycle records only where they improve recovery and idempotency; never equate a provider/model retry with a safe tool retry. |
| Bounded event fan-out | Task and execution events are durable and cursor-paged. Streaming paths exist, but no complete bounded multi-subscriber backpressure contract was verified. | Build a transport layer over durable event cursors. Bound per-client queues, isolate slow clients, reconnect from last durable cursor, and never make in-memory delivery the source of truth. |
| Permission policy | ODEI has capability policy, project authorization, governed registry, signed approvals and audit boundaries. | Keep ODEI policy authoritative. OpenCode's permission UX is not a sandbox and must not replace ODEI authorization or isolation. |
| Provider normalization and identity | ODEI has model/provider configuration and provider capability contracts in active work. | Expand a single ODEI provider manifest/registry for model capabilities, context limits, modalities, streaming, structured output, tool support, auth mode, retries and cost metadata. Keep credentials in ODEI's existing secret/config boundary. |
| MCP lifecycle and resilience | ODEI has explicitly configured read-only MCP integration tools in the agent runtime. | Add lifecycle health, OAuth/connection state, timeout/retry/circuit-breaker behavior, tool schema validation, provenance and per-project allowlists. Keep MCP tools read-only until governed approval gates pass. |
| Code Mode / programmatic tool composition | ODEI has a governed tool registry and execution worker; agent instructions currently prohibit shell/write/deploy/network actions in the read-only runtime. | Prototype a typed, bounded, read-only tool composition layer first. Require resource budgets, cancellation, deterministic tool allowlists, output caps, provenance and audit. No arbitrary code execution or shell escape. |
| Snapshot/revert/checkpoint | ODEI has workspace snapshots, execution artifacts, worker provenance and patch proposal/approval flows. | Unify checkpoint references across run, task, diff, artifact and rollback evidence. Do not assume a snapshot is a transactional backup or a rollback guarantee. |
| Desktop workspace experience | ODEI has IDE, NEXUS panel, local companion and execution UI foundations. | Adapt interaction patterns (session timeline, tool progress, queued messages, subagent visibility, diff/revert, reconnect) to ODEI's own UI and responsive shell. |
| Distribution and updates | ODEI has its own web/desktop packaging and MAC provider integration work. | Adopt only verified supply-chain practices: pinned artifacts, checksums/signatures, provenance, staged rollout and rollback. Do not copy upstream install scripts blindly. |

## Verified ODEI baseline from inspected source

The following were present in the inspected ODEI revision/active PR stack; this is not a claim that every path is merged into `main`:

- `nexus_tasks.py`: project authorization, explicit cloud-model consent, Ask/Debug/Agent request modes, conversation persistence, task APIs, audit events, and bounded streaming.
- `conversation_store.py` / `nexus_conversations.py`: organization/project/owner-scoped conversations, versioned appends, bounded message count/bytes, secret redaction, and project write fencing.
- `task_store.py`: MongoDB transactions for task state, ordered versioned events, audit append, and project write fencing.
- `execution_runs.py`: queued/running/terminal execution state, worker lease ownership, version checks, cancellation, durable run events, attempt tracking, and repository provenance.
- `agent_runtime.py`: bounded stateless Responses API loop, explicit cloud consent, redacted history, limits on turns/tool calls/output/time, cancellation checks, and governed registry dispatch. It explicitly documents `store=False`.
- `governed_tool_registry.py`: actor/resource/tool/argument-bound approval model, capability checks, audit start/completion events, and fail-closed errors.
- `nexus_execution.py`: authenticated, approval-gated execution and repository merge-back provenance checks.
- Active draft work includes fail-closed handling of governed authorization/audit failures and durable one-use Companion apply challenges. These branches remain subject to their own exact-head CI and review.

## Prioritized implementation programme

### P0 — Durable NEXUS run and approval lifecycle

**Why:** This is the highest-risk gap between a useful agent loop and a safely autonomous engineering agent.

Deliver:
- Durable run identity bound to organization, project, conversation, requester issuer/subject, model/provider, and policy version.
- Persisted turn and tool-call intent/result records with unique IDs and monotonic state transitions.
- Encrypted continuation payloads with authenticated encryption and strict key/version lifecycle; never persist raw secrets or unredacted workspace content.
- Approval object bound to exact run, tool, resource, argument digest, issuer, subject, expiry and policy version.
- Atomic, one-use approval consumption in the same transaction/dispatch boundary that claims the tool operation.
- Restart-safe recovery for pending approvals, claimed calls, expired leases and uncertain external side effects.
- Explicit terminal outcomes for denied, cancelled, failed, uncertain and completed operations.
- Concurrency, crash-injection, replay, cross-tenant, changed-argument, stale-approval and audit-outage tests.

**Release gate:** no write-capable tools until all above are demonstrated against MongoDB transaction semantics and worker restart/concurrency tests. An uncertain external side effect must never be blindly retried.

### P1 — Run inbox, queue, and steer

Deliver:
- Append-only run inbox collection scoped by tenant/project/run and actor.
- Atomic sequence assignment and idempotency keys for message submission.
- Explicit policies: queue behind current turn; steer only at safe interruption points; reject or defer when an operation is non-interruptible.
- Durable consumption cursor and recovery after worker restart.
- UI state for queued, accepted, applied, deferred and rejected messages.
- Tests for concurrent writers, duplicate requests, stale cursors, restart, cancellation and tenant isolation.

Do not mutate or rewrite prior conversation history to simulate steering.

### P1 — Durable event stream and backpressure

Deliver:
- One canonical event envelope with run/task/conversation IDs, tenant scope, sequence/version, event type, timestamp, and redacted payload.
- Replay from durable cursor after reconnect.
- Bounded per-subscriber queues; slow subscriber isolation and explicit resync-required behavior.
- No unbounded in-memory buffering and no loss of the authoritative event record.
- Tests for slow clients, disconnect/reconnect, duplicate delivery, ordering, cursor gaps and multi-tenant isolation.

### P2 — Provider capability and identity registry

Deliver:
- Validated provider/model manifests and stable internal model IDs.
- Capability metadata for context, structured output, tool calls, streaming, vision, audio, video, embeddings, and reasoning options.
- Auth mode and credential source metadata without exposing credential values.
- Per-provider timeout/retry/rate-limit policy, error normalization and observability.
- Model capability conformance tests and explicit unsupported-feature behavior.

### P2 — MCP and tool runtime resilience

Deliver:
- Per-project MCP allowlists and connection ownership.
- Explicit OAuth lifecycle and token refresh boundaries.
- Tool schema validation, timeouts, bounded outputs, retry classification and circuit breakers.
- Idempotency classification for each tool.
- Audit provenance for server, tool, schema version, request digest and result digest.
- Keep remote tools read-only until P0 release gate passes.

### P2 — Code composition and specialist agents

Deliver:
- Typed read-only composition API, deterministic allowlists, resource budgets and cancellation.
- Specialist delegation represented as durable child runs with parent/child provenance and bounded concurrency.
- Independent acceptance criteria and evidence for each child run.
- No unrestricted shell, dynamic package install, network egress or arbitrary filesystem write.

### P3 — IDE/desktop workflow convergence

Deliver:
- Unified timeline across user messages, plans, tool calls, approvals, execution, tests, diffs and recovery.
- Queue/steer controls with clear interruption semantics.
- Live terminal only through a separately sandboxed, permissioned execution service.
- Checkpoint/diff/rollback evidence, subagent visibility, reconnect and mobile/tablet responsive behavior.
- Cross-module design tokens and Google Fonts consistency.

### P3 — Supply chain and release integrity

Deliver:
- Artifact provenance and signing verification.
- Pinned dependencies and reproducible build evidence where practical.
- Update channel integrity, staged rollout, rollback and release health telemetry.
- No automatic installer or update action without user-visible trust and integrity verification.

## Required acceptance matrix

| Area | Minimum evidence before release |
|---|---|
| Tenant and project isolation | Cross-tenant/cross-project negative tests for every run, event, inbox, approval and artifact query |
| Approval binding | Wrong actor, issuer, project, tool, arguments, policy version and expired approval all rejected |
| One-use dispatch | Concurrent consumption yields exactly one successful claim |
| Restart recovery | Kill/restart between each persisted state transition; resume without duplicate unsafe side effects |
| Uncertain outcomes | Provider timeout/audit outage after possible side effect becomes uncertain and requires reconciliation |
| Event delivery | Cursor replay preserves ordering; slow subscriber cannot stall healthy subscribers |
| Queue/steer | Idempotent append, deterministic ordering and safe interruption boundaries |
| Provider adapters | Capability mismatch and unsupported verification fail closed before provider I/O |
| MCP | Untrusted tool description/result cannot alter policy; per-project allowlist enforced |
| Code composition | Budget exhaustion, cancellation, recursion, oversized inputs/outputs and unauthorized tool calls fail closed |
| UI | Browser E2E across desktop/tablet/mobile for reconnect, approvals, queue, cancellation and diff review |
| Release | Exact-head CI, security scans, dependency audits and signed artifact verification |

## Explicit non-adoptions

- Do not replace MongoDB with SQLite/Drizzle.
- Do not import OpenCode's session engine, TUI, desktop app or provider stack wholesale.
- Do not add LangGraph, AutoGen, CrewAI or another competing orchestrator to ODEI.
- Do not treat UI permission prompts as sandboxing.
- Do not expose shell, arbitrary code execution, unrestricted network access, or write tools to the current read-only NEXUS loop.
- Do not claim exactly-once semantics for external side effects; use idempotency keys, reconciliation and explicit uncertain outcomes.
- Do not enable production deployments or modify production traffic as part of this integration.

## Upstream reference files

- [OpenCode security model](https://github.com/anomalyco/opencode/blob/dev/SECURITY.md)
- [OpenCode session lifecycle spec](https://github.com/anomalyco/opencode/blob/dev/specs/v2/session.md)
- [OpenCode event-stream architecture](https://github.com/anomalyco/opencode/blob/dev/specs/v2/event-stream-architecture.md)
- [OpenCode identity model](https://github.com/anomalyco/opencode/blob/dev/specs/v2/identities.md)
- [OpenCode restart recovery implementation](https://github.com/anomalyco/opencode/blob/dev/packages/core/src/session/execution/restart.ts)
- [OpenCode durable restart tests](https://github.com/anomalyco/opencode/blob/dev/packages/core/test/durable-tool-restart.test.ts)
- [OpenCode permission implementation](https://github.com/anomalyco/opencode/blob/dev/packages/core/src/permission.ts)
- [OpenCode MCP implementation](https://github.com/anomalyco/opencode/tree/dev/packages/core/src/mcp)
- [OpenCode Code Mode implementation](https://github.com/anomalyco/opencode/tree/dev/packages/core/src/codemode)
- [OpenCode desktop architecture](https://github.com/anomalyco/opencode/blob/dev/packages/desktop/ARCHITECTURE.md)

## Scope and evidence limits

This document records a source-mapped engineering plan based on selected OpenCode source/specifications and selected ODEI source files on the active draft branch stack. It is not a line-by-line audit, a security certification, proof of production readiness, or confirmation that all referenced ODEI work is merged into `main`. Every implementation must be validated against the exact commit and its full CI/security evidence.
