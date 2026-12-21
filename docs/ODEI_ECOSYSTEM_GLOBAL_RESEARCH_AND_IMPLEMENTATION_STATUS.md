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

- **PR #304** (`fix/standalone-smoke-and-dompurify-20261220`) integrates the standalone ODEI smoke correction from PR #272, the DOMPurify 3.5.1 package/lockfile remediation from PR #299, and the node-gyp 13.2 tar v8 iterator compatibility patch plus regression tests from PR #298. Its initial exact-head Desktop Release run failed on all platforms at the node-gyp patch step; after integrating the compatibility fix, new exact-head API CI, Security Scanning and Desktop Release runs were queued. It remains Draft/unmerged and must pass all checks and independent review.
- PRs #296 and #298–303 were inspected as open Draft work. Their latest observed exact-head API/security/container/desktop runs were successful where applicable; this is branch-level CI evidence only, not merge or production acceptance.
- The latest observed PR #297 documentation head `f6e7ce24a551b84de784b99be84c2f3dd3c737b1` passed API CI, Security Scanning and Desktop Release. The branch remains Draft/unmerged; review the five-file scope carefully because it also includes the separate node-gyp and DOMPurify remediations now tracked by focused PRs.

### Updated external platform research

- Vercel's current platform documentation now describes Services for multi-service frontend/backend deployment, Queues for durable message delivery, Workflows for replayable durable steps, and Daemons for long-running consumers. These are potential adapter/hosting options, not an instruction to migrate ODEI's durable MongoDB task authority or use paid Sandbox compute.
- OpenAI's current Responses API guidance recommends Responses for new agentic integrations, while Realtime supports low-latency speech-to-speech sessions and tool calls. These should be provider adapters behind NEXUS policy/approval, not alternate authority paths.
- MCP authorization guidance describes OAuth-based authorization for HTTP transports. ODEI must still bind every grant to its own tenant/project/actor policy and audit trail; MCP protocol authorization is not a substitute for ODEI authorization.

### Release posture

Production remains **NO-GO**. Keep write-capable NEXUS tools disabled until the actual model-tool loop passes exact principal/project/tool/argument binding, atomic one-use approval consumption, encrypted continuation, worker fencing, process-restart recovery, independently verified results and audit tests. The mainline smoke failure, ODID production configuration, MongoDB identity/data/topology/backup acceptance, worker fleet, production secrets, authenticated E2E, desktop target-device acceptance and independent review remain separate gates.


## 2026-12-20 continued repository audit — exact-head refresh

### New source-level hardening

- PR #192, Python AST workspace symbols, current head `42504567d5ac95e82c039bb82d5e6ae501318763`: AST visitor recursion exhaustion is now contained as structured `visitor_recursion_limit` metadata, with a regression test. At the latest poll, API CI and Security Scanning were pending, API Container Build queued, Desktop Release in progress. Do not claim this new head green until all exact-head runs complete.
- PR #300, Companion journal and cross-process lease hardening, head `eac93cabc2dba68defd804010ce501ce7eec6a52`: root identities are constrained to lowercase hexadecimal SHA-256 form; malformed identities are rejected before lock creation; a spawned-process test verifies a second process cannot acquire an active workspace lease. The same branch also contains the node-gyp 13.2 iterator-based tar v8 compatibility guard and DOMPurify 3.5.1 override/lock update. Exact-head API CI, API Container Build, Security Scanning and Desktop Release all passed. This remains Draft/unmerged and requires independent review.
- PR #255 responsive Studio/NEXUS layout head `048897d34cbb90a48e30e8b6023354972feae3c3`: API CI, Security Scanning and Desktop Release passed. This is code/CI evidence, not complete device/accessibility acceptance.
- PRs #290, #291, #293, #294 and #295: latest inspected exact-head API CI, API Container Build and Security Scanning all passed. They represent separate NEXUS lifecycle, image-worker lease, checkpoint schema, safe restore and tool-schema binding foundations; combined end-to-end authenticated write lifecycle remains unaccepted.

### Documentation PR check failures are inherited mainline blockers

- PR #305 head `92c134a1f3f99582e9bc9ba643c6c6dd7fa7d929` and PR #306 head `f23360953e2cffc706505fdad93fb9063502b505` each show Desktop Release failure at the existing mainline `patch-node-gyp.cjs` step and Security Scanning failure at `npm audit` for DOMPurify <=3.4.18 through Monaco. The logs identify these failures in the merge-base checkout, not in the documentation content.
- The focused remediation is present on active Draft branches: PR #298 / PR #300 handle node-gyp 13.2 iterator-based tar v8 extraction; PR #299 / PR #300 pin DOMPurify 3.5.1. PR #300 exact-head CI is green. Do not mark #305/#306 green or assume mainline fixed until the relevant remediation is integrated and their checks rerun against the resulting merge base.

### Current merge and production posture

- Open PRs are not merged implementation. The active backlog includes NEXUS lifecycle, responsive UI, Companion lease/recovery, MCP, repository indexing, model routing, multimodal attachments, metering/cancellation, desktop packaging, dependency updates and production smoke correction.
- Keep NEXUS write-capable tools disabled until actual model-tool-loop approval consumption, exact identity/scope binding, encrypted continuation, worker lease fencing, restart recovery, independently verified tool results and audit evidence pass.
- Training execution remains disabled pending isolation/resource/artifact/promotion acceptance. Production remains NO-GO pending MongoDB target/data/topology/migration/backup evidence, ODID production identity configuration, provider secrets/vault, hardened workers, authenticated E2E and physical desktop acceptance.


### NEXUS multimodal, metering and model-routing CI refresh

- PR #275 strict image attachment contracts: exact-head API CI, API Container Build, Security Scanning and Desktop Release passed.
- PR #277 quarantined image verification/clean retrieval: exact-head API CI, API Container Build and Security Scanning passed.
- PR #283 prior-turn image rehydration from clean storage: exact-head API CI, API Container Build and Security Scanning passed.
- PR #286 durable provider usage reconciliation/interruption handling: exact-head API CI, API Container Build and Security Scanning passed.
- PR #244 Gemini/OpenAI-compatible routing: API CI, API Container Build and Security Scanning passed; macOS packaging job was cancelled, so desktop release is not fully green.
- PR #279 provider usage metering and PR #280 provider-transport cancellation returned no workflow runs at the latest poll; treat validation as not yet observed.
- PR #274 multimodal status docs and PR #272 standalone smoke correction still fail Web dependency audit because the current merge base resolves vulnerable DOMPurify <=3.4.18. This is the same inherited dependency blocker tracked by #299/#300, not a reason to lower audit severity.


### Latest exact-head workflow poll — 2026-12-20 07:47 PT

- PR #192 head `42504567d5ac95e82c039bb82d5e6ae501318763`: API CI, API Container Build and Desktop Release have completed successfully; Security Scanning remains in progress at the latest poll. Do not call the complete check suite green until Security Scanning completes successfully.
- PR #304 head `3d7f228993c96f19521d8269b75fb07b544048d3`: API CI, Security Scanning and Desktop Release completed successfully. No API Container Build workflow was returned for this exact head. The combined remediation branch is therefore materially validated but remains Draft/unmerged.
- PR #305 head `60d557f93a29f7dc76fc7c942ce7706496f6fecf`: Desktop Release still fails on Linux, Windows and macOS at the patch:node-gyp step, because its branch is still based on the old compatibility script. PR #304 has a separate exact-head Desktop Release pass with the updated script; #305 does not inherit it because #304 is not merged into main. PR #306 has the same inherited node-gyp failure and DOMPurify web audit failure. Keep these as separate branch states; do not transfer green CI between branches.
- Production remains NO-GO. No PR merged, no production deployment, no write-capable NEXUS enablement and no training execution enablement occurred in this pass.


### Completion update — PR #192 exact-head security check

- Follow-up poll confirms PR #192 head `42504567d5ac95e82c039bb82d5e6ae501318763` now has all four workflows completed successfully: API CI, API Container Build, Desktop Release and Security Scanning. This is exact-head branch validation only; the PR remains Draft/unmerged and Python AST indexing remains a bounded read-only foundation, not full multi-language semantic retrieval.


### Live repository audit refresh — 2026-12-20 16:00 UTC

This section supersedes earlier status statements only where it names the same PR head. All results below are exact-head branch evidence, not merge or production acceptance.

- PR #192 remains at `42504567d5ac95e82c039bb82d5e6ae501318763`; API CI, API Container Build, Desktop Release and Security Scanning are all completed successfully (4/4). The PR remains Draft/unmerged. Python AST inspection is bounded and read-only; it is not multi-language semantic indexing.
- PR #252 isolated training-worker reconciliation remains at `db924957133fd39f0a69ed118e662290338ffd87`; Training Worker CI and Security Scanning completed successfully. This does not establish production isolation, worker provisioning, resource quotas, signed job envelopes, artifact promotion or rollback acceptance. Training execution remains disabled.
- PR #296 remains at `09c121241db3e25346882294032bdff601989900`; API CI, API Container Build and Security Scanning completed successfully. Its cooperative stop/lease lifecycle advances durable recovery, but live approval creation/decision and atomic one-use consumption are not yet integrated into write-capable model-tool execution; restart/fault-injection acceptance and independent tool-result verification remain open. Keep write-capable tools disabled.
- PR #304 remains at `3d7f228993c96f19521d8269b75fb07b544048d3`; API CI, Security Scanning and Desktop Release completed successfully. The API Container Build workflow was not returned for this exact head. This focused integration branch is still Draft/unmerged.
- PR #305 current head `42654cb15e0065e9c38c401aa848a9171e408d51`: Desktop Release and Security Scanning failed. PR #306 head `f23360953e2cffc706505fdad93fb9063502b505`: Desktop Release and Security Scanning failed. Their branch results remain distinct from PR #304's passing workflows; the remediation is not in main and has not been inherited by these documentation branches.
- Open issue #269 continues to track Actions runs that remain pending with zero jobs. The connector exposes workflow/job state but not organization/repository runner availability, billing/policy telemetry or GitHub Support controls. Preserve the issue as an infrastructure escalation; do not bypass checks or treat zero-job runs as passing.
- Open acceptance issues remain active for NEXUS governed tool loop (#88), multi-file companion transactions/crash recovery (#87), browser/MCP/event-driven agents (#90), responsive/accessibility E2E (#64), repository intelligence, ODID and production MongoDB readiness. The issue register remains the authoritative list of unclosed acceptance work.

### Current release and safety disposition

- No PR was merged in this audit pass. No production deployment, production traffic change, secret mutation, MongoDB data mutation or branch-protection weakening occurred.
- NEXUS write-capable tools remain disabled pending end-to-end approval binding, atomic one-use consumption, encrypted continuation, worker lease fencing, crash/restart recovery, independent result verification and audit evidence.
- Training execution remains disabled pending isolated-worker, resource-limit, signed-envelope and artifact-promotion acceptance.
- Production remains NO-GO pending independent MongoDB target/data/topology/migration/backup verification, ODID production identity, provider credential/vault readiness, hardened workers and authenticated end-to-end acceptance.


### Autonomous remediation refresh — 2026-12-20 08:21 PT

This update records the current repository inventory and does not promote any Draft PR to merged or production-accepted status.

- PR #301 Companion durable journal: exact head `7996fea8e48a61cb7ca1c6f7b60414a7c70118f0` failed API CI because two tests redundantly imported `sqlite3` locally while the module already imports it at file scope. Removed those redundant local imports; new head `8fd956f85891fec9b4a7d86c3608ef354b210a3f`. Exact-head checks were queued/not yet returned at ledger update time. Desktop Release, API Container Build and Security Scanning passed on the prior head only; do not transfer those results to the new head.
- PR #307 is a Draft integration candidate combining the focused standalone ODEI smoke, DOMPurify 3.5.1 and node-gyp 13.2/tar v8 remediations with the canonical ecosystem ledger pointers. Its head is `47428593c33232ddd3fea0059ecea2792eb9559d`; it requires fresh exact-head API, container, security, desktop and smoke validation. Prior PR #304 checks do not validate #307.
- PRs #302 and #303 previously had exact-head API, MongoDB integration, web, desktop-security, smoke and security/dependency audit passes, with packaging evidence recorded in their respective entries. They remain Draft/unmerged; their scope is bounded MCP argument validation and bounded Python AST/repository query inspection, not full production MCP OAuth or complete multi-language semantic retrieval.
- The live open-PR inventory includes parallel work for NEXUS lifecycle (#290–#296), MAC readiness (#264), MAD rollback telemetry/workspace watcher, training (#252), Companion journal/lease safety (#300–#301), MCP (#302), repository intelligence (#303), release remediation (#304/#307), global research ledger (#297/#305) and dependency/desktop remediation (#298–#299). Duplicate/stale documentation branches (#305/#306) must be reconciled through the canonical ledger/integration branch rather than treated as independent completion.
- Continue classifying each capability as source implemented, exact-head CI passed, integrated, and production accepted. An open PR or green branch check is not an integration or production acceptance claim.

### Safety gates remain unchanged

- NEXUS write-capable tools remain disabled until the actual authenticated model-tool loop proves encrypted continuation, exact principal/project/tool/argument binding, atomic one-use approval consumption, worker fencing, restart recovery, independent tool-result verification and durable audit evidence.
- Training execution remains disabled until isolated worker, resource limits, signed job envelope, lease fencing, checkpoint/recovery, evaluation and artifact promotion/rollback acceptance pass.
- Production remains NO-GO until MongoDB target/topology/data/migration/backup evidence, ODID production identity, provider vault/adapters, hardened workers and authenticated end-to-end workflows are independently verified.
- No deployment quota workaround, production traffic switch, secret mutation, data mutation or branch-protection weakening is authorized by this status update.


### Global research refresh — agent engineering discipline, full-stack evaluation and security (2026-12-20)

This update adds research that changes ODEI's acceptance strategy. The literature shows that passing a bounded code-generation test is not equivalent to reliable software-engineering execution. ODEI should evaluate process discipline, security and operational integration as separate dimensions.

#### Research additions

- **Agentic coding systems and evaluation survey (2026, coverage through 2026-02-28):** classifies coding agents by interaction paradigm, computational architecture, deployment form, orchestration and human oversight; distinguishes bounded repository tasks from lifecycle-wide objectives and notes that public evidence does not establish reliable production lifecycle ownership. https://link.springer.com/article/10.1007/s41019-026-00371-9
- **Code-agent security survey (Information and Software Technology, 2026):** synthesizes attack surfaces spanning tool use, memory, skills and supply chain; recommends prevention, detection, containment and recovery coverage, MCP capability attestation, information-flow controls and end-to-end supply-chain security. Treat its reported attack rates as study-specific, not as universal product prevalence. https://www.sciencedirect.com/science/article/pii/S0950584926002776
- **ABC-Bench (Findings of ACL 2026):** evaluates 224 backend tasks across 8 languages and 19 frameworks with environment setup, containerized service startup and external API tests. This supports adding deployment and API integration tests beyond patch-level checks. https://aclanthology.org/2026.findings-acl.1142/
- **OmniCode (Findings of ACL 2026):** spans 1,794 tasks across Python, Java and C++ and includes bug fixing, test generation, code-review fixes and style fixes. This supports multi-language and multi-task repository-intelligence evaluation rather than treating Python AST coverage as general code intelligence. https://aclanthology.org/2026.findings-acl.2020/
- **SecureVibeBench (ACL 2026):** evaluates multi-file secure coding scenarios with functional tests and static/dynamic security oracles. The reported best system result is specific to that benchmark and demonstrates why ODEI should require both functional and security verification. https://aclanthology.org/2026.acl-long.1107/
- **RigorBench (2026):** evaluates planning fidelity, verification coverage, recovery efficiency, abstention quality and atomic transition integrity. These process dimensions map directly to NEXUS lifecycle acceptance and should be recorded alongside task outcomes. https://arxiv.org/abs/2606.22678

#### Engineering implications for ODEI

1. Extend the NEXUS acceptance matrix beyond final answer/test success: measure plan-to-action fidelity, approval correctness, tool-call binding, recovery, abstention and atomic state transitions.
2. Require independent functional and security oracles for write-capable tool paths; do not equate passing unit tests with safe patches.
3. Add backend integration acceptance: reproducible environment setup, container startup, health/readiness checks, authenticated API tests and deployment artifact identity.
4. Expand repository intelligence evaluation across multiple languages and task families (bug repair, test generation, review remediation and style fixes). Keep unsupported languages explicitly labelled rather than inferred as supported.
5. Evaluate long-horizon and crash-recovery behavior with repeated runs and recorded variance; pin model/scaffold/tool versions and budgets for reproducibility.
6. Include memory, skill/MCP, browser, terminal, dependency and supply-chain attack paths in the threat model. Validate prevention, detection, containment and recovery, not just static allowlists.

These are research-informed acceptance requirements and backlog additions, not claims that the corresponding product capabilities have already been implemented.


### Follow-up CI poll — 2026-12-20

- PR #301 head `8fd956f85891fec9b4a7d86c3608ef354b210a3f`: API CI, API Container Build and Security Scanning completed successfully. Desktop Release: Linux and macOS packaging jobs completed successfully; Windows packaging remains in progress. This is a 3/4 completed workflow result with the Desktop workflow still active, not an all-platform pass.
- PR #307 head `47428593c33232ddd3fea0059ecea2792eb9559d`: API CI, Security Scanning and Desktop Release completed successfully. No API Container Build run was returned for this head; do not mark the container workflow green.
- PR #296 head `09c121241db3e25346882294032bdff601989900`: API CI, API Container Build and Security Scanning completed successfully. These validate the worker stop-acknowledgement/fencing change on that head only; the overall NEXUS approval-to-write lifecycle remains incomplete and write-capable tools stay disabled.
- PR #295 head `350169cea491696d504744dc24e35e385b6a1c6f`: API CI, API Container Build and Security Scanning completed successfully. Tool-schema-bound checkpoint resume remains a branch-level foundation; do not infer end-to-end write execution acceptance.
- Research ledger refreshed on PR #305 with 2026 agentic engineering-process, backend integration, multi-language task and code-agent security benchmark findings. Documentation-only update returned no workflow runs; no runtime validation is claimed for this documentation commit.


### Research update — assurance evidence, reasoning security and long-horizon agent risks (2026-12-20)

New sources reviewed in this pass:

- Lin et al., *Large Language Models at the Intersection of Software Engineering and Software Security: An Evidence-Centered Structured Survey and Research Agenda* (2026-08-21): separates functional correctness, security, operational reliability, evidence provenance and agent authority; warns that execution feedback does not establish security and static security scores do not establish deployable correctness. https://arxiv.org/abs/2608.21107
- *Securing agentic reasoning: a survey of threats, defenses, and evaluation for AI agents* (2026): analyzes reasoning-layer manipulation and finds current evaluation often observes input/output and execution trajectories without measuring reasoning integrity or adaptive adversaries. https://link.springer.com/article/10.1007/s10207-026-01359-2
- *A focused survey of code agent security: Attacks, defenses, and evaluation* (Information and Software Technology, Volume 199, November 2026): maps attack chains across tools, memory and supply chain, and organizes defenses around prevention, detection, containment and recovery. Its benchmark-specific rates must not be generalized to all products. https://www.sciencedirect.com/science/article/pii/S0950584926002776
- ABC-Bench (Findings of ACL 2026): 224 backend tasks across 8 languages and 19 frameworks; requires environment setup, containerized services and external end-to-end API tests. https://aclanthology.org/2026.findings-acl.1142/
- SecureVibeBench (ACL 2026): 105 multi-file C/C++ secure-coding tasks; combines functional tests with static and dynamic security oracles. https://aclanthology.org/2026.acl-long.1107/
- AgentLAB (ICML/PMLR 2026): 644 security cases across 28 agentic environments, including intent hijacking, tool chaining, task injection, objective drift and memory poisoning over long-horizon interactions. https://proceedings.mlr.press/v306/jiang26as.html
- V$^3$AST-Bench (2026 preprint): paired risk and capability tasks with executable checks; reinforces that risk recognition is not a substitute for enforced runtime controls. https://www.harness-hub.org/papers/vetting-what-ai-coding-agents-install-threats-requirements-and-a-reference-imple
- *Engineering Reliable Coding Agents: Evaluating and Operating the System Around the Model* (2026-08-14): treats harness, execution state, retrieval, memory, permissions, review UX and resource allocation as a dependent reliability chain. https://www.alphaxiv.org/abs/2608.13867

#### Resulting ODEI acceptance requirements

1. Maintain an assurance case with separate evidence for functional correctness, security, operational reliability, provenance and authority; no single benchmark score substitutes for the full case.
2. Add adaptive, multi-turn agent tests for prompt/task injection, memory poisoning, objective drift, chained tools and untrusted tool outputs.
3. Observe execution trajectories, approval decisions, permission checks, state transitions and evidence provenance. Do not claim direct reasoning-integrity measurement unless a defensible observable is actually implemented.
4. Pair security checks with benign-task utility tests so defenses cannot pass merely by disabling all useful tools.
5. Expand backend acceptance to reproducible setup, container startup, authenticated external API tests and deployment artifact identity.
6. Expand repository intelligence beyond bounded Python AST inspection using multi-language tasks and task-family coverage; publish unsupported-language boundaries.
7. Measure trajectory length, retries, token/cost budgets, latency, verification coverage, recovery and variance as part of agent efficiency and reliability.
8. Map tool and extension controls to prevention, detection, containment and recovery across MCP, skills, browser, terminal, memory, dependency and supply-chain surfaces.

These are additions to research and acceptance requirements, not implementation claims.

### Exact-head CI snapshot — 2026-12-20 (latest poll)

- PR #301 Companion journal, head `8fd956f85891fec9b4a7d86c3608ef354b210a3f`: API CI, API Container Build and Security Scanning passed. Desktop Release remained in progress at the poll. Prior job inspection showed Linux and macOS package jobs passed while Windows packaging was still running.
- PR #252 isolated training worker, head `db924957133fd39f0a69ed118e662290338ffd87`: Training Worker CI and Security Scanning passed. This does not establish production training execution readiness; execution remains disabled pending isolation, resource, signed-envelope, checkpoint, evaluation and promotion gates.
- PR #191 MAD rollback telemetry/workspace watcher, head `5d604fd1e324435b12846cb8f93a5c9de376ef48`: API CI, API Container Build, Desktop Release and Security Scanning passed.
- PR #192 bounded Python AST workspace symbol inspection, head `42504567d5ac95e82c039bb82d5e6ae501318763`: API CI, API Container Build, Desktop Release and Security Scanning passed. Scope is Python-only, one selected file, 128 KiB source cap and 1,000-symbol output cap; this is not general multi-language repository intelligence.
- PR #264 MAC deployment-readiness foundation, head `186e4c1a582548409a096e0030873393589978eb`: API CI, API Container Build, Desktop Release and Security Scanning passed. Provider adapters, vault and production deployment operations remain outstanding.
- PRs remain Draft/unmerged unless separately recorded as merged. Exact-head CI does not mean mainline integration or production acceptance.


### Companion packaging completion — PR #301

A final poll of Desktop Release run `50649662578` for PR #301 head `8fd956f85891fec9b4a7d86c3608ef354b210a3f` shows Windows, macOS and Linux package jobs all completed successfully. GitHub release-asset publication was skipped by workflow conditions. Together with API CI, API Container Build and Security Scanning, all four workflow runs for this exact head completed successfully; release publication remains unverified/not performed. PR #301 remains Draft/unmerged pending review and integration.


### Research update — long-horizon coding loops, roadmap-scale work and secure agent evaluation (2026-12-20)

Additional primary research reviewed:

- NL2Repo-Bench (ICML 2026): evaluates full repository generation from a requirements document and empty workspace; identifies premature termination, global-coherence loss, fragile cross-file dependencies and weak planning over hundreds of interactions. https://proceedings.mlr.press/v306/ding26j.html
- RoadmapBench (2026): 115 long-horizon version-upgrade tasks across 17 repositories and five languages, with multi-target roadmaps and substantial cross-file changes. https://arxiv.org/abs/2605.15846
- SWE-Marathon (2026): 20 ultra-long-horizon executable tasks; evaluates sustained work, memory, self-verification and adversarial resistance to reward hacking. https://www.swe-marathon.org/swe-marathon-paper.pdf
- LoopsBench (2026): dependency-DAG tasks with ready-frontier testing and retained regression obligations; demonstrates that a passing earlier unit must remain a regression obligation as later work proceeds. https://www.alphaxiv.org/en/abs/2608.00267
- MTAC-IFBench (2026): multi-turn agentic coding constraints and progressive instructions; tests whether agents preserve process requirements across long conversations. https://arxiv.org/abs/2609.14992
- Agentic coding survey (2026): organizes systems by interaction, architecture, deployment, orchestration and oversight; highlights persistent state, interoperability, long-horizon completion and formal assurance gaps. https://link.springer.com/article/10.1007/s41019-026-00371-9
- Focused code-agent security survey (Information and Software Technology, November 2026): maps attacks across tools, memory and supply chain and recommends prevention, detection, containment and recovery coverage. https://www.sciencedirect.com/science/article/pii/S0950584926002776
- ABC-Bench (Findings ACL 2026): 224 backend tasks across eight languages and 19 frameworks, with containerized service setup and external end-to-end API tests. https://aclanthology.org/2026.findings-acl.1142/

#### New ODEI engineering requirements derived from this research

1. Build NEXUS orchestration around dependency DAGs and a ready frontier; retain all completed acceptance tests as regression obligations for later changes.
2. Add a durable outer continuation loop with explicit stop reasons, resumable checkpoints, bounded budgets, and detection of premature termination; distinguish a model saying "done" from independently verified completion.
3. Track requirements and process constraints across turns as explicit acceptance items, not ephemeral prompt text.
4. Add multi-repository and multi-language roadmap tasks to repository-intelligence evaluation; report unsupported language and framework boundaries.
5. Add adversarial verifier review and anti-reward-hacking checks; tests must establish intended behavior rather than merely permit a green result.
6. Test environment provisioning, container readiness, authenticated external API behavior and integration before marking backend work accepted.
7. Measure task-DAG coverage, dependency-order correctness, regression retention, checkpoint recovery, premature stop rate, instruction retention, cost and variance.
8. Maintain separate functional, security and operational oracles. Security mitigations must preserve benign task utility.

These requirements are research-derived backlog and acceptance criteria, not claims that the corresponding runtime capabilities are complete.

### Exact-head workflow snapshot — additional active streams (2026-12-20)

- PR #286 durable provider usage reconciliation, head `3adb1b23ac8224d822cb2e810f79cfcdf0d261e4`: API CI, API Container Build and Security Scanning passed. This validates the recorded change set, not end-to-end billing reconciliation across all providers.
- PR #294 safe stateless Agent checkpoint resume, head `8354c331ae53b78fbf623ce3200d694c351e096b`: API CI, API Container Build and Security Scanning passed. This is bounded checkpoint-resume foundation; it is not approval-to-write acceptance.
- PR #290 durable Agent lifecycle storage foundation, head `83f3be7068785f30398828821d89dd9b54aac6ea`: API CI, API Container Build and Security Scanning passed. Storage primitives do not prove actual model-tool-loop integration or secure write execution.
- PR #277 clean image verification/retrieval, head `6b5fb1d10a76bb1fd1494d0339d39b27d7ef814`: no workflow runs were returned for this exact commit in this poll; no CI pass is claimed.


### CI evidence correction — PR #277 clean image verification (2026-12-20)

A subsequent exact-head poll for PR #277 head `6b5fb1d10a76bb1fd1494d0339d39b27d7ef814` returned three completed successful workflow runs: API CI (`50584780601`), API Container Build (`50584780581`) and Security Scanning (`50584780563`). This supersedes the earlier poll that returned no workflow records. No Desktop Release workflow was returned. The change remains Draft/unmerged; passing these checks does not establish full image pipeline production acceptance.


### Research update — long-horizon loops, end-to-end repository work and build-graph intelligence (2026-12-20)

Newly reviewed research:

- LoopsBench, “From Harness Engineering to Loop Engineering in Coding Agent Evaluation” (2026): 112 dependency-DAG tasks across eight languages and nine domains; tests are released at the ready frontier and completed units remain regression obligations. https://arxiv.org/abs/2608.00267
- E2E-SWE, “Benchmarking LLMs on Building Working Codebases from Scratch” (2026): 186 whole-repository tasks spanning 11 languages, evaluated with hidden tests in a separate environment. https://arxiv.org/abs/2609.38335
- RepoMod-Bench (2026): repository modernization across 21 repositories, eight languages and implementation-agnostic testing; highlights scale-related quality collapse and hidden-test overfitting risk. https://arxiv.org/abs/2602.22518
- Repository Intelligence Graph / SPADE (2026 preprint): deterministic, evidence-backed build/test graph connecting components, test runners, package managers and dependency/coverage edges. https://github.com/johnkord/agents/blob/main/papers/docling/repo-intelligence-graph-2026.md
- Contract Before Code (REALM 2026): compiles historical failures into executable preflight probes for API, authentication, environment and persistent-state assumptions. https://aclanthology.org/volumes/2026.realm-1/
- Harness-Native Software Engineering (March 2026): describes the agent harness control plane across context ingress, action mediation, execution substrate, state persistence, verification/review, recovery, delegation and governance/audit. https://research.chaitanya.science/papers/harness-native-software-engineering.pdf
- SecRepoBench (LLM4Code 2026): evaluates repository-level secure code completion with full repository compilation, developer tests and security oracles. https://doi.org/10.1145/3786181.3788703

ODEI implications: (1) preserve dependency-ready frontiers and regression obligations across long sessions; (2) verify complete repository behavior in a separate clean environment, not only touched-file tests; (3) construct a deterministic build/test graph from actual manifests and CI definitions; (4) convert recurring failed assumptions into preflight probes; (5) run security oracles alongside functional tests; (6) evaluate repository modernization and multi-language support with hidden or implementation-independent tests. These are roadmap and acceptance requirements, not claims of completed implementation.

### New source change — NEXUS resumed-worker request-abort cleanup (2026-12-20)

PR #308, branch `fix/nexus-resume-http-failure-fencing-20261220`, adds a fail-closed cleanup path when a request-level HTTP exception aborts a resumed Agent after its durable continuation lease is claimed but before the runtime resumes. It persists failure code `request_aborted` against the exact claimed run and worker lease, and adds a route regression test for provider setup failure. The change is intentionally stacked on PR #296's worker-stop/fencing branch; PR #308 therefore targets that branch, not `main`. Exact head: `e0f1b8ef22068cb5fcf747fd3410b3f9594582d9`. API CI and Security Scanning were queued at the time of this ledger update. No write-capable tool is enabled by this change; approval-to-write lifecycle acceptance remains incomplete.


### NEXUS remediation follow-up — early lease-handler ordering (2026-12-20)

The first PR #308 exact-head run exposed a regression-test failure across all four Python matrix combinations: the provider-setup HTTP exception occurred before the continuation failure callback was defined. This means the initial cleanup implementation did not cover the pre-runtime portion of a resumed request.

Follow-up commit `828469359d1dd3361b450e81b8db1720124aa819` moves a narrowly scoped failure handler to immediately after the durable continuation claim, before provider setup and audit prerequisites. It uses the exact claimed run, version and worker-lease identity. The existing later runtime callback remains responsible for failures after runtime state/version advances. If durable closure fails, the API returns a fail-closed state-unavailable response rather than reporting ordinary provider failure.

The follow-up exact-head API CI, container build and security workflows were triggered. At ledger update time, desktop-security and secret scanning plus web dependency audit had passed; Python test matrix, MongoDB integration, web, production smoke, container build and remaining security jobs were still running. No overall CI pass is claimed. PR #308 remains Draft and stacked on PR #296. Write-capable tools remain disabled.


### NEXUS follow-up — malformed checkpoint initialization fencing (2026-12-20)

A second code review found another pre-runtime failure boundary: a persisted continuation with an unexpectedly shaped payload could raise during workspace reconstruction after its lease was claimed. The latest PR #308 head adds a generic non-HTTP initialization-failure handler that closes the exact claimed lease with `resume_initialization_failed`; explicit HTTP failures retain their existing specific cleanup paths. A regression test supplies a malformed saved checkpoint and asserts the run ID, worker lease and failure code are persisted.

Latest PR #308 head: `f0b2686b2db96e6d67a31647d33dbaa2e7dbf313`. Source commit `8669ae721f9e917e177befa4a37ea8614c306fde`; regression test commit `f0b2686b2db96e6d67a31647d33dbaa2e7dbf313`. Exact-head API CI, API Container Build and Security Scanning were triggered for this final head. At the first poll, API CI and Security Scanning were pending and container build was running; no final pass is claimed. A separate Vercel deployment check remains quota-failed and is not being retried. PR #308 remains Draft and stacked on PR #296.


### PR #308 exact-head CI update (2026-12-20)

Latest head `f0b2686b2db96e6d67a31647d33dbaa2e7dbf313` now has successful API CI run `50651589904`: Ubuntu and Windows Python 3.10/3.12 matrices, MongoDB integration, production smoke script, web and desktop-security jobs all passed. API Container Build `50651589918` passed. Security Scanning `50651589920` passed desktop, web and Python dependency audits plus secret scanning; CodeQL Python/TypeScript remained in progress at the latest poll. Do not label the entire security workflow passed until CodeQL completes. PR #308 remains Draft and stacked on #296. No write-capable tools are enabled.


Final exact-head poll: CodeQL Python/TypeScript analysis completed successfully. All five jobs in Security Scanning `50651589920` are now successful. Together with successful API CI `50651589904` and API Container Build `50651589918`, all three observed PR-triggered workflows for PR #308 head `f0b2686b2db96e6d67a31647d33dbaa2e7dbf313` are green. This confirms CI for the scoped remediation only; it does not establish end-to-end approval-to-write, full NEXUS lifecycle, production readiness or merge approval. PR #308 remains Draft and stacked on #296.


### MAC provider inventory — duplicate exception classification hardening (2026-12-20)

PR #264 received a focused correctness fix. `MongoMacProviderConnectionStore.request_connection` now catches the concrete PyMongo `DuplicateKeyError` type instead of inspecting `type(exc).__name__`. This prevents an unrelated exception with the same class-name string from being misreported as a duplicate provider/label conflict. Tests now use the real PyMongo exception for duplicate-key behavior and assert that a lookalike exception propagates unchanged.

Implementation commit: `81bbfed27c3d3d751f097ebe51507021fd36f078`. Regression-test commit / current PR head: `8746ef07681ad2f4a03798fdb97b2cc60a21837b`. API CI run `50651899401` was triggered and was pending at first poll; no CI pass is claimed. This change does not enable provider operations or credentials; account authorization, vault integration and adapter conformance remain outstanding.


### MAD rollback telemetry — exact-limit completeness correction (2026-12-20)

PR #191 had a sample-boundary defect: querying exactly `limit` journal rows and setting `complete = len(rows) < limit` misreported a workspace with exactly the sample limit as truncated. The query now fetches one sentinel row beyond the requested limit, returns at most the requested sample, and computes completeness from whether the sentinel exists. Added regression coverage for exactly-at-limit and over-limit histories.

Implementation commit: `bdc99c45e13ed2b4b6f25c952bc1278b191df185`. Test commit/current PR head: `025111955599859332b03839b3cbdb71fbdc16d3`. Exact-head CI was not yet visible at ledger update. The combined commit status includes a Vercel API deployment failure tied to the existing build-rate-limit page; no quota workaround or retry was attempted. This change improves the accuracy of the MAD dashboard sample-completeness signal; live telemetry, alerting, SLOs and end-to-end operational acceptance remain outstanding.


### Exact-head validation refresh — MAC and MAD (2026-12-20)

**PR #264 — MAC provider exception classification.** Current head `8746ef07681ad2f4a03798fdb97b2cc60a21837b`. API CI run `50651899401` completed successfully across Ubuntu and Windows Python 3.10/3.12, MongoDB integration, web tests/build/browser E2E, desktop-security and production-smoke script checks (8/8 jobs). Security Scanning run `50651899531` completed successfully (5/5): secret scanning, CodeQL Python/TypeScript, web dependency audit, Python dependency audit and desktop dependency audit. No API Container Build run is recorded in this refresh. PR remains Draft/open and unmerged; production provider readiness is not implied.

**PR #191 — MAD rollback telemetry exact-limit correction.** Current head `025111955599859332b03839b3cbdb71fbdc16d3`. API CI run `50652121906` passed (8/8), API Container Build run `50652121780` passed (1/1), and Security Scanning run `50652121835` passed (5/5). Desktop Release run `50652121915` completed all three native package jobs successfully (macOS, Windows and Linux); GitHub release asset publication was skipped, so this is packaging validation, not a published release. PR remains Draft/open and unmerged; live MAD telemetry, alerting, SLOs and operational acceptance remain outstanding.

The combined status also showed a Vercel API deployment failure associated with the known build-rate-limit page. No deployment retry, quota workaround, production traffic change or secret mutation was performed.


### Exact-head validation refresh — repository intelligence, MCP and Companion (2026-12-20)

**PR #303 — repository-index query bounds.** Head `9c2a4059d6a59b91dcb2578ad6d95439b48f3b41`: API CI run `50620532438` passed 8/8, API Container Build `50620532332` passed 1/1, Security Scanning `50620532329` passed 5/5, and Desktop Release `50620532323` packaged all three platforms successfully; release asset publication was skipped. Changes bound semantic vector dimensions/magnitude and reject invalid search limits/names before database access. PR remains Draft/unmerged; broader language-aware indexing and retrieval quality acceptance remain open.

**PR #302 — MCP optional tool schema validation.** Head `3d9685060446ef1aa8ab0be2cf57c4f5521a0e0f`: API CI run `50637484250` passed 8/8, API Container Build `50637484220` passed 1/1, Security Scanning `50637484269` passed 5/5, and Desktop Release `50637484213` packaged all three platforms successfully; release asset publication was skipped. The schema narrowing preserves optional arguments while validating types, bounds, enums and dispatch arguments. PR remains Draft/unmerged; MCP OAuth lifecycle, credential rotation, production connections and end-to-end authenticated dispatch remain open.

**PR #301 — Companion journal root-key and persisted-record validation.** Head `8fd956f85891fec9b4a7d86c3608ef354b210a3f`: API CI run `50649662649` passed 8/8, API Container Build `50649662684` passed 1/1, Security Scanning `50649662585` passed 5/5, and Desktop Release `50649662578` packaged all three platforms successfully; release asset publication was skipped. Changes validate root identity on reads, bound and revalidate persisted journal payloads/receipts, reject malformed JSON values and add corruption/size/identity regressions. PR remains Draft/unmerged; full multi-file crash/restart and Windows 10 build 18362 acceptance remain open.

All these results are exact-head CI evidence for the listed PR commits only. No PR is merged by this update, and packaging success is not a published desktop release.


### Exact-head validation refresh — MAC provider and MAD rollback telemetry (2026-12-20, final poll)

**PR #264 — MAC provider duplicate exception classification.** Head `8746ef07681ad2f4a03798fdb97b2cc60a21837b`. API CI run `50651899401` completed successfully (8/8): Ubuntu and Windows Python 3.10/3.12, MongoDB integration, web, desktop-security and production-smoke. Security Scanning run `50651899531` completed successfully (5/5): secret scanning, CodeQL Python/TypeScript, web/Python/desktop dependency audits. PR remains Draft/open/unmerged. The scoped fix does not establish production vault, provider authorization or adapter readiness.

**PR #191 — MAD rollback telemetry sample completeness.** Head `025111955599859332b03839b3cbdb71fbdc16d3`. API CI run `50652121906` passed 8/8; API Container Build run `50652121780` passed 1/1; Security Scanning run `50652121835` passed 5/5. Desktop Release run `50652121915` completed macOS, Windows and Linux packaging successfully; release asset publication was skipped. PR remains Draft/open/unmerged. This does not establish live MAD telemetry, alerting, SLOs or production operations.

The Vercel deployment check remains blocked by the known build-rate-limit condition. No deployment retry, quota workaround, production traffic change, database mutation or secret change was made.


### Model-training worker contract hardening — exact-head validation pending (2026-12-20)

PR #252 received an additional fail-closed validation pass in the isolated worker envelope contract. The signed envelope now rejects boolean/floating/string schema versions (Python's `True == 1` edge case), requires an actual string job identifier instead of coercing arbitrary values, validates the supplied clock and maximum lifetime policy, and rejects non-canonical JSON including non-finite values. The durable replay guard now validates each identity field by its own type, validates the job ID format, and rejects boolean/non-integer/invalid expiry and clock values before SQLite mutation. Added regression cases for all these boundaries.

Implementation commit: `5aa0c28dba0d0092d354e49e459305700c82e6fc`; test commit/current head: `9534c5586838b37dd96d484508ef405fc65d482e`. Training Worker CI runs `50653610280` (push) and `50653612228` (pull request) were queued; Security Scanning runs `50653610308` (push) and `50653612202` (pull request) were pending/queued at this update. No pass is claimed until exact-head runs finish. Training execution remains disabled: this package still does not launch isolated processes, enforce OS quotas, schedule GPUs, or provide distributed fencing/production artifact storage.


PR #252 follow-up CI update: Training Worker CI run `50653610280` (push) completed successfully (1/1) and run `50653612228` (pull request) completed successfully (1/1) on current head `9534c5586838b37dd96d484508ef405fc65d482e`. Security Scanning PR run `50653612202` had secret scanning and web dependency audit successful; Python dependency audit, desktop dependency audit and CodeQL were still running at the latest poll. Security is therefore not yet fully green. The independent PR-triggered Training Worker CI pass is confirmed; no training execution or deployment is enabled.


### Exact-head validation and parallel module work update (2026-12-20)

**PR #252 — isolated model-training worker capability inventory.** Current head `6bcbd9a62c8c288227acc96f2745adac082f4174`. The read-only capability probe now reports finite cgroup v2/v1 memory and CPU quota ceilings and available disk space, preserving null for unlimited/unknown limits. These are advisory inventory fields only; they do not enforce resource isolation or enable training. Regression tests cover cgroup v2 finite/unlimited memory, v1 unlimited sentinels, and v1/v2 CPU quota parsing. Training Worker CI push run `50653633102` and pull-request run `50653635633` both completed successfully, including package install, CLI execution and the full worker test suite. Security Scanning push run `50653633181` and pull-request run `50653635703` were still pending/no jobs visible at the latest poll; no security pass is claimed. PR remains Draft/open/unmerged. Training execution remains disabled pending actual container/VM isolation, non-root execution, OS-enforced quotas, shared lease fencing, immutable remote artifacts, audit/outbox integration and framework-level crash/restart/evaluation acceptance.

**PR #264 — MAC provider exception classification.** Exact-head API CI `50651899401` and Security Scanning `50651899531` both completed successfully (8/8 and 5/5 jobs respectively). PR remains Draft/open/unmerged; production vault and provider readiness remain unproven.

**PR #191 — MAD rollback sample completeness.** Exact-head API CI `50652121906` (8/8), API Container Build `50652121780` (1/1), Security Scanning `50652121835` (5/5) and Desktop Release `50652121915` (macOS, Windows and Linux packaging) completed successfully. Release asset publication was skipped. PR remains Draft/open/unmerged; live MAD telemetry and operational acceptance remain outstanding.

**PR #303 — repository intelligence query bounds.** Exact-head API CI `50620532438`, API Container Build `50620532332`, Security Scanning `50620532329` and Desktop Release `50620532323` completed successfully. All three desktop package jobs passed; release asset publication was skipped. PR remains Draft/open/unmerged.

**PR #302 — MCP optional schema arguments.** Exact-head API CI `50637484250`, API Container Build `50637484220`, Security Scanning `50637484269` and Desktop Release `50637484213` completed successfully. All three desktop package jobs passed; release asset publication was skipped. PR remains Draft/open/unmerged.

**PR #301 — Companion journal validation.** Exact-head API CI `50649662649`, API Container Build `50649662684`, Security Scanning `50649662585` and Desktop Release `50649662578` completed successfully. All three desktop package jobs passed; release asset publication was skipped. PR remains Draft/open/unmerged.

These exact-head workflow results validate only the code and tests in the named PR heads. They do not imply merge approval, production integration or deployment. Vercel deployment remains blocked by the documented daily build limit; no retries, quota workarounds, production traffic changes, production database mutations or secret changes were performed.


### Release integration cross-check (2026-12-20)

**PR #307 — release remediation integrated with the ecosystem ledger.** Head `47428593c33232ddd3fea0059ecea2792eb9559d`: API CI `50648788536` passed all 8 jobs; Security Scanning `50648788657` passed all 5 jobs; Desktop Release `50648788538` passed macOS, Windows and Linux packaging, while release asset publication was skipped. This PR contains the standalone ODEI production smoke correction, DOMPurify dependency remediation and node-gyp packaging compatibility fix. PR remains Draft/open/unmerged; no deployment or release publication is implied.

**PR #305 — documentation-only ledger validation caveat.** Its earlier merge-ref Security Scanning run `50653492879` failed the web dependency audit because the merge ref still contained the vulnerable DOMPurify version (<=3.4.18), and Desktop Release run `50653492888` failed all three platform package jobs because the base merge ref's node-gyp compatibility patch did not recognize the installed upstream layout. These are the known mainline release blockers addressed by PR #307, not a failure in the ledger Markdown itself. PR #305 remains Draft/open/unmerged. Do not claim #305 CI is green; prefer reviewing the integrated #307 change set for the runtime/release fixes and retain the ledger PR as documentation until the dependent fixes are integrated.


## 2026-12-20 autonomous remediation update

### Exact-head validation completed
- PR #264 (MAC provider duplicate-key exception classification), head `8746ef07681ad2f4a03798fdb97b2cc60a21837b`: API CI passed across Ubuntu/Windows and Python 3.10/3.12, web, MongoDB integration, desktop security, production smoke; Security Scanning passed secret scanning, CodeQL, and web/Python/desktop dependency audits. Deployment remains blocked by the existing Vercel build-rate limit.
- PR #191 (MAD rollback telemetry exact-limit completeness), head `025111955599859332b03839b3cbdb71fbdc16d3`: API CI, MongoDB integration, production smoke, web, desktop security, container build, CodeQL, secret and dependency audits passed; macOS, Windows and Linux packaging passed. GitHub release-asset publication was skipped.

### New NEXUS boundary hardening
- PR #309: https://github.com/helloinnovators1/odeistudio/pull/309
- Branch: `fix/execution-run-immutable-validated-state-20261220`
- Head: `1387c20f6f4b8bb49fab105f915215f1ef6f9661`
- `ExecutionRun` now rejects boolean/non-integer/out-of-range counters and invalid status types, and normalizes mutable argument lists into immutable tuples. Regression tests cover these cases.
- Exact-head API CI run `50655175974` and Security Scanning run `50655175983` were created but initially showed pending with zero jobs. Treat them as **not validated** until jobs materialize and complete. This is tracked alongside issue #269 (Actions runs pending with zero jobs).

### Unchanged safety / release gates
- NEXUS write-capable tools remain disabled until encrypted continuation state, exact principal/project/tool/argument binding, atomic one-use approval, lease fencing, restart recovery, independently verified tool results and authenticated end-to-end tests all pass.
- Model-training execution remains disabled pending isolated-worker and signed-job acceptance.
- No production traffic switch or deployment was attempted; Vercel build-rate limiting remains an external blocker.
- Draft PRs require review and merge policy; green CI alone does not constitute production acceptance.

### PR #309 follow-up — lint correction and dependency-base blocker (2026-12-20)

The first exact-head PR-triggered run for PR #309 created jobs and exposed two separate failures:
- API CI lint rejected ValueError for an invalid execution-run status type (Ruff TRY004 requires TypeError). The implementation now raises TypeError; correction commit 7de33d452f123293d5f5b10a56bcbd396c1b83c1.
- Web dependency audit failed because the PR targets current main, whose Monaco dependency tree still resolves vulnerable DOMPurify <=3.4.18. The remediation is present in separate Draft PR #307, not yet in main; do not mark the #309 security check green until the dependency fix is integrated and the exact current head is revalidated.

Earlier #309 run: web tests/build/browser E2E, MongoDB integration, desktop IPC security, CodeQL, Python dependency audit, desktop dependency audit and secret scanning passed. API lint failed in all four Python matrix jobs, so their test steps were skipped. Web dependency audit failed. API Container Build passed. The correction commit has been pushed, but no new exact-head workflow run is yet visible for that commit. PR #309 remains Draft/open/unmerged. Do not infer test success from the lint correction alone.

### Exact-head validation refresh — Workspace Companion PR #301 (2026-12-20)

Current head: 8fd956f85891fec9b4a7d86c3608ef354b210a3f.
- API CI run 50649662649: success (8/8 jobs).
- API Container Build run 50649662684: success (1/1).
- Security Scanning run 50649662585: success (5/5 jobs).
- Desktop Release run 50649662578: success; Windows, macOS and Linux packaging passed. Release asset publication was skipped by workflow conditions.
This is exact-head CI/package evidence for the journal hardening PR, not a merge, release, native-device acceptance or full companion crash/restart acceptance. PR #301 remains Draft/unmerged. Windows 10 build 18362 acceptance and multi-file fault-injection/recovery remain open.

### PR #309 latest exact-head CI findings and follow-up

After correcting the test expectation to TypeError for invalid ExecutionRunStatus values, test commit 491b89ee277e42f17c9d50613975f3d47836aaf7 was pushed. The latest observed PR CI was for the preceding merge commit e65e8b1780c922c6dd05769e4e87f9aeaacee0b0 and therefore does not validate the test correction.
On that preceding run: API Container Build passed; web build, MongoDB integration, desktop security and production smoke passed; Python tests failed because the test still expected ValueError while implementation raised TypeError; Web dependency audit failed on DOMPurify <=3.4.18. The test expectation is now corrected in the newer commit. Fresh exact-head CI/security is required; no pass is claimed. PR #309 remains Draft/unmerged.
The DOMPurify fix is tracked separately in Draft PR #307 (Monaco 0.58.0 and DOMPurify override 3.5.1). Do not report the base branch security gate as resolved until that remediation is integrated into main and exact-head dependency audit passes.


### Latest exact-head remediation evidence — 2026-12-20

**PR #309 — NEXUS immutable execution-run validation.** Head `491b89ee277e42f17c9d50613975f3d47836aaf7`: API CI run `50656163762` passed all 8 jobs (Python 3.10/3.12 on Ubuntu/Windows, web, MongoDB integration, desktop security and production-smoke script); API Container Build `50656163729` passed. Security Scanning `50656163732` failed only the Web dependency audit because the PR merge ref still resolves DOMPurify <=3.4.18 through Monaco. CodeQL, Python dependency audit, secret scanning and desktop dependency audit passed. The dependency issue is addressed in PR #307, not yet merged into main. PR #309 remains Draft/unmerged.

**PR #307 — release integration.** Head `47428593c33232ddd3fea0059ecea2792eb9559d`: API CI `50648788536` passed all 8 jobs; Security Scanning `50648788657` passed all 5 jobs; Desktop Release `50648788538` passed Windows, Linux and macOS packaging. Release asset publication was skipped. This exact head therefore has successful source CI/security/packaging evidence, but remains Draft/unmerged and does not constitute production deployment or release publication.

**PR #310 — tenant/project authorization input hardening.** Head `2addf83f4589497a42d5a13609f1c9ed8b31ec17`: added canonical bounded validation for organization IDs, project IDs and verified identity issuer/subject values before database authorization queries, with regression tests asserting malformed values are rejected before collection access. PR `https://github.com/helloinnovators1/odeistudio/pull/310` is Draft/open/unmerged. GitHub had not returned PR-triggered workflow runs at the time of this ledger update; a Vercel bot comment confirms the API deployment attempt was blocked by the daily deployment limit. Do not treat either CI or deployment as passed.

**Release / production boundaries remain unchanged.** Do not enable NEXUS write-capable tools, enable training execution, change production identity/secrets/database/traffic, publish releases, or bypass Vercel's daily limit based on these branch results. Require independent review and merge policy; exact-head CI does not equal production acceptance.


### PR #310 workflow start follow-up — 2026-12-20

The exact-head workflows have now materialized for PR #310 head `2addf83f4589497a42d5a13609f1c9ed8b31ec17`:
- API Container Build `50656853838`: running.
- API CI `50656853855`: running; production-smoke-script and desktop-security jobs passed, MongoDB integration, web and four Python matrix jobs were still running at last poll.
- Security Scanning `50656853822`: running; secret scanning and desktop dependency audit passed, Web dependency audit failed on the same DOMPurify <=3.4.18 vulnerability inherited from main, while CodeQL and Python dependency audit were still running.
The earlier note that no PR-triggered workflows had been returned is superseded by this update. No final API test/build conclusion is claimed yet. PR #310 remains Draft/unmerged.


### MCP argument enforcement and tenant-boundary validation refresh — 2026-12-20

**PR #310 — tenant/project access identifiers.** Exact head `2addf83f4589497a42d5a13609f1c9ed8b31ec17`: API CI run `50656853855` passed all 8 jobs, including all four Python 3.10/3.12 Ubuntu/Windows matrices, MongoDB integration, web, desktop security and production-smoke script. API Container Build `50656853838` passed. Security Scanning `50656853822` passed CodeQL, Python dependency audit, secret scanning and desktop dependency audit, but Web dependency audit failed due DOMPurify <=3.4.18 inherited from main. PR remains Draft/open/unmerged; do not call security fully green.

**PR #311 — MCP server-side argument enforcement.** New Draft PR: `https://github.com/helloinnovators1/odeistudio/pull/311`, head `f6b79c01a20c5705f2d94b4d8d9eecbfc347108b`. MCP gateway now preserves optional primitive input-schema properties and validates required/optional arguments before remote `tools/call`: unknown or missing fields, invalid types (including bool-as-int), string/numeric bound violations, enum mismatches, non-finite values and invalid JSON arguments are rejected. Schema bounds are also checked after applying gateway limits. Regression tests assert invalid arguments are never dispatched and optional arguments are accepted. Exact-head workflow runs had not yet appeared at ledger update time; validation is pending. The gateway remains restricted to configured tools explicitly marked read-only; this change does not authorize write tools.

**Research update.** The current evidence base now explicitly emphasizes end-to-end engineering-loop evaluation and secure behavior, not just patch success: Vibe Code Bench v1.1.1 tightened pass criteria to require all substeps (`https://www.vals.ai/benchmarks/vibe-code-v1-1-1`); SWE Atlas covers repository investigation, test writing and refactoring (`https://scale.com/blog/swe-atlas-complete`); the 2026 code-agent security survey highlights MCP, memory and supply-chain attack surfaces (`https://www.sciencedirect.com/science/article/pii/S0950584926002776`); Agent Security League separates functional from security correctness (`https://www.endorlabs.com/research/ai-code-security-benchmark`). ODEI acceptance should therefore include full task completion, negative authorization tests, tool argument validation, supply-chain checks and restart/recovery evidence.


### PR #311 MCP argument validation — exact-head CI follow-up — 2026-12-20

PR #311 `fix/mcp-tool-argument-validation-20261220` remains Draft/open/unmerged. Initial head `f6b79c01a20c5705f2d94b4d8d9eecbfc347108b` produced API Container Build success and production-smoke/MongoDB/web/desktop-security successes, but all four Python lint/test matrix jobs failed on three Ruff findings in `mcp_gateway.py` (import ordering and nested conditionals); the Security Scanning Web dependency audit also failed because the merge ref still contains DOMPurify <=3.4.18 through Monaco. Secret scanning, CodeQL, Python dependency audit and desktop dependency audit passed. The failing matrix jobs did not establish MCP test acceptance.

A follow-up commit `923b20292a1b243e711e901d9a41bce34968a38a` fixes the observed import-order and conditional-style lint findings. New exact-head API CI, container build and security workflows were queued/running at the time of this update; no pass is claimed until they complete. The DOMPurify issue remains separately tracked by Draft PR #307 and is not considered resolved until its dependency remediation is merged and audited on the resulting base. The MCP gateway remains explicitly read-only; no write-capable tools were enabled.


### PR #311 web dependency-audit remediation — 2026-12-20

The exact-head Security Scanning result for the MCP validation correction passed CodeQL, secret scanning, Python dependency audit and desktop dependency audit, but failed the web dependency audit. The audit log identifies `dompurify <=3.4.18` (resolved as `3.4.17`) through `monaco-editor`, with two advisories including high severity. PR #307 already contained a DOMPurify 3.5.1 override, but remains Draft and is not in PR #311's base. To make the MCP PR independently auditable, PR #311 now also pins `dompurify: 3.5.1` in `apps/web/package.json` and its root package-lock override/resolution. These changes are committed on PR #311 at head `fac6ac7c783e5c7eb291ac5ef7d58bca0a44ff78`. New API CI, API Container Build, Security Scanning and Desktop Release workflows were queued for this exact head; results are pending and no security-audit pass is claimed yet. The API CI and container build had passed on the immediately preceding code-only head `923b20292a1b243e711e901d9a41bce34968a38a`. Vercel's GitHub bot reports the deployment limit as `api-deployments-free-per-day`; deployment was not retried or bypassed.


### PR #311 exact-head CI completion and desktop packaging failure — 2026-12-20

PR #311 `fix/mcp-tool-argument-validation-20261220`, exact head `fac6ac7c783e5c7eb291ac5ef7d58bca0a44ff78`, remains Draft/open/unmerged.

- API CI run `50659469233`: all 8 jobs passed — web, Ubuntu/Windows Python 3.10/3.12 matrices, MongoDB integration, desktop security and production smoke script.
- API Container Build run `50659469267`: passed.
- Security Scanning run `50659469257`: all 5 jobs passed — secret scanning, CodeQL Python/TypeScript, Python dependency audit, Web dependency audit and Desktop dependency audit. The explicit DOMPurify 3.5.1 override removed the prior web audit finding on this exact head.
- Desktop Release run `50659469252`: macOS, Windows and Linux packaging all failed in `apps/desktop/scripts/patch-node-gyp.cjs` with `Unsupported node-gyp install.js layout; refusing an unsafe partial patch`. Web typecheck/build succeeded before the patch step. Release asset publication was skipped. Logs were inspected for macOS and Windows; Linux package job also failed and requires its completed log to determine whether the cause is identical.
- Vercel bot again reported `api-deployments-free-per-day`; no retry or quota workaround was attempted.

**Interpretation:** MCP dispatch-boundary argument validation and all API/security checks are green at the exact PR #311 head. Desktop packaging is not green. The current mainline patch script assumes a specific node-gyp install.js layout and fails closed on the installed layout. Related Draft PRs #270 and #298 contain overlapping compatibility approaches, and the large NEXUS integration PR #259 also records a related tar-v8 fix. These are not to be merged independently without reconciling the actual installed node-gyp source and test coverage. Keep #311 Draft until desktop packaging is repaired and exact-head desktop CI passes; keep NEXUS write tools read-only.


### PR #311 desktop failure log review completion — 2026-12-20

Completed inspection of the Linux packaging log for Desktop Release run `50659469252`. It fails with the same `Unsupported node-gyp install.js layout; refusing an unsafe partial patch` exception seen in Windows and macOS. All three platform failures are therefore confirmed at the same patch-script step, not independent native compiler or packaging errors. The web TypeScript/Vite build succeeds before the patch step on macOS and Windows. The PR discussion has been updated with exact-head workflow IDs and the failure evidence (comment `7891752229`).

Do not blindly merge overlapping PRs #270/#298 or copy a speculative compatibility patch. First obtain and inspect the exact installed `node-gyp/lib/install.js` source used by the lockfile on CI, then add fixtures for that exact upstream layout and retain fail-closed behavior for unknown layouts. PR #311 remains Draft until the three platform package jobs pass.


### Desktop packaging remediation — PR #312 (2026-12-20)

PR #311 exact head `fac6ac7c783e5c7eb291ac5ef7d58bca0a44ff78` completed API CI (8/8), API Container Build and Security Scanning (5/5), including the DOMPurify 3.5.1 web dependency audit remediation. Desktop Release failed on Windows, macOS and Linux at `apps/desktop/scripts/patch-node-gyp.cjs` with the fail-closed unsupported-layout error. Web typecheck/Vite build passed before the patch step. PR #311 remains Draft/open/unmerged; do not call desktop release accepted.

Inspection of upstream node-gyp v13.2.0 `lib/install.js` confirmed it already supports tar v8 using `source.iterator({ destroyOnReturn: false })` and `finished(source.resume())`. The configured `node-gyp: ^13.1.0` range can resolve this newer layout. The existing compatibility script incorrectly treated this already-compatible upstream implementation as unknown.

A separate Draft PR #312 was opened: `https://github.com/helloinnovators1/odeistudio/pull/312`, branch `fix/node-gyp-13-2-native-tar8-detection-20261220`, head `bee9562a285492fc40e5a29944c98eae38f3d083`. It recognizes the verified native tar v8 implementation as a safe no-op, preserves the fail-closed rewrite for the older layout, and adds a regression fixture proving the upstream implementation remains unchanged. Exact-head API, security and Windows/macOS/Linux packaging checks are pending. No release or deployment is claimed.


### PR #312 follow-up: dependency audit root cause and correction (2026-12-20)

PR #312 exact-head first pass `bee9562a285492fc40e5a29944c98eae38f3d083` passed all three desktop packaging jobs (Windows/macOS/Linux) and all 8 API CI jobs. CodeQL, secret scanning, Python dependency audit and desktop dependency audit passed. Web dependency audit failed because PR #312 was based directly on `main`, so it did not contain PR #311's DOMPurify 3.5.1 override; its lockfile still resolved DOMPurify 3.4.17 through Monaco.

Corrected PR #312 to be independently safe against the inherited web dependency finding: added `overrides.dompurify=3.5.1` to `apps/web/package.json`, synchronized the root override and exact 3.5.1 package resolution/integrity in `apps/web/package-lock.json`. New head: `c885d717220606fe495d215bae6154a16cbc4842`. New exact-head workflows are pending; do not claim web audit passed until they finish. PR remains Draft/open/unmerged.


### PR #312 exact-head acceptance update — 2026-12-20

PR #312 latest head: `c885d717220606fe495d215bae6154a16cbc4842`.

The initial workflow set for older head `bee9562a285492fc40e5a29944c98eae38f3d083` showed all three desktop packaging jobs passing, but the web dependency audit failed because that earlier checked commit's merged tree still contained DOMPurify 3.4.17. The branch was subsequently updated to include the explicit `dompurify: 3.5.1` override in `apps/web/package.json` and the matching lockfile root override and 3.5.1 package resolution.

Exact latest-head workflow runs:
- API CI `50662765387`: all 8 jobs passed (Ubuntu/Windows Python 3.10/3.12 matrices, MongoDB integration, web, desktop security, production smoke).
- Security Scanning `50662765392`: all 5 jobs passed (CodeQL, secret scanning, Python dependency audit, desktop dependency audit, web dependency audit).
- Desktop Release `50662765374`: Windows, macOS and Linux packaging all passed. GitHub release asset publication was skipped.

PR #312 remains Draft/open/unmerged; this is CI and packaging acceptance evidence, not a published release or production deployment. The earlier failing run is retained in history; use the latest exact-head checks for current branch status.


### Governed NEXUS argument canonicalization hardening — PR #313 (2026-12-20)

Draft PR: `https://github.com/helloinnovators1/odeistudio/pull/313`, branch `fix/governed-tool-reject-nonfinite-json-20261220`, head `21ebd2cf5198cd183c53174cb8503413ba988057`.

Inspection found that Python's JSON encoder permits NaN and Infinity by default. The governed dispatcher accepted non-finite values for number schemas; NaN bypasses ordinary minimum/maximum comparisons. The argument digest also used the permissive JSON encoder, including for nested object/array values.

The change:
- Rejects NaN and positive/negative Infinity at numeric schema validation before approval, audit or handler execution.
- Sets `allow_nan=False` when computing canonical argument digests, rejecting nested non-finite values too.
- Adds regression tests asserting invalid values do not reach the handler or audit sink.

API CI, container build and security scanning were queued when this ledger entry was written. Vercel API deployment status reported the existing free daily build-rate limit; no retry or quota workaround was attempted. PR remains Draft and unmerged; no write tools were enabled.


PR #313 follow-up: its first exact-head security run exposed the same inherited DOMPurify 3.4.17 dependency in the web audit. The branch now also includes the DOMPurify 3.5.1 package override and matching lockfile resolution, as already accepted on PR #312. Updated PR #313 head is `b26ed57cb04e66291adef462afe423d043d67f25`. New exact-head API CI, container build, security scanning and desktop packaging workflows have started; final outcomes are pending. The earlier failed audit is retained as historical evidence and must not be confused with the updated head's result.


### PR #313 exact-head validation and stacked desktop remediation — 2026-12-20

PR #313 latest code head remains `b26ed57cb04e66291adef462afe423d043d67f25`. Exact-head API CI run `50664115261` passed all 8 jobs. Security Scanning run `50664115275` passed all 5 jobs, including the web dependency audit after the DOMPurify 3.5.1 override. API Container Build run `50664115308` passed. Desktop Release run `50664115340` failed on Windows, macOS and Linux at the shared `apps/desktop/scripts/patch-node-gyp.cjs` fail-closed unsupported-layout check; logs confirm the same error on all three platforms.

The failure is inherited from mainline's desktop compatibility script, not from the governed-tool argument change. PR #312 independently contains the verified node-gyp 13.2/tar v8 native-support detection and has green exact-head API CI (8/8), Security Scanning (5/5), and Windows/macOS/Linux packaging. PR #313 has therefore been retargeted onto PR #312's branch `fix/node-gyp-13-2-native-tar8-detection-20261220` so its merge tree includes that desktop fix. The PR remains Draft/open/unmerged. The exact merge-ref workflow set after retargeting must still be observed before acceptance; prior exact-head desktop failure is retained as history. Vercel's bot continues to report `api-deployments-free-per-day`; no quota bypass or retry was attempted.

NEXUS write-capable tools remain disabled. This PR hardens canonical argument validation; it does not complete the approval-to-execution lifecycle.


### PR #252 training-worker exact-head security completion — 2026-12-20

PR #252 `feat/isolated-training-worker-reconciled`, exact head `6bcbd9a62c8c288227acc96f2745adac082f4174`, now has both pull-request workflow runs completed successfully: Training Worker CI run `50653635633` and Security Scanning run `50653635703`. This closes the previously pending CI/security observation for that head. It does not establish production training isolation or execution readiness. The worker capability probe is advisory; training execution remains disabled pending actual container/VM isolation, non-root execution, OS-enforced resource quotas, shared lease fencing, immutable remote artifacts, audit/outbox integration and crash/restart/evaluation acceptance. PR remains Draft/open/unmerged.


### MCP and governed-tool PRs stacked on verified desktop remediation — 2026-12-20

PR #311 (MCP server-side argument validation; head `fac6ac7c783e5c7eb291ac5ef7d58bca0a44ff78`) and PR #313 (governed-tool non-finite argument rejection; head `b26ed57cb04e66291adef462afe423d043d67f25`) both had green exact-head API CI and security scanning, but their Desktop Release runs failed because their original `main` merge trees inherited the old node-gyp patch script. PR #312 independently resolves that verified upstream-layout issue and has green exact-head API CI, security scanning and all three native packaging jobs. To avoid carrying known baseline packaging failures, PRs #311 and #313 were retargeted to PR #312's branch `fix/node-gyp-13-2-native-tar8-detection-20261220`. GitHub now reports both retargeted PRs mergeable. They remain Draft/open/unmerged. New merge-ref workflow results after retargeting must be checked before calling them fully accepted; prior exact-head checks are not silently re-labelled as post-retarget checks.

PR #252 training worker exact-head pull-request workflows also completed successfully: Training Worker CI `50653635633` and Security Scanning `50653635703`. Training execution remains disabled; these checks do not prove production isolation or artifact promotion/recovery.


## 2026-12-20 follow-up — desktop compatibility regression and remediation

- Exact-head PR #313 API CI passed all 8 jobs, including Windows/Ubuntu Python 3.10/3.12, MongoDB integration, web/browser E2E, desktop security and production smoke.
- Exact-head PR #313 Security Scanning passed all 5 jobs, including CodeQL, Python/web/desktop dependency audits and secret scanning.
- Exact-head PR #313 Desktop Release failed on Linux, Windows and macOS at `npm run patch:node-gyp`. The failure was a fail-closed rejection of the installed node-gyp `lib/install.js` source layout; packaging and subsequent tests were skipped.
- Retrieved Linux job log confirms the shared script failure, not a platform compiler failure.
- Follow-up change on PR #312 branch adds package-version detection for node-gyp 13.2.0+ native tar v8 support, retains the older-layout guarded patch, and adds regression coverage for version-based detection. The semver regex escaping was corrected in a subsequent commit.
- Follow-up PR #312 head: `a42e1c0000e148c17839abac0eb2d637ac121f2e`. Exact-head API CI, Desktop Release and Security Scanning are queued/pending; no pass is claimed yet.
- PR #311 and #313 remain Draft and target the PR #312 remediation branch. Their earlier green API/security results do not establish green merge-ref desktop packaging.
- Vercel API deployment remains blocked by the account's `api-deployments-free-per-day` quota. No workaround or repeated deployment attempt was made.


## 2026-12-20 follow-up — repository-index constructor and search flag validation

- PR #312 exact head `a42e1c0000e148c17839abac0eb2d637ac121f2e`: API CI 8/8 passed; desktop packaging passed on Windows, macOS and Linux; security scanning 5/5 passed. GitHub release asset publication was skipped. PR remains Draft/unmerged.
- PR #303 repository-index follow-up adds strict constructor validation for `max_files`, `max_file_bytes`, and `max_total_bytes`; booleans and non-integer values are rejected rather than accepted through Python's bool-is-int relationship.
- PR #303 exact-head follow-up also rejects non-boolean `regex` and `case_sensitive` flags at the index search boundary.
- Regression tests cover booleans, floats, strings, null values and invalid search flags.
- Latest PR #303 head after these changes: `a3e7f4022adf417a65c24a01637d55a55948177b`. No workflow runs were returned at the time of ledger update; exact-head CI and security results remain pending/unverified.
- PR #303 remains Draft/unmerged. Repository indexing is not yet accepted as complete multi-language semantic/symbol retrieval.


## 2026-12-20 follow-up — repository-index exact-head validation completed

PR #303 branch `fix/repository-index-query-bounds-20261220`, exact head `a3e7f4022adf417a65c24a01637d55a55948177b`, has completed all exact-head workflow runs successfully:

- API CI run `50670102173`: all 8 jobs passed — MongoDB transaction integration, Ubuntu and Windows Python 3.10/3.12 lint/test matrices, web tests/build/browser E2E, desktop IPC security and production-smoke compatibility.
- API Container Build run `50670102194`: passed — image build, non-root execution, read-only filesystem/capability restrictions, liveness and fail-closed readiness smoke.
- Security Scanning run `50670102261`: all 5 jobs passed — Python dependency audit, CodeQL Python/TypeScript, desktop dependency audit, secret scanning and web dependency audit.
- Desktop Release run `50670102245`: Linux, macOS and Windows packaging passed; release asset publication was skipped.

PR #303 remains Draft/open/unmerged. GitHub reports it mergeable. This exact-head CI evidence validates the bounded repository-index query-input changes; it does not prove complete semantic/symbol indexing, production deployment or full repository-intelligence acceptance.

## Current release and security posture

- PR #312 exact-head validation remains green at `a42e1c0000e148c17839abac0eb2d637ac121f2e`: API CI 8/8, Security Scanning 5/5 and Windows/macOS/Linux packaging passed. Release asset publication was skipped.
- PR #311 exact head `fac6ac7c783e5c7eb291ac5ef7d58bca0a44ff78`: API CI 8/8, API Container Build and Security Scanning 5/5 passed; Desktop Release failed on all three platforms before PR #312's verified node-gyp compatibility fix was included. PR #311 was retargeted to PR #312's branch; its post-retarget merge-ref acceptance must be checked separately.
- PR #313 exact head `b26ed57cb04e66291adef462afe423d043d67f25`: API CI 8/8, API Container Build and Security Scanning 5/5 passed; Desktop Release failed on all three platforms before PR #312's verified node-gyp compatibility fix was included. PR #313 was retargeted to PR #312's branch; its post-retarget merge-ref acceptance must be checked separately.
- PRs #303, #309, #310, #311, #312 and #313 are still Draft/open/unmerged at the latest metadata check. No source change is treated as merged or deployed based on CI alone.
- Vercel reports `api-deployments-free-per-day`; no quota bypass, paid provisioning or repeated retry was attempted.
- NEXUS write-capable tools and model-training execution remain disabled pending their independent lifecycle/security/recovery acceptance gates.


## 2026-12-20 — Google Fonts global typography requirement

User requirement: the whole ODEI ecosystem should use Google Fonts. PR #314, `feat/global-google-fonts-typography-20261220`, introduces Inter for interface typography and JetBrains Mono for code/data typography. It loads both families once from the shared Vite document head with preconnect and `display=swap`, defines global `--odei-font-sans` / `--odei-font-mono` tokens with system fallbacks, routes the Studio home and existing patch/diff surfaces through the tokens, and adds a Playwright contract test. Design policy is documented in `docs/DESIGN_SYSTEM_TYPOGRAPHY.md` on the PR branch.

Coverage is currently the shared web application and Electron-hosted web renderer. Independently hosted frontends and native-only surfaces have not yet been fully audited or updated; do not claim ecosystem-wide universal coverage until that checklist is complete. Visual offline/font-blocked acceptance remains required.

PR #314 is Draft/open/unmerged. Its initial merge-ref security audit failed because main still resolved DOMPurify <=3.4.18, and macOS/Linux packaging failed at the known node-gyp 13.2 / tar v8 compatibility patch. PR #314 has been retargeted to PR #312's verified desktop-remediation branch, but post-retarget merge-ref checks must be confirmed before treating the failures as resolved. The deployment bot also reported the existing Vercel `api-deployments-free-per-day` quota; no deployment bypass was attempted.

## 2026-12-20 — dependency-audit remediation on NEXUS/auth PRs

PR #309 and PR #310 previously had all API/MongoDB/web/desktop-security checks pass but failed Web dependency audit because the main branch inherited DOMPurify <=3.4.18 through Monaco. Both branches now carry the verified DOMPurify 3.5.1 override and corresponding lockfile resolution copied from the already validated PR #312 branch. Their new exact-head workflows are queued; no passing result is claimed yet. Both PRs were retargeted to PR #312's verified desktop-remediation base to avoid repeating the known node-gyp packaging failure. Post-retarget merge-ref validation remains required.

PR #311 and #313 were already retargeted to PR #312's desktop-remediation branch. Their original exact-head API and security checks passed, but their original desktop packaging failures predated the PR #312 fix. Post-retarget merge-ref acceptance is still required.


## 2026-12-20 — packaging compatibility propagation and latest check state

The version-aware node-gyp 13.2+ / tar v8 compatibility script from PR #312 was explicitly propagated to the heads of PRs #309, #310, #311, #313 and #314 after their retargeted packaging jobs still resolved the older branch-side script. This is a deliberate fix to the actual merge-tree conflict: retargeting alone did not ensure the updated compatibility script won the merge. Exact-head workflows have been re-triggered for #311 and #313 and are queued/in progress; #309 and #310 currently show only their container build workflow queued after the script commits, so complete API/security/desktop exact-head validation must still be confirmed. PR #314's latest head includes the typography test, global font tokens, DOMPurify override/lockfile and the version-aware node-gyp script; its latest check-run set has not yet populated. Do not claim these latest heads pass until the checks complete.

The original PR #314 web dependency audit failure was confirmed by job logs as DOMPurify <=3.4.18 inherited through Monaco. The original PR #314 Linux/macOS packaging failure was confirmed as the pre-remediation node-gyp install.js layout guard. The branch now includes the audited DOMPurify override and node-gyp compatibility script, but these latest changes need fresh checks.


## 2026-12-20 continued parallel work — typography and lifecycle follow-up

### Global Google Fonts requirement

The user's ecosystem-wide typography requirement is now explicit: every ODEI Studio product surface should use Google Fonts. PR #314 `Establish global Google Fonts typography system` is Draft/open/unmerged. Its latest head is `7f2f58982d7573b4b7066c4375ac5abaa028234f`. The shared web document loads Inter and JetBrains Mono, exposes `--odei-font-sans` and `--odei-font-mono`, and documents fallback/offline behavior and adoption requirements. This covers shared web-rendered modules and the Electron-hosted web renderer. Independent frontends and native-only surfaces still require audit/adoption. Universal coverage must not be claimed until those surfaces are verified.

PR #314 also contains the DOMPurify 3.5.1 override and version-aware node-gyp compatibility patch. Latest exact-head workflows observed: API CI run `50671938224` pending/no jobs returned; Security Scanning run `50671938219` queued. No exact-head green result is recorded yet. Vercel bot again reported `api-deployments-free-per-day`; deployment quota was not bypassed.

### Fresh validation of parallel remediation branches

- PR #309 latest head `b50d2e8d11c9d3ca6d4dc13cd3e105b83be077d3`: API Container Build run `50671905570` passed; API CI `50671905551` pending; Security Scanning `50671905755` queued.
- PR #310 latest head `f71cecbde4ad03c3fc3f07a0cfd149ac4b622c83`: API CI `50671912170` pending; API Container Build `50671912248` queued/in progress; Security Scanning `50671912295` pending.
- PR #311 latest head `857bc51552dae84d203c09c2e6bc294393529363`: API Container Build `50671914655` passed; API CI `50671914651` in progress (web and production-smoke jobs passed; Python matrices, MongoDB and desktop-security jobs queued); Security Scanning `50671914649` in progress (secret scan and desktop dependency audit passed; CodeQL passed; Python and web dependency audits in progress).
- PR #313 latest head `0c315aa8a5936abbf7388dec9fd3facd0722a77e`: API Container Build `50671918908` passed; API CI `50671918855` in progress (desktop-security passed; remaining jobs queued); Security Scanning `50671918987` in progress (web dependency audit passed, CodeQL in progress, other audits queued).
- PR #308 exact head `f0b2686b2db96e6d67a31647d33dbaa2e7dbf313`: API CI, API Container Build and Security Scanning passed. This is a request-abort cleanup fix, not full lifecycle acceptance.
- PR #301 exact head `8fd956f85891fec9b4a7d86c3608ef354b210a3f`: API CI, API Container Build, Security Scanning and Windows/macOS/Linux packaging passed; release asset publication skipped. Native-device and full Companion crash/restart acceptance remain outstanding.
- PR #296 exact head `09c121241db3e25346882294032bdff601989900`: API CI, API Container Build and Security Scanning passed. The PR remains Draft and does not by itself establish complete approval-to-write acceptance.

All PRs above remain Draft/open/unmerged at this update. Do not infer merge or deployment from green checks. NEXUS write tools remain disabled until the full authenticated approval-to-execution and recovery suite passes. Training execution remains disabled pending isolation/resource/evaluation acceptance.

### Typography follow-through still required

Audit independent frontend bundles and native-only UI for font-family declarations and add the shared Inter/JetBrains Mono mapping where applicable. Add browser checks for successful font loading, fallback rendering when Google Fonts is blocked, and no competing hard-coded font stacks. Do not make startup dependent on third-party font availability.


## 2026-12-20 typography follow-through and latest exact-head checks

### PR #315 — close remaining technical-font token gaps
PR #315: https://github.com/helloinnovators1/odeistudio/pull/315
- Base: PR #314 Google Fonts branch; latest head `f48f8f16d3f472ec5aad371abb4bf7be2ac46b03`.
- Replaced the remaining hard-coded monospace stacks in NEXUS plan output, patch previews, execution artifacts, MAC text areas and IDE terminal surfaces with the shared `var(--odei-font-mono)` token.
- Added a Playwright regression test that blocks Google Fonts endpoints and verifies the Studio shell remains visible and the shared typography/fallback tokens remain defined.
- CSS/HTML audit of the PR #314 tree found five web stylesheet/HTML files. The non-token hard-coded font stacks identified were technical monospace declarations in `nexus-chat-panel.css` and `styles.css`; these are addressed in PR #315. No other independent web HTML/CSS frontend entry point was present in that tree. Native-only surfaces still need separate platform review.
- PR #315 is Draft/open/unmerged. API CI run `50672402892` and Security Scanning `50672402874` are queued; no pass is claimed yet.

### Current exact-head workflow refresh
- PR #309 head `b50d2e8d11c9d3ca6d4dc13cd3e105b83be077d3`: container build `50671905570` passed; API CI `50671905551` and Security `50671905755` queued.
- PR #310 head `f71cecbde4ad03c3fc3f07a0cfd149ac4b622c83`: container build `50671912248` passed; API CI `50671912170` pending; Security `50671912295` queued.
- PR #311 head `857bc51552dae84d203c09c2e6bc294393529363`: container build `50671914655` passed; Security `50671914649` passed 5/5; API CI `50671914651` in progress.
- PR #313 head `0c315aa8a5936abbf7388dec9fd3facd0722a77e`: container build `50671918908` passed; API CI `50671918855` and Security `50671918987` queued.
- PR #314 head `7f2f58982d7573b4b7066c4375ac5abaa028234f`: API CI `50671938224` and Security `50671938219` queued.
- PR #315 head `f48f8f16d3f472ec5aad371abb4bf7be2ac46b03`: API CI `50672402892` and Security `50672402874` queued.

These are exact-head workflow observations. Queued/pending is not a pass. All PRs remain Draft/open/unmerged. Vercel deployment attempts continue to report the daily deployment limit; no quota workaround, deployment, traffic switch or production DB mutation was performed.

### Cross-ecosystem Google Fonts policy reaffirmed
- UI typography: Inter.
- Code, terminal, diff, hashes and technical output: JetBrains Mono.
- Both families load once from Google Fonts in the shared web document with preconnect and `display=swap`, backed by local system fallbacks.
- Every web-rendered ODEI module must consume the shared CSS tokens; do not add local font-family stacks or duplicate downloads.
- Electron web renderer inherits the shared system. Native-only interfaces and future independent frontends must explicitly adopt the same role mapping before being declared compliant.
- Offline fallback and font-token usage are now covered by PR #315 regression changes, pending exact-head CI.


### Workflow progress update — exact-head jobs have started
A subsequent job-level poll confirmed that several earlier pending workflows are now creating and executing jobs. This is not a final green status:
- PR #309 API CI: web, Windows Python 3.12 and production smoke passed; Windows Python 3.10 in progress; MongoDB, Ubuntu matrices and desktop security queued. Security: web audit passed; secret/Python/CodeQL/desktop audits queued.
- PR #310 API CI and Security jobs are now created and queued; container build passed.
- PR #311 API CI: web, production smoke, Ubuntu Python 3.10/3.12, MongoDB, desktop security and Windows Python 3.12 passed; Windows Python 3.10 in progress. Security run completed 5/5 passed; container build passed.
- PR #313 API CI: desktop security, MongoDB, production smoke, Windows Python 3.10/3.12 and Ubuntu Python 3.10 passed; Ubuntu Python 3.12 and web queued. Security: web audit, CodeQL and desktop audit passed; Python dependency and secret scans queued. Container build passed.
- PR #314 API CI: MongoDB and Windows Python 3.10 in progress; Windows Python 3.12 passed; other jobs queued. Security: secret scan passed; remaining audits queued.
- PR #315 API CI and Security workflows have created all expected jobs; all are queued at this observation.

Do not report these PRs as passed until every required job and workflow concludes successfully on the exact head SHA. The scheduling issue is improving on some runs, but remains an active monitoring concern.


## 2026-12-20 exact-head validation refresh — 12:29 local

### Completed checks on open Draft PRs
The following exact PR heads were re-polled. These are CI/security results only; none of the PRs is merged or production accepted by this update.

| PR | Head | Exact-head result |
|---:|---|---|
| #309 | `b50d2e8d11c9d3ca6d4dc13cd3e105b83be077d3` | API CI 8/8 passed; Security Scanning 5/5 passed; API Container Build passed. |
| #310 | `f71cecbde4ad03c3fc3f07a0cfd149ac4b622c83` | API CI 8/8 passed; Security Scanning 5/5 passed; API Container Build passed. |
| #311 | `857bc51552dae84d203c09c2e6bc294393529363` | API CI 8/8 passed; Security Scanning 5/5 passed; API Container Build passed. |
| #312 | `a42e1c0000e148c17839abac0eb2d637ac121f2e` | API CI 8/8 passed; Security Scanning 5/5 passed; Windows/macOS/Linux packaging passed; release asset publication skipped. |
| #313 | `0c315aa8a5936abbf7388dec9fd3facd0722a77e` | API CI 8/8 passed; Security Scanning 5/5 passed; API Container Build passed. |
| #314 | `7f2f58982d7573b4b7066c4375ac5abaa028234f` | API CI 8/8 passed; Security Scanning 5/5 passed. |
| #315 | `f48f8f16d3f472ec5aad371abb4bf7be2ac46b03` | API CI 8/8 passed; Security Scanning 5/5 passed. |
| #308 | `f0b2686b2db96e6d67a31647d33dbaa2e7dbf313` | API CI 8/8 passed; Security Scanning 5/5 passed; API Container Build passed. |
| #301 | `8fd956f85891fec9b4a7d86c3608ef354b210a3f` | API CI 8/8 passed; Security Scanning 5/5 passed; API Container Build passed; Windows/macOS/Linux packaging passed; release asset publication skipped. |
| #264 | `8746ef07681ad2f4a03798fdb97b2cc60a21837b` | API CI 8/8 passed; Security Scanning 5/5 passed; API Container Build passed; Windows/macOS/Linux packaging passed; release asset publication skipped. |
| #252 | `6bcbd9a62c8c288227acc96f2745adac082f4174` | Isolated Training Worker CI passed; Security Scanning 5/5 passed. |

### Google Fonts coverage audit
The PR #315 branch was inspected across every tracked web UI TSX/JSX entry and all web CSS stylesheets. No additional inline font-family declarations or independent web UI entry point were found outside the shared typography system. The Electron desktop package embeds the same `apps/web/dist` renderer, so it inherits the shared Inter/JetBrains Mono tokens rather than maintaining a second renderer stylesheet. Native-only UI beyond that embedded renderer remains subject to platform-specific acceptance; do not claim universal native coverage without a concrete native UI surface audit.

The shared typography policy remains: Inter for interface text; JetBrains Mono for code, terminal, diff, hashes and technical output; centralized CSS tokens; Google Fonts preconnect and `display=swap`; system fallbacks so blocked/offline font delivery does not prevent the UI from rendering. PR #314 and #315 remain Draft/unmerged.

### Safety and release boundaries unchanged
- NEXUS write-capable tools remain disabled until the complete authenticated approval-to-execution lifecycle, exact binding, atomic one-use approval, lease fencing, restart recovery, independent result verification and security tests pass.
- Model training execution remains disabled. Green worker CI validates worker code and tests, not OS-enforced isolation/resource quotas, production compute, durable artifact retention or model promotion/rollback.
- MAC green CI validates source and package workflows, not connected production provider credentials, a real deployment, DNS/TLS, provider health or rollback acceptance.
- Vercel deployment quota remains a hard constraint. No quota bypass, paid upgrade, production traffic switch or production database mutation was performed.
- All referenced PRs remain Draft/open/unmerged; independent review and branch-protection requirements remain outstanding.


### Documentation merge-ref blocker and integrated candidate refresh

- PR #305's latest merge-ref Security Scanning run `50676229520` failed the Web dependency audit. The retrieved job log identifies DOMPurify `<=3.4.18` inherited through Monaco on the `main` merge base; this is not a Markdown-content failure. Secret scanning passed; other security jobs were still in progress at the latest poll. Desktop Release jobs were still in progress at the latest poll. Do not claim the PR #305 merge ref is green.
- PR #307 already integrates the focused DOMPurify 3.5.1 and node-gyp compatibility remediation with the global ledger. To avoid losing the new exact-head and Google Fonts audit evidence, the latest canonical ledger from PR #305 was copied into PR #307's integration branch. New PR #307 head: `cfdb537899576394382225b7dd60b33ab161f3ae`. No workflow runs had been returned for this new head at the first poll; fresh exact-head CI/security/desktop checks are required.
- PR #305 remains the documentation source branch; PR #307 remains the integration candidate. Neither is merged. Do not transfer passing checks between PR heads or assume the integration branch is green before its own checks complete.

## 2026-12-20 supplemental research — trustworthy lifecycle evidence and release-risk analysis

### Additional research directions

- **Lifecycle trustworthiness:** Wang et al., *Trustworthiness of Coding Agents: A Software Development Lifecycle-Oriented Survey* (December 7, 2026; 344 primary studies) organizes coding-agent trust across requirements/intent, architecture/design, implementation, verification/testing and iteration. ODEI should require stage-specific evidence instead of treating a successful code change as proof of end-to-end trustworthy autonomy. https://arcxiv.org/abs/2612.11858
- **Verifier false-pass calibration:** *A Survey of Software Engineering Agent Benchmarks* (November 30, 2026 preprint; not peer reviewed) surveys 275 benchmark tracks and reports that only 12 disclose false-pass rates. ODEI's agent evaluation should include negative controls, false-acceptance sampling, independent oracle checks and verifier provenance—not just pass rates. https://www.preprints.org/manuscript/202611.3099
- **Production-context change risk:** Roblox's December 14, 2026 AI code-review engineering report and AWS Ops Agent risk-analysis material describe risk signals informed by repository or production context. ODEI should feed MAC's release assessment with dependency/service topology, IAM scope, data-flow and observability context, while preserving human approval for high-impact changes. These are vendor case studies, not independent comparative benchmarks. https://about.roblox.com/newsroom/2026/12/how-roblox-uses-ai-to-review-30000-code-changes-a-week https://appdevelopermagazine.com/aws-ops-agent-risk-analysis-now-generally-available/
- **Evaluation comparability:** Coding-agent surveys distinguish interaction model, architecture, deployment, orchestration and human oversight; benchmark scores are not directly comparable across different task sets and harnesses. ODEI should publish fixed task fixtures, model/tool versions, time/token budgets and verifier versions for each evaluation. https://link.springer.com/article/10.1007/s41019-026-00371-9

### Concrete implementation backlog additions

1. NEXUS lifecycle evidence matrix: requirement acceptance, plan/dependency evidence, authorization, exact tool/argument digest, independent verification, bounded repair history and interruption/recovery record.
2. CI verifier calibration: known-bad patch fixtures, deliberately broken tests, negative controls, false-pass sampling and independent oracle checks.
3. MAC pre-deployment context checks: dependency/service topology, identity/IAM scopes, observability compatibility, data-flow readiness and isolated verification environment.
4. Agent benchmark manifest: model and prompt version, tool registry version, fixture, budget, verifier version, number of runs, pass/fail, false-pass estimate and evidence links.
5. Separate supervised and autonomous acceptance suites; do not combine their scores into a single headline.

### Latest release-remediation state

- PR #307 latest checked head `e8292f8103fdedbb6260d1839f5421d836ef25f0`: Security Scanning 5/5 passed. API CI: Python/Linux, MongoDB, smoke and desktop-security jobs passed; web E2E job failed while installing Playwright system dependencies because the Microsoft Ubuntu package repository returned HTTP 403; Windows Python 3.10 and desktop packaging jobs were still running at the latest poll. This is an infrastructure/download failure, not evidence that the web tests passed or that application code failed. Re-run the failed web job only after the workflow completes; preserve its failure until retry evidence exists.
- PR #305 latest head `88be97eeae768d614d83241c0d7d75006d141e55` includes the focused DOMPurify 3.5.1 and node-gyp layout compatibility files copied from the integrated remediation branch. Its API CI and Security Scanning runs were pending/queued at the latest poll; Desktop Release was queued. Require fresh exact-head results.
- All relevant changes remain Draft/open/unmerged. No production deployment or Vercel quota bypass was performed.

### NEXUS security boundary confirmed by source inspection

The current Agent inspection loop registers workspace inspection/read and patch-proposal tools only; those definitions are explicitly not approval-gated because they do not apply workspace writes. MCP tools are registered as read-only. The separate execution API has capability checks and repository-merge approval/atomic-consumption controls. The missing acceptance is the complete, authenticated, in-loop approval-to-write path with exact tool/argument binding and independently verified result. Therefore, do not enable workspace-write tools in the inspection registry or infer that the separate merge-approval endpoint completes the Agent model-tool loop. Existing encrypted continuation state, actor/project scoping, safe checkpoint recovery, lease fencing and one-use approval foundations remain valuable partial implementation, but end-to-end lifecycle acceptance is still outstanding.
## 2026-12-20 NEXUS Agent capability allowlist hardening

- PR #316 (`fix/nexus-explicit-tool-capability-allowlist-20261220`) replaces the implicit default `workspace.read` capability with an explicit map for the three attached-excerpt read tools and the review-only patch proposal tool. Unknown future tools are skipped and logged rather than silently registered in the model-facing catalogue.
- Follow-up hardening rejects non-string tool names before set membership checks. This prevents malformed list/dict names from raising an unhandled `TypeError` and preserves fail-closed behavior. Regression tests cover list and dict names in addition to write, shell, delete, unknown, MCP-unreviewed and null names.
- Latest PR #316 head: `c203eca4f17243d9e22e3abe73946633becb3ce5`. The preceding head `7017e3231005c9b1f56cc83efcf9face35fb183c` passed API CI 8/8, API Container Build and Security Scanning 5/5. Fresh exact-head API CI, container and security runs for the follow-up commit are queued (`50677658630`, `50677658643`, `50677658681`); do not transfer the prior green result to the new head.
- This is capability-registration hardening, not the complete approval-to-write lifecycle. No write-capable tools are enabled. PR #316 remains Draft/open/unmerged pending exact-head checks and independent review.

## 2026-12-20 release integration workflow status refresh

- PR #305 head `0de02660dcca727e76f1d4595ebb444c808cd9b1`: API CI queued; Security Scanning in progress; Desktop Release in progress at the last poll.
- PR #307 head `298312d888486d8e2c842626356a6b33250d6c6f`: API CI queued; Security Scanning queued; Desktop Release in progress at the last poll.
- Do not call either combined branch release-ready until every required exact-head workflow completes successfully and review gates pass.

## 2026-12-20 MAD telemetry and incident input hardening

- PR #317 (fix/mad-telemetry-malformed-inputs-20261220) rejects non-string worker heartbeat statuses, alert severities and incident transition actions before enum membership checks. This prevents malformed JSON values such as arrays and objects from escaping the service's intended validation errors as unhandled TypeError exceptions.
- Regression tests cover arrays, objects, integers and null values at all three boundaries.
- PR #317 latest head: fc927e9afb21f1b8c259aa66f10fd74b688ec6bb; exact-head workflow discovery returned no runs at the time of this ledger update. No CI pass is claimed. Keep the PR Draft pending exact-head API, container and security checks and independent review.
- This is MAD input-validation hardening, not live telemetry or production monitoring acceptance. It does not alter production configuration, incidents, credentials or deployment state.


### PR #317 exact-head validation follow-up

- API CI run `50678103096` has desktop-security passed; Python/Linux/Windows, MongoDB integration and web jobs were in progress, with production smoke queued at the latest poll.
- API Container Build run `50678103024` was in progress.
- Security Scanning run `50678103013`: secret scanning and desktop dependency audit passed; Python dependency audit and CodeQL were in progress. Web dependency audit failed because main resolves Monaco's DOMPurify dependency to `<=3.4.18` (high severity advisories GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j). The audit recommends a breaking Monaco downgrade if using `npm audit fix --force`; do not apply that. The DOMPurify 3.5.1 override is separately implemented in PR #307 and should be integrated through the coordinated release-remediation path, then this PR's checks rerun on a merge base containing that fix.
- PR #317 remains Draft and unmerged. No full CI or security pass is claimed.


## 2026-12-20 MAC deployment worker configuration hardening

- PR #318 (fix/mac-worker-configuration-bounds-20261220) validates worker lease duration (15-3600 seconds), retry limit (1-20), and operation timeout types/ranges, explicitly rejecting booleans as integers.
- Provider adapter registries must be mappings with normalized provider identifiers and adapters exposing callable deploy and verify methods. Invalid registrations now fail at worker startup rather than during a deployment attempt.
- Regression tests cover invalid numeric bounds, booleans, non-mapping registries, invalid provider names and incomplete adapters.
- PR #318 latest head: 60bc325aa2fd88518bbbc422a3c483edd796de7d. Workflow discovery had not returned runs at ledger update time; no CI pass is claimed. PR remains Draft pending exact-head checks and independent review.
- PR #317 exact-head API CI and API container build passed. Security Scanning remains in progress; its web dependency audit failed because the main branch dependency tree resolves a vulnerable DOMPurify version through Monaco. The DOMPurify override is tracked in PR #307 and must be validated on the integrated head. PR #317 remains Draft.


## 2026-12-20 ODID trusted endpoint validation hardening

- PR #319 (fix/odid-trusted-endpoint-validation-20261220) adds strict validation for identity issuer and JWKS endpoint URLs: exact HTTPS URLs only, rejecting URL userinfo, query strings, fragments, malformed ports and surrounding whitespace.
- Access-token verification now rejects empty or whitespace-padded audience configuration rather than silently using it.
- Added regression tests for unsafe issuer/JWKS URLs and malformed audience values. This is configuration hardening only; production ODID issuer/client/audience/JWKS configuration remains unprovisioned and ODID is not enabled in production.
- Latest PR #319 head: 15f462800573ca826f81af979cda2305bbb60295. Workflow discovery had not returned exact-head runs at ledger update time; no CI pass is claimed. PR remains Draft.

## Current validation snapshot

- PR #316 exact-head API CI, API container build and Security Scanning passed at the recorded head.
- PR #317 exact-head API CI and API container build passed; Security Scanning failed due the inherited web dependency audit finding. Do not use the breaking Monaco downgrade suggested by `npm audit fix --force`; validate the DOMPurify override integration from PR #307 instead.
- PR #318 exact-head API CI, API container build and Security Scanning were queued at the last poll; no pass is claimed.
- PR #319 exact-head workflow runs had not yet appeared at the last poll; no pass is claimed.
- PR #305 ledger workflow runs are pending/queued on the latest recorded ledger commit; no pass is claimed.


## 2026-12-20 NEXUS parallel worker configuration hardening

- PR #320 (fix/parallel-worker-strict-config-types-20261220) rejects boolean, float and string values for integer lease, heartbeat and retry settings; validates worker identifiers at startup; and rejects boolean, non-finite and out-of-range supervisor idle intervals.
- Added regression tests for malformed worker configuration and invalid idle intervals.
- Latest PR #320 head: 4386ce3b102144e4af5c1269b5efb35b84374ce4. Workflow discovery had not returned exact-head runs at the last poll; no CI pass is claimed. PR remains Draft.
- PR #318 API container build passed; API CI was in progress and Security Scanning remained queued at the last poll.
- PR #319 API container build passed; API CI and Security Scanning remained queued at the last poll.



## 2026-12-20 NEXUS parallel-job canonical checkpoint validation

- PR #320 now also rejects NaN and positive/negative infinity in durable parallel-job checkpoints before canonical JSON hashing; added regression tests for all three non-finite values.
- Latest PR #320 head: bddf533bc57fa79525735922992279fc93d75973. Exact-head workflow discovery had not returned CI runs at the last poll. PR remains Draft/open/unmerged.
- Vercel bot reported the deployment quota is exhausted (more than 100 API deployments/day; retry after 24 hours). No quota bypass or additional deployment attempts were made. This is a deployment gate, not a GitHub CI result.
- PR #318 API container build passed; API CI remained in progress and Security Scanning queued at the last poll.
- PR #319 API container build passed; API CI and Security Scanning queued at the last poll.


## 2026-12-20 NEXUS standalone execution worker hardening

- PR #321 (fix/execution-worker-supervisor-input-validation-20261220) validates bounded worker identifiers at construction and rejects boolean, non-finite, non-numeric and out-of-range supervisor idle intervals before the worker loop starts.
- Added regression tests for malformed worker identifiers and invalid idle intervals. Latest PR #321 head: 92ba89e2f417262deda99a4036b7fb63004c9112. API CI, container build and security scanning were queued at last check; no pass is claimed.

## Latest validation follow-up

- PR #318 initially failed API CI lint due Ruff TRY004 exception-type rules and failed security scanning due the web dependency audit. Corrected provider registry type errors to TypeError and aligned regression expectations in follow-up commits; latest head is 57287ecbdafd4a6a1ec221a8c52a4adb8d6c2096. New exact-head workflows had not yet appeared at last poll.
- PR #319 API container build passed; API CI was queued and Security Scanning failed on the web dependency audit. The web dependency issue remains unresolved pending the integrated DOMPurify remediation.
- PR #320 API CI, API container build and Security Scanning remained pending at the last poll.
- PR #321 exact-head API CI, container build and security scanning were queued at the last poll.


## 2026-12-20 Repository intelligence embedding validation

- PR #322 (fix/repository-embedding-vector-finite-validation-20261220) validates existing and newly generated embedding vectors for exact 1536-dimensional shape, numeric non-boolean components, and finite values.
- Malformed provider vectors are rejected before persistence. Invalid stored vectors are not reused during incremental indexing. Regression tests cover NaN, positive/negative infinity, booleans, strings, null and wrong dimensions.
- Latest PR #322 head: 4b51fbe5bbf6cde7b8eeae66bfcf8bd06f4c8228. No exact-head workflow runs were returned at the last poll; validation is pending and no pass is claimed.

## Exact-head workflow snapshot (latest poll)

- PR #321 head 92ba89e2f417262deda99a4036b7fb63004c9112: API Container Build passed; API CI and Security Scanning queued.
- PR #318 head 57287ecbdafd4a6a1ec221a8c52a4adb8d6c2096: API CI, API Container Build and Security Scanning pending.
- PR #319 head 15f462800573ca826f81af979cda2305bbb60295: API CI passed, API Container Build passed, Security Scanning failed due the unresolved web dependency audit.
- PR #320 head bddf533bc57fa79525735922992279fc93d75973: API CI, API Container Build and Security Scanning pending.
- PR #322 head 4b51fbe5bbf6cde7b8eeae66bfcf8bd06f4c8228: workflow runs not yet returned by GitHub at last poll.
- All PRs remain Draft/open/unmerged. These results are source/CI evidence only and do not establish production acceptance.


## Security audit diagnosis — ODID PR #319

- Inspected the failed Web dependency audit job on PR #319. CodeQL Python/TypeScript, Desktop dependency audit, Python dependency audit and Secret scanning all passed; only the Web dependency audit failed.
- The audit reports DOMPurify <=3.4.18 transitively through Monaco Editor, with GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j. The proposed npm force fix would downgrade Monaco to 0.53.0 and is not an acceptable remediation.
- Keep the compatible DOMPurify 3.5.1 override remediation in the integrated release-fix PR #307; validate that dependency tree on the integrated branch rather than weakening or bypassing the audit.

## Latest workflow refresh

- PR #322 now has API CI, API Container Build and Security Scanning queued on head 4b51fbe5bbf6cde7b8eeae66bfcf8bd06f4c8228.
- PR #321 API Container Build passed; API CI and Security Scanning queued on head 92ba89e2f417262deda99a4036b7fb63004c9112.
- PR #318 API CI, API Container Build and Security Scanning remain pending/queued on head 57287ecbdafd4a6a1ec221a8c52a4adb8d6c2096.
- PR #320 API CI, API Container Build and Security Scanning remain pending/queued on head bddf533bc57fa79525735922992279fc93d75973.


## 2026-12-20 Retrieval benchmark validation

- PR #323 (fix/retrieval-benchmark-document-id-validation-20261220) validates benchmark retrieval result document identifiers: explicit IDs must be non-empty bounded strings, fallback paths are trimmed and bounded, and non-callable search callbacks are rejected with RetrievalBenchmarkError.
- Regression tests cover non-string, whitespace-only and oversized document IDs, blank/oversized paths and non-callable callbacks.
- Latest PR #323 head: c5169d426bf783ac5b0874b2e4c37bbf18643eed. GitHub had not returned exact-head workflow runs at the last poll; validation remains pending.

## Workflow refresh

- PR #322 head 4b51fbe5bbf6cde7b8eeae66bfcf8bd06f4c8228: API CI, API Container Build and Security Scanning remained queued at the latest poll.
- PR #321 head 92ba89e2f417262deda99a4036b7fb63004c9112: API Container Build passed; API CI and Security Scanning remained queued.
- PR #318 head 57287ecbdafd4a6a1ec221a8c52a4adb8d6c2096: API CI, API Container Build and Security Scanning remained pending/queued.
- PR #323 had no workflow records returned at the latest poll.
- Do not interpret queued/pending as passed. PRs remain Draft/open/unmerged.


## 2026-12-20 MAD alert validation

- PR #324 (fix/mad-alert-metric-schema-validation-20261220) adds strict runtime validation to MAD alert evaluation. It rejects malformed aggregate metric objects, non-string worker states, boolean/negative/non-integer counters, and invalid timestamp field types before alert derivation.
- Regression tests cover malformed shapes and values. Latest head: 195067766be8c8c852939930f982399afc692c1a. No exact-head workflow records were returned at the latest poll; validation remains pending.

## Latest workflow observations

- PR #323 head c5169d426bf783ac5b0874b2e4c37bbf18643eed: API Container Build passed; API CI and Security Scanning queued.
- PR #322 head 4b51fbe5bbf6cde7b8eeae66bfcf8bd06f4c8228: API Container Build passed; API CI and Security Scanning queued.
- PR #321 head 92ba89e2f417262deda99a4036b7fb63004c9112: API Container Build passed; API CI queued; Security Scanning failed only in Web dependency audit because of the known Monaco → vulnerable DOMPurify dependency. Desktop dependency audit, Python dependency audit, CodeQL Python/TypeScript and Secret scanning passed.
- PR #318 head 57287ecbdafd4a6a1ec221a8c52a4adb8d6c2096: API Container Build passed; API CI queued; Security Scanning pending.
- PRs remain Draft/open/unmerged. Do not describe queued or pending checks as passed.


## 2026-12-20 MAC deployment attempt binding validation

- PR #325 (fix/mac-deployment-attempt-binding-validation-20261220) validates claimed deployment attempt ID, environment, provider, worker identity, positive integer revision and bounded stable idempotency key without coercion.
- Malformed environment records, revision collections and configuration mappings are rejected before provider deploy.
- Regression tests assert malformed attempt fields never reach provider deployment.
- Latest head: aee97f12cab76b2446b89908b1cc098b89f2c089. API CI, container build and security scanning were queued at latest poll.

## NEXUS execution worker lint follow-up

- PR #321 received a follow-up commit 95ff9d736b38bfe08b6be52fd241bc196df98e39 sorting standard-library imports in apps/api/odei_api/execution_worker.py after exact-head API CI identified a Ruff import-order failure.
- Workflow records for the new head had not appeared at latest poll; rerun status remains unverified.

## Latest CI refresh

- PR #323 head c5169d426bf783ac5b0874b2e4c37bbf18643eed: API Container Build passed; API CI was in progress and Security Scanning queued at latest poll.
- PR #324 head 195067766be8c8c852939930f982399afc692c1a: API CI and Security Scanning queued; API Container Build in progress.
- PR #325 head aee97f12cab76b2446b89908b1cc098b89f2c089: API CI, API Container Build and Security Scanning queued.
- PR #322 head 4b51fbe5bbf6cde7b8eeae66bfcf8bd06f4c8228: API CI passed, container passed, Security Scanning failed in Web dependency audit only (Monaco → vulnerable DOMPurify).
- PR #321 prior head 92ba89e2f417262deda99a4036b7fb63004c9112: API CI failed Ruff import sorting in execution_worker.py; follow-up commit above fixes that specific issue. Security Scanning also failed Web dependency audit due the shared Monaco → DOMPurify issue.
- All PRs remain Draft/open/unmerged. Queued, pending and in-progress checks are not passes.


## 2026-12-20 latest exact-head validation and parallel module work

### PR #326 — workspace snapshot retention worker configuration
- New Draft PR: https://github.com/helloinnovators1/odeistudio/pull/326
- Branch: `fix/workspace-snapshot-retention-strict-config-20261220`
- Head: `f88cfa16150747bea15e39d804eb49799c92312e`
- Strictly validates finite interval values, rejecting booleans, strings, null, NaN, infinities, zero, negative and overlong schedules; batch size must be a real integer in [1, 1000], rejecting booleans and floats.
- Validates that the snapshot store exposes callable `delete_expired` before starting. Added regression tests for malformed values and store objects.
- Exact-head workflow discovery returned no runs yet; CI is unverified, not passed. PR remains Draft/unmerged.

### Exact-head workflow refresh
- PR #321 head `95ff9d736b38bfe08b6be52fd241bc196df98e39`: API CI, API Container Build and Security Scanning are queued. The prior Ruff import-order defect has a source fix; exact-head validation has not completed.
- PR #318 head `57287ecbdafd4a6a1ec221a8c52a4adb8d6c2096`: API Container Build passed; API CI and Security Scanning remain queued.
- PR #325 head `aee97f12cab76b2446b89908b1cc098b89f2c089`: API CI, API Container Build and Security Scanning remain queued.
- PR #322 head `4b51fbe5bbf6cde7b8eeae66bfcf8bd06f4c8228`: API CI and API Container Build passed; Security Scanning failed in the Web dependency audit due to the inherited Monaco → vulnerable DOMPurify dependency.
- PR #323 head `c5169d426bf783ac5b0874b2e4c37bbf18643eed`: API CI and API Container Build passed; Security Scanning queued.
- PR #324 head `195067766be8c8c852939930f982399afc692c1a`: API Container Build passed; API CI and Security Scanning queued.
- PR #319 head `15f462800573ca826f81af979cda2305bbb60295`: API CI and API Container Build passed; Security Scanning failed on the same Web dependency audit.
- PR #320 head `bddf533bc57fa79525735922992279fc93d75973`: API CI and API Container Build passed; Security Scanning failed on the same Web dependency audit.
- PR #307 integrated remediation head `298312d888486d8e2c842626356a6b33250d6c6f`: API CI, Security Scanning and Desktop Release passed. This does not imply merge or production deployment.
- All listed PRs remain Draft/open/unmerged. Do not treat queued runs as passes. Do not downgrade Monaco or bypass dependency audit; validate the compatible DOMPurify override on a coherent integrated branch.

### Production and safety boundary
- NEXUS write tools remain disabled pending end-to-end approval, binding, recovery and verification gates.
- Training execution remains disabled pending isolation, resource, lease, evaluation and artifact-promotion gates.
- Production remains NO-GO pending MongoDB readiness, ODID production identity, provider credential/vault readiness, hardened worker acceptance and authenticated end-to-end verification.
- Vercel quota remains a separate deployment constraint; no quota workaround or production traffic change was attempted.


## 2026-12-20 dependency audit propagation and exact-head refresh

### Root cause confirmed
- Security Scanning failures on PRs #318, #319, #320, #322, #323 and #324 were isolated to the Web dependency audit.
- The audit reports DOMPurify <=3.4.18 pulled through Monaco, with GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j.
- The audit's suggested forced fix downgrades Monaco to 0.53.0 and is a breaking change. This was not used.

### Remediation propagated
- Applied the compatible `dompurify: 3.5.1` override and matching lockfile from the integrated release remediation branch to PR branches #318, #319, #320, #321, #322, #323, #324, #325 and #326.
- Each branch now has updated web package manifest and lockfile. This intentionally makes the same dependency remediation available to each independently validated PR instead of leaving API-only PRs blocked by the shared vulnerable web dependency.
- Exact updated heads:
  - #318 `d573a927cc18adc35b2ec9eb5d7f4affdd741b00`
  - #319 `cc02e72db84b3922aa4528db0e31e88ab5c834bc`
  - #320 `0f2545de73c7cf895e3990fa70f3a76a505e420d`
  - #321 `70a15e3dbfbe907fb3fae47ef439c451cbaefd7c`
  - #322 `5f08be237da19d8bdc267fd9bad2392002bb6e47`
  - #323 `c31ece9973f3e0d13b503e7e46b4c395a867c9be`
  - #324 `b3544c423330b522dea3e3ce7512de58e3c7d46b`
  - #325 `bfba693945fa4145e6c4cf239f9afb93a1276501`
  - #326 `29d198dac4fc5dc51c4ee641ef21dd871f96a492`
- Fresh exact-head workflows have been triggered for these commits. At this ledger update, all are queued, pending or in progress; none of the newly triggered security scans are yet recorded as passed.
- PRs remain Draft/open/unmerged pending exact-head CI, security, desktop validation where applicable, and independent review.


## 2026-12-20 cross-branch desktop compatibility correction

### Failure analysis
- Exact-head Desktop Release runs for PRs #318, #319, #320, #321, #322 and #324 failed in the shared `patch:node-gyp` step on all three operating systems.
- The job log showed the installed node-gyp release already used a different upstream `install.js` layout, but the compatibility script only recognized the older source shape and stopped with "Unsupported node-gyp install.js layout".
- This was a compatibility-script false negative, not a failure of the app build. The desktop renderer build had completed successfully before the patch step failed.
- The correction uses node-gyp's installed package version contract (13.2.0+) and native tar-v8 support, while retaining conservative refusal for unknown older layouts. It also recognizes the already-native async-iterable implementation without rewriting upstream code.

### Remediation commits
- PR #317 branch: `1c3826892a099d940a17e9ce97b3f6bf3fa936c5` added the desktop compatibility correction; `be3689f5a35206bf57d8675f49d52b9fc64f5ccf` and `7791ab0a27927036a96429690c396f391fa68b36` applied the compatible DOMPurify 3.5.1 override and lockfile.
- PR #318: `36869dea4ea4a5956350d671b738accad6ca6548`.
- PR #319: `005fe8a9b278532a6b3c8cc8b8ef7ef9d87f979c`.
- PR #320: `b9c546eeaf652c91b3a28e5d9375e4f665161a0b`.
- PR #321: `7b34741f81cb38af73ba48c931dc77ec0402511a`.
- PR #322: `4690e64c64d83c74243ecfecca0509920eee65b1`.
- PR #323: `3cd41e7267a1feed61c00d9f27d386916d02e016`.
- PR #324: `d1a5d785cfb14b2ac9fdebc63926a83854c79ba9`.
- PR #325: `fb0b07774b5ede4fa21ccbf294279db131e1de8f`.
- PR #326: `589fc431e3eb92fd85f5adca132a1eeeb5ccd1f8`.

### Validation state
- Fresh exact-head workflows were observed for PRs #318–#326 after the desktop compatibility correction. API CI, container build, security scan and desktop packaging were pending or queued at the last poll; no post-fix pass is claimed.
- PR #317's updated head did not yet return workflow-run records at the last poll. Its validation is therefore unverified.
- Earlier desktop failures remain failures for their earlier commits. Only fresh checks on the corrected heads can establish a pass.
- All PRs remain Draft/open/unmerged. Do not merge solely on the basis of the source correction; wait for exact-head checks and independent review.


## 2026-12-20 training-worker hardening follow-up

### Scope
- Continued parallel work on PR #252, branch `feat/isolated-training-worker-reconciled`.
- Added strict validation for training evaluation policy containers, metric identifiers, result/threshold mappings and evidence serialization.
- Evaluation report hashing now rejects non-canonical, non-finite or non-UTF-8 evidence rather than leaking serialization exceptions.
- Model package creation now validates the evaluation report type before reading fields; rejects duplicate, malformed, parent-traversal, absolute and Windows-separator artifact paths; and normalizes errors for malformed evidence.
- Added regression coverage for invalid required-metric collections, malformed result/threshold maps, duplicate paths, traversal paths, Windows separators, non-string path entries and malformed evaluation reports.
- Preserved the worker's safety posture: capability discovery is read-only, worker coordination uses signed admission, persistent replay protection and lease fencing, checkpoint manifests verify artifact hashes, and model packages are marked not deployed. These are foundations, not proof of isolated production training.

### Exact source commits
- Evaluation policy and evidence hardening: `3249cc2cb7643c744da7f03e5e9244c183279f3d`
- Model package/evaluation validation: `926fec88161fa63952bc7fd4a7db157bf87dc2fc`
- Evaluation regression tests: `34ab62b438ac79bf5c88601d0ef4bd31d5de2abe`, `d7bcfca3729fcc9bedd03b4f0e20574238dfcba5`
- Registry regression tests and path correction: `81721e9d2d0dff52ef533c59a04356893d57045e`, `d86f71a9b1b8dcb5a5b3b558cee03169053c0680`, `b31fa4bc39fcdcd5a98c9d2779140e338bd1ce3b`
- Latest PR #252 head at this update: `d7bcfca3729fcc9bedd03b4f0e20574238dfcba5`.

### Validation and release boundary
- GitHub workflow-run lookup did not yet return records for the latest PR #252 head. Training-worker CI is therefore unverified; no tests are claimed as passed.
- No actual training process was enabled or started. Capability detection remains inventory-only; cgroup values are advisory rather than enforced quotas.
- Multi-host lease coordination, asymmetric managed-key signatures, real scheduler isolation, framework-level GPU allocation, independent benchmark execution and central registry promotion remain required before training can be enabled.
- PR #252 remains subject to exact-head CI and review; no merge or production promotion is claimed.


### Training-worker follow-up — final exact head
- Additional evaluation hardening rejects non-string/unhashable threshold directions and integers that overflow finite floating-point metric validation.
- Added regression tests for malformed direction values and numeric overflow.
- Latest PR #252 head: `1358231d9930ad8976bffef5938702147fb4e3a2`.
- Earlier Training Worker CI and Security Scanning runs were queued/pending on a superseded head. The latest exact head did not yet return workflow records at the last poll; current validation remains pending/unverified, not passed.


## 2026-12-20 latest exact-head workflow poll

A fresh poll was performed against each current PR head, not earlier superseded commits. The following workflow runs were returned by GitHub and were queued or pending at poll time; none are recorded as passing in this snapshot:

- PR #252 head `1358231d9930ad8976bffef5938702147fb4e3a2`: Training Worker CI run `50681456662` queued; Security Scanning run `50681456650` pending.
- PR #317 head `7791ab0a27927036a96429690c396f391fa68b36`: API CI `50681043797`, API Container Build `50681043804`, Security Scanning `50681043762` pending; Desktop Release `50681043792` queued.
- PR #318 head `36869dea4ea4a5956350d671b738accad6ca6548`: API CI `50680978624`, API Container Build `50680978603` pending; Security Scanning `50680978602` and Desktop Release `50680978613` queued.
- PR #319 head `005fe8a9b278532a6b3c8cc8b8ef7ef9d87f979c`: API CI `50680983825`, API Container Build `50680983929`, Security Scanning `50680983858` and Desktop Release `50680983826` queued.
- PR #320 head `b9c546eeaf652c91b3a28e5d9375e4f665161a0b`: API CI `50680991218`, API Container Build `50680991215` pending; Security Scanning `50680991387` and Desktop Release `50680991204` queued.
- PR #321 head `7b34741f81cb38af73ba48c931dc77ec0402511a`: API CI `50680995838`, API Container Build `50680995897`, Security Scanning `50680995845` pending; Desktop Release `50680995867` queued.
- PR #322 head `4690e64c64d83c74243ecfecca0509920eee65b1`: API CI `50680999346`, API Container Build `50680999258` pending; Security Scanning `50680999338` and Desktop Release `50680999328` queued.
- PR #323 head `3cd41e7267a1feed61c00d9f27d386916d02e016`: API CI `50681007461`, API Container Build `50681007515`, Security Scanning `50681007428` and Desktop Release `50681007444` queued.
- PR #324 head `d1a5d785cfb14b2ac9fdebc63926a83854c79ba9`: API CI `50681011340`, API Container Build `50681011342`, Security Scanning `50681011300` pending; Desktop Release `50681011292` queued.
- PR #325 head `fb0b07774b5ede4fa21ccbf294279db131e1de8f`: API CI `50681017680`, API Container Build `50681017682`, Security Scanning `50681017708` pending; Desktop Release `50681017677` queued.
- PR #326 head `589fc431e3eb92fd85f5adca132a1eeeb5ccd1f8`: API CI `50681027053`, API Container Build `50681027174`, Security Scanning `50681027051` pending; Desktop Release `50681027061` queued.

This snapshot supersedes older workflow-state descriptions for these exact heads. It does not supersede older commits or claim any checks passed. Continue polling and inspect completed failures; fix root causes before retrying. All affected PRs remain Draft/open/unmerged pending exact-head validation and independent review. No deployment, production traffic change, training activation or NEXUS write-tool enablement was performed.


## 2026-12-20 checkpoint path validation follow-up

- PR #252 (feat/isolated-training-worker-reconciled) received additional checkpoint artifact validation in apps/training-worker/odei_training_worker/checkpoints.py.
- Commit b378f989c42f227c94fc9f24aba7d7a9c6df9e04 rejects malformed, non-string, duplicate, traversal, empty-component, NUL-containing, Windows-drive and backslash artifact paths before sorting or filesystem access. Recovery also rejects malformed artifact records, boolean sizes and invalid schema-version types.
- Commit 7070d771384ad380d52eb77a8b52392ca825c8c1 adds regression cases for malformed and non-portable artifact path inputs.
- Exact latest PR #252 head: 7070d771384ad380d52eb77a8b52392ca825c8c1.
- Training Worker CI run 50681939268 was queued at the exact-head poll. No test pass is claimed until that run completes.
- Training remains disabled. This work improves manifest path validation; it does not establish OS-level process isolation, enforced resource quotas, GPU scheduling, multi-host leases or production model promotion.

## Current exact-head validation reminder

- PRs #317–#326 remain Draft/open/unmerged. Their latest exact heads were polled; the corresponding API CI, container, security and desktop workflows were queued or pending at poll time. Do not infer success from older heads.
- PR #252 latest exact-head Training Worker CI is pending/queued as above.
- Vercel bot comments continue to report the daily API deployment limit (>100 deployments, retry window 24 hours / 1 day). Do not bypass this limit or initiate repeated deployments; keep source and CI work separate from deployment.
- No production deployment, traffic switch, production database mutation, training activation or NEXUS write-tool enablement is claimed.


## Global research update — 2026-12-20 evidence refresh

The following 2026 research results add concrete acceptance criteria to the existing 18-domain ecosystem map:

- E2E-SWE (2026-09-29): 186 whole-repository tasks across 11 languages, with model pass@1 ranging from 11.7% to 67.7%. ODEI implication: benchmark end-to-end project creation and installability, not only localized patches. https://arxiv.org/abs/2609.38335
- Spec2Repo (2026-12-08): 150 tasks and 16,597 tests; reports that agents can miss a small number of handoff behaviors even when implementations and tests share the same interpretation of the spec. ODEI implication: test requirement clauses across component boundaries and add independent specification audits. https://arxiv.org/abs/2612.13254
- AgentSWE: 25 tasks spanning agent creation, editing and optimization with held-out tests. ODEI implication: evaluate ODEI's own ability to build, extend and improve agents, using unseen acceptance cases. https://github.com/VectorSpaceLab/AgentSWE
- RACE-bench: 528 repository feature-addition tasks with intermediate reasoning and patch verification. ODEI implication: record requirement understanding, file localization and plan decomposition as separate evidence, not only final pass/fail. https://arxiv.org/abs/2603.26337
- Agent Retrieval Bench: measures whether a coding agent retrieves the files it needs next in a workflow, including cases where relevant context is not textually similar. ODEI implication: score retrieval by next-action usefulness and root-cause localization, with deterministic fixtures. https://github.com/eyuansu62/agent-retrieval-bench
- CodeScaleBench: 370 SDLC tasks; its published report shows retrieval/MCP can materially change retrieval precision/recall and task cost. ODEI implication: use paired, frozen-commit comparisons before and after repository-intelligence/MCP changes. https://github.com/sourcegraph/CodeScaleBench/blob/public/docs/technical_reports/TECHNICAL_REPORT.md
- A 2026 code-agent security survey synthesizes 82 studies and describes cross-tool, memory and supply-chain attack paths. ODEI implication: threat-model tool outputs, retrieved repository content, persistent memory, MCP integrations and dependency installation as untrusted inputs. https://www.sciencedirect.com/science/article/pii/S0950584926002776
- SecRepoBench evaluates secure completion in real repositories across 318 tasks and 15 CWE classes. ODEI implication: security evaluation must cover generated code and repository context, not only static dependency audits. https://doi.org/10.1145/3786181.3788703
- A 2026 code-review study reports systematic LLM requirement-conformance misjudgments. ODEI implication: model-generated review comments are advisory; acceptance needs executable counterfactual tests, deterministic policy checks and independent review. https://link.springer.com/article/10.1007/s10515-026-00638-5
- Engineering Reliable Coding Agents synthesizes system-level reliability evidence across harness, retrieval, state, permissions, review and resource allocation. ODEI implication: treat reliability as a chain of dependent gates, not a model leaderboard score. https://arxiv.org/abs/2608.13867

### New required ODEI evaluation tracks
1. Whole-repository creation and installability.
2. Requirement-clause coverage and cross-component handoff tests.
3. Held-out agent creation/editing/optimization tasks.
4. Intermediate reasoning evidence: intent, localization, plan and dependency map.
5. Workflow-aware retrieval relevance and root-cause localization.
6. Paired frozen-commit MCP/retrieval cost and quality evaluation.
7. Prompt-injection, memory poisoning, malicious tool output and dependency supply-chain red-team suites.
8. Security-sensitive code generation tests mapped to CWE classes.
9. Independent verification and reviewer calibration with false-acceptance sampling.


### Training-worker checkpoint follow-up — current source head
- Added a literal NUL-byte path regression fixture in commit 6c40109510f77a7b98cf932ca4d24b36f6f7016f; this is now the latest PR #252 source head.
- Workflow lookup for this exact head returned no run record at the latest poll. Earlier Training Worker CI run 50681939268 belongs to superseded head 7070d771384ad380d52eb77a8b52392ca825c8c1 and does not validate this head. Recheck the exact head before claiming CI.


## 2026-12-20 latest CI failure remediation

### PR #252 training-worker evaluation test collection
- Exact head 6c40109510f77a7b98cf932ca4d24b36f6f7016f failed Training Worker CI during pytest collection, not in evaluation logic: pytest attempted to stringify a 10,000-digit integer parameter to create a test ID and hit Python's integer-string conversion limit.
- Fixed by assigning explicit safe IDs to the three malformed-direction/overflow parameter cases. Commit d08730048635a597ad9ba61ac38db88ca61035fa.
- Security Scanning passed on the preceding head; latest head Training Worker CI run 50721163611 and Security Scanning run 50721163614 were queued at poll time. No pass claimed yet.

### PR #325 MAC worker syntax
- Exact head fb0b07774b5ede4fa21ccbf294279db131e1de8f failed API CI Ruff lint on apps/api/odei_api/services/mac_deployment_worker.py:166 due to one over-indented adapter lookup statement.
- Corrected indentation in commit e3a8d35e03f09419a286bc20b4caf59c8ba691a4.
- The exact-head workflow lookup did not yet return runs for this new commit. Validation is pending/unverified; no pass claimed.

### Exact-head CI refresh
- PRs #317, #318, #319, #320, #321, #322, #323, #324 and #326 each have API CI, API Container Build, Security Scanning and Desktop Release completed successfully on their recorded exact heads in the latest poll.
- PR #325 requires fresh exact-head validation after its syntax correction.
- PR #252 requires fresh Training Worker CI after the pytest-ID correction.
- All remain Draft/open/unmerged pending independent review and applicable branch protection. Successful CI is not merge approval or production acceptance.


### Follow-up validation results — latest fixes
- PR #252 exact head d08730048635a597ad9ba61ac38db88ca61035fa: Training Worker CI run 50721169010 completed successfully. Security Scanning run 50721168989 remained queued at the latest poll. The previous pytest collection failure is fixed; no security pass is yet claimed for this head.
- PR #325 exact head e3a8d35e03f09419a286bc20b4caf59c8ba691a4: API CI run 50721172904, API Container Build 50721172999, Security Scanning 50721172822 and Desktop Release 50721173014 were queued at the latest poll. The previous Ruff indentation defect is corrected in source; exact-head validation is pending.


## Exact-head CI refresh — 2026-12-20 evening poll

Completed successful checks were confirmed for the following recorded exact heads:
- PR #308: API CI, API Container Build, Security Scanning.
- PR #309: API CI, API Container Build, Security Scanning.
- PR #311: API CI, API Container Build, Security Scanning.
- PR #312: API CI, Security Scanning, Desktop Release.
- PR #313: API CI, API Container Build, Security Scanning.
- PR #314: API CI and Security Scanning.
- PR #315: API CI and Security Scanning.
- PR #316: API CI, API Container Build, Security Scanning.
- PR #301: API CI, API Container Build, Security Scanning, Desktop Release.
- PR #303: API CI, API Container Build, Security Scanning, Desktop Release.
- PR #307: API CI, Security Scanning, Desktop Release.

This is workflow evidence only, not independent review, merge, release asset publication, deployment or production acceptance. PRs remain Draft/open/unmerged.

PR #252's latest training-worker CI passed after pytest parameter IDs were corrected; its latest security workflow was queued at the last poll. PR #325's latest source correction is awaiting exact-head API CI, container, security and desktop results.


## Exact-head CI refresh — 2026-12-20 follow-up poll

- PR #252 head `d08730048635a597ad9ba61ac38db88ca61035fa`: Training Worker CI run `50721169010` passed. Security Scanning run `50721168989` is still in progress; its desktop dependency, Python dependency, web dependency and secret-scanning jobs passed, while CodeQL analysis remains in progress. Do not report the complete security workflow as passed yet.
- PR #325 head `e3a8d35e03f09419a286bc20b4caf59c8ba691a4`: API CI run `50721172904`, API Container Build `50721172999`, and Security Scanning `50721172822` passed. Desktop Release run `50721173014` remains in progress: macOS and Linux packaging passed; Windows packaging is still rebuilding the native PTY dependency. No complete desktop pass is claimed yet.
- These results validate the listed source heads only. Both PRs remain Draft/open/unmerged. Release publication, deployment and production acceptance are separate gates.
- NEXUS lifecycle review reconfirmed that the lifecycle module explicitly describes itself as storage primitives and instructs callers to keep write-capable tools disabled until the full lifecycle acceptance suite passes. PR #296/#308 work on worker stop acknowledgement and lease cleanup; this does not establish a completed authenticated model-tool-to-approval-to-write lifecycle. Preserve the write-tool gate.


## Global research refresh — 2026-12-20

Recent benchmark and security work reinforces that ODEI must measure the complete agent system and contribution process, not just whether a patch passes a narrow test suite:

- **E2E-SWE (2026-09-29)** evaluates complete, installable repository generation across 186 tasks and 11 languages. Add whole-project setup, build, runtime and hidden acceptance checks to ODEI's held-out evaluation. https://arxiv.org/abs/2609.38335
- **SWE-CC (2026-10-05)** evaluates repository policy compliance using 823 machine-checkable policies across 12 repositories; the reported agents violated 43.1% of applicable policies. ODEI should convert repository contribution instructions into preflight and runtime policy checks, including intermediate actions—not only final diffs. https://arxiv.org/abs/2610.06193
- **SpecEngineeringBench (2026-11-24)** separates test validity/coverage from defect exposure and localization. Add specification-to-test generation, clause-level coverage and file/function localization metrics; do not equate high test pass rates with adequate defect detection. https://arxiv.org/abs/2611.32973
- **SWE-sweep-GUI (2026-12-15)** measures long-horizon testing of desktop applications and shows that test-scenario design and GUI perception remain difficult. ODEI Studio needs exploratory scenario generation, state capture, accessibility checks and replayable GUI evidence—not merely scripted click paths. https://arxiv.org/abs/2612.23840
- **AgentLens (2026-11-18)** identifies “lucky pass” trajectories where passing patches are reached through blind retries, regressions or missing verification. Store and score trajectory evidence: targeted exploration, plan order, test selection, failed attempts, retry budgets and verification completeness. https://borowiecki.dev/pdf/2605.12925
- **V³AST-Bench (2026-12)** evaluates both task capability and verified harmful outcomes across 212 risk tasks. ODEI must distinguish risk recognition from enforced prevention; test the actual runtime boundary, not just model statements or policy explanations. https://www.harness-hub.org/papers/vetting-what-ai-coding-agents-install-threats-requirements-and-a-reference-imple
- **AgentOrdeal (2026-12-15)** proposes a reproducible 91-scenario agent-security battery with behavior-based detection and versioned evidence. Pin scenario versions, seeds, target capability surfaces and detector versions in ODEI security reports. https://borowiecki.dev/pdf/2612.25601
- **Focused code-agent security survey (November 2026)** synthesizes 82 studies and identifies chained risks across tools, memory, MCP and supply chain. Extend ODEI red-team tests across prompt/retrieval injection, poisoned memory, malicious tool output, skill installation and cross-tool data flow. https://www.sciencedirect.com/science/article/pii/S0950584926002776
- **TestSuiteBench (December 2026)** finds that agent-generated test suites can be syntactically valid and pass reference implementations while still having weak mutation scores. Add mutation testing and requirement-clause perturbation to prevent shallow test suites from certifying incomplete implementations. https://huggingface.co/papers?q=coding+agent

### Engineering implications adopted for ODEI
1. Add repository policy compliance as an execution-time guardrail and PR acceptance dimension.
2. Track intent, requirement clauses, plan, tool actions, retries, test selection, verification and evidence as a signed/immutable trajectory.
3. Add mutation testing, requirement perturbation and negative controls to estimate false acceptance.
4. Test GUI workflows as long-horizon stateful tasks with replayable artifacts and accessibility assertions.
5. Evaluate harmful outcomes through executable runtime observations, not policy-text recognition.
6. Pin benchmark fixtures, model/harness/tool versions, budgets, seeds and verifier versions for reproducibility.

These are research-derived evaluation requirements, not claims that the corresponding ODEI capabilities are already implemented or accepted.


## Exact-head CI refresh — final poll for PRs #252 and #325

- PR #252, head `d08730048635a597ad9ba61ac38db88ca61035fa`: Training Worker CI run `50721169010` passed. Security Scanning run `50721168989` completed successfully with all five jobs passed: desktop dependency audit, CodeQL Python/TypeScript, secret scanning, Python dependency audit and web dependency audit.
- PR #325, head `e3a8d35e03f09419a286bc20b4caf59c8ba691a4`: API CI `50721172904`, API Container Build `50721172999`, Security Scanning `50721172822` and Desktop Release `50721173014` all completed successfully. Desktop packaging passed on macOS, Windows and Linux. GitHub release-asset publication was skipped, so no release assets or production deployment are claimed.
- Both PRs remain Draft/open/unmerged. Exact-head CI success is not independent review, merge, release publication, deployment or production acceptance.

## NEXUS governed agent-loop issue reconciliation

Issue #88 remains the umbrella acceptance record for the full authenticated plan → owner approval → worker dispatch → durable continuation → proposal → owner approval → Companion apply → fresh snapshot → build/test → diagnostics → revised proposal → human acceptance journey. The feature stack has implemented important pieces including local execution, dependency-aware dispatch, cancellation, test-engineer worker bridge, evidence binding and governed provider tool-use conversion. It is still not accepted end-to-end: restart/lease-expiry/concurrency fault injection, complete Companion apply and fresh-snapshot verification, production worker hosting, live provider metering/failover, ODID staging and Windows 10 build 18362 acceptance remain open. Keep write-capable tools disabled until the end-to-end security and recovery suite passes.

References: issue #88 https://github.com/helloinnovators1/odeistudio/issues/88; PR #252 https://github.com/helloinnovators1/odeistudio/pull/252; PR #325 https://github.com/helloinnovators1/odeistudio/pull/325.


## ODID callback-state security follow-up — PR #327

- Repository review of the browser OAuth callback found that `completeODIDLogin` rejected a provider-supplied `error` parameter before validating the stored PKCE state. An unsolicited callback could therefore consume/cancel the pending one-use login transaction without proving that the callback belonged to the active browser authorization request.
- PR #327 adds exact state, issuer, client ID, redirect URI, API resource and transaction-TTL validation before accepting provider-error callbacks. It rejects duplicate provider-error parameters and ambiguous error-plus-code callbacks; valid provider errors remain generic and do not trigger token discovery/exchange.
- Regression tests cover unsolicited mismatched state, valid state-bound provider error and duplicate error parameters.
- PR #327 head: `0baf183e3eea3ab966075b997c65968cbee66afa`. API CI run `50722081770`, Desktop Release `50722081799` and Security Scanning `50722081910` are queued at this poll. No test or security pass is claimed yet. Draft/open/unmerged; no production ODID configuration was changed.
- Related release acceptance issue #64 remains open: ODID PKCE UI callback success/error, organization/project switching, conversation/task/patch/Companion/MAC/MAD journeys, keyboard/focus/accessibility and deterministic visual evidence still need comprehensive browser acceptance. Existing shell and authenticated happy-path tests are only partial coverage.

References: PR #327 https://github.com/helloinnovators1/odeistudio/pull/327; issue #64 https://github.com/helloinnovators1/odeistudio/issues/64.


## CI failure-driven remediations — 2026-12-21

### PR #327 exact-head validation findings
- API CI run `50722081770` completed successfully.
- Security Scanning run `50722081910` failed the web dependency audit: `dompurify <=3.4.18` was pulled through Monaco and flagged by `GHSA-qm7q-q8h9-jg8q` and `GHSA-hrxw-jjj6-2g2j`. npm's forced fix proposed a breaking Monaco downgrade to 0.53.0; do not apply that downgrade.
- Desktop Release run `50722081799` failed Linux and macOS packaging in the `patch:node-gyp` step. The installed node-gyp 13.2.0 source already uses tar's async-iterable input API (`source.iterator({ destroyOnReturn: false })`) and drains the stream for checksum verification. The existing compatibility script only recognized its older layout and failed closed on the newer supported upstream layout.
- The Vercel API deployment check also reported an error for this PR. No deployment success or production change is claimed.

### PR #328 — desktop native tar v8 and DOMPurify dependency remediation
- PR: https://github.com/helloinnovators1/odeistudio/pull/328
- Branch: `fix/desktop-node-gyp-native-tar8-and-dompurify-audit-20261221`
- Head: `9f3f80f0d7fcdb06eae262d99b624f474b7ce4ec`
- The desktop compatibility script now recognizes the upstream node-gyp native tar v8 async-iterable extraction shape and leaves it unchanged, while retaining the legacy patch for the older supported source layout and fail-closed behavior for unknown layouts.
- Added a regression test that exercises the native node-gyp 13.2.0 extraction shape and proves the file is not modified.
- Added a targeted web dependency override to DOMPurify 3.5.1 and updated the lockfile to remediate the two high-severity advisories without downgrading Monaco.
- Exact-head workflows were not yet returned by GitHub at the time of the update; validation is pending. Draft/open/unmerged.

### Operational status
- PR #327 remains Draft/open/unmerged; API CI passed, but the dependency audit and Linux/macOS packaging failures prevent acceptance.
- PR #328 is the corrective follow-up. Do not mark the failures resolved until its exact-head web dependency audit, desktop tests, and all three platform packaging jobs pass.
- Keep Vercel deployments subject to quota and deployment readiness; do not retry repeatedly or bypass limits.


## PR #328 corrective validation update — 2026-12-21

- The first PR #328 validation at head `9f3f80f0d7fcdb06eae262d99b624f474b7ce4ec` exposed a defect in the remediation itself: the native tar v8 detection helper existed but was not invoked by `patchNodeGypInstallFile`. The desktop patch script therefore still rejected node-gyp 13.2.0, and the new regression test correctly caught the same failure.
- Corrected the guard to return without patching when the complete native async-iterable signature is detected. Legacy layouts still use the compatibility patch; unknown layouts still fail closed.
- Corrective commit: `598b6cab60b1ffcee15bf37557679bff9eb6337a`.
- Exact-head PR workflows at this poll: web dependency audit passed; remaining API CI jobs, CodeQL/dependency scans and macOS/Windows/Linux packaging were still queued or in progress. No overall CI or desktop packaging pass is claimed yet.
- PR #328 remains Draft/open/unmerged. The earlier PR #327 failures are not considered resolved until the corrected exact head passes desktop security tests and all platform packaging jobs.


## Global research refresh — lifecycle reliability, residual-state recovery and verifier integrity (2026-12-21)

The following research results strengthen ODEI's acceptance strategy. They are external research findings and evaluation requirements, not claims that the corresponding ODEI features are implemented.

- **SWE-Residual (October 2026):** evaluates agents continuing from predecessor-modified but still failing repository states. The reported performance drop versus clean starts motivates explicit re-audit of inherited work against the original requirements and hidden acceptance criteria. ODEI must not treat predecessor code, comments, green partial tests or a claimed completion summary as ground truth. https://arxiv.org/abs/2610.25899
- **SWE-Gate (September 2026):** separates functional correctness from repository review-constraint compliance. ODEI should verify contribution rules, API compatibility, architecture constraints, security requirements and review comments independently from functional tests. https://arxiv.org/abs/2609.04167
- **Vero (August 2026):** studies repository-scale code and proof synthesis, illustrating the value of machine-checkable invariants where applicable. For security-critical ODEI lifecycle and authorization logic, use explicit invariants and executable property tests; do not imply formal verification where only conventional tests exist. https://arxiv.org/abs/2608.13522
- **TraceTrial-Bench (2026):** separates agent task success from harness reliability and attributes failures to the model/agent or the execution harness. ODEI MAD and NEXUS evidence should preserve normalized traces of model calls, tool dispatch, approval checks, worker lease state, cancellation, persistence and verifier results so failures can be attributed to the correct layer. https://github.com/TraceLite-AI/TraceTrial-Bench
- **Engineering Reliable Coding Agents (August 2026):** emphasizes that coding-agent reliability is a property of the complete system—harness, execution state, retrieval, memory, permissions, review and resource allocation—not model capability alone. https://arcxiv.org/abs/2608.13867
- **Trustworthiness of Coding Agents: A Software Development Lifecycle-Oriented Survey (December 7, 2026):** organizes trustworthiness evidence across requirements, design, implementation, verification and iteration. ODEI acceptance records should explicitly identify which lifecycle stage each test or evidence artifact supports. https://arcxiv.org/abs/2612.11858
- **E2E-SWE (September 2026):** evaluates whole-repository generation and installability, supporting held-out end-to-end tasks for ODEI's greenfield project creation rather than relying only on localized patch benchmarks. https://arxiv.org/abs/2609.38335

### Adopted evaluation controls
1. Revalidate inherited changes against original acceptance criteria before extending them (residual-state robustness).
2. Keep functional tests and repository-policy/review-constraint checks as separate acceptance dimensions.
3. Record agent and harness traces separately and attribute failures to model, tool, worker, storage, identity or verifier.
4. Include negative controls, mutation tests and verifier false-pass audits; a passing test suite is not self-validating.
5. Test whole-repository creation, installation and execution on held-out specifications.
6. Label claims precisely: conventional test passed, property tested, independently reviewed, formally verified, deployed or production accepted.

## PR #328 corrected exact-head validation — 2026-12-21

PR #328 head `598b6cab60b1ffcee15bf37557679bff9eb6337a` now has:
- API CI run `50723576304`: **8/8 jobs passed**, including Python 3.10/3.12 on Ubuntu and Windows, web, desktop security, MongoDB integration and production smoke.
- Security Scanning run `50723576335`: **5/5 jobs passed**, including desktop/web/Python dependency audits, secret scanning and CodeQL.
- Desktop Release run `50723576254`: macOS and Linux packaging passed; Windows packaging was still in progress at the latest poll.
- The web dependency audit is green with the targeted DOMPurify 3.5.1 override; no Monaco downgrade was used.
- The native node-gyp 13.2.0 tar v8 detection guard is now invoked by the patch routine. The earlier regression failure is corrected at this head.

PR #328 remains Draft/open/unmerged until Windows packaging and all release acceptance requirements finish. The green API/security results do not establish release publication or production deployment.


## Research refresh and live acceptance reconciliation — 2026-12-21

### New external research
- Google Cloud, "Designing Better Loops: How to Build Reliable Guardrails for Multi-Agent Coding" (2026-12-12): independent answer keys, mutation gates, workspace snapshots and central merge gates. Adopt independent verifier oracles and mutation testing for NEXUS patch acceptance. https://cloud.google.com/blog/topics/developers-practitioners/designing-better-loops-how-to-build-reliable-guardrails-for-multi-agent-coding
- "Interpreting Coding Agents Through Their Behavioral Trajectories" (2026-11-12): analysis of 143,209 execution trajectories across 125 configurations. Adopt normalized, inspectable trajectories and evaluate search/edit/test behavior separately from binary task success. https://arxiv.org/abs/2611.17440
- Vero (2026-08-13): repository-level joint implementation/proof synthesis benchmark. Adopt explicit invariants and property tests for critical components; claim formal verification only where machine-checked proofs exist. https://arxiv.org/abs/2608.13522
- TraceTrial-Bench (2026): 95 mechanism-focused tasks across four harnesses and nine models; separates agent task performance from harness reliability and attributes failures. Adopt per-layer run evidence and normalized traces. https://github.com/TraceLite-AI/TraceTrial-Bench
- Trustworthiness of Coding Agents (2026-12-07): survey of 344 primary studies across requirements/intent, design, implementation, verification/testing and retrospect/iteration. Require lifecycle-stage-labelled evidence. https://arcxiv.org/abs/2612.11858
- SWE-Residual (2026-10-19): measures performance degradation when agents continue from incomplete predecessor work. Adopt fresh revalidation against original acceptance criteria before continuing any inherited change. https://arxiv.org/abs/2610.25899
- Agentic AI architecture/collaboration/evaluation survey (2026): include multi-agent coordination, planning, tool use and safety in the system architecture evaluation. https://www.frontiersin.org/journals/neuroinformatics/articles/10.3389/fninf.2026.1998090/full

### Issue acceptance status reconfirmed from GitHub — 2026-12-21
- #88 NEXUS governed agent tool loop remains OPEN. Its acceptance still requires authenticated plan→approval→proposal→review→apply→test→diagnostic→repair→human acceptance, with hardened worker execution, fault injection, replay/idempotency and audit evidence.
- #87 Companion multi-file transactions/crash recovery remains OPEN; before-images, journal, atomic apply/rollback and Windows/POSIX fault injection remain required.
- #86 repository indexing/code intelligence remains OPEN; multi-language symbol/dependency references, exclusions, deletion propagation and measured retrieval quality remain incomplete.
- #89 parallel agents remains OPEN; feature-branch specialist foundations do not prove protected-main merge, independent worktrees, concurrent isolation or production multi-agent service.
- #90 browser/MCP/event-driven agents remains OPEN; isolated browser execution, OAuth grants, webhook replay protection and scheduled agent recovery remain outstanding.
- #64 browser E2E/accessibility/responsive acceptance remains OPEN; authenticated journeys and keyboard/axe/screenshot coverage are incomplete.
- #265 MongoDB production readiness remains P0/OPEN. The last recorded inspection (2026-12-19) found a FREE cluster, zero documents in the checked collections, and a public 0.0.0.0/0 access-list entry. These findings must be freshly verified and reconciled with the intended production data source before traffic cutover; no settings or data were changed.
- #269 Actions pending-with-zero-jobs investigation remains OPEN. Do not weaken checks or treat empty jobs as a pass.

### PR #328 latest exact-head state — 2026-12-21
- Head remains `598b6cab60b1ffcee15bf37557679bff9eb6337a`, Draft/open/unmerged.
- API CI `50723576304`: 8/8 jobs passed.
- Security Scanning `50723576335`: 5/5 jobs passed.
- Desktop Release `50723576254`: macOS and Linux package jobs passed; Windows package job remained in progress at the latest poll. No overall Desktop Release pass or release publication is claimed.
- DOMPurify 3.5.1 targeted override resolves the web audit at this exact head without Monaco downgrade.
- Production remains NO-GO; Vercel deployment and release artifact publication are not established by these CI results.


## Final desktop remediation result and ODID follow-up — 2026-12-21

### PR #328 final exact-head workflows
Head `598b6cab60b1ffcee15bf37557679bff9eb6337a`, Draft/open/unmerged:
- API CI `50723576304`: 8/8 passed.
- Security Scanning `50723576335`: 5/5 passed.
- Desktop Release `50723576254`: macOS, Linux and Windows packaging all passed.
- GitHub release asset publication was skipped by workflow policy; this is not a published release.
- No Vercel production deployment or traffic cutover is claimed.

### PR #327 ODID remediation propagation
PR #327 originally failed security scanning because Monaco resolved a vulnerable DOMPurify version and failed desktop packaging because the node-gyp 13.2.0 native tar v8 layout was not recognized. Its ODID-specific source changes did not overlap the four remediation files.
- Propagated the exact validated PR #328 versions of `apps/desktop/scripts/patch-node-gyp.cjs`, `apps/desktop/tests/security.test.cjs`, `apps/web/package.json` and `apps/web/package-lock.json` onto PR #327 branch `fix/odid-error-callback-state-validation-20261221`.
- Resulting branch head: `2a52c73a058a3aa94a9ee190c2a182eeb8e19de7`.
- GitHub had not created new exact-head workflow runs at the time of this update. No passing result is claimed until the new head's API, security and desktop workflows complete.


## ODID PKCE callback non-consumption correction — 2026-12-21

A follow-up code review of PR #327 identified a security flaw in the initial callback fix: the callback handler removed the pending PKCE transaction from session storage before validating the callback state. Although an unsolicited error callback could no longer be accepted as a provider error, an attacker-controlled invalid state could still delete the legitimate pending transaction and cause login denial of service.

Corrected on branch `fix/odid-error-callback-state-validation-20261221`:
- Read and validate the pending transaction without consuming it.
- Verify exact state, issuer, client ID, redirect URI, resource, verifier shape and transaction TTL first.
- Validate callback parameter cardinality and error/code ambiguity before consumption.
- Consume the transaction synchronously only after state and callback shape are valid, before any network request.
- A valid state-bound provider error still consumes the one-use transaction.
- Invalid or unsolicited state and malformed callback parameters preserve the legitimate pending transaction.

Regression tests now prove that an unsolicited attacker-state callback cannot consume the pending transaction, and that the legitimate state-bound provider error can still complete the one-use error path. The duplicate-error-parameter test also proves malformed parameters do not consume valid state.

Latest PR #327 head after correction: `1d8e08870a25edac493d49602ac48040e395fa0d`. Fresh exact-head workflow runs had not yet appeared at the time of this ledger update; no passing validation is claimed. This supersedes the earlier PR #327 note that described the transaction as consumed on any callback attempt.


### PR #327 corrected-head CI scheduling observation — 2026-12-21

For exact head `1d8e08870a25edac493d49602ac48040e395fa0d`:
- API CI run `50724291450`: pending, Jobs API returned zero jobs.
- Security Scanning run `50724291472`: pending, Jobs API returned zero jobs.
- Desktop Release run `50724291471`: queued with three platform jobs created (Windows, Linux, macOS).

This is a current recurrence of issue #269 on PR #327 after its ODID security correction. Do not count the empty API/security job lists as passes and do not blindly cancel or rerun. Preserve exact run IDs for infrastructure escalation; keep PR Draft/unmerged until exact-head API, security and desktop checks complete.


## Fresh read-only production Atlas verification — 2026-12-21

Rechecked the actual Atlas account/project rather than relying on the earlier issue note:
- Atlas project: `ODEI-Studio-Production`, project ID `6b139bf994438fd312925e74`.
- Cluster: `ODEICluster`, state `IDLE`, not paused; tier `FREE`; AWS `AF_SOUTH_1`; MongoDB `8.0.40-patch-1d3ae863dea`.
- Database `odei_studio` exists, reported database size 737,280 bytes, with 41 collections.
- Read-only count queries on all 41 collections returned zero documents. This includes projects, tasks, conversations, agent queue, approvals, execution runs/artifacts, repository-index state/files/symbols/chunks/references, MCP grants/credentials, MAC environments/providers/deployments, MAD incidents and audit events.
- Project access list currently has one unrestricted `0.0.0.0/0` entry ("Owner-requested unrestricted access for ODEI Atlas project").

This confirms the earlier zero-document/unrestricted-access finding remains current. It does NOT establish that this is the intended canonical production source. The empty dataset must be reconciled with the intended production environment before traffic cutover. No database writes, cluster changes, access-list changes, credential changes or production traffic changes were made.

A detailed evidence comment was added to issue #265 (comment ID `7901072110`). Production remains NO-GO pending confirmation of the canonical target, backup/restore evidence, least-privilege network plan and authenticated production acceptance.

## PR #327 workflow queue update — 2026-12-21

Exact head `1d8e08870a25edac493d49602ac48040e395fa0d`:
- API CI run `50724291450`: 8 jobs created, all queued at latest poll.
- Security Scanning run `50724291472`: still pending with zero jobs.
- Desktop Release run `50724291471`: Windows, Linux and macOS package jobs created, all queued at latest poll.
No checks have completed; do not treat queued/pending as passes. This is recorded against CI scheduling issue #269.


## PR #327 CI feedback and regression correction — 2026-12-21

The previously queued exact-head workflows for `1d8e08870a25edac493d49602ac48040e395fa0d` started. API CI run `50724291450` exposed one stale web regression assertion: the older state-mismatch test still expected an invalid callback to consume the pending PKCE transaction. That expectation contradicted the corrected security behavior.

- The newly added ODID security tests passed in that run: unsolicited provider-error callbacks preserve the transaction; a valid state-bound provider error consumes it; ambiguous callback parameters are rejected.
- Updated the older state-mismatch test to assert that the pending transaction remains stored after an invalid state.
- Correction commit: `ea9bbea07a46b9179792d8cf10e3ad820d43cd2d`.
- The failed web job was `156523657176`; its only reported failing assertion was `src/odid-auth.test.ts:168` expecting storage size 0 but receiving 1.
- In that run, Ubuntu Python, MongoDB integration, desktop-security, production-smoke-script and Windows Python 3.10 jobs passed; Windows Python 3.12 was still in progress at last poll.
- Security scanning had secret scanning, Python dependency audit, desktop dependency audit and web dependency audit pass; CodeQL was still in progress.
- Desktop Linux and macOS packaging passed; Windows packaging was still in progress.
- No exact-head workflows were visible yet for correction commit `ea9bbea`; therefore the fix is not validated and PR #327 remains Draft/unmerged.

Evidence comment added to PR #327: comment ID `7901080677`.

## Current MongoDB production acceptance remains blocked

See the fresh read-only verification above and issue #265 comment `7901072110`: the actual production-named Atlas cluster is still FREE/IDLE, its 41 `odei_studio` collections all return zero documents, and its project access list still includes `0.0.0.0/0`. No database or access-list changes were made. Confirm the intended canonical production data source before any migration or traffic switch.


## PR #327 exact-head validation completed — 2026-12-21

Correction head `ea9bbea07a46b9179792d8cf10e3ad820d43cd2d` has now completed all three exact-head workflows:
- API CI run `50724766821`: all 8 jobs passed (web, MongoDB integration, desktop security, production smoke script, Ubuntu and Windows Python 3.10/3.12).
- Security Scanning run `50724766804`: all 5 jobs passed (CodeQL Python/TypeScript, secret scanning, Python/Desktop/Web dependency audits).
- Desktop Release run `50724766803`: Windows, Linux and macOS packaging passed. GitHub release asset publication was skipped; no release was published.

The updated state-mismatch regression test now asserts that invalid callback state preserves the pending PKCE transaction. New tests also cover unsolicited provider-error preservation, valid state-bound provider-error one-use consumption and ambiguous callback parameters.

PR #327 remains Draft/open/unmerged pending independent review and branch protection. CI success does not establish production ODID configuration or authenticated production acceptance. Evidence comment on PR #327: `7901528882`.


## Training-worker subprocess environment hardening — 2026-12-21

Security review of PR #252 found that the read-only GPU inventory probe passed the entire parent environment to \`nvidia-smi\` / \`rocm-smi\`. This exposed unrelated worker environment secrets to external executables. The probe now launches the resolved executable with only \`LC_ALL=C\`; a regression test seeds AWS/OpenAI secret variables and asserts that the child receives neither, while retaining bounded timeout and output capture.

Latest PR #252 head: \`be1fa32f08264034567a78bdba357af2f10cf55e\`.
- Training Worker CI run \`50728044083\`: \`isolated-worker-tests\` job created and queued at last poll.
- Security Scanning run \`50728044137\`: pending with zero jobs at last poll.
- No exact-head pass is claimed yet. Evidence comment on PR #252: \`7901546195\`.

This change does not enable training. OS-enforced quotas, VM/container isolation, shared multi-host fencing, remote artifact promotion, framework allocation smoke tests and full recovery/evaluation acceptance remain blockers.

## PR #327 ODID callback validation passed

Exact correction head \`ea9bbea07a46b9179792d8cf10e3ad820d43cd2d\` completed all exact-head checks:
- API CI \`50724766821\`: 8/8 jobs passed.
- Security Scanning \`50724766804\`: 5/5 jobs passed, including CodeQL.
- Desktop Release \`50724766803\`: Windows/Linux/macOS packaging passed; GitHub release publication skipped.
PR remains Draft/open/unmerged; production ODID configuration and authenticated production acceptance remain outstanding. Evidence comment \`7901528882\`.


## Current-session repository engineering update — 2026-12-21

### README status reconciliation
Commit `5b51ee67fb9f8f2e3fa228b82dc6c113151cb1c1` on this documentation branch replaces the stale 2026-11-29 module-count paragraph in README with a link to this current ledger, identifies the 2026-12-20 snapshot, separates mainline foundations from Draft PR work, and reiterates the NEXUS write-capability, training and production NO-GO gates. No workflow runs were returned for that documentation commit when queried; it is committed but not CI-verified.

### PR #329 — optional governed NEXUS tool arguments
Draft PR: https://github.com/helloinnovators1/odeistudio/pull/329
- Branch: `fix/nexus-optional-tool-arguments-20261221`
- Head: `0ee24c44b9deb8cd3272173b941ce9c901f07c6c`
- The governed tool registry previously required every declared property to appear in the JSON Schema `required` array, preventing optional tool parameters.
- Updated schema validation to allow optional declared properties while retaining `additionalProperties: false`; required property names must be strings, unique and present in the properties map.
- Added tests for omitted optional values, type-checking supplied optional values, and malformed required-property declarations.
- Tests have not been executed in this session. No workflow runs were returned when queried for the PR head. Keep Draft/unmerged pending exact-head API/security checks and independent review.
- This change does not enable write-capable tools or change approval policy.

The issue #88 lifecycle acceptance remains open: authenticated plan/approval/worker/proposal/apply/retest/review, fault-injected restart and lease recovery, provider cancellation and complete audit evidence are not yet demonstrated end to end.


## Additional parallel engineering — 2026-12-21

### PR #329 — optional governed NEXUS tool arguments
Draft PR https://github.com/helloinnovators1/odeistudio/pull/329, head `0ee24c44b9deb8cd3272173b941ce9c901f07c6c`. The governed registry now permits optional declared JSON Schema properties while rejecting undeclared fields; required-property names must be unique strings that exist in the properties map. Regression tests were added for omitted and invalid optional values and malformed required declarations. Tests and exact-head CI have not been verified in this session.

### PR #330 — canonical Companion journal root-key validation
Draft PR https://github.com/helloinnovators1/odeistudio/pull/330, head `b980a37d0a6c4527d66ee588fc2e1aadf185516d`. The durable workspace journal now requires lowercase 64-character SHA-256 hex root keys at prepare, pending-read and receipt-read boundaries. Regression tests cover non-hex, uppercase, short, long and non-string identities. Tests and exact-head CI have not been verified in this session.

These targeted validations do not complete issue #87's broader multi-file transaction acceptance (Windows reparse-point and POSIX descriptor-relative protection, complete fault injection at every persistence boundary, and physical Windows acceptance remain open). Neither PR authorizes additional write capabilities or production actions.


### CI follow-up for PR #329
The initial Security Scanning run for PR #329 exposed the existing web dependency audit finding: Monaco's dependency tree resolved DOMPurify 3.4.17, affected by high-severity advisories. The audit log explicitly warned that `npm audit fix --force` would downgrade Monaco to 0.53.0. Instead, PR #329 now carries the targeted DOMPurify 3.5.1 override and matching lockfile resolution, following the compatibility-preserving remediation in PR #328. Latest head after this correction: `54fffe2efc405fd3575ba97223323f3c0de6a7b8`; API CI and Security Scanning push runs were pending at last poll. The earlier web audit failure is not erased; the corrected-head rerun must pass before PR #329 is accepted.

### CI state for PR #330
PR #330 head `b980a37d0a6c4527d66ee588fc2e1aadf185516d`: API CI and Security Scanning queued; API Container Build in progress at last poll. No pass is claimed.


### PR #331 — repository-intelligence search flag validation
Draft PR https://github.com/helloinnovators1/odeistudio/pull/331, head `a856ae85962b03ef8b535d0334f930a3a991615d`. Exact-search options `regex` and `case_sensitive` now require actual booleans; integer, string and null values are rejected. Parameterized regression tests were added. API CI, Security Scanning and API Container Build were pending/queued at last poll; tests and exact-head CI are not yet accepted.

### Current parallel PR check snapshot
- #329 corrected head `54fffe2efc405fd3575ba97223323f3c0de6a7b8`: targeted DOMPurify 3.5.1 override is in place; rerun API CI, Security Scanning, container build and Desktop Release workflows were pending/queued/in progress at last poll. Earlier web dependency audit failure remains part of the audit history; corrected-head green evidence is required.
- #330 head `b980a37d0a6c4527d66ee588fc2e1aadf185516d`: container build passed; API CI and Security Scanning pending/queued.
- #331 head `a856ae85962b03ef8b535d0334f930a3a991615d`: API CI, Security Scanning and container build pending/queued.
- All three remain Draft and unmerged. No tests are claimed as locally executed.


### PR #329 desktop release failure investigation and correction
Inspection of exact-head Desktop Release run `50730253284` found Linux, macOS and Windows packaging all failed in `apps/desktop/scripts/patch-node-gyp.cjs`: installed node-gyp 13.2.0 already uses native tar v8 async-iterable extraction, but the script only recognized the legacy layout and failed closed as unsupported. PR #329 now incorporates the native-layout detector and regression test already established in PR #328. New head: `86044ab109ce145779d8e3387b47e5e17d9220e4`. API CI and Security Scanning push runs `50730540832` and `50730540851` were pending at last poll. Desktop packaging must be rerun on this corrected head; the earlier three-platform failure remains recorded and is not treated as passing.


### PR #332 — Companion journal terminal receipt validation
Draft PR: https://github.com/helloinnovators1/odeistudio/pull/332
Head: `f0b733241c6811867f7f4e148c7ec099d96c6e6a`.
Added strict transaction-ID and terminal-state validation, object-only receipts, and finite-JSON serialization (`allow_nan=False`), with regression tests for malformed IDs/states and NaN/Infinity. API CI `50730682106` and Security Scanning `50730682132` were pending at the last poll. This is a narrow journal-boundary hardening change, not completion of issue #87.

### Current exact-head CI poll — 2026-12-21
- PR #329 corrected head `86044ab109ce145779d8e3387b47e5e17d9220e4`: API CI, Container Build, Desktop Release and Security Scanning were pending/queued. Earlier Desktop Release run `50730253284` failed on all three OS packaging jobs because the node-gyp patcher did not recognize native tar v8 layout; correction has been committed, but not yet verified green.
- PR #330 head `b980a37d0a6c4527d66ee588fc2e1aadf185516d`: API CI and Container Build passed; Security Scanning failed on its recorded run. A fresh security rerun `50730661841` was queued; do not mark security green until that rerun completes.
- PR #331 head `a856ae85962b03ef8b535d0334f930a3a991615d`: API CI, Container Build and Security Scanning remained queued/pending.
- All four PRs remain Draft and unmerged. No production deployment or production database changes were made.


### PR #333 — revalidation of persisted Companion recovery records
Draft PR: https://github.com/helloinnovators1/odeistudio/pull/333
Head: `223560cdacaa109a13b69a2618c74a7e5255d085`.
The pending-journal reader previously checked only the outer record shape. It now re-runs the original manifest validator over persisted patches and before-images, rechecking path safety, operation shape, base/result hashes, content encoding, duplicate paths and transaction byte/file bounds. It also validates persisted transaction identifiers. Added tampered-path and tampered-before-image tests. Pull-request workflow runs were not yet returned at the last poll. This is a targeted recovery-boundary hardening change, not completion of issue #87.

## Follow-up repository verification — 2026-12-21

### Companion journal pending-record hardening (PR #333)
- Revalidates persisted patch entries with the same payload validator used at prepare time, including paths, operations, before-image/hash consistency, duplicate-path protection, and aggregate limits.
- Validates persisted transaction identifiers before exposing recovery records.
- Regression tests tamper with persisted traversal paths and before-images and require corrupt records to fail closed.
- Follow-up style correction orders standard-library imports in the journal test module.
- Latest PR #333 head: `572fe3f564e223b43261f42b9859863033248718`.
- CI workflow discovery for this latest head returned no workflow runs at the time of inspection; do not infer a pass.
- PR remains Draft and unmerged. This is not full Companion transaction or cross-platform crash-recovery acceptance.

### PR validation snapshot — 2026-12-21
- #329 corrected head `86044ab109ce145779d8e3387b47e5e17d9220e4`: API CI and Security queued; Container and Desktop in progress at inspection.
- #330 head `b980a37d0a6c4527d66ee588fc2e1aadf185516d`: API CI and Container passed; Security failed. Requires a green exact-head rerun before readiness.
- #331 head `a856ae85962b03ef8b535d0334f930a3a991615d`: Container passed; API CI and Security queued.
- #332 head `f0b733241c6811867f7f4e148c7ec099d96c6e6a`: Container passed; API CI and Security queued.
- All listed PRs remain Draft/unmerged. Workflow states are snapshots, not final release acceptance.


## Additional validation follow-up — 2026-12-21

- PR #332 Companion terminal-receipt validation: latest commit `f7b0f34715f9f3a4dc52808023f1c375f705ada1` changes the non-object receipt failure to `TypeError` to satisfy Ruff TRY004. Exact-head API CI, container and security workflows were queued at the time this ledger note was prepared; no pass is claimed.
- PR #330 and #331 received targeted `dompurify@3.5.1` overrides in `apps/web/package.json` and matching lockfile updates to address the reported dependency-audit finding without forcing a Monaco downgrade. Their new exact-head workflows are pending/in progress.
- PR #333 persisted Companion recovery-record revalidation has a passing container build; API CI and security checks remain pending in the latest observed run snapshot.


## Desktop packaging follow-up — 2026-12-21

- PR #331 desktop packaging exposed a compatibility-script false negative: the installed node-gyp's native tar-v8 support did not match the script's source-pattern heuristic, causing all three OS packaging jobs to stop before packaging.
- PR #331 now reads the installed node-gyp package version and recognizes node-gyp 13.2+ as providing native tar-v8 support, avoiding an unnecessary source patch. Commits: `68f9d21791cdb193ecc88d458e7697c7cd3973bb` and `86b18cf00d57078ee73e9c7028d39835aca884c2`.
- This is a proposed correction only; exact-head Desktop Release and API/security workflows must pass before the issue is considered resolved.


## Desktop packaging follow-up — PR #330 and PR #331

- PR #331 exact-head Desktop Release failed because the compatibility script rejected the installed node-gyp layout before packaging. The script now checks the installed node-gyp version and recognizes native tar-v8 support in 13.2+; commit `86b18cf00d57078ee73e9c7028d39835aca884c2`. Exact-head workflows are queued/pending; not yet verified.
- The same correction has been applied to PR #330, commit `ed349a3c7ee91014cb9a66f1fcd45af35cdac8ce`. No workflow runs were visible for that exact head at the latest poll; verification is outstanding.
- PR #330's previous desktop workflow failure remains recorded against its earlier head and must not be represented as a successful packaging result.


## Desktop compatibility correction follow-up — 2026-12-21

- The first node-gyp version-detection correction was itself faulty: the version regex was over-escaped, so it did not recognize valid semantic versions. The next exact-head macOS job exposed the failure; Windows/Linux jobs were still running at the time of inspection.
- Corrected the version regex on PR #331 (`2fe7ac1553af756f7f6b46b4eb3dc7d0187fe705`) and PR #330 (`4d540ace9ebb337d4719e80c94d516ea5a71378b`).
- PR #331 exact-head API CI, container, security and desktop workflows are pending/queued. PR #330 has no visible workflow runs for the latest exact head yet. Neither PR is verified as packaging successfully.


## Desktop compatibility regression coverage — 2026-12-21

- Added unit coverage on PR #331 (`7a7b3dbb12b6bc4e1ff8c70d6ad1337f258b3aad`) and PR #330 (`a8ac35e049a327e98cd524ab37290f79bf1b91ec`) for node-gyp version detection (13.1 vs 13.2 boundary), native tar-v8 skip behavior, and fail-closed handling for unknown older layouts.
- PR #331 exact-head workflows have restarted (Desktop Release queued; API CI, Security and Container pending). PR #330's new exact-head runs were not yet visible at last poll. No packaging success is claimed until all three platform jobs pass.


## CI follow-up — 2026-12-21 (latest)

- PR #330 desktop packaging: macOS and Linux packaging jobs passed on head `a8ac35e049a327e98cd524ab37290f79bf1b91ec`; Windows job remained in progress at last poll. API/container/security workflows were still pending/in progress. No full desktop pass claimed.
- PR #331 reran all exact-head workflows after node-gyp regression tests (`7a7b3dbb12b6bc4e1ff8c70d6ad1337f258b3aad`); Desktop Release in progress, API CI/container/security queued. No pass claimed yet.
- PR #332 test suite exposed an exception-contract mismatch: non-object receipts intentionally raise `TypeError`, but tests expected `ValueError`. Corrected the tests to expect `TypeError` for non-object receipts and `ValueError` for non-finite JSON values in commit `6cacd1c0cac2ff231ce1ed0679f63b0104281ccd`. New exact-head API/container/security workflows queued/in progress.
- PR #333 API CI exposed Ruff import ordering in the new journal test module. Corrected import ordering in commit `705511cd74b87d6e72a8810e49ef4e66fd254827`; exact-head workflows pending. No test pass claimed.


## Research refresh and implementation evidence — 2026-12-21

### Additional benchmark research
- RepoCBench (2026): repository-level C code generation across 200 practical C tasks; supports language-specific repository acceptance rather than relying on Python-only coding tests. https://www.sciencedirect.com/science/article/pii/S0957417426021512
- Coding Agent Index v2.1 methodology: combines repository issue work, terminal execution and repository Q&A; reports task-level reliability, cost, tokens and time. https://artificialanalysis.ai/methodology/coding-agents-benchmarking?v=20261011
- ABC-Bench: 224 backend tasks across 8 languages and 19 frameworks, requiring containerized services and external E2E API tests. https://aclanthology.org/2026.findings-acl.1142/
- SWE-Gate: functional tests alone miss review constraints; in its reported evaluation, 221 of 644 functionally passing repairs failed review-derived constraints. https://arxiv.org/abs/2609.04167
- SWE-CC: repository governance/process policies matter in addition to output tests; reports policy violations during intermediate agent execution. https://arxiv.org/abs/2610.06193
- CodeScaleBench: paired MCP/context retrieval comparison across 370 tasks; supports measuring retrieval quality and cost against matched baselines. https://github.com/sourcegraph/CodeScaleBench/blob/public/docs/technical_reports/TECHNICAL_REPORT.md

### Implementation follow-up
- PR #330: macOS and Linux desktop packaging jobs passed on head `a8ac35e049a327e98cd524ab37290f79bf1b91ec`; Windows was still in progress at the latest poll. Container build passed; API CI and Security were queued. Not a full platform pass.
- PR #331: macOS and Linux desktop packaging jobs passed on head `7a7b3dbb12b6bc4e1ff8c70d6ad1337f258b3aad`; Windows was still in progress. Container build passed; API CI and Security were queued.
- PR #332: receipt test expectations corrected in `6cacd1c0cac2ff231ce1ed0679f63b0104281ccd`; API CI, Security and Container were pending/queued at latest poll.
- PR #333: Ruff import ordering corrected in `705511cd74b87d6e72a8810e49ef4e66fd254827`; exact-head API CI, Security and Container were pending/queued at latest poll.
- These PRs remain drafts. No merge, production deployment or production database changes were made.


### Desktop packaging completion update — 2026-12-21
- PR #330 Desktop Release run `50731997031` completed successfully for Windows, macOS and Linux on head `a8ac35e049a327e98cd524ab37290f79bf1b91ec`; release-asset publication was skipped for the draft PR. API CI and Security remained queued at latest poll; container build passed. This is desktop packaging evidence, not full PR acceptance.
- PR #331 Desktop Release run `50731983410`: Linux and macOS passed; Windows was still in progress at latest poll. Container build passed; API CI and Security queued.
- PR #332 API CI run `50732413848`: desktop-security job passed; Windows Python 3.10 test running; remaining matrix, MongoDB integration, web and smoke jobs queued. Security and container workflows queued.
- PR #333 exact-head API CI, Security and Container remained pending/queued after the import-order correction.


### Latest CI poll — 2026-12-21 (active workflows)
- PR #331 Desktop Release run `50731983410` now completed successfully for Linux, macOS and Windows; release asset publication skipped for draft. This closes the packaging matrix on this branch.
- PR #332 API CI run `50732413848`: desktop-security, Windows Python 3.10/3.12, Ubuntu Python 3.10, MongoDB integration and production-smoke-script passed; web and Ubuntu Python 3.12 were still running. Security run `50732413835`: Python and desktop dependency audits passed; CodeQL running; secret scanning and web audit queued. No overall-green claim.
- PR #333 API CI run `50732465739`: desktop-security and Windows Python 3.12 passed; Windows Python 3.10 running; other API jobs queued. Security run `50732465757`: secret scanning passed; remaining audits/CodeQL queued. Container run `50732465969` queued. No overall-green claim.
- Both #330 and #331 have successful cross-platform package jobs. Packaging success does not equal release publication or application acceptance.


### Latest verification and repository-index hardening — 2026-12-21
- PR #332 API CI run `50732413848` completed all eight jobs successfully: desktop-security, Windows/Ubuntu Python 3.10 and 3.12 matrix, MongoDB integration, web and production-smoke-script. Security run `50732413835` had Python and Desktop dependency audits passed; CodeQL was running and secret scanning/web audit queued at the latest poll. Do not describe the PR as fully green until every security job completes.
- PR #333 remained incomplete: API CI run `50732465739` had desktop-security and Windows Python 3.12 passed; other jobs queued/running. Security run `50732465757` had secret scanning passed and other jobs queued; container run `50732465969` queued.
- PR #331 was extended to reject Windows reparse-point files and directories during repository traversal. Added `_is_reparse_point` checks to both directory and file candidates and a focused helper regression test. Commits: `9a97acadedcafd924702629f46fd0af9ce825b69` (service) and `59f64d972825b08cb7950d96dce11946a80649be` (tests). New exact-head workflows: API CI `50733034626`, Desktop Release `50733034611`, Container `50733034609`, Security `50733034637`; all pending/queued at latest poll. This is not yet test-verified.
- Vercel bot reported the API deployment quota limit (>100 deployments/day) on PR #331; no deployment workaround or manual retry was attempted. Production remains unchanged.


### Security audit regression and remediation — 2026-12-21
- PR #332 API CI run `50732413848` completed all eight jobs successfully. Its Security Scanning run `50732413835` exposed a high-severity DOMPurify dependency finding (`<=3.4.18`) in the web dependency audit; `npm audit fix --force` proposed a breaking Monaco downgrade and was not used.
- Remediation was applied directly to PR #332: explicit npm override to `dompurify@3.5.1` plus matching lockfile package version, registry URL and integrity. Commits `139194ed4784ef539a2eb66c3bf385b32aa7f308` and `202f4e17bf0b8a162c7801fb7a32d30158d7a19c`. Exact-head CI had not yet appeared at the latest poll; remediation remains pending verification.
- PR #331 also now includes Windows reparse-point rejection and helper tests; exact-head workflow runs remain pending/queued. No overall-green claim for #331 or #332.


## 2026-12-21 follow-up: desktop tar v8 regression and repository indexing hardening

- PR #332's web dependency audit remediation is passing; its API container build is passing. The first desktop matrix exposed a cross-platform failure: the patch-node-gyp.cjs compatibility helper rejected the native node-gyp 13.2.0 tar async-iterable layout on macOS, Linux and Windows.
- Root cause: PR #332 was stacked on the Companion journal branch and did not contain the native-tar-v8 recognition introduced separately in PR #328. The compatibility script therefore fell through to its fail-closed legacy-layout error.
- Corrective change committed to PR #332:
  - 0359243dd5783288d254fe424f3332f9233de72a: add native tar v8 async-iterable recognition and regression fixture.
  - 38e6207cbe0f3c9ed754252c7db177b867abab4e: add native-layout regression test.
  - cf04d82ea31355dde4c62a65c90b26420532d6b3: correct the regular-expression matcher for whitespace and literal dots.
- Exact-head workflows for the latest PR #332 commit must pass before this correction is accepted. Earlier PR #332 run 50733153777 failed desktop packaging on all three platforms; do not report it as passed.
- PR #331 additionally received Windows reparse-point exclusion:
  - 9a97acadedcafd924702629f46fd0af9ce825b69
  - 59f64d972825b08cb7950d96dce11946a80649be
  - API CI, Desktop Release and Security workflows were pending at last inspection; its prior Container Build passed.
- PR #333 persisted Companion recovery validation remains open; prior API and security checks were incomplete at last inspection.
- All affected PRs remain Draft and unmerged. No production deployment, traffic switch, production database mutation or release publication was performed.

- Follow-up: PR #331 desktop release matrix completed successfully on its exact tested head (Linux/macOS/Windows); API CI and CodeQL were still running at last poll, while secret scanning and all dependency audits passed.
- PR #332's corrected native tar v8 detector is committed at cf04d82ea31355dde4c62a65c90b26420532d6b3; exact-head desktop packaging rerun is in progress. No success is claimed until all three platforms finish.
- PR #333 had an inherited web dependency audit failure. The same targeted DOMPurify 3.5.1 override and lockfile resolution were added in commits 166cb5a74e678b6c714df876f50549c8ea35b9c0 and 92bcd67aa6c5cfa518c4a2101034f7af088cb07a; new exact-head security CI remains pending.


## 2026-12-21 latest exact-head CI poll

- PR #332 commit cf04d82ea31355dde4c62a65c90b26420532d6b3: Desktop Release run 50733499680 has Linux packaging passed; Windows and macOS packaging were still in progress at the latest poll. API CI 50733499661 and Security Scanning 50733499687 remained pending; Container Build 50733499742 was queued. This is not a full green matrix yet.
- PR #333 DOMPurify remediation commit 92bcd67aa6c5cfa518c4a2101034f7af088cb07a: API CI 50733581793 and Container Build 50733581786 queued; Desktop Release 50733581812 in progress; Security Scanning 50733581855 queued. The web audit fix is not yet accepted until the new security run completes.
- PR #331 Windows reparse-point hardening commit 59f64d972825b08cb7950d96dce11946a80649be: Desktop Release 50733034611 and Container Build 50733034609 passed; API CI 50733034626 queued and Security Scanning 50733034637 in progress.
- Upstream node-gyp 13.2.0 release notes confirm tar 8.0.2 and the change to read the complete download after extraction. Reference: https://github.com/nodejs/node-gyp/releases (v13.2.0, 2026-12-08).
- No PR was merged; no production deployment, production DB write, traffic switch, release asset publication or quota workaround occurred.


## 2026-12-21 PR #333 desktop regression follow-up

- Fresh inspection of PR #333 Desktop Release run 50733581812 showed Windows, macOS and Linux packaging all failed at `npm run patch:node-gyp`; the helper did not recognize upstream node-gyp 13.2.0's async-iterator downloader layout.
- Corrected PR #333 branch `fix/companion-journal-pending-payload-revalidation-20261221`:
  - 29dc55aae01cd3b490cf4c8e1001a573c08d86ef: recognize the upstream native tar 8 shape (`input: source.iterator({ destroyOnReturn: false })`, `await finished(source.resume())`, `await tar.extract({`) without modifying the already-compatible source.
  - c21f87b006207ac7af9ecf041ee52fe97041142a: add regression coverage proving the upstream native layout is recognized and left unchanged.
- The correction is committed but no new exact-head workflow run was returned at the time of this update. It must not be described as CI-verified.
- PR #332 corrected branch: latest known desktop run 50733499680 had Linux pass, Windows/macOS still in progress at last poll; API CI pending; container build passed. Security checks queued.
- PR #331: desktop and container builds passed; security scanning passed; API matrix had web, Windows, production smoke and MongoDB integration pass, with Ubuntu Python 3.10/3.12 still queued at last poll.
- PR #333 dependency remediation was not yet fully verified: previous desktop matrix failed all three platforms, and API/security/container checks remained incomplete. New native-layout fix is awaiting fresh CI.
- All affected PRs remain Draft and unmerged; production deployment and database mutation remain blocked.


## PR #333 follow-up — exact commit workflow dispatch

- Follow-up commits on `fix/companion-journal-pending-payload-revalidation-20261221`: `29dc55aae01cd3b490cf4c8e1001a573c08d86ef` (recognize upstream node-gyp 13.2.0 native tar v8 async-iterator implementation) and `c21f87b006207ac7af9ecf041ee52fe97041142a` (regression test).
- Exact commit `c21f87b006207ac7af9ecf041ee52fe97041142a` has API CI run `50733871815` and Security Scanning run `50733871617` dispatched in pending state. GitHub returned no jobs yet; therefore no test result is available and no pass is claimed.
- PR #333 remains Draft. The complete desktop packaging matrix has not yet rerun on the corrective commit. Keep release publication skipped and do not merge until exact-head API, security, container and Windows/macOS/Linux desktop checks complete successfully.


## PR #333 native tar fixture fidelity follow-up

- Commit `d3d8b57a3e2d6587a91b2d3770cf50b6fec16e19` changes the native node-gyp tar v8 regression fixture to join source lines with actual newline characters rather than literal backslash-n characters. This makes the fixture reflect a real `install.js` source file.
- Exact current PR #333 head is `d3d8b57a3e2d6587a91b2d3770cf50b6fec16e19`. No workflow runs were returned for this new head at the time of recording; do not infer CI success from the prior head.
- Prior exact head `c21f87b006207ac7af9ecf041ee52fe97041142a`: Container Build passed; Desktop Linux passed while macOS was in progress and Windows queued; API CI remained in progress/queued; Security had no job results returned. Re-run all required checks on the new exact head.
- PR remains Draft/unmerged; Vercel bot reports API deployment rate-limit failures. No quota workaround or production deployment was attempted.


## CI reconciliation — 2026-12-21 follow-up

- PR #331 head `59f64d972825b08cb7950d96dce11946a80649be`: API CI, API Container Build, Desktop Release (Windows/macOS/Linux packaging), and Security Scanning all completed successfully. PR remains Draft/unmerged; this validates the scoped repository-index search-flag and reparse-point changes, not the entire repository-intelligence roadmap.
- PR #330 head `a8ac35e049a327e98cd524ab37290f79bf1b91ec`: API CI, API Container Build, Desktop Release (Windows/macOS/Linux packaging), and Security Scanning all completed successfully. PR remains Draft/unmerged; scoped root-key boundary hardening only, not complete Companion recovery acceptance.
- PR #332 head `cf04d82ea31355dde4c62a65c90b26420532d6b3`: API Container Build and Desktop Release completed successfully; API CI has two completed successful jobs and remaining jobs queued; Security has web audit, secret scan and desktop audit passed while CodeQL and Python audit remain in progress.
- PR #333 exact head `d3d8b57a3e2d6587a91b2d3770cf50b6fec16e19`: Desktop packaging all three platforms in progress; API CI has Windows Python 3.10 in progress and remaining jobs queued; Container Build queued; Security returned no job results. Do not claim green until exact-head workflows complete.
- PRs #330–#333 remain Draft/unmerged. No production deploy or production data mutation.


## Core lifecycle acceptance reconciliation — 2026-12-21

- Issue #88 remains the authoritative NEXUS governed-loop acceptance gate: authenticated plan/approval/worker/continuation/proposal/review/apply/test/diagnostic/repair/owner-acceptance journey; fault injection for restart, lease expiry, duplicates, concurrency, cancellation and provider timeout; hardened worker-only command execution; recorded command/environment/exit/artifact evidence. Existing feature-stack evidence (#200, #202, #216–#241) advances the implementation but does not close the end-to-end acceptance.
- Issue #87 remains the authoritative Companion multi-file transaction gate: exact manifest and approval binding, durable journal/before-images, atomic replacement, ordered commit/reverse rollback, idempotent receipts, crash recovery, external-edit conflict detection, Windows reparse/POSIX descriptor-relative protections, bounded transactions and fault injection at journal/write/rename/flush boundaries.
- PR #330 and #331 exact-head API CI, container, security and desktop packaging workflows all passed. These are narrow validation fixes, not closure of issues #87/#86.
- PR #332: container and desktop release workflows passed; API CI and security still have queued/in-progress jobs at last poll.
- PR #333: latest exact head has Desktop, API CI, Container and Security workflows queued/in-progress; no full green claim.
- Work in this session updated this ledger and corrected PR #333's native tar v8 fixture to use actual newlines. No further code change to #87 or #88 is claimed in this session; their next implementation increments remain separately tracked rather than implied complete.


## Latest PR #333 exact-head workflow poll — 2026-12-21

- Exact head `d3d8b57a3e2d6587a91b2d3770cf50b6fec16e19` API Container Build completed successfully (`build-and-smoke`).
- Desktop Release: Linux and macOS packaging passed; Windows packaging remains in progress.
- API CI: web, MongoDB integration and Windows Python 3.10 passed; Windows Python 3.12 remains in progress; Ubuntu Python 3.10/3.12, desktop-security and production-smoke-script remain queued.
- Security Scanning: five jobs are queued; no security pass is claimed.
- PR #333 remains Draft/unmerged. Do not promote to ready/merge until all required exact-head checks complete and independent review is satisfied.


## Workflow reconciliation follow-up — 2026-12-21

### PR #332
- Exact-head API CI run `50733499661`: desktop-security, Windows Python 3.10, MongoDB integration, production-smoke-script, Ubuntu Python 3.12, Windows Python 3.12 and Ubuntu Python 3.10 passed; web job remains in progress.
- Exact-head Security run `50733499687`: Web dependency audit, CodeQL Python/TypeScript, secret scanning, Python dependency audit and Desktop dependency audit all passed.
- API CI is not fully green until the web job completes. PR remains Draft/unmerged.

### PR #333
- Exact-head Desktop Release: Linux and macOS passed; Windows remains in progress.
- API CI: web, MongoDB integration, Windows Python 3.10 and Windows Python 3.12 passed; Ubuntu Python 3.10 remains in progress; Ubuntu Python 3.12, desktop-security and production-smoke-script remain queued.
- API Container Build passed. Security: Desktop dependency audit passed; web/Python audits, secret scanning and CodeQL remain queued.
- No full-green claim. PR remains Draft/unmerged pending exact-head checks and independent review.

## Active acceptance priorities reaffirmed

- Issue #88 remains open until the complete authenticated plan/approval/worker/proposal/approval/Companion apply/fresh-snapshot/test/repair/owner-acceptance journey is fault-injection tested.
- Issue #87 remains open until multi-file journal, rollback, crash recovery, external-edit conflict, POSIX/Windows path safety and durable receipt acceptance pass.
- Issue #86 remains open: current Python AST support is bounded, on-demand, single-file inspection; it is not multi-language repository indexing or a verified semantic retrieval service.


## Follow-up workflow poll — 2026-12-21 (latest observed)

### PR #332
- API CI run `50733499661` has now completed all eight jobs successfully, including the web job (previously in progress).
- Security run `50733499687` completed all five jobs successfully. This includes web/Python/desktop dependency audits, secret scanning and CodeQL.
- This records workflow completion only; PR remains Draft/unmerged pending review and merge requirements.

### PR #333
- API CI run `50734217303`: web, MongoDB integration, Windows Python 3.10/3.12, Ubuntu Python 3.10 and desktop-security passed; Ubuntu Python 3.12 remains queued and production-smoke-script remains in progress.
- Desktop Release run `50734217214`: Linux and macOS passed; Windows remains in progress.
- Security run `50734217256`: desktop dependency audit and secret scanning passed; web/Python audits and CodeQL remain queued.
- API Container Build passed in the preceding poll. No full-green claim is made for PR #333.
- PR #333 remains Draft/unmerged pending exact-head completion and independent review.


## Exact-head CI reconciliation correction — PR #333 — 2026-12-21

A subsequent poll of all four workflow runs for exact head `d3d8b57a3e2d6587a91b2d3770cf50b6fec16e19` supersedes the earlier in-progress/queued snapshot above:

- API CI run `50734217303`: completed successfully; all jobs passed.
- API Container Build run `50734217350`: completed successfully.
- Security Scanning run `50734217256`: completed successfully; all jobs passed.
- Desktop Release run `50734217214`: completed successfully; Windows, Linux and macOS packaging passed. The separate `Publish GitHub release assets` job was skipped by workflow design and is not a packaging failure.
- PR #333 remains Draft and unmerged. Green workflows do not complete issue #87 crash-recovery, device acceptance, independent review or branch-protection requirements.
- A Vercel bot comment on the PR reports deployment blocked by the free-tier daily deployment limit. No quota workaround or repeat deployment attempt is authorized; deployment remains deferred.


## Exact-head CI reconciliation correction — PR #332 — 2026-12-21

A fresh poll confirms all four workflow runs for the PR #332 head `cf04d82ea31355dde4c62a65c90b26420532d6b3` completed successfully:

- API CI run `50733499661`: success.
- API Container Build run `50733499742`: success.
- Security Scanning run `50733499687`: success.
- Desktop Release run `50733499680`: success.
- PR #332 remains Draft/unmerged pending independent review, protected-branch requirements and the broader issue #87 acceptance criteria.


## Repository-wide open PR inventory refresh — 2026-12-21

A fresh GitHub open-PR inventory confirms active work across these streams:

- NEXUS: #308, #316, #320, #321, #329; broader governed lifecycle remains tracked by issue #88.
- Companion/workspace: #300, #301, #326, #330, #332, #333; full transaction and crash recovery remains issue #87.
- Repository intelligence/retrieval: #303, #322, #323; multilingual symbols, references and dependency graph remain issue #86.
- MAC/MAD/ODID: #317, #318, #319, #324, #325, #327.
- Training and Studio/Desktop: #252, #255, #312, #328.
- MCP/tool validation and release integration: #302, #304, #307, #311, #313.
- Global typography: #314 and #315.
- Global research and status documentation: #297, #305, #306.

This is an open-PR snapshot, not a declaration that these PRs are complete, independent, or merge-ready. Focused CI success does not close the module-level acceptance issues. Keep Draft PRs unmerged pending review and protected-branch checks. Keep NEXUS write-capable tools disabled until the authenticated approval, execution, recovery and independent-verification lifecycle passes.

The inventory does not establish that every repository defect has been discovered. Remaining implementation and integration gaps must continue to be found through code inspection, tests, security review and cross-module acceptance.


## Exact-head CI evidence refresh — 2026-12-21

Re-polled GitHub Actions by exact commit SHA for three active hardening PR heads:

- PR #333, head `d3d8b57a3e2d6587a91b2d3770cf50b6fec16e19`: API CI run 50734217303 passed; API Container Build 50734217350 passed; Security Scanning 50734217256 passed; Desktop Release 50734217214 passed (Windows, macOS and Linux packaging; release asset publication remains skipped).
- PR #332, head `cf04d82ea31355dde4c62a65c90b26420532d6b3`: API CI 50733499661 passed; API Container Build 50733499742 passed; Security Scanning 50733499687 passed; Desktop Release 50733499680 passed (release asset publication remains skipped).
- PR #331, head `59f64d972825b08cb7950d96dce11946a80649be`: API Container Build 50733034609 passed; Desktop Release 50733034611 passed; API CI 50733034626 passed; Security Scanning 50733034637 passed.

These results apply only to the listed exact heads and workflows. All three PRs remain open Draft work; CI success is not independent review, merge approval, whole-issue acceptance, or production deployment. Vercel bot comments on #333 report the free-tier daily deployment limit, so no deployment retry or quota workaround was attempted.


## New repository-intelligence hardening PR — 2026-12-21

- PR #334, `fix/repository-analysis-max-chunks-strict-type-20261221`, head `43f87154b1d48a2417994ab1d50d77269ebc2d5a`: `analyze_repository` now requires `max_chunks` to be a non-boolean integer in the supported range 1–2,000. Regression coverage rejects booleans, floats, strings, null and out-of-range values, and accepts a valid integer.
- Scope is a focused input-validation hardening for issue #86. It does not deliver multilingual parsing, Tree-sitter, or complete repository-intelligence acceptance.
- PR #334 is Draft and unmerged. At the time of this ledger update, no workflow runs were yet returned for the exact head; CI status is therefore pending/unverified, not passed.

## Current-session implementation activity

The repository work in this session includes the two documentation reconciliation commits recorded above and PR #334's focused feature-code change plus tests. No production deployment, database mutation, secret change, merge or enablement of NEXUS write-capable tools occurred.


### PR #334 workflow update — 2026-12-21

Exact head: `43f87154b1d48a2417994ab1d50d77269ebc2d5a`.
- API Container Build: completed successfully (run 50735528205).
- Security Scanning: in progress at last poll (run 50735528170).
- API CI: queued at last poll (run 50735528290).
- No overall green status is claimed while required workflows remain unfinished.


### PR #334 follow-up — CI findings corrected (2026-12-21)

PR #334 initial exact-head validation exposed two inherited issues, both corrected on its feature branch:
- Ruff import-order failure in `apps/api/tests/test_repository_intelligence.py` corrected.
- Web dependency audit failure from Monaco's transitive DOMPurify <=3.4.18 corrected by inheriting the repository's targeted `dompurify@3.5.1` override and matching lockfile from PR #328. No forced Monaco downgrade was used.

Latest PR #334 head: `8964ba6742bd5b8dd9b5c3895ade4408156ff638`. New exact-head workflows had not yet appeared at the time of this update; validation remains pending. Previous exact-head API Container Build passed, while Security Scanning failed on the dependency finding and API CI failed on Ruff import order. These failures are recorded as corrected in code, not yet as re-verified.


### PR #334 desktop packaging follow-up — 2026-12-21

The exact-head Desktop Release workflow for `8964ba6742bd5b8dd9b5c3895ade4408156ff638` failed on Linux, Windows and macOS at `patch:node-gyp`: the branch still contained the legacy-only detector and rejected node-gyp 13.2.0's native tar v8 async-iterable extraction layout. Corrected by carrying forward the native-layout detector and regression fixture from PR #328.

Commits on PR #334 branch:
- `ed4f478281da14ab8a0961b76d3a7914144b8ecb` — recognize native node-gyp tar v8 extraction layout.
- `3adfdc7c656fa1107b7efd0a6c82bd27445884c0` — regression test verifies native layout is detected and left unchanged.

Latest PR #334 head: `3adfdc7c656fa1107b7efd0a6c82bd27445884c0`. New exact-head workflows had not yet appeared at the time of this update; Desktop packaging, API CI and Security Scanning remain unverified on this latest head.


## Research refresh and repository activity — 2026-12-21

### Additional research references reviewed
- **Anthropic, “Harness design for long-running application development” (2026-03-24):** planner/generator/evaluator separation, decomposed tasks and structured handoff artifacts for long-running work. Apply as design evidence for NEXUS planning, implementation and independent verification; do not treat it as a reason to add a competing orchestration framework. https://www.anthropic.com/research/harness-design-long-running-apps
- **A Survey of Software Engineering Agent Benchmarks (2026-11):** maps benchmark tracks across development, issue resolution, test writing, configuration/operations, conformance and sustained composite work. Use it to avoid evaluating NEXUS on patch tests alone. https://www.preprints.org/manuscript/202611.3099
- **E2E-SWE (2026-09-29):** evaluates complete repository generation across 186 tasks and 11 languages; reported pass@1 varies substantially across evaluated models. Supports adding whole-repository build/install/hidden-test acceptance alongside localized repair tests. https://arxiv.org/abs/2609.38335
- **SecRepoBench (2026):** evaluates correctness and security together for repository-context code completion across 318 tasks in 27 C/C++ repositories and 15 CWE categories. Supports paired functional/security checks for any future write-capable agent workflow. https://doi.org/10.1145/3786181.3788703
- **CodeScaleBench (2026-03-05):** evaluates repository-scale work with and without code-intelligence MCP retrieval; its reported paired results support measuring retrieval precision, recall, cost and task outcomes rather than assuming more context is better. https://github.com/sourcegraph/CodeScaleBench/blob/public/docs/technical_reports/TECHNICAL_REPORT.md
- **Security Architecture for the Agentic SDLC (2026-08-05):** highlights runtime identity, authorization, sandboxing and human approval for agents handling untrusted repository content. Treat as secondary industry guidance; align implementation to established least-privilege and zero-trust controls. https://www.augmentcode.com/guides/security-architecture-agentic-sdlc

### PR #335 exact-head correction and verification — 2026-12-21
PR #335 (fix/repository-analysis-path-collisions-20261221) received additional fixes after exact-head CI exposed Ruff TRY004: malformed file collections and malformed file records must raise TypeError rather than ValueError. The implementation and regression test were corrected.

Exact head 50616f645e9af0f6d17c506386ed97411ee35620:
- API CI run 50754724792: passed (all eight jobs, including MongoDB integration).
- API Container Build run 50754724717: passed.
- Security Scanning run 50754724695: passed (all five jobs).
- These results apply to that exact head only.

A further inspection found the dot-only path . could pass PurePosixPath normalization despite not representing a file. The validator now rejects paths with no normalized path components, and the regression parameter set includes .

Latest PR #335 head: c1162b9afb210417fc8f16387057f81903e64c7a. New exact-head workflows had not yet appeared at the time of this update; this latest correction is pending CI. PR #335 remains Draft/unmerged. No production data, credentials, deployment settings or NEXUS write-capable tools were changed.

### Parallel programme status
Continue the active NEXUS lifecycle, Companion transaction/recovery, repository intelligence, MAC, MAD, ODID, model-provider/training, MCP/Skills, Studio/Desktop, automation and CI/CD workstreams. Do not close issue acceptance based solely on focused unit tests or green CI. Preserve the existing gates: no NEXUS write capability before full authenticated approval/recovery/verification acceptance; no training execution before worker isolation and evaluation acceptance; no production cutover before MongoDB, identity, provider and authenticated end-to-end readiness evidence.


### Companion journal receipt validation PR — 2026-12-21

- PR #336: https://github.com/helloinnovators1/odeistudio/pull/336
- Branch: fix/companion-journal-receipt-validation-20261221
- Base: fix/companion-journal-pending-payload-revalidation-20261221 (stacked on PR #333)
- Exact head: 8850eba71719a0138922129c3d2dcd363666e6ac
- Changes: validate transaction ID and terminal-state types before writing; require object receipts; reject NaN/Infinity during serialization; validate persisted receipt size, JSON object shape, state and pending/terminal consistency during reads; add regression tests for malformed IDs, non-object receipts, non-finite JSON, malformed JSON and invalid stored states.
- Scope: focused issue #87 hardening. Does not establish complete crash-safe multi-file acceptance or enable NEXUS write tools.
- PR #336 is Draft/unmerged and mergeable at creation. No exact-head workflow runs were returned at the time of this record; checks are pending/unverified.

### PR #335 latest path-validation follow-up — 2026-12-21

Latest head: c1162b9afb210417fc8f16387057f81903e64c7a.
- API Container Build run 50755000062: passed.
- API CI run 50755000333: queued at latest poll.
- Security Scanning run 50755000043: in progress at latest poll.
- The previous head 50616f645e9af0f6d17c506386ed97411ee35620 passed API CI (8 jobs), container build and security scanning (5 jobs), but the dot-only path rejection added after that head still requires its own exact-head verification.
- PR #335 remains Draft and unmerged.


### Companion receipt/state consistency follow-up — 2026-12-21

PR #336 received additional tests in commit `42a0ba3b29ecae0d9464e1c72e1774762c4b3678`:
- Pending records must not carry a terminal receipt.
- Committed, recovered and conflict records must carry a valid terminal receipt.
- Non-string terminal state inputs are rejected.
- Tests mutate persisted SQLite rows to exercise inconsistent state/receipt combinations.

PR #336 current exact head: `42a0ba3b29ecae0d9464e1c72e1774762c4b3678`. GitHub reported the PR head as mergeable and Draft. The workflow-run query had not yet returned runs for this newest commit at the time of this update; exact-head checks are therefore unverified. Earlier head `8850eba71719a0138922129c3d2dcd363666e6ac` had a passing container build, API CI in progress and security queued. Do not carry those results forward to the newer head.


### Latest CI and Companion journal follow-up — 2026-12-21

#### PR #335 exact-head result
For head `c1162b9afb210417fc8f16387057f81903e64c7a`:
- API CI run 50755000333: passed.
- API Container Build run 50755000062: passed.
- Security Scanning run 50755000043: passed.
- Desktop Release workflow was not present in the returned exact-head run set; desktop packaging is not claimed for this head.
- PR remains Draft/unmerged.

#### PR #336 lint correction and additional tests
- Initial exact-head API CI run 50755260275 failed across Linux/Windows Python 3.10/3.12 lint jobs because Ruff TRY004 required TypeError for a malformed persisted receipt object. The root cause was one ValueError in receipt revalidation.
- Corrected in commit `8fc47bd4db6e8fc6c3ff2eab83ac8ee464e10b9f` to raise TypeError; the receipt corruption boundary wraps it as WorkspaceJournalError.
- Added tests for oversized persisted receipt JSON and invalid receipt lookup transaction IDs in commit `d242f5e887a0bd61f1694d4954a4307ee18b1681`.
- Latest PR #336 head is `d242f5e887a0bd61f1694d4954a4307ee18b1681`. No workflow runs were returned for this head at the latest poll; exact-head CI remains unverified.
- PR #336 remains Draft/unmerged. This work does not close issue #87 or establish complete multi-file crash-recovery acceptance.


#### PR #336 latest receipt-hardening coverage — 2026-12-21

Latest head: `83148e650bbd0b0ac401c9a133935614d50c562f`.
- Added guards for excessively nested receipt values during serialization and parsing; RecursionError is converted to a validation failure / corrupt-journal error rather than escaping the journal boundary.
- Added regression tests for nested JSON and persisted nested payloads, in addition to oversized receipts and invalid lookup transaction IDs.
- Exact-head workflows now queued/pending:
  - API CI push run 50755824761; PR run 50755830528.
  - Security Scanning push run 50755824758; PR run 50755830392.
  - API Container Build PR run 50755830374.
- No passing result is claimed for this head until these runs complete.


### PR #336 exact-head remediation and CI verification — 2026-12-21

Latest head: `bd158d1f7fc7a0d8b47461db4369ee3d17c4ea42`.
- Added a deterministic maximum receipt nesting depth (64) enforced both before JSON serialization and after persisted JSON parsing. This avoids relying on implementation-dependent Python JSON recursion limits.
- Corrected the malformed persisted-state test to use SQLite `PRAGMA ignore_check_constraints = ON` within the test connection, deliberately simulating on-disk corruption without weakening the production table constraint.
- Exact-head API CI run 50756678873: passed.
- Exact-head API Container Build run 50756678828: passed.
- Exact-head Security Scanning run 50756678867: passed.
- All three results apply only to this exact head. PR #336 remains Draft/unmerged. Desktop workflow was not present in the returned exact-head run set.
- This is focused journal hardening, not complete issue #87 acceptance: multi-file atomicity, fault-injected crash recovery, Windows/POSIX parity and independent review remain open.
- No production data, credentials, deployments or write-capable NEXUS tools were changed.


#### PR #336 exact-head job-level detail

The three passing workflows above comprised:
- API CI: Ubuntu and Windows Python 3.10/3.12 test jobs, MongoDB integration, web, desktop security and production smoke script — all passed.
- API Container Build: build-and-smoke — passed.
- Security Scanning: CodeQL Python/TypeScript, desktop dependency audit, Python dependency audit, secret scanning and web dependency audit — all passed.

This is the full returned job set for those three workflows. No Desktop Release packaging workflow was returned for this head; do not infer native package acceptance from the desktop-security job.


### Research refresh and parallel remediation — 2026-12-21

#### New research references and implications
- Trustworthiness of Coding Agents: A Software Development Lifecycle-Oriented Survey (2026-12-07): https://arcxiv.org/abs/2612.11858. Surveys 344 primary studies across requirements, design, implementation, verification and retrospection. Implication: ODEI must make claims stage-specific and evidence-backed; passing output tests does not establish process-level trustworthiness.
- A focused survey of code agent security: Attacks, defenses, and evaluation (Information and Software Technology 199, November 2026): https://www.sciencedirect.com/science/article/pii/S0950584926002776. Implication: assess cross-tool, memory, MCP and supply-chain attack chains with prevention, detection, containment and recovery controls.
- ABC-Bench (Findings of ACL 2026): https://aclanthology.org/2026.findings-acl.1142/. Covers repository-level backend tasks, containerized service instantiation and external API tests. Implication: include deployed-service/API acceptance in ODEI agent evaluation.
- OmniCode (Findings of ACL 2026): https://aclanthology.org/2026.findings-acl.2020/. Covers bug fixing, test generation, code review fixes and style fixes across Python, Java and C++. Implication: expand ODEI's regression benchmark beyond patch correctness.
- Google Cloud, Designing Better Loops (2026-12-12): https://cloud.google.com/blog/topics/developers-practitioners/designing-better-loops-how-to-build-reliable-guardrails-for-multi-agent-coding. Implication: independent answer keys, mutation gates and controlled workspace/merge boundaries should be part of agent acceptance.
- Terminal-Bench 4.0 (updated 2026-12-09): https://www.vals.ai/benchmarks/terminal-bench-4. Implication: use multi-step terminal workloads and trajectory evidence, not only single-function tests.

#### PR #337 — strict Companion lease timeout validation
- URL: https://github.com/helloinnovators1/odeistudio/pull/337
- Branch: fix/companion-lease-timeout-validation-20261221
- Exact head: a69a2e5ad41c36299822cb252cbec9ce5c1d9f39
- Reject booleans, non-numeric values, NaN/infinity and out-of-range timeout values; add invalid-input and boundary tests.
- Exact-head API CI run 50760135677: passed all eight returned jobs (web, Windows and Ubuntu Python 3.10/3.12, production smoke script, desktop security, MongoDB integration).
- Exact-head API Container Build run 50760135644: build-and-smoke passed.
- Exact-head Security Scanning run 50760135666: CodeQL Python/TypeScript, desktop dependency audit, Python dependency audit, secret scanning and web dependency audit all passed.
- PR remains Draft/unmerged. This focused increment does not prove complete Companion crash recovery or platform release acceptance.

#### PR #338 — strict MAD worker heartbeat state validation
- URL: https://github.com/helloinnovators1/odeistudio/pull/338
- Branch: fix/mad-heartbeat-state-type-validation-20261221
- Exact head: 306828dff9565ff10c482d11e9bd48bef0456022
- Validate heartbeat state is a string before set membership; add tests for null, list, dict, numeric and boolean values to prevent unhandled TypeError.
- Exact-head API CI, container build and security scanning were queued after PR creation; results are pending and must be checked against this exact commit.
- PR remains Draft/unmerged. This does not establish live MAD telemetry, alert delivery or production SLO acceptance.

#### Global status note
The 20-domain programme remains active. Continue NEXUS, Companion, repository intelligence, MAC, MAD, ODID, model-provider/training, MCP/skills, Studio/Desktop, automation and CI/CD work in parallel. Do not infer merged/production readiness from Draft PRs or focused green workflows. Keep NEXUS write capability, training execution and production cutover gated on their respective security, recovery, isolation, identity, database and authenticated end-to-end acceptance.


## Exact-head NEXUS and dependency remediation refresh — 2026-12-21

### PR #339 — NEXUS agent request validation
- URL: https://github.com/helloinnovators1/odeistudio/pull/339
- Branch: `fix/nexus-agent-runtime-input-types-20261221`
- Head observed: `69422b87810e74bfcfd651c68f13575ff1784f56`.
- Validates task, model and mode types before string operations/policy checks; bounds model/mode identifiers; uses normalized values in provider calls and lifecycle audit events; adds malformed-input regression tests.
- Earlier exact-head API CI run 50763445699 passed; API Container Build run 50763445663 passed.
- Earlier exact-head Security Scanning run 50763445661 failed at Web dependency audit: DOMPurify 3.4.17 was resolved through Monaco and matched GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j. Other returned security jobs (CodeQL Python/TypeScript, Secret scanning, Desktop dependency audit, Python dependency audit) passed.
- PR #339 was subsequently retargeted to `fix/desktop-node-gyp-native-tar8-and-dompurify-audit-20261221`, the remediation branch used by PR #328, which pins DOMPurify 3.5.1. The earlier workflow results predate this base change and are not evidence for the updated merge head. Fresh exact-head checks remain required.
- PR #339 remains Draft/unmerged. This is request-boundary hardening, not completion of encrypted continuation, atomic one-use approval consumption, restart recovery or full governed execution. NEXUS write-capable tools remain disabled.

### PR #328 — Desktop native tar v8 and DOMPurify remediation
- URL: https://github.com/helloinnovators1/odeistudio/pull/328
- Branch: `fix/desktop-node-gyp-native-tar8-and-dompurify-audit-20261221`.
- Handles node-gyp 13.2.0 native tar v8 async-iterable extraction without applying a legacy stream patch; adds a regression fixture; updates the web dependency override/lockfile to DOMPurify 3.5.1.
- PR remains Draft/unmerged. Exact-head dependency audit and native packaging acceptance must be refreshed before claiming the remediation verified.

### Parallel Companion validation evidence
- PR #337 (https://github.com/helloinnovators1/odeistudio/pull/337), head `a69a2e5ad41c36299822cb252cbec9ce5c1d9f39`, rejects boolean/non-numeric/NaN/infinite/out-of-range workspace lease timeouts and adds boundary tests.
- Exact-head API CI run 50760135677 passed; API Container Build run 50760135644 passed; Security Scanning run 50760135666 passed.
- PR #337 remains Draft/unmerged. It does not close issue #87 or prove multi-file crash recovery, cross-process lease exclusion or Windows/POSIX parity.

### Current release and safety interpretation
- Do not merge these Draft PRs solely because earlier focused workflows passed. Refresh checks against each current final merge head and obtain independent review.
- Do not retry Vercel deployments while the account's free daily deployment quota blocks them; no quota workaround is appropriate.
- Continue independent work on NEXUS lifecycle, Companion transactions, repository intelligence, MAC, MAD, ODID, training, MCP/skills, Studio/Desktop and CI/CD. Keep production, training and write-capable tools gated by their distinct acceptance evidence.
- This ledger is an evidence snapshot, not proof that every defect has been discovered or every module is complete.
