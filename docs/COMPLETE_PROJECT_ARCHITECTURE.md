# ODEI Studio — Complete Project Architecture

**Document type:** Consolidated product, system, runtime, security, operations and delivery architecture  
**Snapshot date:** 2026-12-10  
**Status:** Architecture baseline and implementation map; this document does not certify every described capability as implemented or production-ready.  
**Canonical companions:** [Ecosystem handbook](ECOSYSTEM.md), [Architecture foundation](ARCHITECTURE.md), [Canonical module catalog](MODULE_CATALOG.md), [Implementation status](IMPLEMENTATION_STATUS.md), [Roadmap](ROADMAP.md), [Production readiness](PRODUCTION_READINESS.md).

## 1. Product definition and scope

ODEI Studio is an African-built AI-native Development Operating System (AI-DOS): a unified environment in which people and governed AI agents can understand, plan, build, test, review, secure, deploy and operate software.

It is more than an editor with a chatbot. The complete product combines:
- a desktop-like IDE and modular workspace;
- NEXUS, the AI software-engineering agent and task orchestrator;
- repository intelligence and project context;
- a governed agent/tool platform and isolated execution fabric;
- a local desktop companion and desktop host;
- ODID identity, organizations, projects, roles and tenancy;
- Master Admin Console (MAC) as the configuration/control plane;
- Master Admin Dashboard (MAD) as the operational visibility plane;
- provider integrations, APIs, MCP and extension points;
- durable persistence, audit, telemetry, security and release operations.

**Product boundaries:** MAC owns authoritative configuration and governance. MAD displays measured operational state and is not a second configuration authority. NEXUS plans and coordinates coding work subject to server policy. The workspace is the interactive developer experience. Integration adapters own provider-specific behavior. Execution services own isolation and process lifecycle. MongoDB stores application metadata and durable records, not plaintext secrets. Vercel remains a separate frontend hosting/deployment boundary, not silently folded into the general MAC hosting-provider scope.

## 2. Whole-ecosystem context map

```mermaid
flowchart TB
  PEOPLE["Developers • Teams • Agencies • Enterprises • Educators"]
  subgraph ENTRY["Product entry points"]
    ZURI["Zuri OS integration: /odeistudio"]
    WEB["ODEI web application"]
    IDE["IDE Workspace"]
    NEXUS["NEXUS Agent"]
    AGENTS["Agents experience (planned)"]
    DESKTOP["Desktop host / Electron"]
    EXT["Editor / VS Code extension"]
    COMP["Local companion"]
    MACUI["Master Admin Console"]
    MADUI["Master Admin Dashboard"]
  end
  PEOPLE --> ZURI
  PEOPLE --> WEB
  PEOPLE --> DESKTOP
  WEB --> IDE
  WEB --> NEXUS
  WEB --> MACUI
  WEB --> MADUI
  IDE <--> NEXUS
  DESKTOP <--> COMP
  EXT --> COMP
  AGENTS --> NEXUS

  subgraph APP["Application and domain services"]
    API["FastAPI application/API"]
    ID["ODID authentication and identity"]
    TENANT["Organization • membership • project authorization"]
    CHAT["NEXUS chat and streaming"]
    TASK["Task planning and durable lifecycle"]
    REPO["Repository intelligence and retrieval"]
    PATCH["Patch proposal • diff • review"]
    ORCH["Agent orchestration • specialist routing"]
    POLICY["Policy engine • approvals • tool registry"]
    EXEC["Execution and worker lifecycle"]
    PAR["Parallel jobs • worktrees • merge-back"]
    MCP["MCP / integration gateway"]
    MAC["MAC configuration and governance APIs"]
    MAD["MAD telemetry and incident APIs"]
  end
  IDE --> API
  NEXUS --> API
  MACUI --> API
  MADUI --> API
  COMP <--> API
  API --> ID
  API --> TENANT
  API --> CHAT
  API --> TASK
  API --> REPO
  API --> PATCH
  API --> ORCH
  ORCH --> POLICY
  POLICY --> EXEC
  EXEC --> PAR
  API --> MCP
  API --> MAC
  API --> MAD

  subgraph DATA["Persistence and trust domains"]
    MDB[("MongoDB: users • orgs • projects • memberships")]
    CONV[("Conversations • messages • task records")]
    EVENTS[("Append-only task/run/tool events")]
    INDEX[("Repository indexes • symbols • retrieval metadata")]
    ART[("Artifacts • snapshots • GridFS")]
    JOURNAL[("Transaction journal • before-images • recovery")]
    AUDIT[("Audit events • approvals • provenance")]
    VAULT[("External secret vault / KMS; references only in DB")]
  end
  API <--> MDB
  CHAT <--> CONV
  TASK <--> EVENTS
  REPO <--> INDEX
  EXEC <--> ART
  PATCH <--> JOURNAL
  POLICY --> AUDIT
  MAC --> VAULT
  MDB --- CONV
  MDB --- EVENTS
  MDB --- INDEX
  MDB --- ART
  MDB --- JOURNAL
  MDB --- AUDIT

  subgraph INFRA["Execution and external infrastructure"]
    LOCAL["User-authorized local workspace"]
    OCI["Disposable OCI sandbox"]
    WORKERS["Execution / parallel worker fleet"]
    GH["GitHub App • repositories • PRs"]
    MODELS["Model providers / AI gateway"]
    DBPROV["Database and storage providers"]
    CLOUD["Cloud / hosting providers"]
    DNS["Registrars • DNS • domains"]
    OBS["Logs • metrics • alerts • notifications"]
    VERCEL["Vercel — separate deployment boundary"]
  end
  COMP <--> LOCAL
  EXEC --> OCI
  EXEC --> WORKERS
  MCP --> GH
  ORCH --> MODELS
  MCP --> DBPROV
  MAC --> CLOUD
  MAC --> DNS
  MAD --> OBS
  WEB --> VERCEL
  ZURI -. route/proxy integration .-> VERCEL
```

## 3. Experience plane and complete workspace

The experience plane is the common shell for the IDE, NEXUS and administration surfaces.

```mermaid
flowchart TB
  FRAME["ODEI application frame • branding • File/Edit/View/Help • window controls"]
  LAUNCH["Show Apps launcher"]
  FRAME --> LAUNCH
  LAUNCH --> IDE["IDE Workspace"]
  LAUNCH --> NEXUS["NEXUS"]
  LAUNCH --> PROJECTS["Projects"]
  LAUNCH --> SETTINGS["Settings"]
  IDE --> TOP["Workspace header • project/repository • environment • window actions"]
  TOP --> BODY["Responsive multi-panel workspace"]
  BODY --> EXPLORER["Explorer • search • source control"]
  BODY --> EDITOR["Editor • tabs • diagnostics • preview"]
  BODY --> BOTTOM["Terminal • Problems • Output • tests • logs"]
  BODY --> ASSIST["NEXUS side panel"]
  ASSIST --> MODES["Ask • Plan • Agent/Build • Debug"]
  ASSIST --> CONTEXT["@ context: files • folders • terminal • chats • Git • browser"]
  ASSIST --> MODEL["Model/provider selector"]
  ASSIST --> COMPOSE["Composer • attachments • voice • slash skills"]
  COMPOSE --> QUICK["Deploy prototype • Review database • Start with a plan • Debug issue"]
  NEXUS --> HISTORY["Conversation and task history"]
  NEXUS --> ROUTING["/ask research • Plan/New Idea • Multitask"]
```

### 3.1 Workspace responsibilities
- Project/repository/environment selection and explicit workspace context.
- Explorer, file search, editor tabs, language services and source-control status.
- Terminal, Problems, Output, logs, test results and preview surfaces.
- NEXUS assistant panel with mode, model, context, attachment and voice controls.
- Responsive desktop, tablet and mobile layouts.
- Clear state for running, awaiting approval, failed, cancelled, completed and partially completed tasks.
- Reviewable diffs and artifact provenance before consequential changes.

### 3.2 NEXUS interaction contract
- **Ask:** research and explain without changing project files.
- **Plan:** inspect context and produce a scoped plan with risks, files and verification.
- **Agent/Build:** execute approved bounded work through governed tools and isolated workspaces.
- **Debug:** diagnose failures, propose a repair and verify it.
- **@ context:** explicit references to files, folders, terminal output, chats, Git changes and browser context.
- **/ skills:** invoke discoverable, policy-checked skills.
- **Model selector:** choose from configured model/provider capabilities; model choice is not an authorization boundary.
- **Quick starts:** deploy prototype, review database, start with a plan and debug issue.
- **/ask:** research before edits; planning shortcuts include New Idea and Multitask.
- Voice and attachments must preserve consent, privacy, bounded context and clear provenance.

## 4. NEXUS agent and execution lifecycle

```mermaid
flowchart TD
  REQ["User request"]
  ROUTE["Intent routing • risk classification • specialist selection"]
  MODE["Ask / Plan / Agent / Debug"]
  CTX["Resolve project • tenant • files • @context • repository evidence"]
  PLAN["Create durable plan • acceptance criteria • affected paths"]
  AUTH{"Server policy and approval required?"}
  APPROVE["Human approval / scoped authorization"]
  TOOLS["Governed tool registry • MCP • provider adapters"]
  WORKTREE["Isolated workspace / worktree / sandbox"]
  RUN["Execute bounded steps with leases, limits and cancellation"]
  TEST["Run tests • diagnostics • security checks"]
  REPAIR{"Verification passed?"}
  FIX["Diagnose • repair proposal • bounded retry"]
  DIFF["Produce diff • artifacts • provenance"]
  REVIEW["Human review • approve/reject/request changes"]
  APPLY["Apply only through authorized transactional path"]
  GIT["Commit / branch / PR when authorized"]
  RESULT["Report evidence, changes, failures and remaining work"]
  REQ --> ROUTE --> MODE --> CTX --> PLAN --> AUTH
  AUTH -- yes --> APPROVE --> TOOLS
  AUTH -- no --> TOOLS
  TOOLS --> WORKTREE --> RUN --> TEST --> REPAIR
  REPAIR -- no, retry budget remains --> FIX --> RUN
  REPAIR -- yes --> DIFF --> REVIEW
  REVIEW -- changes requested --> FIX
  REVIEW -- approved --> APPLY --> GIT --> RESULT
  REVIEW -- rejected --> RESULT
```

### 4.1 Required lifecycle guarantees
- Durable task/run records and append-only events; no reliance on in-memory state for recovery.
- Tenant, project, user, task and run binding on every operation and artifact.
- Explicit tool schemas, allowlists, policy evaluation, scoped credentials and audit provenance.
- Approval for destructive, external, production-impacting or privileged actions.
- Isolated execution, resource/time limits, network policy, cancellation and lease expiry.
- Idempotent retries, bounded repair budgets, structured errors and resumable states.
- Diffs and artifacts are reviewable before apply/merge/deploy.
- Transaction journal/before-images and rollback for supported local multi-file changes.
- Untrusted repository content and tool output are data, never higher-priority instructions.
- Agent output reports exactly what was and was not verified.

## 5. Application and backend service architecture

### 5.1 Core services
1. **API foundation:** FastAPI routes, request validation, health/readiness, configuration and API contracts.
2. **Identity:** ODID integration, browser authorization, token validation and server-side principal resolution.
3. **Tenant/project authorization:** organizations, memberships, roles, project ownership and resource-level access.
4. **NEXUS chat:** authenticated conversations, streaming, provider abstraction, consent, redaction and persistence.
5. **Task planning:** plans, approvals, task states, cancellation and durable task events.
6. **Repository intelligence:** safe ingestion, path validation, indexing, symbol/search/retrieval and citations.
7. **Patch workflow:** bounded proposals, content hashes, diff generation, review and authorized application.
8. **Agent orchestration:** request routing, specialist agents, context assembly, retries and workflow coordination.
9. **Policy/tool governance:** tool registry, capability grants, approval rules, quotas and audit.
10. **Execution fabric:** sandbox creation, worker leases, command execution, artifact collection and cleanup.
11. **Parallel orchestration:** isolated worktrees, job groups, worker provenance and approved merge-back.
12. **Integration gateway:** GitHub, model providers, database/storage, hosting, DNS, observability and MCP.
13. **MAC APIs:** environment revisions, provider connections, policy, identity administration and deployment control.
14. **MAD APIs:** measured service health, queue/run telemetry, spend, incidents and alerts.

### 5.2 Logical API request path
Browser/desktop/companion → authenticated API → principal and tenant resolution → project/resource authorization → domain service → policy/approval → persistence or worker dispatch → durable event → UI state update. Each boundary must fail closed when identity, ownership, policy or required durable state cannot be verified.

## 6. Data and persistence architecture

### 6.1 Core data domains
- Identity: users, ODID subjects, organizations, memberships, invitations and role assignments.
- Project: projects, repositories, workspace metadata, project settings and access grants.
- Conversation: conversations, messages, streaming checkpoints and retention metadata.
- Task: task plans, task state, approvals, append-only task events and idempotency keys.
- Execution: runs, worker leases, process state, cancellation intent, logs and run events.
- Repository: indexing jobs, file manifests, symbols, chunks, embeddings/retrieval metadata and citations.
- Patch: patch proposals, file changes, hashes, review decisions, apply attempts and transaction journal.
- Artifacts: snapshots, generated outputs, logs, reports, GridFS objects and ownership metadata.
- Parallel work: job groups, worktrees, worker provenance, merge requests and merge approvals.
- Integration: provider connections, scopes, capability declarations, webhook metadata and secret references.
- Governance: policies, tool grants, approval records, audit events, environment revisions and deployment ledger.
- Operations: metrics, incidents, alerts, usage, quotas and cost records.

### 6.2 Storage rules
- MongoDB is the durable application metadata and state store.
- GridFS or approved object storage holds large snapshots/artifacts with tenant/project ownership metadata and reconciliation.
- Secret values live in a managed vault/KMS with envelope encryption; database records contain references, versions and metadata only.
- Durable state transitions use transactions where supported, idempotency keys, compare-and-set/version checks and append-only events.
- Tenant/project scoping is mandatory in queries, indexes, caches, search and artifact retrieval.
- Retention, deletion and backup policies must cover records and object storage together.

## 7. Local companion and desktop trust boundary

```mermaid
sequenceDiagram
  participant U as User
  participant H as ODEI Desktop / Browser
  participant C as Local Companion
  participant A as ODEI API
  participant J as Local Transaction Journal
  U->>H: Explicitly select workspace/folder
  H->>C: Pair using authenticated local challenge
  C->>C: Validate pairing, origin, path and bounded permissions
  C->>A: Register scoped workspace metadata
  A->>C: Authorized bounded read/index request
  C->>C: Read only permitted paths; return bounded excerpts
  A->>C: Signed, expiring patch authorization and challenge
  C->>U: Present exact files/change summary for approval
  U->>C: Approve exact operation
  C->>J: Persist before-images and transaction intent
  C->>C: Apply validated change atomically where supported
  C->>J: Record outcome and recovery metadata
  C-->>A: Return result, hashes and provenance
```

### 7.1 Local security requirements
- No silent whole-drive scanning; the user selects and authorizes a workspace.
- Restrict file reads, writes, symlinks, path traversal, file size, count and time.
- Pairing is origin-bound, challenge-based, expiring and revocable.
- Bind approvals to exact project, paths, content hashes, operation and expiry.
- Use durable write leases/barriers across companion processes before destructive project lifecycle operations.
- Journal before-images and recover safely after crash; do not claim rollback for unsupported operations.
- Keep local privileged operations behind the companion, not browser JavaScript.
- Desktop IPC uses strict sender validation, narrow typed channels and least privilege.
- Validate on supported Windows/macOS/Linux targets; the legacy Windows 10 build 18362.1256 remains an explicit acceptance target.

## 8. MAC — Master Admin Console (authoritative control plane)

MAC is the single configuration and governance authority.

### 8.1 Administrative domains
- Users, organizations, memberships, roles, invitations and access policy.
- Environment inventory, variable metadata, revision history, validation and approval.
- Provider connections, capability discovery, OAuth scopes and connection health.
- Secret references and vault lifecycle without exposing stored plaintext to browser or agents.
- Agent policies, tool permissions, MCP server registration and approval requirements.
- Feature flags, demo/synthetic data lifecycle and environment-specific controls.
- Deployment requests, approvals, provider reconciliation and rollback metadata.
- Audit trail, privileged action review, quota and governance controls.

### 8.2 Environment and secret workflow
Draft revision → validate schema/provider requirements → independent approval where required → promote version pointer → reconcile target service → verify actual state → record audit event. Rollback creates a new controlled revision; it does not erase history. Secret values must never be logged, committed, exposed to browser state or injected into untrusted agent context.

### 8.3 Provider boundary
MAC may manage supported non-Vercel providers through documented APIs/SDKs and explicitly declared capabilities (for example registrar/DNS, hosting, database, storage, model and observability providers). Unsupported actions must be reported, not simulated. Vercel remains a separate hosting/deployment boundary under the current product decision.

## 9. MAD — Master Admin Dashboard (observability plane)

MAD is a read-oriented operational and executive view of measured system state:
- API and service health/readiness;
- queue depth, worker heartbeat, leases and stalled jobs;
- active, failed, cancelled and completed agent runs;
- execution latency, resource utilization and artifact collection;
- model/provider availability, usage, spend and quotas;
- deployment history and reconciliation outcomes;
- security events, policy denials and privileged changes;
- incidents, alerts, SLOs and operational trends.

Every metric needs a named source, timestamp/freshness, aggregation semantics and tenant/role access policy. MAD does not become a second source of truth for configuration.

## 10. Integration and provider ecosystem

- **GitHub:** App installation, repository discovery, scoped access, branches, commits, PRs, checks and webhook verification.
- **Model providers / AI gateway:** provider-neutral model catalog, capability metadata, routing, budget limits, redaction and usage telemetry.
- **Databases and storage:** connection validation, schema discovery where authorized, backup/restore and provider-specific capability declarations.
- **Hosting and cloud:** service/project discovery, deployment, logs, environment references and rollback only where officially supported.
- **Domains and DNS:** registrar connection, zone/record changes, ownership verification and deployment mapping with approval for consequential changes.
- **MCP and tools:** explicit server registration, schema validation, tool allowlists, credentials, quotas, audit and lifecycle controls.
- **Observability and notifications:** metrics, logs, tracing, alert delivery and incident integration.
- **Zuri OS integration:** intended root path `https://zurios.vercel.app/odeistudio`, with nested route/assets forwarded to the ODEI frontend while keeping ODEI API and deployment boundaries explicit.
- **Standalone ODEI frontend:** `https://odeistudio.vercel.app` is the separately identified ODEI hosting target; live deployment state must be verified at release time.

## 11. Security, privacy and governance cross-cutting controls

1. ODID token signature, issuer, audience, expiry and key rotation validation.
2. Server-enforced role and resource authorization on every sensitive route and worker action.
3. Tenant isolation in database, cache, index, artifacts, GridFS and background jobs.
4. Secret vaulting, short-lived scoped credentials, rotation and redaction.
5. Isolated execution, egress controls, resource ceilings and untrusted-content handling.
6. Human approval for destructive, production-impacting, privileged or externally visible actions.
7. Audit provenance for identity, policy, tool call, approval, execution, artifact and deployment.
8. Rate limits, quotas, abuse controls, retention and deletion workflows.
9. Secure desktop IPC, local pairing, path validation and companion write leases.
10. Backup/restore, crash recovery, incident response and tested rollback.
11. Accessibility, keyboard navigation, privacy controls and clear consent.
12. Security scanning, dependency review, secret scanning and supply-chain provenance.

## 12. Canonical 30-module inventory and current status snapshot

**Status semantics:** Built means merged foundation with baseline tests, not production-ready. Partial means meaningful foundation exists but acceptance is incomplete. Planned means no complete implementation. Open PRs and passing CI do not count as merged or production acceptance.

| ID | Module | Snapshot status | Outstanding acceptance / boundary |
|---|---|---|---|
| M01 | API service foundation, config and health | Built | Deployment and operations acceptance |
| M02 | ODID browser authentication and identity | Partial | Real issuer/audience/callback/JWKS staging validation |
| M03 | Organization, project, tenant access and role policy | Partial | Complete route-by-route isolation, provisioning, invitations and transfer |
| M04 | Local companion pairing and bounded read-only workspace | Built | Signed installer/device and identity lifecycle acceptance |
| M05 | Workspace editor, browser and multi-card UI | Partial | Canonical editor, UX parity and product acceptance |
| M06 | NEXUS chat and streaming | Partial | Provider production configuration and full chat acceptance |
| M07 | Durable owner-scoped conversations | Built | Retention and encryption operational proof |
| M08 | Attached-excerpt inspection tools | Partial | Safe project-wide retrieval and provenance |
| M09 | Durable task records and append-only task events | Built | Transaction-capable MongoDB and full operational acceptance |
| M10 | Task planning, approval and execution lifecycle | Partial | Complete execution loop and failure handling |
| M11 | Patch proposal creation and review | Partial | Complete multi-file transactional application |
| M12 | Companion-approved local patch apply | Partial | Journaled multi-file transactions, rollback and crash recovery |
| M13 | Repository indexing, intelligence and retrieval | Partial | Tenant lifecycle and retrieval-quality benchmark |
| M14 | Durable execution runs, events and history | Partial | Failure/race/recovery acceptance |
| M15 | Isolated OCI execution sandbox | Partial | Hardened runtime and hostile-code acceptance |
| M16 | Execution worker lifecycle and fleet operations | Partial | Deployed fleet, monitoring, scale and recovery drills |
| M17 | Parallel jobs/worktree orchestration | Partial | End-to-end orchestration and merge-back acceptance |
| M18 | MAC server-enforced platform RBAC | Partial | Operator provisioning and full policy tests |
| M19 | MAC environment revisions and approvals | Partial | External vault/provider acceptance |
| M20 | MAC deployment ledger and worker | Partial | Real provider reconciliation, rollback and operations |
| M21 | MAD telemetry, incidents and alerting | Partial | Real telemetry, alert delivery, SLO and on-call acceptance |
| M22 | MCP gateway and tool governance | Partial | Provider lifecycle and end-to-end governed tool loop |
| M23 | GitHub App and repository integration | Partial | Production installation, scopes, webhook and action acceptance |
| M24 | Electron desktop host and privileged bridge | Partial | IPC security, signing, installers and OS acceptance |
| M25 | MAC synthetic demo-data controls | Partial | Product-wide filtering/labels and autonomous cross-module journeys |
| M26 | CI, unit/integration/browser automation and supply-chain checks | Partial | Full coverage, deterministic acceptance and protected checks |
| M27 | Authenticated browser QA, accessibility and visual regression | Partial | Full authenticated journeys, accessibility and deterministic baselines |
| M28 | Complete autonomous agent loop: tools, verify, repair, review | Planned | Governed tools, isolated tests, repair loop and approvals |
| M29 | Agents Window, CLI, cloud/background agent experiences | Planned | Durable resumable sessions and production runtime |
| M30 | Provider/infrastructure operations and production release | Partial | Concrete adapters, staging, secrets, storage, monitoring and recovery |

**Catalog count discrepancy to reconcile:** the canonical module catalog executive summary currently reports 4 built, 23 partial and 3 planned. The 30 individual rows in the snapshot above count to 4 built, 24 partial and 2 planned. This document intentionally records the discrepancy instead of silently changing the canonical count. Reconcile the catalog and this snapshot in a reviewed documentation change.

## 13. Delivery roadmap and dependency gates

```mermaid
flowchart TD
  G1["G1 NEXUS chat: streaming, persistence, transcript recovery"]
  G2["G2 Tenant/project lifecycle: write barriers and deletion safety"]
  G3["G3 Journal, before-images, rollback and crash recovery"]
  G4["G4 Governed tools and complete agent execution loop"]
  G5["G5 Parallel worktrees, workers and approved merge-back"]
  G6["G6 MCP, browser and event automation"]
  G7["G7 MAC/MAD: provider operations, telemetry and incident handling"]
  G8["G8 ODID authentication and tenant authorization"]
  G9["G9 Production MongoDB, secrets, storage and backups"]
  G10["G10 API/worker infrastructure and deployment reconciliation"]
  G11["G11 Browser E2E, accessibility and visual regression"]
  G12["G12 Windows 10 build 18362 legacy-device acceptance"]
  G13["G13 Staging, backup/restore, rollback and incident drills"]
  G14["G14 Independent review and protected-main checks"]
  G15["G15 Production go/no-go"]
  G1 --> G4
  G2 --> G3
  G3 --> G4
  G4 --> G5
  G4 --> G6
  G7 --> G10
  G8 --> G9
  G5 --> G10
  G6 --> G10
  G9 --> G10
  G1 --> G11
  G4 --> G11
  G10 --> G13
  G11 --> G14
  G12 --> G14
  G13 --> G14
  G14 --> G15
```

### 13.1 Release gates
- Feature acceptance criteria and source audit complete.
- Unit, integration, MongoDB/GridFS, security and browser tests pass on exact candidate commit.
- Windows, macOS and Linux package/build evidence recorded where applicable.
- Authenticated user journeys, accessibility and visual regression are verified.
- Tenant deletion, worker drain, companion write barrier and crash recovery pass fault/race tests.
- Production configuration, vault, backups, restore and rollback are verified without exposing secrets.
- Operational dashboards, alert routing, runbooks and incident ownership are ready.
- Independent review and protected-main requirements are satisfied.
- Release go/no-go is based on current evidence, not old workflow results or UI appearance.

## 14. Current implementation and external dependency boundaries (2026-12-10)

This section is a dated evidence snapshot, not a live status feed.

### 14.1 Implemented foundations
- FastAPI service/config/health foundation.
- Local companion bounded read-only pairing/workspace foundation.
- Owner-scoped durable conversation foundation.
- Durable task/event foundation.
- Initial IDE/workspace and NEXUS chat/streaming foundations.
- Repository indexing, patch review, execution runs, worker and MAC/MAD foundations are present but partial.

### 14.2 Active work and known blockers
- **NEXUS local demo runtime PR #202:** streaming recovery work exists. The latest browser failure was traced to a test-harness scope error: `partialPhrase` was referenced inside Playwright's browser-side `evaluate` callback without being passed as an argument. Correct callback pattern passes the phrase as the second argument. The correction was identified but not committed at the last verified check. Do not classify this test-harness failure as proof of an application runtime defect.
- **Project deletion PR #200 / lifecycle issue #170:** project deletion remains incomplete and must not be enabled. Required work includes owner-authorized audited tombstone/write barrier, resumable deletion worker, drain of active execution/parallel/merge activity, cross-process companion lease, bounded cleanup of database and GridFS resources, reconciliation and fault/restart tests.
- **Protected-main reconciliation PR #201:** main is protected; expanded job-level required-check manifest awaits repository Administration permission to update the live ruleset. Do not bypass protection.
- **Governed diff review PR #190:** implementation and exact-head CI/security evidence were previously passing; desktop packaging acceptance must be rechecked at current head.
- **Zuri OS integration:** the connected GitHub account has no verified write access to `openpayglobal/zurios` at this snapshot. Do not claim its route integration was changed.
- **Deployment:** build-first, batch-and-deploy-later remains the delivery strategy. Do not deploy unverified work or claim a deployment from documentation alone.
- **Windows legacy target:** Windows 10 build 18362.1256 acceptance remains outstanding.

### 14.3 PR and evidence discipline
PRs #187–#194, #190, #200, #201 and #202 were part of the recent active reconciliation set. Their state, exact head SHA, required workflows, platform packaging and review status must be freshly checked before merging or release. A passing workflow applies only to the exact commit it tested. Do not infer that a PR is merged from its existence or that queued/running checks passed.

## 15. Architecture decision and definition of done

A module or release is complete only when:
1. its source implementation matches its documented contract;
2. authorization and tenant isolation are enforced server-side;
3. success, denial, boundary, failure, race and recovery paths are tested according to risk;
4. persistence, migrations, retention and deletion semantics are defined;
5. exact-head CI/security/platform evidence is recorded;
6. logs and telemetry are useful without leaking secrets or private content;
7. the UI reflects verified backend state and partial failure accurately;
8. documentation, runbooks and operational ownership are synchronized;
9. independent review and protected branch requirements are met;
10. production dependencies and target-device acceptance are explicitly verified.

**North star:** deliver one reliable end-to-end vertical slice at a time—project selection → repository understanding → plan → approval → isolated change → diff review → tests → repair → approved apply/PR → evidence-based report—then expand the ecosystem without weakening its security or operational guarantees.
