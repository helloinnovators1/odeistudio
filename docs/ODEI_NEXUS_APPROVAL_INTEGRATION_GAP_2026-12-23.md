# NEXUS approval integration gap analysis — 2026-12-23

## Scope and evidence boundary

This document records a source-level integration review of PR #376 at exact head
`89ee491012cc81c2a255bd3720a08236498898e5`. It is a design and acceptance
artifact, not a claim that the approval-to-execution workflow is implemented.

Reviewed source files:

- `apps/api/odei_api/services/governed_tool_approvals.py`
- `apps/api/odei_api/services/governed_approval_recovery.py`
- `apps/api/odei_api/services/governed_tool_registry.py`
- `apps/api/odei_api/services/nexus_inspection.py`
- `apps/api/odei_api/services/agent_runtime.py`

## What the current approval-store branch provides

PR #376 adds a MongoDB-backed approval intent store that:

- binds approval intents to organization, project, task, run, actor issuer/subject,
  tool name and canonical argument digest;
- fences project lifecycle writes and atomically transitions a pending approval
  into a consuming claim;
- assigns a unique claim identifier and binds terminal completion to that claim;
- moves expired in-flight claims to `recovery_required` rather than blindly
  replaying a possibly completed side effect;
- runs a bounded lifecycle-managed recovery worker; and
- tests binding, expiry, one-use consumption, concurrency, claim ownership,
  stale-claim fencing and worker retry behaviour.

Exact-head validation recorded for PR #376 head
`89ee491012cc81c2a255bd3720a08236498898e5`:

- API CI run [51244575694](https://github.com/helloinnovators1/odeistudio/actions/runs/51244575694):
  8/8 jobs passed, including MongoDB integration and Windows/Linux Python jobs.
- API Container Build run [51244575689](https://github.com/helloinnovators1/odeistudio/actions/runs/51244575689):
  passed.
- Security Scanning run [51244575763](https://github.com/helloinnovators1/odeistudio/actions/runs/51244575763):
  5/5 jobs passed.

PR #376 is still an open, draft, unmerged feature branch. These checks validate
that exact branch head only.

## Integration gaps discovered in source

### 1. The live inspection route does not consume durable approvals

`nexus_inspection.py` constructs `GovernedToolRegistry` without an
`approval_consumer`. The attached-excerpt and configured MCP tools on this
route are registered for read/proposal use, not as a complete approved
write-capable workflow. Patch proposals are persisted separately and their
application remains disabled.

### 2. The registry and durable store contracts are not yet directly compatible

The registry's `approval_consumer` contract is synchronous and accepts a
`ToolApproval`. The MongoDB store's `consume` operation is asynchronous and
requires the full organization/project/task/run/actor/tool/argument binding.
The current `ToolApproval` value does not carry task and run identifiers.
A synchronous callback must not be used to conceal or bypass this mismatch.

### 3. The model tool loop does not supply a trusted approval object

`agent_runtime.py` currently dispatches governed calls through
`governed_registry.execute(name, arguments)`. It does not resolve or pass a
trusted `ToolApproval` from an authenticated, durable approval/continuation
context. Adding write-capable tool definitions without fixing this would either
fail closed or tempt an unsafe bypass.

### 4. A consumed approval is not a durable dispatch intent

The approval store records the claim lifecycle, but the end-to-end dispatcher
must separately persist a durable dispatch intent, correlate it to the approval
claim and worker lease, and reconcile the uncertain outcome after a crash.
A recovery worker that only fences expired claims is not a side-effect
reconciliation system.

## Required implementation sequence

1. Define a versioned, server-owned approval and dispatch envelope containing
   verified principal, organization, project, task, run, tool, canonical
   arguments digest, policy version, expiry, idempotency key and approval ID.
2. Add authenticated approval issuance and retrieval endpoints. Authorize the
   project and task on the server; never accept actor, tenant, project or
   capability authority from model arguments.
3. Persist encrypted, identity-bound continuation state and durable dispatch
   intent before acknowledging approval or scheduling work.
4. Replace the synchronous callback assumption with an explicit asynchronous
   dispatcher boundary. Consume the approval atomically in the same durable
   protocol that claims the dispatch intent; do not block an event loop or
   perform side effects in the API process.
5. Bind worker claims to unique fencing tokens, bounded leases, idempotency
   and durable status transitions. Expired uncertain side effects must enter
   reconciliation, never automatic replay.
6. Execute only deployment-owned command profiles in the hardened worker
   boundary. Do not accept arbitrary browser/model shell commands.
7. Persist command, environment, exit code, redacted logs and artifact digests.
   Independently verify the side effect and fresh workspace snapshot.
8. Require a new owner approval for every repair proposal and every patch apply.
   A repair iteration must not inherit approval for a different patch digest.
9. Exercise duplicate delivery, concurrent workers, worker/API/Companion
   restarts, lease expiry, cancellation, audit failure, tenant isolation and
   replay with MongoDB integration and fault-injection tests.
10. Complete authenticated staging acceptance for plan → approval → dispatch
    → worker → proposal → owner approval → Companion apply → fresh snapshot →
    test evidence → repair proposal → owner acceptance.

## Safety decision

**Keep NEXUS write-capable tools disabled.** Do not connect a partial callback,
add an in-memory approval cache as the authority, or interpret successful
feature-branch CI as production acceptance. No production database, credentials,
traffic, deployment or configuration were changed by this review.

Related acceptance: [issue #88](https://github.com/helloinnovators1/odeistudio/issues/88)
and [PR #376](https://github.com/helloinnovators1/odeistudio/pull/376).
