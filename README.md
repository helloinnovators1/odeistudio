# ODEI Studio

An African-built AI-native development operating system (AI-DOS).

## Product direction
- Modular multi-card, multi-tab engineering workspace
- AI orchestration: plan, implement, test, repair and review
- Whole-repository context and semantic search
- Local and isolated cloud agent runtimes
- GitHub, database, model-provider and deployment integrations
- Master Admin Console (MAC) as the central control plane
- Master Admin Dashboard (MAD) for operational and executive visibility
- Enterprise identity, permissions, auditability and usage controls

## MAC authority
The Master Admin Console is the overall management and configuration authority for ODEI Studio. It must manage application environment configuration, secret references, hosting-provider integrations, domains/DNS, databases, AI providers, GitHub, agent policies, deployment targets, users, tenants, security and platform-wide settings. Vercel is supported through its own separate frontend/deployment adapter; it is not excluded from ODEI compatibility or folded into the generic hosting adapter. Namecheap and Bluehost remain separate registrar/DNS/hosting adapters with account-specific capability checks.

Provider operations must use supported APIs and permission scopes. The MAC must never imply unsupported capabilities or expose secret values after saving them.

## Current status

**Audit: OPEN. Production: NO-GO.** The 2026-11-29 module counts and earlier baseline below are historical snapshots, not current mainline status. The documentation audit against main `aceae134b7eb5acfeaa826aab2ecffd886bc4d06` inventories all 134 tracked Markdown-family paths; full text has been retrieved for all 136 Markdown-family files (134 on the audited main baseline plus two audit additions); semantic review of all 135 source documents is complete; source-to-code reconciliation, non-Markdown assets and external-system verification remain in progress. See [Holistic Ecosystem Documentation Audit](docs/ECOSYSTEM_DOCUMENTATION_AUDIT_2026-12-31.md). Use the current module catalog, implementation status and exact-head CI evidence together; draft PRs are not merged mainline features.

The mainline contains foundational NEXUS, companion, workspace, execution, MAC and MAD features. Partial foundations are not complete modules and do not imply production readiness. PR #136 is merged and adds MAC-governed synthetic demo fixture lifecycle controls. MAC controls ON/OFF, hide/unhide, seed/refresh and remove through the dedicated MAC Console modal from the workbench View menu and Workspace Settings. Complete filtering/labeling across product modules and autonomous cross-module demo journeys remain unfinished. PR #137 is merged and adds an audited read-only fixture preview for MAC testing; PR #138 desktop IPC hardening is merged. PR #139 repository/snapshot lifecycle cleanup is merged; project-index deletion, workspace snapshot retention and fenced store lifecycle foundations are implemented, with production acceptance still open.

Production acceptance is still blocked by verified ODID setup, production MongoDB and secrets, credential rotation, hardened worker fleet, provider adapters, staging/rollback/restore drills, authenticated browser E2E/accessibility, physical target-device acceptance, monitoring/incident operations and branch protection/independent review. Do not treat historical deployment-status snapshots as current. See [production readiness](docs/PRODUCTION_READINESS.md).

## Desktop distribution

The Electron desktop host is being prepared for independently downloadable Windows, macOS and Linux installers. The in-app Downloads centre reads published assets from the official [GitHub Releases page](https://github.com/helloinnovators1/odeistudio/releases). **No public installer release is available yet.** The latest hosted-companion and responsive follow-up is draft [PR #641](https://github.com/helloinnovators1/odeistudio/pull/641); its CI artifacts are temporary review artifacts, not a public release. Exact head `60beff4b9605431646df83484ee644a6fe69dece` passed API CI 8/8 and Security Scanning 5/5 on push. The Web job passed tests/build, browser E2E and an authenticated NEXUS and tenant-scoped project journey. Responsive branch coverage includes 19 viewport widths (320–1920px), mobile panel switching, narrow composer layouts, short viewport heights, touch controls and hosted-companion offline behavior. These are not Desktop Release results for this same head. All generated desktop artifacts remain unsigned CI review outputs, not public releases; signing/notarization and target-device acceptance remain open.

Current planned artifacts are Windows x64 NSIS, macOS x64/arm64 DMG and Linux x64 AppImage packages, with SHA-256 manifests. Releases are created as drafts for maintainer review. Production signing/notarization, Windows 10 build 18362 device acceptance, install/update journeys, PWA and Android packages remain separate acceptance items. See [desktop distribution and release gates](docs/DESKTOP_DISTRIBUTION.md).

## Security
A database credential was exposed in project setup material. Assume it is compromised and rotate it immediately in MongoDB Atlas. Never commit secrets. Store secret values in a managed secret store and use server-only environment variables for runtime injection.

## Roadmap
1. Application foundation and modular workspace
2. MAC control plane and MAD operational dashboard
3. Authentication, tenancy and RBAC
4. Secure configuration and secret lifecycle
5. Hosting-provider, domain and infrastructure integrations (including the dedicated Vercel adapter, plus Namecheap and Bluehost capability-specific adapters)
6. GitHub integration and repository intelligence
7. Agent orchestration and isolated execution
8. Testing, repair, review and deployment workflows

## Documentation

Start with [`docs/INDEX.md`](docs/INDEX.md) for the complete documentation map and [`docs/ECOSYSTEM.md`](docs/ECOSYSTEM.md) for the full product ecosystem. The audited upstream ecosystem specifications and historical remediation documents are preserved in [`docs/upstream/INDEX.md`](docs/upstream/INDEX.md); the 68-document source collection (47 source-path mirrors plus 21 curated snapshots) is indexed in [`docs/upstream/MIRROR_INDEX.md`](docs/upstream/MIRROR_INDEX.md). Current migration decisions are in [`docs/UPSTREAM_ECOSYSTEM_ALIGNMENT.md`](docs/UPSTREAM_ECOSYSTEM_ALIGNMENT.md).

See [`docs/ROADMAP.md`](docs/ROADMAP.md) for implementation status. The checked-in [deployment artifacts and provider setup](docs/DEPLOYMENT_ARTIFACTS.md) describe the Vercel web build, API container and remaining provider acceptance gates. Documentation describes intended behavior; it does not imply that a feature is already implemented or operational.


## API local development

The initial API service lives in `apps/api`.

```powershell
cd apps/api
python -m venv .venv
.venv\\Scripts\\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest
uvicorn odei_api.main:app --reload
```

The health endpoints are `/api/v1/health/live` and `/api/v1/health/ready`. Readiness performs a bounded MongoDB ping and `hello` topology check. It returns HTTP 503 when MongoDB is not configured/unavailable or when the server is standalone and cannot support the multi-document transactions required by NEXUS task/audit persistence. A replica set or sharded cluster is required.

## Web workspace preview

The initial read-only browser client lives in `apps/web`:

```powershell
cd apps/web
npm install
npm run dev
```

It binds to `127.0.0.1:3002`. Configure the local companion's `ODEI_COMPANION_ALLOWED_ORIGINS` to the exact origin `http://127.0.0.1:3002` (or the exact `localhost` origin if you open it that way). The browser pairing request must be initiated by the Connect button. The client keeps the bearer token in memory only and supports read-only file preview; it is not yet the full IDE.
