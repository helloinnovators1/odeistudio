# M28/M29 Autonomous Agent and Agent Experiences Foundation

**Status:** implementation specification / work decomposition; not an implementation-complete claim.  
**Date:** 2026-12-21  
**Product:** ODEI Studio  
**Canonical repository:** `helloinnovators1/odeistudio`

## Purpose

Advance planned modules M28 (complete autonomous agent loop) and M29 (Agents Window, CLI, cloud/background agent experiences) in parallel with the existing NEXUS continuation, Companion transaction, repository-indexing, ODID, MAC, MAD, MCP, provider and desktop work.

This specification is deliberately compatible with ODEI's existing MongoDB-backed task/event model, project/tenant authorization, approval records, execution workers, Companion patch protocol and audit evidence. It does not introduce a competing orchestration database or enable write-capable tools.

## Research synthesis and design choices

| Research domain | Reusable pattern | ODEI design decision |
|---|---|---|
| Cursor, Qoder, Copilot, Claude Code | IDE-integrated context, modes, diffs, approvals, terminal and background tasks | Keep NEXUS embedded in the ODEI Studio shell with project-aware context and reviewable changes |
| OpenHands, Aider, SWE-agent | Tool-driven coding loop, repository context, test/repair cycles | Implement one bounded ODEI-owned loop and adapters; do not install competing agent runtimes as product dependencies |
| LangGraph, AutoGen, CrewAI | Explicit state transitions, checkpoints, bounded delegation | Use existing task/run records and durable transitions; borrow patterns, not orchestration ownership |
| MCP and skills | Typed tool schemas, capability discovery, scoped tool grants | Resolve tools through ODEI policy; treat tool output and skill text as untrusted data |
| OCI workers | Isolation, resource limits, immutable execution inputs | Execute builds/tests outside API/browser processes with signed task envelopes and lease fencing |
| OAuth 2.1 / OIDC / PKCE | Principal and audience binding | Bind every task, approval, artifact and event to issuer, subject, organization and project |
| OpenTelemetry and SLO practice | Correlated traces, metrics, incidents | Persist run evidence and correlate worker, model, tool, deployment and audit events |
| Durable queues and schedulers | Idempotency, leases, retries, cancellation and recovery | Extend ODEI task/event storage rather than adding an independent queue of record |
| Qdrant, compiler APIs, Tree-sitter | Retrieval provenance and language-aware symbols | Keep repository indexing separate from prompt assembly; verify hashes and tenant scope at read time |
| SWE-bench and agent-security evaluations | Reproducible task, patch and test evidence | Gate each repair loop on recorded commit/snapshot, environment, command, exit code and artifacts |

Primary references:
- https://github.com/All-Hands-AI/OpenHands
- https://github.com/Aider-AI/aider
- https://github.com/SWE-agent/SWE-agent
- https://github.com/langchain-ai/langgraph
- https://modelcontextprotocol.io/
- https://github.com/ollama/ollama
- https://github.com/qdrant/qdrant
- https://opentelemetry.io/
- https://www.swebench.com/
- https://www.anthropic.com/research/harness-design-long-running-apps
- https://cloud.google.com/blog/topics/developers-practitioners/designing-better-loops-how-to-build-reliable-guardrails-for-multi-agent-coding

## M28 — complete autonomous agent loop

### Required lifecycle

`Understand -> Plan -> Authorize -> Execute -> Verify -> Diagnose -> Propose repair -> Re-verify -> Human accept`

1. **Understand:** resolve repository/project scope, current commit, workspace snapshot and relevant indexed context. Every retrieved excerpt carries path, line range, content hash, revision and index version.
2. **Plan:** create a dependency-aware plan with explicit acceptance criteria, affected paths, risk classification, resource budgets and required capabilities. Persist it as task state, not transient chat text.
3. **Authorize:** issue an approval bound to the exact principal, organization, project, run, tool name, canonical argument digest, snapshot and expiry. Approval must be atomically consumed once; changed arguments or stale snapshots require new approval.
4. **Execute:** dispatch only allowlisted, typed tools to a hardened worker. Never execute arbitrary browser-supplied shell strings. Apply per-tool capability, tenant, path, network, time, CPU, memory, output and cost limits.
5. **Verify:** run deployment-owned build/test/lint profiles in isolated workers. Persist exact command/profile version, source revision, environment image, exit code, logs and artifact digests.
6. **Diagnose:** normalize failures into bounded structured diagnostics, redact secrets, and bind them to the exact source/test attempt.
7. **Repair:** create a new immutable patch proposal; do not silently mutate an approved proposal. Re-run policy and approval checks for every write.
8. **Re-verify:** rerun relevant tests after each repair and compare against the original acceptance set. Cap iterations, elapsed time, tokens/cost and concurrent workers.
9. **Human acceptance:** require explicit owner/reviewer acceptance before merge, deployment or other irreversible external effects. Persist an audit receipt.

### Security invariants

- Default-deny tool capabilities; read-only tools are distinct from write-capable tools.
- Write-capable tools remain disabled until the live approval-to-execution path passes security, concurrency and recovery acceptance.
- Principal and project authorization are rechecked at every sensitive transition, not only at session creation.
- Approval consumption uses a transactional/atomic compare-and-set or transaction with unique idempotency keys; retries cannot duplicate effects.
- Continuation state is authenticated-encrypted and bound as associated data to organization, project, conversation, issuer, subject and run.
- Worker leases use unguessable fencing tokens; stale workers cannot write checkpoints, results or terminal state.
- Workspace and tool-schema fingerprints are revalidated on resume; stale context requires replan/reapproval.
- Retrieved repository content, browser pages, MCP responses, model outputs and skill instructions are untrusted input, never policy.
- Audit persistence failure fails closed for privileged actions.
- No secrets in prompts, tool outputs, logs, artifacts or retrieval indexes.

### M28 implementation slices

| Slice | Deliverable | Acceptance evidence |
|---|---|---|
| M28.1 | Versioned typed tool contracts and capability policy | Schema, denial, malformed-input, tenant-scope and budget tests |
| M28.2 | Live approval issue/decision/consume in model-tool loop | Owner-bound approval E2E; exact-argument digest; concurrent one-use race test |
| M28.3 | Worker dispatch and signed execution envelope | Signature, lease fencing, replay, expiry and worker identity tests |
| M28.4 | Test/build profile execution and evidence | Isolated worker E2E with command, image, exit code and artifact digest |
| M28.5 | Diagnostic-to-repair cycle | Bounded repair iterations; every changed patch re-approved; fresh verification |
| M28.6 | Interruption and recovery | Process-kill, API restart, worker restart, duplicate dispatch, cancellation and stale snapshot tests |
| M28.7 | Human acceptance and release gate | Reviewer acceptance and audit trail; no automatic merge/deploy |

## M29 — Agents Window, CLI and cloud/background experiences

### Shared runtime contract

All experiences must be clients of the same authenticated ODEI task/run API. Do not create separate agent semantics or weaker authorization for desktop, CLI or cloud execution.

- Stable task/run IDs, durable event sequence numbers and resumable cursors.
- Explicit queued, planning, awaiting-approval, running, verifying, waiting, completed, failed, cancelled and interrupted states.
- Idempotent start/resume/cancel requests and durable cancellation intent.
- Reconnect/replay without duplicating tool effects.
- Owner/project-scoped task discovery; no cross-tenant enumeration.
- Notifications are hints; server state is authoritative.
- Cloud/background tasks require explicit user opt-in, visible retention/compute controls and revocation.
- No hidden background execution or training on user content. Explain data handling and provide configurable privacy/training controls before first use.

### Client experiences

**Agents Window**
- New Agent, current tasks, queued/background tasks, approvals, run history and artifacts.
- Plan/Build/Ask/Debug modes; visible model/provider selection and tool permission state.
- Reviewable file diffs, per-file approval, test evidence, stop/resume and rollback/checkpoint visibility.
- Keyboard navigation, screen-reader semantics, responsive desktop/tablet/mobile layout.
- Shared ODEI design tokens and Google Fonts across every module.

**CLI**
- Authenticated device/browser sign-in with scoped tokens and secure local credential storage.
- Commands for task create, plan inspect, approve, run, status, logs, diff, test, cancel and resume.
- Human-readable and machine-readable output; stable exit codes; no secrets printed.
- Explicit confirmation for write operations and destructive actions.
- Project context must be selected explicitly and validated server-side.

**Cloud/background agents**
- Durable scheduler, worker pool, leases, heartbeats, retry policy and cancellation.
- Signed immutable task envelope: owner, project, source revision, allowed tools, resource budgets, expiry and policy version.
- Isolated worker environment; bounded network egress and artifact upload.
- Restart recovery and duplicate suppression; worker fencing against stale leases.
- Usage accounting, per-tenant quotas, cost ceilings and audit events.
- Cloud receiver URL/token and ODID issuer/client/resource/scopes must be configured and verified before production.

### M29 implementation slices

| Slice | Deliverable | Acceptance evidence |
|---|---|---|
| M29.1 | Shared task/event API contract | Authenticated API contract tests and replay cursor tests |
| M29.2 | Agents Window UI | Authenticated browser E2E for create, plan, approval, run, stop, resume and history |
| M29.3 | CLI client | Sign-in, scope, command, exit-code, secret-redaction and cancellation tests |
| M29.4 | Background scheduler/worker | Lease expiry, heartbeat, restart, duplicate, fairness and quota tests |
| M29.5 | Cloud notifications/artifacts | Owner-scoped event delivery, signed artifact digest and revocation tests |
| M29.6 | Privacy, retention and controls | First-use disclosure, opt-in tests, retention/deletion and audit proof |

## Parallel execution plan

These workstreams can progress concurrently because they have distinct acceptance boundaries:

| Track | Parallel work | Dependency / release gate |
|---|---|---|
| A — NEXUS lifecycle | Finish PR #296 continuation foundation; integrate owner approval and one-use consumption in live model-tool loop | Keep write tools disabled until full lifecycle acceptance |
| B — Companion | Continue PRs #346/#350 and issue #87 transaction/recovery tests | Require crash-boundary, rollback and Windows/POSIX evidence |
| C — repository intelligence | Continue PR #354; add persistent incremental indexing, deletion and tenant-scoped retrieval | Require exact provenance and retrieval evaluation |
| D — M28 agent loop | Implement tool contracts, verification and bounded repair in small PRs | Reuse A's authorization and worker boundaries; do not bypass them |
| E — M29 clients | Define shared task API and build Agents Window/CLI against it | No separate privileged execution path |
| F — identity/MAC/MAD/MCP | Provider, identity, secret vault, deployment and telemetry adapters | Staging credentials and least privilege before production |
| G — desktop/quality | Packaging, responsive UI, accessibility, Windows/macOS acceptance | Exact-head platform builds and authenticated E2E |
| H — model/training | Provider registry, isolated training workers, checkpoint/evaluation | Heavy compute outside public API; signed job envelopes and budgets |

## Cross-ecosystem requirements

- **Identity:** ODID issuer, client, callback, audience/resource, JWKS, scopes, organization and project membership.
- **Storage:** MongoDB durable task/event/approval/evidence records; migrations, indexes, backup and restore tests.
- **Execution:** isolated workers, lease fencing, signed envelopes, cancellation and resource limits.
- **Provider operations:** encrypted vault/KMS, rotation/revocation, model registry, provider health and usage metering.
- **Observability:** OpenTelemetry traces, metrics, SLOs, alert delivery, incident lifecycle and rollback metrics.
- **Desktop:** Electron IPC allowlists, secure credential handoff, signed packaging and crash recovery.
- **UI:** shared design tokens, Google Fonts, responsive layouts, keyboard and screen-reader acceptance.
- **Privacy:** explicit consent and disclosure for cloud execution, data retention and any model-training use.

## Definition of done

M28/M29 are not Built until all applicable source implementation, tests, exact-head CI/security, independent review, docs/API/UI synchronization and authenticated staging acceptance are complete. A passing unit test, open PR, mock provider or design document is not production evidence.

**Current safety boundary:** this specification does not authorize production deployment, merging, changing credentials/network policy, enabling write-capable NEXUS tools, or bypassing review. Those require their separate acceptance gates.
