# Workspace and IDE guide

## Workspace concepts

ODEI Studio is organized around projects and development workspaces. The intended IDE experience includes repository/file navigation, a central editing surface, diagnostics/output/terminal areas, and an agent panel. Availability and exact layout depend on the deployed build.

## Typical workflow

1. Select or create a project.
2. Connect a repository using the least-privilege access required.
3. Confirm the active branch and working tree.
4. Inspect files before requesting changes.
5. Use the editor and terminal to review and validate changes.
6. Review diffs before accepting or committing work.
7. Record the test evidence associated with the change.

## Repository hygiene

- Keep credentials and local environment files out of version control.
- Use feature branches and small, reviewable commits.
- Do not treat generated files as canonical unless the project explicitly says so.
- Avoid destructive commands unless you understand their scope and have a recovery path.
- Preserve user changes; never overwrite uncommitted work silently.

## Responsive workspace

The product aims to support desktop, tablet, and mobile layouts. On narrow screens, prioritize the active task and make navigation, editor, terminal, and agent surfaces discoverable without hiding critical state. Keyboard access, visible focus, meaningful labels, and reduced-motion preferences should be maintained.

## Agent panel

The NEXUS panel is intended to expose task context, planning/build modes, model selection, skills, attachments, and conversation controls. The presence of a control does not imply the associated backend capability is enabled. Follow the permissions and maturity indicators shown by the running version.

## Local files and desktop companion

Local workspace context should be scoped, transparent, and governed. Exclude secrets, credentials, private keys, sensitive folders, and unrelated personal files. A suggested patch is not equivalent to an applied patch; review the proposed diff and ensure a rollback path exists.
