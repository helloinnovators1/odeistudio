# ODEI Studio ecosystem research and implementation refresh

Snapshot: 2026-12-21. Repository: helloinnovators1/odeistudio. Product identity: ODEI Studio; Zuri OS is integration/deployment-host context.

## Global research programme

| Domain | Research patterns | ODEI application |
|---|---|---|
| AI-native IDEs | Cursor, Claude Code, Qoder, Copilot, VS Code | Responsive IDE, repository context, agent modes and approvals |
| Autonomous coding | OpenHands, SWE-agent, Aider, Continue, Cline | Bounded issue-to-plan, patch, test and evidence loop |
| Orchestration | LangGraph, AutoGen, CrewAI | Durable state, delegation, checkpoint/recovery; preserve ODEI authority |
| Cloud models | OpenAI, Anthropic, Gemini, DeepSeek, Groq, Mistral, Azure, Together, Fireworks | Provider registry, routing, usage and budgets |
| Local inference | Ollama, LM Studio, vLLM, llama.cpp | Local discovery, health and capability routing |
| Retrieval | Qdrant, embeddings, ASTs, symbol/dependency graphs | Tenant-bound indexing, provenance, freshness and hybrid retrieval |
| Tool ecosystem | MCP, skills, browser automation | Typed schemas, allowlists, scoped credentials and untrusted-content controls |
| Identity | OIDC, OAuth, JWT/JWKS, RBAC | Exact principal, tenant, project and resource binding |
| Deployment | Vercel, VPS, Docker, Kubernetes | Governed plans, workers, readiness and rollback |
| Infrastructure | KMS, secret managers, DNS, TLS, cloud APIs | MAC provider manager, server-side secret references and rotation |
| Observability | OpenTelemetry, metrics, traces, SLOs | MAD telemetry, MTTR, incidents and rollback correlation |
| Training | Dataset governance, isolated workers, checkpoints, evaluation | Signed jobs, resource limits, model registry and promotion gates |
| Desktop | Electron, secure IPC, native packaging | Windows/macOS/Linux companion and release acceptance |
| Multimodal | Vision, STT/TTS, WebRTC, realtime audio/video | Safe attachments, dictation, live voice and sampled video |
| Automation | Durable queues, schedulers, leases, idempotency | Restart-safe jobs, cancellation and bounded concurrency |
| Security | Zero-trust, sandboxing, supply-chain security, audit | Least privilege, one-use approvals, fencing and evidence |
| CI/CD | GitHub Actions, CodeQL, dependency and secret scans | Exact-head gates, release protection and independent review |
| Product UX | IDE shells, agent workspaces, settings systems | Studio, Projects, Repositories, NEXUS and Settings |
| Developer experience | Diagnostics, code intelligence, test automation | Repository onboarding, traceable failures and repair |
| Evaluation | SWE-bench family, E2E-SWE, SecRepoBench, Terminal-Bench | Functional, security, trajectory and end-to-end acceptance |

Architecture decision: reuse patterns and adapters without installing a competing orchestration authority. ODEI retains its MongoDB-backed task, approval, tenant-isolation, execution-worker and audit architecture.

## Research references

- Anthropic, [Harness design for long-running applications](https://www.anthropic.com/research/harness-design-long-running-apps)
- Google Cloud, [Designing better loops for multi-agent coding](https://cloud.google.com/blog/topics/developers-practitioners/designing-better-loops-how-to-build-reliable-guardrails-for-multi-agent-coding)
- [E2E-SWE](https://arxiv.org/abs/2609.38335)
- [SecRepoBench](https://doi.org/10.1145/3786181.3788703)
- [CodeScaleBench](https://github.com/sourcegraph/CodeScaleBench/blob/public/docs/technical_reports/TECHNICAL_REPORT.md)
- [AgentSWE](https://github.com/VectorSpaceLab/AgentSWE)
- [Agent Retrieval Bench](https://github.com/eyuansu62/agent-retrieval-bench)
- [SWE Atlas](https://scale.com/blog/swe-atlas-complete)
- [SecureVibeBench](https://aclanthology.org/2026.acl-long.1107/)
- [ABC-Bench](https://aclanthology.org/2026.findings-acl.1142/)
- [AgentLAB](https://proceedings.mlr.press/v306/jiang26as.html)
- [Security Architecture for the Agentic SDLC](https://www.augmentcode.com/guides/security-architecture-agentic-sdlc)

## Implementation status

| Module | Implemented foundations | Remaining acceptance |
|---|---|---|
| Studio/IDE | Shell, navigation, project/repository surfaces, Monaco/editor foundations | Responsive, accessibility and authenticated E2E |
| NEXUS | Chat/streaming, model routing, planning, task APIs, queue/status, tool registry, approval and continuation foundations | Complete encrypted continuation, atomic one-use approval, restart recovery and independent result verification |
| Companion | Selected workspace access, bounded reads, patch proposals, approval/apply and journal foundations | Multi-file atomicity, crash recovery, lease exclusion and Windows/POSIX parity |
| Repository intelligence | Project-scoped chunks, provenance, stale checks, exact/semantic retrieval foundations | Multilingual AST/symbol/reference/dependency graph, incremental indexing and benchmarked retrieval |
| MAC | RBAC, environment revisions, approvals, deployment ledger and worker lease foundations | KMS, provider adapters, deployment worker, DNS/TLS and rollback |
| MAD | Metrics and incident foundations | Live telemetry, SLOs, alerts, MTTR and rollback correlation |
| ODID | OIDC validation and project authorization foundations | Production issuer/client/audience/JWKS/scopes and authenticated acceptance |
| Models | Cloud/local adapter foundations | Complete registry, health, budget and usage reconciliation |
| Training | Job/lease foundations | Isolated workers, signed envelopes, resource limits, checkpoints and evaluation |
| MCP/skills | Allowlisting, schema validation and tool gateway foundations | OAuth/refresh, credential lifecycle, cloud receiver and live acceptance |
| Desktop | Electron host, preload and packaging workflows | Verified native packages and OS-specific acceptance |
| Multimodal | Image attachment foundations | Safe scanning/decode, message binding, voice, realtime and video |
| Automation | Jobs, queues and scheduler foundations | Durable background orchestration, recovery and bounded parallelism |
| CI/release | API/web/security/container/desktop workflows | Clean exact-head checks, independent review, protected main and production acceptance |

Google Fonts remains a cross-ecosystem design requirement with shared typography tokens and consistent UI/code font roles.

## Latest repository evidence

### PR #339 — NEXUS runtime input validation
[PR #339](https://github.com/helloinnovators1/odeistudio/pull/339), head `69422b87810e74bfcfd651c68f13575ff1784f56`.
- Validates task/model/mode types and bounds identifiers before provider calls; adds malformed-input tests.
- Earlier exact-head API CI 50763445699 and API Container Build 50763445663 passed.
- Earlier Security Scanning 50763445661 failed at Web dependency audit because Monaco resolved DOMPurify 3.4.17; report cited GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j. Other returned security jobs passed.
- PR #339 was retargeted to PR #328's remediation branch, which pins DOMPurify 3.5.1. Earlier checks predate that base change; fresh exact-head checks are required.
- Draft/unmerged. Does not complete secure approval-to-write, encrypted continuation or restart recovery. NEXUS write-capable tools remain disabled.

### PR #328 — desktop tar v8 and dependency remediation
[PR #328](https://github.com/helloinnovators1/odeistudio/pull/328).
- Handles node-gyp 13.2.0 native tar v8 async-iterable extraction; adds regression coverage; updates DOMPurify override/lockfile to 3.5.1.
- Draft/unmerged; native packaging and exact-head dependency audit still require verification.

### PR #337 — Companion lease timeout validation
[PR #337](https://github.com/helloinnovators1/odeistudio/pull/337), head `a69a2e5ad41c36299822cb252cbec9ce5c1d9f39`.
- Rejects booleans, nonnumeric values, NaN, infinity and out-of-range timeouts.
- Exact-head API CI 50760135677, container build 50760135644 and security scan 50760135666 passed.
- Draft/unmerged; does not prove complete Companion transaction recovery.

## Parallel execution priorities

1. NEXUS: complete actual model-tool approval/consumption/worker/recovery; test principal/project/tool/argument binding, replay, concurrency, restart and independent verification.
2. Companion: multi-file staging, before-images, atomic replacement, rollback and recovery; fault-inject on POSIX and Windows.
3. Repository intelligence: language-aware parsing, symbol/reference/dependency extraction, incremental updates and retrieval evaluation.
4. MAC/MAD/ODID: provider control, live telemetry and production identity acceptance.
5. Models/training: provider health/budgets and isolated training/evaluation lifecycle.
6. MCP/skills and automation: scoped credential lifecycle, durable scheduling and cancellation.
7. Studio/Desktop/multimodal: responsive/accessibility, native packaging and safe modality implementation.
8. CI/release: exact-head checks, independent review and protected release gates.

## Safety and release gates

- NEXUS write-capable tools remain disabled until authenticated approval, atomic one-use consumption, recovery and independent verification pass.
- Training execution remains disabled until worker isolation, resource limits, signed envelopes and evaluation gates pass.
- No production cutover until MongoDB identity, schema/indexes, backups/restore, least-privilege access, ODID and authenticated workflows are verified.
- Do not bypass Vercel's free daily deployment quota.
- Do not infer readiness from a UI, Draft PR, isolated test or partial CI.

**Production: NO-GO** until independent acceptance gates pass. This report is an evidence snapshot, not proof that every defect has been discovered or all modules are complete.

 
## Parallel MAD validation stream — 2026-12-21

[PR #338](https://github.com/helloinnovators1/odeistudio/pull/338), branch `fix/mad-heartbeat-state-type-validation-20261221`, head `306828dff9565ff10c482d11e9bd48bef0456022`, validates heartbeat state is a string before set membership and adds regression coverage for null, list, dict, numeric and boolean values. Exact-head API CI run 50760446183 passed; API Container Build run 50760446667 passed; Security Scanning run 50760446301 passed. PR #338 remains Draft/unmerged. This is input-boundary hardening only; it does not establish live MAD telemetry, alert delivery, SLOs or production monitoring acceptance.

 
## PR #342 documentation validation status — 2026-12-21

[PR #342](https://github.com/helloinnovators1/odeistudio/pull/342) contains this research/status refresh. Its current head is `ebb981d7fde24f072675adcfda73db38583a7a83`. At the latest query, Security Scanning run `50764566995` existed but was still pending; no passing result is claimed. The PR remains Draft and unmerged.

## Outstanding main-branch web dependency issue

Issue [#175](https://github.com/helloinnovators1/odeistudio/issues/175) remains open. It records Monaco resolving DOMPurify 3.4.17 on main and the associated high-severity web audit failure. PR #328's branch contains the proposed 3.5.1 override/lockfile correction, but until the remediation is merged and verified against current main, the main-branch dependency exposure must be treated as unresolved. Do not use `npm audit fix --force` or assume a Draft branch closes the issue.

 
## Parallel Companion journal root-key hardening — 2026-12-21

[PR #343](https://github.com/helloinnovators1/odeistudio/pull/343), head `6a9a11c0c2ee85252375ed62d0012abfb69c7e0a`, adds canonical lowercase SHA-256 workspace-root-key validation to journal prepare, pending and receipt boundaries. Regression tests cover null, booleans, numbers, wrong lengths, uppercase and non-hexadecimal values, plus valid canonical identity. PR #343 is Draft/unmerged; no exact-head workflow runs were visible at the latest check. This is a focused Companion journal boundary fix, not completion of issue #87.

 
## Latest parallel-work reconciliation — 2026-12-21

### Companion PR #343 and dependency audit
PR #343 head remains `6a9a11c0c2ee85252375ed62d0012abfb69c7e0a`. It was retargeted from `main` to PR #328's branch `fix/desktop-node-gyp-native-tar8-and-dompurify-audit-20261221` to stack the Companion journal validation change on the DOMPurify 3.5.1 web dependency remediation. This retarget requires fresh exact-head CI. The earlier Security Scanning run `50764801014` failed its Web dependency audit; all other jobs in that run passed. API CI `50764801034` was still in progress at last inspection and API Container Build `50764801033` passed. Do not treat the old security failure as superseded until a new exact-head successful scan exists.

### NEXUS dependency-dispatch issue #195
Issue #195's core dependency-gate implementation is recorded in consolidated PR #200, including blocked-run claim prevention, predecessor outcome propagation and transactional group/gate creation. PR #200's description also records a further correction to apply gate checks to expired-lease recovery and to test two competing workers after release. That follow-up is explicitly described as not yet CI-verified in the PR description. Keep issue #195 open until its remaining competing-worker, expiry/restart, cross-scope, transaction retry and deletion-drain acceptance cases have exact-head MongoDB replica-set/fault-injection evidence.

### Status interpretation
A Draft PR, implementation note, or green check from an older head is not equivalent to a merged or production-accepted capability. The global implementation matrix remains a foundations-versus-acceptance ledger.

 
### PR #343 exact-head test findings and correction
The first PR #343 workflow set for head `6a9a11c0c2ee85252375ed62d0012abfb69c7e0a` completed with API CI failure and Security Scanning failure; API Container Build passed. API CI's four Python matrix jobs failed on the same positive-path test assertion: the test expected `receipt()` to return `None`, while the journal correctly returns a pending transaction receipt object. The test was corrected in commit `7e2afe038bd213113999e5f4df8fd81c5bbd221e` to assert the documented pending receipt shape. The rerun for this new head was not yet visible at the last query.

The same first Security Scanning run failed Web dependency audit because its PR merge checkout still resolved DOMPurify <=3.4.18 through Monaco (GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j). Retargeting #343 to PR #328's branch did not make that audit pass in the first run. The latest branch therefore still needs an exact-head successful web dependency audit; do not claim the DOMPurify exposure is fixed on this stacked merge base.

 
## Latest exact-head CI reconciliation — 2026-12-21 10:30 UTC

### PR #343 — Companion root-key guard
[PR #343](https://github.com/helloinnovators1/odeistudio/pull/343) latest head: `7e2afe038bd213113999e5f4df8fd81c5bbd221e`.
- API CI run `50765230039`: all eight jobs passed (MongoDB integration, Linux Python 3.10/3.12, Windows Python 3.10/3.12, web, desktop security, production smoke script).
- API Container Build run `50765230126`: passed.
- Security Scanning run `50765230027`: all five jobs passed, including Web dependency audit, Python/Desktop audits, Secret scanning and CodeQL.
- The initial failing positive-path assertion was corrected in the latest head. The latest exact-head checks supersede the earlier failed run for this head lineage.
- Draft/unmerged. This closes the focused root-key validation task only; issue #87's multi-file crash recovery, rollback and Windows/POSIX acceptance remain open.

### PR #342 — research document's own dependency scan
[PR #342](https://github.com/helloinnovators1/odeistudio/pull/342) current documentation branch still has a failing Web dependency audit in Security Scanning run `50765271903`. The failure identifies DOMPurify advisories GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j through the main-branch Monaco dependency graph. Desktop dependency audit, Secret scanning, Python dependency audit and CodeQL passed. This is consistent with issue #175 remaining open on main. PR #343's green security result is on its separately stacked dependency-remediation base; it does not resolve main or make PR #342's audit pass. Do not mark #175 resolved until PR #328's remediation is merged and the current main-branch audit passes.

### Correction to previous provisional entries
Any earlier statement that PR #343's latest head still awaited checks is superseded by the successful exact-head runs above. The initial failed runs remain documented as useful regression evidence, not the current status.

## Live repository reconciliation — 2026-12-21 (follow-up)

This addendum supersedes earlier status wording in this document where newer exact-head evidence is available. It does not imply that open PR work is merged or production accepted.

### Newly confirmed pull-request evidence

- **PR #343 — Companion journal root-key validation:** head `7e2afe038bd213113999e5f4df8fd81c5bbd221e`. Exact-head API CI passed, API Container Build passed, and Security Scanning passed all five jobs. This is a focused journal-key validation change, not multi-file crash-recovery acceptance. It remains Draft and unmerged.
- **PR #342 — this research/status refresh:** its Security Scanning run failed only the Web dependency audit because the current main dependency graph still resolves the vulnerable DOMPurify version through Monaco. Desktop dependency audit, Secret scanning, Python dependency audit and CodeQL passed. This is documentation work and does not implement the modules listed here.
- **PR #328 — dependency remediation:** proposes the targeted DOMPurify 3.5.1 override and node-gyp/tar v8 packaging correction. The available evidence in this reconciliation does not establish a merged fix or a green exact-head run on current main.
- **PR #339 — NEXUS request validation:** focused malformed-input validation only; it does not complete encrypted continuation, atomic one-use approval consumption, worker recovery or verified tool execution. Write-capable NEXUS tools remain disabled.
- **PR #340 — Companion receipt graph validation:** focused acyclic shared-reference correctness fix; exact-head CI evidence was not confirmed in this audit.

### Acceptance gates still open

- **Issue #87:** multi-file proposal manifest, exact approval binding, durable before-images, ordered commit/reverse rollback, idempotent receipts, process/host crash recovery, external-edit conflict detection, Windows reparse-point and POSIX descriptor-relative protections, and cross-platform fault-injection acceptance.
- **Issue #88:** complete authenticated plan → owner approval → worker dispatch → durable continuation → proposal → owner approval → Companion apply → fresh snapshot → build/test → diagnostics → revised proposal → human acceptance, with cancellation, replay, tenant-isolation, lease/restart and audit-failure tests.
- **Issue #175:** remains open. A green security scan on a feature branch stacked on PR #328 does not establish that the vulnerable dependency is gone from main.

### Operational safety disposition

Production remains **NO-GO**. Do not enable NEXUS write-capable tools, model-training execution, production ODID or MAC provider operations until their respective security, recovery, isolation and authenticated staging acceptance gates pass. Do not retry Vercel deployment while the deployment quota is exhausted. No production database, secret, identity-provider or deployment setting was changed by this reconciliation.

### Companion cross-platform recovery test follow-up — PR #344

- PR #344 adds a test-only correction to the POSIX/Windows flush-boundary recovery test. It captures the actual selected-root identity from the original workspace grant and asserts that recovery clears pending journal entries for that exact root.
- This replaces the previous Windows placeholder lookup, which could pass without checking the real Windows journal key.
- Commit: `91c238b1b8d651e7077a299a8630c944934bfda1`.
- Draft PR: https://github.com/helloinnovators1/odeistudio/pull/344.
- Exact-head CI was not yet visible at the time of this update. Treat validation as pending; this focused test correction does not close issue #87.
