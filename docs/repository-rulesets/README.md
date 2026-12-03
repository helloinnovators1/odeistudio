# Main branch ruleset

**Live status: active and independently verified on 2026-12-03.**

GitHub exposes [ODEI Studio - Protected Main](https://github.com/helloinnovators1/odeistudio/rules/28698756), ruleset ID `28698756`, with enforcement `active` and target `refs/heads/main`. The companion JSON is the reproducible policy configuration; it is not itself evidence that GitHub has saved or activated a ruleset.

## Enforced controls

- Pull requests required.
- At least one approval; the last person to push cannot supply that approval.
- Stale approvals dismissed after new commits.
- Review conversations must be resolved.
- Required checks: `API CI`, `Security Scanning`, and `API Container Build`.
- Strict checks require the branch to be up to date.
- Deletion and force-pushes blocked.
- No bypass actors; current-user bypass is `never`.

**Required-check implementation:** the initial live ruleset contexts did not match the actual job-level check names on `main`. PR [#172](https://github.com/helloinnovators1/odeistudio/pull/172) adds exact-name aggregate PR checks, separates push-event names, and ensures API CI/container checks run for every PR, including docs-only changes. Do not treat the check gate as fully accepted until the latest exact-head runs pass and the independent review/merge gate is satisfied.

## Important boundaries

Rulesets cannot autonomously fix code, independently review changes, or resolve conversations. Those require separate audited automation. Automation may prepare fixes and run checks, but must never approve its own changes; the independent approval remains human.

The JSON does not grant the GitHub App Administration permissions. App permissions are configured separately. The effective permission summary must explicitly show **Administration: Read and write** for API-based ruleset management. The publisher must request that permission; a repository owner cannot add a permission that the App publisher has not requested. This permission is not needed for GitHub to enforce the already-active ruleset.

## Import / recovery

Use this only if the live ruleset must be recreated or corrected:

1. Open https://github.com/helloinnovators1/odeistudio/settings/rules
2. Choose **New ruleset** → **Import a ruleset**.
3. Upload `odeistudio-main-protection-ruleset.json`.
4. Confirm the target is only `main`.
5. Verify the three required status-check context names against successful PR check runs.
6. Save, then confirm the ruleset appears as active and applies to `main`.

Do not re-import over the active ruleset just because this documentation PR is open.

## Autonomous audit before modification

Before any repository change, inventory branches, PR associations, commit reachability, tags, unique commits/files, CI state, and stacked dependencies. Record evidence and identify preservation risks before proposing writes.

## Autonomous safe cleanup

Only propose deletion for branches proven merged or fully superseded. Preserve unique commits and stacked PR work. Require a recorded evidence trail and a second safety check before deletion. Never force-push, delete `main`, bypass review, or autonomously approve a PR.

## Change management

Keep the JSON and this policy together in version control. Update both when policy changes. Editing these files does not change the live GitHub ruleset; always verify the saved live state independently.
