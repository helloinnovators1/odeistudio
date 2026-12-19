# NEXUS multimodal implementation and acceptance plan

Status: Stage 1 contract validation started; all end-user modalities remain unavailable until their gates pass.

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

### Current slice
- `nexus_attachments.py` defines strict JPEG/PNG/WebP/GIF reference types.
- MIME declarations are checked against file signatures; SVG and unknown types are rejected.
- Image bytes are limited to 10 MiB; a message may reference at most eight images.
- Attachment IDs, SHA-256 digests, dimensions, and extra/public URL fields are validated.
- A helper binds the reference MIME, byte count and digest to the exact bytes.

### Remaining implementation
1. Add private storage adapter (MongoDB GridFS or private object storage) with opaque server-generated keys.
2. Add authenticated upload initiation, streaming upload, finalize, status, download and deletion operations.
3. Enforce exact principal/org/project/conversation ownership in every operation; authorize the conversation before accepting media.
4. Quarantine until a configured malware scanner returns a clean verdict. No scanner means no model access.
5. Decode in a resource-limited worker; derive dimensions server-side, reject decompression bombs and malformed/truncated files.
6. Add versioned multimodal message blocks containing attachment IDs only. Resolve IDs to bytes server-side and verify tenant scope, digest and clean verdict immediately before model dispatch.
7. Add browser file picker, clipboard paste and drag/drop with progress, cancel, retry and removal.
8. Add explicit Electron screenshot capture through a narrowly scoped preload IPC API. Require a user gesture, show the selected display/window, preview before upload and never capture silently.
9. Add annotations as separate immutable, bounded metadata (normalized coordinates, text, arrows/shape allowlist); never modify original bytes.
10. Add retention/cleanup for abandoned uploads, failed scans, deleted conversations and projects.

### Acceptance gates
- Cross-tenant, cross-project, cross-conversation and cross-owner access attempts fail.
- MIME spoofing, SVG, malformed files, oversized bytes, oversized decoded pixels, duplicate IDs, expired uploads and replayed finalize requests fail safely.
- Scanner unavailable/timeout/error keeps media quarantined.
- A changed payload fails digest verification.
- No storage URL/key or media bytes appear in browser message history, logs or audit events.
- Upload cancellation, process restart, cleanup and deletion are idempotent.
- Provider request tests prove only authorized clean images reach supported image-capable models.

## 2. Voice dictation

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
