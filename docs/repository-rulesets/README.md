# Main branch ruleset

**Live status:** active on `refs/heads/main`; see [ODEI Studio - Protected Main](https://github.com/helloinnovators1/odeistudio/rules/28698756), ruleset ID `28698756`.

## Live protected-main check contexts

The active main ruleset currently requires three stable aggregate contexts: `API CI`, `Security Scanning`, and `API Container Build`. Each aggregate job runs with `always()` and fails unless every underlying job in its workflow succeeds. The third aggregate is defined in `container-build.yml`; it prevents the live ruleset from waiting on a workflow-suite label that is not emitted as a check run.

The 15-entry manifest below records the underlying job-level checks observed on the audited main commit. It is a stricter importable policy candidate, not a claim that those 15 contexts are already active in the live ruleset. Applying that expanded manifest remains an explicit administrator action.

## Configurable job-level CI policy

The source of truth for required CI contexts is [`required-checks.json`](./required-checks.json). The importable GitHub ruleset JSON mirrors that manifest. A scheduled GitHub Actions reconciler discovers successful job-level checks on the current `main` commit and opens a PR when names change; it never silently edits `main` or bypasses review.

The selected contexts are the 15 unique GitHub Actions job-level checks observed succeeding on `main` commit `aceae134b7eb5acfeaa826aab2ecffd886bc4d06`:

- `web`
- `mongodb-integration`
- `test (ubuntu-latest, 3.10)`
- `test (ubuntu-latest, 3.12)`
- `test (windows-latest, 3.10)`
- `test (windows-latest, 3.12)`
- `production-smoke-script`
- `Public frontend and routing acceptance`
- `desktop-security`
- `Secret scanning`
- `CodeQL Python and TypeScript analysis`
- `Python dependency audit`
- `Web dependency audit`
- `Desktop dependency audit`
- `build-and-smoke`

This covers API tests on Linux and Windows, web tests/build/browser acceptance, real MongoDB integration, production smoke-script compatibility, desktop IPC security, secret scanning, CodeQL, dependency audits and the API container build/smoke.

### Dynamic configuration behavior

GitHub's native required-status-check rule accepts explicit context names; it does **not** support wildcard or automatic discovery of future job names. ODEI therefore uses a dynamic, version-controlled reconciliation loop rather than pretending the native ruleset is wildcard-based:

1. The reconciler reads the current `main` SHA and paginates its GitHub Actions check-runs.
2. It discovers the unique job-level names that completed successfully on that exact `main` commit (non-Actions checks, such as Dependabot, are excluded).
3. It regenerates both `required-checks.json` and the importable ruleset JSON from those observed names.
4. A scheduled/manual GitHub Actions workflow opens or updates a PR when the discovered set changes. The PR remains subject to normal independent review and required CI.
5. After that PR is merged, an authorized administrator can run the workflow's explicit live-apply option. The apply operation changes only the existing ruleset's required-check contexts; it preserves active enforcement, strict checks, PR review requirements, deletion/force-push protections and the empty bypass list.
6. CI workflows must continue to run required jobs on every PR, including docs-only PRs, so strict protection cannot be stranded by path filters.

This is dynamic policy-as-code: check names are rediscovered from live `main`, while the native GitHub ruleset is reconciled through a reviewable PR and an explicitly authorized apply step. It never auto-approves, auto-merges, weakens protection or silently removes required checks outside the generated manifest.

## Enforced controls

- Pull requests required.
- At least one independent approval; last pusher cannot supply that approval.
- Stale approvals dismissed after new commits.
- Review conversations must be resolved.
- Strict required checks require the branch to be up to date.
- Deletion and force-pushes blocked.
- No bypass actors; current-user bypass is `never`.

## Current operational limitation

The live ruleset is active, but this GitHub connection does not have repository Administration write permission. It can inspect the live ruleset and update repository code/PRs, but cannot apply the changed required-check list through the GitHub ruleset API. The App publisher must request Administration read/write and the installation owner must approve it, or an authorized repository administrator must apply the manifest through GitHub Settings.

**Do not weaken or disable the active ruleset to work around this permission gap.** No bypass is needed for normal code/PR work.

## Import / recovery

Only if recreating or correcting the live ruleset:

1. Open https://github.com/helloinnovators1/odeistudio/settings/rules
2. Edit the existing `ODEI Studio - Protected Main` ruleset (do not create a duplicate).
3. Update its required status checks to match `required-checks.json`.
4. Keep the target limited to `main`, enforcement active, strict checks enabled, PR approval and thread-resolution rules, deletion/force-push blocks, and no bypass actors.
5. Save and independently verify the ruleset ID and exact contexts.

## Safety boundaries

Rulesets cannot autonomously fix code, independently review changes, or approve a PR. Automation may prepare fixes and run checks, but must never approve its own changes. Preserve unique commits, branches and stacked PR dependencies; never force-push, delete `main`, bypass review, or autonomously merge unreviewed work.
