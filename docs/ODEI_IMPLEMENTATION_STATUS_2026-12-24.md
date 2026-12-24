# ODEI Studio implementation status — 2026-12-24

**Product:** ODEI Studio, an African-built AI-native development operating system (AI-DOS), powered by ODEI AI.  
**Repository:** `helloinnovators1/odeistudio`  
**Audit state:** OPEN. **Production state:** NO-GO.  
**Status boundary:** This report distinguishes merged mainline foundations, open feature branches, CI evidence and external production acceptance. It does not count open PRs as implemented mainline capabilities.

## Executive summary

The proposed canonical logical inventory contains **30 modules: 4 built foundations, 25 partial and 1 planned**. “Built” means a merged foundation with baseline tests; it does not mean production-ready. The row-level evidence and acceptance gates are in [MODULE_CATALOG.md](MODULE_CATALOG.md).

The default-branch README and `docs/IMPLEMENTATION_STATUS.md` still contain older status snapshots. This PR branch now proposes to reconcile them: `README.md` links to the dated research and implementation reports and states the corrected 4/25/1 inventory; `docs/IMPLEMENTATION_STATUS.md` begins with a 2026-12-24 authoritative candidate and explicitly retains older snapshots as history. These corrections are not yet merged into `main`.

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
| M28 | Complete autonomous agent loop | Partial | Merged specialist execution, reviewer evidence and governed provider tool-calling foundations; complete owner-approved apply/verify/repair lifecycle and crash recovery remain open |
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
- NEXUS approval/dispatch safety: merged specialist execution/reviewer/tool-call increments #237, #238, #240, #241; open approval/dispatch safety #376, #375, #369, #364, #363, #359, #378, #379, #377, #357.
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

## Live repository reconciliation — 2026-12-24 follow-up

The default `main` branch README and `docs/IMPLEMENTATION_STATUS.md` still describe a 2026-11-29 / 2026-12-03 snapshot. The newer 2026-12-24 ecosystem research, 30-module catalogue and this report are on the open documentation PR #371 and are not yet integrated into `main`. Do not cite the newer branch snapshot as mainline state.

### Exact-head CI evidence checked during this follow-up

| PR | Scope | API CI | Security | Container | Desktop |
|---:|---|---|---|---|---|
| #381 | production smoke path | pass | pass | n/a | pass |
| #373 | node-gyp/tar desktop packaging | pass | pass | n/a | pass |
| #365 | web/desktop dependency remediation | pass | pass | pass | pass |
| #376 | durable governed approval store | pass | pass | pass | n/a |
| #371 | ecosystem docs reconciliation | queued | in progress | n/a | queued |

These results refer to the exact head SHAs queried on 2026-12-24, not merged status or production acceptance. PRs #381, #373, #365, #376 and #371 remain open in the observed repository state. PR #371 latest head at this check: `aa05a7f34ec576dab744861d0f62106043140071`.

### Additional open parallel work inventory

The repository currently exposes open work across production smoke routing (#381), Companion lease recovery (#380), recursive NEXUS schemas (#379), checkpoint canonicalization (#378), dispatch-binding tests (#377), durable approvals (#376), approval retry safety (#375/#369), desktop dependency compatibility (#373), MCP project scope (#370/#362/#361/#360), dependency remediation (#365), approval metadata (#364), governed argument canonicalization (#363), repository indexing (#354), and ecosystem documentation (#367/#371). This is a current observed subset of open PRs, not a complete branch inventory.

### Review guidance

- PR #379 adds bounded recursive tool-schema validation and negative tests; retain strict depth, object-property, array-bound and non-finite-number rejection.
- PR #380 adds finite/type-safe Companion lease timeout validation and process-termination recovery coverage; keep crash-release and cross-process contention tests.
- PR #370 adds organization/project scope configuration for read-only MCP grants; ensure the scope is enforced both when tools are exposed and again at invocation, with tests for same-org/different-project and different-org cases.
- PR #381 decouples the production smoke test from the hosting root and supports standalone or mounted ODEI paths; the smoke job is green at the queried exact head.
- PR #376 remains a foundation only. The live-dispatch, conversation-binding, real MongoDB concurrency and crash-reconciliation gaps recorded above remain release blockers.

### Merge discipline

All PRs listed above remain unmerged in the queried state. Passing CI is not a merge, and merge is not production acceptance. Reconcile dependency bases before merging stacked PRs; require exact-head checks on the final target branch and preserve independent review for authorization, worker and deployment changes.

### Follow-up source review: recursive tool-schema keyword parity

Review of PR #379's exact patch found an additional contract risk: the recursive validator checks supported types and several constraints but does not appear to reject unsupported schema keywords. A schema can therefore carry constraints such as `pattern` or `format` to the model while the local governed validator silently ignores those semantics. The PR review requests an explicit per-type keyword allowlist, rejection of unsupported keywords (or complete implementation), and bounded/type-compatible enum validation with tests that fail registration before tool exposure. This is a review finding on the open patch, not a claim that the change is merged.

### Additional portfolio-level in-flight items

The branch search also confirms dedicated typography work remains open: PR #314 establishes the global Google Fonts system and PR #315 extends font-token coverage to technical surfaces. These must be reconciled with the explicit ecosystem-wide Google Fonts requirement and verified across web, IDE, NEXUS, desktop, MAC/MAD and any shared design-system packages before being called complete. Both PRs were observed open/unmerged; their stacked base relationship must be preserved or deliberately reconciled.

PR #370's patch now enforces organization/project pairs at both tool exposure and invocation via a scope-capturing handler, with tests for mismatched organization and project. This is a stronger boundary than visibility filtering alone; still require final exact-head tests and review how caller identity is sourced from trusted request authorization context.

### Exact-head verification refresh — 2026-12-24

A subsequent workflow lookup for these PR head SHAs returned:

| PR | API CI | Security | Container |
|---:|---|---|---|
| #379 recursive tool schemas | pass | pass | pass |
| #370 MCP tenant/project grants | pass | pass | pass |
| #380 Companion lease recovery | pass | pass | pass |
| #314 global Google Fonts foundation | pass | pass | not returned |
| #315 technical-surface typography | pass | pass | not returned |

All five PRs remain open/unmerged. These checks do not resolve the source review findings or establish full product acceptance. PR #371's latest docs commit had no workflow runs returned in the subsequent lookup; its API, security and desktop checks must be triggered or observed on the final exact head before merge.

## Live reconciliation refresh — 2026-12-24 (latest queried state)

### Source-of-truth distinction

The default branch `main` still has the older `README.md` status dated 2026-11-29 and `docs/IMPLEMENTATION_STATUS.md` status dated 2026-12-03. This 2026-12-24 catalogue remains proposed on PR #371 and is not mainline. The open-PR inventory returned up to 70 recent open PRs in the connected repository; this is a bounded recent-PR view, not a claim that the repository has exactly 70 open PRs.

### Exact-head workflow refresh

| PR | Scope | Exact head | API CI | Security | Container / desktop |
|---:|---|---|---|---|---|
| #371 | ecosystem documentation | `961430f8333094ed015a8866191224791c62c80c` | pending | queued | Desktop queued |
| #376 | durable approval store | `2162994c87dbb868658cf371e4edd7a22a2885de` | pass | pass | Container pass |
| #377 | dispatch binding tests | `c5679eb7dcf6cb0f3937cdaa5b5b8987db839324` | pass | pass | Container pass |
| #378 | finite checkpoint values | `16c487dc8546354956a161d332ebeb63da744a40` | pass | pass | Container pass |
| #375 | approval retry safety | `2c19185fa7b6cbdc39f4576c126ebd6f32e2720d` | pass | pass | Container pass |
| #381 | smoke route independence | `3b29d193dcc4ffda155d1a915ca644b0761ea81e` | pass | pass | Desktop pass |
| #314 | global Google Fonts | `7f2f58982d7573b4b7066c4375ac5abaa028234f` | pass | pass | not returned |
| #315 | technical typography tokens | `f48f8f16d3f472ec5aad371abb4bf7be2ac46b03` | pass | pass | not returned |

All listed PRs remain open/unmerged in the latest metadata lookup. Results are exact-head workflow observations, not merge or production acceptance.

### NEXUS approval bridge: additional patch-level findings

PR #376 adds a Mongo-backed approval store and a recovery worker, but the inspected patch's approval binding contains organization, project, task, run, issuer, subject, tool and argument digest without a conversation identifier. Its added unit tests use fake collection/session implementations. They do not, by themselves, prove MongoDB replica-set transaction behavior or a cross-process atomic one-winner race.

The PR #377 patch adds a useful integration test for stale and mismatched execution-run bindings. However, that test explicitly skips when `MONGODB_TEST_URI` is not configured. A green workflow alone therefore does not prove that the real Mongo integration path ran; verify test logs/environment and record an executed replica-set result.

PR #375 improves retry handling around the approval consumer and serializes calls within one registry instance. That local lock is not a substitute for the durable MongoDB one-use transition across API processes. It also does not establish the live `run_nexus_agent` model-tool dispatch bridge.

Until the production call path is traced and those gates pass, write-capable model tools remain disabled. Expired in-flight approvals must remain in explicit reconciliation; do not blindly replay potentially completed side effects.

### Additional open PR work observed

The recent open PR list also includes #378 checkpoint canonicalization, #377 dispatch binding tests, #375/#369 approval retry safety, #373 desktop dependency compatibility, #370 MCP tenant/project grants, #365 dependency remediation, #364 approval metadata validation, #363 governed non-finite argument rejection, #362/#361/#360 MCP catalogue and capability hardening, #354 TypeScript repository indexing, and #314/#315 global typography. Older open PRs cover Companion journal integrity/recovery, repository indexing bounds, worker lifecycle, MAC deployment binding and MAD telemetry. This list is a triage index, not a statement that each branch has been independently reviewed in this pass.

### Immediate next acceptance gates

1. Trace the real NEXUS model-tool call path on the exact current branch and wire durable consume immediately before side effects; bind conversation identity.
2. Run real MongoDB replica-set concurrency, restart, cross-tenant and crash-after-side-effect reconciliation tests; prove the #377 integration suite did not skip.
3. Resolve #379 schema keyword parity before model exposure.
4. Validate MCP trusted caller identity source and revocation semantics, not just supplied scope strings.
5. Reconcile stacked PR bases and require final exact-head checks before merge.
6. Bring the canonical README, module catalogue and implementation status onto one reviewed mainline snapshot.
7. Keep production NO-GO until identity, secrets rotation, MongoDB restore, hardened workers, authenticated E2E, signed desktop, monitoring and rollback evidence are accepted.

## Additional exact-head triage — latest queried pass

### Security and MCP hardening

| PR | Change | API CI | Security | Container | Status |
|---:|---|---|---|---|---|
| #363 | Reject non-finite governed tool values | pass | pass | pass | open |
| #364 | Validate approval expiry and identifier metadata | pass | **fail** | pass | open; security remediation required |
| #360 | Require operator-owned read-only MCP grants | pass | pass | pass | open |
| #361 | Reject malformed/duplicate remote MCP catalogues | pass | pass | pass | open |
| #362 | Reject non-finite MCP schema constraints | pass | pass | pass | open |
| #354 | TypeScript compiler-based repository indexing | pass | pass | not returned | open |
| #355 | M28/M29 roadmap/specification | pass | **fail** | Desktop Release **fail** | open; reconcile with successor dependency fixes |
| #367 | Evidence-based remediation tracker | not returned | pass | not returned | open |

### Triage decisions

- #363 is a useful governed-tool numeric hardening patch; merge only after checking overlap with #364 and #379 and ensuring the recursive validator enforces the exact schema shown to the model.
- #364 has a failing Security Scanning workflow on its queried head. A review comment requests remediation and reconciliation with #363 rather than competing edits to the same registry file.
- #360–#362 provide a layered MCP improvement: operator-owned read-only grants, strict remote catalogue indexing and finite numeric schema constraints. These are still partial governance foundations, not proof of full MCP lifecycle security. Continue to require trusted caller identity, tenant/project authorization at invocation, revocation, remote schema drift handling and secret rotation.
- #354 adds a bounded TypeScript compiler-API indexer and tests, but is stacked on the desktop dependency remediation branch. Preserve that base chain and verify resource caps, path/symlink protections, compiler version behavior and actual NEXUS retrieval integration before calling repository intelligence complete.
- #355 has failing Security Scanning and Desktop Release workflows. Its M28/M29 content is a roadmap/specification, not the complete runtime agent loop. Its dependency changes overlap successor PRs #365/#373; a review comment requests reconciliation or explicit supersession.
- #367's tracker is documentation evidence, not runtime implementation.

No merge was performed. All statuses above are exact-head workflow observations from the queried commits.

## Follow-up deep review — durable approval, dispatch and validator acceptance

Exact-head workflow observations from the latest refresh:

| PR | Scope | Exact head | API CI | Security | Container |
|---:|---|---|---|---|---|
| #376 | Mongo-backed governed approval store and recovery | `2162994c87dbb868658cf371e4edd7a22a2885de` | pass | pass | pass |
| #377 | Stale/mismatched execution dispatch binding tests | `c5679eb7dcf6cb0f3937cdaa5b5b8987db839324` | pass | pass | pass |
| #379 | Recursive governed tool schema validation | `ee8ab72006eb88d2034006ba1d3ba123c25be6c0` | pass | pass | pass |
| #380 | Companion lease timeout and crash release | `027bb4571ce2e8ce966b429580c8f7da916856a6` | pass | pass | pass |
| #370 | MCP organization/project scope enforcement | `2fff2ea084475fefe72eb71362e295b719baf453` | pass | pass | pass |
| #381 | Hosting-root-independent smoke route | `3b29d193dcc4ffda155d1a915ca644b0761ea81e` | pass | pass | Desktop pass |

All remain open and unmerged in the queried metadata.

### Findings requiring resolution

1. **Approval-store binding gap:** #376's durable approval document binds organization, project, task, run, issuer, subject, tool and argument digest, but does not bind conversation_id. This must be included in both creation and atomic consumption, derived from authenticated server-side context.
2. **Live dispatcher gap:** #376 initializes the Mongo store and recovery worker, but the patch does not show the durable consumer integrated into the actual NEXUS model-tool dispatch loop. Store existence is not execution enforcement. Atomic consume must happen immediately before handler side effects, with finish/evidence persisted and uncertain outcomes fenced for operator reconciliation.
3. **MongoDB evidence gap:** #377's new integration test skips when MONGODB_TEST_URI is absent. The exact-head green API workflow does not prove the test executed. Require a CI replica-set service and fail the dedicated job if the variable is missing. Exercise approval race semantics with independent clients/processes.
4. **Schema semantic gap:** #379 recursively validates the supported value subset. Registration must reject every unsupported keyword recursively, so model-visible JSON Schema cannot promise constraints the dispatcher silently ignores. Require per-type allowlists, nested tests and strict numeric-bound types.
5. **MCP:** #370 scopes configured tools to explicit organization/project pairs at exposure and invocation. This is an important authorization layer, but caller identity must come from trusted authenticated context, and grants still need revocation, remote schema lifecycle and credential rotation.
6. **Companion:** #380's lease validation/crash-release tests pass at the queried head. This does not yet establish multi-file transactional patch application, durable before-images or recovery after partial writes.
7. **Release smoke:** #381 passes exact-head API, security and desktop workflows and makes the ODEI smoke route independent of the hosting root. This does not itself prove production frontend/API authentication or deployment readiness.

### Review actions posted

- PR #376: requested conversation binding, actual live dispatch integration and real Mongo replica-set race/crash tests. Comment ID `8023876299`.
- PR #377: requested a required non-skipping replica-set CI job and real approval-store concurrency testing. Comment ID `8023877158`.
- PR #379: requested recursive unsupported-keyword rejection and type-safe schema keyword validation. Comment ID `8023878062`.

### Merge and release decision

No merge or deployment was performed. Green exact-head checks are necessary but not sufficient for these security-critical modules. No write-capable NEXUS tool may be enabled until the durable approval path is demonstrably wired into the actual model-tool loop and the integration tests pass against a real MongoDB replica set.


## Repository verification refresh — 2026-12-24, 22:44 UTC

### Documentation PR exact-head state

PR #371 remains open and draft, targeting main. Its latest observed head is `334b90918e878f55b006d31c476f1567941ff361`. Exact-head workflow lookup returned:
- API CI: in progress
- Security Scanning: in progress
- Desktop Release: queued

Do not describe this revision as green, merged, or production accepted. The report itself is on this unmerged documentation branch.

### Current open-PR inventory refresh

The connected repository search returned 70 recent open PRs, sorted by update time. This is a bounded result set, not a complete count of every open PR or branch. The latest work spans the documentation catalogue, NEXUS approvals and schema validation, Companion journaling/leases, repository indexing, MCP authorization, ODID, MAC deployment, MAD telemetry, Google Fonts, desktop dependency remediation, responsive UI and CI smoke routing.

The exact observed open PR list and dependency relationships should be refreshed before any merge. Do not infer that older PRs are superseded merely because a newer PR has a similar title.

### Additional source-review action: PR #379

A follow-up top-level review comment was posted on PR #379 (comment ID `8023920871`). It requests recursive rejection of unsupported JSON Schema keywords (or full implementation), tests for pattern/format/composition/default and unknown nested keywords, registration-time failure before model exposure, and type-compatible enum/bound validation. This is an acceptance request, not a code fix; PR #379 remains open.

### Current mainline/documentation divergence

The default-branch `docs/IMPLEMENTATION_STATUS.md` still reports the 2026-12-03 / 2026-11-29 snapshot and counts 4 built, 23 partial, 3 planned. The updated 30-row 4/25/1 inventory and 25-domain global research are still proposed on PR #371. Do not present the proposed count as the current mainline count until the PR is merged and the mainline files are reconciled.

### Critical implementation boundary

PR #376's durable approval store remains a persistence/recovery foundation, not proof of enforcement in the live model-tool dispatch path. The initial patch omitted conversation binding; a later follow-up added required server-supplied `conversation_id` to creation, validation, persistence and the atomic consume predicate. Core store tests still use fake Mongo collection/session implementations. PR #377's Mongo integration test can skip when `MONGODB_TEST_URI` is absent. No write-capable NEXUS tools may be enabled until the actual dispatch bridge, server-derived conversation binding, real replica-set one-winner concurrency, crash/restart reconciliation and independent verification are demonstrated.

No merge, deployment, production database mutation, secret rotation or production acceptance was performed in this refresh.


## Runtime remediation patch — governed schema keyword enforcement

A focused code change was committed to the existing PR #379 head branch `fix/nexus-recursive-tool-schema-validation-20261223`:

- Service commit: `7b7faa65013e18b10fd5ffb0108c1d46da95816e`.
- Regression-test commit: `7f705b2f7b83f72e412a45827110c3059fad5da8`.
- Changed `apps/api/odei_api/services/governed_tool_registry.py` and `apps/api/tests/test_governed_tool_registry.py`.
- Added per-type keyword allowlists, root-schema keyword rejection, bounded non-empty enum validation, enum type compatibility and duplicate rejection.
- Added registration-time tests for unsupported root, nested object, array-item and scalar keywords, and invalid enum values.

This is a proposed fix on an unmerged PR branch, not a verified passing change. The connector returned no workflow runs for exact head `7f705b2f7b83f72e412a45827110c3059fad5da8`; tests have not been run in this session. Review for compatibility with all registered tool schemas and execute the full API/security suite before merge.

This patch does not fix durable approval-to-live-dispatch integration, conversation binding, MongoDB replica-set concurrency or production readiness.


## Additional runtime remediation — 2026-12-24

### PR #376: durable approval conversation binding

Source review identified that the approval store bound organization, project, task, run, actor, tool and argument digest but did not bind the approval to a conversation. This is now addressed on the PR #376 branch:

- `9aff92eb556cf29f741cf292516e35e541d8fde9`: add required, validated `conversation_id` to the approval binding and persisted document.
- `83f3da2d70f055095c00bae815c458c2730f9515`: add a regression test rejecting consumption from another conversation.
- `a538bcd15777e9b46b70c8c37c67f0b776df4a29`: ensure the consume method requires conversation_id, validates it and includes it in the atomic MongoDB match predicate.

The current PR #376 head is `a538bcd15777e9b46b70c8c37c67f0b776df4a29`. No workflow runs were returned for that exact head at audit time. This patch is committed but not test-verified.

A review comment was posted (ID `8024007137`) documenting the change and remaining blockers.

### PR #379: recursive governed schema enforcement

The current exact head remains `7f705b2f7b83f72e412a45827110c3059fad5da8`. Latest workflow lookup:
- API CI: in progress (run 11812).
- Security Scanning: in progress (run 13390).
- API Container Build: completed successfully (run 3650).

The passing container build does not establish that API tests or security scanning passed. The schema changes remain unmerged pending exact-head checks and review.

### Live-dispatch integration remains unproven

The approval-store PR adds the persistence service and recovery worker, but source inspection of its `main.py` patch does not show the service being connected to the actual `run_nexus_agent` model-tool loop. Default-branch code search also returned no matching live dispatcher integration. This is a critical gap: persistence alone does not enforce approval at the point of side effect.

The current approval-store tests use fake collection/session implementations. A true MongoDB replica-set job is still required to demonstrate transaction semantics and concurrent one-winner consumption across processes. Conversation identity must be sourced from trusted server-side conversation state, not a model argument.

### Explicit status

These changes are committed to existing unmerged PR branches. No test result is inferred from a commit, no PR was merged, and no production deployment or write-capability enablement occurred.


## Global research refresh — long-horizon agents and safety (2026-12-24)

This refresh adds recent benchmark and security findings to the 25-domain research map. It does not change the architecture decision to keep ODEI's MongoDB-backed task, tenancy, approval, worker and audit foundations rather than introducing a competing orchestration framework.

### Long-horizon software engineering evaluation

- **Long-Horizon Software Engineering Agents: From Tasks to Projects (2026 survey):** emphasizes that real repositories accumulate changes and constraints across sequential tasks; isolated issue success does not establish the ability to maintain a project over time. Reference: https://longhorizonswe.github.io/
- **NL2Repo-Bench (ICML 2026):** evaluates generating installable repositories from a natural-language specification and empty workspace. The paper reports that long-horizon repository generation remains difficult, with even strong systems averaging around 40% test pass rates. Reference: https://proceedings.mlr.press/v306/ding26j.html
- **E2E-SWE (2026):** evaluates complete repository construction across 186 tasks and 11 languages, with hidden tests and implementation-independent specifications. Reference: https://arxiv.org/abs/2609.38335
- **DeepSWE (2026):** uses original long-horizon engineering tasks and independent verifiers to reduce benchmark leakage and test-specific overfitting. Reference: https://arxiv.org/abs/2607.07946
- **SWE-STEP-Full:** evaluates sequential software evolution across PR sequences, highlighting that isolated PR evaluation can overestimate sustained agent capability. Reference: https://openreview.net/pdf?id=2uZt7hmbhd

**ODEI consequence:** build an evaluation harness that measures not just patch acceptance, but sequential change safety, repository health, regressions, recovery, maintainability, and whether previous agent changes remain correct under later tasks. Every NEXUS task should preserve evidence and provenance across the project lifecycle.

### Agent and MCP security research

- **OWASP AI Agent Security Cheat Sheet:** recommends least privilege, external authorization middleware, exact action-bound approvals, replay prevention, risk-tiered autonomy, fail-closed behavior, and adversarial testing. Reference: https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- **OWASP MCP Security Cheat Sheet:** highlights tool poisoning, rug-pull changes to tool definitions, untrusted tool outputs, consent before server installation, and execution-time policy checks. Reference: https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet
- **OWASP AI Agent and MCP Security guidance:** recommends independent agent identities, scoped short-lived credentials, OS-level isolation, network egress controls and approval at irreversible action boundaries. Reference: https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/

**ODEI consequence:** keep model planning separate from authorization and execution. Pin and review tool schemas, enforce policy outside model context, bind approvals to actor/conversation/tool/target/normalized arguments/expiry, prevent replay, restrict network egress, and make every high-impact action auditable and recoverable.

### Research-to-module traceability

| Research finding | ODEI modules | Required engineering evidence |
|---|---|---|
| Sequential project evolution | M06, M13, M14, M17, M28 | Multi-task benchmark trajectories, regression and repository-health reports |
| Whole-repository construction | M05, M13, M28, M29 | Clean-room build, install, hidden tests and reproducible artifacts |
| Independent verification | M10, M11, M14, M26 | Verifier independent of the agent; test and policy evidence |
| Exact action authorization | M08, M10, M22, M28 | Actor/conversation/scope/argument-bound one-use approvals |
| Tool poisoning and schema rug pulls | M08, M22, M26 | Schema pinning, change review, tool-output provenance and revocation |
| Long-running recovery | M09, M14, M16, M17, M28 | Process-kill/restart tests, fenced workers and no unsafe replay |
| Isolation and egress control | M15, M16, M20, M30 | Hostile-code tests, network policy tests and credential absence |

### Research completeness boundary

The 25-domain catalogue is the ecosystem's research taxonomy, not a claim that every vendor, model, benchmark or open-source project has been exhaustively tested. Before selecting or replacing providers, evaluate model quality, latency, cost, data residency, tool-call reliability, context limits, and task-specific outcomes against ODEI's own workloads. Benchmarks are signals, not proof of production capability.


## Exact-head CI refresh — 2026-12-24

- PR #379 exact head `7f705b2f7b83f72e412a45827110c3059fad5da8`: API CI run 11812, Security Scanning run 13390, and API Container Build run 3650 have all completed successfully. This is positive evidence for that exact schema-validation branch head; it does not establish compatibility with every future merge base or prove the separate durable-approval live-dispatch gate.
- PR #376 exact head `a538bcd15777e9b46b70c8c37c67f0b776df4a29`: no pull-request workflow runs were returned at refresh time. The conversation-binding patch is therefore still not CI-verified.
- The documentation branch has advanced with the research refresh commit `b7a5c336a69c5dd6adfdd3efd04758be505b6c6b`; no workflow runs were returned for that exact documentation commit at refresh time.
- PR #376 and #379 remain open and draft. No merge or deployment was performed.

### Additional integration warning

The governed registry's existing `ToolApproval` object and constructor still express organization/project/actor/tool/argument binding without a conversation field. The durable store now requires conversation binding, but the two abstractions are not yet proven to be connected. Do not treat the store-level conversation fix as end-to-end conversation binding until the dispatcher and trusted API/UI approval issuance both pass the same conversation ID from authenticated server state.


## Further engineering and research refresh

### Approval binding aligned across store and registry

The schema-validation feature branch now carries conversation binding in both sides of the approval boundary:

- `ToolApproval` carries `conversation_id`.
- `GovernedToolRegistry` requires and validates the conversation identifier and compares it to the approval before dispatch.
- The registry audit event includes the conversation identifier.
- `MongoGovernedToolApprovalStore.create` persists the conversation identifier.
- `MongoGovernedToolApprovalStore.consume` requires it and includes it in the atomic MongoDB match predicate.
- Regression tests cover cross-conversation approval rejection in both the registry and persistence store, plus malformed conversation identifiers.

Commits on PR #379 branch:
- `5ade96aff2f7dd86f892e54893177da6323dd9d8` — registry binding.
- `f311af2ab2fd656f64f40b0d1ad522aa797d1a71` — initial registry test alignment.
- `2d584de0aed1bb91629c9f4f1149776524a8efb1` — persistence binding.
- `d2ec4fde3dfb22495746fce3007f6730e532a8dd` — store regression test.
- `5ea9b090a63b391e1c7ae9994cd63785021b91b8` — require conversation during consume.
- `2267c4b5d750f88c69fb4a74b4e3c4b50432f56d` — fix remaining registry test constructors.
- `9b56f8dc4fb5bfb192eef77ada206f4311b67f0b` — cross-conversation registry test.
- `1400e41913e83498a50c9d0364da459746272c2a` — align conversation ID validation with persistence.
- `fac97e048c65159424f78d36e87bfe065af106c6` — malformed conversation identifier regression tests.

Exact latest PR #379 head: `fac97e048c65159424f78d36e87bfe065af106c6`. API CI run 11834 and Security Scanning run 13416 are pending at this refresh. The earlier passing runs were for the earlier schema-only head and must not be represented as passing for this newer head.

**Remaining integration boundary:** this change aligns the registry and persistence abstractions, but does not establish that the live NEXUS model-tool dispatcher or trusted API/UI approval issuance supplies the authenticated conversation ID. No write-capable tool should be enabled until that end-to-end integration is implemented and tested.

### Additional benchmark research

- **SWE-Bench Pro V2 (September 2026):** refreshes repository-level engineering tasks, removes invalid/inconsistent instances, restricts agent network access to the model endpoint, and re-grades patches in pristine environments. The authors also document residual verifier trust boundaries. References: https://labs.scale.com/leaderboard/swe_bench_pro_public_v2 and https://arxiv.org/abs/2610.24206
- **SWE-Bench Pro Verified (September 2026):** studies reward hacking and task-quality defects and reports that unverified benchmark scores can overstate agent capability. Reference: https://arxiv.org/abs/2609.08149
- **Multi-step SWE (2026):** evaluates dependent sequences of 5–15 engineering tasks on a codebase that carries forward each previous change. Reference: https://multistepswe.com/paper.pdf

**ODEI consequence:** add sequential task-chain evaluations to NEXUS, preserve prior patch provenance, run hidden tests in pristine isolated environments, and independently inspect both the patch and the test harness. Do not use a single benchmark score as a production readiness metric.


### Dispatcher integration contract still blocks end-to-end approval

Source inspection found a further interface mismatch that must be resolved deliberately: `GovernedToolRegistry.execute` and its `approval_consumer` callback are synchronous, while `MongoGovernedToolApprovalStore.consume` is asynchronous and uses an async MongoDB session/transaction. Passing the async store method directly as the callback would not perform the awaited atomic consume and must not be attempted.

The implementation needs an explicit async dispatch boundary (or a carefully designed, tested adapter that does not deadlock or bypass the running event loop), with the trusted API/UI supplying server-derived organization, project, conversation, task, run and actor identities. The same boundary must record durable start/completion/failure evidence and handle uncertain side effects without replay. This is a source-level blocker, not a passing integration.

PR #379 latest head `fac97e048c65159424f78d36e87bfe065af106c6` currently has API CI run 11834 queued and Security Scanning run 13416 pending. No result is inferred until both finish.


## Global research and parallel workstream refresh — 2026-12-24

### New long-horizon agent research

- **Long-Horizon Software Engineering Agents: From Tasks to Projects (2026 survey):** explains why isolated issue resolution is a poor proxy for a coding agent maintaining and evolving a repository over time. It emphasizes accumulated project state, task dependencies, memory, coordination, verification and recovery. https://longhorizonswe.github.io/
- **Multi-step SWE (November 2026):** 69 task chains, each containing 5–15 dependent software-engineering tasks on a continuously evolving codebase. The paper reports that the strongest evaluated model solved 18.5% of the benchmark, illustrating how difficult persistent project work remains. https://arxiv.org/abs/2611.07166
- **RoadmapBench (May 2026):** evaluates substantial multi-file, multi-version software evolution rather than isolated fixes. https://arxiv.org/abs/2605.15846
- **DeepSWE (July 2026):** uses original long-horizon tasks and independently authored verifiers to reduce leakage and inherited-test bias. https://arxiv.org/abs/2607.07946
- **SWE-Bench Pro V2 (September 2026):** uses a network-restricted agent phase and re-grades changes in pristine environments. Its methodology demonstrates why a clean evaluator and control over external network access matter. https://labs.scale.com/leaderboard/swe_bench_pro_public_v2 and https://arxiv.org/abs/2610.24206

### Updated security guidance

- **OWASP AI Agent Security Cheat Sheet:** requires execution-side authorization outside model context, exact-action approval binding, atomic consumption immediately before execution, least privilege, replay protection, risk-tiered human approval and fail-closed behavior. https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- **OWASP MCP Security Cheat Sheet:** recommends execution-time authorization, tool-definition integrity/pinning, consent for installation and definition changes, untrusted tool-output handling, OAuth audience checks, redirect/egress controls and central auditing. https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet

**Updated design consequences for ODEI:** retain a durable project state across task chains; store verifiable task/patch/evidence provenance; run independent checks in clean, isolated environments; restrict agent network access; pin tool schemas; and require the execution service—not the model—to enforce approvals and tenant scope.

### Parallel PR evidence refresh

These are open draft branches, not merged mainline capabilities. CI evidence is tied to the exact head listed.

| PR | Latest head | Exact-head evidence observed | Remaining acceptance |
|---|---|---|---|
| #370 MCP tenant/project grants | `2fff2ea084475fefe72eb71362e295b719baf453` | API CI 11743 and Security Scanning 13269 passed | Egress firewall/DNS-rebinding controls, dynamic grant lifecycle, production operator config |
| #380 Companion lease | `027bb4571ce2e8ce966b429580c8f7da916856a6` | API CI 11779 and Security Scanning 13323 passed | Full transaction fault matrix, recovery and conflict acceptance |
| #314 Google Fonts foundation | `7f2f58982d7573b4b7066c4375ac5abaa028234f` | API CI 10978 and Security Scanning runs 11847/11853 passed | Merge-base/release compatibility and full product-surface visual review |
| #315 typography coverage | `f48f8f16d3f472ec5aad371abb4bf7be2ac46b03` | API CI 10982 and Security Scanning 11856 passed | Full module inventory coverage and fallback/accessibility acceptance |
| #377 dispatch binding tests | `c5679eb7dcf6cb0f3937cdaa5b5b8987db839324` | Security Scanning 13247 passed | Non-skipping MongoDB replica-set CI and API CI |
| #375 approval retry safety | `2c19185fa7b6cbdc39f4576c126ebd6f32e2720d` | API CI 11700 and Security Scanning 13168/13172 passed | Cross-process durable authorization and dispatcher integration |
| #381 standalone smoke route | `3b29d193dcc4ffda155d1a915ca644b0761ea81e` | API CI 11789 and Security Scanning 13339 passed | Actual deployment/root-path smoke acceptance |
| #365 dependency remediation | `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6` | API CI 11618 and Security Scanning runs 12999/13021/13051/13166 passed | Reconcile all dependent PRs and verify final lockfiles |
| #373 desktop node-gyp/tar compatibility | `250f69e86f57a998c679a10148f26cfb6c8e08c9` | API CI 11693 and Security Scanning 13152 passed | Native Windows/macOS/Linux package builds and signed release |

PR #379 remains open/draft at `fac97e048c65159424f78d36e87bfe065af106c6`; API CI 11834 and Security Scanning 13416 were queued at the latest refresh. Earlier passing runs do not apply to this head. PR #376 remains open/draft at `a538bcd15777e9b46b70c8c37c67f0b776df4a29`, with no exact-head pull-request workflow runs returned.

### MCP tenant authorization source review

PR #370's inspection route invokes project authorization using the authenticated principal before exposing MCP tools. The gateway then captures the organization/project pair in the tool handler and rechecks it at invocation. Its current deployment-owned configuration is a static read-only allowlist, not a complete dynamic grant/revocation service. DNS and network egress enforcement remains an external deployment requirement; hostname parsing alone cannot prevent a permitted public hostname from resolving to a private address later.

### Companion lease acceptance boundary

PR #380 adds finite numeric timeout validation and a spawned-process termination test showing the SQLite OS lock can be acquired again after the holder process exits. This is useful lease evidence, but it does not establish full multi-file journal recovery, native Windows/POSIX parity, or fault injection at every write/rename/fsync boundary.

### Typography acceptance boundary

PRs #314/#315 establish shared Google Fonts tokens and expand technical monospace coverage, including an E2E test for operation when Google Fonts are unavailable. They remain unmerged; the ecosystem-wide requirement is not complete until every web, IDE, NEXUS, desktop, MAC and MAD surface is checked on the final merge base.

### Release operations note

A Vercel bot comment on PR #370 recorded the API deployment quota error `api-deployments-free-per-day` on 2026-12-23. No release should be forced through that limit. Continue repo/CI validation and wait for the available deployment allowance; this is not evidence of a successful deployment.


### Documentation branch CI status

The latest documentation commit is `707388e5ef5a3ba3e2f43ff666ff94e60c07b9b9`. Security Scanning run 13422 was pending at the time of this refresh. No successful result is claimed for that exact documentation head yet.


## Latest repository reconciliation

PR #377 is now green at exact head `c5679eb7dcf6cb0f3937cdaa5b5b8987db839324`: API CI 11730, API Container Build 3635 and Security Scanning 13248 passed. Its PR record reports 34/34 MongoDB 7.0 replica-set integration tests passing. This supersedes earlier wording that the replica-set job was still pending. It does not establish durable approval-store integration into live NEXUS dispatch.

PR #376 head `a538bcd15777e9b46b70c8c37c67f0b776df4a29`: API CI queued; API Container Build 3652 and Security Scanning 13397 passed. PR #379 head `fac97e048c65159424f78d36e87bfe065af106c6`: API CI 11835, API Container Build 3657 and Security Scanning 13417 pending. No green claim applies to that latest head.

PR #364 security failure was inspected from job logs: desktop and web dependency audit jobs failed on inherited vulnerable dependency trees (DOMPurify and desktop plist/semver); Python audit, CodeQL and secret scanning passed. PR #365 has a separate dependency-remediation branch with exact-head API, security, container and desktop checks passing, but it remains unmerged. Reconcile branch bases before attributing those fixes to #364.

Source review of the PR #376 live route confirms it constructs GovernedToolRegistry without an approval_consumer, registers currently exposed workspace/MCP tools with approval_required=False, and calls run_nexus_agent in a worker thread. The registry consumer is synchronous; MongoGovernedToolApprovalStore.consume is asynchronous and transactional. The model runtime calls execute(name, arguments) without a trusted approval object. A simple callback bridge is insufficient because trusted approval issuance, approval inbox handoff and continuation/resume are also absent. Keep write-capable tools disabled until the complete lifecycle is integrated and tested.


## Global research expansion and acceptance mapping

### Long-horizon software engineering

- RoadmapBench (May 2026) evaluates 115 real software upgrade tasks across 17 repositories and five languages. The median reference change spans roughly 3,700 lines and 51 files. Use it as a model for multi-target roadmap decomposition and partial-credit verification: https://arxiv.org/abs/2605.15846
- Multi-step SWE (November 2026) evaluates 69 chains of 5–15 dependent tasks on evolving codebases. Its reported strongest model solve rate is 18.5%, underscoring that repeated modifications and accumulated design debt are much harder than isolated issues: https://arxiv.org/abs/2611.07166
- Long-Horizon Software Engineering Agents survey (2026) frames the shift from independent tasks to project state that accumulates across agent changes: https://longhorizonswe.github.io/
- SWE-Bench Pro V2 uses network-restricted agent execution, task correction, pristine re-grading and verifier checks. ODEI should adopt clean-room evaluation, restricted external network access and independent verification rather than trust agent-reported test outcomes: https://labs.scale.com/leaderboard/swe_bench_pro_public_v2

### Agent and MCP security

- OWASP AI Agent Security Cheat Sheet: external execution-side authorization, least privilege, explicit high-impact approvals, exact-action binding, replay protection, step-up authentication, fail-closed execution, bounded retries/costs and adversarial tests: https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- OWASP MCP Security Cheat Sheet: pin and revalidate tool definitions, treat descriptions/results as untrusted, validate OAuth audience and request Origin, restrict redirects and egress, and centrally audit tool invocation: https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet
- OWASP DevSecOps AI Agent and MCP guidance: least agency, trusted policy boundaries and risk-based autonomy: https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/

### ODEI architecture decisions from the research

1. Preserve the ODEI MongoDB-backed task/event model, tenant authorization, approval services, execution workers, Companion protocol and audit evidence. Reuse proven patterns; do not add a competing orchestration framework.
2. Treat model plans, retrieved files, MCP descriptions and tool outputs as untrusted data. Authorization is decided by trusted API/execution services.
3. Bind consequential approvals to authenticated actor, organization, project, conversation, task, run, exact tool, canonical arguments digest, expiry and one-use claim.
4. Keep approval issuance, continuation/resume, async dispatch, side-effect verification and terminal evidence as one lifecycle; no isolated store or UI approval prompt is sufficient.
5. Evaluate NEXUS on multi-step task chains, independent hidden tests, pristine workspaces, network restrictions, bounded repair and recovery after worker restart.
6. Treat indexing, Companion writes, MAC deployments and project deletion as lifecycle-sensitive operations requiring explicit tenant fences, crash recovery and auditable receipts.
7. Keep local and cloud model/provider routing interchangeable without leaking secrets or widening permissions on fallback.
8. Require privacy/consent, retention, deletion propagation, usage/cost bounds, accessible responsive UX and signed desktop supply-chain evidence across the ecosystem.

### Remaining acceptance work by parallel lane

- NEXUS: connect trusted approval issuance and inbox/resume to the live model loop; design async consume boundary; persist dispatch intent and result evidence; test crashes before/after side effects and ambiguous acknowledgements.
- Companion: complete transaction journal fault matrix, before-image restore, external-edit conflicts, durable idempotent receipts, path/case/symlink/hard-link/reparse protections and Windows/POSIX parity.
- Repository intelligence: compiler-backed indexing for supported languages, same-byte hash/parse provenance, bounded query inputs, incremental invalidation, tenant-scoped retrieval and deletion propagation.
- MCP: operator grant lifecycle, server identity and schema hash pinning, revocation, OAuth audience/Origin validation and DNS/redirect-aware egress controls.
- Execution: OCI isolation, network/secret boundaries, worker fencing, bounded queues, worktree isolation and restart recovery.
- MAC/MAD: authenticated operator RBAC, provider adapter capability discovery, deployment state reconciliation, evidence-backed rollback/MTTR and incident audit.
- IDE/Desktop: responsive IDE and NEXUS experiences, explicit file/folder consent, signed companion distribution, native platform acceptance and authenticated browser E2E/accessibility.
- Quality/release: benchmark task trajectories, hidden independent verifiers, SBOM/provenance, reproducible builds, branch protection, restore and rollback drills.
- Design system: Google Fonts and shared tokens verified across all web, IDE, NEXUS, desktop, MAC and MAD surfaces with offline fallback and accessibility.



### Exact-head workflow refresh after documentation update

- PR #376 exact head `a538bcd15777e9b46b70c8c37c67f0b776df4a29`: API CI 11818, API Container Build 3652 and Security Scanning 13397 all completed successfully. This validates the approval-store branch's CI, not live dispatcher integration.
- PR #377 exact head `c5679eb7dcf6cb0f3937cdaa5b5b8987db839324`: API CI 11730, API Container Build 3635 and Security Scanning 13248 all completed successfully; its PR evidence reports 34/34 MongoDB 7.0 replica-set integration tests.
- PR #379 exact head `fac97e048c65159424f78d36e87bfe065af106c6`: API Container Build 3657 completed successfully; API CI 11835 and Security Scanning 13417 were still in progress at this refresh.
- Documentation PR #371 was updated at commit `20e21a13a337907b4201dfc39e50fb2e8888d2a3`; no pull_request-triggered workflow runs were returned for that exact commit. Do not claim the documentation update is CI-verified.


## Latest continuation audit — 2026-12-24

### Exact-head status refresh

| PR | Area | Exact-head result observed | Current interpretation |
|---|---|---|---|
| #376 | Durable governed approvals | API CI, API Container Build and Security Scanning passed | Store branch is green; live model-tool dispatch integration remains incomplete |
| #377 | Execution dispatch binding | API CI, API Container Build and Security Scanning passed | PR reports 34/34 MongoDB 7.0 replica-set integration tests; retain broader fault-injection backlog |
| #379 | Recursive governed schemas | Previous head API CI failed; container and security passed | Failure traced to required conversation_id propagation and stale runtime test constructor; corrective commits added, new exact-head workflows queued |
| #370 | MCP tenant/project grants | API CI, API Container Build and Security Scanning passed | Static operator-owned read-only scope enforcement; dynamic grant lifecycle and network egress controls remain |
| #380 | Companion lease hardening | API CI, API Container Build and Security Scanning passed | Lease timeout and process-crash release slice; not full transaction journal acceptance |
| #371 | Ecosystem catalogue | API CI in progress, Security Scanning pending, Desktop Release queued | Latest documentation head is not yet validated |
| #367 | Research/remediation tracker | Security Scanning passed | Documentation and research branch remains open |
| #200 | Project lifecycle/deletion | API CI, API Container Build, Security Scanning and Desktop Release passed | Broad lifecycle stack; deletion drain, cross-resource ordering and crash recovery still require full acceptance |
| #354 | TypeScript repository indexing | API CI and Security Scanning passed | Compiler-backed TypeScript indexer slice; no claim of complete multi-language semantic index |
| #296 | Durable NEXUS worker stop/resume | API CI, API Container Build and Security Scanning passed | Worker fencing/stop acknowledgement slice; complete approval/execution/verification lifecycle remains |
| #357 | Atomic one-use approval concurrency | API CI, API Container Build and Security Scanning passed | Real MongoDB competing-consumer test slice; not proof of end-to-end live tool approval |
| #264 | MAC deployment readiness | API CI, API Container Build, Security Scanning and Desktop Release passed | Credentialless readiness/provider control-plane foundation; production provider integrations and operator acceptance remain |
| #191 | MAD rollback telemetry/workspace watcher | API CI, API Container Build, Security Scanning and Desktop Release passed | Telemetry/watcher foundation; production SLOs, alerting and rollback reconciliation remain |
| #277 | Image quarantine verification | API CI, API Container Build and Security Scanning passed | Quarantine/clean-promotion pipeline slice; end-to-end multimodal acceptance remains |
| #279 | Usage metering | No exact-head workflow runs returned | CI evidence must be produced before acceptance |
| #280 | Provider cancellation | No exact-head workflow runs returned | CI evidence must be produced before acceptance |
| #381 | Standalone ODEI smoke route | API CI, Security Scanning and Desktop Release passed | Removes Zuri OS host-root coupling; does not prove live production deployment |

All entries remain open/draft/unmerged in this audit snapshot. A green exact-head workflow validates only the code and tests on that head; it does not establish merge, production readiness or completion of adjacent capabilities.

### PR #379 failure analysis and corrective commits

The failing API CI run on previous head fac97e048c65159424f78d36e87bfe065af106c6 failed across Linux/Windows and Python 3.10/3.12. The test log identified:
- The authenticated inspection route constructed GovernedToolRegistry without the now-required trusted conversation_id, causing the route test to receive NEXUS_INSPECTION_UNAVAILABLE.
- The runtime registry test fixture also omitted conversation_id.
- The invalid-conversation scope check was combined with generic scope validation, so the expected conversation_id-specific validation error was not emitted.

Corrective changes committed to PR #379:
- b694f4c700305e5816bff953abd67563fbaeb0ba — split conversation validation from generic actor/resource validation.
- 3e28c4272e413768169bbc9eb4bf7a2f1e4d58ed — pass the trusted route conversation ID into the governed registry.
- bf3bef0006de7e06e767284965d4a50fb0671e80 — update the runtime test fixture with a valid conversation ID.

The new exact-head API CI, API Container Build and Security Scanning workflows were queued at the time of this report update. Do not call this fix verified until those workflows complete successfully.

### Live authorization architecture boundary remains

The durable approval store and conversation binding do not yet equal an integrated authorization-to-execution lifecycle. Trusted approval issuance, approval inbox/resume handoff, async durable consumption at the actual model-tool dispatch boundary, side-effect outcome reconciliation and independent terminal verification must be joined. No write-capable tool is to be enabled before those gates pass.

### Whole-ecosystem parallel backlog

1. Identity and tenancy (M02–M03): issuer/audience/JWKS rotation, principal propagation, tenant/project resource fencing and operator recovery.
2. IDE and NEXUS experience (M05–M06, M29): responsive IDE, streaming/history/queueing/steering, settings, plan/agent/debug modes, CLI and background agent lifecycle.
3. Conversations/context/tools (M07–M08): persistent history, safe file references, bounded context, source provenance, context deletion and tenant-safe retrieval.
4. Task and agent lifecycle (M09–M10, M14, M28): durable task graph, approval issuance, one-use dispatch, continuation, cancellation, recovery, verification and bounded repair.
5. Patch and Companion (M04, M11–M12): immutable proposals, base-hash conflict detection, transactional apply, journal recovery, before-images and rollback receipts.
6. Repository intelligence (M13): TypeScript compiler index plus supported-language adapters, incremental invalidation, deletion propagation, tenant isolation and query budgets.
7. Execution and parallelism (M15–M17): OCI sandbox, network/secret restrictions, resource budgets, worker fencing, isolated worktrees and restart recovery.
8. MAC/MAD (M18–M21): operator RBAC, provider capability discovery, credential vault lifecycle, immutable deployment revisions, telemetry, SLOs and observed rollback evidence.
9. MCP and GitHub (M22–M23): operator grants, schema pinning, dispatch revalidation, OAuth audience/Origin checks, redirect/DNS-aware egress and repository actions.
10. Desktop and browser (M24, M27): signed Windows/macOS/Linux packages, secure update, authenticated browser E2E, accessibility and native Companion lifecycle.
11. Governance and release (M25–M26, M30): consent, retention/deletion, SBOM/provenance, exact-head CI, branch protection, MongoDB backup/restore and production rollback drills.
12. Design system: Google Fonts and shared tokens verified across web, IDE, NEXUS, desktop, MAC and MAD, including offline fallback and accessibility.
13. Multimodal: image/screenshot quarantine and verified retrieval, then voice dictation, live voice, video and camera/screen sharing; no silent security downgrade.
14. Model operations/training: provider capability registry, cost/latency budgets, local Ollama/LM Studio/vLLM support, model evaluation, isolated training jobs and signed model artifacts.



## Global research update — additional 2026 evidence

- RoadmapBench (May 2026) measures 115 version-upgrade tasks across 17 repositories/five languages. Its best reported model resolved 39.1%; median reference changes touched about 3,700 lines across 51 files. https://arxiv.org/abs/2605.15846
- Multi-step SWE (November 2026) evaluates 69 dependent task chains of 5–15 steps across nine languages; the best reported solve rate was 18.5%. https://arxiv.org/abs/2611.07166
- LoLBench (September 2026) evaluates proposal understanding plus implementation across 100 tasks and 29 large software systems. The best agent resolved 14%; providing file trees with API specifications improved resolution by 16–22 percentage points in reported settings. https://arxiv.org/abs/2609.37143
- Uber SWE Benchmark (December 16, 2026) scores 19 models on 1,075 tasks from the company's own merged PRs and measures cost per task. ODEI should evaluate model+harness pairs against its own repository history and track cost per accepted change, not rely on public model rankings. https://www.uber.com/pr/en/blog/uber-swe-benchmark/
- LongCLI-Bench (February 2026) uses fail-to-pass and pass-to-pass checks with step-level scoring; reported state-of-the-art pass rates were below 20%. https://arxiv.org/abs/2602.14337
- OWASP MCP Security guidance now emphasizes full-argument user confirmation, tool-definition pinning, renewed consent when tool definitions change, untrusted tool-return content, dispatch-time policy checks, OAuth audience and Origin validation, and redirect-aware URL checks. https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html
- OWASP AI Agent/MCP guidance emphasizes least agency, isolation, restricted egress, human approval at irreversible boundaries and execution-side authorization that the agent cannot edit or bypass. https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/

### Research-to-implementation policy

1. Maintain ODEI's own trajectory benchmark from reviewed repository changes and accepted feature requests.
2. Score 5–15-step dependent scenarios, partial completion, regression avoidance, recovery and independent verification.
3. Provide deterministic file trees, symbol graphs, API contracts and module ownership metadata to reduce code-localization failures.
4. Track model+harness quality, cost per accepted task, latency, retries and human intervention.
5. Run clean-room, network-restricted evaluations with no production credentials and independent artifact re-grading.
6. Include MCP tool poisoning, schema changes, malicious outputs, redirect chains, DNS rebinding and approval bypass in adversarial suites.



### PR #379 corrective-head CI completion

For corrective head bf3bef0006de7e06e767284965d4a50fb0671e80, all three exact-head workflows have now completed successfully: API CI 11846, API Container Build 3658 and Security Scanning 13435. This confirms the route/runtime conversation_id propagation regression fix on this PR head. PR #379 remains open/draft/unmerged pending independent review and integration acceptance.


### Additional cross-ecosystem workstream checks

- PR #314 (global Google Fonts typography system), head 7f2f58982d7573b4b7066c4375ac5abaa028234f: API CI and Security Scanning passed. PR #315 (technical-surface font/token coverage), head f48f8f16d3f472ec5aad371abb4bf7be2ac46b03: API CI and Security Scanning passed. Both remain open/draft; full module-by-module coverage and merge integration remain to be verified.
- PR #300 (cross-process Companion lease exclusion), head eac93cabc2dba68defd804010ce501ce7eec6a52: API CI, container, security and desktop workflows passed.
- PR #301 (journal root-key format validation), head 8fd956f85891fec9b4a7d86c3608ef354b210a3f: API CI, container, security and desktop workflows passed.
- PR #279 (durable provider usage metering) and PR #280 (provider cancellation propagation) had no workflow runs returned for their inspected heads. Do not accept either as validated until exact-head CI is produced.


## Open issue acceptance ledger — 2026-12-24

The current open issue search returned 13 repository issues. These are not all independent code tasks; several map to active PRs and must be closed only after their acceptance criteria are met.

| Issue | Workstream | Outstanding acceptance |
|---|---|---|
| #195 | NEXUS dependency-gated execution | Atomic group/run binding, worker gating, failure propagation, cancellation/deletion/restart semantics |
| #87 | Companion multi-file transactions | Durable journal, before-images, atomic apply, rollback, crash injection and Windows/POSIX parity |
| #86 | Repository intelligence | Tenant-safe project index, exact provenance, incremental invalidation, deletion and stale-hash handling |
| #88 | NEXUS governed agent loop | Approval → proposal → apply → test → diagnostics → bounded repair, all in isolated workers |
| #90 | Browser/MCP/event agents | Isolated browser, MCP OAuth/grants, webhook replay protection and event lifecycle |
| #89 | Parallel agents | Durable child identities, least-privilege role ceilings, worktree isolation, cancellation and recovery on protected main |
| #265 | Production MongoDB readiness | Confirm canonical Atlas cluster/data source, resolve zero-document target ambiguity, remove unrestricted network access, verify backup/restore and readiness |
| #84 | Production deployment | Dedicated production API/ODID configuration, authenticated frontend, running workers, secret configuration and production smoke |
| #64 | Browser/accessibility QA | Authenticated ODID, conversation, IDE/NEXUS, MAC and responsive journeys plus accessibility/visual regression |
| #63 | Protected main | Verify actual required check contexts match active ruleset and independent review policy is enforced |
| #269 | Actions scheduling | Reconcile pending-zero-job evidence; distinguish scheduler failures from source/test failures on current runs |
| #170 | Lifecycle/deletion acceptance | Reconcile deletion drain, companion lease, GridFS recovery and independent audit review |
| #175 | DOMPurify dependency | Confirm patched lockfile graph and browser/Monaco compatibility; reconcile the mainline dependency stack |

### Production infrastructure stop conditions

Issue #265's latest recorded Atlas inspection reports a FREE cluster in IDLE state, a database with 41 collections and 139 indexes but zero objects/data size, and an unrestricted 0.0.0.0/0 access-list entry. The correct production action is to confirm the canonical cluster and intended backup/source before any traffic cutover, then restrict network access and verify restore/readiness. Do not assume that a database responding to a ping is production-ready.

Issue #84's latest recorded Vercel inspection reports the dedicated ODEI project has only VITE_BASE_PATH configured and no verified production API/ODID environment configuration; the separate API project has no live production target and no verified production worker fleet. This remains an owner/admin provisioning and deployment gate, not a code-only fix.

Issue #63 records an active protected-main ruleset with one required approval, stale-approval dismissal, last-push approval, resolved conversations and required API CI/Security/Container checks. It also records that actual workflow check-context naming must be verified against the ruleset; do not treat the presence of a ruleset alone as proof that every required check is satisfiable.

## Autonomous continuation audit — 2026-12-24 (fresh source and exact-head verification)

### Fresh exact-head workflow results

| PR | Head SHA | API CI | Security | Container | Interpretation |
|---:|---|---|---|---|---|
| #376 durable approval store | `a538bcd15777e9b46b70c8c37c67f0b776df4a29` | pass (11818) | pass (13397) | pass (3652) | Store foundation only; not live dispatch |
| #377 dispatch-binding tests | `c5679eb7dcf6cb0f3937cdaa5b5b8987db839324` | pass (11730) | pass (13248) | pass (3635) | PR reports 34/34 MongoDB replica-set integration tests; inspect job logs/environment before relying on this as release evidence |
| #379 recursive governed schemas | `bf3bef0006de7e06e767284965d4a50fb0671e80` | pass (11846) | pass (13435) | pass (3658) | Route/runtime conversation binding regression corrected on this head |
| #370 MCP tenant/project grants | `2fff2ea084475fefe72eb71362e295b719baf453` | pass (11744) | pass (13270) | pass (3638) | Organization/project static grant slice; dynamic lifecycle and egress remain |
| #380 Companion lease hardening | `027bb4571ce2e8ce966b429580c8f7da916856a6` | pass (11780) | pass (13324) | pass (3649) | Lease timeout/process-crash slice, not full transaction journal |
| #371 implementation catalogue | `82d0487e8c83139a4bf18060e9986501cfa05ee9` | pass (11851) | pass (13445) | n/a | Desktop Release queued (2536) at query time |

These are exact-head workflow observations. All listed PRs remain open/draft/unmerged in the queried state. CI success does not establish merge, end-to-end module acceptance or production readiness.

### Direct source trace: NEXUS model-tool loop and approval boundary

A fresh read of `apps/api/odei_api/services/agent_runtime.py` on PR #379's branch confirms:
- `run_nexus_agent` is a bounded synchronous Responses API tool loop, invoked from the async inspection route through `run_in_threadpool`.
- Model function calls are parsed and dispatched by `governed_registry.execute(name, arguments)`; no approval object is supplied by the live loop.
- The registry's approval-consumer callback is synchronous, while PR #376's Mongo approval-store `consume` method is asynchronous and transactional.
- The registry's local `_consumed` set and lock are process-local defense-in-depth, not the durable cross-worker authorization source.
- The inspected route constructs the registry without an `approval_consumer`. The currently registered attached-excerpt and MCP tools are explicitly `approval_required=False`; these are review-only/read-only tools, not permission to enable write-capable tools.
- The durable store's expiry worker correctly moves ambiguous expired claims to `recovery_required`; it must never auto-replay a potentially completed side effect.

Therefore, PR #376 remains a useful persistence foundation, not a complete authorization-to-execution bridge. Remaining work includes trusted approval issuance, a durable approval inbox/continuation handoff, an async-safe dispatch boundary, encrypted continuation, terminal evidence, crash reconciliation and independent verification. A simple sync-to-async callback adapter would not solve the missing lifecycle.

### Cross-branch integration dependency discovered

PR #370 changes the MCP gateway contract to require trusted `organization_id` and `project_id` at exposure and invocation. The inspected PR #379 source branch still calls `mcp_gateway.agent_tools()` without those arguments. These feature branches therefore cannot be treated as independently merge-ready: rebase/stack reconciliation must bring the scoped MCP call contract and its tests into the NEXUS inspection route before integration. Do not weaken the MCP scope requirement to resolve the conflict.

### Immediate parallel acceptance backlog

1. **NEXUS dispatch:** define an explicit async dispatcher boundary; bind approval to actor, org, project, conversation, task, run, tool identity and canonical arguments; atomically consume immediately before side effects; persist dispatch intent and terminal evidence.
2. **MongoDB proof:** require a non-skipping replica-set CI job for the durable approval store; test cross-process competing consumers, transaction rollback, process restart and crash after a possibly completed side effect.
3. **MCP:** reconcile PR #370 with all consumers; add operator grant create/revoke lifecycle, server identity and schema hash pinning, OAuth audience/Origin validation and redirect/DNS-aware egress restrictions.
4. **Companion:** continue from lease hardening to durable multi-file transaction journals, before-images, conflict preservation, crash recovery and Windows/POSIX parity.
5. **Repository intelligence:** extend compiler-backed TypeScript indexing into supported-language adapters, persistent incremental invalidation, provenance and deletion propagation.
6. **Execution:** complete OCI isolation, resource/network/secret policy, worker fencing, isolated worktrees and restart recovery.
7. **MAC/MAD:** complete operator RBAC, vault/provider integration, deployment reconciliation, SLOs and evidence-backed rollback.
8. **IDE/Desktop/Browser:** responsive end-to-end workspace, signed installers/updates, authenticated E2E and accessibility acceptance.
9. **Design system:** audit Google Fonts and shared tokens across every web, IDE, NEXUS, desktop, MAC and MAD surface, including offline fallback.
10. **Multimodal/model operations:** finish image quarantine and verified retrieval; then voice, video and screen sharing; add provider capability, cost/latency budgets and local-model evaluation.

### Engineering boundary

No write-capable NEXUS model tools are enabled by this audit. No PR was merged, no production configuration or credentials were changed, and no deployment was attempted. The production NO-GO gates recorded above remain in force.

## Parallel integration work — MCP tenant/project scope carried into NEXUS branch (2026-12-24)

Applied a targeted cross-branch integration to PR #379 (`fix/nexus-recursive-tool-schema-validation-20261223`):
- Carried the tenant/project-scoped MCP gateway implementation from PR #370 into the NEXUS branch.
- Carried the corresponding MCP gateway regression tests.
- Updated the authenticated NEXUS inspection route to pass its already-authorized `organization_id` and `project_id` into MCP tool discovery.
- Updated `apps/api/.env.example` to show that every configured MCP server grant must explicitly enumerate organization/project pairs and read-only tool names.

Commits on the PR #379 branch:
- `436d68f678abd96a45a44478fe3b574a110d87ac` — scoped MCP gateway implementation.
- `8897f7b65d30c9b3a230c2b11a61718af7b7836e` — scoped MCP gateway regression tests.
- `658f55691aab84251b4759292f670b63955320d0` — pass authenticated tenant/project scope from NEXUS route.
- `821dc2bec799a8f652494d53beedb915da6e84c1` — scoped MCP configuration example.

**Verification status:** the PR head is now `821dc2bec799a8f652494d53beedb915da6e84c1`. The pull_request workflow lookup returned no runs for this new head at the time of this report. No test success is claimed. The PR remains open/draft/unmerged. The scoped gateway is a deployment-owned static grant foundation; operator grant lifecycle, revocation, external identity/schema pinning, and DNS/redirect-aware network egress controls remain unfinished.

This integration does not close the NEXUS durable approval-to-dispatch blocker. No write-capable model tools were added or enabled.


## Exact-head CI and portfolio refresh — 2026-12-24 00:49 PST

This is a time-stamped refresh of selected open PR heads. It does not change the merge or production status of any capability.

| PR | Exact head | API CI | Security | Container | Desktop / other |
|---:|---|---|---|---|---|
| #379 recursive governed tool schemas + scoped MCP route integration | `821dc2bec799a8f652494d53beedb915da6e84c1` | pass | pass | pass | n/a |
| #376 durable approval store | `a538bcd15777e9b46b70c8c37c67f0b776df4a29` | pass | pass | pass | n/a |
| #377 dispatch-binding regression tests | `c5679eb7dcf6cb0f3937cdaa5b5b8987db839324` | pass | pass | pass | n/a |
| #370 MCP organization/project grants | `2fff2ea084475fefe72eb71362e295b719baf453` | pass | pass | pass | n/a |
| #380 Companion lease hardening | `027bb4571ce2e8ce966b429580c8f7da916856a6` | pass | pass | pass | n/a |
| #378 checkpoint finite-value validation | `16c487dc8546354956a161d332ebeb63da744a40` | pass | pass | pass | n/a |
| #381 standalone ODEI smoke route | `3b29d193dcc4ffda155d1a915ca644b0761ea81e` | pass | pass | n/a | Desktop Release pass |
| #354 TypeScript compiler indexing | `33eb723499d1e0cc3c4785220393e67a478a08e5` | pass | pass | not returned | n/a |
| #365 dependency remediation | `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6` | pass | pass | pass | Desktop Release pass |
| #367 remediation tracker | `90abae064374f13ea4531388bf8ab390129da2b7` | not returned | pass | not returned | n/a |
| #355 M28/M29 roadmap | `6e4662f30e17cf17c06b0088450fa7c35b5ebe3c` | pass | fail | not returned | Desktop Release fail |
| #364 approval metadata validation | `1afa28edbbfe4ef9f5e572bf1a72d13ce73b9b98` | pass | fail | pass | n/a |
| #371 ecosystem documentation | `545363970a51d0bae2d54f145e21cb7dfe3373cf` | pass | pass | not returned | Linux and Windows packaging pass; macOS job cancelled; release publishing skipped |

### Failure analysis from workflow logs

- **PR #364:** its Security Scanning run failed in both desktop and web dependency-audit jobs. The desktop audit identified a high-severity vulnerable `plist` dependency through the Electron signing/build chain (plus a vulnerable nested `semver` range). The web audit identified high-severity DOMPurify advisories in the Monaco dependency tree. Python dependency audit, CodeQL and secret scanning passed. PR #365 is a separate dependency-remediation branch with passing checks, but its exact dependency graph must be reconciled with #364 before merge; do not treat the older failed run as resolved without re-running the final combined head.
- **PR #355:** the recorded Security Scanning run failed the desktop dependency audit. Its Desktop Release run failed on both Linux and Windows because `apps/desktop/scripts/patch-node-gyp.cjs` rejected the installed node-gyp `install.js` layout; macOS was cancelled. This is a stale exact-head snapshot and must be re-run after reconciling with the newer desktop packaging fix (#373) and dependency remediation (#365).
- **PR #371:** Linux and Windows packaging succeeded; macOS was cancelled and release publishing was skipped. The overall Desktop Release workflow therefore did not complete successfully. Do not describe it as a complete cross-platform release.
- **PR #379:** all three required API/security/container workflows passed on its latest exact head. This validates the schema and scoped MCP integration changes covered by those workflows only.

### Current observed open issue acceptance ledger

The latest repository issue search returned these 13 open items:
- #195 dependency-gated NEXUS execution-run dispatch.
- #87 durable multi-file Companion transactions and crash recovery.
- #86 project-scoped repository indexing and code intelligence.
- #269 Actions runs pending with zero jobs.
- #88 governed agent tool loop and automated verification/repair.
- #175 DOMPurify dependency remediation.
- #84 production deployment.
- #265 production MongoDB readiness.
- #64 browser E2E, accessibility and responsive visual regression.
- #90 isolated browser automation, MCP and event-driven agents.
- #89 parallel agents, worktrees, durable jobs and resumable sessions.
- #170 project deletion, Companion lease and GridFS recovery acceptance.
- #63 protected main and required reviews/checks.

This is the result set from the repository search at the time of the refresh, not a claim that no other issues exist.

### Interpretation and next actions

1. Keep PR #379, #376 and #377 unmerged until the stacked base graph and end-to-end dispatcher design are independently reviewed. Green CI does not establish the live approval boundary.
2. Reconcile #364 with #365 and inspect the final combined web/desktop dependency tree; require a fresh audit on the exact merge candidate.
3. Rebase #355 onto the current desktop packaging/dependency foundation (#373/#365), then run Windows, Linux and macOS packaging plus security checks on the new exact head.
4. Investigate issue #269 independently; queued or zero-job Actions runs must not be mistaken for code failures or green checks.
5. Preserve the 4-built / 25-partial / 1-planned logical inventory as a proposal on this documentation branch only. Mainline remains the older merged snapshot until this PR is reviewed and merged.
6. Do not enable NEXUS write tools, merge stacked security-sensitive PRs, or deploy production from this refresh.


## Continued portfolio refresh — exact PR and workflow state

This follow-up confirms the PR state and exact-head Actions state after the research/status documentation commits.

### Current PR state

The following reviewed work remains open, draft and unmerged:
- #371 ecosystem research and module catalogue.
- #379 recursive governed schemas and scoped MCP gateway integration.
- #376 durable governed approval store.
- #377 dispatch-binding regression tests.
- #365 web/desktop dependency remediation.
- #373 node-gyp 13.2 / tar v8 desktop packaging.
- #355 M28/M29 roadmap specification.
- #364 approval metadata validation.
- #370 MCP tenant/project grants.
- #380 Companion lease hardening.
- #381 standalone ODEI smoke route.
- #354 TypeScript compiler indexing.
- #378 finite-value checkpoint validation.
- #357 atomic one-use MongoDB approval consumption tests.
- #314/#315 Google Fonts typography foundation/application.
- #296 NEXUS worker stop/resume.
- #264 MAC deployment readiness.
- #191 MAD rollback telemetry.

### Exact-head Actions refresh

| PR | Head | API CI | Security | Container | Desktop |
|---:|---|---|---|---|---|
| #371 | `93fa8a5825765effd40e27c22f74f9a0d503ce87` | in progress | in progress | not returned | queued |
| #379 | `821dc2bec799a8f652494d53beedb915da6e84c1` | pass | pass | pass | n/a |
| #365 | `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6` | pass | pass | pass | pass |
| #373 | `250f69e86f57a998c679a10148f26cfb6c8e08c9` | pass | pass | n/a | pass |
| #355 | `6e4662f30e17cf17c06b0088450fa7c35b5ebe3c` | pass | fail | n/a | fail |
| #364 | `1afa28edbbfe4ef9f5e572bf1a72d13ce73b9b98` | pass | fail | pass | n/a |

The new #371 API CI and Security runs are still in progress and Desktop Release is queued at this observation. No result is inferred from a queued or in-progress run.

### Security-sensitive integration review

PR #379's scoped MCP gateway now:
- requires explicit operator-owned read-only grants for every exposed tool;
- scopes each server to configured organization/project pairs;
- rejects duplicate JSON object keys in operator configuration;
- rechecks the tenant/project grant when the handler dispatches;
- rejects non-canonical JSON arguments including NaN/Infinity before network dispatch;
- passes authenticated organization/project scope from the NEXUS inspection route.

Its gateway tests cover wrong organization/project, dispatch-time scope rejection, duplicate configuration keys and non-canonical argument rejection. These checks do not provide dynamic grant lifecycle/revocation, endpoint DNS/redirect egress defenses, server identity pinning, OAuth audience/Origin validation or durable approval-to-side-effect authorization.

### Mainline versus proposal

The default-branch `docs/IMPLEMENTATION_STATUS.md` still reports the older 4-built / 23-partial / 3-planned baseline. The 4-built / 25-partial / 1-planned catalogue remains a proposed classification on PR #371 until it is reviewed and merged. Neither classification implies production readiness.

### Continued engineering actions

1. Await and inspect the new exact-head #371 API, Security and Desktop workflows.
2. Reconcile #364 with #365/#373 on a single merge candidate and require fresh security and packaging evidence.
3. Do not present #355 as implemented: it is a roadmap specification, and its recorded security/desktop checks fail.
4. Continue NEXUS durable approval issuance/continuation/dispatch/recovery design; the green #379 MCP/schema checks do not close issue #88 or #195.
5. Continue Companion transaction journal work against issue #87 and repository index acceptance against issue #86.
6. Preserve production NO-GO until issue #265/#84 and the remaining release gates are accepted.


### PR #371 latest workflow job detail (head `0e871668339fb2e18cfb7758a642e29c4624554d`)

At the latest job-level inspection:
- API CI: MongoDB integration, Ubuntu 3.12, Windows 3.12, production smoke script, web, desktop-security and Ubuntu 3.10 jobs passed; Windows 3.10 was still in progress.
- Security Scanning: Python dependency audit, secret scanning, web dependency audit and desktop dependency audit passed; CodeQL Python/TypeScript analysis was still in progress.
- Desktop Release: Linux packaging and artifact upload passed; Windows packaging was in progress; macOS packaging was queued.

These are partial job results, not final green workflow conclusions. Recheck the exact head before review/merge.


## 2026-12-24 exact-head CI update — Companion PR #380

PR #380 latest inspected head d51dd1a963251bc5e9def8137c83adc5056cd188 has successful exact-head workflows:
- API CI: all eight jobs succeeded, including MongoDB integration, web, Windows and Ubuntu Python 3.10/3.12, desktop security and production smoke script.
- API Container Build: build-and-smoke succeeded.
- Security Scanning: Desktop dependency audit, CodeQL Python/TypeScript, Web dependency audit, Secret scanning and Python dependency audit all succeeded.

The run follows a correction to receipt-type validation and its regression expectation after Ruff TRY004 failed on the previous head. PR #380 remains open/draft/unmerged. These checks do not establish complete multi-file Companion transaction acceptance or production readiness.


## Live audit update — 2026-12-24

### Companion receipt regression: exact-head CI failure and correction

The API CI run 51574018671 for PR #380 head `9f424b64f4cc02b74a8649269178e0d9dc998aa6` exposed a regression in the newly tightened receipt reader. Twelve tests failed because the reader treated the legitimate `pending` journal state as an invalid terminal state; the failures reproduced on Ubuntu Python 3.10 and 3.12. The test and lint setup completed; the failing assertion was specifically the pending-state receipt lookup.

Correction committed as `019384da707ca34b5a4c3b4b3a7eea7162434a39`: pending is now accepted as a valid journal lifecycle state while unknown/corrupt states remain fail-closed. This preserves the original recovery invariant: rejecting a malformed finish operation must leave its pending transaction observable and recoverable.

Fresh exact-head workflows for `019384da707ca34b5a4c3b4b3a7eea7162434a39`:
- API CI run 51574222193 — queued at audit time.
- Security Scanning run 51574222129 — pending at audit time.

No passing result is claimed for the corrective head until these exact-head workflows complete.

### Global research refresh

The global research report now includes Last Secure Code Benchmark (functional vs secure correctness), OWASP agent/MCP security maturity guidance, Google DeepMind's stateful runtime oversight research, and Uber's repository-specific model/cost evaluation approach. These findings reinforce independent security verification, scoped identities, server pinning, deterministic runtime policy checks, repository-owned benchmarks and cost-per-accepted-task measurement.

### Current delivery boundary

PR #380 remains open/draft/unmerged. Companion work remains a bounded lease/journal hardening slice, not full multi-file transaction acceptance. Continue issue #87's crash/fault-injection, conflict preservation, filesystem edge-case and cross-platform acceptance.

NEXUS write-capable tools remain disabled until durable approval-to-dispatch is integrated into the actual model-tool loop and passes real MongoDB concurrency, crash/restart, exact identity/scope binding and terminal evidence tests. PR #376 persistence work alone is not the complete lifecycle.

Production remains NO-GO pending identity, MongoDB security/restore, worker/sandbox, deployment, browser QA, credential rotation and protected-main acceptance.


## Live repository audit — 2026-12-24 (continued)

### PR #380 — Companion journal/lease hardening

Corrective head `019384da707ca34b5a4c3b4b3a7eea7162434a39` now has exact-head API CI run `51574222193` completed successfully. All listed jobs passed, including Ubuntu/Windows Python 3.10 and 3.12, MongoDB integration, web checks, production smoke script and desktop security. Security Scanning run `51574222129` was still in progress at the latest inspection: web dependency audit, Python dependency audit, secret scanning and desktop dependency audit passed; CodeQL was still running. PR #380 remains open/draft/unmerged. This is not full issue #87 acceptance.

### PR #370 — MCP complete tool-definition pinning

Added a security hardening slice to `fix/mcp-tenant-project-scoped-grants-20261222`:
- Pin a canonical SHA-256 digest of the entire MCP tool definition, not only `inputSchema`.
- Re-fetch and compare the full definition before dispatch.
- Reject changed description, output schema, annotations or input schema before the remote `tools/call`.
- Reject non-canonical/non-finite or oversized tool definitions.

Commits:
- `6d1ffc2d95b2c4303ba936ee99072833d7affeeb` — source hardening.
- `b642b38d615562156e6a0ad17e3f1a37cd6b2e3c` — regression tests for description, output-schema and annotation drift.

Fresh exact-head checks for `b642b38d615562156e6a0ad17e3f1a37cd6b2e3c`:
- API CI `51574643404` — pending.
- Security Scanning `51574643494` — pending.
No pass is claimed yet.

### PR #379 — cross-branch call-site recheck

Re-inspected the current PR #379 route and PR #370 gateway signature. The current route calls `agent_tools` with keyword arguments `organization_id=organization_id` and `project_id=project_id`; the previously noted missing-scope-arguments concern is not present in the currently inspected route version. Keep the issue closed only after validating the merged dependency chain and exact combined branch.

### Documentation checks

PR #371's current documentation branch has Security Scanning run `51536032750` completed successfully. No API CI run was returned for the inspected documentation head; exact-head release checks still need reconciliation before merge.

### Updated delivery boundary

- PR #380: API CI green on exact head; security scan still running at last inspection.
- PR #370: new MCP integrity hardening committed; exact-head CI and security pending.
- PR #371: security scan green; API CI not returned for inspected head.
- PR #376 approval persistence is not the live NEXUS authorization-to-dispatch lifecycle.
- NEXUS write-capable tools remain disabled.
- Production remains NO-GO until identity, database security/restore, credentials, worker/sandbox, deployment, browser QA and protected-main gates pass.


## Autonomous engineering refresh — 2026-12-24

### Exact-head workflow refresh

- PR #380 head `019384da707ca34b5a4c3b4b3a7eea7162434a39`: API CI run `51574222193` passed; Security Scanning run `51574222129` subsequently completed successfully. PR remains open/draft/unmerged. This validates the bounded journal hardening on that head, not full issue #87 transaction acceptance.
- PR #370 head `b642b38d615562156e6a0ad17e3f1a37cd6b2e3c`: API CI `51574643404` and Security Scanning `51574643494` remained pending with zero jobs returned at latest inspection. Treat as unvalidated. Issue #269 remains open; do not bypass checks or infer a pass from empty jobs.
- PR #371 documentation branch: the previously inspected Security Scanning run `51536032750` passed, but no matching API CI run was returned for that inspected head.

### NEXUS live-loop source audit

Re-inspected `agent_runtime.py`, `governed_tool_registry.py`, `governed_tool_approvals.py`, and the authenticated `nexus_inspection.py` route on the current NEXUS validation branch.

Confirmed:
- The live model loop calls `governed_registry.execute(name, arguments)` without an approval object.
- The route constructs `GovernedToolRegistry` without an `approval_consumer`.
- The route currently registers workspace inspection/proposal and MCP tools with `approval_required=False`; this is limited to the current read/proposal capabilities and is not authorization to add side-effecting tools.
- The Mongo approval store exposes an asynchronous, transactionally consumed approval record bound to organization, project, conversation, task, run, issuer, subject, tool and argument digest.
- The live synchronous tool loop, async approval store, approval issuance/UI, continuation handoff and post-side-effect reconciliation are not yet joined into a complete lifecycle.

**Decision:** do not add an unsafe sync-to-async adapter or enable write tools as a shortcut. The missing trusted approval issuance and dispatch lifecycle must be implemented as a coherent feature with exact run/task binding, durable continuation, atomic consume, claim reconciliation, and crash/concurrency tests.

### CI scheduling issue #269

Re-read issue #269. It documents recurring Actions runs pending with zero jobs and confirms that this is a GitHub scheduling/control-plane issue, not evidence of application code failure. The available GitHub connection cannot inspect organization billing, runner assignment, Actions policy telemetry or Support controls. No workflow filters, required checks or branch protections were weakened.

### New research update

Added current OWASP guidance on explicit MCP execution consent, tool output trust, runtime authorization and per-hop SSRF controls to the global research document. ODEI's full tool-definition digest hardening is defense-in-depth; it does not replace server-side authorization or human approval for sensitive side effects.

### Autonomous execution boundary

Repository source, test and documentation changes may continue on isolated feature branches without per-change confirmation. Protected-main merges, production traffic changes, credential operations, paid infrastructure changes and sensitive external side effects remain separately gated. NEXUS write-capable tools remain disabled until the durable approval-to-dispatch lifecycle is accepted.


### MCP per-request redirect hardening — PR #370

A second concrete issue was found in the MCP HTTP boundary: the gateway's owned client disabled redirects, but an injected/shared HTTPX client could be configured with `follow_redirects=True`. The request itself did not override that client-level setting.

Changes on `fix/mcp-tenant-project-scoped-grants-20261222`:
- `f997c89f83ab9e5fede2a4c395a0aa9ed1bd58f3`: explicitly set `follow_redirects=False` on every MCP POST, including requests made through injected clients.
- `60158de1cd1b0e76d2441e9d04b675b742a72a13`: regression test injects a redirect-following client and verifies the redirect is not followed and no second request is sent.

Latest PR #370 head: `60158de1cd1b0e76d2441e9d04b675b742a72a13`.
Exact-head push workflows:
- API CI `51575106963`: pending.
- Security Scanning `51575106928`: pending.
No green status is claimed. This blocks redirect-based SSRF pivots at the HTTP client layer; deployment DNS/IP egress restrictions and per-hop address validation remain separate requirements.

### Latest Companion exact-head confirmation

PR #380 head `019384da707ca34b5a4c3b4b3a7eea7162434a39` now has both exact-head API CI `51574222193` and Security Scanning `51574222129` completed successfully. The PR remains open/draft/unmerged and issue #87's full crash/fault-injection and cross-platform transaction acceptance remains open.


## Autonomous engineering refresh — MCP initialization redirect boundary

### New source defect and correction

The earlier MCP redirect hardening applied `follow_redirects=False` to the JSON-RPC POST helper, but source inspection found a separate direct HTTP request in the `notifications/initialized` handshake that still inherited the injected client's redirect setting.

Changes on `fix/mcp-tenant-project-scoped-grants-20261222`:
- `f15d33d470d90cef8e1bf87945a8e84eed08f698`: explicitly disable redirects on the initialization notification request as well.
- `5f2bbf1d85072158a65d4f9cb087ebd0958f238a`: regression test injects an HTTPX client with redirects enabled, returns a redirect from the initialization notification, and asserts that no second request is made.

Latest PR #370 head: `5f2bbf1d85072158a65d4f9cb087ebd0958f238a`.
Exact-head push workflows:
- API CI `51575369708`: pending.
- Security Scanning `51575369805`: pending.
No exact-head pass is claimed. Pull-request-event workflow lookup returned no separate runs; push runs are the current visible validation targets.

**Remaining MCP network requirements:** redirect disabling is now applied to both direct HTTP paths. DNS rebinding/TOCTOU protection, connection-time resolved-IP enforcement, deployment egress allowlisting, token audience/Origin validation, and OAuth lifecycle still require explicit acceptance. Static endpoint parsing alone does not prove a hostname resolves to a public IP at connection time.

### Research-to-implementation refresh

Added 24 December research on Multi-step SWE, DeepSWE, E2E-SWE, the 2026 MCP specification, OWASP MCP guidance and least-agency execution policy to the global research document. Key design consequence: maintain durable multi-step acceptance evidence and independent verifiers, and treat connection, discovery and tool invocation as separate consent/security boundaries.


## Additional MCP dispatch-boundary correction — 24 December 2026

A further source review found that the MCP gateway exposed a narrowed JSON schema to the model but did not revalidate the actual argument object against that schema immediately before network dispatch. The JSON serialization check prevented non-JSON values, but did not reject extra properties, missing required fields, wrong primitive types, out-of-range values or unapproved enum values.

Implemented on `fix/mcp-tenant-project-scoped-grants-20261222`:
- `6701153adc453f1f25919bc28cc1f89a07ef9aac`: retain optional primitive properties in the narrowed schema, validate schema bounds and finite numeric values, store the discovered schema for the session, and revalidate exact argument keys, required fields, primitive types, bounds and enum membership at the dispatch boundary. Calls fail closed if the tool has not been discovered in the current session.
- `85d57a5d88cce71ecb9edf5d9a198120e8928068`: add negative tests for extra properties, missing required values, incorrect types, string/numeric bounds and enum violations, plus a positive optional-property dispatch test.

PR #370 exact head: `85d57a5d88cce71ecb9edf5d9a198120e8928068`.
Exact-head push workflows:
- API CI `51575717007`: pending.
- Security Scanning `51575716899`: pending.
No test pass is claimed until the workflows complete and their jobs/logs are inspected.

**Remaining MCP limitations:** schema enforcement is a local dispatch boundary, not a complete authorization lifecycle. DNS rebinding/connection-time resolved-IP enforcement, deployment egress allowlisting, OAuth audience/Origin checks, durable grant issuance/revocation, and end-to-end human consent remain open acceptance work.


### Live CI and remediation refresh — 2026-12-24 11:48 UTC

This section supersedes earlier workflow rows where the same PR head has since changed. It records exact-head observations only:

| PR | Exact head | API CI | Security | Container | Notes |
|---:|---|---|---|---|---|
| #370 | `cfd1eda4b645a444f1c7ee6fefef9398f9360577` | not yet returned for this commit | not yet returned | not yet returned | New lint correction committed after exact-head API CI exposed two Ruff SIM102 violations on prior head `85d57a5d`; recheck all workflows on this new head. |
| #380 | `019384da707ca34b5a4c3b4b3a7eea7162434a39` | pass | pass | pass | Companion lease/journal increment only; issue #87 multi-file crash-recovery acceptance remains open. |
| #379 | `36f819972fc579c373e14e6591527bd16ce48513` | pass | pass | pass | Recursive schema validation increment; full live approval/dispatch remains incomplete. |
| #376 | `a538bcd15777e9b46b70c8c37c67f0b776df4a29` | pass | pass | pass | Durable approval-store foundation; not connected to the live model-tool dispatch route. |
| #371 | `ee29e396a498c22979c2d7a80b97e2d9380a632d` | pass | pass | n/a | Desktop Release was queued at lookup time; documentation PR remains open/unmerged. |

The failed PR #370 API CI run `51575725800` had passing MongoDB integration, production-smoke-script, web/browser E2E and desktop-security jobs. Four Python matrix jobs failed at Ruff lint before test execution. The decoded lint log identified exactly two SIM102 findings in `odei_api/services/mcp_gateway.py` (nested string-bound and numeric-bound checks). Commit `cfd1eda4` combines those predicates without changing the validation conditions. No green status is claimed for that corrective commit until its own exact-head workflows complete.

All PRs above remain open and unmerged. Feature-branch checks are not production acceptance. The #370 source still has outstanding network trust requirements: connection-time DNS/resolved-IP enforcement or a controlled egress proxy, destination checks across every request path, and operator-owned egress allowlisting. Static URL parsing and redirect disabling alone do not close DNS rebinding/TOCTOU risk.


### Research and workflow refresh — 24 December 2026 (latest session)

- Global research document extended in commit `eef0b8de075f39f4d6905265bc2b44eccca57668` with the 2026 coding-agent survey, agentic-AI limitations, model-router evaluation, vendor-claim caveats and research-to-engineering priorities. This is on the open documentation branch, not mainline.
- PR #370 lint correction is commit `cfd1eda4b645a444f1c7ee6fefef9398f9360577`. At the latest workflow refresh, API CI run `51578513329` and Security Scanning run `51578513271` were still in progress; API Container Build run `51578513212` succeeded. No final green claim is made.
- API CI jobs observed for #370: Ubuntu Python 3.10 and 3.12 passed; MongoDB integration, production smoke script and desktop security passed; Windows Python 3.10 and 3.12 and web were still running. These are job observations at query time, not final workflow conclusions.
- PR #370 and PR #371 remain open/unmerged. No merge or production deployment is claimed.
- Issue #87 defines the required Companion multi-file transaction acceptance: manifest with base/result hashes, before-images, journal, atomic replacement, ordered commit, reverse rollback, idempotent receipts, crash recovery, external-edit conflict detection, Windows reparse-point and POSIX symlink protections, and fault injection at every journal/write/rename/flush boundary. PR #380's lease/journal validation is only an incremental foundation and does not close issue #87.
- Issue #88 remains the complete governed agent-loop acceptance: explicit lifecycle states, durable correlation, cancellation, bounded deployment-owned build/test profiles, repair iterations with new patch versions and renewed policy/approval, hard budgets, and an end-to-end owner-approved apply/test/repair journey. Feature-stack progress is real but not equivalent to complete production acceptance.
- Issue #86 remains repository intelligence acceptance: multi-language symbols/references/dependency graph, incremental updates, exclusions, deletion propagation, stale-hash detection, tenant isolation, measured retrieval quality and authenticated UI provenance. Existing Python AST and TypeScript compiler indexing are slices, not a complete multilingual semantic index.


### Final exact-head workflow result — PR #370

As of the latest check on 24 December 2026, PR #370 head `cfd1eda4b645a444f1c7ee6fefef9398f9360577` completed all three recorded workflows successfully:

- API CI run `51578513329`: success. All eight observed jobs passed: production smoke script, MongoDB integration, desktop security, Ubuntu Python 3.10 and 3.12, Windows Python 3.10 and 3.12, and web.
- API Container Build run `51578513212`: success.
- Security Scanning run `51578513271`: success.

This resolves the two Ruff SIM102 lint findings on the preceding head and validates this exact PR head under the reported workflows. PR #370 remains open and unmerged; this is not a production security acceptance. The MCP DNS rebinding/connection-time resolved destination and deployment egress controls remain outstanding.


### Additional exact-head workflow refresh — 24 December 2026

The following open pull-request heads have completed their recorded API CI, API Container Build and Security Scanning workflows successfully:

| PR | Exact head | API CI | Container | Security | Scope caveat |
|---|---|---|---|---|---|
| #380 | `019384da707ca34b5a4c3b4b3a7eea7162434a39` | Passed | Passed | Passed | Companion journal/lease hardening; does not satisfy full issue #87 transaction acceptance. |
| #379 | `36f819972fc579c373e14e6591527bd16ce48513` | Passed | Passed | Passed | Recursive governed schema validation; not complete MCP grant lifecycle, egress or OAuth hardening. |
| #376 | `a538bcd15777e9b46b70c8c37c67f0b776df4a29` | Passed | Passed | Passed | Durable approval-store foundation; not integrated into the live model-tool dispatch boundary. |
| #370 | `cfd1eda4b645a444f1c7ee6fefef9398f9360577` | Passed | Passed | Passed | MCP schema/argument dispatch validation; connection-time DNS and egress controls remain. |

All four pull requests remain open and unmerged. Passing recorded workflows is evidence for the tested commit only; it is not a claim of complete issue acceptance or production readiness.

PR #371 documentation refresh head `784ef60306490dedbca2b41ee86f5ce8b442ca05` has queued/pending workflow runs at the time of this update. Its documentation changes are not yet CI-validated at this exact head.

### Parallel work still required

- **NEXUS authorization/dispatch:** integrate the durable approval store into the actual asynchronous dispatch boundary; preserve exact principal/resource/conversation/run/tool/argument binding, atomic one-use consumption, restart recovery and terminal evidence. Keep write tools disabled until independently verified.
- **Companion transactions:** extend the journal foundation into end-to-end multi-file atomic apply/rollback with before-images, conflict detection and crash injection at every persistence and filesystem boundary, on Windows and POSIX.
- **Repository intelligence:** complete project-scoped multilingual symbols/references/dependency graph, incremental invalidation, deletion propagation, stale-hash checks and retrieval-quality measurements.
- **MCP:** implement connection-time DNS/IP enforcement and deployment egress allowlists; complete OAuth audience/Origin validation, grant lifecycle/revocation and consent.
- **Execution infrastructure:** prove OCI isolation, worker fencing, cancellation and resumable child jobs under fault injection.
- **MAC/MAD:** validate provider integrations, deployment reconciliation, production telemetry, alerting and rollback evidence.
- **IDE/desktop/browser:** complete authenticated browser E2E, accessibility/responsive regression, signed desktop packaging and CLI/agent surfaces.
- **Evaluation/release:** address Actions pending-with-zero-jobs, required branch protections, SBOM/provenance, restore drills and held-out end-to-end acceptance.

Production remains NO-GO until the MongoDB network exposure/backup/restore readiness issue, credential rotation, identity/JWKS, worker/sandbox recovery, browser E2E and release-control gates are verified.


### Latest autonomous engineering refresh — 24 December 2026

**Research documentation commit:** `616bb493eadddf20996ba2ef5dbf79a9b5bdb0f6` adds the Long-Horizon Software Engineering Agents survey, SecureVibeBench, and updated code-agent/MCP security findings to `docs/ODEI_WHOLE_ECOSYSTEM_GLOBAL_RESEARCH_2026-12-24.md`. Key additions: retained-functionality and active-requirement conformance across sequential tasks; joint functional/security evaluation; and exact-action, actor-bound, one-use approval enforced at dispatch. The research commit is on the open documentation PR branch, not mainline. No workflow run was returned for this new head at lookup time.

**Companion source-test commit:** `d7d56364f3f1cd29efef432ec4543e69da10389a` adds regression coverage to `apps/api/tests/test_workspace_transaction_journal.py`:
- invalid/noncanonical workspace lease root identity is rejected before a lease database is created;
- a POSIX symlinked lease database is rejected without modifying the symlink target.

PR #380 remains open and unmerged. Exact-head Security Scanning run `51579397209` succeeded; API CI run `51579397174` was still in progress at the latest lookup. No test pass is claimed until API CI completes and the relevant test job is inspected. These tests do not close issue #87.

**Exact-head workflow refresh:**
- PR #370 head `cfd1eda4b645a444f1c7ee6fefef9398f9360577`: API CI `51578513329`, API Container Build `51578513212`, Security Scanning `51578513271` all succeeded. PR remains open/unmerged. MCP DNS rebinding, connection-time destination enforcement and deployment egress policy remain open.
- PR #379 head `36f819972fc579c373e14e6591527bd16ce48513`: API CI, container and security workflows previously succeeded. PR remains open/unmerged; the full approval/dispatch and MCP lifecycle is incomplete.
- PR #371 prior head `ab0f96b19eb37abb5d7a9f0232a6f54cd329ea60`: API CI and Security Scanning succeeded; Desktop Release was queued at last observation. New research commit `616bb493eadddf20996ba2ef5dbf79a9b5bdb0f6` supersedes that head and needs its own workflow results.
- PR #380 current head `d7d56364f3f1cd29efef432ec4543e69da10389a`: Security Scanning succeeded; API CI was in progress. Both results are exact-head observations, not issue acceptance.

**Open issue inventory refreshed:** #195 dependency-gated execution; #87 Companion multi-file transactions; #86 repository indexing; #269 Actions pending/zero jobs; #88 governed NEXUS tool loop; #175 DOMPurify remediation; #84 production API/ODID/Vercel; #265 MongoDB production readiness; #64 browser E2E/accessibility; #90 browser automation/MCP/event agents; #89 parallel agents/worktrees/resumable jobs; #170 project deletion/lease/GridFS recovery; #63 protected-main review and required checks.

**Safety status:** no production traffic, production credentials, protected-main branch, paid infrastructure or NEXUS write-capable tool permissions were changed. No PR was merged. Production remains NO-GO pending the previously recorded acceptance gates.


### Companion lint correction follow-up — 24 December 2026

PR #380 API CI run `51579397174` completed with failure in the four Python matrix jobs. The MongoDB integration, production smoke, web and desktop-security jobs succeeded. The failed step was Ruff lint, not a runtime/test failure. The exact diagnostics were two `SIM117` findings in the newly added lease tests: nested context managers should be combined into a single `with` statement.

Correction committed on the same PR branch:
- Commit: `03dd74c77f38a2150bf432819ecc8bcbb3427c70`
- Change: combine each `pytest.raises(...)` context with the lease context in one `with` statement; assertions and expected exception behavior are unchanged.
- PR #380 now points to this exact head and remains open/unmerged.
- Exact-head workflow results for this corrective commit were not yet returned at the latest lookup. Recheck before claiming validation.

Security Scanning passed on preceding head `d7d56364f3f1cd29efef432ec4543e69da10389a`; that result does not transfer to the new head. Issue #87 remains open and the two tests remain incremental coverage only.

### Exact-head workflow completion refresh — 24 December 2026

The following results were re-queried against the exact heads during this refresh:

| PR | Exact head | API CI | Security | Container / desktop | Interpretation |
|---:|---|---|---|---|---|
| #380 | `03dd74c77f38a2150bf432819ecc8bcbb3427c70` | Passed (run `51579673444`, all 8 jobs) | Passed (run `51579673784`, all 5 jobs including CodeQL) | Container passed (run `51579673450`) | Companion lease/journal validation increment only; issue #87 full transaction acceptance and the SQLite path TOCTOU review remain open. |
| #371 | `85acd0bf0837e7898516208c56496e1ef5d08701` | Passed (run `51579704961`, all 8 jobs) | Passed (run `51579705013`, all 5 jobs including CodeQL) | Desktop Release passed (run `51579705252`, Linux/Windows/macOS packaging; publish step skipped) | Documentation/research reconciliation branch validated at this head; remains open/unmerged. |

All jobs listed above completed successfully. The desktop release's asset-publishing step was skipped, so this is packaging validation, not a published release. Both PRs remain open and unmerged. These workflow results do not establish production acceptance or close their associated issues. No protected-main merge or production change is implied.

### MCP recursive-schema dispatch review — 24 December 2026

A source-level review of the current PR #379 gateway found that the schema narrowing loop processed only required properties, which could silently omit optional arguments. It also accepted unsupported JSON Schema keywords without enforcing their semantics, and the branch's live call path did not revalidate the argument object against the discovered schema immediately before dispatch.

Changes committed to PR #379:
- `375753298273ad39cebd4284de720810cc29eeaf`: retain all supported primitive properties (including optional ones); reject unsupported root/property keywords and unsupported additional-properties behavior; validate enum type compatibility and finite bounds; add a dispatch validator for exact keys, required fields, primitive types, bounds and enums; fail closed if the tool schema was not discovered in the current gateway session.
- `0addfd60c8dac90a618329da61109499a9f88624`: add regression tests for optional primitive properties, unsupported keywords, additional-properties behavior and invalid dispatch arguments.

PR #379 remains open/unmerged. Exact-head push workflows observed for commit `0addfd60c8dac90a618329da61109499a9f88624`:
- API CI run `51582004486`: pending.
- Security Scanning run `51582004404`: pending.

No green status is claimed. Recheck exact-head jobs and logs before relying on this change. This patch does not close MCP DNS rebinding, connection-time resolved-IP enforcement, deployment egress policy, OAuth audience/Origin checks or dynamic grant lifecycle/revocation.


## Live repository and workflow refresh — 2026-12-24 04:10 UTC−08

This refresh records the repository state observed during the latest follow-up. PR metadata was checked against the following exact heads:

| PR | Head SHA | State | Current observation |
|---:|---|---|---|
| #370 | `cfd1eda4b645a444f1c7ee6fefef9398f9360577` | Open, unmerged | API CI, container build and security scan completed successfully |
| #371 | `d12652abbcb0661c9b20f51aa31a4b573eee9211` | Open, unmerged | API CI and security scan pending; desktop release queued |
| #376 | `a538bcd15777e9b46b70c8c37c67f0b776df4a29` | Open, unmerged | API CI, container build and security scan completed successfully |
| #379 | `0addfd60c8dac90a618329da61109499a9f88624` | Open, unmerged | API CI queued; container build passed; security scan in progress |
| #380 | `03dd74c77f38a2150bf432819ecc8bcbb3427c70` | Open, unmerged | API CI, container build and security scan completed successfully |
| #381 | `3b29d193dcc4ffda155d1a915ca644b0761ea81e` | Open, unmerged | API CI, security scan and desktop release completed successfully |
| #365 | `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6` | Open, unmerged | Dependency remediation branch; previous exact-head checks passed, refresh before merge |
| #373 | `250f69e86f57a998c679a10148f26cfb6c8e08c9` | Open, unmerged | Desktop packaging branch; previous exact-head checks passed, refresh before merge |

A completed workflow is evidence only for the exact commit shown. Queued, pending or in-progress workflows are not passes. None of the above PRs is merged in the observed repository state.

### Active acceptance ledger

The current open issue search returned 13 tracked items: #195 dependency-gated execution; #87 Companion multi-file transactions; #86 repository indexing; #269 Actions runs pending with zero jobs; #88 governed NEXUS tool loop and verification/repair; #175 DOMPurify remediation; #84 production deployment; #265 MongoDB production readiness; #64 browser E2E/accessibility; #90 isolated browser automation and MCP; #89 parallel agents/worktrees; #170 project deletion and Companion/GridFS recovery; and #63 protected-main acceptance.

### Next source-level priorities

1. Keep NEXUS write tools disabled until durable approvals are consumed by the actual model-tool dispatcher and recovery/verification tests pass.
2. Resolve Companion SQLite lease-file race resistance with platform-specific safe-open semantics and adversarial symlink/reparse tests; do not treat a pre-open path check as race-free.
3. Enforce MCP endpoint trust at connection time, not only during URL parsing or redirect validation.
4. Complete repository-index deletion propagation, snapshot provenance and tenant-isolation acceptance.
5. Reconcile workflow scheduler runs that remain pending with zero jobs without weakening required checks.

This refresh is an evidence snapshot, not a declaration that all 30 modules or every repository file have been exhaustively audited. Production remains NO-GO.


## Follow-up repository snapshot — 2026-12-24 04:25 local

A fresh repository search returned 13 open tracked acceptance issues and the following active PRs. The module inventory remains 4 built foundations, 25 partial and 1 planned; no open PR is counted as merged implementation.

### Current active PR sample

| PR | Head SHA | State | Latest observed workflow state |
|---:|---|---|---|
| #371 | `a11c2ccd211ebfe2167f183f2feb222e46d6e3dd` | Open, unmerged | API CI pending; Security queued; Desktop Release queued |
| #379 | `0addfd60c8dac90a618329da61109499a9f88624` | Open, unmerged | Previously recorded container pass; refresh remaining workflows |
| #380 | `03dd74c77f38a2150bf432819ecc8bcbb3427c70` | Open, unmerged | Previously recorded API CI/container/security pass |
| #370 | `cfd1eda4b645a444f1c7ee6fefef9398f9360577` | Open, unmerged | Previously recorded API CI/container/security pass |
| #354 | `bf64b6d11cd0359d4c5a790acb0335bf532ef6e2` | Open, unmerged | TypeScript compiler-indexing slice; not complete multilingual repository intelligence |

The exact-head workflow query for PR #371 returned:
- API CI run `51582345798`: pending.
- Security Scanning run `51582345938`: queued.
- Desktop Release run `51582345978`: queued.

Do not report these as passed. The latest PR #371 commits in this branch are not yet validated by those workflows.

### Open issues re-confirmed

The latest GitHub open-issue search returned #195, #87, #86, #269, #88, #175, #84, #265, #64, #90, #89, #170 and #63. These remain acceptance obligations; the search result is not proof that no additional untracked engineering gaps exist.

### Autonomous work boundary

Routine source, test and documentation fixes may be prepared on feature branches. This does not authorize bypassing branch protection, merging without required review/checks, changing production traffic or secrets, paying for infrastructure, or enabling NEXUS write-capable tools before the live authorization and recovery gates pass. No persistent background work is implied between sessions.

### Remaining completeness limitation

This inventory is not yet a file-by-file audit. A true no-omission audit must enumerate and map repository routes, UI components/states, workers, database collections/indexes, workflow jobs, provider adapters, deployment configuration and external integration contracts to module-level acceptance evidence. The current report explicitly does not claim that exhaustive mapping has been completed.


## Follow-up source work — repository-index workspace path validation

A source-level follow-up was committed on 2026-12-24 to PR #382, stacked on the TypeScript compiler-indexing work in PR #354.

- PR: https://github.com/helloinnovators1/odeistudio/pull/382
- Latest checked head: `0b079f429144574cbc14082debc30dab70814c6a`
- Commit `a3492ecde85246ecbdcb62ea4b6ba5ec3682e81b`: reject symbolic links in every component of the supplied workspace-root path, not only the final directory.
- Commit `0b079f429144574cbc14082debc30dab70814c6a`: add regression coverage for a workspace reached through a symbolic-link parent directory, in addition to a symbolic-link root.

Exact-head push workflows observed for this head:
- API CI run `51582866331`: pending.
- Security Scanning run `51582866544`: pending.
- No completed exact-head result was available at the time of this snapshot.

The PR is open and draft. It reports mergeable at the latest metadata refresh, but remains stacked on the desktop/dependency remediation branch and requires review and exact-head checks. This change reduces symlink traversal exposure; it does not eliminate time-of-check/time-of-use races in ancestor path resolution. Platform-specific descriptor-relative traversal and race-injection acceptance remain outstanding.

This work is an incremental security correction for M13 repository intelligence and issue #86. It does not complete persistent indexing, deletion propagation, multilingual indexing, tenant-scoped retrieval, or authenticated UI provenance. Production remains NO-GO.


## NEXUS implementation classification correction — 2026-12-24

PRs #237, #238, #240 and #241 are closed as merged; exact-head API CI, Security Scanning and (where present) API Container Build passed when queried. These deliver approved test-engineer specialist execution, isolated worker execution, reviewer access to bounded same-task/same-snapshot execution evidence, and governed Anthropic tool calling. PR #219 is also merged and propagates client disconnect cancellation into streaming provider calls with bounded timeouts. Accordingly M28 is now classified **Partial**, not Planned. The module totals are **4 foundation, 25 partial, 1 planned**; M29 remains Planned. This is not completion of issue #88: live durable approval-to-dispatch, full owner approval/apply/retest/repair acceptance, restart recovery and production worker/provider acceptance remain outstanding. NEXUS write-capable tools remain disabled until the security gate is satisfied.


## Engineering status refresh — 2026-12-24 (latest observed PR heads)

The following records supersede older workflow snapshots above where they refer to the same PR. Each PR remains open, draft and unmerged unless otherwise stated.

| PR | Latest observed head | Latest evidence | Remaining qualification |
|---|---|---|---|
| #371 | `33f45bc09616c1d490b499ce0a8785d0d2b678d3` | API CI, Security Scanning and Desktop Release passed | Documentation/catalogue branch; review and merge still pending |
| #380 | `693a49b359e85442209ebc39848af4dfbeb619db` | API CI eight jobs passed; Security Scanning five jobs passed; API Container Build passed | Incremental lease/journal file metadata hardening; not full issue #87 transaction acceptance |
| #385 | `9794690f796b6db1d1d3f4c1844dbb0ee6a5b96c` | API CI passed; API Container Build passed | Security CodeQL analysis still running at latest poll; TOCTOU remains |
| #354 | `bdd5fdca61c0fd373274199245ffe2c1c506d352` | MongoDB integration and Ubuntu Python 3.10 jobs passed; Windows jobs and web jobs in progress; security scanning queued/running | TypeScript indexer ancestor-symlink regression; not complete M13 acceptance |
| #383 | `d0c5b5bea64f6b29c17e962b193eb68955389581` | New commit adds Unicode DNS dot-separator regression cases; no exact-head workflow result returned yet | Hostname normalization only; no connection-time DNS/IP pinning or rebinding defense |
| #384 | `433738212881c23b65c2154a8fa2a3e793d41ff1` | Earlier exact-head API CI, Security Scanning and container build passed | Ancestor lstat/realpath guard is not race-free descriptor-relative traversal |
| #315 | `ee61d6a100c0b75b45f9b4e890f2d41d187600aa` | Typography stylesheet audit documented; no exact-head workflow result returned | Audit covers four tracked web stylesheets only; native and independently hosted surfaces remain to inspect |

### New MCP endpoint regression coverage

PR #383 now tests Unicode DNS separator equivalents (U+3002, U+FF0E and U+FF61), including terminal separators, so special-use suffix checks are applied after IDNA normalization. This is a regression-test addition, not proof of DNS safety. Connection-time resolution, address validation and egress enforcement remain separate security requirements.

### Google Fonts coverage audit

PR #315 now records a scan of the four tracked web CSS files on its branch. Explicit font-family declarations use shared sans/monospace tokens in the inspected files. This does not prove ecosystem-wide adoption: separately hosted apps, native desktop, embedded webviews, offline font loading and visual consistency still require validation.

### Status interpretation

A workflow that is queued or in progress is not passed. A passed feature-branch workflow does not mean its PR has been merged, deployed or accepted in production. The module inventory remains 4 foundation, 25 partial and 1 planned; this is a logical-module classification, not a count of completed production services.

## Engineering continuation — 2026-12-24

The current logical inventory remains **30 modules: 4 foundations, 25 partial and 1 planned**. The global research and live engineering evidence documents have been refreshed on this branch.

### Newly inspected feature-branch evidence

- PR #380 head `693a49b359e85442209ebc39848af4dfbeb619db`: API CI, Security Scanning and API Container Build passed. This covers Companion lease/database-file boundary hardening and simulated Windows reparse-point tests; it is not issue #87 transaction acceptance.
- PR #385 head `9794690f796b6db1d1d3f4c1844dbb0ee6a5b96c`: API CI, Security Scanning and API Container Build passed. Nested filesystem reparse-point traversal and stale-index eviction regression coverage improved; handle-relative race-free traversal remains outstanding.
- PR #354 head `bdd5fdca61c0fd373274199245ffe2c1c506d352`: API CI and Security Scanning passed for the TypeScript workspace-root ancestor guard. This remains a bounded indexing slice, not complete M13.
- PR #315 head `ee61d6a100c0b75b45f9b4e890f2d41d187600aa`: API CI and Security Scanning passed for the documented technical typography slice. Native desktop and independently hosted module audits remain outstanding.
- PR #383 head `d0c5b5bea64f6b29c17e962b193eb68955389581`: API Container Build passed; API CI and Security Scanning were still running/queued at latest inspection. Unicode hostname canonicalization does not replace connection-time DNS/IP and egress controls.
- PR #371 research update commit `878e686217a411d1cdd0a0295e829a601666d7e4`: research document updated; exact-head workflows had not yet returned.

These are feature-branch results only. No PR merge, production configuration change or NEXUS write-tool activation is claimed. Revalidate every PR head before review; do not inherit older CI results after a commit changes.

## Live engineering refresh — 24 December 2026

### Repository-index validation hardening

PR #385 adds constructor validation for resource limits before workspace filesystem inspection. The new regression cases ensure booleans, floats, strings and null values are rejected without touching a nonexistent workspace. Latest source/test head: `12dd1c2bc68e1d5a0fb860c1248b09647aeb1f90`.

Exact-head push workflows observed:
- API CI run `51601430092`: pending; Jobs API returned zero jobs at the observation time.
- Security Scanning run `51601430025`: pending; Jobs API returned zero jobs at the observation time.

This code change is not yet CI-validated. PR remains Draft and unmerged.

### CI scheduling issue #269

A separate live inspection of PR #380 showed that API CI and Security Scanning had created their expected jobs (8 and 5 respectively), but those jobs were queued at observation; API Container Build passed. This demonstrates that scheduling is not uniformly blocked across all current runs. PR #385's two fresh push runs still had zero jobs at observation. The issue remains open; repository/organization runner, billing and Actions control-plane settings are not exposed by the connected API, so root cause cannot be asserted. No checks or branch protections were weakened.

### Research refresh

The global research document now includes NL2Repo-Bench, Spec2Repo, SWE-Marathon, Doc2Harness, agent-framework empirical study and Last Secure Code Benchmark, with explicit implementation implications and a warning that research is not implementation evidence.

## Additional live update — 24 December 2026

### PR #385 exact-head pull-request workflows

The latest pull-request event runs for head `12dd1c2bc68e1d5a0fb860c1248b09647aeb1f90` report:
- API Container Build: success.
- Security Scanning: success.
- API CI: success.

This supersedes the earlier pending observation for this exact head. PR #385 remains open and unmerged; passing CI does not establish the full repository-index acceptance criteria or eliminate Windows handle-race concerns.

### PR #376 governed approval completion validation

Added defensive validation at the durable approval-store completion boundary:
- Reject malformed/noncanonical approval IDs before querying storage.
- Reject non-string or non-terminal completion states without leaking an unhashable-type exception.
- Added parameterized regression tests for malformed identifiers and statuses.

Latest head: `da54220fbb57ca0056dfce576db281a2af76fade`.
PR #376 remains open and stacked. No workflow run was returned for this exact head in the current push or pull-request lookup, so the new change is awaiting CI evidence.

### Research document

The global research document now includes verified OWASP agent/MCP security guidance, HarnessSecurity-Bench, NL2Repo-Bench, E2E-SWE, RoadmapBench and project-continuity research. Each is explicitly recorded as research evidence, not proof of ODEI implementation.

## Additional NEXUS recovery-worker hardening — 24 December 2026

PR #376 now validates recovery-worker polling intervals before starting the loop:
- Reject booleans, strings, NaN and positive/negative infinity.
- Reject zero/negative intervals and intervals above one hour.
- Preserve bounded integer batch-size validation.
- Added eight parameterized regression cases; invalid configuration must be rejected before the store is called.

Source commit: `4b59cd4f31cbed39ce4284072e2b48d968216489`.
Test commit: `fc1325dda58b806edf3785c772e55856884d3567`.

PR #376 remains open/draft and stacked. No exact-head workflow run was returned for the latest commit at observation time. The change is therefore awaiting CI evidence. It does not complete the live NEXUS approval-to-dispatch bridge or crash reconciliation.

## Latest autonomous engineering update — 24 December 2026

### PR #385 repository-index scan budget

The indexer now counts every candidate file yielded by the safe workspace walk against `max_files`, including candidates subsequently skipped because they contain binary data or secrets. This prevents a workspace from evading the configured scan-work budget by presenting many files that are not added to the final index.

- Implementation commit: `05639e14920e818bb53fe703793f078ee748358d`.
- Initial regression-test commit: `5c7a91467e44397ead0fab50015bee50edcf70d6`.
- Test-fixture correction: `629a3c013e7b0d3af7bb0a09a2cd5729b8912391`, which uses an actual NUL byte in the binary fixture.
- Latest PR head: `629a3c013e7b0d3af7bb0a09a2cd5729b8912391`.

The latest exact-head workflow lookup returned no runs yet. Do not infer success from earlier PR #385 commits. The corrected regression test still requires execution in CI. The change bounds yielded file candidates; it does not claim a bound on directory traversal metadata operations or eliminate filesystem race conditions.

### Current workflow observations

- PR #385 latest head: no exact-head pull-request workflow runs returned at latest inspection.
- PR #376 head `fc1325dda58b806edf3785c772e55856884d3567`: API Container Build passed; API CI in progress; Security Scanning queued.
- PR #371 head `3b84f3397bda1182a2b33280cb3bc1dceae6ed75`: Security Scanning passed; API CI pending; Desktop Release in progress.
- PR #380 head `dec63d13ac366a97edf105408360230843186aa9`: API CI, Security Scanning and API Container Build passed.
- PR #386 head `cc60cd1d913b357e46f7b9498d65c0e30c877993`: API CI, Security Scanning and API Container Build passed.

All listed PRs remain open at this observation. No merge, production deployment or NEXUS write-tool enablement is implied.

### CI follow-up for corrected PR #385 test fixture

A follow-up lookup using the `push` event (rather than only `pull_request`) found exact-head runs for corrected head `629a3c013e7b0d3af7bb0a09a2cd5729b8912391`:

- API CI run `51603361145`: pending at observation.
- Security Scanning run `51603361155`: pending at observation.
- No API Container Build run was returned for this push event.
- The prior pull-request event lookup returned no runs.

This corrects the earlier statement that no exact-head workflows had been created: push-triggered runs exist, but are not yet passed. Recheck the PR event and job state before acceptance.

### Live PR/CI re-audit

Repository PR metadata confirms the following remain open, draft and unmerged: #385, #376, #380, #386, #371, #383, #379 and #370.

Exact-head workflow observations:

- PR #385, head `629a3c013e7b0d3af7bb0a09a2cd5729b8912391`: pull-request API CI pending (run `51603372266`), Security Scanning queued (`51603372371`), API Container Build in progress (`51603372249`). Push API CI and Security runs `51603361145` / `51603361155` were queued at recheck. Jobs API for the earlier push runs returned empty arrays; do not count as passes.
- PR #376, head `fc1325dda58b806edf3785c772e55856884d3567`: API CI `51602735977`, Security `51602736069`, and Container Build `51602735958` completed successfully on pull_request event.
- PR #380, head `dec63d13ac366a97edf105408360230843186aa9`: API CI `51601199413`, Security `51601199352`, and Container Build `51601199354` completed successfully.
- PR #386, head `cc60cd1d913b357e46f7b9498d65c0e30c877993`: API CI `51600232537`, Security `51600232501`, and Container Build `51600232498` completed successfully.
- PR #371, current documentation head `de37446b4a2b69e1da824e92d25aab9c2b3b4539`: API CI `51603545762` pending, Security `51603545692` pending, Desktop Release `51603545719` queued.

Issue #269 remains an Actions scheduling investigation, not permission to bypass required checks. Its historical evidence shows delayed job materialization can resolve on subsequent runs; current PR #385 still needs jobs to materialize and finish on its corrected head.

Issue #86 remains open. Existing indexing has project-scoped chunks, snapshot provenance, stale-index checks and exact/semantic search pathways; Python AST symbols are a slice, not complete multi-language references/dependency graph coverage. Do not claim configured semantic indexing without a live provider/index and measured tests.

All PRs remain unmerged. These workflow results do not close their full issue acceptance criteria or authorize production changes.

### Repository-index resource-limit exception regression — PR #387

Opened stacked Draft PR [#387](https://github.com/helloinnovators1/odeistudio/pull/387), branch `fix/repository-index-budget-exception-propagation-20261224`, exact head `65807f4c7ab18706a02b2cc81e03256d9c793f27`, based on PR #385 head `629a3c013e7b0d3af7bb0a09a2cd5729b8912391`.

Code review found a concrete resource-limit enforcement defect in `RepositoryIndex.rebuild_or_update()`: `RepositoryIndexError` inherits from `ValueError`, and the generic `except ValueError` path-containment handler swallowed resource-limit errors, including cumulative `max_total_bytes` violations. The scan could continue rather than fail closed. PR #387 re-raises `RepositoryIndexError` before handling generic `ValueError`, and adds a regression test asserting that the byte-budget violation aborts without publishing an index revision.

Validation status at observation:
- Push API CI run `51603899477`: pending; Jobs API returned zero jobs.
- Push Security Scanning run `51603899385`: pending; Jobs API returned zero jobs.
- No pull_request-event runs returned yet.
- No passing CI claim. PR #387 is intentionally stacked on #385 and remains draft/unmerged.

This finding reinforces that configured scan budgets must fail closed; it does not establish complete filesystem traversal bounds or race-free Windows handle-relative traversal.

### Repository-index directory-enumeration budget — PR #388

Opened stacked Draft PR [#388](https://github.com/helloinnovators1/odeistudio/pull/388), branch `fix/repository-index-bound-directory-enumeration-20261224`, exact head `5a3088c95e8144b60be3b4a3723a9d58d666f23d`, based on PR #385 head `629a3c013e7b0d3af7bb0a09a2cd5729b8912391`.

Code review found that the Python repository indexer's file-candidate budget did not bound directory traversal. The previous `os.walk` implementation materialized directory entries before yielding and empty/ignored directory trees did not consume the indexed-file budget. PR #388 replaces it with incremental `os.scandir` traversal, caps all encountered filesystem entries (including directories), fails closed on excess, and adds a regression test for empty directory trees.

Validation status at observation:
- PR #388 push API CI run `51604190326`: pending.
- PR #388 push Security Scanning run `51604190254`: pending.
- PR #387 push API CI `51603899477` and Security Scanning `51603899385`: pending.
- PR #385 earlier push API CI `51603361145`: passed; Security Scanning `51603361155`: passed. Newer security runs `51603871114` and `51604141799` remain queued; PR-event API CI `51603372266` passed and Container Build `51603372249` passed, while PR-event Security `51603372371` remains queued.
- These PRs remain draft/unmerged; no full repository-index acceptance is claimed.

The new traversal bounds total encountered entries but still requires cross-platform CI and adversarial filesystem testing, including Windows reparse-point behavior and concurrent mutation.

### Exact-head CI recheck — 2026-12-24 (latest)

- PR #385 head `629a3c013e7b0d3af7bb0a09a2cd5729b8912391`: pull_request API CI `51603372266`, Security Scanning `51603372371`, and API Container Build `51603372249` all completed successfully.
- PR #387 head `65807f4c7ab18706a02b2cc81e03256d9c793f27`: pull_request API CI `51603918208` completed successfully (8/8 jobs); Security Scanning `51603918203` completed successfully (5/5 jobs); API Container Build `51603918180` completed successfully.
- PR #388 head `5a3088c95e8144b60be3b4a3723a9d58d666f23d`: API Container Build `51604212004` completed successfully; API CI `51604212071` and Security Scanning `51604212293` remained in progress at the last inspection. API CI had web and Windows 3.12 jobs in progress, with other jobs queued; Security had CodeQL in progress and remaining jobs queued.
- PR #371 exact-head API CI and Security jobs were pending with zero jobs returned; Desktop Release had Linux packaging passed, Windows in progress and macOS queued.
- PRs #385, #387 and #388 remain open, draft and unmerged. Passing exact-head checks do not close the corresponding security acceptance issues or establish production readiness.

### Global research refresh — 2026-12-24

Newly checked primary guidance reinforces the existing ODEI architecture:
- OWASP AI Agent Security guidance emphasizes least privilege, independent policy enforcement, exact-action approvals, short-lived authorization, replay protection, fail-closed behavior, bounded loops, and independent adversarial testing.
- OWASP MCP Security guidance emphasizes explicit consent, full argument previews, tool-definition pinning and change detection, server vetting, execution-time authorization, output minimization, and central audit logging.
- OWASP DevSecOps AI Agent/MCP guidance adds independently enforced pre-execution checks, managed policy that agents cannot edit, network egress restrictions, short-lived task identities, and logs outside agent control.
- "From Tasks to Projects: Long-Horizon Software Engineering Agents" (Dec 14 2026) finds that agent performance degrades when subsequent work builds on its own prior changes; conversation history alone does not resolve this. It motivates retained-functionality and active-requirement conformance tracking.
- E2E-SWE (Sep 29 2026) evaluates 186 whole-repository generation tasks across 11 languages and reports substantial headroom, supporting independent hidden acceptance suites rather than self-reported agent success.

Architecture implications: preserve an independently enforced authorization boundary; bind approvals to exact normalized actions and single-use dispatch; keep MCP server/tool versions pinned; record obligations and retained functionality across tasks; and measure outcomes with independent tests. These are research inputs, not evidence that every corresponding ODEI capability is implemented.

### Follow-up repository-index integrity fix — 2026-12-24

- PR #390: [fail closed on incomplete directory scans](https://github.com/helloinnovators1/odeistudio/pull/390), branch `fix/repository-index-fail-closed-scan-errors-20261224`.
- Finding: PR #388 bounded directory traversal, but `_walk()` still silently skipped a directory when `os.scandir` failed, and skipped entries whose no-follow stat failed. The caller could then publish an incomplete replacement index and evict previously indexed files as though the scan had completed.
- Fix: convert directory-open, directory-iteration and entry-stat failures into `RepositoryIndexError`, preventing publication of a partial index. Added regression coverage that denied root enumeration leaves revision and indexed files unchanged.
- Latest head observed: `d8b263862e557d3f681057a599f0493eec3e9a00`. CI had not yet appeared in the workflow list at inspection. PR is open/draft and stacked on #388; independent review and exact-head CI remain required.
- This strengthens completeness semantics but does not eliminate filesystem TOCTOU risks; handle-relative traversal and cross-platform adversarial testing remain separate acceptance work.

### Traversal lint follow-up — 2026-12-24

- The first PR #388 API CI completed with failure in the Python lint step on all four Python 3.10/3.12 Linux/Windows jobs. The only reported diagnostic was Ruff C413 on `reversed(sorted(child_directories))`.
- Updated PR #388 to the equivalent explicit descending sort `sorted(child_directories, reverse=True)`; applied the same ordering expression to PR #390's stacked branch.
- New commits: #388 `dd4234d77f85b54fcc694fca837ba567c0708b8b`; #389 `e67ae9ccbe411f4c10f318c1f33dd467aa8a475c`. Fresh exact-head workflow runs were not yet visible at the last poll.


### Follow-up PR stack reconciliation — 2026-12-24

- The initial PR #389 branch was superseded after the traversal lint correction changed the PR #388 base. Its fail-closed changes were reapplied directly on the latest PR #388 head in PR #390.
- PR #389 is closed as superseded; PR #390 is the active review target and is mergeable against the latest #388 branch. Exact-head CI is pending.

## Global research refresh — 2026-12-24 (long-horizon continuity, security and evaluation)

New literature checked for this update:

- **Long-Horizon Software Engineering Agents: From Tasks to Projects** (survey, surfaced 2026-12-22): the survey reports a large performance drop when agents continue from their own prior patches rather than reference-fix states; retaining dialogue alone does not close the gap. It recommends measuring retained functionality and conformance to currently active requirements across stages. Engineering implication: NEXUS needs a durable project-obligation ledger, regression verification on previously accepted behavior, and selective-revision evidence, not just longer context or chat history. https://longhorizonswe.github.io/
- **A focused survey of code agent security: Attacks, defenses, and evaluation** (Information and Software Technology, Nov 2026): maps attack chains across tools, memory, and supply chain; argues current benchmark coverage underrepresents memory, supply-chain and adaptive-attack risks. Engineering implication: test cross-tool and persistent-state attack chains, not just isolated prompt injection or static analysis. https://doi.org/10.1016/j.infsof.2026.108288
- **Large Language Models at the Intersection of Software Engineering and Software Security** (Aug 2026): proposes an assurance view separating functional correctness, security, operational reliability, evidence provenance and agent authority. Engineering implication: ODEI acceptance reports should make these independent dimensions visible and must not treat passing tests as proof of authorization or security. https://arxiv.org/abs/2608.21107
- **OpenHands Benchmarks**: currently lists SWE-Bench, SWE-Bench Pro, GAIA, Commit0, multimodal frontend, testing and information-gathering evaluations. Engineering implication: ODEI's evaluation harness should include issue resolution, greenfield, frontend, testing, information gathering and safety tasks, with reproducible harness versions. https://github.com/OpenHands/benchmarks
- **OpenHands Index benchmark audit**: a documented Commit0 benchmark flaw allowed agents to inspect full Git history and recover stripped code; shallow clones corrected the shortcut and materially changed scores. Engineering implication: ODEI evaluation environments must remove hidden solution leakage, audit tool traces for reward hacking, and version verifier/environment artifacts. https://hub.openhands.dev/blog/analyzing-and-improving-openhands-index

Research synthesis updates:
1. Measure project continuity with retained-functionality and active-requirement conformance across sequential tasks.
2. Add persistent-memory and supply-chain threat chains to security tests.
3. Report correctness, security, authority, reliability, provenance, cost and recovery separately.
4. Include benchmark anti-leakage and trajectory audits as part of evaluator integrity.
5. Use multi-agent decomposition only where work is separable and independently verifiable; report coordination cost and failure modes.

These are research requirements, not claims that the corresponding modules are already implemented.


## Latest exact-head engineering follow-up — 2026-12-24 (repository-index regression correction)

- PR #388 latest head: `6334b1bc956f8a1020b468994ecfefd0d2e17d40`. Its Windows reparse-point regression fixture was corrected to simulate `DirEntry.stat(follow_symlinks=False)` metadata at the actual `os.scandir` traversal boundary. This replaces the earlier fixture that mocked `Path.lstat()`, which the new traversal no longer calls. No exact-head pull-request workflow run was returned for this head at the latest inspection; validation is outstanding.
- PR #390 latest head: `a7e84de6f1cdf143c26a15cfac567de7a64efe57`. The same regression fixture correction was committed on the stacked fail-closed branch. Fresh exact-head runs were created: API CI `51606230273`, Security Scanning `51606230275`, and API Container Build `51606230299`; all were queued/pending at inspection. Do not count them as passing.
- PR #390 remains stacked on PR #388. Its fail-closed scan behavior prevents partial index publication when directory enumeration or no-follow entry-stat fails. The code still uses path-based follow-up operations after enumeration; do not claim race-free handle-relative traversal. Cross-platform adversarial tests and exact-head CI remain acceptance requirements.
- PR #371 latest head remains `0709e5ed38a7c72dfbf56e91f61d5a8329759e38`: API CI `51605244529` completed successfully; Security Scanning `51605244520` was pending and Desktop Release `51605244535` queued at inspection.
- Issue #269 remains open. The latest evidence documents delayed/temporarily missing job materialization on some runs, followed by later job creation on others. The connection does not expose organization runner, billing/policy or GitHub Support controls; do not weaken workflows or required checks to work around the scheduling uncertainty.
- Issues #86 and #88 remain open. Repository-index acceptance still includes tenant isolation, deletion propagation, language-aware symbols/references, retrieval quality and authenticated UI provenance. NEXUS acceptance still requires the complete owner-approved execution, companion apply, fresh-snapshot verification, bounded repair and human acceptance lifecycle.
- These updates are feature-branch commits and CI observations only. They do not constitute merges, complete issue acceptance or production readiness.


## TypeScript repository-indexer hardening — 2026-12-24 (PR #354)

- PR #354 latest head: `7385d8096e167e067f2475a3d52fa7b577e8a13d`.
- Replaced recursive `readdirSync` discovery (which materialized every entry in a directory before enforcing any budget) with incremental `fs.opendirSync` / `Dir.readSync` enumeration.
- Added a global 20,000-entry budget counting directories and files, including empty/ignored directory entries encountered during traversal. Overflow fails closed.
- Replaced recursive directory descent with an explicit stack to avoid call-stack exhaustion on deeply nested trees. Entries and final file paths are sorted for deterministic output.
- Added a regression creating 20,001 empty child directories and asserting the indexer rejects the workspace on the entry budget.
- Exact-head API CI run `51606642250` and Security Scanning run `51606642282` were queued at inspection. No pass is claimed.
- This bounds directory-entry enumeration and recursion depth, but does not make path-based directory opens race-free against concurrent filesystem mutation. The indexer remains an offline primitive and not a tenant authorization boundary or complete persistent repository-intelligence service.


## Global research refresh and exact-head validation — 2026-12-24

### Research refresh

- A 2026 survey of AI coding agents identifies long-horizon persistent state, agent interoperability, repository context, and evaluation limitations as open engineering directions: https://link.springer.com/article/10.1007/s41019-026-00371-9
- E2E-SWE evaluates 186 whole-repository generation tasks across 11 languages; reported pass@1 ranges from 11.7% to 67.7% across evaluated models, reinforcing the need for independent hidden acceptance tests: https://arxiv.org/abs/2609.38335
- RoadmapBench evaluates 115 long-horizon upgrade tasks across 17 repositories and five languages; its reported strongest configuration resolves 39.1%, underscoring the gap between issue-level fixes and multi-file roadmap work: https://arxiv.org/abs/2605.15846
- SWE-Marathon evaluates 20 multi-hour software engineering tasks and combines tests with audit scripts, parity and performance gates; its authors report the strongest evaluated configuration below 30% pass@1: https://www.swe-marathon.org/swe-marathon-paper.pdf
- A November 2026 code-agent security survey analyzes 82 studies and describes attack chains across tools, memory and supply chain: https://www.sciencedirect.com/science/article/pii/S0950584926002776
- SecRepoBench evaluates secure code completion across 318 tasks in 27 C/C++ repositories and 15 CWE categories: https://obj.umiacs.umd.edu/secrepobench/2504.21205v3.pdf
- Engineering implication: ODEI acceptance must combine functional tests, security tests, provenance, bounded resource use, and long-horizon recovery; a single test suite or model-generated evidence is insufficient.

### Exact-head CI refresh

- PR #388 head `6334b1bc956f8a1020b468994ecfefd0d2e17d40`: API CI run `51606247563` completed with all eight jobs successful; Security Scanning run `51606247664` completed with all five jobs successful; API Container Build `51606247886` passed.
- PR #390 head `a7e84de6f1cdf143c26a15cfac567de7a64efe57`: API Container Build `51606230299` passed. API CI run `51606230273` still had queued jobs at inspection; Security run `51606230275` still had a queued web dependency audit. Not yet a complete green result.
- PR #354 head `7385d8096e167e067f2475a3d52fa7b577e8a13d`: API CI `51606642250` queued; Security `51606642282` had some completed checks and remaining queued/in-progress jobs. Not yet a complete green result.
- PR #371 documentation head `17ae837af5714cd76a306db34c8f2d713700127a`: API CI and Security were pending at inspection; Desktop Release packaging was in progress. No completion claim.
- All referenced PRs remain open and unmerged. Passing CI on PR #388 does not imply merge or production readiness.


## Nested incomplete-scan regression — PR #390 follow-up (2026-12-24)

- Added a regression test where root-level files are discovered before a nested directory enumeration fails with `PermissionError`.
- The test asserts that no partial revision, file inventory or searchable content is published after the nested scan failure.
- Commit: `525c14879080fd12f7357fb8f5e10be39de454a1` on `fix/repository-index-fail-closed-rebased-20261224`.
- The commit has been pushed to the existing draft PR #390. Exact-head workflow runs were not yet returned at the time of this update; validation is outstanding.
- This test strengthens fail-closed publication semantics. It does not resolve path-based filesystem TOCTOU races; the indexer must not be described as race-free against concurrent filesystem mutation.


## Repository indexer fail-closed follow-up — PR #390

- Added nested-directory-open failure coverage: root-level candidates discovered before a nested `scandir` denial must not become a published partial index.
- Added entry-metadata failure coverage: if `DirEntry.stat(follow_symlinks=False)` fails, the scan aborts with `RepositoryIndexError` and publishes no revision or searchable content.
- Nested-scan regression commit: `525c14879080fd12f7357fb8f5e10be39de454a1`.
- Entry-stat regression commit: `224d14f99a93e0561a2e0fca6a3aa21e55970471`.
- Both changes are on the existing PR #390 branch. Exact-head CI must be checked against the newest commit before claiming validation.


## Global research refresh — agentic software engineering and security

### Long-horizon capability and project continuity

- **Long-Horizon Software Engineering Agents: From Tasks to Projects** (2026 survey) emphasizes that real software projects accumulate constraints and changes across tasks; evaluation must account for continuity rather than isolated issue completion: https://longhorizonswe.github.io/
- **LoLBench** evaluates 100 enhancement tasks across 29 large software systems. Its report identifies code localization as a major bottleneck and reports improvements when agents receive reference-derived file trees and API specifications: https://arxiv.org/abs/2609.37143
- **MACBench** evaluates evolving requirements over 699 dialogue turns and 956 evaluation items, with both intermediate viability and final artifact quality: https://aclanthology.org/2026.emnlp-main.2172v1.pdf
- **E2E-SWE** evaluates 186 complete repository-generation tasks across 11 languages and reports pass@1 between 11.7% and 67.7% across evaluated models: https://arxiv.org/abs/2609.38335
- **RoadmapBench** evaluates 115 multi-target upgrade tasks across 17 repositories and five languages; its strongest reported result resolves 39.1%: https://arxiv.org/abs/2605.15846

Engineering consequences for ODEI:
1. Maintain an explicit project-obligation ledger and dependency graph across sessions.
2. Retrieve repository file trees, API contracts, ownership and dependency context before planning edits.
3. Run intermediate viability checks after each coherent change, not only at the end.
4. Track requirement satisfaction and regression evidence across turns.
5. Benchmark NEXUS on ODEI's own real issue and roadmap tasks, measuring correctness, cost, latency and recovery.

### Agent and MCP security

- **OWASP AI Agent and MCP Security guidance** recommends least agency, short-lived task-scoped credentials, isolation, egress controls, tool-definition pinning, exact-action approvals, independent pre-execution checks and fail-closed behavior: https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/
- **OWASP MCP Security Cheat Sheet** highlights tool poisoning, rug-pull changes, confused-deputy risks and explicit consent for sensitive tool calls: https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet
- **OWASP AI Agent Security Cheat Sheet** recommends separating proposal from execution, binding approval to exact actor/tool/resource/arguments, replay protection, audit and fail-closed policy: https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- **2026 code-agent security survey** reviews 82 studies and describes chained attacks across tools, memory and supply chain: https://www.sciencedirect.com/science/article/pii/S0950584926002776

Engineering consequences for ODEI:
1. Keep proposal and execution as separate trust domains.
2. Bind approvals to normalized arguments and exact resources, with one-use dispatch semantics.
3. Keep external content and tool descriptions untrusted; pin and re-review schemas.
4. Enforce least-privilege identities, task-scoped credentials and sandbox/egress limits.
5. Require independent human review for merge, deployment, deletion and other high-impact operations.

### Repository indexing follow-up

PR #390 now adds both nested-directory-open failure and entry-metadata failure regression tests. The latter verifies that an error from `DirEntry.stat(follow_symlinks=False)` aborts indexing without publishing a revision or searchable content.

Latest code commit: `224d14f99a93e0561a2e0fca6a3aa21e55970471`. Its exact-head API CI and Security Scanning were pending and the container build queued at the latest inspection. No validation pass is claimed.


## Exact-head update — PR #390 validation complete (2026-12-24)

PR #390 head `cc194947c9e52e002efbc8363c0cafd522b950f2` now has all required workflows completed successfully:
- API CI: 8/8 jobs passed, including Python 3.10/3.12 on Ubuntu and Windows, MongoDB replica-set integration, web/browser E2E, desktop security and production-smoke compatibility.
- Security Scanning: 5/5 jobs passed, including dependency audits, CodeQL and secret scanning.
- API Container Build: passed.

PR #390 remains open and Draft pending review and protected-branch merge. This exact-head CI result is not a production-readiness claim. The current catalogue remains 4 foundational, 25 partial and 1 planned modules. Production MongoDB network restriction and restore verification, credential rotation, production API/ODID/worker provisioning, and NEXUS durable approval-to-execution acceptance remain outstanding.


## Live acceptance ledger refresh — 2026-12-24

### NEXUS governed tool loop — issue #88

The issue remains open. The implemented feature stack includes governed tool use on Anthropic routes, owner-approved immutable snapshot/plan-step-bound test-engineer execution, an isolated worker bridge, cancellation foundations and bounded secret-redacted same-task/same-snapshot reviewer evidence. The test-engineer bridge is therefore implemented on the feature stack, not wholly absent. However, the full authenticated plan → owner approval → worker dispatch → durable continuation → proposal → owner approval → Companion apply → fresh snapshot → independent build/test → repair proposal → human acceptance journey is not yet accepted end to end. Fault injection for restarts, lease expiry, duplicate requests, concurrent supervisors, cancellation and audit failures remains required. Write-capable tools remain disabled until the durable approval-to-dispatch bridge is proven on the live model-tool loop.

### Companion transactions — issue #87

The issue remains open. Mainline has single-file signed apply foundations; open branches add journal/lease validation and recovery hardening. PR #392 head `a6d5d6dbf26b4d6b38b5b3dffd7cfe866a7176c7` passed API CI (8 jobs, including Windows Python 3.10/3.12 and MongoDB integration) and API Container Build. Security Scanning failed on the web DOMPurify dependency audit (Monaco transitive dependency, vulnerable versions through 3.4.18); this is separate from the Companion test. The PR's Windows test injects a Python interruption after native namespace mutation and then restarts the registry; it is not a hard OS process-kill/subprocess test. Full fault injection at every journal/write/rename/flush boundary, concurrency/conflict coverage, POSIX parity and target-device acceptance remain open.

### Repository intelligence — issue #86

The issue remains open. Existing project-scoped index/chunk services, immutable snapshot provenance, stale-index checks, exact/semantic pathways and Python AST symbol extraction are foundations. PR #390 head `cc194947c9e52e002efbc8363c0cafd522b950f2` passed API CI (8/8), Security Scanning (5/5) and API Container Build; it fails closed on root/nested directory enumeration and entry-stat errors, preserving the last complete index. PR #388 head `6334b1bc956f8a1020b468994ecfefd0d2e17d40` passed API CI, Security Scanning and Container Build for bounded directory enumeration. These are traversal safety/correctness improvements, not completion of persistent incremental multilingual indexing, reference/dependency graphs, deletion propagation, measured retrieval quality or tenant-isolation acceptance.

### Dependency remediation and documentation branch

PR #299 head `50deeaee3199f7941ccd903a4aede06ede7975f5` passed API CI, Security Scanning and Desktop Release; it carries the DOMPurify 3.5.1 override/lockfile correction and node-gyp compatibility update. It remains open and Draft. PR #371 documentation branch head `f311a982ce3f19ddbc85bf752e283087ed71f15e` has API CI and Security Scanning passed; Desktop Release is queued. PR #371 remains open and Draft. No feature branch is counted as merged mainline.

### Release boundary

The 30-module inventory remains 4 foundational, 25 partial and 1 planned. Production remains NO-GO pending database/network/restore readiness, credential rotation, ODID/API/worker provisioning, complete Companion and NEXUS acceptance, browser/desktop target acceptance and protected-main review. No production traffic change or write-tool enablement is claimed.
