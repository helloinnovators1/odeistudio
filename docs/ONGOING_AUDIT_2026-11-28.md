# ODEI Studio Ongoing Project Audit — 2026-11-29

## Current status

**Audit: OPEN / IN PROGRESS. Production: NO-GO.**  
**Audit-start baseline:** main `41aeefeb6b3b27a197464e824da366f0e2e6a74c`; status updated 2026-11-29.

## Whole-product module inventory

30 logical modules:
- 4 built foundation (13.3%)
- 23 partial/in progress (76.7%)
- 3 planned/not built (10.0%)

See [canonical module catalog](MODULE_CATALOG.md) for numbered inventory, evidence and gates. Built foundation does not mean production readiness.

## Merged implementation and remaining PRs

### Merged PR #136 — MAC synthetic demo-data lifecycle and module status
[PR #136](https://github.com/helloinnovators1/odeistudio/pull/136) is merged to `main` at `2670a86d4fe2fdb1150f93ca8bd2894888dda39a`. It adds:
- Synthetic deterministic fixture data tagged with reserved marker `odei-demo-v1`.
- Idempotent seed/refresh and MAC-controlled ON/OFF, hide/unhide and remove.
- Server-owned MAC permission, audit logging and transactional mutation/audit behavior.
- Dedicated MAC Console modal from View menu and Workspace Settings, bearer token kept in memory, bounded responses and explicit removal confirmation.
- Lifecycle/RBAC/API/web tests and synchronized module/roadmap documentation.

**Incomplete:** product-wide demo filtering/labels and autonomous cross-module demo test journeys. Demo data remains OFF and must not be activated in production before these gates.

### Merged PR #138 — Electron desktop IPC and Git pathspec security
[PR #138](https://github.com/helloinnovators1/odeistudio/pull/138) merged after exact-head API CI and security scanning passed. It restricts privileged IPC to the configured ODEI origin/path, literalizes Git pathspecs, and adds desktop regression/dependency checks. PR #135 was superseded and closed without merging.

### Merged PR #139 — Repository index and workspace snapshot cleanup
[PR #139](https://github.com/helloinnovators1/odeistudio/pull/139) merged after API CI, container build/smoke and security checks passed. It reconciles repository index deletion and snapshot retention with #128 path hardening, #127 title branding, #136 demo lifecycle and #138 desktop hardening. PR #129 was superseded and closed without merge.

### Superseded PRs
PR #135 and #129 are closed without merging to avoid their conflicts; their work is carried forward in #138 and #139 respectively.

### Other merged PRs
PR #127 title branding, #128 path/index security hardening, #130 CodeQL action update, #131 React type update, #132 Monaco update, #133 Vitest update, #134 smoke-title compatibility, #136 demo-data lifecycle, #137 demo-fixture preview, #138 desktop IPC hardening, #139 repository/workspace lifecycle cleanup and #140 historical deployment evidence reconciliation are merged. PR #93 is closed without merge as superseded by #140.

### Merged PR #137 — MAC fixture preview
[PR #137](https://github.com/helloinnovators1/odeistudio/pull/137) adds a bounded read-only preview API and MAC Console UI for synthetic fixtures. Exact-head API CI, container and security checks passed; product-facing modules are not yet integrated.

## Audit scope reviewed


## Source areas reviewed so far

- OIDC/JWKS token verification and client allowlist.
- Organization/project membership and owner/member access.
- MAC platform operator registry and server-side permission checks.
- OCI sandbox profiles, container argument construction, workspace validation, resource bounds and cleanup.
- Signed patch approval capabilities, replay and path validation.
- Repository index path safety and secret redaction (PR #128 merged); lifecycle deletion/retention cleanup PR #129 remains open with conflicts to resolve.
- Local companion pairing/session/origin controls and patch-apply primitives.
- Electron main/preload bridge and privileged filesystem/Git/terminal/browser operations.
- CI/security workflows, dependency auditing, secret scan, CodeQL, smoke tests and dependency-update configuration.
- MAC environment revision governance and deployment attempt lifecycle foundations.
- MAD incident/telemetry API and worker foundations.

This is not yet a complete source-by-source audit. The full database store/migration, frontend, integrations, worker concurrency/recovery, deployment and external operational audit remains.

## Existing follow-up PRs

- #128 repository index descriptor/path substitution and redaction hardening.
- #129 repository index/snapshot lifecycle fencing and cleanup.
- #130 CodeQL action update.
- #131 React type dependency update.
- #132 Monaco Editor update.
- #133 Vitest update.
- #134 production smoke title compatibility.
- #135 desktop IPC/pathspec security.
- #136 MAC synthetic demo-data and status reconciliation.

Open PRs are not counted as merged or production accepted.

## Production release blockers

- Production ODID issuer/client/callback/resource/scopes/JWKS and tenant acceptance.
- Production MongoDB replica-set/sharded topology, least privilege, backup/PITR and restore proof.
- Rotation/revocation of database credential disclosed in setup material and credential history review.
- Managed secrets/vault and concrete provider adapters accepted in real staging accounts.
- Dedicated hardened execution worker fleet and hostile-code isolation.
- Migration/rollback, crash recovery, fault injection and canary drills.
- Authenticated browser E2E, accessibility and visual acceptance.
- Physical target Windows acceptance, signed desktop installer/update/recovery and cross-platform builds.
- Monitoring, alerting, SLO/on-call, incident operations and restore drills.
- Branch protection, independent reviews and required checks.
- Reproducible desktop dependency lock and supply-chain acceptance.

PRs #128, #130–#134 and #136 have been merged. No production deployment, migration, secret rotation or external acceptance is claimed.


## Documentation inventory refresh — 2026-12-31

A repository-wide Markdown-family documentation pass fetched and inspected all 134 tracked files on main SHA `aceae134b7eb5acfeaa826aab2ecffd886bc4d06`. The full inventory and findings are recorded in [ECOSYSTEM_DOCUMENTATION_AUDIT_2026-12-31.md](ECOSYSTEM_DOCUMENTATION_AUDIT_2026-12-31.md). This closes the documentation-file inventory pass only; it does **not** close the source-code, worker, persistence, deployment, provider or external operational audit. Historical status snapshots and upstream mirrors remain preserved and non-authoritative for current implementation.