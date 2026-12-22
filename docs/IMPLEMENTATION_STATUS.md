# Implementation Status

> **Current repository state (2026-12-21):** This document contains a dated audit update, but the detailed mainline reconciliation below is historical. Open PRs and passing checks are not counted as merged or production accepted. See the [Canonical Module Catalog](MODULE_CATALOG.md) and the current global ecosystem audit for branch-local evidence.


## Current authoritative snapshot — 2026-11-29

**Audit state: OPEN; implementation and source-by-source review continue.**  
**Production release: NO-GO.**  
**Status snapshot:** 2026-12-21. The baseline `41aeefeb6b3b27a197464e824da366f0e2e6a74c` is the pre-audit starting point; subsequent work has been merged into main where noted below.

### Module counts

- **30 total logical modules**
- **4 built foundations (13.3%)**
- **24 partial/in progress (80.0%)**
- **2 planned/not built (6.7%)**

The authoritative module-by-module status and acceptance gates are in [Canonical Module Catalog](MODULE_CATALOG.md). These labels do not mean production readiness.

### Current implementation activity

- **NEXUS lifecycle PR #296** remains open/unmerged. It adds encrypted continuation state and worker-stop/lease-fencing foundations. **PR #357** adds a MongoDB integration race test proving concurrent consumers cannot both consume one approval on the tested path; exact-head API CI passed 8/8, Security Scanning passed and API Container Build passed. This is test evidence, not proof that the real model-tool loop is fully governed or that restart recovery is complete. Keep write-capable tools disabled.
- **PR #354** remains draft/unmerged. Its TypeScript indexer exact-head API CI passed 8/8 and Security Scanning passed 5/5. Persistent incremental storage, multilingual coverage, deletion propagation, tenant isolation and measured semantic retrieval remain open.
- **PR #328** remains draft/unmerged and consolidates desktop packaging compatibility and DOMPurify remediation. Exact-head API CI and security checks passed; desktop packaging jobs passed. Independent review, merge and fresh mainline verification remain outstanding.
- **PRs #346 and #350** remain unmerged Companion recovery hardening. Their recorded exact-head API CI, API Container Build and Security Scanning workflows passed; complete multi-file transaction, before-image rollback and crash-recovery acceptance remain open.
- **Global research refresh** is committed separately at [d97d9e1](https://github.com/helloinnovators1/odeistudio/commit/d97d9e14a7a4b3e26e53ef8900fdf38cee27236c) on `research/agent-harness-security-refresh-20261221`; it is not yet merged into main or included in PR #351.

- **Merged PR #136:** MAC-governed synthetic demo lifecycle, deterministic fixtures, authenticated/audited API, dedicated MAC Console modal (View menu and Workspace Settings entry), tests and module/docs synchronization are in `main`. Product-wide demo-data filtering/labeling and cross-module autonomous demo journeys remain incomplete.
- **Merged PR #137:** audited read-only fixture preview API and MAC Console UI; exact-head API CI, container and security checks passed.
- **Merged PR #138:** desktop IPC origin/path hardening and Git pathspec remediation; exact-head API CI and security scanning passed.
- **Merged PR #139:** repository index deletion, workspace snapshot retention and lifecycle cleanup; API CI, container and security checks passed.
- Continue auditing auth/RBAC, DB stores/migrations, workers/races/recovery, frontend, desktop, integrations, deployment and production operations.

### Production blockers

- Production ODID issuer/client/callback/resource/scopes/JWKS and tenant membership acceptance.
- Production MongoDB replica-set/sharded topology, least-privilege access, backup/PITR and restore validation.
- Rotation/revocation of previously exposed DB credentials; managed secret storage and credential-history review.
- Concrete provider/secret-manager adapters accepted in real staging accounts.
- Dedicated hardened execution workers and hostile-code isolation.
- Migration/rollback, crash recovery, fault-injection and canary drills.
- Authenticated browser E2E, accessibility and deterministic visual acceptance.
- Physical target Windows acceptance, signed desktop installer/update/recovery and cross-platform packaging.
- Monitoring, alerting, SLO/on-call, incident handling and restore drills.
- Branch protection, required checks and independent review.
- Reproducible desktop dependency lock and supply-chain acceptance.

### Demo data governance

MAC is the control authority for synthetic demo fixtures:
- ON/OFF; enabling requires seeded fixtures.
- Hide/unhide independently from enabled.
- Seed/refresh deterministic fixtures idempotently.
- Remove demo fixtures only (reserved marker) and disable/hide as a safety default.

Merged PR #136 adds the fixture store, authenticated/audited API, dedicated MAC Console UI, seed/refresh, ON/OFF, hide/unhide and remove controls. It does **not** guarantee every module filters/labels demo data or complete autonomous cross-module test journeys. Keep demo fixtures disabled in production until those downstream gates and isolation acceptance pass.

### Reconciliation policy

New current status replaces stale historical snapshots. Historical documents remain preserved but cannot override this snapshot. A PR or passing CI does not equal merged or production-accepted. No deployment, migration, secret rotation or production acceptance is claimed.

See:
- [Module Catalog](MODULE_CATALOG.md)
- [Roadmap](ROADMAP.md)
- [Production Readiness](PRODUCTION_READINESS.md)
- [Ongoing audit report](ONGOING_AUDIT_2026-11-28.md)

---

# Implementation Status

## Authoritative repository snapshot — 2026-11-23

This snapshot supersedes older dated snapshots retained below. It separates merged repository implementation, unmerged pull requests, exact-head CI evidence and external production acceptance.

**Verified main baseline:** `1fdaaa2405682ad7839773e3aecbbc0f60349de8` (PR #95 merge; production deployment READY).  
**Merged:** PRs #74, #76, #80, #81, #83, #85, #94 (asset MIME/cache/fallback correction) and #95 (exclude API paths from SPA fallback).  
**Mainline API CI:** PR #81 merge commit `ee1d18e686c8aeca48084f2ad5757388f90f8e02` passed API CI run [45115693055](https://github.com/helloinnovators1/odeistudio/actions/runs/45115693055); post-PR #85 mainline API CI [45119049000](https://github.com/helloinnovators1/odeistudio/actions/runs/45119049000) passed all six jobs on the merge commit. **Mainline Security Scanning:** post-PR #85 run [45119048998](https://github.com/helloinnovators1/odeistudio/actions/runs/45119048998) passed all four jobs.  
**Merged implementation PR:** [#85](https://github.com/helloinnovators1/odeistudio/pull/85) adds opt-in selection of up to five files from a paired companion, unsaved active-buffer precedence, path/size/budget validation, credential/private-key path exclusions, cancellation propagation and focused unit tests. Exact-head API CI passed all six jobs and Security Scanning passed all four jobs before merge; post-merge mainline API CI and Security Scanning both passed on the merge commit.
**Merged documentation PR:** [#83](https://github.com/helloinnovators1/odeistudio/pull/83) documents the separate ODEI Vercel project and required `/odeistudio` host rewrite; no project, route or deployment was created.  
**Open engineering issues:** [#63](https://github.com/helloinnovators1/odeistudio/issues/63) (main branch protection/review policy), [#64](https://github.com/helloinnovators1/odeistudio/issues/64) (authenticated browser E2E/accessibility/visual regression), and [#86–#90](https://github.com/helloinnovators1/odeistudio/issues/86) (repository intelligence, transactional apply, agent tool loop, parallel agents and browser/MCP automation).  
**Vercel account evidence:** Separate ODEI project `odeistudio` (`prj_NWP3i6HFCJb7UKpbyy79lWOPqnUd`) is linked to `helloinnovators1/odeistudio`; production deployment `dpl_BW8C1zJAJPve2NXeRpxSXDGe5Gc2` is READY at commit `1fdaaa2405682ad7839773e3aecbbc0f60349de8`. `https://zurios.vercel.app/odeistudio` serves ODEI; `https://zurios.vercel.app/` continues to serve Zuri OS. The ODEI project has only `VITE_BASE_PATH=/odeistudio/`; no API or ODID public configuration is present. `/odeistudio/api/*` now returns a real 404 rather than SPA HTML.  
**Production decision: NO-GO.** No production deployment, staging acceptance, production ODID/MongoDB/secrets, hardened worker fleet, backup restore, target Windows device acceptance or rollback drill is evidenced.

| Workstream | Verified in main | Remaining production / acceptance gates |
|---|---|---|
| NEXUS identity/chat | PKCE browser foundation, token lifecycle, server-authorized org/project selection, consent-gated chat, SSE stream/cancel and tenant-scoped conversations. | Real ODID issuer/client/callback/scopes/audience/JWKS; tenant-isolation staging; complete audit coverage. |
| Inspection/context | Bounded inspection over explicitly attached excerpts; PR #85 is merged with explicit selection of up to five companion files, unsaved-buffer precedence, sensitive-path exclusions, cancellation and strict context budgets. | Whole-repository exact/semantic/symbol/dependency indexing, retrieval provenance and authenticated browser acceptance remain open. |
| Editing | Multi-file proposal representation and diff review; one-file companion application. | Durable multi-file transaction journal, before-images, rollback, crash recovery, Windows/POSIX parity and fault-injection tests. |
| Tasks/execution | Durable tasks, snapshots, run/event/lease persistence, worker/sandbox integration, cancellation, artifacts/history foundations. | Dedicated hardened worker fleet, hostile-code isolation, immutable images, restricted egress, quotas and failure/recovery drills. |
| Local companion | Loopback-only companion, pairing, bounded read-only access and signed challenge-bound single-file apply. | Signed installer/update, Windows 10 build 18362.1256 device acceptance, identity binding and multi-file rollback/recovery. |
| MAC/MAD | MAC RBAC/environment revision governance and deployment ledger/worker foundation; MAD telemetry/incident operations. | Real provider/secret-manager adapters, staging migration/rollback, reconciliation, database-enforced append-only audit and complete audit coverage. |
| Browser QA | Playwright/Chromium CI and shell/responsive baseline. | Authenticated ODID/org/project/chat/stream/task/patch/execution journeys, screen-reader/keyboard testing, axe/equivalent and deterministic visual baselines (#64). |
| Repository governance | CI/security workflows pass on main. | Main protection, independent review, required checks, stale-review dismissal, conversation resolution and force/direct-push restrictions (#63). |
| Hosting / domains / data | ODEI Vercel frontend project and `/odeistudio` host routing are deployed; SPA asset and API fallback semantics are corrected. | API host, production MongoDB, object storage, KMS/secrets, identity, hardened workers, monitoring/WAF, backups and rollback remain external gates. |
| Operations / release | Mainline API CI and Security Scanning pass on the recorded commits. | Staging, immutable artifacts/SBOM, backups/PITR and restore, observability/on-call, incident drills, canary, smoke tests and tested rollback. |
| Product breadth | NEXUS and workspace foundations. | Full agent tool loop, test-and-repair, subagents, Agents Window/CLI/background/cloud agents, browser automation and MCP governance are not delivered as complete workflows. |

## Current release blockers

1. Production ODID issuer/client/audience/JWKS and tenant/RBAC acceptance are not verified.
2. Production MongoDB replica-set/sharded topology, private connectivity, least-privilege roles, backup/PITR and restore drill are not verified.
3. A database credential was disclosed in earlier project setup material. Treat it as compromised until rotated and revoked at the source; rotation evidence is unavailable.
4. Concrete cloud deployment-provider and external secret-manager adapters have not been accepted in a real account.
5. Dedicated hardened execution workers and hostile-code isolation acceptance are outstanding.
6. Authenticated browser E2E/accessibility/visual regression and physical Windows target-device acceptance are outstanding.
7. Main branch protection is not configured; PR #74 did not have independent approving review.
8. DNS/domain, frontend/API hosting, TLS, WAF, object storage, monitoring, email and incident operations are not verified.
9. No staging or production deployment, migration acceptance, backup restoration, canary, smoke test or rollback drill is recorded.

## Current tracking

- [Issue #63 — protect main with required reviews and CI/security checks](https://github.com/helloinnovators1/odeistudio/issues/63)
- [Issue #64 — authenticated browser E2E, accessibility and visual regression](https://github.com/helloinnovators1/odeistudio/issues/64)\n- [Issue #84 — unblock the separate ODEI Vercel project and `/odeistudio` host route](https://github.com/helloinnovators1/odeistudio/issues/84)
- [Issue #86 — project-scoped repository indexing and code intelligence](https://github.com/helloinnovators1/odeistudio/issues/86)
- [Issue #87 — durable multi-file companion transactions and crash recovery](https://github.com/helloinnovators1/odeistudio/issues/87)
- [Issue #88 — governed agent tool loop and automated verification/repair](https://github.com/helloinnovators1/odeistudio/issues/88)
- [Issue #89 — parallel agents, worktrees, durable jobs and resumable sessions](https://github.com/helloinnovators1/odeistudio/issues/89)
- [Issue #90 — isolated browser automation, MCP integrations and event-driven agents](https://github.com/helloinnovators1/odeistudio/issues/90)
- [NEXUS Agent Workspace architecture and release gates](NEXUS_AGENT_WORKSPACE_IMPLEMENTATION.md)
- [Production and Deployment Readiness](PRODUCTION_READINESS.md)
- [Multi-provider Hosting, Domain and Infrastructure Deployment Matrix](PROVIDER_DEPLOYMENT_MATRIX.md)
- [Deployment and Environment Strategy](DEPLOYMENT.md)
- [Security and Privacy baseline](SECURITY.md)

The detailed dated implementation history, historical phase checklists and prior acceptance notes are preserved below. They are historical evidence and do not override the current snapshot above. A test/check is evidence for its exact commit only; it is not proof of external infrastructure acceptance.

---

## Historical implementation snapshots and phase records

## Authoritative repository snapshot — 2026-11-23 (PR #74 review candidate)

This snapshot distinguishes mainline code from unmerged candidate work, CI evidence, independent review, external acceptance and production deployment.

**Main at snapshot:** `33354c866beda0da44a3f65bbf42a35b552bb509`.  
**Recently merged:** [#68](https://github.com/helloinnovators1/odeistudio/pull/68) (NEXUS shell/browser baseline), [#69](https://github.com/helloinnovators1/odeistudio/pull/69) (NEXUS documentation), [#70](https://github.com/helloinnovators1/odeistudio/pull/70) (delivery snapshot correction), [#71](https://github.com/helloinnovators1/odeistudio/pull/71) (stale project-discovery response guard), [#72](https://github.com/helloinnovators1/odeistudio/pull/72) (npm lockfile and deterministic installs), and [#73](https://github.com/helloinnovators1/odeistudio/pull/73) (post-PR-72 documentation refresh).  
**Open integration PR:** [#74](https://github.com/helloinnovators1/odeistudio/pull/74), ready for independent review; latest merge-synchronized branch tip (see PR #74 Checks). It reconstructs MAC/MAD work on current main and restores the MAC environment panel while preserving PR #71's project-load race fix. It is not merged. PR #66 is closed as superseded by #74.  
**Open engineering issues:** [#63](https://github.com/helloinnovators1/odeistudio/issues/63) (main branch protection/review policy) and [#64](https://github.com/helloinnovators1/odeistudio/issues/64) (authenticated browser E2E/accessibility/visual regression). [#62](https://github.com/helloinnovators1/odeistudio/issues/62) is closed after PR #72.

| Workstream | Verified in main | Candidate work / remaining gates |
|---|---|---|
| NEXUS identity/chat | ODID Authorization Code + PKCE browser foundation, in-memory token lifecycle, authenticated organization/project discovery, consent-gated Responses API chat, SSE streaming/cancellation and owner/tenant-scoped conversations. | Real ODID issuer/client/callback/scopes/audience, API issuer/JWKS/CORS, production credentials and staging tenant isolation. |
| Project discovery | PR #71 merged. Request-generation guards prevent stale project-list success/error/loading updates crossing organization changes, sign-out or session expiry. | Authenticated browser acceptance of organization/project switching remains open in #64. |
| Inspection/proposals | Bounded tool loop over explicitly attached excerpts, redaction, persisted proposals, owner decisions and signed one-use capability for one-file local apply. | Broader safe multi-file context, conversation/proposal mutation-audit consistency, authenticated proposal/apply/recovery journeys. |
| Tasks/execution | Durable task planning/approval, filtered workspace snapshots, separate upload/execution consent, approved profiles, durable runs/events/leases, worker/sandbox integration, cancellation, artifacts/history. | Production hardened worker/runtime, concrete secret/provider integration, hostile-code isolation and crash/retry/lease/cancel/cleanup drills. |
| Local companion | Explicit workspace selection, bounded read-only inspection, pairing and signed fresh-challenge-bound one-file apply. | Multi-file journal, rollback/crash recovery, durable receipt/audit, signed installer/update and actual Windows 10 build 18362.1256 device acceptance. |
| MAC/MAD | MAD telemetry and incident operations are in main; MAC RBAC/permission foundation is in main. | PR #74 adds environment revisions, NEXUS MAC panel, transactional audit fail-closed behavior, bounded/cancellable secret resolution, separate request/approval roles, exact factory allowlists, provider idempotency retry coverage and worker packaging. The preceding code-equivalent head `a80c8005b6ee9bdae7b4304368a67be0238c1e0a` passed API CI 6/6 and Security Scanning 4/4. The final merge-synchronization commit is rerunning both workflows; check the PR's Checks tab for the current head. Independent security review, concrete production adapters, staging migration/rollback and hardened worker deployment remain required. |
| Browser QA | Playwright/Chromium CI; panel open/shortcut, accessible landmark, safe unauthenticated state, narrow/desktop overflow and project request-generation unit tests. | Authenticated ODID/org/project/chat/stream/cancel/task/execution/patch/companion/MAC/MAD journeys, axe/accessibility, keyboard/focus/dialog tests and deterministic visual baselines. |
| Web dependencies | PR #72 merged: lockfile v3, npm 10.9.4 pin, Node/npm engine range, `npm ci` in API CI and Security Scanning. | Keep lockfile current and require lockfile-based installs in new workflows. |
| Repository governance | `main` remains unprotected; no active ruleset was found. The connected integration cannot administer branch protection. | A repository administrator must configure independent review, required CI/security contexts, stale-approval dismissal, conversation resolution, and force-push/direct-push restrictions. |
| Agents/production | Full Agents Window/CLI/background orchestration product is not delivered. No production deployment is claimed. | Agent lifecycle/orchestration/policy/observability; real provider configuration, secrets, backups/restore, staging, monitored rollout and rollback. |

### Verification evidence and limits

- PR #68, #71 and #72 passed their reported final-head checks before merge. PR #74 code-equivalent head `a80c8005b6ee9bdae7b4304368a67be0238c1e0a` passed API CI 6/6 and Security Scanning 4/4; current merge-synchronized branch tip is rerunning both workflows; see the PR's Checks tab for the current head.
- The preceding code-equivalent PR #74 head passed all four Security Scanning jobs: CodeQL, Python dependency audit, web dependency audit and secret scanning.
- The preceding code-equivalent PR #74 head passed all six API CI jobs: Ubuntu and Windows Python 3.10/3.12, MongoDB replica-set transaction integration, and web unit tests/build/Playwright. The latest merge-synchronized head is rerunning the same workflows.
- PR #74's transaction/audit tests prove the mutation and success-audit use the same MongoDB transaction session and that missing transaction support fails closed. The worker tests bound secret resolution and simulate provider success followed by cancellation before receipt persistence, verifying the same idempotency key is reused on reclaim.
- Provider and secret-resolver factories now require exact deployment-owned JSON allowlists. This does not provide concrete cloud-provider or secret-manager implementations; none has been accepted in a real environment.
- PR #74 is not merged and has no independent security approval. PR #66 is closed as superseded, not merged.
- `main` remains unprotected. A repository administrator must configure protection and review rules.
- No live ODID provider, production MongoDB, production model credentials, external secret manager, deployed worker fleet or physical Windows 10 target device was accessed or accepted. No production migration or deployment was performed.

### Immediate dependency-ordered work

1. Confirm the rerun of API CI and Security Scanning on the current PR #74 head, then obtain independent security review.
2. Implement and accept concrete provider/secret-manager adapters; prove provider idempotency in the actual upstream APIs.
3. Run migration dry-run, transactional backfill, full history verification and rollback in staging.
4. Deploy the worker only in a hardened isolation boundary and complete crash/restart/lease/cancel/cleanup drills.
5. Complete authenticated NEXUS browser journeys and accessibility/visual regression under issue #64.
6. Have a repository administrator configure branch protection and release governance under issue #63.
7. Complete real ODID, MongoDB, backup/restore, Windows device and monitored rollout/rollback acceptance before any production release.

---

## Historical snapshot — superseded by the authoritative snapshot above

This is the authoritative current status. Sections after the historical separator record prior implementation increments and must not override this snapshot.

| Capability | Repository state | External acceptance still required |
|---|---|---|
| NEXUS chat and project workflows | Integrated: ODID PKCE foundation, authorized organization/project selection, consent, composer, streaming/cancellation, durable owner-scoped conversations, attached-excerpt inspection, task planning/approval and proposal review | Real ODID issuer/client/redirect/resource/scopes, production API issuer/JWKS/CORS, staging identity and tenant tests |
| Local companion and approved apply | Integrated: explicit folder selection, bounded read-only scanning, pairing, signed challenge-bound single-file apply and local prerequisite diagnostics (`odei-companion --diagnose`, PR #39) | Run diagnostics and actual folder-picker/pairing/apply tests on Windows 10 build 18362.1256; signed installer/update and key rotation |
| Multi-file apply and durable recovery | Not implemented | Transaction journal, rollback, crash recovery and acceptance tests |
| NEXUS execution stack | PRs #26–#33 merged; PR #35 adds durable execution-event history to the chat panel. The stack includes OCI sandbox foundation, durable runs/leases/events, bounded snapshots, authenticated execution API, standalone worker, artifact retrieval, durable event timeline and project-wide execution history (PRs #35 and #43–#44) | Dedicated Linux worker, reviewed immutable profiles, hardened isolation, production storage/secrets, staging E2E and incident/recovery drills; richer artifact/review workflows remain open |
| MAD | Worker heartbeat, protected aggregate metrics and deterministic alerts; ODID-scoped audited metrics API; PR #47 adds persisted deduplicated incidents, versioned acknowledge/assign/resolve/reopen transitions, bounded incident listing and `mad:incident:manage` enforcement | Actual ODID scope registration/staging tests, dashboard UI, broad infrastructure telemetry, alert delivery and staging-calibrated thresholds |
| MAC | PR #41 adds deployment-owned exact issuer/subject platform roles, a fixed permission matrix, `GET /api/v1/mac/access`, append-only access audit and a fail-closed permission guard | Configure real operator assignments through approved deployment change; privileged feature modules, KMS/vault, provider adapters, dual-control approvals, access review, rotation and rollback |
| Agents Window / CLI / cloud or background agents | Not implemented as complete product workflows | Agent lifecycle, policy enforcement, tools, orchestration, observability and acceptance |
| Production deployment | Not completed or claimed | Real provider configuration, staging acceptance, backups/restore, release provenance, approval, monitored rollout and rollback |

### Mainline and CI evidence

- PR #47 adds the persisted MAD incident lifecycle and authenticated/audited operator routes. Its CI is the verification gate; merge and post-merge status must be recorded only after successful checks.

- PRs [#26](https://github.com/helloinnovators1/odeistudio/pull/26) through [#47](https://github.com/helloinnovators1/odeistudio/pull/47) are merged, including #43–#44 project-wide NEXUS execution history, #45 approved single-file local apply, #46 verified delivery snapshot, and #47 persisted MAD incident lifecycle.
- Current mainline after PR #47: `da60bb6af29e9aff468828a109b608b2cab19247`.
- PR #35 exact head `a37382578933e43aacc1feba8476a6eeace4c6b4` passed web, MongoDB integration, Windows/Ubuntu Python 3.10/3.12, CodeQL, dependency audits and secret scanning before merge.
- PR #36 exact head `df40221e885f538f90725f2c3c4f4761cc8f619c` passed the complete 11-check suite: Windows/Ubuntu Python 3.10/3.12, MongoDB integration, web, CodeQL, dependency audits and secret scanning before merge.
- PR #38 exact head `eb469750d8f781b281f00196397a018e15576240` passed Windows/Ubuntu Python 3.10/3.12, MongoDB integration, web, CodeQL, dependency audits and secret scanning.
- PR #39 exact head `776be4e7d9dbfff7d4fb024d7c93c2810845f408` passed Windows/Ubuntu Python 3.10/3.12, MongoDB integration, web, CodeQL, dependency audits and secret scanning.
- PR #41 exact head `c4a559b495e3e8bec99416c70fb9aeda41d08c5a` passed Windows/Ubuntu Python 3.10/3.12, MongoDB integration, web, CodeQL, dependency audits and secret scanning.
- These are GitHub-hosted checks. The new companion diagnostic is a prerequisite report, not proof that the user's historical Windows 10 build 18362.1256 device works.

### Security and release boundaries

- A database credential was previously exposed in project setup material. Treat it as compromised until rotated in the source provider, all dependent services updated, and old credentials revoked. Never commit or paste secrets.
- Secret-pattern heuristics are not a complete DLP or malware scanner and cannot guarantee that uploaded workspaces contain no secrets.
- OCI container flags alone are not a complete hostile multi-tenant isolation boundary. Provision and validate a dedicated Linux worker with an appropriate hardened runtime (for example gVisor, Kata or microVM), no host credential mounts, restricted egress, quotas and monitoring.
- Documentation and CI do not prove production provider connectivity, worker execution, desktop scanning, staging acceptance or deployment. No production deployment is claimed.

### NEXUS interaction and local write constraints

The browser editor remains read-only. The local companion's approved apply path is limited to a single file, requires project-owner approval, explicit local opt-in, a short-lived signed capability, a fresh one-use challenge and a live base-hash match. Multi-file transactions, durable rollback and crash recovery are not implemented. MAD now persists deduplicated incidents and audited lifecycle transitions under `mad:incident:manage` (PR #47); dashboard UI and alert delivery remain outstanding. Execution success moves work into validation; it is not equivalent to task completion or user acceptance.

---

## ODID browser PKCE client foundation — 2026-11-21

- Added `apps/web/src/odid-auth.ts`: provider-neutral OAuth 2.0 Authorization Code + PKCE S256 client. It validates issuer discovery, requires S256, binds the registered callback origin/path and state, bounds discovery/token response streams, uses the RFC 8707 resource parameter, and returns only a bounded bearer access token to caller memory.
- The short-lived PKCE state/verifier transaction is kept in sessionStorage for the authorization redirect and consumed before token exchange. Access and refresh tokens are never persisted by this helper; no client secret is accepted.
- Added Vitest coverage for discovery mismatch, PKCE parameters, callback-origin/state checks, transaction expiry/consumption, invalid token responses and oversized responses.
- Added [ODID_BROWSER_AUTH.md](ODID_BROWSER_AUTH.md), indexed it, and updated the chat operationalisation and identity integration contracts.
- This is an unconnected client foundation, not a completed ODID integration. No issuer/client/redirect/resource/scope values are configured, no callback route or runtime config exists, no token has been verified against a real ODID JWKS, and the NEXUS composer remains disabled. The helper does not refresh/revoke sessions or validate ID tokens.
- GitHub Actions on this pull request are the verification gate. No local browser or ODID staging test was performed in this hosted session.

## NEXUS Chat operationalisation contract — 2026-11-21

- Added [NEXUS_CHAT_OPERATIONALIZATION.md](NEXUS_CHAT_OPERATIONALIZATION.md) as the canonical operational contract for the Chat Panel: request lifecycle, UX/composer behavior, identity and project binding, cloud consent, data minimization, prompt-injection boundaries, streaming events, persistence model, proposal/approval, isolated execution and agent delegation.
- Indexed the document in [INDEX.md](INDEX.md).
- This is a requirements and acceptance-gate document, not evidence that the listed future capabilities are implemented. The current React panel remains a disabled shell; the typed browser transport is not connected to the composer. The API remains synchronous, read-only and stateless.
- The blocking integration inputs are still absent: approved ODID issuer/discovery metadata, public browser client ID, exact registered redirect URI, supported scopes/audience, access-token profile and refresh/revocation contract; production API issuer/audience/JWKS/CORS settings; and a trusted organization/project discovery and selection workflow. These values must not be invented or replaced by pasted bearer tokens.
- No conversation persistence, streaming, tool execution, patch application, shell, or agent delegation was enabled. Persistence requires an approved encryption/key-management, tenant isolation, retention and deletion design; writes and execution require their separate security controls.
- No local tests were run in this hosted repository session. GitHub Actions associated with this exact documentation commit `1f645d9ebc0cdfbea62857d372d7a45f7bb25687` subsequently completed successfully: [API CI run 561](https://github.com/helloinnovators1/odeistudio/actions/runs/44898288104) and [Security Scanning run 602](https://github.com/helloinnovators1/odeistudio/actions/runs/44898288100). These checks verify the committed repository state; they do not establish that the disabled composer, browser authentication, streaming, persistence, tool execution or full ecosystem are implemented. No merge to `main` or deployment was performed.

## IDE patch preview integration — 2026-11-21

- Added `previewWorkspacePatch` in `apps/web/src/companion.ts`: browser Web Crypto computes base hashes, the client sends only the proposed replacement and expected hashes to the paired local companion, and it validates the preview-only response contract and file identities.
- Added an active-file `Preview patch` action in `apps/web/src/App.tsx`. A separate proposed-content dialog requests and displays the unified diff; it has no apply/save/delete control and explicitly states that no files are changed.
- Added Vitest transport tests for update/create hash payloads, missing snapshots and rejection of a response that claims writes were performed. API companion tests cover the live handle read/hash preview and non-mutation.
- TypeScript/Vitest and API test suites are awaiting CI for the current head. No local build/test run was performed in this hosted session.
- Remaining: multi-file IDE authoring/review, persisted proposal state, explicit approval/rejection, safe handle-relative writes and rollback, authenticated ODID project binding, isolated command execution and diagnostics.

## Local companion patch preview increment — 2026-11-21

- Added authenticated `POST /v1/workspaces/{workspace_id}/patch-proposals` to the loopback companion. It re-lists the selected workspace through the retained root handle, reads each existing target through the handle-relative read API, checks expected SHA-256 base hashes, and returns bounded unified diffs for create/update/delete.
- Root-level new-file previews are supported. Nested directory creation is explicitly rejected; an existing empty directory is not mistaken for a new file.
- Request limits enforce at most 20 changed files, 1 MB per replacement, 5 MB aggregate replacement content, UTF-8 text and no NUL bytes. The proposal builder additionally enforces path safety, base hashes, hierarchy checks, base-content limits and diff budgets.
- The endpoint is authenticated by the existing one-time paired local bearer session and only operates on explicitly selected workspace IDs. The response is marked `preview_only` and `writes_performed: false`.
- Added companion route tests for update/create/delete previews, stale hashes, nested create rejection, missing session, binary/oversized content, empty-directory collision and confirmation that preview operations do not modify local files.
- No proposal persistence, reviewer approval, file application, rollback, shell or command execution was added. Local Windows 10 build 18362 validation and current-head CI are still outstanding.

## Patch proposal regression coverage — 2026-11-21

- Added regression tests for case-insensitive collisions against existing base paths, aggregate replacement content exceeding 5 MB, and aggregate base snapshots exceeding 5 MB.
- Together with prior tests, the proposal validator now has explicit coverage for create/update/delete diffs, stale hashes, path traversal, sensitive paths, file/directory conflicts, missing-file deletion, binary/invalid Unicode content, per-file limits, file-count limits, Windows device names and Unicode normalization.
- Tests are committed but not locally executed; latest-head GitHub Actions remains the verification gate.

## Patch proposal path validation hardening — 2026-11-21

- Extended cross-platform path validation to reject non-NFC Unicode aliases, Windows COM/LPT device aliases (including superscript variants), and path components exceeding the Windows 255 UTF-16-unit limit.
- Added regression cases for device aliases, overlong components and decomposed Unicode paths.
- These checks remain part of the read-only proposal builder; current-head CI is still required before treating them as verified.

## NEXUS patch proposal validation — 2026-11-20

- Added `apps/api/odei_api/services/patch_proposals.py`: a pure, read-only multi-file proposal validator that emits per-file unified diffs and SHA-256 base/result identities. It rejects traversal/absolute/drive/backslash/NUL paths, sensitive/excluded paths, Windows device/ADS/invalid names, stale hashes, case-insensitive duplicates, base/proposed file-directory collisions, missing-file deletes and binary/invalid-Unicode text. Base and replacement bytes are bounded before hashing/diff generation.
- Enforced 20-file, 1 MB/file, 5 MB aggregate replacement-content and 8 MB aggregate diff budgets. Added focused tests in `apps/api/tests/test_patch_proposals.py` and documented the contract in `docs/PATCH_PROPOSALS.md`, indexed from `docs/INDEX.md`.
- This is proposal validation only. It does not persist proposals, verify a fresh live workspace snapshot, expose an API, render a review UI, apply files, roll back, execute commands or run tests. The existing companion and scanner remain read-only. A fresh CI run is required; no local test run was available in this hosted repository session.

# Implementation Status

## Explorer path-collision remediation — 2026-11-20

- The first collision-hardening CI attempt [44835374813](https://github.com/helloinnovators1/odeistudio/actions/runs/44835374813) exposed an implementation defect: after detecting a file used as a parent directory, the builder stopped descending but still inserted the descendant at the workspace root. The web job correctly failed (23 passed, 1 failed); this is not counted as a pass.
- Corrected the builder to mark and skip the entire invalid hierarchy, expanded root-level and nested collision regression tests, and replaced locale-aware path sorting with stable code-unit ordering so parent paths always precede descendants. Fix commit: [66483ba](https://github.com/helloinnovators1/odeistudio/commit/66483ba97d7a80ef4c5f53fde7cebf2144f36d41); nested regression coverage: [5d910c8](https://github.com/helloinnovators1/odeistudio/commit/5d910c86a7a372be44322505bb8c72d45913970f); ordering correction: [c21f9b9](https://github.com/helloinnovators1/odeistudio/commit/c21f9b94d15f51f1af8417ad7e571e030cc9d6c2).
- The failed CI merge ref predates the final ordering correction. A new pull-request CI run against the corrected head is required before this fix is marked verified. No local test execution is available in this hosted repository-editing session.

## Latest continuation — 2026-11-20 (hierarchical Explorer)

- Added `workspace-tree.ts`, a deterministic tree builder over the already-authorized companion listing. It groups nested relative paths, sorts folders before files, preserves file metadata and rejects absolute, malformed, dot-segment and backslash paths.
- Replaced the flat Explorer listing with nested folder/file rows in the Monaco workspace. Folders can be collapsed; active file highlighting and file sizes are retained; a non-empty path filter reveals matching files and expands their ancestors. The implementation performs no additional filesystem reads and does not change companion permissions.
- Added Vitest coverage for nested grouping, deterministic ordering, filtered subsets, metadata preservation, malformed path rejection and deterministic handling of file/directory path collisions.
- Added accessible tree item/group semantics, Arrow Up/Down, Arrow Left/Right, Home and End navigation, and visible focus styling. This is Explorer navigation support, not full IDE keyboard-command parity.
- Updated `docs/IDE_WORKSPACE.md` and this status record. The increment is committed on the feature branch; CI must pass before it is called verified. No local test execution was available in this hosted repository-editing session.

## Latest continuation — 2026-11-20

- Branch HEAD before this continuation: `67e0cd28f1f1de42aa9c8e57130f7cc725e5f965`. API/web CI [44831115598](https://github.com/helloinnovators1/odeistudio/actions/runs/44831115598) and Security Scanning [44831115568](https://github.com/helloinnovators1/odeistudio/actions/runs/44831115568) both completed successfully on that exact commit.
- Added client-side Explorer path filtering over the already-authorized companion file listing. Matching is case-insensitive, trims surrounding query whitespace, searches relative paths and never performs additional filesystem reads or broadens companion permissions.
- Added focused Vitest coverage for empty queries, case-insensitive file/directory/extension matching and no-match results.
- Updated the Monaco workspace UI with a filter field, visible/total file count, and explicit empty/no-match states. The filter is cleared when changing workspaces or disconnecting.
- These new Explorer changes are committed on `feat/windows-handle-safe-scanner`; their API/web and security CI runs must complete before they are considered verified. No local test execution was possible in this hosted repository-editing session.
- Current scope remains read-only: no file writes, patch application, shell execution, terminal, diagnostics, agent orchestration, cloud/background agents or production deployment are claimed by this increment.


**Last updated:** 2026-11-20  
**Repository:** https://github.com/helloinnovators1/odeistudio  
**Default branch:** main


## Current verified snapshot (2026-11-20)

- Development branch: `feat/windows-handle-safe-scanner`; documentation reconciled after the latest verified code increment.
- Latest fully verified NEXUS chat code commit: `1362c61d44ccaaa68ef4999a5022ae203a9eb410`; the current branch tip includes subsequent documentation-only reconciliations.
- API/web CI [44828501275](https://github.com/helloinnovators1/odeistudio/actions/runs/44828501275): **passed all six jobs** on the code-equivalent documentation commit — Ubuntu and Windows with Python 3.10/3.12, web tests/build, and MongoDB 7.0 replica-set transaction integration. Ubuntu jobs: 146 passed / 6 skipped each; Windows jobs: 148 passed / 4 skipped each; MongoDB integration: 2 passed.
- Security scan [44828501029](https://github.com/helloinnovators1/odeistudio/actions/runs/44828501029): **passed all four jobs** — CodeQL Python/TypeScript, Gitleaks, Python dependency audit and web dependency audit.
- Web test output: 9 Vitest tests passed; TypeScript/Vite production build succeeded.
- Pull request [#1](https://github.com/helloinnovators1/odeistudio/pull/1) is open and draft; not merged. The target `main` remains at `5d9f8d6f9585ee6a0f40d0a6013500ffed901082` and has not been changed. The later commits after `1362c61` are documentation-only reconciliations; the code CI and security scans above passed on the same code state.
- No production deployment, Atlas connection, local Windows desktop scan or Windows 10 build 18362 validation has been performed.


## Verified repository work
- Audited the linked `infoedutechos/ODEI-Multi-Ecosystem` repository (recursive tree: 2,163 entries / 1,866 files) and documented the ODEI Studio source inventory, desktop path-bridge design, upstream orchestration, ODEI AI gateway boundary, Studio MAC/MAD separation, security caveats and migration work order in `docs/UPSTREAM_ECOSYSTEM_ALIGNMENT.md`.
- Imported 23 curated upstream Studio/ecosystem reference documents and made all 68 Markdown/text source documents available: 47 mirrored with original paths under `docs/upstream/mirror/` and 21 preserved as curated provenance-labelled snapshots under `docs/upstream/`. Added `docs/upstream/MIRROR_INDEX.md`; imported snapshots have credential redaction. They are historical source snapshots, not target implementation evidence.
- Added the upstream alignment document to the canonical `docs/INDEX.md`. This is a requirements/evidence synthesis; upstream code has not been copied or independently tested in this repository.

- Product architecture, MAC, hosting adapter scope and initial provider research were already present and re-checked.
- Added the complete documentation index and ecosystem handbook plus NEXUS, MAD, security, data model, API/events, engineering standards, roadmap, testing, deployment and desktop-ingestion specifications.
- Updated README with documentation navigation and API development instructions.
- Added initial FastAPI application, validated settings, liveness and readiness endpoints.
- Added initial health endpoint tests and GitHub Actions API test workflow.
- Added read-only project file listing, bounded UTF-8 reading and literal search utilities with traversal, symlink/reparse-point, binary, oversized-file and common-secret exclusions. Windows file reads and recursive enumeration use native handle-relative operations; POSIX listing uses `os.fwalk` with descriptor-relative metadata and no-follow/non-blocking opens. Root/nested `.gitignore`, file-count and aggregate-byte budgets are enforced. The in-memory `WorkspaceHandleRegistry` retains the selected root OS handle/descriptor and supports bounded list/read, per-workspace serialization and revocation.
- Added GitIgnoreSpec-based root/nested .gitignore support, file-count and aggregate-byte scan budgets; nested rule scope was corrected after a CI test exposed the defect.
- Added a read-only local companion prototype (`odei-companion`) with an OS folder dialog, a loopback-only FastAPI service, exact Origin and Host enforcement, standard CORS and Chrome Local Network Access permission flow, one-time five-minute pairing codes, five-attempt/minute pairing throttling, hashed one-hour bearer sessions, workspace list/read routes with basename-only labels (no absolute paths) and session revocation. It has no write, shell, deploy or LAN-listening endpoint; an initial browser pairing UI/client now supports explicit user-gesture loopback connection, Chrome loopback-network permission handling, one-time pairing, in-memory bearer tokens, multiple selected roots, read-only file preview and session revocation. Authenticated tenant binding, user-facing consent/audit controls and a signed installer are not yet implemented. The companion can hold multiple separately selected roots in one process.
- Added a NEXUS planning service using the OpenAI Responses API, with no tools enabled, bounded task/context input, explicit cloud-model consent, secret redaction and Responses store=false.
- Added a bounded NEXUS Responses API tool loop with only read-only list/read/search functions, strict schemas, trusted injected workspace identity, a six-round/twelve-call limit, stateless store=false history replay and secret redaction. Mutating tools, authenticated execution-agent routes and sandbox execution remain unimplemented; a separate authenticated planning-only route is now implemented.
- Added a guarded NEXUS task lifecycle domain model with explicit legal transitions, terminal states, plan-before-approval enforcement and optimistic version checks.
- Added MongoTaskStore with tenant-scoped queries and optimistic version matching. Replaced the unbounded embedded event array with a separate append-only `task_events` collection; task state and event writes are committed in one MongoDB transaction (requires replica set/sharded-cluster transaction support).
- Added a lazy PyMongo Async client factory, explicit 3-second server-selection timeout, FastAPI lifespan ownership/cleanup, and a real readiness ping. Missing/unreachable MongoDB now returns 503 rather than a false healthy status. Added configuration/readiness tests; no Atlas connection has been attempted because no credential is configured in the repository.
- GitHub Actions run [44738162641](https://github.com/helloinnovators1/odeistudio/actions/runs/44738162641) passed on commit `f2c7f818f7e85eaf9d83a25003919fa34a0496f6`: Ruff `All checks passed!`; pytest `34 passed, 1 warning`. This run includes Mongo client lifecycle/readiness and transactional task event persistence.
- GitHub Actions run [44738649409](https://github.com/helloinnovators1/odeistudio/actions/runs/44738649409) passed on commit `8580f228405a19c327d318ca70d8de2bd0fb989c`: Ruff `All checks passed!`; pytest `44 passed, 2 warnings`. This includes the OIDC/JWKS verifier and organization-membership tests.
- GitHub Actions run [44738839514](https://github.com/helloinnovators1/odeistudio/actions/runs/44738839514) passed on commit `faa97e292f2c5b0e24ee23614cc4a22fd0d96389`: Ruff `All checks passed!`; pytest `46 passed, 2 warnings`. This includes the protected current-identity route and fail-closed behavior when OIDC is not configured.
- GitHub Actions run [44739135487](https://github.com/helloinnovators1/odeistudio/actions/runs/44739135487) passed on commit `04af4b0951c8c999f3d570ac514aa7d3f7e56cdc`: Ruff `All checks passed!`; pytest `48 passed, 2 warnings`. This includes POSIX descriptor-based file reads, symlink-directory rejection and Windows reparse-point detection.
- The Windows/Linux × Python 3.10/3.12 matrix [44740133426](https://github.com/helloinnovators1/odeistudio/actions/runs/44740133426) passed all four jobs. Each OS/Python combination reported Ruff `All checks passed!` and pytest `48 passed, 2 warnings` before native Windows file opens were added.
- The native Windows handle-relative file-open revision passed matrix [44746632712](https://github.com/helloinnovators1/odeistudio/actions/runs/44746632712): Ubuntu/Python 3.10 and 3.12 each `48 passed, 1 skipped, 2 warnings`; Windows/Python 3.10 and 3.12 each `49 passed, 2 warnings`. Ruff passed in all four jobs.
- The Windows handle-relative enumeration revision passed matrix [44747206240](https://github.com/helloinnovators1/odeistudio/actions/runs/44747206240): Ubuntu/Python 3.10 and 3.12 each `48 passed, 3 skipped, 2 warnings`; Windows/Python 3.10 and 3.12 each `51 passed, 2 warnings`. Ruff passed in all four jobs. Windows-only tests verify handle-bound enumeration after a directory path swap and exclusion of junctions; three Windows-only tests are skipped on Ubuntu.
- The POSIX descriptor-relative enumeration implementation passed matrix [44748202103](https://github.com/helloinnovators1/odeistudio/actions/runs/44748202103) on commit `3220f97381042d7333b2c3bd8ba670f981114054`: Ubuntu/Python 3.10 and 3.12 each `49 passed, 3 skipped, 2 warnings`; Windows/Python 3.10 and 3.12 each `51 passed, 1 skipped, 2 warnings`. Ruff passed in all four jobs. POSIX uses `os.fwalk`, descriptor-relative metadata/open operations, `O_NOFOLLOW`, `O_NONBLOCK` and descriptor-relative `.gitignore` reads. Windows skips the POSIX-only FIFO test; Ubuntu skips three Windows-only tests.
- GitHub Actions run [44751428333](https://github.com/helloinnovators1/odeistudio/actions/runs/44751428333) passed on commit `118b2cca07c7c49211649cd736cb1aa5d3fe9006`: Ubuntu/Python 3.10 and 3.12 each `61 passed, 4 skipped, 2 warnings`; Windows/Python 3.10 and 3.12 each `63 passed, 2 skipped, 2 warnings`. Ruff passed in all four jobs. This verifies removal of legacy PNA headers and use of standard CORS alongside Chrome's browser-side LNA permission model. A later no-store response-header hardening commit is undergoing its own CI run.
- The companion no-store hardening revision passed matrix [44751875452](https://github.com/helloinnovators1/odeistudio/actions/runs/44751875452) on commit `c5ea5b26cb32fc629a401f6409408bd234081b68`: Ubuntu/Python 3.10 and 3.12 each `61 passed, 4 skipped, 2 warnings`; Windows/Python 3.10 and 3.12 each `63 passed, 2 skipped, 2 warnings`. Ruff passed in all four jobs. Pairing, workspace and preflight responses now set `Cache-Control: no-store`, `Pragma: no-cache`, `X-Content-Type-Options: nosniff` and `Referrer-Policy: no-referrer`.
- The retained workspace-handle registry passed matrix [44749075407](https://github.com/helloinnovators1/odeistudio/actions/runs/44749075407) on commit `45bf008c23169102ede1cf1d597da58c5683b15d`: Ubuntu/Python 3.10 and 3.12 each `51 passed, 4 skipped, 2 warnings`; Windows/Python 3.10 and 3.12 each `53 passed, 2 skipped, 2 warnings`. Ruff passed in all four jobs. The registry retains a selected root's OS handle/descriptor, performs list/read relative to it, serializes operations and revokes/closes it. Regression tests rename the selected directory, create a replacement at the old path and verify the retained handle still addresses the original directory.
- GitHub Actions verified 30 tests passed on commit `cde52ea2e9b719fdd13727358bdd6070c6a92a89` (Python 3.12, Ubuntu). The run completed successfully. One Starlette TestClient deprecation warning remains because the dev environment uses `httpx` rather than Starlette's newly recommended `httpx2`.
- Added a fail-closed RFC 9068-style JWT access-token verifier: HTTPS issuer/JWKS, explicit at+jwt type, RS256, required exp/sub/iat/jti/client_id, issuer/audience checks, bounded 5-minute JWKS cache, verified scope parsing, explicit `AUTH_ALLOWED_CLIENT_IDS` client allowlist and server-side active-membership lookup. Added a minimal protected `/api/v1/auth/me` route and subsequent project-scoped NEXUS task routes; no production ODID issuer is configured.
- Added server-side OpenAI client configuration using SecretStr and environment variables; model name is configurable and no API key is committed.
- Added global technical research decisions with official OpenAI, GitHub, FastAPI, MongoDB and pathspec primary sources.

- Added the first ODEI Studio web workspace surface in `apps/web`: explicit user-gesture loopback connection, Chrome Local Network Access permission handling, one-time companion pairing, in-memory-only bearer token, multi-workspace navigation and read-only file preview. The selected workspace list returns safe folder-basename labels, never absolute paths. Web unit tests and a Node 20 CI build/test job are included.

- API CI run [44762159867](https://github.com/helloinnovators1/odeistudio/actions/runs/44762159867) passed on commit `fe1b5673a6ff6833514ac4751cd4932347813c99`: Ubuntu/Python 3.10 and 3.12 each `69 passed, 4 skipped, 2 warnings`; Windows/Python 3.10 and 3.12 each `71 passed, 2 skipped, 2 warnings`. Ruff passed in all four jobs. The web job passed all 4 Vitest tests and the Vite production build.
- Security workflow run [44762159926](https://github.com/helloinnovators1/odeistudio/actions/runs/44762159926) passed on the same commit: Gitleaks secret scanning, Python `pip-audit`, web `npm audit`, and CodeQL analysis for Python plus JavaScript/TypeScript all completed successfully. The configured web audit threshold is high; this is not a blanket vulnerability-free certification.

## Not yet verified
- OIDC token verification is wired to `/api/v1/auth/me`, and a server-side organization-membership lookup helper exists. No trusted ODID issuer/audience/JWKS endpoint is configured, no membership CRUD/onboarding service exists, and no task or workspace routes are exposed. End-to-end identity-provider integration and project-level authorization remain outstanding.
- A first React/TypeScript/Vite browser workspace is implemented under `apps/web`, with Chrome loopback permission handling, pairing, multi-workspace explorer, read-only file preview and disconnect. The full Monaco-based IDE/editor, multi-card/multi-tab persistence and upstream Next.js Agents/Editor experience are not yet integrated.
- No live Atlas connection, secret vault, sandbox runtime, GitHub App, Studio MAC UI or MAD UI has been implemented here.
- The task store is now called through authenticated project-scoped routes that enforce organization membership, project access and task-owner/project-owner permissions. The planner is still a bounded planning workflow, not a full autonomous coding agent loop.
- The cloud API still has no authenticated workspace routes or authenticated execution-agent routes. The planning-only route does not expose workspace data or execute tools. The separate local companion is connected to the first browser workspace UI and exposes read-only loopback routes only. It opens explicitly selected roots into the in-memory `WorkspaceHandleRegistry`, binds to `127.0.0.1`, enforces exact configured Origin and Host values, issues one-time pairing codes and short-lived hashed read-only tokens, and supports revocation. The companion now rejects non-HTTPS public web origins while permitting loopback HTTP development origins. It still lacks ODID/user/tenant binding, companion-specific audit hooks, signed installer and validation on Windows 10 build 18362. Keep it loopback-only; never expose it to the LAN.
- No Windows desktop folders have been scanned. The user's Chrome extension does not grant unrestricted filesystem access; the upstream path-bridge is a design/code reference and has not been ported or installed on the user's machine.
- The upstream `STUDIO_API_KEY_GATE.md` contained hard-coded local development API/gateway credentials. The target mirror redacts those values. Rotate them in the source environment if they are still active; do not reuse historical local keys.
- Provider integrations are documented/researched, not connected or end-to-end tested.
- No live MongoDB/Atlas connection has been attempted because no valid credential is configured in this repository. The task-event transaction code has unit-test coverage but still needs integration tests against a replica-set deployment.

## Next implementation sequence
0. Keep the clean Ruff gate green and reconcile upstream TypeScript/Next.js/path-bridge assets with the Python backend before duplicating services.
1. Integrate the companion pairing flow into the ODEI Studio frontend; bind pairing sessions/workspace IDs to authenticated ODID users and tenant memberships, add audit and explicit consent/revocation UI.
2. Package/sign the Windows companion installer, validate it on Windows 10 build 18362, and harden/verify the initial picker-to-handle selection boundary. Keep the scanner read-only.
3. Add authenticated read-only workspace APIs with user-approved local folder ingestion.
4. Add patch application with concurrency checks, diffs and approval records.
5. Add isolated command execution with approval, resource limits and cancellation.
6. Integrate the upstream React/TypeScript/Monaco Agents and Editor experience after service boundaries are settled.
7. Implement Studio MAC/MAD APIs and surfaces with live data and role-gated operations.
8. Integrate ODEI AI gateway, GitHub App and hosting/DNS adapters using verified capability contracts.


## Security automation added in the current continuation
- Added `.github/workflows/security.yml` on the Windows-safe-scanner feature branch. It schedules Gitleaks secret scanning, strict Python `pip-audit`, web `npm audit` and GitHub CodeQL for Python plus JavaScript/TypeScript on pushes, pull requests, weekly schedule and manual dispatch. The first audit exposed a local-package lookup mistake and vulnerable Vite/Vitest versions; both were corrected. Secret scanning, Python dependency audit and web dependency audit all passed on commit `fe1b5673a6ff6833514ac4751cd4932347813c99`; CodeQL Python plus JavaScript/TypeScript analysis also completed successfully on that commit.
- Added `.github/dependabot.yml` for weekly GitHub Actions and Python dependency update proposals.
- Initial security automation completed successfully: Gitleaks, pip-audit, npm audit and CodeQL. This is not a certification or a guarantee that the repository has no security issues; review CodeQL alerts and continue triaging scheduled findings.

## Latest continuation audit — 2026-11-20
- Verified API/web CI run [44762159867](https://github.com/helloinnovators1/odeistudio/actions/runs/44762159867): all four Ubuntu/Windows × Python 3.10/3.12 API jobs passed; the web Vitest suite and Vite production build passed.
- Verified security run [44762159926](https://github.com/helloinnovators1/odeistudio/actions/runs/44762159926): Gitleaks, Python dependency audit, npm audit and CodeQL for Python plus JavaScript/TypeScript all completed successfully. The earlier local-package PyPI lookup failure and cancelled CodeQL run are superseded by this successful run.
- Inspected the actual security workflow: Python auditing uses `python -m pip_audit --strict --desc=on .` from `apps/api`. Updated `docs/SECURITY.md` to match the implemented command and successful run.
- Added a companion origin security gate: public origins must use HTTPS; plain HTTP is accepted only for loopback development origins (`localhost`, `127.0.0.1`, `::1`). Also reject URL user-info and malformed ports. Added regression tests for insecure public-origin rejection and loopback HTTP development acceptance. Code commits: `d5100eb961b74ea52f1470a229d3bf62366a0b85` and `243290be6d76b6e38102733343bf5f78984746e7`.
- The new companion-origin tests and the documentation corrections have been committed. Their post-change GitHub Actions runs must complete before this latest change is considered verified.
- The upstream documentation collection remains available under `docs/upstream/`: 47 mirrored source-path documents and 21 curated provenance-labelled snapshots, indexed in `docs/upstream/MIRROR_INDEX.md`.
- Desktop folders have not yet been scanned. The Windows companion must run locally and the user must explicitly select the folders; this chat cannot silently access the desktop filesystem.


## Latest continuation — 2026-11-20

- Re-verified API/web CI run [44766715734](https://github.com/helloinnovators1/odeistudio/actions/runs/44766715734) on commit `20dba9ca8ff2aa274b297c3192e7c271f6692135`: Ubuntu and Windows on Python 3.10 and 3.12 all passed Ruff and pytest; the web Vitest tests and Vite production build passed.
- Re-verified security run [44766726329](https://github.com/helloinnovators1/odeistudio/actions/runs/44766726329) on the same commit: Gitleaks, Python dependency audit, web dependency audit and CodeQL Python/JavaScript/TypeScript all passed.
- Hardened companion browser origin validation: public web origins require HTTPS; HTTP is limited to loopback development origins; malformed and zero ports are rejected. Added regression tests. The latest companion hardening commit passed the full cross-platform matrix and security workflow above.
- Added protected read-only `GET /api/v1/organizations/{organization_id}/membership`. It requires a verified bearer principal, resolves active membership from the server-side `organization_memberships` collection using organization ID + verified issuer + subject, and returns only organization ID and role. Missing storage returns 503, missing/inactive membership returns 403, malformed membership records fail closed. Tenant IDs with surrounding whitespace are rejected.
- Added route tests for successful lookup, cross-tenant denial, missing membership storage and invalid tenant IDs. Updated `docs/API_AND_EVENTS.md` and `docs/IDENTITY_INTEGRATION.md` to document the implemented contract and its limits.
- The membership implementation's first full matrix run [44775088645](https://github.com/helloinnovators1/odeistudio/actions/runs/44775088645) has passed Ubuntu/Python 3.10 and 3.12, Windows/Python 3.12, and web tests/build; Windows/Python 3.10 was still running at the time of this update.
- Latest branch head at this documentation update is `3d2cbd432e2aa0ec98d935a148f12f4a0267aeb2`. Its API CI run [44775152146](https://github.com/helloinnovators1/odeistudio/actions/runs/44775152146) is pending, and security run [44775143799](https://github.com/helloinnovators1/odeistudio/actions/runs/44775143799) is in progress. Do not mark the membership endpoint fully verified until these latest-head runs complete.
- The ecosystem documentation collection remains available under `docs/`: the canonical index links the product/engineering specifications and the full upstream source collection (47 path-preserving mirrors plus 21 curated provenance-labelled snapshots). These source snapshots are reference material, not proof of target implementation.
- PR [#1](https://github.com/helloinnovators1/odeistudio/pull/1) remains draft and unmerged. The local companion still requires installation and explicit folder selection on the user's Windows device; no Desktop scan or Windows 10 build 18362 validation has been performed from this hosted environment.


## Latest continuation — 2026-11-20 (audit foundation)

- Confirmed API CI run [44775517410](https://github.com/helloinnovators1/odeistudio/actions/runs/44775517410) completed successfully: Ubuntu and Windows on Python 3.10 and 3.12 all passed; web unit tests and production build passed.
- Confirmed security workflow [44775517435](https://github.com/helloinnovators1/odeistudio/actions/runs/44775517435) completed successfully: Python dependency audit, web dependency audit, Gitleaks and CodeQL Python/TypeScript all passed.
- Added `MongoAuditEventStore` as an initial insert-only service primitive with tenant/actor/action/target validation, HTTPS issuer requirement, bounded metadata, sensitive-key redaction, common credential redaction, schema versioning and request/trace correlation.
- Added unit tests for successful append, validation failures, metadata limits/redaction and index initialization. The new audit-store tests are awaiting CI on the new branch head; do not count them as passed until the workflow completes.
- Historical note (superseded by the latest audit sections below): at this intermediate milestone the audit writer had not yet been wired into membership or task decisions. Current coverage includes organization-membership outcomes, NEXUS task create/approve/cancel transactions, task/task-event reads and selected denials. Companion pairing/revocation, authentication outcomes, tool execution, DB-level update/delete denial, retention and audit read/export controls remain outstanding.
- The full ecosystem documentation remains indexed under `docs/INDEX.md`, including 47 path-preserving upstream mirrors and 21 provenance-labelled snapshots under `docs/upstream/`.

## Latest roadmap and audit verification — 2026-11-20

- Reconciled `docs/ROADMAP.md` with repository evidence and the dependency-ordered phase plan. Checked items refer to existing artifacts and successful CI, not production readiness.
- API/web CI [44776939214](https://github.com/helloinnovators1/odeistudio/actions/runs/44776939214) passed all five jobs on `b44d732c884475d469527b001d88216feaa0ae05`: Ubuntu and Windows on Python 3.10/3.12 plus web tests and production build.
- Security CI [44776939169](https://github.com/helloinnovators1/odeistudio/actions/runs/44776939169) passed all four jobs on the same commit: Gitleaks, pip-audit, npm audit and CodeQL Python/TypeScript.
- Audit-store regression was corrected by extending the shared secret redactor to include `credential=`; the regression fixture checks that exact case. Audit-store tests passed in the completed API matrix.
- The audit writer remains a primitive, not a complete audit trail: no authorization/session/task hooks, audit query/export API, DB-level immutable role, retention, or replica-set integration test has been completed.
- Remaining high-priority gates: credential rotation verification, production ODID contract and membership provisioning, project authorization, policy-controlled tool registry, safe patch/command/test execution, full Monaco workspace, MAC/MAD, signed Windows installer and Windows 10 build 18362 validation.
- No local Desktop folders have been scanned. The user must launch the local companion and explicitly choose the folders.


## Latest continuation — organization membership audit integration (2026-11-20)

- Added API-lifecycle initialization for the Mongo audit event store and its indexes whenever MongoDB is configured. Initialization occurs inside the lifecycle cleanup guard so failures close initialized clients.
- Added fail-closed audit appends for organization-membership success, missing-membership denial and malformed membership records. Audit absence or append failure returns 503 instead of returning an unaudited authorization decision.
- Added tests for all three decision outcomes and audit-store missing/failure cases. These passed in API/web CI [44778664819](https://github.com/helloinnovators1/odeistudio/actions/runs/44778664819) on commit `6405e81acbb0c0cec82a7a875ab0ccbf004b544a`.
- Updated API, security and NEXUS documentation to state the exact scope and limitations. This does not complete audit integration for authentication, companion pairing/revocation, task/tool actions or MAC/MAD. MongoDB role-level immutability, replica-set integration tests, retention and audit query/export remain unimplemented.

- Security CI [44778654256](https://github.com/helloinnovators1/odeistudio/actions/runs/44778654256) passed Gitleaks, Python dependency audit, web dependency audit and CodeQL Python/TypeScript on the same code commit.


## Latest autonomous implementation increment — authenticated NEXUS planning route

- Added `POST /api/v1/organizations/{organization_id}/nexus/plan` to connect the existing planner to a protected API boundary. It checks verified identity and active server-side organization membership, requires strict explicit cloud-model consent, validates bounded task/context inputs, invokes the synchronous OpenAI client in a worker thread, and records plan success/failure in the audit store without retaining task/context/plan content in audit metadata.
- The route returns only plan ID, organization ID, model and plan text. It performs no local workspace reads, file writes, command execution or durable task persistence.
- Verified on commit `97200eba263161595d4bef5193df409acf768dc7`: API Ruff/pytest passed on Ubuntu and Windows with Python 3.10 and 3.12; web tests/build passed; CodeQL, Gitleaks, Python dependency audit and web dependency audit passed. API/web run [44782893597](https://github.com/helloinnovators1/odeistudio/actions/runs/44782893597); security run [44782893818](https://github.com/helloinnovators1/odeistudio/actions/runs/44782893818). This verifies CI for this planning increment only, not production readiness or the full coding-agent workflow.


## Latest project authorization and planned-task persistence increment

- Added a project access primitive that grants access only to the exact project owner identity or a server-stored active project membership, always scoped by organization and active project status. Absent and unauthorized projects return the same 404 response.
- Added atomic planned-task persistence. The task and ordered lifecycle events (created, context gathering, planning, approval requested) are committed in one MongoDB transaction; an event failure rolls back the task write.
- Added focused service tests for project authorization and planned-task lifecycle/rollback. The initial project-scoped task HTTP API now supports create, read, event pagination, approval and cancellation; project/membership provisioning, user approval UI, patching and isolated execution remain unimplemented.


## 2026-11-20 — project-authorized NEXUS task API increment

Implemented a first HTTP integration over the existing project authorization and task persistence services:
- Startup initializes MongoDB task/event indexes alongside the audit store.
- Project-scoped task creation verifies active organization membership and project owner/member access before cloud planning.
- Task creation requires explicit cloud-model consent and persists an approval-ready task plus ordered lifecycle events.
- Task retrieval is tenant/project scoped and restricted to the task owner or project owner.
- Approval is a distinct `approved` state with optimistic version checks; it does not trigger execution.
- Cancellation is exposed with optimistic version checks.
- Create/approve/cancel actions append audit events.
- Focused API route tests cover consent, project access denial, durable approval-ready creation, approval and stale-version conflict.

Still not implemented: project creation or membership administration APIs; transactional outbox/event streaming; code patch tools; file writes; isolated command execution; test runner; autonomous repair; CLI; Monaco IDE; cloud or parallel agents. The companion remains read-only. No local user folders have been scanned.


## Latest holistic repository scan and atomic audit remediation (2026-11-20)

- Scanned the live branch tree and PR comparison against `main`: 165 tree entries, 57 changed files, 121 commits at scan head `f15df4d4f2edcbb49b24d4283d1a3456f1fc11ed`. Inspected API lifecycle, identity verification, companion pairing/session boundary, filesystem handle registry, Windows/POSIX scanner, NEXUS runtime/tool registry, project authorization, task store, web client, tests and CI configuration.
- Confirmed current branch CI checks on the scan head included passing API matrix (Ubuntu/Windows, Python 3.10/3.12), web tests/build, Gitleaks, pip-audit, npm audit and CodeQL.
- Found that NEXUS task create/approve/cancel mutations committed task state and task lifecycle events before a separate audit append. An audit-store failure could leave a committed mutation without its corresponding audit event.
- Corrected this by passing the audit store into `MongoTaskStore`, allowing `MongoAuditEventStore.append` to participate in an existing Mongo session, and writing task state, lifecycle events and audit events in the same transaction. The NEXUS routes now pass the audit event into the transaction rather than appending after it. Audit failures abort the task transaction.
- Added rollback/commit tests for planned task creation and state transitions when audit insertion succeeds or fails. Updated NEXUS route fakes to match the transactional persistence contract. Latest-head CI is the verification gate.
- Remaining audit limitations: companion pairing/revocation, authentication outcomes and tool execution are not instrumented; task-route audit coverage still needs a full route-by-route review. Production DB roles must deny audit update/delete; live replica-set integration, retention, export/query and monitoring remain open.
- The Windows companion remains a local read-only prototype. No Desktop folder scan, signed installer, or Windows 10 build 18362 device validation has occurred in this hosted session. The full upstream docs remain indexed under `docs/INDEX.md` and `docs/upstream/`.

- Extended task audit hooks to successful task reads and task-event reads, task-not-found/owner denials, and project-owner approval denials. Added route tests for those outcomes. These latest changes await CI and are not yet marked verified.


## Current correction to earlier status notes

Earlier entries in this file describe intermediate milestones and may say task HTTP routes were not exposed or task audit hooks did not exist. Those statements are historical, not current: the initial project-scoped task API now exists; task create/approve/cancel audit writes share the task transaction; task/task-event reads and selected denials are audited. Production ODID integration, full audit coverage, membership administration, patching, isolated execution and the full Monaco workspace remain open.


## NEXUS task access audit verification and real MongoDB integration gate

- Task/task-event read success, task-not-found/owner denial and project-owner approval-denial audit hooks passed API/web CI [44794668471](https://github.com/helloinnovators1/odeistudio/actions/runs/44794668471) on commit `a907131fe2b03d66b9ff8d0f3ee821e6fda8e595`: Ubuntu Python 3.10/3.12 each 125 passed, 4 skipped; Windows Python 3.10/3.12 each 127 passed, 2 skipped. Web tests/build passed.
- Security CI [44794668478](https://github.com/helloinnovators1/odeistudio/actions/runs/44794668478) passed Gitleaks, pip-audit, npm audit and CodeQL Python/TypeScript.
- Added a real MongoDB 7.0 replica-set CI job and integration test covering atomic task creation, audit-failure rollback of task/lifecycle events, and successful approval commit. The integration job passed in [44794850821](https://github.com/helloinnovators1/odeistudio/actions/runs/44794850821), with `1 passed in 0.24s`. The complete API CI run passed all six jobs: Ubuntu Python 3.10/3.12 each 125 passed, 5 skipped; Windows Python 3.10/3.12 each 127 passed, 3 skipped; web tests/build and the MongoDB integration job passed.
- Updated API CI pull-request path filters to include `apps/web/**` so frontend changes run the web tests and build.

- The security workflow attached to the integration-test commit was cancelled after a later push. Do not count that run as a security pass; verify the next latest-head security run.

- Full API CI [44794850821](https://github.com/helloinnovators1/odeistudio/actions/runs/44794850821) passed all six jobs on code commit `8fe8fd1f6f924919cb922e96a5c255017abb5976`: four OS/Python matrix jobs, web tests/build and a real MongoDB 7.0 replica-set transaction test (`1 passed in 0.24s`).


## Transaction-aware readiness hardening (2026-11-20)

- Updated `/api/v1/health/ready` to run both a bounded MongoDB ping and a `hello` topology check. Readiness succeeds only for replica-set (`setName`) or sharded/mongos (`msg=isdbgrid`) topology; a standalone MongoDB server returns 503 with `transactions: unsupported` because NEXUS task/audit persistence requires multi-document transactions.
- Added tests for replica-set readiness, mongos readiness, standalone rejection and MongoDB unavailability. API CI [44795590882](https://github.com/helloinnovators1/odeistudio/actions/runs/44795590882) passed all six jobs on commit `18b6f31c3c31695d092a0ef5e6a7936f5337f0c1`: Ubuntu Python 3.10/3.12, Windows Python 3.10/3.12, web tests/build and MongoDB replica-set integration. The latest documentation-only head is undergoing its own security scan.

- Task transitions now emit semantic `task.approved`, `task.cancelled`, `task.completed`, `task.failed` and `task.expired` event types; intermediate transitions remain `task.status_changed`. Parameterized approval/cancellation/expiry event tests passed in API CI [44796392625](https://github.com/helloinnovators1/odeistudio/actions/runs/44796392625): all six jobs passed; Ubuntu Python 3.10/3.12 each 132 passed, 5 skipped; Windows Python 3.10/3.12 each 134 passed, 3 skipped; web tests/build and MongoDB integration passed. Security CI [44796427460](https://github.com/helloinnovators1/odeistudio/actions/runs/44796427460) passed Gitleaks, pip-audit, npm audit and CodeQL.


## Project lifecycle and membership API (2026-11-20)

- Added `apps/api/odei_api/services/projects.py` and registered its router in the FastAPI application.
- Implemented tenant-scoped project create/list routes. Any active organization member may create a project; the creator is the project owner. Listing returns active projects where the caller is owner or has active membership, bounded to 100.
- Implemented owner-managed membership add/remove routes. A target identity must already have active membership in the same organization. The owner is implicit; membership removals are soft deactivations.
- API startup creates unique indexes for (organization_id, project_id) and (organization_id, project_id, issuer, subject), plus listing indexes.
- Project creation and membership changes persist their audit record inside the same MongoDB transaction as the write. Organization/project-owner authorization denials are audited; audit failures fail closed.
- Added route tests covering create/list/add/remove and rejecting a target without active organization membership. Current-head CI is pending; do not count this increment as verified until all API matrix, web, MongoDB integration and security jobs pass.
- Not implemented by this increment: org member provisioning/invitations, project ownership transfer, custom project roles, patch application, isolated command execution, Monaco IDE, cloud/background agents or desktop folder scanning.


## Project lifecycle and IDE workspace continuation (2026-11-20)

- Project API increment: create/list projects and owner-managed add/remove memberships. Full API CI passed on commit `88aa6f9ab2bb487c5d9b424069c5ff3300dd60f7`: Ubuntu/Windows × Python 3.10/3.12, web, and MongoDB replica-set integration all passed. Security CI on the same commit passed Gitleaks, pip-audit, npm audit and CodeQL.
- The real MongoDB integration suite now covers both task/audit atomicity and project/membership audit transaction rollback. The project rollback test was added after the earlier transaction-test failure was diagnosed and corrected.
- Replaced the previous minimal file-preview screen with the first IDE workspace shell: Monaco read-only editor, explorer, multiple tabs, bottom Problems/Output/Terminal surfaces, and NEXUS panel shell.
- Implemented Command+I (macOS) / Ctrl+I (Windows/Linux) to toggle NEXUS chat, with a Left/Right setting stored under `odei.nexus.chatPanelSide`; default is Right. Preference/shortcut/language helpers have Vitest tests.
- The web NEXUS panel remains a disabled UI shell: the browser does not yet acquire ODID tokens or call the newly implemented authenticated chat API. No streaming or agent tool execution is connected. The terminal is not a shell. Monaco and the companion remain read-only.
- API/web CI [44803547712](https://github.com/helloinnovators1/odeistudio/actions/runs/44803547712) passed all six jobs on UI code commit `d6aa775abd516ea4aa308b43b224fac995c30b30`: four Ubuntu/Windows × Python 3.10/3.12 jobs, web tests/build and real MongoDB replica-set integration. The web job reported 9 Vitest tests passed and a successful Vite production build. The latest security scan on the subsequent docs head has Gitleaks, pip-audit and npm audit passed; CodeQL is still running.
- Added `docs/IDE_WORKSPACE.md` and indexed it in `docs/INDEX.md`. Full Next.js/Code-OSS desktop parity, recursive explorer, authenticated NEXUS chat, safe patches, isolated terminal, LSP, Git/SCM, preview, Agents Window, CLI, cloud/background agents and Windows 10 build 18362 validation remain open.

- Completed project membership management with an owner-only, bounded GET members endpoint; route test verifies membership listing and audit outcome. Latest change awaits current-head CI.

- The completed project membership list route is now included in API CI [44804291266](https://github.com/helloinnovators1/odeistudio/actions/runs/44804291266) on commit `5f0d390ae13a7df76fd6dc0de88ae32abf32f21b`: all six jobs passed (Ubuntu/Windows × Python 3.10/3.12, web tests/build, MongoDB 7.0 replica-set integration). The run includes the owner-only membership-list test and real transaction rollback coverage. Security scan [44804305322](https://github.com/helloinnovators1/odeistudio/actions/runs/44804305322) subsequently completed successfully across all four jobs.

## Authenticated NEXUS chat API increment (2026-11-20)

- Added `POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/chat`, guarded by verified bearer identity, active organization membership and active project authorization.
- Explicit strict cloud-model consent is required. Requests are bounded to 20 messages, 5 file excerpts, 8,000 chars per message/file and 40,000 combined chars. Common secret patterns are redacted before provider submission.
- Chat service calls Responses API with `store=false`, no tools and read-only instructions. Audit records contain counts/model metadata, never prompt, workspace content or response text.
- Added unit and route tests for consent, authorization, auditing, redaction, request limits and read-only provider configuration. API CI [44828501275](https://github.com/helloinnovators1/odeistudio/actions/runs/44828501275) passed all six jobs on code-equivalent commit `acc5a917d8e7d6749416e33741d49dd6c6940515`: Ubuntu/Windows × Python 3.10/3.12, web tests/build and MongoDB replica-set integration. Ubuntu jobs each reported 146 passed, 6 skipped; Windows jobs each reported 148 passed, 4 skipped; MongoDB integration reported 2 passed. Security CI [44828501029](https://github.com/helloinnovators1/odeistudio/actions/runs/44828501029) passed CodeQL, Gitleaks, Python dependency audit and web dependency audit.
- Browser ODID access-token acquisition, NEXUS composer integration, server-side conversation persistence, streaming/cancellation and actual companion-to-project binding remain unimplemented. The ODID issuer/client contract remains a production blocker.


## Follow-up verification — 2026-11-21

- Re-inspected the live feature branch at `d2930ddec96cafb2723228a6179d07b78e32da0e` and confirmed that the organization-scoped project-list endpoint already exists in `apps/api/odei_api/services/projects.py`. It requires an authenticated active organization member and returns only projects owned by or actively shared with that identity. The remaining project-selection work is browser integration and organization discovery, not creation of a missing project-list API.
- Re-confirmed that `apps/web/src/nexus-chat.ts` is a bounded, HTTPS-only (except loopback development), bearer-authenticated transport with explicit cloud-model consent and strict read-only response validation. `apps/web/src/App.tsx` still renders a disabled composer and does not invoke that transport.
- Re-confirmed that the API's RS256/JWKS verifier fails closed until issuer, audience, JWKS URL and allowed browser client IDs are configured. No approved browser OIDC/PKCE client, callback flow, token lifecycle, or ODID issuer/client configuration is present in the web app. Do not enable the composer by accepting manually pasted bearer tokens or inventing identity-provider values.
- Re-checked every GitHub check run attached to the exact branch head above: all returned checks are completed with `success`, including Windows and Ubuntu Python 3.10/3.12 tests, web build/tests, MongoDB integration, Python and TypeScript CodeQL, both dependency audits, and secret scanning. This verifies CI for the existing commit only; no new source changes or local tests were performed in this follow-up.


## Interactive authenticated NEXUS chat panel — 2026-11-21

- Merged the provider-neutral ODID PKCE client into `main` (PR #11, merge commit `7cf6535b0ab3fcbb7b9edc3e88f6a873c56d9885`). All 21 reported checks on the exact PR head completed successfully before merge.
- Implemented `apps/web/src/NexusChatPanel.tsx` and connected it to the IDE shell. The panel now starts ODID PKCE sign-in, handles the configured callback path, removes authorization query parameters from browser history and keeps the access token in React memory only.
- Added server-authorized project listing and selection using the existing `projects.ts` transport. Organization discovery is not implemented; the user must enter the organization ID, and the API validates active membership before returning projects.
- Replaced the disabled composer with a synchronous read-only conversation UI: bounded messages, Enter-to-send, Shift+Enter newline, explicit unchecked per-request cloud consent, optional explicitly selected active-file excerpt, abort/cancel, session-only in-memory transcript, token-expiry clearing and sign-out.
- Added `apps/web/.env.example` for public ODID/API runtime values. No values are populated or invented.
- Replaced the API's empty hard-coded CORS list with strict `CORS_ALLOWED_ORIGINS` parsing. Explicit HTTPS origins are required; HTTP is accepted only for loopback. Wildcards, credentials, paths, query strings and fragments are rejected. Added API tests for accepted and rejected origins.
- This increment is committed to feature branch `feat/nexus-authenticated-chat-panel`; GitHub Actions must pass on the exact latest head before merge. No local tests/build or live ODID browser test was run in this hosted session.
- Still not implemented: trusted organization discovery, ODID refresh/revocation and ID-token validation, streaming, durable/encrypted chat history, repository/model tool loop, chat-triggered persistent patch proposals, reviewer approval, safe patch application/rollback, isolated terminal/test execution, agent orchestration and production deployment.
- Production authentication remains blocked until the Identity/API owners configure and verify the actual issuer, discovery, public client ID, exact callback URI, scopes, RFC 8707 resource/audience, access-token profile, API issuer/audience/JWKS/client allowlist, model credentials, MongoDB and exact CORS origins. No bearer tokens or secrets should be pasted into chat or committed.


## Trusted organization discovery for NEXUS chat — 2026-11-21

- Added authenticated `GET /api/v1/organizations` to return at most 100 active organization memberships filtered by verified issuer + subject. It rejects malformed/duplicate membership records and writes audit events for returned organizations.
- Added the `listNexusOrganizations` browser transport with bearer-only, no-credentials/no-cache/redirect-rejecting requests and strict response validation.
- Replaced manual organization ID entry in the NEXUS panel with a selector populated from the server-side membership endpoint. Project listing remains separately scoped and authorized by the API.
- Added API route and browser transport tests. Latest-head CI is required before this increment is considered verified.


## Durable NEXUS conversations — implementation in review (2026-11-21)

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


## NEXUS SSE streaming increment — in review (2026-11-21)

Feature branch: `feat/nexus-streaming-chat`. This increment is not merged or deployed.

- Added authenticated `POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/chat/stream` requiring explicit cloud-model consent and a server-owned conversation ID.
- Streams Responses API text deltas over Server-Sent Events. The API persists the user turn before generation and the assistant turn only after successful stream completion, using optimistic conversation versions.
- Added incremental credential redaction that withholds incomplete secret-like values across provider event boundaries before any text delta is sent to the browser.
- Emits `status`, `delta`, `error` and `done` events; disables response caching and proxy buffering.
- Connected the browser panel to incremental SSE parsing and rendering. The existing Stop control aborts the browser request; provider cancellation is best-effort because the synchronous SDK worker can only stop when its stream iterator yields or closes.
- Provider streaming uses `store=False`, no tools and the existing bounded/redacted context. The panel continues to require explicit per-message cloud consent.
- Added server streaming/redaction, route persistence, and browser SSE transport tests. CI on the exact feature head is required before merge.

Still outstanding: durable transactional audit coupling for every conversation mutation, guaranteed provider-side cancellation, encrypted-at-rest/retention configuration verification, repository tool invocation, task-planning UI, persistent patch proposals, approval/application/rollback, isolated command/test execution, agent orchestration and production staging E2E.



## NEXUS streaming and interactive panel increment — 2026-11-21

Feature branch: `feat/nexus-streaming-chat`. This increment is not merged or deployed until its exact-head CI and review gates pass.

- Added a separate authenticated `POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/chat/stream` endpoint using Server-Sent Events. The existing JSON chat endpoint remains unchanged for compatibility.
- The stream uses the Responses API streaming context with provider-side storage disabled, no tools, no command execution and explicit cloud-model consent. Events include a generation status, incremental text deltas, a terminal completion event, and a safe error event; a keep-alive comment is emitted during idle periods.
- Streamed output is incrementally secret-redacted before any delta is sent to the browser. The redactor retains incomplete credential-like values across provider event boundaries and handles known API tokens, bearer values, JWT-like tokens, private-key blocks, credential assignments and credential-bearing MongoDB URIs. This is defense-in-depth, not a guarantee of detecting every secret format.
- The endpoint reloads the owner-scoped server transcript, appends only the submitted user turn with optimistic versioning, and persists the assistant turn only after provider completion. Completion confirms the conversation ID and persisted state. The browser validates the stream contract and enforces event/output bounds.
- The Studio panel uses the streaming transport, incrementally renders NEXUS deltas, provides a Stop control, preserves saved conversation history, and removes partial assistant output when a stream fails or is cancelled. Cancellation stops delivery and signals the worker; interruption of an in-flight provider network read is best-effort and must not be represented as guaranteed upstream cancellation.
- Added API streaming tests, incremental secret-redaction tests, browser SSE parsing tests, CRLF framing and oversized-event tests. The conversation-store UTF-8 byte-budget aggregation expression was corrected to reference the MongoDB map variable properly and is covered by the replica-set integration test.
- Remaining prerequisites: approved ODID issuer/client/redirect/resource/scope values, real ODID staging verification, production API/Mongo/model configuration, encryption-at-rest/retention/backup controls and deployment. No production credentials are in source and none should be pasted into chat.

This increment does not implement chat-triggered repository tools, patch creation/review/application/rollback, terminal/test execution, agent orchestration, cloud/background agents or MAC/MAD operations. The current chat agent remains read-only.


## NEXUS task planning and human approval panel — in review (2026-11-21)

Feature branch: `feat/nexus-task-planning-ui-main`. This increment is not merged or deployed.

- Added a typed authenticated browser transport for task creation, retrieval, approval and cancellation.
- Connected the NEXUS composer to create a bounded plan from the current task description and, only when the active-file attachment checkbox is selected, a bounded active-file excerpt.
- The existing per-request cloud consent checkbox gates task planning as well as chat.
- Displays the task plan, status, task ID and optimistic version in the panel.
- Only the project owner can approve through the server-side task API. The UI handles the server's owner-only denial response.
- Approval records intent only. No code is changed, no patch is applied, and no terminal command is executed. Task execution remains disabled.
- Added browser transport tests. CI is required before merge.

Still outstanding: repository tool invocation, chat-generated patch proposals, persistent proposal review, safe patch application/rollback, isolated command/test execution, task event live updates, agent orchestration and production staging verification.


## NEXUS attached-excerpt tool inspection — 2026-11-21

Feature branch: `feat/nexus-chat-selected-file-tools`. This is a limited read-only tool increment, not whole-repository agent access.

- Added `SelectedExcerptTools` with three strict function schemas: list attached excerpts, read one attached excerpt, and literal search across attached excerpts.
- Tool scope is constructed from the file excerpts explicitly attached by the user to that message. It has no workspace ID, no arbitrary root, no local companion handle and no path outside the submitted excerpt map. Unknown paths and unregistered tool names fail closed.
- The authenticated `/nexus/chat/inspect` endpoint rechecks organization/project authorization, loads owner-scoped saved history, appends the user turn with optimistic versioning, runs the bounded read-only Responses tool loop, persists the assistant answer and audits the tool-call count without storing source text or prompt content in audit metadata.
- The browser exposes a separate unchecked opt-in for read-only tools, shown only after the user attaches the active file excerpt. The default streamed chat remains unchanged. The UI states that the model can inspect only the attached excerpt.
- Tool names and count are validated by the browser. No tool can edit, create, delete, execute commands, install packages, deploy, access network resources or read unselected files.
- The existing agent runtime now replays a bounded saved conversation context and returns the names of invoked tools.
- Added API tests for safe attached-file listing/reading, secret redaction, rejected paths, owner-scoped persistence and audit metadata; added browser transport contract tests and agent-history tests.

Limitations: this does not expose the whole workspace or the existing OS-handle registry to the API. It is not a replacement for a securely paired project-wide tool bridge. No patch proposals, approval, file application, rollback, terminal/test execution, agent orchestration or cloud/background agents are enabled. The synchronous inspection request cannot guarantee cancellation of a provider operation already running on the server.




## Persistent NEXUS patch review — 2026-11-21

Feature branch: `feat/nexus-persistent-patch-review`. The review API is implemented in this branch but is not merged or production-deployed.

- Added tenant/project-scoped MongoDB patch proposal storage with creator identity, title, per-file operation, base/result SHA-256 hashes, redacted replacement content, redacted unified diff, status, optimistic version and decision metadata.
- Proposal creation revalidates the supplied base snapshot and expected hashes using the existing bounded patch builder. Paths use the existing sensitive-path and Windows-reserved-name checks; new file proposals are limited to workspace-root paths until nested directory creation is supported.
- Active project members can create proposals; only the project owner can approve or reject. Creators can read their own proposals; project owners can review proposals for the project.
- Every create/list/read/decision action is audited without recording source text, replacement content, prompts or diffs. Secrets are redacted before persistent storage.
- Approve/reject use expected-version compare-and-set. Approval records a decision only; API responses explicitly return `application_enabled=false`.

Important boundary: this does not apply any changes to a local workspace. Local application still requires a verified, short-lived, single-use approval capability that the loopback companion can independently validate, plus fresh base-hash checks and an atomic write/rollback implementation. Those safeguards are not implemented, so the Studio remains read-only.


## NEXUS chat-generated patch proposals — in review (2026-11-21)

Feature branch: `feat/nexus-chat-generated-patch-proposals`. Not merged or deployed until exact-head CI passes.

- The attached-excerpt agent has a `propose_attached_file_change` tool. It can prepare a replacement only for a file explicitly attached to the current request. The replacement is captured in memory, secret-redacted, and never written to the workspace.
- The inspection endpoint validates the generated replacement against the attached base snapshot with the existing path, hash and resource-budget validator, then persists an immutable review record in the tenant/project-scoped patch proposal store.
- Proposal creation is audited without recording prompts, source contents or diffs in audit metadata.
- The browser displays saved proposals and unified diffs. Only the project owner can approve or reject; optimistic version checks prevent stale decisions.
- The UI and API continue to state `application_enabled=false`. Approval records a decision only; no local file is changed.

Still outstanding: a short-lived single-use approval capability independently verified by the local companion; secure atomic apply and rollback with fresh handle-relative base-hash checks; application audit and recovery; isolated test/terminal execution; project-wide tool bridge; production ODID/Mongo/model configuration and staging E2E. No local tests were run in this hosted session; exact-head CI is pending.


## NEXUS project-wide execution history — implementation increment (2026-11-22)

- Added a bounded project execution-history endpoint at `GET /api/v1/organizations/{organization_id}/projects/{project_id}/executions`.
- The endpoint revalidates active organization membership and project access. Project owners can inspect all project runs; other active project members see only runs requested by their exact verified issuer + subject identity.
- Added stable descending keyset pagination using the pair `before_created_at` + `before_run_id`, with page sizes capped at 100. The API rejects incomplete cursors and returns only the existing public run projection; worker lease tokens and internal execution arguments are not exposed.
- History reads are audited and fail closed if audit storage is unavailable. The Mongo store uses the existing organization/project/created-at index and does not perform unbounded collection scans.
- Added route tests for requester scoping, audit metadata and incomplete-cursor rejection. Exact-head CI and merge are pending; no production deployment or live tenant acceptance is implied.


## NEXUS project execution history — Studio panel integration (2026-11-22)

- Added a typed browser transport for the project-wide execution-history API, including strict page-size checks, stable cursor parameters, response validation, bearer-only requests and abort support.
- Connected the NEXUS panel to load project execution history after authenticated organization/project selection. The panel shows status, profile, task, creation time, run ID and attempt count, with bounded “load older” pagination.
- History state is cleared on project/session changes; in-flight requests are aborted and generation-checked to prevent stale results from a previous project appearing in the current panel.
- Added browser transport tests for authenticated cursor pagination and rejection of invalid limits/incomplete cursors. Exact-head CI is required before merge.


## NEXUS approved local patch application — single-file vertical slice (2026-11-22)

- Connected the Studio panel's approved-proposal action to the local companion's fresh, session-bound apply challenge, the API's short-lived owner-signed capability, and the companion's independent Ed25519 verification before a single local file operation.
- The Studio requires a project-owner-approved proposal, the same approved version, a paired selected workspace, one-file proposal, and an explicit browser confirmation. Capability and challenge are short-lived and bound to proposal/version/workspace/session.
- Corrected the capability response expiry contract to return Unix seconds, matching the browser transport's strict expiry validation.
- The API now refuses to issue a companion capability for multi-file proposals because the current companion endpoint intentionally accepts exactly one file. No partial multi-file writes are attempted.
- The panel reports the companion's durability confirmation separately and does not claim automatic rollback. Atomic multi-file transactions, durable rollback/recovery, and full apply audit/receipt remain outstanding. Production ODID/signing-key configuration and Windows-device acceptance are still external gates.



## NEXUS capability hardening and MAC/MAD integration status — 2026-11-22

- PR [#52](https://github.com/helloinnovators1/odeistudio/pull/52) carries strict integer validation for companion `proposal_version`, rejecting JSON booleans. The latest reconciled head `e36dd3c015c50ab9212fead9c56e4bd26a52ce79` passed API CI 6/6 [45047437417](https://github.com/helloinnovators1/odeistudio/actions/runs/45047437417) and Security Scanning 4/4 [45047437421](https://github.com/helloinnovators1/odeistudio/actions/runs/45047437421).
- PR [#53](https://github.com/helloinnovators1/odeistudio/pull/53) hardens signed capability digests against parent/descendant path collisions, including case-insensitive aliases. The latest reconciled head `f445b3a117c605805b2f9741dc6d1b4112530082` passed API CI 6/6 [45047448908](https://github.com/helloinnovators1/odeistudio/actions/runs/45047448908) and Security Scanning 4/4 [45047448958](https://github.com/helloinnovators1/odeistudio/actions/runs/45047448958).
- PR [#54](https://github.com/helloinnovators1/odeistudio/pull/54) is closed as a duplicate. Its strict-version change was consolidated into PR #52; no functionality is lost and #54 is not counted as a merged feature.
- PRs #50 and #51 are closed as superseded by [PR #55](https://github.com/helloinnovators1/odeistudio/pull/55), the consolidated MAC environment-governance and MAD transactional-audit integration.
- PR #55 latest reconciled head `be5c57b6c4a981ddaabe3e4d188b7fc91afa5582` passed API CI 6/6 [45047969904](https://github.com/helloinnovators1/odeistudio/actions/runs/45047969904) and Security Scanning 4/4 [45047969879](https://github.com/helloinnovators1/odeistudio/actions/runs/45047969879).
- PRs #52, #53 and #55 remain open and unmerged pending independent review. Their passing CI/security runs do not imply production deployment.

The NEXUS local companion remains intentionally single-file per apply request. Durable multi-file transactions, journal recovery, rollback and cross-platform acceptance remain outstanding.

## NEXUS local patch snapshot consistency — in review (2026-11-22)

- PR [#56](https://github.com/helloinnovators1/odeistudio/pull/56) hardens the existing single-file apply path on both POSIX and Windows. It compares device, inode, mode, size, modification time and change time before and after reading, and rejects a snapshot if metadata or byte count changed.
- Added deterministic regression tests for concurrent same-length overwrites. The Windows test explicitly advances mtime to avoid filesystem timestamp-resolution flakiness.
- Exact reconciled-head API CI [45047325117](https://github.com/helloinnovators1/odeistudio/actions/runs/45047325117) passed 6/6 jobs, including Windows Python 3.10/3.12, Ubuntu Python 3.10/3.12, web tests/build and MongoDB integration.
- Exact reconciled-head Security Scanning [45047325153](https://github.com/helloinnovators1/odeistudio/actions/runs/45047325153) passed 4/4 jobs, including CodeQL, dependency audits and secret scanning.
- An earlier Windows test run failed because the simulated same-size write did not deterministically change the observed timestamp. The regression was corrected and the exact reconciled-head matrix passed.
- This is snapshot consistency hardening only. It does not enable multi-file writes, transaction journaling, crash recovery or rollback. PR #56 remains open and unmerged pending independent review.


## Live implementation and release evidence refresh — 2026-12-21

This section is the current evidence delta. Earlier dated sections remain historical. A 2026-12-21 row-level recount of the 30-module canonical catalog yields 4 built foundations, 24 partial and 2 planned. This corrects the stale executive count (4/23/3), which did not match the inventory rows.

### Repository intelligence and indexer

- PR [#349](https://github.com/helloinnovators1/odeistudio/pull/349) was closed as superseded; no code was merged from it.
- PR [#354](https://github.com/helloinnovators1/odeistudio/pull/354), head `e0019abb1b19b03afa757f4032287ca6dd6aaedf`, consolidates the TypeScript compiler indexer and bounded descriptor-based source reads, no-follow where available, identity/mutation checks and hard-link regression coverage on the current dependency-remediation base. Exact-head API CI [50841680867](https://github.com/helloinnovators1/odeistudio/actions/runs/50841680867) passed 8/8 jobs and Security Scanning [50841680818](https://github.com/helloinnovators1/odeistudio/actions/runs/50841680818) passed 5/5 jobs (13/13 combined). PR #354 remains draft/open/unmerged pending independent review; this is not full issue #86 acceptance.
- Issue [#86](https://github.com/helloinnovators1/odeistudio/issues/86) remains open for persistent incremental indexing, multilingual symbols/references/dependency graph, deletion propagation, tenant isolation, configured semantic retrieval/evaluation and authenticated provenance acceptance.

### NEXUS and Companion

- PR [#296](https://github.com/helloinnovators1/odeistudio/pull/296) contains substantial durable continuation, worker fencing, encrypted checkpoint and authenticated Stop/Resume implementation on an unmerged branch. Live write-tool approval and atomic one-use consumption, independent result verification, heartbeat/sweeper, process-kill/restart and multi-worker fault acceptance remain open. Keep write-capable tools disabled; see [issue #88](https://github.com/helloinnovators1/odeistudio/issues/88).
- Companion multi-file transactions and complete crash recovery remain partial; scoped lease and journal recovery PRs do not close [issue #87](https://github.com/helloinnovators1/odeistudio/issues/87).

### Production infrastructure — fresh read-only inspection

- MongoDB Atlas project `ODEI-Studio-Production`, cluster `ODEICluster`: FREE/IDLE, AWS `AF_SOUTH_1`, MongoDB 8.0.40-patch-1d3ae863dea. Database `odei_studio` has 41 collections, 139 indexes, zero documents and zero dataSize. The access list includes `0.0.0.0/0`; five database users each have `readWrite` on `odei_studio`; Atlas reported zero open alerts. No data, user, cluster or network settings were modified. Production remains NO-GO pending canonical data-source confirmation, network restriction, least privilege, backup/restore and migration validation; see [issue #265](https://github.com/helloinnovators1/odeistudio/issues/265).
- Existing Vercel frontend/API projects remain linked to this repository. Project-details reads return HTTP 403 through the connected Vercel integration; Hobby daily deployment and container image capacity constraints remain unresolved. No deployment, duplicate project or environment change was attempted; see [issue #84](https://github.com/helloinnovators1/odeistudio/issues/84).

### Release and governance boundary

No feature PR above is merged by virtue of these results. Do not enable NEXUS write tools, change production MongoDB network/users/data, deploy around Vercel quotas, bypass required reviews/checks or claim production readiness. Exact-head CI, independent review, merge, staging and production acceptance are separate gates.


### Latest evidence correction — 2026-12-21

This subsection supersedes stale counts and pending-check observations in earlier dated sections above.

- The 30-module catalog row-level count is **4 built foundations, 24 partial, 2 planned**.
- PR [#353](https://github.com/helloinnovators1/odeistudio/pull/353), head `b76ece988ae14409c5bebcd75c72ae987aac4344`, Security Scanning [50842222370](https://github.com/helloinnovators1/odeistudio/actions/runs/50842222370) passed **5/5**, including CodeQL Python/TypeScript, three dependency audits and secret scanning. PR #353 remains draft/open/unmerged.
- PR [#354](https://github.com/helloinnovators1/odeistudio/pull/354), head `e0019abb1b19b03afa757f4032287ca6dd6aaedf`, exact-head API CI [50841680867](https://github.com/helloinnovators1/odeistudio/actions/runs/50841680867) passed **8/8** and Security Scanning [50841680818](https://github.com/helloinnovators1/odeistudio/actions/runs/50841680818) passed **5/5**. PR remains draft/open/unmerged.
- Companion PR #346 exact-head API CI/Security/Container runs `50802993131`, `50802993159`, `50802993144` all succeeded. PR #350 exact-head API CI/Security/Container runs `50802682407`, `50802682346`, `50802682513` all succeeded. Both remain draft/unmerged and do not complete issue #87.
- No merge, production deployment, MongoDB mutation, credential/network change or NEXUS write-tool enablement is claimed.


## Exact-head implementation evidence refresh — 2026-12-21 (feature branches)

This update reconciles the current open PR heads. These are branch-level validation results; none of the listed PRs is thereby merged or production accepted.

- **Desktop + dependency remediation:** PR [#328](https://github.com/helloinnovators1/odeistudio/pull/328), head `598b6cab60b1ffcee15bf37557679bff9eb6337a`, has successful API CI, Security Scanning and Desktop Release workflows. macOS, Linux and Windows packaging passed. PR remains draft/open/unmerged; the Vercel API preview reported an error, so no successful preview or deployment is claimed.
- **Repository indexing:** PR [#354](https://github.com/helloinnovators1/odeistudio/pull/354), head `e0019abb1b19b03afa757f4032287ca6dd6aaedf`, has API CI 8/8 and Security Scanning 5/5 successful. It adds a hardened TypeScript compiler indexer but does not complete issue #86: persistence, incremental updates, multilingual coverage, deletion propagation, tenant authorization, semantic retrieval/evaluation and authenticated provenance remain open.
- **Companion recovery:** PR [#346](https://github.com/helloinnovators1/odeistudio/pull/346) and PR [#350](https://github.com/helloinnovators1/odeistudio/pull/350) each have successful exact-head API CI, API Container Build and Security Scanning. They provide focused journal-finalization and cross-process lease hardening, not complete issue #87 acceptance or Windows/POSIX transaction parity.
- **NEXUS governed loop:** PR [#296](https://github.com/helloinnovators1/odeistudio/pull/296) continues encrypted continuation, worker fencing, authenticated stop/resume and restart recovery foundations on an unmerged branch. Issue #88 remains open for the live model-tool loop, atomic one-use approval consumption, exact principal/project binding, verified tool results, restart/fault tests and bounded repair. Write-capable tools remain disabled.
- **Module accounting:** the 30-row catalog remains 4 built foundations, 24 partial and 2 planned. No PR was merged and no production infrastructure was changed by this evidence refresh.

### Current external blockers

- Vercel Hobby API deployment integration continues to report the daily deployment limit. No manual deploy, quota bypass, plan change or environment mutation was attempted.
- MongoDB Atlas production readiness remains NO-GO pending network restriction, least-privilege review, backup/restore and migration validation, canonical data-source confirmation and authenticated staging acceptance.


## NEXUS concurrent approval-consumption test — 2026-12-21

- PR [#357](https://github.com/helloinnovators1/odeistudio/pull/357), head `b019815c6495b42b925c849788845765072c9fae`, adds a real-MongoDB integration test racing two consumers against one approved tool intent. It asserts one successful consumer, one rejection, and persisted organization/project/conversation/principal/run/tool/argument-digest bindings.
- Exact-head API CI [50873652751](https://github.com/helloinnovators1/odeistudio/actions/runs/50873652751), Security Scanning [50873652753](https://github.com/helloinnovators1/odeistudio/actions/runs/50873652753), and API Container Build [50873652752](https://github.com/helloinnovators1/odeistudio/actions/runs/50873652752) all completed successfully.
- This is test-only evidence for concurrent atomic one-use consumption. It does not integrate approval consumption into the live model-tool loop, prove full crash/restart recovery, independently verify tool results, close issue #88, or authorize write-capable tools. PR #357 remains draft/open/unmerged.


## Follow-up PR and workflow reconciliation — 2026-12-21

A fresh read of open pull requests and the exact PR #357 commit workflows confirms:

- PR #357 remains draft/open/unmerged. Its head `b019815c6495b42b925c849788845765072c9fae` has API CI run [50873652751](https://github.com/helloinnovators1/odeistudio/actions/runs/50873652751), Security Scanning [50873652753](https://github.com/helloinnovators1/odeistudio/actions/runs/50873652753), and API Container Build [50873652752](https://github.com/helloinnovators1/odeistudio/actions/runs/50873652752), all completed successfully.
- PR #355 remains draft/open/unmerged. Its earlier Security Scanning result had a Web dependency audit failure on inherited DOMPurify 3.4.17; do not describe this PR as security-green until its base/dependency state is refreshed and exact-head checks pass.
- PR #351, #353, #354, #355 and #357 remain open drafts in the latest connected GitHub search snapshot. Other feature PRs also remain open; a passing feature-branch workflow is not a merge or production acceptance.
- The repository's global research, implementation inventory and M28/M29 specification are documentation/architecture artifacts. They do not substitute for the missing runtime integration and acceptance work.

No production settings, credentials, database data or deployment state were changed by this reconciliation.


## Runtime source inspection — governed approval dispatch boundary (2026-12-21)

A source-level inspection of the current PR #296 head identified the precise remaining NEXUS integration boundary:

- `apps/api/odei_api/services/governed_tool_registry.py` defines `ToolApproval`, validates organization/project/issuer/subject/tool/argument digest and expiry, and calls a configured `approval_consumer` before invoking a tool marked `approval_required`.
- `apps/api/odei_api/services/agent_runtime.py` currently dispatches model function calls using `governed_registry.execute(name, arguments)` without an approval object. Consequently, the durable approval primitive is not yet connected to model-generated write calls through this runtime path.
- The registry's approval-consumer callback is a synchronous callable, while the durable Mongo lifecycle store exposes asynchronous operations. A safe integration therefore needs an explicit, authenticated bridge at the API orchestration layer; it must not accept approval IDs or approval objects from model-supplied function arguments.
- Do not solve this by allowing the model to supply an approval ID, by blocking the event loop, or by enabling write-capable tools globally. The trusted API must bind a user-approved request to the exact tool schema and canonical argument digest, consume it atomically, and only then dispatch. Persist intent/result evidence and recover uncertain side effects before considering write enablement.

This is a source-inspection finding, not a completed runtime fix. Write-capable tools remain disabled. Required next implementation: design and test the trusted async approval-to-dispatch adapter and its crash-window semantics before connecting it to the live model-tool loop.


## Connected GitHub PR state recheck — 2026-12-21 (latest session)

A fresh connected GitHub metadata read confirms the following seven workstreams remain **open, draft and unmerged**:

- [#296](https://github.com/helloinnovators1/odeistudio/pull/296) — NEXUS worker stop/acknowledgement and continuation fencing.
- [#328](https://github.com/helloinnovators1/odeistudio/pull/328) — desktop packaging and dependency remediation.
- [#351](https://github.com/helloinnovators1/odeistudio/pull/351) — global ecosystem research.
- [#353](https://github.com/helloinnovators1/odeistudio/pull/353) — module status/catalog.
- [#354](https://github.com/helloinnovators1/odeistudio/pull/354) — hardened TypeScript repository indexer.
- [#355](https://github.com/helloinnovators1/odeistudio/pull/355) — M28/M29 autonomous agent specification.
- [#357](https://github.com/helloinnovators1/odeistudio/pull/357) — concurrent MongoDB approval-consumption regression test.

This metadata recheck confirms PR state only; it does not imply fresh workflow success, review approval, mergeability or production acceptance. Preserve the previously recorded exact-head workflow evidence with its original commit SHA. Re-run checks after any head/base change before promoting a result.

The 30-module inventory remains 4 built foundations, 24 partial and 2 planned. The new NEXUS source inspection documented above remains a confirmed integration gap: durable approval consumption is not yet connected to the model-tool dispatch call. Write-capable tools remain disabled.

No PR was merged, no main-branch protection was bypassed, and no production database, deployment, credential or environment setting was changed during this recheck.

## Repository-wide source and workflow re-audit — 2026-12-21

### Confirmed current state

- The 30-module catalog remains 4 built foundations, 24 partial and 2 planned. No module was promoted to Built based only on a design document, feature branch or passing workflow.
- Issue [#88](https://github.com/helloinnovators1/odeistudio/issues/88) remains open. Its own history records test-engineer and isolated worker progress in the feature stack (#237–#241), but the complete owner-approved proposal → apply → fresh snapshot → build/test → repair → human acceptance journey and fault-injection acceptance are still outstanding.
- Direct source inspection of PR #296 head `09c121241db3e25346882294032bdff601989900` confirms the `/nexus/chat/inspect` model-tool path is still read-only. `run_nexus_agent` invokes `governed_registry.execute(name, arguments)` without a trusted approval. The route constructs `GovernedToolRegistry` without an `approval_consumer` and registers its attached-excerpt/MCP tools with `approval_required=False`. The registry's optional `ToolApproval` interface and async Mongo approval store therefore do not establish a live approved-write path.
- PR #296 head has successful API CI, Security Scanning and API Container Build. These checks validate the continuation/stop-fencing branch, not the missing approval dispatcher or full issue #88 acceptance.
- PR #357 has successful exact-head API CI, Security Scanning and API Container Build. Its MongoDB concurrency test covers the one-use approval-consumption race; it is not the runtime bridge.
- PR #328, #346 and #350 have successful exact-head workflow sets (API CI/security/container for #346/#350; API CI/security/desktop release for #328). All remain draft/open/unmerged.
- PR #354 has successful exact-head API CI and Security Scanning. It remains draft/open/unmerged; persistent incremental indexing, deletion propagation, tenant isolation and retrieval evaluation remain open.
- PR #355 exact-head Security Scanning failed at the Web dependency audit. The log reports DOMPurify `<=3.4.18` through the inherited Monaco Editor dependency and advisories GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j. PR #328 contains a remediation branch, but the remediation is not merged into main; #355 must not be described as security-green.
- PR #351 commit `1c80a6bdb17589c934a00b3e50752bd418e8ed46` and PR #353 commit `1e92d72a6db840af25b1ddcb8d754882420eb84a` had successful Security Scanning. Subsequent documentation commits were added after that evidence; exact-head checks for those newer commits must be refreshed.

### Work performed in this audit session

- Added December 2026 agent-harness, runtime enforcement, coding-agent supply-chain and harness comparison research to `docs/RESEARCH_DECISIONS.md` on PR #351 branch. Commit: `d5a88ca613ae2f95e4c2b2819fb604102796c8e4`.
- Updated `docs/MODULE_CATALOG.md` on PR #353 branch with the exact-head workflow refresh and the live NEXUS approval-dispatch source finding. Commit: `6bf953d90698149c90b48e3434e8639ea1581c29`.
- No runtime code, production database, secrets, deployment settings or protected-main branch were modified in this audit session.

### Remaining blockers

1. Implement the trusted asynchronous approval-to-dispatch bridge in the actual NEXUS model-tool loop, with intent/result journaling, uncertain-outcome reconciliation and independent verification.
2. Complete issue #88's end-to-end owner approval, patch apply, snapshot, worker test, repair and human acceptance flow with process/worker/Companion crash and duplicate-request fault injection.
3. Merge dependency remediation only after independent review and protected checks; then refresh dependent branches such as #355 and rerun exact-head audits.
4. Continue M13 repository-index persistence, M12 Companion transaction/recovery, M14–M17 worker/queue isolation, M28/M29 agent experiences and MAC/MAD/provider production acceptance in separate reviewed workstreams.
5. Keep MongoDB Atlas and Vercel production release NO-GO until their recorded network, identity, capacity, secrets, backup/restore, staging and authenticated workflow gates pass.

## Exact-head workflow refresh — 2026-12-21 (post-audit recheck)

A fresh GitHub Actions lookup by exact commit SHA updates the workflow evidence recorded above:

- **PR #351**, head `d5a88ca613ae2f95e4c2b2819fb604102796c8e4`: Security Scanning run [50889828183](https://github.com/helloinnovators1/odeistudio/actions/runs/50889828183) completed successfully. All five jobs passed: Web dependency audit, Desktop dependency audit, Python dependency audit, Secret scanning and CodeQL. No API CI run was returned for this exact SHA in the current lookup. PR remains draft/open/unmerged.
- **PR #353**, head `c770d83ba51dd4faccf5530b8d39629234b1b667`: Security Scanning run [50889881832](https://github.com/helloinnovators1/odeistudio/actions/runs/50889881832) completed successfully, 5/5 jobs. No API CI run was returned for this exact SHA in the current lookup. PR remains draft/open/unmerged.
- **PR #354**, head `e0019abb1b19b03afa757f4032287ca6dd6aaedf`: API CI [50841680867](https://github.com/helloinnovators1/odeistudio/actions/runs/50841680867) and Security Scanning [50841680818](https://github.com/helloinnovators1/odeistudio/actions/runs/50841680818) both completed successfully (8/8 and 5/5 respectively). PR remains draft/open/unmerged.
- **PR #355**, head `023159d12a8d547b7ffe4992b298504a47ab8e7c`: Security Scanning [50868656734](https://github.com/helloinnovators1/odeistudio/actions/runs/50868656734) completed with failure. The Web dependency audit job failed; CodeQL, Python dependency audit, Desktop dependency audit and Secret scanning passed. This is not security-green. PR #328's DOMPurify remediation is on a separate unmerged branch and does not automatically remediate #355's main-based dependency graph.
- **PR #357**, head `b019815c6495b42b925c849788845765072c9fae`: API CI [50873652751](https://github.com/helloinnovators1/odeistudio/actions/runs/50873652751), Security Scanning [50873652753](https://github.com/helloinnovators1/odeistudio/actions/runs/50873652753), and API Container Build [50873652752](https://github.com/helloinnovators1/odeistudio/actions/runs/50873652752) all completed successfully.

These results apply only to the exact SHAs above. They do not imply review approval, merge, successful Vercel preview, mainline remediation or production acceptance. The 30-module accounting remains 4 built foundations, 24 partial and 2 planned. NEXUS write-capable tools remain disabled pending live trusted approval dispatch and full recovery/verification acceptance.

## Follow-up dependency remediation on M28/M29 branch — 2026-12-21

The previously failing Web dependency audit on PR #355 was investigated and the known DOMPurify remediation from PR #328 was carried into the M28/M29 branch:

- Updated `apps/web/package.json` to override transitive DOMPurify to `3.5.1`.
- Updated `apps/web/package-lock.json` root override and the resolved DOMPurify package version, URL and integrity.
- PR #355 head is now `6e4662f30e17cf17c06b0088450fa7c35b5ebe3c`; its description now accurately includes this dependency change and states validation is pending.
- Exact-head workflow runs queued: Security Scanning [50899087640](https://github.com/helloinnovators1/odeistudio/actions/runs/50899087640), Desktop Release [50899087655](https://github.com/helloinnovators1/odeistudio/actions/runs/50899087655), and API CI [50899087641](https://github.com/helloinnovators1/odeistudio/actions/runs/50899087641).

This is a source-level dependency remediation, not yet a verified security fix on PR #355. It requires the queued Web dependency audit and other exact-head checks to pass. No local npm install/audit, merge, deployment or production change is claimed.


## NEXUS dispatch source audit — latest PR #296 head (2026-12-21)

Direct inspection of PR #296's declared latest head `fdc425faecd3da9c27bcae277cb06274b45e326d` reconfirmed the key remaining integration gap:

1. The authenticated inspection route constructs the governed registry without an `approval_consumer`.
2. It registers attached-excerpt and MCP inspection tools as read-only `workspace.read` tools with `approval_required=False`.
3. The runtime dispatches with `governed_registry.execute(name, arguments)`, without a trusted approval object.
4. The lifecycle store already has async approval issuance/decision/consumption primitives, while the registry supports a typed approval interface; the async store-to-sync-dispatch bridge is absent.
5. The route is still read-only. Do not add write-capable tool registrations or enable write tools until this integration is complete and accepted.

PR #357's declared head `b019815c6495b42b925c849788845765072c9fae` has successful API CI, Security Scanning and API Container Build, including its real-MongoDB concurrent one-use approval test. It remains test-only and unmerged. This is not evidence of live tool-loop approval enforcement.

### Next code-level acceptance slice

- Add a trusted server-owned approval intent/decision flow bound to the exact organization, project, conversation, actor issuer/subject, run, tool and canonical argument digest.
- Add an asynchronous approval consumption boundary before the synchronous handler can execute; the model must never provide approval IDs or authority fields.
- Persist intent, approval decision, consumed state, dispatch start, result digest and reconciliation status so an API/worker crash cannot silently repeat an uncertain side effect.
- Ensure the actual dispatcher rejects any write-capable definition unless an approval consumer is configured and a matching one-use approval is supplied.
- Independently verify effects and persist evidence; do not treat a tool's own success string as verification.
- Add adversarial tests for cross-tenant replay, changed arguments, duplicate calls, concurrent consumers, crash between consumption and handler, crash after handler before result persistence, audit outage, cancellation and worker lease rotation.

The 4 built / 24 partial / 2 planned classification is unchanged. This is a source-level finding and implementation contract, not a claim that the bridge is implemented.


## Exact-head security follow-up — 2026-12-22

A fresh workflow lookup for the module-status branch's latest documentation commit `839fde6c29a0f7e88b64ab1f3e4e9031b35bb36b` found Security Scanning run [50998856865](https://github.com/helloinnovators1/odeistudio/actions/runs/50998856865), completed with failure. Four of five jobs passed (Web dependency audit, Python dependency audit, Secret scanning and CodeQL); **Desktop dependency audit failed**. The job's `npm audit --audit-level=high` output reports `plist <5.0.1` (high severity) through the Electron packaging dependency tree and `semver 7.0.0–7.8.5` (moderate severity) under `app-builder-lib`. This is an active failure on this branch, not a successful scan.

The remediation PR #328 has separate green exact-head API CI, Security Scanning and Desktop Release results on `598b6cab60b1ffcee15bf37557679bff9eb6337a`, but it remains unmerged and its result does not transfer to this branch. Do not mark the dependency issue resolved until the remediation is present in the effective dependency graph and a fresh exact-head desktop audit passes. The earlier documentation commit `4181b59a21489cdb975ba5c6c7768187f10de1ff` returned no pull-request workflow runs in the current lookup.

No dependency manifest was changed as part of this evidence-only update. Avoid applying an unverified override: first reconcile the actual Electron Builder dependency graph with the tested PR #328 remediation, then rerun npm audit and the desktop build matrix. PR #353 remains draft/unmerged; no mainline or production readiness claim is made.


## Security scan completion correction — 2026-12-22

The Security Scanning run [51007927742](https://github.com/helloinnovators1/odeistudio/actions/runs/51007927742) for commit `a92f623621f2af7080df18cfab0829e276a2531f` has now completed with **failure**, not an in-progress status. The desktop dependency audit remains the failed job; the other security jobs passed. This is the latest exact-head result observed for the module-status branch. The earlier documentation commit `4e1272302f18847df2ca4a7675cbd98d275f70cb` on the global audit branch has no pull-request workflow run returned. Do not merge these documentation branches on the assumption that security checks passed.

The remediation work must reconcile the actual Electron packaging dependency graph, including the reported vulnerable `plist` and nested `semver` versions, and then rerun exact-head desktop audit and packaging. PR #328's green checks remain isolated to its own unmerged head. No dependency override is added here without verified lockfile and package-manager evidence.


## NEXUS validation and dependency follow-up — 2026-12-22

PR #359 adds a narrow fail-closed validation fix to the governed tool registry: approval expiry must be a finite numeric value (booleans excluded), and approval IDs must be non-empty bounded strings. Regression tests verify malformed metadata cannot reach the approval consumer, tool handler or audit sink. API CI and API Container Build passed on the earlier source head `65579977abbfc60f90735acc33885f7654dbc56f`; later dependency-manifest/lockfile updates changed the branch head to `9a8891f835be5c27bc90ac2cdb28623a6864a14d`, for which exact-head CI/security results were not yet returned at this update.

The same PR branch now carries DOMPurify 3.5.1 in the web manifest/lockfile and desktop overrides for plist 5.0.1 and semver 7.8.6. These are candidate fixes until the exact-head npm audits pass. PR #359 is draft/open/unmerged and does not complete the async-to-sync approval bridge, durable dispatch recovery or independent side-effect verification. Do not enable write-capable tools.

Latest confirmed state: 4 built foundations / 24 partial / 2 planned on this branch. The main branch catalog remains stale until the status PR is merged. Production remains NO-GO.

## 2026-12-22 exact-head NEXUS approval validation and security update

PR #359 latest head `9a8891f835be5c27bc90ac2cdb28623a6864a14d` now has a complete passing workflow matrix:
- API CI [51018028265](https://github.com/helloinnovators1/odeistudio/actions/runs/51018028265): passed, including Python matrix, web/browser E2E, MongoDB transaction integration and desktop IPC security.
- API Container Build [51018028310](https://github.com/helloinnovators1/odeistudio/actions/runs/51018028310): passed.
- Security Scanning [51018028307](https://github.com/helloinnovators1/odeistudio/actions/runs/51018028307): passed; CodeQL, web/desktop/Python dependency audits and secret scanning all passed.

This validates the narrow malformed-approval-metadata rejection tests and the carried dependency remediation on that PR head. PR #359 is still draft/open/unmerged; these checks do not complete NEXUS's live async approval-consumer bridge, durable crash reconciliation or independent side-effect verification.

New MCP governance finding from mainline source review: `mcp_gateway.py` requires remote `readOnlyHint` and schema-digest consistency, while `nexus_inspection.py` registers the resulting tools as `workspace.read` with `approval_required=False`. Because the read-only annotation is supplied by the remote server, it must not be treated as the sole authority grant. Require a tenant/project-scoped operator-owned local classification bound to server identity, tool name and schema digest; deny unclassified tools and treat remote annotations as consistency checks only. This is a newly documented hardening requirement, not a claim of a confirmed exploit.

Module classification remains 4 built foundations / 24 partial / 2 planned on this branch. No module is promoted to production-complete by this update; mainline catalog remains stale until PR #353 is merged.

## 2026-12-22 MCP local capability-grant implementation slice

PR #360 (`fix/mcp-local-readonly-capability-grants-20261222`) introduces a fail-closed deployment-owned read-only grant:
- Each MCP server configuration must now include `read_only_tools`.
- Every configured `allowed_tools` entry must be explicitly present in that local grant list.
- Discovery and call dispatch both re-check the local grant; remote `readOnlyHint` and schema-digest checks remain additional consistency controls.
- Regression tests cover missing grants, incomplete grants and unrecognized grant names.

This is intentionally a deployment-scoped first slice, not the final tenant/project-scoped operator registry. Existing non-empty MCP configurations require an explicit `read_only_tools` migration before this code can be deployed; otherwise startup fails closed. No production environment configuration was changed. MCP write tools remain disabled.

PR #360 checks were in progress at the latest inspection; no passing result is claimed.