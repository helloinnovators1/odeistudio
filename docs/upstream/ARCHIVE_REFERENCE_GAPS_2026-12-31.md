# Historical upstream archive reference gaps — 2026-12-31

**Scope:** Markdown inline links in the preserved upstream source snapshots and mirror within `helloinnovators1/odeistudio`.  
**Result after repairing the three Studio source documents changed in the documentation audit:** **152 unresolved local link occurrences across 41 archival files**.

## What these findings mean

These are not broken links in the current canonical Studio documentation. The canonical product/engineering docs, runbooks and the updated documentation set passed the same local-link check with no missing targets. The unresolved references occur in historical upstream snapshots. They point to source files that were not included in this repository's curated mirror, paths from other product repositories, or machine-local files (including historical editor canvas paths).

The archive is intentionally preserved as source material. Creating empty placeholder documents would falsely imply that missing source content had been imported and reviewed. Do not treat these historical references as current implementation, current provider state, or authoritative Studio requirements.

## Affected archival files

| File | Unresolved local link occurrences |
|---|---:|
| `docs/upstream/ECOSYSTEM_HOSTING_SOURCE.md` | 3 |
| `docs/upstream/ODEI_AI_GATEWAY_STUDIO_MODELROUTER_SOURCE.md` | 4 |
| `docs/upstream/ODEI_AUTH_UI_SOURCE.md` | 4 |
| `docs/upstream/ODEI_IDENTITY_HOLISTIC_SOURCE.md` | 2 |
| `docs/upstream/ODEI_MULTI_ECOSYSTEM_WHOLE_SOURCE.md` | 19 |
| `docs/upstream/ODEI_STUDIO_HOLISTIC_SOURCE.md` | 2 |
| `docs/upstream/ODEI_STUDIO_TECHNICAL_SPEC_SOURCE.md` | 1 |
| `docs/upstream/PRODUCTION_ROLES_SOURCE.md` | 4 |
| `docs/upstream/PRODUCT_MAC_CONSOLES_SOURCE.md` | 4 |
| `docs/upstream/STUDIO_DEEP_AUDIT_SOURCE.md` | 2 |
| `docs/upstream/STUDIO_EDITOR_DESKTOP_BRIDGE_SOURCE.md` | 2 |
| `docs/upstream/STUDIO_EDITOR_PHASE_2C_SOURCE.md` | 2 |
| `docs/upstream/STUDIO_HOLISTIC_SCAN_REMEDIATION_SOURCE.md` | 1 |
| `docs/upstream/STUDIO_MAC_INVESTIGATION_SOURCE.md` | 5 |
| `docs/upstream/STUDIO_MAC_REMEDIATION_SOURCE.md` | 2 |
| `docs/upstream/mirror/ODEI Studio/docs/INDEX.md` | 12 |
| `docs/upstream/mirror/docs/ai/CURSOR_COM_AND_AGENTS_SURFACE_RESEARCH.md` | 4 |
| `docs/upstream/mirror/docs/ai/ODEI_AI_AND_STUDIO_VS_CURSOR_RESEARCH.md` | 14 |
| `docs/upstream/mirror/docs/ecosystem/ADDRESS_AUDIT.md` | 1 |
| `docs/upstream/mirror/docs/ecosystem/BUILD_ORDER_ROADMAP.md` | 6 |
| `docs/upstream/mirror/docs/ecosystem/COINCORE_MARKET_INTELLIGENCE_SHELL.md` | 2 |
| `docs/upstream/mirror/docs/ecosystem/ECOSYSTEM_RESCAN.md` | 1 |
| `docs/upstream/mirror/docs/ecosystem/GITHUB_HOSTING.md` | 2 |
| `docs/upstream/mirror/docs/ecosystem/INDEPENDENT_DOMAIN_HOSTING.md` | 4 |
| `docs/upstream/mirror/docs/ecosystem/NPM_RUN_DEV_ROOT.md` | 3 |
| `docs/upstream/mirror/docs/ecosystem/ODEI_CORE_HOLISTIC.md` | 2 |
| `docs/upstream/mirror/docs/ecosystem/ODEI_CREDENTIALING_SYSTEM_OCS.md` | 1 |
| `docs/upstream/mirror/docs/ecosystem/ODEI_INFRASTRUCTURE_DOMAINS.md` | 1 |
| `docs/upstream/mirror/docs/ecosystem/ODEI_MEMBERSHIP_PLATFORM_SHELL.md` | 1 |
| `docs/upstream/mirror/docs/ecosystem/ODEI_MULTI_ECOSYSTEM_PRODUCT_MAP.md` | 6 |
| `docs/upstream/mirror/docs/ecosystem/ODEI_OEXC_OLCH_INTEGRATION.md` | 1 |
| `docs/upstream/mirror/docs/ecosystem/PRODUCT_PORTS_AND_DOMAINS.md` | 3 |
| `docs/upstream/mirror/docs/ecosystem/PRODUCT_URLS_LIVE_STATUS.md` | 4 |
| `docs/upstream/mirror/docs/ecosystem/TOKEN_DOMAIN_MAP.md` | 3 |
| `docs/upstream/mirror/docs/studio/STUDIO_CURSOR_FULL_PARITY_INVESTIGATION.md` | 13 |
| `docs/upstream/mirror/docs/studio/STUDIO_DESKTOP_CODE_OSS_ROADMAP.md` | 1 |
| `docs/upstream/mirror/docs/studio/STUDIO_EDITOR_CURSOR_WORKSPACE_PARITY.md` | 3 |
| `docs/upstream/mirror/docs/studio/STUDIO_EDITOR_HOLISTIC_INVESTIGATION.md` | 3 |
| `docs/upstream/mirror/docs/studio/STUDIO_EDITOR_WINDOW_OPEN_CLONE_SSH_INVESTIGATION.md` | 1 |
| `docs/upstream/mirror/docs/studio/STUDIO_EDITOR_WORKSPACE_VIEW.md` | 2 |
| `docs/upstream/mirror/docs/studio/STUDIO_UPLOADED_IMAGES_INVESTIGATION.md` | 1 |
| **Total** | **152** |

## Remediation policy

1. Retrieve a missing source only from its exact original repository and commit, where access and provenance are available.
2. Scan retrieved material for credentials, personal data, stale runtime claims and product-boundary conflicts before importing it.
3. Add the sanitized file to the mirror and update `MIRROR_INDEX.md` with source repository, commit and import date.
4. If a source cannot be retrieved, replace its local link with an explicit “not included in this mirror” note pointing to this gap register or the mirror index. Never create an empty stub that masquerades as source content.
5. Remove machine-local absolute paths from archival docs or label them as non-portable historical references.
6. Keep the current Studio product documentation independent from unrelated ODEI product specifications (wallet, exchange, DEX, tokens, campus, partner products and other ecosystem domains).

## Scope limitation

This scan covers the 134 Markdown-family files tracked on the audited `main` baseline and the current audit-branch additions. It does not retrieve other GitHub repositories, private document stores, local files or original upstream workspaces. The missing references therefore remain an explicit archive-retrieval task, not a claim that the referenced content does not exist elsewhere.
