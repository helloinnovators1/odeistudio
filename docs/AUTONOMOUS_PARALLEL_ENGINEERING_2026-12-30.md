# Autonomous Parallel Engineering Programme — 2026-12-30

**Repository:** `helloinnovators1/odeistudio`  
**Programme branch:** `docs/parallel-engineering-programme-20261230` (based on `main`)  
**Assessment date:** 2026-12-30  
**Decision:** Continue implementation in independently reviewable workstreams. This programme record is a coordination baseline, not a claim that any open PR, branch, CI run or external service is production accepted.

## Operating rules

1. Work from the current protected-main baseline and isolate each change in a reviewable branch/PR.
2. Keep overlapping stacks dependency-ordered; do not create competing implementations for the same acceptance slice.
3. Treat issue acceptance criteria and exact-head CI/security evidence as the source of truth. A PR branch is not mainline functionality.
4. Keep external side effects, privileged writes, model/tool execution, local companion writes, production data changes and deployments behind their existing explicit authorization and safety gates.
5. Do not merge protected `main`, change production traffic, rotate credentials, alter production data, spend money, or bypass independent review / branch protection.
6. Update module catalog, implementation status, tests and operational documentation in the same engineering change as the relevant implementation.
7. Do not close an issue until every acceptance criterion has verifiable evidence.

## Parallel workstreams

| Workstream | Tracking | Current evidence from repository records | Next engineering/acceptance slice |
|---|---|---|---|
| Browser journeys, accessibility and responsive regression | [#64](https://github.com/helloinnovators1/odeistudio/issues/64) | ODID callback error/retry and state-mismatch journeys are recorded as passed; Monaco render/no-CDN and sanitizer browser slices are recorded as passed; shared Inter font regression is recorded as passed. | Continue authenticated organization/project switching, conversation lifecycle/stream/cancel, task approval, execution consent/artifacts, patch review/apply, companion recovery, MAC/MAD denial, keyboard/focus/axe and deterministic visual baselines. |
| Repository indexing and code intelligence | [#86](https://github.com/helloinnovators1/odeistudio/issues/86) | Existing project-scoped index, immutable snapshot provenance, stale checks and exact/semantic pathways are documented; credential exclusions and Windows reparse-point traversal hardening have exact-head evidence in the issue. | Multi-language symbols/references, dependency graph, incremental revision provenance, tenant/cache isolation, stale/deletion invalidation and measured retrieval-quality acceptance. |
| Durable multi-file companion transactions | [#87](https://github.com/helloinnovators1/odeistudio/issues/87) | Single-file signed apply exists; a durable transaction journal foundation and root/hash validation work are documented on feature branches. | Complete transaction manifest, review binding, staged writes, atomic replacement, before-images, idempotent receipts, crash recovery and Windows/POSIX fault-injection parity. |
| Governed NEXUS tool loop and verification/repair | [#88](https://github.com/helloinnovators1/odeistudio/issues/88) | Tool/approval/worker primitives exist, but the issue explicitly tracks the integrated model-tool loop and durable state lifecycle as incomplete. | Bind model tool dispatch to durable one-use approvals, lease/tenant/project/subject identity, worker-only execution, bounded repair and evidence-backed verification. |
| Parallel agents, worktrees and resumable jobs | [#89](https://github.com/helloinnovators1/odeistudio/issues/89) | A substantial feature stack is documented on `feat/nexus-real-local-demo-runtime`; it is not equivalent to protected-main delivery. | Reconcile stack dependencies, validate leases/checkpoints/revocation/cancellation/recovery and complete authenticated UI/operator acceptance. |
| Browser automation, MCP and event-driven agents | [#90](https://github.com/helloinnovators1/odeistudio/issues/90) | MCP gateway/server configuration and GitHub App foundations are documented; isolated browser worker and complete external integration lifecycle are not accepted. | Isolated browser worker, egress/SSRF and prompt-injection defenses, tenant OAuth/grants, schema validation, webhook replay protection, scheduler idempotency and dead-letter recovery. |
| Main governance and CI | [#63](https://github.com/helloinnovators1/odeistudio/issues/63), [#269](https://github.com/helloinnovators1/odeistudio/issues/269) | Main protection is reported active with review and required-check rules; the issue tracker separately records a historical Actions zero-job scheduling problem. | Verify current ruleset/check contexts and current workflow runs; diagnose runner/scheduling/concurrency/conditions using live run/job evidence before changing workflow policy. |
| Production database and release readiness | [#265](https://github.com/helloinnovators1/odeistudio/issues/265), [#84](https://github.com/helloinnovators1/odeistudio/issues/84) | Production MongoDB and API/ODID provisioning are explicitly unresolved in the issue records; full production remains NO-GO. | Re-verify canonical cluster/data expectations, topology, network allowlists, credentials, backups/restore and API/identity provisioning without changing production state. |
| Ecosystem infrastructure/provider compatibility | [#84](https://github.com/helloinnovators1/odeistudio/issues/84) and provider matrix | Repository docs distinguish Vercel frontend hosting from API/worker hosting, and Namecheap/Bluehost registrar/DNS roles. | Validate provider capability contracts and adapters independently; keep DNS, production environment, domains, traffic and deployments unchanged until release gates pass. |

## Dependency order and integration strategy

- **Security-critical execution chain:** durable approval and identity binding → atomic approval consumption at dispatch → isolated worker lease → bounded execution → durable evidence → verification/repair → owner review. No shortcut may grant model-selected write tools.
- **Companion write chain:** proposal/version review → exact path/hash binding → explicit owner approval → durable transaction journal → apply/recovery receipt → fresh workspace snapshot and tests.
- **Repository intelligence chain:** safe inventory/exclusions → immutable revision/hash provenance → language-aware symbols/references → incremental updates and deletion → tenant isolation → retrieval quality and authenticated UI.
- **Agent platform chain:** durable specialist identity/consent → bounded parallel jobs/worktrees → checkpoints/recovery/revocation → MCP/browser integration → scheduled/event-driven lifecycle and operator controls.
- **Release chain:** current exact-head tests/security → independent review → protected merge → isolated staging → ODID/API/MongoDB/worker acceptance → backup/restore and rollback drills → explicit release approval. A passing CI job alone does not advance production readiness.

## Evidence refresh required on every continuation

Before selecting or updating an implementation branch, refresh:
- current `main` SHA and branch protection / required checks;
- open PR head/base, draft state, mergeability, review threads and dependency stack;
- exact-head API CI, Security Scanning, container build and web/browser results;
- current issue acceptance notes and superseded branches;
- module catalog / roadmap entries for the affected capability.

When evidence is missing, record **unknown / pending** rather than inferring success from an older snapshot. Prefer one cumulative PR per dependency-coherent slice and explicitly supersede duplicate work only after confirming its unique changes are preserved.

## Current programme boundary

This document records the coordinated work programme and the evidence visible in repository issue records on 2026-12-30. It does not claim that the listed slices are all implemented, that open branches are merged, that CI is currently green, that external infrastructure is configured, or that ODEI Studio is production ready. The canonical module catalog and implementation status must be refreshed only alongside verified implementation evidence.
