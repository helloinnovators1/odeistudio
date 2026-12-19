# NEXUS Multimodal Implementation Priorities and Codebase Audit

**Audit date:** 2026-12-19  
**Audited baseline:** `main` at the time of inspection  
**Repository:** `helloinnovators1/odeistudio`  
**Purpose:** Preserve the requested implementation order and record a source-grounded audit before adding multimodal runtime features.

## Requested implementation order (saved)

| Priority | Capability | Required outcome |
|---|---|---|
| 1 | Image and screenshot input | Paste, upload, drag-and-drop, desktop screenshots, annotations, multiple images |
| 2 | Voice dictation | Editable speech-to-text, push-to-talk, language selection, local Whisper option |
| 3 | Live voice conversation | Spoken agent responses, interruptions, progress updates, synchronized transcript |
| 4 | Video uploads | Video processing, audio transcription, sampled frames, timestamped analysis |
| 5 | Live camera and screen sharing | Real-time visual context during spoken agent sessions |

## Executive audit result

The inspected `main` implementation is a text-first NEXUS chat and repository-context workflow. It supports text messages, streamed text responses, explicitly selected workspace excerpts, bounded read-only inspection tools, and separate governed execution/task flows. The audit did **not** find an implemented image/media attachment transport, speech capture/transcription, realtime audio session, video upload/processing pipeline, or live camera/screen-share pipeline in the inspected production source.

This is a source audit, not a claim that every historical branch or external deployment was exhaustively runtime-tested. The Git tree inspected contained 362 tracked files. Primary source areas reviewed included the NEXUS web panel and chat client, API chat/runtime/model routing, Electron main/preload bridge, package manifests, and NEXUS architecture/API/operationalization documents. A broader path inventory also covered the API services and tests.

## Source findings

### Composer and web client

- `apps/web/src/NexusChatPanel.tsx` is a large (127,972-character) component. It manages text draft state, transcript, model selection, consent, explicit file/workspace excerpt selection, inspection, task plans, execution, and related project controls.
- Its `submitMessage` flow validates a text draft, optionally reads explicitly selected workspace files through the local companion, and sends message objects containing `role` and `content`. The visible message shape has no media attachment collection.
- Existing "attach" affordances refer to active file/workspace excerpts and governed code inspection, not image/audio/video media.
- The composer has no observed `MediaRecorder`, `getUserMedia`, `SpeechRecognition`, `speechSynthesis`, image clipboard handling, file drop media handling, or video capture implementation in the inspected component.
- `apps/web/src/nexus-chat.ts` validates text-only message objects and workspace excerpt objects; chat and stream requests use JSON and text/event-stream. No multipart media upload, media reference, image block, audio payload, or video payload contract was found.
- `apps/web/src/file-utils.ts` is not a media pipeline.

### API, model routing, and persistence

- `apps/api/odei_api/services/nexus_chat.py` requires message dictionaries containing exactly `role` and `content` strings. It prepares text plus selected workspace excerpts and calls the Responses API. The stream emits text deltas.
- `apps/api/odei_api/services/agent_runtime.py` implements a bounded tool loop for explicitly attached read-only repository context. It is not a realtime audio/video session manager.
- `apps/api/odei_api/services/nexus_conversations.py` and conversation store persist NEXUS conversation history; the inspected message contract is text-oriented.
- `apps/api/odei_api/model_client.py` exposes server-configured OpenAI and OpenAI-Responses-compatible model routes, returning safe public model metadata. The model catalog does not declare input/output modalities, audio/video support, realtime transport, transcription, TTS, VAD, frame limits, or media limits.
- `apps/api/odei_api/config.py` has server-side model and provider configuration, but no dedicated STT/TTS/realtime/media-storage/transcoding configuration was found in the inspected settings.
- `apps/api/odei_api/main.py` contains authenticated API and NEXUS routes, but the inspected route inventory did not reveal a media upload, media processing, realtime session-token, or video analysis endpoint.
- No media-specific MongoDB collection/store, object-storage adapter, signed media URL workflow, or media job worker was found in the reviewed NEXUS/API source inventory.

### Desktop capture and bridge

- `apps/desktop/main.cjs` exposes workspace file operations, browser view controls, terminal operations, and related desktop functions. The inspected source imports Electron `dialog`, `BrowserWindow`, `WebContentsView`, and IPC facilities; no screenshot capture, `desktopCapturer`, microphone/audio device bridge, or camera/screen streaming handler was found.
- `apps/desktop/preload.cjs` exposes a constrained desktop bridge through `contextBridge`. Its reviewed API does not expose screenshot capture, microphone, camera, video, or media-file transfer capabilities.
- `apps/web/src/desktop-bridge.d.ts` likewise does not declare those multimodal desktop capabilities.

## Capability-by-capability status

| Priority | Status on inspected main | Evidence / missing implementation |
|---|---|---|
| 1. Image and screenshot input | **Not implemented in inspected runtime** | No image payload or media attachment schema in chat client/API; no image upload/storage route; no screenshot capture/annotation flow in Electron bridge. |
| 2. Voice dictation | **Not implemented in inspected runtime** | No microphone capture, speech recognition/STT adapter, editable transcript insertion, language selection, or local Whisper endpoint integration. |
| 3. Live voice conversation | **Not implemented in inspected runtime** | No realtime session broker, WebRTC/WebSocket voice transport, TTS/audio output, VAD, interruption, or transcript event protocol. |
| 4. Video uploads | **Not implemented in inspected runtime** | No video upload route, media validation/transcoding worker, audio extraction, keyframe sampling, OCR/transcription, or timestamped frame references. |
| 5. Live camera and screen sharing | **Not implemented in inspected runtime** | No capture permissions/session UI, camera/screen stream bridge, bounded frame sampler, or realtime visual session integration. |

"Not implemented in inspected runtime" is deliberately scoped to the source reviewed on `main`; it is not a statement about third-party plugins or uninspected branches.

## Existing foundations to reuse

- Authenticated, organization/project-scoped NEXUS API requests and owner-scoped conversations.
- Server-side provider credential resolution; provider secrets are not returned to the browser.
- Text streaming with cancellation and bounded message/context/output sizes.
- Explicit cloud-model consent and explicit workspace excerpt selection.
- Local companion and Electron IPC security boundary.
- Isolated execution workers, durable task/event stores, tenant/project binding, audit records, approval controls, and cancellation patterns.
- Existing repository inspection and governed execution should remain authoritative. Multimodal input must not create a bypass around NEXUS approval and audit controls.

## Gaps and required implementation contracts

### A. Shared multimodal message contract

Introduce versioned message content parts and durable attachment references without breaking existing text-only conversations. Each media reference must bind to authenticated principal, organization, project, conversation, message, and processing job. Define strict MIME, byte, duration, dimensions, count, and total-context limits. Keep media bytes out of MongoDB documents; store them in private object storage and persist tenant-scoped metadata, content hash, timestamps, retention, and processing status.

### B. Image/screenshot

- Browser: paste, file picker, drag/drop, preview, removal, multiple images, accessible progress/errors.
- Desktop: secure window/region capture through a narrowly scoped IPC API, with explicit permission and user action.
- Annotation: crop, arrows, text, and numbered callouts; persist normalized annotation metadata alongside the image.
- API: authenticated upload-intent and completion endpoints, short-lived signed URLs, MIME sniffing, malware scanning, private storage, thumbnail generation.
- Model adapter: capability-check before upload/send; route image blocks only to models declaring image input.
- Tests: spoofed MIME, oversized files, malformed images, cross-tenant IDs, revoked/expired URLs, cancellation, multiple images, clipboard/drop, permission denial.

### C. Voice dictation

- Browser/desktop capture with explicit microphone permission, device/language selection, push-to-talk and start/stop modes.
- STT provider interface with cloud and local Whisper-compatible implementations.
- Editable transcript inserted into the existing composer; never auto-send on transcription completion.
- Cancellation, retry, offline, timeout, unsupported language, permission-denied and audio-size tests.
- Do not send microphone audio to providers without clear consent and disclosure.

### D. Live voice

- Realtime session broker with ephemeral client credentials; provider keys remain server-side.
- WebRTC/WebSocket transport adapter, VAD/turn detection, transcript event synchronization, TTS, mute, hang-up, barge-in, reconnect.
- Durable NEXUS task state independent of ephemeral audio socket state.
- Voice tool requests must use the same approval, principal/project binding, one-use consumption, and audit path as typed requests.
- Visible approval previews and explicit cancellation/continue behavior for running tasks.

### E. Video upload

- Authenticated private upload, container/codec validation, size/duration limits, malware scanning.
- Isolated worker for audio extraction, transcription, keyframe/scene sampling, optional OCR, and timestamped segment metadata.
- Configurable sampling density and resolution with cost/quota controls.
- User-visible processing, cancellation, retry, transcript, keyframe strip, and timestamp navigation.
- Never decode/transcode arbitrary user media in the public API process.

### F. Live camera and screen

- Separate opt-in controls for camera and screen; visible active-sharing indicator and immediate stop.
- Provider capability and region checks before session start.
- WebRTC or provider-supported transport, bounded frame sampling, timestamps, optional audio transcript.
- Revoke streams and temporary credentials on stop/disconnect; recover the underlying NEXUS task independently.
- Tests for permission denial, source switching, disconnect, browser/desktop differences, and stream leakage.

## Recommended delivery plan

1. **Image and screenshot input** — deliver the first usable visual workflow and establish secure attachment storage and capability routing.
2. **Voice dictation** — reuse the existing text composer and model path; keep transcription editable and user-confirmed.
3. **Live voice conversation** — introduce realtime transport only after the shared message/task event model and provider capability registry exist.
4. **Video uploads** — build on the media storage and isolated processing worker established for images/audio.
5. **Live camera and screen sharing** — last, because it has the largest real-time privacy, resource, transport, and lifecycle surface.

## Cross-cutting security and operational gates

- Provider capability registry: input/output modalities, realtime, STT, TTS, VAD, transport, supported languages, media limits, and model-specific constraints.
- Explicit per-modality provider disclosure, retention settings, and user opt-in; do not train on user media by default.
- Tenant/project/conversation binding and short-lived signed media URLs; no credentials in browser code.
- Malware scanning, MIME sniffing, codec validation, bounded decompression, quotas, isolated workers, lease fencing, idempotency, cancellation, and bounded retries.
- Retention/deletion and audit trails for media records and derived artifacts.
- No modality may enable write-capable NEXUS tools or bypass the approval-to-execution security/recovery acceptance gate.

## Audit limitations

- The audit is based on GitHub's `main` tree and retrieved source files on 2026-12-19. The tree contained 362 tracked files and was not truncated.
- This was a targeted whole-repository path inventory plus deep source inspection of the NEXUS composer/client, API chat/runtime/model/config, desktop bridge, and NEXUS documentation. It was not a full line-by-line review of all unrelated MAC/MAD/project modules.
- Search APIs returned no exact matches for several browser media primitives; conclusions are cross-checked against the retrieved primary source files and message/API contracts.
- No build, test suite, live provider call, browser permission flow, or deployed environment was exercised during this source-only audit.
- Historical branches may contain experiments not merged into `main`; they are not evidence of production capability.

## Immediate next engineering work

Before adding all five modalities, implement the shared versioned attachment/message contract and private media storage/upload lifecycle, then image/screenshot input end-to-end. Keep the work in small PRs with exact-head tests. Do not add browser-only mock capability claims or expose provider secrets. Keep write-capable tools gated until the separate NEXUS durable approval-to-execution lifecycle passes its security and recovery acceptance tests.
