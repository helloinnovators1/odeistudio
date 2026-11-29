# ODEI Studio Ongoing Project Audit — 2026-11-28

## Current status

**Audit: OPEN / IN PROGRESS. Production: NO-GO.**  
**Baseline:** main `41aeefeb6b3b27a197464e824da366f0e2e6a74c` at audit start.

## Whole-product module inventory

30 logical modules:
- 4 built foundation (13.3%)
- 23 partial/in progress (76.7%)
- 3 planned/not built (10.0%)

See [canonical module catalog](MODULE_CATALOG.md) for numbered inventory, evidence and gates. Built foundation does not mean production readiness.

## Active implementation branches / PRs

### PR #135 — Electron desktop IPC and Git pathspec security
[PR #135](https://github.com/helloinnovators1/odeistudio/pull/135) restricts privileged IPC to configured app origin/path and literalizes Git pathspecs. Exact-head CI/review still pending at audit snapshot.

### PR #136 — MAC synthetic demo-data lifecycle and module status
[PR #136](https://github.com/helloinnovators1/odeistudio/pull/136) proposes:
- Synthetic deterministic fixture data, tagged with reserved marker `odei-demo-v1`.
- Idempotent seed/refresh.
- MAC server-owned permission for ON/OFF, hide/unhide and remove.
- Audited successful actions and denied permissions; transaction-bound success audit.
- Workspace Settings controls using in-memory ODID bearer; response-size bounds and explicit delete confirmation.
- Tests for store lifecycle, role authorization, audits, validation and web transport.
- Synchronization of README, Roadmap, Implementation Status, module catalog and docs index.

**Incomplete:** downstream product-wide demo filtering/labels and autonomous cross-module demo test journeys. A dedicated MAC Console modal is now integrated into the workbench (View menu and Workspace Settings entry). Prior validated head API/container/security CI passed; CI is re-running for the newer console/UI/docs commits. Demo data must remain disabled in production until filtering and isolation acceptance are completed.

Initial CI detected defects (incorrect future-import spelling, dependency-default lint violations, import ordering, test variable/audit assertions, and a reused Response body in the browser test). These were corrected. Validation on code commit `825e03cedf1db1357bdd7ec7e7a7613addf0ab3d` passed API CI 6/6 (run [46249318872](https://github.com/helloinnovators1/odeistudio/actions/runs/46249318872)), container build/smoke (run [46249318833](https://github.com/helloinnovators1/odeistudio/actions/runs/46249318833)), and security 4/4 including CodeQL (run [46249318927](https://github.com/helloinnovators1/odeistudio/actions/runs/46249318927)). Subsequent PR commits are documentation-only, verified by compare. PR remains open/unmerged; independent review and merge approval are still required.

## Source areas reviewed so far

- OIDC/JWKS token verification and client allowlist.
- Organization/project membership and owner/member access.
- MAC platform operator registry and server-side permission checks.
- OCI sandbox profiles, container argument construction, workspace validation, resource bounds and cleanup.
- Signed patch approval capabilities, replay and path validation.
- Repository index path safety and secret redaction (open hardening PRs).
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

No production deployment, migration, secret rotation, PR merge or external acceptance is claimed.
