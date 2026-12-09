# Desktop Workspace Agent: Architecture Reconciliation

## Purpose

This document reconciles the supplied Desktop Workspace Agent blueprint with the current ODEI Studio repository. It defines an implementation path that extends the existing system without introducing a competing desktop runtime or bypassing the repository's security controls.

This is an architecture and acceptance document, not a claim that every capability below is already complete.

## Executive decision: retain Electron + FastAPI

The supplied blueprint proposes Tauri (Rust + TypeScript/React) hosting a Python FastAPI sidecar. The repository already has a working Electron desktop host and a Python FastAPI local companion:

- Electron host: `apps/desktop/main.cjs`
- Narrow, context-isolated preload bridge: `apps/desktop/preload.cjs`
- Desktop trust/path helpers: `apps/desktop/security.cjs`
- Desktop packaging: `apps/desktop/package.json`
- Local companion: `apps/api/odei_api/companion.py`
- Companion workspace handles: `apps/api/odei_api/services/workspace_handles.py`
- Approved patch application: `apps/api/odei_api/services/workspace_patch_apply.py`
- Durable write-ahead journal and cross-process lease: `apps/api/odei_api/services/workspace_transaction_journal.py`

**Do not introduce a second Tauri shell or migrate the current desktop app as part of this work.** That would duplicate IPC, packaging, update, signing, and native-permission surfaces while the Electron host is already the product runtime. Tauri can be reconsidered only as a separately justified future migration with feature parity, measured resource benchmarks, and a signed upgrade/migration plan.

The existing desktop package already targets Windows (NSIS), macOS (DMG, x64/arm64), and Linux (AppImage). That is a more direct continuation path than the blueprint's Tauri/PyInstaller cross-compilation sample.

## Capability mapping

| Blueprint capability | Current repository foundation | Remaining work / acceptance |
|---|---|---|
| Secure desktop IPC | Electron context isolation, sandboxed renderer, trusted-frame checks, allowlisted IPC handlers, frozen preload API | Continue threat-modeling every IPC method; add negative tests for malformed arguments and untrusted frames. |
| User-approved workspace access | Native folder picker; selected-root workspace registry; OS-backed handles; bounded file listing and text reads | Validate lifecycle, root replacement, symlink/race behavior, and target-device behavior on supported Windows/macOS/Linux versions. |
| Guarded file writes | Patch proposals, signed approval capability, replay protection, hash-guarded patch application, durable before-images, crash recovery and cross-process workspace lease | Finish worker/lifecycle integration and fault-injection acceptance before enabling destructive operations broadly. |
| Browser automation | Electron `WebContentsView` with sandboxed web preferences and navigation checks | This is an embedded interactive browser, not proof of a Playwright agent worker. A separately governed Playwright worker needs isolated contexts, URL/IP egress policy, credential boundaries, timeouts, quotas, and audit records. |
| Agent/model integration | Server-side NEXUS model catalog and Responses-compatible routing; native Anthropic adapter is proposed in draft PR #187 | Complete authenticated staging calls and streaming checks. Do not equate a text-model adapter with computer-use or OS-control support. |
| Repository context | Tenant/project-scoped repository intelligence, snapshot-bound index state, semantic chunking and embeddings | Improve AST-aware symbol extraction and retrieval evaluation; do not replace the existing snapshot/tenant authorization model with an unbounded local scan. |
| MongoDB task/audit persistence | API lifespan creates MongoDB-backed task, conversation, execution, patch, repository-index, audit and project stores | Keep all durable state in the existing service abstractions. Do not add a second uncoordinated `nexus_tasks` schema or run external model/tool work inside long MongoDB transactions. |
| MAC control plane | Revisioned MAC environment store, deployment store, RBAC and audit integration | Continue provider coverage, secret rotation, authorization and redaction acceptance. Never return stored secret values to clients. |
| MAD operations | MAD incident store and telemetry/metrics collection | A live dashboard stream is a distinct feature. Use authenticated, tenant-scoped event delivery backed by durable event cursors; do not use a process-global in-memory queue as the system of record. |
| Multi-tab IDE | Existing React IDE and guarded in-memory Monaco drafts in draft PR #188 | Preserve the draft/original snapshot distinction; only enable patch application through the signed approval and journal path. |
| Desktop updates and signing | Electron Builder targets exist for Windows/macOS/Linux | A release updater, signed artifacts, notarization, rollback, and update-channel acceptance must be implemented and tested as a dedicated release workstream. |

## Security corrections required before adapting the sample code

The sample implementation is useful as a capability outline, but must not be copied directly into production.

1. **Filesystem containment:** `target_path.startswith(workspace_path)` is not a safe containment test. A sibling such as `workspace-evil` can share the string prefix, and symlinks can escape the root. Use the existing workspace-handle and patch-proposal primitives, canonical path/handle checks, no-follow semantics, and hash-guarded writes.
2. **No implicit write authority:** an agent request must not write a file simply because the model selected a `write_local_file` tool. Writes must produce a proposal, show a diff, obtain an owner-authorized signed capability, pass replay and base-hash checks, then execute through the durable journal and lease.
3. **Browser egress:** validating only `http` or `https` does not prevent requests to loopback, private, link-local, metadata, or rebinding destinations. A Playwright worker needs DNS/IP validation at connection time, redirect revalidation, blocked-address policy, bounded response sizes, and explicit rules for authenticated sessions.
4. **CORS and pairing:** never use wildcard origins with credentials. Keep exact configured ODEI origins, one-time pairing codes, short-lived bearer tokens, rate limits, and explicit session revocation.
5. **Signing secrets:** never ship a default JWT/signing secret or a mock provider key as a fallback. Fail closed when required signing configuration is absent.
6. **MongoDB transactions:** do not hold a database transaction open while calling an LLM, browser, shell, or external API. Persist a short state transition, execute the external work outside the transaction, then persist the result with an idempotency key and audit event.
7. **GitHub credentials:** do not accept arbitrary repository URLs and access tokens in a companion request. Use the existing GitHub App/service integration, validate repository ownership and installation scope, and keep credentials in server-side secret storage.
8. **Telemetry privacy:** never broadcast raw prompts, file contents, environment values, bearer tokens, or tool secrets into MAD. Emit bounded metadata, redacted errors, and tenant/project-scoped events.

## Target architecture

```text
ODEI Studio React IDE
  ├─ Explorer / multi-tab editor / terminal / browser surface
  ├─ NEXUS chat, plans, approvals and task status
  └─ MAC / MAD control surfaces
          │
          │ authenticated API calls; no direct secret or filesystem access
          ▼
ODEI API + NEXUS orchestration
  ├─ identity, organization/project authorization and policy checks
  ├─ provider/model catalog and server-side secret resolution
  ├─ durable tasks, runs, audit events and telemetry
  ├─ repository snapshots, index and retrieval
  └─ signed patch proposal / approval coordination
          │
          │ paired loopback session; bounded capabilities
          ▼
Electron native host + Python companion
  ├─ trusted IPC and explicit user-selected workspace roots
  ├─ read-only workspace inspection by default
  ├─ approved patch application via journal + lease
  ├─ bounded terminal sessions under explicit user control
  └─ separately isolated browser automation worker (future acceptance)
```

MongoDB remains the durable application control plane. The local SQLite journal remains the filesystem write-ahead recovery mechanism. These solve different consistency problems and must not be conflated.

## Implementation sequence

### Gate 1 — complete and reconcile current IDE/provider increments

- Keep PR #187 and PR #188 as drafts until exact-head CI, security review, and acceptance requirements are satisfied.
- Resolve the inherited Monaco/DOMPurify audit finding through the single reviewed remediation path (PR #176 or the selected combined successor); do not merge duplicate overrides.
- Complete authenticated Anthropic staging request and streaming tests before enabling the route for production users.
- Verify editor draft loss, switching, close, discard, patch preview and read-only behavior with browser tests.

### Gate 2 — desktop companion acceptance

- Add adversarial tests for workspace root boundaries, symlink replacement, path normalization, file replacement races, stale handles, and process restart.
- Exercise journal recovery at every write boundary: before first mutation, after each file mutation, before commit receipt, and during rollback.
- Verify the workspace lease blocks concurrent companion processes and is released after forced process termination.
- Run real target-device acceptance on the declared Windows baseline and supported macOS/Linux runners. CI packaging alone is not target-device acceptance.

### Gate 3 — governed browser automation

- Define a dedicated browser-worker interface instead of adding Playwright calls to the Electron main process or the API request thread.
- Use isolated browser contexts per task; no reuse of the user's personal browser profile by default.
- Enforce outbound URL policy at DNS resolution and connection time, re-check every redirect, and block private/link-local/metadata targets unless an administrator explicitly provisions a safe development exception.
- Require explicit user consent before attaching credentials or using an authenticated session.
- Persist task lifecycle and redacted tool events; cap navigation, runtime, downloads, page text and concurrency.

### Gate 4 — repository intelligence quality

- Retain snapshot SHA binding, tenant/project authorization, stale-index rejection and existing storage interfaces.
- Add language-aware AST/symbol extraction incrementally (Tree-sitter where supported, parser fallback otherwise).
- Measure retrieval quality with a versioned evaluation set before changing chunking, embeddings or ranking.
- Keep binary, generated, vendored, secret-bearing and oversized files out of model context by default.

### Gate 5 — MAC/MAD operational completeness

- Add provider setup/status and secret rotation workflows without any secret read-back.
- Track task, model, tool, token and cost usage by organization/project with quotas and idempotent accounting.
- Add authenticated, resumable MAD event delivery with cursor replay and retention. A transient in-memory queue may be a fan-out optimization, never the durable event store.
- Test cross-tenant isolation, role boundaries, audit completeness and redaction.

### Gate 6 — release engineering

- Implement platform-appropriate signing and update channels for the existing Electron distribution.
- Keep signing credentials in protected CI secrets; never commit certificate paths, private passwords, Apple app-specific passwords, or tokens.
- Test update signature verification, interrupted downloads, rollback, staged rollout and offline recovery.
- Publish release assets only from an explicitly approved release workflow; pull-request builds must remain validation artifacts.

## Definition of done

A capability is not complete merely because its UI renders or its endpoint returns HTTP 200. Each capability must have:

- authenticated identity and tenant/project authorization;
- explicit capability scope and least-privilege defaults;
- bounded inputs, execution time, resource use and output;
- durable task/audit state where the operation changes persistent state;
- negative tests for denied, malformed, replayed and cross-tenant requests;
- crash/restart and concurrency tests for filesystem mutations;
- user-visible approval for consequential local actions;
- CI evidence on the exact proposed commit;
- target-device or authenticated staging evidence where the capability depends on a real OS/provider.

## Explicit non-goals of this reconciliation

- No Tauri migration.
- No deployment or release publication.
- No enabling unrestricted autonomous filesystem writes, global shell execution, or personal-browser access.
- No claim that Playwright computer-use, Anthropic computer-use, cross-platform accessibility automation, billing/metering, or automatic updates are complete.
- No copying of sample secrets, mock credentials, wildcard CORS, placeholder URLs, or unsafe filesystem code into the repository.


## Review of the supplied implementation samples

The 3,677-line blueprint was reviewed as a proposal, not treated as a drop-in patch. The following implementation choices preserve the repository's existing security and persistence model.

| Supplied sample | Repository-aligned decision |
|---|---|
| Standalone FastAPI main.py with direct Claude tool calls and Docker commands | Keep NEXUS orchestration and provider routing in the existing API. A future execution worker must use the governed task lifecycle, allowlisted tools, resource quotas and isolated sandbox; a model-generated shell string is not an authorization grant. |
| Tauri shell and PyInstaller sidecar | Retain Electron + FastAPI companion. Do not add a parallel desktop runtime or fixed-port sidecar. |
| startswith path checks and direct file writes | Reject. Use selected-root OS handles, relative path validation, signed patch capabilities, base hashes, durable before-images and the workspace lease. |
| Direct GitHub tarball fetch/unpack and caller-supplied token | Reject. Use the existing GitHub App integration and snapshot/index pipeline. Validate repository installation scope and archive paths before extraction. |
| MongoDB transaction around the complete agent callback | Reject. Keep database transactions short and deterministic; run LLM, browser and worker operations outside transactions, then persist idempotent state transitions and receipts. |
| Static MAC provider state and console-only secret save handler | Reject as demo-only. Continue the revisioned MAC store, server-side secret resolution, redacted status and authorization controls. |
| Hard-coded MAD task and usage metrics | Reject. Display only persisted or measured telemetry, with unavailable states where the source of truth is absent. |
| Global SSE queue and wildcard CORS / query-string JWT | Reject. The companion stream uses exact configured origins and one-time workspace/session-bound tickets. The current watcher stream is process-local fan-out for file-tree refresh, not a durable enterprise event log. |
| Naive rollback copy directories | Reject as the write-recovery mechanism. Use the durable SQLite transaction journal, before-images, hash-guarded compensation and cross-process workspace lease. |
| In-memory hash-chain audit logger | Do not duplicate the existing audit service. A chain written without atomic sequence allocation and enforced write concern can fork under concurrent writers and is not inherently immutable. |
| Static MAC directory policy map with string-prefix checks | Reject. Policy must be persisted, authorized and enforced at the backend/OS-handle boundary; a frontend toggle or prefix comparison is not a security control. |
| In-memory WebSocket room manager | Not production-ready. It has no authenticated organization/project membership, durable room lifecycle, quota enforcement, replay/reconnect protocol or cross-process coordination. The repository does not yet claim a collaboration WebSocket endpoint. |
| Naive line-index diff and mock agent injection | Use the existing governed patch-proposal/diff path (draft PR #190); visual review remains preview-only until the signed approval and journal path authorizes application. |
| Locust example with assumed WebSocket route and frames | Keep the configurable load harness gated (draft PR #191). It requires the actual approved endpoint, bearer tokens and frame schema; no capacity claim is made before a real collaboration service exists. |

### Incremental implementation links

- Draft PR #190 adds a readable unified-diff renderer to the existing preview-only governed patch workflow.
- Draft PR #191 adds rollback/recovery telemetry derived from the durable workspace journal, an authenticated workspace file-watcher SSE stream, Explorer refresh wiring, and a protocol-gated collaboration load-test harness. Exact-head API CI and desktop packaging passed after an SSE ticket-clock test fix; the inherited Monaco/DOMPurify web dependency audit remains blocked by the separate remediation tracked in PR #176.
- Draft PR #192 adds bounded, read-only Python AST symbol inspection through the selected-workspace companion. It does not claim multi-language Tree-sitter support or durable semantic indexing.

All three remain unmerged and undeployed. These increments do not close the project-index lifecycle, collaboration gateway, durable MAD event replay, authenticated browser-worker, or target-device acceptance gates.
