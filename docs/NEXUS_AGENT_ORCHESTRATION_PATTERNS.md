# NEXUS agent orchestration patterns and acceptance contract

## Purpose

NEXUS should combine the nine established agent patterns into one governed runtime. They are complementary control-flow strategies, not nine independent agent products. The runtime must preserve tenant/project scope, capability policy, approval boundaries, durable run state, audit evidence, cancellation, bounded resource use, and recoverability across every pattern.

This document records the target architecture and the current implementation boundary observed in the repository. It is an engineering contract, not a claim that every pattern is already implemented.

## Current implementation baseline

The existing architecture already provides useful foundations:

- `services/agent_runtime.py`: bounded Responses API tool loop, read-only workspace context, explicit cloud-model consent, bounded tool rounds/calls/context/wall time, cancellation checks between operations, secret redaction, and lifecycle events. The current loop is ReAct-like but is not a durable multi-agent orchestrator.
- `services/governed_tool_registry.py`: allow-listed tool schemas, capability checks, strict argument validation, organization/project/actor binding, one-use expiring approvals bound to an argument digest, and fail-closed audit delivery.
- `services/execution_runs.py`: tenant-scoped durable run records, explicit lifecycle transitions, worker leases, retries, cancellation, version checks, and event history.
- Existing task, project lifecycle, repository worker, sandbox, patch-preview, and durable journal services provide adjacent building blocks. They must remain the authoritative controls for their respective operations.

Do not introduce a second standalone agent API, a parallel desktop runtime, or a second execution/approval system. Extend the NEXUS API and existing Electron + companion architecture.

## Pattern-by-pattern architecture and status

| Pattern | NEXUS responsibility | Current status | Required next increment |
|---|---|---|---|
| 1. Prompt chaining | Compose fixed-order stages whose typed output becomes the next stage's input (for example, inspect → plan → draft patch → verify). | Partial foundation only. The current agent loop can replay bounded conversation history, but it does not persist a versioned chain or step contracts. | Add durable workflow definitions and step records with schema-validated inputs/outputs, per-step budgets, retry policy, and idempotency keys. |
| 2. Routing | Classify intent and select an authorized specialist, provider/model tier, or workflow before execution. | Gap. The caller supplies the model and mode; there is no demonstrated specialist router with confidence/fallback policy. | Add a policy-constrained router. It may select only configured providers, models, and specialist capabilities; low-confidence or ambiguous requests must ask for clarification or use a safe general route. |
| 3. Parallelization | Execute independent, bounded subtasks concurrently and merge results deterministically. | Partial foundation. Durable worker leases and parallel-job/worktree work exist, but no complete generic fan-out/fan-in contract is established here. | Add bounded concurrency, per-tenant quotas, deadlines, cancellation propagation, isolated task contexts, deterministic result aggregation, and explicit partial-failure handling. |
| 4. Orchestrator-workers | A lead agent dynamically decomposes a task, creates only the needed workers, tracks dependencies, and integrates their outputs. | Gap/partial infrastructure. Worker execution and provenance foundations exist; dynamic delegation and dependency-aware orchestration are not established by the current single-agent runtime. | Add a durable orchestration graph with bounded worker count/depth, typed task envelopes, least-privilege worker capabilities, parent/child lineage, worker isolation, and human-reviewed merge-back. |
| 5. Evaluator-optimizer | A separate evaluator grades an artifact against explicit criteria and returns actionable revision notes. | Gap. No independent evaluator/optimizer loop is established in the current runtime. | Add rubric/versioned evaluator contracts, structured scores and evidence, bounded revision count, stop thresholds, regression checks, and evaluator independence from the writer where practical. |
| 6. ReAct | Observe tool results, decide the next action, execute an authorized tool, and observe again. | Implemented in a bounded, read-only form. `run_nexus_agent` performs a capped tool loop and emits lifecycle/tool events. Side-effecting tools are separately gated by the governed registry. | Extend only through registered tools and existing authorization. Persist resumable turn/tool receipts; make uncertain side effects idempotent or require reconciliation before retry. |
| 7. Plan-and-execute | Persist an explicit plan, execute steps in order or by dependency, and reconcile completion against the plan. | Partial foundation. Task/run lifecycle and durable events exist, but no complete plan artifact linked to run/step state is established. | Persist plan version, ordered/dependency-linked steps, status, evidence, and checkpoints. Re-plan only through an auditable version transition; preserve completed step receipts. |
| 8. Reflection | Review the proposed answer or change for correctness, policy compliance, completeness, and evidence before presenting it. | Gap. Bounded tool execution and output validation are not a distinct reflection stage. | Add a bounded review stage with explicit criteria, evidence references, and correction budget. Reflection cannot grant permissions, execute tools, or override failed tests/policy gates. |
| 9. Human-in-the-loop | Pause before consequential actions and require an authorized human decision. | Strong foundation for governed tools. Approval is one-use, expiring, actor/resource/tool/argument-digest bound, with fail-closed audit. | Extend approval receipts to exact patch/base hash, target environment, deployment or data scope, risk summary, and expiry. No implicit approval from chat intent; cancellation and revocation must be durable. |

## Cross-cutting runtime invariants

1. **Scope is server-owned.** Organization, project, actor, repository binding, and workspace identity are established by authenticated server context. Model output cannot widen scope or select a different tenant.
2. **Capabilities are least-privilege.** Every parent run and child worker receives only the capabilities required for its assigned task. A worker cannot mint approvals or delegate authority it does not possess.
3. **No raw model-generated shell execution.** Execution uses the existing sandbox/profile/argument-vector path. Tool calls are allow-listed, schema-validated, bounded, and audited.
4. **Plans and outputs are untrusted data.** Repository content, tool output, worker output, evaluator notes, and model-generated plans cannot alter system policy or grant authority.
5. **Durability precedes dispatch.** Persist run, plan, step, parent/child, idempotency, and audit intent before starting external work. Do not hold database transactions open during model, browser, or worker execution.
6. **Retries are receipt-aware.** A retry must distinguish not-started, started, completed, failed, and uncertain side effects. Uncertain side effects require reconciliation, not blind replay.
7. **Budgets are hierarchical.** Enforce wall-clock, token, tool-call, worker-count, concurrency, output-size, retry, and cost budgets at run and child-task levels. Child budgets cannot exceed parent remaining budgets.
8. **Cancellation propagates.** Parent cancellation prevents new child dispatch, signals active workers, and records final receipts for work that could not be interrupted.
9. **Evaluation is evidence-based.** Scores cite tests, diffs, source references, tool receipts, or explicit user criteria. A high model score cannot override a failing test, security gate, or approval requirement.
10. **Human approval is action-specific.** Approval is bound to the exact actor, organization, project, operation, target, and artifact/argument digest. Material changes invalidate the approval.
11. **Merge-back is a review boundary.** Parallel workers never write directly to the user's base branch. Their outputs are isolated and reconciled through the existing diff, approval, and provenance controls.
12. **Observability is durable and privacy-aware.** Record lifecycle, parent/child lineage, routing decisions, budgets, tool names, approval IDs, artifact hashes, and outcome states. Avoid logging secrets, raw credentials, or unnecessary source contents.

## Suggested NEXUS execution lifecycle

```text
Authenticated request
  → policy and scope resolution
  → route / clarify
  → persist run + plan
  → orchestrator decomposes dependency graph
  → dispatch bounded workers or sequential steps
  → governed ReAct tool loops
  → collect receipts and artifacts
  → evaluator + reflection
  → tests / policy / security gates
  → human approval for consequential action
  → approved apply / merge / deploy through existing controls
  → durable completion event and user-facing summary
```

A simple request may use only a single ReAct loop. A multi-file coding task may use plan-and-execute plus dynamic workers, parallel independent inspections, evaluator/reflection, and a human-approved merge. The runtime should select the smallest safe composition that satisfies the request.

## Acceptance gates

### Routing
- Tests cover each specialist route, unknown intent, low-confidence classification, provider unavailable, unsupported capability, and fallback.
- Router output cannot name arbitrary tools, models, endpoints, secrets, or tenant/project identifiers.
- Routing decisions and reasons are persisted without exposing sensitive prompt contents.

### Chains and plans
- Step input/output schemas are versioned and validated.
- A restart resumes from durable receipts without repeating completed non-idempotent work.
- Dependency failures block only dependent steps; independent work may complete and is reported accurately.
- Re-planning preserves history and does not silently rewrite completed step outcomes.

### Parallel and orchestrated workers
- Concurrency, worker count, nesting depth, runtime, and aggregate output are capped.
- Cross-tenant/project access, lease theft, duplicate dispatch, stale results, and unauthorized merge-back are rejected.
- Worker output includes run/task lineage, base snapshot hash, tool receipts, and artifact provenance.
- Parent cancellation and project deletion barriers stop or drain workers safely.

### Evaluator and reflection
- Evaluator output follows a strict schema and references evidence.
- Revision loops stop at a configured iteration/budget limit.
- Evaluator cannot call side-effecting tools or issue approvals.
- Failed tests, policy checks, or security gates remain blocking regardless of evaluator score.

### Human approval and side effects
- Missing, expired, replayed, wrong-actor, wrong-project, wrong-target, or stale-digest approvals fail closed.
- A material patch change, changed base hash, changed deployment target, or changed arguments invalidates the prior approval.
- The UI presents the exact action, target, diff/artifact, risk, and rollback/recovery path before approval.
- Production deploy, external message, payment, destructive deletion, and merge to protected branches always require the applicable explicit authorization.

## Implementation sequence

1. Preserve and harden the current bounded ReAct runtime and governed tool registry.
2. Add durable plan/step records and resumable prompt-chain execution on top of the existing run/event lifecycle.
3. Add policy-constrained routing and specialist contracts.
4. Add bounded fan-out/fan-in and dynamic orchestrator-worker delegation using existing leases, worktrees, and provenance.
5. Add independent evaluator/reflection stages with evidence-linked rubrics and finite revision budgets.
6. Complete approval receipts and end-to-end human approval UI for every consequential operation.
7. Run tenant isolation, crash/restart, replay/idempotency, cancellation, resource-exhaustion, and Windows desktop acceptance before production enablement.

## Explicit non-goals

- No unrestricted autonomous shell or network access.
- No worker-created approvals or privilege escalation.
- No unbounded agent loops, recursive delegation, or unmetered parallel calls.
- No fabricated success metrics or evaluator scores.
- No automatic production deployment, payment, destructive deletion, email/message sending, or protected-branch merge without explicit approval.
- No duplicate orchestration API or parallel desktop runtime.


## Source-audit finding: wrapper DAGs do not yet gate execution dispatch

A source-level review of the current `main` branch identified an important boundary that must be resolved before NEXUS claims dependency-correct plan-and-execute or orchestrator-worker behavior.

- `services/parallel_jobs_api.py` accepts references to execution runs that are already queued, leased, running, or collecting, then creates a dependency-aware parallel-job group.
- `services/parallel_jobs.py` enforces dependencies for the parallel-job wrapper records.
- `services/nexus_parallel_execution.py` waits for the referenced execution run to finish and checkpoints observed run state.
- `services/execution_runs.py::claim_next` independently leases queued execution runs and does not consult the parallel-job dependency graph.

Consequently, the wrapper jobs may respect a dependency edge while the isolated execution worker independently claims a downstream execution run before its predecessor completes. The current dependency graph therefore does not prove that the underlying execution side effects are ordered.

**Status correction:** Durable parallel-job leases, checkpoints, retries and wrapper dependency scheduling are implemented foundations. Dependency-aware execution-run dispatch is not yet established. Do not describe the current combination as a fully correct workflow DAG.

Tracked as [Issue #195](https://github.com/helloinnovators1/odeistudio/issues/195). The required correction is an atomic, tenant/project/requester-bound execution dispatch gate that is persisted with the workflow group; prevents premature worker claims; propagates predecessor failure/cancellation; survives restart and lease expiry; and is covered by replica-set concurrency/fault-injection tests.

Until that correction and its acceptance tests pass, use the existing parallel-job dependency feature only for workflows whose underlying run ordering is independently guaranteed. Do not rely on wrapper dependencies alone for safety-critical sequencing.
