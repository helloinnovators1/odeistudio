# NEXUS Durable Approval Binding Revalidation — 2026-12-25

## Revalidated source evidence

At PR #376 head 482705c9045f73489b26d2bd5e44f9c1dbc3bfef, apps/api/odei_api/services/governed_tool_approvals.py includes conversation_id in binding validation, approval creation parameters and persisted documents, and the atomic consume query.

The corresponding apps/api/tests/test_governed_tool_approvals.py includes a negative test proving that a different conversation cannot consume the approval.

This corrects stale research wording that implied conversation_id was absent from the PR #376 implementation.

Evidence:
- https://github.com/helloinnovators1/odeistudio/pull/376
- https://github.com/helloinnovators1/odeistudio/blob/feat/nexus-durable-governed-approval-store-20261222/apps/api/odei_api/services/governed_tool_approvals.py
- https://github.com/helloinnovators1/odeistudio/blob/feat/nexus-durable-governed-approval-store-20261222/apps/api/tests/test_governed_tool_approvals.py

## Outstanding gaps

PR #376 remains an unmerged Draft proposal. The inspected implementation does not establish integration with the protected-main live NEXUS model-tool loop. Remaining work includes authenticated approval issuance/retrieval, durable approval consumer integration, dispatch intent, encrypted identity-bound continuation, real MongoDB replica-set crash/concurrency/tenant tests, independent side-effect verification, and consistent server-time expiry semantics.

The protected-main inspection route remains bounded and read-only. Keep write-capable tools disabled until the complete positive authorization-to-dispatch and recovery lifecycle passes independent security acceptance.

## Validation boundary

This documentation-only correction is based on direct source and test reads plus the NEXUS live execution source audit. No runtime code, credentials, infrastructure or production configuration is changed. No new tests are claimed as run.
