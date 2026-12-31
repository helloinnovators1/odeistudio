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


## Live exact-head validation refresh — 2026-12-30

The following GitHub Actions results were queried against the listed PR head SHAs. These are branch-level results only; they do not imply protected-main integration or production acceptance.

| PR | Workstream / slice | Exact-head workflow evidence | Current interpretation |
|---|---|---|---|
| #639 | Desktop node-gyp tar v8 layout compatibility | API CI run `52777158178`: 8/8 jobs passed. Security Scanning run `52777157985`: 5/5 jobs passed. | Focused fix is validated by API/security checks. No Desktop Release run was present in this exact-head inventory; packaging acceptance is still required. |
| #638 | Published documentation sanitizer | API CI run `52776428126`: 8/8 passed. Security Scanning run `52776428022`: Web and Desktop dependency audits failed; CodeQL, Python audit and secret scanning passed. | Do not merge as fully green. The inherited dependency graph still blocks security acceptance. |
| #640 | Programme coordination documentation | Security Scanning run `52779659935`: Web and Desktop dependency audits failed; other three jobs passed. Desktop Release run `52779659808`: Linux and Windows packaging failed; macOS was cancelled; release publication skipped. | Documentation change is committed, but the branch is not fully validated. No API CI run appeared in the exact-head inventory. |
| #637 | IDE settings-dialog focus restoration | API CI run `52776415307`: 8/8 passed. Security Scanning run `52776415212`: Web and Desktop dependency audits failed; other three jobs passed. | Functional CI passes; dependency security remains blocking. |
| #632 | Repository index symlink traversal boundary | API CI `52741644570` and container build `52741644698` passed; Security Scanning `52741644711` failed. | Do not treat as fully green; inherited dependency audit failures remain to be resolved. |
| #634 | Companion persisted recovery journal manifest validation | API CI `52750303810` and container build `52750303798` passed; Security Scanning `52750303731` failed. | Code/container checks pass; security audit remains blocking. |
| #630 | MAD malformed telemetry section handling | API CI `52709149487`, Security Scanning `52709149354`, and container build `52709149266` passed. | Exact-head checks recorded green for this focused slice; review and stack integration remain separate. |
| #625 | MCP strict JSON response media type | API CI `52642250992`, Security Scanning `52642251015`, container build `52642251016`, and Desktop Release `52642251076` passed. | Exact-head validation recorded green for this focused slice; tenant/OAuth/browser/event-driven acceptance remains open. |
| #627 | Repository semantic vector validation | API CI `52646767389`, Security Scanning `52646767348`, container build `52646767318`, and Desktop Release `52646767456` passed. | Exact-head validation recorded green for this focused slice; wider indexing acceptance remains open. |
| #629 | Repository index bounded read limits | API CI `52649023365`, Security Scanning `52649023295`, and container build `52649023300` passed. | Exact-head validation recorded green for this focused slice; wider indexing acceptance remains open. |
| #585 | NEXUS runtime approval transport | API CI `52614774481`, Security Scanning `52614774442`, and container build `52614774353` passed. | Exact-head checks validate this transport slice only, not the complete durable approval-to-execution lifecycle. |

### CI scheduling diagnosis

A fresh sample of the exact-head PR-event runs for #637–#640 returned materialized job lists for every workflow run that existed. The historical “pending with zero jobs” symptom was not reproduced in this sample. PR #640 had no API CI run in the inventory; absence of a run is not equivalent to a pending run with an empty Jobs API response. This narrow sample does not prove the historical issue #269 is resolved.

GitHub's troubleshooting guidance states that queued/in-progress runs with no jobs can indicate an abnormal or out-of-sync run, and that Support may need to clear run/check-suite state when self-service cancellation does not resolve it: https://docs.github.com/en/actions/how-tos/troubleshoot-workflows. Preserve exact run IDs, head SHAs, attempts and Jobs API responses before any retry/cancellation. No branch protection, concurrency, workflow filters or security checks were weakened.

### Immediate integration priorities

1. Resolve the Web Monaco/DOMPurify and Desktop transitive dependency audit failures on the dependency-coherent base, then rerun all dependent PRs at their new exact heads.
2. Re-run Desktop Release on the node-gyp compatibility branch and confirm Linux, Windows and macOS packaging on the exact same head.
3. Reconcile duplicate IDE focus, companion journal and repository-index branches before adding more overlapping PRs.
4. Keep NEXUS write-capable execution disabled until durable approval consumption, worker dispatch, crash recovery, tenant/subject binding and audit acceptance are proven end-to-end.
5. Keep production MongoDB, deployment and traffic changes blocked until issue #265's canonical-cluster, data, network, backup/restore and application-readiness checks are independently verified.


### Follow-up audit and dependency-stack reconciliation — 2026-12-30 18:38 UTC

A fresh push-triggered Security Scanning run for programme PR #640 head `a6ff77d34278d8e475d36d116b51b2e26efb4d71` completed with **3/5 jobs passed**:
- Python dependency audit: passed (`163387373905`).
- CodeQL Python/TypeScript: passed (`163387374403`).
- Secret scanning: passed (`163387374546`).
- Desktop dependency audit: failed (`163387374643`): `tar <=8.2.0` has high-severity advisories; `semver 7.0.0–7.8.5` has a moderate ReDoS advisory in the transitive `app-builder-lib` tree.
- Web dependency audit: failed (`163387374776`): Monaco's dependency tree resolved DOMPurify `3.4.17`, affected by high-severity advisories (the audit reports affected versions through `3.4.18`).

This run checks the documentation programme branch based on the older main dependency baseline. It is not evidence that the security-remediation branches fail. It is also not evidence of an empty-job Actions scheduling failure: all five jobs materialized and completed.

#### Existing remediation branches inspected

- PR #639 (`a9f6cbe765d8ccdfa34a95628d8f74bd9a8e490a`) has API CI **8/8** and Security Scanning **5/5** recorded. Its current diff includes:
  - Desktop overrides for node-gyp 13.2+, tar 8.x, plist 5.0.1 and semver 7.8.6+.
  - Web direct/overridden DOMPurify 3.5.2 with lockfile update.
  - node-gyp 13.2+ native tar-stream layout detection and fail-closed regression tests.
  - **Desktop Release is still not present for this exact head**, so Linux/Windows/macOS packaging remains unverified. Confirm the effective resolved desktop tar version and rerun package audits/release on the final dependency-coherent head before treating this as cleared.
- PR #564 is the existing self-hosted Monaco/production-bundle sanitizer remediation base; PR #567 and dependent browser work are stacked on it. Preserve that dependency order rather than introducing another Monaco loader or sanitizer implementation.
- PR #602 and related NEXUS approval hardening branches also carry desktop transitive dependency overrides. Reconcile these branches with the dependency owner PRs (#626/#627 and the current #639 stack) before rebasing; do not assume a package override on one branch automatically reaches every dependent PR.
- PR #585 exact-head API CI, Security Scanning and API Container Build are recorded passed, but that validates approval transport only. Durable issuance, atomic cross-process one-use consumption, encrypted continuation and restart recovery remain separate requirements.

#### Updated decisions

1. Keep PR #640 documented as **not fully security-green**; do not rerun or waive its audit jobs without changing its dependency baseline.
2. Validate the effective resolved desktop dependency graph, not just the declared range: the observed high-severity tar finding is fixed only when the lock/install result is above the affected range.
3. Run Web and Desktop audits plus Desktop Release on the final combined dependency head, then refresh each dependent PR's exact-head evidence.
4. Keep NEXUS write-capable tools disabled until the durable approval-to-dispatch and restart-recovery acceptance gate passes.
5. Keep production database and traffic changes blocked; the production MongoDB issue still records an empty database, public network allowlist and unresolved canonical-target/readiness questions.


### Runtime dependency remediation and CI zero-job reproduction — 2026-12-30 19:00 UTC

PR #639's desktop dependency audit fix was tightened after inspecting the exact manifest on its feature branch:
- Previous root and `app-builder-lib` tar overrides were both `^8.1.6`; this semver range allowed vulnerable `tar 8.2.0` to resolve.
- Both overrides now require `^8.2.3`, which is beyond the audit's affected `<=8.2.0` range.
- Existing desktop `semver` overrides remain `^7.8.6`, beyond the audited affected range `7.0.0–7.8.5`.
- Added a Node test to `apps/desktop/tests/security.test.cjs` that asserts both root and nested override floors, preventing accidental regression.
- Updated PR #639 head: `c7deb249e55f596181a30f479e7ef1eee0b11805`.
- Earlier head `a9f6cbe765d8ccdfa34a95628d8f74bd9a8e490a` had API CI 8/8 and Security Scanning 5/5; the updated head has no completed validation yet.

#### Issue #269: current zero-job symptom reproduced

On exact head `c7deb249e55f596181a30f479e7ef1eee0b11805`, repeated Jobs API reads for the PR-event runs returned empty job lists while both runs remained pending:
- API CI run `52852286208`.
- Security Scanning run `52852286292`.

The same SHA also has push-event API CI `52852280242` and Security Scanning `52852280247` pending. This reproduces the historical zero-job symptom on the PR-event workflows, unlike the earlier #637–#640 sample. The findings were added to issue #269. No cancellation, rerun, workflow-policy change, branch-protection change or required-check weakening was performed. Preserve these run IDs and exact SHA for escalation if GitHub does not materialize jobs.

**Acceptance remains pending:** verify the effective installed tar and semver versions; complete API CI, Security Scanning and Linux/Windows/macOS Desktop Release on the updated exact head; do not infer success from declared package ranges or pending runs.


## Exact-head parallel programme refresh — 2026-12-30 19:08 Pacific

This refresh queries the current open PR head SHAs and their pull-request-event workflow runs. It supersedes older status snapshots only where the same PR/head is identified. These are branch checks, not mainline integration or production acceptance.

| PR | Workstream | Exact head | Current workflow evidence | Interpretation / next action |
|---|---|---|---|---|
| #640 | Programme coordination document | `7ce152a6fdd15f28598ee0447647b3a5ab1a987e` | Security Scanning run `52852373051`: 3/5 passed; Web and Desktop dependency audits failed. Desktop Release run `52852373049`: Windows, macOS and Linux package jobs failed at the node-gyp tar-v8 compatibility patch step; release publication skipped. | This programme branch is not green. Rebase/synchronize it onto the dependency-remediated base and rerun API CI, Security Scanning and Desktop Release on the new exact head. Do not waive audits or infer package success. |
| #641 | Hosted IDE optional-companion and responsive-layout fix | `34a4ccd018604fe004d2bc57c36106a6a4cbad1a` | API CI `52883446165`: passed. Security Scanning `52883446113`: passed. | Current head has these two green checks. No Desktop Release run was returned for this exact head. The separate Vite frontend preview was not available at the last recorded inspection; API preview is not frontend verification. Repeat phone/tablet/desktop and short-viewport browser acceptance when a frontend preview is available. |
| #642 | Holistic documentation audit | `f40f59b435243550cf3e2a5c2cc0ba7211093363` | API CI `52890011298`: passed. Security Scanning `52890011197`: passed. | Exact-head checks are green. The full 136-file semantic/source-to-code reconciliation is still explicitly open; inventory and text retrieval are not equivalent to semantic validation. |
| #638 | Public-only documentation library | Current PR remains stacked on #642; see current PR head before any further change. | Prior exact-head publication boundary, API CI and security checks are recorded passed; the latest base synchronization requires checks on the current head. | Keep public source allowlisted and private/internal content excluded. Private/internal storage is not provisioned. Recheck exact-head publication/API/security after any stack change; no public production publication. |
| #643 | MongoDB pool/readiness bounded waits | `893f05224cf3c00d187ac11f75958b143d8adc5f` | API CI `52885157706`, Security Scanning `52885157749`, API Container Build `52885157732`: all passed. | Exact-head code/security/container checks green. Still requires representative staging Atlas topology, pool saturation, load/latency and recovery acceptance; production remains NO-GO. |
| #585 | NEXUS trusted call-bound approval transport | `0183b20c33a75c38fce6983644790fb50d3833fe` | API CI `52886072518`, Security Scanning `52886072554`, API Container Build `52886072491`: all passed. | Transport seam only. Durable approval issuance, encrypted continuation, tenant/subject binding, atomic one-use dispatch consumption and restart-safe recovery remain incomplete. Write-capable tools remain disabled. |
| #634 | Companion persisted recovery-manifest validation | `e7cd57dd20b8d8d77725e2147fc9e960022c3406` | API CI `52872234470`, Security Scanning `52872234568`, API Container Build `52872234619`, Desktop Release `52872234513`: all passed. | Exact-head CI/security/container/desktop checks green; this does not replace end-to-end crash/restart and real-device acceptance. |
| #633 | IDE settings dialog keyboard focus trap | `3f7a896e89a816bd347b163584b653654f47edad` | API CI `52881461060`, Security Scanning `52881461061`, Desktop Release `52881461088`: all passed. | Exact-head checks green; retain keyboard/screen-reader and browser regression acceptance. |
| #632 | Repository-index symlink traversal regression | `da25e533180a382b35d4089189f1571bb110458c` | API CI `52872244364`, Security Scanning `52872244289`, API Container Build `52872244409`, Desktop Release `52872244613`: all passed. | Exact-head checks green; broader index quality, tenant isolation, deletion invalidation and performance acceptance remain open. |
| #630 | MAD malformed telemetry fail-closed handling | `913a80788775a13144a7f7facbdd6cc5e04787fc` | API CI `52709149487`, Security Scanning `52709149354`, API Container Build `52709149266`: all passed. | Focused slice green; continue dashboard/alerting, telemetry provenance and operator acceptance. |
| #629 | Repository-index bounded read limits | `e0e51bb1f095e07381aeb95e0386b5bea54f8532` | API CI `52649023365`, Security Scanning `52649023295`, API Container Build `52649023300`: all passed. | Focused slice green; full repository indexing acceptance remains open. |
| #627 | NEXUS semantic retrieval vector validation | `36c021560d38188a08652915ba59d95461eeca62` | API CI `52646767389`, Security Scanning `52646767348`, API Container Build `52646767318`, Desktop Release `52646767456`: all passed. | Focused slice green; validate retrieval relevance, provenance, stale-index behavior and tenant/cache isolation. |
| #625 | MCP strict JSON response media type | `8f1848d3e9267ea31e3f42ae50a8bba91c948c07` | API CI `52642250992`, Security Scanning `52642251015`, API Container Build `52642251016`, Desktop Release `52642251076`: all passed. | Focused slice green; full MCP OAuth, egress proxy, SSRF/redirect, tenant isolation and lifecycle acceptance remain open. |
| #551 | Functional collapsible workspace navigation | `c7166e153069f3283ad53be28c2c9e4a232cddad` | API CI `52598701849` and Security Scanning `52598701899`: passed. | API/security checks only are present in this head inventory; verify responsive browser journeys and desktop packaging after dependency-stack reconciliation. |
| #552 / #553 | Persistent editor text size and word-wrap | #552 `4e900fa2d5af3bc2818cb2ce01c741835dee9713`; #553 `c1b6e9e1a309e029094b9e26c063348a8ac59b26` | API CI and Security Scanning passed on each listed head. | Preference slices have green API/security checks; verify combined settings persistence, responsive editor behavior, keyboard accessibility and browser E2E on the integrated stack. |

### Cross-cutting priorities and safeguards

1. **Frontend responsiveness:** #641 addresses hosted companion visibility and compact/short-height layouts. The separate hosted frontend preview remains a blocker to live browser verification; do not substitute API preview or CI for frontend acceptance. Test actual 320/360/390 px phone widths, tablet widths, desktop widths, landscape, short viewport heights, zoom, keyboard-only navigation, focus restoration, and no hidden/overlapping workspace sections.
2. **Backend responsiveness:** #643 bounds MongoDB pool and readiness waits and tests liveness under a stalled readiness probe. Complete staging load, pool saturation, timeout/cancellation, health endpoint and recovery tests before production use.
3. **Documentation:** #642's inventory/retrieval and exact-head CI are useful controls, but semantic reconciliation of all 136 documents against current code, security boundaries, public/private separation, provider behavior and deployment evidence remains incomplete. Historical snapshots must remain labeled historical.
4. **NEXUS:** #585's call-bound transport checks are green, but do not enable writes. The end-to-end durable approval lifecycle and worker-dispatch/restart recovery gate remains closed.
5. **Desktop and companion:** #634 and #633 have exact-head API/security/container/desktop validation. Still require signed/notarized distribution, target-device acceptance, browser E2E, and real crash/restart recovery before release claims.
6. **Indexing, MCP and MAD:** keep extending the focused regression work into end-to-end acceptance for tenant boundaries, resource limits, stale/deleted data, telemetry correctness, egress controls and operator recovery.
7. **Integration:** synchronize dependency-coherent stacks and rerun checks after every base/head change. A green child PR on an older base does not validate its updated merge result.

No protected-main merge, production deployment, production traffic/database change, secret rotation, paid provisioning, or branch-protection bypass was performed by this refresh.
