# ODEI Studio live engineering evidence — 2026-12-24

**Repository:** `helloinnovators1/odeistudio`  
**Product:** ODEI Studio / NEXUS  
**Scope:** Exact-head evidence observed during the 2026-12-24 engineering session.  
**Release state:** Production NO-GO. No PR was merged and no production configuration was changed.

## Exact-head workflow observations

### PR #382 — TypeScript workspace-root symlink guard

- PR: https://github.com/helloinnovators1/odeistudio/pull/382
- Head: `acb5bd7e2cf396a7f30ecc14732603ca80d8191c`
- API CI run `51584128981`: **success**.
- Security Scanning run `51584129091`: **success**.
- API CI jobs included web tests/build/browser E2E, MongoDB integration, Python 3.10/3.12 on Linux and Windows, desktop security and production smoke script.
- Security jobs included Python/web/desktop dependency audits, secret scanning and CodeQL Python/TypeScript analysis.
- PR state: open, draft, unmerged, mergeable at metadata refresh.
- Scope limitation: component-wise symlink checks reduce traversal exposure but do not establish race-free descriptor-relative path resolution. Do not claim TOCTOU elimination.

### PR #383 — MCP endpoint hostname canonicalization

- PR: https://github.com/helloinnovators1/odeistudio/pull/383
- Head: `f87fcd785450370edcf0c54e32f573389f1aac4a`
- API CI run `51584056115`: **in progress** at the latest poll. Web/browser E2E was still running; MongoDB integration, Python matrix (Ubuntu/Windows 3.10/3.12), desktop security and production smoke jobs had passed.
- API Container Build run `51584056175`: **success**, including non-root execution and read-only filesystem/fail-closed readiness checks.
- Security Scanning run `51584056232`: **success**, including dependency audits, secret scanning and CodeQL.
- PR state: open, draft, unmerged, mergeable at metadata refresh.
- Scope limitation: IDNA/trailing-dot canonicalization closes a static hostname denylist bypass only. It does not pin DNS resolution at connection time, prevent DNS rebinding, validate every redirect destination at the socket boundary, or replace deployment egress restrictions. No write-capable MCP tools are enabled.

### PR #380 — Companion lease/journal boundary hardening

- PR: https://github.com/helloinnovators1/odeistudio/pull/380
- Latest head: `a314cf232f6e87e6acbd2d2d912e2447f2b23af8`
- Branch: `fix/companion-lease-timeout-mainline-20261223`
- New change: reject existing symbolic-link and Windows reparse-point components in the Companion lease and journal state paths before and after directory creation.
- Added regression tests for lease and journal state directories reached through symlinked ancestors; the tests assert no target state directory is created through the link.
- Existing PR #380 changes also validate finite lease timeouts, canonical root/transaction identifiers, JSON-safe bounded receipts, persisted manifest integrity and process-termination lease release.
- The previous exact-head API CI run `51579673444`, container run `51579673450` and Security Scanning run `51579673784` passed before this latest path-ancestor change.
- New exact-head workflow runs: API CI `51585737632`, Security Scanning `51585737583` and API Container Build `51585737566` were created but remained pending with zero jobs at the latest poll. Issue #269 tracks this scheduler/runner condition. Do not carry forward previous pass claims to this new head.
- PR state: open, draft, unmerged, mergeable at metadata refresh.
- Scope limitation: component checks are not race-free descriptor-relative opens. Windows reparse-point behavior requires platform CI; issue #87's full crash-injection acceptance remains open.

### PR #384 — Python repository-index workspace-root ancestor guard

- PR: https://github.com/helloinnovators1/odeistudio/pull/384
- Latest head: `433738212881c23b65c2154a8fa2a3e793d41ff1`
- Branch: `fix/python-index-root-ancestor-symlink-guard-20261224`
- Change: reject symbolic links and Windows reparse points in each lexical component of the Python indexer's supplied workspace root; regression coverage now includes both a direct symlinked root directory and a symlinked parent.
- PR base is stacked on PR #365 (`fix/nexus-and-dependency-audit-20261222`) so the dependency remediation is included in the validation base. PR #365 remains open/unmerged; #384 must be revalidated after the dependency branch lands on main.
- The previous #384 API CI run `51585031263` completed successfully on the old main-based merge ref; its Security Scanning run `51585031293` failed the web dependency audit because main still resolved vulnerable DOMPurify `<=3.4.18` through Monaco. This is the known reason for stacking on #365, which updates DOMPurify to `3.5.1`.
- Previous container run `51585031320`: success.
- Latest exact-head API CI run `51585465447`: MongoDB integration, Ubuntu Python 3.10/3.12, Windows Python 3.12, web, desktop security and production smoke jobs passed; Windows Python 3.10 remained in progress at the latest poll. Security run `51585465511`: secret scanning and desktop dependency audit passed; Python dependency audit and web dependency audit were queued, CodeQL was in progress. Container build `51585465542` passed.
- PR state: open, draft, unmerged; mergeability was recalculating after base retarget.
- Scope limitation: component-wise `lstat` checks do not provide race-free descriptor-relative opening of the entire root path. Windows reparse-point behavior still requires platform CI and review.


## Current module classification

The working logical inventory remains 30 modules: 4 implemented foundations, 24 partial modules and 2 planned modules. Foundation classifications are not production-readiness claims. Open PRs are not counted as merged implementation.

- Foundations: M01 API/config/health; M04 Companion pairing and bounded reads; M07 persisted owner-scoped conversations; M09 durable task/event records.
- Partial: M02–M03, M05–M06, M08, M10–M27 and M30.
- Planned: M28 complete autonomous agent loop; M29 Agents Window/CLI/cloud agents.

See `docs/MODULE_CATALOG.md` and `docs/ODEI_IMPLEMENTATION_STATUS_2026-12-24.md` for module-level acceptance gates.

## Cross-workstream acceptance still open

1. NEXUS: durable approval consumption is not yet integrated at the actual model-tool side-effect dispatch boundary. Require trusted approval issuance, organization/project/conversation/task/run/issuer/subject/tool/argument binding, atomic one-use consumption, encrypted continuation, restart-safe reconciliation and independent verification. Keep write-capable tools disabled.
2. Companion: lease/journal hardening is incremental; issue #87 still requires multi-file before-images, atomic apply/rollback, external-edit conflict handling and crash injection across filesystem and journal boundaries.
3. Repository intelligence: issue #86 still requires incremental invalidation, deletion propagation, multilingual symbols/references/dependency graph, tenant isolation, stale-hash checks, retrieval quality and authenticated UI provenance.
4. MCP: complete dynamic grant lifecycle/revocation, OAuth audience/Origin validation, server identity/schema lifecycle and connection-time DNS/IP plus deployment egress enforcement.
5. Execution: prove OCI isolation, worker fencing, cancellation, durable child jobs and restart recovery.
6. MAC/MAD: prove provider integration, deployment reconciliation, real telemetry, alerts and rollback in staging.
7. IDE/desktop/browser: complete authenticated journeys, accessibility/responsive visual regression, signed installer/update recovery and CLI/agent UX.
8. Production: verify MongoDB least privilege, restricted network access, backup/restore, rotate previously exposed credentials, validate ODID/JWKS, staging and rollback, protected-main checks and signed supply-chain artifacts.

## Operating constraints

- Routine reversible source, test and documentation work may continue on feature branches.
- Do not merge protected branches, bypass required checks, change production traffic/secrets, incur paid infrastructure or enable NEXUS write-capable tools without their distinct release/security acceptance.
- Passing CI is evidence for the exact tested commit only; it is not merge approval or production acceptance.
- This is a session evidence snapshot. It does not imply unattended background work continues after the session.
