# ODEI Studio Pull Request and Branch Reconciliation — 2026-12-03

## Current verified baseline

- Repository: `helloinnovators1/odeistudio`
- Default branch: `main`
- Main commit at this audit: `aceae134b7eb5acfeaa826aab2ecffd886bc4d06`
- Public repository; connected `helloinnovators1` account has Admin/Maintain/Write access.
- Recursive main tree: 387 entries; tree response was not truncated.
- Branches enumerated across both GitHub API pages: **156 branches / 153 distinct tip commits**.
- Open pull requests: **9**.
- Open engineering issues: **9**.
- Production decision: **NO-GO**. This audit does not verify external production infrastructure or authorize a deployment.

This document supersedes earlier 2026-12-03 reconciliation figures (145 branches and 10 open PRs), which described an earlier repository snapshot.

## Main branch protection — live verification

GitHub reports `main` as protected and exposes active repository ruleset [ODEI Studio - Protected Main](https://github.com/helloinnovators1/odeistudio/rules/28698756), ID `28698756`.

- Enforcement: `active`; target: `refs/heads/main` only.
- Pull requests required; one approving review; stale approvals dismissed; last-push approval required; review conversations must be resolved.
- Branch deletion and non-fast-forward updates blocked.
- No bypass actors; current user's bypass is `never`.
- Required check contexts: `API CI`, `Security Scanning`, `API Container Build`.

**Check-context defect and remediation:** the pre-fix main Actions check runs reported job-level contexts such as `web`, `mongodb-integration`, `Secret scanning`, and `build-and-smoke`, not the three contexts configured in the ruleset. PR [#172](https://github.com/helloinnovators1/odeistudio/pull/172) adds aggregate checks with the exact required names, names the container job correctly, and removes pull-request path filters from API CI/container build so required checks run for documentation-only and other PRs too. At its original exact head `ca07e557b86ce5417504c09f73fde35635b92355`, GitHub reported all three required contexts successful. Independent review remains outstanding; do not merge or self-approve it.

The connected integration can read the ruleset but cannot write repository Administration settings. No ruleset bypass or weakening was performed.

## Open pull requests and dependency decisions

| PR | Head / relationship | Current audit decision |
|---|---|---|
| [#172](https://github.com/helloinnovators1/odeistudio/pull/172) | Workflow check-context correction, based directly on main | Exact-head `API CI`, `Security Scanning`, and `API Container Build` passed at the original head. New documentation reconciliation is being added to the PR and will receive a fresh check run. Independent review required. |
| [#169](https://github.com/helloinnovators1/odeistudio/pull/169) | Current-main lifecycle/audit candidate; 34 commits ahead, 0 behind; 32 changed files | Exact-head API CI, Security Scanning and container checks were reported successful. No submitted independent review or inline review threads. Review audit atomicity, tenant isolation and write fencing before merge. |
| [#173](https://github.com/helloinnovators1/odeistudio/pull/173) | Intentionally stacked on #169 at `c5eb3c4181a6611404f316ffce35f5e8587af862` | Ports the unique pre-start NEXUS cancellation propagation from legacy #147, with requester/project/checkpoint checks and worker tests. Exact-head checks pending. Do not merge independently onto main before #169 is accepted. |
| [#147](https://github.com/helloinnovators1/odeistudio/pull/147) | Legacy stacked branch; compare to main: 87 ahead, 121 behind | Do not merge directly. Contains project-wide parallel-job drain and unique pre-start cancellation propagation. #173 ports only the latter behavior; the complete drain/recovery work remains to be reconciled and tested. Preserve branch. |
| [#149](https://github.com/helloinnovators1/odeistudio/pull/149) | Legacy stacked branch; 96 ahead, 121 behind | Durable companion cross-process write barrier. Reconcile onto a current-main lifecycle line; target Windows 10 build 18362 acceptance remains. Preserve branch. |
| [#150](https://github.com/helloinnovators1/odeistudio/pull/150) | Legacy stacked branch; 104 ahead, 121 behind | Snapshot archive checksum validation. Reconcile after companion barrier; preserve branch. |
| [#152](https://github.com/helloinnovators1/odeistudio/pull/152) | Legacy stacked branch; 116 ahead, 121 behind | GridFS upload-intent recovery. Reconcile after checksum validation; complete crash/fault-injection matrix remains. Preserve branch. |
| [#144](https://github.com/helloinnovators1/odeistudio/pull/144) | Older audit implementation; 36 ahead, 121 behind; 20 changed paths | Its changed-path set is contained in #169's 32-file changed-path set, and #169 describes itself as the current-main replacement. Keep #144 open until #169 is independently reviewed and safely merged or an explicit supersede decision is recorded. |
| [#171](https://github.com/helloinnovators1/odeistudio/pull/171) | Ruleset documentation-only PR, based on main | Still open and unmerged. Its documentation describes the ruleset as proposed; reconcile that text with the now-active live ruleset before merging. Preserve branch. |

No pull request was merged during this audit. No deployment was started.

## Branch inventory and preservation

Both pages of GitHub's branch list and both pages of pull-request history were enumerated:

- **157 branches**
- **154 distinct tip commits**
- **163 pull requests in history**
- **9 open pull requests**
- **9 branch names with no matching PR head in the complete PR history**

Three pairs share identical tip commits:

- `feat/companion-approved-patch-apply` and `feat/secure-patch-application` — `6f025d0be2ec9d34028389d339250eaebae30036`.
- `feat/nexus-agent-runtime-audit-events` and `integration/nexus-hardening-stack` — `e0b0cbc89a4b8372e474167dd8570063d6f2e5bc`.
- `production-deploy-scaffold/2026-11-23` and `production-deploy-scaffold-verified/2026-11-23` — `172d8fbe52e1dafaba4d5444abf180d46f248d75`.

Unassociated branch heads:

| Branch | Ahead / behind main | Reconciliation note |
|---|---:|---|
| `feat/companion-approved-patch-apply` | 30 / 536 | Duplicate tip with `feat/secure-patch-application`; old patch-approval implementation and tests; compare with merged approval/apply work. |
| `feat/mad-operational-telemetry` | 3 / 393 | Small unique telemetry delta; compare with current MAD telemetry/incident implementation. |
| `feat/nexus-chat-patch-generation-review-ui` | 5 / 537 | Old patch-generation UI/API tests; compare with current patch proposal flows. |
| `feat/nexus-execution-panel` | 25 / 402 | Old web execution-panel and workspace-archive work; preserve for UI reconciliation. |
| `feat/nexus-patch-drafts` | 5 / 539 | Old task/patch-draft client and tests; preserve pending reconciliation. |
| `feat/nexus-patch-rollback-journal` | 0 / 521 | Branch commits are reachable from main; no unique commits remain, but no deletion authorized. |
| `feat/project-deletion-execution-drain-rebased` | 35 / 121 | Diverged lifecycle/drain implementation; inspect unique behavior, never merge blindly. |
| `fix/nexus-project-load-stale-response-guard` | 1 / 206 | One unique stale-response guard commit; compare with current project-load generation guards. |
| `fix/worker-project-fencing-wiring` | 239 / 170 | Large divergent candidate spanning actual worker entrypoints, lifecycle fences, GridFS intents, transaction journal, companion and browser tests. Potentially valuable source, not merge-ready; reconcile file-by-file against #169, #173, #149 and #152. |

Only `main` is marked protected in the branch listing; its active ruleset is described above. Identical tips or a branch tip already reachable from main do not alone authorize deletion. **No branches were deleted, rewritten or force-pushed.** All unassociated and stacked branches remain preserved pending commit/file reachability and dependency review.

## Open issues and release blockers

- [#63](https://github.com/helloinnovators1/odeistudio/issues/63): main protection is now active; exact required-check correction is in #172; independent review and enforcement acceptance remain.
- [#64](https://github.com/helloinnovators1/odeistudio/issues/64): authenticated browser journeys, accessibility and deterministic visual regression remain incomplete.
- [#84](https://github.com/helloinnovators1/odeistudio/issues/84): production API/ODID/MongoDB/secrets/workers remain unverified; keep production NO-GO.
- [#86](https://github.com/helloinnovators1/odeistudio/issues/86): project-scoped indexing, deletion propagation and retrieval-quality evidence remain.
- [#87](https://github.com/helloinnovators1/odeistudio/issues/87): multi-file transaction journal, rollback/crash recovery and Windows target-device acceptance remain.
- [#88](https://github.com/helloinnovators1/odeistudio/issues/88): governed plan/approve/apply/test/diagnose/repair loop remains partial.
- [#89](https://github.com/helloinnovators1/odeistudio/issues/89): parallel agents, worktrees, quotas, provenance and recovery remain partial.
- [#90](https://github.com/helloinnovators1/odeistudio/issues/90): isolated browser/MCP/OAuth/event automation remains partial.
- [#170](https://github.com/helloinnovators1/odeistudio/issues/170): lifecycle dependency and acceptance register; project deletion must remain disabled.

The root README also records a database credential previously exposed in project setup material. Rotation and revocation must be evidenced in the source environment; a clean scanner run is not proof that a credential has been rotated.

## Work performed in this audit

- Independently verified the active main ruleset and its exact configured controls.
- Identified the required-check context mismatch from actual main check-run names.
- Opened PR #172 to make the three required checks real, stable and available on every pull request.
- Confirmed all three exact required contexts passed on #172's original head.
- Updated Issues #63 and #170 to remove stale branch-protection claims and record live evidence.
- Enumerated all 157 branches and 163 PR records, classified nine unassociated branch heads, and recorded the three duplicate-tip pairs without deleting anything.
- Opened PR #173, stacked on #169, to port unique pre-start NEXUS cancellation behavior and targeted tests from #147.
- No merge, production deployment, data migration, secret rotation, project deletion or branch deletion was performed.

## Required next sequence

1. Obtain independent review of #172; after approval and fresh exact-head checks, merge it so every PR receives the stable required contexts.
2. Obtain independent review of #169, including the audit transaction and lifecycle fencing changes. Do not merge without human approval.
3. Complete #173 exact-head CI and review; keep it stacked on #169 until the base is accepted.
4. Reconcile the remaining unique project-wide drain behavior from #147, then #149 companion lease, #150 snapshot integrity, and #152 GridFS upload recovery in dependency order.
5. Run actual worker-entrypoint MongoDB integration, fault-injection, process-restart, tenant-isolation and cancellation-race tests. Record Windows 10 build 18362 device acceptance separately.
6. Continue #86–#90, #64 and #84 only against the same preservation, approval and production-release gates.

A passing CI run applies only to the exact commit tested. It does not replace independent review, external provider provisioning, target-device acceptance or production operational drills.


## External deployment and integrated-route verification — 2026-12-03

Read-only Vercel inspection confirms the standalone ODEI production deployment is READY at main commit `aceae134b7eb5acfeaa826aab2ecffd886bc4d06`, with alias `odeistudio.vercel.app`. The ODEI project has only `VITE_BASE_PATH=/odeistudio/`; no API/ODID environment variables are configured.

The separate Zuri OS project owns `zurios.vercel.app`. Its latest inspected production deployment remains at `openpayglobal/zurios` commit `e98e1b8f322149a36823bdba99d087f96a8b5a69`, while the repository's current `main` is `754887d6bbc5b34d7d3c13bf1614c1f978e51e83` (407 commits ahead). The latest Zuri OS deployment record is a preview from `feat/mac-secrets-user-workflow-v2`, not a production promotion. Current Zuri OS main has no root or `apps/web/vercel.json`, and `apps/web/src/App.tsx` has no ODEI route/reference. Its inspected environment variables are preview-only, with zero hidden production variables.

Therefore the standalone ODEI deployment does not establish that `https://zurios.vercel.app/odeistudio` is integrated or live. The Zuri OS rewrite/routing and production promotion remain outstanding; do not change the Zuri OS root or promote a deployment until a reviewed integration change and path/asset/deep-link acceptance tests pass. No Vercel settings, domains, environment variables, deployments or aliases were changed.
