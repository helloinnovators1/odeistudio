# Main branch ruleset

**Status:** proposed configuration. Import and verify in GitHub before treating it as active.

The companion JSON file is the importable GitHub ruleset configuration. It targets only `refs/heads/main`.

## Enforced controls

- Pull requests required.
- At least one approval; the last person to push cannot supply that approval.
- Stale approvals dismissed after new commits.
- Review conversations must be resolved.
- Required checks: `API CI`, `Security Scanning`, and `API Container Build`.
- Strict checks require the branch to be up to date.
- Deletion and force-pushes blocked.
- No bypass actors configured.

## Important boundaries

Rulesets cannot autonomously fix code, independently review changes, or resolve conversations. Those require separate audited automation. Automation may prepare fixes, run checks, and resolve a thread only after the underlying issue is fixed with evidence. It must never approve its own changes; the independent approval remains human.

The JSON does not grant the GitHub App Administration permissions. App permissions are configured separately. The effective permission summary must explicitly show **Administration: Read and write** for API-based ruleset management.

## Import

1. Open https://github.com/helloinnovators1/odeistudio/settings/rules
2. Choose **New ruleset** → **Import a ruleset**.
3. Upload `odeistudio-main-protection-ruleset.json`.
4. Confirm the target is only `main`.
5. Verify the three required status-check context names against the exact check names on a recent successful PR. Correct any mismatch before activation.
6. Save, then confirm the ruleset appears as active and applies to `main`.

## Autonomous audit before modification

Before any repository change, inventory branches, PR associations, commit reachability, tags, unique commits/files, CI state, and stacked dependencies. Record evidence and identify preservation risks before proposing writes.

## Autonomous safe cleanup

Only propose deletion for branches proven merged or fully superseded. Preserve unique commits and stacked PR work. Require a recorded evidence trail and a second safety check before deletion. Never force-push, delete `main`, bypass review, or autonomously approve a PR.

## Change management

Keep the JSON and this policy together in version control. Update both when policy changes. Editing these files does not change the live GitHub ruleset; re-import or edit the live ruleset and verify its saved state.
