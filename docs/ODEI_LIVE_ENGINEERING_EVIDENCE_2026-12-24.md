# ODEI Studio live engineering evidence — 2026-12-24

**Repository:** `helloinnovators1/odeistudio`  
**Product:** ODEI Studio / NEXUS  
**Scope:** Exact-head evidence observed during the 2026-12-24 engineering session.  
**Release state:** Production NO-GO. No PR was merged and no production configuration was changed.

## Exact-head workflow observations

### PR #382 — TypeScript workspace-root symlink guard

- PR: https://github.com/helloinnovators1/odeistudio/pull/382
- Head: `acb5bd7e2cf396a7f30ecc14732603ca80d8191c`
- API CI run: `51584128981`
  - Passed: web tests/build/browser E2E, MongoDB integration, Ubuntu Python 3.12, Windows Python 3.12, Windows Python 3.10, desktop security, production smoke script.
  - Still running at observation: Ubuntu Python 3.10.
- Security Scanning run: `51584129091`
  - Passed: Python dependency audit, web dependency audit, desktop dependency audit, secret scanning.
  - Still running at observation: CodeQL Python/TypeScript analysis.
- PR state: open, draft, unmerged, mergeable at metadata refresh.
- Scope limitation: component-wise symlink checks reduce traversal exposure but do not establish race-free descriptor-relative path resolution. Do not claim TOCTOU elimination.

### PR #383 — MCP endpoint hostname canonicalization

- PR: https://github.com/helloinnovators1/odeistudio/pull/383
- Head: `f87fcd785450370edcf0c54e32f573389f1aac4a`
- API CI run: `51584056115`
  - Passed: production smoke script, Python 3.10/3.12 Linux and Windows, desktop security, MongoDB integration.
  - Still running at observation: web browser installation and browser E2E.
- API Container Build run: `51584056175` — passed, including non-root execution and read-only filesystem/fail-closed readiness checks.
- Security Scanning run: `51584056232` — passed, including dependency audits, secret scanning and CodeQL.
- PR state: open, draft, unmerged, mergeable at metadata refresh.
- Scope limitation: IDNA/trailing-dot canonicalization closes a static hostname denylist bypass only. It does not pin DNS resolution at connection time, prevent DNS rebinding, validate every redirect destination at the socket boundary, or replace deployment egress restrictions. No write-capable MCP tools are enabled.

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
