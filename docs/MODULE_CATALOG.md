# Canonical ODEI Studio Module Catalog

> **Current repository state (2026-12-16):** This catalog distinguishes the protected `main` baseline from the unmerged NEXUS feature stack. The current candidate is PR #202 (`feat/nexus-real-local-demo-runtime`); reviewer execution-evidence work from PR #240 is now merged into that candidate branch. PRs, passing CI and feature-branch code are not counted as merged to `main` or production accepted.

**Snapshot date:** 2026-12-16 (feature-branch reconciliation; production acceptance remains separate)  
**Audit-start baseline:** protected `main` at `aceae134b7eb5acfeaa826aab2ecffd886bc4d06`; feature-branch implementation is recorded as partial until merged and accepted.  
**Counting rule:** Modules are logical product/workstream units, not every package, route, file or upstream specification. “Built” means a capability has a merged implementation and baseline tests; “Partial” means foundation exists but the complete acceptance contract is unfinished; “Planned” means no complete implementation exists. CI is evidence for a commit, not production acceptance.

## Executive counts

| Status | Modules | Share |
|---|---:|---:|
| Built foundation | 4 | 13.3% |
| Partial / in progress | 25 | 83.3% |
| Planned / not built | 1 | 3.3% |
| **Total** | **30** | **100%** |

No “built foundation” label implies production-ready.

## Module inventory

| ID | Module | Status | Evidence / next acceptance gate |
|---|---|---|---|
| M01 | API service foundation, config and health | Built | FastAPI, config validation, health/readiness; deploy and operations acceptance remains |
| M02 | ODID browser authentication and identity | Partial | PKCE/token lifecycle and shell token bridge now expose the expiring ODID session separately from companion credentials; real issuer/audience/callback/JWKS staging validation remains blocked on production identity-provider registration |
| M03 | Organization, project, tenant access and role policy | Partial | Server authorization and project membership; complete route-by-route isolation, provisioning/invitations/transfer |
| M04 | Local companion pairing and bounded read-only workspace | Built | Loopback pairing, native bounded reads; signed installer/device acceptance and identity lifecycle |
| M05 | Workspace editor, browser and multi-card UI | Partial | Responsive Studio home/IDE shell, app launcher, authenticated Projects panel with project creation/selection handoff into NEXUS, and MAC/MAD entry points exist on the feature branch; full desktop/tablet/mobile UX, editor parity and end-to-end module coverage remain |
| M06 | NEXUS chat and streaming | Partial | Authenticated consented chat and SSE; provider production configuration, acceptance and richer capabilities |
| M07 | Durable owner-scoped conversations | Built | Persistence, bounded transcripts, optimistic concurrency and tests; retention/encryption operational proof |
| M08 | Attached-excerpt inspection tools | Partial | Bounded read-only excerpt tools; safe project-wide retrieval and provenance |
| M09 | Durable task records and append-only task events | Built | Mongo-backed task persistence/events and workspace snapshot retention cleanup (PR #139); transaction-capable Mongo and full operational acceptance |
| M10 | Task planning, approval and execution lifecycle | Partial | Feature stack adds durable dependency-aware plan steps, owner approval, idempotent dispatch, isolated profile execution, artifact-backed verification and bounded continuation (PR #202); live worker deployment, full repair acceptance and failure/recovery drills remain open |
| M11 | Patch proposal creation and review | Partial | Persisted bounded proposals; complete multi-file transactional application |
| M12 | Companion-approved local patch apply | Partial | Signed challenge-bound single-file apply; journaled multi-file transactions, rollback, crash recovery |
| M13 | Repository indexing, intelligence and retrieval | Partial | PR #128 path/index hardening and PR #139 marker-safe deletion/lifecycle cleanup merged; this branch adds authenticated project-scoped exact search and source citations in the browser. Owner-approved retrieval-quality benchmark and semantic-provider acceptance remain |
| M14 | Durable execution runs, events and history | Partial | Feature stack adds durable run/lease binding, cancellation, snapshot provenance and artifact receipts (PR #202); deployed fleet, lease-expiry/restart drills and production evidence remain open |
| M15 | Isolated OCI execution sandbox | Partial | OCI restrictions and bounded execution; dedicated hardened runtime and hostile-code acceptance |
| M16 | Execution worker lifecycle and fleet operations | Partial | Dedicated API execution-worker and specialist-worker container entrypoints plus heartbeat/lease supervision are implemented in the feature stack; OCI-capable persistent hosting, monitoring, scaling and crash/recovery acceptance remain open |
| M17 | Parallel jobs/worktree orchestration | Partial | Durable job foundations; end-to-end agent/worktree orchestration |
| M18 | MAC server-enforced platform RBAC | Partial | Server-owned issuer/subject assignments; operator provisioning, full policy tests and review |
| M19 | MAC environment revisions and approvals | Partial | Draft/revision/two-person approval/promote/rollback draft; external vault/provider acceptance |
| M20 | MAC deployment ledger and worker | Partial | Deployment attempt/worker foundation; real provider reconciliation, rollback and worker operations |
| M21 | MAD telemetry, incidents and alerting | Partial | Authenticated Studio MAD console now displays execution/specialist worker health, queues, 24h execution totals, alerts and incidents; acknowledge/resolve/reopen uses version-checked audited API transitions with 30s refresh. Live telemetry delivery, SLOs, alert routing and on-call acceptance remain |
| M22 | MCP gateway and tool governance | Partial | Configured read-only server/schema foundation, specialist-child grants, and parent NEXUS conversation grants now exist on the feature branch. Parent grants are project-owner-only and bound to tenant/project/conversation, exact schema digest, expiry and invocation quota; each call revalidates and audits consumption, and revocation blocks subsequent calls. Write-capable tools, live server/provider acceptance and production operations remain |
| M23 | GitHub App and repository integration | Partial | GitHub App client foundations; production app installation, scopes, webhook and action acceptance |
| M24 | Electron desktop host and privileged bridge | Partial | Desktop host/bridge exists; IPC security remediation PR, signing, installers and OS acceptance |
| M25 | MAC synthetic demo-data controls | Partial / in implementation | PR #136 merged lifecycle API/console; PR #137 merged bounded read-only fixture preview. Product-wide demo filtering/labels and autonomous cross-module test journeys remain |
| M26 | CI, unit/integration/browser automation and supply-chain checks | Partial | CI and security workflows exist; full coverage, deterministic acceptance, branch protection and platform matrix |
| M27 | Authenticated browser QA, accessibility and visual regression | Partial | Playwright now covers authenticated Projects launcher-to-NEXUS handoff, ODID-versus-companion token separation in MAD, and parent MCP grant/revoke UI. OIDC/API/MCP are mocked; exact-head CI is pending, and live issuer/API/server acceptance, MAC journey, keyboard/screen-reader/axe checks and deterministic visual baselines remain |
| M28 | Complete autonomous agent loop: tools, verify, repair, review | Partial | Feature stack integrates governed model tool-calling, durable planning/continuation, owner-approved isolated execution, artifact-backed verification, review-only patch proposals and specialist roles (PR #202); reviewer and implementer access to bounded same-task execution evidence is integrated by `04d678129ed6c57dcf91a3f7ea19a0e0086cc315`. The shell now retains the ODID session while NEXUS is hidden and passes project selection into the authenticated agent. A general live model-directed plan→tool→approve→execute→test→repair→reverify lifecycle, write-capable MCP tool governance and production acceptance remain incomplete |
| M29 | Agents Window, CLI, cloud/background agent experiences | Partial | Durable task-scoped researcher/planner/implementer/test-engineer specialist children, owner consent, checkpoints, worker leases and NEXUS specialist-panel UI exist in the feature stack; dedicated Agents Window, CLI, production background-agent fleet and authenticated restart/resume acceptance remain open |
| M30 | Provider/infrastructure operations and production release | Partial | Deployment matrix/docs and feature-branch MAC/MAD entry points; the Vercel ODEI frontend preview builds, but no dedicated ODEI API/worker origin, production ODID issuer/client/audience/scopes or live authenticated staging acceptance is configured. Concrete provider adapters, secrets, storage, monitoring, backup/restore and rollback acceptance remain |


## 2026-12-16 feature-branch integration update (not production acceptance)

- Added the authenticated Studio Projects dialog, organization/project loading and creation, and direct selected-project handoff into NEXUS.
- Added MAC and MAD launcher entry points. The MAD console uses the expiring ODID bearer session (never the companion token), polls live metrics every 30 seconds, and exposes audited incident transitions.
- Kept NEXUS mounted after first use so its in-memory ODID session survives navigation back to the Studio home screen while preserving lazy loading on first open.
- Added owner-controlled parent NEXUS MCP grants: per-conversation tool catalogue, explicit grant/revoke UI, exact schema binding, expiry, call quota, atomic per-call revalidation, and durable grant/consumption audit. Parent tools remain strictly read-only and deployment-allowlisted; write-capable MCP operations are not enabled.
- Added authenticated Playwright assertions for the Projects launcher handoff and for ODID-versus-companion token separation in MAD. These tests use mocked identity/API fixtures; live production identity and API acceptance are still outstanding.
- The latest frontend preview build is READY on feature commit `7ab9792a096c5726ec1b458549eed5d509b8a074`. GitHub exact-head workflow checks are pending; this is not a merge or production release.

## Definition of done (applies to every module)

A module is only **Built** after:
1. implementation and source audit are complete for its scope;
2. tests include success, denial, boundary, failure and regression cases appropriate to the risk;
3. exact-head CI and security checks are recorded;
4. documentation and API/UI contracts are synchronized;
5. no unresolved inconsistency or known blocker is hidden;
6. production dependencies and operational acceptance are separately labeled.

## Reconciliation policy

This catalog is the canonical module count/status table. Update it in the same PR as module code, tests and roadmap changes. Historical snapshots are preserved but must be labeled historical and must not override the newest snapshot. Never infer completion from a design doc, PR existence, passing CI alone or a deployment status from an older commit.
