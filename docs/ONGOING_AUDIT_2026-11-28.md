# ODEI Studio Ongoing Project Audit — 2026-11-28

## Status

**Audit: OPEN / IN PROGRESS. Production: NO-GO.**

This report records a continuation of source review and verified CI evidence. It is not a claim that every source file, external integration, deployed environment, or device has been exhaustively reviewed.

## Repository and scope

Repository: [helloinnovators1/odeistudio](https://github.com/helloinnovators1/odeistudio)

Source areas reviewed in this continuation:
- OIDC/JWKS access-token verification and client allowlisting.
- Organization/project membership and owner/member authorization.
- MAC platform-operator role registry and permission enforcement.
- OCI sandbox profile validation, container argument construction, workspace validation, output bounds and cleanup.
- Signed patch-approval capability validation, replay handling and workspace apply primitives.
- Repository-index source filtering, secret-pattern exclusions, path safety and snapshot/tenant scoping.
- Local companion pairing/session authorization, exact Origin/Host checks, loopback-only behavior, bounded file access and patch approval.
- Electron main/preload bridge, filesystem/Git/terminal/browser privileged IPC.
- CI workflows, dependency audits, secret scan, CodeQL, production smoke and dependency-update configuration.

## Findings and remediation

### High: Electron privileged IPC was authorized by origin only

**Affected:** `apps/desktop/main.cjs` — `trusted(event)`.

Previously, the desktop host accepted the top-level frame whenever its origin was in the allowlist. The production ODEI app is hosted under a path on a shared origin. Same-origin sibling application routes therefore could invoke privileged desktop APIs, including workspace file access, terminal, Git and browser controls.

**Remediation proposed in PR #135:** require frames to match the configured application origin and be inside its base path or a nested route. Local development is allowed only when the desktop app is explicitly configured to load that local URL; the production app does not grant IPC to alternate localhost origins. Regression tests cover ODEI routes, sibling paths, prefix tricks, invalid URLs and local IPv4/IPv6 origins. A dedicated desktop CI job was added.

PR: https://github.com/helloinnovators1/odeistudio/pull/135

### Medium: desktop Git operations accepted Git pathspec magic

**Affected:** desktop Git diff, stage and unstage IPC handlers.

Validated repository-relative paths were passed to Git as pathspecs. Git pathspec magic can broaden a filename selection (for example, a path that begins with `:(glob)`) and cause a stage/unstage operation to affect more than the requested literal file.

**Remediation proposed in PR #135:** prefix each validated path with Git's `:(literal)` pathspec mode for diff, stage and unstage. A regression test covers magic-prefixed filenames and a local Git test verified a magic-like filename stages only that exact file.

### Medium: desktop dependency audit coverage and reproducibility gap

The desktop package was not included in dependency auditing and has no committed package lock. PR #135 adds a desktop npm audit job. This uses the package manifest to resolve dependencies at CI time; a committed lockfile and reproducible desktop build matrix remain open.

### Medium: repository index path substitution and secret-redaction hardening are pending

PR #128 proposes descriptor-relative no-follow file reads, root identity checks, hard-link rejection, stable-file checks and retrieval-boundary secret redaction. It remains a separate open PR and is not represented as merged into main.

PR: https://github.com/helloinnovators1/odeistudio/pull/128

### Medium: snapshot/index lifecycle cleanup is pending

PR #129 proposes scheduled cleanup for expired workspace snapshots and lifecycle fencing. It is still an open PR and is not treated as deployed.

PR: https://github.com/helloinnovators1/odeistudio/pull/129

### Production smoke title mismatch

The production smoke check expected a title inconsistent with the currently deployed legacy title. PR #134 accepts the canonical and legacy titles while retaining route, asset, API and missing-asset checks.

PR: https://github.com/helloinnovators1/odeistudio/pull/134

## Controls observed in source

- Authentication fails closed when issuer, audience, JWKS endpoint or client allowlist is missing.
- JWT verification is restricted to RS256 and access-token types, with mandatory identity and token claims.
- Organization and project access are resolved using server-owned active membership/owner records.
- MAC operator permissions are configured server-side by issuer and subject, not client claims.
- Execution profiles are server-defined, digest-pinned and resource bounded; OCI execution disables network, drops capabilities, uses read-only container root, no-new-privileges, non-root identity and bounded output/time.
- Companion pairing codes are one-use, short-lived, bounded and rate-limited; browser requests are restricted by exact origins and loopback host checks.
- Patch apply primitives enforce approved path rules, hashes, bounded files, no-follow descriptor reads and recovery/compensation controls.

These observations do not replace adversarial testing, independent review, or deployment verification.

## Verified CI evidence

### PR #134 smoke-title compatibility

Exact-head CI and Security Scanning for PR #134 head `a38e5f9fa38e9a4a33ff8c252d2037fc1e91f371` completed successfully:
- API CI: https://github.com/helloinnovators1/odeistudio/actions/runs/46219450230
- Security Scanning: https://github.com/helloinnovators1/odeistudio/actions/runs/46219450225

API CI covered Linux and Windows with Python 3.10 and 3.12, MongoDB transaction integration, web tests/builds and browser acceptance; the smoke-title regression job passed. Security scanning covered secret scanning, Python dependency audit, web dependency audit and CodeQL.

### PR #135 desktop IPC remediation

Desktop security regression CI passed for the path/origin test job on the current audit branch. The full API CI and Security Scanning matrix is still in progress/pending; exact-head final status must be rechecked before approval.

PR: https://github.com/helloinnovators1/odeistudio/pull/135

## Remaining production blockers

- Production ODEI identity issuer/client/redirect/resource/scopes/JWKS registration and acceptance.
- Dedicated production API and MongoDB provisioning/configuration, replica-set or sharded transaction-capable topology, backups and restore validation.
- Managed secret storage, credential rotation and a complete secret-history review.
- Dedicated hardened worker fleet, provider adapters and hostile-code isolation acceptance.
- Staging migration, rollback, fault-injection and transaction recovery acceptance.
- Authenticated browser end-to-end, accessibility and visual acceptance.
- Physical Windows/macOS/Linux desktop acceptance, signing/installer/update/recovery validation.
- Monitoring, alerting, incident ownership, recovery objectives and operational drills.
- Branch protection, independent review/approval and merge governance.
- Reproducible desktop package lock/build; audit desktop dependency tree and native packaging across supported OSes.

## Audit checklist

| Area | Status |
|---|---|
| Initial repository inventory | Initial pass complete |
| CI failure history and smoke mismatch | Initial pass; smoke compatibility fix proposed |
| API auth/JWKS | Source pass; adversarial review incomplete |
| Org/project authorization | Source pass; comprehensive route-by-route review incomplete |
| MAC RBAC | Source pass; full privilege matrix testing incomplete |
| Database stores/migrations | Incomplete source-by-source |
| Worker lease/cancellation/retry | Partial source pass; full failure/race review incomplete |
| OCI sandbox | Source pass; dedicated infrastructure acceptance missing |
| Repository indexing/snapshot provenance | Partial; PR #128 pending |
| Secret redaction/retrieval | Partial; PR #128 pending |
| Companion and patch apply | Source pass; platform parity/fault injection incomplete |
| Electron IPC security | Finding fixed in proposed PR #135; awaiting CI/review/merge |
| Web frontend | Initial source scan; component-by-component audit incomplete |
| Desktop build and dependency supply chain | Audit job proposed; lockfile and cross-platform packaging incomplete |
| CI/CD and dependency update configuration | Initial pass; governance/branch protections incomplete |
| Deployment and operations | NO-GO; external acceptance incomplete |
| Full regression/release audit | Not complete |

## Safety of actions

No production deployment, database migration, secret rotation, PR merge or release was performed. The security changes are proposed in PR #135 and must pass exact-head CI and independent review before merge.
