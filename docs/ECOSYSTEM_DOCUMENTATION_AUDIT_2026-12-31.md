# Holistic ecosystem documentation audit — 2026-12-31

**Repository:** `helloinnovators1/odeistudio`  
**Audited baseline:** `main` at `aceae134b7eb5acfeaa826aab2ecffd886bc4d06`  
**Scope:** complete path inventory of all 134 tracked Markdown-family files on the audited `main` baseline, plus the two audit-branch additions (136 total). Full text has now been retrieved for all 136 Markdown-family files, including all canonical `docs/` references, all 23 curated upstream source documents and all 47 historical mirror documents, plus the upstream indexes and audit register. Semantic review is now complete across the 135 source Markdown documents (57 substantive root docs, 30 nested docs, 47 historical mirrors and the repository README). Source-to-code reconciliation, non-Markdown specifications/assets and external-system verification remain in progress.  
**Disposition:** complete 136-file Markdown-family retrieval; semantic review of all 135 source documents; cross-document consistency and link reconciliation performed. Exhaustive source-to-code reconciliation, non-Markdown specifications/assets and external-system verification remain open. This report does not certify implementation, CI, production deployment, or external provider state.

## Continuation addendum — 2027-01-02

This addendum supersedes the 2026-12-31 engineering-status snapshot where newer exact-head evidence is available. The historical inventory and source review above remain tied to the stated baseline; this addendum does not silently change the audited commit or claim a full source/runtime audit.

### Additional non-Markdown inventory and review

- Reviewed 12 maintained non-Markdown configuration files covering GitHub Actions, Dependabot, secret scanning, Python packaging, web/desktop package manifests, TypeScript configuration and Vercel routing.
- Inventoried the two generated npm lockfiles; they were not fully reviewed line-by-line.
- Confirmed the Vercel SPA rewrite does not provision or proxy a production API. A frontend deployment is not API readiness.
- Confirmed Dependabot's configured weekly update coverage for GitHub Actions, API pip, web npm and desktop npm, with a maximum of 10 open PRs per ecosystem.
- Confirmed desktop packaging configuration is not evidence of signed/notarized public installers.
- Confirmed TypeScript strict mode and the configured Python minimum; package metadata does not prove a running worker or provider integration.
- No standalone OpenAPI, protobuf, GraphQL or SQL schema artifact was found in the reviewed maintained configuration inventory.
- The current archive register still records 152 unresolved local-link occurrences across 41 historical source/mirror files. These are deliberately not “fixed” with empty stubs; retrieval requires exact source provenance and sanitization.

### Updated engineering evidence — 2027-01-02

All results below are branch/PR evidence. None means the PR is merged or production accepted.

| PR | Workstream | Latest recorded evidence and outstanding acceptance |
|---|---|---|
| #641 | Hosted IDE and responsive frontend | Exact-head API CI 8/8 and Security Scanning 5/5 passed on head `60beff4b9605431646df83484ee644a6fe69dece`. Responsive browser coverage spans 19 widths from 320–1920px, mobile panel switching, short viewport heights and offline companion behavior. Full keyboard, axe/screen-reader, screenshot-baseline, staging-auth and real-device acceptance remain open. |
| #642 | Holistic documentation audit | Audit head `2cd611ed2a64c74e233908312c1b9a7428bfad09`: API CI 9/9 and Security Scanning 5/5 passed. This validates its declared checks, not every source file, generated artifact, external provider or runtime. |
| #653 | NEXUS parallel-job lifecycle | Exact-head API CI 8/8, Security Scanning 5/5 and Container Build-and-smoke passed on `3242e519c64f5905f92a84c8ac3a6779ddc0167d`. Staging concurrency/load and multi-agent worktree isolation remain open. |
| #655 | Standalone ODEI production smoke script | Exact-head API CI 8/8 and Security Scanning 5/5 passed on `bfe52e1d897005da01799f09a40b2f9124e5bab2`. The script corrects the Zuri-host assumption and performs read-only checks; live host health is not asserted. |
| #654 | Authenticated NEXUS conversation lifecycle | Exact head `5b466bdfc9ca839d298af927a946b3f1955a9381`: API CI [53284073869](https://github.com/helloinnovators1/odeistudio/actions/runs/53284073869) passed 8/8 and Security Scanning [53284073969](https://github.com/helloinnovators1/odeistudio/actions/runs/53284073969) passed 5/5. Web reports 20 Vitest files / 141 tests, general Playwright 32/32, authenticated ODID browser journey 2/2, including create → stream/render → reload → delete. The correction commits accumulated streamed text after successful completion as well as incrementally. This closes only the conversation journey slice, not the wider issue #64 acceptance matrix. |

### Source-to-code and release boundaries still open

The following are not closed by the Markdown/configuration review: source-to-code reconciliation for every module, generated artifacts and lockfiles, all open PR/branch dependency reconciliation, external repository retrieval for missing archive targets, production ODID configuration, staging/provider verification, real-device and assistive-technology acceptance, production API deployment readiness, durable NEXUS approval-to-dispatch/restart recovery, companion multi-file crash/restart acceptance, MAC/MAD operational acceptance, and deletion writer-fencing/recovery.

The audit therefore remains **open**. Production remains **NO-GO**. Preserve the distinction between implemented, branch-only, CI-verified, staging-verified, device-verified and production-accepted capabilities.

## Current engineering evidence (snapshot: 2026-12-31, approximately 01:52 UTC)

These are branch/PR checks, not merged-main or production acceptance:

| PR | Workstream | Exact-head evidence at snapshot |
|---|---|---|
| #633 | Settings dialog keyboard focus management | API CI, Security Scanning and Desktop Release all passed on `3f7a896e89a816bd347b163584b653654f47edad`. The follow-up focus restoration change from #637 was consolidated into #633; #637 was closed as superseded. |
| #634 | Companion persisted-manifest validation and dependency remediation | Exact-head API CI, Security Scanning, API Container Build and Desktop Release passed; PR remains open. |
| #641 | Hosted companion offline UX and responsive workspace (stacked on #634) | Last fully validated head `8e48ef6e7e958137e1902426a70c5595fa9595ee` passed API CI, Security Scanning and Desktop Release. Last validated head `546ad244f353ee325d59c9a44a397fdca37a796b` passed API CI 8/8, Security Scanning 5/5 and short-height E2E; Windows/Linux packaging passed and macOS remained queued. Current head `34a4ccd018604fe004d2bc57c36106a6a4cbad1a` is stacked on #634 and adds top-edge bounds assertions. API CI passed 8/8 and Security Scanning passed 5/5 on the #634-based head; short-height E2E passed. |
| #642 | Documentation inventory and consistency corrections | Current head `53c4ba4257e2bcb148a676bcb74b109c9ba0bcce`; exact-head API CI and Security Scanning passed after adding patched desktop `tar`/`semver` overrides. |
| #643 | Backend MongoDB pool and readiness latency budgets | Current head `893f05224cf3c00d187ac11f75958b143d8adc5f`; API Container Build passed, while API CI and Security Scanning are running after adding a concurrent liveness/readiness regression test. Stacked on #634. |

No PR was merged and no production deployment, production database mutation, provider credential change or traffic cutover was performed in this audit pass. Backend latency SLOs and representative staging load/pool-saturation benchmarks remain unmeasured.

**Repository coordination risk:** the complete four-page live GitHub open-PR query returned 356 open PRs spanning #188–#643: 342 drafts and 14 non-drafts. Title-based workstream counts: NEXUS/agents 104, desktop/companion 65, repository intelligence 33, MAC/deployment 31, frontend/IDE 30, documentation 24, MCP/tools 24, MAD/operations 17, CI/security 6 and other 22. The table above tracks the principal current gates, not every open branch. The full queue needs dependency-aware reconciliation and duplicate/stale-branch triage; no draft should be counted as delivered or merged.

## Cross-document consistency corrections applied in this audit

- Reconciled stale statements that PR #74 (MAC/MAD governance) and PR #137 (MAC fixture preview) were still open; both are merged.
- Corrected the identity documentation: the provider-neutral PKCE client is wired into `NexusChatPanel.tsx`, while production ODID issuer/client/JWKS/audience/CORS configuration and real staging acceptance remain blocked.
- Distinguished the companion backend's bounded signed multi-file batch service and durable journal/recovery foundation (merged PRs #111/#116) from the narrower one-file Apply workflow currently exposed in the NEXUS chat UI. Neither grants general model-controlled write access; the approval-to-dispatch gate and journal/lease hardening remain open.
- Reconciled old research text that said authenticated execution APIs were not exposed; approved-profile execution routes now exist, but are not a general terminal or autonomous write-tool loop.
- Marked the legacy `zurios.vercel.app/odeistudio` host route as historical and identified `https://odeistudio.vercel.app/` as the intended standalone ODEI Studio host target; no current live deployment is inferred.
- Removed a user-specific local-companion installation detail from public workspace documentation and replaced it with a general install/health/pairing requirement.
- Updated desktop packaging evidence to PR #641 current head: API CI 8/8, Security Scanning 5/5, short-height E2E and Windows/Linux packaging pass; macOS is queued. Artifacts remain unsigned review outputs, not a public release.
- Verified the public HTML generator in PR #638 reads only `docs/public/`, rejects symlinked/restricted publication paths, clears stale generated output before validation, and produces a public-only HTML tree. The separate private/internal documentation collection is not yet privately hosted or access-controlled; publication isolation is not a substitute for private storage.
- Found an unversioned `marked` CDN reference in the public documentation renderer. PR #638 now pins `marked@18.4.5` to its UMD bundle in both the generated-page template and public library shell, with regression assertions. Public-only publication run `52883443745` passed the boundary tests and regenerated/committed the approved public HTML tree; exact-head API CI `52884996404` passed all nine jobs and Security Scanning `52884996339` passed all five jobs, including web/desktop dependency audits and CodeQL.

## Executive findings

The documentation set is broad and preserves useful architectural and historical context, but it is not yet a single coherent current-state source of truth. The most consequential issues found:

1. **Stale product/deployment identity references.** Root and desktop documentation still describes the legacy `zurios.vercel.app/odeistudio` route as the default development host, even though the ODEI Studio standalone host is `https://odeistudio.vercel.app/` and the product identity is ODEI Studio / NEXUS. Zuri OS must remain a hosting/integration context, not the product identity.
2. **Stale PR and branch references.** Several current-looking guides still cite PR #159, although the current work is represented by later draft PRs, notably #641 (hosted companion behavior), #638 (public documentation publication, stacked on #641), and #585 (NEXUS approval transport, stacked on #584). These PRs remain unmerged and their branch-only features must not be described as mainline.
3. **Outdated status snapshots and duplicated authority.** `README.md`, `IMPLEMENTATION_STATUS.md`, `ROADMAP.md`, `MODULE_CATALOG.md`, `ONGOING_AUDIT_2026-11-28.md`, `PRODUCTION_READINESS.md`, and `PR_RECONCILIATION_2026-12-03.md` contain November/early-December snapshots. The large implementation-status file contains many historical sections and repeated headings. Those records are valuable audit history but must be explicitly treated as historical when newer exact-head evidence exists.
4. **Capability matrices need reconciliation.** Some docs state that the Electron desktop packaging/Code-OSS path is wholly unimplemented, while current branch work demonstrates an Electron desktop host and CI packaging. The correct distinction is: Electron host/package work exists in the repository and draft PRs; a signed, notarized, user-device-accepted, publicly released product is not established.
5. **Public/private documentation boundaries are not yet fully established on main.** The audited main tree has no `docs/public/`, `docs/private/`, or `docs/internal/` collection. A separate draft PR #638 introduces public-only generation and boundary tests, but it is not merged. No private/internal document hosting is evidenced. Do not publish private material or claim private storage is provisioned.
6. **Historical upstream material is mixed-purpose.** The 47 mirrored documents and 23 curated upstream source documents are valuable reference snapshots, not current ODEI Studio implementation evidence. Some cover other ODEI products, markets, token domains, and older local stacks. Preserve the product split and label these as historical/reference material.
7. **Credential hygiene in examples needs continued attention.** The historical ModelRouter verification source includes literal local-development token strings. They are not evidence of active credentials, but must not be reusable examples. The mirrored API-key gate has already redacted its corresponding values; the source snapshot needs the same treatment.
8. **Production readiness remains NO-GO.** Documentation itself correctly records outstanding ODID issuer/configuration, production MongoDB, managed secrets, hardened workers, complete audit coverage, MAC/MAD operations, accessibility/device acceptance, monitoring, backup/restore and rollback gates. CI or static-host shell availability does not close those gates.

## Corrective changes in this audit branch

- Correct the root and desktop README product/development-host guidance.
- Replace the historical local ModelRouter key examples with explicit non-secret placeholders.
- Add this report to the canonical documentation index.
- Keep the original dated status snapshots intact; add a current audit pointer instead of rewriting historical evidence.
- Keep all publication and release claims gated on merged code, exact-head CI, external acceptance and maintainer release review.
- Added a dependency-free canonical Markdown-link validator and four fixture tests, wired into API CI for documentation changes. Exact-head API CI passed all nine jobs on PR #638 head `01f2ec9a93ca41255852c47f5f8f46c09bb993a1`.

## Canonical decisions and maintenance rules

- Product identity: **ODEI Studio / NEXUS**, an African-built AI-native development operating system (AI-DOS). It is not Zuri OS and not a trading platform.
- ODEI Studio must remain independently compatible with Vercel, Namecheap, Bluehost and other supported providers through explicit adapters/capability declarations. A provider compatibility requirement is not evidence that a provider is provisioned or production-ready.
- Treat `main` as the merged implementation baseline. Draft PRs, branch-only changes, CI artifacts, previews and historical deployment notes must be labeled separately.
- Do not call a feature complete from a specification, UI shell, mock, route declaration, unit test or CI artifact alone. Distinguish implemented, CI-verified, device-verified, staging-verified and production-accepted.
- Do not enable write-capable NEXUS tools until durable approval consumption, issuer/subject/org/project binding, restart-safe continuation, crash/concurrency tests and audit evidence pass.
- Do not enable project deletion until every writer is fenced, workers are drained, cleanup is resumable and crash/restart recovery is proven.
- Do not publish desktop installers until all platform packages, checksums, signing/notarization and target-device journeys are accepted.
- Public documentation generation must allowlist only reviewed public source paths. Internal/private collections require separately controlled storage and access policy; they must never be inferred from a folder name or included by default.
- Keep historical upstream source material intact except for credential redaction and explicit archival labeling. Never port another product's localStorage roles, secrets handling or permissive local bridge into the ODEI Studio trust model.

## High-priority documentation remediation queue

| Priority | Area | Required work |
|---|---|---|
| P0 | Current-state source of truth | Refresh README, INDEX, module catalog, implementation status and roadmap from exact main/PR evidence; preserve dated snapshots as history. |
| P0 | Identity and deployment | Remove stale Zuri-host-as-product/default-host wording; document the standalone ODEI URL and clearly distinguish hosted shell from API/ODID/NEXUS acceptance. |
| P0 | Publication boundary | PR #638 head `74f3262d255355410281f24aadd8fa1f71fcdb2b` passed API CI 9/9, Security Scanning 5/5 and public HTML publication 1/1; boundary tests now reject restricted paths, symlinks, escaping/missing local links and symlinked docs roots. Keep the PR draft pending review and establish private storage separately. |
| P0 | NEXUS governance | Reconcile approval/execution claims against PR #585 and its dependency chain; preserve the no-write-tools gate until restart-safe, one-use dispatch is proven. |
| P1 | Desktop distribution | Reconcile package workflow docs with PR #641 exact-head evidence. The last fully validated PR #641 head `8e48ef6e7e958137e1902426a70c5595fa9595ee` passed API CI, Security Scanning and Desktop Release, producing Windows NSIS, Linux AppImage and macOS x64/arm64 DMG outputs. Last validated head `546ad244f353ee325d59c9a44a397fdca37a796b` passed API CI/Security and short-height E2E; current head `34a4ccd018604fe004d2bc57c36106a6a4cbad1a` is stacked on #634 and passes API CI 8/8, Security 5/5 and short-height E2E. Artifacts remain temporary/unsigned; no public release or device acceptance exists. |
| P1 | MAC/MAD | Inventory every module against implementation and API evidence; distinguish control-plane foundations from actual provider adapters, worker deployment, operator UI, alert delivery and operational use. |
| P1 | Identity, audit and privacy | Update ODID, audit, contribution/privacy and tenant authorization docs only from verified route/configuration tests; retain all unresolved consent and production identity gates. |
| P1 | Repository intelligence / MCP | Align indexing, semantic retrieval, egress proxy, tool schema, redirect, quota, provenance and worker documentation with current exact-head branches and test results. |
| P2 | Upstream archive | Add visible historical/reference labels and maintain source commit provenance; do not mix other product roadmaps into the Studio module catalog. |
| P2 | Operations | Keep Vercel, Namecheap, Bluehost, MongoDB, secrets, DNS/TLS, backups, incident response and rollback as provider-specific acceptance gates with evidence fields. |

## Coverage inventory (all 136 Markdown-family paths; full text retrieval and staged semantic review complete)

The inventory proves path coverage and full-text retrieval for all 136 files, with staged semantic review recorded for all 135 source documents. It does not establish exhaustive line-by-line review of every passage or source-to-code reconciliation. Continue implementation reconciliation in bounded batches and record per-file findings; the documentation audit remains open until those separate checks are complete.

### Root and application guides (3)

- `README.md`
- `apps/desktop/README.md`
- `apps/web/README.md`

### Canonical product and engineering documentation (57)

- `docs/AI_CONTRIBUTION_AND_PRIVACY.md`
- `docs/API_AND_EVENTS.md`
- `docs/ARCHITECTURE.md`
- `docs/CONTINUATION_STATUS_2026-12-02.md`
- `docs/DATA_MODEL.md`
- `docs/DELIVERY_REGISTER_OFFLINE.md`
- `docs/DEPLOYMENT.md`
- `docs/DEPLOYMENT_ARTIFACTS.md`
- `docs/DESKTOP_DISTRIBUTION.md`
- `docs/DESKTOP_INGESTION.md`
- `docs/ECOSYSTEM.md`
- `docs/ECOSYSTEM_INTEGRATION_RELEASE_GATES.md`
- `docs/ENGINEERING_STANDARDS.md`
- `docs/EXECUTION_API.md`
- `docs/EXECUTION_ARTIFACT_LEASE_BINDING_REMEDIATION_2026-12-02.md`
- `docs/EXECUTION_ENGINE.md`
- `docs/EXECUTION_RUNS.md`
- `docs/EXECUTION_WORKER.md`
- `docs/HOSTING_INTEGRATIONS.md`
- `docs/IDENTITY_INTEGRATION.md`
- `docs/IDE_WORKSPACE.md`
- `docs/IMPLEMENTATION_STATUS.md`
- `docs/INDEX.md`
- `docs/LOCAL_PATCH_APPLICATION.md`
- `docs/MAC_DEMO_DATA.md`
- `docs/MAC_ENVIRONMENTS.md`
- `docs/MAC_REQUIREMENTS.md`
- `docs/MAD.md`
- `docs/MODULE_CATALOG.md`
- `docs/NEXUS-AGENT-WORKSPACE-PROGRAMME.md`
- `docs/NEXUS.md`
- `docs/NEXUS_AGENT_WORKSPACE_IMPLEMENTATION.md`
- `docs/NEXUS_CHAT_API.md`
- `docs/NEXUS_CHAT_OPERATIONALIZATION.md`
- `docs/NEXUS_EXECUTION_PANEL.md`
- `docs/NEXUS_LOCAL_CHAT_DEMO.md`
- `docs/NEXUS_PROJECT_DISCOVERY.md`
- `docs/NEXUS_TASKS.md`
- `docs/NEXUS_TRUSTED_REPOSITORIES.md`
- `docs/ODID_BROWSER_AUTH.md`
- `docs/ONGOING_AUDIT_2026-11-28.md`
- `docs/PATCH_APPROVAL_CAPABILITIES.md`
- `docs/PATCH_PROPOSALS.md`
- `docs/PRODUCTION_READINESS.md`
- `docs/PROJECT_LIFECYCLE_WRITER_AUDIT_2026-12-02.md`
- `docs/PROVIDER_CAPABILITY_RESEARCH.md`
- `docs/PROVIDER_DEPLOYMENT_MATRIX.md`
- `docs/PR_RECONCILIATION_2026-12-03.md`
- `docs/REPOSITORY_INTELLIGENCE.md`
- `docs/RESEARCH_DECISIONS.md`
- `docs/RETRIEVAL_BENCHMARK.md`
- `docs/ROADMAP.md`
- `docs/SECURITY.md`
- `docs/TESTING.md`
- `docs/UPSTREAM_ECOSYSTEM_ALIGNMENT.md`
- `docs/VERIFIED_DELIVERY_SNAPSHOT_2026-11-22.md`
- `docs/WORKSPACE_SNAPSHOTS.md`

### Operational runbooks (2)

- `docs/runbooks/MAD_EXECUTION_WORKERS.md`
- `docs/runbooks/NEXUS_PARALLEL_JOBS.md`

### Curated upstream source documents (25)

- `docs/upstream/ECOSYSTEM_HONESTY_SOURCE.md`
- `docs/upstream/ECOSYSTEM_HOSTING_SOURCE.md`
- `docs/upstream/INDEX.md`
- `docs/upstream/MIRROR_INDEX.md`
- `docs/upstream/ODEI_AI_GATEWAY_STUDIO_MODELROUTER_SOURCE.md`
- `docs/upstream/ODEI_AI_OPERATING_SYSTEM_SOURCE.md`
- `docs/upstream/ODEI_AUTH_UI_SOURCE.md`
- `docs/upstream/ODEI_IDENTITY_HOLISTIC_SOURCE.md`
- `docs/upstream/ODEI_MULTI_ECOSYSTEM_WHOLE_SOURCE.md`
- `docs/upstream/ODEI_STUDIO_DESKTOP_OFFLINE_SOURCE.md`
- `docs/upstream/ODEI_STUDIO_HOLISTIC_SOURCE.md`
- `docs/upstream/ODEI_STUDIO_MVP_SCOPE_SOURCE.md`
- `docs/upstream/ODEI_STUDIO_TECHNICAL_SPEC_SOURCE.md`
- `docs/upstream/PRODUCTION_ROLES_SOURCE.md`
- `docs/upstream/PRODUCT_MAC_CONSOLES_SOURCE.md`
- `docs/upstream/STUDIO_DEEP_AUDIT_SOURCE.md`
- `docs/upstream/STUDIO_EDITOR_DESKTOP_BRIDGE_SOURCE.md`
- `docs/upstream/STUDIO_EDITOR_PHASE_2B_SOURCE.md`
- `docs/upstream/STUDIO_EDITOR_PHASE_2C_SOURCE.md`
- `docs/upstream/STUDIO_EDITOR_WORKSPACE_SCAN_SOURCE.md`
- `docs/upstream/STUDIO_HOLISTIC_SCAN_REMEDIATION_SOURCE.md`
- `docs/upstream/STUDIO_MAC_INVESTIGATION_SOURCE.md`
- `docs/upstream/STUDIO_MAC_REMEDIATION_SOURCE.md`
- `docs/upstream/STUDIO_MODELROUTER_VERIFY_SOURCE.md`
- `docs/upstream/STUDIO_PWA_ABSOLUTE_PATH_ACCESS_SOURCE.md`

### Historical upstream mirror (47)

- `docs/upstream/mirror/ODEI Studio/docs/INDEX.md`
- `docs/upstream/mirror/docs/ai/AI_PRODUCTION_ENVIRONMENT_PROVISIONING.md`
- `docs/upstream/mirror/docs/ai/AI_PRODUCTION_READINESS_EVIDENCE_REPORT.md`
- `docs/upstream/mirror/docs/ai/CURSOR_COM_AND_AGENTS_SURFACE_RESEARCH.md`
- `docs/upstream/mirror/docs/ai/ODEI_AI_AND_STUDIO_VS_CURSOR_RESEARCH.md`
- `docs/upstream/mirror/docs/ai/ODEI_AI_GLOBAL_TOOLS_RESEARCH_AND_IMPLEMENTATION.md`
- `docs/upstream/mirror/docs/ai/ODEI_AI_GPT.md`
- `docs/upstream/mirror/docs/ecosystem/ADDRESS_AUDIT.md`
- `docs/upstream/mirror/docs/ecosystem/BUILD_ORDER_ROADMAP.md`
- `docs/upstream/mirror/docs/ecosystem/COINCORE_MARKET_INTELLIGENCE_SHELL.md`
- `docs/upstream/mirror/docs/ecosystem/ECOSYSTEM_RESCAN.md`
- `docs/upstream/mirror/docs/ecosystem/EDGE_IP_AND_API_KEYS.md`
- `docs/upstream/mirror/docs/ecosystem/GITHUB_HOSTING.md`
- `docs/upstream/mirror/docs/ecosystem/INDEPENDENT_DOMAIN_HOSTING.md`
- `docs/upstream/mirror/docs/ecosystem/MASTER_WEBSITE.md`
- `docs/upstream/mirror/docs/ecosystem/NPM_RUN_DEV_ROOT.md`
- `docs/upstream/mirror/docs/ecosystem/ODEI_36M_NATIVE_FULL_IMPLEMENTATION.md`
- `docs/upstream/mirror/docs/ecosystem/ODEI_36M_TPS_SYSTEMS_SPINE.md`
- `docs/upstream/mirror/docs/ecosystem/ODEI_CHAIN_ENABLEMENT.md`
- `docs/upstream/mirror/docs/ecosystem/ODEI_CORE_HOLISTIC.md`
- `docs/upstream/mirror/docs/ecosystem/ODEI_CREDENTIALING_SYSTEM_OCS.md`
- `docs/upstream/mirror/docs/ecosystem/ODEI_FOUNDATION_MODEL_BUILD_PACK.md`
- `docs/upstream/mirror/docs/ecosystem/ODEI_INFRASTRUCTURE_DOMAINS.md`
- `docs/upstream/mirror/docs/ecosystem/ODEI_MEMBERSHIP_PLATFORM_SHELL.md`
- `docs/upstream/mirror/docs/ecosystem/ODEI_MULTI_ECOSYSTEM_PRODUCT_MAP.md`
- `docs/upstream/mirror/docs/ecosystem/ODEI_OEXC_OLCH_INTEGRATION.md`
- `docs/upstream/mirror/docs/ecosystem/ODEI_PARTNER_PROJECTS_MMD360.md`
- `docs/upstream/mirror/docs/ecosystem/ODEI_SHARED_DROPDOWN_NAV.md`
- `docs/upstream/mirror/docs/ecosystem/ODEI_STUDIO_PUNYCODE_DEPRECATION.md`
- `docs/upstream/mirror/docs/ecosystem/ODUSD_TICKER_COLLISION_NOTE.md`
- `docs/upstream/mirror/docs/ecosystem/PRODUCT_PORTS_AND_DOMAINS.md`
- `docs/upstream/mirror/docs/ecosystem/PRODUCT_URLS_LIVE_STATUS.md`
- `docs/upstream/mirror/docs/ecosystem/PRODUCT_USER_DASHBOARDS.md`
- `docs/upstream/mirror/docs/ecosystem/PRODUCT_WEBSITES_IMPLEMENTED.md`
- `docs/upstream/mirror/docs/ecosystem/PRODUCT_WEBSITE_AUDIT.md`
- `docs/upstream/mirror/docs/ecosystem/REGISTRAR_DNS_TLS.md`
- `docs/upstream/mirror/docs/ecosystem/TOKEN_DOMAIN_MAP.md`
- `docs/upstream/mirror/docs/ecosystem/WHAT_NEXT_SCAN.md`
- `docs/upstream/mirror/docs/studio/STUDIO_API_KEY_GATE.md`
- `docs/upstream/mirror/docs/studio/STUDIO_CURSOR_DESIGN_PARITY.md`
- `docs/upstream/mirror/docs/studio/STUDIO_CURSOR_FULL_PARITY_INVESTIGATION.md`
- `docs/upstream/mirror/docs/studio/STUDIO_DESKTOP_CODE_OSS_ROADMAP.md`
- `docs/upstream/mirror/docs/studio/STUDIO_EDITOR_CURSOR_WORKSPACE_PARITY.md`
- `docs/upstream/mirror/docs/studio/STUDIO_EDITOR_HOLISTIC_INVESTIGATION.md`
- `docs/upstream/mirror/docs/studio/STUDIO_EDITOR_WINDOW_OPEN_CLONE_SSH_INVESTIGATION.md`
- `docs/upstream/mirror/docs/studio/STUDIO_EDITOR_WORKSPACE_VIEW.md`
- `docs/upstream/mirror/docs/studio/STUDIO_UPLOADED_IMAGES_INVESTIGATION.md`

## Verification limits

This report documents the primary `helloinnovators1/odeistudio` repository only. A separate read-only documentation pass was also performed on a connected private ODEI ecosystem repository; its findings are deliberately excluded from this public report to avoid disclosing internal security and personal-data details. That repository contains 257 Markdown-family files plus 26 Office/PDF files; the binary files were inventoried but not text-extracted in this pass. No files, credentials, deployments or settings were changed in that private repository. Connected-provider dashboards, local user files and secrets stores were not accessed. Exact current implementation claims must be refreshed against code and CI when each module is changed.

**Audited main SHA:** `aceae134b7eb5acfeaa826aab2ecffd886bc4d06`  
**Production/release decision:** **NO-GO until the documented gates are evidenced and independently accepted.**


## Internal-link validation

A local inline-Markdown-link check was run across the 134 audited mainline files plus the new audit report. The canonical product/engineering documentation, runbooks and updated current-status documents had **zero unresolved local targets**. The historical upstream source/mirror contains **152 unresolved local link occurrences across 41 files**, mostly references to source documents not included in this repository snapshot and machine-local canvas paths. These are explicitly inventoried in [ARCHIVE_REFERENCE_GAPS_2026-12-31.md](upstream/ARCHIVE_REFERENCE_GAPS_2026-12-31.md); no empty placeholder files were created. The three Studio source notes changed in this branch had their local cross-references repaired and now pass the link check.

## Credential-history caveat

The reusable local-development token strings identified in the historical ModelRouter source note have been replaced with non-secret generation placeholders in the current branch. This edits the current file content; it does **not** remove earlier values from Git history or other branches. The strings looked like fixed local examples and there is no evidence from this documentation scan that they are active credentials. If either value was ever used outside a disposable local environment, revoke/rotate it and review repository secret-scanning alerts. GitHub documents that secret scanning checks repository Git history across branches and recommends immediate rotation when a real credential is exposed: [GitHub Secret Scanning](https://docs.github.com/en/code-security/concepts/secret-security/secret-scanning).

## Verification refresh — 2026-12-31 UTC (2026-12-30 Pacific)

This addendum supersedes earlier in-document workflow snapshots where their PR heads or run states differ. It records exact branch heads, not merged-main status.

| PR | Current head at refresh | Verified workflows |
|---|---|---|
| #641 hosted IDE responsiveness | `34a4ccd018604fe004d2bc57c36106a6a4cbad1a` | API CI: 8/8 passed; Security Scanning: 5/5 passed. The current head is the #634-based branch and the short-height E2E assertions are included. |
| #642 documentation audit | `babccb218715b73dbaf9bc243ff55c9f7a273705` | API CI: 9/9 passed, including `docs-links`; Security Scanning: 5/5 passed, including dependency audits, secret scanning and CodeQL. |
| #638 public documentation publication | `01f2ec9a93ca41255852c47f5f8f46c09bb993a1` | API CI: 9/9 passed, including `docs-links`; Security Scanning: 5/5 passed. Public-only generation/boundary tests passed on the earlier publication-validation run; the private/internal collection is still not privately hosted or access-controlled. |
| #643 API readiness responsiveness | `893f05224cf3c00d187ac11f75958b143d8adc5f` | API CI: 8/8 passed; Security Scanning: 5/5 passed; API Container Build: 1/1 passed. Staging latency, throughput and pool-saturation benchmarks remain outstanding. |
| #632 repository-index symlink boundary | `da25e533180a382b35d4089189f1571bb110458c` | API CI: 8/8 passed; Security Scanning: 5/5 passed; API Container Build: 1/1 passed; Desktop Release: 3/3 platform jobs passed (publication skipped for PR). |
| #635 MAC provider deployment identity | `298e9bf8d645ebb96f587794c7d9559aa11c7ed4` | API CI: 8/8 passed; Security Scanning: 5/5 passed; API Container Build: 1/1 passed; Desktop Release: 3/3 platform jobs passed (publication skipped for PR). |
| #636 MAC worker identity validation | `f5da59b1f605c9096edf7fb41ca4e611041cbc7e` | API CI: 8/8 passed; Security Scanning: 5/5 passed; API Container Build: 1/1 passed. |
| #585 NEXUS call-bound approval transport | New head `0183b20c33a75c38fce6983644790fb50d3833fe` | A new regression now verifies that one approval cannot be reused across two distinct provider call IDs. API CI, Security Scanning and API Container Build were queued at this refresh; do not mark this new head green until they complete. |

The above evidence is limited to the listed commits and workflows. It does not establish production readiness, authenticated end-user acceptance, staging SLOs, real provider reconciliation, signed desktop release, or a complete durable NEXUS approval/recovery lifecycle. The NEXUS write-capability gate remains closed.

The documentation retrieval inventory remains 136 Markdown-family files (134 on the audited main baseline plus two audit-branch additions). Retrieval and staged semantic review are complete for that inventory; source-to-code reconciliation remains open. The automated local-link validator covers the canonical documentation set (66 files), not every historical upstream mirror. Historical mirror references remain separately indexed and must not be silently treated as live ODEI implementation instructions.

## Vercel deployment alignment observation — 2026-12-31 UTC

Read-only inspection of the two linked Vercel projects found:

- Frontend project `odeistudio` production deployment is `READY` on branch `main`, commit `aceae134b7eb5acfeaa826aab2ecffd886bc4d06` (2026-12-03 UTC). GitHub reports the current `main` branch at the same commit, so the observed frontend production deployment matches the current main ref.
- API project `odeistudio-api` reports a `READY` deployment with target `production` on branch `feat/nexus-real-local-demo-runtime`, commit `3ec22f913763ba4d65eb1a134f0333e9e4f5ce2e` (2026-12-18 UTC). The branch currently points to `0cfe1dae1f1edd09a7ca532dbd706b28586af93c`, 28 commits ahead of that deployed commit. This is an observed target/recency discrepancy, not proof that the project's configured production branch is wrong; verify intended release policy and deployment aliases before changing it.
- No frontend preview deployment was found for PR #641's branch, and no API preview deployment was found for PR #643's branch at inspection time. The API project did have a READY preview for PR #641's commit; that is not a frontend preview and does not validate the full hosted IDE.
- Vercel's production runtime-error summary returned no error clusters for either project in the preceding 24 hours. This does not measure client-side responsiveness, request latency, or availability SLOs.

No Vercel project settings, domains, deployment targets, environment variables, production traffic, or production resources were changed. Preview deployment creation was not attempted because the available evidence did not establish a clear quota-safe path. Reconcile the API production target and establish a quota-safe frontend/API preview verification path before a production cutover.

## Public documentation semantic review — 2026-12-31 UTC

A separate content review covered all 14 Markdown files in draft PR #638's `docs/public/` collection. The collection consistently identifies ODEI Studio / NEXUS, states that intended workflows are not proof of implementation, keeps provider compatibility lists explicitly aspirational, and avoids credentials, private infrastructure topology, customer data, and internal incident detail. The public README's NEXUS description was tightened to avoid implying the complete autonomous lifecycle is already delivered.

The review also found publication-boundary gaps beyond source-directory filtering: public Markdown could contain local links escaping `docs/public/`, and a substituted symlinked `docs/` parent could redirect generated-output cleanup. Draft PR #638 now adds fail-closed local-link validation, missing-target checks, symlink-component checks, and repository/docs-root validation before output cleanup. The latest branch head `74f3262d255355410281f24aadd8fa1f71fcdb2b` is awaiting exact-head CI and Security Scanning; these changes are not merged or publicly released.

This is a targeted semantic review of the new public collection, not completion of the broader line-by-line semantic/source-to-code review across the 136-file baseline inventory. Private/internal documentation remains unhosted and access control remains unprovisioned.



## Latest verification and deployment-quota refresh — 2026-12-31 UTC

- PR #585 NEXUS approval transport head `0183b20c33a75c38fce6983644790fb50d3833fe`: API CI 8/8, Security Scanning 5/5 and API Container Build 1/1 passed, including the single-use approval regression.
- PR #642 audit-report head `b1496743e87c9a3fa4606f1d0511bca5f55c2b5f`: API CI 9/9 and Security Scanning 5/5 passed.
- PR #638 public-documentation head `74f3262d255355410281f24aadd8fa1f71fcdb2b`: API CI 9/9, Security Scanning 5/5 and public HTML publication 1/1 passed. The branch includes public-link allowlist, missing-target, symlink and docs-root checks. This is a draft branch, not a production publication.
- PR #635 MAC provider identity head `379f9e7a6e09c96a42e5b2d44b1ec79a3ba4024f`: a new repeated-provider-ID regression was added; exact-head CI and release checks were still running at this refresh.
- Vercel team plan is Hobby. Vercel's GitHub bot reported `api-deployments-free-per-day` (more than 100 deployments in the daily allowance) on PR #641/#643 and #638. Do not trigger more deployments or upgrade the plan as part of this programme without an approved quota-safe path. The production frontend remains on current `main`; the API production-target deployment remains on a feature branch and 28 commits behind that branch's current tip, requiring release-policy reconciliation.

The full 136-file baseline text retrieval is complete, and the 14-file public collection has also had a separate content review. Exhaustive semantic/source-to-code reconciliation across the baseline and the full historical mirror set remains open. No private/internal documentation host is provisioned.


## Stacked branch integration refresh — 2026-12-31 UTC

- Public documentation PR #638 was synchronized with the current #642 audit base using merge commit `77198c15d96f9fea46299221cd018cb67d5d86c9`. The merge preserves both histories, overlays 51 non-conflicting audit-base file updates, and leaves only the public-library delta in the PR. GitHub reports mergeable; exact-head API CI 9/9, Security Scanning 5/5 and public HTML publication 1/1 passed.
- MAC worker validation PR #636 was synchronized with provider identity PR #635 using merge commit `310e1519e0a771e53529feb1f2bc2e346a8f0817`. The merge preserves worker-context validation, the provider-ID immutable predicates, the new record-provider regression, and the #635 dependency remediation. GitHub reports mergeable; exact-head API CI 8/8, Security Scanning 5/5 and API Container Build 1/1 passed.
- PR #635 head `379f9e7a6e09c96a42e5b2d44b1ec79a3ba4024f` passed API CI 8/8, Security Scanning 5/5 and API Container Build 1/1; Windows and Linux packaging passed, while macOS packaging remained queued.
- All these PRs remain drafts/open. Mergeability and CI do not authorize a protected-main merge or production deployment.


## MAC desktop packaging completion — 2026-12-31 UTC

PR #635 head `379f9e7a6e09c96a42e5b2d44b1ec79a3ba4024f` completed Desktop Release run `52887943245`: Windows, Linux and macOS package jobs all passed; release asset publication was skipped as expected for a pull request. API CI 8/8, Security Scanning 5/5 and API Container Build 1/1 also passed on that exact head. This is CI packaging evidence, not a signed/public desktop release or end-user device acceptance.


## Repository-wide continuation refresh — 2026-12-30

### Documentation path-count reconciliation

The audited protected-main baseline contains **134 tracked Markdown-family files** (.md, .mdx, .rst, .txt, .adoc): 3 root/application README files, 59 canonical docs/ files and 72 upstream/reference Markdown-family files. The audit branch adds two Markdown-family audit reports, giving **136 files in the audit-branch inventory**. This reconciles the baseline and branch counts; it does not imply that all 136 have received line-by-line semantic/source-to-code validation. The report's disposition remains: full-text retrieval and targeted consistency/link review complete; exhaustive semantic reconciliation open.

The complete current-main recursive Git tree contains 362 blobs. This count is a repository file inventory, not a documentation count; source, workflow, test, package and configuration files are included.

### Open PR queue and coordination risk

A fresh GitHub search returned **356 open PRs** (342 drafts and 14 non-drafts) across the repository. The 14 non-draft PRs at this refresh are #532, #419, #533, #531, #530, #508, #423, #422, #287, #289, #363, #362, #361 and #288. The draft queue remains the dominant coordination risk. Do not close or merge work solely because a title appears duplicated: compare base/head ancestry, exact diffs, issue acceptance criteria and unique tests first. Prioritize dependency-owner PRs and dependency-coherent stacks; stale dependency-bot updates need compatibility and exact-head CI review rather than blind merging.

### Vercel deployment inventory

The connected Vercel project odeistudio (prj_NWP3i6HFCJb7UKpbyy79lWOPqnUd) is linked to helloinnovators1/odeistudio and uses Vite. The latest deployment inventory returned:
- Latest deployment: preview state READY, branch feat/nexus-agent-settings, commit dd0329a9f51ff16086c5c4bb80771c63c0ece61f, deployment created 2026-12-18.
- Latest production-target deployment: state READY, branch main, commit aceae134b7eb5acfeaa826aab2ecffd886bc4d06, created 2026-12-02.
- Project domains include odeistudio.vercel.app, but the project metadata reports live: false; the latest preview being READY is not proof that the production domain is currently serving that deployment.
- The latest preview is not the current #641 hosted-companion responsive branch, and no Vercel preview for #641 was confirmed by this inventory.

**Decision:** do not change production alias/domain, promote a preview, or deploy from a feature branch. First verify the current project/team and deployment quota, obtain a quota-safe preview for the exact responsive branch if available, and run browser viewport/authenticated journey tests against that exact commit. Then reconcile the stale production target with the protected-main release gates. The Vercel project being READY does not establish that https://odeistudio.vercel.app/ is reachable or healthy.

### Updated parallel acceptance priorities

1. **Frontend:** PR #641 is the current hosted-companion/responsive workspace slice. API CI and Security Scanning passed on its current recorded head, but the exact head still needs current Desktop Release evidence where applicable and a Vercel/browser preview. Run responsive visual and functional acceptance across mobile, tablet, desktop, short viewport, zoom, keyboard and screen-reader paths.
2. **Backend:** PR #643 has API CI, Security Scanning and API Container Build passing on its exact head. Staging Atlas pool saturation, connection timeout, liveness/readiness latency and recovery measurements remain outstanding. Do not use production as a load-test environment.
3. **Documentation:** preserve the 134-main/136-audit-branch distinction above. Continue semantic/source-to-code reconciliation in bounded, cited batches; label upstream mirror material as historical and other-product reference.
4. **NEXUS and companion:** maintain no-write execution until durable one-use approval consumption, tenant/subject/project binding, worker lease, encrypted continuation, crash recovery and end-to-end evidence pass. Companion writes remain explicit-owner-approved and transaction-journal governed.
5. **MAC/MAD:** continue deployment worker identity, provider receipt integrity, timestamp/schema validation and rollback evidence. Provider adapter availability is not proof of provisioned credentials or production deployment.
6. **Repository intelligence and MCP:** complete tenant isolation, stale/deletion invalidation, bounded resource behavior, safe egress/redirect, webhook replay and browser-worker isolation.
7. **Release:** synchronize stacks, rerun exact-head checks, obtain independent review, merge only under protection, then use staging and explicit release approval. No production promotion or traffic cutover is implied by this report.

No protected-main merge, production deployment, domain/alias change, production database mutation, credential rotation or paid plan change was made by this refresh.


## Exact-head CI completion — 2026-12-31 UTC (latest poll)

The three workflow runs created by the latest audit-report commit have now materialized and completed. This supersedes the earlier “queued/in progress” observation for these exact run IDs:

- Push API CI `52894382421`: **9/9 jobs passed** — MongoDB integration, Windows/Ubuntu Python 3.10/3.12, web, docs links, production smoke and desktop security.
- PR API CI `52894385284`: **9/9 jobs passed** on the audit PR head — same full matrix, including web and docs-link validation.
- PR Security Scanning `52894385256`: **5/5 jobs passed** — CodeQL, web/desktop/Python dependency audits and secret scanning.

This verifies these exact workflow runs only. It does not imply the PR is merged, complete semantic review of all 136 documents, device-level responsive acceptance, staging load acceptance, or production readiness. PR #642 remains a draft pending the repository's review and merge requirements.


## Responsive short-viewport follow-up — 2026-12-31 UTC

PR #641 head `e3e61756440c0816c4c54a5df55fcfb4eb1c78d8` adds a short-desktop-viewport correction: the IDE shell's earlier `min-height:560px` is overridden with `min-height:100vh` for desktop viewports shorter than 560px, and the Playwright matrix now includes 1024×480 and 1440×480. Exact-head API CI run [52901945928](https://github.com/helloinnovators1/odeistudio/actions/runs/52901945928) completed **8/8 passed**, including the web job and all Python/MongoDB/desktop checks. Exact-head Security Scanning run [52901945919](https://github.com/helloinnovators1/odeistudio/actions/runs/52901945919) completed **5/5 passed**, including CodeQL, secret scanning and all three dependency audits. These are CI/E2E job results; the API-project Vercel preview is not a frontend hosted-preview validation. Full device/browser accessibility and hosted frontend preview acceptance remain open because the frontend preview is still blocked by the Vercel Hobby deployment quota.


## Exact-head audit and Actions scheduling recheck — 2026-12-31 UTC

The latest audit-report head `962202dedf40975994605bac544195c8a030f77e` completed both exact-head workflows:

- API CI [52902281414](https://github.com/helloinnovators1/odeistudio/actions/runs/52902281414): **9/9 jobs passed**, including docs-links, web, MongoDB integration, desktop-security, production-smoke-script and Ubuntu/Windows Python 3.10/3.12.
- Security Scanning [52902281395](https://github.com/helloinnovators1/odeistudio/actions/runs/52902281395): **5/5 jobs passed**, including CodeQL, secret scanning and Python/web/desktop dependency audits.

The historical zero-job Actions issue #269 was updated with this current evidence. The symptom did not reproduce on these representative current heads: all jobs were created and completed successfully. This does not repair or explain the older historical pending runs with empty job arrays, nor expose repository/organization runner, billing or support telemetry. Issue #269 therefore remains open for the original control-plane evidence and any affected stale check-suite cleanup; no workflow or branch-protection policy was weakened.

The responsive frontend PR #641 exact head `e3e61756440c0816c4c54a5df55fcfb4eb1c78d8` separately passed API CI **8/8** and Security Scanning **5/5**. This includes automated responsive/E2E coverage but does not replace hosted Vercel frontend preview, device acceptance, accessibility review or authenticated end-to-end journeys. The frontend preview remains blocked by the Hobby deployment quota.

The backend PR #643 exact head `893f05224cf3c00d187ac11f75958b143d8adc5f` passed API CI **8/8**, Security Scanning **5/5** and API Container Build **1/1**. Staging Atlas topology, pool-saturation/load, latency and recovery acceptance remain outstanding.

The full 136-file Markdown-family semantic/source-to-code reconciliation remains in progress; successful CI validates repository checks, not the completeness of that human/semantic audit. No merge, production deployment, traffic cutover, production database mutation or quota/plan change was performed.


## Semantic reconciliation batch 1 — canonical architecture and operational contracts

**Scope reviewed in this batch (10 canonical documents):** `ARCHITECTURE.md`, `ECOSYSTEM.md`, `IMPLEMENTATION_STATUS.md`, `MODULE_CATALOG.md`, `NEXUS.md`, `EXECUTION_ENGINE.md`, `EXECUTION_WORKER.md`, `DEPLOYMENT.md`, `IDE_WORKSPACE.md`, and `MAD.md`.

### Reconciliation findings

1. **Architecture and handbook are specifications, not delivery evidence.** `ARCHITECTURE.md` and `ECOSYSTEM.md` describe the intended planes, capabilities and definition-of-done. Their statements must not be interpreted as proof that every listed plane is deployed. Their explicit implementation-boundary/definition-of-done language is consistent with keeping modules partial until authorization, persistence, failure handling, tests, observability and operations are evidenced.
2. **Implementation status and module catalog are historical snapshots.** `IMPLEMENTATION_STATUS.md` identifies its 2026-12-03 reconciliation as historical; `MODULE_CATALOG.md` identifies a 2026-11-30 snapshot. Their module counts and branch inventories are not current completion metrics. Open PRs and passing CI must not be counted as merged or production-accepted capabilities.
3. **NEXUS governance contract is consistent with the no-write release gate.** `NEXUS.md` distinguishes implemented vertical slices from incomplete autonomy and explicitly requires encrypted restart-safe continuation, tenant/subject/project binding, atomic one-use approval consumption at dispatch, crash/concurrency/replay tests and independent review. No documentation supports enabling general write-capable tools yet.
4. **Execution worker is a separate deployment boundary.** `EXECUTION_ENGINE.md` and `EXECUTION_WORKER.md` require an independently operated hardened worker and actual host acceptance. Unit tests or an API deployment do not prove the worker is deployed or safe for hostile workloads.
5. **IDE capability claims are bounded.** `IDE_WORKSPACE.md` correctly describes Monaco as read-only, filesystem watching and terminal as unavailable, and the NEXUS UI apply path as narrower than the companion batch service. Its prior #641 head and workflow evidence had become stale; this batch corrected the evidence note to latest responsive commit `b947b035bfd60c00a8056f10f45673497a41bb43` and marked its exact-head CI as in progress rather than inheriting earlier-head pass claims.
6. **MAD telemetry is not a complete operations dashboard.** `MAD.md` explicitly distinguishes the implemented telemetry foundation from missing dashboard, incident lifecycle, alert delivery, operator provisioning and production telemetry acceptance. Do not surface synthetic values as live operational metrics.
7. **Deployment guidance preserves environment boundaries.** `DEPLOYMENT.md` requires immutable artifacts, preview/staging verification, approval, rollback and secret isolation; its production NO-GO language is consistent with current release restrictions.

### Source-to-code reconciliation still required

This batch is a document-level semantic review and status consistency check, not proof of every implementation detail. Follow-up work must compare each contract with the current source, route authorization, persistence model, test coverage, runtime configuration and deployed evidence. In particular: verify NEXUS approval consumption and worker dispatch in the actual model-tool loop; prove the execution worker's hardened host and recovery behavior; validate every IDE state against browser journeys; and reconcile MAC/MAD metric sources with live authorized telemetry. No unsupported capability was promoted to “complete.”


## Semantic reconciliation batch 2 — identity, API, data, repository and deployment contracts

**Scope reviewed in this batch (10 canonical documents):** `API_AND_EVENTS.md`, `DATA_MODEL.md`, `HOSTING_INTEGRATIONS.md`, `IDENTITY_INTEGRATION.md`, `ODID_BROWSER_AUTH.md`, `PROVIDER_DEPLOYMENT_MATRIX.md`, `REPOSITORY_INTELLIGENCE.md`, `SECURITY.md`, `EXECUTION_API.md`, and `NEXUS_TASKS.md`.

### Reconciliation findings

1. **Authentication is a foundation, not a live identity integration.** The browser PKCE client and strict API JWT verifier are documented as implemented, but production ODID issuer/client/JWKS/audience/CORS registration and live staging verification remain absent. The identity simulation/upstream role labels are explicitly not trusted authorization.
2. **Tenant authorization is server-owned and not yet uniformly audited.** API and data-model docs describe issuer+subject membership binding, server-side project authorization, and transactional task state/event/audit writes. They also explicitly identify route-by-route authorization/audit coverage, companion pairing/revocation, authentication outcomes, tool execution audit, audit export, and production database role immutability as incomplete.
3. **Task approval is not execution permission.** Task approval, patch approval and terminal execution are separate controls. Execution requires a separate approved run, a deployment-owned digest-pinned profile and an isolated worker; a task's approved state must never be rendered as task completion.
4. **Repository intelligence has real snapshot provenance but remains partial.** Current documentation specifies tenant/project/revision scoping, digest verification, stale-index fail-closed behavior and explicit cloud consent for embeddings/search. Language coverage, incremental index behavior, semantic-provider acceptance and retrieval-quality measurement still need evidence; do not describe a fully live semantic index without a configured provider and benchmark.
5. **Provider compatibility is a capability matrix, not an assertion of provisioning.** The deployment matrix distinguishes registrar, DNS, frontend, API, worker, database, identity, model, object storage and observability roles. Vercel, Namecheap and Bluehost compatibility must be validated against actual product APIs and account entitlements; none is proof that a production hosting chain is provisioned. Shared Bluehost hosting must not be assumed to run FastAPI, replica-set MongoDB, OCI workers or hostile-code sandboxes.
6. **Security documentation is explicit about gaps.** Insert-only application interfaces do not by themselves make audit records tamper-proof; production DB roles must deny update/delete. Companion remains a local developer prototype until identity binding, complete audit, signed distribution, durable recovery and target-device acceptance are verified.

### Follow-up source-to-code checks

The next source reconciliation must map every protected API route to authentication, membership, project/task ownership, tenant filters and audit behavior; compare actual index refresh/search code to the documented stale-revision and consent rules; verify execution API profile resolution and GridFS cleanup paths; and test provider adapters only against sandbox accounts with least-privilege grants. This batch reviewed contracts and explicit limitations; it does not claim complete route-by-route or provider acceptance.


## Semantic reconciliation batch 3 — imported upstream source snapshots

**Scope reviewed in this batch (10 curated upstream documents):** `upstream/INDEX.md`, `upstream/MIRROR_INDEX.md`, `ECOSYSTEM_HONESTY_SOURCE.md`, `ECOSYSTEM_HOSTING_SOURCE.md`, `ODEI_AI_OPERATING_SYSTEM_SOURCE.md`, `ODEI_AUTH_UI_SOURCE.md`, `ODEI_IDENTITY_HOLISTIC_SOURCE.md`, `ODEI_STUDIO_DESKTOP_OFFLINE_SOURCE.md`, `ODEI_STUDIO_TECHNICAL_SPEC_SOURCE.md`, and `PRODUCTION_ROLES_SOURCE.md`.

### Reconciliation findings

1. These are provenance-labelled historical snapshots from the linked ODEI Multi-Ecosystem source tree at `b9878e8dcc34942ec10fa5fddea34028a5456b42`, not current ODEI Studio implementation evidence. The source index originally reported 68 source documents represented as 47 mirrored originals and 21 curated snapshots, but omitted two existing curated files (`ECOSYSTEM_HOSTING_SOURCE.md` and `ECOSYSTEM_HONESTY_SOURCE.md`) already linked from `upstream/INDEX.md`. `MIRROR_INDEX.md` now indexes all 70 files: 47 mirrored originals and 23 curated snapshots.
2. The imported AI operating-system and technical-spec documents contain ambitious target architectures and explicit production dependencies (identity, database/audit retention, secrets, provider contracts/billing, vector retrieval, authenticated connectors, policy, rate limits, monitoring, packaging and model serving). These requirements are useful as backlog/reference material, but must not be counted as implemented in this repository without source and runtime proof.
3. The imported identity and production-role material is not an authorization contract. The current canonical identity/security docs correctly supersede browser-local role simulation and demo invite flows with server-verified issuer/subject, token and membership requirements.
4. The imported hosting and desktop/offline documents describe plans and historical provider routes. Current canonical provider matrix and deployment gates govern actual Vercel/Namecheap/Bluehost compatibility; imported references do not prove any domain, account, host, worker or offline model is provisioned.
5. Some upstream ecosystem material discusses other ODEI products and domains. It must remain clearly marked as reference-only and must not redefine ODEI Studio / NEXUS as a trading platform or merge unrelated product capabilities into this product's scope.
6. The source mirror index records credential redaction and refresh requirements. Future mirror refreshes must repeat secret scanning and provenance/date checks; historical credential-like strings must never be reused.

### Remaining mirror review

The remaining upstream mirror files still require individual semantic classification into current Studio requirement, separate-product reference, historical/obsolete note or unsupported proposal. Missing linked source documents and broken paths in the historical mirror are catalogued separately; they should not be silently reconstructed or treated as current repository dependencies.

## Semantic reconciliation batch 4 — dependency-security workflow evidence

**Scope:** .github/workflows/security.yml, apps/web/package.json, apps/web/package-lock.json, and apps/desktop/package.json, cross-checked against the actual push-triggered Security Scanning job logs for PR #643's recorded head.

### Findings

1. The workflow intentionally runs security scanning on both push and pull_request, as well as scheduled and manually dispatched runs. The push and PR events therefore represent distinct evidence and must not be conflated.
2. The push-triggered Security Scanning run 52885151394 failed its Web dependency audit and Desktop dependency audit jobs. The captured web audit output reports DOMPurify versions <=3.4.18 with two advisories, including high severity. The desktop audit output reports six vulnerabilities (five moderate, one high) through the Electron packaging dependency tree, including tar, semver, app-builder-lib, dmg-builder, and electron-builder-squirrel-windows.
3. The PR-triggered security scan for the same recorded PR head was reported as five of five jobs passing. This discrepancy is not evidence that the push findings were false or remediated; it requires reproducible install/audit comparison using the same commit, lockfile state, npm version, lifecycle-script policy and audit registry response.
4. The inspected web manifest declares React, Monaco, Vite, TypeScript, Vitest and Playwright but does not directly declare DOMPurify. The lockfile and full dependency graph must therefore be examined to identify the introducing dependency and determine whether the audit log corresponds to precisely the same lockfile revision.
5. The desktop manifest includes overrides for minimatch, node-gyp and tar (currently tar: 8.0.5). The audit output still reported vulnerable transitive dependency paths. A successful override declaration is not proof that every resolved package uses the patched version.
6. The current workflow installs desktop dependencies with npm install --ignore-scripts --no-audit --no-fund and then runs npm audit --audit-level=high. Unlike the web job, the desktop directory did not expose a committed package-lock.json at the inspected PR head. Without a committed lockfile, repeatability and exact dependency provenance are weaker.

### Required remediation and acceptance

- Re-run both dependency audits against the exact same commit SHA in isolated clean environments; preserve full JSON audit output and resolved dependency trees as CI artifacts.
- Establish and commit a reproducible desktop lockfile if the repository's packaging workflow supports it; align CI installation with npm ci where a lockfile is present.
- Identify the actual transitive DOMPurify introducer and update the responsible dependency or a narrowly scoped safe override; do not apply blind npm audit fix --force changes.
- Reconcile Electron packaging dependency ranges and overrides against patched upstream releases; verify Windows, macOS and Linux packaging compatibility before accepting a dependency update.
- Require both push and pull-request security scans to pass on the same resulting commit. Do not suppress audit findings or weaken severity thresholds.

**Status:** discrepancy identified and documented; dependency remediation is not yet verified. The reported API CI and PR-triggered security passes remain valid for their own workflow executions, but do not supersede the failed push-triggered dependency audits. No production release or security-gate bypass is authorized by this finding.

## Semantic reconciliation batch 5 — upstream AI and ecosystem mirror (10 of 47)

**Scope reviewed:** the six historical AI mirror documents `AI_PRODUCTION_ENVIRONMENT_PROVISIONING.md`, `AI_PRODUCTION_READINESS_EVIDENCE_REPORT.md`, `CURSOR_COM_AND_AGENTS_SURFACE_RESEARCH.md`, `ODEI_AI_AND_STUDIO_VS_CURSOR_RESEARCH.md`, `ODEI_AI_GLOBAL_TOOLS_RESEARCH_AND_IMPLEMENTATION.md`, `ODEI_AI_GPT.md`; and four ecosystem mirror documents `ADDRESS_AUDIT.md`, `BUILD_ORDER_ROADMAP.md`, `COINCORE_MARKET_INTELLIGENCE_SHELL.md`, `ECOSYSTEM_RESCAN.md`.

### Classification and findings

1. All ten files carry historical-source provenance and refer to source commit `b9878e8dcc34942ec10fa5fddea34028a5456b42`. They describe a separate, much broader ODEI Multi-Ecosystem repository and must remain reference-only, not instructions or implementation evidence for this ODEI Studio repository.
2. The two AI production documents describe provisioning scripts, observability services, provider credentials, gateways and CI readiness gates in the upstream repository. Their PASS score is a dated static/code readiness snapshot from 2026-08-04, not evidence that these services, keys, endpoints or production controls exist in ODEI Studio.
3. The Cursor research documents explicitly separate ODEI AI intelligence/gateway from ODEI Studio as creator/IDE, and identify cloud-agent fleets as a future capability dependent on AI and infrastructure. This is compatible with the Studio product boundary, but the referenced upstream services and capabilities cannot be attributed to this repo.
4. The imported ODEI GPT document describes a different AI product surface, its own API and JSON chat store, and explicitly identifies voice/file attachment controls as stubs. It must not be used as evidence that NEXUS has those implementations.
5. ADDRESS_AUDIT.md lists local product ports and 21 historical product URLs as 200 OK on 2026-07-24. These are historical local-environment observations and do not establish current public DNS, TLS, uptime, provider ownership or deployment health.
6. BUILD_ORDER_ROADMAP.md is a cross-ecosystem product and financial-rails roadmap. It includes wallet, token, DEX, exchange, DeFi and other product programmes. These are outside ODEI Studio's product scope unless a separately authorized integration contract explicitly applies; they must not redefine Studio as a trading or financial product.
7. COINCORE_MARKET_INTELLIGENCE_SHELL.md describes CoinCore as a separate product and includes local endpoints and historical live-feed/curated-data claims. No CoinCore implementation, data feed or market-intelligence service is established by this Studio mirror.
8. ECOSYSTEM_RESCAN.md is a dated July 2026 workspace inventory and labels its own counts and live-code status as a historical snapshot. Its counts and build-order statements must not be copied into current Studio status metrics.
9. The imported material includes machine-local paths, local ports, dated provider claims and cross-repository links. Broken links to absent upstream source files are archival provenance gaps, not missing Studio source files; do not create empty placeholders or silently port those files.
10. The audit inventory's curated-upstream count is corrected here to **25** (not 21), matching the explicit 25-path list in the report. The historical mirror count remains 47. The full 136-file retrieval baseline remains distinct from the staged semantic-review count.

### Source-to-code disposition

These ten documents are classified as **historical/reference-only**. No Studio feature, production dependency, provider integration, product roadmap item or runtime claim is promoted from them. Their source commit and provenance labels are retained. Remaining 37 historical mirror files and remaining canonical documentation still require semantic/source-to-code review.

**Batch 5 completion:** 10 additional mirror documents reviewed; cumulative semantic review count is now at least 40 documents (30 prior canonical/upstream documents plus these 10). This is not an exhaustive 136-document semantic audit.

## Dependency-audit discrepancy root cause and remediation — 2026-12-31 UTC

An exact-head comparison of PR #643's push and pull-request Security Scanning runs identified the cause of the earlier contradictory results.

- Push Security Scanning run `52885151394` checked out the branch head `893f05224cf3c00d187ac11f75958b143d8adc5f` directly. Its Web dependency audit installed from the branch's own `apps/web/package-lock.json`, which still resolved DOMPurify `3.4.17` through Monaco; the job failed with two advisories (one high). Its Desktop audit used `npm install` without a committed desktop lockfile and failed with six vulnerabilities (five moderate, one high).
- Pull-request Security Scanning run `52885157749` checked out the PR merge ref, which included the #634 base's dependency remediation. Its Web and Desktop audits both reported zero vulnerabilities. This was not a false-positive push result: the branch head and PR merge ref contained different dependency state.
- PR #634's remediation includes a DOMPurify `^3.5.2` override and lockfile update, Electron packaging overrides for `tar` `^8.2.1` and `semver` `^7.8.6`, and a committed desktop package lockfile.
- Corrective synchronization was applied directly to PR #643's head branch: the four web/desktop package manifest and lock files were synchronized from the exact #634 remediation head. The missing desktop lockfile was added. Security workflow desktop installation was changed from non-deterministic `npm install` to `npm ci --ignore-scripts --no-audit --no-fund` so the audit evaluates the committed lockfile.
- Remediation commits on PR #643 branch: desktop lockfile `650ba510f3571e5ce2642cb86b67874a8db0b989`; deterministic desktop audit workflow `8a07ff006d6adff2eb21283ba5c59e56d07ecec0`. The two web package files and desktop manifest were synchronized in preceding commits on the same branch.

**Verification status:** remediation has been committed, but fresh push and pull-request API CI, Security Scanning and container checks for the final PR #643 head are required before calling the discrepancy closed. Do not infer a pass from the earlier merge-ref run. No audit severity threshold was weakened and no production system was changed.

## Semantic reconciliation batch 6 — upstream ecosystem hosting and non-Studio product references (10 of 47)

**Scope reviewed:** `EDGE_IP_AND_API_KEYS.md`, `GITHUB_HOSTING.md`, `INDEPENDENT_DOMAIN_HOSTING.md`, `MASTER_WEBSITE.md`, `NPM_RUN_DEV_ROOT.md`, `ODEI_36M_NATIVE_FULL_IMPLEMENTATION.md`, `ODEI_36M_TPS_SYSTEMS_SPINE.md`, `ODEI_CHAIN_ENABLEMENT.md`, `ODEI_CORE_HOLISTIC.md`, and `ODEI_CREDENTIALING_SYSTEM_OCS.md` in the historical mirror.

### Classification and findings

1. All ten files identify the same imported ODEI Multi-Ecosystem source commit `b9878e8dcc34942ec10fa5fddea34028a5456b42`. Their local paths, commands, endpoints, ports, products and deployment statuses belong to that separate historical repository. They are not instructions to run against this Studio repository.
2. The edge-IP/API-key and GitHub-hosting guides describe a different hosting automation kit using registrar API credentials, GitHub Actions secrets and an independently operated VPS. They explicitly require real secrets, a real edge IP and user-controlled provider accounts before live DNS/deployment. No registrar credential, edge IP, VPS, DNS activation or hosting workflow is proven provisioned for ODEI Studio by these documents.
3. The independent-domain-hosting guide itself distinguishes a ready local routing/DNS kit from production readiness: it records historical kit readiness and low go-live readiness, says local ports are not production, and notes missing trusted Identity/RBAC and separate production data/secrets. Its prominent ENABLED heading must not be copied as a Studio production status.
4. The master-website and root npm-dev guides describe a multi-product workspace, local ports and root scripts. Their port numbers and commands do not establish Studio's Vite deployment, API availability or current local development scripts.
5. The 3.6M TPS and native implementation documents label their numbers as lab measurements/design targets. They explicitly state that geographic multi-region operation, thousands of healthy BFT processes, native runtime build prerequisites and independent mainnet audit are not achieved. These claims are unrelated to Studio/NEXUS performance and must not be used as benchmarks or product capability statements.
6. ODEI Chain enablement describes a local OPMS PoA/BFT simulation and explicitly denies public/decentralized/production-mainnet status. It is outside Studio's AI-DOS runtime and not an ODEI Studio module.
7. ODEI Core is described as a shared-platform blueprint with no Core code repository at the historical snapshot. Its planned shared identity/payment/blockchain/communication services are not established Studio dependencies.
8. OCS describes a separate credentialing product with local-simulation fixtures, file-backed demo state and gated production identity/signing/accreditation. It must not be mistaken for Studio identity or NEXUS credential issuance, and its demo APIs do not establish Studio capabilities.
9. The source contains stale cross-links to files outside the imported mirror and product-specific local paths. These are archival source-integrity limitations; do not create empty Studio files or silently import financial, chain, credentialing or hosting product code to satisfy those links.
10. The documents' historical status statements (for example, enabled kits, live remotes, local chain status and product URL checks) are snapshots from July/August 2026. They are not current service health, deployment evidence, provider account verification or production authorization.

### Source-to-code disposition

All ten documents are **historical/reference-only** for ODEI Studio. Hosting concepts may inform a future provider-neutral MAC adapter design only after current contracts, secret boundaries, provider capabilities and release gates are independently verified. Financial, blockchain, 3.6M TPS, Core and credentialing product claims remain outside this Studio audit's implementation scope. No production status or capability is promoted from these documents.

**Batch 6 completion:** 10 additional historical mirror documents semantically reviewed. Cumulative staged semantic review is now at least 50 documents (40 prior canonical/upstream documents plus this batch); 37 historical mirror documents remain after the prior batch count, and the broader canonical-doc reconciliation remains open. The full retrieval inventory and the semantic review counts are intentionally tracked separately.

## Semantic reconciliation batch 7 — upstream foundation, product map and cross-product contracts (10 of 47)

**Scope reviewed:** `ODEI_FOUNDATION_MODEL_BUILD_PACK.md`, `ODEI_INFRASTRUCTURE_DOMAINS.md`, `ODEI_MEMBERSHIP_PLATFORM_SHELL.md`, `ODEI_MULTI_ECOSYSTEM_PRODUCT_MAP.md`, `ODEI_OEXC_OLCH_INTEGRATION.md`, `ODEI_PARTNER_PROJECTS_MMD360.md`, `ODEI_SHARED_DROPDOWN_NAV.md`, `ODEI_STUDIO_PUNYCODE_DEPRECATION.md`, `ODUSD_TICKER_COLLISION_NOTE.md`, and `PRODUCT_PORTS_AND_DOMAINS.md`.

### Classification and findings

1. All ten are historical snapshots imported from `infoedutechos/ODEI-Multi-Ecosystem` at source commit `b9878e8dcc34942ec10fa5fddea34028a5456b42`. They describe the wider Multi-Ecosystem repository and are not direct implementation evidence for this ODEI Studio repository.
2. The Foundation Model Build Pack describes a separate model-training and serving programme with scaffolded pipelines, evaluation, red-team and release-controller files. It explicitly says a frontier model is not trained and requires dataset lineage, safety, evaluation and serving gates. No proprietary foundation model or production training system is established for ODEI Studio by this document.
3. The 20 Infrastructure Domains map is a wider ODEIAfrica strategy/tokens map, including payments, stablecoins, markets, governance and other product domains. It is not ODEI Studio's module catalog and must not expand Studio into a financial/trading product.
4. The Membership shell is a distinct product on historical port 5225. The document labels billing/entitlements local simulation and not charged until payment rails exist. It is not a Studio subscription, account-entitlement or billing implementation.
5. The Multi-Ecosystem product map and ports/domains register list dozens of independent product surfaces, historical localhost ports, old Studio website/app/API/path-bridge endpoints and product-specific local login examples. These are not Studio's current Vite/API routes, current public URLs, verified DNS or production deployments. Do not reuse credentials or old port assumptions.
6. The OEXC/OLCH integration document describes separate Exchange and Launchpad products, paper listings and simulated applications. It is outside Studio scope and explicitly says those surfaces are not live capital raises.
7. The Partner Projects/MMD360 note describes a separate partner-tenant local simulation, not Studio multi-tenancy or production partner infrastructure. Its stated file-backed tenancy and district fixtures are not evidence of Studio tenant isolation.
8. The shared dropdown navigation kit is described as living in the other repository's `apps/_shared/odei-nav/` with a sync script and product-specific hooks. It is not proof that this Studio repo uses that kit; Studio's actual navigation and responsive implementation must be checked in this repository's source and tests.
9. The punycode note attributes a historical warning to the Cursor CLI/Node install path and says the inspected upstream extension/path-bridge did not import punycode. It is a historical upstream diagnosis, not a current Studio dependency audit; do not suppress warnings or change dependencies based on it without reproducing the current call stack.
10. The ODUSD ticker note concerns a separate stablecoin product and browser local-store migration. It has no bearing on Studio identity, NEXUS state or data models.
11. The imported maps contain numerous historical internal paths and local URLs, including credentials/login examples in product documentation. The mirror's redaction/provenance banner does not convert these into safe or current operational instructions. Keep them isolated as archival references.

### Source-to-code disposition

All ten files are classified **historical/reference-only** for ODEI Studio. No model-training capability, product domain, financial rail, token, membership feature, partner tenant, shared navigation package or historical port is promoted into current Studio implementation status. Where concepts overlap (model registry, provider routing, tenancy, navigation, independent hosting), current Studio source and acceptance tests remain the sole implementation evidence.

**Batch 7 completion:** 10 additional historical mirror documents reviewed. Cumulative staged semantic review is now at least 60 documents (30 earlier canonical/upstream reviews plus 30 historical mirror reviews across batches 5–7). Of the 47 historical mirror documents, 30 have now been semantically reviewed and 17 remain. Canonical documentation source-to-code reconciliation remains in progress; the 136-file retrieval baseline is not a semantic-completion claim.

## Semantic reconciliation batch 8 — upstream product status, dashboards, registrar and token catalog (7 documents)

**Scope reviewed:** `PRODUCT_URLS_LIVE_STATUS.md`, `PRODUCT_USER_DASHBOARDS.md`, `PRODUCT_WEBSITES_IMPLEMENTED.md`, `PRODUCT_WEBSITE_AUDIT.md`, `REGISTRAR_DNS_TLS.md`, `TOKEN_DOMAIN_MAP.md`, and `WHAT_NEXT_SCAN.md`.

### Classification and findings

1. All seven documents are historical snapshots from the separate `infoedutechos/ODEI-Multi-Ecosystem` repository at source commit `b9878e8dcc34942ec10fa5fddea34028a5456b42`. The status pages are dated July–August 2026 and explicitly distinguish local HTTP 200 from production. Their ports, domains and service claims are not current ODEI Studio deployment or uptime evidence.
2. `PRODUCT_URLS_LIVE_STATUS.md` lists many localhost product shells and explicitly labels Membership as browser-local simulation, Marketplace as local simulation, Studio website as private preview and other services as local. The list does not verify any of those addresses from the present environment and must not be copied into Studio's deployment status.
3. `PRODUCT_USER_DASHBOARDS.md` and the website implementation/audit reports describe 21 separate product shells generated in the other repository, with historical role routing and a script to regenerate them. Their 21/21 counts are not Studio app route coverage, accessibility, responsiveness or production readiness evidence.
4. `REGISTRAR_DNS_TLS.md` explains that DNS activation requires domain ownership, provider API keys and an edge IP. It describes a historical multi-provider hosting kit, but it does not prove that Studio's Namecheap, Bluehost, Vercel or other provider integrations have credentials, verified DNS, TLS or an activated edge. Provider compatibility remains a capability/adapter requirement, not a live provisioning claim.
5. `TOKEN_DOMAIN_MAP.md` catalogues ODEIAfrica and DiCEIAfrica domain/token concepts, including financial, identity and creator verticals. It is a separate suite taxonomy, not an ODEI Studio/NEXUS product roadmap. ODEI Studio remains an AI-native development operating system, not a trading or token platform.
6. `WHAT_NEXT_SCAN.md` records a July 2026 runtime snapshot of a different OPMS workspace, including local ports and a list of other products that were then documentation-only. Its proposed Core/Identity/Wallet/Pay sequencing belongs to that source repository and cannot establish current Studio modules or supersede the NEXUS roadmap.
7. Several of these historical files contain stale local routes, source-relative links and generated-site assumptions. Treat them as archival provenance only; do not create placeholder routes, claim local service health, or import product/token/financial scopes into Studio based solely on them.

### Source-to-code disposition

All seven files are **historical/reference-only** for ODEI Studio. Current Studio frontend routes, backend APIs, identity, deployment adapters and responsive acceptance must be established from this repository's code, current workflow evidence and provider-specific integration tests. The historical product count, port map, token catalog and OPMS status are not implementation evidence.

**Batch 8 completion:** seven additional historical ecosystem documents reviewed. The exact upstream `docs/ecosystem/` directory contains 31 Markdown files; 31/31 have now received semantic review across batches 5–8 (including the four earlier documents in batch 5). The broader mirror contains additional AI/upstream documents, and canonical Studio documentation still requires source-to-code reconciliation; this batch does not claim the full 136-file inventory is semantically complete.

## Semantic reconciliation batch 9 — upstream ODEI Studio product and editor research (10 documents; mirror complete)

**Scope reviewed:** the mirrored ODEI Studio documentation index plus `STUDIO_API_KEY_GATE.md`, `STUDIO_CURSOR_DESIGN_PARITY.md`, `STUDIO_CURSOR_FULL_PARITY_INVESTIGATION.md`, `STUDIO_DESKTOP_CODE_OSS_ROADMAP.md`, `STUDIO_EDITOR_CURSOR_WORKSPACE_PARITY.md`, `STUDIO_EDITOR_HOLISTIC_INVESTIGATION.md`, `STUDIO_EDITOR_WINDOW_OPEN_CLONE_SSH_INVESTIGATION.md`, `STUDIO_EDITOR_WORKSPACE_VIEW.md`, and `STUDIO_UPLOADED_IMAGES_INVESTIGATION.md`.

### Classification and findings

1. The index and all nine Studio-specific documents are historical source snapshots from `infoedutechos/ODEI-Multi-Ecosystem` at `b9878e8dcc34942ec10fa5fddea34028a5456b42`, not the current `helloinnovators1/odeistudio` implementation. Their 2026-07-30/31/08-30 claims must be checked against current repository code and tests before being reused.
2. The API-key gate describes an interim single shared `ODEI_STUDIO_API_KEY` on a separate Express API at port 4000, not ODID JWT, tenant RBAC or the current FastAPI/MongoDB API. Redacted historical key examples are not usable credentials. Do not restore a shared-key auth scheme or treat health openness as authorization evidence.
3. The Cursor design/parity and full parity investigations are useful as historical capability-gap inventories, but they explicitly distinguish browser chrome from a Code-OSS desktop IDE and acknowledge missing native PTY, Git/LSP, signed desktop distribution, ODID and cloud sync. Their old route/port/file claims are not current Studio facts. Preserve truthful capability labels; do not market full Cursor parity based on chrome or extension handoff.
4. The desktop Code-OSS roadmap is a scaffold-only proposal. It requires opt-in upstream source acquisition, a dedicated large runner, reproducible build/packaging, Open VSX or curated extensions, signed installers/updater and security maintenance. It explicitly says no binary is claimed and prohibits reusing Microsoft Marketplace-only assets contrary to license terms. This is not proof that a desktop companion is installed or shipped; the current hosted web experience must work without one.
5. The editor parity and workspace-view docs describe historical browser File System Access / webkitdirectory modes and a local path companion. The capabilities differ by browser and permission mode; PWA installation does not grant OS filesystem access. The documents themselves mark shell/PTy and browser Git/SSH/LSP as absent or handoffs. The current #641 hosted-companion fallback and responsive browser tests are the applicable evidence for this repo, not these old localhost probes.
6. The holistic editor investigation records an old local stack probe (Next app :3002, Express API :4000, path bridge :4010, AI gateway :5203) and explicitly limits the browser workbench to honest local editing. These service health results are historical and cannot establish current hosted API health, local companion installation or availability.
7. The Open/Clone/SSH investigation distinguishes browser folder viewing from native desktop clone and SSH handoff. This is an important product-scope distinction, but its old extension version, paths and route behavior require current-code validation. Never instruct a user who lacks the desktop companion to install/use it as a prerequisite for hosted Studio.
8. The uploaded-images investigation is an especially stale capability snapshot: it says there was no upload UI or image path in the historical :3002 app, while later parity notes describe local validated image uploads. Neither historical statement establishes current multimodal safety. Current image upload acceptance must be grounded in present API code for validation, quarantine, safe decode, malware scanning, private storage, retention and actual model dispatch. Do not claim vision understanding merely because upload metadata is accepted.
9. The mirrored index links to many documents and non-Markdown specifications outside the 47-file mirror. Those links are archival references, not proof that all linked source files are present in this Studio repository. Missing historical assets should be tracked as provenance gaps, not replaced by empty placeholders or assumed implementation.
10. Across this set, the durable architectural lessons are: browser/desktop capability honesty, least-privilege API auth, optional local companion, explicit file-access permissions, signed/reproducible desktop packaging and a staged multimodal trust pipeline. These are audit criteria only; current source and exact-head tests remain implementation authority.

### Source-to-code disposition

All ten documents are classified **historical/reference-only**. No legacy Express endpoint, shared API key, localhost port, desktop binary, browser shell capability, upload/vision capability or Cursor parity claim is imported into current Studio status. The current repository's FastAPI/MongoDB service, NEXUS authorization gates, hosted-web optional-companion behavior and present multimodal security implementation must be independently assessed.

**Batch 9 completion:** all 47 Markdown files under `docs/upstream/mirror/` have now been semantically reviewed in staged batches. This closes semantic classification of that mirror only. It does **not** complete the wider 136-file Markdown-family inventory, current canonical documentation-to-code reconciliation, non-Markdown specifications, or implementation acceptance. Continue those separately; do not report the whole ecosystem documentation audit complete.

## Canonical documentation reconciliation batch 1 — architecture, API, identity, NEXUS and quality (10 documents)

**Scope reviewed:** `ARCHITECTURE.md`, `API_AND_EVENTS.md`, `DATA_MODEL.md`, `MODULE_CATALOG.md`, `NEXUS.md`, `NEXUS_CHAT_API.md`, `REPOSITORY_INTELLIGENCE.md`, `SECURITY.md`, `TESTING.md`, and `ROADMAP.md`.

### Reconciliation findings

1. **Architecture and provider compatibility conflict:** `ARCHITECTURE.md` and `HOSTING_INTEGRATIONS.md` previously said Vercel was excluded from MAC hosting scope, conflicting with the product requirement and `PROVIDER_DEPLOYMENT_MATRIX.md` that ODEI Studio remain compatible with Vercel, Namecheap and Bluehost. Corrected `ARCHITECTURE.md`, `HOSTING_INTEGRATIONS.md` and `DEPLOYMENT.md` on this branch: Vercel is a separate supported frontend/deployment adapter, not excluded; Namecheap/Bluehost have distinct registrar/DNS/hosting capabilities; each operation remains gated by official API and plan support. No provider has been provisioned or changed.
2. **Architecture done-criteria:** architecture correctly says modules are not operational until backend behavior, provider authorization, tenant isolation, tests, observability and failure handling exist. Preserve this rule; a UI card, roadmap status or PR check is not operational proof.
3. **API/event contracts:** `API_AND_EVENTS.md` documents verified issuer/subject membership, audit writes, transaction requirements and local companion loopback pairing. It also explicitly records audit coverage gaps and no production ODID tenant binding for companion. The companion route inventory describes read-only pairing/file access and must be read alongside the separately governed signed patch-apply contract; do not interpret pairing as write authorization.
4. **Canonical data model:** `DATA_MODEL.md` requires issuer+subject identity binding, organization-scoped membership, immutable tenant IDs and tenant-qualified indexes. It labels project creation/membership administration and audit read/export/immutability as unfinished. Keep these as explicit gaps rather than assuming schema sketches are implemented.
5. **NEXUS lifecycle:** `NEXUS.md` explicitly separates chat/inspection, durable plans, approvals, proposals, local apply and approved-profile execution. The current governance note confirms #585 is transport-only and the durable approval-to-dispatch/recovery gate remains. No write-capable model tool can be enabled based on approval transport or a passing CI run alone.
6. **Repository intelligence:** `REPOSITORY_INTELLIGENCE.md` records snapshot-scoped indexes, immutable revisions, stale-index fail-closed behavior, source hashes and bounded search. Python AST coverage is stronger than JS/TS lexical/heuristic reference analysis; semantic ranking is bounded stored embeddings, not an Atlas Vector Search service. It also requires cloud embedding/model consent. The documentation does not establish all language support or measured retrieval quality.
7. **Security and audit:** `SECURITY.md` identifies gaps in route-by-route authorization/audit coverage, companion identity binding, audit DB update/delete restrictions, ODID production configuration and hostile-code isolation. Its historical PR/run references are not current production evidence. Verify the exact branch/source and current workflow before repeating any status claim.
8. **Testing strategy:** `TESTING.md` distinguishes unit, integration, security, E2E and operational acceptance. Existing Playwright smoke tests do not replace authenticated user journeys, axe/screen-reader review, cross-browser acceptance or visual baselines. CI's disposable MongoDB replica-set transaction test does not prove production Atlas topology or restore readiness.
9. **Module catalog and roadmap freshness:** `MODULE_CATALOG.md` explicitly dates its 30-module counts to 2026-11-30 and labels 136-document retrieval separately from semantic review. `ROADMAP.md` contains dated PR inventory/head references that are stale relative to the current PRs #641–#643 and must not be treated as a live queue. The catalog's module count/status must be reconciled against current merged source and exact-head evidence, not bulk-promoted from draft PRs.
10. **Scope integrity:** the seven logical planes and 30-module inventory describe Studio's AI-DOS architecture. Separate financial/token/chain product references in upstream mirror docs do not turn Studio into a trading platform. Preserve the product identity as ODEI Studio/NEXUS.

### Changes made in this batch

- Updated `docs/ARCHITECTURE.md` to include Vercel compatibility as a separate explicit adapter boundary.
- Updated `docs/HOSTING_INTEGRATIONS.md` to include Vercel, Namecheap and Bluehost as supported compatibility targets with capability-based constraints.
- Updated `docs/DEPLOYMENT.md` to clarify that a separate Vercel adapter boundary does not mean Vercel is excluded.
- No secrets, provider credentials, DNS records, production services or deployments were changed.

**Batch 1 completion:** 10 canonical Studio documents semantically reviewed and cross-checked. The remaining canonical Markdown and non-Markdown documentation inventory still requires staged source-to-code reconciliation.

## Canonical documentation reconciliation batch 2 — execution, patch application and project lifecycle (10 documents)

**Scope reviewed:** `EXECUTION_ENGINE.md`, `EXECUTION_WORKER.md`, `EXECUTION_RUNS.md`, `NEXUS_TASKS.md`, `LOCAL_PATCH_APPLICATION.md`, `PATCH_APPROVAL_CAPABILITIES.md`, `PATCH_PROPOSALS.md`, `WORKSPACE_SNAPSHOTS.md`, `PROJECT_LIFECYCLE_WRITER_AUDIT_2026-12-02.md`, and `DESKTOP_INGESTION.md`.

### Reconciliation findings

1. **Execution is implemented as a bounded vertical slice, not production-hosted:** the execution docs describe authenticated snapshot/run APIs, a separate worker, digest-pinned server-owned profiles, shell-free argv, leases, cancellation and bounded artifacts. They consistently state that the dedicated hardened worker host, OCI runtime, image digests, production MongoDB/GridFS backup/reconciliation, egress policy, monitoring and staging crash/recovery acceptance are not provisioned/accepted. A completed run moves to `validating`, not `completed` task acceptance.
2. **Task approval is not execution:** `NEXUS_TASKS.md` correctly says plan approval, patch approval and execution consent are separate decisions. No model-supplied command, arbitrary shell string or plan approval alone may dispatch a worker.
3. **Patch documentation contradiction corrected:** `LOCAL_PATCH_APPLICATION.md` and `PATCH_PROPOSALS.md` contained stale one-file-only / no-journal claims alongside newer multi-file capability documentation. They now distinguish the original PR #24 single-file flow from the later PR #111/#116 companion backend, which supports bounded signed batches of 1–20 operations with durable SQLite journaling, before-images, reverse-order hash-guarded compensation, startup recovery and conflict receipts. The NEXUS UI still exposes only a one-file Apply flow; backend support does not authorize unrestricted model writes.
4. **Patch apply is recoverable, not globally atomic:** each file replacement is atomic, but the multi-file batch is not a single filesystem-wide atomic primitive. Recovery must not overwrite external edits. Full mandatory journal/lease enforcement across every write path, fault injection at every boundary, target Windows 10 build 18362/filesystem acceptance, real ODID staging and managed signer configuration remain gates.
5. **Workspace snapshot docs have dated initial-design sections:** later sections correctly document authenticated API upload and GridFS persistence. Initial text saying there is no authenticated route/object store is historical and must not override the later integration section. Content scanning is heuristic and cannot certify a secret-free workspace.
6. **Critical project deletion writer defect reconfirmed:** `PROJECT_LIFECYCLE_WRITER_AUDIT_2026-12-02.md` identifies artifact creation as incorrectly permitting `allow_deleting=True`. A fresh source read of `apps/api/odei_api/services/execution_artifacts.py` confirms `MongoExecutionArtifactStore.put()` still passes `allow_deleting=True` at its metadata transaction fence. The current artifact tests cover cleanup fencing and GridFS failure recovery but do not prove new artifact creation is rejected for a deleting project. This permits a new artifact write after the project tombstone and violates the deletion admission barrier.
7. **Safety action for the artifact defect:** the finding was posted to issue #170 as comment `8245107380`. The expected fix is active-only lifecycle fencing for new artifact creation, while retaining deleting-state allowance only for resumable cleanup, with positive active-project and negative deleting-project regression tests plus GridFS orphan cleanup assertions. The source change was deliberately not committed because this connected repository workflow has no writable local checkout/build/test runner and the project's own audit requires source+tests to be built/tested together before commit. Project deletion remains disabled; this defect is **not fixed**.
8. **Desktop ingestion is a prototype, not a shipped user desktop companion:** it requires an installed local process, exact HTTPS origin, user gesture, Chrome loopback-network permission and explicit folder selection. It does not give the ChatGPT browser extension filesystem access. Hosted Studio must remain useful without the companion; current #641 work addresses the optional-hosted-companion UX, while local device signing/Windows acceptance remains open.
9. **Source-to-code drift policy:** old one-file notes, initial snapshot designs and dated execution snapshots are now labeled as historical where found. Keep current capability references centralized in `PATCH_APPROVAL_CAPABILITIES.md`, `EXECUTION_ENGINE.md` and the current exact-head evidence rather than copying old statuses forward.
10. **No production actions:** no project deletion was enabled, no production database or filesystem was mutated, no credentials were changed, and no worker/companion was installed or deployed.

### Documentation changes made

- Updated `LOCAL_PATCH_APPLICATION.md` to describe the current signed multi-file backend and its actual UI/device/production boundaries.
- Updated `PATCH_PROPOSALS.md` to replace stale one-file-only delivery statements with the current proposal → owner approval → signed capability → companion apply contract, while retaining historical notes explicitly labeled.
- Added the confirmed artifact writer defect to issue #170 and retained the source correction as an uncommitted implementation blocker pending a build/test-capable checkout.

**Batch 2 completion:** 10 additional canonical Studio documents reviewed. Cumulative canonical review is now 20 of 84 root `docs/*.md` files; remaining canonical docs and other documentation locations/non-Markdown assets still require review.
## Canonical documentation reconciliation batch 3 — ODID, MAC/MAD and provider operations (10 documents)

**Scope reviewed:** `IDENTITY_INTEGRATION.md`, `ODID_BROWSER_AUTH.md`, `MAC_REQUIREMENTS.md`, `MAC_ENVIRONMENTS.md`, `MAC_DEMO_DATA.md`, `MAD.md`, `PROVIDER_CAPABILITY_RESEARCH.md`, `PROVIDER_DEPLOYMENT_MATRIX.md`, `PRODUCTION_READINESS.md`, and `HOSTING_INTEGRATIONS.md`.

### Reconciliation findings

1. **ODID is not production-connected:** the API verifier and browser PKCE client are implemented foundations, and the NEXUS panel has sign-in/callback wiring. The real issuer, public client IDs, redirect URIs, resource/audience, scopes, token profile, JWKS, CORS and staging identity provider are not configured/verified. Protected APIs must remain fail-closed; browser-local role/demo state is not authorization.
2. **MAC environment lifecycle is a backend foundation, not provider deployment:** draft/revision/approval/promotion records, deployment-attempt ledger, leases and worker orchestration are documented. Concrete provider adapters, secret-manager resolution, provider-specific health probes/rollback and a hardened deployed worker remain unconfigured. Promotion changes a database pointer; it does not prove a cloud deployment ran.
3. **MAC provider compatibility contradiction corrected:** `MAC_REQUIREMENTS.md` and `PROVIDER_CAPABILITY_RESEARCH.md` previously described Vercel as outside the hosting scope without making its compatibility requirement explicit. They now state that Vercel is a supported, separate frontend/deployment adapter, while Namecheap and Bluehost are distinct registrar/DNS/hosting adapters. `ARCHITECTURE.md`, `HOSTING_INTEGRATIONS.md` and `DEPLOYMENT.md` were already reconciled in batch 1. The Vercel adapter must not be folded into the generic non-Vercel adapter, and each operation must be verified against current account permissions/plan. No provider was connected or changed.
4. **Provider research is capability-limited:** Namecheap's documented API should be treated primarily as registrar/DNS operations; Bluehost access varies by product/account and may rely on cPanel/WHM or other access rather than a universal hosting API. cPanel/WHM is a separate adapter. Do not infer that registrar access deploys the web app, FastAPI, MongoDB or workers.
5. **Provider matrix and readiness are historical snapshots:** the 2026-11-23 matrix and 2026-11-29 production assessment include old deployment URLs, API configuration and project state. They are not current DNS, deployment, API or ODID evidence. `PRODUCTION_READINESS.md` correctly retains full-product NO-GO and requires exact-release staging, identity, database, worker, secrets, observability, backup/restore and rollback acceptance.
6. **MAD is partially implemented:** worker metrics and incident APIs/UI slices exist, but telemetry sources, calibrated thresholds, external alert delivery, operator provisioning, production on-call, and comprehensive incident workflows remain incomplete. Do not render static/demo counters as live production metrics.
7. **MAC demo fixtures are not product-wide demo mode:** the synthetic fixture API/console is implemented and audited, but downstream product modules must filter/label synthetic records before broad exposure. This does not mean demo data is seeded or enabled in production.
8. **ODID and MAC roles must remain separate:** verified issuer+subject identity and server-owned operator assignments are required. Organization membership roles do not implicitly grant platform operator permissions, and token claims/browser labels do not establish MAC access.
9. **Production readiness is not equivalent to frontend availability or passing CI:** a static Vercel site cannot provide the API, identity, database, worker fleet, secret manager, object storage, monitoring or rollback. The quota-blocked preview and old production URL references must not be represented as current successful deployment.
10. **Documentation freshness:** `IDENTITY_INTEGRATION.md`, `ODID_BROWSER_AUTH.md`, `MAC_ENVIRONMENTS.md`, `MAD.md` and provider documents include explicit status/limitations; keep those status distinctions synchronized with exact source/CI and external evidence. A connected provider should be marked connected only after authenticated health verification.

### Changes made in this batch

- Updated `MAC_REQUIREMENTS.md` to include Vercel as a supported separate adapter, not an excluded platform.
- Updated `PROVIDER_CAPABILITY_RESEARCH.md` with a distinct Vercel compatibility row and corrected adapter boundary.
- Preserved provider capability limitations and the full-product production NO-GO gate.

**Batch 3 completion:** 10 additional canonical Studio documents reviewed. Cumulative canonical root-document review is now 30 of 84 `docs/*.md` files. The broader 136-file Markdown-family inventory includes other documentation roots and non-root locations; these remain to be reconciled.

### Reassessment of execution-artifact deletion fence — 2026-12-31

The earlier batch called `MongoExecutionArtifactStore.put()` a confirmed post-tombstone new-write bypass and suggested active-only fencing. Further call-path review narrowed that conclusion: the trusted worker calls `put()` after `runs.mark_collecting()` and before `runs.finish()`, and project deletion must allow pre-existing leased runs to drain. An active-only fence could block legitimate artifact persistence for an already-running task.

The confirmed gap is that the artifact store does not independently bind the write to the run's organization/project/task, `collecting` state and live worker lease in the metadata transaction; its current method signature receives no worker ID/lease token. The correct fix must preserve legitimate drain while rejecting stale, expired, cross-tenant and duplicate callers. Issue #170 comments `8245107380` and `8245179071` record the finding and this correction. Do not treat active-only fencing as the complete fix. Project deletion remains disabled pending lease-bound artifact persistence and full writer-inventory acceptance.


### Project-lifecycle writer call-site review — 2026-12-31

A targeted source review of `execution_runs.py`, `parallel_jobs.py`, `workspace_snapshot_store.py`, `repository_index_store.py` and `task_store.py` found additional `allow_deleting=True` fences. These are not all defects: execution-run and parallel-job new-lease claims use the default active-only fence inside their lease transaction; worker heartbeat/checkpoint/collecting/terminal transitions allow deleting to drain pre-existing leases; snapshot deletion/retention and unpublished index cleanup allow deleting for resumable cleanup. Task transitions conditionally allow deleting for selected drain/terminal states. This is a source-level classification, not complete proof: acceptance must verify that no new lease/retry can start after tombstoning and every deleting-state worker write remains bound to the pre-existing tenant/project/task/run and live lease in the same transaction.

The artifact store is the clearest remaining boundary gap: `MongoExecutionArtifactStore.put()` is called after `mark_collecting()` and before `finish()`, so legitimate artifact persistence may be required to drain a pre-existing run. However, `put()` itself does not revalidate the run's tenant/project/task, collecting state or live worker lease, and its signature receives no worker ID/lease token. The required correction is lease-bound artifact persistence—not a blind active-only fence. Issue #170 records this refined finding and the other call-site classifications in comments `8245179071` and `8245187048`. Project deletion remains disabled until the full writer inventory, lease binding, fault-injected restart and cross-process tests pass.

## Canonical documentation reconciliation batch 4 — privacy, offline delivery, deployment, desktop and ecosystem release gates (10 documents)

**Scope reviewed:** `AI_CONTRIBUTION_AND_PRIVACY.md`, `CONTINUATION_STATUS_2026-12-02.md`, `DELIVERY_REGISTER_OFFLINE.md`, `DEPLOYMENT_ARTIFACTS.md`, `DESKTOP_DISTRIBUTION.md`, `ECOSYSTEM.md`, `ECOSYSTEM_INTEGRATION_RELEASE_GATES.md`, `ENGINEERING_STANDARDS.md`, `EXECUTION_API.md`, and `EXECUTION_ARTIFACT_LEASE_BINDING_REMEDIATION_2026-12-02.md`.

### Reconciliation findings and changes

1. **Privacy contribution is specification-only:** the three independent ON defaults are a recorded product decision, not consent evidence or a running collection feature. No verified settings UI, persisted preference resolver, first-use notice, per-project exclusion, organization override, redaction, export enforcement, withdrawal/deletion pipeline or provider-specific privacy integration is established. Do not transmit contributions until the full acceptance/legal-basis gates pass. ODEI contribution consent cannot override inference-provider training/retention terms.
2. **Historical continuation/offline registers are stale:** `CONTINUATION_STATUS_2026-12-02.md` and `DELIVERY_REGISTER_OFFLINE.md` preserve PR #159 and 2026-12-02 branch/workflow snapshots. Their top-level historical warnings remain necessary. Current release status must use exact-head PR #641/#643/#645 evidence, not old #159 commits or CI states.
3. **Lifecycle remediation correction synchronized:** the offline register previously repeated an obsolete active-only artifact fence proposal. It now points to the corrected lease-binding contract: a pre-existing, live-leased run must be able to persist final output while deletion drains, but artifact creation must independently verify the run's tenant/project/task, `collecting` state and live worker lease in the metadata transaction. Blanket active-only fencing is not the fix. Project deletion remains disabled.
4. **Deployment artifacts are not current deployment proof:** the old `zurios.vercel.app/odeistudio` routing and PR #93 HTTP observations are historical. The standalone frontend target is `https://odeistudio.vercel.app/`, but its current live availability and exact deployed commit are not reverified. Vercel quota blocks new preview verification. Static frontend availability does not establish API/ODID/database/worker readiness.
5. **Desktop evidence was internally inconsistent:** `DESKTOP_DISTRIBUTION.md` repeated the same macOS run and combined a predecessor #634 Desktop Release matrix with the separate #641 responsive branch. It now distinguishes exact-head evidence: #641 head `b947b035bfd60c00a8056f10f45673497a41bb43` has API CI 8/8 and Security 5/5 on push/PR, but that is not a Desktop Release result for #641. Separate #634 cross-platform packaging results cannot be attributed to #641. No signed/notarized public release or target-device acceptance is established.
6. **Ecosystem integration gate contradictions corrected:** `ECOSYSTEM_INTEGRATION_RELEASE_GATES.md` still described the legacy Zuri-host `/odeistudio` URL and old live rewrite state as current. It now labels those as historical, names the standalone ODEI host as the target, clarifies that Vercel is a supported separate frontend/deployment adapter and Namecheap/Bluehost are separate capability-gated registrar/DNS/hosting integrations, and records that current frontend live availability is not reverified.
7. **Provider scope in the ecosystem handbook corrected:** `ECOSYSTEM.md` now explicitly includes Vercel as a supported separate adapter instead of saying it is outside the hosting management scope. It remains distinct from generic hosting and does not imply persistent worker/database hosting.
8. **Execution API contract reviewed:** upload consent and code-execution consent are separate; profile IDs resolve to deployment-owned digest-pinned OCI profiles; execution is fail-closed when profiles are unavailable; GridFS uploads and metadata are separate operations requiring compensation/reconciliation. The worker is a repository implementation foundation, not a deployed production service.
9. **Engineering standards are a proposed target layout:** the listed `services/`, `packages/`, `infra/` structure is explicitly a target, not a statement of current repository paths. Do not create placeholder directories to make the diagram appear implemented.
10. **Release remains NO-GO:** no production provider, identity, API, database, secret manager, hardened worker, backup/restore, signing/notarization, rollback or target-device acceptance is established by these documents or the branch CI.

### Documentation changes made

- `ECOSYSTEM.md`: corrected Vercel adapter scope.
- `ECOSYSTEM_INTEGRATION_RELEASE_GATES.md`: superseded stale host/rewrite statements and clarified current release gates.
- `DELIVERY_REGISTER_OFFLINE.md`: replaced obsolete active-only artifact remediation with the current lease-bound worker authorization requirement.
- `DESKTOP_DISTRIBUTION.md`: corrected exact-head attribution of Desktop Release vs web responsiveness checks.

**Inventory correction:** a recursive tree read of the exact audit branch head found **58 root-level `docs/*.md` files**, not 84 as previously stated. This branch's root-document review is therefore **40/58** after this batch. The wider Markdown-family inventory remains a separate 136-file baseline (including nested and mirrored documentation); it must be re-enumerated at final audit completion. Historical upstream mirror review remains 47/47.
## Canonical documentation reconciliation batch 5 — IDE/NEXUS capability and integration contracts (10 documents)

**Scope reviewed:** `IDE_WORKSPACE.md`, `IMPLEMENTATION_STATUS.md`, `INDEX.md`, `NEXUS-AGENT-WORKSPACE-PROGRAMME.md`, `NEXUS_AGENT_WORKSPACE_IMPLEMENTATION.md`, `NEXUS_CHAT_OPERATIONALIZATION.md`, `NEXUS_EXECUTION_PANEL.md`, `NEXUS_LOCAL_CHAT_DEMO.md`, `NEXUS_PROJECT_DISCOVERY.md`, and `NEXUS_TRUSTED_REPOSITORIES.md`.

### Reconciliation findings

1. **IDE workspace boundary is explicit:** Monaco remains read-only; the Explorer uses the paired companion's authorized relative-path listing; no filesystem watcher, LSP, integrated terminal or whole-repository indexing is implied. Hosted Studio must not imply a local companion is installed. PR #641's hosted-companion fallback and responsive changes are a separate frontend slice.
2. **Implementation status is a historical 2026-11-29 snapshot:** its 30 logical module count remains the canonical catalog baseline, but dated PR/mainline claims must be reconciled with current exact-head GitHub evidence. The document now correctly points readers to this 2026-12-31 audit rather than claiming current status.
3. **Documentation index is largely consistent:** it identifies the 136-file Markdown-family retrieval inventory as a retrieval baseline, not complete semantic review. The root-level inventory was separately corrected in batch 4 to 58 files on this audit branch. Keep these two counts distinct.
4. **NEXUS agent programme capability matrix is mostly current:** Ask/Plan/Agent/Debug are server-governed and deny-by-default, with execution capability restricted to Agent and approved profile routes. The UI remains one-file Apply while the companion backend supports signed batches up to 20 files. Corrected a stale paragraph that said durable journal/restart recovery were still absent; those foundations exist, while complete fault injection, mandatory writer-wide journal/lease enforcement, target-device acceptance and multi-file UI remain open.
5. **NEXUS agent workspace implementation separates foundations from target architecture:** current companion batch/journal/recovery foundation and current one-file UI are accurately distinguished. The approved execution vertical slice is not a general model-controlled terminal or production worker deployment. Production ODID, hardened execution isolation and staging remain gates.
6. **NEXUS chat operationalization contained duplicate and stale statements:** the indexing limitation sentence was duplicated, and Gate 4 described only a single-file implementation without acknowledging the separate multi-file backend. Removed the duplicate and clarified the one-file UI / signed multi-file backend distinction, including the remaining recovery and device acceptance gates.
7. **Execution panel is a bounded one-shot flow:** it requires a paired local companion for workspace snapshot capture, separate workspace-upload and code-execution consent, server-owned digest-pinned profiles, authenticated API and separately deployed worker. It does not offer an interactive shell, arbitrary commands, live output stream or automatic repair.
8. **Local chat demo is safely isolated:** it uses in-memory fixtures and does not call API, model provider, companion or external service. Its appearance must not be presented as evidence of authenticated AI functionality.
9. **Project discovery transport is a typed authenticated API client:** organization membership is verified server-side, project count/response bounded, no ambient cookies and no client role authority. Real ODID issuer/client/JWKS/CORS staging remains unverified.
10. **Trusted repository merge-back remains gated:** GitHub App identity, immutable repository binding, worker provenance, exact base/tree and one-use human approval are required. A documented route or GitHub App environment variable is not proof that a production installation exists; production merge-back remains disabled pending branch protection and staging acceptance.

### Documentation changes made

- `NEXUS-AGENT-WORKSPACE-PROGRAMME.md`: reconciled stale journal/restart-recovery statement with current backend foundation and remaining gates.
- `NEXUS_CHAT_OPERATIONALIZATION.md`: removed a duplicated indexing limitation and clarified the current one-file UI / multi-file backend capability boundary.

**Batch 5 completion:** 10 additional canonical root docs reviewed. Exact audit-branch root inventory is 58 Markdown files; cumulative semantic review is now **50/58**. The remaining 8 root documents plus nested docs, non-Markdown specifications and final source-to-code reconciliation remain. Historical mirror review remains 47/47.
## Canonical documentation reconciliation batch 6 — deployment, PR history, research and upstream alignment (7 documents)

**Scope reviewed:** `DEPLOYMENT.md`, `ONGOING_AUDIT_2026-11-28.md`, `PR_RECONCILIATION_2026-12-03.md`, `RESEARCH_DECISIONS.md`, `RETRIEVAL_BENCHMARK.md`, `UPSTREAM_ECOSYSTEM_ALIGNMENT.md`, and `VERIFIED_DELIVERY_SNAPSHOT_2026-11-22.md`.

### Reconciliation findings

1. **Deployment strategy is aligned:** it explicitly separates Vercel as a frontend/deployment adapter from Namecheap/Bluehost registrar/DNS/hosting capabilities, requires provider API/account capability checks and retains the production NO-GO gates.
2. **Ongoing audit is historical:** its 2026-11-29 module/PR/source review is explicitly incomplete and does not prove current source or external acceptance. Its latest 2026-12-31 inventory note correctly says the documentation inventory pass is not a source-code/worker/persistence/provider audit.
3. **PR reconciliation is a historical snapshot with a newer queue count:** the top-level 356-open-PR enumeration is explicitly more current than the December 3 table. The table remains archival and must not be used to infer current PR state; exact current heads and dependency bases must be re-fetched.
4. **Research decisions are dated:** the 2026-11-20 research snapshot includes primary-source references and implementation decisions, but provider API, model API, SDK versions, availability and pricing must be rechecked before use. The architecture decision remains to preserve ODEI's own MongoDB-backed task/approval/worker model rather than blindly adding competing orchestrators.
5. **Retrieval benchmark does not report production quality:** it calculates Recall@k, Precision@k, MRR and nDCG from owner-labelled corpus queries. The evaluator does not produce relevance labels or invoke an embedding model. Synthetic unit fixtures are not representative quality evidence; issue #86 still requires owner-approved labels and reproducible real retrieval runs.
6. **Upstream alignment is reference-only:** the source tree is pinned to historical commit `b9878e8...`; Node/TypeScript services, path bridge, orchestrator and separate ODEI AI gateway are migration references, not target repository implementation. Do not import a competing API/task/auth runtime or unrelated ecosystem products into Studio core.
7. **Curated upstream index gap corrected:** direct inventory of `docs/upstream/` found 23 provenance-labelled curated source snapshots. The prior `MIRROR_INDEX.md` listed only 21, omitting `ECOSYSTEM_HOSTING_SOURCE.md` and `ECOSYSTEM_HONESTY_SOURCE.md` even though `upstream/INDEX.md` linked them. Added both missing entries and corrected the source total from 68 to 70 (47 mirrored + 23 curated). An earlier audit attempt to change the count to 25 was also incorrect; the verified count is 23.
8. **Verified delivery snapshot is archival:** the 2026-11-22 PR/branch/CI states and 30-module counts are retained for provenance only. It correctly separates repository code, CI, device acceptance and production deployment; do not reuse its exact-head claims.
9. **Index freshness corrected:** `INDEX.md` now labels `IMPLEMENTATION_STATUS.md` as a historical 2026-11-29 snapshot rather than current status.

### Documentation changes made

- `UPSTREAM_ECOSYSTEM_ALIGNMENT.md`: corrected curated source count from 21 to 25.
- `INDEX.md`: labeled the implementation status page as a historical snapshot.

**Batch 6 completion:** 7 remaining substantive root-level canonical documents reviewed. The exact audit-branch tree has 58 root-level Markdown files including this audit report, i.e. **57 substantive canonical documents**; all **57/57** have now received semantic review across batches 1–6. The 47/47 historical upstream mirror Markdown files were also reviewed. This closes root-document semantic review only; the full nested Markdown-family inventory, non-Markdown documentation/specifications and source-to-code reconciliation still require completion.
## Nested documentation and application README reconciliation — 2026-12-31

**Scope reviewed:** repository `README.md`; `apps/desktop/README.md`; `apps/web/README.md`; both execution-worker runbooks; upstream archive-gap register and indexes; and all 23 provenance-labelled curated upstream snapshots under `docs/upstream/`.

### Findings and fixes

1. **Repository README provider scope corrected:** it previously said MAC manages hosting providers other than Vercel. It now states Vercel is supported as a separate frontend/deployment adapter, while Namecheap and Bluehost are separate account-capability-gated registrar/DNS/hosting adapters.
2. **Repository and desktop READMEs had stale CI attribution:** both mixed older PR #641 hashes and a predecessor PR #634 cross-platform package matrix. They now distinguish PR #641's exact-head web/API/security evidence from the separate #634 Desktop Release evidence. No #641 Desktop Release pass or public signed installer is claimed.
3. **Web README capability contradiction corrected:** the capability table said multi-file apply and durable rollback were not implemented. It now accurately describes the signed 1–20 operation companion backend, durable before-image journal, per-file atomic replacement, reverse-order compensation and startup recovery, while preserving the narrower one-file NEXUS UI and non-global-atomicity limitation.
4. **Historical local API-key sample redacted:** `ODEI_AI_GATEWAY_STUDIO_MODELROUTER_SOURCE.md` contained a hardcoded local demo API key in curl examples. Replaced it with `[REDACTED_HISTORICAL_LOCAL_DEMO_KEY]`. This snapshot is historical and the local value must not be reused. The source docs describe ODEI AI as a separate product/gateway consumed by Studio; they are not proof of current production gateway integration.
5. **Upstream curated index omission corrected:** 23 provenance-labelled curated source snapshots exist under `docs/upstream/`, but `MIRROR_INDEX.md` previously listed only 21 and omitted `ECOSYSTEM_HOSTING_SOURCE.md` and `ECOSYSTEM_HONESTY_SOURCE.md` despite their presence and links in `upstream/INDEX.md`. Added both entries and corrected the source count to 70 total (47 mirrored + 23 curated).
6. **Historical source boundaries:** the curated snapshots describe a separate ODEI Multi-Ecosystem source tree at `b9878e8...`, including local simulations, other products, legacy Next/Express stacks, browser-local role simulations, local ports and planned capabilities. They remain reference-only; no local ports, roles, model gateway, MAC surfaces or product integrations are inferred to exist in this FastAPI/React target.
7. **Upstream source integrity:** the source index, mirror index and archive-gap register were reconciled. The 152 unresolved relative-link occurrences across 41 archived documents point to source files not present in this mirror or machine-local historical paths; they are archival provenance gaps, not missing current Studio docs. Do not create empty placeholders.
8. **Operational runbooks:** MAD execution-worker and NEXUS parallel-job runbooks define safe triage and recovery behavior. They are instructions for a future/approved operator and do not establish that a production worker fleet, alert integration or service manager is deployed.
9. **Privacy and identity:** historical upstream role documents explicitly describe browser-local role simulation, not trusted ODID authorization. Do not port localStorage role authority or legacy path-bridge trust assumptions into the current product. The canonical target identity contract and production gates remain authoritative.

### Updated nested files

- `README.md`, `apps/desktop/README.md`, `apps/web/README.md`.
- `docs/upstream/MIRROR_INDEX.md`, `docs/upstream/INDEX.md`, `docs/UPSTREAM_ECOSYSTEM_ALIGNMENT.md`.
- `docs/upstream/ODEI_AI_GATEWAY_STUDIO_MODELROUTER_SOURCE.md` (historical demo-key redaction).

**Nested documentation coverage:** all 30 nested Markdown files, all 57 substantive root-level `docs/*.md` files, all 47 mirrored upstream Markdown files and the repository root README have now been semantically reviewed. The 136-file Markdown-family retrieval inventory includes the audit report itself; the report is the audit record, not counted as a separate source document. All 23 curated upstream snapshots are reviewed and indexed. This closes Markdown-family document review for the exact audit-branch tree; source-to-code verification, non-Markdown specifications/assets, external systems and complete runtime acceptance remain separate work.

### Desktop packaging attribution correction

The historical warnings in `CONTINUATION_STATUS_2026-12-02.md` and `DELIVERY_REGISTER_OFFLINE.md` incorrectly attributed a complete Windows/Linux/macOS Desktop Release pass to PR #641. Corrected both: the recorded cross-platform Desktop Release run `52879741022` belongs to predecessor PR #634. PR #641's exact responsive-web head `b947b035bfd60c00a8056f10f45673497a41bb43` passed API CI, Security Scanning and web tests/E2E, but is not a Desktop Release result for that commit. This correction is reflected in `DESKTOP_DISTRIBUTION.md`, root `README.md` and `apps/desktop/README.md` as well.


## Source-to-code follow-up — parallel engineering candidates (2026-12-31 UTC)

### Project deletion / execution artifact lease boundary — PR #200

The current-main lifecycle candidate PR #200 now passes the artifact-store worker identity and lease token from `execution_worker.py` into `MongoExecutionArtifactStore.put()`. Within the same MongoDB transaction as metadata insertion, the store retains a deleting-aware project fence and verifies the exact run/org/project/task/worker/token tuple, `collecting` state and non-expired lease. Test follow-ups cover active-project valid lease, deleting-project valid drain, deleting-project stale/replaced lease rejection and GridFS compensation/unknown commit acknowledgement. The test fixture now models actual lifecycle status matching. A separate exact-head desktop dependency audit failure was traced to the explicit `tar@8.0.5` override; updated to `8.2.3`.

Current PR #200 head: `2c215a13662ddb65bf475c8cd1a65f19685859f1`. At last poll, API Container Build passed; API CI had passed Linux 3.10/3.12, Windows 3.12, MongoDB integration, web and desktop-security jobs, with Windows 3.10 still running. Security Scanning dependency audits and secret scan passed, CodeQL remained running. Desktop Release Linux/macOS passed, Windows remained running. No full exact-head green result is claimed yet. PR #200 remains draft, has no independent review submissions, and does not enable project deletion. MongoDB race/fault-injection, complete deletion coordinator/reconciliation and device/restart acceptance remain open.

### Repository intelligence reference precision — PR #646

A fresh source review found generic non-Python identifier extraction also generated code-reference edges from Markdown and JSON/config files. PR #646 narrows this fallback to supported JavaScript/TypeScript-family suffixes; Python continues using AST-loaded names; other file types remain in bounded retrieval chunks but do not create code-reference edges. Regression coverage checks TypeScript symbol detection, absence of README/package.json false edges, and retention of those documents as retrieval chunks.

PR #646 head: `c2b7f7f985f5e8ae8ca316920ea9b27d190086fb`, stacked on PR #641's dependency-remediation branch. Fresh API CI and Security Scanning runs are pending/in progress; no pass is claimed. This is a precision slice, not full language-aware parsing, symbol resolution, incremental indexing, deletion propagation or representative retrieval-quality validation.


### Exact-head CI closure update — 2026-12-31 UTC

- **PR #646** exact head `c2b7f7f985f5e8ae8ca316920ea9b27d190086fb`: PR API CI run `52910453434` passed all 8 jobs; PR Security Scanning run `52910457643` passed all 5 jobs including all dependency audits, secret scanning and CodeQL; API Container Build `52910457658` passed. The narrow source-language reference precision change is CI-validated on the PR #641 dependency-remediation base. Full indexing roadmap remains open.
- **PR #200** exact head `2c215a13662ddb65bf475c8cd1a65f19685859f1`: API CI run `52910280355` passed all 8 jobs and API Container Build `52910280365` passed. Security dependency audits and secret scanning passed, but CodeQL was still running. Desktop Release Linux/macOS passed; Windows packaging remained in progress. This does not close the full project deletion lifecycle or authorize activation.
- **PR #642 audit branch** new report commit `32e2615bdbf3a8a5e32133c65a89b2eb4c65c9a6` has new API CI push/PR and Security PR runs queued at first poll; no exact-head pass is claimed for that commit yet.


### Final candidate verification update — 2026-12-31 UTC

- **PR #200** exact head `2c215a13662ddb65bf475c8cd1a65f19685859f1`: API CI `52910280355` 8/8 passed; API Container Build `52910280365` passed; Security Scanning PR `52910280450` 5/5 passed; Security Scanning push `52910274430` 5/5 passed; Desktop Release `52910280375` passed Windows/Linux/macOS packaging (PR publication skipped). This validates the lease-bound artifact-store slice and the newly added active/deleting/stale-lease regressions on a draft lifecycle candidate. It does not enable project deletion or satisfy full lifecycle acceptance.
- **PR #646** exact head `c2b7f7f985f5e8ae8ca316920ea9b27d190086fb`: API CI 8/8, Security Scanning 5/5 and API Container Build 1/1 passed on the PR #641 dependency-remediation base. This validates only the narrow source-language reference precision correction.
- **PR #642** audit-branch latest report head before this update `8fd453a471bf0df8f857dd766069082a4c9e3867` has its API CI push/PR and Security Scanning runs queued; exact-head checks remain pending after this documentation update.


### Audit verification and operational-contract refresh — 2026-12-31 UTC

The latest audit branch head before this note, `9aa171f920b24fd934696576368ee9cdf93918a7`, completed:
- API CI PR run `52910817657`: **9/9 jobs passed**, including MongoDB integration, documentation-link validation, Linux/Windows Python 3.10/3.12, web, desktop security and production-smoke script validation.
- Security Scanning PR run `52910817713`: **5/5 jobs passed**, covering Python/web/desktop dependency audits, CodeQL Python/TypeScript and secret scanning.
- The only failing combined commit status is the external `Vercel – odeistudio-api` deployment check, reporting the known Hobby build-rate limit. It is not an API CI or security failure; no new deployment was triggered. The new commit created by this note requires fresh exact-head checks.

The recursive audit-branch Git tree contains **366 tracked files**, of which **136 are Markdown-family files** (135 source documents plus this report). The Markdown semantic review remains complete for all 135 source documents, as detailed above.

A targeted additional review covered documentation-bearing operational contracts and non-Markdown configuration: all five GitHub Actions workflows; Dependabot policy; Gitleaks allowlist; API/web environment examples and auth-test environment; API and desktop package manifests; API `pyproject.toml`; API Dockerfiles and `.dockerignore`; Vercel rewrites/cache headers; Vite base-path selection; TypeScript and Playwright configurations; documentation-link validation script; and production smoke script.

Important boundaries confirmed by that review:
- The API CI workflow includes docs-link checks, a real MongoDB replica-set integration job and cross-platform Python test matrix; its green result is exact-head CI evidence, not staging acceptance.
- The production smoke script intentionally targets the historical Zuri OS host by default and checks the `/odeistudio` subpath. That route is a separate integration target; it must not be confused with the standalone `odeistudio.vercel.app` frontend or treated as proof of the latter's availability.
- The web environment example keeps API/ODID public configuration blank until the trusted issuer and API origin are provisioned; server secrets remain outside browser variables.
- Desktop release CI packages unsigned review artifacts for PRs; PR packaging is not installer signing/notarization or user-device acceptance.

This is not a line-by-line review of all 230 non-Markdown files or all application source/tests. Remaining source-to-code reconciliation, complete non-Markdown artifact review, authenticated staging, accessibility/device acceptance, production ODID/provider provisioning and deployment are still open. Preserve the project-deletion disablement and NEXUS write-capability gate.


### Web sanitizer security stack reconciliation — 2026-12-31 UTC

Issue #175 remains open because the remediation stack is still draft/unmerged, but its previously missing runtime proof has now been recorded:
- PR #328 is the base dependency remediation branch from `main`; its current head carries the npm DOMPurify 3.5.2 dependency and guarded patching of Monaco's vendored sanitizer.
- PR #564 self-hosts the Monaco ESM runtime, emits local editor/worker chunks, and asserts patched sanitizer reachability in the production build graph. Exact head `3a3cc57fca22bebed7f11f21ed56badce87dd4d7` passed API CI 8/8 and Security Scanning 5/5.
- PR #567 adds browser acceptance. Exact head `ab89e37c865d603d230e858a675a31646dfffc69` passed API CI `52580529051` 8/8 and Security Scanning `52580529011` 5/5. Web tests passed Vitest 20 files / 138 tests and Playwright 29/29. Browser tests verify the self-hosted editor renders without external Monaco loader/editor requests and execute Monaco's exact vendored sanitizer entry against hostile HTML, confirming patched DOMPurify 3.5.2 removes event-handler attributes and javascript URLs without executing the payload.
- These results close the targeted runtime/browser evidence gap for that tested stack, but do not close issue #175 or prove mainline remediation: #328, #564 and #567 remain draft/unmerged. Preserve dependency order and require independent review, protected-main integration and fresh mainline dependency/security scans.

### Documentation audit branch CI refresh — 2026-12-31 UTC

The audit update commit `6dfc3c4f6ad2cccce7fe768ca4bf63b98507a9ff` has completed its push-triggered API CI workflow `52911415460`: **9/9 jobs passed**, including docs links, MongoDB integration, Windows/Linux Python 3.10/3.12, web (root/subpath builds and browser E2E), desktop security and production smoke. Its combined commit status still reports the external Vercel API deployment check as failed because of the account's Hobby build-rate limit. This does not invalidate the passing API CI workflow, and no deployment retry was initiated. The new audit commit remains subject to the required PR-event Security Scanning check and branch review.


### Exact-head CI and responsive acceptance refresh — 2026-12-31 UTC

The audit branch head `ad45e9a3d49c3cdd450db89db9a667460c901c02` completed all three tracked workflow runs:
- Push API CI run `52916228436`: **9/9 jobs passed** (Windows/Linux Python 3.10/3.12, MongoDB integration, web, desktop security, documentation links and production-smoke-script validation).
- Pull-request API CI run `52916237955`: **9/9 jobs passed** across the same matrix.
- Pull-request Security Scanning run `52916238176`: **5/5 jobs passed**, including Python, web and desktop dependency audits, CodeQL Python/TypeScript and secret scanning.

These are exact-head workflow results for the audit commit. The combined Vercel API status observed separately is not frontend deployment evidence and does not establish hosted-site reachability or authenticated user acceptance.

PR #641 exact responsive-shell head remains `b947b035bfd60c00a8056f10f45673497a41bb43`. Its browser suite covers a width matrix and short-height viewports including 1024×480 and 1440×480; the added assertions check IDE shell, titlebar and NEXUS panel bounds and short-desktop document overflow. Previously recorded exact-head checks: API CI 8/8, Security Scanning 5/5, Vitest 20 files / 141 tests, Playwright 30/30 and ODID auth smoke 1/1. Issue #64 was updated with this narrow evidence and remains open/release-blocking for authenticated conversation/task/patch-review/companion/MAC/MAD journeys, keyboard and screen-reader acceptance, automated accessibility scans, deterministic visual baselines and real-device verification.

The documentation inventory remains bounded as stated above: Markdown-family semantic review is complete for the audited branch tree, and targeted operational configuration/specification review is recorded. This is not a line-by-line audit of all non-Markdown files or all source/tests, and it does not establish external provider, staging, deployment or production readiness. Continue source-to-code reconciliation and non-Markdown artifact review; retain the NEXUS write-capability and project-deletion safety gates.


### Follow-up validation of audit refresh commit — 2026-12-31 UTC

The documentation follow-up commit `eab208121ab1ffc64f7a943cd6b36d4e7a6c33bb` has now completed its newly triggered workflows:
- Push API CI run `52931487638`: **9/9 jobs passed**.
- Pull-request API CI run `52931494690`: **9/9 jobs passed**.
- Pull-request Security Scanning run `52931494716`: **5/5 jobs passed**.
- The commit's combined Vercel status is **success** for the `odeistudio-api` project only. This is not a frontend deployment or production browser acceptance signal.

This follow-up validates the documentation-only commit and its CI/security checks. It does not broaden the review scope: the complete line-by-line audit of all non-Markdown source/configuration/test files remains work to be done, and runtime, authenticated UI, staging and production acceptance remain separately gated.


### Additional canonical README consistency corrections — 2026-12-31 UTC

A follow-up cross-document pass found and corrected two contradictions in the canonical entry-point guides:
- Root `README.md` roadmap item 5 said hosting integrations excluded Vercel, contradicting the same README's MAC authority section and the provider compatibility decision. It now explicitly includes the dedicated Vercel adapter alongside separate Namecheap and Bluehost capability-specific adapters. This is a compatibility requirement, not a claim that any provider account is provisioned or production-ready.
- `apps/web/README.md` listed durable rollback/recovery and multi-file transactions as wholly unimplemented even though its own capability section correctly described the companion backend's signed bounded batches, durable before-image journal, compensation and startup recovery. The remaining dependency now correctly calls for cross-platform fault-injection/crash-restart/device acceptance and governed UI exposure only after the NEXUS approval-to-dispatch gate.

Both edits were committed on the documentation audit branch. The staged semantic review is complete for the 135 source Markdown documents, but this source-to-code reconciliation remains ongoing; each changed claim must still be validated against the corresponding implementation and acceptance evidence. No provider readiness or runtime capability was promoted from a documentation correction.


### Model training capability reconciliation — 2027-01-01 UTC

A focused cross-document check of `docs/AI_CONTRIBUTION_AND_PRIVACY.md`, `docs/MODULE_CATALOG.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/ECOSYSTEM.md` and the provider capability research found that the repository describes provider-backed inference and retrieval foundations, and a proposed contribution/privacy control plane, but does not establish a complete ODEI-native training or fine-tuning lifecycle. The contribution specification itself says the UI, preference store, ingestion enforcement, training pipeline and provider controls are not yet verified as implemented. The privacy and module-catalog documents now explicitly distinguish inference/embeddings from native training and list the missing dataset governance, training orchestration, checkpoint lineage, evaluation, registry/promotion, serving and unlearning acceptance gates. This is a documentation/status clarification, not a new training implementation or a new module-count claim.

The documentation branch latest head is `c9eb3ee7ea163fd421eb4ab29361f8f4ded2ed76`. Its push API CI run `53130522020` was queued/pending with no jobs visible at the time of this note; no green check is claimed for this head. The known zero-job/pending workflow behavior remains subject to CI investigation.

## Canonical documentation reconciliation batch 2 — contribution privacy, NEXUS operations, approvals and snapshots

**Scope reviewed:** `AI_CONTRIBUTION_AND_PRIVACY.md`, `NEXUS_CHAT_OPERATIONALIZATION.md`, `NEXUS_EXECUTION_PANEL.md`, `NEXUS_PROJECT_DISCOVERY.md`, `NEXUS_TRUSTED_REPOSITORIES.md`, `NEXUS_AGENT_WORKSPACE_IMPLEMENTATION.md`, `PATCH_APPROVAL_CAPABILITIES.md`, `PATCH_PROPOSALS.md`, `LOCAL_PATCH_APPLICATION.md`, and `WORKSPACE_SNAPSHOTS.md`.

### Reconciliation findings

1. **Contribution/privacy remains a specification, not a live consent or training pipeline.** The document explicitly says the settings UI, preference store, ingestion enforcement, training pipeline and provider controls are unverified. The three proposed contribution settings do not authorize collection or provider training. No training lifecycle may be claimed until consent, tenant isolation, withdrawal, retention, audit and end-to-end data lineage are implemented and tested.
2. **The NEXUS operationalization document is a dated status snapshot.** Its 2026-11-23 verification list is useful historical context, but its branch/PR and capability statements must be reconciled against newer exact-head work. Its durable boundaries remain applicable: UI state is not authorization; cloud consent is explicit; task approval is not execution permission; model output is untrusted; interruption is not success.
3. **Execution is a bounded one-shot workflow, not an interactive agent terminal.** The execution-panel contract documents authenticated task approval, separate upload/execution consent, bounded immutable workspace snapshots, GridFS storage, run status, cancellation and artifact retrieval. It explicitly does not establish interactive shell, live output streaming, arbitrary commands, multiple-run history or automatic repair. Worker-host hardening, production ODID and operational acceptance remain open.
4. **Project discovery client is not production identity provisioning.** The reusable project API client validates tenant-bound responses and authenticated requests, but production ODID issuer/client/redirect/scopes/audience/JWKS and staging acceptance remain external prerequisites.
5. **Trusted repository merge-back remains disabled pending production gates.** The contract requires a real least-privilege GitHub App installation, verified webhook/provider state, worker commit/tree provenance, branch protection and a separate one-use human approval bound to the exact repository/base/proposed tree. Documentation does not prove those provider permissions or production enablement exist.
6. **The agent workspace document is an acceptance plan, not proof of full autonomy.** It records implemented foundations while leaving multi-language retrieval, multi-file UI integration, mandatory journaling, isolated parallel worktrees, typed agent orchestration, integrated test-and-repair, CLI/Git automation and production operations as explicit acceptance work.
7. **Patch capability documents require a layered reading.** The companion backend has a bounded signed 1–20 operation batch with durable journal, before-images, compensation and startup recovery; the NEXUS UI remains a narrower one-file Apply flow. Recoverable multi-file application is not a single filesystem-wide atomic primitive and is not general model-controlled write or shell access.
8. **Two stale-status contradictions were corrected in this audit branch.** `WORKSPACE_SNAPSHOTS.md` contained an old statement that authenticated upload/object-store integration was not wired, despite its later section documenting the authenticated GridFS route. The obsolete statement is now labelled historical and replaced with the current API boundary and remaining production storage/retention gates. `PATCH_PROPOSALS.md` contained a final “still outstanding” sentence claiming journals, crash recovery and multi-file application were unimplemented; it is now explicitly labelled a superseded historical snapshot and points to the current safeguards.
9. **Local patch application is recoverable, not fully transactional or production-accepted.** The current contract distinguishes per-file atomic replacement, bounded journal/compensation and restart recovery from a single global atomic primitive. Complete fault injection, mandatory enforcement across every writer, target-device acceptance, production key management and ODID staging remain outstanding.
10. **Snapshot security is defense-in-depth, not a no-secrets guarantee.** Archive path/size/compression/symlink and high-confidence secret-pattern checks reduce risk but cannot prove a workspace is free of credentials. Managed scanning/DLP, retention/cleanup, backup/restore and worker isolation remain separate gates.

### Source-to-code disposition

This batch reconciles the documented capability boundaries and corrects two explicit stale statements. It is not a route-by-route authorization audit, a full source review, or production acceptance. Continue mapping the execution, snapshot, patch, repository-binding and consent contracts to current source, tests, runtime configuration and staging evidence. Keep NEXUS write-capability and repository merge-back gates closed until their independent lifecycle requirements pass.

**Batch 2 completion:** 10 additional canonical documents reviewed, bringing the documented canonical semantic/source-reconciliation batches to at least 30 distinct documents across the recorded batches. The full 136-file Markdown-family inventory remains a retrieval/semantic-review baseline, not proof that every line has been reconciled to source. Non-Markdown artifacts, all-source review, authenticated accessibility/device acceptance, staging performance, external provider provisioning and production readiness remain open.

## Canonical documentation reconciliation batch 3 — API, execution, identity, operations, hosting and retrieval

**Scope reviewed:** `API_AND_EVENTS.md`, `ARCHITECTURE.md`, `DATA_MODEL.md`, `EXECUTION_API.md`, `EXECUTION_ENGINE.md`, `EXECUTION_RUNS.md`, `EXECUTION_WORKER.md`, `IDENTITY_INTEGRATION.md`, `NEXUS_CHAT_API.md`, `NEXUS_TASKS.md`, `runbooks/NEXUS_PARALLEL_JOBS.md`, `runbooks/MAD_EXECUTION_WORKERS.md`, `PRODUCTION_READINESS.md`, `ECOSYSTEM_INTEGRATION_RELEASE_GATES.md`, `HOSTING_INTEGRATIONS.md`, `DEPLOYMENT.md`, `DEPLOYMENT_ARTIFACTS.md`, `PROVIDER_CAPABILITY_RESEARCH.md`, `PROVIDER_DEPLOYMENT_MATRIX.md`, `REPOSITORY_INTELLIGENCE.md`, `RETRIEVAL_BENCHMARK.md`, `MAC_REQUIREMENTS.md`, `MAC_ENVIRONMENTS.md`, and `MAD.md`.

### Reconciliation findings

1. **API authorization and audit are partial, not universal.** Organization membership and project-scoped NEXUS task/chat paths have server-side identity/tenant checks; task mutations and selected reads/denials have transactional audit coverage. Companion pairing/revocation, authentication outcomes, all denial paths, tool executions and audit query/export remain gaps. Audit-store append-only methods do not alone establish database-level immutability.
2. **Durable events require transaction-capable MongoDB.** Task state, ordered lifecycle events and audit writes share MongoDB transactions; standalone MongoDB is not a supported production topology for these flows. Replica-set CI is evidence of a tested integration, not proof of the production Atlas topology, backup, restore or retention.
3. **Execution API and worker are a bounded approved-profile vertical slice.** Upload and execution consent are distinct; an owner-approved task transitions to a queued run transactionally; profile IDs resolve through a deployment-owned digest-pinned registry. The worker revalidates snapshot manifests and uses leases/cancellation/artifact boundaries. Production worker host, hostile-code isolation strength, network egress policy, secrets/content scanning, artifact retention and operational acceptance remain gates.
4. **Parallel jobs are orchestration over existing execution runs.** The parallel worker must not be treated as an alternate arbitrary code-execution API. It references authorized runs, persists leases/checkpoints, resumes by rereading authoritative execution state and forwards cancellation. Both execution and parallel worker processes must be separate from the public API and require real staging worker/heartbeat acceptance.
5. **Identity integration remains production-blocked.** API verifier and browser PKCE foundations exist, but exact ODID issuer/client/redirect/resource/scope/JWKS/CORS settings, production membership provisioning, revocation/MFA, real operator grants and authenticated staging journeys remain external gates. Local companion pairing is not ODID identity.
6. **NEXUS chat is not the full autonomous tool loop.** Authenticated project chat, SSE, durable conversations and a bounded attached-excerpt inspection path exist in documented implementation slices. The basic chat route is tool-free; aborting the browser request does not guarantee provider-side cancellation. No general write/shell capability is implied.
7. **Task approval, patch approval and execution are separate authorities.** A task's approved state does not execute it; a patch proposal approval does not authorize terminal execution. The model-controlled tool loop, verification/repair integration and autonomous agent orchestration remain incomplete.
8. **Companion multi-file support has a layered status.** The backend foundation supports bounded signed batches, before-images, durable journaling, compensation and startup recovery; the NEXUS UI still exposes a one-file Apply flow. This is not a single atomic filesystem transaction. Mandatory journaling/lease enforcement across all writers, persisted-manifest validation, full fault-injection, power-loss/device acceptance and multi-file UI integration remain open.
9. **MAC has a meaningful backend lifecycle foundation, not connected provider deployment.** Environment revisions, approval/promotion, durable deployment-attempt ledger, worker leases and a provider-neutral worker runner are documented. Concrete Vercel/Namecheap/Bluehost and other provider adapters, external secret manager, health probes, provider idempotency/reconciliation, hardened worker deployment, migration/restore and operator acceptance remain unconfigured. Promotion of a configuration pointer is not evidence that a provider deployment happened.
10. **MAD is more than the original heartbeat-only prototype, but not fully production-accepted.** Authenticated aggregate metrics and incident state/read paths have implementation foundations; real ODID scope provisioning, complete production telemetry, threshold tuning, notification delivery, operator staffing and staging/production acceptance remain outstanding. Internal static-token telemetry must remain server-side and private.
11. **Hosting compatibility is an adapter requirement, not proof of connected accounts.** Vercel is a distinct frontend/deployment adapter; Namecheap and Bluehost have distinct registrar/DNS/hosting capabilities. Each operation is account-, API-, product- and plan-dependent. The canonical frontend target is standalone ODEI Studio; old Zuri-host rewrite URLs and deployment SHAs are historical only. No current provider connection or live deployment is inferred.
12. **Repository retrieval has a measurable evaluator but no accepted production benchmark.** The benchmark implementation calculates metrics against an owner-approved corpus and independently reviewed relevance labels. Synthetic fixtures validate calculations only. Do not report fixture scores as repository-quality evidence.
13. **MAC/MAD and architecture documents explicitly reject UI-as-implementation.** A module requires backend behavior, provider authorization, tenant isolation, tests, observability, failure handling and documentation. Placeholder controls or metrics are not operational proof.
14. **One integration-release contradiction was corrected.** `ECOSYSTEM_INTEGRATION_RELEASE_GATES.md` previously described durable multi-file journaling, rollback and crash recovery as wholly outstanding. It now distinguishes the existing bounded companion backend foundation from the still-narrow one-file NEXUS UI and enumerates the remaining acceptance gates.

### Source-to-code disposition

This batch is a semantic and status reconciliation across the listed canonical contracts and runbooks. It does not constitute a full code audit, production-provider test, external identity acceptance, complete route-by-route authorization review or device-level execution test. Continue tracing every API/worker/provider contract to its implementation, test coverage, deployment configuration and staging evidence. Preserve the NO-GO production decision until the independent release gates pass.

**Batch 3 completion:** 24 additional canonical documents reviewed in this batch. Across the three recorded batches, at least 54 distinct canonical documents have been reviewed/reconciled. The repository's Markdown-family inventory is broader (the current docs tree includes 133 `.md` files, in addition to other Markdown-family and mirrored/upstream references); the count is an inventory, not proof that every line of every document has been reconciled. Non-Markdown specs/configs, full code-to-doc traceability, all-route security review, authenticated accessibility/device acceptance, staging performance and production readiness remain open.

## Canonical documentation reconciliation batch 4 — product contract, roadmap, security and quality

**Scope reviewed:** `NEXUS-AGENT-WORKSPACE-PROGRAMME.md`, `NEXUS.md`, `IDE_WORKSPACE.md`, `MODULE_CATALOG.md`, `ROADMAP.md`, `ENGINEERING_STANDARDS.md`, `SECURITY.md`, `TESTING.md`, `UPSTREAM_ECOSYSTEM_ALIGNMENT.md`, `RESEARCH_DECISIONS.md`, `ECOSYSTEM.md`, and `INDEX.md`.

### Reconciliation findings

1. **Product capability claims remain intentionally bounded.** NEXUS is a governed project-scoped engineering control plane with authenticated chat, bounded inspection, durable tasks, reviewed proposals, companion apply and an approved-profile execution vertical slice. It is not yet a fully autonomous, production-accepted coding agent.
2. **Mode separation is a security contract.** Ask, Plan, Agent and Debug capabilities are not interchangeable. The backend policy is deny-by-default; a client-side selector or model statement cannot grant a capability. Every execution, integration and host capability still needs complete server enforcement.
3. **The context picker is not a whole-workspace agent.** Explicit file/folder excerpts are bounded and consent-gated. Terminal, Git, browser and integration context must be shown as unavailable until real authorized sources exist; no synthetic context token should imply access.
4. **Companion multi-file status is accurately layered in NEXUS and programme docs.** Backend batches have durable before-images, per-file atomic replacement, compensation and restart-recovery foundation; this is not a globally atomic filesystem transaction. Multi-file NEXUS UI integration and complete writer enforcement/device recovery remain open.
5. **IDE workspace documentation contained an overbroad execution statement.** It said execution was unavailable without distinguishing the separate approved-profile cloud execution vertical slice. It now states that the IDE UI has no interactive terminal or general model-controlled workspace execution, while the separate owner-approved execution flow exists with independent upload and execution consent.
6. **The IDE remains an initial read-only Monaco workspace, not a complete IDE.** File watching, LSP, terminal, broad Git/browser tools, arbitrary multi-file UI application, desktop installer signing and device acceptance remain partial or unimplemented.
7. **Responsive and accessibility acceptance is incomplete by design.** Existing NEXUS smoke tests cover selected narrow widths and shell behavior; the newer PR #641 test covers visible control names, image-alt attributes and the main landmark, and exposed a hidden file-input label defect. Full authenticated user journeys, cross-browser checks, axe/WCAG, screen-reader/manual keyboard review, visual baselines and physical-device testing remain outstanding.
8. **Security foundations do not equal production identity acceptance.** The API verifier has strict issuer/audience/JWKS/token checks and server-side membership boundaries, but actual ODID claim compatibility, client registration, scope grants, MFA/revocation and staging tenant tests remain external gates.
9. **Upstream source documents are reference material, not current implementation proof.** The upstream alignment doc explicitly preserves the distinction between ODEI Studio and the separate ODEI AI gateway and rejects treating a deterministic/template baseline as a model-backed autonomous agent. Provider and architecture research still needs account/plan-specific validation.
10. **Testing policy spans unit, integration, contract, security, E2E and operational tests.** A green subset cannot substitute for worker restart, queue retry, cancellation, provider outage, backup/restore, staging and real device acceptance.
11. **Roadmap and module catalog are dependency/status registers, not completion certificates.** Their dated snapshots and historical PR counts must be read against current main, current PR heads and exact-head checks. Historical phase checkboxes must not be reinterpreted as present completion.
12. **The documentation index directs readers to the correct newer audit, but historical implementation snapshots remain in the tree.** Continue preserving historical evidence while clearly labelling superseded claims; do not delete records merely to make the current status look cleaner.

### Source-to-code disposition

This batch reconciles the product contract and its security, UI, roadmap and test boundaries. It does not complete the full code review, all-route policy audit, authenticated accessibility acceptance or production deployment acceptance. The full ecosystem scan must continue through the remaining canonical documents, upstream mirrors, non-Markdown specifications/configuration, source/tests and external provider evidence.

**Batch 4 completion:** 12 additional canonical documents reviewed. Across four recorded batches, at least 66 distinct canonical documents have been reviewed/reconciled. The current docs tree includes 133 `.md` files plus other Markdown-family and upstream/mirrored references. This is a staged audit record, not a claim that all 133 files or all non-Markdown artifacts have been exhaustively reconciled.

## Configuration and non-Markdown reconciliation batch 5 — CI, dependency management and deployment contracts

**Scope reviewed:** `.github/dependabot.yml`, `.github/workflows/api-ci.yml`, `.github/workflows/container-build.yml`, `.github/workflows/desktop-release.yml`, `.github/workflows/production-smoke.yml`, `.github/workflows/security.yml`, `.gitleaks.toml`, `apps/api/pyproject.toml`, `apps/web/package.json`, `apps/web/tsconfig.json`, `apps/web/vercel.json`, and `apps/desktop/package.json`, plus the associated web/desktop lockfiles.

### Reconciliation findings and changes

1. **CI permissions are scoped.** The reviewed API, container and smoke workflows use read-only repository contents permissions; security scanning adds the security-events permission needed for CodeQL. Desktop release write permissions are conditional on non-pull-request publishing. No permission broadening was required.
2. **Workflow scheduling configuration does not explain the observed empty-job runs.** The inspected API, container, security and desktop workflows use ref-scoped concurrency groups with `cancel-in-progress: false`; API CI has an explicit OS/Python matrix and dedicated Web, MongoDB, desktop-security, docs-link and smoke jobs. The pending/zero-job symptom therefore remains an Actions control-plane/runner scheduling issue; the connection cannot inspect repository/org runner settings or GitHub service-side telemetry. Do not weaken checks or cancel empty runs to hide the symptom.
3. **Security scanning is intentionally PR-aware for dependency graphs.** Push scans are limited to `main`, while pull requests scan their merge context; this avoids misleading audits of a stacked branch with an incomplete dependency graph. It retains secret scanning, Python and npm dependency audits, and CodeQL. No audit bypass was introduced.
4. **Dependency management had an uncovered desktop package.** Dependabot covered GitHub Actions, API pip and web npm, but not `apps/desktop`. Added a weekly npm update entry for `/apps/desktop`.
5. **The audit branch had a stale dependency baseline.** The docs branch did not contain the dependency-remediation package manifests/lockfiles from its #641 base line. Synchronized `apps/web/package.json`, `apps/web/package-lock.json`, `apps/desktop/package.json` and `apps/desktop/package-lock.json` from the #641 head that had already passed its API CI and security audit. This also adds the missing desktop lockfile to the branch. The new #642 head still requires its own fresh API/security runs; inherited CI is not assumed.
6. **Runtime versions are explicit.** The API supports Python 3.10+, the Web package pins Node 22 and npm 10 ranges, and CI uses Node 22. The desktop package contains native `node-pty`/Electron build steps; installation scripts remain disabled in dependency-audit jobs and are separately covered by desktop packaging/security tests.
7. **Vercel routing fails closed for API paths.** The reviewed Vite config uses a static `dist` build and excludes `/api` from the SPA fallback. This prevents a missing API route from silently returning the frontend shell; it does not provision an API origin or prove a live deployment.
8. **No workflow/config change authorizes production operations.** The deployment smoke workflow is bounded; Vercel config only controls frontend build/routing/headers. Provider credentials, ODID, API origin, worker fleet, database and production rollout remain separate gates.

### Source-to-code disposition

This batch reviews 12 non-Markdown manifests/workflows/configuration files and associated lockfiles. It does not review every workflow step's third-party action supply chain, every transitive dependency's runtime reachability, every secret setting in GitHub/Vercel, or external runner/billing controls. Exact-head CI and security checks must pass after the dependency synchronization before this branch's configuration is considered validated.

**Batch 5 completion:** 12 non-Markdown CI, dependency and deployment configuration files reviewed. The audit now covers at least 66 canonical documents plus this 12-file configuration slice. The remaining repository includes 143 Python files, 47 TypeScript files, 6 workflow YAML files and other source/config assets; complete source-level and non-Markdown traceability remains ongoing.

## Product catalogue, roadmap and upstream AI/model evidence batch 6

**Scope reviewed:** `MODULE_CATALOG.md`, `ROADMAP.md`, `NEXUS.md`, `IDE_WORKSPACE.md`, `NEXUS-AGENT-WORKSPACE-PROGRAMME.md`, `UPSTREAM_ECOSYSTEM_ALIGNMENT.md`, `RESEARCH_DECISIONS.md`, `ECOSYSTEM.md`, `INDEX.md`, `AI_CONTRIBUTION_AND_PRIVACY.md`, `docs/upstream/mirror/docs/ecosystem/ODEI_FOUNDATION_MODEL_BUILD_PACK.md`, `docs/upstream/ODEI_AI_GATEWAY_STUDIO_MODELROUTER_SOURCE.md`, `docs/upstream/ODEI_AI_OPERATING_SYSTEM_SOURCE.md`, and `docs/upstream/ODEI_STUDIO_TECHNICAL_SPEC_SOURCE.md`.

### Reconciliation findings

1. **The canonical 30-module catalog explicitly does not include a delivered native model-training module.** Its separate model-training section states that inference/provider integrations and embedding/retrieval are not training. Dataset management, fine-tuning orchestration, checkpoints, evaluation, model registry/promotion, serving and unlearning are not verified or delivered.
2. **The AI Contribution and Privacy Center is a specification, not a live contribution pipeline.** Its own status says UI, preference store, ingestion enforcement, training pipeline and provider controls are unverified. Its three proposed ON-by-default contribution controls do not authorize automatic repository collection, do not constitute provider consent, and must not be treated as permission to collect/transmit user data until disclosure, selection, enforcement, withdrawal, retention, deletion and audit controls are independently implemented and tested.
3. **The upstream Foundation Model Build Pack is archived reference material, not ODEI Studio runtime evidence.** It describes a planned build pack, training stub, dataset lineage and training-run/evaluation checklist. The source is in the upstream mirror; it does not establish that this repository has run pretraining/fine-tuning or hosts a training cluster.
4. **The separate upstream ODEI AI gateway must not be conflated with Studio.** Its own source labels its baseline local simulation, optional provider calls and planned/configured model catalog. The ODEI AI-OS source explicitly says it is not a production GPU fleet or production multi-tenant cloud. Studio's ModelRouter client boundary does not mean Studio owns or operates model training.
5. **The Studio technical spec describes an orchestration architecture and future phases.** It notes that the documented baseline enriches templates rather than replacing the orchestrator with a production model-backed autonomous runtime. It is not evidence of model training, production agent execution or a serving fleet.
6. **The 30-module catalog remains a dated logical baseline.** Open PRs and exact-head CI updates do not change merged module counts. The current continuation evidence table has been refreshed for PR #641, #643, #645 and #646, and the latest #642 documentation branch. Modules remain Partial/Planned until source, tests and acceptance criteria justify a status change.
7. **Roadmap checkboxes and historical branch/PR snapshots are not current completion certificates.** Their dates and dependency chains must be read against current PR heads and exact-head workflow results. The product contract continues to distinguish task planning, approval, patch approval, local apply and approved-profile execution as separate authorities.
8. **The upstream source hierarchy is now explicit in the audit.** Upstream mirror/reference material can inform product intent and architecture but must not override current repository implementation evidence or merge/deployment state.

### Model-training disposition

Answer to the model-training question remains **No verified end-to-end ODEI-native model-training capability**. The ecosystem has provider inference and embeddings/retrieval foundations. The archived upstream build pack and local-simulation gateway materials are not evidence of executed training. Native training should be scoped as a separate module only after product authorization; until then, the documentation must continue to mark it as not delivered rather than implying that the foundation-model pack is operational.

### Source-to-code disposition

This batch reconciles the product catalogue, roadmap, upstream AI/model references and privacy specification. It does not run a model-training job, provision GPU infrastructure, verify provider contracts or prove that contribution controls exist in runtime. The full code/configuration and upstream mirror audit remains ongoing.

**Batch 6 completion:** 14 additional canonical/upstream product and model documents reviewed. Across six batches, at least 80 canonical/upstream documents have been semantically reviewed/reconciled, alongside 12 CI/deployment configuration files. The 136-file Markdown-family inventory is still a scope baseline; exhaustive line-by-line reconciliation of every Markdown file, all 143 Python and 47 TypeScript files, every test and every non-Markdown asset remains open.


## Exact-head verification and scope clarification — 2027-01-01 UTC

The current audit branch head is `68a43cf526348b348e986d93ddf9d676dbe15afa`.

- API CI PR run [53134989956](https://github.com/helloinnovators1/odeistudio/actions/runs/53134989956) completed successfully: **9/9 jobs passed**, including both Windows Python matrix jobs, MongoDB integration, web, desktop security, documentation links and production-smoke script validation.
- Security Scanning PR run [53134990036](https://github.com/helloinnovators1/odeistudio/actions/runs/53134990036) completed successfully: **5/5 jobs passed**, including Python, web and desktop dependency audits, CodeQL and secret scanning.
- The following current candidate heads were also refreshed: #641 `fa8d10b31f1f5022dd4aecd77d2957d76d57a2bc` API CI/Security passed; #643 `8a07ff006d6adff2eb21283ba5c59e56d07ecec0` API CI/Security/Container Build passed; #645 `db42b8870a5a4296fd37358f32e2b2a900d546f4` API CI/Security/Container Build passed; #646 `7235cafbc668c5ec17394b80897928bea7a50736` API CI/Security/Container Build passed; #200 `2c215a13662ddb65bf475c8cd1a65f19685859f1` API CI/Security/Container Build/Desktop Release passed; and #585 `0183b20c33a75c38fce6983644790fb50d3833fe` API CI/Security/Container Build passed. These are branch-level checks only; all listed PRs remain open/draft/unmerged.

### Audit-depth terminology

For clarity, the 135-source-document result refers to full Markdown-family retrieval plus a staged, high-level semantic consistency pass across every source document. The six bounded batches (at least 80 canonical/upstream documents) are the deeper documented source-to-code/product-contract reconciliation work, with 12 operational configuration files reviewed separately. Neither count means a line-by-line review of every paragraph, every non-Markdown source/test, every dependency/action, or live external-system acceptance. Those deeper tasks remain open and must be tracked separately rather than described as complete.

The repository inventory currently records 143 Python and 47 TypeScript files, in addition to tests and non-Markdown configuration/assets. Full implementation-to-code tracing, authenticated frontend journeys, responsive visual baselines, real-device acceptance, staging performance and production readiness remain open. No production deployment, database mutation, DNS/secret change, spend or protected-main merge was performed.


## Verification refresh — 2027-01-02 UTC

### Current mainline inventory (read-only recursive Git tree)

A fresh recursive tree read of `main` returned **387 tracked tree entries** (tree not truncated), including **134 Markdown-family files**, **143 Python files**, and **53 TypeScript/TSX files**. The tree contains five GitHub Actions workflows. This is a current inventory baseline, not proof that every file's contents have been reviewed. It differs from the 136-file count on the audit branch because the audit branch includes its own report and additional branch-only documents; do not mix branch inventories.

### PR #647 exact-head verification

PR #647 head `770006d7b621fe2c24148009b3299ad536f15599` has fresh pull-request event runs:
- API CI run [53239869746](https://github.com/helloinnovators1/odeistudio/actions/runs/53239869746): web: success; test (windows-latest, 3.12): success; test (ubuntu-latest, 3.12): success; mongodb-integration: success; production-smoke-script: success; desktop-security: success; test (ubuntu-latest, 3.10): success; test (windows-latest, 3.10): success.
- Security Scanning run [53239869695](https://github.com/helloinnovators1/odeistudio/actions/runs/53239869695): Web dependency audit: success; Desktop dependency audit: success; CodeQL Python and TypeScript analysis: success; Python dependency audit: success; Secret scanning: success.
- API Container Build run [53239869760](https://github.com/helloinnovators1/odeistudio/actions/runs/53239869760): build-and-smoke: success.

These results are for the exact PR head and must be refreshed to terminal completion before the branch is called green. The earlier push-event API/security runs are separate executions and are not substituted for these PR-event results. The PR remains draft and stacked on PR #646; no merge or production acceptance is implied.

### Documentation audit limits

The current main tree inventory has changed since the audit's original baseline. The staged semantic review and six bounded reconciliation batches remain useful evidence, but they are not a line-by-line review of all current files. Reconcile newly added or changed Markdown documents against the latest main tree, and continue source/test/configuration-to-document tracing. In particular, this audit must not report the historical 143 Python / 47 TypeScript inventory as current: the latest main tree reports 143 Python and 53 TypeScript/TSX files.

## Follow-up evidence — 2027-01-02

This section supersedes only the dated PR #641 status references above; earlier snapshots remain historical.

- PR #641 hosted IDE/responsiveness exact head is now `60beff4b9605431646df83484ee644a6fe69dece`. Push API CI run `53241306939` passed 8/8 jobs, including the web build/browser E2E and authenticated NEXUS plus tenant-scoped project journey. Security Scanning run `53241306951` passed 5/5 jobs. Responsive coverage includes 19 viewport widths (320–1920px), mobile panel switching, narrow composer, short-height layouts, touch controls and hosted-companion offline behavior. This is branch CI evidence, not a fresh hosted Vite frontend deployment, device acceptance or production readiness.
- The Downloads dialog's duplicate document-level focus handler was removed; the shared App modal lifecycle is the single focus-management owner. The intermediate commit `6845ca2ceff55f59157047ea8285e8316c1b4116` exposed missing component state declarations in TypeScript; these were restored in `60beff4b9605431646df83484ee644a6fe69dece`, whose full API CI passed.
- The audit-branch README now records the current #641 exact head and distinguishes its API/Web/Security checks from desktop packaging evidence. The identity integration text now consistently states that the PKCE client is implemented and wired in the NEXUS panel, while real ODID issuer/client/resource/scope configuration, verifier/CORS setup and staging acceptance remain blocked.
- Draft PR #648 adds a bounded intermediate retrieval-chunk allocation to repository analysis. It retains only the global output budget plus one overflow chunk and adds a large-single-file regression. Exact-head API CI run `53242393599` and Security Scanning run `53242393608` were pending/queued at this report update. The change does not bound total input-content memory or close broader indexing acceptance.
- The Markdown-family retrieval and staged semantic review counts above remain scoped to the audited baseline and audit branch. Source-to-code reconciliation, non-Markdown files/assets, external provider verification, complete runtime testing and production acceptance remain open.


## Follow-up evidence and inventory reconciliation — 2027-01-02

### Exact repository inventory

A fresh recursive Git tree enumeration completed without truncation at main commit `aceae134b7eb5acfeaa826aab2ecffd886bc4d06`:
- 362 tracked files in total.
- 134 tracked Markdown documents (`.md`); no `.mdx`, `.rst`, `.txt`, `.adoc`, PDF or Word documents were present in this tree.
- 72 Markdown documents under `docs/upstream/` and 62 Markdown documents elsewhere (including the root and application READMEs).

The audit branch at `fd1f1211121d0ac78194498ee73207df3d7eff3b` contains 367 tracked files and 136 Markdown documents, including its two audit-branch additions. This reconciles the 134-file main baseline with the 136-file audit-branch review count; the counts refer to different Git trees, not a missing-document discrepancy. The recursive tree response was not truncated. This is a path/extension inventory, not proof that every line, binary asset, generated file or runtime behavior has been semantically reviewed.

### New exact-head validation evidence

| PR | Exact head | Validation observed |
|---|---|---|
| #641 hosted IDE / companion-optional web behavior | `60beff4b9605431646df83484ee644a6fe69dece` | API CI `53241312090` passed; Security Scanning `53241312182` passed. |
| #642 documentation audit | `fd1f1211121d0ac78194498ee73207df3d7eff3b` | API CI `53242565727` passed; Security Scanning `53242565799` passed. |
| #623 activity rail accessibility state | `59ed848a430d71bae6d00178361d2394a1ce06ef` | API CI `53242966777` passed; Security Scanning `53242966693` passed. |
| #648 bounded intermediate repository-index chunks | `d392843fe40838e7470e5271353a607e4a4c75e2` | API CI `53242836335` passed; Security Scanning `53242836328` passed; API Container Build `53242836302` passed. |
| #585 trusted call-bound approval transport | `0183b20c33a75c38fce6983644790fb50d3833fe` | API CI `52886072518`, Security Scanning `52886072554` and API Container Build `52886072491` completed successfully. |
| #568 MongoDB-authoritative parallel-worker leases | `01710e00c457d84b468ea93e13e061c764e7803a` | API CI `52586592691`, Security Scanning `52586592573` and API Container Build `52586592583` completed successfully; MongoDB 7.0 replica-set integration recorded 24/24 passing tests. |

These are branch-level CI results. PRs remain unmerged. #641 still requires authenticated ODID staging, broader journey coverage, keyboard/screen-reader and axe review, visual baselines and physical-device acceptance. #648 bounds intermediate chunk allocation but does not provide AST/symbol indexing or bound every source-analysis memory cost. #585 is approval transport only; durable issuance, encrypted continuation, atomic one-use dispatch consumption and restart-safe recovery remain open. #568 closes the server-clock/stale-owner lease test slice, not independent worktrees, parent/child aggregation or full multi-agent acceptance.

### Audit completion boundary

The full tracked Markdown path inventory and full-text retrieval/semantic review described above remain the completed documentation-only slice. Source-to-code reconciliation across all implementation files, non-Markdown assets/specifications, generated outputs, external provider documentation and live staging behavior remain open. The 134/136 counts must not be represented as an audit of every repository file. Continue to preserve the distinction between historical upstream reference material and current ODEI Studio implementation evidence.

## Engineering programme continuation — 2027-01-02 UTC

### Exact-head refresh after the preceding inventory reconciliation

- PR #649, parallel-job group terminal aggregation, head `bd405bc5373e5e4fa6e1b40e90989954c38fa762`: API CI `53243959071`, API Container Build `53243959069`, and Security Scanning `53243959067` all completed successfully. Push API CI `53243953660` and Push Security Scanning `53243953681` also succeeded. The change cascades terminal prerequisite failure/cancellation to queued descendants and adds a tenant/project-scoped group summary endpoint. It remains a draft stacked on #568; no multi-agent execution safety gate is relaxed.
- PR #650 adds a keyboard-only activity-rail browser journey, stacked on #641. Its first PR API CI run `53248110015` failed only in the newly added test: the test assumed the Agents activity-rail command toggles NEXUS closed, while the command opens the panel idempotently. The test was corrected on head `d1050cd6dc3d035cc8af64291bec556ac0caf602` to close via the existing Ctrl+I shortcut and reopen through keyboard activation. Exact-head API CI `53248859213` and Security Scanning `53248859225` were queued/in progress at the time of this update; they are not recorded as passing here. The earlier failing run's other API matrix jobs (MongoDB integration, Python Linux/Windows 3.10/3.12, production smoke and desktop security) passed; Web browser E2E had 32/33 tests pass before the test correction.
- PR #641's responsive browser suite remains green at its recorded exact head `60beff4b9605431646df83484ee644a6fe69dece`, including 19 viewport widths and mobile/short-height coverage. This does not substitute for fresh visual baselines, authenticated end-to-end acceptance, accessibility tooling or physical-device testing.

### Current audit boundary

This continuation records only verified branch/CI evidence. The tracked Markdown inventory and staged semantic review do not amount to exhaustive line-by-line review of every source file, test, dependency/action, binary asset, generated output, provider contract or live deployment. Continue source-to-code traceability and reconcile current mainline additions before claiming holistic completion. No protected-main merge, production deployment, database mutation, credential change or security-gate bypass was performed.


## Engineering programme continuation — 2027-01-02 (latest exact-head evidence)

### PR #651 — production smoke identity and dependency remediation

PR #651 head `149b1d0e793d82a9e5a411b463ca0cf5bf318b62` has now completed exact-head validation:
- API CI PR run [53263966365](https://github.com/helloinnovators1/odeistudio/actions/runs/53263966365): **8/8 jobs passed**, including MongoDB transaction integration, Web build/browser E2E, desktop IPC security, production-smoke script, and Linux/Windows Python 3.10/3.12.
- Security Scanning PR run [53263966383](https://github.com/helloinnovators1/odeistudio/actions/runs/53263966383): **5/5 jobs passed**, including web and desktop dependency audits, Python dependency audit, CodeQL and secret scanning.
- Desktop Release PR run [53263966351](https://github.com/helloinnovators1/odeistudio/actions/runs/53263966351): Windows, Linux and macOS package jobs all passed, including renderer inclusion, native PTY rebuild and artifact upload. The release-publish job was skipped; these are CI artifacts, not a public signed release.
- Push-triggered API CI [53263962685](https://github.com/helloinnovators1/odeistudio/actions/runs/53263962685) and Security Scanning [53263962624](https://github.com/helloinnovators1/odeistudio/actions/runs/53263962624) also passed.

The dependency corrections pin web DOMPurify to 3.5.2 and raise the desktop transitive tar/semver floors; the node-gyp compatibility patch now recognizes the modern native tar-v8 stream layout while remaining fail-closed for unknown layouts. PR #651 remains a draft and unmerged. Its smoke workflow still requires the canonical ODEI Studio public URL to be configured and verified before scheduled production checks can run. No production DNS, hosting, traffic, database, credential or paid-service changes were made.

### PR #642 — audit document exact-head refresh

The audit branch head `311cb7ac17753eb3381a7e6e473613b9761a8e66` passed API CI PR run [53248916592](https://github.com/helloinnovators1/odeistudio/actions/runs/53248916592) and Security Scanning PR run [53248916579](https://github.com/helloinnovators1/odeistudio/actions/runs/53248916579). These checks validate the documentation branch's CI/security state; they do not extend the semantic review to every non-Markdown source file or external runtime.

### Source-to-code reconciliation batch — current canonical contracts

Re-read the current audit-branch versions of `IMPLEMENTATION_STATUS.md`, `ROADMAP.md`, `MODULE_CATALOG.md`, `NEXUS.md`, `IDENTITY_INTEGRATION.md`, `DEPLOYMENT.md` and `AI_CONTRIBUTION_AND_PRIVACY.md` (1,452 lines total). The contracts consistently preserve the following boundaries:
- The module count/status tables and November snapshots are historical; the 30-module catalogue is not a live completion ledger. Update module status only against merged source and acceptance evidence.
- NEXUS chat, planning, task approval, patch approval, local apply and approved-profile execution are separate capabilities. Plan/patch approval is not an implicit file write or deployment.
- The browser PKCE client and protected API verifier foundations do not prove production ODID issuer, membership lifecycle, verifier/CORS or staging acceptance.
- The companion's bounded multi-file journal/recovery foundation is distinct from the one-file NEXUS UI workflow and is not an all-or-nothing filesystem transaction or model-controlled write permission.
- The privacy/contribution document is a specification; no complete ODEI-native model-training lifecycle or verified contribution-ingestion pipeline is established. Provider inference/embeddings are not training.
- Vercel, Namecheap and Bluehost are separate provider adapters/capability targets; compatibility requirements do not prove provisioning or production readiness.

This batch was a contract-level document reconciliation, not a line-by-line source-code audit of all 143 Python and 53 TypeScript/TSX files. The source implementation, tests, external provider state, accessibility/device acceptance, staging and production gates remain open. No product capability status was upgraded based solely on documentation or CI.


## Recursive tree and documentation consistency refresh — 2027-01-02 (branch ancestry correction)

A fresh, non-truncated GitHub recursive tree comparison was run against current main baseline `aceae134b7eb5acfeaa826aab2ecffd886bc4d06` and this audit branch head `e5c14232262bbf8b2cfcd4ed37c7c984e22cf1cd`. This corrects the earlier inventory counts in this report and reconciles branch ancestry:

| Inventory | Main baseline | Audit branch head |
|---|---:|---:|
| Tracked files | 387 | 392 |
| Markdown files | 134 | 136 |
| `docs/upstream/` Markdown files | 72 | 73 |
| Other Markdown files | 62 | 63 |

The audit branch contains exactly five paths not present in that main baseline, with no removed paths: `apps/desktop/package-lock.json`, this audit report, `docs/upstream/ARCHIVE_REFERENCE_GAPS_2026-12-31.md`, `scripts/check-doc-links.mjs`, and `scripts/check-doc-links.test.mjs`. Both recursive trees reported `truncated=false`. The earlier 362-file main / 367-file audit-branch counts are superseded and must not be repeated as current inventory.

### Cross-document findings from the current review batch

- **Historical module counts:** `IMPLEMENTATION_STATUS.md` and `MODULE_CATALOG.md` retain the dated 2026-11-29 counts (23 partial, 3 planned). Their warnings correctly say these are historical; neither is a current merged-mainline completion ledger. Keep the warning prominent until a fully reconciled current status snapshot is produced.
- **Roadmap:** `ROADMAP.md` separates its 2026-11-29 historic status from the 2026-12-31 continuation snapshot. Its old phase checkboxes and module totals must not be used as a completion certificate.
- **Identity and local companion:** `IDENTITY_INTEGRATION.md`, `API_AND_EVENTS.md` and `SECURITY.md` consistently say production ODID issuer/membership/revocation/audit acceptance is incomplete and companion identity binding is not a production authorization boundary. Do not present PKCE/JWKS foundations as production identity readiness.
- **NEXUS capabilities:** `IDE_WORKSPACE.md`, `NEXUS_CHAT_OPERATIONALIZATION.md`, `NEXUS_CHAT_API.md` and `EXECUTION_ENGINE.md` distinguish read-only/approved workflows from complete orchestration. Whole-codebase indexing, complete delegation, durable approval/recovery and staging crash/race acceptance remain open. PR #649 separately changes parallel dependency-failure handling and its runbook; that runbook update is not part of this branch's current tree and must be reconciled when the stacked change is integrated.
- **Companion writes:** `LOCAL_PATCH_APPLICATION.md` and `PATCH_PROPOSALS.md` explicitly distinguish the bounded signed multi-file backend journal from the narrower one-file NEXUS UI. No general model-controlled writes or shell permission is implied.
- **Model training/privacy:** `AI_CONTRIBUTION_AND_PRIVACY.md` is a specification, not verified collection/ingestion/training runtime. Provider inference and embeddings are not ODEI model training.
- **Provider/production status:** `DEPLOYMENT_ARTIFACTS.md`, `PRODUCTION_READINESS.md` and `PROVIDER_DEPLOYMENT_MATRIX.md` consistently label old Zuri subpath/hosting observations as historical and keep Vercel, Namecheap and Bluehost as distinct capability-gated adapters. No live availability or production provider readiness is inferred.
- **Upstream archive:** curated source and mirror docs remain historical reference material. The 152 unresolved relative-link occurrences across 41 historical source/mirror documents are intentionally recorded in `ARCHIVE_REFERENCE_GAPS_2026-12-31.md`; canonical Studio docs/runbooks pass the local-link check. Do not fabricate missing upstream source files or port unrelated wallet/exchange/chain/trading specifications into Studio core.

### Scope boundary

This refresh corrects repository-tree arithmetic and documents cross-file status conflicts. It does not claim a line-by-line audit of all 256 non-Markdown files, generated bundles, every test, external provider account, staging environment or physical device. The documentation set must continue to be checked against source changes as the parallel PR stack advances. Production remains NO-GO until the separate production-readiness gates pass.


## Follow-up machine-readable configuration audit — 2027-01-02

A second-pass tracked-file inventory identified **14 non-Markdown structured/configuration artifacts**: six GitHub workflow/automation YAML files, two dependency manifests, two package manifests, one TypeScript configuration, one Vercel routing manifest, one Gitleaks policy and two generated npm lockfiles. The 12 human-maintained configuration files were inspected for product identity, workflow coverage, deployment routing, dependency/update policy and security boundaries. The two generated lockfiles were inventoried but not line-by-line reviewed; their complete dependency graph remains the responsibility of package-manager and security-audit tooling.

Findings and dispositions:

- **Production smoke identity mismatch:** `.github/workflows/production-smoke.yml` and `scripts/smoke-production.sh` still defaulted to `zurios.vercel.app`, required a Zuri OS root title and then tested ODEI under `/odeistudio`. This contradicted the ODEI Studio standalone product identity and the report's historical-hosting distinction. A focused correction is in draft PR [#655](https://github.com/helloinnovators1/odeistudio/pull/655): standalone ODEI root by default, optional `APP_PATH` for subpath hosting, and ODEI-only title acceptance. It is not merged, and the target host's live health is not inferred.
- **Vercel/API separation:** `apps/web/vercel.json` defines Vite SPA routing and legacy subpath normalization, but it does not provision or proxy a production API. A successful frontend deployment alone is not API readiness. Provider-specific API origin, CORS, identity audience, health checks and secrets still require independently configured and verified adapters.
- **Dependency update policy:** Dependabot covers GitHub Actions, API pip, web npm and desktop npm on weekly schedules with a cap of ten open update PRs per ecosystem. This is update automation, not a guarantee that every dependency update is safe or merged.
- **Desktop packaging policy:** the desktop manifest targets Windows NSIS, macOS DMG and Linux AppImage; it uses native `node-pty` rebuilds and a postinstall compatibility patch. CI packaging is not evidence of signed/notarized release or device acceptance.
- **Browser toolchain:** the web manifest defines Vitest, general Playwright and a separate authenticated Playwright suite. CI wiring must be checked on the active PR stack rather than inferred from this older audited-main snapshot.
- **Security policy:** Gitleaks allowlists only the synthetic `conversation-1` test identifier. The workflow includes history secret scanning, dependency audits and CodeQL; these controls do not replace runtime authorization, provider configuration or deployment review.
- **TypeScript:** the web compiler configuration enables strict mode and unused-local/parameter checks.
- **API package metadata:** the API supports Python 3.10+, with FastAPI, PyMongo, JWT and provider client dependencies; packaging metadata alone does not prove a running worker, connected database or configured model provider.
- **No checked-in OpenAPI contract:** the tracked structured-file inventory did not reveal a standalone OpenAPI, protobuf, GraphQL or SQL schema artifact in the audited tree. Runtime routes and Pydantic models remain the implementation contract and need source-level reconciliation.

This follow-up closes a review pass over the 12 maintained configuration artifacts, not the remaining non-Markdown audit. Generated lockfile internals, source-code docstrings/comments, tests, binary/media assets, generated output, external provider consoles, live hosting, staging topology and physical devices remain outside this pass. Do not describe the entire ecosystem documentation/codebase as exhaustively audited until those sources have been separately inventoried and reconciled.


## Continuation addendum — 2027-01-02 (later exact-head evidence)

This section records subsequent authenticated browser and accessibility acceptance after the earlier January 2 addendum. It is branch/CI evidence, not a merge or production release.

- **PR #656 — authenticated NEXUS task planning and owner approval.** Exact head `da457efb15e9bb1354421242c89a000bb044bfdc`: API CI runs [53284834836](https://github.com/helloinnovators1/odeistudio/actions/runs/53284834836) and [53284864856](https://github.com/helloinnovators1/odeistudio/actions/runs/53284864856) each passed **8/8**; Security Scanning runs [53284834694](https://github.com/helloinnovators1/odeistudio/actions/runs/53284834694) and [53284864836](https://github.com/helloinnovators1/odeistudio/actions/runs/53284864836) each passed **5/5**. Web reports 20 Vitest files / 141 tests, general Playwright 32/32 and authenticated browser journeys 3/3. The journey verifies PKCE, organization/project scope, explicit cloud-model consent, task-plan rendering and owner approval with expected version; it asserts that approval does not dispatch execution.
- **PR #652 — accessibility audit parser correction.** During review, an over-escaped whitespace split was found in the test helper for `aria-labelledby`; this could misparse a whitespace-separated list of multiple IDs. Head `6b3a6371fd8c256458515edfc5e20c5312c26f0e` corrects the parser and adds a multi-ID regression. Exact-head API CI [53285914685](https://github.com/helloinnovators1/odeistudio/actions/runs/53285914685) passed **8/8**, and Security Scanning [53285914740](https://github.com/helloinnovators1/odeistudio/actions/runs/53285914740) passed **5/5**. Web Playwright passed **34/34** general browser tests, and the dedicated authenticated ODID journey passed **1/1**.
- These browser tests use isolated/mock identity and API fixtures. They do not establish real ODID staging, full axe/screen-reader conformance, deterministic cross-browser screenshot baselines or target-device acceptance.
- Issue #64 remains open and release-blocking for the remaining authenticated patch-review/apply, companion pairing/recovery, MAC/MAD, accessibility and visual-baseline journeys.
- The durable NEXUS approval-to-execution gate remains incomplete. Task approval is an owner decision only; no write-capable model tools are enabled. Production remains **NO-GO**.


## Continuation addendum — 2027-01-02 (authenticated patch review accepted)

PR #657 exact head `19d5f2b1f4c3db7213666b7f8dbe9b6dae94e5e5` passed API CI [53286471463](https://github.com/helloinnovators1/odeistudio/actions/runs/53286471463) **8/8** and Security Scanning [53286471742](https://github.com/helloinnovators1/odeistudio/actions/runs/53286471742) **5/5**. General Playwright passed **34/34** and the authenticated browser suite **4/4**. The new journey covers project-scoped proposal listing/detail, diff review, owner approval/rejection with expected-version checks, and asserts that approval does not request an apply capability or contact the companion.

This is isolated mocked browser acceptance only. It does not validate local file application, companion pairing/recovery, real ODID staging, MAC/MAD workflows, full axe/screen-reader conformance, deterministic visual baselines or target-device behavior. Issue #64 remains open. NEXUS write-capable model tools remain disabled pending the durable approval-to-dispatch and recovery security gate. Production remains **NO-GO**.


## Backend responsiveness reconciliation — 2027-01-02

PR #643 (`perf/api-bounded-mongo-readiness-pool-20261231`) provides the current backend responsiveness hardening evidence. Exact head `8a07ff006d6adff2eb21283ba5c59e56d07ecec0` passed API CI **8/8**, Security Scanning **5/5** and API Container Build **1/1**. The change configures bounded MongoDB connection-pool and wait/selection/socket budgets, caps the complete readiness ping/topology probe, and tests that `/health/live` remains responsive while a readiness probe is stalled.

This is CI-verified bounded behavior, not a capacity claim. Representative staging Atlas topology, concurrent load, pool saturation, p95/p99 latency, primary failover, cancellation, backup/restore and recovery still require external acceptance. Do not tune production pool budgets or claim backend SLOs from CI alone.


## Companion pairing and loopback-permission reconciliation — 2027-01-02

Draft PR #658 adds a focused continuation of issue #64 and corrects a permission-ordering defect discovered during source review. Previously, `connectToCompanion` started the loopback health request before awaiting the browser's Local Network Access permission result; an explicit denial could therefore still leave a health probe in flight. The revised implementation awaits the permission result first and performs the health request only when the browser has not explicitly denied access. Unit tests cover denied and granted states.

PR #658 exact head `640dc968fe6075114c693e7c671156cbcdab4205` passed API CI [53289333270](https://github.com/helloinnovators1/odeistudio/actions/runs/53289333270) **8/8** and Security Scanning [53289333251](https://github.com/helloinnovators1/odeistudio/actions/runs/53289333251) **5/5**. Web validation: Vitest **20 files / 143 tests**, general Playwright **32/32**, dedicated ODID auth browser suite **4/4**. The three new mocked companion journeys cover explicit health check, one-time pairing, bearer-authenticated workspace discovery, explicit read-only workspace selection, rejection of over-privileged permission responses, and revocation after failed workspace discovery.

This is test-fixture and CI evidence only. It does not establish physical companion installation, real loopback permission behavior across browser versions, real local filesystem access, crash/restart recovery on devices, or any write-capable tool authorization. PR #658 is draft and stacked on PR #641; neither merge nor deployment is implied. Issue #64 remains open. NEXUS write-capable model tools remain disabled pending the durable approval-to-dispatch and recovery gate. Production remains **NO-GO**.

The earlier configuration-audit limitation is superseded by the generated-lockfile structural reconciliation below: both lockfiles have now been parsed and checked for root manifest consistency, registry resolution and integrity metadata. This is not a manual semantic review of every transitive package or a runtime supply-chain attestation.

## Generated npm lockfile structural reconciliation — 2027-01-02

The two previously inventoried lockfiles have now received a complete parsed structural review at the audit branch head:

- `apps/web/package-lock.json`: npm lockfile v3, 106 installed package entries.
- `apps/desktop/package-lock.json`: npm lockfile v3, 266 installed package entries.
- For both projects, every root `dependencies` and `devDependencies` entry exactly matches its package manifest: no missing, extra or version-specifier-mismatched root entries.
- Every registry.npmjs.org-resolved package entry has an integrity field; no package entry uses a non-registry resolved URL.
- Web override: DOMPurify `^3.5.2`. Desktop overrides: minimatch `^11.0.9`, node-gyp `^13.1.0`, tar `^8.2.1`, semver `^7.8.6`.
- Install-script-bearing package entries were identified for explicit supply-chain review: web `fsevents@2.3.3`; desktop `electron-winstaller@5.4.0` and `node-pty@1.1.0`.

This closes the prior inventory-only gap for lockfile structure and manifest consistency. It is not a manual semantic review of every transitive package's source code, a fresh npm audit, a reproducible clean install, or a runtime supply-chain attestation. Continue relying on exact-head dependency-audit CI and investigate any future lockfile changes or new install-script-bearing packages individually.
