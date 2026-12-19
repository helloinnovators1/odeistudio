# NEXUS multimodal implementation and acceptance plan

Status: Browser image upload/paste/drop and opt-in dictation are implemented in draft PR #275. The clean-image verification and Ask/Debug model-dispatch path is implemented in draft PR #277. Production image use remains disabled until the PRs are reviewed/merged and the isolated worker plus ClamAV service are deployed and health-checked. Desktop capture, realtime voice, video, camera and screen sharing remain unavailable.

## Non-negotiable boundaries

- All media metadata and bytes are untrusted until server-side validation completes.
- Every media record is bound to organization, project, conversation, authenticated issuer and subject.
- Browser clients receive opaque IDs only. Never expose storage keys, permanent URLs, cloud credentials or scanner credentials.
- Media stays private. Downloads require authenticated authorization and short-lived access.
- Quarantine all new uploads. A missing, unavailable or inconclusive malware scanner means fail closed; quarantined bytes must never be sent to a model or rendered as trusted content.
- Enforce byte, decoded-pixel, duration, frame-rate, sample-rate, concurrency and processing-time budgets before expensive decoding or inference.
- Keep provider credentials server-side; use an explicit per-request cloud-consent gate. Local inference must not silently fall back to a cloud provider.
- Delete media and derived artifacts when the parent conversation/project retention policy requires it. Audit metadata only; never put media bytes or signed URLs in logs.
- Do not enable model write tools as a side effect of adding media input. Existing approval, principal binding, one-use consumption and recovery gates remain separate.

## 1. Image and screenshot input

### Browser upload integration (implemented; model use is clean-state gated)
- The NEXUS composer accepts JPEG, PNG, WebP and GIF through the file picker, clipboard paste and drag/drop.
- A separate explicit consent checkbox authorizes private storage; cloud-model consent is not reused as upload consent.
- The client uses authenticated raw-byte uploads, validates the returned opaque attachment contract, supports cancellation and owner-scoped removal, and keeps completed uploads visible when a multi-file upload is cancelled partway through.
- The UI does not render unscanned bytes. It refreshes attachment metadata before send and blocks quarantined/review-required images.
- After a deployed worker marks an image clean, Ask/Debug may send only opaque IDs when the selected server-configured model declares `supports_images: true` and the user has separately consented to cloud-model use.
- The chat API rechecks exact organization/project/conversation/issuer/subject ownership, stored digest, scanner evidence and decoded dimensions; it persists typed image blocks and constructs provider image inputs from server-fetched clean bytes.
- This path is implemented in draft PR #277, not production activated. Prior-turn image rehydration and clean-image preview remain outstanding.

### Implemented backend foundation
- `nexus_attachments.py` defines strict JPEG/PNG/WebP/GIF reference types and rejects SVG/unknown formats.
- MIME declarations are checked against file signatures; payloads are capped at 10 MiB and references at eight per message.
- Opaque IDs, SHA-256 digests, dimensions and extra/public URL fields are validated; payload metadata is bound to exact bytes.
- `MongoNexusAttachmentStore` stores private image bytes in a tenant-scoped MongoDB collection, with unique IDs, ownership indexes and a 24-hour TTL expiry.
- The storage boundary independently rechecks MIME/signature, byte count and SHA-256.
- Authenticated upload, metadata-only read and owner-scoped delete routes are registered under each NEXUS conversation's attachments path.
- Every upload is stored as `quarantined`; metadata responses keep `model_usable: false` until a worker atomically promotes the exact digest after both malware scan and safe decode pass. Clean metadata reports server-derived dimensions.
- Clean-byte retrieval is owner-scoped and used internally by the authenticated chat dispatcher; there is no public or browser-facing raw-byte download route.
- Conversation deletion removes its private attachments first and preserves the conversation if media cleanup fails.
- Tests cover binary signatures, integrity, storage scoping, metadata hiding, quarantine and authenticated upload/metadata behavior.

### Implemented in draft PR #277; deployment still required
1. A dedicated worker claims quarantined attachments with bounded leases/retries, checks ClamAV VERSION and rejects stale/future signature databases, scans the exact stored bytes with INSTREAM, safely decodes in a bounded Pillow worker, derives dimensions, verifies SHA-256 and atomically promotes only clean records. Scanner/decoder errors fail closed; exhausted retries move to review.
2. Authenticated Ask/Debug chat resolves exact owner-scoped clean refs, rechecks digest and scanner evidence, persists typed image blocks and dispatches provider image input only when the selected model has server-side `supports_images: true`.
3. Browser sends opaque attachment IDs only and blocks submission until the latest attachment metadata reports clean/model-usable. Agent inspection and Plan remain text-only.
4. The compose worker/ClamAV stack is committed, but not yet deployed. Production media remains unusable until the worker, ClamAV signatures and MongoDB connectivity are deployed and verified.

### Remaining implementation
1. Rehydrate clean image refs from prior conversation turns into later model requests; current dispatch includes images attached to the current user turn only.
2. Add clean-image preview with authorized, short-lived access; do not expose storage URLs or raw bytes in browser history.
3. Add explicit Electron screenshot capture through a narrowly scoped preload IPC API. Require a user gesture, show the selected display/window, preview before upload and never capture silently.
4. Add annotations as separate immutable, bounded metadata (normalized coordinates, text, arrows/shape allowlist); never modify original bytes.
5. Add quotas, idempotent upload completion, cleanup for interrupted uploads, and retention/deletion coverage for projects and all derived media.

### Acceptance gates
- Cross-tenant, cross-project, cross-conversation and cross-owner access attempts fail.
- MIME spoofing, SVG, malformed files, oversized bytes, oversized decoded pixels, duplicate IDs, expired uploads and replayed finalize requests fail safely.
- Scanner unavailable/timeout/error keeps media quarantined.
- A changed payload fails digest verification.
- No storage URL/key or media bytes appear in browser message history, logs or audit events.
- Upload cancellation, process restart, cleanup and deletion are idempotent.
- Provider request tests prove only authorized clean images reach supported image-capable models.

## 2. Voice dictation

### Current browser dictation slice (implemented, opt-in)
- The composer feature-detects the standard and WebKit-prefixed browser SpeechRecognition APIs.
- A separate consent checkbox is required before the user can start dictation; start is a user gesture and stop is explicit.
- Interim/final browser transcripts populate the editable text composer and are never auto-submitted.
- Unsupported browsers, denied microphone permission and recognition errors produce visible recoverable messages.
- The recognition instance is aborted when the chat panel unmounts.
- The browser may process microphone audio through its own speech service. This is not local Whisper inference and must not be represented as offline/private local transcription. ODEI does not upload audio through this adapter.
- This slice is not realtime voice, does not stream audio to ODEI, and does not include explicit language selection, duration limits, audio worker processing or local Whisper.

### Scope
- Push-to-talk starts only from an explicit user gesture; stop/cancel is always available.
- Transcription is inserted into the editable composer, never submitted automatically.
- Language selection is explicit, with a clear auto-detect option only when supported.
- Local Whisper-compatible inference is the default privacy-preserving path; no silent cloud fallback.
- Show recording state, microphone permission state, elapsed time and transcription errors.
- Bound recording duration, sample rate, channels and decoded audio size; discard temporary audio on cancel.

### Acceptance gates
- Permission denied, device unavailable, silence, malformed audio, timeout and worker restart produce safe recoverable states.
- Transcript remains editable and is not sent until the user presses Send and any required cloud consent is present.
- Browser/Electron microphone permissions are explicit and revocable.
- Local mode produces no outbound network request to a model provider.

## 3. Live voice conversation

### Scope
- Provider-neutral realtime session adapter with short-lived, scoped session credentials minted server-side.
- Explicit start/stop, visible microphone/speaker state, mute, interruption/barge-in and turn boundaries.
- Spoken responses are synchronized with text transcripts and the existing conversation/task identifiers.
- Preserve task state across reconnects; never replay a tool action because an audio session reconnects.
- Do not route realtime audio to write-capable tools without the existing independent approval lifecycle.

### Acceptance gates
- Expired/revoked session credentials fail closed.
- Interruption stops playback and generation promptly.
- Duplicate/replayed events cannot duplicate messages or task actions.
- Transcript ordering, cancellation and reconnect recovery are tested.
- No persistent raw audio retention by default; disclose and configure any retention.

## 4. Video uploads

### Scope
- Private upload and quarantine lifecycle reuses Stage 1 media controls.
- Isolated worker extracts audio and bounded frames; never decode untrusted video in the public API process.
- Validate container/codec, duration, resolution, frame rate, total pixels, audio channels and total processing budget.
- Produce timestamped transcript segments and frame references with provenance.
- Apply retention/deletion to source video and all derived audio, frames and transcripts.

### Acceptance gates
- Malformed/container-bomb files, excessive duration/resolution/frame rate, decompression bombs and resource exhaustion are rejected.
- Worker crash, cancellation, duplicate jobs and restart recovery are idempotent.
- Every transcript/frame result carries source attachment ID and timestamps.
- Only bounded, authorized, scanner-cleared derived artifacts are sent to a model.

## 5. Live camera and screen sharing

### Scope
- Explicit opt-in for each session and source; no auto-start on panel open.
- Persistent visible sharing indicator, source label, pause and immediate stop controls.
- Bounded frame sampling and downscaling; no continuous unbounded recording.
- Frames are ephemeral by default and stored only after a distinct user action.
- Stop tracks on navigation, component teardown, permission revocation, window close and errors.

### Acceptance gates
- No capture before user gesture and permission.
- Stop terminates every media track and pending frame task.
- Background/hidden-window behavior is explicit and privacy preserving.
- Sampling and byte/pixel budgets cannot be bypassed by rapid events.
- Capture status is never represented as active when tracks have stopped.

## Delivery sequence

Do not start a later stage by weakening an earlier stage's privacy or authorization gates. Complete and test each stage before exposing its UI as operational. Keep capability flags disabled by default until deployment configuration, security tests and recovery tests pass.


## Web sanitizer dependency mitigation status (2026-12-19)

- The web workspace now overrides Monaco's transitive DOMPurify dependency to 3.5.1 and redirects Monaco's ESM sanitizer module to that single locked package. The lockfile pins the 3.5.1 tarball and integrity digest.
- Build and postinstall run a TypeScript-AST source guard that rejects ODEI-owned browser code enabling `SAFE_FOR_TEMPLATES`, including static property writes, computed keys, accessors, and common reflection/mutation forms. Node regression tests cover these bypass forms and false positives.
- This is defense in depth, **not a vendor-fixed release and not proof that Monaco's emitted bundle/runtime is safe**. CVE-2026-155438 affects DOMPurify through 3.5.1 when `SAFE_FOR_TEMPLATES` is used in browsers supporting declarative partial updates; no tagged fixed release has been verified. Keep the dependency advisory visible and do not claim the CVE is closed.

- The web workspace pins TypeScript 6.0.3 for its JavaScript Compiler API. TypeScript 7.0's native compiler package does not expose that API; do not upgrade this dependency to 7.x without migrating the AST guard to a supported parser/API or adopting Microsoft's documented side-by-side compiler arrangement. The guard now fails with a direct diagnostic if an API-less compiler is installed.
- Required follow-up: inspect the installed Monaco sanitizer call sites and emitted production bundle, verify the runtime never enables template mode, run browser regression coverage, and replace the override/redirect with a vendor-tagged fixed release when available. CI must remain security-gated; do not suppress the audit or use a breaking Monaco downgrade.
