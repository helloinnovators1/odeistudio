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
The Master Admin Console is the overall management and configuration authority for ODEI Studio. It must manage application environment configuration, secrets references, hosting-provider integrations other than Vercel, domains/DNS, databases, AI providers, GitHub, agent policies, deployment targets, users, tenants, security and platform-wide settings. Vercel is intentionally a separate hosting/deployment integration boundary.

Provider operations must use supported APIs and permission scopes. The MAC must never imply unsupported capabilities or expose secret values after saving them.

## Current status

**Active development. Production release: NO-GO.** ODEI Studio contains working foundations and partially implemented product areas; the existence of a screen, API, merged pull request, or passing CI run does not by itself mean a complete or production-ready capability.

Use these maintained documents for the evidence and acceptance state:
- [Implementation status](docs/IMPLEMENTATION_STATUS.md) and [canonical module catalog](docs/MODULE_CATALOG.md) — module-by-module evidence and remaining work.
- [Implementation roadmap](docs/ROADMAP.md) — dependency order and engineering acceptance gates.
- [Production readiness](docs/PRODUCTION_READINESS.md) — release blockers and go/no-go criteria.
- [Public roadmap overview](docs/PUBLIC_ROADMAP.md) — plain-language direction for visitors.

NEXUS remains under active development. Its end-to-end approval-to-execution, identity binding, one-use approval consumption, restart recovery, and verified-result gates must pass before write-capable tools are enabled. Production identity, MongoDB, secrets, isolated workers, provider integrations, rollback/restore, authenticated end-to-end testing, monitoring, and independent release controls remain subject to acceptance.

## Desktop distribution

The Electron desktop host is being prepared for independently downloadable Windows, macOS and Linux installers. The in-app Downloads centre reads published assets from the official [GitHub Releases page](https://github.com/helloinnovators1/odeistudio/releases). **No public installer release is available yet**; the packaging and release workflow is under review in [PR #159](https://github.com/helloinnovators1/odeistudio/pull/159).

Current planned artifacts are Windows x64 NSIS, macOS x64/arm64 DMG and Linux x64 AppImage packages, with SHA-256 manifests. Releases are created as drafts for maintainer review. Production signing/notarization, Windows 10 build 18362 device acceptance, install/update journeys, PWA and Android packages remain separate acceptance items. See [desktop distribution and release gates](docs/DESKTOP_DISTRIBUTION.md).

## Security
A database credential was exposed in project setup material. Assume it is compromised and rotate it immediately in MongoDB Atlas. Never commit secrets. Store secret values in a managed secret store and use server-only environment variables for runtime injection.

## Roadmap
1. Application foundation and modular workspace
2. MAC control plane and MAD operational dashboard
3. Authentication, tenancy and RBAC
4. Secure configuration and secret lifecycle
5. Hosting-provider, domain and infrastructure integrations (excluding Vercel)
6. GitHub integration and repository intelligence
7. Agent orchestration and isolated execution
8. Testing, repair, review and deployment workflows

## Documentation

Start with [`docs/INDEX.md`](docs/INDEX.md) for the complete documentation map and [`docs/ECOSYSTEM.md`](docs/ECOSYSTEM.md) for the full product ecosystem. The audited upstream ecosystem specifications and historical remediation documents are preserved in [`docs/upstream/INDEX.md`](docs/upstream/INDEX.md); a complete 68-file source-document mirror is indexed in [`docs/upstream/MIRROR_INDEX.md`](docs/upstream/MIRROR_INDEX.md). Current migration decisions are in [`docs/UPSTREAM_ECOSYSTEM_ALIGNMENT.md`](docs/UPSTREAM_ECOSYSTEM_ALIGNMENT.md).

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

## Follow the build in public

ODEI Studio is in active development. Follow verified engineering progress, product demonstrations, and community discussions:

- [Implementation roadmap](docs/ROADMAP.md) — engineering status, dependencies, and acceptance gates.
- [Public roadmap overview](docs/PUBLIC_ROADMAP.md) — visitor-friendly themes and how to follow progress.
- [Launch and build-in-public playbook](docs/MARKETING_LAUNCH_BUILD_IN_PUBLIC_PLAYBOOK.md) — channel strategy and editorial standards.
- [Visual identity guide](docs/BRAND_VISUAL_IDENTITY.md) — launch design direction and reusable graphic specifications.
- [Launch graphics](assets/brand/) — editable landscape, square, and portrait SVG campaign assets.
- [Weekly build report template](docs/BUILD_IN_PUBLIC_WEEKLY_REPORT_TEMPLATE.md) — evidence-led progress reporting.
- [Official Telegram channel](https://t.me/+AGkiCHi28Oc1Y2Vk) — announcements.
- [Official Telegram group](https://t.me/+UC63MIBSk9YwZjNk) — discussion and feedback.

**Development disclosure:** ODEI Studio is not production-ready. Capabilities vary by module; consult the implementation roadmap and production-readiness gates before relying on any feature.
