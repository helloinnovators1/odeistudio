# NEXUS autonomous multi-dimensional agent — capability and acceptance matrix

This document describes the NEXUS capability surface present in the integration branch. It distinguishes implemented code paths from features that are only partially integrated, deployment-dependent, or deliberately gated. A UI control, API route, test fixture, or architecture document is not by itself proof of production readiness.

## Interaction and conversation

| Capability | Current boundary |
|---|---|
| Ask mode | Implemented as read-oriented chat; provider availability and project authentication are deployment-dependent. |
| Plan mode | UI mode and task-planning workflow are present; plan acceptance and execution remain subject to task/worker gates. |
| Agent mode | Live model/tool loop and governed read/review tools are present. Write-capable tools are not enabled. |
| Debug mode | UI mode is present and routes through the current chat/inspection behavior; a fully distinct debugger/runtime is not established. |
| Streaming responses | Implemented in the chat client/API integration. Provider configuration and network health are deployment-dependent. |
| Conversation history | Project-scoped conversation list, load and delete paths are present. |
| Model selection | Model catalogue and selected model controls are present; actual models depend on configured providers and credentials. |
| Message steering, queueing and interruption | Durable queue/control APIs and client preference handling are present. Cancellation is cooperative; an in-flight provider request may finish before cancellation takes effect. |
| Run discovery and resume | Owner/project-scoped run discovery and encrypted continuation recovery exist for replay-safe boundaries. Pending tool calls require explicit reconciliation and are not replayed blindly. |
| Usage summary | Provider-reported input/output/total token counts are shown per response and accumulated for the current authenticated panel session; totals reset when the session ends and usage is recorded in the chat audit event. Historical aggregation, cost estimation and usage budgets are not yet integrated. |
| Agent autocomplete | Contextual composer suggestions support `@` for eligible selected-workspace files and `/ask`, `/plan`, `/agent`, `/debug` mode shortcuts, with ArrowUp/ArrowDown selection, Enter acceptance, and pointer selection. Semantic symbol search is not yet implemented. |

## Workspace and coding assistance

| Capability | Current boundary |
|---|---|
| Browser folder selection | Read-only File System Access API path, where supported by the browser. |
| Browser Explorer listing | Recursive listing with excluded build/dependency folders and bounded file-count/depth. |
| Browser file reading | Bounded read-only preview; browser preview size limit applies. |
| Native desktop workspace access | Companion-based selected-root access is present; permissions and platform behavior must pass desktop acceptance. |
| Workspace search and context | Selected workspace/file context, bounded excerpts and repository search/intelligence paths are present. |
| Attached file inspection | Read/list/search over explicitly attached excerpts; bounded and secret-redacted. |
| Patch proposals | Review-only proposals can be captured; proposal creation does not write files. |
| Patch approval and apply | Separate authenticated approval and companion apply workflow with durable journal/receipt checks. Writes require a valid approval and durable recovery conditions. |
| Multi-file transaction recovery | Local write-ahead journal, hash checks, conflict handling and durability-confirmed receipts are implemented in the companion path. Cross-platform acceptance remains required. |
| Terminal and shell execution | Not established as a general interactive terminal capability by this integration. Do not assume arbitrary shell access. |
| GitHub repository workflow | Repository search/review, worker-output PR publication and guarded merge approval paths exist in the UI/API. Live credentials, repository binding, worker completion and GitHub branch protection remain prerequisites. |

## Autonomous task and execution workflows

| Capability | Current boundary |
|---|---|
| Task creation and plan state | Task API and task controls are present. |
| Execution profiles | Profile selection and isolated execution workflow are present; usable providers/runners and production infrastructure must be configured. |
| Workspace snapshot | Snapshot creation/upload path is present for execution. |
| Worker queue, cancellation and status | Queue/worker status and cancellation paths exist; operational behavior depends on configured workers and deployment. |
| Execution events, diagnostics and artifacts | API/client paths are present for event history, diagnostics and artifacts. |
| Repair and re-verification | Some task/repair paths exist; an end-to-end autonomous repair loop with independent re-verification is not proven complete. |
| Parallel execution | Worker module exists; production concurrency, scheduling and resource isolation require deployment acceptance. |
| Background agents | Durable runs and workers provide a foundation; general-purpose independent multi-agent orchestration is not established. |

## Governance, security and recovery

| Capability | Current boundary |
|---|---|
| Authenticated project scoping | OIDC/project-scoped API patterns are present; production issuer/client/resource configuration is deployment-dependent. |
| Governed tool registry | Mode/capability-scoped registry and schema validation are present. |
| Tool approvals | Exact-argument, principal/project-scoped, expiring approval requests and inbox decisions are present. |
| One-use approval consumption | Atomic exact-match consumer is integrated into the governed registry. No write-capable tools are currently registered. |
| Encrypted checkpoints | AES-256-GCM encrypted MongoDB continuation storage with scope binding, version fencing, leases and recovery states is implemented. |
| Encrypted tool journal | Tool intent, argument digest, dispatch lease, encrypted result and version-fenced completion are implemented. |
| Ambiguous external side effects | Uncertain calls are quarantined for explicit reconciliation; they are not automatically retried. External state may require independent operator verification. |
| Audit | Lifecycle, approval, tool and reconciliation audit paths are present and fail closed where configured. |
| MCP tool governance | Deployment allowlisting and per-invocation annotation checks are present; actual server availability and execution permissions depend on configuration. |
| Privacy | Cloud-model consent is required in the relevant agent path; credentials/tokens are not intended for browser persistence. Review deployment retention and provider policies separately. |

## Skills and integrations

| Capability | Current boundary |
|---|---|
| Project skill registry | Import, enable/disable and delete paths exist. Imported skills start disabled/untrusted; skill text never grants permissions. |
| MCP connection management | Allowlisted server listing and encrypted per-user/project bearer credential storage/deletion exist. |
| MCP OAuth and refresh | Interactive OAuth authorization-code flow and refresh-token rotation are not implemented. |
| Cloud skill sync | Durable sync worker exists, but HTTPS receiver endpoint/token must be configured before activation. |
| Third-party config imports | Preference/control exists; imported content remains untrusted and must not bypass ODEI governance. |

## MAC and MAD surfaces

| Capability | Current boundary |
|---|---|
| MAC environment workflow | Environment draft, approval, promotion and rollback client/API paths are present. |
| Provider connection manager | Broader provider onboarding, credential verification, rotation and revocation are not proven end-to-end. |
| Deployment targets | Vercel and other provider integrations are architectural targets; each requires credentials, permissions, quota and environment validation. |
| MAD execution metrics | Metrics and incident listing/transition surfaces are present; live telemetry coverage depends on connected workers and deployment. |
| Incident management | Authenticated incident operations are present; operator authorization is server-enforced. |

## Multimodal

| Capability | Current boundary |
|---|---|
| Image attachment contracts | Strict JPEG/PNG/WebP/GIF metadata and payload validation, size/count limits and owner-scoped quarantine storage are implemented in PR #275. |
| Image scanning and safe decoding | Not implemented in the current attachment foundation. |
| Model-usable image retrieval and dispatch | Not implemented. Quarantined images must not be sent to a model. |
| Chat message attachment binding and browser upload UX | Browser file picker, clipboard paste and drag/drop now upload with separate private-storage consent to the authenticated conversation quarantine API. Removal and cancellation are supported. Attachments are not bound to chat messages or model requests; they remain quarantined. |
| Desktop screenshot capture and annotation | Not implemented. |
| Voice dictation/realtime voice | Not implemented in the current NEXUS repository work. |
| Video, camera and screen sharing | Not implemented. |

## Deployment and release gates

- The NEXUS UI/API code does not prove production readiness. Confirm ODID issuer/client/resource/scopes, provider credentials, worker endpoints, encryption keys, MongoDB indexes/backups, network controls, and health/readiness before production traffic.
- MongoDB must be verified against the intended production dataset and API target before changing traffic.
- Vercel build quota currently blocks the API deployment path; do not treat a GitHub check as a production deployment.
- Keep write-capable tools disabled until authenticated security, crash/restart, approval, one-use consumption, ambiguity and recovery acceptance all pass.
- Keep pull requests draft/unmerged until exact-head CI, platform packaging, independent review and branch-protection requirements pass.

## Current exact-head evidence recorded on 2026-12-19

- PR #259 head `b9af212f0668c4da02b4dbdbec59321638047fe2`: API CI, security scanning and API container build passed. Desktop Release was still running at the time of inspection.
- PR #275 head `397ae38c833460e8044594c5fd27ff4923c6b0ab`: API CI, security scanning, API container build and desktop packaging reported success.
- Both PRs remain draft and unmerged. The Vercel API status reports a build-rate-limit failure.
