# ODEI Studio Ecosystem — Global Research and Implementation Ledger

**Snapshot:** 2026-12-20  
**Repository:** helloinnovators1/odeistudio  
**Product identity:** ODEI Studio. NEXUS is the autonomous agent surface. Zuri OS is integration/deployment-host context, not the product identity.

This ledger combines architecture research, global product patterns and a repository status assessment. It distinguishes code on main from open Draft PR work. A UI control, interface, test fixture, research document, provider catalogue or green CI run does not prove production operation.

## 1. Whole ecosystem map

| System | Purpose | Responsibilities |
|---|---|---|
| ODEI Studio Shell | Main product workspace | Responsive shell, navigation, projects, repositories, settings, IDE and NEXUS entry |
| IDE Workspace | Human coding surface | Explorer, editor, tabs, diagnostics, output, workspace context and patch review |
| NEXUS | Autonomous coding/development agent | Ask, Plan, Agent, Debug; model routing; skills/MCP; planning, tools, execution, verification, repair and recovery |
| ODID | Identity and authorization | OIDC issuer/client/resource/scopes, principal identity, tenant/project authorization and token validation |
| MAC | Deployment/configuration control plane | Provider connections, environment revisions, deployment plans, approvals, secret references, deployment workers, DNS/TLS and rollback |
| MAD | Monitoring, analytics and diagnostics | Execution/deployment metrics, incidents, health, audit evidence, rollback/MTTR and telemetry |
| Model Training & Intelligence | Model/data lifecycle | Dataset governance, isolated training, checkpoints, evaluation, model registry and serving |
| Workspace Companion | Local execution boundary | User-selected workspace access, file operations, patch transactions, journaling and desktop integration |
| Skills + MCP | Extensibility | Untrusted skill import, governed tool discovery, scoped credentials and allowlisted MCP servers |
| Multimodal | Image, voice, video and visual context | Secure attachments, screenshots, transcription, realtime audio, video processing and live capture |
| Platform / Release | Delivery and operations | CI, security, packaging, hosting, MongoDB, observability, backups, recovery and release gates |

**Authority boundaries:** ODID authenticates; NEXUS plans and requests governed actions; MAC authorizes deployment policy and provider writes; dedicated workers execute; MAD observes measured state. MongoDB-backed task, approval, journal and continuation records are the durable NEXUS system of record. Imported skills, repository content, model output, MCP results and browser content never grant authority.

## 2. Global product and technology research

### Coding agents and IDEs

| Product/project | Reusable pattern | ODEI application |
|---|---|---|
| Cursor | Agent planning/execution, repository context, background work, approvals, visual Design Mode, separate dictation and voice chat | One composer, inspectable plans, explicit context, diffs, approvals and visual context |
| Claude Code | Repository/terminal agent, permission boundaries, hooks, resumable sessions and voice interaction | Governed tool loop, lifecycle recovery and visible permissions |
| GitHub Copilot / VS Code | Ask/Plan/Agent, workspace context, screenshot markup, voice, extensions | Mode separation, workspace context, accessible controls |
| Qoder | Autonomous coding workflow, repository understanding and verification | Plan → bounded execution → evidence → review |
| OpenHands | Agent runtime/workspace separation, SDK, browser/desktop canvas and tools | Isolated execution worker and provider/workspace adapters |
| Aider | Repository-aware edits, diff review, lint/test feedback and model flexibility | Patch proposal, review and verification |
| SWE-agent | Issue-to-repository execution, structured tools and evaluation | Reproducible task envelopes and acceptance criteria |
| Continue | IDE context providers, model configuration and extensibility | Context-provider and model-registry patterns |
| Cline / Roo Code | Human-visible approvals, browser/terminal/file tools and MCP | Action previews, approval inbox and scoped tools |

### Orchestration and model infrastructure

- **LangGraph:** stateful graphs, checkpoints, interrupts and resumable execution.
- **AutoGen / CrewAI:** role separation and multi-agent coordination patterns.
- **MCP:** standardized tool/resource/prompt discovery and invocation.
- **OpenAI Responses/Agents APIs:** tool calls, structured outputs, streaming and traces.
- **LiteLLM:** provider normalization, routing, fallback and usage accounting.
- **Qdrant:** vector retrieval patterns; retrieval never replaces authorization.
- **vLLM, llama.cpp, Ollama, LM Studio:** local/hosted inference and serving.
- **Aider / SWE-agent / OpenHands:** code-edit, workspace isolation, verification and benchmark patterns.

**Architecture decision:** reuse patterns and adapters; do not install competing orchestration frameworks as another authority. Preserve ODEI's MongoDB-backed task system, tenant isolation, approvals, execution worker and audit architecture.

### Multimodal research

| Product | Public pattern observed | ODEI implication |
|---|---|---|
| Cursor | Dictation separate from duplex voice; Design Mode combines selected elements, DOM/component context, screenshot and annotations | Separate dictation and live voice; screenshot plus safe element metadata |
| Claude / Claude Code | Voice conversation in same thread; image uploads and vision API; Claude Code voice calls announced in beta in Dec 2026 | Preserve thread/task identity and visible approvals |
| Copilot / VS Code | Dictation, spoken Voice Mode, image/PDF context, region/window screenshots and markup | Accessible capture, transcript and annotation surfaces |
| OpenHands Agent Canvas | Optional dictation, configurable transcription endpoint, image thumbnails/content | Provider-neutral STT adapter and image content contract |
| OpenAI GPT-Live | Full-duplex audio, interruption, image input and live video; sampled frames can be delegated downstream | Realtime adapter delegates to durable NEXUS tasks |
| Google Gemini Live | Stateful audio/video streaming, VAD, transcription and JPEG frame input | Frame sampling and explicit resolution/cost controls |

Recommended modality paths:
1. Dictation: microphone → STT adapter → editable draft → explicit send.
2. Live voice: WebRTC/WebSocket → ephemeral realtime session → transcript/events → existing NEXUS task coordinator.
3. Images/screenshots: validate/scan → private object storage → tenant-bound attachment ID → model capability routing.
4. Video: isolated processing worker → audio transcript and timestamped keyframes/segments → bounded model context.
5. Live camera/screen: explicit opt-in, visible active indicator, bounded frame sampling and one-action stop.
6. Voice-triggered tools use the same identity, project, argument digest, approval, one-use consumption and audit rules as typed commands.

### Hosting, deployment and infrastructure

Target provider families include Vercel, Namecheap, Bluehost/cPanel/WHM, Cloudflare, DigitalOcean, AWS, Google Cloud, Azure, container registries, VPS, Docker and Kubernetes.

MAC should provide normalized provider adapters (connect, validate, discover, inspect, plan, apply, verify, rollback, DNS/TLS, logs/metrics/cost where supported), offline preflight, connected target validation, KMS-backed secret references, a dedicated deployment worker, default-deny egress, lease fencing, idempotency, exact-plan approval and post-deployment verification. No automatic paid provisioning or guessed provider capability. A successful login is not deployment readiness; a queued attempt is not a deployment.

### Model training and intelligence

Target lifecycle: governed data ingestion → provenance/consent/retention → dataset validation and PII/secret screening → isolated training/evaluation jobs → hardware/compute selection → signed job envelope and lease fencing → checkpoint/cancel/retry → artifacts and evaluation → model registry → controlled serving/promotion/rollback. Heavy training and media processing stay out of the public API process. User chats/media are not silently collected for training.

### Security and operations

- MongoDB transactions require replica-set or sharded topology; prove production data identity, intended data state, backups and restore.
- Enforce tenant/project/conversation/actor/run binding at every boundary.
- Encrypt at rest/in transit; rotate keys; redact secrets; preserve audit integrity and retention/deletion.
- Exact-head CI, dependency audits, secret scanning, CodeQL, container smoke tests and independent review are separate evidence.
- Desktop releases require platform packaging and acceptance; responsive/accessibility tests are release criteria.
- Correlated run IDs, logs, traces, SLOs, alerts, incident response and rollback evidence are required.

## 3. Implementation status (repository evidence, 2026-12-20)

### Product shell and IDE
**Implemented foundations:** web shell/navigation, project and repository surfaces, IDE/NEXUS entry points, Monaco editor foundation, guarded in-memory editing, browser selected-root read-only workspace access, bounded file listing/preview and desktop companion bridge.

**Partial / open PR:** responsive layout and accessibility/E2E corrections are in PR #255 (Draft, unmerged). Full mobile/tablet/narrow/short viewport acceptance is not complete. General interactive terminal/shell authority is not established. Semantic repository symbol indexing is not complete.

### NEXUS
**Implemented in integration work:** Ask/Plan/Agent/Debug surfaces; streaming chat; model catalogue/selection; project-scoped conversations; server-side provider routing; bounded and redacted workspace excerpts; task APIs; execution profiles; snapshot workflow; queue/status/cancellation; events, diagnostics and artifacts; governed tool registry; skills import/enable/disable/delete (imports untrusted and disabled); MCP allowlisting and encrypted per-user/project bearer credentials; encrypted continuation/checkpoint foundations; owner/project scope binding; version fencing and worker leases; stop/resume and run discovery; tool approval records and exact-argument binding; encrypted tool journal and ambiguous-side-effect reconciliation.

**Partial / deployment-dependent:** provider credentials; worker fleet and concurrency; crash/restart acceptance; heartbeat/expiry sweeper; full independent result verification; autonomous repair/reverification; parallel/background scheduling; semantic indexing; MCP OAuth/refresh; cloud skill sync receiver configuration; historical usage/cost/budget aggregation; browser automation and event-driven agent integration. PR #296's current head (`fdc425faecd3da9c27bcae277cb06274b45e326d`) now passes API CI 8/8, Security Scanning 5/5 (including CodeQL), and API Container Build 1/1; those checks do not close the acceptance gaps.

**Not enabled:** write-capable Agent tools. Keep deny-by-default until full approval, one-use, verification, recovery and security gates pass. General-purpose arbitrary terminal execution is not established.

### Workspace and patch execution
**Implemented foundations:** explicit workspace selection; bounded reads; secret-redacted context; review-only patch proposals; separate approval/apply workflow; local write-ahead journal, hashes, conflict handling and durability receipts.

**Partial:** cross-platform crash/restart acceptance, companion lease/GridFS recovery and full rollback/recovery acceptance.

### MAC and MAD
**Implemented foundations:** MAC RBAC/audit, versioned environment revisions, approval/promotion/rollback draft flows, compare-and-set controls, secret-reference validation, durable idempotent deployment-attempt ledger, worker lease/fencing and provider-neutral orchestration contract. MAD metrics and incident list/transition surfaces have server-side authorization.

**Partial / open PR #264:** universal deployment readiness engine and provider connection manager foundations.

**Not proven:** production KMS resolver, complete provider catalogue/UI, real Vercel/Namecheap/Bluehost/cloud adapters, running hardened deployment worker, provider-specific rollback/compensation, drift reconciliation, complete DNS/TLS acceptance and continuous live telemetry.

### Model training
**Open PR #250:** model-training job and lease service foundations, API integration, tests, MongoDB lease integration coverage and research/plan documentation.

**Not proven:** complete dataset governance, real isolated GPU/CPU workers and provider adapters, production checkpoint/cancel/retry, full artifact/evaluation/registry/serving lifecycle and cost/quality/drift monitoring. PR #250 remains Draft/unmerged.

### Multimodal
**Open PRs:** strict image attachment metadata/payload contracts and owner-scoped quarantine storage in PR #275; browser file picker, clipboard, drag/drop, separate private-storage consent, removal and cancellation in integration work.

**Not implemented/proven:** image scanning/safe decode and model dispatch; message-to-attachment binding; desktop screenshot capture/annotation; voice dictation; realtime voice; video upload; live camera/screen. PR #273 contains global research and audit, not shipped modality support.

### Identity, production and release
**Implemented foundations:** OIDC validation and project-scoped authorization patterns; strict production MongoDB source confirmation gate in PR #267; production readiness/smoke scripts; API/web/MongoDB/security/container/desktop CI workflows.

**Blocking:** actual production ODID issuer/client/audience/JWKS/scopes/callback; confirmed API origin and server-side secrets; verified production MongoDB target/data/topology/least privilege/backup/restore; worker fleet; authenticated lifecycle acceptance; production Vercel deployment; protected-main/independent review proof; full desktop platform acceptance.

## 4. Active workstreams

| Work | State observed |
|---|---|
| PR #296 / issue #88 — durable NEXUS lifecycle and worker fencing | Draft; exact-head API CI 8/8, Security Scanning 5/5 and API Container Build 1/1 passed; approval-to-write integration and full security/recovery acceptance remain |
| PR #298 — node-gyp 13.2 / tar v8 desktop packaging compatibility | Draft; adds safe upstream-API detection and regression tests; exact-head desktop/security checks running |
| PR #299 — DOMPurify dependency security update | Draft; pins DOMPurify 3.5.1 and updates lockfile; exact-head validation pending |
| PR #259 — NEXUS companion/settings/skills/MCP integration | Draft |
| PR #290–295 — lifecycle storage, checkpoint, resume and schema binding | Draft |
| PR #273 — multimodal research/audit | Draft documentation |
| PR #275 — image attachment contracts | Draft; model dispatch/scanning still gated |
| PR #264 — MAC deployment readiness | Draft |
| PR #250 — model training platform | Draft |
| PR #255 — responsive shell/accessibility | Draft |
| PR #254 / #267 — production API and MongoDB readiness | Draft |
| Issues #265 / #84 — MongoDB and deployment readiness | Open blockers |
| Issues #63 / #64 — main protection and browser E2E/accessibility | Open |
| Issues #86/#87/#89/#90/#195 — indexing, companion recovery, parallel agents, browser/MCP automation and dependency dispatch | Open |

PRs listed above were observed open and Draft in this snapshot. Refresh live metadata before making release decisions.

## 5. Priority execution sequence

**P0 — NEXUS correctness/security**
1. Preserve exact-head CI on PR #296 and obtain independent review; the latest API, security and container checks now pass.
2. Verify approval creation → explicit decision → exact principal/project/tool/argument binding → atomic one-use consumption in the actual model-tool loop.
3. Add replica-set concurrency and process-kill/restart/multi-worker fault injection.
4. Verify encrypted continuation, lease heartbeat/expiry, stop acknowledgement, stale-worker fencing and ambiguous-side-effect reconciliation.
5. Independently verify tool results; keep write tools disabled until all gates pass.

**P1 — integrate core platform**
1. Reconcile PRs #259–296 in dependency order; do not blindly merge duplicate/conflicting branches.
2. Finish cross-platform companion transaction recovery.
3. Complete project-scoped code indexing and semantic retrieval.
4. Complete durable queue scheduling, parallel/background lifecycle and workflow dependency gating.
5. Complete skills/MCP OAuth and cloud receiver with least privilege.

**P2 — multimodal and training**
1. Finish image scanning, safe decode, message binding and provider routing.
2. Implement dictation, then live voice with transcript continuity and approval parity.
3. Add isolated video processing and opt-in live screen/camera.
4. Complete dataset governance, isolated training workers, checkpoint/evaluation/registry and serving.

**P3 — MAC/MAD and production**
1. Complete vault and MAC provider adapter/worker.
2. Implement real providers only after authorized account access and conformance tests.
3. Complete measured MAD telemetry, incident, rollback and drift coverage.
4. Confirm ODID, MongoDB, backups/restore, CORS, API origin and worker fleet.
5. Deploy to intended environment and run authenticated E2E acceptance.
6. Enforce protected main, independent review and exact-head required CI.
7. Complete desktop packaging and responsive/accessibility regression.

## 6. Release decision

**Production: NO-GO.** PR #296's latest exact-head API CI (8/8), Security Scanning (5/5) and API Container Build (1/1) now pass, but NEXUS approval-to-write integration, independent verification and crash/restart acceptance remain incomplete. The PR #297 documentation validation also exposed two separate baseline defects on `main`: the desktop node-gyp compatibility script rejects node-gyp 13.2's already-compatible iterator API (remediation PR #298), and the web audit detects vulnerable DOMPurify 3.4.17 (remediation PR #299). Production MongoDB identity/data readiness, ODID configuration, worker fleet, authenticated lifecycle and production API deployment are not proven. Vercel deployment was previously blocked by daily deployment quota.

This is not a claim that nothing is implemented: substantial foundations exist. It means open PR implementation, CI success, provider connection, liveness and a deployed frontend must not be confused with production-ready end-to-end operation.

## 7. Research sources

**Repository research:** [NEXUS multimodal PR #273](https://github.com/helloinnovators1/odeistudio/pull/273) · [NEXUS capability matrix PR #259](https://github.com/helloinnovators1/odeistudio/pull/259) · [MAC readiness PR #264](https://github.com/helloinnovators1/odeistudio/pull/264) · [Training platform PR #250](https://github.com/helloinnovators1/odeistudio/pull/250) · [Project architecture PR #205](https://github.com/helloinnovators1/odeistudio/pull/205) · [Operational gap register PR #209](https://github.com/helloinnovators1/odeistudio/pull/209)

**Primary external docs:** [Cursor voice](https://cursor.com/changelog/voice-chat) · [Cursor Design Mode](https://cursor.com/blog/design-mode) · [Claude voice](https://support.claude.com/en/articles/11101966-use-voice-mode) · [Claude vision](https://platform.claude.com/docs/en/build-with-claude/vision) · [Claude Code voice](https://claude.com/changelog/voice-conversations-in-claude-code) · [VS Code voice](https://code.visualstudio.com/docs/configure/accessibility/voice) · [VS Code chat context](https://code.visualstudio.com/docs/chat/copilot-chat-context) · [OpenHands Agent Canvas](https://docs.openhands.dev/openhands/usage/agent-canvas/overview) · [OpenAI live guide](https://developers.openai.com/api/docs/guides/live) · [OpenAI delegation](https://developers.openai.com/api/docs/guides/live-delegation) · [Gemini Live](https://docs.cloud.google.com/gemini/platform/models/live-api) · [MCP specification](https://modelcontextprotocol.io/specification) · [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) · [Aider](https://aider.chat/docs/) · [SWE-agent](https://swe-agent.com/latest/) · [vLLM](https://docs.vllm.ai/) · [Ollama](https://docs.ollama.com/).

**Research limitation:** model IDs, feature availability, pricing, quotas, regions and APIs change. Revalidate official provider documentation and account-specific entitlements before implementation/deployment. This is a repository-grounded snapshot, not a claim that all external features are available to this account.


## 2026-12-20 parallel-work refresh

### Current external research signals

The current platform landscape reinforces several ODEI design choices:

- **Coding agents and IDEs:** Cursor, Claude Code, GitHub Copilot, Qoder, OpenHands, Aider, SWE-agent, Cline/Roo Code and Continue are useful workflow references for repository context, plan/act modes, controlled terminal/tool use, patch review, tests and resumable agent sessions. ODEI should benchmark observable workflows rather than clone proprietary internals.
- **Durable orchestration:** use explicit durable state transitions, leases, idempotency, cancellation, recovery and operator-visible evidence. Keep the ODEI task/approval authority as the single source of truth rather than creating competing framework authorities.
- **MCP and integrations:** MCP should remain a protocol boundary, not an authorization authority. Every connection needs tenant/project grants, schema validation, OAuth lifecycle, quotas, provenance and audit.
- **Retrieval and code intelligence:** MongoDB Vector Search can combine semantic retrieval with full-text search and metadata filters in the same operational data plane. This is a viable option for a MongoDB-centered ODEI deployment, but it does not remove the need for deterministic path/symbol search, content hashes, ACL filters, stale-index checks and retrieval provenance. Evaluate Atlas vector search against Qdrant using measured relevance, cost, latency and operational burden before selecting one.
- **Hosting and agent compute:** Vercel now documents full-stack Functions, Services/Containers, Daemons, Queues, Workflow SDK, AI Gateway, Sandbox and agent integrations. Cloudflare Workers for Platforms targets multi-tenant code execution and per-customer isolation. DigitalOcean App Platform supports Git/container deployments, worker components, scaling and monitoring. These are distinct execution models; ODEI should use an adapter-based provider layer and select based on persistent-worker needs, isolation, region, quotas and cost—not assume one host fits every workload.
- **Model infrastructure:** retain provider-neutral contracts for cloud and local inference. Measure tool-call fidelity, streaming/cancellation, structured output, context size, rate limits, cost, latency and data residency for each provider/model. Training workers remain separate from public API processes.

### Source links reviewed

- Vercel platform and agent infrastructure: https://vercel.com/platform
- Vercel multi-tenant platform architecture: https://vercel.com/for/platforms
- Cloudflare for Platforms: https://developers.cloudflare.com/cloudflare-for-platforms/
- DigitalOcean App Platform capabilities: https://docs.digitalocean.com/products/app-platform/details/features/
- MongoDB Vector Search overview: https://www.mongodb.com/docs/vector-search/
- MongoDB Search / Vector Search changelog: https://www.mongodb.com/docs/atlas/search-changelog/

### Parallel implementation inventory

| Module | Active work | Current evidence / next gate |
|---|---|---|
| NEXUS durable lifecycle | PR #296 | API CI 8/8, Security 5/5 and API Container Build 1/1 passed on exact head. Still needs approval-to-write integration, independent result verification and process-kill/multi-worker recovery acceptance. |
| NEXUS repository intelligence | Issue #86; PR #192 | Bounded read-only Python AST symbol inspection exists on an open feature PR. Next: multi-language parsing, references/dependency graph, incremental updates, exclusions/deletion propagation and authenticated provenance UI. |
| NEXUS companion transactions | Issue #87 | Single-file signed apply exists. Multi-file manifest, journal, before-images, atomic staging, rollback and crash-recovery acceptance remain. |
| NEXUS browser/MCP/events | Issue #90 | MCP gateway/configuration and GitHub App path exist. Isolated browser worker, OAuth grant lifecycle, webhooks, scheduled jobs and replay/dead-letter acceptance remain. |
| Parallel agents | Issue #89 | Governed planner, implementer, reviewer and test-specialist foundations exist in feature branches. Mainline integration, full worker isolation and multi-agent end-to-end acceptance remain. |
| MAC deployment readiness | PR #264 | Credentialless readiness engine and provider-connection inventory are implemented in the feature branch. Exact-head CI is blocked by desktop packaging and web dependency audit failures addressed in PRs #298/#299; revalidate after those fixes and rebase/merge in dependency order. |
| MAD and workspace watcher | PR #191 | Journal-derived rollback telemetry and bounded metadata-only watcher/SSE foundation exist. PR is based on an older base and needs current-main reconciliation, macOS packaging validation and independent review. |
| Model training | PR #252 | Isolated worker contracts, leases, checkpoints, evaluation and registry foundations exist; training-worker CI and security checks passed on its head. Production compute, artifact lifecycle and integration with MAC/MAD remain. |
| Responsive Studio | PR #255; issue #64 | Responsive shell and accessibility E2E foundations exist; authenticated journeys, keyboard/focus/accessibility and full viewport regression acceptance remain. |
| Desktop packaging | PR #298 | First compatibility adjustment exposed a newer node-gyp iterator API variant. Latest revision now recognizes iterator input generically; exact-head CI has not yet reported after the newest commit. |
| Web dependency security | PR #299 | API CI 8/8 and Security Scanning 5/5 passed; Desktop Release remained queued at last check. DOMPurify override still needs full release validation. |

### Dependency-aware parallel execution

Run independent code and validation streams concurrently, but preserve these gates:

1. PR #298 desktop packaging and PR #299 DOMPurify dependency remediation must pass their exact current heads before dependent branches are rebased.
2. Rebase/validate PR #191 and #192 (both based on an older base and containing duplicated dependency patches), #255 and #264 against current protected main only after shared dependency fixes are stable; avoid merging stale duplicated dependency patches.
3. Continue issues #86, #87, #89 and #90 in separate branches with no cross-tenant or cross-worker authority shortcuts.
4. Keep NEXUS write-capable tools disabled until the full approval, recovery, independent verification and security acceptance passes.
5. Keep production deployment NO-GO until Atlas/ODID/API/worker provisioning, backup-restore, authenticated E2E and rollback evidence is verified.


## Exact-head CI refresh — 2026-12-20 (follow-up)

This section supersedes older queued/pending statements where the exact commit below matches.

| Workstream | Exact source head | Latest recorded checks | Current interpretation |
|---|---|---|---|
| MAD rollback telemetry / workspace watcher (PR #191) | `751be7c13a16cc9f6a76af4df2d6982e4986c89e` | API CI, API Container Build, Security Scanning and Desktop Release passed | CI-green foundation; collaboration protocol and target-device acceptance remain open. |
| Python AST workspace symbols (PR #192) | `727712a1328e316fe40dd87ce10d71b97c25e534` | API CI, API Container Build, Security Scanning and Desktop Release passed | CI-green Python-only read-only symbols; not a multi-language repository index. |
| Isolated training worker (PR #252) | `2d9d45ed767f2d5d93b62fba4d9423f526ce50cd` | Training Worker CI and Security Scanning passed | Worker foundation only; production compute, artifact and MAC/MAD integration remain. |
| Responsive Studio shell (PR #255) | `048897d34cbb90a48e30e8b6023354972feae3c3` | API CI, Security Scanning and Desktop Release passed | CI-green responsive foundation; authenticated user journeys and device/viewport acceptance remain. |
| MAC deployment readiness (PR #264) | `7fdd0e3cd2f97c68a98a3b6c77f7c36c3734e505` | API CI and API Container Build passed; Desktop Release and Security Scanning failed | Do not treat as ready; shared dependency fixes in #298/#299 must be validated, then rebase/retest. |
| Desktop node-gyp compatibility (PR #298) | `3038431a3668519dee40816524ecb26c121e00de` | Fresh API CI, Security Scanning and Desktop Release runs queued at refresh | Earlier exact-head run exposed over-escaped regex syntax in the test process. Guard corrected to explicit source checks; validation pending. |
| DOMPurify dependency remediation (PR #299) | `b68da03bc203c05c273a15182995e120d720ce0c` | API CI and Security Scanning passed; Desktop Release failed in the shared node-gyp compatibility step | Dependency audit remediation passes; full desktop matrix still requires the corrected #298 source and a fresh run. |

### Latest desktop compatibility correction

PR #298's prior exact-head test run failed because its regex literal was over-escaped, producing an unterminated-group syntax error before the compatibility test could run. The detector now checks for both `input:` and `source.iterator(` directly. This is a committed correction, not a validated fix yet: exact-head API CI run 10623, Security Scanning run 11238 and Desktop Release run 2046 were queued at the latest refresh.

### Parallel implementation sequencing

Keep the following streams moving concurrently, with shared dependency work sequenced before integration:

1. NEXUS durable lifecycle (#296 and its checkpoint-schema/runtime dependencies): approval-to-tool binding, independent result verification, heartbeat/sweeper, restart and multi-worker crash acceptance. Write tools remain disabled.
2. Desktop/web release blockers (#298/#299): require exact-head CI, security and complete platform matrix before dependent branches are rebased.
3. MAD and repository intelligence (#191/#192): retain CI-green foundations; add collaboration protocol and multi-language/index/reference/deletion-propagation coverage without duplicating dependency changes.
4. MAC (#264): keep provider connections metadata-only until OAuth, vault/KMS, live provider evidence, adapters and deployment worker are implemented and tested.
5. Training (#252): continue isolated worker integration with signed job envelopes, lease fencing, checkpoint/cancel, evaluation/registry, compute-provider integration and MAD telemetry.
6. Studio UI (#255): complete authenticated ODID/project journeys and accessibility/device acceptance in parallel with backend streams.
7. Companion transactions (#87), parallel agents (#89), repository intelligence (#86), and browser/MCP/events (#90): advance independently behind the shared tenant, approval, audit and least-privilege boundaries; do not represent planned work as implemented until source and acceptance evidence exist.

No PR listed here is considered merged merely because its checks passed. No production deployment, provider account mutation, or write-capable NEXUS enablement is implied.


## Follow-up root-cause correction — 2026-12-20

### PR #298 node-gyp compatibility: exact installed version matters

The first generic detector correction was insufficient. The latest failed desktop job logs showed that the installed node-gyp source follows the 13.1.0 import layout:

```js
const { Transform, promises: { finished, pipeline } } = require('stream')
```

Upstream node-gyp 13.1.0 still pipes directly into `tar.extract()`; 13.2.0 changes to an iterator-based input callback. The patch previously recognized the import without `finished`, so it rejected the actual 13.1.0 file. The compatibility script now preserves the `finished` import while adding `PassThrough`; a new regression fixture reproduces the 13.1.0 layout. The 13.2 iterator-native path remains unchanged. The fixture newline/regex escaping was also corrected.

Latest head: `8aeb8a6754f27f1c9d577f0cfc1d540661fc32d7`. Fresh API CI, Security Scanning and Desktop Release were pending at refresh; Desktop Release had Linux and Windows in progress and macOS queued. Do not mark #298 fixed until all three platform jobs and the other exact-head checks complete.

Security Scanning's web audit failure on the earlier #298 head was independently caused by DOMPurify <=3.4.18 in the base dependency tree. PR #299 updates DOMPurify and its exact-head API CI and Security Scanning pass, but its desktop jobs still failed at the shared node-gyp patch. Revalidate both PRs after #298's current correction; avoid mixing their independent changes into a false single-fix claim.

### Issue #87 implementation inventory correction

Current `main` already contains a substantial durable multi-file transaction foundation: `workspace_transaction_journal.py`, `workspace_patch_apply.py`, and `workspace_handles.py` provide bounded manifests and before-images, SQLite WAL/FULL durability, cross-process workspace leases, duplicate-path/traversal validation, hash-guarded reverse compensation, restart recovery, and conflict preservation for external edits. Existing tests include process-restart recovery, external-edit conflicts, POSIX flush-boundary faults, and Windows native namespace mutation faults.

The outstanding #87 work is exhaustive fault injection at all journal/rename/flush boundaries; real multi-process contention and retry/idempotency scenarios; complete Windows reparse-point, hard-link and case-fold coverage on supported runners/devices; macOS/Linux parity; receipt/replay semantics; and authenticated end-to-end approval binding in the UI. The issue remains open; the foundation is not yet fully accepted.


## Global research refresh — agent continuity, harnesses and retrieval (2026-12-20)

Recent official platform documentation reinforces several architectural decisions:

- VS Code's current agent experience distinguishes agent harnesses from models, supports concurrent/background agent sessions, worktrees and remote/cloud continuation, and explicitly warns that worktrees are not themselves a security boundary. ODEI should keep its own tenant authorization, capability grants and execution isolation rather than equating Git worktree isolation with a sandbox.
- The OpenAI Agents SDK documents app-managed state, persistent sessions, conversation IDs and previous-response continuation, plus durable workflow integrations for long waits, retries and human approval. ODEI's encrypted continuation and approval records should remain authoritative; provider conversation IDs are references, not authorization.
- LangGraph Agent Server documents durable checkpointing, task queues, streaming, human review and concurrent thread input. These are useful workflow patterns to benchmark, not a reason to replace ODEI's MongoDB task/approval authority.
- MongoDB Vector Search supports semantic search, full-text + vector hybrid retrieval and metadata filters. Evaluate it within the existing Atlas architecture before introducing a separate vector database; tenant/project filters and source provenance remain mandatory.
- GitHub Copilot Agent Mode's official guidance confirms multi-step project edits, terminal/tool interactions and review/approval boundaries. ODEI should compete on integrated project context, recovery, provenance and governed execution—not simply autonomous editing.

Official references:
- VS Code AI agents overview: https://code.visualstudio.com/docs/agents/overview
- OpenAI Agents SDK running agents: https://openai.github.io/openai-agents-python/running_agents/
- LangGraph Agent Server: https://langchain-ai.github.io/langgraph/tutorials/langgraph-platform/local-server/
- MongoDB Vector Search overview: https://www.mongodb.com/docs/vector-search/
- GitHub Copilot agent mode: https://docs.github.com/en/copilot/how-tos/copilot-in-your-ide/use-copilot-agents/use-agent-mode

## Companion cross-process acceptance PR — 2026-12-20

PR #300 adds a spawn-based multiprocessing regression test for the existing SQLite-backed `DurableWorkspaceLease`: one process holds a selected-workspace lease while a second process must receive the bounded busy error, then the holder is released and joined. This tests actual process-level exclusion rather than only same-process locking. PR #300 is Draft; exact-head API CI/security and Windows/POSIX runner results are pending. It is one acceptance increment for Issue #87, not proof of the entire transaction protocol.
- PR: https://github.com/helloinnovators1/odeistudio/pull/300
- Head: `0bf759b150bcf76f3db47bd85b200530c1b2ea55`


### PR #298 latest regression-test follow-up

The latest Desktop Release run on head `8aeb8a6754f27f1c9d577f0cfc1d540661fc32d7` confirmed that the compatibility script now accepts the actual node-gyp 13.1 layout and that the iterator-native test passes. The new regression test itself failed on an over-escaped `Promise.all` assertion (7/8 desktop security tests passed). Corrected the assertion in head `9888749c7816a86e8685953a34396e4f778bec8a`. Fresh exact-head API CI, Security Scanning and Desktop Release were triggered; Linux/macOS/Windows jobs were queued at the latest refresh. Do not mark this fix validated until those new runs complete.


## Companion journal hardening and CI feedback — 2026-12-20

### PR #301 — strict workspace root-key validation

Inspection found that `DurableWorkspaceJournal.prepare()` accepted any 64-character string as a root key, while `DurableWorkspaceLease.acquire()` already required exactly 64 lowercase hexadecimal characters. This mismatch could allow a malformed identity into the journal layer. PR #301 makes journal validation consistent with the SHA-256 identity contract and adds a regression test for a 64-character non-hex value.
- PR: https://github.com/helloinnovators1/odeistudio/pull/301
- Head: `3c0bb68df457cafc44aa6d5aa7a05888303cf598`
- Draft; exact-head checks not yet reported.

### PR #300 — CI lint failure corrected

The initial exact-head API CI for the cross-process lease acceptance test failed only at Ruff lint: import ordering (I001) and nested context managers (SIM117). The test was updated to combine context managers. New head: `7e1b7045f8deed6d80419dcd0493b43a16601e8d`. Fresh exact-head API CI/security results are required; do not count the previous failure as a functional locking failure, nor mark the new head green before its checks finish.

### PR #298 and #299 release status

PR #298 head `9888749c7816a86e8685953a34396e4f778bec8a` remains under active validation (API CI queued, Security pending, Desktop Release in progress at refresh). PR #299 API CI and Security Scanning passed at its recorded head, but Desktop Release failed due the shared desktop compatibility issue. Both remain Draft and unmerged.


## Exact-head validation refresh — 2026-12-20 (latest pass)

- PR #298 head `9888749c7816a86e8685953a34396e4f778bec8a`: API CI passed and Desktop Release passed; Security Scanning's web dependency audit failed because this branch's merge tree still resolves DOMPurify <=3.4.18. PR #299 is the separate dependency remediation; its exact-head API CI and Security Scanning both passed. Recheck #298 after #299 is merged into main; do not duplicate dependency overrides.
- PR #300 head `7e1b7045f8deed6d80419dcd0493b43a16601e8d` failed Windows Python 3.12 lint on Ruff I001 in `test_workspace_transaction_journal.py`. The imports were simplified and reordered in follow-up commit `b8787698c855a56eb0b541807422f9e2fb8a4cf4`; fresh API CI and Security Scanning are pending/running. The earlier Windows failure was lint, not evidence of a lease runtime failure.
- PR #301 head `3c0bb68df457cafc44aa6d5aa7a05888303cf598`: API CI and container build passed; Security Scanning's web dependency audit failed on the same inherited DOMPurify finding. Revalidate after #299 reaches main.
- PR #252 training worker CI and security scan passed on recorded head `2d9d45ed767f2d5d93b62fba4d9423f526ce50cd`; PR #255 API CI, security scan and desktop release passed on `048897d34cbb90a48e30e8b6023354972feae3c3`. Both remain Draft and require review/remaining acceptance.
- PR #264 API CI and container build passed, while Desktop Release and Security Scanning failed on its recorded head. Reconcile after shared dependency and desktop fixes; no deployment readiness is implied.
- All listed PRs remain open and unmerged. NEXUS write-capable tools remain disabled until live approval binding, one-use consumption, independent verification and restart/fault acceptance pass. Production remains gated on MongoDB readiness and authenticated end-to-end validation.


## Follow-up exact-head refresh and dependency convergence — 2026-12-20 02:28 PT

This refresh supersedes the earlier pending/queued snapshot above where the same PR/head is mentioned.

- PR #298: API CI and Desktop Release passed on prior head `9888749c7816a86e8685953a34396e4f778bec8a`; Security Scanning failed because the merged dependency tree still contained DOMPurify <=3.4.18. The audited DOMPurify 3.5.1 override and lockfile from PR #299 were then copied into this branch. New head: `e752f1b12002c075bf91c11a71530743e44c9eab`; fresh API CI and Security Scanning are pending.
- PR #300: exact-head API CI had failed on Ruff I001 in `apps/api/tests/test_workspace_transaction_journal.py`. Import ordering was corrected in commit `9f6d962a28e2870ed7473c19f0b117aeff6f0e78`. The audited DOMPurify 3.5.1 override and lockfile were also copied from PR #299. New head: `01b9416499ec9c2603011261bd04a10dd1e966f6`; fresh API CI and Security Scanning are pending. The API CI failure was lint, not a demonstrated lease runtime failure.
- PR #301: API CI and container build passed on prior head `3c0bb68df457cafc44aa6d5aa7a05888303cf598`; Security Scanning failed on inherited DOMPurify <=3.4.18. The audited DOMPurify 3.5.1 override and lockfile were copied from PR #299. New head: `96aca915938898ea065a8063d5355279fefffcf1`; fresh API CI and Security Scanning are pending.
- PR #296 exact-head API CI, container build and Security Scanning all passed; it remains Draft/unmerged and does not yet prove the complete NEXUS model-tool approval lifecycle.
- PR #191 and #192 have recorded passing API, container, desktop and security checks on their current recorded heads; both remain Draft/unmerged and need reconciliation against current mainline dependencies and review.
- PR #252 and #255 have recorded passing relevant CI/security checks on their recorded heads; both remain Draft/unmerged and still require their remaining end-to-end acceptance.
- PR #264 API CI/container build passed but Desktop Release and Security Scanning failed on its recorded head; revalidate after dependency and desktop fixes.

All three updated branches (#298, #300, #301) now share the DOMPurify 3.5.1 override/lockfile change from PR #299, rather than independently guessing a fix. Their new exact-head workflows have not completed at this refresh. Do not mark them green or merge until they do.

The implementation gates remain unchanged: NEXUS write-capable tools stay disabled until approval principal/project binding, atomic one-use consumption, worker stop acknowledgement, independent tool-result verification, restart recovery and multi-worker fault acceptance pass. Production traffic remains gated on MongoDB readiness, deployed API/frontend compatibility and authenticated NEXUS workflow acceptance. No Vercel Sandbox use or production deployment was initiated.


## Latest Companion CI correction and current external research — 2026-12-20

### PR #300 exact-head correction

The latest PR #300 API CI run on head `01b9416499ec9c2603011261bd04a10dd1e966f6` showed Ruff I001 still required `DurableWorkspaceJournal` before `DurableWorkspaceLease`. This was read directly from the Ruff diff in job `156175494071`; it was not inferred. The exact import order was corrected in commit `52b9768f173cd199a33d9adf2cfdfbc5ae1377c2`. Fresh exact-head workflows are pending: API CI run `50613814438`, Security Scanning run `50613814420`. The preceding Web dependency audit passed on the branch after DOMPurify 3.5.1 was carried over. No pass is claimed for the new head.

### External research refresh

- OpenAI's current agent guidance distinguishes the managed Agents API harness from the application-owned Agents SDK and lower-level Responses API. For ODEI, retain application-owned task state, tool dispatch, approvals, storage and execution policy; use SDK patterns selectively rather than replacing ODEI's orchestration authority: https://developers.openai.com/api/docs/guides/agents and https://developers.openai.com/api/docs/guides/agents/sdk.
- OpenAI's MCP guidance emphasizes trusted servers, least-privilege credentials, keeping tokens out of URLs and approval for sensitive operations: https://openai.github.io/openai-agents-python/mcp/.
- VS Code's current agent tool documentation distinguishes built-in, MCP and extension tools, and treats test output as a completion signal. ODEI should retain typed tool contracts, explicit permission levels and verified test evidence: https://code.visualstudio.com/docs/agents/concepts/tools.
- Vercel's current deployment docs distinguish Local, Preview and Production environments and require deployment verification before promotion; READY and PROMOTED are different deployment states. This reinforces the ODEI release gate: https://vercel.com/docs/deployments and https://vercel.com/docs/deployments/environments.
- Vercel Deployment Protection supports project-level access restrictions for preview and production URLs; evaluate this alongside ODID rather than assuming a hidden preview URL is private: https://vercel.com/docs/deployment-protection.

These references inform architecture and release policy; they do not prove ODEI has implemented the referenced capability.


### Additional Companion lease identity regression — 2026-12-20

PR #300 received an additional parameterized test in commit `f9c874ca80ead4f104ec4dc78f182561d97b2437`. It asserts empty, uppercase, non-hex, short and oversized root keys are rejected before any lease lock database is created. This supplements the cross-process exclusion test. The connector did not yet return exact-head workflow runs for this newest commit at the time of this note; validation is pending, not passed. The immediately preceding Ruff correction was commit `52b9768f173cd199a33d9adf2cfdfbc5ae1377c2`.


## Autonomous remediation refresh — 2026-12-20 (latest exact-head work)

This section records follow-up source changes and must supersede older pending notes only where the exact head matches.

### Shared web and desktop dependency corrections

- PR #299 (DOMPurify remediation) now also carries the tested node-gyp 13.2/tar v8 compatibility script from PR #298. Current head: `a9d633dde326cd1fdb69465b5bc8926b0b613ad8`. The Web dependency audit job passed on this head; API CI and desktop platform jobs were still queued/in progress at refresh. Do not claim the full PR is green yet.
- PR #264 (MAC readiness) now carries both the DOMPurify 3.5.1 package override/lockfile correction and the node-gyp 13.2/tar v8 desktop compatibility script. Current head: `5a85d1ed55dd9786acccaec4b461bad87fe9cc56`. API container build passed; API CI, Security Scanning and Desktop Release were queued/in progress at refresh.
- PR #303 (repository-index query bounds) now carries DOMPurify 3.5.1 in `apps/web/package.json` and `apps/web/package-lock.json`, plus the node-gyp compatibility script. Current head: `7cca46bd833f3c31c530cc7360213afd5a2f566d`. API Container Build passed; API CI and Desktop Release were running/queued and Security Scanning was pending at refresh. The previous desktop run failed specifically at the old node-gyp patch step; the new head includes the corrected script and must be revalidated.
- PR #302 (MCP optional arguments) completed API CI, Security Scanning, API Container Build and Desktop Release successfully on its recorded head `0ad8f7c2275ce024e203674eafa27cb1d25a8abd`.
- PR #300 (Companion cross-process lease acceptance) and PR #301 (root-key validation) each completed API CI, Security Scanning, API Container Build and Desktop Release successfully on their recorded heads `65214f166cf477c64fd4b954d0abff08180a4500` and `5ccebc3a0206bb2af9ceee1366051ce77c002c13`, respectively.
- PR #296 (NEXUS stop-ack fencing) completed API CI, Security Scanning and API Container Build successfully on `fdc425faecd3da9c27bcae277cb06274b45e326d`; this remains only one lifecycle safety increment, not proof of the complete live model-tool approval flow.
- PR #297 (this research ledger) completed API CI, Security Scanning and Desktop Release on its recorded head `cd457ce35302c31f67b9b759057788ee882ea03a`.

All named PRs remain Draft/unmerged in this refresh. Passing CI does not equal merge or production acceptance. Keep NEXUS write-capable tools disabled until the actual model-tool loop passes principal/project/tool/argument binding, atomic one-use approval consumption, worker fencing, independent result verification and process-restart/multi-worker fault tests. Production remains NO-GO pending MongoDB readiness, ODID configuration, worker hosting and authenticated deployed workflow acceptance.


## Exact-head workflow and open-acceptance refresh — 2026-12-20 (current audit)

### Workflow evidence at refresh time

- PR #297 ledger head `3d3bad382f83d36adf63ce7fcd6b0091a5c08213`: API CI run `50616646487` queued, Security Scanning run `50616646594` queued, Desktop Release run `50616646457` in progress. This newer ledger head is not yet validated; earlier green results on `cd457ce...` do not transfer.
- PR #299 head `a9d633dde326cd1fdb69465b5bc8926b0b613ad8`: Desktop Release run `50616419587` succeeded; API CI `50616419578` and Security Scanning `50616419568` were in progress.
- PR #303 head `7cca46bd833f3c31c530cc7360213afd5a2f566d`: API Container Build `50616503213` succeeded; API CI `50616503233` and Security Scanning `50616503202` were queued; Desktop Release `50616503235` was in progress.
- PR #264 head `5a85d1ed55dd9786acccaec4b461bad87fe9cc56`: API Container Build `50616475096` succeeded; API CI `50616474915` and Security Scanning `50616474927` were queued/in progress; Desktop Release `50616475059` was in progress.
- PR #302 head `0ad8f7c2275ce024e203674eafa27cb1d25a8abd`: API CI, Security Scanning, API Container Build and Desktop Release all succeeded.
- PR #300 head `65214f166cf477c64fd4b954d0abff08180a4500`: API CI, Security Scanning, API Container Build and Desktop Release all succeeded.
- PR #301 head `5ccebc3a0206bb2af9ceee1366051ce77c002c13`: API CI, Security Scanning, API Container Build and Desktop Release all succeeded.
- PR #296 head `fdc425faecd3da9c27bcae277cb06274b45e326d`: API CI, Security Scanning and API Container Build all succeeded. PR #296 is based on a feature branch, not main, and remains draft/unmerged.

These are workflow states at the time of this audit, not claims that queued/in-progress jobs later passed. All PRs listed above remain open and draft; mergeability metadata is not a substitute for independent review or protected-main acceptance.

### Acceptance backlog confirmed from open issues

- **#88 — governed NEXUS tool loop:** still the critical integration gap. The planner, specialist, execution-worker, test-engineer and evidence components exist across feature branches, but the full authenticated plan → owner approval → dispatch → proposal → owner approval → Companion apply → fresh snapshot → test → repair proposal → human acceptance journey is not yet accepted end to end. Require principal/project/tool/argument binding, atomic one-use approval, idempotency, cancellation, restart recovery, independently verified tool results, bounded repair and auditable command evidence. Keep write-capable tools disabled.
- **#87 — Companion transactions:** durable journal and lease foundations plus cross-process exclusion and root-key validation tests exist; the complete fault-injection matrix remains open: crash after each journal/write/rename/flush boundary, concurrent external edits, path aliasing, traversal, symlink/reparse/hard-link defenses, recovery before/during/after commit and Windows/POSIX parity.
- **#90 — browser/MCP/background agents:** MCP gateway/configuration and GitHub App integration foundations exist, but isolated browser worker acceptance, domain/download restrictions, per-tenant OAuth grants, token isolation, schema-spoofing tests, webhook replay protection, scheduled-job recovery and skills/hooks authorization remain incomplete.
- **#64 — browser, accessibility and responsive acceptance:** responsive shell foundations exist; authenticated end-to-end journeys, keyboard/focus behavior, axe-equivalent checks and deterministic visual regression are not complete.
- **#63 — protected main:** main protection and active ruleset are documented; required-check integration and independent review/merge demonstration remain open. The connected GitHub integration cannot modify repository Administration settings.
- **#195 — dependency dispatch gates:** implementation and MongoDB integration tests exist; competing-worker, lease-expiry/restart, cross-tenant rejection, unknown-commit idempotency and project-deletion drain acceptance remain open.

### Parallel work policy and release gates

Continue independent safe workstreams in parallel: NEXUS lifecycle integration and failure injection; Companion transaction recovery; repository-index correctness and retrieval quality; MCP/browser authorization; Studio responsive/accessibility journeys; MAC provider/deployment readiness; MAD telemetry; training worker isolation; ODID identity and tenant grants; dependency and desktop security maintenance. Reconcile stacked branches carefully and do not merge stale branches wholesale.

No production deployment, Vercel Sandbox use, protected-main bypass, destructive branch cleanup or enabling of write-capable NEXUS tools is authorized by this audit. Production remains NO-GO until MongoDB readiness, ODID issuer/client/resource/scopes, persistent worker hosting, API/frontend compatibility, authenticated staging journeys and independent release review are evidenced.


## Desktop helper output correction — 2026-12-20 (cross-branch remediation)

A source review of the shared `apps/desktop/scripts/patch-node-gyp.cjs` helper found that one status-message string used a double-escaped newline. When the compatibility patch was applied, the helper would print the literal characters `\\n` instead of ending the message with a newline. This did not change the patch transformation itself, but it was a real CLI output defect.

The correction now uses a normal JavaScript newline escape in both success and already-compatible output paths. It was propagated to the active branches for PRs #298, #299, #300, #302, #303 and #264 to avoid branch-specific behavior. New exact-head workflow runs have been triggered for #298, #299, #300 and #302 and were queued at the audit snapshot. PRs #303 and #264 had not yet exposed new exact-head workflow runs when checked. No validation is claimed for these new commits until their runs complete.

The previous all-green results for #299, #300 and #302 apply to their prior SHAs only; the newline correction creates new heads and requires fresh CI. This is a small CLI correctness fix, not evidence that desktop packaging, NEXUS lifecycle or production readiness is complete.


## Follow-up Companion journal identity validation — 2026-12-20

A further source audit of the Companion transaction journal found that `DurableWorkspaceJournal.prepare()` accepted any 64-character string as a workspace root key, whereas the cross-process lease already required exactly 64 lowercase hexadecimal characters. This allowed malformed identities to be written into the journal namespace even though the lease layer rejected them.

- Updated `prepare()` to require `re.fullmatch(r"[a-f0-9]{64}", root_key)`.
- Added regressions for 64-character non-hex and uppercase root keys, in addition to the existing short-key test.
- Changes committed on PR #300 branch `test/companion-cross-process-lease-acceptance-20261220`:
  - service commit `f86d0f8e44473c0e3cb7f0f1c8d1a81128239d87`
  - regression-test commit `eac93cabc2dba68defd804010ce501ce7eec6a52`
- At the immediate refresh, GitHub had not returned workflow runs for the resulting PR head. This is **not validated** until CI/security/container/desktop workflows appear and pass.

This closes a validation inconsistency between the journal and lease identity boundaries; it does not complete the remaining Companion fault-injection, recovery, or cross-platform acceptance matrix.


## Exact-head CI refresh — 2026-12-20

Refreshed GitHub Actions against the current PR head SHAs. This is a point-in-time snapshot; queued, pending, in-progress, and empty job lists are not passes.

| PR | Head SHA | Latest observed workflow state |
|---|---|---|
| #296 | `fdc425faecd3da9c27bcae277cb06274b45e326d` | API CI, Security Scanning, API Container Build completed successfully |
| #297 | `6e7a7c06fad2b8d04c9a4444716588b76970ec61` | API CI and Security Scanning pending; Desktop Release queued |
| #298 | `e9b8d912bb600d1c620cca53f339f9f5d6f857a9` | Security Scanning and Desktop Release succeeded; API CI queued |
| #299 | `50deeaee3199f7941ccd903a4aede06ede7975f5` | Desktop Release succeeded; API CI and Security Scanning queued |
| #300 | `eac93cabc2dba68defd804010ce501ce7eec6a52` | Security Scanning, API CI and API Container Build pending; Desktop Release queued |
| #301 | `5ccebc3a0206bb2af9ceee1366051ce77c002c13` | API CI, Security Scanning, Desktop Release and API Container Build completed successfully |
| #302 | `7d79c66d097003f4ecb6c2fc16f6377c22d2ddd4` | API Container Build succeeded; Desktop Release in progress; API CI and Security Scanning queued |
| #303 | `d591e4a0d9efc9908a1f3daae6c6bfe9d2a0107c` | API Container Build succeeded; Desktop Release in progress; API CI queued; Security Scanning pending |
| #264 | `186e4c1a582548409a096e0030873393589978eb` | Workflow refresh required; previous runs were queued/pending |

For #300, the workflow-run job endpoint returned no jobs for several pending runs; the Desktop Release run exposed all three platform jobs as queued. For #297, API CI and Security Scanning had no job rows yet, while Desktop Release had Linux in progress and macOS/Windows queued. Do not infer success from these incomplete run states.

## Active parallel work and release gates

The parallel tracks remain: (1) NEXUS durable approval-to-execution and recovery, (2) Companion journal/lease fault injection and platform parity, (3) repository intelligence multi-language/incremental indexing, (4) MCP/browser least-privilege grants and isolation, (5) Studio authenticated responsive E2E, (6) ODID/MAC/MAD provider and deployment readiness, (7) isolated model training and evaluation, and (8) release/CI/protected-main hygiene.

No PR in this snapshot is authorized for automatic merge solely because one or more checks passed. NEXUS write-capable tools remain disabled until the full authenticated approval, atomic consumption, execution evidence, restart recovery and independent verification lifecycle is accepted. Production remains NO-GO until MongoDB readiness and authenticated production smoke tests pass.


## Live repository refresh — 2026-12-20 11:20 UTC

This refresh supersedes earlier queued/pending status rows above where the exact head SHA matches. Repository default branch `main` was observed at `aceae134b7eb5acfeaa826aab2ecffd886bc4d06`. The research ledger itself is on PR #297 branch `docs/global-ecosystem-research-status-20261220`, head `b6f61374212678ff07f9cbcd1734f47d2becf732`; it is still open and draft, not merged to main.

### New independently scoped fixes and validation

| PR | Exact head | Scope | Latest observed validation |
|---|---|---|---|
| #300 | `eac93cabc2dba68defd804010ce501ce7eec6a52` | Cross-process Companion workspace-lease exclusion acceptance | API CI, MongoDB integration, web, Windows/Linux Python matrix, security scanning and Linux/Windows desktop packaging succeeded |
| #301 | `5ccebc3a0206bb2af9ceee1366051ce77c002c13` | Strict 64-character lowercase hexadecimal Companion journal root-key validation | API CI, MongoDB integration, web, Windows/Linux Python matrix, security scanning and macOS desktop packaging succeeded |
| #302 | `7d79c66d097003f4ecb6c2fc16f6377c22d2ddd4` | Preserve and validate optional MCP tool arguments in narrowed schemas | API CI, MongoDB integration, web, Windows/Linux Python matrix, security scanning and Linux/macOS/Windows desktop packaging succeeded |
| #303 | `d591e4a0d9efc9908a1f3daae6c6bfe9d2a0107c` | Bound repository-intelligence query limits and reject invalid types before database access | API CI, MongoDB integration, web, Windows/Linux Python matrix, security scanning and Linux/macOS/Windows desktop packaging succeeded |
| #264 | `186e4c1a582548409a096e0030873393589978eb` | MAC deployment-readiness control-plane foundations | API CI, MongoDB integration, web, Windows/Linux Python matrix, security scanning, API container build and Linux/macOS/Windows packaging succeeded |
| #296 | `fdc425faecd3da9c27bcae277cb06274b45e326d` | NEXUS worker stop acknowledgement and continuation fencing | API CI, MongoDB integration, web, Windows/Linux Python matrix, security scanning and container build succeeded |
| #297 | `b6f61374212678ff07f9cbcd1734f47d2becf732` | This ecosystem research ledger and associated compatibility/dependency corrections | API CI, MongoDB integration, web, Windows/Linux Python matrix, security scanning and Linux/macOS/Windows packaging succeeded |

The above are exact-head workflow observations, not production acceptance. The desktop release workflow's release-asset publication step was skipped on pull-request events; platform packaging jobs passed where listed. All listed PRs remained open/draft at this refresh. Passing CI does not authorize merging, enable NEXUS write tools, or establish provider/production readiness.

### Implementation inventory refinements

- **Companion:** PR #300 adds a real spawn-based cross-process lease-exclusion test; PR #301 aligns journal root-key validation with the lease's lowercase SHA-256 identity format. The remaining crash-point, concurrent external-edit, recovery and Windows/POSIX fault-injection matrix is still open.
- **MCP:** PR #302 fixes schema narrowing so optional declared properties are retained and validated while required fields and `additionalProperties: false` remain intact. OAuth lifecycle, server trust, per-tool grants, refresh/revocation and hostile-server integration acceptance remain open.
- **Repository intelligence:** PR #303 bounds symbol/reference result counts and dependency-edge retrieval, rejects booleans/floats/strings for integer limits, and rejects empty/oversized search names before database access. It does not complete multi-language parsing, incremental indexing, semantic ranking, freshness guarantees or retrieval-quality evaluation.
- **MAC:** PR #264's readiness engine and authenticated/audited API foundations have green exact-head checks. Real provider adapters, production secret resolution, hardened deployment-worker hosting, provider rollback/compensation and live drift reconciliation remain unproven.
- **NEXUS:** PR #296's stop acknowledgement and worker fencing checks pass. The complete authenticated approval-to-write journey, atomic one-use approval consumption in the actual model-tool loop, independent tool-result verification, crash/restart acceptance and bounded repair/reverification remain release blockers. Keep write-capable tools disabled.
- **Global ledger:** PR #297 itself has green exact-head CI/security/desktop packaging checks. It remains a draft documentation/remediation PR until reviewed and merged.

### Active issue register — refreshed

The open issue search returned these outstanding work items: #87 Companion multi-file transaction/recovery; #88 governed NEXUS tool loop and automated verification/repair; #64 browser E2E/accessibility/responsive regression; #90 isolated browser automation/MCP/event-driven agents; #89 parallel agents/worktrees/durable jobs; #86 project-scoped repository indexing; #269 Actions runs pending with zero jobs; #265 production MongoDB readiness; #84 production deployment; #170 project deletion/Companion/GridFS recovery; #175 DOMPurify remediation tracking; #63 protected-main reviews and required checks; and #195 workflow dependency dispatch gating. Issue states should be refreshed before closing any item.

### Current operational decision

Production remains **NO-GO**. Main remains at `aceae134b7eb5acfeaa826aab2ecffd886bc4d06`; the above work is in pull requests and is not part of main until merged. Continue the parallel engineering lanes, but do not merge solely on green CI. Preserve MongoDB/ODID/worker readiness gates, exact-principal approval binding, independent review, protected-main enforcement and the user's instruction not to use Vercel Sandbox.


## Live follow-up — 2026-12-20 (post-refresh verification)

### New Companion journal hardening

The active Companion root-identity PR #301 was extended on its existing branch. The shared `_validate_root_key` helper now validates the canonical lowercase 64-character SHA-256 identity before `prepare`, `pending`, and `receipt` operations. Regression coverage rejects empty, non-hex, uppercase, too-short, too-long and non-string root identities on the journal read paths as well as the prepare path. New exact head: `8031cbc105dc1257723f26012be269f1886a7354`. The branch and changed files were re-fetched after the two sequential commits. No exact-head workflow run was visible at the time of this update; validation is pending and must not be inferred from prior PR #301 checks.

This is a narrow input-contract hardening only. It does not close Issue #87: full transaction crash-boundary, concurrent external-edit, Windows/POSIX parity, recovery and device acceptance remain open.

### Research ledger CI refresh

PR #297 remains open and Draft. Its current head at this refresh is `1f975b836869a8281806eeefdddbf3e74d8ceb5a`. Exact-head checks observed on that commit: API CI, MongoDB integration, web, Linux/macOS packaging, Python and web dependency audits, desktop dependency audit, secret scanning, CodeQL and production smoke all succeeded; Windows desktop packaging was still in progress at the last check-run poll. Do not report the entire desktop matrix green until the Windows package job completes successfully.

### Current governance boundary

- PR #301's new commits need fresh exact-head CI and review.
- PR #297 remains Draft and unmerged; its research ledger is not part of `main`.
- The broader open PR stack remains unmerged and must be reviewed for dependency/stack relationships before integration.
- NEXUS write-capable tools remain disabled until the actual model-tool loop has exact principal/project/tool/argument binding, atomic one-use approval consumption, restart recovery, execution evidence and independent verification.
- Production remains NO-GO pending verified MongoDB, ODID, API/worker and authenticated end-to-end readiness. No Vercel Sandbox or production configuration was changed.



### Follow-up — Companion recovery-manifest revalidation

PR #301 was extended again at exact head `aba4a26b059918899c0cc1fb4b145e8828cbe7cf`. The pending-journal read path now re-runs the complete write-ahead manifest validator before returning records to recovery. This rechecks patch field shape, path safety, duplicate paths, operation semantics, UTF-8 content, before-image and result hashes, and aggregate size limits instead of trusting JSON merely because it was previously persisted. A regression test tampers with a persisted result hash and asserts that pending recovery rejects the record as corrupt. The branch, source, test and PR head were re-fetched and verified. Exact-head CI has started; Windows tests and macOS packaging were in progress while other jobs were queued. No test result is claimed until the jobs finish.

This hardening protects the recovery consumer against malformed or tampered local journal payloads. It does not satisfy all of Issue #87's crash, concurrent-edit, native-handle and platform acceptance matrix.


## Live follow-up — parallel MCP schema hardening (2026-12-20)

### PR #302 — optional MCP argument schema validation

PR #302 has been extended on its existing fix/mcp-optional-tool-schema-20261220 branch. In addition to preserving bounded optional tool arguments, the schema normalizer now rejects non-finite numeric bounds and inconsistent minimum/maximum pairs; string length constraints applied to non-string types, fractional/negative/oversized lengths, and minLength greater than maxLength; and enums with empty/oversized lists, duplicate values, values incompatible with the declared primitive type, oversized strings/integers, or non-finite numbers.

Negative numeric bounds are accepted when valid, rather than incorrectly rejecting all negative values. Tests cover malformed and valid negative-bound cases, including very large integer enum values.

Exact new head: 003ba98b19de33f6f2908a2f636b021eba0860dd. The changed service and test files were re-fetched after the sequential commits. GitHub reported push-triggered API CI and Security Scanning runs, but both currently have zero jobs and no completed results. Treat PR #302 validation as pending / workflow dispatch anomaly, not green. No merge or production enablement is authorized by this work.

### Exact-head status refresh

- PR #301 head aba4a26b059918899c0cc1fb4b145e8828cbe7cf: API CI and API container build completed successfully; Security Scanning and Desktop Release were still in progress at the last poll.
- PR #303 head d591e4a0d9efc9908a1f3daae6c6bfe9d2a0107c: API CI, API Container Build, Security Scanning and Desktop Release workflows completed successfully at workflow level.
- PR #296 head fdc425faecd3da9c27bcae277cb06274b45e326d: PR body documents prior exact-head API CI, security and container success; these are not proof of the outstanding live approval-to-write or process-kill/restart gates.
- PR #297 remains a draft research ledger, not merged to main.

### Architecture/security research cross-check

The current MCP security guidance reinforces audience-bound tokens, short-lived scoped credentials, explicit per-client consent, exact redirect URI matching, single-use OAuth state, and principal-bound state handles. ODEI's MCP roadmap must therefore add OAuth audience validation, least-privilege per-tool grants, explicit consent and revocation, while keeping server allowlists deployment-owned and tools read-only until governed approvals are proven. References: MCP Authorization Security Considerations and Security Best Practices; OWASP MCP Security Cheat Sheet.

Production remains NO-GO. Main is unchanged at aceae134b7eb5acfeaa826aab2ecffd886bc4d06; the PRs above are unmerged. Continue parallel lanes, but require exact-head checks, review, dependency reconciliation, MongoDB/ODID/API-worker readiness and authenticated end-to-end evidence before release.


## Live follow-up — parallel MCP and semantic-index validation (2026-12-20)

### PR #302 — MCP schema cross-constraint validation

The existing MCP optional-argument branch was extended again. The narrowed schema now checks that enum values also satisfy the declared string minLength/maxLength or numeric minimum/maximum constraints, preventing a contradictory schema from reaching model tool dispatch. New regression cases cover enum values outside string and numeric bounds. Exact head: 835b24c57293b83795f7017a5859bd4ad8f956a1. The service and test files were re-fetched and their latest blob IDs verified. GitHub has created fresh API CI, Security Scanning, API Container Build and Desktop Release runs for this exact head; at the last poll they were queued or pending, so no pass is claimed.

### PR #303 — semantic vector input hardening

The repository-index query-bounds branch was extended in parallel. Semantic search now rejects invalid limits (including booleans, floats and strings), malformed/empty/oversized embedding vectors, booleans, non-finite values and out-of-range magnitudes before querying MongoDB. It uses a stable Euclidean norm and skips malformed stored vectors rather than allowing them into ranking. Tests verify pre-database rejection, malformed stored-vector filtering, stable valid ranking and oversized integer handling. Exact head: 9c2a4059d6a59b91dcb2578ad6d95439b48f3b41. The changed service and test files were re-fetched and verified. No exact-head workflow run was visible at the last poll; validation remains pending and must not be inferred from older PR #303 checks.

### PR #301 — Companion exact-head CI refresh

PR #301 exact head aba4a26b059918899c0cc1fb4b145e8828cbe7cf now has completed API CI, API Container Build, Security Scanning and Desktop Release workflows, all with success conclusions. This is CI evidence for the current branch head, not proof that every Companion crash/recovery/platform acceptance requirement is complete. PR remains draft and unmerged.

### NEXUS lifecycle remains governed

PR #296's current branch documents successful exact-head API CI, security scanning and container build, with MongoDB integration and web/desktop checks in its stated validation. Its remaining gates are still the live authenticated approval creation/decision and atomic one-use consumption path, independent execution-result verification, process-kill/restart acceptance, and periodic lease recovery. Keep write-capable tools disabled until all gates are independently demonstrated.

### Current integration boundary

PR #302, #303, #301, #296 and this ledger PR remain open draft work, not merged to main. Main remains aceae134b7eb5acfeaa826aab2ecffd886bc4d06 at this observation. PR #302 exact-head CI is pending/queued; PR #303 exact-head CI is not yet visible. No merge, production deployment, Vercel Sandbox use or production configuration change was performed. Continue exact-head validation, review and dependency reconciliation before integration.


## CI scheduling refresh — PRs #302 and #303 (2026-12-20)

A fresh Jobs API poll changes the earlier zero-job observation for PR #302. On exact head `835b24c57293b83795f7017a5859bd4ad8f956a1`:
- API Container Build run `50620466703`: `build-and-smoke` passed.
- API CI run `50620466757`: all 8 matrix/integration/web/security-support jobs have been created and are queued.
- Security Scanning run `50620466699`: all 5 jobs have been created and are queued.
- Desktop Release run `50620466684`: all 3 platform package jobs have been created; Linux is in progress and Windows/macOS are queued.

Therefore PR #302 is no longer in the pending-with-zero-jobs state for these latest runs. The API container build is green, but API CI, security and desktop are not yet complete. Do not call the PR fully validated until those exact-head jobs finish.

PR #303 exact head `9c2a4059d6a59b91dcb2578ad6d95439b48f3b41` remains mixed: API Container Build run `50620532332` has a build-and-smoke job in progress; Desktop Release run `50620532323` has all three platform jobs queued; API CI run `50620532438` and Security Scanning run `50620532329` currently return zero jobs. This is still a scheduling anomaly for those two workflows and not a code-test failure or pass. Preserve required checks and investigate the workflow/Actions control plane rather than weakening CI.


## Exact-head CI findings and correction — 2026-12-20

### PR #296 — NEXUS authenticated stop/resume lifecycle
Current checked head `fdc425faecd3da9c27bcae277cb06274b45e326d` has completed exact-head checks:
- API CI `50606118097`: 8/8 passed, including MongoDB integration, Windows/Ubuntu Python matrix, web, desktop security and production smoke.
- Security Scanning `50606118083`: 5/5 passed, including CodeQL, secret scanning and dependency audits.
- API Container Build `50606118149`: passed.

This validates the current stop/resume, lease-fencing and continuation-recovery changes at CI level. It does not complete the live model-tool approval-to-write path, independent result verification or production-host acceptance. Write-capable tools remain disabled.

### PR #302 — MCP optional schema validation
At head `835b24c57293b83795f7017a5859bd4ad8f956a1`, API Container Build passed, but API CI failed in the Ruff lint step on all three Python matrix jobs. The exact failure was import ordering in `apps/api/odei_api/services/mcp_gateway.py` (`json` needed to precede `math`); the test step was skipped because lint failed. The source import order has now been corrected in commit `0a79fd4b3d9cd444b246499d23d693ce3b6ee612`.

Fresh push runs for that corrected commit:
- Security Scanning `50620999341`: all 5 jobs created and queued.
- API CI `50620999337`: pending and still returns zero jobs at this observation.

The corrected source is not yet validated; wait for new exact-head API CI and security results. Do not count the previous container/API/security results as validation of this new commit.

### PR #303 — repository-index bounds
At head `9c2a4059d6a59b91dcb2578ad6d95439b48f3b41`, API Container Build passed and Desktop Release has three jobs created (macOS/Linux passed, Windows in progress). API CI `50620532438` and Security Scanning `50620532329` remain pending with zero jobs. This remains an Actions scheduling issue, not a passing test result.

No branch protection or security checks were bypassed, no Draft PR was merged, and no production deployment was performed.


## Live workflow refresh — 2026-12-20 (after MCP import-order correction)

### PR #302 — corrected MCP schema branch
Current PR head is `0a79fd4b3d9cd444b246499d23d693ce3b6ee612`. The earlier exact-head API CI run failed Ruff import sorting because `math` preceded `json`; the import order has been corrected. Fresh runs now create jobs (the previous zero-job observation is superseded):
- API CI `50621004723`: all 8 jobs created. Production smoke passed; MongoDB integration, web, desktop security and four Python matrix jobs are running or queued.
- Security Scanning `50621004724`: all 5 jobs created and queued.
- API Container Build `50621004788`: passed.
- Desktop Release `50621004738`: Linux packaging passed; Windows and macOS packaging are in progress.

The corrected commit is not yet fully validated. Do not carry forward results from the prior failing commit or mark the PR green until all exact-head jobs complete.

### PR #303 — repository intelligence query bounds
Current head remains `9c2a4059d6a59b91dcb2578ad6d95439b48f3b41`. The API CI run `50620532438` now has all 8 jobs created; web and Python jobs are running while remaining jobs are queued. Security Scanning `50620532329` now has all 5 jobs created; secret scanning passed and four other jobs are queued. API Container Build and Desktop Release completed successfully. The earlier empty-jobs observation is superseded for these latest runs, but API CI/security are still incomplete.

### CI scheduling issue #269
The current #302 and #303 runs demonstrate that new jobs can be created; they do not establish the root cause of earlier pending/zero-job runs across other PRs. Preserve #269 as an infrastructure follow-up until the affected historical/current runs and Actions control-plane cause are reconciled. No required checks, branch protections or security workflows were weakened.

### Integration boundary
Main remains `aceae134b7eb5acfeaa826aab2ecffd886bc4d06`. PR #302 and #303 remain open Draft branches. No merge or production deployment occurred. NEXUS write-capable tools remain disabled pending the full authenticated approval, atomic consumption, restart recovery, evidence and independent-verification gate. Production remains NO-GO pending MongoDB, ODID, API/worker and authenticated E2E readiness.


## Parallel desktop regression follow-up — 2026-12-20

PR #301 Companion journal hardening was extended on the same branch after inspection found that the node-gyp compatibility script printed literal backslash-n sequences instead of line breaks. The script now emits actual line breaks. Added desktop Node regression tests for legacy tar-v8 patch application/idempotency and for leaving modern iterator-based node-gyp code unchanged; the desktop test command now runs all tests/*.test.cjs files.

Latest PR #301 head: b63ae31a0b4fe1ca117838b2df31cf5871b65323. The updated files were re-fetched and verified. No exact-head workflow run was visible immediately after the final commit, so the new regression tests and output fix remain awaiting CI; prior green PR #301 checks do not validate this new head.

### Latest validation poll — PRs #302 and #303
- PR #302 head 0a79fd4b3d9cd444b246499d23d693ce3b6ee612: API CI 50621004723 completed 8/8 successfully, including MongoDB integration, web, desktop security, production smoke and all four Python jobs. Security Scanning 50621004724 has 5 jobs created; Python dependency audit passed and the remaining four jobs were queued at the last poll. API Container Build 50621004788 passed. Desktop Release 50621004738: Linux passed; Windows and macOS remained in progress. PR is not fully validated until security and desktop complete.
- PR #303 head 9c2a4059d6a59b91dcb2578ad6d95439b48f3b41: API CI 50620532438 has all 8 jobs; web, production smoke, Ubuntu Python 3.10/3.12 and Windows Python 3.12 passed, Windows Python 3.10 remained in progress, and MongoDB integration/desktop security were queued. Security Scanning 50620532329: secret scanning, desktop and web dependency audits passed; CodeQL was in progress and Python dependency audit queued. API Container Build and Desktop Release completed successfully. Do not report the full PR as green until the remaining jobs finish.

Main remains aceae134b7eb5acfeaa826aab2ecffd886bc4d06; PRs remain unmerged. NEXUS write tools remain disabled and production remains NO-GO pending the previously documented lifecycle, MongoDB, ODID, worker and authenticated E2E gates.


## CI refresh — PR #301 new desktop regression head

Latest PR #301 head b63ae31a0b4fe1ca117838b2df31cf5871b65323 now has fresh pull-request workflow runs:
- Desktop Release 50621268067: three platform jobs created and queued.
- API CI 50621268077, Security Scanning 50621268107, and API Container Build 50621268105: runs created but their latest Jobs API responses are empty at this observation. Push-event API CI 50621263789 and Security Scanning 50621263792 also remain pending with zero jobs.
This is not a pass. The new node-gyp patch regression tests and desktop command integration must be validated on this exact head. Preserve all checks and continue tracking the zero-job scheduling anomaly under issue #269.


## Latest job-level poll — 2026-12-20

- PR #302 exact head 0a79fd4b3d9cd444b246499d23d693ce3b6ee612: API CI 50621004723 is fully green (8/8). Security Scanning 50621004724: Python and web dependency audits passed; CodeQL, secret scanning and desktop dependency audit remain queued. Desktop Release 50621004738: Linux and macOS passed; Windows remains in progress. API Container Build 50621004788 passed. Overall PR validation is incomplete.
- PR #303 exact head 9c2a4059d6a59b91dcb2578ad6d95439b48f3b41: API CI 50620532438 has 7/8 jobs passed; MongoDB integration remains queued. Security Scanning 50620532329 has four checks passed; CodeQL remains in progress. Desktop Release 50620532323: Linux, macOS and Windows packaging passed; release-asset publication was skipped for the pull-request event. API Container Build passed. Overall PR validation is incomplete pending MongoDB integration and CodeQL.
- PR #301 exact head b63ae31a0b4fe1ca117838b2df31cf5871b65323: Desktop Release created all three platform jobs, queued at last poll. API CI, Security Scanning and API Container Build runs exist but each latest Jobs API response is empty; no validation is claimed for the newly added desktop regression tests.

No merges or deployments. Main remains aceae134b7eb5acfeaa826aab2ecffd886bc4d06. The exact-head CI state above is a point-in-time snapshot and must be refreshed before any merge decision.


## Parallel regression expansion and latest exact-head checks — 2026-12-20

### PR #301 — Companion journal and desktop node-gyp guard
After the prior desktop regression tests were added, two more fail-closed cases were added: unsupported node-gyp install layouts must throw without modifying the file, and missing install files must return a precise error. The current PR #301 head is 05bec89df38009b38a4e43776dd99c1bc7d087db. Fresh push workflows Security Scanning 50621541629 and API CI 50621541718 exist but have empty job lists at last poll; no new-head tests are considered passed. The Desktop Release workflow for the previous head had Linux/macOS passed and Windows queued. This latest commit still needs exact-head desktop and API/security validation.

### PR #302 — MCP optional argument validation
At the latest poll, exact-head API CI 50621004723 passed all 8 jobs; Security Scanning 50621004724 passed all 5 jobs; Desktop Release 50621004738 passed Windows, Linux and macOS packaging (release publishing skipped for PR event); API Container Build 50621004788 passed. This is complete CI evidence for this PR head, but PR remains open/draft and still needs review/merge requirements. CI does not establish production integration.

### PR #303 — repository query bounds
At the latest poll, exact-head API CI 50620532438 passed all 8 jobs; Security Scanning 50620532329 passed all 5 jobs; Desktop Release 50620532323 passed all three platform packaging jobs (release publishing skipped for PR event); API Container Build 50620532332 passed. This is complete CI evidence for this PR head, but PR remains open/draft and still needs review/merge requirements.

### PR #297 — research ledger workflow
Latest runs API CI 50621351300 had all 8 jobs queued; Security Scanning 50621351271 had Python dependency audit passed and four jobs queued; Desktop Release 50621351320 had Linux packaging passed and Windows/macOS in progress. No final pass claimed.

Main remains aceae134b7eb5acfeaa826aab2ecffd886bc4d06. All referenced PRs remain unmerged at this snapshot. No required checks were bypassed. NEXUS write-capable tools remain disabled pending the governed lifecycle gate; production remains NO-GO pending MongoDB, ODID, API/worker and authenticated E2E readiness.


## Additional NEXUS and Companion regression work — 2026-12-20

### PR #296 — NEXUS worker lease validation
Added parameterized regression coverage proving malformed continuation worker lease IDs (empty, too short/long, uppercase, non-hex, null, numeric and boolean) are rejected before project authorization or storage access. Current exact head: f530385af4229549c455d540387b272379ae7bc5. Push API CI 50621602706 has all 8 jobs created/queued; Security Scanning 50621602725 has all 5 jobs created/queued. These tests are not yet passed on the new head. Earlier head fdc425faecd3da9c27bcae277cb06274b45e326d had API CI, Security Scanning and Container Build all pass, but those results do not validate this new commit.

### PR #301 — Companion / desktop
Current head remains 05bec89df38009b38a4e43776dd99c1bc7d087db, with fail-closed node-gyp compatibility tests added. Pull-request runs now exist: API Container Build 50621546244 and Desktop Release 50621546332 queued; API CI 50621546316 pending; Security Scanning 50621546359 pending. API CI and Security job creation remained incomplete/empty at last job poll. Push API CI 50621541718 also returned zero jobs; Security Scanning 50621541629 created five queued jobs. Do not mark the new regression tests as passed until exact-head CI completes.

### Latest PR #302/#303 status
PR #302 exact head 0a79fd4b3d9cd444b246499d23d693ce3b6ee612 now has complete green API CI (8/8), Security Scanning (5/5), and Windows/macOS/Linux Desktop Release (3/3); Container Build passed. PR #303 exact head 9c2a4059d6a59b91dcb2578ad6d95439b48f3b41 now has complete green API CI (8/8), Security Scanning (5/5), and Desktop Release (3/3); Container Build passed. Both remain open Draft PRs, not merged.

PR #297 research ledger PR workflows remain queued/in progress; latest observation had Windows and macOS packaging in progress, Linux passed, and API/security jobs queued or partially passed. Main remains aceae134b7eb5acfeaa826aab2ecffd886bc4d06. No merge/deploy; NEXUS write capability and production remain gated as above.


## Exact-head CI refresh — 2026-12-20 (03:54 local)

- PR #301 current head `05bec89df38009b38a4e43776dd99c1bc7d087db`: API CI run `50621546316` has 8 jobs created (Windows Python 3.10 in progress; other jobs queued); Security Scanning `50621546359` has CodeQL in progress and four jobs queued; API Container Build `50621546244` passed; Desktop Release `50621546332` has Linux/macOS passed and Windows in progress. This head is not fully validated.
- PR #296 current head `f530385af4229549c455d540387b272379ae7bc5`: API CI `50621606747`, Security Scanning `50621606721`, and API Container Build `50621607252` all have jobs created; API CI Windows Python 3.12 and CodeQL are in progress, other jobs queued. No exact-head pass yet.
- PR #302 head `0a79fd4b3d9cd444b246499d23d693ce3b6ee612`: API CI, Security Scanning, Desktop Release and API Container Build all completed successfully at workflow level.
- PR #303 head `9c2a4059d6a59b91dcb2578ad6d95439b48f3b41`: API CI, Security Scanning, Desktop Release and API Container Build all completed successfully at workflow level.
- PR #297 research-ledger head `e1c79c4f05f3dcd2e2780d6e74472db933a8b6f4`: API CI remains partially queued/in progress; Security Scanning partially queued; all three desktop platform packaging jobs passed (PR release publication skipped).

This refresh supersedes earlier pending/zero-job observations for the exact workflow runs above. Main remains `aceae134b7eb5acfeaa826aab2ecffd886bc4d06`; these PRs are still unmerged. Do not infer feature completeness from workflow-level success alone. NEXUS write-capable tools remain disabled pending authenticated approval, atomic one-use consumption, restart recovery, lease fencing and independent result verification. Production remains NO-GO pending MongoDB readiness, ODID production configuration, API/worker readiness and authenticated E2E.


## Additional NEXUS recovery hardening — 2026-12-20

PR #296 was extended after source inspection found that recovery validation built a set from provider-controlled function-call IDs without first checking their types. A malformed list/dict call ID could raise an unhandled TypeError instead of failing closed. The validator now rejects non-string, empty and oversized function-call IDs before duplicate detection. Added parameterized regression cases for list, dict, boolean, empty and oversized IDs.

Exact new head: `d225eead3a0e06b054964a854aba57eb87019f1a`. Fresh exact-head API CI, Security Scanning and API Container Build runs were created (IDs are recorded by GitHub Actions). Validation is pending; earlier PR #296 CI results do not validate this new commit. Write-capable tools remain disabled until the complete live approval-to-execution, restart-recovery and independent-verification gate passes.


## CI follow-up — 2026-12-20

- PR #296 head `d225eead3a0e06b054964a854aba57eb87019f1a`: Ubuntu Python 3.10 and 3.12 plus desktop-security passed; Windows Python 3.10 was in progress; remaining API jobs queued. CodeQL was in progress; desktop dependency audit passed; other security jobs queued. API Container Build was queued. No complete exact-head pass yet.
- PR #301 head `05bec89df38009b38a4e43776dd99c1bc7d087db`: all three desktop platform packaging jobs passed; API container passed; Windows Python 3.10/3.12, MongoDB integration, production smoke and desktop security passed; Ubuntu matrix and web jobs remained queued. Security CodeQL, desktop and web audits passed; Python dependency audit was in progress and secret scanning queued. Workflow completion not yet established.
- PR #302 head `0a79fd4b3d9cd444b246499d23d693ce3b6ee612`: API CI, Security Scanning and API Container Build all passed; Desktop Release passed for Windows/Linux/macOS (release-asset publication skipped).
- PR #303 head `9c2a4059d6a59b91dcb2578ad6d95439b48f3b41`: API CI, Security Scanning and API Container Build all passed; Desktop Release passed for Windows/Linux/macOS (release-asset publication skipped).

These are exact-head workflow observations, not proof of module completeness. Main remains unchanged; no merge or production deployment was performed. NEXUS write-capable tools remain disabled until the actual approval-to-execution lifecycle, restart recovery and independent result verification pass.


## CI observation refresh — 2026-12-20 (later poll)

- PR #296 head `d225eead3a0e06b054964a854aba57eb87019f1a`: API container build completed successfully. API CI Ubuntu Python 3.10/3.12, desktop-security and production-smoke-script passed; Windows Python 3.10/3.12 were in progress and MongoDB integration/web were queued. Security CodeQL and desktop dependency audit passed; web dependency audit was in progress; secret and Python dependency scans queued. Overall workflows remain incomplete.
- PR #301 head `05bec89df38009b38a4e43776dd99c1bc7d087db`: all five security jobs passed; API container build passed; Windows Python 3.10/3.12, MongoDB integration, production smoke and desktop-security passed; Ubuntu Python 3.10/3.12 and web jobs were in progress. Desktop packaging for Linux/Windows/macOS had passed. API CI and Security workflow completion still pending at the poll.
- No merge, deployment, or production-readiness claim follows from these partial workflow results.


## Additional Companion journal hardening — 2026-12-20

PR #301 was extended with durable receipt validation:
- Finalization now requires a receipt object, rejects non-JSON values (including NaN/Infinity), enforces strict UTF-8 encoding and retains the 64 KiB bound.
- Receipt reads now fail closed with `WorkspaceJournalError` when persisted JSON is malformed or is not an object.
- Regression tests cover non-object receipts, non-standard numeric JSON, and corrupted persisted receipt shape.
- Commits: service `6053821878b98c24cb9969a76c6c0dcf93217fc3`; tests/head `ff66da9b08f0d08809c77fdecf20bb09cd105ded`.
- Exact-head workflows for this newest commit had not yet appeared at the time of the poll; validation is pending. Earlier PR #301 head `05bec89df38009b38a4e43776dd99c1bc7d087db` had API CI, security scanning, container build and Linux/Windows/macOS packaging pass in full.

## Newly confirmed NEXUS CI — 2026-12-20

PR #296 head `d225eead3a0e06b054964a854aba57eb87019f1a` now has successful API CI (8 jobs), Security Scanning (5 jobs) and API Container Build. This validates that commit's tests/build/scans only; it does not establish full governed model-tool write execution or production readiness.

The ledger PR #297 head `50d43a7c70a9cdacf64d828b486c3b31f862a4a4` also completed API CI (8 jobs), Security Scanning (5 jobs) and Linux/Windows/macOS packaging successfully; draft release-asset publication was skipped.


## Newest Companion receipt-hardening CI queued — 2026-12-20

For PR #301 exact head `ff66da9b08f0d08809c77fdecf20bb09cd105ded`, GitHub created fresh workflows: API CI run `50622661373`, Security Scanning `50622661309`, Desktop Release `50622661407`, API Container Build `50622661357`. At the latest poll, API CI production smoke was in progress and other API jobs queued; security jobs were in progress/queued; Windows desktop packaging was in progress and Linux/macOS queued; container build queued. No pass is claimed for this newest head yet.


## Companion receipt lint failure and correction — 2026-12-20

- Exact-head API CI run `50622661373` exposed Ruff TRY004 on PR #301: invalid receipt object type raised ValueError rather than TypeError. The Windows Python 3.12 lint job failed for this specific reason; the remaining jobs were still running/queued at the poll.
- Corrected the exception type in `apps/api/odei_api/services/workspace_transaction_journal.py`, preserving the error message and existing regression expectation.
- Correction commit / PR #301 head: `324b2fd6f5be2a2a45161b189e7eb14d000ec6f3`.
- Fresh exact-head workflow results had not appeared at the time of the follow-up poll. Validation remains pending; the failed prior run is not represented as green.


## Research refresh and exact-head CI follow-up — 2026-12-20

### MCP authorization research refresh
The current MCP authorization specification and security guidance reinforce the following requirements for ODEI's HTTP MCP integrations:
- Discover the protected resource and authorization server metadata; do not assume a fixed issuer or endpoint.
- Use OAuth 2.1 authorization code with PKCE S256 for public clients, exact registered HTTPS/localhost redirect URIs, single-use state and bounded callback handling.
- Request only the scopes challenged/needed for the current operation; treat the challenge as authoritative and support incremental step-up without silently granting omnibus scopes.
- Bind tokens to the MCP resource audience; validate issuer, audience, expiry and scopes before processing. Never put access tokens in URLs or pass an inbound MCP token through to an upstream provider.
- Store credentials securely, use short-lived access tokens and rotate refresh tokens for public clients; keep per-client and per-user consent records auditable.

Sources: [MCP Authorization (2026-07-28)](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization), [MCP Authorization Security Considerations](https://modelcontextprotocol.org/specification/2026-07-28/basic/authorization/security-considerations), [MCP Security Best Practices](https://modelcontextprotocol.org/docs/2026-07-28/tutorials/security/security_best_practices). This is a research/design update, not evidence that OAuth is implemented in ODEI.

### PR #301 — receipt validation lint correction
- Current head: `324b2fd6f5be2a2a45161b189e7eb14d000ec6f3` on `fix/companion-root-key-validation-20261220`.
- Corrected the wrong-type receipt exception from ValueError to TypeError to satisfy Ruff TRY004 while retaining the fail-closed behavior.
- Fresh exact-head API CI run `50622818804`: production smoke and desktop-security passed; Ubuntu Python 3.10/3.12, Windows Python 3.10/3.12, web and MongoDB integration were queued at the latest poll.
- Security Scanning `50622818803`: desktop dependency audit passed; secret scanning, CodeQL, web and Python dependency audits were queued.
- API Container Build `50622818816` was queued. Desktop Release `50622818785`: Linux/macOS in progress and Windows queued.
- The correction is not fully validated until all exact-head jobs complete. Previous failed-head results remain historical and are not counted as validation of this head.

No PR was merged and no deployment was performed. NEXUS write-capable tools remain disabled pending the complete approval-to-execution, one-use consumption, restart-recovery, lease-fencing and independent-verification gates. Production remains NO-GO pending MongoDB/ODID/API-worker readiness and authenticated E2E acceptance.


## Companion receipt-test expectation correction — 2026-12-20

- PR #301 exact head `324b2fd6f5be2a2a45161b189e7eb14d000ec6f3` completed API CI run `50622818804` with four matrix failures (Ubuntu and Windows, Python 3.10 and 3.12). All four failures were the same regression-test mismatch: implementation correctly raises TypeError for a non-object receipt, while the test still expected ValueError. Ruff passed in all four jobs; the remaining test suite passed (653–658 passed depending on platform, with expected skips).
- Security Scanning run `50622818803` passed all five jobs. Desktop Release run `50622818785` passed Linux, macOS and Windows packaging; release-asset publication was skipped. API Container Build run `50622818816` passed.
- Updated the regression expectation to TypeError, preserving the implementation's type-correct fail-closed behavior. New commit / current PR #301 head: `32d79334cf8a129e7b2e8d345acb224881b3ce82`.
- No workflow runs for the new head were returned at the time of this ledger update. Its exact-head validation is pending; the previous failed matrix is not counted as a pass.
- PR #297 latest observed API CI run `50622960268` passed all eight jobs; Desktop Release run `50622960455` passed Linux/macOS/Windows packaging; draft release-asset publication was skipped.

No merge or deployment was performed. NEXUS write-capable tools remain disabled pending the full governed model-tool lifecycle and recovery/security acceptance. Production remains NO-GO pending infrastructure and authenticated end-to-end gates.


## Exact-head CI completion — 2026-12-20 (latest refresh)

### PR #301 Companion journal hardening
Current head: `32d79334cf8a129e7b2e8d345acb224881b3ce82`.
- API CI run `50623867415`: all 8 jobs passed, including web, Ubuntu/Windows Python 3.10/3.12, MongoDB integration, production smoke and desktop security.
- Security Scanning run `50623867509`: all 5 jobs passed (secret scanning, CodeQL, Python/web dependency audits and desktop dependency audit).
- API Container Build run `50623867426`: build-and-smoke passed.
- Desktop Release run `50623867356`: Linux, macOS and Windows packaging passed; release-asset publication was skipped.
- A duplicate PR-triggered API CI run `50623864120` and Security Scanning run `50623864087` also completed successfully.
- The correction commit changes the receipt regression expectation from ValueError to TypeError; this resolves the previous exact-head matrix failure. These checks validate this PR head, not complete Companion crash-recovery acceptance.

### PR #297 global research ledger
Current head: `8d482a401fac8d025a24fab27cd5eab21eed05c9`.
- API CI run `50623897895`: all 8 jobs passed.
- Security Scanning run `50623897915`: all 5 jobs passed.
- Desktop Release run `50623897892`: Linux, macOS and Windows packaging passed; release-asset publication was skipped.
- A duplicate security run `50623892985` also completed successfully.

Both PRs remain open and unmerged at this observation. Passing CI does not replace independent review or branch-protection requirements. No production deployment was performed. NEXUS write-capable tools remain gated, and production readiness remains NO-GO pending full security/recovery and infrastructure acceptance.

## Exact-head CI refresh — 2026-12-20 (current repository poll)

The following workflow runs were retrieved against the current PR head SHAs, not inferred from earlier commits:

- PR #296, head `d225eead3a0e06b054964a854aba57eb87019f1a`: API CI `50621833415` passed; Security Scanning `50621833434` passed; API Container Build `50621833430` passed.
- PR #297, current research-ledger head `cd8b317b2b8cba98ac090459b4bb77452b32eab3`: API CI `50624342635` passed; Security Scanning `50624342674` passed; Desktop Release `50624342640` passed. The desktop release workflow's platform packaging passed; PR release publication is not a production release.
- PR #301, head `32d79334cf8a129e7b2e8d345acb224881b3ce82`: API CI `50623867415` passed; Security Scanning `50623867509` passed; API Container Build `50623867426` passed; Desktop Release `50623867356` passed.
- PR #302, head `0a79fd4b3d9cd444b246499d23d693ce3b6ee612`: API CI `50621004723`, Security Scanning `50621004724`, Desktop Release `50621004738`, and API Container Build `50621004788` all passed.
- PR #303, head `9c2a4059d6a59b91dcb2578ad6d95439b48f3b41`: API CI `50620532438`, Security Scanning `50620532329`, Desktop Release `50620532323`, and API Container Build `50620532332` all passed.

All five PRs remain open Draft PRs at this poll. Passing exact-head CI does not satisfy independent review, protected-main merge requirements, full feature acceptance or production deployment. PR #296 still provides lifecycle storage/approval primitives rather than proof that the actual live model-tool loop completes the governed write lifecycle. NEXUS write-capable tools remain disabled. No PR was merged and no production deployment was performed.


## 2026-12-20 live repository audit addendum

### Mainline evidence refresh

- Audited default branch `main` at `aceae134b7eb5acfeaa826aab2ecffd886bc4d06`; the recursive tree contains 387 entries. The existing `docs/MODULE_CATALOG.md` and `docs/IMPLEMENTATION_STATUS.md` still carry 2026-11-29/2026-12-03 snapshots and must not be presented as current without reconciliation to this ledger.
- The repository reports an active ruleset named **ODEI Studio - Protected Main**. The connected GitHub integration cannot read the full branch-protection endpoint, so required checks/reviewer settings remain unverified.
- The latest inspected mainline Production Smoke run, `50594555362`, failed in its sole acceptance job. The exact cause in the job log is `BASE_URL=https://zurios.vercel.app`; the smoke script requested the Zuri OS root and received HTTP 404. This is an origin/product-boundary configuration defect, not proof that the standalone ODEI deployment is unavailable.
- The same mainline smoke workflow has repeated failures against the same commit. Do not suppress the check or weaken acceptance. PR #272 contains the standalone ODEI-origin correction, but its inspected Security Scanning run fails because the web dependency audit still finds DOMPurify <=3.4.18 through Monaco.

### Parallel remediation created during this audit

- **PR #304** (`fix/standalone-smoke-and-dompurify-20261220`) integrates the standalone ODEI smoke correction from PR #272 with the DOMPurify 3.5.1 package/lockfile remediation from PR #299. It is Draft and its exact-head API CI and Security Scanning were pending at the time of this snapshot. It is not merged and must pass all checks and independent review.
- PRs #296 and #298–303 were inspected as open Draft work. Their latest observed exact-head API/security/container/desktop runs were successful where applicable; this is branch-level CI evidence only, not merge or production acceptance.
- The latest observed PR #297 documentation head `f6e7ce24a551b84de784b99be84c2f3dd3c737b1` passed API CI, Security Scanning and Desktop Release. The branch remains Draft/unmerged; review the five-file scope carefully because it also includes the separate node-gyp and DOMPurify remediations now tracked by focused PRs.

### Updated external platform research

- Vercel's current platform documentation now describes Services for multi-service frontend/backend deployment, Queues for durable message delivery, Workflows for replayable durable steps, and Daemons for long-running consumers. These are potential adapter/hosting options, not an instruction to migrate ODEI's durable MongoDB task authority or use paid Sandbox compute.
- OpenAI's current Responses API guidance recommends Responses for new agentic integrations, while Realtime supports low-latency speech-to-speech sessions and tool calls. These should be provider adapters behind NEXUS policy/approval, not alternate authority paths.
- MCP authorization guidance describes OAuth-based authorization for HTTP transports. ODEI must still bind every grant to its own tenant/project/actor policy and audit trail; MCP protocol authorization is not a substitute for ODEI authorization.

### Release posture

Production remains **NO-GO**. Keep write-capable NEXUS tools disabled until the actual model-tool loop passes exact principal/project/tool/argument binding, atomic one-use approval consumption, encrypted continuation, worker fencing, process-restart recovery, independently verified results and audit tests. The mainline smoke failure, ODID production configuration, MongoDB identity/data/topology/backup acceptance, worker fleet, production secrets, authenticated E2E, desktop target-device acceptance and independent review remain separate gates.


## Exact-head validation and acceptance backlog refresh — 2026-12-20 (latest continuation)

### PR #304 integrated release remediation — exact-head result

- Current head: `3d7f228993c96f19521d8269b75fb07b544048d3`.
- API CI completed successfully: Ubuntu/Windows Python 3.10 and 3.12, web, MongoDB integration, production-smoke-script and desktop-security checks passed.
- Security Scanning completed successfully: CodeQL, secret scanning, Python dependency audit, web dependency audit and desktop dependency audit passed.
- Desktop Release completed successfully: Linux, Windows and macOS packaging passed. Draft release-asset publication was skipped.
- The exact-head result validates the corrected node-gyp diagnostic escaping and the standalone ODEI smoke/DOMPurify changes on this PR branch. It does not merge the PR or establish production readiness.
- PR #304 remains a Draft pull request. Independent review, merge protection and deployment acceptance remain required.

### Current open acceptance backlog — latest issue search

The repository's open issue search still includes these distinct acceptance areas:
- CI scheduling / Actions runs pending with zero jobs (#269).
- Durable multi-file Companion transactions and crash recovery.
- NEXUS governed agent tool loop, verification and bounded repair.
- Browser end-to-end, accessibility and responsive visual regression coverage.
- Isolated browser automation, MCP integrations and event-driven agents.
- Parallel agents, worktrees, durable jobs and resumable sessions.
- Project-scoped repository indexing and code intelligence.
- Production MongoDB readiness before traffic cutover.
- Production deployment path under the integrated `/odeistudio` mount.
- Project deletion, Companion lease and GridFS recovery acceptance.
- DOMPurify/Monaco dependency remediation.
- Protected-main required reviews and CI/security status checks.
- Dependency-aware NEXUS dispatch gating.

These are not all interchangeable tasks: several require distinct infrastructure or acceptance environments. Keep each issue open until its own implementation and evidence are complete.

### Parallel execution / governance update

- PRs #297 and #304 remain open Draft PRs; no merge or production deployment is implied by passing checks.
- PR #301 (Companion journal validation), #302 (MCP schema validation), and #303 (repository-index bounds) remain separate implementation streams. Their earlier passing exact-head checks do not prove the complete product lifecycle or production operation.
- The NEXUS actual model-tool loop remains a separate P0 integration/acceptance gate. Do not enable write-capable tools until encrypted continuation, exact principal/project/tool/argument binding, atomic one-use approval, worker lease fencing, process-restart recovery, independently verified results and audit persistence all pass.
- Continue independent work in Studio responsiveness, MAC provider/deployment execution, MAD telemetry/rollback, ODID production identity, model training isolation/evaluation, MCP OAuth, repository intelligence, desktop acceptance and durable automation. Do not mark a module complete based on research documents or isolated foundations.
- Production remains **NO-GO** until MongoDB topology/data/backup readiness, ODID configuration, API/worker readiness, authenticated frontend/API E2E, production smoke and independent review are accepted.


## Live production dependency audit refresh — 2026-12-20 (latest GitHub issue evidence)

### P0 MongoDB readiness — Issue #265 remains a hard NO-GO

The latest open issue record contains a production Atlas inspection dated 2026-12-19:
- The identified production cluster is on the FREE tier and reports IDLE.
- Database `odei_studio` reports 41 collections and 139 indexes, but database statistics report zero objects / zero data size; direct counts for the named application collections are also zero.
- The Atlas network access list includes unrestricted `0.0.0.0/0`.
- Five database users have `readWrite` on `odei_studio`.
- The issue explicitly says these observations do not prove application readiness and that the empty database could be a new/unseeded target or a different production data target.

Required action is verification, not speculative mutation: identify the canonical production data target and expected data state; reconcile backups/source without copying or deleting records; verify indexes/migrations, transactions/change streams, least-privilege identities, narrow network access, backup/PITR and restore; then run authenticated staging-safe smoke tests. Do not change access rules, users, tier, records or traffic until an owner-coordinated rollback-safe plan is approved. Issue #265 remains open.

### P0 production frontend/API/ODID configuration — Issue #84 remains open

The latest issue record reports that the standalone Vercel ODEI project has only `VITE_BASE_PATH=/odeistudio/` and no verified production API or ODID frontend configuration (`VITE_ODEI_API_BASE_URL`, issuer, client, redirect URI, resource and scopes). The separate API deployment and production worker fleet are not verified as live; no production secrets/KMS configuration or authenticated E2E acceptance is recorded. A READY standalone frontend deployment is not proof that the integrated Zuri OS `/odeistudio` route is serving a connected authenticated application.

Do not invent issuer/client values, environment variables, secrets, API origins or worker status. Provision and verify them through the real owners/providers, then test the standalone and integrated mount paths separately. Preserve the Zuri OS root product and routing.

### Current open PR and issue governance snapshot

- PR #296: NEXUS durable stop/resume and worker fencing; live approval-to-write integration, full restart acceptance and independent result verification remain open.
- PR #297: canonical global research/status ledger; still Draft and unmerged.
- PR #301: Companion journal root-key and receipt validation hardening; still Draft.
- PR #302: MCP optional argument schema preservation; still Draft.
- PR #303: repository-index query bounds; still Draft.
- PR #304: standalone smoke origin, DOMPurify and desktop node-gyp remediation; exact-head CI/security/desktop packaging passed on `3d7f228993c96f19521d8269b75fb07b544048d3`, but it remains Draft and unmerged.
- PR #305: a second documentation-only global research ledger targeting the same subject as #297; avoid maintaining two competing canonical status documents. Reconcile its useful README/index changes into one reviewed documentation PR before either is merged.
- Issues #265 and #84 remain production blockers; #269 (zero-job Actions scheduling), #87 (multi-file Companion transactions/recovery), and #88 (governed NEXUS tool loop) remain open acceptance tracks.

### Updated release decision

Production remains **NO-GO**. The zero-document production database observation and unrestricted Atlas network rule materially increase the importance of resolving #265 before any traffic cutover. Do not enable NEXUS write-capable tools, production provider connections, destructive Companion/project operations, or production deployment actions until their distinct authorization, recovery, data-integrity and acceptance gates pass. Green branch CI is necessary but is not a substitute for independent review, protected-main merge, environment readiness or authenticated production acceptance.


## Live repository audit — 2026-12-20 (latest refresh)

### Exact-head CI refresh

- Research ledger PR #297, exact head `2670218a6fb722321732e7740257b1e385a5b17b`: API CI, Security Scanning and Desktop Release all completed successfully (workflow runs 50629209453, 50629209450 and 50629209587 respectively).
- Release-remediation PR #304, exact head `3d7f228993c96f19521d8269b75fb07b544048d3`: API CI, Security Scanning and Desktop Release all completed successfully (workflow runs 50627547631, 50627547503 and 50627547513 respectively).
- Both PRs remain open Draft PRs. These results validate their respective heads only; they do not mean either change is in main or deployed.

### Current open PR / issue inventory

The live repository search returned open Draft work for the research ledger (#297), release remediation (#304), companion journal validation (#301), NEXUS worker stop-acknowledgement fencing (#296), MCP optional-argument validation (#302), repository-index query bounds (#303), cross-process companion lease exclusion (#300), node-gyp compatibility (#298), MAC deployment readiness (#264), DOMPurify remediation (#299), responsive Studio (#255), training (#250), AST symbol inspection (#192), MAD rollback telemetry/workspace watcher (#191), and additional NEXUS lifecycle, multimodal, provider-routing, project-deletion and identity/deployment work. These branches require dependency-aware reconciliation and exact-head revalidation; they are not all merged or production-active.

Open issue categories reconfirmed by live search:
- Actions runs pending with zero jobs (#269).
- Durable multi-file Companion transactions and crash recovery.
- NEXUS governed tool loop and independent verification/repair.
- Browser E2E, accessibility and responsive visual regression.
- Isolated browser automation, MCP integrations and event-driven agents.
- Parallel agents, worktrees, durable jobs and resumable sessions.
- Project-scoped repository indexing and code intelligence.
- Production MongoDB readiness and intended deployment path.
- Project deletion / Companion lease / GridFS recovery.
- DOMPurify remediation, protected-main review/check requirements and dependency-aware execution dispatch.

### Release and safety decision

Production remains **NO-GO** until production MongoDB identity/topology/data/backup/restore readiness, ODID issuer/client/scopes, API and worker deployment, authenticated NEXUS lifecycle E2E, independent verification, crash/restart and multi-worker fencing, browser/accessibility acceptance, protected-main review/check policy and production smoke all pass. Keep write-capable NEXUS tools disabled. Do not merge Draft PRs or change production configuration based only on green branch CI.


## 2026-12-20 live follow-up — documentation freshness and Actions scheduling

### Mainline documentation drift

The live README on `main` still carried a 2026-11-29 status snapshot and a fixed 30-module count, while the module catalog, implementation status and roadmap retained older dated snapshots. Those figures are not a safe representation of the current PR-heavy state. Draft PR #306 (`docs/reconcile-status-pointers-20261220`, exact head `f23360953e2cffc706505fdad93fb9063502b505`) now marks those older pages as historical and points readers to this ledger. PR #306 is Draft/unmerged; its changes are not in main.

A second open research/status documentation PR (#305) exists alongside #297. Avoid merging two competing canonical ledgers. Consolidate any unique useful changes into one authoritative ledger before merge.

### Actions zero-job diagnosis

The current `.github/workflows/security.yml` on main is configured for `push`, `pull_request`, weekly `schedule`, and `workflow_dispatch`; it has **no path filters**. Therefore a documentation-only change should still trigger Security Scanning, and path-filter configuration does not explain a pending run with an empty jobs list. The workflow also sets `cancel-in-progress: false`, so its declared concurrency policy is not intentionally cancelling earlier runs. The observed run `50629789305` for ledger commit `9f0b4448155724e7b35d9d67a0cfaffdd44bea12` remained pending with zero jobs at inspection. This points to an Actions dispatch/queue/runner/control-plane problem or an unobserved GitHub-side condition; the available evidence does not identify the root cause. Issue #269 remains open. Do not weaken workflow triggers, concurrency, security checks or required status policies as a workaround.

### Production smoke workflow source correction

Main's `.github/workflows/production-smoke.yml` and `scripts/smoke-production.sh` still default to the Zuri OS root URL and assert a Zuri OS root title. PR #304 changes the smoke contract to target the standalone ODEI host by default, supports an explicit `APP_PATH` (default `/odeistudio`), and tests ODEI routing and fail-closed API behavior. PR #304 exact head `3d7f228993c96f19521d8269b75fb07b544048d3` passed API CI, Security Scanning and Desktop Release, but remains Draft/unmerged. Until it is reviewed and merged, mainline still contains the older smoke default; do not infer production route health from that baseline check.

### Latest implementation/release evidence

- PR #296 exact head `fdc425faecd3da9c27bcae277cb06274b45e326d`: API CI, Security Scanning and API Container Build completed successfully; full model-tool approval-to-execution and recovery acceptance remain open.
- PR #297 exact head `2670218a6fb722321732e7740257b1e385a5b17b`: API CI, Security Scanning and Desktop Release completed successfully. A later documentation update triggered the zero-job recurrence above.
- PR #304 exact head `3d7f228993c96f19521d8269b75fb07b544048d3`: API CI, Security Scanning and Desktop Release completed successfully.
- PR #306 is the documentation freshness correction; exact-head Actions results were not yet available at the time of this addendum.

Production remains **NO-GO**. No deployment, production database mutation, secret rotation, merge, or NEXUS write enablement is claimed.


### PR #306 exact-head validation update

PR #306 contains four intended documentation changes: README.md, MODULE_CATALOG.md, IMPLEMENTATION_STATUS.md and ROADMAP.md. Its exact head is `f23360953e2cffc706505fdad93fb9063502b505`.

- Desktop Release run `50630104066` created Linux, Windows and macOS jobs. Linux and macOS failed at `npm run patch:node-gyp` because this documentation branch is based on current `main`, where the node-gyp compatibility fix is not yet merged. The failure matches the already documented baseline defect; PR #304 carries the remediation. The Windows job was still in progress at inspection.
- Security Scanning run `50630104161` remained pending with an empty job list, another occurrence of the Actions dispatch/queue symptom.
- API CI was not triggered for PR #306 because the PR changes only documentation files and API CI's path filter is limited to code/scripts and its own workflow. This is expected path-filter behavior, not evidence of a code-test failure.
- The current PR #297 documentation refresh head `b4b5ed633d72d91294f68ff249fc4c7af66782f6` created jobs for Security Scanning and Desktop Release; API CI appeared pending with no jobs because this ledger-only change does not match its path filter. Security and desktop jobs were running at inspection.

PR #306 remains Draft. Re-run desktop packaging after PR #304's fix is merged/rebased into the validation base; do not weaken the desktop workflow to conceal a pre-existing mainline defect. Production remains NO-GO.


### Latest exact-head CI poll — 2026-12-20

- PR #296's current head is now `d225eead3a0e06b054964a854aba57eb87019f1a` (stacked on the checkpoint/schema branch, not directly on main). API CI run `50621833415`, Security Scanning `50621833434`, and API Container Build `50621833430` all completed successfully on this head. Full lifecycle security/recovery acceptance and dependency-chain reconciliation remain open.
- PR #297's current head is `e63e610612c4056d58eea7fd01e4d9bc0a815824`. Security Scanning run `50630214615` is pending with zero jobs; API CI run `50630214558` is pending with zero jobs. API CI has a code-only path filter and this is a docs-only change, so that zero-job state is consistent with the workflow's scope. Security Scanning has no path filters, so its empty job list remains anomalous. Desktop Release run `50630214585` created all three platform jobs and was in progress at inspection.
- PR #304's head `3d7f228993c96f19521d8269b75fb07b544048d3` remains green on API CI, Security Scanning and Desktop Release.
- PR #306 remains Draft; its Desktop Release failed on the pre-existing node-gyp mainline incompatibility (PR #304 is the remediation), and its Security Scanning run remains pending with zero jobs.

Issue #269 has been updated with this distinction. The Security Scanning zero-job recurrence remains unresolved; API CI's docs-only path-filter behavior should not be conflated with it.


### Parallel PR exact-head validation matrix — 2026-12-20

This matrix records the workflow conclusions retrieved during the latest repository audit. "Pass" means the named workflow completed successfully on the listed PR head, not that the PR is merged or production-ready.

| PR / stream | Exact head | Latest retrieved checks | Result / remaining gate |
|---|---|---|---|
| #296 NEXUS lifecycle | `d225eead3a0e06b054964a854aba57eb87019f1a` | API CI, Security Scanning, API Container Build | All pass; end-to-end approval/worker/recovery acceptance remains |
| #298 desktop node-gyp | `e9b8d912bb600d1c620cca53f339f9f5d6f857a9` | API CI, Security Scanning, Desktop Release | All pass on this PR head |
| #299 DOMPurify | `50deeaee3199f7941ccd903a4aede06ede7975f5` | API CI, Security Scanning, Desktop Release | All pass on this PR head |
| #300 Companion cross-process leases | `eac93cabc2dba68defd804010ce501ce7eec6a52` | API CI, Security Scanning, API Container Build, Desktop Release | All pass; integration with complete transaction recovery remains |
| #301 Companion journal validation | `32d79334cf8a129e7b2e8d345acb224881b3ce82` | API CI, Security Scanning, API Container Build, Desktop Release | All pass on this PR head |
| #302 MCP optional arguments | `0a79fd4b3d9cd444b246499d23d693ce3b6ee612` | API CI, Security Scanning, API Container Build, Desktop Release | All pass on this PR head |
| #303 repository-index bounds | `9c2a4059d6a59b91dcb2578ad6d95439b48f3b41` | API CI, Security Scanning, API Container Build, Desktop Release | All pass on this PR head |
| #304 combined release remediation | `3d7f228993c96f19521d8269b75fb07b544048d3` | API CI, Security Scanning, Desktop Release | All pass on this PR head |
| #264 MAC readiness | `186e4c1a582548409a096e0030873393589978eb` | API CI, Security Scanning, API Container Build, Desktop Release | All pass; provider operations and real deployment worker still unproven |
| #255 responsive Studio | `048897d34cbb90a48e30e8b6023354972feae3c3` | API CI, Security Scanning, Desktop Release | All pass; full authenticated browser/accessibility acceptance remains |
| #191 MAD/workspace watcher | `751be7c13a16cc9f6a76af4df2d6982e4986c89e` | API CI, Security Scanning, API Container Build, Desktop Release | All pass; branch reconciliation and operational telemetry acceptance remain |
| #192 repository symbols | `727712a1328e316fe40dd87ce10d71b97c25e534` | API CI, Security Scanning, API Container Build, Desktop Release | All pass; bounded Python AST foundation only, multi-language/index lifecycle remains |
| #252 training worker | `2d9d45ed767f2d5d93b62fba4d9423f526ce50cd` | Training Worker CI, Security Scanning | Both pass; production compute and full registry lifecycle remain |
| #250 training platform | `295e5ed5eb51776004907e38c3389a105922f84f` | API CI, Security Scanning, API Container Build pass; Desktop Release Linux/Windows pass, macOS job cancelled | Not a full desktop pass; #252 is the newer training worker branch |
| #259 Companion/settings integration | `297133e8f49058f3303b354abb74819498f9df8a` | API CI, Security Scanning, API Container Build pass; Desktop Release cancelled | Re-run desktop acceptance after dependency reconciliation |
| #267 MongoDB fail-closed gate | `402f43db8662fe74a2a6140412a756319d36ae7c` | API CI and API Container Build pass; Security Scanning web audit fails on DOMPurify <=3.4.18 | #299/#304 contain the dependency remediation; rebase/revalidate before merge |
| #273 multimodal research | `49bb5634e0f5c6504d8bd0c7e210ec42b837dc47` | Desktop Release fails on old node-gyp patch guard; Security Scanning web audit fails on DOMPurify | These are the same baseline defects addressed on #304; rebase/revalidate after dependency fixes are integrated |
| #297 global research ledger | Latest head observed in PR metadata changed during audit; check live PR head before relying on prior SHA | API CI docs-only path filter can legitimately produce no jobs; Security Scanning zero-job pending has recurred; Desktop Release jobs were running | Keep #269 open; poll exact latest head before treating checks as complete |

### Root-cause interpretation and next action

1. The DOMPurify audit failure on #267/#273 is specifically the transitive Monaco dependency pulling DOMPurify `<=3.4.18`; PR #299 and combined PR #304 provide passing remediation branches. Reconcile those dependency changes into affected branches before rerunning their security scans.
2. The old node-gyp patch guard failure on #273 is the pre-remediation install.js layout incompatibility; PR #298 and combined PR #304 have passing cross-platform Desktop Release checks on their respective heads.
3. PR #250's macOS desktop job was cancelled, not passed. Do not describe its desktop matrix as fully green. Prefer the newer #252 worker stream and validate packaging on a branch that includes the #304 compatibility fix.
4. PR #297's documentation-only API CI no-job result is expected from its code-only path filter. A pending Security Scanning run with no jobs remains a distinct scheduling anomaly; preserve the issue and gather additional evidence.
5. The passing #264/#255/#191/#192/#252 and #300–303 branch checks are useful evidence for parallel module work, but the PRs are open Drafts and their end-to-end runtime acceptance remains separate.

No workflow path filters, concurrency controls, security checks, approval policies or branch protections were relaxed to obtain these results.


### Training-worker hardening — latest parallel stream update (2026-12-20)

Updated existing training worker PR #252 on branch `feat/isolated-training-worker-reconciled`:

- Commit `ca83d8e37d8e108df344ad1f4f0a07725ac99f8b`: lease identity, fencing-token and injected clock validation now reject malformed types, blank values, out-of-range identifiers and boolean-as-integer values before SQLite operations.
- Commit `354faee19db3d6da3248afc6f305ef0abfa47faf`: added parameterized tests for malformed job/owner identities, invalid clock values and invalid fencing tokens across assert, renew and release operations.
- Exact-head Training Worker CI run `50633799757` created the `isolated-worker-tests` job and was in progress at the latest poll.
- Exact-head Security Scanning run `50633799800` was pending with zero jobs at the latest poll. Treat this as unresolved workflow scheduling evidence, not a pass or a training code failure.

This hardening does not convert the training worker into a production training platform. It remains single-host SQLite lease coordination; multi-host fencing, OS-enforced isolation/resource limits, signed worker identity, durable remote artifact storage, framework training/resume, central registry integration and deployment approval remain outstanding.


## 8. Exact-head CI refresh — 2026-12-20 (later UTC poll)

This refresh supersedes earlier pending/zero-job observations where the exact PR head and run IDs below match. A green PR workflow is branch evidence only; it is not a merge, production deployment, independent security review or feature acceptance.

| PR | Exact source head | Workflow evidence | Result |
|---|---|---|---|
| #252 training worker | `354faee19db3d6da3248afc6f305ef0abfa47faf` | Training Worker CI `50633799757`; Security Scanning `50633799800` | Both completed successfully. This supersedes the earlier pending Security Scanning observation. Worker remains non-production; multi-host coordination, OS-enforced isolation, signed worker identity, remote artifact storage and full training/registry integration remain open. |
| #296 NEXUS lifecycle | `d225eead3a0e06b054964a854aba57eb87019f1a` | API CI `50621833415`; Security Scanning `50621833434`; API Container Build `50621833430` | All completed successfully on the current PR head. Existing approval-to-live-write acceptance, independent result verification and process-kill/restart acceptance gates remain outstanding. |
| #297 ecosystem ledger | `ab8a8aa0760dff158ddaa4947b1e44565db4cb53` | Security Scanning `50633831882`; API CI `50633831891`; Desktop Release `50633831905` | All completed successfully. Desktop Linux, Windows and macOS packaging jobs succeeded; draft release publication was skipped as expected. |
| #302 MCP schema | `0a79fd4b3d9cd444b246499d23d693ce3b6ee612` | API CI `50621004723`; Security Scanning `50621004724`; API Container Build `50621004788`; Desktop Release `50621004738` | All completed successfully. This validates schema/test changes, not production MCP OAuth or new tool authority. |
| #303 repository index bounds | `9c2a4059d6a59b91dcb2578ad6d95439b48f3b41` | API CI `50620532438`; Security Scanning `50620532329`; API Container Build `50620532332`; Desktop Release `50620532323` | All completed successfully. Bounded service inputs do not establish complete semantic indexing or retrieval evaluation. |
| #304 release blocker integration | `3d7f228993c96f19521d8269b75fb07b544048d3` | API CI `50627547631`; Security Scanning `50627547503`; Desktop Release `50627547513` | All completed successfully. Standalone ODEI smoke correction, DOMPurify 3.5.1 and desktop node-gyp compatibility fix are branch-validated; PR remains Draft/unmerged. |

### Documentation PRs with stale dependency base

PR #305 (`92c134a1f3f99582e9bc9ba643c6c6dd7fa7d929`) and PR #306 (`f23360953e2cffc706505fdad93fb9063502b505`) are documentation-only branches based on main before the #304 release-blocker integration. Their exact-head Desktop Release runs failed at the node-gyp compatibility patch, and Security Scanning failed the web dependency audit. The failed runs are #305 Desktop `50626957105`, Security `50626957042`; #306 Desktop `50630104066`, Security `50630104161`. The failed steps were respectively the node-gyp compatibility patch and web dependency audit. These failures are not evidence that the newer #304 branch failed; #304's exact-head checks above passed. Do not merge the stale docs branches without rebasing/reconciling their base and rerunning exact-head checks.

### Operational boundary

- PRs #252, #296, #297, #302, #303 and #304 remain open Draft PRs at this refresh; passing CI does not authorize merging.
- Keep NEXUS write-capable tools disabled until the actual model-tool loop, approval consumption, independent verification, audit and restart/recovery acceptance all pass.
- Keep production traffic/deployment blocked pending verified production MongoDB identity, migration/backup/restore evidence, ODID/API/worker configuration and authenticated end-to-end acceptance.
- No secrets, production environment variables, database records, deployment targets or protected-branch settings were changed by this status refresh.


## 9. Parallel module exact-head refresh — 2026-12-20

| PR | Workstream | Exact source head | Checks | Outcome |
|---|---|---|---|---|
| #264 | MAC deployment readiness and provider connection inventory | `186e4c1a582548409a096e0030873393589978eb` | API CI `50617048169`; Security `50617048179`; Container `50617048146`; Desktop `50617048177` | All four completed successfully. This validates credentialless readiness and secretless provider-connection intent code, not connected provider adapters or deployment execution. |
| #300 | Companion cross-process lease exclusion acceptance | `eac93cabc2dba68defd804010ce501ce7eec6a52` | API CI `50617296006`; Security `50617296007`; Container `50617296030`; Desktop `50617295986` | All four completed successfully. Cross-process test evidence is not equivalent to full crash/restart/rollback acceptance. |
| #301 | Companion workspace journal root-key validation | `32d79334cf8a129e7b2e8d345acb224881b3ce82` | API CI `50623867415`; Security `50623867509`; Container `50623867426`; Desktop `50623867356` | All four completed successfully. Root-key validation does not close the entire recovery lifecycle. |
| #267 | Production MongoDB source fail-closed gate | `402f43db8662fe74a2a6140412a756319d36ae7c` | API CI `50427962079`; Security `50427962154`; Container `50427962102` | API CI and Container passed. Security failed only the Web dependency audit; Python, desktop, secret scanning and CodeQL jobs passed. Reconcile its stale dependency base with PR #304's DOMPurify fix and rerun exact-head checks; do not waive the audit. |

All four PRs above remain open Draft PRs. Green CI is not merge or production acceptance. PR #264 does not establish that any provider is connected, that credentials are safely vaulted, or that a real deployment can be executed and rolled back. PR #300/#301 are bounded companion safeguards and do not alone establish complete local workspace recovery.

The research-ledger PR #297 received this follow-up documentation commit after its prior green exact-head checks. Fresh checks for the new documentation head are still required; prior PR #297 results do not validate a later commit.


## 10. Follow-up remediation — production MongoDB readiness dependency audit

PR #267 (`fix/production-readiness-data-source-gate`) originally had a Security Scanning failure isolated to the Web dependency audit. The failure was caused by its dependency branch not carrying forward the DOMPurify override already validated on PR #304.

To remediate without weakening the audit, the existing PR #267 branch was updated to carry forward the exact audited web dependency manifest and lockfile from PR #304:

- `apps/web/package.json`: commit `d8ed943864a5dee96db38d4dbd44392cfd46ac8d`
- `apps/web/package-lock.json`: commit `3f4bf72276af72f4d368dc6810f2d5245eedb791`

The PR #267 head is now `3f4bf72276af72f4d368dc6810f2d5245eedb791`. A workflow-run lookup immediately after the update returned no runs; this is pending evidence, not a pass or a failure. Recheck exact-head API CI, Security Scanning, Container and required checks after GitHub schedules them. Do not merge until the Web dependency audit succeeds and the full PR is reviewed.

This remediation changes only the PR branch dependency manifest/lockfile. It does not alter production MongoDB settings, credentials, data, deployments or branch protection. It does not prove production MongoDB readiness.

## 11. Current overall posture

- Research and implementation ledger remains a draft PR and is being updated with exact-head evidence.
- PR #267's dependency audit remediation is committed but awaits fresh CI evidence.
- NEXUS write-capable execution remains disabled pending actual runtime security/recovery acceptance.
- No production deployment, traffic switch, secret change or merge was performed by these updates.


## 12. Follow-up remediation — stale desktop packaging patch on PR #267

The first PR #267 dependency remediation caused fresh workflows to expose a separate stale-base macOS node-gyp patch failure. The dependency audit itself had passed, but the overall PR was not green.

Carried the already-tested desktop compatibility implementation from PR #304 onto PR #267 without changing the workflow or bypassing packaging:

- `apps/desktop/scripts/patch-node-gyp.cjs`: commit `022b1f6ae698b9db7436c9856bdcad5e50c8e6ea`
- `apps/desktop/tests/security.test.cjs`: commit `4fa0c9dedb331a67bb13695a787b47a9072856c6`

Current PR #267 head: `4fa0c9dedb331a67bb13695a787b47a9072856c6`.

Exact-head checks observed after this change:
- Desktop Release jobs: Linux and macOS in progress; Windows queued.
- API Container build-and-smoke queued.
- Fresh exact-head Security Scanning and API CI results were not yet present in the check-run list at the time of this refresh. Previous-head success is not inherited as current-head evidence.

Continue polling all required checks. Do not merge until every required exact-head check succeeds and review is complete.

## 8. Live validation refresh — 2026-12-20 14:16 UTC

This section supersedes earlier pending-state notes for the exact refs below.

- Research ledger PR #297, branch `docs/global-ecosystem-research-status-20261220`, commit `9182022f5e36e1b0198b56308e88b7ef08f6b4b6`: API CI run `50635938651` completed **success**; Security Scanning run `50635938663` completed **success**. This validates the documentation branch only.
- PR #304, branch `fix/standalone-smoke-and-dompurify-20261220`, commit `3d7f228993c96f19521d8269b75fb07b544048d3`: API CI, Security Scanning and Desktop Release completed successfully on the exact head. It combines the standalone ODEI smoke-target correction and DOMPurify 3.5.1 remediation. The PR remains Draft/unmerged; the successful runs do not prove live production smoke or production deployment.
- PR #296 NEXUS lifecycle remains a separate security-critical workstream. Its recorded passing API CI, Security Scanning and API Container Build are necessary but do not establish full crash/restart, replica-set concurrency, independent result-verification and approval-to-write acceptance. Keep write-capable tools disabled.
- No production deployment, production MongoDB readiness, ODID readiness, provider credentials, or authenticated production E2E acceptance is inferred from these CI results.

**Release posture remains NO-GO** until the production prerequisites and security acceptance in Sections 5–6 are independently demonstrated. Open Draft PRs require review and protected-main gates; do not merge solely because checks are green.

## 13. Superseding exact-head validation refresh — 2026-12-20 14:24 UTC

This section supersedes the pending-check note in Section 12.

PR #267 current head is `4fa0c9dedb331a67bb13695a787b47a9072856c6`. Fresh workflows for this exact head all completed successfully:

- API CI: run `50636187104` — success.
- Desktop Release: run `50636187113` — success.
- API Container Build: run `50636187187` — success.
- Security Scanning: run `50636187193` — success.

The branch now contains both the production MongoDB data-source confirmation gate and the desktop node-gyp compatibility reconciliation. This validates the PR branch's automated checks only. It does not establish that the production MongoDB source has been independently reconciled, authorize setting `PRODUCTION_DATA_SOURCE_CONFIRMED=true`, or prove production readiness. Keep the flag false/unset until the documented operator evidence exists.

PR #267 remains Draft/open and requires independent review and normal protected-main checks. No merge, deployment, secret change, database mutation or production traffic switch is implied by these passing checks.

Current parallel PR inventory checked at this refresh: #252 training worker, #264 MAC readiness, #267 production data-source gate, #296 NEXUS lifecycle, #297 research ledger, #300/#301 Companion, #302 MCP schema, #303 repository index, #304 release fixes, and stale documentation branches #305/#306. All were open Draft PRs at the time of inspection. Green checks are branch validation, not acceptance or merge authorization. Reconcile stale documentation branches with the current ledger instead of merging duplicate/outdated status documents.

## 2026-12-20 autonomous follow-up audit — NEXUS consent and parallel exact-head status

### NEXUS resume consent correction

A source-level review of PR #296 found that the resume transport helper had hardcoded `cloud_model_consent: true`. The visible panel already resets consent after the initial send and exposes a separate checkbox for the resume action, but the transport API did not accept or forward that actual value. This made the client contract weaker than the API's explicit-consent requirement.

The following correction was committed to PR #296:
- `apps/web/src/nexus-chat.ts`: require a boolean consent argument, reject false before network access, and forward the supplied value.
- `apps/web/src/NexusChatPanel.tsx`: require the current checkbox to be selected before resume and pass its value.
- `apps/web/src/nexus-chat.test.ts`: add a regression test that false consent rejects without invoking fetch; update positive resume and token-validation calls.

Commit: `c665bd876ea460f0845b5b93c12bc0eca4663622`.

Exact-head workflow observation:
- Security Scanning run `50636994075`: success.
- API Container Build run `50636994198`: success.
- API CI run `50636994085`: in progress at the latest poll; no passing result is claimed yet.

This closes the client-side hardcoded-consent defect only. It does not close approval-to-write integration, atomic approval consumption, independent tool-result verification, process-kill/restart recovery, replica-set concurrency or the authenticated model-tool-loop acceptance. PR #296 remains Draft/unmerged and NEXUS write-capable tools remain disabled.

### Latest exact-head workflow refresh

The following states were retrieved from GitHub for the exact PR head SHAs:

| PR | Exact head | Retrieved workflow result |
|---|---|---|
| #252 training worker | `354faee19db3d6da3248afc6f305ef0abfa47faf` | Training Worker CI and Security Scanning passed |
| #264 MAC readiness | `186e4c1a582548409a096e0030873393589978eb` | API CI, Security Scanning, API Container Build and Desktop Release passed |
| #267 production data-source gate | `4fa0c9dedb331a67bb13695a787b47a9072856c6` | API CI, Security Scanning, API Container Build and Desktop Release passed |
| #296 NEXUS lifecycle | `c665bd876ea460f0845b5b93c12bc0eca4663622` | Security Scanning and API Container Build passed; API CI was in progress |
| #297 research ledger | `0738fc0f26eef846f54ba502f0c3b382fc2184d2` | API CI, Security Scanning and Desktop Release passed |
| #300 Companion leases | `eac93cabc2dba68defd804010ce501ce7eec6a52` | API CI, Security Scanning, API Container Build and Desktop Release passed |
| #301 Companion journal | `32d79334cf8a129e7b2e8d345acb224881b3ce82` | API CI, Security Scanning, API Container Build and Desktop Release passed |
| #302 MCP schema | `0a79fd4b3d9cd444b246499d23d693ce3b6ee612` | API CI, Security Scanning, API Container Build and Desktop Release passed |
| #303 repository index | `9c2a4059d6a59b91dcb2578ad6d95439b48f3b41` | API CI, Security Scanning, API Container Build and Desktop Release passed |
| #304 release remediation | `3d7f228993c96f19521d8269b75fb07b544048d3` | API CI, Security Scanning and Desktop Release passed |

All listed PRs were open and Draft when inspected. These are branch-level workflow results, not merge, integration or production acceptance.

### Deployment quota constraint

PR #302 contains Vercel bot reports that API deployment attempts were blocked by the project's daily deployment quota (`api-deployments-free-per-day`). Do not retry deployments in a way that burns further allowance. Continue repository-level tests and review while the quota window resets. No Vercel Sandbox or production deployment was initiated by this audit.

### Next independent workstreams

Continue in parallel with exact-head evidence and no weakening of security gates:
1. NEXUS: authenticated approval-to-tool-loop, atomic one-use approval, restart/fault injection, independent verification and stale-worker fencing.
2. Companion: journal crash-boundary and multi-file rollback/recovery matrix.
3. MAC/MAD: real provider adapter readiness and telemetry/rollback evidence.
4. Training: isolated worker identity, OS-enforced resource limits, signed jobs and remote artifact lifecycle.
5. ODID: production issuer/client/resource/scope provisioning and authenticated tenant-bound tests.
6. Repository intelligence: retrieval quality, incremental indexing and multi-language coverage.
7. Studio/Desktop: authenticated responsive journeys, accessibility and cross-platform packaging.

No production data-source attestation, deployment, secret change, protected-branch bypass or NEXUS write enablement is authorized by this follow-up.


### Follow-up audit: MCP dispatch and training artifact boundaries

Two additional concrete boundary defects were identified and fixed on existing module branches.

**PR #302 — MCP dispatch validation**
- Runtime dispatch now validates the actual argument object against the exact narrowed tool schema after rechecking the schema digest.
- Unknown keys, missing required keys, incorrect primitive types, non-finite numbers, range/length violations and enum violations are rejected.
- Valid omitted optional arguments remain supported.
- Commit: `3d9685060446ef1aa8ab0be2cf57c4f5521a0e0f`.
- At the last check, API CI, Security Scanning, API Container Build and Desktop Release were pending/queued for the new head. No passing result is claimed.

**PR #252 — training artifact staging**
- Artifact staging now requires a normalized relative path and rejects symlinked path components, not just a symlink at the final filename.
- Added tests for invalid relative paths and a symlinked parent directory that resolves back inside the allowed root.
- Implementation commit: `2492ab359508db9de145e3e683840635a71d41fb`.
- Test commit / current head at audit: `5f53ea05fd31f28410a1f1bab16bce1cf1ad6dd0`.
- Two isolated-worker-tests checks were queued for that exact head. No passing result is claimed.

Both PRs remain Draft and unmerged. These changes strengthen local validation but do not establish production readiness. Training still lacks an OS-enforced isolated execution runtime, and MCP write-capable tools remain gated by NEXUS approval and recovery acceptance.

The Vercel API deployment status at this audit reported the daily deployment-rate limit. Repository-level work and CI continue without repeated deployment attempts.


**Training CI follow-up**
- The first exact-head training-worker run failed one newly added path test: the dot-only path `.` was not rejected because `pathlib.Path` normalizes away that component. The other 50 tests passed; the overall job correctly remained failed.
- Corrected the raw path-component validation to reject empty, dot, dot-dot and backslash components.
- Fix commit: `d32d2a78b9b1c8b085b056582556bd92f9c227c5`.
- New exact-head isolated-worker-tests run `50637915850` was queued at the last poll. No green result is claimed.


**Exact-head validation refresh after the follow-up fix**
- PR #252 training worker: one isolated-worker-tests run for `d32d2a78b9b1c8b085b056582556bd92f9c227c5` completed successfully (`50637915850`); a duplicate run `50637922486` was still in progress at the latest poll. The earlier failed run remains in the audit trail.
- PR #302 MCP dispatch: API CI, MongoDB integration, web, desktop-security, production-smoke-script, CodeQL, dependency audits and secret scanning completed successfully for `3d9685060446ef1aa8ab0be2cf57c4f5521a0e0f`; Windows desktop packaging remained in progress while macOS packaging passed.
- These are workflow checks, not merge or production acceptance.


### Companion native-identity lease alias audit (PR #301)

A follow-up review found that hashing both the selected path string and native directory identity could assign different lease/journal keys to the same directory opened through a symlink, junction or bind-mount alias. This could weaken cross-process exclusion and split recovery records for one native workspace.

- Changed `workspace_root_key` to derive the digest from the OS namespace and the native identity obtained from the retained directory handle (POSIX device/inode; Windows volume/file ID), so path aliases share one lease identity.
- Added a POSIX symlink-alias regression test.
- Commits: `cf17309d3cad8edd331035618a70a3bc2b5a89d6`, `21fda08e5cf6576dac2ca058f75ac706239d1225`, `535f2455df1df1a951bb9f6a2c7cfa13f2f7183c`.
- Exact-head CI had not appeared at the time of this audit. PR #301 remains Draft; Windows junction and filesystem race coverage remain required.

- Exact-head workflows subsequently appeared for commit `535f2455df1df1a951bb9f6a2c7cfa13f2f7183c`: API CI `50638142548`, Security Scanning `50638142555`, API Container Build `50638142566`, Desktop Release `50638142544`; all were queued/pending at the latest poll.


## 2026-12-20 14:45 UTC — autonomous ecosystem refresh

This refresh supersedes only the exact-head and open-PR observations it names. It does not promote Draft work to mainline implementation or production acceptance.

### Additional global harness research

Recent 2026 research reinforces the ODEI harness-first architecture:

- A 2026 survey of coding-agent ecosystems distinguishes editor-integrated agents, task agents, CLI agents and platform/API providers. It recommends evaluating routing errors, permission scope, intervention frequency, recovery, latency and cost rather than using product counts or vendor claims as capability evidence: https://link.springer.com/article/10.1007/s41019-026-00371-9
- A July 2026 source-code study of eleven coding harnesses describes the agent runtime as the combination of model, tools, context, safety controls, orchestration and extension surfaces. It reports recurring patterns in deterministic retrieval, skills and MCP adoption: https://arxiv.org/abs/2609.00006
- The 2026 security survey of code agents emphasizes that untrusted input can flow into shell, file and MCP actions, and that defenses must cover memory, tools and supply-chain paths: https://www.sciencedirect.com/science/article/abs/pii/S0950584926002776
- The practical consequence for ODEI is to prioritize a deterministic, testable harness with narrow tool contracts, explicit capability grants, isolated workers, traceable evidence and recovery. Do not add a general orchestration framework solely to imitate competitors.

### Exact-head CI refresh

| PR | Exact head | Latest observed status | Interpretation |
|---|---|---|---|
| #301 Companion journal/root identity | `535f2455df1df1a951bb9f6a2c7cfa13f2f7183c` | API CI run `50638142548` still had Ubuntu/Windows test jobs and web job in progress at inspection; MongoDB integration, desktop-security, smoke, CodeQL, secret/dependency audits and Windows packaging were successful. | Partial exact-head evidence only; do not call the PR green until every required job completes. |
| #302 MCP schema/dispatch | `3d9685060446ef1aa8ab0be2cf57c4f5521a0e0f` | The retrieved exact-head check list showed API test matrix, web, MongoDB integration, desktop-security, smoke, CodeQL, secret scanning and dependency audits completed successfully; macOS packaging completed successfully. | Strong branch validation for MCP schema hardening; confirm all required desktop platforms and aggregate checks before merge. Does not prove production MCP OAuth or grant write authority. |
| #252 isolated training worker | `d32d2a78b9b1c8b085b056582556bd92f9c227c5` | One isolated-worker-tests run `50637915850` succeeded; duplicate run `50637922486` was previously observed in progress. | Recheck duplicate run; neither result proves an OS-enforced production isolation boundary. |
| #297 ecosystem ledger | `6bc48f63083645349b388ac27035b144c23e0462` | Documentation branch updated after earlier exact-head checks. | Prior green checks do not validate this newer commit; fresh exact-head checks are required. |

### Current open-PR inventory — dependency and duplicate-branch warning

The live open-PR listing contained substantially more work than the small set of recently refreshed PRs. Notable additional branches include:

- NEXUS lifecycle/checkpoint/usage/image work: #279–#296, with multiple stacked bases; reconcile dependency order and do not merge a child branch before its required parent.
- Multimodal attachment work: #273–#277; image scanning, safe decode, message binding and model routing remain separate acceptance gates.
- Studio and companion: #188, #191, #192, #255, #258, #259 and #300–#301; responsive UX, AST inspection, MAD telemetry and transactional recovery remain partial.
- Training/model intelligence: #250 and #252; the training worker is not production-isolated merely because its package/tests exist.
- Release/security and docs: #298–#306; #304 consolidates the node-gyp, DOMPurify and standalone smoke fixes; #305/#306 are stale documentation branches requiring reconciliation with the canonical ledger rather than duplicate merges.
- Older architecture/research and lifecycle branches (#189, #193–#206, #209, #213, #244, #248 and others) include stacked dependencies and historical evidence. Revalidate their base, exact head and relevance before acting.

The open-PR list is a point-in-time inventory, not a statement that every branch is mergeable or needed. Preserve useful history, close only after dependency/duplicate analysis, and never merge stale branches simply to reduce counts.

### Safety and release gates remain unchanged

- NEXUS write-capable tools remain disabled until the actual authenticated model-tool loop passes principal/project/tool/argument binding, explicit approval, atomic one-use consumption, encrypted continuation, lease fencing, process-kill/restart recovery, independent result verification and audit acceptance.
- Training execution remains disabled until OS-enforced isolation, resource limits, signed job envelopes, artifact-path confinement and checkpoint/recovery acceptance pass.
- Production remains NO-GO pending independently verified MongoDB source/data/topology/backup/restore, ODID/API/worker configuration, authenticated end-to-end acceptance and deployment availability.
- No secret, database, production environment, protected-branch rule or production traffic change is made by this documentation refresh.


## 2026-12-20 14:50 UTC — Companion journal persisted-record bounds

A further source audit of the Companion journal identified that semantic validation occurred after decoding persisted JSON, but the read path did not enforce the existing write-side storage budgets before decoding. This could make a malformed or unexpectedly large local journal record consume excessive memory during workspace recovery or receipt inspection.

Changes committed to PR #301:
- `apps/api/odei_api/services/workspace_transaction_journal.py`: reject pending payload JSON larger than 16 MiB before JSON decoding; reject receipt JSON larger than 64 KiB before decoding. These ceilings are checked in addition to the existing file-count, aggregate-content, hash, path and receipt-object validation.
- `apps/api/tests/test_workspace_transaction_journal.py`: add tampered-row regression tests for oversized pending payload and receipt records.
- Source commit: `10a0f9f0f4038345f65d9b0d1e1fea7fa2d42a32`.
- Test commit/current PR #301 head: `35ae32c0827e5916598eda45b20fa90693052bc8`.
- Fresh workflows on this exact head were queued at inspection (security/dependency, CodeQL, build/smoke and desktop platform jobs); no passing result is claimed.

This is a bounded local-state hardening improvement, not a substitute for full companion recovery acceptance. PR #301 remains Draft/unmerged. Recheck API CI, security, container and all desktop platform checks on the exact current head before review.

### Follow-up status correction

The previous #301 table in this ledger described an earlier head. Its earlier API CI subsequently completed most jobs successfully, but the Windows Python 3.10 test was still in progress when inspected. The new oversized-record hardening then advanced the PR to `35ae32c0827e5916598eda45b20fa90693052bc8`, invalidating inherited CI evidence. Only fresh exact-head results count for the current branch.


### Correction — serialized journal bound must preserve valid escaped content

The first 16 MiB pending-payload ceiling was too low for every valid payload permitted by the existing 5 MiB source-content budget: JSON can expand certain legal control characters to six encoded bytes each. A valid in-budget transaction could otherwise be persisted and then incorrectly rejected during recovery.

Corrected in PR #301:
- Raise the maximum serialized pending-payload size to 32 MiB, covering the worst-case JSON escaping expansion plus bounded record metadata.
- Add a regression case with valid control-character content whose serialized JSON exceeds 16 MiB but remains within the original aggregate content budget.
- Source commit: `4aa0aad36f515b1e869e9932c4b04a1d6a0ea707`.
- Test commit/current PR #301 head: `7996fea8e48a61cb7ca1c6f7b60414a7c70118f0`.
- At inspection, the three desktop package checks had been queued; the API/security workflows had not yet appeared on this newest head. No CI pass is claimed.

The 64 KiB receipt ceiling remains aligned with the receipt write-side limit. This correction avoids rejecting valid journal records while retaining a finite decode budget. Exact-head tests must verify both oversized-record rejection and valid escaped-content recovery.


## 2026-12-20 15:10 UTC — latest exact-head validation poll

### PR #301 Companion journal hardening

Current head: `7996fea8e48a61cb7ca1c6f7b60414a7c70118f0`.

Observed exact-head check state:
- Linux package completed successfully.
- Windows Python 3.12, web, build-and-smoke, macOS package and Windows package were in progress.
- Windows Python 3.10, Ubuntu Python 3.10/3.12, MongoDB integration, desktop-security, production-smoke-script, CodeQL, secret scanning and dependency audits were queued.
- Therefore this head is not yet green; no aggregate pass or merge readiness is claimed.

The 32 MiB serialized-payload limit accounts for the worst-case sixfold JSON escaping expansion of the existing 5 MiB aggregate UTF-8 source-content budget plus record metadata. The receipt limit remains 64 KiB and is enforced before JSON decoding.

### PR #303 repository-index hardening

Current head: `9c2a4059d6a59b91dcb2578ad6d95439b48f3b41`.

The inspected exact-head checks completed successfully for both Python versions on Ubuntu and Windows, MongoDB integration, web, desktop-security, production-smoke-script, build-and-smoke, CodeQL, secret scanning and all three dependency audits. The Windows package job also completed successfully. The GitHub release-asset publication job was skipped (not a failure). This validates the bounded semantic-vector, symbol/reference search and dependency-graph input checks at that head; it does not prove full production indexing or retrieval quality.

### PR #302 MCP dispatch hardening

Current head: `3d9685060446ef1aa8ab0be2cf57c4f5521a0e0f`.

The inspected exact-head Python matrix, MongoDB integration, web, desktop-security, production-smoke-script, build-and-smoke, CodeQL, secret scanning and dependency audits completed successfully; macOS packaging completed successfully. Do not infer that MCP OAuth lifecycle, credential refresh or production server onboarding are complete.

### Release interpretation

Passing checks on #302 and #303 are branch-level validation only. Both PRs remain Draft/unmerged in this audit. The current #301 changes are still in progress/queued and must be re-polled. None of these results is a production deployment, an authenticated production smoke test, or authorization to enable NEXUS write tools.


## 2026-12-20 15:25 UTC — Companion Windows lint failure diagnosed and corrected

Latest PR #301 head before correction: `7996fea8e48a61cb7ca1c6f7b60414a7c70118f0`.

The Windows Python 3.12 job failed in the Ruff lint step, before tests ran. The log identified two I001 import-order violations in the newly added journal regression tests. This was a lint failure, not evidence of a Windows runtime defect.

Correction committed:
- Move `sqlite3` and the journal module alias into the file's module-level import block in sorted order.
- Remove the redundant function-local `hashlib` import (the module was already imported).
- Commit: `948098c730d22903970b67c08e2aa26eaa60a1de`.
- PR #301 current head: `948098c730d22903970b67c08e2aa26eaa60a1de`.
- PR comment posted with the root cause and fix.

At the first poll after this commit, macOS/Linux/Windows packaging and build-and-smoke were queued. Fresh API test, MongoDB, web, desktop-security, smoke and security/dependency checks had not yet appeared. Therefore no validation pass is claimed for the corrected head.


## 2026-12-20 15:48 UTC — Companion journal lint correction (supersedes prior #301 poll)

The exact-head poll for PR #301 at `7996fea8e48a61cb7ca1c6f7b60414a7c70118f0` completed and exposed one API CI failure across four Python matrix jobs. All four failures had the same cause: Ruff I001 import-order violations in two new tests in `apps/api/tests/test_workspace_transaction_journal.py`. The logs show the failure occurred at `python -m ruff check odei_api tests`, before pytest execution. Container build, Desktop Release packaging (Windows/Linux/macOS) and Security Scanning passed on that prior head.

Corrective change committed to PR #301:
- Removed redundant local imports from both affected tests; the module-level imports already provide `sqlite3` and the journal module alias.
- Commit: `a2b8dd04f3ff584a78c9172593f744c0f8f076a5`.
- Current PR head at this update: `a2b8dd04f3ff584a78c9172593f744c0f8f076a5`.
- GitHub check-runs for the new exact head had started and were queued at first inspection; no passing result is claimed yet.

The prior #301 status block is historical and must not be read as current green CI. Re-poll all exact-head checks after this correction. Keep PR #301 Draft/unmerged until the new head's complete matrix passes and independent review is completed.


## 2026-12-20 16:05 UTC — NEXUS cooperative-stop checkpoint race correction

A source-level audit of the actual NEXUS inspection route, runtime and lifecycle store found a race in PR #296. A user stop request changed the continuation status to `stopping` and incremented its optimistic-concurrency `version`. If the model provider or tool round was already in flight, the live worker still held the previous version and its next safe checkpoint write would fail the version predicate. This contradicted the intended behavior (finish the in-flight round, persist a reconstructable checkpoint, then acknowledge the stop) and could turn a normal cooperative stop into an interrupted run.

Correction committed to PR #296:
- `apps/api/odei_api/services/nexus_agent_lifecycle.py`: the stop-request CAS still binds organization, project, conversation, actor, run, current version, active worker lease and expiry, and changes status to `stopping`; it no longer increments the checkpoint version.
- The live worker can therefore save the next safe checkpoint with its current version while the record is `stopping`. That checkpoint advances the version. The worker polls the durable stop request and acknowledges against the latest version and exact worker lease.
- `apps/api/tests/test_nexus_agent_lifecycle.py`: expanded the owner-stop/worker-poll regression test to persist a checkpoint after the stop request, verify status remains `stopping`, verify the checkpoint advances the version, and verify the worker polls and acknowledges the updated version.
- Source commit: `60c9b4693d8d1a87092d786b9d4b9fb0f91ba4e4`.
- Test commit/current PR #296 head: `1896af8f7d8ba54533d278f61f6e6e8cf7761b58`.
- Fresh check-runs for this exact head had not appeared at the first poll; no CI pass is claimed.

This is a concrete concurrency correctness improvement, not completion of the full NEXUS approval-to-write lifecycle. Keep write-capable tools disabled. PR #296 remains Draft/unmerged pending exact-head CI, MongoDB replica-set concurrency/restart acceptance, authenticated model-tool-loop testing and independent review.


## 2026-12-20 16:12 UTC — Exact-head CI refresh

### PR #301 — Companion journal
Current head remains `a2b8dd04f3ff584a78c9172593f744c0f8f076a5`.
- Completed successfully: Ubuntu Python 3.10, Windows Python 3.12, MongoDB integration, web, desktop-security, production-smoke-script, Linux/macOS packaging, build-and-smoke, secret scanning, Python dependency audit, Web dependency audit and Desktop dependency audit.
- Still in progress/queued at poll: Ubuntu Python 3.12, Windows Python 3.10, Windows packaging, CodeQL (both observed runs).
- Therefore #301 is not yet fully green; do not merge or describe the full matrix as passed.

### PR #296 — NEXUS lifecycle
Current head: `1896af8f7d8ba54533d278f61f6e6e8cf7761b58`.
- New exact-head API matrix, MongoDB integration, web, desktop-security and production-smoke jobs were queued.
- Security/dependency audits and build-and-smoke had started.
- No pass is claimed for the new cooperative-stop race fix until this exact head completes.

The earlier PR #296 baseline `c665bd876ea460f0845b5b93c12bc0eca4663622` had API CI, security scanning and container build pass. Those results do not transfer to the new head.


## 2026-12-20 16:28 UTC — Exact-head CI closure and NEXUS regression correction

### PR #301 — Companion journal
Exact head `a2b8dd04f3ff584a78c9172593f744c0f8f076a5` now has 29 successful check-runs and one intentionally skipped release-publication check; all 30 are completed, with zero failures. Python 3.10/3.12 on Ubuntu and Windows, MongoDB integration, web, desktop-security, production-smoke-script, Linux/Windows/macOS packaging, build-and-smoke, CodeQL, secret scanning and all dependency audits passed. The skipped release publication is not a test failure; it was not requested for this draft PR. PR remains Draft pending review and merge policy.

### PR #296 — NEXUS cooperative stop
The first exact-head run for `1896af8f7d8ba54533d278f61f6e6e8cf7761b58` exposed one stale assertion in `test_claim_allows_only_completed_tool_round_checkpoint`. Three Python matrix jobs failed at the same assertion: the test expected suspension acknowledgement to advance the version by two, but after the fix the stop request intentionally leaves the checkpoint version unchanged and the acknowledgement advances it once. The actual observed value was `version + 1`.

Correction committed:
- `apps/api/tests/test_nexus_agent_lifecycle.py` now asserts `version + 1` and explains the version semantics.
- Commit/current PR head: `09c121241db3e25346882294032bdff601989900`.
- The latest exact-head poll showed five security/dependency checks queued; no test result is claimed yet for this head.

This was a test expectation mismatch, not a reason to revert the concurrency fix. Keep the PR Draft until the new exact-head matrix passes. Continue to keep NEXUS write-capable tools disabled pending authenticated model-tool-loop, approval consumption, lease fencing, recovery and independent verification acceptance.

### MAC and production readiness PRs
- PR #264 MAC readiness exact head `186e4c1a582548409a096e0030873393589978eb`: 29 successful check-runs, one skipped release-publication check, zero failures.
- PR #267 production data-source gate exact head `4fa0c9dedb331a67bb13695a787b47a9072856c6`: 29 successful check-runs, one skipped release-publication check, zero failures.
- These results validate their CI at those exact commits only. They do not prove connected provider accounts, production MongoDB identity, backups/restores, or production deployment acceptance.

### Open pull request inventory note
The latest repository search returned many open Draft PRs across NEXUS lifecycle, multimodal, MCP, MAC/MAD, desktop, indexing, responsive Studio UX, training, security, docs and dependency updates. The inventory is intentionally not collapsed into a claim of completion. Stacked/duplicate branches must be reconciled by dependency and changed-file overlap before merging; stale documentation branches should be consolidated into this canonical ledger.


## 2026-12-20 16:42 UTC — MAD watcher shutdown correction and current validation

### PR #191 — MAD rollback telemetry / secure workspace watcher
Source audit found a daemon lifecycle defect in `WorkspaceObserverDaemon.stop_watching`: after `join(timeout=5)`, the code marked `_started=False` even when the native observer thread was still alive. A subsequent start could attempt to call `Observer.start()` a second time on the same observer instance.

Correction committed:
- `apps/api/odei_api/services/workspace_file_watcher.py`: keep `_started=True` when the observer remains alive after the shutdown grace period; log and return. A later shutdown retry can clear the state once the thread exits.
- `apps/api/tests/test_workspace_file_watcher.py`: regression test simulates a stuck observer, verifies start is not attempted again while alive, and verifies a later successful stop retry clears state.
- Commits: `bc13e189e2c2b54e195e3f1377147cd078503f73` (source), `5eb3edf3d2deb7dc64aafc08bd98998ade973d62` (test/current PR #191 head).
- At the time of this poll, no workflow runs/check-runs had appeared for the new commit. CI is therefore unverified; do not claim this correction passed tests.

### PR #296 — NEXUS cooperative stop
Current head: `09c121241db3e25346882294032bdff601989900`.
- Exact-head check-runs: 11/19 completed successfully, zero failures observed; eight jobs remained in progress.
- The stale version assertion was corrected from `version + 2` to `version + 1`, matching the new semantics: stop request preserves checkpoint version; suspension acknowledgement advances it once.
- Keep Draft and write-capable tools disabled until the full matrix and end-to-end security/recovery acceptance pass.

### PR #301 — Companion journal
Current head: `a2b8dd04f3ff584a78c9172593f744c0f8f076a5`.
- 30/30 check-runs completed: 29 success, one skipped release-publication job, zero failures.
- All Python OS/version matrices, MongoDB integration, web, desktop security, smoke, Linux/Windows/macOS packaging, CodeQL, secret scanning and dependency audits passed.
- PR remains Draft pending independent review and merge policy.

### PR #264 and #267 — MAC readiness / production data-source gate
- PR #264 exact head `186e4c1a582548409a096e0030873393589978eb`: 29 success, one skipped release-publication job, zero failures.
- PR #267 exact head `4fa0c9dedb331a67bb13695a787b47a9072856c6`: 29 success, one skipped release-publication job, zero failures.
- CI success does not verify provider account connection or production MongoDB identity, intended data state, topology, migration or backup/restore.

The ecosystem inventory remains the 18-domain research programme in this document. Current open PRs also cover multimodal attachments, provider usage metering, model routing, cancellation propagation, settings/Companion integration, responsive Studio, AST indexing, desktop packaging, MAC/MAD and dependency updates. These remain separately reviewable and may be stacked; reconcile dependencies and overlapping files before integration.


### Follow-up CI poll — PR #191
After the initial no-runs observation, GitHub Actions created four workflows for current head `5eb3edf3d2deb7dc64aafc08bd98998ade973d62`: API Container Build and API CI pending, Security Scanning pending, Desktop Release queued. No outcomes are available yet. The MAD watcher correction remains unverified until these complete.


## 2026-12-20 17:05 UTC — Training artifact symlink-path audit and fresh CI status

### Training worker — PR #252
Source audit found that checkpoint and model-package validation rejected a symlinked final artifact but did not reject a symlinked parent directory when its resolved target remained inside the allowed root. This was inconsistent with the stricter component-by-component policy in `stage_artifact`.

Corrections on branch `feat/isolated-training-worker-reconciled`:
- `CheckpointStore._safe_artifact` now rejects symlinks in every path component before resolving and hashing the artifact.
- Model-package registry validation applies the same component-by-component rejection.
- Regression tests create an in-root directory symlink and verify that checkpoint commit and package creation reject the alias.
- Commits: `ac1b4860794563ae1ea4db87227b1134a82cec20`, `af8eb5f9e9b0284a4248125a8e1ec1c9590f0bbe`, `42900a036f0d89ab39f6724f833a84721122fb80`, `db924957133fd39f0a69ed118e662290338ffd87`.
- Current PR #252 head: `db924957133fd39f0a69ed118e662290338ffd87`; two isolated-worker CI jobs were queued at the last poll. No passing result claimed yet.
- This remains a local artifact-path integrity layer, not proof of a fully isolated training runtime. Training execution stays disabled until process/container isolation, resource enforcement, artifact policy and end-to-end recovery are accepted.

### Fresh exact-head CI status
- PR #296 NEXUS head `09c121241db3e25346882294032bdff601989900`: 20/28 checks passed, zero failures observed; four OS/version matrix jobs were running and four integration/security/smoke checks were queued at the latest poll.
- PR #191 MAD watcher head `5eb3edf3d2deb7dc64aafc08bd98998ade973d62`: API container build passed; API CI and security scanning pending; desktop release in progress.
- PR #301 Companion head `a2b8dd04f3ff584a78c9172593f744c0f8f076a5`: previously completed 29 successful checks and one skipped release-publication check, with zero failures.
- The exact-head states above are time-of-poll observations and must be refreshed before merge decisions.

### Parallel work streams
Continued independent source audits rather than serializing all effort behind NEXUS. Current parallel streams include Companion journaling, MAC deployment readiness, MAD telemetry/watcher, ODID identity readiness, model-training worker, MCP dispatch, repository indexing, desktop packaging, responsive Studio, multimodal attachments and provider usage/cancellation.


## 2026-12-20 17:05 UTC — Latest exact-head validation and additional MAD race hardening

### PR #191 — MAD watcher
A second source audit found a shutdown race in `WorkspaceEventHub.publish_from_thread`: checking `loop.is_closed()` does not prevent the event loop from closing immediately before `call_soon_threadsafe`, which raises `RuntimeError` in the watchdog observer thread.

Correction:
- Catch the scheduling `RuntimeError` and safely discard the late filesystem notification during shutdown.
- Added a regression test using a loop double that reports open and then raises on scheduling.
- Commits: `5268e7fdd637067b9297ca2387ff0cff2c820d91` (source), `5d604fd1e324435b12846cb8f93a5c9de376ef48` (test/current PR head).
- GitHub had created the Desktop Release workflow in queued state for this newest head; the full workflow matrix was not yet available. No CI pass is claimed for this latest change.

Earlier head `5eb3edf3d2deb7dc64aafc08bd98998ade973d62` completed 30 check-runs: 29 success, one skipped release-publication check, zero failures. Those results do not transfer to the new head.

### PR #296 — NEXUS lifecycle
Current head `09c121241db3e25346882294032bdff601989900`: all 28 reported check-runs completed successfully, 28 passed, zero failures. This validates the cooperative-stop correction and corrected regression assertion at that exact head. It does not prove the entire NEXUS production lifecycle is accepted; authenticated tool-loop, approval one-use, restart recovery and independent tool-result verification remain mandatory.

### PR #252 — Training worker
Current head `db924957133fd39f0a69ed118e662290338ffd87`: 13/13 check-runs completed successfully, zero failures. This is code/test validation only. Training execution remains disabled pending independent isolation, resource, artifact and promotion acceptance.

### PR #297 — Research ledger
Current head `b944e9312279e7a7bc3a05760b5f77200dc38c6f`: 23 check-runs completed, 22 successful, one skipped, zero failures. This ledger update is committed on the PR branch and does not represent a merge to main.

### Additional MAC audit
Reviewed provider connection inventory, credentialless readiness planning and API authorization. Existing safeguards include strict provider/label validation, secretless connection intents, allowlist projection, transaction-backed intent+audit writes, explicit unknown evidence and disabled provider operations. No additional source mutation was made in that pass; real provider OAuth/vault adapters and account-scope validation remain unimplemented production work.

### Current operating gates
- NEXUS write-capable tools remain disabled until complete security and recovery acceptance.
- Training execution remains disabled until isolated-worker and artifact controls are accepted.
- Production remains NO-GO until MongoDB identity/data state, topology, migrations, backup/restore, identity and authenticated workflows are independently verified.
- Draft PR CI results apply only to the exact commit tested; they do not transfer to later commits or prove production readiness.


## Exact-head CI refresh — 2026-12-20 15:xx UTC

- PR #191 MAD rollback telemetry/workspace watcher head `5d604fd1e324435b12846cb8f93a5c9de376ef48`: API CI, API Container Build, Desktop Release, and Security Scanning all completed successfully. This supersedes the earlier queued/pending snapshot for this exact head. It does not validate a collaboration WebSocket protocol/load test, target-device acceptance, independent review, or production deployment.
- Canonical research ledger PR #297 head `307eee184cae66ea7de21aff6c3536de9f62c341`: API CI, Security Scanning, and Desktop Release completed successfully. These results apply to this documentation commit only and do not establish runtime acceptance.
- Both PRs remain Draft/unmerged. No merge, production readiness, collaboration acceptance, or deployment is claimed.


## Follow-up source audit — Python AST workspace indexing

- PR #192 source audit found that the parser's `ast.parse()` recursion exception was handled, but recursive `NodeVisitor.visit()` traversal could still raise `RecursionError` after successful parsing on deeply nested AST containers/expressions.
- Added structured `visitor_recursion_limit` handling in commit `3df22e40446a8512b480220f802f970e928aac73` and a regression test in current PR head `42504567d5ac95e82c039bb82d5e6ae501318763`.
- Exact-head workflow poll returned no runs at the time of recording; CI validation is pending. This remains read-only Python AST metadata extraction, not full multi-language semantic indexing.
- PR #191 head `5d604fd1e324435b12846cb8f93a5c9de376ef48`: API CI, API Container Build, Desktop Release and Security Scanning all passed. This does not prove collaboration protocol/load acceptance or production readiness.
- Ledger update is documentation evidence only; all PRs remain Draft/unmerged pending independent review and integration gates.
