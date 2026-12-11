# NEXUS Chat Panel — Execution Workflow

## Operator workflow

1. Sign in through ODID Authorization Code + PKCE and select an authorized organization and project.
2. Create a NEXUS task plan. A project owner must approve the plan before execution is available.
3. Connect the local companion and select the workspace. The browser reads only the companion's enumerated file list and file-content endpoint; it does not gain arbitrary filesystem access.
4. Select a server-approved execution profile. The profile list comes from the API and contains identifiers only; OCI image digests and commands remain server-side.
5. Check both independent consent boxes: workspace snapshot upload and code execution. Review the filtered-file warning and explicitly confirm before upload.
6. The browser creates a bounded ZIP snapshot in memory and submits it to the authenticated execution API. The API independently validates archive safety and stores it in GridFS.
7. The API atomically transitions the approved task to executing and enqueues a run. The panel polls status and exposes cancellation.
8. After terminal completion, the panel requests redacted stdout/stderr through the tenant-scoped artifact route. A successful sandbox exit moves the task to validating; it does not mark the task complete.

## Browser-side snapshot policy

The current snapshot builder includes at most 2,000 readable text files, 2 MiB per file and 40 MiB aggregate content. It excludes known secret/credential paths, VCS metadata, dependency/build/cache directories, binary content containing NUL bytes, duplicate case-insensitive paths and non-portable or traversal paths. ZIP entries use the stored (uncompressed) method. The server applies its own independent archive and credential-path validation.

Files skipped because they are unreadable, binary, oversized, unsafe or beyond the aggregate budget are counted and up to 50 paths are shown to the operator; the operator must confirm continuing with a partial snapshot. The snapshot is immutable once uploaded. This workflow does not write files back to the local workspace.

## Identity and cancellation

ODID access tokens and companion tokens remain in browser memory and are not written to localStorage or sessionStorage. Desktop file listing/reads use the fixed Electron preload IPC bridge and do not require a companion token; browser file listing/reads use the paired companion. In both cases, file content is read for cloud snapshot upload only after the separate workspace-upload and code-execution consent checks and the operator's confirmation. The execution API client refuses non-HTTPS API origins except loopback development origins and sends credentials with `credentials: omit`. If identity, organization, project or selected workspace changes while an upload is being prepared, the UI avoids sending a stale snapshot; if a run is created after the context changed, it immediately requests cancellation.

Task cancellation propagates to any active execution run. A queued run and its task are cancelled transactionally; an active worker receives durable cancellation intent and must terminate the sandbox and confirm cleanup before the run becomes cancelled.

## Current limitations

The panel currently supports bounded one-shot execution, durable run-event history (retrieved by polling), status polling, cancellation, completed output retrieval, paginated project execution history and manually initiated bounded repair proposals. It does not provide an interactive shell integrated into NEXUS, live stdout/stderr streaming, arbitrary user commands, browser-selected runtime images or an automatic test-and-repair loop. It depends on a separately deployed worker, a configured digest-pinned profile registry, MongoDB GridFS and a hardened OCI runtime. Production enablement requires real ODID staging configuration, worker host validation, secret-scanning policy, malware/content scanning, MAD telemetry and acceptance testing.

## Desktop workspace path

In authenticated ODEI desktop mode, the panel can use the workspace already opened in the desktop Explorer; a separately paired browser companion is not required for that desktop-local path. NEXUS first loads bounded file metadata through the desktop bridge. Explicit context attachments read only the selected eligible files. Creating an execution snapshot reads the filtered workspace only after both independent consent checks and confirmation. The renderer cannot choose arbitrary absolute paths: the main process validates relative paths, rejects traversal and symbolic links, and reads only regular files within the selected workspace. Browser mode continues to require the paired companion.

The local demo remains a separate device-local workflow. It does not authenticate to or upload to the cloud execution API.


## Remaining NEXUS parity and acceptance gates

The following are not complete merely because the chat panel, local demo, task planner or execution vertical slice exists:

1. **Unified authenticated Agent loop:** authenticated Agent currently provides bounded inspection/proposal behavior; task planning, owner approval and isolated execution are separate explicit stages. A model-controlled, typed and server-governed tool loop that can coordinate these stages is still required.
2. **Structured plans and live to-dos:** task plans are currently presented as plan text. NEXUS still needs editable structured steps, dependencies, acceptance criteria and durable per-step status.
3. **Live cloud activity:** execution events are durable and displayed through polling, but stdout/stderr are retrieved after terminal completion. Live log streaming, reconnect/replay UX, queued steering and interruption recovery need end-to-end acceptance.
4. **Granular change review:** patch proposals display file diffs, but the panel does not yet provide full per-file/per-hunk accept/reject and selective apply semantics.
5. **Crash-safe multi-file apply:** per-file writes and compensation are not equivalent to a durable transaction journal. Before-images, write leases, restart recovery and idempotent rollback must be verified before treating multi-file apply as production-safe.
6. **Specialist agents and worktrees:** isolated subagents, task dependencies, ownership/provenance, parallel worktrees and human-approved merge-back are not a complete integrated NEXUS workflow yet.
7. **Integrated terminal and browser tools:** the IDE has separate desktop terminal/browser capabilities, but NEXUS still needs typed tool adapters with server authorization, approval, isolation, audit and durable activity.
8. **Verification and repair:** the current repair path is manually initiated and bounded. A policy-controlled test/build/diagnostic loop with explicit budgets and evidence is still required; do not imply automatic repair.
9. **Production acceptance:** authenticated ODID staging, hardened worker/OCI isolation, real desktop companion acceptance, Windows 10 build 18362.1256 device testing, accessibility/browser regression and operational recovery drills remain separate gates.

### Completion rule

Do not mark the NEXUS Chat Panel complete based on UI presence or a successful chat response. Completion requires exact-head tests, authenticated end-to-end journeys, desktop/browser workspace acceptance, durable event/recovery tests, security review, and evidence that each advertised action is enforced by the corresponding trusted service. Keep demo-only capabilities visibly separate from authenticated cloud execution.
