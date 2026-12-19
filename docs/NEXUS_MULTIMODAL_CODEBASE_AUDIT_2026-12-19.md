# NEXUS Multimodal Codebase Audit: Image, Voice, and Video

**Audit date:** 2026-12-19  
**Repository:** helloinnovators1/odeistudio  
**Product:** ODEI Studio / NEXUS  
**Inspected candidate:** PR #202, branch feat/nexus-real-local-demo-runtime  
**Candidate commit observed in PR metadata:** 0cfe1dae1f1edd09a7ca532dbd706b28586af93c  
**Scope:** Web composer and chat transport, desktop bridge, API chat service and model routing, conversation persistence, privacy preferences, provider capability documentation, package manifests, and API service/test inventories.

## Executive conclusion

The inspected NEXUS candidate has a substantial foundation for **text chat, selected repository/workspace context, authenticated conversations, local companion operations, task orchestration, and governed execution**. It does **not** yet contain a complete multimodal media pipeline for the five requested capabilities.

The main naming trap is that existing “attachments” are primarily **selected workspace file excerpts** or a consented **workspace snapshot ZIP**. These are not general image/audio/video attachments and do not prove that a model receives visual or audio content.

The five capability areas are assessed below. “Not found” means not present in the inspected source paths and repository inventories; it is not a claim that no experimental code exists anywhere in every historical branch.

## Findings by requested priority

### 1. Image and screenshot input

**Status: NOT IMPLEMENTED as a multimodal NEXUS input path (partial adjacent foundations only).**

What exists:
- The composer can explicitly select the active workspace file and up to five repository excerpts. The code comments explicitly prohibit silently enumerating or uploading the workspace.
- A separate task flow can upload a filtered workspace snapshot ZIP after explicit user consent.
- Desktop companion exposes workspace/file operations, and the web bridge has a typed API for local workspace interaction.
- Model-provider capability documentation lists vision as a possible global capability.

What is missing in the inspected path:
- No general image file picker, clipboard image paste, drag/drop image ingestion, image preview/lightbox, or image attachment contract in the NEXUS composer.
- No image-specific MIME sniffing, dimension/pixel limits, image normalization, thumbnail generation, private media-object storage, or image attachment IDs.
- No screenshot capture or region/window capture API in the desktop preload/bridge contract.
- The NexusChatRequest transport contains text messages and workspaceFiles with path/content; it does not carry image blocks or media references.
- The API chat service validates text messages and text workspace excerpts; the inspected run_nexus_chat and streaming path construct text-only Responses input.
- The provider capability matrix's generic vision label is not enough: it does not establish per-model image support in the chat request/dispatch path.

Implication: the UI could display an “image” control only after a real upload, persistence, authorization, and provider-routing contract exists. A file attachment must not be converted to a local path string and assumed to be model-visible.

### 2. Voice dictation

**Status: NOT IMPLEMENTED in the inspected NEXUS composer/desktop bridge.**

What exists:
- Text composer, message streaming, cancellation, and conversation transcript foundations.
- A provider capability vocabulary includes audio_input and audio_output, but that is a capability taxonomy, not a working speech adapter.

What is missing:
- No microphone permission/device-selection flow in the composer.
- No MediaRecorder, getUserMedia, speech-recognition adapter, transcription API, or audio upload contract found in the inspected composer and bridge.
- No editable transcript state, push-to-talk control, language selection, retry/cancel, or local Whisper endpoint integration.
- No backend transcription endpoint, audio job, or provider-neutral STT interface found in the inspected API services.

Implication: implement dictation as a separate speech-to-text adapter that writes into the existing editable draft. Transcription completion must not auto-submit.

### 3. Live voice conversation

**Status: NOT IMPLEMENTED in the inspected NEXUS runtime.**

What exists:
- Text-based authenticated conversation persistence and streaming.
- Server-side model routing with secret resolution; browser-facing model catalog exposes public metadata, not provider keys.
- Durable task/execution lifecycle separate from a transient browser connection.

What is missing:
- No WebRTC/WebSocket realtime voice session broker, ephemeral realtime credentials, audio input/output event protocol, VAD, turn detection, barge-in, or TTS playback path found in inspected code.
- No synchronized speech/transcript event model, voice session lifecycle, device mute/hang-up controls, or reconnect/resume behavior.
- No explicit policy bridge between realtime function/tool calls and the existing NEXUS approval/consumption path.

Implication: live voice should be a modality adapter over the existing conversation/task lifecycle. The audio socket is ephemeral; durable NEXUS task and approval state remains authoritative. Voice must not grant tool authority.

### 4. Video uploads

**Status: NOT IMPLEMENTED in the inspected NEXUS runtime.**

What exists:
- Workspace snapshot ZIP upload for a distinct repository execution workflow. It is not video upload.
- Existing isolated execution worker and task infrastructure are useful foundations for media-processing jobs, but are not currently video processors.

What is missing:
- No video file attachment contract, video MIME/container validation, duration/size limits, audio-track extraction, frame sampling, scene detection, OCR, timestamped frame metadata, or video processing worker found.
- No video preview, keyframe strip, transcript/timecode UI, or “analyze this segment” interaction found.
- No evidence that model routing accepts timestamped video frames/audio segments as one media context.

Implication: video upload needs an isolated media-processing worker and durable, timestamped media-segment references. Do not process large videos inside FastAPI request handlers.

### 5. Live camera and screen sharing

**Status: NOT IMPLEMENTED in the inspected NEXUS runtime.**

What exists:
- Desktop companion and browser companion concepts, local workspace operations, and a browser state integration.
- These are not equivalent to a live camera or screen-share media track.

What is missing:
- No camera/microphone capture session, getDisplayMedia screen capture, WebRTC live media transport, frame sampler, visible active-sharing lifecycle, stop/revoke control, or media consent state found in the inspected composer and desktop bridge.
- No live visual context protocol or provider adapter that forwards bounded frames into a model session.
- No separate permission and retention handling for camera, microphone, and screen capture.

Implication: treat live screen and camera as separate opt-in capabilities. Display a persistent sharing indicator and a one-action stop control. Keep screen content scoped to the user's explicit selection.

## Cross-cutting code observations

### Composer and transport

Inspected:
- apps/web/src/NexusChatPanel.tsx — blob SHA 05d4358d7cb0313702ca46ee0e737b85eb026801
- apps/web/src/nexus-chat.ts — blob SHA 8d9e057e9f0accc6bb085360ed419e87de2c5446
- apps/web/src/nexus-chat-panel.css — blob SHA dc4afadf8cf9c97dd83bb0f67c2c7a31df0f80

The composer maintains text messages, selected workspace excerpts, selected repository context, task consent, and streaming state. The transport contract has messages, workspaceFiles, conversation/model/mode identifiers, and explicit cloud-consent fields. There is no typed attachments or media field in this contract.

### API chat and conversation persistence

Inspected:
- apps/api/odei_api/services/nexus_chat.py — blob SHA 58d7763377824430706b8f25dd4f7b1a23f047bc
- apps/api/odei_api/services/conversation_store.py — blob SHA 7065dfcdca8d701c6f3b0eb849ae2a112cfe563a
- apps/api/odei_api/model_client.py — blob SHA ed01c51dcc5fef061bdaf123a6bf74d1be6adfc6

The chat service enforces bounded text messages and bounded text excerpts, redacts secrets, and runs read-only Ask/Debug model calls without tools. Conversation persistence stores owner/project-scoped message records. Neither service defines media objects, media authorization, attachment resolution, or multimodal message blocks.

### Desktop bridge

Inspected:
- apps/desktop/main.cjs — blob SHA 7c5e4520d74e2621e115d3517249d33b29d46737
- apps/desktop/preload.cjs — blob SHA 451ca87ce936075383b9ffb6691e6537f091da64
- apps/web/src/desktop-bridge.d.ts — blob SHA 86a71b088cc62959ef91aa8f440c7ab86fbf9250

The bridge exposes settings, local model operations, workspace and companion functions, and browser state. The inspected preload/typed bridge does not expose camera/microphone capture, screen capture, screenshot capture, or media upload functions.

### Privacy preferences

Inspected apps/api/odei_api/services/nexus_privacy_preferences.py — blob SHA 37e34275450b2b23a8d7dc1d028b873ec72c9613.

Account-scoped, versioned contribution preferences exist for sharing chats, coding sessions, and code snippets. The API explicitly returns collection_active: false and collection_status: not_implemented. These preferences are not a media consent/retention system and do not prove an active training pipeline. A multimodal rollout needs explicit per-modality provider disclosure, capture consent, retention/deletion, and provider data-handling controls.

### Provider capability mismatch

Inspected docs/ODEI_MODEL_PROVIDER_CAPABILITY_MATRIX.json — blob SHA 149967c6e96751bb94eca6f13a1d0efc3318aef7.

The matrix enumerates capabilities such as vision, audio input, and audio output. That vocabulary is useful, but the inspected chat transport and runtime do not yet route media payloads. The capability matrix should be made provider/model-specific and backed by adapter conformance tests before UI controls rely on it.

### Existing adjacent infrastructure

Useful foundations that should be reused:
- Authenticated, tenant/project/owner-scoped conversations.
- Secret-redacted bounded chat and streamed text responses.
- Server-side model credential resolution.
- MongoDB-backed tasks, execution workers, cancellation, lease fencing, and audit events.
- Private workspace companion boundary and explicit user consent for repository context uploads.
- Existing provider registry and capability vocabulary.

Do not add a competing orchestration framework. Media jobs should be task types handled through ODEI-owned job contracts and isolated workers.

## Implementation backlog derived from the audit

### P0 — establish media contract and capability truth
1. Add a versioned media attachment schema: opaque attachment ID, tenant, project, conversation, owner principal, media kind, MIME, byte size, checksum, storage key, processing status, retention deadline, and creation time.
2. Add private object storage abstraction and short-lived, scoped upload/download grants; never expose storage/provider credentials to the browser.
3. Add server-side provider/model capability records with input/output modalities, transport, size/duration limits, resolution, frame rate, and supported locales.
4. Add media authorization and audit tests for cross-tenant/project/conversation denial, expiry, deletion, and replay.
5. Keep existing text-only chat behavior unchanged until the new contract is explicitly enabled.

### P1 — images and screenshots
1. Browser image upload, paste, drag/drop, previews, removal, and multiple-image composition.
2. MIME sniffing, file size, pixel count, decode safety, metadata stripping, and isolated thumbnail processing.
3. Image references in authenticated chat requests; API resolves and authorizes them before building model-specific image blocks.
4. Desktop screenshot capture for selected window/region with explicit user action and redaction/crop before send.
5. Provider capability gating and browser/desktop end-to-end tests.

### P2 — voice dictation
1. Microphone permission and device selection.
2. Push-to-talk/start-stop capture with visible recording state and immediate cancel.
3. Provider-neutral STT adapter with cloud and local Whisper-compatible routes.
4. Editable transcript in the composer; explicit user send only.
5. Language selection, permission-denied, offline, timeout, duration, and cancellation tests.

### P3 — live voice conversation
1. Realtime session broker with short-lived client credentials.
2. WebRTC/WebSocket transport, VAD/turn events, interruption, mute, hang-up, reconnect.
3. Synchronized transcript and spoken response events on the existing conversation.
4. Agent task continuation/recovery independent of the realtime socket.
5. Visible approval prompts and the exact existing authorization path for any tool call.

### P4 — video uploads
1. Upload validation for actual container and codecs, size, and duration.
2. Isolated worker for audio extraction, frame sampling, scene changes, OCR, and transcription.
3. Timestamped media segment/keyframe references with user-visible progress and cancellation.
4. Provider-specific multimodal request construction and cost controls.
5. Tests for malformed media, resource exhaustion, cancellation, restart recovery, and tenant isolation.

### P5 — live camera and screen sharing
1. Separate camera and display-capture permission flows.
2. Persistent visible sharing indicator and one-action stop/revoke.
3. Realtime transport and bounded frame sampler with configurable resolution/frequency.
4. Timestamped frame context attached to the same conversation.
5. Explicit provider support, quota/cost controls, and permission/network-loss tests.

## Non-negotiable safety invariants

- Media bytes remain private and tenant/project/conversation scoped.
- Provider and object-storage secrets never enter browser bundles, logs, or model prompts.
- No background camera/microphone/screen capture.
- Capture is explicit, visible, cancellable, and revocable.
- Media processing is isolated, bounded, cancellable, idempotent, and restart-recoverable.
- User media is not used for model training by default; provider disclosures and retention controls are explicit.
- Spoken or visual instructions do not grant write permissions.
- Existing NEXUS approval-to-execution, exact principal/project binding, one-use approval consumption, audit, and recovery gates remain mandatory.
- Keep NEXUS write-capable tools disabled until the separate lifecycle security/recovery acceptance is satisfied.

## Validation and limitations

- This is a source audit of the NEXUS feature candidate branch and the named paths/inventories, not an execution of the full repository test suite.
- File contents were fetched from GitHub at the recorded blob SHAs; no local checkout or build was run in this audit.
- The current PR #202 feature branch is open and Draft, not merged into protected main. Its implementation status must not be described as production deployment.
- The five requested modalities are not implemented end to end in the inspected candidate. Adjacent text, workspace, task, and provider foundations are reusable.
