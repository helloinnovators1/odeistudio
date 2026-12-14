# NEXUS Chat Panel Operationalisation

## 2026-12-14 implementation and verification update

The current NEXUS candidate is PR #202 on `feat/nexus-real-local-demo-runtime`. It integrates the device-local Ollama chat path for desktop demo/testing, an explicitly bounded six-tool read-only local Agent loop, IndexedDB local conversation recovery, and a visible local Agent tool-activity timeline. Local demo Plan/Debug remain model-response-only and do not grant cloud task/execution permissions.

Authenticated NEXUS task planning uses explicitly selected context files (including an unsaved active editor buffer) with a bounded task-context budget. Desktop authenticated mode can use the fixed Electron workspace bridge for local metadata and reads; browser mode requires the paired companion. Workspace snapshot upload and code execution are separately consent-gated. Optional task-scoped autonomous continuation is bounded to approved profiles and pauses at failure and owner-review boundaries. The local demo Agent does not receive file-write or arbitrary shell capability.

The candidate also integrates durable specialist child workflows for planner, researcher, implementer, reviewer and test-engineer roles, including scoped consent, bounded capabilities, checkpoints, task/snapshot provenance, and review-only patch proposals. Test-engineer children can bind only to an existing owner-requested queued execution run with matching task/snapshot provenance. Reviewer and implementer evidence access is integrated through PR #240, merged into the PR #202 feature branch. PR #202 remains open against protected `main`; none of this is claimed as merged or deployed. Exact-head API CI, Security Scanning, API container build and Linux/Windows/macOS packaging all passed on candidate commit `fa4a263ca4b8cedebca21989c8f49c1a309f74e1`. Live ODID, API/worker hosting, Ollama/device and authenticated production acceptance remain separate gates.


**Verified repository status — 2026-11-23:** Main commit `7178564cf6bc0db4d8e642ca313f13f85def6d2e` includes the ODID Authorization Code + PKCE browser foundation, authenticated organization/project discovery, explicit cloud-model consent, streamed chat and browser cancellation, owner-scoped durable conversations, bounded inspection, durable task planning/approval, persisted patch proposals and owner decisions, signed one-file local-companion apply, and the NEXUS isolated-execution vertical slice (approved profiles, filtered workspace snapshots, durable runs/events/leases, worker integration, cancellation, artifacts and project history). PR #74 (MAC/MAD governance), PR #81 (Vite subpath build correction), PR #83 (production-readiness/host-routing documentation) and PR #85 (explicit multi-file context picker) are merged. PR #85 lets users select up to five individual companion files, uses the unsaved active editor buffer, excludes sensitive paths, enforces 8,000 characters per file and 40,000 aggregate context, propagates cancellation to companion reads, and retains explicit cloud consent. Its exact-head API CI passed all six jobs (108 web unit tests, five Chromium smoke tests, Windows/Ubuntu Python matrix and MongoDB integration); Security Scanning passed all four jobs. Post-merge mainline API CI [45119049000](https://github.com/helloinnovators1/odeistudio/actions/runs/45119049000) and Security Scanning [45119048998](https://github.com/helloinnovators1/odeistudio/actions/runs/45119048998) passed all four jobs.

Context selection is not repository indexing: whole-repository exact/semantic/symbol/dependency retrieval remains unimplemented. Patch proposals can represent multiple files, and the paired companion supports multi-file apply through a private SQLite write-ahead journal, bounded before-images, hash-guarded rollback and startup recovery. Cross-platform fault-injected crash/restart acceptance and recovery-receipt verification remain open. Task approval remains separate from execution. The execution vertical slice exists, but the fully integrated model-controlled terminal/tool loop and automatic test-and-repair cycle are not complete. Real ODID issuer/client/callback/scopes/audience/JWKS/CORS, production database/key management, concrete secret/provider adapters, hardened worker fleet, authenticated browser accessibility/visual regression, physical Windows 10 build 18362.1256 acceptance and staging/production drills remain external gates. Issues #63 and #64 remain open. No production deployment is claimed.
## 1. Product responsibility

NEXUS Chat is the conversational control plane for a selected Studio project. It accepts developer intent, establishes trusted project context, explains what it can do, routes eligible requests to approved capabilities, and reports evidence-backed outcomes.

It is not itself an authorization boundary. Every server operation must independently authenticate the caller, resolve active organization and project membership, enforce capability policy, and audit sensitive decisions. UI state, client-supplied role claims, project paths and model-generated instructions are never authorization evidence.

## 2. Operational modes

| Mode | User experience | Permitted effects |
|---|---|---|
| Explain | Ask questions, discuss architecture, explain selected code | Project-scoped model response |
| Inspect | Ask NEXUS to inspect selected files | Read/list/literal-search only within explicitly attached, bounded excerpts |
| Plan | Ask for an implementation or remediation plan | Create tenant/project-scoped plan and task records; approval records intent but does not execute |
| Propose | Request code changes | Create persisted, reviewable patch proposals with hashes and diffs |
| Apply | Approve a reviewed proposal | Multi-file signed, challenge-bound companion apply with durable write-ahead journal, before-images and hash-guarded recovery; cross-platform crash/restart acceptance remains open |
| Execute | Run an approved task against an immutable filtered workspace snapshot | Implemented vertical slice: server-approved profile, separate upload/execution consent, durable run lifecycle, worker/sandbox integration, cancellation and bounded artifacts; production hardened worker acceptance remains open |
| Delegate | Assign scoped work to specialist child agents | Partial: planner, researcher, implementer, reviewer and test-engineer child workflows, scoped consent/capabilities, task/snapshot provenance, checkpoints and auditable lifecycle are implemented on PR #202; live worker fleet, complete background scheduling/operations, production cancellation/recovery drills and deployment acceptance remain open |

Apply is shown only for an approved proposal when the paired companion advertises the apply capability. Multi-file writes use the companion's durable transaction journal and require fresh owner approval plus a challenge-bound local apply. Execute is available only through the approved task/profile flow and requires explicit workspace-upload and code-execution consent; optional task-scoped autonomous continuation is bounded to verified no-change steps and pauses for review whenever worker changes exist. Production use remains gated on hardened worker infrastructure and cross-platform recovery acceptance. Delegate is available for the implemented scoped specialist-child roles in authenticated candidate environments; do not imply that a production background-agent fleet or complete operational lifecycle is accepted until its deployment and recovery gates pass. Real ODID/API/model configuration and local Windows 10 build 18362 acceptance remain external gates.

## 3. Request lifecycle

1. **Compose:** collect a non-empty user message and explicit attachments/references.
2. **Bind identity:** obtain a short-lived access token through the approved ODID public-client authorization-code-with-PKCE flow. Keep access tokens and any provider-issued refresh token in memory only; refresh before expiry when supported and accept token rotation. Never accept pasted bearer tokens or put tokens in local storage, URLs, logs or analytics.
3. **Bind project:** resolve the active organization and project through trusted membership/project APIs. The API rechecks authorization on every request.
4. **Consent:** disclose that the message and selected excerpts will be sent to the configured cloud model. Consent is affirmative, scoped to the request/session policy, revocable, and never inferred from connecting the local companion.
5. **Build context:** attach only explicitly selected, bounded, authorized excerpts. Do not silently upload the entire workspace. Redact secrets before provider submission; treat conversation history and file contents as untrusted data.
6. **Submit:** send the project-scoped request over HTTPS with bearer authorization, bounded payload, request correlation ID, no cookies, no caching and redirects disabled.
7. **Process:** API validates token profile, tenant membership, project membership, consent, limits and audit availability before invoking the model. Model output is untrusted and cannot grant permissions.
8. **Deliver:** stream typed events where supported; distinguish queued, started, text delta, tool activity, approval required, completed, failed and cancelled. A transport interruption must not be displayed as success.
9. **Persist:** save conversations in MongoDB under verified issuer/subject, organization and project scope, with bounded message count/content and optimistic versions. Audit metadata excludes prompts and source text. Production retention, export/deletion policy, backup/recovery and encryption-at-rest configuration still require deployment verification.
10. **Close the loop:** show the response, attached-file provenance, proposed actions and owner decisions. For Apply, require an approved one-file proposal, a fresh companion challenge and signed capability; report the companion's result and durability flag. Never claim rollback, test execution or deployment occurred unless a corresponding service actually succeeds.

## 4. Chat panel interaction contract

### Header
- NEXUS identity and current mode.
- Active organization/project identity (or an explicit “not connected” state).
- Model/provider indicator only when known from the server.
- Connection status and close control.

### Conversation body
- Distinguish user, assistant, system status and tool activity visually and accessibly.
- Render Markdown safely; do not execute HTML or model-supplied scripts.
- Show selected file references and context provenance.
- Show request lifecycle and timestamps.
- Support retry only for safe idempotent requests; use idempotency keys for task/proposal creation.
- Preserve partial stream state and show interruption/cancellation distinctly.
- Provide accessible live announcements without announcing every token.

### Composer
- Multiline input, send, stop/cancel, retry, clear-session and attachment/reference affordances.
- Enter sends; Shift+Enter inserts a newline. Respect IME composition.
- Disable duplicate submissions while a request is active.
- Show remaining context budget and explain rejected oversized input.
- Consent is visible before any cloud transmission; no prechecked consent.
- Composer remains disabled until trusted identity and active project context are established.

### Context controls
- Attach active editor selection, active file or explicitly selected files only after user action.
- Display each attached path and size; allow removal before send.
- Never interpret a local companion pairing token as an API identity token.
- Never send a full workspace scan or hidden files by default.

### Activity and action cards
- Tool name, purpose, bounded inputs/outputs, start/end state and correlation ID.
- Approval cards must show exact affected files/commands, risk, expected effects and rollback availability.
- Approval is a separate authenticated API operation; a natural-language “yes” must be bound to a specific proposal/version and cannot approve a different action.
- Show test command, environment, exit status and captured summary for execution results.

## 5. Capability and security boundaries

- **Identity:** approved ODID issuer, discovery metadata, authorization endpoint, token endpoint, registered public client ID, exact redirect URI, supported scopes/audience, access-token profile, expiry/refresh/revocation behavior, and API JWKS/issuer/audience configuration are deployment prerequisites. Do not invent these values.
- **Authorization:** tenant and project checks are server-side and repeated for every chat, context, task, proposal, event, approval and execution request.
- **Cloud consent:** required before sending prompts or source excerpts to a cloud provider. Companion pairing is not cloud consent.
- **Data minimization:** default to no workspace context; send only selected bounded excerpts. No credentials, environment files, private keys or ignored sensitive paths.
- **Prompt injection:** user content, history, repository files, tool output and model output are untrusted. System policy is not overridable by repository content.
- **Tool policy:** expose a typed allowlist with per-tool schemas, path scoping, timeouts, output caps, rate limits and audit events. No arbitrary function names from model output.
- **Writes:** no browser-side direct filesystem writes. The merged companion apply path performs one-file Windows handle-relative/POSIX descriptor-relative atomic replacement with reparse/symlink protections, live base-hash verification, signed short-lived capability, one-use challenge and audit. Multi-file atomicity, durable rollback/recovery and local Windows 10 build 18362 acceptance are not implemented.
- **Execution:** no shell in the browser or API process. Use isolated workers with resource, network, filesystem, process and time policies.
- **Persistence:** no plaintext prompts, source code, diffs, access tokens or provider secrets in audit metadata. Conversation persistence requires encryption/key management, tenant-scoped access, retention and deletion semantics.
- **Observability:** correlate requests and events without logging sensitive content. Redact secrets from errors and traces.
- **Abuse controls:** request quotas, per-user/project concurrency limits, provider cost budgets, cancellation and backpressure.

## 6. API and event contracts

The existing JSON endpoint remains available:

`POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/chat`

A separate SSE endpoint streams incremental assistant output and lifecycle events:

`POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/chat/stream`

The bounded read-only attached-excerpt tool mode is separate:

`POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/chat/inspect`

It permits only strict list/read/literal-search tools over one to five excerpts explicitly attached by the user. It does not expose arbitrary workspace roots, local file handles, writes, shell or network tools.

Conversation endpoints create/list/read/append/delete durable records scoped to organization, project and verified issuer/subject. Writes use optimistic versions and bounded history. Client-supplied IDs are lookups only and never prove ownership.

Patch proposal APIs persist bounded proposals and diffs; project owners can approve/reject a specific version. The apply-capability endpoint issues a short-lived Ed25519 capability only for an approved proposal and fresh companion challenge. The local companion independently verifies the signature, issuer/audience/expiry, proposal/workspace/content binding, pairing session and one-use challenge before applying one file. API approval does not itself mutate a local file.

SSE events include request/message lifecycle, incremental deltas, activity, completion, failure and cancellation. Event parsing is bounded and rejects malformed or oversized events. Browser cancellation stops waiting and requests server cancellation; upstream provider cancellation is best-effort and must not be represented as guaranteed.

## 7. Persistence model — implemented foundation, production gates remain

Implemented MongoDB conversation records include:
- Opaque conversation ID, organization/project scope and owner issuer/subject.
- Ordered user/assistant messages, bounded message count and aggregate UTF-8 content.
- Optimistic version checks for append/delete and metadata-only list responses.
- Secret redaction before persisted titles/messages and audit events for lifecycle operations.
- Tenant/project/owner filters on every conversation lookup.

Patch proposals are separately persisted with proposal ID, owner, project, version, base/result hashes, proposed replacement content and unified diff. Owner decisions record the deciding identity, decision time and proposal version. Local patch application uses a short-lived signed capability; the local companion remains the authority for actual file mutation.

Production still requires an explicit retention/deletion/export policy, verified database encryption-at-rest and managed-key configuration, backup/restore tests, operational monitoring and incident recovery. Audit events must never contain prompts, full source content, diffs, bearer tokens or signing secrets. Do not infer production durability from a successful CI MongoDB replica-set test.

## 8. Delivery sequence and acceptance gates

The current NEXUS work is split across two dependent, unmerged draft pull requests. Branch implementation and CI evidence below must not be described as functionality already shipped on `main`.

### Gate 0 — external production prerequisites (open)
- Configure and verify the real ODID public client, issuer/discovery, exact redirect URI, scopes/resource, API issuer/audience/JWKS/client allowlist, token refresh/revocation and exact HTTPS CORS origins.
- Provision a production MongoDB replica set and verify encryption-at-rest, managed keys, retention/deletion/export, backup and restore.
- Select and deploy a dedicated ODEI API and worker host; configure server-side model credentials, digest-pinned execution profiles and capability-to-profile mappings. The static Vercel frontend is not the API or worker.
- Install and validate the local companion on the target Windows 10 build 18362 device, and perform real browser-to-companion staging tests.
- Run live Ollama and cloud-provider acceptance against the intended deployment.

### Gate 1 — local and authenticated chat (implementation in PR #202; external acceptance open)
- Device-local Ollama model discovery and chat, bounded read-only local Agent tools, local Agent activity events, local IndexedDB conversation persistence and reload recovery are implemented in PR #202.
- Authenticated cloud chat, project-scoped durable conversation history, explicit consent, and authenticated local-Ollama Agent proposal handoff are implemented across the current PR #202/#208 branch stack.
- Exact-head API CI, security scans, API container build and Linux/Windows/macOS packaging passed for the current PR #202 head. PR #202 remains draft and unmerged.
- Live Ollama, real ODID staging, Windows 10 build 18362 device validation, production provider and deployment acceptance remain open.

### Gate 2 — structured plans, approvals and execution orchestration (implementation in PR #208; external acceptance open)
- Structured dependency-aware plan steps, measurable acceptance criteria, server-owned capability routing, project-owner approval, task versioning and stable idempotency are implemented.
- The authenticated Chat Panel can dispatch the server-selected next ready step. Workspace upload and code execution remain separate explicit consents; a filtered immutable snapshot is created for each dispatch.
- The standalone worker reconciles completed runs against tenant-scoped GridFS artifacts, verifies supported test/build/lint criteria, persists a durable task report and atomically transitions task/step state.
- Task-scoped continuation is persisted and project-owner controlled. It only dispatches supported no-change steps after artifact-backed verification, with fresh immutable snapshots. Failures, unsupported criteria and workspace changes stop continuation.
- The PR #208 authenticated ODID/NEXUS browser journey, Python matrix, MongoDB integration, production smoke, API container build, CodeQL, secret scanning, dependency audits and Linux/Windows/macOS packaging passed on commit `ff3930f1cfbd516e94e75bae5a62f314e3777ea6`. PR #208 remains draft, unmerged and based on PR #202.

### Gate 3 — review-only changes, companion apply and repair (implementation in PR #208; recovery acceptance open)
- Local Ollama Agent can create a consent-gated, authenticated, review-only proposal for bounded edits to existing files; the local model cannot write files, run commands or apply changes.
- Completed worker changes can be captured as a tenant/task/run/snapshot-bound review-only proposal. Model repair proposals and worker diffs retain distinct provenance.
- Owner approval, fresh companion challenge, live base-hash verification and journaled companion application remain separate authority gates. A repair retry consumes budget only when a reviewed/applied change is re-armed; the retry uses a fresh immutable snapshot.
- The companion includes a durable SQLite write-ahead journal, bounded before-images, workspace leases and hash-guarded startup recovery. Fault-injected crash/restart acceptance and explicit recovery-receipt verification across supported Windows/macOS/Linux environments remain open.

### Gate 4 — full autonomous coding-agent parity (partially implemented; not complete)
- Implemented: local read-only Agent tools, authenticated review-only proposal tool, cloud task planning, structured dependency orchestration, approved-profile worker execution, artifact-backed verification, bounded repair handoff and consent-gated no-change continuation.
- Still open: a general model-directed coding loop that can coordinate typed repository/terminal/browser/Git tools, safely edit source through reviewable diffs, preserve work across multiple steps, run tests/builds, diagnose failures, propose/apply reviewed repairs and repeat verification as one coherent durable workflow.
- Whole-repository background indexing with semantic/symbol/dependency retrieval and automatic citations remains incomplete. Current repository search/context capabilities must not be presented as complete whole-repository indexing.
- Specialist subagents, independent worktrees, parallel task delegation, background-agent lifecycle, NEXUS CLI and full Agents Window integration remain incomplete.
- Live stdout/stderr streaming and interactive terminal steering are not implemented as a complete NEXUS workflow; durable event history and post-run artifact retrieval are not equivalent to live streaming.
- Acceptance requires every tool invocation to be typed, allowlisted, server-authorized, scoped, audited, cancellable, recoverable and attributable; model output must never supply executable commands or bypass approval.

### Gate 5 — production isolation and operational acceptance (open)
- The execution vertical slice and deterministic sandbox adapter tests do not establish a production-grade hostile-code boundary.
- Deploy a hardened worker fleet with digest-pinned profiles, resource/network/filesystem/process limits, cancellation cleanup, tenant isolation, monitoring and incident recovery.
- Complete production-equivalent escape, exfiltration, resource-exhaustion, cross-project access, concurrency, lease-expiry and crash/restart drills.
- Verify production secrets/KMS, database backups/restores, retention/deletion, provider terms, audit integrity, cost limits and rollback procedures.

## 9. Current repository evidence

### Merged on main
- ODID Authorization Code + PKCE browser foundation, server-authorized organization/project selection, explicit cloud consent, streaming chat, durable owner/tenant/project-scoped conversations and bounded attached-excerpt inspection.
- Persisted patch proposals and owner decisions, signed challenge-bound companion apply foundations, approved-profile execution vertical slice, durable runs/events/leases, cancellation and bounded artifacts.
- These mainline capabilities do not imply that the newer local Ollama runtime or structured NEXUS worker-supervisor integration has shipped.

### Implemented and CI-verified on draft PR #202 (not merged)
- Real device-local Ollama chat and bounded read-only Agent tools; constrained Electron IPC transport; local conversation IndexedDB persistence and reload recovery; explicit workspace context; local activity timeline.
- Exact-head API CI, security scans, API container build and Linux/Windows/macOS packaging passed. Live Ollama and Windows 10 build 18362 acceptance remain outstanding.

### Implemented and CI-verified on draft PR #208 (not merged; depends on PR #202)
- Structured dependency-aware plans and typed capabilities; server-selected digest-pinned profile routing; atomic task/step/run reconciliation; durable artifact-backed verification reports; bounded repair accounting and retry; process-isolated MongoDB worker-supervisor recovery tests.
- Worker-side continuation after successful no-change verification with fresh snapshots and owner consent; local Ollama proposal handoff; worker-diff proposal handoff; authenticated browser acceptance of ODID, project context, local Agent proposal, plan approval and execution dispatch.
- Exact-head API CI, MongoDB integration, production smoke, API container build, CodeQL, secret scanning, dependency audits and Linux/Windows/macOS packaging passed for commit `ff3930f1cfbd516e94e75bae5a62f314e3777ea6`.
- These tests include deterministic mocked providers and sandbox adapters. They do not replace live-provider, target-device, production-worker or production-deployment acceptance.

### Not implemented or not verified
- General model-directed, multi-step coding loop with integrated typed terminal/build/test/browser/Git tools and live output streaming.
- Whole-repository background indexing, semantic/symbol/dependency retrieval and automatic source citations.
- Specialist/background agents, parallel worktrees, delegated task orchestration, NEXUS CLI and full Agents Window integration.
- Cross-platform fault-injected companion crash/restart drills and verified recovery receipts.
- Real ODID issuer/JWKS staging, live Ollama, cloud-provider staging and Windows 10 build 18362 target-device acceptance.
- Production API/worker deployment, hardened OCI isolation, production MongoDB/KMS/secrets, retention/restore, monitoring and operational rollback drills.

No local tests or build were run on the user's Windows machine in this hosted repository session. GitHub Actions verify only the exact source commit and test environment. Mocked provider journeys, deterministic sandbox adapters and CI MongoDB replica-set tests are not proof of live provider, target-device or production infrastructure acceptance.

## Historical implementation notes

The dated milestone entries below are retained as an audit trail of earlier development snapshots. Their point-in-time statements such as “not implemented”, “in review” or “composer disabled” are superseded by the current verified repository evidence in sections 1–9 above. Use the current status and acceptance gates above as the source of truth.

## Delivered interactive read-only chat slice — 2026-11-21

The current web implementation now includes:
- ODID authorization-code + PKCE sign-in and callback handling through the provider-neutral client.
- In-memory access-token lifecycle with expiry clearing and UI sign-out. No bearer token is stored in localStorage, sessionStorage, cookies or URL parameters.
- User-entered organization ID and server-authorized project selection. Organization discovery is not yet available.
- Active-file excerpt attachment only after an explicit checkbox selection; no automatic full-workspace upload.
- An unchecked, per-request cloud-model consent checkbox. Sending is disabled until consent, a selected project and a non-empty bounded message exist.
- A working synchronous send/response transcript, Enter-to-send, Shift+Enter, request abort and session-only history.
- Strict browser CORS allowlist configuration through `CORS_ALLOWED_ORIGINS`; origins must be explicit HTTPS origins, with HTTP allowed only for loopback development.

This slice still uses the existing JSON chat endpoint. It does not stream, persist conversations, invoke repository tools, generate or apply patches, execute commands/tests, or orchestrate agents. The backend remains read-only and stateless. The user must provide approved environment-specific public ODID values and the API owner must configure matching issuer/audience/JWKS/client allowlist, MongoDB, model credentials and exact CORS origins. Do not enable production use until an actual ODID staging/browser end-to-end test passes.


### Organization discovery delivered — 2026-11-21

- Added authenticated `GET /api/v1/organizations` to discover only active organization memberships for the verified identity. The response is bounded to 100, malformed/duplicate membership data fails closed, and returned membership reads are audited.
- Added a typed browser transport and organization selector. The user now selects from server-discovered memberships rather than manually typing an organization ID. Project selection remains a separate server-authorized step.


## Durable NEXUS conversations — implementation in review (2026-11-21)

Feature branch: `feat/nexus-durable-conversations`. This increment is not merged or production-deployed.

- Added MongoDB-backed conversation records keyed by conversation ID and scoped to organization, project, verified identity issuer and subject.
- Added authenticated create/list/read/append/delete endpoints. Every endpoint rechecks active organization membership and project access. A conversation is visible only to its creating identity, even among project members.
- Conversation writes use optimistic version checks; message count is capped at 200 and aggregate UTF-8 content at 1 MB. Conversation lists return metadata summaries rather than full transcripts.
- Added secret redaction before conversation titles and messages are persisted. Audit events cover create/list/read/append/delete and chat request outcomes without logging prompts or source contents.
- The chat endpoint now loads history from the authorized conversation, appends the user's turn and persists the assistant response. The provider receives only the latest bounded 19 persisted turns plus the new turn and explicitly selected workspace excerpts. Existing stateless compatibility remains available when no conversation ID is supplied.
- The Studio loads the most recent saved conversation when a project is selected, supports switching histories, starting a new conversation and deleting a saved conversation.
- MongoDB indexes are initialized by the API lifespan. Durable storage requires a configured MongoDB deployment; encryption-at-rest is a database/hosting configuration requirement and has not been verified here.
- Automated tests have been added for owner/tenant isolation, optimistic versions, create/list/read/append/delete, durable chat turns, browser transport and the audit `started` lifecycle. They are not yet verified on this branch until CI completes.

Not included in this increment: SSE/token streaming, guaranteed provider cancellation, tool invocation, chat-generated patch proposals, patch approval/application/rollback, isolated terminal/test execution, agent orchestration or production ODID/Mongo/model deployment configuration.


## NEXUS SSE streaming increment — in review (2026-11-21)

Feature branch: `feat/nexus-streaming-chat`. This increment is not merged or deployed.

- Added authenticated `POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/chat/stream` requiring explicit cloud-model consent and a server-owned conversation ID.
- Streams Responses API text deltas over Server-Sent Events. The API persists the user turn before generation and the assistant turn only after successful stream completion, using optimistic conversation versions.
- Added incremental credential redaction that withholds incomplete secret-like values across provider event boundaries before any text delta is sent to the browser.
- Emits `status`, `delta`, `error` and `done` events; disables response caching and proxy buffering.
- Connected the browser panel to incremental SSE parsing and rendering. The existing Stop control aborts the browser request; provider cancellation is best-effort because the synchronous SDK worker can only stop when its stream iterator yields or closes.
- Provider streaming uses `store=False`, no tools and the existing bounded/redacted context. The panel continues to require explicit per-message cloud consent.
- Added server streaming/redaction, route persistence, and browser SSE transport tests. CI on the exact feature head is required before merge.

Still outstanding: durable transactional audit coupling for every conversation mutation, guaranteed provider-side cancellation, encrypted-at-rest/retention configuration verification, repository tool invocation, task-planning UI, persistent patch proposals, approval/application/rollback, isolated command/test execution, agent orchestration and production staging E2E.



## NEXUS streaming and interactive panel increment — 2026-11-21

Feature branch: `feat/nexus-streaming-chat`. This increment is not merged or deployed until its exact-head CI and review gates pass.

- Added a separate authenticated `POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/chat/stream` endpoint using Server-Sent Events. The existing JSON chat endpoint remains unchanged for compatibility.
- The stream uses the Responses API streaming context with provider-side storage disabled, no tools, no command execution and explicit cloud-model consent. Events include a generation status, incremental text deltas, a terminal completion event, and a safe error event; a keep-alive comment is emitted during idle periods.
- Streamed output is incrementally secret-redacted before any delta is sent to the browser. The redactor retains incomplete credential-like values across provider event boundaries and handles known API tokens, bearer values, JWT-like tokens, private-key blocks, credential assignments and credential-bearing MongoDB URIs. This is defense-in-depth, not a guarantee of detecting every secret format.
- The endpoint reloads the owner-scoped server transcript, appends only the submitted user turn with optimistic versioning, and persists the assistant turn only after provider completion. Completion confirms the conversation ID and persisted state. The browser validates the stream contract and enforces event/output bounds.
- The Studio panel uses the streaming transport, incrementally renders NEXUS deltas, provides a Stop control, preserves saved conversation history, and removes partial assistant output when a stream fails or is cancelled. Cancellation stops delivery and signals the worker; interruption of an in-flight provider network read is best-effort and must not be represented as guaranteed upstream cancellation.
- Added API streaming tests, incremental secret-redaction tests, browser SSE parsing tests, CRLF framing and oversized-event tests. The conversation-store UTF-8 byte-budget aggregation expression was corrected to reference the MongoDB map variable properly and is covered by the replica-set integration test.
- Remaining prerequisites: approved ODID issuer/client/redirect/resource/scope values, real ODID staging verification, production API/Mongo/model configuration, encryption-at-rest/retention/backup controls and deployment. No production credentials are in source and none should be pasted into chat.

This increment does not implement chat-triggered repository tools, patch creation/review/application/rollback, terminal/test execution, agent orchestration, cloud/background agents or MAC/MAD operations. The current chat agent remains read-only.


## Task planning and approval controls — implementation in review (2026-11-21)

- The chat composer exposes a separate **Plan task** action. It submits the draft as a task goal through the existing tenant/project-authorized task API.
- Planning requires the same unchecked-by-default per-request cloud-model consent as chat. An active-file excerpt is included only when the user explicitly selects the attachment checkbox.
- The panel displays the persisted plan, task status, task ID and version, and provides project-owner approval and cancellation controls.
- The API remains authoritative for approval. Only the project owner may approve; client-side visibility is not authorization.
- **Approval is not execution.** The current task approval endpoint records intent and does not write files, apply patches, run commands or launch agents.
- This UI increment is on `feat/nexus-task-planning-ui-main`, not merged until CI passes.


## NEXUS attached-excerpt tool inspection — 2026-11-21

Feature branch: `feat/nexus-chat-selected-file-tools`. This is a limited read-only tool increment, not whole-repository agent access.

- Added `SelectedExcerptTools` with three strict function schemas: list attached excerpts, read one attached excerpt, and literal search across attached excerpts.
- Tool scope is constructed from the file excerpts explicitly attached by the user to that message. It has no workspace ID, no arbitrary root, no local companion handle and no path outside the submitted excerpt map. Unknown paths and unregistered tool names fail closed.
- The authenticated `/nexus/chat/inspect` endpoint rechecks organization/project authorization, loads owner-scoped saved history, appends the user turn with optimistic versioning, runs the bounded read-only Responses tool loop, persists the assistant answer and audits the tool-call count without storing source text or prompt content in audit metadata.
- The browser exposes a separate unchecked opt-in for read-only tools, shown only after the user attaches the active file excerpt. The default streamed chat remains unchanged. The UI states that the model can inspect only the attached excerpt.
- Tool names and count are validated by the browser. No tool can edit, create, delete, execute commands, install packages, deploy, access network resources or read unselected files.
- The existing agent runtime now replays a bounded saved conversation context and returns the names of invoked tools.
- Added API tests for safe attached-file listing/reading, secret redaction, rejected paths, owner-scoped persistence and audit metadata; added browser transport contract tests and agent-history tests.

Limitations: this does not expose the whole workspace or the existing OS-handle registry to the API. It is not a replacement for a securely paired project-wide tool bridge. No patch proposals, approval, file application, rollback, terminal/test execution, agent orchestration or cloud/background agents are enabled. The synchronous inspection request cannot guarantee cancellation of a provider operation already running on the server.




## Persistent NEXUS patch review — 2026-11-21

Feature branch: `feat/nexus-persistent-patch-review`. The review API is implemented in this branch but is not merged or production-deployed.

- Added tenant/project-scoped MongoDB patch proposal storage with creator identity, title, per-file operation, base/result SHA-256 hashes, redacted replacement content, redacted unified diff, status, optimistic version and decision metadata.
- Proposal creation revalidates the supplied base snapshot and expected hashes using the existing bounded patch builder. Paths use the existing sensitive-path and Windows-reserved-name checks; new file proposals are limited to workspace-root paths until nested directory creation is supported.
- Active project members can create proposals; only the project owner can approve or reject. Creators can read their own proposals; project owners can review proposals for the project.
- Every create/list/read/decision action is audited without recording source text, replacement content, prompts or diffs. Secrets are redacted before persistent storage.
- Approve/reject use expected-version compare-and-set. Approval records a decision only; API responses explicitly return `application_enabled=false`.

Important boundary: this does not apply any changes to a local workspace. Local application still requires a verified, short-lived, single-use approval capability that the loopback companion can independently validate, plus fresh base-hash checks and an atomic write/rollback implementation. Those safeguards are not implemented, so the Studio remains read-only.


## Chat-generated patch proposals and owner review — in review (2026-11-21)

The attached-file inspection flow now supports a separate review-only change proposal tool. When the user explicitly enables attached-file inspection and asks NEXUS to modify that file, the model may call `propose_attached_file_change`. The tool can target only the explicitly attached path, enforces per-file and aggregate bounds, redacts secrets, and captures the replacement in memory. It does not write the file.

The authenticated inspection route computes the base SHA-256 from the submitted base snapshot, validates the replacement through the patch proposal validator, persists the review record under the authenticated organization/project/author, and audits proposal creation. The panel loads the saved diff and exposes owner-only approve/reject actions with optimistic version checks.

**Approval is not application.** The proposal API and UI keep `application_enabled=false`; no file writes or shell commands occur. Applying an approved proposal still requires a separately designed single-use capability, independent local companion verification, fresh handle-relative base hash checks, safe atomic writes, rollback and recovery tests. This increment is in review and has not been merged or deployed.


## Approved one-file local application — in review (2026-11-21)

- The chat review card now exposes **Apply approved patch to selected folder** only when the server identifies the signed-in user as project owner, the proposal is approved, exactly one file is included, and the paired local companion advertises `patch:apply`.
- The browser obtains a fresh one-use challenge from the paired companion, requests an Ed25519 capability from the authenticated API for the exact approved proposal version and selected local workspace, then sends the capability and exact file operation back to that companion.
- The companion binds the challenge to the current pairing-session token and workspace, consumes it once, independently validates the issuer/audience/key ID/expiry/resource claims/patch digest/challenge, and rejects capability replay. Companion restart clears outstanding challenges.
- The companion rechecks the current base hash and uses a handle-relative atomic one-file operation. The Studio reloads the file and Explorer after success. When the companion has no pinned public key configuration, it stays read-only and does not advertise `patch:apply`.
- Multi-file proposals remain reviewable but are not applicable through this first release. Durable rollback/recovery, multi-file transactions, shell/test execution and Windows 10 build 18362 validation remain outstanding. The code is in PR #24 and is not merged or deployed; signed capability issuance was merged separately in PR #22.

## NEXUS plan-step execution and artifact reconciliation — in review (2026-12-11)

Implementation branch: `feat/nexus-plan-step-orchestrator`, tracked by PR #208. This work is not merged or production-deployed.

- Structured plan steps carry server-validated capability IDs. The authenticated execution API resolves each capability through the deployment-owned capability/profile map; the browser cannot select a different profile for a structured plan step.
- The existing approved execution-run queue atomically binds the plan step to the task, immutable snapshot, execution run ID and idempotency key. The existing worker lease and recovery machinery remains the only command-execution path.
- The worker now runs a bounded reconciliation pass. It locates validating steps, verifies tenant/project/task/step/idempotency correlation with the completed run, retrieves the stored GridFS artifact, and consumes the actual stdout/stderr plus exit/timeout/truncation metadata.
- Passing machine-checkable test/build/lint criteria are stored with artifact references. A task whose steps all pass advances to review-ready. A failed or unsupported criterion is not guessed successful; it is recorded as failed and the task enters the existing bounded repair state.
- The Chat Panel can dispatch the next dependency-ready step without choosing a profile, refreshes task state after worker completion, and exposes the explicit bounded-retry endpoint for failed steps. Upload and execution consent remain explicit for each dispatch.
- Repair-budget consumption, step re-arming, version increment, lifecycle event and audit record are committed together. Repository context, task text and indexed excerpts are redacted at the cloud-planning boundary.

Current limits:
- Automatic acceptance is intentionally narrow. Test steps require a recognized passing test summary; build/lint steps require a successful exit from their deployment-owned profile and matching criteria. Workspace-inspection and repository-review criteria still need dedicated human-review/verifier handling and are not auto-accepted.
- Task-scoped continuation consent is persisted by a project-owner-only API operation. The MongoDB transaction binds the grant/revocation to the task version, records a lifecycle event and audit record, and the task response exposes the enabled state and consent timestamps. The grant requires separate explicit workspace-upload and code-execution consent, and is accepted only for an approved/executing/repairing structured task. It is revoked at REVIEW_READY, repair/failure, cancellation and terminal task outcomes, including worker-originated state transitions. The Chat Panel restores the saved consent state and sends explicit grant/revocation requests.
- The standalone worker now performs browser-independent continuation. It dispatches only server-selected dependency-ready local checks (`tests.run`, `build.run`, `lint.run`) after artifact-backed verification, and only when the prior run's stored workspace-change artifact proves the workspace is unchanged and bound to the exact snapshot digest, output is complete/successful, run and snapshot provenance match the tenant/task, the deployment-owned capability maps to an approved profile, and the durable project-owner grant plus both consent flags remain active. The worker deployment must populate `EXECUTION_PROFILES_JSON` with digest-pinned profiles and `NEXUS_CAPABILITY_PROFILES_JSON` with the `tests.run`, `build.run`, and/or `lint.run` mappings; absent mappings fail closed. Repository publication and human-review capabilities are deliberately excluded from background continuation and require a separate owner-controlled dispatch. The worker revalidates the archive manifest and copies the exact unchanged archive into a new immutable snapshot record for the next run; it never guesses or reuses a stale snapshot after workspace changes. Task-version CAS, stable step idempotency, and atomic run/task enqueue prevent duplicate dispatch. The worker also scans persisted READY tasks on startup, recovering the crash window between successful verification and next-run enqueue.
- Any failed/unsupported verification, changed/redacted/unavailable diff, missing artifact/snapshot, stale owner grant, or exhausted attempt budget stops automatic dispatch. Changes require a review-only proposal, owner approval, local companion apply, and a new snapshot from the companion before the task can be re-armed. The worker does not auto-apply patches or infer new workspace content. A live MongoDB worker-restart acceptance test covers resuming an owner-consented READY step and creating a fresh immutable snapshot; exact-head CI is still required before this behavior is considered verified.
- The worker's profiles are fixed deployment-owned commands. This does not yet provide a general model-directed coding loop that edits files, persists workspace diffs between steps, repairs source code, reruns tests and creates a final patch without user intervention.
- Windows 10 build 18362, live Ollama, authenticated cloud Agent, full restart/fault-injection acceptance and production deployment remain outstanding.

Do not describe NEXUS as a fully autonomous coding agent until the remaining limits above are implemented and the end-to-end acceptance suite passes.

### Crash-safe artifact reconciliation follow-up

The supervisor's previous two-transaction sequence (step verification followed by task-state transition) left a crash window: a step could become FAILED while the parent task remained EXECUTING, or all steps could become SUCCEEDED while the task never reached REVIEW_READY. The supervisor queried only VALIDATING steps, so those intermediate states could become stranded.

The task store now supports an optional parent-task outcome in the same transaction as a step transition. The supervisor uses this path to commit:
- the step's verified criteria, artifact references and diagnostic;
- the parent task's transition to REPAIRING when acceptance fails, or REVIEW_READY when every step passes;
- one versioned lifecycle event and the audit record.

The event is emitted at the final committed task version. This removes the step/task crash window for supervisor reconciliation. A dedicated persistence test covers the successful atomic REVIEW_READY transition; existing supervisor tests cover success and failed acceptance. CI is pending for this follow-up.

### Durable task-level verification report and artifact access

The final verified plan step now creates a typed `TaskFinalReport` containing:
- outcome, bounded summary and UTC generation timestamp;
- each plan step's identity, status, attempt count, verified criteria, diagnostic summary and execution-run correlation;
- deduplicated artifact evidence references and unresolved criteria.

The report is persisted in the same MongoDB transaction as the final step transition to `REVIEW_READY`, is round-tripped by the task store, and is returned by the task API. The NEXUS Chat Panel validates and renders the report and can retrieve the underlying stored stdout/stderr artifacts through the existing tenant-authorized execution-artifact endpoint.

This report is a durable record of the configured checks that passed; it is not a claim that every possible semantic acceptance criterion has been independently verified. Unsupported criteria continue to fail closed and require review/repair. CI is pending for this change.

### Repair-budget accounting correction

Review-only repair proposal generation no longer consumes a task repair iteration. The proposal endpoint checks the durable task counter and records an audited proposal-context read; the counter is incremented exactly once, atomically with failed-step re-arming after the owner reviews/applies the proposed change. The task API exposes the applied-attempt count, and the Chat Panel distinguishes a proposed attempt from an applied retry. This prevents one repair cycle from consuming two of the three allowed iterations.

Terminal outcomes are also captured: task-store failure, cancellation and approval-expiry transitions persist a final report with verified versus unresolved criteria. Execution-run cancellation paths use the same report builder so cancelling through an active/queued run does not bypass the durable task report. A `REVIEW_READY` task cannot silently re-enter execution with already-succeeded steps; a new approved task/plan is required for another execution cycle, preserving the report as the final evidence for that reviewed attempt.

When either the task-wide applied-repair budget or the per-step execution-attempt ceiling is exhausted, a subsequent failed worker result transitions the task to `FAILED` and persists its terminal report in the same transaction. This avoids leaving an un-retryable task stranded in `REPAIRING`.

The per-step execution ceiling is four total runs: the initial execution plus up to three owner-approved repair retries. The task-wide repair counter is charged once at each re-arm; worker lease retries remain a separate bounded counter.

The production execution route now consumes the orchestrator's `next_ready_step` selector and `step_idempotency_key` helper. It rejects a caller-selected ready step when an earlier dependency-ready step is the server-selected next step, while preserving idempotent replay for a step already running. Default dispatch remains one step at a time. Optional task-scoped autonomous plan consent enables verified no-change auto-advancement with a fresh snapshot per step, and can resume a bounded retry after owner-approved changes are applied and consent is renewed; unsafe diffs and unsupported criteria remain stop conditions.


### Worker workspace diff handoff — implementation in CI (2026-12-11)

The worker now captures a bounded text diff against the exact immutable snapshot before deleting its temporary workspace. The capture helper rejects credential paths, traversal, symlinks/special files, binary/non-UTF-8 changes, nested file additions unsupported by the proposal applier, and changes outside its file/byte budgets.

- The worker persists the change record in a dedicated GridFS bucket. Artifact metadata binds it to organization, project, task and run; the payload carries the source snapshot digest.
- Tenant-scoped artifact retrieval returns the change record only through the matching organization/project/task/run query. Artifact retention removes the change blob with the stdout/stderr blobs.
- Secret redaction is applied before persistence. If redaction would alter file content and invalidate base hashes, the payload is reduced to non-content metadata and marked `redacted_unreviewable`; it is never offered as a patch.
- A new authenticated API creates one idempotent, review-only patch proposal from a completed run. It verifies the run's tenant/project/task, completion state and exact snapshot digest, and binds the proposal to the source run, artifact and snapshot. A unique partial index prevents duplicate proposals for one run.
- The NEXUS Chat Panel exposes the explicit “Create review proposal from worker changes” action and loads the resulting proposal into the existing owner-review UI. It does not apply the change.

Remaining integration limits:
- Owner approval and a fresh companion challenge are still required before local application.
- The companion already uses a private SQLite write-ahead journal with FULL synchronous durability, bounded before-images, root-identity binding, cross-process workspace leases, and hash-guarded startup recovery. Remaining acceptance is fault-injected process-crash/restart testing across supported Windows/macOS/Linux environments and explicit recovery-receipt verification.
- After successful apply, the Chat Panel refreshes the companion file inventory. The user must renew autonomous-plan consent; NEXUS then creates a fresh immutable snapshot before re-arming the next dependency-ready step or bounded retry. Stale worker snapshots must never be reused.
- Ordinary execution-artifact reads expose only the workspace-change status. Full source diffs remain server-side and are retrieved only by the explicit proposal-creation endpoint.
- The current implementation is on PR #208 and remains unmerged. API, security, container and desktop exact-head CI must pass before it can be treated as verified.


### Acceptance-verification repair handoff — implementation in CI (2026-12-11)

A worker process may exit successfully while its plan step fails artifact-backed acceptance verification. The repair-context endpoint and Chat Panel now distinguish this state from a successful plan step:

- A repair context is accepted only for the task's current failed step, with matching run ID and idempotency key, and a terminal worker run. A completed worker run is repairable only when the orchestrator has marked its correlated plan step failed.
- The diagnostic context explicitly labels this outcome `verification_failed` and includes the bounded failed-step title and acceptance criteria. Raw worker output is supplied only through the tenant-authorized artifact read and is treated as untrusted input.
- Model-generated repair proposals carry `source_kind=agent_repair`, source run, source artifact and immutable snapshot digest. Worker-captured changes use the distinct `source_kind=worker_diff`; both are tenant/project scoped and idempotent per source run and kind.
- A unique source index prevents a retry of the same model repair request from creating duplicate review records. Proposal storage validates the full provenance tuple; an incomplete or malformed source tuple is rejected.
- The UI presents the repair action for completed runs only when the associated plan step is actually failed. The durable companion transaction receipt must be confirmed before the UI treats a repair as applied and eligible for bounded retry.

Neither source type grants apply authority. A proposal remains review-only until the project owner approves it and a fresh companion challenge is issued; the companion verifies the current base hashes and applies through its durable journal. A successful worker exit without a passing acceptance result is not treated as task success.



### Terminal-run and missing-artifact reconciliation hardening (2026-12-11)

The step supervisor no longer leaves a validating step untouched when its correlated execution run has reached a terminal failure, cancellation, or expiry. It records the failed step, diagnostic and audit event atomically with the parent task moving to bounded repair, or to FAILED with a durable terminal report when the task repair budget or step-attempt ceiling is exhausted. Tenant/project/task/step/idempotency correlation is checked before this transition.

A completed run without its matching tenant-scoped artifact is now treated as an integrity failure rather than silently skipped. The worker persists the artifact before marking the run completed, so absence of that artifact means acceptance evidence is unavailable and must fail closed. Regression tests cover terminal worker outcomes and missing artifacts. Exact-head CI is required before treating this hardening as verified.

A validating step whose tenant-scoped execution-run lookup returns no record is also failed closed as an execution-provenance integrity failure. The supervisor records the missing run ID in its audit metadata and routes the task through the same bounded repair/final-report policy. This prevents orphaned VALIDATING steps from remaining indefinitely in EXECUTING. A regression test covers this case.

The supervisor also fails closed when a run exists in the same tenant but its project/task/step/idempotency correlation does not match the validating step. This is recorded as a provenance mismatch rather than silently leaving the task stuck. The diagnostic is intentionally generic and does not expose unrelated task details. A regression test covers mismatched project correlation.

### Authenticated local Ollama Agent proposal hand-off (2026-12-11)

The authenticated Chat Panel can now select Ollama on loopback specifically for Agent mode while retaining the existing cloud-provider workflow for other modes. Local Agent prompts, selected excerpts and device-local conversation history remain on the device. Conversations are namespaced per project, can be restored from a saved local-conversation selector, and support starting a new device-local thread. Switching away from local Agent mode clears the visible local transcript before cloud-provider use so local history is not accidentally forwarded. The local model receives only bounded read-only workspace tools by default.

A separate, unchecked project-scoped consent controls proposal storage. When enabled for an authenticated project, the local Agent receives a narrowly scoped `propose_workspace_changes` tool. It can propose bounded text modifications to existing files in the selected workspace only. The client rereads each current base file, computes SHA-256 hashes, and submits the diff and base files to the authenticated project API with `cloud_model_consent=false`, `local_model_consent=true`, and `proposal_source=local_model`. The API rejects cross-use of cloud consent, records proposal origin in the durable record and audit metadata, and returns a pending review-only proposal.

The tool is not registered unless the user explicitly enables the separate storage consent for the current authenticated project session. Consent is reset when the project, organization, or access-token session changes and after each send. At most one review proposal can be created per local Agent request. The local model cannot create files, delete files, write to the workspace, run commands, or apply a proposal. The existing owner review, approval, fresh companion challenge, hash checks and journaled companion apply remain separate gates. Local demo mode remains device-only and never fabricates project identity or calls this authenticated proposal API.

Automated coverage was added for consent gating, omitted tool registration without consent, proposal creation through the local Agent tool loop, client-side base hashing, review-only response validation, one-proposal-per-request limits, and persisted/audited proposal origin. An authenticated browser journey now pairs a mocked loopback companion, selects a workspace file, connects a mocked Ollama endpoint, submits a locally generated proposal, and verifies that it remains pending owner review without calling the cloud Agent endpoint. API CI runs this journey through `npm run test:e2e:auth`; the authenticated local-Agent proposal journey passed in API CI run #5896. This deterministic mocked-provider journey does not replace live Ollama/device acceptance. These changes are on PR #208.



### Consent-gated indexed repository tools in the cloud Agent (2026-12-12)

The authenticated cloud Agent can now be invoked with the current project repository index instead of requiring at least one manually attached excerpt. This path is available only when the caller sends `cloud_repository_context_consent=true` in addition to ordinary cloud-model consent. The API verifies that the index revision still points to the newest immutable workspace snapshot, loads at most 500 chunks (with a 2 MB aggregate text budget), redacts secrets again, and records a tenant/project-scoped audit event before invoking the model. A missing, expired, stale, empty, or unauditable index fails closed.

The Agent receives three typed, read-only repository tools: list indexed files, search indexed chunks by literal phrase, and read an exact chunk by relative path and starting line. Returned evidence carries the index revision, snapshot ID, snapshot SHA-256, source file SHA-256 and line coordinates. Paths and chunk provenance are validated at the tool boundary. Indexed source text is explicitly treated as untrusted data by the agent runtime. The API also retrieves the exact tenant-scoped immutable snapshot archive and re-extracts it with the existing ZIP safety policy before exposing two additional tools: read an eligible full text file and propose a replacement for an existing indexed file. Full-file reads are limited to 10,000 characters, require a matching indexed SHA-256, and cannot escape the verified snapshot root. Indexed-file proposals are limited to five files and 40,000 combined replacement characters, and pass through the existing patch-path validator and patch-proposal builder. They remain review-only; project-owner approval, a fresh companion challenge, current base-hash verification and journaled apply remain separate gates. The Agent still receives no shell execution, arbitrary filesystem access, direct file writes, or deployment authority.

Task planning previously selected index chunks whenever an index happened to exist. That implicit repository-context transfer has been removed: task planning now includes indexed chunks only when the separate `cloud_repository_context_consent` flag is true, verifies freshness against the latest immutable snapshot, and records consent, revision and chunk count in task-creation audit metadata. The Chat Panel uses the same explicit repository-context consent control for Agent inspection and Plan mode. Default is false.

Regression coverage was added for indexed tool path/provenance checks, Agent-only index retrieval with explicit consent, refusal without consent, and task-planner repository-context consent/freshness. Frontend transport tests cover the indexed-only Agent request contract and the Plan consent flag. Exact-head API CI, authenticated browser acceptance, CodeQL and desktop packaging are still required before this increment can be marked verified. The 500-chunk bound is an initial retrieval ceiling, not a claim that every repository file or symbol is fully indexed or available in one Agent request.


The indexed-snapshot Agent now supports full-file read and review-only proposal tools for eligible existing files. The server retrieves the archive using tenant/project/snapshot-scoped GridFS lookup, verifies the archive metadata digest, safely extracts it into a temporary directory using `WorkspaceSnapshotIngestor`, verifies the extracted manifest digest against the active index, and binds file reads to the index's per-file SHA-256 manifest. Full-file reads are limited to 10,000 characters; files larger than this require a manually attached bounded excerpt or a future range-aware edit workflow. `propose_indexed_repository_file_change` can prepare replacements for up to five eligible files with a 40,000-character aggregate proposal budget. It cannot create/delete files or apply changes. Proposals merge into the existing review-only patch-proposal pipeline and retain owner approval and companion hash/journal gates.

Additional tests cover tenant-scoped snapshot archive retrieval, exact-snapshot file reads, changed-file-hash rejection, indexed file listing, and review-only proposal capture without modifying the source file. The authenticated browser test and exact-head API/security/desktop workflows remain the acceptance gate for this increment.


### Exact-head CI acceptance update — 2026-12-12

For PR #208 head `5626ec1109f98ca6be6a4d2f86eb8aa436ea2b83`, all 23 reported GitHub check-runs completed successfully:

- API CI: web tests/build, MongoDB integration, production smoke, desktop security, and Ubuntu/Windows Python 3.10/3.12 matrices passed.
- API container build and smoke passed.
- Security: secret scanning, CodeQL Python/TypeScript, and Python/Web/Desktop dependency audits passed.
- Desktop packaging: Linux, Windows and macOS passed. Release asset publishing was skipped by workflow configuration.

This is CI acceptance for the PR head only. It does not substitute for live Ollama/provider acceptance, Windows 10 build 18362 device testing, authenticated cloud Agent lifecycle testing against configured production-like services, companion crash/restart fault injection, or independent review. PR #208 remains draft and unmerged; its base PR #202 also remains draft and unmerged pending its separate external acceptance gates. No production-readiness claim is made.
