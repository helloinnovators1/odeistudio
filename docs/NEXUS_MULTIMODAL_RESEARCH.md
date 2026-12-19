# NEXUS Multimodal Research: Voice, Images, and Video

**Research snapshot:** 2026-12-19  
**Scope:** Public product documentation and changelogs for Cursor, Claude/Claude Code, GitHub Copilot/VS Code, OpenHands, OpenAI GPT-Live, and Gemini Live. This is a product and architecture comparison, not a claim that every feature is available on every plan or platform.

## Executive findings

Modern coding agents are converging on three distinct but connected interaction paths:

1. **Voice dictation** converts speech into editable text in the existing composer. It is low-complexity, works with the existing chat/model/tool pipeline, and should remain available independently of spoken conversation.
2. **Live voice conversation** is a stateful, duplex session: the user speaks, the agent speaks back, can be interrupted, and delegates coding or tool work to the existing agent backend. It requires session lifecycle, VAD/turn-taking, audio streaming, transcript synchronization, and explicit tool-approval handling.
3. **Visual context** includes uploaded images, screenshots, annotated screenshots, selected UI elements with DOM/component metadata, and live camera/screen frames. Video is usually handled as a timestamped sequence of sampled frames plus optional audio/transcript—not as one giant image or opaque attachment.

The strongest pattern is **one conversation composer and persistent agent session, with modality-specific capture/processing adapters**. Voice and visual interfaces should feed the same NEXUS conversation/task lifecycle, not create separate agents with weaker authorization.

## Competitive landscape

| Product | Voice | Image / visual input | Video / live visual |
|---|---|---|---|
| **Cursor** | Separates dictation from two-way voice chat. Dictation uses batch speech-to-text; voice chat lets users talk to agents while work continues and hear concise progress updates. | Image attachments and a visual Design Mode. Design Mode can select elements, multi-select, draw/annotate, and combine element identity/DOM/component/style context with a screenshot. | Reviewed public coding-agent material emphasizes screenshots and visual browser context. I did not find authoritative evidence in the reviewed sources that ordinary Cursor agent chat accepts arbitrary uploaded video files. Do not represent this as a confirmed absence. |
| **Claude / Claude Code** | Claude voice mode supports spoken conversations, voice choice/language, switching between text and voice in the same thread, tool use, and task continuation. Claude Code voice calls were announced in beta on web and desktop on 2026-12-15; permission and plan approvals remain visible. | Claude supports JPEG, PNG, GIF, and WebP image uploads; API supports base64, URL, or reusable Files API IDs. Multiple images can be jointly analyzed. | Reviewed official upload/vision documentation describes image and document uploads, not a general video-upload workflow for Claude Code. |
| **GitHub Copilot / VS Code** | VS Code documents built-in dictation and an experimental spoken Voice Mode. Voice Mode reads agent responses aloud, accepts follow-ups, uses the selected chat/agent session and model, and exposes transcript, mute, voice, language, and microphone controls. | Copilot Vision supports image and PDF attachments in Ask, Plan, and Agent modes. VS Code supports window/region screenshots and image markup/cropping. | Reviewed official Copilot/VS Code documentation describes screenshot capture and image context; it does not establish general video attachment or live video agent chat. |
| **OpenHands Agent Canvas / SDK** | Agent Canvas offers optional microphone dictation. Browser Web Speech can be used if no transcription endpoint is configured; desktop requires a configured transcription endpoint. An OpenAI-compatible endpoint such as a local Whisper server can be configured. | Image attachments render as thumbnails with a lightbox; the SDK exposes image content and multi-image input. | Reviewed Agent Canvas conversation documentation does not establish a built-in live video chat or generic video-upload analysis path. Its backend/workspace separation is useful for NEXUS architecture. |
| **OpenAI GPT-Live** | Full-duplex spoken conversation; it can listen while speaking and delegate work to a backend agent. It supports interruption and backend work continuing or being cancelled according to application policy. | Realtime sessions support image input as message content. | GPT-Live-1.2 accepts live video alongside microphone audio over one WebRTC connection. Video is input-only. Delegation can sample up to eight camera frames for a downstream Responses model; the live video track itself is not handed to the backend. |
| **Google Gemini Live** | Low-latency bidirectional audio over a stateful WebSocket, with audio transcription, VAD, and multilingual switching in the documented current model family. | Visual input is accepted as JPEG frames. | Gemini Live documents live audio/video interaction, including camera and screen broadcasts. The cited guide describes video as JPEG frames at approximately 1 FPS and exposes media-resolution controls to balance detail and token cost. |

### What the products teach us

- **Do not conflate dictation and voice chat.** Cursor and VS Code explicitly separate speech-to-text from spoken agent conversation. Keep both controls.
- **Voice must be attached to the existing agent session.** Claude Code, Cursor, and VS Code make spoken interaction a surface over the same coding task/session, not an unrelated assistant.
- **The user must be able to interrupt.** Full-duplex systems support barge-in, mute, stop, and turn-taking. Long-running tool work needs an explicit continue/cancel policy.
- **Visual prompts are richer than a file upload.** Cursor Design Mode and VS Code screenshot markup add selected element, region, annotations, and application context alongside pixels.
- **Video needs a sampling/transcription strategy.** Live video APIs do not necessarily pass a raw video stream to the coding agent. OpenAI's documented delegation path samples frames; Gemini's Live guide describes low-rate JPEG frames.
- **Open source systems expose provider choice.** OpenHands supports browser dictation or a configurable OpenAI-compatible transcription endpoint, including a local Whisper deployment.
- **Do not promise modality support based only on a model name.** Each selected provider/model must declare input/output modalities and limits, and the UI must gate controls accordingly.

## Recommended NEXUS design

### 1. Shared multimodal composer

Keep one composer for Ask, Plan, Agent, and Debug. Add independent actions:

- **Dictate:** microphone icon; transcribe to editable draft; user confirms before sending.
- **Voice call:** waveform/phone icon; starts a live spoken session; transcript remains visible in the same thread.
- **Attach image:** paste, drag/drop, file picker, clipboard, and desktop screenshot capture.
- **Capture/annotate:** screenshot window/region; crop, draw, arrow, text, and numbered callouts.
- **Attach video:** upload supported video files; show duration, thumbnail, and processing status.
- **Share live camera/screen:** optional live session capability, clearly indicated while active.

Each attachment should be addressable from the conversation with a stable attachment ID, not just a transient browser blob.

### 2. Voice pipeline

**Dictation path**

Browser/desktop microphone → permission and device selection → capture → STT adapter (cloud or local) → editable transcript in composer → explicit send → normal NEXUS model/tool loop.

Requirements:
- Push-to-talk and start/stop modes.
- Recording waveform, elapsed time, cancel, retry, and transcript editing.
- Language selection and auto-detect where provider supports it.
- Configurable provider/model, including local Whisper-compatible endpoints.
- No automatic send on transcription completion.
- Preserve the original transcript and any corrected text according to retention settings.

**Live voice path**

Client microphone/speaker → WebRTC or provider-supported WebSocket → realtime voice adapter → session transcript/events → existing NEXUS conversation and task coordinator → approved backend tools → spoken progress/result.

Requirements:
- VAD, end-of-turn detection, echo/noise handling, mute, hang-up, reconnect, and barge-in.
- Text transcript synchronized with spoken turns.
- Short progress summaries while tools run; do not read long diffs or logs aloud by default.
- Keep approval prompts, command previews, diffs, and destructive-action confirmations visible in the UI. Voice must never bypass them.
- On disconnect/restart, recover the durable NEXUS task/session state; do not assume the audio socket is durable.
- Separate live-session cost/usage from downstream model and tool usage.

### 3. Image and screenshot pipeline

Upload/paste/capture → MIME and size validation → malware/content scanning → private object storage → image metadata and optional thumbnails → model-capability routing → image + user prompt + relevant repository context.

Support common formats where the selected model accepts them: JPEG, PNG, WebP, GIF, and HEIC/HEIF only when the chosen provider/normalizer supports them. PDF should be a separate document path, not silently treated as a raster image.

For coding workflows, support:
- Screenshot of error, terminal, browser, simulator, or IDE.
- UI mockup and reference image.
- Multiple labeled images for before/after comparisons.
- Region annotations and callouts.
- Browser element selection with safe DOM metadata (selector/path, accessible role/name, bounding box, computed layout details) plus screenshot.
- Explicit user prompt linking each image to its intended task.

Do not send hidden browser state, cookies, passwords, tokens, or unrelated page content as visual context.

### 4. Video pipeline

**Uploaded video**

Upload → validate container/codec/duration/size → malware scan → private object storage → extract audio track and metadata → sample keyframes at configurable intervals / scene changes → optional OCR and speech transcription → timestamped multimodal segments → selected model/agent context.

**Live video / screen share**

Explicit user opt-in → visible active-sharing indicator → WebRTC or provider stream → bounded frame sampler → optional audio transcription → timestamped event/frame references → realtime model or downstream vision model → NEXUS conversation.

Requirements:
- Start with common MP4/WebM input where supported; validate actual codecs instead of trusting file extensions.
- Use keyframe/scene sampling and configurable frame-rate/resolution caps; do not send every frame by default.
- Preserve timestamps so the agent can cite “00:32” and the user can jump to the relevant point.
- Offer user-selectable low/medium/high visual detail and sampling density, with estimated cost/processing time.
- Provide transcript, chapter/keyframe strip, and “analyze this segment” interaction.
- Treat audio and video permissions separately; stop camera/screen capture immediately when sharing ends.
- Live camera is not equivalent to arbitrary video upload. Expose these as distinct capabilities.

### 5. Provider abstraction and capability registry

Add provider-neutral capability metadata rather than hardcoding UI behavior to provider names:

- Input modalities: text, image, audio, video, screen.
- Output modalities: text, audio, image, video.
- Realtime, transcription, TTS, VAD, and function-calling support.
- Maximum image count, image dimensions/resolution tiers, audio duration, video duration, frame rate, and context limits.
- Supported transports: HTTP, WebSocket, WebRTC.
- Region, language, retention, data residency, and provider-specific pricing metadata where known.

Use provider adapters for OpenAI-compatible STT/TTS, OpenAI Realtime/GPT-Live, Gemini Live, and local Whisper/Ollama-compatible services. Keep the NEXUS orchestrator, MongoDB-backed task state, tenant isolation, approvals, execution worker, and audit architecture authoritative. Do not introduce a competing orchestration framework.

### 6. Storage, security, privacy, and governance

- Store media in private object storage; keep only tenant-scoped metadata, references, hashes, timestamps, processing state, and retention policy in MongoDB.
- Use short-lived signed upload/download URLs; never expose provider keys or storage credentials in browser code.
- Bind every media record and processing job to the authenticated principal, tenant, project, conversation, and task.
- Enforce MIME sniffing, extension/container consistency, file-size/duration limits, malware scanning, decompression limits, and safe thumbnail/transcode workers.
- Run transcoding, frame extraction, OCR, and large media processing in isolated workers, not the public API request process.
- Apply lease fencing, idempotency, cancellation, resource quotas, and bounded retries to media jobs.
- Encrypt media at rest and in transit; support retention/deletion, user export, and audit trails.
- Disclose which provider receives audio/video/images before first use; provide opt-in controls and privacy/retention settings.
- Never train on user media by default. Honor provider retention settings and document any provider-side exceptions.
- Live camera/screen capture must have an obvious indicator and a one-action stop control.
- Voice-triggered tool actions use the same exact approval, principal/project binding, one-use consumption, and audit path as typed commands.
- No write-capable NEXUS tool is enabled by the mere presence of a multimodal provider.

## Delivery sequence for ODEI Studio

### Phase 0 — inventory and capability truth
1. Audit current composer, attachment endpoints, storage, provider registry, desktop shell, conversation event schema, and current voice controls.
2. Build a provider capability registry and expose only capabilities actually implemented and configured.
3. Add modality-specific telemetry, quota accounting, and privacy disclosures.

### Phase 1 — images and screenshot context
1. Reliable image upload/paste/drop and thumbnail/lightbox.
2. Model capability routing and unsupported-model feedback.
3. Desktop screenshot window/region capture and annotation.
4. Persist attachment metadata and tenant-scoped object references.
5. Test image context in Ask, Plan, Agent, and Debug modes.

### Phase 2 — dictation
1. Browser and desktop microphone capture.
2. Provider-neutral STT interface; local Whisper-compatible option.
3. Editable transcript, language/device selection, cancel/retry, and explicit send.
4. Permission-denied, offline, timeout, and oversized-audio tests.

### Phase 3 — live voice agent
1. WebRTC/WebSocket session broker with ephemeral client credentials.
2. Full-duplex audio, transcript events, VAD, interruption, mute/hang-up.
3. Delegate work to the existing NEXUS lifecycle and preserve visible approvals.
4. Durable task recovery independent of realtime socket state.
5. Cost, quota, retention, and security acceptance before rollout.

### Phase 4 — video
1. Upload pipeline with isolated metadata/audio/keyframe extraction.
2. Timestamped keyframe and transcript references in conversation context.
3. Live camera/screen sharing only for providers that explicitly support it.
4. Frame sampling, cost guardrails, cancellation, and user-visible sharing state.
5. Verify downstream agent delegation and tool approvals remain unchanged.

### Acceptance criteria

- A user can dictate, edit, and send text without starting a live voice session.
- A user can start a spoken session, interrupt it, switch to text, and resume the same conversation.
- Spoken requests cannot execute write-capable tools without the existing approval lifecycle.
- A user can attach multiple images, annotate a screenshot, and receive a response grounded in the supplied visual context.
- A user can upload a video and receive timestamped observations; live camera/screen sharing is a separately gated capability.
- Unsupported model/modality combinations fail clearly before upload/streaming.
- Media jobs are tenant/project/conversation-bound, cancellable, idempotent, and recoverable after worker restart.
- No media bytes, provider secrets, or cross-tenant attachment references leak into browser logs, API logs, or model context.
- Retention/deletion and privacy choices are tested end to end.
- Tests cover browser and desktop permission denial, interrupted streams, network loss, malformed media, quotas, malicious files, and concurrent cancellation.
- No write-capable tools are enabled until the durable NEXUS approval-to-execution lifecycle passes its separate security and recovery gates.

## Sources

1. Cursor, [Voice Chat with Agents](https://cursor.com/changelog/voice-chat) — dictation vs realtime voice chat, agent progress updates, privacy mode.
2. Cursor, [Tiled Layout and Upgraded Voice Input](https://cursor.com/changelog/3-1) — batch STT, recording controls, waveform, cancel/confirm.
3. Cursor, [Direct agents with visual prompts in Design Mode](https://cursor.com/blog/design-mode) — element selection, DOM/component metadata, screenshot context, annotations, voice narration.
4. Anthropic, [Use voice mode](https://support.claude.com/en/articles/11101966-use-voice-mode) — voice conversation, languages, tools, text/voice continuity, Claude Code voice call details.
5. Anthropic, [Voice conversations in Claude Code](https://claude.com/changelog/voice-conversations-in-claude-code) — Dec 15, 2026 beta announcement.
6. Anthropic, [Upload files to Claude](https://support.claude.com/en/articles/8241126-upload-files-to-claude) — supported image/document types.
7. Anthropic, [Vision API documentation](https://platform.claude.com/docs/en/build-with-claude/vision) — image blocks, Files API, multi-image requests.
8. GitHub, [Copilot Vision generally available](https://blog.github.com/changelog/2026-07-01-copilot-vision-is-generally-available/) — image/PDF formats and Ask/Plan/Agent surfaces.
9. VS Code, [Voice support](https://code.visualstudio.com/docs/configure/accessibility/voice) — dictation and experimental spoken Voice Mode controls.
10. VS Code, [Add context to chat](https://code.visualstudio.com/docs/chat/copilot-chat-context) — image context, screenshots, markup, region capture.
11. OpenHands, [Agent Canvas conversations](https://github.com/OpenHands/docs/blob/main/openhands/usage/agent-canvas/conversations.mdx) — image thumbnails and configurable voice dictation.
12. OpenHands, [Agent Canvas overview](https://docs.openhands.dev/openhands/usage/agent-canvas/overview) — separation of browser client, backend, workspace, and model.
13. OpenAI, [Getting started with GPT-Live](https://developers.openai.com/api/docs/guides/live) — full-duplex voice, backend delegation, live video.
14. OpenAI, [GPT-Live-1.2 model](https://developers.openai.com/api/docs/models/gpt-live-1.2) — modality and live-session characteristics.
15. OpenAI, [Delegation and tools in GPT-Live](https://developers.openai.com/api/docs/guides/live-delegation) — visual context, frame sampling, downstream delegation boundaries.
16. Google, [Gemini Live API overview](https://docs.cloud.google.com/gemini/platform/models/live-api) — audio/video streaming, JPEG frame input, WebSocket protocol.
17. Google, [Gemini 3.8 Live guide](https://docs.cloud.google.com/gemini/platform/models/guides/gemini-3-8-live) — live video frame sampling, resolution control, interruption and multilingual behavior.

## Research limitations

- Public documentation changes quickly; re-check provider model IDs, supported regions, plan eligibility, retention, file limits, and prices before implementation.
- Feature availability differs by platform, subscription, model, and organization policy.
- The absence of a feature in the reviewed documentation is not proof that a private preview or third-party extension does not exist.
- This document records research and a proposed implementation sequence. It does not claim that multimodal capabilities are already implemented in ODEI Studio.
