# ODEI Studio implementation status — 2026-12-24

**Product:** ODEI Studio, an African-built AI-native development operating system (AI-DOS), powered by ODEI AI.  
**Repository:** `helloinnovators1/odeistudio`  
**Audit state:** OPEN. **Production state:** NO-GO.  
**Status boundary:** This report distinguishes merged mainline foundations, open feature branches, CI evidence and external production acceptance. It does not count open PRs as implemented mainline capabilities.

## Executive summary

The proposed canonical logical inventory contains **30 modules: 4 built foundations, 24 partial and 2 planned**. “Built” means a merged foundation with baseline tests; it does not mean production-ready. The row-level evidence and acceptance gates are in [MODULE_CATALOG.md](MODULE_CATALOG.md).

The default-branch README and `docs/IMPLEMENTATION_STATUS.md` still contain older status snapshots. This PR branch now proposes to reconcile them: `README.md` links to the dated research and implementation reports and states the 4/24/2 inventory; `docs/IMPLEMENTATION_STATUS.md` begins with a 2026-12-24 authoritative candidate and explicitly retains older snapshots as history. These corrections are not yet merged into `main`.

## 30-module inventory

| ID | Module | Classification | Remaining acceptance |
|---|---|---|---|
| M01 | API service, configuration and health | Built foundation | Deployment and operations acceptance |
| M02 | ODID identity and authentication | Partial | Real issuer, audience, JWKS, callback and tenant membership |
| M03 | Organization, project and tenant authorization | Partial | Route-by-route isolation, provisioning and role lifecycle |
| M04 | Local Companion pairing and bounded reads | Built foundation | Device identity lifecycle, signed installer and governed writes |
| M05 | IDE workspace/editor | Partial | Complete responsive editor and workspace workflows |
| M06 | NEXUS chat/streaming | Partial | Production providers, complete modes and governed agent lifecycle |
| M07 | Durable owner-scoped conversations | Built foundation | Operational retention, encryption and lifecycle acceptance |
| M08 | Inspection/context tools | Partial | Safe retrieval, provenance and policy-bound tools |
| M09 | Durable task records/events | Built foundation | Production transaction-capable MongoDB and operational acceptance |
| M10 | Planning/approval/execution lifecycle | Partial | Live dispatcher integration, durable atomic approval, restart recovery and independent verification |
| M11 | Patch proposal/review | Partial | Immutable digest, multi-file transaction and rollback |
| M12 | Companion patch application | Partial | Journaled multi-file writes, before-images, conflict and crash recovery |
| M13 | Repository indexing/intelligence | Partial | Persistent incremental indexing, multilingual coverage, deletion and tenant-safe retrieval |
| M14 | Execution runs/history | Partial | Durable run recovery and side-effect reconciliation |
| M15 | OCI sandbox | Partial | Hardened isolation, resource and network controls, hostile-code tests |
| M16 | Worker lifecycle/fleet | Partial | Production hosting, fencing, monitoring and recovery drills |
| M17 | Parallel agents/worktrees | Partial | Independent worktrees, conflict resolution and live parent/child acceptance |
| M18 | MAC platform RBAC | Partial | Operator provisioning and complete server-side policy tests |
| M19 | MAC environment revisions/approvals | Partial | Vault/provider integration and real staging acceptance |
| M20 | MAC deployment ledger/worker | Partial | Provider reconciliation, rollback and worker operations |
| M21 | MAD telemetry/incidents/alerts | Partial | Real telemetry delivery, SLOs and incident/on-call operations |
| M22 | MCP gateway/tool governance | Partial | Dynamic grant lifecycle, identity, revocation and governed dispatch |
| M23 | GitHub integration | Partial | Production app installation, webhook verification and scoped actions |
| M24 | Desktop application | Partial | Signed installers, update/recovery and physical OS acceptance |
| M25 | Demo-data governance | Partial | Product-wide filtering/labels and autonomous cross-module journeys |
| M26 | CI/supply-chain security | Partial | Full required checks, deterministic tests, branch protection and SBOM |
| M27 | Browser QA/accessibility | Partial | Authenticated end-to-end journeys, accessibility and visual baselines |
| M28 | Complete autonomous agent loop | Planned | Governed plan/build/test/repair/review with independent acceptance |
| M29 | Agents Window, CLI and cloud/background agents | Planned | Durable sessions, UI/CLI and production runtime |
| M30 | Infrastructure and production release | Partial | Staging, secrets, backups/restore, monitoring and rollback |

## Confirmed merged foundations

- M01 API service foundation, configuration validation and health/readiness.
- M04 Companion loopback pairing and bounded native workspace reads.
- M07 persisted owner-scoped conversations and bounded transcript handling.
- M09 MongoDB-backed task records and append-only event foundations.
- Additional merged foundations recorded in the repository include MAC synthetic demo fixture lifecycle controls (#136), read-only fixture preview (#137), desktop IPC hardening (#138) and repository/snapshot lifecycle cleanup (#139).

These are foundations, not complete end-user or production capabilities.

## Open engineering branches — not counted as merged

Current repository snapshot shows active draft PRs including:
- NEXUS approval/dispatch safety: #376, #375, #369, #364, #363, #359, #378, #379, #377, #357.
- MCP grant and scope hardening: #360, #361, #362, #370.
- Companion reliability: #380 and earlier transaction/journal branches.
- Repository indexing: #354 and related hardening branches.
- Desktop/dependency remediation: #365, #373.
- CI smoke-route correction: #381.
- Module catalogue/global research: #371, #367.
- Autonomous agent roadmap: #355.

Exact-head workflow evidence must be refreshed at review time. A passing feature-branch workflow is not a merge, and neither is production acceptance.

## Critical NEXUS security boundary

The current mainline inspection route constructs its governed registry without a durable approval consumer. PR #376 adds a MongoDB approval store/recovery foundation, but it does not yet connect durable consumption to the actual model-tool dispatch loop. Approval records also require conversation binding. The registry's synchronous approval-consumer contract and process-local replay tracking must not be mistaken for cross-process durable authorization.

Keep all write-capable model tools disabled until:
1. trusted approval issuance binds organization, project, conversation, task, run, issuer and subject;
2. canonical tool identity and argument digest are bound;
3. a durable atomic one-use consume occurs immediately before the side effect;
4. process-independent replay is rejected;
5. encrypted continuation and restart-safe recovery work;
6. crashes after possible side effects are reconciled without blind replay;
7. independent verification and evidence persistence pass;
8. real MongoDB replica-set concurrency, cross-tenant, cross-conversation and fault-injection tests pass.

## Parallel remediation plan

| Workstream | Modules | Parallel deliverable | Hard dependency |
|---|---|---|---|
| NEXUS authorization/dispatch | M06, M08, M10, M14, M28 | Approval-to-dispatch bridge, durable continuation, verifier | Identity and MongoDB correctness |
| Companion transactions | M04, M11, M12 | Multi-file journal, conflict preservation, rollback/recovery | Device identity and approval binding |
| Repository intelligence | M08, M13 | Incremental persistent index, provenance and deletion propagation | Tenant policy and snapshot identity |
| MCP governance | M08, M22 | Operator grants, tool identity/schema pinning and dispatch recheck | Trusted org/project policy |
| Execution infrastructure | M15, M16, M17 | OCI sandbox, fenced workers, isolated worktrees | Durable task/run state |
| MAC/MAD | M18–M21 | Versioned environments, deployment reconciliation, metrics | Secrets/vault and provider staging |
| IDE/desktop/browser | M05, M24, M27, M29 | Responsive workspace, signed desktop, authenticated E2E | Stable API contracts and identity |
| Evaluation/release | M26, M30 | Private long-horizon tasks, independent verifiers, SBOM, restore drills | All module owners provide testable contracts |

## Production NO-GO gates

- ODID issuer/audience/JWKS and tenant authorization accepted.
- Production MongoDB topology, least privilege, backup/PITR and restore drill.
- Previously exposed database credentials rotated/revoked.
- Durable approval-to-dispatch and crash reconciliation accepted.
- OCI sandbox and worker isolation adversarially tested.
- Companion multi-file recovery accepted.
- Provider integrations, deployment reconciliation and rollback tested in staging.
- Authenticated browser E2E and accessibility accepted.
- Main protection, required checks, independent review, signed artifacts and SBOM accepted.

## Global research source set

The companion document [ODEI_WHOLE_ECOSYSTEM_GLOBAL_RESEARCH_2026-12-24.md](ODEI_WHOLE_ECOSYSTEM_GLOBAL_RESEARCH_2026-12-24.md) records the 25-domain research map and implications. Additional benchmark and security sources include:

- Long-Horizon SWE survey: https://longhorizonswe.github.io/
- NL2Repo-Bench: https://proceedings.mlr.press/v306/ding26j.html
- SWE-Marathon: https://arxiv.org/abs/2606.07682
- Doc2Harness: https://arxiv.org/abs/2610.20344
- E2E-SWE: https://arxiv.org/abs/2609.38335
- DeepSWE: https://arxiv.org/abs/2607.07946
- Multi-step SWE: https://arxiv.org/abs/2611.07166
- OWASP Agent and MCP Security: https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/

## Audit limitations

This status report does not claim every file, route, UI state, infrastructure integration or external service has been exhaustively verified. It is a logical module-level inventory with explicit known gates. The next audit should map every route, component, worker, store, workflow and external integration to these 30 module contracts, then attach source/test evidence to each acceptance item. Never label an item complete based solely on a roadmap, PR description, passing CI or stale deployment status.

### Source-level review finding: durable approval store is not yet the live authorization boundary

Review of PR #376's actual patch confirms it adds a Mongo-backed approval collection and an expiry-recovery worker in API lifespan, but the changed-file set does not include the live NEXUS model-tool dispatch loop. The approval binding currently includes organization, project, task, run, issuer, subject, tool and argument digest, but not `conversation_id`. Its tests use in-memory fake collection/session objects for lifecycle behavior; those tests do not establish real replica-set transaction isolation or cross-process one-winner behavior.

Acceptance remains blocked until the live dispatcher atomically consumes the durable approval immediately before invoking the side-effect handler, with conversation binding and real MongoDB replica-set concurrency/fault-injection tests. The expiry worker correctly fences ambiguous claims into `recovery_required`; do not change that into automatic replay. This finding is a review of the open PR patch, not a claim that the PR is merged or that the complete runtime has been exhaustively traced.
