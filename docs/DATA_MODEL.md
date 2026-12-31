# Canonical Data Model

This document defines logical domains, not a final ORM schema. Choose exact fields and indexes during implementation and migrations.

## Tenant and identity
- `users`: identity profile and account status.
- `organizations`: tenant boundary and organization settings.
- `memberships`: user-to-organization relation, role and status. Resolve external identity by the verified compound key `(identity_issuer, identity_subject)`; never key authorization by mutable email or subject alone. Require an immutable `organization_id`, server-assigned role/permissions and active/suspended/revoked status. Add a unique compound index on `(organization_id, identity_issuer, identity_subject)`.
- `invitations`: expiring, single-use invitation records.
- `roles` / `permissions`: permission definitions and assignments.

## Projects and source
- `projects`: organization-owned project metadata.
- `project_memberships`: optional project-scoped access grants, keyed by `(organization_id, project_id, identity_issuer, identity_subject)` where organization policy requires explicit project membership.
- `repositories`: provider, external repository ID, default branch and installation reference.
- `workspaces`: project execution workspace, owner, isolation profile and expiry.
- `project_indexes`: index version, file inventory, symbols and embeddings metadata.

## Agent orchestration
- `tasks`: user goal, plan, state, approvals, owner and timestamps; tenant-scoped optimistic version. The persisted `owner_id` is a canonical JSON tuple `[verified_issuer, verified_subject]`, not a subject-only identifier, so identical subjects from different identity providers cannot inherit task access.
- `task_events`: append-only task lifecycle events, uniquely sequenced per `(organization_id, task_id, version)`; never embed an unbounded event array in task documents.
- `agent_runs`: model/provider, agent profile, budgets and execution status.
- `tool_events`: tool name, validated arguments summary, result metadata, duration and policy decision; redact secrets.
- `artifacts`: patches, diffs, logs, reports and test output with access controls.
- `approvals`: requested action, risk, approver, decision and expiry.

## Project authorization contract (initial service implementation)
- `projects` records use `project_id`, `organization_id`, `status`, `owner_issuer` and `owner_subject`. Only active projects are addressable.
- `project_memberships` grants access using `organization_id`, `project_id`, `identity_issuer`, `identity_subject` and `status=active`. The owner identity is matched by issuer + subject; caller-supplied roles or project IDs never grant access.
- The authorization helper returns the same not-found response for absent and unauthorized projects to reduce project enumeration. Project creation, membership administration and role/permission policy remain future work.

## Platform and integrations
- `integration_connections`: provider, external account reference, status, scopes and secret reference.
- `environment_configs`: environment, service, key metadata, version and secret reference where sensitive.
- `deployments`: target, commit, build, status and provider operation reference.
- `policies`: tool, runtime, network, model and approval policies.
- `feature_flags`: scoped rollout configuration.
- `usage_records`: measured model/runtime/provider usage and cost provenance.

## Governance and operations
- `audit_events`: actor, tenant, action, target, outcome, timestamp, request/trace ID and redacted metadata. Initial Mongo writer exists in `odei_api.services.audit_store`; authorization hooks, read/export APIs and database-level immutability controls remain outstanding.
- `incidents`: severity, owner, status, timeline and runbook.
- `service_health`: measured health checks with freshness metadata.

## Data rules
1. Every tenant-owned document has an immutable organization/tenant reference.
2. Every read/write query applies tenant authorization on the server.
3. Unique indexes include tenant scope where uniqueness is tenant-specific.
4. Use optimistic concurrency/version fields for mutable configuration and files.
5. Define retention and deletion policies for logs, artifacts and source indexes.
6. Do not store plaintext credentials, API tokens or database passwords in MongoDB.
7. Avoid storing full source files redundantly when a controlled workspace or object store is appropriate; store hashes and provenance for indexes.
8. Define backup, restore and migration strategy before production launch.


## Durable NEXUS conversations — historical implementation snapshot (2026-11-21)

The following status block is a dated review snapshot, not the current feature inventory. Later chat persistence and SSE integration are documented in [NEXUS Chat API](NEXUS_CHAT_API.md); verify current exact-head tests and production configuration before treating any capability as release-accepted.

Feature branch: `feat/nexus-durable-conversations`. This increment is not merged or production-deployed.

- Added MongoDB-backed conversation records keyed by conversation ID and scoped to organization, project, verified identity issuer and subject.
- Added authenticated create/list/read/append/delete endpoints. Every endpoint rechecks active organization membership and project access. A conversation is visible only to its creating identity, even among project members.
- Conversation writes use optimistic version checks; message count is capped at 200 and aggregate UTF-8 content at 1 MB. Conversation lists return metadata summaries rather than full transcripts.
- Added secret redaction before conversation titles and messages are persisted. Audit events cover create/list/read/append/delete and chat request outcomes without logging prompts or source contents.
- The chat endpoint now loads history from the authorized conversation, appends the user's turn and persists the assistant response. The provider receives only the latest bounded 19 persisted turns plus the new turn and explicitly selected workspace excerpts. Existing stateless compatibility remains available when no conversation ID is supplied.
- The Studio loads the most recent saved conversation when a project is selected, supports switching histories, starting a new conversation and deleting a saved conversation.
- MongoDB indexes are initialized by the API lifespan. Durable storage requires a configured MongoDB deployment; encryption-at-rest is a database/hosting configuration requirement and has not been verified here.
- Automated tests have been added for owner/tenant isolation, optimistic versions, create/list/read/append/delete, durable chat turns, browser transport and the audit `started` lifecycle. They are not yet verified on this branch until CI completes.

Not included in this increment: SSE/token streaming, guaranteed provider cancellation, tool invocation, chat-generated patch proposals, patch approval/application/rollback, isolated terminal/test execution, agent orchestration or production ODID/Mongo/model deployment configuration.
