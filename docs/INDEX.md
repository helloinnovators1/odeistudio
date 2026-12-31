# ODEI Studio Documentation Index

Welcome to the engineering and product documentation for ODEI Studio, an African-built AI-native Development Operating System (AI-DOS).

## Project lifecycle safety

- [Execution artifact lease-binding remediation (2026-12-02)](EXECUTION_ARTIFACT_LEASE_BINDING_REMEDIATION_2026-12-02.md) — exact worker lease, tenant/project/task/run binding, drain-safe authorization and required fault/race tests.
- [Project lifecycle writer audit (2026-12-02)](PROJECT_LIFECYCLE_WRITER_AUDIT_2026-12-02.md) — critical artifact-write fencing finding, audited call sites and #86 deletion gates.

## Desktop distribution

- [Delivery register and offline handoff](DELIVERY_REGISTER_OFFLINE.md) — repository deliverables, latest CI evidence, lifecycle priorities, offline boundaries and release gates.
- [Desktop distribution and release gates](DESKTOP_DISTRIBUTION.md)

## Start here
- [Ecosystem handbook](ECOSYSTEM.md) — product vision, ecosystem map, principles and end-to-end workflows.
- [Architecture foundation](ARCHITECTURE.md) — system planes, boundaries and core architecture.
- [Implementation status](IMPLEMENTATION_STATUS.md) — current 2026-11-29 status, module counts, release gates and open work.
- [Canonical module catalog](MODULE_CATALOG.md) — numbered 30-module inventory with status and acceptance gates.
- [Ongoing audit report — updated 2026-11-29](ONGOING_AUDIT_2026-11-28.md) — current audit scope, findings, merged work, PRs and production blockers.
- [Verified delivery snapshot — 2026-11-22](VERIFIED_DELIVERY_SNAPSHOT_2026-11-22.md) — historical snapshot, superseded by the current 2026-11-29 status.
- [Implementation roadmap](ROADMAP.md) — phased delivery, dependencies and acceptance gates.
- [Production and Deployment Readiness](PRODUCTION_READINESS.md) — production go/no-go gates, configuration inventory, staging/rollback and operational acceptance.
- [Deployment artifacts and provider setup](DEPLOYMENT_ARTIFACTS.md) — repository configuration plus explicitly historical external Vercel verification (last reported 2026-11-23; current status unverified).
- [Multi-provider Hosting, Domain and Infrastructure Deployment Matrix](PROVIDER_DEPLOYMENT_MATRIX.md) — Namecheap/Bluehost registrar and DNS, Vercel frontend, API/worker hosting, MongoDB, storage, secrets, identity and provider cutover.
- [Engineering standards](ENGINEERING_STANDARDS.md) — code quality, API, testing and contribution rules.
- [Security and privacy](SECURITY.md) — threat model, secrets, isolation, identity and incident handling.
- [AI contribution and privacy center](AI_CONTRIBUTION_AND_PRIVACY.md) — three independent ON-by-default contribution settings, explicit snippet selection, provider separation, withdrawal, retention and governance.
- [Identity integration contract](IDENTITY_INTEGRATION.md) — verified upstream ODID maturity, RFC 9068 access-token profile, required issuer contract and RBAC gates.
- [ODID browser authentication](ODID_BROWSER_AUTH.md) — provider-neutral Authorization Code + PKCE client, token-handling boundaries and production integration prerequisites.
- [Global technical research and decisions](RESEARCH_DECISIONS.md) — official sources and implementation choices.

## Product and platform
- [NEXUS agent specification](NEXUS.md) — AI software engineering agent, tools, loop and runtime.
- [IDE workspace implementation](IDE_WORKSPACE.md) — Monaco shell, NEXUS chat-panel side preference, shortcuts and explicit capability boundaries.
- [NEXUS chat operationalisation](NEXUS_CHAT_OPERATIONALIZATION.md) — complete chat lifecycle, UX contract, identity/consent/security boundaries, event and persistence contracts, and phased acceptance gates.
- [NEXUS project discovery transport](NEXUS_PROJECT_DISCOVERY.md) — secure typed browser client for tenant-scoped project listing and creation.
- [NEXUS chat API](NEXUS_CHAT_API.md) — authenticated project-scoped chat contract, consent, redaction, audit and read-only limits.
- [NEXUS patch proposals](PATCH_PROPOSALS.md) — bounded multi-file patch validation, content hashes, diff output and review workflow.
- [Local approved patch application](LOCAL_PATCH_APPLICATION.md) — signed, challenge-bound one-file local apply flow, companion verification and remaining rollback/recovery limits.
- [Master Admin Console requirements](MAC_REQUIREMENTS.md) — central configuration and governance plane.
- [MAC synthetic demo-data governance](MAC_DEMO_DATA.md) — fixture lifecycle, authorization, audit and ON/OFF/hide/remove controls.
- [MAC environment governance](MAC_ENVIRONMENTS.md) — authenticated environment revisions, author submission, independent approval, promotion-pointer updates, rollback drafts and deployment boundaries.
- [Data model](DATA_MODEL.md) — canonical entities, tenancy and persistence rules.
- [API and event contracts](API_AND_EVENTS.md) — API conventions and asynchronous event model.

## Integrations and operations
- [MAD operations](MAD.md) — aggregate telemetry, alert evaluation, ODID-scoped operator read API and operational limitations.
- [MAD execution worker runbook](runbooks/MAD_EXECUTION_WORKERS.md) — triage and safe recovery guidance for worker/queue/failure alerts.
- [Hosting integrations](HOSTING_INTEGRATIONS.md) — hosting, cloud, registrar and DNS adapters.
- [Provider capability research](PROVIDER_CAPABILITY_RESEARCH.md) — verified initial provider surfaces and limits.
- [Deployment and environments](DEPLOYMENT.md) — local, preview, staging and production deployment.
- [Deployment artifacts and provider setup](DEPLOYMENT_ARTIFACTS.md) — Vercel web build configuration, non-root API container, runtime settings and release boundaries.
- [Quality and testing](TESTING.md) — test pyramid, security checks and release gates.
- [Desktop project ingestion](DESKTOP_INGESTION.md) — safe, user-authorized local project indexing without ZIP packaging, plus the `odei-companion --diagnose` prerequisite command.
- [Web workspace client](../apps/web/README.md) — Monaco read-only workspace, local pairing and configurable NEXUS panel.
- [Project lifecycle and membership API](API_AND_EVENTS.md#project-lifecycle-and-membership-routes) — tenant-scoped projects and owner-managed members.

## Upstream ecosystem source material
- [Upstream ecosystem alignment](UPSTREAM_ECOSYSTEM_ALIGNMENT.md) — audited source-repository capabilities, migration boundaries, desktop access, AI gateway, MAC/MAD and implementation work order.
- [Imported upstream ecosystem documentation](upstream/INDEX.md) — preserved source snapshots of Studio specifications, desktop/editor phases, MAC audits, AI gateway and ecosystem operating documents.
- [68-document mirror index](upstream/MIRROR_INDEX.md) — source paths, provenance and mirror mapping.

- [Autonomous continuation status (2026-12-02)](CONTINUATION_STATUS_2026-12-02.md) — exact-head CI state, deliverables, priorities #86–#90, privacy implementation gap, offline handoff and release gates.

## Documentation rules
1. Treat this index as the canonical documentation entry point.
2. Mark unimplemented capabilities as planned or experimental; never imply that a design document proves implementation.
3. Record provider capabilities against official documentation and the exact account/product scope tested.
4. Update relevant docs in the same change as behavior or API changes.
5. Never place credentials, tokens, connection strings or private customer data in documentation.

- [NEXUS Task Planning and Approval](NEXUS_TASKS.md) — task planning, ownership, approval semantics and execution boundaries.

- [Patch approval capabilities](PATCH_APPROVAL_CAPABILITIES.md) — signed, short-lived authorization and verification contract for the merged one-file local companion apply path, plus rollback and production release limits.

- [Ecosystem integration and release gates](ECOSYSTEM_INTEGRATION_RELEASE_GATES.md) — dependency-ordered execution integration, NEXUS/ODID acceptance, MAC/MAD completion, Windows device validation and production release gates.

- [Master Admin Dashboard](MAD.md) — operational and executive visibility, current execution telemetry API, security boundary and outstanding dashboard/MAC gates.
- [NEXUS Isolated Execution Engine](EXECUTION_ENGINE.md) — OCI sandbox boundaries, worker lifecycle, execution policy and acceptance gates.
- [NEXUS Durable Execution Runs](EXECUTION_RUNS.md) — durable run lifecycle, transactional events, worker leases and cancellation intent.
- [Safe Workspace Snapshots](WORKSPACE_SNAPSHOTS.md) — bounded ZIP ingestion, path validation, content hashing and disposable workspace extraction.
- [NEXUS Execution API](EXECUTION_API.md) — authenticated, approval-gated run creation, GridFS snapshot storage, task/run transactions and API deployment gates.
- [NEXUS Execution Worker Operations](EXECUTION_WORKER.md) — standalone worker deployment, leases, sandbox lifecycle, cancellation, artifact retention and production controls.
- [NEXUS Execution Chat Panel](NEXUS_EXECUTION_PANEL.md) — NEXUS task-to-execution UI, consent, run status, events, cancellation and artifact review.


## Interactive documentation library
- [Open the searchable documentation library](index.html) — responsive, categorized documentation cards, real-time title/path search, collapsible icon navigation, direct source access and one-click document printing.
- [Documentation library guide](LIBRARY_GUIDE.md) — discovery scope, virtual taxonomy, hosting and print behavior.

## Public documentation and publication boundary

- Public-facing source guides live under `docs/public/`; their generated HTML counterparts live under `docs/html/public/` and are produced by the dedicated documentation-publication workflow.
- The public generator must exclude source paths classified as internal, private, confidential, or restricted, and must fail closed if a restricted path enters its selected publication inputs.
- This public repository must not contain the private/internal documentation collection, private operational evidence, credentials, or customer data. Keep internal material in access-controlled storage.
- A generated HTML page is a publication artifact, not proof that the described capability is implemented or production-ready. Each guide must distinguish verified behavior from planned, partial, or gated behavior.
