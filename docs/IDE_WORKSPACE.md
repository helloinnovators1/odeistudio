# ODEI Studio IDE Workspace

**Status:** initial Monaco workspace shell with integrated NEXUS chat, bounded inspection, proposal review and an approved one-file UI apply flow; the companion backend separately supports bounded journaled multi-file batches. The editor remains read-only; this is not a complete IDE or autonomous coding agent.

## Current frontend boundary

- Application: React 19 + TypeScript + Vite under `apps/web`.
- Editor: Monaco via `@monaco-editor/react`, opened with `readOnly: true`.
- Workspace source: the loopback-only `odei-companion` API. The user explicitly selects roots in the local companion and pairs with a one-time code.
- Explorer: builds a nested, collapsible directory/file tree from the already-authorized companion relative-path listing. Folders sort before files; filtering reveals matching paths and their ancestors; keyboard navigation supports Arrow Up/Down, Arrow Left/Right, Home and End. Tree construction rejects malformed relative paths and performs no additional filesystem access. Filesystem watching is not implemented.
- Tabs: multiple read-only files can be opened, activated and closed.
- Bottom panel: output/status messages, an honest no-LSP Problems surface and a disabled terminal explanation.
- Patch preview: an explicit editor action opens a proposed-content dialog and requests a live, SHA-256-checked unified diff from the local companion. Preview itself does not write; a separate project-owner-approved one-file apply path is available through the signed companion capability.
- NEXUS panel: authenticated project-scoped chat with explicit cloud consent, SSE responses, durable owner-scoped history, attached-excerpt read-only tools, task planning, persisted patch proposals and owner decisions. A separately approved one-file proposal can be applied through the paired companion with a signed capability and fresh challenge. Whole-workspace tool access, general rollback and an interactive terminal are not available in this workspace UI. A separate approved-profile cloud execution flow exists for owner-approved tasks with distinct upload/execution consent; it is not a general model-controlled terminal or arbitrary workspace-write capability.

## NEXUS chat panel position

- Shortcut: `Command+I` on macOS and `Ctrl+I` on Windows/Linux toggles the NEXUS panel.
- Setting: Workspace Settings → NEXUS chat panel → Left side / Right side.
- Default: Right.
- Preference key: `odei.nexus.chatPanelSide` in browser local storage.
- Invalid or unavailable storage values safely fall back to Right. The selected side remains active in the current page session if browser storage is blocked.
- The chat panel can also be opened/closed using the NEXUS button in the title bar.

## Explicit capability boundaries

| Capability | Current status |
|---|---|
| Local companion connect and one-time pairing | Implemented; read-only by default, with a separate explicit signed apply capability |
| Workspace selection and file listing | Implemented |
| Monaco source viewing | Implemented, read-only |
| Multiple open tabs | Implemented |
| NEXUS panel left/right preference | Implemented |
| Command+I / Ctrl+I toggle | Implemented |
| ODID PKCE browser foundation and authorized organization/project selection | Implemented; real provider configuration/staging remains open |
| Authenticated chat composer and send | Implemented |
| SSE streaming and browser cancellation | Implemented; provider cancellation is best-effort |
| Durable owner-scoped conversation history | Implemented |
| Attached-excerpt read-only inspection | Implemented; no arbitrary workspace root |
| Whole-codebase indexing / semantic retrieval | Not implemented |
| Agent orchestration / Agents Window | Not implemented |
| Persisted patch proposals and diff review | Implemented |
| Project-owner approval/rejection | Implemented |
| Signed one-file companion apply | Implemented; requires explicit write opt-in, pairing, signing config and fresh challenge |
| Bounded multi-file companion batch service | Implemented with durable journal/recovery foundation; not a single atomic filesystem transaction |
| Direct editor Save, rename, delete | Disabled; Monaco remains read-only |
| Terminal / shell / isolated command execution | Not implemented |
| LSP diagnostics and test runner | Not connected |
| Git/SCM and preview server | Not connected |
| Cloud/background agents and CLI | Not implemented |
| Electron desktop host and cross-platform packaging | Partial / in review; draft PR #641 has Windows/Linux CI artifacts, macOS and signing/device acceptance remain open |

The UI must not imply that a disabled capability is operational. The composer is enabled only after trusted identity and active project context are established. The terminal does not execute browser commands. The Monaco editor cannot save to disk; approved changes are applied through the separate signed companion path.

## Security and data handling

- Companion calls are loopback-only and initiated by a user gesture.
- Pairing credentials are held in React memory, not local storage.
- Disconnect clears the in-memory session and requests server-side revocation.
- The browser UI lists and reads explicitly selected files and may send bounded excerpts to NEXUS only after explicit cloud consent. Patch preview is computed by the paired local companion; proposals are persisted for review. The companion applies only a single approved file operation after verifying the signed capability, one-use challenge and live base hash.
- Never add browser-side writes to arbitrary paths. The current NEXUS UI one-file apply flow uses handle-relative Windows and descriptor-relative POSIX path controls, validates live content hashes, requires project-owner approval and a signed one-use capability, and audits the operation. The companion backend also supports bounded journaled multi-file batches; all-writer mandatory journal/lease enforcement, persisted-manifest validation, target-Windows recovery acceptance and multi-file UI integration remain open.
- A future terminal must be an isolated execution service with resource/network/filesystem policy, not a shell exposed from the browser.

## Next implementation dependencies

1. Configure and stage-test the real ODID issuer/client/redirect/resource/scope and production API trust contract.
2. Add whole-workspace companion-mediated tools and semantic retrieval with explicit user authorization.
3. Integrate the existing bounded journaled companion batch service into the NEXUS UI only after mandatory journal/lease enforcement and target-Windows recovery acceptance.
4. Implement isolated command execution, diagnostics and tests.
5. Add recursive explorer, workspace persistence, file watching, Git integration and preview.
6. Build the full Agents Window, CLI, background and cloud-agent control planes.
7. Validate the complete desktop/companion flow on the user's Windows 10 build 18362 environment before claiming support.

## Historical implementation details

The sections below preserve earlier milestone and verification notes. Where they differ from the current capability table and status at the top of this document, the current snapshot is authoritative.

## Hierarchical Explorer

The browser workspace builds a nested tree from the already-authorized relative-path listing. Directories render before files and are alphabetically/numerically sorted; folders can be collapsed, and a non-empty path filter expands matching ancestors automatically. The tree builder rejects malformed relative paths (absolute paths, empty segments, dot segments and backslash separators), resolves file/directory path collisions deterministically without emitting duplicate nodes, preserves the companion's file metadata, and performs no filesystem access. The UI remains read-only.

Unit coverage lives in `apps/web/src/workspace-tree.test.ts`; the Explorer integration is in `apps/web/src/App.tsx`.

## Verification

The preference and shortcut helpers have Vitest coverage. API/web CI [44803547712](https://github.com/helloinnovators1/odeistudio/actions/runs/44803547712) passed all six jobs on UI code commit `d6aa775abd516ea4aa308b43b224fac995c30b30`; the web job reported 9 Vitest tests passed and a successful TypeScript/Vite production build. Security CI on the later documentation head is still running CodeQL; dependency audits and secret scanning have passed.


Latest full API/web verification for the integrated workspace and project API is [44804291266](https://github.com/helloinnovators1/odeistudio/actions/runs/44804291266) on `5f0d390ae13a7df76fd6dc0de88ae32abf32f21b`: all six jobs passed, including 9 Vitest tests, Vite production build, four OS/Python matrix jobs and real MongoDB replica-set transaction integration. Security scan [44804305322](https://github.com/helloinnovators1/odeistudio/actions/runs/44804305322) completed successfully across all four jobs: CodeQL, Gitleaks, Python dependency audit and web dependency audit.

## Authenticated chat API integration status

The API now has an initial project-scoped, authenticated, read-only chat endpoint; see [NEXUS chat API](NEXUS_CHAT_API.md). The React composer is still disabled because this frontend has no ODID access-token acquisition/refresh integration or project identity selector. Do not enable it by asking users to paste bearer tokens into local storage. The next frontend increment must use the approved ODID browser authorization flow, keep access tokens in memory, bind selected project context through trusted membership APIs and display explicit cloud-data consent before sending file excerpts.


## Current workspace evidence note — 2026-12-31

The hosted workspace is intended to function independently of the optional local companion; local filesystem access remains a separate capability available only after a compatible companion is installed, launched, paired and authorized. Do not assume that an end user has installed a companion or present local-folder workflows as available before that check succeeds. Draft PR #641 adds hosted offline/install-required UX and responsive shell corrections. The latest recorded PR #641 head is `b947b035bfd60c00a8056f10f45673497a41bb43`; it adds an explicit Playwright short-desktop-height containment assertion at 1024×480 and 1440×480, in addition to the existing responsive viewport matrix. Exact-head API CI and Security Scanning runs `52903290177` and `52903290235` were still running at the latest audit poll; their push counterparts `52903285082` and `52903285057` were also still running. Do not treat the earlier passing head `e3e61756440c0816c4c54a5df55fcfb4eb1c78d8` as validation of this newer test commit. Vercel continues to block the frontend preview through its build/deployment rate limit, so no hosted frontend acceptance is claimed. Desktop packaging/security baseline is covered by #634's passing Desktop Release; PR #641 itself changes web workspace behavior. It remains open and unmerged. The Electron host exists, but it is not equivalent to a complete Code-OSS fork or a signed public desktop release.