# NEXUS Live Execution Source Audit — 2026-12-25

## Scope and provenance

This is a source-level audit of the protected-main implementation at commit
`aceae134b7eb5acfeaa826aab2ecffd886bc4d06`, cross-checked against the
unmerged approval-store and live-loop test work in PRs #376 and #402.

This document records source observations and acceptance gaps. It does not
claim that an integration test, MongoDB replica-set test, production agent run,
or deployment was performed as part of this audit.

## Executive finding

**P0: The protected-main live NEXUS inspection route is a bounded, read-only
agent loop. It is not yet an end-to-end approved write-capable execution
lifecycle.** Durable governed-approval storage is proposed in PR #376, but the
mainline inspection route does not wire that store into its live tool registry
or agent runtime.

Keep write-capable NEXUS tools disabled until the positive authorization,
dispatch, recovery and independent verification path is integrated and passes
the security acceptance matrix.

## Source trace

### 1. Authenticated inspection boundary

File: `apps/api/odei_api/services/nexus_inspection.py`

The route:
- requires an authenticated principal and authorizes organization/project
  access;
- requires explicit cloud-model consent and a saved conversation;
- accepts attached excerpts and uses bounded selected-excerpt tools;
- persists conversation turns and emits durable audit events;
- constructs a `GovernedToolRegistry` using the authenticated principal's
  issuer and subject.

This is a real governed read-only inspection foundation, not unrestricted
repository or shell access.

### 2. Live tool registration

File: `apps/api/odei_api/services/nexus_inspection.py`

The inspected mainline route registers attached-excerpt tools with
`approval_required=False`. The optional attached-file change tool is a
review-only proposal path, not an apply/write operation. Configured MCP tools
are also registered in this route with `approval_required=False` and are
sourced from the configured gateway's read-only agent tool catalogue.

The route constructs the registry without an `approval_consumer`. It does not
retrieve an approval record from the MongoDB approval store or pass an approval
object to the dispatcher.

### 3. Live model-tool loop

File: `apps/api/odei_api/services/agent_runtime.py`

The runtime describes itself as bounded and stateless. It calls the provider
with `store=False`, replays output items and tool results in caller-owned
history, and invokes:

`governed_registry.execute(name, arguments)`

No approval argument is passed from this live loop. The runtime instructions
explicitly prohibit file writes, shell commands, package installation,
deployment, network access and settings changes. Tool calls and rounds are
bounded, and cancellation is checked between provider/tool operations.

These controls are appropriate for the current read-only inspection route;
they do not implement a durable approved write dispatcher.

### 4. Durable approval-store proposal

PR #376: https://github.com/helloinnovators1/odeistudio/pull/376

The PR adds a MongoDB-backed approval store with bindings for organization,
project, conversation, task, run, actor issuer/subject, tool name and canonical
argument digest. It uses transactional persistence and one-use consumption,
leases and a recovery-required state for expired in-flight claims.

Important limitation: the store's existence and unit tests do not prove it is
connected to the live model-tool loop. The current PR is Draft and unmerged.
Its clock handling also deserves a consistent server-time review: create,
consume and recovery use application-generated timestamps, while completion
uses MongoDB `$$NOW` for lease validity.

### 5. Fail-closed live-loop test

PR #402: https://github.com/helloinnovators1/odeistudio/pull/402

The added test demonstrates that a model-requested approval-required tool is
rejected before its handler, approval consumer or audit sink is called. This
is useful negative-path evidence. It does not prove the positive path in which
a correctly authenticated approval is issued, consumed once, dispatched and
reconciled after a crash.

## Highest-priority implementation gap

Integrate a complete authenticated, durable approval-to-execution lifecycle
into the actual live NEXUS model-tool loop.

Required sequence:

1. Build execution scope from authenticated server context, never model-supplied
   arguments.
2. Issue a short-lived approval bound to the exact actor, tenant, project,
   conversation, task, run, tool and canonical arguments.
3. Present the full proposed action and parameters for explicit user approval.
4. Atomically consume the approval and persist a durable dispatch intent.
5. Dispatch with idempotency and worker fencing; do not infer success from a
   provider response or an in-memory flag.
6. Persist encrypted, identity-bound continuation state.
7. On restart or lease expiry, reconcile uncertain side effects; never blindly
   replay a possibly completed operation.
8. Independently verify the side effect and persist result evidence plus audit
   events.

## Acceptance matrix

- Positive path: exact approved action executes and is independently verified.
- Negative path: unapproved, expired, replayed, altered-argument and wrong-actor
  calls never reach the handler.
- Isolation: cross-organization, cross-project, wrong-conversation, wrong-task
  and wrong-run bindings are rejected.
- Concurrency: simultaneous consumers yield at most one successful claim.
- Crash points: before dispatch, during dispatch, after side effect and before
  completion persistence are fault-injected.
- Recovery: stale claims are fenced; uncertain outcomes require reconciliation
  and are never automatically replayed.
- Durability: run, approval, dispatch intent, result and audit evidence survive
  process restart on a MongoDB replica set.
- Audit: failures to persist required audit evidence fail closed.
- Independent review: tests and verifiers are not solely generated by the agent
  whose work they accept.

## Parallel workstreams

The P0 approval lifecycle should proceed alongside, not block, independent
engineering tracks:

- repository intelligence: structural/symbol indexing, safe traversal,
  deletion propagation, tenant isolation and retrieval benchmarks;
- Companion: journal recovery, external-edit preservation, cross-platform
  filesystem fault injection and native packaging;
- MCP: operator-owned grants, pinned server/schema identity, endpoint
  canonicalization, revocation and dispatch-time scope checks;
- execution fleet: OCI isolation, durable leases, worker fencing, dependency
  scheduling and hostile-code tests;
- MAC/MAD: provider reconciliation, environment approvals, rollback evidence,
  operational telemetry and incident workflows;
- IDE/desktop/CLI: responsive editor, authenticated E2E, accessibility,
  install/update/signing and read-only CLI distribution;
- multimodal: image/screenshot, dictation, live voice, video and camera/screen
  sharing with explicit privacy and permission boundaries;
- model/evaluation: frozen ODEI tasks, independent verifiers, retained
  functionality, privacy, latency, reliability and cost measurement.

## Research basis

- Long-Horizon Software Engineering Agents: From Tasks to Projects:
  https://longhorizonswe.github.io/
- NL2Repo-Bench:
  https://proceedings.mlr.press/v306/ding26j.html
- LoLBench:
  https://arxiv.org/abs/2609.37143
- OpenHands benchmark infrastructure:
  https://github.com/OpenHands/benchmarks
- OWASP AI Agent Security Cheat Sheet:
  https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- OWASP MCP Security Cheat Sheet:
  https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html
- MongoDB transactions:
  https://www.mongodb.com/docs/manual/core/transactions/

## Status discipline

- Mainline source observations are distinct from unmerged PR proposals.
- Draft PRs and successful CI runs are not merged implementation or production
  acceptance.
- A skipped infrastructure-dependent test is not an acceptance pass.
- No protected-main merge, production deployment, credential rotation or
  write-tool enablement is authorized by this document.
