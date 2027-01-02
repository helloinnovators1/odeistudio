# NEXUS Task Planning and Approval

## Current safety status — 2027-01-02

Task creation, owner approval and cancellation are durable project-scoped planning operations; **task approval is not execution authorization**.

- PR #654's authenticated conversation browser journey passes its isolated create/stream/history/delete flow.
- PR #656 adds the authenticated task-plan/owner-approval browser journey. On head `da457efb15e9bb1354421242c89a000bb044bfdc`, API CI passed 8/8 and Security Scanning passed 5/5. The journey verifies PKCE sign-in, organization/project scope, explicit cloud-model consent, plan rendering and owner approval with `expected_version: 1`; it explicitly asserts that approval does not dispatch execution.
- PR #656's browser acceptance uses mocked identity and API services. It is branch-only evidence, not real ODID staging or production acceptance.

Write-capable NEXUS tool dispatch remains disabled pending durable approval issuance, organization/project/conversation/issuer/subject binding, encrypted continuation, atomic one-use approval consumption at dispatch, restart-safe recovery and MongoDB crash/concurrency evidence. The approved-profile execution vertical slice remains separately governed; it is not a general model-controlled terminal loop. See the [January 2 ecosystem audit addendum](ECOSYSTEM_DOCUMENTATION_AUDIT_2026-12-31.md#continuation-addendum--2027-01-02).

## Purpose

NEXUS task planning turns a user-authored goal into a bounded, durable implementation plan scoped to one organization and project. It is separate from ordinary chat and requires explicit cloud-model consent.

## Current API

- `POST /api/v1/organizations/{organization_id}/projects/{project_id}/tasks` creates a plan.
- `GET /api/v1/organizations/{organization_id}/projects/{project_id}/tasks/{task_id}` retrieves an authorized task.
- `POST .../tasks/{task_id}/approve` records project-owner approval using an expected version.
- `POST .../tasks/{task_id}/cancel` cancels a task using an expected version.
- Task lifecycle events are available through the task events endpoint with version-based pagination.

Every request authenticates the identity, verifies active organization membership, verifies project access, and applies task ownership rules. Task creation and state transitions are persisted with audit events through the task store's transactional boundary.

## Studio workflow

1. Select an authorized organization and project.
2. Enter a task goal in the NEXUS composer.
3. Explicitly check the cloud-model consent control.
4. Optionally attach the active file excerpt; it is not sent unless explicitly selected.
5. Choose **Plan task**.
6. Review the returned plan, status, task ID and version.
7. The project owner may approve or cancel the plan. The API rejects approval from non-owners.

## Approval is not execution

The current approve endpoint changes the task state to `approved` and records an audit event. It does not execute the task. The #656 authenticated browser journey exercises this boundary and asserts that approval causes zero execution-dispatch requests. NEXUS can separately create persisted patch proposals, collect project-owner approval/rejection and apply one approved file through the signed local companion path. Task approval does not automatically approve a patch proposal, and patch approval does not authorize terminal execution. The Studio must never present an approved task as completed.

## Remaining execution gates

Before tasks can execute autonomously, ODEI must implement:
- A task-to-proposal workflow with immutable task/proposal references and explicit per-action permissions.
- The NEXUS chat/task UI currently exposes one-file Apply. The companion backend separately supports bounded signed multi-file batches with a durable journal/recovery foundation; all-or-nothing filesystem atomicity, mandatory journal/lease enforcement, persisted-manifest validation and target-Windows acceptance remain open.
- An isolated, resource-bounded command/test runner with network, filesystem, process and time policies.
- Execution logs/artifacts, audit events, cancellation, retries and failure recovery.
- Agent orchestration with scoped workspaces, task dependencies, checkpoints and human review.
- End-to-end tests proving tenant boundaries, approval gates and execution isolation cannot be bypassed.

The task-planning UI does not expose shell, command/test execution, package installation or deployment. The separate one-file companion apply capability is not a general write or execution permission.
