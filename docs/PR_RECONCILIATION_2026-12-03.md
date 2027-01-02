# ODEI Studio Pull Request and Branch Reconciliation — 2026-12-03

**Open queue scale (2026-12-31):** a complete four-page GitHub API enumeration returned 356 open pull requests spanning #188–#643: 342 drafts and 14 non-drafts. This inventory supersedes the earlier first-page-only count. The December 3 PR list below is therefore not a current exhaustive queue. Treat all drafts as unmerged; review the live [open pull request list](https://github.com/helloinnovators1/odeistudio/pulls) and reconcile stacked dependencies before merging.

**Historical snapshot warning (2026-12-31):** this reconciliation records the repository state and open PRs as of 2026-12-03. Do not use its branch counts, PR states or CI results as current. The 2026-12-31 audit branch inventories the current documentation set; re-fetch exact PR heads and workflows before release decisions. Current open work includes #633 (settings dialog focus lifecycle; API CI, Security Scanning and Desktop Release passed on its consolidated head), #634 (journal manifest validation and dependency remediation; exact-head checks passed), #641 (hosted companion/responsive work; current #634-based head `34a4ccd018604fe004d2bc57c36106a6a4cbad1a` passed API CI 8/8 and Security Scanning 5/5, including short-height E2E), #642 (documentation audit head `b1496743e87c9a3fa4606f1d0511bca5f55c2b5f`; API CI 9/9 and Security Scanning 5/5 passed), #638 (public documentation boundary merge head `77198c15d96f9fea46299221cd018cb67d5d86c9`; API CI 9/9, Security Scanning 5/5 and publication 1/1 passed; mergeable against #642), #636 (MAC worker identity stack merge head `310e1519e0a771e53529feb1f2bc2e346a8f0817`; API CI 8/8, Security 5/5 and container build passed; mergeable against #635), and #643 (MongoDB pool/readiness budgets stacked on #634; API CI, API Container Build and Security Scanning passed). None is merged by this note.

## Scope and baseline

Repository: `helloinnovators1/odeistudio`  
Audited branch: `main`  
Main commit at reconciliation: `61c9f5f9728eea8fbe5dfde1a7c5056e89d77a58`  
Branch inventory: 145 branches  
Pull-request history inspected: 151 PRs  
Open PRs at audit time: 10

This is a repository-state reconciliation, not a production acceptance certificate. The previously user-confirmed Production deployment was at commit `c6073892b8ec1835e12769829cf37e984b963505`; the later mainline merges below have not been independently deployment-verified in this audit. The mainline `build-and-smoke` check was still in progress when checked.

## Completed mainline reconciliation

The following PRs were merged to `main` after exact-head checks were confirmed successful:

| PR | Change | Merge commit |
|---|---|---|
| #156 | NEXUS oversized conversation turns return bounded validation errors in streaming and non-streaming endpoints | `4b04dba439ebfdbca60ced43731280c02da09949` |
| #155 | Close partially opened Windows workspace handles when traversal fails | `c5f414bce0d90cb22366bb35550b84ac1258feb3` |
| #146 | Assert Windows journal recovery uses the actual workspace-root identity | `a181029a9742ed9eaba9cdc122822eade82ae512` |
| #151 | Run security scanning for every branch push and every pull request base | `abcec4a194dd86f5f9839eac1581bc9cc32e066c` |
| #145 | Authenticated repository search and source citations for NEXUS | `b4b59015840eee4efcc410a06d8752791d98c14a` |
| #143 | Preserve the NEXUS repair iteration budget until conversation and agent prerequisites are accepted | `61c9f5f9728eea8fbe5dfde1a7c5056e89d77a58` |

PR #160 (standalone Vite base-path asset routing) was already merged before this reconciliation at `c6073892b8ec1835e12769829cf37e984b963505`.

### Superseded PR

- **#153 — index cleanup after project tombstone:** closed without merging. The safer explicit opt-in `allow_deleting` parameter and its regression tests are already present on current `main`. The old PR's unconditional deletion bypass was deliberately not merged. Its branch remains preserved.

## Current open pull requests and blockers

| PR | Work | Current state / dependency |
|---|---|---|
| #157 | Server-side NEXUS model catalog and routing | Blocked: stale/conflicting branch and Desktop dependency audit failure. Exact-head audit reports a high-severity `tar` dependency vulnerability. Do not merge until the dependency tree is remediated without breaking the native `node-pty` installation, and all checks pass. |
| #154 | Preserve GridFS blobs after an ambiguous artifact metadata commit | Original stale branch retained temporarily; replacement work is in #161. Close #154 only after #161 is merged. |
| #161 | Mainline-port of #154 artifact commit-ambiguity fix and regression tests | New PR against current `main`; mergeable, but all exact-head checks were queued at last inspection. Do not merge until they finish successfully. |
| #142 | Drain parallel jobs safely during project deletion | Core lifecycle PR is not mergeable against current `main`; conflict/rebase resolution required. |
| #147 | Drain execution runs during project deletion | Stacked on #142; do not merge independently. |
| #149 | Durable cross-process companion workspace write barrier | Stacked on #147; required before project deletion can safely proceed. |
| #150 | Verify immutable snapshot archive checksums before worker use | Stacked on #149. |
| #152 | Recover GridFS snapshot uploads across process crashes | Stacked on #150. |
| #144 | Make project-resource writes and deletions atomic with audit | Stale/conflicting branch; requires reconciliation against current transaction and lifecycle code. |
| #141 | Audited synthetic fixture integrity validation for MAC | Stale/conflicting branch; requires reconciliation against current fixture lifecycle and console UI. |

The stacked deletion sequence is intentionally preserved. Project deletion must remain disabled or fail closed until the project write barrier, active execution and parallel-job drain, snapshot/archive integrity, GridFS upload recovery, and resumable cleanup have all been integrated and verified together.

## Branch inventory findings

- 145 branches were enumerated.
- Nine non-main branches had no matching PR head in the inspected PR history:
  - `feat/companion-approved-patch-apply`
  - `feat/mad-operational-telemetry`
  - `feat/nexus-chat-patch-generation-review-ui`
  - `feat/nexus-execution-panel`
  - `feat/nexus-patch-drafts`
  - `feat/nexus-patch-rollback-journal`
  - `feat/project-deletion-execution-drain-rebased`
  - `fix/nexus-project-load-stale-response-guard`
  - `fix/worker-project-fencing-wiring`
- These branches were not deleted. Several contain potentially valuable unique work; they need a file/commit-level reconciliation against current `main` before being classified as obsolete or promoted.
- In particular, `fix/worker-project-fencing-wiring` contains worker-construction/project-fence wiring and tests against actual execution and parallel worker entry points. It is a candidate source for the next lifecycle remediation, not a merge-ready branch: it is substantially diverged from current `main`.

## Next implementation order

1. Finish #161 exact-head CI, including MongoDB integration; merge only when every required check is green. Then close #154 as superseded.
2. Resolve #142's project-deletion/parallel-job drain conflicts against current `main`; use the unassociated worker-fencing branch as evidence, not as a blind merge source.
3. Integrate #147, #149, #150 and #152 in dependency order, preserving the write barrier and recovery invariants.
4. Reconcile #144 audit transaction atomicity and #141 MAC fixture integrity against current mainline code.
5. Remediate #157's Desktop `tar` audit finding, preserve native `node-pty` install/rebuild behavior, and rebase/port the model catalog feature before merge.
6. Continue issue acceptance work: #63 branch protection; #64 authenticated browser/accessibility/visual regression; #84 production ODID/API infrastructure; #86 repository indexing/retrieval quality; #87 multi-file transaction journal; #88 governed tool loop; #89 parallel agents; #90 browser/MCP/event automation.

## Merge and cleanup policy

- Merge only current-head PRs whose required CI/security checks pass and whose dependency/base branch is integrated.
- Do not force-merge conflicted PRs or bypass required checks.
- Do not delete unassociated branches until unique commits and files are classified as merged, superseded, or intentionally retained.
- A passing PR check is evidence for that commit only; it does not establish Windows-device, ODID, MongoDB production, deployment, or other external acceptance.
- No production readiness or production deployment is claimed by this reconciliation.
