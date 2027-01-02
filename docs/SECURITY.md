# Security, Privacy and Trust Baseline

## Security objectives
Protect source code, credentials, customer data, infrastructure and agent execution from cross-tenant access, prompt injection, supply-chain attacks, accidental disclosure and destructive automation.

## Identity and authorization
- Authenticate users through established identity protocols; require MFA for privileged roles.
- Enforce RBAC/ABAC on the server for every resource and action.
- Resolve tenant membership on every request; never trust client-supplied tenant IDs.
- Separate roles for secret administration, secret use, infrastructure changes and audit.
- Use short-lived sessions/tokens, rotation and revocation.

### Current API authentication foundation
- The API has a fail-closed RFC 9068-style JWT access-token verifier using configured issuer, audience and JWKS URL (AUTH_ISSUER, AUTH_AUDIENCE, AUTH_JWKS_URL). It requires HTTPS issuer/JWKS, explicit typ (at+jwt or application/at+jwt), RS256, exp, sub, iat, jti and client_id, verifies signature/issuer/audience, and checks client_id against the non-empty AUTH_ALLOWED_CLIENT_IDS allowlist. JWKS responses are bounded to 1 MB/100 keys and cached for five minutes.
- Organization access is resolved separately from the verified subject against an active server-side membership record. Client-supplied organization IDs and token role claims do not establish membership.
- The organization-membership route appends success, denial and malformed-record outcomes to `audit_events` before returning. Project-scoped NEXUS task creation and approve/cancel transitions append their audit records in the same MongoDB transaction as task state and lifecycle events; an audit insert failure aborts the entire task transaction. This is not yet a complete audit trail: task and task-event reads, task-not-found/owner denials and project-owner approval denials are now instrumented. Companion pairing/revocation, authentication outcomes and tool executions remain outstanding. Database credentials must deny update/delete on audit records; the insert-only service interface alone is not tamper resistance. Transactional task audit requires a MongoDB replica set or sharded cluster.
- Missing identity configuration fails closed. The verified bearer dependency is attached to the currently exposed organization, project and NEXUS routes, but route-by-route authorization and audit coverage remain incomplete; no production ODID issuer is configured. The upstream localStorage/demo-invite role simulation is not production authorization. See IDENTITY_INTEGRATION.md for the required issuer, token, membership and RBAC contract.

## Secrets
- Store secret material in a managed KMS-backed vault or external secret manager.
- Store only references, version identifiers and non-sensitive metadata in MongoDB.
- Mask values after submission; no ordinary read endpoint returns saved secret plaintext.
- Inject secrets server-side into narrowly scoped operations.
- Redact credentials from logs, traces, error messages, model context and support exports.
- Rotate any credential that has been exposed in chat, source control or project documentation.

## Agent and tool security
Repository files, issue text, webpages, terminal output and tool responses are untrusted input. They cannot override system policy or authorize additional tool use. Validate tool arguments and paths. Block path traversal and unsafe symlink escapes. Use explicit tool allowlists and per-task capabilities.

## Execution isolation
Use disposable, non-root sandboxes with resource quotas, process limits, filesystem boundaries and network egress controls. Do not mount host credentials or production secrets. Require approval for privileged commands and external side effects.

## Application security
Use secure headers, CSRF protection where applicable, strict CORS, input validation, output encoding, dependency scanning, SAST, secret scanning, rate limits and safe error responses. Protect webhook endpoints with signature verification and replay defense.

## Data governance
Classify data, minimize collection, define retention/deletion, encrypt transport and storage, back up critical records, restrict exports and log access. Keep audit trails tamper-evident and access-controlled.

## Incident response
Prepare procedures for credential compromise, tenant isolation breach, malicious agent execution, provider compromise and data loss. Include containment, credential revocation, evidence preservation, notification assessment, recovery and post-incident review.

## Workspace filesystem access and local companion
- Windows reads use native NtCreateFile child opens relative to held directory handles with FILE_OPEN_REPARSE_POINT; Windows enumeration uses GetFileInformationByHandleEx(FileIdBothDirectoryInfo) on held handles. Reparse points are rejected before descending.
- POSIX listing uses os.fwalk; file and .gitignore access is descriptor-relative with O_NOFOLLOW and O_NONBLOCK. File reads are bounded and regular-file verified.
- WorkspaceHandleRegistry retains a selected root OS handle/descriptor, serializes operations, and closes it on revocation. CI covers root-path replacement after registration, Windows junctions, path swaps, POSIX FIFOs and traversal controls.
- The odei-companion binds only to 127.0.0.1, validates exact Origin and Host values, uses one-time pairing and short-lived hashed bearer sessions, supports revocation, returns folder basenames without absolute paths and sends no-store security headers. Read-only workspace access is implemented. **PR #24 merged on 2026-11-21** and adds opt-in `patch:apply` only when a matching Ed25519 public-key pin is configured; its short-lived one-use challenge and signed capability bind the exact approved proposal, workspace, version and patch digest. The local apply path is limited to one file and uses handle-relative operations with live base-hash checks. This is merged repository code, not proof of a deployed or device-accepted companion; Windows access-rights and target-device acceptance remain gates. Chrome loopback-network Local Network Access permission is a separate browser-side gate; the frontend must use HTTPS, an explicit user gesture and `targetAddressSpace: loopback`.
- The companion is not production-ready: ODID identity/user/tenant binding, complete audit trail, signed installer, Windows 10 build 18362 validation, durable rollback/recovery and the initial folder-picker-to-handle trust boundary remain open. Keep it loopback-only; never bind it to 0.0.0.0 or expose it to the LAN.

## Automated security checks
.github/workflows/security.yml runs:
- Gitleaks secret scanning over repository history and working tree.
- Python dependency auditing from the API project metadata using `python -m pip_audit --strict --desc=on .` (run from `apps/api`). This audits the declared API dependency graph without asking PyPI to resolve the unpublished local application package as if it were a third-party release.
- npm audit against the web dependency tree.
- CodeQL analysis for Python and JavaScript/TypeScript.
- Scheduled, push, pull-request and manual workflow triggers.

An earlier run on commit `02da0ca4fb1e915c307789584f51d7e18bd3de73` failed because the audit attempted to resolve the unpublished local application distribution on PyPI, and CodeQL was cancelled. The workflow was subsequently corrected to audit the API project dependency graph. Security run [44762159926](https://github.com/helloinnovators1/odeistudio/actions/runs/44762159926) completed successfully: Gitleaks, Python `pip-audit`, web `npm audit`, and CodeQL Python plus JavaScript/TypeScript all passed. This is evidence for that exact commit/run, not a permanent guarantee or blanket vulnerability-free certification; review alerts and rerun scans on subsequent changes.

## Cloud model data transfer
- Sending repository text to a hosted model is a separate data-transfer decision from selecting a local folder. Require explicit consent tied to the authenticated user/session before any planner or agent call includes workspace context.
- Redact common secrets before model submission and redact model/tool output before display or logs. Redaction is best-effort defense-in-depth and does not guarantee detection of every credential; secret files remain excluded at the filesystem layer.
- Responses requests set store=false and replay stateless history. This disables Responses application-state storage, but does not itself enable Zero Data Retention or disable default abuse-monitoring retention. Confirm the account's retention controls and customer obligations before production use.


## Audit event storage primitive

The API now has an initial insert-only `MongoAuditEventStore` implementation. It requires verified-identity fields from its caller, tenant-scopes each event, bounds metadata, redacts sensitive key names and common credential patterns, and records request/trace correlation. It is connected to organization-membership outcomes; transactional NEXUS task create/approve/cancel actions; task/task-event reads; and selected task authorization denials. It is not connected to all authentication/authorization outcomes, tool executions or companion session actions. Do not describe the product as having a complete audit trail.

Application-level insert-only methods are insufficient to guarantee immutability. Production MongoDB credentials for the audit writer must be least-privilege and must not permit update or delete; audit readers should use a separate role. A focused real MongoDB 7.0 replica-set CI test now verifies task creation, audit-failure rollback and approval commit. Production MongoDB credentials must still deny audit update/delete; broader Atlas/replica-set failure testing, retention/archival controls, monitoring for gaps and periodic access review remain required before production.


## Latest verified security scan boundary

- Security CI [44794668478](https://github.com/helloinnovators1/odeistudio/actions/runs/44794668478) passed Gitleaks, pip-audit, npm audit and CodeQL Python/TypeScript on commit `a907131fe2b03d66b9ff8d0f3ee821e6fda8e595`.
- The real MongoDB integration test and CI workflow were added afterward in commit `8fe8fd1f6f924919cb922e96a5c255017abb5976`; the security scan for that commit was cancelled by subsequent documentation pushes before jobs started. A new latest-head security scan is required before this newer test/workflow is considered scanned.


## Documentation audit refresh — 2026-12-31

The 134-file documentation audit found that security status must be reconciled by exact branch/head: the public-docs and hosted-companion improvements are in open draft PRs, not main. The PR #638 security and API workflows passed on its audited head, but this does not certify production security. Continue to gate write-capable tools, project deletion, privileged MAC operations, provider changes and releases on exact-head tests, independent review, production identity, durable recovery, secret lifecycle and operational evidence. Historical local token examples in upstream source notes have been replaced with generation placeholders.