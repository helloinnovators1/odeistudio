# Main branch ruleset

**Live status:** active on `refs/heads/main`; see [ODEI Studio - Protected Main](https://github.com/helloinnovators1/odeistudio/rules/28698756), ruleset ID `28698756`.

## Configurable job-level CI policy

The source of truth for required CI contexts is [`required-checks.json`](./required-checks.json). The importable GitHub ruleset JSON mirrors that manifest.

The selected contexts are the actual job-level checks observed succeeding on `main`:

- `web`
- `mongodb-integration`
- `test (ubuntu-latest, 3.10)`
- `test (ubuntu-latest, 3.12)`
- `test (windows-latest, 3.10)`
- `test (windows-latest, 3.12)`
- `production-smoke-script`
- `desktop-security`
- `Secret scanning`
- `CodeQL Python and TypeScript analysis`
- `Python dependency audit`
- `Web dependency audit`
- `Desktop dependency audit`
- `build-and-smoke`

This covers API tests on Linux and Windows, web tests/build/browser acceptance, real MongoDB integration, production smoke-script compatibility, desktop IPC security, secret scanning, CodeQL, dependency audits and the API container build/smoke.

### Dynamic configuration behavior

GitHub's native required-status-check rule accepts explicit context names; it does **not** support wildcard or automatic discovery of future job names. Therefore the policy is configurable and maintained dynamically as code:

1. Discover the current job-level check names from successful `main` and pull-request runs.
2. Update `required-checks.json` when CI jobs are added, renamed, split or retired.
3. Regenerate/update the `required_status_checks` array in the importable ruleset JSON from that manifest.
4. Apply the matching change to the live ruleset and verify its saved state.
5. Keep CI workflows triggering all required jobs for every PR, including docs-only PRs; do not allow path filters to silently skip a required context.

Do not substitute broad workflow-level summary names for the job-level checks above unless the CI architecture intentionally changes and the manifest is reviewed.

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
