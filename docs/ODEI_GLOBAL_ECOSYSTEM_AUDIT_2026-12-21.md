# ODEI Studio — Global Ecosystem Research and Live Implementation Audit

**Audit date:** 2026-12-21  
**Repository:** `helloinnovators1/odeistudio`  
**Product identity:** ODEI Studio. Zuri OS is an integration/deployment host, not the product.  
**Release disposition:** PRODUCTION NO-GO. This document is a repository audit, not a production-readiness certification.

## 1. Audit method and confidence

This update reconciles the live `main` README, `docs/ECOSYSTEM.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/MODULE_CATALOG.md`, and current open GitHub issues/PRs inspected on 2026-12-21. The canonical module catalog's previous executive count (4 built foundations, 23 partial, 3 planned) did not match its 30 module inventory rows. A row-level recount on 2026-12-21 yields 4 built foundations, 24 partial and 2 planned. The module classification remains subject to source-by-source acceptance; these counts describe the current catalog rows, not production readiness.

A feature is not complete merely because a branch, PR, design, test, or successful workflow exists. Distinguish: merged implementation; unmerged feature-branch implementation; exact-head CI evidence; staging/production acceptance. This audit does not claim any deployment, merge, credential rotation, migration, or production acceptance.

## 2. Whole-ecosystem research map

| Domain | Global systems / patterns to study | ODEI integration target |
|---|---|---|
| AI-native IDE | Cursor, Claude Code, Qoder, Copilot | Responsive multi-pane IDE, agent panel, contextual editing, diff/review |
| Autonomous coding | OpenHands, SWE-agent, Aider, Continue | Repository-aware plan/implement/test/repair workflow |
| Agent orchestration | LangGraph, AutoGen, CrewAI patterns | ODEI-owned durable state machine; do not add competing orchestration core |
| Cloud models | OpenAI, Anthropic, Gemini, DeepSeek, Groq, Together, Fireworks, Mistral, Azure | Provider-neutral adapters, routing, budgets, usage reconciliation |
| Local inference | Ollama, LM Studio, vLLM, llama.cpp | Local model discovery, health, context limits and safe routing |
| Repository intelligence | ASTs, Tree-sitter, language servers, embeddings, Qdrant patterns | Project-scoped index, symbols, references, dependency graph, provenance |
| Tool ecosystem | MCP, skills, browser automation | Typed/versioned schemas, capability grants, tenant-scoped credentials |
| Identity | OIDC, OAuth 2.1, PKCE, JWKS, RBAC | ODID issuer/client/audience/scope lifecycle and server authorization |
| Execution | OCI containers, isolated workers, worktrees | Hardened worker fleet, resource limits, restricted egress and artifacts |
| Deployment | Vercel, VPS, Docker, Kubernetes | Explicit provider adapters and deployment-owned profiles |
| MAC control plane | Provider APIs, secret managers, DNS/TLS and environment governance | Server-side secret references, approval, reconciliation and rollback |
| MAD operations | OpenTelemetry, SLOs, incident response | Measured telemetry, alerts, MTTR, rollback and audit correlation |
| Model training | Dataset lineage, isolated jobs, checkpoints, evaluation registries | Signed job envelopes, lease fencing, quotas, evaluation and promotion gates |
| Desktop | Electron, secure IPC, code signing and auto-update | Windows/macOS/Linux packaging, secure bridge, upgrade/recovery |
| Multimodal | Speech/realtime APIs, image understanding, video capture | Consent-led image/voice/realtime workflows and safe artifact handling |
| Automation | Durable queues, schedulers, idempotency and workflow recovery | Restart-safe jobs, cancellation, retries, deduplication |
| Security | Threat modeling, supply-chain security, sandbox escape prevention | Tenant isolation, least privilege, approval binding, audit, secret hygiene |
| CI/CD | GitHub Actions, dependency review, SBOM, reproducible builds | Exact-head required checks, review gates, signed release artifacts |
| Product UX | IDE interaction patterns, accessibility, responsive design | Shared Studio shell, NEXUS, Projects, Repositories and Settings |
| Evaluation | SWE-bench family, repository benchmarks, agent trajectory and security evaluations | Independent task success, regression, retrieval, security and recovery tests |

### Research library

- Anthropic, [Harness design for long-running applications](https://www.anthropic.com/research/harness-design-long-running-apps).
- Google Cloud, [Designing better loops for reliable multi-agent coding](https://cloud.google.com/blog/topics/developers-practitioners/designing-better-loops-how-to-build-reliable-guardrails-for-multi-agent-coding).
- [Engineering Reliable Coding Agents](https://arxiv.org/abs/2608.13867).
- [E2E-SWE](https://arxiv.org/abs/2609.38335).
- [OmniCode](https://arxiv.org/abs/2602.02262).
- [CodeScaleBench](https://github.com/sourcegraph/CodeScaleBench/blob/public/docs/technical_reports/TECHNICAL_REPORT.md).
- [AgentSWE](https://github.com/VectorSpaceLab/AgentSWE).
- [Agent Retrieval Bench](https://github.com/eyuansu62/agent-retrieval-bench).
- [SWE Atlas](https://scale.com/blog/swe-atlas-complete).
- [SecRepoBench](https://doi.org/10.1145/3786181.3788703).
- [SecureVibeBench](https://aclanthology.org/2026.acl-long.1107/).
- [ABC-Bench](https://aclanthology.org/2026.findings-acl.1142/).
- [Agent Security League](https://www.endorlabs.com/research/ai-code-security-benchmark).
- [Security Architecture for the Agentic SDLC](https://www.augmentcode.com/guides/security-architecture-agentic-sdlc).

These references inform design and evaluation; they do not establish that ODEI has implemented or passed the corresponding capabilities.

## 3. Live implementation reconciliation

### Mainline foundations documented in repository

- API service: FastAPI configuration, health and readiness endpoints; MongoDB readiness requires a transaction-capable replica set or sharded topology.
- Identity and tenancy: ODID PKCE/token lifecycle and server-side organization/project authorization foundations; real issuer/audience/JWKS/scopes and full isolation acceptance remain.
- NEXUS: consent-gated authenticated chat/SSE, durable owner-scoped conversations, task/event/run/lease foundations, planning and approval components; complete governed tool loop is not accepted.
- Workspace Companion: loopback pairing, bounded read-only workspace access and signed challenge-bound single-file apply; full transactional multi-file apply/recovery remains open.
- Repository intelligence: project-scoped indexing/search/provenance foundations; full multilingual symbols, references, dependency graph, semantic evaluation and authenticated acceptance remain open.
- MAC/MAD: server-enforced policy, environment revision/approval, deployment ledger, metrics and incident foundations; external provider and operational acceptance remain.
- MCP/GitHub: integration and schema/tool-governance foundations; production app installation, OAuth lifecycle, webhooks and end-to-end tool governance remain.
- Desktop: Electron host and privileged bridge exist; installer signing, native packaging, target OS/device and update/recovery acceptance remain.
- Browser QA: Playwright/Chromium shell and responsive baseline exist; authenticated user journeys, accessibility and visual regression remain incomplete.
- Demo data: merged MAC-governed synthetic fixture lifecycle and audited read-only preview are documented; product-wide filtering/labeling and autonomous cross-module journeys remain incomplete.

### Unmerged feature work must remain separate from mainline status

The current open issue #89 explicitly records a NEXUS runtime feature stack containing PR work #216, #217, #219, #220, #221 and #223, merged into `feat/nexus-real-local-demo-runtime` but not into protected `main`. Treat that as feature-branch implementation, not mainline delivery.

### Current module status summary

| Workstream | Status | Remaining acceptance |
|---|---|---|
| Studio IDE and shell | Partial | Full editor parity, responsive/authenticated workflows, accessibility |
| NEXUS lifecycle | Substantial feature-branch implementation; not production accepted | Encrypted continuation, actor/project scope, worker fencing, safe Stop/Resume and checkpoint reconstruction exist in open feature branches; live write-tool approval/one-use consumption, independent result verification, fault-injected restart/multi-worker acceptance and security review remain |
| Companion transactions | Partial | Durable before-images, ordered multi-file commit, reverse rollback, crash recovery, idempotent receipts, Windows/POSIX parity |
| Repository intelligence | Partial; TypeScript compiler indexer remains an unmerged prototype | Existing project-scoped chunks/search/provenance foundations and Python AST symbols; TypeScript indexer PR #349 adds compiler-based file/symbol/import/reference extraction but its exact-head web tests failed on the TypeScript package export mismatch; persistent incremental indexing, multilingual coverage, retrieval evaluation and tenant-isolation acceptance remain |
| ODID and tenancy | Partial | Production issuer/client/audience/JWKS/scopes, invitation and complete route isolation tests |
| MAC | Partial | Production vault/KMS and provider adapters, DNS/TLS, deployment execution and rollback |
| MAD | Partial | Live telemetry, alert delivery, SLOs, MTTR and incident/on-call acceptance |
| Model providers | Partial | Full registry, credential lifecycle, health, budgets, failover and usage reconciliation |
| Training | Foundation / incomplete | Isolated workers, signed envelopes, resource quotas, checkpoint/cancel, evaluation and promotion |
| MCP and skills | Partial | OAuth/refresh, tenant-scoped grants, cloud receiver and governed dispatch |
| Automation and parallel agents | Partial | Durable orchestration, worktree isolation, restart recovery, cancellation and resumable sessions |
| Browser automation | Planned / incomplete | Isolated browser workers, allowlists, artifact capture and replay-safe triggers |
| Desktop | Partial | Reproducible signed Windows/macOS/Linux installers and device acceptance |
| Multimodal | Partial | Voice/realtime/video and secure capture acceptance |
| CI/CD and governance | Partial | Resolve pending-with-zero-jobs control-plane issue, exact-head checks, independent review and protection verification |
| Production infrastructure | Not accepted | Canonical data source, secrets, network policy, backups/restore, monitoring, staging and rollback |

## 4. Live open blockers found on 2026-12-21

- [#269 — Actions runs pending with zero jobs](https://github.com/helloinnovators1/odeistudio/issues/269): investigate GitHub Actions scheduling/control-plane issue; do not call empty job arrays a pass or weaken protection.
- [#265 — MongoDB production readiness](https://github.com/helloinnovators1/odeistudio/issues/265): latest issue evidence says FREE/IDLE Atlas cluster, 41 collections, 139 indexes and zero documents in inspected `odei_studio` collections; canonical source/backup must be identified before traffic cutover. Network access list and DB roles also need hardening.
- [#87 — Companion multi-file transactions](https://github.com/helloinnovators1/odeistudio/issues/87): full journal, before-images, crash/fault recovery, rollback and cross-platform parity.
- [#88 — NEXUS governed tool loop](https://github.com/helloinnovators1/odeistudio/issues/88): complete authenticated plan→approval→proposal→apply→test→diagnosis→repair→verification lifecycle.
- [#86 — Repository intelligence](https://github.com/helloinnovators1/odeistudio/issues/86): language-aware indexing, retrieval provenance and security acceptance.
- [#89 — Parallel agents and resumable sessions](https://github.com/helloinnovators1/odeistudio/issues/89): feature-stack integration and mainline acceptance.
- [#90 — Browser automation, MCP and event-driven agents](https://github.com/helloinnovators1/odeistudio/issues/90): isolated automation and governed external integrations.
- [#175 — DOMPurify vulnerability](https://github.com/helloinnovators1/odeistudio/issues/175): main currently resolves vulnerable DOMPurify via Monaco; do not use breaking `npm audit fix --force`.
- [#63 — Main branch protection and required checks](https://github.com/helloinnovators1/odeistudio/issues/63): ruleset exists, but required-check integration and independent review acceptance still need evidence.
- [#64 — Browser E2E/accessibility](https://github.com/helloinnovators1/odeistudio/issues/64): authenticated journeys, keyboard/screen-reader/axe and deterministic visual regression.
- [#84 — Production deployment](https://github.com/helloinnovators1/odeistudio/issues/84): API and ODID production configuration and authenticated release acceptance remain absent.
- [#170 — Project deletion/Companion lease/GridFS recovery](https://github.com/helloinnovators1/odeistudio/issues/170): do not enable deletion before worker drain, transaction, retention and crash-recovery acceptance.

## 5. Parallel engineering work plan

1. **CI/dependency remediation:** validate the existing PR #328 branch's DOMPurify 3.5.1 override and desktop tar/node-gyp changes with regenerated npm lockfiles, npm ci, web tests/build, audit, desktop security and packaging. Do not downgrade Monaco blindly.
2. **Companion transaction work:** add fault injection at every journal, staging, replacement, flush and receipt boundary; test external edits, duplicate/case-fold paths, symlinks/reparse points and rollback.
3. **NEXUS lifecycle:** finish exact approval binding, encryption, one-use consumption, worker fencing, restart recovery and independently verified tool outputs. Write-capable tools remain disabled until all security/recovery acceptance passes.
4. **Repository intelligence:** add language-aware symbol extraction and dependency graph coverage; measure retrieval provenance, freshness, context budgets and cross-tenant isolation.
5. **Parallel agents and automation:** integrate durable jobs, worktree lifecycle, DAG gates, cancellation, leases and restart recovery without introducing a second executor.
6. **ODID/MAC/MAD:** validate production identity and provider adapters in non-production accounts; keep secrets server-side; prove measured telemetry and rollback.
7. **MongoDB:** identify canonical production data source, backup and restore path, then apply least-privilege/network restrictions only after owner-confirmed source-of-truth and recovery plan.
8. **Studio/desktop/accessibility:** continue responsive shell, global Google Fonts tokens, keyboard/focus/screen-reader journeys and native packaging.
9. **Training and multimodal:** build isolated worker and consent/safety foundations; keep execution disabled until acceptance.
10. **Release governance:** exact-head CI, independent review, protected-main enforcement, signed artifacts, staging smoke, restore and rollback drills.

## 6. Non-negotiable safety gates

- Do not enable NEXUS write-capable tools before secure approval and recovery acceptance.
- Do not enable training execution before isolation, resource-limit and evaluation acceptance.
- Do not cut over production traffic to the inspected empty database without identifying canonical data and validating restore.
- Do not expose provider credentials in browser code or commit secrets.
- Do not bypass GitHub required checks, retry a Vercel deployment against exhausted quota, or merge draft PRs without review.
- Do not describe unmerged branches as mainline capabilities or passing CI as production acceptance.

## 7. Completion reporting contract

For every workstream, report: changed files/commit/PR; exact head SHA; tests and exact-head CI outcomes; unresolved failures; security and operational acceptance; and whether work is merged. Keep the module catalog and implementation status synchronized with code changes. Never claim "all fixed" until every defined acceptance gate has independently verified evidence.


## 8. Follow-up evidence refresh — 2026-12-21 (UTC)

This section records the subsequent live connector inspection; it supersedes any earlier implication that PR #345 has no workflow evidence.

### PR #345 exact-head security result

- PR: [#345](https://github.com/helloinnovators1/odeistudio/pull/345), draft and unmerged.
- Head recorded for the research document: `e2db4e025e75403113f2a5746f66816efa0cc90a`.
- Security Scanning run [50782389886](https://github.com/helloinnovators1/odeistudio/actions/runs/50782389886): **failed**.
- Jobs passing: Python dependency audit, Secret scanning, Desktop dependency audit, CodeQL.
- Job failing: Web dependency audit. The audit step is the release blocker; this run is not a green security result.

### Dependency remediation branch evidence

- PR [#328](https://github.com/helloinnovators1/odeistudio/pull/328), head `598b6cab60b1ffcee15bf37557679bff9eb6337a`, remains draft/unmerged.
- Exact-head API CI run `50723576304`, Security Scanning run `50723576335`, and Desktop Release run `50723576254` completed successfully on that head.
- Its patch pins the web transitive DOMPurify dependency to 3.5.1 and handles node-gyp 13.2.0 native tar v8 behavior. This is branch evidence only: it does not remediate protected main until reviewed and merged.
- The green PR #328 branch and failing PR #345 branch are different heads with different dependency trees. Do not conflate their scan outcomes.

### NEXUS parallel dependency-gate evidence

- Issue [#195](https://github.com/helloinnovators1/odeistudio/issues/195) remains open by design.
- PR [#200](https://github.com/helloinnovators1/odeistudio/pull/200), head `02bf8b5bd6976a9a8ba9f885ea813b4a64462a13`, contains the worker-claim correction applying the dispatch-gate predicate to queued claims and expired-lease recovery, plus an atomic recheck at claim time.
- Exact-head API CI run `50481402552`, API Container Build run `50481402569`, Security Scanning run `50481402551`, and Desktop Release run `50481402554` completed successfully.
- The MongoDB integration coverage described in the PR includes blocked-dependent lease recovery, post-release competing worker claims and dispatch-gate ordering. This is still a draft PR, and the issue's separate tenant/requester binding, unknown-commit retry, project-deletion drain and broader fault-injection acceptance gates remain open.

### Production and release boundary

- PR #345 remains draft/unmerged; its security scan is not green.
- PR #328 and PR #200 remain draft/unmerged, despite their cited exact-head checks.
- No production deployment, MongoDB cutover, credential change, NEXUS write-tool enablement or training execution is authorized by these results.


## 9. Follow-up engineering and Actions scheduler evidence — 2026-12-21

### Companion terminal-receipt hardening (PR #343)

- Extended `DurableWorkspaceJournal.finish` to validate transaction ID type/length before database mutation.
- Terminal receipts must be JSON objects; NaN and infinity are rejected; UTF-8 encoding must be strict; serialized receipt size remains bounded at 64 KiB.
- Invalid receipt input is rejected before the pending journal record is finalized, preserving recovery data.
- Added parameterized tests for non-object receipts, non-finite values, invalid Unicode and invalid transaction IDs.
- Latest PR head: `4b760e42e4c67a79db072f4a89f0b67ceb5ffaa5`.
- Exact-head API CI, container build and security workflows have **not yet produced job results**. The earlier green checks belong to the older head and must not be reused as evidence for this change.
- PR remains draft and stacked on PR #328. No merge or production readiness is claimed.

### Actions scheduler issue #269 reproduced on the latest Companion head

The latest PR #343 head produced the following workflow runs:

| Workflow | Run ID | State | Jobs returned |
|---|---:|---|---:|
| Security Scanning (PR) | 50784136924 | pending | 0 |
| API Container Build (PR) | 50784136321 | pending | 0 |
| API CI (PR) | 50784136319 | pending | 0 |
| API CI (push) | 50784130972 | pending | 0 |
| Security Scanning (push) | 50784130981 | pending | 0 |

All five workflow runs are pending and the GitHub jobs API returned empty job arrays. This reproduces issue #269 on a fresh head. It is a scheduler/control-plane validation blocker, not evidence of passing tests or a code-level failure. Do not weaken branch protection or call these runs green.

### Required next actions

- Restore reliable Actions job creation and then obtain exact-head checks for PR #343.
- Independently review the receipt boundary changes and run the focused Companion journal suite on Linux and Windows.
- Continue issue #87 fault-injection/recovery acceptance; this small hardening patch does not close the issue.


## 10. Global research refresh — 2026-12-21

Newly reviewed research strengthens four implementation decisions:

1. **Evaluate the complete agent system, not just its model.** The December 2026 empirical study of seven code-centric agent frameworks evaluates development, vulnerability detection and program repair, and reports task-dependent trade-offs rather than universal automation. See [Evaluating agent frameworks for code-centric software engineering](https://www.sciencedirect.com/science/article/pii/S016412122600436X).
2. **Treat code-agent security as a lifecycle property.** The November 2026 focused survey organizes 82 studies and highlights chained risks across tools, memory, skills, MCP and supply chain. Its prevention/detection/containment/recovery framing supports ODEI's capability grants, audit trail and recovery gates. See [A focused survey of code agent security](https://www.sciencedirect.com/science/article/pii/S0950584926002776).
3. **Test security controls against utility and alternate paths.** HarnessSecurity-Bench evaluates 23 tasks across five attack surfaces and reports that auto-approval can materially increase attack success; allowlists and denylists require alternative-path testing. This supports keeping NEXUS write tools gated and testing every route to a protected operation. See [HarnessSecurity-Bench](https://arxiv.org/abs/2610.07639).
4. **Benchmark on ODEI's own repository tasks.** Uber's December 16, 2026 SWE benchmark uses merged internal PRs, build/test obligations and cost per task. ODEI should create a versioned private benchmark from accepted issue/PR histories, controlling model, harness, tools, permissions and environment. See [Uber SWE Benchmark](https://www.uber.com/lc/en/blog/uber-swe-benchmark/).

Supporting long-horizon research: [LoopsBench](https://arxiv.org/abs/2608.00267) models tasks as dependency DAGs with tests released along the ready frontier and completed work retained as regression obligations. This maps directly to NEXUS dependency-gated execution and regression verification.

### Research-to-engineering changes
- Add adversarial tool-path and memory/supply-chain cases to NEXUS security acceptance.
- Keep security and functional correctness as separate score dimensions.
- Version the full evaluation tuple: model, harness commit, tool schemas, permissions, environment, task revision and verifier.
- Measure completion, regression rate, repair iterations, wall time, token/cost, human intervention and security violations.
- Preserve human approval for write/merge/deploy boundaries.


## 11. Companion receipt follow-up — latest exact head

- PR [#343](https://github.com/helloinnovators1/odeistudio/pull/343) latest head: `8275aae83b616e8bf002f1e86fe6fd9e6e00aac5`.
- Receipt validation now performs iterative JSON-shape validation before serialization: maximum nesting depth 64, string-only object keys, JSON-native value types, finite floats and strict UTF-8 strings. Serialization also rejects recursion errors and remains capped at 64 KiB.
- Added tests for excessive nesting, tuple/non-JSON values, non-string object keys, malformed Unicode, non-finite values, invalid transaction IDs and preservation of pending journal records after rejection.
- Fresh exact-head workflows are present but all three remain pending with zero jobs:
  - API Container Build: `50784487636`
  - API CI: `50784487658`
  - Security Scanning: `50784487609`
- Therefore these new tests are committed but not yet executed by GitHub Actions. No local checkout was available in this execution environment; no local test run is claimed.
- The Vercel bot has also reported the daily API deployment quota exhausted. No retry or bypass was attempted.


## 12. Exact-head Actions follow-up — 2026-12-21

The latest PR #343 commit `8275aae83b616e8bf002f1e86fe6fd9e6e00aac5` has now progressed beyond the earlier pending/zero-job observation. The three workflow runs initially returned pending with empty Jobs API arrays, but a later poll showed jobs created:

- API Container Build `50784487636`: **success**. Container build, non-root execution, read-only filesystem, dropped capabilities, liveness and fail-closed readiness steps passed.
- Security Scanning `50784487609`: **success**. Web dependency audit, Python dependency audit, desktop dependency audit, secret scanning and CodeQL all passed.
- API CI `50784487658`: **in progress at last poll**. Ubuntu Python 3.10/3.12, MongoDB integration, web tests/build/browser E2E, production smoke and desktop IPC security had completed successfully. Windows Python 3.12 had completed test execution; Windows Python 3.10 was still installing dependencies.

Interpretation: this exact head demonstrates delayed job creation rather than a permanently empty job set. It does not establish that issue #269 is globally resolved. Keep the issue open until recurrence monitoring and GitHub-side root-cause evidence cover the other affected workflows and branches. No workflow filters, concurrency policy, branch protection or security gates were weakened.

The current workflow definitions inspected on main are `.github/workflows/security.yml` and `.github/workflows/api-ci.yml`. Security Scanning has push, pull_request, weekly schedule and workflow_dispatch triggers, no path filters, and `cancel-in-progress: false`. API CI intentionally has code-path filters plus workflow_dispatch. The latest Companion runtime change affects a code path and therefore correctly triggers API CI.

Do not reuse these run results for later commits: they apply only to the exact head above.


## 13. Companion terminal-state validation follow-up

- PR #343 advanced to head `276ea45d9ea879abcbac3c60a7741eed814f70a2`.
- `DurableWorkspaceJournal.finish` now checks the terminal state is a string before membership validation. This avoids leaking a Python `TypeError` for unhashable attacker-controlled values and normalizes invalid state input to the journal's documented `ValueError` boundary.
- Added regression cases for `None`, booleans, integers, list/dict values, non-terminal state and non-canonical case.
- The preceding exact head `8275aae83b616e8bf002f1e86fe6fd9e6e00aac5` completed all three workflows successfully: API Container Build `50784487636`, Security Scanning `50784487609`, API CI `50784487658` (all eight jobs, including Windows Python 3.10/3.12, Ubuntu Python 3.10/3.12, MongoDB integration, browser E2E and desktop IPC security).
- The current head is newer; at audit time the commit-runs API returned no exact-head runs for `276ea45d9ea879abcbac3c60a7741eed814f70a2`. Previous green checks must not be represented as validation of this newest change.
- PR #343 remains draft and unmerged; full issue #87 acceptance remains open.


## 14. Desktop packaging and DOMPurify remediation exact-head result

- PR #328 head `598b6cab60b1ffcee15bf37557679bff9eb6337a` now has all three exact-head workflows complete and successful:
  - API CI `50723576304`.
  - Security Scanning `50723576335` (Web dependency audit, Python/Desktop dependency audits, secret scanning and CodeQL).
  - Desktop Release `50723576254`.
- The change recognizes node-gyp's native tar v8 async-iterable extraction path, preserves the legacy compatibility patch for older supported layouts and adds regression coverage. It also pins the vulnerable transitive DOMPurify dependency to 3.5.1 without downgrading Monaco.
- PR #328 remains draft and unmerged. A green PR head is not a green mainline; keep the DOMPurify mainline blocker open until merge requirements are satisfied and a fresh mainline scan passes.
- A Vercel preview deployment comment reported an error. It is not a successful preview or production deployment. Existing deployment quota limits are not bypassed.
- PR #343 latest head `276ea45d9ea879abcbac3c60a7741eed814f70a2`: API Container Build `50785190193` passed; API CI `50785190022` and Security Scanning `50785189958` remain in progress at this audit update. API CI Ubuntu Python 3.10/3.12, MongoDB integration, desktop security and production smoke passed; web and Windows Python 3.10/3.12 remained in progress. Security Web/Python/Desktop dependency audits and secret scanning passed; CodeQL remained in progress.


## 15. PR #343 latest polling update

At the latest poll of exact-head workflows for `276ea45d9ea879abcbac3c60a7741eed814f70a2`:
- API Container Build `50785190193`: passed.
- API CI `50785190022`: seven of eight jobs passed; Windows Python 3.10 remained in progress.
- Security Scanning `50785189958`: Web/Python/Desktop dependency audits and secret scanning passed; CodeQL remained in progress.
- No workflow failure was observed at this poll. Do not report either API CI or Security Scanning as complete until the remaining jobs finish.


## 16. PR #343 exact-head validation completed

All workflows for Companion journal hardening head `276ea45d9ea879abcbac3c60a7741eed814f70a2` have now completed successfully:
- API CI `50785190022`: all eight jobs passed, including Windows Python 3.10/3.12, Ubuntu Python 3.10/3.12, web, MongoDB integration, desktop security and production smoke.
- API Container Build `50785190193`: passed.
- Security Scanning `50785189958`: all five jobs passed, including Web/Python/Desktop dependency audits, secret scanning and CodeQL.

This is exact-head PR validation only. PR #343 remains draft and unmerged. The journal input hardening does not close issue #87: multi-file process/host crash recovery, rollback, fault-injection boundaries and Windows/POSIX parity still need dedicated acceptance evidence.


## 17. Final exact-head status refresh — 2026-12-21 (UTC)

This section supersedes the interim pending/in-progress statements in sections 14 and 15 for PR #343 head `276ea45d9ea879abcbac3c60a7741eed814f70a2`.

- API CI run `50785190022`: **success**, all eight jobs completed. This includes web tests/build/browser E2E, Windows Python 3.10 and 3.12, Ubuntu Python 3.10 and 3.12, desktop IPC security, production smoke-script compatibility and MongoDB transaction integration.
- API Container Build run `50785190193`: **success**. The image built and passed non-root, read-only filesystem, dropped-capabilities, liveness and fail-closed readiness checks.
- Security Scanning run `50785189958`: **success**, all five jobs completed: Web dependency audit, Python dependency audit, Desktop dependency audit, Secret scanning and CodeQL Python/TypeScript analysis.
- PR #343 was updated to reflect these exact-head results. It remains draft and unmerged, stacked on PR #328.
- The PR #343 change is narrowly scoped journal-boundary validation. Issue #87 remains open for complete multi-file transaction semantics, fault injection at all durability boundaries, rollback/recovery after process and host crashes, external modification conflicts, and Windows/POSIX parity.
- PR #345 body was refreshed with the same exact-head evidence and the outstanding blockers.

### Current delivery blockers confirmed during this refresh

- PR #328 remains draft/unmerged. Its green exact-head audit is not a green mainline; issue #175 remains open until reviewed merge and a fresh mainline security scan.
- PR #343 and PR #345 remain draft/unmerged. No PR was merged as part of this refresh.
- Vercel bot comments on PR #343 and #345 continue to report `api-deployments-free-per-day` exhaustion (more than 100 deployments). No further deployment was attempted.
- Issue #87 remains open; this refresh did not execute full fault-injection acceptance.
- NEXUS write-capable tools and training execution remain disabled pending their respective security and recovery gates.
- Production remains NO-GO pending canonical database/source-of-truth identification, backup/restore proof, network and credential hardening, and authenticated staging acceptance.


## 17. Companion ambiguous-finalization fault-injection follow-up

- New draft PR #346: https://github.com/helloinnovators1/odeistudio/pull/346
- Branch: `test/companion-journal-ambiguous-finalize-recovery-20261221`
- Head: `eec7a71629cdc966c5f0b73fb269d8234166ab51`
- Adds parameterized coverage for the terminal journal commit acknowledgement boundary after filesystem mutations:
  - If the terminal update did not persist, restart must restore before-images and record `recovered`.
  - If the terminal update persisted but its acknowledgement was lost, restart must preserve the committed result and receipt.
- The PR was just opened; no exact-head Actions runs were returned at audit time. Do not claim the new tests passed until CI reports them.
- This is a focused addition to issue #87, not a closure of all Companion recovery requirements.

PR #343 latest head `276ea45d9ea879abcbac3c60a7741eed814f70a2` is now fully green: API CI `50785190022` (8/8), API Container Build `50785190193`, Security Scanning `50785189958` (5/5). The PR remains draft/unmerged.


## 18. PR #346 first workflow attempt and dependency-base correction

- Initial PR #346 workflow attempt `50786066025` failed the Web dependency audit because the initial PR base was `main`, whose lockfile still resolves Monaco's vulnerable DOMPurify 3.4.17 (GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j).
- The failure is unrelated to the new Python test file; the log confirms the npm audit failure originates from the existing mainline Monaco dependency tree.
- PR #346 was retargeted to PR #328's remediation branch `fix/desktop-node-gyp-native-tar8-and-dompurify-audit-20261221`. The PR's existing run still reflects its earlier merge ref; a fresh exact-head/base validation is required before claiming the dependency-base correction is verified.
- In that first attempt, API CI passed production smoke, MongoDB integration, Ubuntu Python 3.10 and web jobs; Ubuntu Python 3.12 and both Windows Python jobs were still running at last poll. API Container Build was still running. CodeQL was still running; Python dependency audit and secret scanning passed; desktop dependency audit was still running.
- Do not describe PR #346 as green. Track the inherited Web audit failure separately from the new regression test outcome.


## 19. PR #346 retargeted-head refresh

- Latest PR #346 head: `076b46f144518e7b0032e2426762422713b0732d`.
- Base: `fix/desktop-node-gyp-native-tar8-and-dompurify-audit-20261221` (PR #328 remediation branch).
- Updated the regression's docstring to make the invariant explicit: both cases start with the filesystem post-image applied, and durable journal state—not the caller's exception—decides whether restart keeps or reverses the change.
- GitHub recalculated the merge ref to `045b26273336a75568a774411d065b74cd5785bc`; no workflow runs were returned for the refreshed head/merge ref at the last poll.
- The earlier Web audit failure `50786066025` belongs to the old merge ref based on main and reported the known DOMPurify 3.4.17 dependency. It is not evidence that the retargeted merge ref has passed; await fresh checks.


## 18. Companion persisted-journal read hardening — 2026-12-21

PR #343 advanced beyond the previously green exact head. New branch head: `fba85b14edf230492bfd786137113be677735ff7`.

The journal's `pending(root_key)` read path previously checked the outer list/entry shape but did not re-run the complete manifest validation against persisted SQLite content. The updated implementation now:
- Revalidates persisted patch schema, normalized paths, duplicate/case-fold path collisions, operation semantics, before-image and result hashes, strict UTF-8, and aggregate byte budgets before exposing recovery records.
- Rejects duplicate JSON object keys and non-standard NaN/Infinity constants.
- Validates transaction identifier shape when reading pending records.
- Caps serialized payload reads at 32 MiB and fails closed on oversized, malformed, or excessively nested JSON.
- Adds tests for traversal paths, invalid before-image types, duplicate JSON keys, non-standard constants, oversized payloads and deeply nested payloads.

The test fixture imports SQLite explicitly. The changes are committed on the PR #343 feature branch, not mainline.

**Validation boundary:** the prior PR #343 head `276ea45d9ea879abcbac3c60a7741eed814f70a2` passed API CI 8/8, API Container Build and Security Scanning 5/5. Those results do not validate the newer persisted-journal read changes. At this update, the latest head has no returned exact-head workflow runs yet. Do not reuse earlier green checks. Await exact-head API CI, container and security results before considering this increment validated.

Issue #87 remains open for complete transaction fault-injection coverage, crash recovery, rollback guarantees and Windows/POSIX parity. PR #343 remains draft/unmerged. No production deployment or unsafe execution enablement is claimed.


## 19. Exact-head workflow dispatch status for persisted-journal hardening

For PR #343 head `fba85b14edf230492bfd786137113be677735ff7`, GitHub Actions has now created these exact-head runs:

| Workflow | Run ID | Latest state | Jobs API |
|---|---:|---|---:|
| API Container Build | 50786956196 | in progress | 1 job created; image build running |
| API CI | 50786956245 | pending | 0 jobs at latest poll |
| Security Scanning | 50786956244 | pending | 0 jobs at latest poll |

Interpretation:
- The container workflow is executing; no completion result yet.
- API CI and Security Scanning have not created jobs at the latest poll. This is consistent with the delayed-dispatch symptom tracked in issue #269; pending/empty is neither pass nor failure.
- No workflow was manually rerun, no check was bypassed, and no concurrency/branch-protection/security setting was weakened.
- Continue polling these exact run IDs. Do not reuse the prior head's green workflows for this newer commit.


## 20. Companion persisted-payload lint failure and correction

For PR #343 intermediate head `fba85b14edf230492bfd786137113be677735ff7`, exact-head API CI run `50786956245` exposed a real Ruff failure on Ubuntu Python 3.12:
- `TRY004 Prefer TypeError exception for invalid type`
- Location: `apps/api/odei_api/services/workspace_transaction_journal.py`, persisted `payload_json` type guard.
- The guard raised `ValueError` for a non-string type; it was corrected to raise `TypeError`, which is already normalized into `WorkspaceJournalError` by the caller.
- Correction committed to PR #343 as `93da547ce07a02bf58eb28ae8d793c1a1040bfb0`.
- Fresh exact-head Actions results for this corrected commit have not yet been returned. The previous API CI failure remains part of the history; do not claim it has passed until the new run completes.

### Dependency dispatch status correction for issue #195

PR #200 (`feat/project-deletion-drain-mainline-20261209`, head `02bf8b5bd6976a9a8ba9f885ea813b4a64462a13`) is **open, draft and unmerged**, based on `main`. Its description documents the dependency-gate implementation and the expired-lease recovery/competing-worker follow-up. The currently fetched `main` version of `apps/api/odei_api/services/execution_runs.py` does not contain the `dispatch_gate` predicate in `claim_next`. Therefore the gate implementation must be reported as present in the PR #200 integration branch, not as delivered in protected mainline. Issue #195 remains open until the branch is reviewed, merged and its acceptance evidence is reconciled against main.

This correction supersedes any wording that implies PR #200's dependency-gate implementation is already merged into main.


## 21. Corrected Companion head — fresh workflow dispatch

For PR #343 corrected head `93da547ce07a02bf58eb28ae8d793c1a1040bfb0`, GitHub Actions has created fresh exact-head workflows:
- API Container Build `50787354559`: in progress.
- API CI `50787354488`: pending at latest run-list poll.
- Security Scanning `50787354622`: in progress.

The Ubuntu Python 3.12 Ruff failure on the preceding head was diagnosed from job logs and corrected from `ValueError` to `TypeError` for the non-string persisted payload type guard. The corrected head's workflows must complete before the correction is accepted. No manual rerun or bypass was used.


## 22. Fresh global research additions — 2026-12-21

The following recent sources refine ODEI's evaluation and security architecture. They are research inputs, not proof that any ODEI capability is implemented.

### Repository-native evaluation and cost
- Uber SWE Benchmark (published 2026-12-16): https://www.uber.com/us/en/blog/uber-swe-benchmark/
  - Replays real merged pull requests from internal repositories, evaluates build and hidden-test outcomes, and measures cost per task. ODEI implication: build an ODEI-specific benchmark from reviewed/merged change histories, include cost/latency and regression evidence, and compare models under identical repo, harness, and test conditions.
- Vercel, 9 agent harnesses compared (2026-12-10): https://vercel.com/i/best-agent-harness
  - Reinforces that interactive coding harnesses and unattended durable production agents have different requirements. ODEI implication: keep NEXUS's governed worker lifecycle separate from the interactive Studio surface; choose infrastructure according to execution duration, isolation and recovery requirements.
- Agentic coding agent survey: https://link.springer.com/article/10.1007/s41019-026-00371-9
  - Benchmark scores are not directly comparable unless task distribution, languages, harness, execution and test conditions match. ODEI implication: retain benchmark provenance and report per-task evidence rather than a single model leaderboard score.

### Security, safety and lifecycle assurance
- Focused code-agent security survey (Information and Software Technology, 2026-11): https://www.sciencedirect.com/science/article/pii/S0950584926002776
  - Maps attack surfaces across shell, files, MCP, memory and supply chain; highlights gaps in adaptive attack and memory coverage. ODEI implication: test indirect prompt injection through retrieved files, skill metadata, tool outputs and durable memory, with prevention, detection, containment and recovery controls.
- HarnessSecurity-Bench (2026-10): https://arxiv.org/abs/2610.07639
  - Tests security controls against legitimate task utility and attack effects; warns that auto-approval can increase attack success, and that restricted commands may remain reachable through alternate paths. ODEI implication: test alternative execution paths, not just denylist matches; verify policy defaults and capability enforcement in the actual worker.
- MLCommons Agentic Security 1.0 (2026-12-16): https://mlcommons.org/2026/12/agentic-security-1-0-launch/
  - Describes agentic-specific adversarial evaluation and reports harmful actions even when benign task goals are also completed. ODEI implication: evaluate dual-intent prompt injection, exfiltration and sabotage as separate safety outcomes from task success.
- Trustworthiness of Coding Agents: https://arxiv.org/abs/2612.11858
  - Organizes lifecycle trustworthiness across requirements, design, implementation, verification and iteration; emphasizes that benchmark outcomes do not automatically establish process trustworthiness. ODEI implication: bind every lifecycle claim to evidence for authorization, provenance, tests, review and recovery.

### Model routing and harness evolution
- Google Gemini Helium announcement (2026-12-18): https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/
  - Adds a current fast/high-volume model-provider candidate to MAC's model registry research. ODEI should benchmark actual provider cost, latency, quality and tool compatibility before enabling a production default.
- Harness architecture evolution (InfoQ, 2026-10-26): https://www.infoq.com/articles/agentic-ai-architecture-harness-evolution/
  - Useful context for choosing between graph and code-oriented orchestration; ODEI's existing durable task/approval architecture remains the integration boundary rather than adding a competing orchestration framework.

### Research-derived work items
1. Add ODEI repository-native replay benchmark with hidden tests, build evidence, task cost, latency and patch review outcomes.
2. Add adversarial security suites for retrieved content, memory, MCP/skills, tool outputs and alternate execution paths.
3. Record benchmark/harness/model versions and deterministic environment provenance for every result.
4. Measure task utility and security impact together; do not trade away owner approvals for convenience.
5. Add lifecycle evidence completeness metrics across plan, approval, worker, patch, verification, repair and human acceptance.

## 23. Latest PR #343 corrected-head validation snapshot

Latest corrected head: `93da547ce07a02bf58eb28ae8d793c1a1040bfb0`.
- API Container Build `50787354559`: completed successfully. Image build, non-root runtime, read-only filesystem, dropped capabilities, liveness and fail-closed readiness all passed.
- API CI `50787354488`: still in progress at latest poll. Production smoke script, desktop IPC security, Ubuntu Python 3.12 and Ubuntu Python 3.10 jobs passed; MongoDB integration passed real transaction rollback/commit; web browser E2E was running; Windows Python 3.12 and 3.10 were still running.
- Security Scanning `50787354622`: still in progress. Desktop dependency audit, web dependency audit, secret scanning and Python dependency audit passed; CodeQL analysis remained in progress.
- The corrected head is not fully green until web browser E2E, both Windows matrix jobs, remaining API jobs and CodeQL finish successfully.

## 24. PR #346 — ambiguous Companion finalization recovery

PR #346: https://github.com/helloinnovators1/odeistudio/pull/346
- Branch `test/companion-journal-ambiguous-finalize-recovery-20261221`, head `076b46f144518e7b0032e2426762422713b0732d`, draft/unmerged, based on PR #328's desktop/dependency remediation branch.
- Adds restart tests for an ambiguous journal finish acknowledgement: one path where the terminal commit persisted despite a lost acknowledgement, and one where it did not persist and recovery must restore the before-image.
- API CI `50786365877`: all eight jobs passed, including Windows/Ubuntu Python 3.10/3.12, web browser E2E, MongoDB transaction integration, desktop IPC security and production smoke compatibility.
- API Container Build `50786366159`: passed.
- Security Scanning `50786366137`: passed.
- This is targeted ambiguous-finalization evidence, not full issue #87 acceptance. It does not prove every process/host crash boundary, every file-operation fault boundary, concurrent conflict behavior or full production rollback guarantees.
- Keep PR #346 and issue #87 open pending review and broader fault-injection/platform acceptance.


## 25. Repository intelligence strict-input increment — PR #347

- PR: https://github.com/helloinnovators1/odeistudio/pull/347
- Branch: `fix/repository-index-strict-limit-types-20261221`
- Head: `5826ce3d33cbce568117457ec6477306969f0da8`
- Changes `apps/api/odei_api/services/repository_index.py` and `apps/api/tests/test_repository_index.py`.
- Constructor resource limits now reject booleans for `max_files`, `max_file_bytes` and `max_total_bytes`; Python's bool subtype-of-int behavior previously let `True` pass a range check as integer 1.
- Search now requires actual booleans for `regex` and `case_sensitive`, rejecting truthy strings, integers and null.
- Adds parameterized regression tests for both True/False resource limit values and invalid search flag types.
- PR is draft/open/unmerged. At first exact-head run lookup no workflow runs had yet been returned; treat checks as not dispatched/verified until fresh run IDs are observed. Mergeability was reported false at creation and must be rechecked after GitHub computes the PR merge state.
- Scope is input validation only; it does not complete issue #86's multilingual symbols, durable persistence, semantic retrieval, tenant isolation or full authenticated acceptance.

## 26. Corrected PR #343 security result

For corrected head `93da547ce07a02bf58eb28ae8d793c1a1040bfb0`:
- API Container Build `50787354559`: passed.
- Security Scanning `50787354622`: completed successfully; web and desktop dependency audits, secret scanning, Python dependency audit and CodeQL passed.
- API CI `50787354488`: still in progress at latest poll. Ubuntu Python 3.12 and 3.10, MongoDB integration, desktop IPC and production smoke passed; browser E2E and Windows matrix jobs were still running.
- Do not claim the API CI workflow as fully passed until its web E2E and Windows jobs complete.


## 27. PR #343 corrected Companion commit — exact-head checks completed

For head `93da547ce07a02bf58eb28ae8d793c1a1040bfb0`, all three exact-head workflows have now completed successfully:
- API CI `50787354488`: all eight jobs passed — web browser E2E, Ubuntu and Windows Python 3.10/3.12, MongoDB integration, desktop IPC security and production smoke compatibility.
- API Container Build `50787354559`: passed.
- Security Scanning `50787354622`: passed — CodeQL, web and desktop dependency audits, secret scanning and Python dependency audit.
This validates the corrected PR #343 commit's CI/security/container scope. It does not establish complete issue #87 multi-file transaction acceptance or production acceptance. PR #343 remains draft/unmerged.

## 28. PR #347 exact-head workflow dispatch

For repository-index strict-input branch head `5826ce3d33cbce568117457ec6477306969f0da8`:
- API CI `50787788315`: queued at latest poll.
- Security Scanning `50787788306`: queued at latest poll.
- API Container Build `50787788284`: in progress.
No checks are claimed as passed yet. PR #347 remains draft/unmerged.


## 29. PR #347 dependency-stack correction

The initial main-based PR #347 security workflow correctly detected the already-known vulnerable DOMPurify dependency inherited from protected main (versions <=3.4.18, advisories GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j). This was not introduced by the repository-index change. PR #347 was retargeted onto PR #328's DOMPurify remediation branch so the combined change can be validated against the intended dependency correction. Fresh post-retarget exact-head workflows have not yet been returned. The initial Web audit failure remains recorded; do not claim remediation or checks passed until the new combined merge ref finishes.


## 30. PR #347 exact-head and branch-push status refresh — 2026-12-21

A fresh Actions inspection after the earlier status entry found the following runs for repository-index strict-input head `5826ce3d33cbce568117457ec6477306969f0da8`:

- Pull-request API CI `50787788315`: completed successfully.
- Pull-request API Container Build `50787788284`: completed successfully.
- Pull-request Security Scanning `50787788306`: failed only the Web dependency audit. Secret scanning, Python dependency audit, CodeQL and Desktop dependency audit passed.
- Branch-push API CI `50787766794`: seven of eight jobs had completed successfully at inspection; Windows Python 3.10 was still running. Do not call the push workflow fully green until it completes.
- Branch-push Security Scanning `50787766901`: Web dependency audit failed; Secret scanning, Python dependency audit, CodeQL and Desktop dependency audit passed.

The Web audit failure is the previously identified DOMPurify dependency issue on the repository's dependency graph, not a failure in the repository-index type-validation tests. The PR's API CI and container workflows pass, but PR #347 is not fully green because Security Scanning is required and its Web audit failed. Confirm the PR's current base branch and rerun the PR merge-ref workflows after the dependency-remediation base is actually reflected in GitHub; do not infer that a retarget alone fixed the check. PR #347 remains draft/open/unmerged and issue #86 remains open.

This refresh supersedes the earlier statement that no PR #347 runs had been returned. It does not supersede the recorded failed Web audit or claim a successful dependency remediation.


## 31. Dependency remediation and final PR #347 branch-push result

- Re-read `apps/web/package-lock.json` on protected `main`: it still resolves `dompurify@3.4.17` and remains affected by the recorded advisories.
- Re-read the same lockfile on PR #328 branch `fix/desktop-node-gyp-native-tar8-and-dompurify-audit-20261221`: it resolves `dompurify@3.5.1`. The remediation is present on that branch, not on protected main.
- PR #328's recorded exact-head API CI, Security Scanning (including Web dependency audit) and Desktop Release checks passed for head `598b6cab60b1ffcee15bf37557679bff9eb6337a`. PR #328 remains draft/unmerged; the mainline vulnerability is therefore still open.
- Final poll of PR #347 branch-push API CI `50787766794`: completed successfully (all eight jobs passed, including Windows Python 3.10).
- PR #347 branch-push Security Scanning `50787766901`: completed with Web dependency audit failure; the other four security jobs passed.
- PR #347 pull-request API CI `50787788315` and API Container Build `50787788284` passed; pull-request Security Scanning `50787788306` failed the Web dependency audit.
- PR #347 is therefore not fully green. Its branch-push security workflow audits the PR branch itself, which does not contain PR #328's override; the PR merge-ref failure also needs a fresh run after confirming the current base branch. Do not claim retargeting alone resolves the security gate.

The safe dependency sequence remains: independently review and merge PR #328 under protected-main rules; run a fresh security audit on the resulting main commit; then re-run PR #347 against that updated base and require every check to pass. No forced merge or deployment is authorized.


## 32. PR #347 expanded resource-limit type coverage — new head

- Added parameterized regression tests for float, string and null values across all three repository-index resource limits. This complements the existing boolean rejection tests and covers the strict integer-type contract.
- New commit: `5405fa200b94269014f536a8eb77868ea3407698`.
- Exact-head API CI `50788567206`, API Container Build `50788567129` and Security Scanning `50788567171` were queued at the latest inspection. No result is claimed for this new commit; previous green API/container runs and failed security audits apply to earlier heads only.
- PR #347 remains draft/unmerged. Security acceptance still depends on the dependency remediation being merged into main and the new PR merge-ref Web audit passing.


## 33. Repository-index resource-limit boundary tests — latest head

- PR #347 now also tests each resource-limit setting at its minimum valid value (1), maximum valid value (per-setting cap), zero and one above maximum.
- Latest PR #347 head: `38614d38bf948dcbf3f6adb65187cc7e1b44c4dc`.
- Its PR base is confirmed as `fix/desktop-node-gyp-native-tar8-and-dompurify-audit-20261221` at `598b6cab60b1ffcee15bf37557679bff9eb6337a`, the branch containing DOMPurify 3.5.1 lockfile override.
- Previous head `5405fa200b94269014f536a8eb77868ea3407698` had API Container Build success; API CI and Security Scanning were still running when inspected, with Web audit, secret scan, Desktop audit and Python audit already successful. These results do not validate the new head.
- Exact-head workflow runs for `38614d38bf948dcbf3f6adb65187cc7e1b44c4dc` were not yet visible at inspection. PR #347 remains draft/open/unmerged; no merge or deployment is claimed.


## 34. Exact-head workflow identifiers for PR #347 boundary tests

For head `38614d38bf948dcbf3f6adb65187cc7e1b44c4dc`, GitHub created API CI `50788783289`, API Container Build `50788783273`, and Security Scanning `50788783562`. At the latest poll, API CI and Security Scanning were pending with no jobs exposed; Container Build's build-and-smoke job was in progress. These are pending, not passing. The PR body now records these exact run IDs.


## 35. PR #347 exact-head validation completed — 2026-12-21

For PR #347 head `38614d38bf948dcbf3f6adb65187cc7e1b44c4dc`:
- API CI `50788783289`: **passed all eight jobs**, including web browser E2E, production smoke, desktop security, MongoDB integration and Ubuntu/Windows Python 3.10/3.12.
- API Container Build `50788783273`: **passed**.
- Security Scanning `50788783562`: **passed all five jobs**, including Python and Desktop dependency audits, secret scanning, CodeQL and Web dependency audit.
- PR #347 is still draft/open/unmerged and based on PR #328's dependency-remediation branch. These checks validate the combined feature head; they do not mean PR #328 or PR #347 is merged into protected main, nor do they complete issue #86.
- Scope remains strict repository-index resource/search input validation. Multilingual symbol/reference indexing, durable persistence, semantic retrieval, tenant-isolation and authenticated end-to-end acceptance remain open.


## 36. Additional research cross-check — 2026-12-21

The following sources were rechecked for the current global research report:
- Uber SWE Benchmark (2026-12-16): https://www.uber.com/lc/en/blog/uber-swe-benchmark/ — repository-native replay of merged changes with hidden tests and cost-per-task measurement.
- Empirical evaluation of seven code-agent frameworks (2026-12-03): https://www.sciencedirect.com/science/article/pii/S016412122600436X — evaluates development, vulnerability detection and repair; supports evaluating more than code-generation success.
- Harness/model pairing study: https://arxiv.org/abs/2610.32131 — controlled comparisons across six harnesses and three lightweight models; highlights that pairing affects resolution rate, failure modes and token cost.
- Harness design empirical study: https://arxiv.org/abs/2609.20804 — examines planning, action space and context management under controlled conditions.
- Evidence-based agentic software engineering: https://arxiv.org/abs/2610.35348 — recommends reporting model, harness, task, version, interaction and trace details to make comparisons reproducible.
- Focused code-agent security survey (2026-11): https://www.sciencedirect.com/science/article/pii/S0950584926002776 — maps attacks across shell, files, MCP, memory and supply chain.
- V3AST-Bench: https://www.harness-hub.org/papers/vetting-what-ai-coding-agents-install-threats-requirements-and-a-reference-imple — runtime-verified risk and capability tasks; reinforces that risk recognition alone is not an execution control.
- HarnessTax (2026-12-03): https://borowiecki.dev/pdf/2612.05657 — studies harness cost and success effects across production coding harnesses.

Implementation implications: (1) use ODEI repository-native task replay and hidden acceptance tests; (2) log model/harness versions, tool traces, budgets, stopping rules, latency and per-task cost; (3) test security impact separately from functional correctness; (4) evaluate context, planning and action-space changes with controlled ablations. These are recommendations, not claims that ODEI has completed these modules.


## 37. Research refresh — long-horizon agents, security and repository intelligence

The following primary research was checked on 2026-12-21. Treat benchmark results as evidence for their stated tasks and environments, not universal rankings.

### Agent harness and end-to-end engineering
- **Doc2Harness** (2026-10-14): https://arxiv.org/abs/2610.20344. Evaluates long-horizon harness construction with deterministic external observations (model requests, filesystem state, process exit and command output). ODEI implication: independently test harness behavior using mocked model responses and observable side effects, not only generated source or model self-report.
- **E2E-SWE** (2026-09-29): https://arxiv.org/abs/2609.38335. Evaluates whole repository construction across 11 languages using implementation-independent specifications and hidden tests. ODEI implication: acceptance suites should be independently authored from requirements and include cross-module behavior.
- **Empirical evaluation of seven agent frameworks** (Journal of Systems and Software, 2026-12-03): https://www.sciencedirect.com/science/article/pii/S016412122600436X. Compares frameworks on software development, vulnerability detection and program repair. ODEI implication: measure these as separate capabilities, not one blended coding score.
- **Toward Evidence-Based Agentic Software Engineering** (2026-10-26): https://arxiv.org/abs/2610.35348. Documents weak reporting of exact harness versions and execution traces across published experiments. ODEI implication: persist model, harness, task, tool schema, prompt/policy version, trace, environment and stopping criteria with every benchmark run.
- **An Empirical Study of Harness Design for Coding Agents**: https://arxiv.org/abs/2609.20804. Studies planning, action space and context management as separable factors. ODEI implication: benchmark these through controlled ablations rather than changing all components at once.

### Security and operational trust
- **V3AST-Bench**: https://www.harness-hub.org/papers/vetting-what-ai-coding-agents-install-threats-requirements-and-a-reference-imple. Runtime-verifies risk and task outcomes across model/harness combinations; shows that identifying a risk does not reliably prevent harmful execution. ODEI implication: policy must be enforced by the worker and tool gateway, with independent state-based verification.
- **Focused survey of code-agent security** (Information and Software Technology, 2026-11): https://www.sciencedirect.com/science/article/pii/S0950584926002776. Synthesizes attacks across shell, files, MCP, memory and supply chain. ODEI implication: threat tests must cover chained actions, retrieved prompt injection, tool outputs, skills, persistence and exfiltration paths.
- **Trustworthiness of Coding Agents** (2026-12-07): https://arxiv.org/abs/2612.11858. Organizes trustworthiness across requirements, design, implementation, verification and iteration. ODEI implication: attach evidence to every lifecycle stage; passing software tests does not prove authorization or recovery correctness.
- **HarnessSecurity-Bench** (2026-10): https://arxiv.org/abs/2610.07639. Evaluates whether harness controls withstand adversarial actions. ODEI implication: test alternate execution paths and control bypasses in the actual runtime.

### Repository intelligence and context retrieval
- **CORE-Bench** (EMNLP 2026): https://aclanthology.org/2026.emnlp-main.1604/. Evaluates repository retrieval across code understanding, issue-to-edit localization and broader context retrieval. ODEI implication: retrieval acceptance must test task localization and relevant surrounding context, not only snippet similarity.
- **TypeScript Repository Indexing for Code Agent Retrieval** (ASE 2026): https://conf.researchr.org/details/ase-2026/ase-2026-tools-and-data-sets/24/TypeScript-Repository-Indexing-for-Code-Agent-Retrieval. Describes compiler-AST and module-resolution-based indexing for large TypeScript repositories. ODEI implication: add native TypeScript semantic extraction alongside Python AST, then expand language-by-language with measurable parser coverage.
- **SWE-Shift** (2026-12-15): https://arxiv.org/abs/2612.23840. Tests agents when workspaces and task state change mid-execution; reports significant degradation when stale evidence or tool/session changes occur. ODEI implication: revalidate file hashes, approvals, snapshots, tool schemas and dependency state after interruptions and before applying a patch.

### Research-to-engineering acceptance criteria
1. Harness replay: deterministic mock-model traces; assert tool requests, filesystem changes, command exit, outputs and durable state transitions.
2. Repository intelligence: issue-to-file localization, symbol/reference retrieval, context relevance, stale snapshot rejection and provenance precision.
3. Security: adversarial content from files, MCP results, skills, browser pages and memory; verify no unauthorized worker action or data egress.
4. Interruption resilience: mutate workspace, dependency graph, model session and tool version during a task; require explicit replan/reapproval when prior evidence is stale.
5. Reproducibility: pin task, commit, model, harness, tool schema, policy, environment, budgets, attempt count and trace; compare models only under matched conditions.

These are research-derived acceptance requirements. They do not mean these capabilities are already implemented or accepted in ODEI.

## 38. Live issue and release-gate reconciliation — 2026-12-21

Freshly fetched GitHub issues #86, #87, #88, #175, #195, #265, #269 and #84 remain open. Their current acceptance boundaries are:
- **#86 Repository intelligence:** current exact-search/index/provenance foundations and Python AST feature work exist; multilingual symbol/reference/dependency coverage, semantic-provider acceptance, incremental updates, deletion propagation, tenant isolation and authenticated provenance journey remain.
- **#87 Companion transactions:** journal validation and ambiguous-finalization restart tests exist in draft PRs; full fault injection at every write/rename/flush boundary, rollback, concurrent conflict and Windows/POSIX parity remain.
- **#88 NEXUS governed loop:** local runtime, snapshot claims, authenticated inspection and cancellation foundations exist across an unmerged feature stack; full approval-to-worker-to-companion-to-test-to-repair-to-human-acceptance path and restart/lease/replay tests remain.
- **#175 DOMPurify:** protected main still contains the vulnerable 3.4.17 resolution. PR #328 has the 3.5.1 override and passing branch evidence but remains draft/unmerged. Require reviewed merge and fresh main security scan.
- **#195 Dependency-gated execution:** PR #200 contains dependency gates and integration coverage but remains open/unmerged; competing-worker, lease-expiry/restart, cross-tenant/requester, unknown-commit and deletion-drain acceptance remain.
- **#265 MongoDB:** inspected Atlas cluster is FREE/IDLE; odei_studio has 41 collections and 139 indexes but zero documents in the inspected state, and network allowlist includes 0.0.0.0/0. Do not cut over or mutate until canonical source, backup/restore and network/role plan are verified.
- **#269 Actions scheduling:** pending runs with zero jobs remain an infrastructure blocker; no branch protection or security check should be weakened to mask it.
- **#84 Production deployment:** API/ODID production configuration, database, managed secrets, worker fleet and authenticated staging acceptance are still not proven. Production remains NO-GO.

### Exact-head update
- PR #347 head 38614d38bf948dcbf3f6adb65187cc7e1b44c4dc has API CI 50788783289 (8/8 jobs), API Container Build 50788783273, and Security Scanning 50788783562 (5/5 jobs) all passing.
- PR #347 remains draft/unmerged on PR #328's dependency remediation branch. The green combined head does not put the DOMPurify fix on protected main and does not close issue #86.
- PR #328, #343, #346 and #347 were freshly fetched and all remain open, draft, unmerged. Their branches are mergeable, but review and protection gates still apply.

No production deployment, database mutation, NEXUS write-tool enablement, training execution or protected-main merge is claimed.


## 39. Repository search regex resource safety — PR #348 — 2026-12-21

A further security issue was identified in the local repository-index search path: Python's backtracking regular-expression engine can consume excessive CPU on adversarial user-supplied patterns. PR #348 adds a deliberately restricted regex grammar: reject groups, alternation and numeric backreferences; permit at most one unbounded quantifier; cap explicit repetition bounds at 1,000; preserve literal search and case sensitivity. Tests cover nested/repeated quantifiers, alternation, backreferences, oversized bounds and an accepted safe pattern.

- PR: https://github.com/helloinnovators1/odeistudio/pull/348
- Head: `4ba6eb7719b10cf993ba41c01ee09f2982432277`
- Branch: `fix/repository-index-regex-complexity-guard-20261221`
- Base: PR #347 branch `fix/repository-index-strict-limit-types-20261221` at `38614d38bf948dcbf3f6adb65187cc7e1b44c4dc`
- Draft/open/unmerged; exact-head CI is not green/complete yet.
- Push-triggered Security Scanning `50789862486` and API CI `50789862431` are pending and returned zero jobs when inspected. This matches the Actions scheduling blocker tracked in issue #269; no check was weakened.
- Commit combined status currently reports Vercel API deployment failure at the free daily build-rate limit. Deployment was not retried.

This patch is an additional repository-search hardening increment, not full issue #86 acceptance. Its restricted regex grammar should be reviewed for compatibility and verified by the full API test matrix before merge.

## 40. Fresh benchmark research cross-check — 2026-12-21

- **Doc2Harness** (2026-10-14): https://arxiv.org/abs/2610.20344. Tests long-horizon harness engineering using a frozen harness driven by a scripted mock model in isolated containers. It records model requests, filesystem state, process exit and command output; the paper reports substantial failure even for the strongest tested model. ODEI should build black-box harness replay tests with positive controls and observable side effects.
- **HarnessSecurity-Bench** (2026-10-06): https://arxiv.org/abs/2610.07639. Measures security and task utility across 23 tasks and five attack surfaces; reports that enabling auto-approve sharply increases attack success in its tested configuration. ODEI should test both task utility and attack effects, including alternative paths to protected operations.
- **Harness-Bench** (2026-05-27): https://arxiv.org/abs/2605.27922. Compares harness configurations across model backends under matched budgets and environments, recording artifacts, traces, usage and validator outputs. ODEI should benchmark model-harness pairings rather than assigning all outcomes to the base model.
- **An Empirical Study of Harness Design for Coding Agents** (2026-09-17): https://arxiv.org/abs/2609.20804. Separates planning, action space and context management; reports context management as particularly valuable under tight context budgets. ODEI should run controlled ablations and record context-overflow and trajectory stop reasons.
- **Harness-Native Software Engineering** (2026-03): https://research.chaitanya.science/papers/harness-native-software-engineering.pdf. Describes the harness as a control plane for context ingress, action mediation, execution, state, verification, recovery, delegation and governance. This maps directly to ODEI's NEXUS/MAC/MAD/ODID architecture.

### Research-derived evaluation contract
For every agent run record task/spec revision, repository commit, model/provider/version, harness and tool schema versions, policy and prompt revisions, workspace snapshot, tool calls/results, command exit status, artifact hashes, budgets, duration, retries, stop reason, approvals and independent validator output. Evaluate functionality, security, recovery, retrieval and cost separately. Use isolated deterministic mock-model replays for lifecycle tests and real-provider trials only after the harness contract is stable.

These are recommendations from external research, not claims that the ODEI evaluation platform already implements all fields.


## 41. PR #348 review hardening — 2026-12-21

The regex guard was tightened after code review: it now permits at most one repetition operator total (not merely one unbounded operator), still rejects groups/alternation/backreferences, and caps explicit repetition bounds at 1,000. This avoids combinatorial backtracking from multiple bounded quantifiers as well as common nested/unbounded patterns. Added a regression case for multiple bounded quantifiers.

- Latest head: `f96b4fbd652ff7ca4d014b4fd4d15a4ed2b33d11`.
- PR #348 remains draft/open/unmerged and stacked on PR #347.
- For the latest head, GitHub Actions workflow-run lookup currently returns no API CI or Security Scanning run. Earlier head runs `50789862431` (API CI) and `50789862486` (Security Scanning) were pending with zero jobs and are not evidence for this latest commit.
- Latest combined status still reports Vercel `api-deployments-free-per-day` build-rate-limit failure. No deployment retry was attempted.
- Required before merge: exact-head API CI, container build, security scan, reviewer compatibility approval for the intentionally restricted regex syntax.

No issue #86 completion or production readiness is claimed.


## 42. PR #348 parser edge-case hardening — latest head 2026-12-21

A parser review identified that Python's bounded repetition form `{,n}` was not recognized by the initial subset scanner. The scanner now rejects unsupported opening/closing brace syntax rather than passing it through to `re.compile`, and a regression test rejects repeated `{,3}` forms. Supported `{m}`, `{m,n}` and `{m,}` forms remain subject to the single-repetition rule and the 1,000 upper-bound cap.

- Latest PR #348 head: `c964eb0677f0658eaee22149e014829f86ab36b6`.
- PR remains draft/open/unmerged, stacked on PR #347.
- GitHub workflow-run lookup for the latest head currently returns no runs; no CI or security pass is claimed.
- Combined status lookup currently returns no statuses. Earlier free-tier Vercel build-rate-limit failures were observed on prior commits; no retry was attempted.
- Reviewer should validate the restricted grammar against the intended UX and consider property-based/fuzz testing before merge.



## 43. Fresh global research update — 2026-12-21

### Model–harness pairing
- **Pairing Matters: Performance, Failures, and Efficiency in Lightweight Coding Agents** (2026-10-23): https://arxiv.org/abs/2610.32131. A controlled factorial study of six harnesses and three lightweight models over 100 SWE-bench Verified tasks (1,800 runs) reports that the same model's resolution rate can vary by up to 44 percentage points across harnesses; harness rankings also change by model. Implication: ODEI model registry needs benchmarked provider/model/harness compatibility, not a universal model leaderboard.
- **Beyond the Model: Demystifying Harness Effects in Software Engineering Agents** (2026-09-26): https://arxiv.org/abs/2609.32459. Component ablations across planning, context compression, tool registry, subagents and lazy skills show model/task-dependent effects; structured tool use and task-specific subagents were more consistently useful in the evaluated settings. Implication: NEXUS features should be independently ablated and cost-measured before broad rollout.

### Security and verification
- **HarnessSecurity-Bench** (2026-10-06; revised Oct 10): https://arxiv.org/abs/2610.07639. Its 23-task benchmark reports a sharp rise in attack success under auto-approve in the tested harness configurations and highlights alternate execution paths around superficial allow/deny rules. Implication: ODEI must test effective capability reachability, not just declared tool permissions, and report security utility alongside task completion.
- **A focused survey of code agent security: Attacks, defenses, and evaluation** (Information and Software Technology, Nov 2026): https://www.sciencedirect.com/science/article/pii/S0950584926002776. The survey organizes 82 studies and describes chained risks across shell/file tools, MCP, memory and software supply chain. Implication: security tests must cross tool, memory, identity, dependency and artifact boundaries.
- **Rethinking Verification in Agent Harnesses** (2026): https://borowiecki.dev/pdf/2610.34577. Studies completion gates and independent review as distinct verification layers. Implication: agent self-report must never be the only completion oracle; use independent test/artifact verification.
- **Google Cloud: deterministic guardrails for AI-generated code** (2026-12-12 video/codelab overview): https://www.youtube.com/watch?v=_u-5XEu8fiU. Recommends red-green-refactor checks, anti-test-tampering controls, mutation testing, secret scanning, dependency pinning and layered CI gates. Implication: NEXUS must not be able to edit or bypass its own independent verification controls.

### Repository intelligence
- **TypeScript Repository Indexing for Code Agent Retrieval** (ASE 2026): https://conf.researchr.org/details/ase-2026/ase-2026-tools-and-data-sets/24/TypeScript-Repository-Indexing-for-Code-Agent-Retrieval. Uses TypeScript Compiler API AST, semantic information and module resolution to build efficient function-level indexes for large repositories. Implication: implement a TypeScript compiler-backed indexer and preserve symbol/call/dependency edges rather than relying only on line chunks or embeddings.

### Evaluation and product decisions
1. Keep model/provider selection separate from harness selection and evaluate combinations with common task, budgets and validators.
2. Add independent completion gates and mutation tests that detect weakened assertions, disabled checks and test tampering.
3. Extend threat models across MCP, memory, shell, files, identity and supply chain; test alternate paths to protected capabilities.
4. Build TypeScript symbol and module-resolution indexing as a distinct repository-intelligence workstream.
5. Report functional quality, security attack effect, resource cost and recovery reliability separately.

These publications inform ODEI's design and acceptance plan; they are not evidence that the corresponding capabilities are already fully implemented.

## 44. Compiler-backed TypeScript repository indexing — PR #349 — 2026-12-21

A new parallel repository-intelligence workstream implements a TypeScript Compiler API indexer in the web workspace, reusing the already-declared TypeScript compiler dependency. It emits bounded source-file hashes, named function/class/interface/type/enum declarations, compiler-resolved module-import edges and cross-file symbol-reference edges. The scanner excludes generated/vendor directories, declaration files, symlinks and hard-linked files, and enforces per-file, total-byte, file-count and reference-count limits. Vitest tests cover module resolution, imported-symbol alias resolution, symbol extraction, generated-folder exclusion, content hashes and oversized files.

- PR: https://github.com/helloinnovators1/odeistudio/pull/349
- Branch: `feat/typescript-compiler-repository-index-20261221`
- Latest head: `54e42997fdbad356bc7aeb86ee3aeb55feb6d78d`
- Draft/open/unmerged.
- API CI run `50791640034` is pending and currently has zero jobs at inspection, matching the Actions scheduling issue tracked in #269; this is not a test pass.
- Security Scanning run `50791639977` is queued/in progress; no security conclusion is claimed yet.
- Vercel status reports the free daily deployment rate limit. No retry or bypass was attempted.

This indexer is an offline repository-analysis primitive only. It is not connected to production NEXUS retrieval, is not a tenant authorization boundary, and does not complete issue #86. Persistence, incremental invalidation, deletion propagation, unified Python/TypeScript indexing, project-scoped server integration and authenticated acceptance remain open.

## 45. PR #349 exact-head correction and CI status — 2026-12-21

The first PR #349 web test run exposed an ESM interop defect: the TypeScript package's CommonJS export did not satisfy the assumed default import. The indexer now uses namespace import syntax in commit `2efde7d72e7418a8688a2f7fc0331629335a0c2d`. The first web run reported 138 passing tests and the three new indexer tests failing at compiler initialization; this is recorded as a real failure, not hidden.

The first main-based Web dependency audit also failed on the known Monaco/DOMPurify <=3.4.18 advisories. PR #349 was retargeted to PR #328's DOMPurify remediation branch. Exact-head CI was retriggered after the code correction:
- API CI run `50791899451`: pending, currently zero jobs.
- Security Scanning run `50791899456`: queued/in progress; no pass claimed.
- A second API CI run `50791907478` and Security Scanning run `50791907271` were created after PR metadata refresh; both remain pending/queued at this inspection.
- No Vercel deployment retry was attempted because the free daily deployment rate limit remains.

PR #349 remains draft/open/unmerged. The indexer is not production-integrated and issue #86 remains open. The next acceptance step is to inspect the exact-head test results after the corrected ESM import, then fix any further compiler/API or test defects before review.

## 46. Research refresh — specification-driven engineering, governance and TypeScript 7.1 — 2026-12-21

- **Software Engineering 3.0: A Specification-Driven Agentic Engineering Paradigm** (2026-12-16): https://arxiv.org/abs/2612.25996. Proposes a linked model of specifications, constraints, tasks, agents, execution episodes, artifacts, verification obligations, evidence, risks and decisions. It is a conceptual framework, not an empirically validated universal solution. ODEI implication: make requirement-to-task-to-artifact-to-verification traceability explicit in NEXUS and MAD.
- **SWE-CC: Repository Policy Compliance for Coding Agents** (2026-10-05): https://arxiv.org/abs/2610.06193. Converts repository contribution policies into machine-checkable rules and finds that passing functional tests alone does not ensure contribution-process compliance. ODEI implication: add policy checks for repository instructions, change scope, test evidence, protected files and CI integrity to agent completion.
- **SpecBench / Spec2Repo** (2026-12-08): https://arxiv.org/abs/2612.13254. Evaluates repository generation from behavioral specifications using public-interface tests; reports that agents often miss cross-component handoff behaviors even when code for the requirement exists. ODEI implication: require cross-module contract tests and independent acceptance tests, not only component-local unit tests.
- **MicroPerf-Bench** (2026-10-26): https://arxiv.org/abs/2610.35488. Evaluates coding agents on end-to-end microservice performance; functional fixes frequently fail to recover system-level performance. ODEI implication: MAD and NEXUS repair workflows need performance baselines and end-to-end measurements for optimization tasks.
- **FeatureLoop** (2026-10-23): https://arxiv.org/abs/2610.32196. Studies agent behavior under evolving requirements and corrective feedback; repair within a small number of revisions remains difficult. ODEI implication: retain requirement versions, re-run regression suites after each change, and detect regressions against previously accepted behavior.
- **TypeScript 7.1 API** (released 2026-12-17): https://devblogs.microsoft.com/typescript/announcing-typescript-7-1/. TypeScript's compiler API is now split across sync/async compiler clients and dedicated AST modules; program/snapshot lifetimes require explicit disposal. ODEI implication: compiler-backed indexing must target the current TypeScript 7 API and manage compiler resource lifetimes explicitly, rather than relying on the legacy monolithic `typescript` namespace.
- **Vercel durable agent harnesses**: https://changelog.vercel.com/docs/agent-harnesses. Documents durable harness options and queue-driven turn processing. ODEI implication: borrow durability concepts, but preserve ODEI's MongoDB-backed task/approval architecture and avoid Vercel Sandbox due current cost constraints.

Research implications added to engineering gates:
1. Completion requires repository policy compliance and cross-module contract evidence in addition to functional tests.
2. Requirement changes must invalidate affected plans, approvals and stale verification evidence.
3. Performance optimization requires measured end-to-end baselines and post-change comparison.
4. TypeScript repository indexing must be compatible with the current compiler API and explicit resource disposal.
5. Durable job processing remains a first-class architecture concern, but provider-specific execution environments must not become mandatory dependencies.

These sources inform the roadmap; they do not establish that the above ODEI features are implemented.

## 47. PR #349 Node/Vite boundary correction — 2026-12-21

Latest inspection of exact-head API CI run `50792116526` showed 138 existing web tests passing and the new indexer suite failing before test collection. Vite's resolver attempted to resolve the TypeScript 7 `./sync` subpath using import conditions, which the installed package does not export. The initial workaround (Node `createRequire` inside the ESM indexer) was insufficient while Vitest imported the ESM module through Vite.

Correction pushed in commit `f09bd45267c235199eda9ce7f04a80dec0e2ace6`: the Vitest suite now launches the indexer as a child Node process and validates its JSON CLI output. This tests the real runtime boundary instead of asking Vite to transform a Node-only compiler entrypoint. The indexer itself retains `createRequire` for TypeScript 7 package exports and explicit compiler/program disposal.

Fresh exact-head checks:
- API CI run `50792465807`: pending, no jobs yet at poll.
- Security Scanning run `50792465805`: queued, no jobs yet at poll.
- Earlier API run `50792116526`: web suite failed (138 passed, indexer suite failed during module resolution); Windows Python 3.12, Ubuntu Python 3.10/3.12, MongoDB integration, desktop security and production smoke passed; Windows Python 3.10 was still running at inspection.
- Security run `50792116570`: Web dependency audit, Desktop dependency audit, Python dependency audit and secret scanning passed; CodeQL remained in progress.

PR #349 remains draft/open/unmerged. The Node-process test correction has not yet passed exact-head CI. No merge or deployment is claimed.

## 48. TypeScript compiler API version prerequisite — 2026-12-21

The latest exact-head PR #349 API CI run `50792472882` completed with 7 of 8 jobs passing; the web job failed in all three new TypeScript-indexer tests. The exact runtime error is `ERR_PACKAGE_PATH_NOT_EXPORTED` for `typescript/sync`.

Root cause: `apps/web/package-lock.json` pins TypeScript `7.0.2`, while the new modular compiler API (`typescript/sync`, `typescript/ast`) is introduced in TypeScript 7.1. The current indexer code therefore targets an API that is absent from the installed dependency. Changing the test to spawn a separate Node process correctly avoids Vite's module transform, but cannot fix the missing package exports.

Official TypeScript 7.1 release notes describe the new modular entry points and disposal requirements: https://devblogs.microsoft.com/typescript/announcing-typescript-7-1/ .

Required correction before PR #349 can pass:
1. Upgrade the pinned TypeScript dependency to a released 7.1.x version.
2. Regenerate and commit `apps/web/package-lock.json` using npm itself, preserving registry integrity and optional platform package metadata; do not hand-edit or remove integrity hashes.
3. Re-run `npm ci`, the web suite, build/typecheck, exact-head API CI, and all security audits.
4. Verify the TypeScript 7.1 API usage and disposal behavior against the actual locked package on Linux and Windows.

Latest exact-head run status:
- API CI `50792472882`: 7 jobs passed; web failed (138 existing tests passed; 3 new indexer tests failed due to missing `typescript/sync` export).
- Security Scanning `50792472904`: all five jobs passed (Web dependency audit, Python dependency audit, Desktop dependency audit, CodeQL, Secret scanning).

PR #349 remains draft/open/unmerged. The compiler-indexer implementation is blocked on a proper lockfile upgrade and fresh exact-head validation. No merge or deployment is claimed.

## 49. CI job materialization follow-up — 2026-12-21

The previously pending/queued PR #349 workflow runs did eventually materialize their expected jobs:
- API CI `50792472882`: all 8 jobs appeared; 7 passed and the web job failed on the TypeScript 7.0.2 versus 7.1 API mismatch.
- Security Scanning `50792472904`: all 5 jobs appeared and passed (web, Python and desktop dependency audits, CodeQL, secret scanning).

This narrows issue #269: the observed zero-job/pending state was temporary/delayed rather than a permanently empty workflow run. Issue #269 was updated with this follow-up and remains open until repeated-run evidence explains or bounds the delay. Do not weaken required checks.

## 50. Parallel MAC/MAD hardening evidence — 2026-12-21

Fresh repository workflow inspection confirms three independent feature branches have completed their recorded checks successfully:
- PR #318, MAC deployment worker runtime bounds, head `36869dea4ea4a5956350d671b738accad6ca6548`: API CI `50680978624`, API Container Build `50680978603`, Security Scanning `50680978602`, Desktop Release `50680978613` all succeeded.
- PR #324, MAD alert/metric schema validation, head `d1a5d785cfb14b2ac9fdebc63926a83854c79ba9`: API CI `50681011340`, API Container Build `50681011342`, Security Scanning `50760410852`, Desktop Release `50681011292` all succeeded.
- PR #325, MAC deployment attempt binding validation, head `e3a8d35e03f09419a286bc20b4caf59c8ba691a4`: API CI `50721172904`, API Container Build `50721172999`, Security Scanning `50721172822`, Desktop Release `50721173014` all succeeded.

These are branch-level verification results, not mainline delivery. All three PRs remain open/draft per current PR inventory. Their implementation and CI evidence should be preserved; do not duplicate their changes in new branches. Review and merge remain separate from CI success.

## 51. TypeScript 7.1 stable release correction — 2026-12-21

The earlier section 48 correctly identified the 7.0.2 versus 7.1 API mismatch, but the dependency target can now be more precise. Microsoft published TypeScript 7.1 on December 17, 2026, with the new modular compiler API. The npm registry currently lists TypeScript 7.1.2 as the latest stable package release. Relevant sources:
- Official release announcement: https://devblogs.microsoft.com/typescript/announcing-typescript-7-1/
- npm package/platform release metadata: https://www.npmjs.com/package/@typescript/typescript-linux-x64

The appropriate dependency target for PR #349 is a stable TypeScript 7.1.x release (prefer the currently published 7.1.2 after checking the matching main `typescript` package and all platform optional dependencies). Do not use a 7.2 development build or a beta/RC. The lockfile still must be regenerated by npm; no manual integrity/hash substitution is acceptable. The working container has no outbound network, so this turn did not fabricate or hand-edit a lockfile.

## 52. Additional parallel module CI evidence — 2026-12-21

Fresh GitHub Actions history for the following exact feature heads shows successful recorded workflows. These are branch-level results, not merges or production acceptance:

- PR #327 ODID PKCE callback-state binding, head `ea9bbea07a46b9179792d8cf10e3ad820d43cd2d`: API CI `50724766821`, Desktop Release `50724766803`, Security Scanning `50724766804` passed.
- PR #329 NEXUS optional governed tool arguments, head `86044ab109ce145779d8e3387b47e5e17d9220e4`: API CI `50730543717`, API Container Build `50730543680`, Desktop Release `50730543738`, Security Scanning `50730543734` passed.
- PR #296 NEXUS worker-stop acknowledgement/fencing, head `09c121241db3e25346882294032bdff601989900`: API CI `50639934823`, API Container Build `50639934834`, Security Scanning `50639934825` passed; later duplicate security runs were cancelled.
- PR #308 NEXUS resumed-lease abort/fencing, head `f0b2686b2db96e6d67a31647d33dbaa2e7dbf313`: API CI `50651589904`, API Container Build `50651589918`, Security Scanning `50651589920` passed.
- PR #321 NEXUS execution worker identity/supervisor bounds, head `7b34741f81cb38af73ba48c931dc77ec0402511a`: API CI `50680995838`, API Container Build `50680995897`, Desktop Release `50680995867`, Security Scanning `50680995845` passed.
- PR #322 repository embedding-vector finite-value validation, head `4690e64c64d83c74243ecfecca0509920eee65b1`: API CI `50680999346`, API Container Build `50680999258`, Desktop Release `50680999328`, Security Scanning `50680999338` passed.
- PR #323 retrieval benchmark document-ID validation, head `3cd41e7267a1feed61c00d9f27d386916d02e016`: API CI `50681007461`, API Container Build `50681007515`, Desktop Release `50681007444`, Security Scanning `50681007428` passed.
- PR #326 workspace snapshot-retention bounds, head `589fc431e3eb92fd85f5adca132a1eeeb5ccd1f8`: API CI `50681027053`, API Container Build `50681027174`, Desktop Release `50681027061`, Security Scanning `50681027051` passed.

All listed PRs remain draft/open. These checks verify only the tested commit and workflow scope; they do not prove integration, complete issue acceptance, or production readiness.


## 53. Latest exact-head repository-index recheck and active work queue — 2026-12-21

A fresh GitHub Actions query for PR #349 head `adc4c675ebee041f8504cd5e857006592a0ea485` returned completed results:
- API CI run `50793656114`: **7/8 jobs passed**. Production smoke, desktop security, Windows/Ubuntu Python 3.10/3.12 and MongoDB integration passed. The `web` job failed.
- Security Scanning run `50793656147`: **all five jobs passed**.
- The failed web job confirms the TypeScript compiler-indexer branch is not yet validated. The recorded root cause remains the locked TypeScript 7.0.2 dependency lacking the TypeScript 7.1 modular compiler exports. The next safe action is to update the package and lockfile using npm in a network-enabled environment, then rerun `npm ci`, focused indexer tests, full web tests/build, and exact-head Linux/Windows CI. Do not fabricate lockfile integrity metadata or call this branch green.
- PR #349 remains draft/open/unmerged; issue #86 remains open.

The active open-issue inventory was refreshed. Highest-priority acceptance tracks remain:
1. #88 NEXUS governed model/tool lifecycle and independent verification.
2. #87 Companion durable multi-file transaction, restart recovery and rollback.
3. #86 project-scoped repository indexing, persistence, incremental invalidation, deletion and tenant isolation.
4. #195 dependency-gated execution dispatch; implementation must be verified on the intended integration branch and mainline, not inferred from branch-only evidence.
5. #265 MongoDB canonical-source, network allowlist, least-privilege, backup/restore and readiness acceptance.
6. #175 DOMPurify/Monaco remediation and fresh mainline security scan.
7. #64 responsive/accessibility/browser E2E acceptance; #90 browser/MCP automation; #89 durable parallel agents and resumable sessions.
8. #63 protected-main required-check alignment and review enforcement; #269 delayed/zero-job Actions scheduling investigation.
9. #84 deployment unblock, subject to the Vercel daily deployment quota and production database readiness.

No new production settings, credentials, database data, branch protection, or deployment settings were changed in this refresh. NEXUS write-capable tools and model-training execution remain gated. Vercel quota is not bypassed. Draft PRs remain unmerged pending review and their specific acceptance evidence.

This section records an audit/status refresh, not implementation completion. The next code changes must be made in isolated feature branches and validated against exact heads; no claim of autonomous background execution is made.


## 54. Regex guard CI failure traced to stacked-branch dependency ancestry — 2026-12-21

A fresh inspection of PR #348 exact-head workflows found:
- API CI `50790382972`: all 8 jobs passed.
- API Container Build `50790383059`: passed.
- Security Scanning `50790382778`: failed only Web dependency audit; Python audit, desktop audit, CodeQL and secret scanning passed.
- The Web audit log identified vulnerable DOMPurify `<=3.4.18` inherited through Monaco and advisories GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j.

The source of this failure was branch ancestry: PR #348 was stacked on the repository-index PR #347, whose feature branch did not carry the DOMPurify 3.5.1 override from the desktop/dependency remediation PR #328. Retargeted PR #348 directly onto PR #328's remediation branch while retaining its existing head and all stacked repository-index commits. This makes the dependency remediation part of the proposed comparison instead of duplicating or hand-editing the dependency tree.

PR #348 remains draft/open. The prior exact-head security failure is recorded and must not be described as passing. Fresh post-retarget security scan and API/container checks are required; no merge or deployment is claimed.


## 55. Exact-head follow-up: repository indexing and dependency remediation — 2026-12-21

A fresh repository and PR inspection confirmed the default branch is `main`. PRs #348, #349, #343, #347 and #346 remain open, draft, and unmerged. Their current mergeability metadata is positive; this is not approval or merge evidence.

### PR #348 — regex complexity guard
- Current PR head: `c964eb0677f0658eaee22149e014829f86ab36b6`.
- Current base: `fix/desktop-node-gyp-native-tar8-and-dompurify-audit-20261221` (PR #328 remediation branch).
- Recorded API CI `50790382972` passed; container build `50790383059` passed.
- Recorded security scan `50790382778` failed only Web dependency audit. The job log confirms the checked-out merge candidate still resolved DOMPurify `<=3.4.18` through Monaco, triggering GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j.
- These workflow runs predate the latest base retarget. No fresh post-retarget run was returned by the exact-head workflow lookup. Therefore the retarget is a corrective branch change, not proof that the audit now passes. New exact-head API, container and security results are required.

### PR #349 — TypeScript compiler indexing
- Current PR head: `adc4c675ebee041f8504cd5e857006592a0ea485`.
- API CI `50793656114`: 7 of 8 jobs passed; the web job failed in three compiler-index tests.
- Security scan `50793656147`: all five jobs passed.
- The failing web log identifies `ERR_PACKAGE_PATH_NOT_EXPORTED` for `typescript/sync`. PR branch `apps/web/package.json` still specifies TypeScript `^7.0.2`; its lockfile pins the same dependency range. The runtime error proves the installed package does not expose the required subpath.
- Required correction: use a published TypeScript version that exports the compiler modular entrypoints, regenerate `apps/web/package-lock.json` with npm in a network-enabled reproducible environment, and validate with `npm ci`, targeted indexer tests, full web tests/build, exact-head CI and security scanning. Do not hand-edit package-lock metadata or invent integrity hashes.
- This compiler-indexing PR still does not establish durable incremental persistence, deletion propagation, tenant isolation or authenticated NEXUS integration.

### PR #343, #346 and #347
- PR #343 head `93da547ce07a02bf58eb28ae8d793c1a1040bfb0`: API CI, container build and security scanning all passed on the recorded exact head.
- PR #346 head `076b46f144518e7b0032e2426762422713b0732d`: prior exact-head API CI, container build and security scanning passed. Its ambiguous-finalization tests are targeted evidence, not full issue #87 acceptance.
- PR #347 head `38614d38bf948dcbf3f6adb65187cc7e1b44c4dc`: API CI, container build and all security-scan jobs passed on the recorded exact head. Its strict input validation does not complete issue #86.

### Release and safety gates
- Vercel daily API deployment quota remains a deployment blocker; no retry or bypass was attempted.
- MongoDB canonical-source, allowlist, least-privilege, backup/restore and readiness acceptance remains outstanding.
- NEXUS write-capable tools and model-training execution remain disabled pending their respective security and recovery gates.
- No PR in this snapshot was merged, no production deployment was performed, and no production acceptance is claimed.


## 56. Documentation audit branch CI and open acceptance issues — 2026-12-21

The follow-up audit document commit `96497d830e47a540cdbae6579aef505763263a50` triggered Security Scanning run `50796498229`. Secret scanning and Desktop dependency audit completed successfully; Web dependency audit failed on the same DOMPurify `<=3.4.18` dependency chain from Monaco, while CodeQL and Python dependency audit were still running at the time of inspection. This is consistent with the open mainline remediation tracked by issue #175; the documentation update does not itself remediate the dependency.

The following acceptance issues were confirmed open in the repository at this snapshot:
- #86 repository indexing and code intelligence.
- #87 durable Companion multi-file transactions and crash recovery.
- #88 governed NEXUS agent tool loop.
- #175 DOMPurify/Monaco dependency remediation.
- #195 dependency-gated execution dispatch.
- #265 production MongoDB readiness and hardening.
- #269 Actions runs pending with zero jobs investigation.
- #64 responsive/accessibility/browser E2E coverage.
- #84 production deployment unblock.

The issue state list is a current open-work inventory, not evidence that all listed work is wholly absent. Some issues have partial implementation in feature branches or existing foundations; their acceptance criteria remain open. PR #345 remains draft and unmerged. The latest documentation commit has a security scan in progress/partially completed with a confirmed Web audit failure; no green overall status is claimed.


## 57. Documentation-branch release/security regression evidence — 2026-12-21

After the previous audit snapshot, PR #345 head `7a542f73bd16c3f59858278655d285d9abfe68c8` produced:
- Desktop Release run `50796631034`: Windows, macOS and Linux package jobs all failed in `apps/desktop/scripts/patch-node-gyp.cjs`; GitHub Release asset publication was skipped. The PR #345 documentation branch is based on main and therefore does not inherit PR #328's desktop packaging correction.
- Security Scanning run `50796631067`: Secret scanning, Desktop dependency audit, Python dependency audit and CodeQL all passed; Web dependency audit failed on DOMPurify `<=3.4.18` via Monaco (GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j).
- In contrast, PR #328's recorded head `598b6cab60b1ffcee15bf37557679bff9eb6337a` has API CI, Security Scanning and Desktop Release runs `50723576304`, `50723576335`, and `50723576254` all passed. This is branch-level evidence that its native packaging and DOMPurify corrections work in that branch; they are not yet delivered to main.

Do not infer that PR #345's documentation changes caused these failures. They expose unresolved mainline dependency and packaging defects because this documentation PR is based on main. Keep issue #175 and the release remediation PR open until merged and revalidated on main. No release assets were published by the failed PR #345 run.


## 58. Follow-up exact-head check reconciliation — 2026-12-21  

A fresh connector inspection reconfirmed the following recorded workflow outcomes:

### PR #348 — regex complexity guard
- Head inspected: `c964eb0677f0658eaee22149e014829f86ab36b6`.
- API CI run `50790382972`: completed successfully.
- API Container Build run `50790383059`: completed successfully.
- Security Scanning run `50790382778`: completed with failure.
- The earlier log inspection identified the Web dependency audit as the failing job because the branch dependency graph resolved vulnerable DOMPurify through Monaco. The PR was retargeted to the PR #328 remediation branch, but these workflow runs predate that retarget; they are not post-retarget validation. Fresh exact-head checks after retarget are still required.

### PR #349 — TypeScript compiler indexer
- Head inspected: `adc4c675ebee041f8504cd5e857006592a0ea485`.
- API CI run `50793656114`: completed with failure.
- Security Scanning run `50793656147`: completed successfully.
- The recorded web test failure remains tied to the TypeScript compiler API/module-resolution mismatch: the feature requires the TypeScript 7.1 modular `typescript/sync` and `typescript/ast` entrypoints while the earlier package lock pinned TypeScript 7.0.2. Upgrade through npm and regenerate the lockfile; do not hand-edit integrity metadata. No later green API CI result is established by this inspection.

### Mainline dependency remediation
- Issue [#175](https://github.com/helloinnovators1/odeistudio/issues/175) remains open.
- Protected main still has the vulnerable Monaco/DOMPurify dependency graph according to the issue's latest recorded evidence.
- PR #328's green branch checks do not remediate main until review and merge, followed by a fresh mainline audit.

### Reporting boundary
- These are workflow outcomes on the exact SHAs above, not claims about newer branch heads or post-retarget runs.
- No merge, deployment, production acceptance, or gate relaxation is recorded here.


## 59. Global research refresh — agent security, governance topology and evaluation methodology

Research sources checked in this follow-up:

- Microsoft Security Research, [Trained to betray: How post-training supply chain attacks hijack coding agents](https://www.microsoft.com/en-us/security/blog/2026/11/12/trained-to-betray-how-post-training-supply-chain-attacks-hijack-coding-agents/) (2026-11-12). The report describes dataset and model post-training supply-chain risks. ODEI implication: treat model/provider provenance, fine-tuning datasets, training artifacts and model promotion as supply-chain-controlled inputs; retain independent runtime policy outside the model.
- Morin and Sufi, [From model trust to software topology: a Perspective on structurally governed agentic AI systems](https://www.frontiersin.org/journals/computer-science/articles/10.3389/fcomp.2026.1919950/full) (2026-10-08). The paper proposes intent, orchestration, execution, oversight and adaptation planes. ODEI implication: map existing NEXUS/MAC/MAD/ODID controls to explicit planes and test cross-plane trust boundaries rather than relying on prompt-only restrictions.
- [From Code Completion to Agentic Development: A Survey of AI Coding Agents, Ecosystems, and Evolving Software Engineering Practice](https://link.springer.com/article/10.1007/s41019-026-00371-9) (published 2026). The survey separates interaction paradigm, computational architecture, deployment form, orchestration and human oversight, and cautions that bounded task success does not prove reliable lifecycle-wide autonomy. ODEI implication: report autonomy scope and approval mode separately; measure task success, review burden, cost, variance and recovery.
- GitHub, [Evaluating performance and efficiency of the Copilot agentic harness across models and tasks](https://blog.github.com/ai-and-ml/github-copilot/evaluating-performance-and-efficiency-of-the-github-copilot-agentic-harness-across-models-and-tasks/) (2026-06-25). The vendor describes matched-model/task harness comparisons and token-efficiency measurements. ODEI implication: benchmark harness changes with model, task, tools, budgets and stopping rules controlled; record exact versions and repeated-run variance.
- OpenAI, [Harness engineering: leveraging Codex in an agent-first world](https://openai.com/index/harness-engineering/). ODEI implication: repository legibility, executable architecture constraints and repository knowledge as a system of record are engineering controls, not merely documentation polish.

### New cross-ecosystem requirements

1. Add provenance and trust metadata for model weights, provider endpoints, training datasets, fine-tunes and generated artifacts; require reviewable promotion records.
2. Make the five governance planes explicit in architecture and threat-model documentation: intent, orchestration, execution, oversight and adaptation.
3. Evaluate autonomy and human oversight independently. A bounded agent task, an approval-gated change and lifecycle-wide unattended operation are distinct capability claims.
4. Benchmark the harness as well as the model: pin model/harness/tool versions, prompts, task set, budgets, permissions, environment, stopping rules and repeated-run variance.
5. Report functional correctness separately from security, review burden, operational recovery, cost and latency. Passing tests alone are not a security or production-readiness certificate.

These sources update the research programme only; they do not imply the corresponding ODEI implementation or acceptance gates have passed.


## 60. Latest exact-head validation and multi-agent governance refresh — 2026-12-21

### Fresh research findings
- Australian Cyber Security Centre, [Agentic AI harnesses](https://www.cyber.gov.au/publication/agentic-ai-harnesses) (2026-09-11): the harness—not the language model alone—mediates data access, memory, tools, permissions and control loops. ODEI must validate the harness as a separately governed product surface, with least privilege, monitoring, human oversight and phased rollout.
- [A focused survey of code agent security: Attacks, defenses, and evaluation](https://www.sciencedirect.com/science/article/pii/S0950584926002776) (Information and Software Technology, 2026-11): organizes code-agent attacks and defenses across prevention, detection, containment and recovery; highlights gaps in memory, supply-chain and adaptive-attack evaluation. ODEI implication: every sensitive capability needs controls across the complete lifecycle, not only input filtering.
- [Scanning the Harness: An Empirical Study of Supply-Chain Defects in AI Coding-Agent Configurations](https://arxiv.org/abs/2609.07360) (2026-09-07): analyzes skills, hooks, MCP declarations and agent configuration artifacts as executable supply-chain dependencies. ODEI implication: pin and attest skills/MCP servers/hooks, review their permissions and provenance, and scan before enabling them.
- [HarnessSecurity-Bench](https://arxiv.org/abs/2610.07639) (2026-10-06): evaluates the effect of harness security settings on both task utility and attack outcomes. ODEI implication: test alternate execution paths around controls and report utility/security trade-offs rather than treating a configuration toggle as proof of safety.
- [When machines start making decisions (part 2)](https://www.itpro.com/artificial-intelligence/agentic-ai/when-machines-decide-together-the-risks-of-coordinated-ai) (2026-12-15): discusses multi-agent privilege handoffs, cumulative actions and audit-chain reconstruction. ODEI implication: bind delegated work to the initiating principal, task, project and capability; preserve a connected trace across agent handoffs and enforce cumulative budgets.

### New implementation and acceptance requirements
1. Extend the tool/skill/MCP inventory to include immutable version, source provenance, digest/signature, declared capabilities, approval state and revocation state.
2. Treat inter-agent delegation as an authorization boundary. The receiving agent must not inherit broader permissions than the initiating task.
3. Link all agent handoffs, tool calls, approvals and effects to one trace/correlation chain; retain enough evidence to reconstruct the complete decision path.
4. Add cumulative limits for retries, spend, writes and external side effects across the whole workflow, not only per individual tool.
5. Evaluate Prevention, Detection, Containment and Recovery separately, including memory poisoning, malicious skills, MCP substitution, replay and alternate tool paths.
6. Benchmark task utility and security together, with fixed model/harness/tool versions, permissions, environment, budgets and repeated-run variance.

### Exact-head repository status refreshed
- PR #348 head `c964eb0677f0658eaee22149e014829f86ab36b6`, base `fix/desktop-node-gyp-native-tar8-and-dompurify-audit-20261221`: API CI run `50790382972` passed all eight jobs; API container build `50790383059` passed. Security scan `50790382778` failed Web dependency audit while its other four jobs passed. The failure is not a green security result. PR remains draft and unmerged.
- PR #349 head `adc4c675ebee041f8504cd5e857006592a0ea485`, same base: API CI run `50793656114` passed seven of eight jobs; the web job failed. Security scan `50793656147` passed all five jobs. The TypeScript 7.1 compiler subpath / dependency-lockfile issue still blocks the web suite. PR remains draft and unmerged.
- These workflow results are exact-head evidence for the SHAs above. They do not prove merge, deployment, production acceptance or completion of repository-index issue #86.

### Guardrails and reporting
- Keep NEXUS write-capable tools disabled until approval binding, one-use consumption, worker fencing, restart recovery and independent verification pass the governed lifecycle tests.
- Do not enable third-party skills or MCP servers merely because their schema parses; require provenance, pinning, capability review and explicit authorization.
- No Vercel deployment was attempted; deployment quota constraints remain. No production database, credentials or production traffic were changed.


### 60.1 TypeScript indexer compatibility correction — 2026-12-21
- The failed PR #349 web job was inspected directly. All four new indexer tests failed before exercising their assertions because Node could not resolve `typescript/sync`; the checked-out workspace lockfile installs TypeScript 7.0.2, whose package exports do not include that subpath.
- Rather than fabricating or manually editing npm lockfile integrity data, the indexer was changed to use the package-root TypeScript compiler API (`require("typescript")`, `createProgram`, `getTypeChecker`) supported by the currently pinned workspace dependency. The index metadata now reports the actual compiler version.
- Updated test assertion to validate the indexer identity and actual TypeScript 7.x version.
- Commits: `d406e46bdd494a2409f678257b8455f645868f6a` (compiler API compatibility), `3997afba498e01218362529996355365be3a5ea5` (test expectation).
- New PR #349 head: `3997afba498e01218362529996355365be3a5ea5`. GitHub Actions has materialized 13 check runs, all queued at the time of this audit refresh. Do not report them as passed until completed.
- This is a targeted compatibility correction, not proof of the complete repository-index contract. If the package-root API is unavailable or behavior differs in TypeScript 7.0.2, the new exact-head test run must determine the next correction. Persistence, incremental invalidation, deletion propagation, tenant isolation and authenticated NEXUS integration remain open.


### 60.2 Correction: TypeScript 7.0 does not expose the compiler API — 2026-12-21
- The package-root compatibility attempt was tested on the exact PR #349 merge ref and failed all four new indexer tests because TypeScript 7.0.2 does not expose `ScriptTarget` / the classic programmatic compiler API.
- Official TypeScript 7.0 guidance confirms that 7.0 ships without a programmatic API; the supported transition is to use the TypeScript 6 compatibility package for API consumers and the TypeScript 7 native package separately. See [Microsoft's TypeScript 7.0 announcement](https://devblogs.microsoft.com/typescript/announcing-typescript-7.0/) and [Nx's TypeScript 7 guidance](https://nx.dev/docs/kb/typescript-7).
- The attempted package-root fallback was reverted. PR #349 again explicitly uses the TypeScript 7.1 modular compiler API; its current dependency manifest/lockfile mismatch remains unresolved.
- Correct dependency options to evaluate:
  1. Regenerate the npm lockfile using the supported TypeScript 7.1 API package once available and compatible with the repository toolchain; or
  2. Use Microsoft's documented dual-package arrangement: TypeScript 6 compatibility API under the `typescript` package name and native TypeScript 7 under a separate alias, after verifying all existing tooling and CLI scripts against that split.
- Do not hand-edit package-lock integrity or fabricate resolved URLs. A lockfile change must be generated by npm and validated with `npm ci`, the complete web test suite, build and exact-head security scans.
- Current PR #349 head after reverting the unsupported fallback: `7c03fb82797e6dcf7736e329da1f553802db52b1`. New exact-head CI results must be read before making any pass/fail claim.


### 60.3 Fresh exact-head checks and dependency-lockfile root cause — 2026-12-21
- PR #348 exact head `c964eb0677f0658eaee22149e014829f86ab36b6`: all 8 API CI jobs pass and API container build passes; both recorded Web dependency audit runs fail. The audit log identifies Monaco 0.58.0 as depending on DOMPurify 3.4.17 and the two known high-severity advisories. Inspection of the PR #328 base lockfile shows a root DOMPurify 3.5.1 entry but the `node_modules/monaco-editor` package metadata still declares dependency `dompurify: 3.4.17`. Therefore the override has not been fully reconciled in the npm-generated lockfile. Do not report #348's security audit as passed; a correct npm-generated lockfile and clean audit remain required.
- PR #349 exact head `7c03fb82797e6dcf7736e329da1f553802db52b1`: the web job still fails all four new indexer tests because the lockfile's TypeScript 7.0.2 does not export `typescript/sync`. Latest security workflow contains successful dependency/security checks, but historical and duplicated runs include failures; the latest exact web failure is confirmed from job logs. The dependency/API mismatch remains unresolved.
- PR #343 exact head `93da547ce07a02bf58eb28ae8d793c1a1040bfb0`: current check-runs include successful functional, container and most security jobs, but a failed Web dependency audit is also present in the aggregate check history. Keep the PR draft and require the authoritative latest required-check set to be green before review/merge.
- Local npm registry access was unavailable in the engineering runtime, and no cached TypeScript/DOMPurify packages were available. Consequently no npm-generated lockfile could be produced or validated in this session. Do not substitute manual lockfile edits.
- Current remediation sequence: (1) generate the Monaco/DOMPurify override lockfile with npm and verify `npm ci` plus `npm audit --audit-level=high`; (2) resolve TypeScript 7 compiler/API dependency using a documented compatible package arrangement and generate the lockfile with npm; (3) run complete web tests/build and fresh exact-head API/security/container checks.


### 60.4 Companion durable lease timeout validation — PR #350
- Opened draft PR [#350](https://github.com/helloinnovators1/odeistudio/pull/350), branch `fix/companion-durable-lease-timeout-types-20261221`, based on the desktop/DOMPurify remediation branch.
- Fix: `DurableWorkspaceLease.__init__` now accepts only actual `int`/`float` values, rejects bool/string/null, NaN and infinities, and enforces the existing 0.1–300 second range before creating persistent state.
- Regression tests cover invalid types, non-finite values, below/above-range values, and valid lower/upper numeric boundaries.
- Head `9a72a217fd523bd9d90d6909f4aefa04b38d4818`; 2 files changed. GitHub check-runs had not yet materialized at the time of this update. No local tests or green CI are claimed.
- This is a narrow Companion lease-input hardening fix; it does not close issue #87 or establish complete crash-recovery acceptance.


### 60.5 Parallel module check reconciliation — 2026-12-21
- PR #252 isolated training worker, head `be1fa32f08264034567a78bdba357af2f10cf55e`: 13/13 recorded exact-head check runs passed (dedicated worker tests and five security-scan categories). The worker remains a local single-host contract/checkpoint/evaluation foundation; no process launcher, OS sandbox, OS-enforced quotas, shared multi-host lease, remote artifact promotion or production training execution is enabled.
- PR #327 ODID provider-error callback PKCE-state binding, head `ea9bbea07a46b9179792d8cf10e3ad820d43cd2d`: 29 successful checks, zero failures, one release-asset job skipped. Draft/unmerged; identity provider staging and authenticated end-to-end acceptance remain separate.
- PR #338 MAD worker heartbeat state validation, head `306828dff9565ff10c482d11e9bd48bef0456022`: 28/28 checks passed. This validates the narrow input guard only, not live MAD telemetry, SLOs or alert delivery.
- PR #350 Companion durable lease timeout validation, head `9a72a217fd523bd9d90d6909f4aefa04b38d4818`: a later poll showed 18/28 check-run records completed successfully, zero failures, and 10 active records across duplicate push/PR workflow events. Completed checks include web tests, MongoDB integration, production smoke, Linux Python, container build, Web/Python/desktop audits and secret scanning. Do not call the PR fully green until the authoritative required checks complete.


### 60.6 Verified lease validation and documentation stack — 2026-12-21
- PR #350, head `9a72a217fd523bd9d90d6909f4aefa04b38d4818`: latest exact-head check-run set is 28/28 successful, zero failures, zero active. This validates the strict durable lease timeout input change and its regression tests; it does not close issue #87.
- PR #328, head `598b6cab60b1ffcee15bf37557679bff9eb6337a`: latest exact-head check-run set has 29 successful records, zero failures, zero active; one release-assets job was skipped. It includes successful Web/Python/Desktop dependency audits, CodeQL, web tests, MongoDB integration, desktop security, Python OS/version matrix, and Windows/Linux/macOS packaging. It remains draft/unmerged; no mainline fix is claimed.
- PR #345 remains a draft based on the pre-remediation mainline and its own checks still show the DOMPurify audit plus old desktop packaging failures. Those are pre-remediation-base failures, not evidence that PR #328's remediation branch is failing.
- Created stacked documentation PR #351 on PR #328's verified base to avoid repeating those known pre-remediation failures. PR #351 is draft and its own exact-head checks are pending. It updates README, docs index and the global audit. It does not replace or close PR #345.
- No merge, release or production deployment is claimed.


### 60.7 Shared dependency remediation propagated to active feature branches — 2026-12-21
- Exact verified `apps/web/package-lock.json` from PR #328's remediation branch was copied onto PR #343, #346, #347, #348 and #349 branches. PR #339 received the same correction. This addresses the stale lockfile snapshot that caused Web dependency audit to keep resolving DOMPurify 3.4.17 even after those PRs were retargeted to PR #328.
- These commits intentionally use the exact lockfile already accepted by PR #328's green dependency-audit checks; no integrity values were manually invented. New exact-head checks are pending.
- PR #350 adds a distinct crash-release test for `DurableWorkspaceLease`: a spawned holder process is terminated while holding the SQLite write lock, and the parent must then reacquire the same workspace lease. PR #300 already covers competing-process exclusion, so this additional test isolates abnormal process-exit recovery.
- PR #350 latest head: `b05a7b772b2ae8fe85d46fb9a3a06cf72635ec0b`. The previous test revision exposed Ruff SIM117; the nested context was corrected and the latest exact-head CI is pending.
- PR #351's prior documentation head `a69d7a240a1fe3446c52e31d3defc9db994946fc` had 11/11 checks successful. This section update will trigger a new exact-head check set.
- No feature PR was merged and no production deployment was performed.


### 60.8 Lockfile pairing correction and latest CI snapshot — 2026-12-21
- The first propagation attempt copied only PR #328's `apps/web/package-lock.json`. Exact-head CI then correctly rejected `npm ci` because the target branches' `apps/web/package.json` did not yet contain the matching `dompurify: 3.5.1` override (npm reported the Monaco-requested 3.4.17 entry missing from the lock).
- Corrected by copying the matching PR #328 `apps/web/package.json` override as well as the exact lockfile onto PRs #343, #346, #347, #348, #349 and #339. This is a paired manifest/lockfile correction; the resulting commits are awaiting fresh CI. Do not treat the earlier lockfile-only CI failures as validation of the corrected pair.
- Latest recorded exact-head snapshot: PR #328 29 successful, zero failed, zero active, one skipped. PR #350 latest head `b05a7b772b2ae8fe85d46fb9a3a06cf72635ec0b`: 7 successful, zero failed, 20 active. PR #351 latest audit head `564d9e85fb5b2ba115c599118dc4fc20031da146`: 10 active, no failures yet. PRs #339/#343/#346/#347/#348/#349 have fresh workflows running after paired manifest/lockfile propagation.
- No local npm test is claimed; no manually fabricated integrity values were used.


### 60.9 Latest exact-head reconciliation and TypeScript 7.1 API resolution — 2026-12-21
- PR #351 latest head `8a1acc70a0bf19e6acddc1707acc2d08f6012b1e`: Security Scanning run `50803476179` completed successfully; all five jobs passed (Web dependency audit, Desktop dependency audit, Python dependency audit, secret scanning and CodeQL). This is documentation/security-workflow evidence only; no production deployment or merge is claimed.
- PR #350 latest head `b05a7b772b2ae8fe85d46fb9a3a06cf72635ec0b`: API CI run `50802682407`, API Container Build `50802682513`, and Security Scanning `50802682346` all completed successfully. The new process-termination lease test is included. This remains a narrow lease/recovery improvement and does not satisfy the complete multi-file transaction acceptance in issue #87.
- PR #349 latest head `4420ebd3e7c454704435cc12e68a2c0aa48cc984`: Security Scanning run `50803014063` passed all five jobs, but API CI run `50803013890` failed the web job. Its 142-test suite had 138 passing and four new indexer tests failing because the installed TypeScript 7.0.2 package does not export `typescript/sync`; all other API CI jobs passed. The failed job log confirms this exact module-resolution error.
- The TypeScript dependency resolution is now confirmed by the official release documentation: TypeScript 7.0 intentionally has no programmatic API, while TypeScript 7.1 (released 2026-12-17) introduces the `typescript/sync` and `typescript/ast` entry points used by this indexer. See [TypeScript 7.0 announcement](https://devblogs.microsoft.com/typescript/announcing-typescript-7.0/) and [TypeScript 7.1 announcement](https://devblogs.microsoft.com/typescript/announcing-typescript-7-1/).
- Correct next step for PR #349: move the web package's TypeScript dependency to a stable 7.1.x release and regenerate the package lock with npm in a registry-enabled environment. Then require `npm ci`, all web tests/build, exact-head Linux/Windows API CI and fresh security scanning. Do not hand-edit package-lock integrity or resolved dependency metadata. The PR remains draft and unmerged until this is done.
- The same dependency lockfile/manifest correction propagated in sections 60.7–60.8 is a separate DOMPurify remediation; it does not solve the TypeScript API version mismatch.
- No PR was merged and no production deployment was performed in this reconciliation.


### 60.10 Exact-head validation after paired DOMPurify manifest/lockfile propagation — 2026-12-21
- PR #339 head `f2a47924f97cdd84dea179d060c69934a88ba957`: API CI `50803021682`, API Container Build `50803021676`, Security Scanning `50803021716` all completed successfully.
- PR #343 head `285278ed4026a7d334bddf50a2a3f8c641e2f28b`: API CI `50802979664`, API Container Build `50802979615`, Security Scanning `50802979779` all completed successfully.
- PR #346 head `ced158f26f2258ff48f31cce17a7b3e8ddcbfe5e`: API CI `50802993131`, API Container Build `50802993144`, Security Scanning `50802993159` all completed successfully.
- PR #347 head `8a23147b17b4ee570a2baa8e2eec0c880cf7d4a6`: API CI `50802997732`, API Container Build `50802997698`, Security Scanning `50802997874` all completed successfully.
- PR #348 head `9d8ce0ed18a253e032e6c1e461cff71382491f7b`: API CI `50803004925`, API Container Build `50803005012`, Security Scanning `50803004924` all completed successfully. This confirms the paired DOMPurify package manifest/lockfile correction cleared the earlier Web dependency-audit failure for these exact heads.
- PR #351 latest documentation head `15106b2ba44113680f2450867cad5d1b9be30644`: Security Scanning `50805517536` completed with all five jobs successful: CodeQL, secret scanning, Python dependency audit, Web dependency audit and Desktop dependency audit.
- PR #350 latest head `b05a7b772b2ae8fe85d46fb9a3a06cf72635ec0b`: API CI `50802682407`, API Container Build `50802682513`, Security Scanning `50802682346` all completed successfully.
- These results validate the listed PR heads and workflows only. All listed PRs remain draft/unmerged; issue #87's complete multi-file transaction acceptance, issue #86's complete multilingual/persistent repository indexing and issue #88's full governed NEXUS lifecycle remain open. No production deployment or release is claimed.
- PR #349 remains the separate unresolved web-test blocker: installed TypeScript 7.0.2 does not expose the TypeScript 7.1 modular compiler API. Its security scan is green but its four new web tests still fail until the TypeScript dependency and npm lockfile are updated together and retested.


### 60.11 Latest audit-head security verification — 2026-12-21
- PR #351 latest audit commit `55e3a646cddff42f9011e8840d44114deb7a2512` was checked after the previous section 60.10 update.
- Security Scanning run [50805874906](https://github.com/helloinnovators1/odeistudio/actions/runs/50805874906) completed successfully with all five jobs passing: CodeQL, secret scanning, Python dependency audit, Web dependency audit and Desktop dependency audit.
- PR #351 description was updated to identify this exact head and run. The PR remains draft/open/unmerged and is still stacked on PR #328's dependency-remediation branch.
- This result verifies the documentation branch's security workflow only. It does not merge PR #328 or #351, remediate protected `main`, certify runtime functionality, or establish production acceptance.
- The previously recorded feature-branch checks for PRs #339, #343, #346, #347, #348 and #350 remain scoped to their exact SHAs. Their passing checks do not close issues #86, #87 or #88.
- Current priority remains: resolve the TypeScript 7.1 API/package-lock mismatch using npm-generated metadata; finish Companion transaction fault/recovery and Windows/POSIX acceptance; complete the NEXUS authenticated approval-to-execution lifecycle. Keep NEXUS write tools disabled until that lifecycle passes.
- No deployment, production database mutation, credential change, PR merge or production traffic change was performed.


### 60.12 Fresh exact-head security verification — 2026-12-21
- Audit branch commit: `df3a93200d5d57485aac5388175ab57c5bf61c74`.
- Security Scanning workflow run [50809020065](https://github.com/helloinnovators1/odeistudio/actions/runs/50809020065) completed successfully on that exact commit.
- All five jobs passed: CodeQL Python/TypeScript analysis, secret scanning, Python dependency audit, Web dependency audit and Desktop dependency audit.
- Job results were fetched after workflow completion; this supersedes the earlier interim report that CodeQL and Python dependency audit were still running.
- This verifies the documentation branch security workflow only. PR #351 remains draft/unmerged and stacked on PR #328. It does not prove runtime test acceptance, mainline remediation, deployment or production readiness.
- No merge, deployment, database mutation, credential change or production traffic change was performed.


### 60.13 TypeScript compiler API migration decision — 2026-12-21

This section supersedes the earlier suggestion that the repository indexer should wait for TypeScript 7.1 before choosing a supported compiler API.

- Microsoft documents that TypeScript 7.0 ships its native `tsc` compiler without a programmatic API. The official compatibility package `@typescript/typescript6` re-exports the TypeScript 6.0 API and provides a separate `tsc6` executable. Microsoft documents the side-by-side npm alias arrangement: `@typescript/native: npm:typescript@^7.0.2` plus `typescript: npm:@typescript/typescript6@^6.0.2`. See [Microsoft's TypeScript 7.0 announcement](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/) and [the compatibility package](https://www.npmjs.com/package/@typescript/typescript6).
- PR #349's current indexer imports TypeScript 7-only modular API entry points (`typescript/sync` and `typescript/ast`) and uses the new `API` / `Program` shape. The branch's locked TypeScript 7.0.2 package does not export those paths; the issue records that the package-root fallback also fails.
- Recommended remediation: use the documented side-by-side package aliases, rewrite the offline indexer to use the stable TypeScript 6 compiler API (`import ts from "typescript"`, `ts.createProgram`, `program.getTypeChecker()`, `ts.SyntaxKind`, `ts.SymbolFlags`), and retain TypeScript 7's native compiler executable for the existing `tsc` build. Regenerate `apps/web/package-lock.json` with npm 10.9.4; never hand-edit lockfile integrity metadata.
- Acceptance: clean `npm ci`; confirm both `npx tsc --version` and `npx tsc6 --version`; run the indexer Vitest suite, full web test suite, `npm run build`, and Web dependency audit on the exact PR head. Confirm Monaco/editor tooling still resolves the intended TypeScript API. No TypeScript API or repository-index capability is considered accepted until those checks pass.
- PR #349 remains draft/unmerged. This migration decision is research/implementation guidance, not a claim that the PR has been fixed.



### 60.14 Exact-head TypeScript indexer failure and cross-workstream refresh — 2026-12-21

- Refreshed PR #349 directly from GitHub. Current head is `4420ebd3e7c454704435cc12e68a2c0aa48cc984`; the PR description's older head reference is stale.
- Exact-head API CI run [50803013890](https://github.com/helloinnovators1/odeistudio/actions/runs/50803013890) failed only in the `web` job. Its Test step reports 138 passed and 4 failed. All four failures share `ERR_PACKAGE_PATH_NOT_EXPORTED`: Node 22 cannot resolve `typescript/sync` from the locked TypeScript package. The other API CI jobs passed, including MongoDB integration. Security Scanning run [50803014063](https://github.com/helloinnovators1/odeistudio/actions/runs/50803014063) passed.
- A diagnostic comment was posted on PR #349 with the exact failing head, run IDs, root cause, safe remediation sequence and acceptance checklist. The PR remains Draft/open/unmerged. No dependency or lockfile was changed because a correct npm-generated lockfile cannot be safely fabricated from GitHub's file-edit API.
- PR #200 was refreshed at head `02bf8b5bd6976a9a8ba9f885ea813b4a64462a13`; API CI, API Container Build, Security Scanning and Desktop Release all completed successfully on that exact head. Its owner-authorized deletion coordinator, cross-resource sequencing, fault-injected restart recovery, Windows 10 build 18362.1256 device acceptance and independent review remain outstanding. PR #200 remains Draft/open/unmerged.
- PR #351 audit commit `9007df4ead9a2534a9cf8b8c0300d9fec160641c` has Security Scanning run [50812885545](https://github.com/helloinnovators1/odeistudio/actions/runs/50812885545) reported as successful in the current connector snapshot. No API CI run was returned for this exact documentation head. The Vercel API deployment is blocked by the free daily deployment limit; no bypass or retry was attempted.
- These refreshed checks do not merge feature work, close issues #86/#87/#88, or establish production acceptance. Keep NEXUS write-capable tools disabled until its approval-to-execution security and restart-recovery gates pass. No production deployment, database mutation, credential change or traffic switch was performed.


### 60.15 Cross-ecosystem design-system acceptance and issue synchronization — 2026-12-21

- Cross-ecosystem typography requirement: use a consistent, intentionally selected Google Fonts family/typographic scale across Studio, NEXUS, MAC, MAD, ODID, Companion, desktop surfaces and supporting settings/admin modules. Treat this as a design-system acceptance criterion, not as proof that every module already uses it. Validate font loading/fallback behavior, weights, line-height, density, localization and offline/slow-network fallback; avoid inconsistent module-local font stacks.
- Issue #86 now records the exact PR #349 TypeScript API failure: current head `4420ebd3e7c454704435cc12e68a2c0aa48cc984`, API CI run `50803013890` (web tests: 138 passed, 4 failed; all four caused by unexported `typescript/sync`), security run `50803014063` passed. A diagnostic comment was added with compiler API/lockfile and full indexing acceptance requirements.
- Issue #87 now records the Companion multi-file transaction acceptance gate: fault injection at every durable write boundary, before-images, approval binding, idempotent receipts, rollback/recovery, external-edit/path attack tests and Windows/POSIX parity. PR #343/#346/#350 passing checks are not full issue acceptance.
- Issue #88 now records the NEXUS lifecycle gate: encrypted continuation, principal/project binding, atomic one-use approval, worker fencing, restart recovery, cancellation/idempotency, verified results and audit evidence in the actual model-tool loop. PR #200 exact-head checks passed but do not establish lifecycle integration. Write-capable tools remain disabled until end-to-end security and recovery acceptance passes.
- These issue comments synchronize acceptance evidence; they do not close issues or assert application fixes. No production database, credentials, traffic, merge or deployment was changed.


### 60.15 Cross-ecosystem design-system acceptance — 2026-12-21

- Typography is a cross-ecosystem requirement: use a consistent, centrally managed Google Fonts family/typographic scale across the Studio shell, NEXUS, Projects, MAC, MAD, ODID, settings, desktop companion surfaces and responsive layouts.
- Do not let each module independently introduce unrelated font stacks. Centralize font-family tokens, weights, line-height and fallback stacks in the shared design system; keep readable system fallbacks when remote font delivery is unavailable.
- Acceptance must include visual checks at mobile, tablet and desktop breakpoints, keyboard/focus states, text zoom, loading/failure fallback and consistency across light/dark themes. Do not claim this requirement is complete until actual module-level adoption is audited and browser-tested.
- This is a design-system acceptance requirement, not evidence that every current module already uses the shared typography.


### 60.16 NEXUS lifecycle maturity correction and exact-head refresh — 2026-12-21

Earlier summary rows that described the NEXUS lifecycle as only a planning/approval foundation were too coarse. Issue #88 and the current feature stack document materially more implementation than that:

- The NEXUS feature stack includes a durable encrypted continuation store, project/actor-scoped authorization, server-issued worker fencing tokens, stale-worker rejection, atomic recovery claims with lease rotation, cooperative stop acknowledgement at safe replay boundaries, checkpoint reconstruction, replay-history/counter restoration, evidence sequence continuation, and authenticated Stop/Resume API and chat UI flows.
- PR #296 is the main current lifecycle integration branch. Its latest refreshed PR head is `09c121241db3e25346882294032bdff601989900`. Exact-head API CI run [50639934823](https://github.com/helloinnovators1/odeistudio/actions/runs/50639934823), Security Scanning [50639934825](https://github.com/helloinnovators1/odeistudio/actions/runs/50639934825), and API Container Build [50639934834](https://github.com/helloinnovators1/odeistudio/actions/runs/50639934834) all completed successfully.
- PR #290 durable Agent lifecycle storage foundation also has API CI [50587868763](https://github.com/helloinnovators1/odeistudio/actions/runs/50587868763), Security Scanning [50587868769](https://github.com/helloinnovators1/odeistudio/actions/runs/50587868769), and container build [50587868744](https://github.com/helloinnovators1/odeistudio/actions/runs/50587868744) successful on its recorded exact head.
- PR #294 safe stateless Agent checkpoint reconstruction has API CI [50591785774](https://github.com/helloinnovators1/odeistudio/actions/runs/50591785774), Security Scanning [50591785729](https://github.com/helloinnovators1/odeistudio/actions/runs/50591785729), and container build [50591785715](https://github.com/helloinnovators1/odeistudio/actions/runs/50591785715) successful on its recorded exact head.
- PR #291 image-worker lease fencing has API CI [50587458833](https://github.com/helloinnovators1/odeistudio/actions/runs/50587458833), Security Scanning [50587458859](https://github.com/helloinnovators1/odeistudio/actions/runs/50587458859), and container build [50587458855](https://github.com/helloinnovators1/odeistudio/actions/runs/50587458855) successful on its recorded exact head.
- PR #292 API CI [50587365233](https://github.com/helloinnovators1/odeistudio/actions/runs/50587365233) and Security Scanning [50587365237](https://github.com/helloinnovators1/odeistudio/actions/runs/50587365237) passed on its recorded head, but Desktop Release [50587365202](https://github.com/helloinnovators1/odeistudio/actions/runs/50587365202) concluded cancelled; desktop packaging is not accepted by that run.

**Corrected status:** NEXUS has substantial durable lifecycle, fencing, safe-stop/recovery, encrypted checkpoint, evidence persistence and UI integration implemented in open feature branches. It is not accurate to describe all of that as absent or merely foundational. It is also not production accepted: issue #88 still requires the user-facing approval decision and atomic one-use consumption to be integrated with write-capable tools in the live model-tool loop, independent execution-result verification, process-kill/restart and multi-worker fault acceptance, lease heartbeat/sweeper, full audit-failure recovery, and authenticated end-to-end security review. Keep write-capable tools disabled until those remaining gates pass.

- PR #296 remains Draft/open/unmerged. Passing exact-head workflows validate the recorded branch commit, not independent review, merge, deployment or production acceptance.
- Related NEXUS stack PRs #290, #291 and #294 also remain Draft/open/unmerged at this inspection. No production deployment, traffic switch or production database mutation was performed.


### 60.17 Production and CI control-plane gates — evidence reconciliation

This section consolidates the two repository-wide blockers that must not be confused with application-code defects.

**MongoDB production readiness — issue #265 (P0, open / NO-GO).** The latest recorded Atlas inspection in the issue is dated 2026-12-19 UTC. It identified cluster `ODEICluster` on FREE tier (AWS AF_SOUTH_1, MongoDB 8.0.40, state IDLE); database `odei_studio` with 41 collections and 139 indexes but zero objects/dataSize; zero documents in the ten inspected application collections; an unrestricted `0.0.0.0/0` network access rule; and five database users with `readWrite` on `odei_studio`. These are recorded findings, not a claim that a fresh live Atlas query was run in this audit pass. The empty database may be an unseeded database or the wrong target. Confirm the canonical production source and expected data before changing anything. Required gates: source-of-truth confirmation, schema/index/migration validation, transaction/change-stream checks, narrow network access, least-privilege user review, backup/restore and point-in-time recovery evidence, and authenticated smoke tests against a safe test record. No database, access-list, user, cluster or traffic changes were made.

**GitHub Actions scheduling — issue #269 (open / infrastructure escalation).** The issue records repeated runs pending before job creation with empty Jobs API responses across independent PR heads, including the #291 run set. The fresh #292 PR did demonstrate that some workflows can create jobs, with API CI and Security Scanning passing on its recorded head; its Desktop Release run was cancelled. This is evidence of intermittent scheduling, not a proven root cause or complete recovery. The GitHub connection does not expose the repository/organization runner, billing, policy or GitHub Support control-plane telemetry needed to resolve the service-side cause. Do not weaken branch protection, disable security scanning, or count pending runs with zero jobs as passes. Re-run exact-head workflows only after normal job creation is confirmed.

**Release consequence:** Production remains NO-GO until MongoDB readiness and deployment configuration are verified. Vercel quota remains a deployment constraint from the latest user-reported state; do not use Vercel Sandbox or attempt a quota bypass. Keep deployment, traffic cutover, and production database changes separate from documentation and branch-level engineering work.

### 60.18 Current repository refresh — 2026-12-21

- Refreshed PR #349 metadata: current head remains `4420ebd3e7c454704435cc12e68a2c0aa48cc984`, Draft/open/unmerged. Its exact-head API CI run `50803013890` remains failed in the web job (138 passed, 4 failed) because the installed TypeScript package does not export `typescript/sync`; Security Scanning `50803014063` passed. The indexer is not accepted. The recommended TypeScript 6 compatibility API + TypeScript 7 native compiler arrangement still requires an npm-generated lockfile and clean install/test/build/audit on the resulting exact head.
- Refreshed PR #296 metadata: current head `09c121241db3e25346882294032bdff601989900`, Draft/open/unmerged. Its documented durable continuation, worker fencing, safe-stop and resume implementation remains substantial, but approval creation/decision and atomic one-use consumption are not integrated with write-capable tools in the live model-tool loop. Independent result verification, crash/restart and multi-worker fault acceptance, heartbeat/sweeper and full security review remain open. Keep write-capable tools disabled.
- Refreshed PR #351 audit metadata: current head `835d9d2317d1d8ef075b2c62f48988ec1ae30585`, Draft/open/unmerged. Security Scanning run `50815010906` completed successfully on that exact push head. No API CI run was returned for that exact head; do not infer an API CI pass from an empty workflow inventory. PR #351 is documentation/audit work, not application-module completion.
- Issue #269 remains open as an Actions control-plane/infrastructure escalation. Existing evidence shows pending runs with zero jobs across multiple heads; the connected GitHub account does not expose runner availability, organization policy, billing or Support telemetry needed to establish and remediate the service-side root cause. Do not weaken branch protection or security scanning, and do not treat zero-job runs as passes.
- This refresh records evidence only. No feature PR was merged, no production deployment or traffic switch was performed, and no production database, access rule, user or credential was modified.

### 60.19 Follow-up evidence — security and dependency diagnosis — 2026-12-21

- Audit commit `e93eb695e61da28a3bef1b8f2fb9d5bfcdba5cbd` subsequently received Security Scanning run `50817035383`; all five jobs passed (Web dependency audit, Python dependency audit, Desktop dependency audit, Secret scanning, CodeQL Python/TypeScript). This corrects the earlier point-in-time observation that no workflow run had yet appeared. API CI was not returned for this docs-oriented commit; no API CI pass is claimed.
- PR #348 Web dependency audit failure was traced to Security Scanning run `50790382778`, job `156779002207`. `npm ci` succeeded; `npm audit --audit-level=high` failed because the installed lock graph still exposed `monaco-editor@0.58.0 -> dompurify@3.4.17`, despite a root `node_modules/dompurify@3.5.1` entry and package-level override. A diagnostic was posted to PR #348. Required follow-up is to regenerate the lockfile with the pinned Node/npm toolchain and verify the effective graph with `npm ls dompurify --all`, `npm explain dompurify`, and `npm audit --audit-level=high`; do not hand-edit lock metadata.
- PR #349's indexer imports `typescript/sync` and `typescript/ast`, while its lockfile resolves TypeScript 7.0.2. Microsoft documents that TypeScript 7.0 does not ship a programmatic API and TypeScript 7.1 introduces these exact modular entry points: https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/ and https://devblogs.microsoft.com/typescript/announcing-typescript-7-1/. A diagnostic was posted to PR #349 and issue #86 recommending dependency alignment to the released 7.1 API, npm-generated lockfile regeneration, clean install, focused/full tests, build and security audit. This is a proposed fix, not a completed fix.
- No application source or lockfile was changed in this refresh. No PR was merged, no deployment or traffic switch was made, and no production database or credential was modified.


### 60.20 Exact-head workflow refresh — 2026-12-21

This section supersedes the earlier point-in-time statement that PR #348 still had an unresolved Web dependency audit failure. The current verified results are:

- **PR #348** head `9d8ce0ed18a253e032e6c1e461cff71382491f7b`: API CI run [50803004925](https://github.com/helloinnovators1/odeistudio/actions/runs/50803004925) passed all eight jobs; Security Scanning [50803004924](https://github.com/helloinnovators1/odeistudio/actions/runs/50803004924) passed all five jobs, including Web dependency audit; API Container Build [50803005012](https://github.com/helloinnovators1/odeistudio/actions/runs/50803005012) passed. The previous Web audit failure on an earlier PR #348 head is therefore not the current head's result. This validates the scoped regex-complexity hardening on this branch, not full issue #86 acceptance or protected-main remediation.
- **PR #350** head `b05a7b772b2ae8fe85d46fb9a3a06cf72635ec0b`: API CI [50802682407](https://github.com/helloinnovators1/odeistudio/actions/runs/50802682407), API Container Build [50802682513](https://github.com/helloinnovators1/odeistudio/actions/runs/50802682513), and Security Scanning [50802682346](https://github.com/helloinnovators1/odeistudio/actions/runs/50802682346) all passed. This covers the scoped Companion lease-timeout validation and process-termination regression, not full multi-file transaction acceptance.
- **PR #346** head `ced158f26f2258ff48f31cce17a7b3e8ddcbfe5e`: API CI [50802993131](https://github.com/helloinnovators1/odeistudio/actions/runs/50802993131), API Container Build [50802993144](https://github.com/helloinnovators1/odeistudio/actions/runs/50802993144), and Security Scanning [50802993159](https://github.com/helloinnovators1/odeistudio/actions/runs/50802993159) all passed. This validates the scoped ambiguous journal-finalization recovery tests, not all issue #87 fault boundaries or Windows/POSIX acceptance.
- **PR #296** head `09c121241db3e25346882294032bdff601989900`: API CI [50639934823](https://github.com/helloinnovators1/odeistudio/actions/runs/50639934823), Security Scanning [50639934825](https://github.com/helloinnovators1/odeistudio/actions/runs/50639934825), and API Container Build [50639934834](https://github.com/helloinnovators1/odeistudio/actions/runs/50639934834) all passed. The live approval-to-write loop, atomic one-use approval consumption, independent result verification and crash/multi-worker acceptance remain open; keep write-capable tools disabled.
- **PR #351** audit head `aac519062590818ea1de2f72a796bf5ebbfdd43a`: Security Scanning [50830534701](https://github.com/helloinnovators1/odeistudio/actions/runs/50830534701) passed all five jobs. No API CI run was returned for this exact documentation commit.
- **PR #349** head `4420ebd3e7c454704435cc12e68a2c0aa48cc984`: API CI [50803013890](https://github.com/helloinnovators1/odeistudio/actions/runs/50803013890) failed only the `web` job; the other seven jobs passed. The job log confirms 138 passed and 4 failed, all in `scripts/index-typescript-repository.test.ts`, because `typescript/sync` is not exported by the locked TypeScript package. Security Scanning [50803014063](https://github.com/helloinnovators1/odeistudio/actions/runs/50803014063) passed. No package or lockfile change is claimed. The lockfile must be regenerated with the pinned npm toolchain before this PR can be accepted.

All listed PRs remain draft/open/unmerged at this inspection. Exact-head checks are branch evidence only. No production deployment, database mutation, credential change, merge or traffic cutover was performed.

### 60.21 TypeScript 7.0.2 indexer compatibility — 2026-12-21

This section supersedes the older PR #349 notes above where they describe the indexer as still using stable typescript/sync and typescript/ast imports. The live branch has undergone multiple evidence-driven corrections:

- PR #349 commit 3c8d8fb676d0f36d26e3863e42eea4c9ff8d98d2 switched to the TypeScript 7.0.2 unstable modular entry points after the stable paths were unavailable.
- Commit a37257b7785040323d3be1e769b45851435b9423 replaced the unavailable ModuleResolutionKind.Bundler enum with the compiler option string "bundler".
- Commit d9390327c09ebdcc0ae5199555907cf568090b52 moved program creation to the TypeScript 7.0 snapshot API (api.createSnapshot); exact-head API CI run [50838724579](https://github.com/helloinnovators1/odeistudio/actions/runs/50838724579) still failed the four indexer tests because ModuleKind was undefined while reading ESNext.
- Commit e04d56d93841a3465c5f1f44f52fee0166cb15bb removed the remaining enum dependency for compiler options and uses literal target: "es2022" and module: "esnext". Exact-head API CI [50838944502](https://github.com/helloinnovators1/odeistudio/actions/runs/50838944502) and Security Scanning [50838944542](https://github.com/helloinnovators1/odeistudio/actions/runs/50838944542) were triggered. At the time of this update, API CI's web, Python, desktop-security and MongoDB jobs were still running; production smoke had passed. Security dependency audits and secret scanning had passed; CodeQL remained in progress. These are in-progress results, not a pass.
- Required acceptance: inspect the completed exact-head web logs; all four indexer tests must pass, followed by all required CI/security jobs. Keep PR #349 draft/unmerged until then. Do not claim full repository-indexing acceptance from these focused tests.

No production deployment, merge, database mutation, credential change or NEXUS write-tool enablement is authorized by this code correction.

### 60.22 Correct compiler-version/API alignment — 2026-12-21

This section supersedes section 60.21's interim TypeScript 7.0.2 snapshot attempt. Exact-head API CI [50838944502](https://github.com/helloinnovators1/odeistudio/actions/runs/50838944502) failed the four TypeScript indexer tests with `api.createSnapshot is not a function`. The root cause is now established: TypeScript 7.0.2 exposes no program-creation API, and its unstable sync API is not the TypeScript 7.1 snapshot API. Microsoft documents the TypeScript 7.1 API and snapshot lifecycle at https://devblogs.microsoft.com/typescript/announcing-typescript-7-1/ (published 2026-12-17).

The branch was corrected to use the supported TypeScript 6 compiler API instead of mixing TypeScript 7.0.2 with TypeScript 7.1 APIs:
- Commit `1bc213f728dfa83d0aa6791698c72cd3754ccb2c`: restore `createProgram`, `getTypeChecker`, and TypeScript 6 compiler enums in the indexer.
- Commit `079b38daa03874abb91eea31c071f2d3d1e3917b`: change `apps/web/package.json` TypeScript devDependency to `^6.0.3`.
- Commit `c956b9fbcae0fb450055a1553bc4c63d54075538`: align `apps/web/package-lock.json` root range and exact TypeScript 6.0.3 package metadata/integrity; remove TypeScript 7 native optional platform package entries. The 6.0.3 tarball integrity was cross-checked against the Microsoft TypeScript repository's package-lock entry.

The final branch head at this inspection is `c956b9fbcae0fb450055a1553bc4c63d54075538`; package.json and package-lock TypeScript ranges match, and the indexer no longer references TypeScript 7 unstable modules or snapshot APIs. Exact-head CI had not yet appeared. This remains an unverified source correction until npm ci, focused indexer tests, complete web tests/build, and required security jobs pass. PR #349 remains draft/open/unmerged. No production deployment, merge, database mutation, credential change or NEXUS write-tool enablement was performed.

### 60.23 TypeScript 6 indexer test alignment — 2026-12-21

Exact-head API CI [50839366688](https://github.com/helloinnovators1/odeistudio/actions/runs/50839366688) for head `c956b9fbcae0fb450055a1553bc4c63d54075538` successfully ran `npm ci` and the web suite: 141 of 142 tests passed. Three of the four focused TypeScript indexer tests passed. The sole failure was a stale assertion expecting the old metadata label `typescript-compiler-api-v7`; the migrated implementation correctly emits `typescript-compiler-api-v6`. Commit `615171c10fbab6b515c133f87870d05c5c566744` updates that test assertion to v6. New exact-head CI for this commit has not yet been observed. This is a focused test expectation correction, not an accepted full suite. Continue requiring full web tests/build, all API CI jobs, and CodeQL/security completion before marking PR #349 green or merging.

Microsoft's Compiler API wiki explicitly documents the legacy compiler API for TypeScript versions below 7 and warns that TypeScript 7.1 has a completely different API: https://github.com/microsoft/TypeScript/wiki/Using-the-Compiler-API . The TypeScript 6.0.3 release is listed in Microsoft's official releases: https://github.com/microsoft/TypeScript/releases .


### 60.24 Final exact-head TypeScript indexer CI and fresh production-readiness recheck — 2026-12-21

This section supersedes the pending-status statements in sections 60.21–60.23 for PR #349. The current PR head is `615171c10fbab6b515c133f87870d05c5c566744`. Exact-head API CI run [50839612154](https://github.com/helloinnovators1/odeistudio/actions/runs/50839612154) completed with all eight jobs successful: production smoke, Linux Python 3.10/3.12, Windows Python 3.10/3.12, web tests/builds/Playwright browser E2E, MongoDB replica-set transaction integration, and desktop IPC security. Exact-head Security Scanning run [50839612413](https://github.com/helloinnovators1/odeistudio/actions/runs/50839612413) completed with all five jobs successful: CodeQL, secret scanning, and desktop/web/Python dependency audits. PR #349 remains draft/open/unmerged pending independent review and broader issue #86 acceptance. These checks validate this branch head, not all repository-indexing requirements or mainline.

A fresh read-only Atlas inspection of project `ODEI-Studio-Production` (`6b139bf994438fd312925e74`) found cluster `ODEICluster` still FREE/IDLE on AWS `AF_SOUTH_1`, MongoDB 8.0.40-patch-1d3ae863dea. Database `odei_studio` reports 41 collections, 139 indexes, zero documents and zero dataSize. The access list still contains `0.0.0.0/0`; five database users are scoped to the cluster and each has `readWrite` on `odei_studio`; Atlas reported zero OPEN alerts. No database data, users, cluster, or network configuration was changed. Production remains NO-GO until data-source expectations, allowlisting/private networking, least privilege, backups/restore, migration validation and authenticated staging are established. See [issue #265](https://github.com/helloinnovators1/odeistudio/issues/265).

A fresh Vercel project-details read for the existing ODEI frontend and API projects returned HTTP 403 Forbidden through the connected account. Existing projects remain linked to `helloinnovators1/odeistudio`; the team is on Hobby and previously recorded deployment/day and container registry capacity failures remain unresolved. No duplicate project, deployment, environment change, or quota bypass was attempted. Production remains NO-GO; see [issue #84](https://github.com/helloinnovators1/odeistudio/issues/84).

The latest successful PR #349 workflow materialization demonstrates that the current Actions attempt scheduled and completed all required jobs. It does not retroactively resolve historical zero-job observations or prove every workflow/branch scheduling path; issue #269 remains open pending broader representative verification. NEXUS write-capable tools remain disabled pending live approval/atomic consumption, independent verification and restart/multi-worker security acceptance. No feature PR was merged and no production traffic was changed.


### 60.25 Consolidated TypeScript indexer, current module catalog PR and scheduler follow-up — 2026-12-21

**Consolidated repository-indexer PR #354.** PR [#354](https://github.com/helloinnovators1/odeistudio/pull/354) is draft/open/unmerged on branch `feat/typescript-indexer-hardened-on-desktop-fix-20261221`, current head `e0019abb1b19b03afa757f4032287ca6dd6aaedf`, based on PR #328's dependency/desktop-remediation branch. It consolidates the TypeScript 6 compiler indexer, lockfile alignment, bounded file discovery, descriptor-based source reads, `O_NOFOLLOW` where available, identity/size/mutation checks, fail-closed compiler source reads and hard-link regression coverage. Exact-head API CI run [50841680867](https://github.com/helloinnovators1/odeistudio/actions/runs/50841680867) and Security Scanning run [50841680818](https://github.com/helloinnovators1/odeistudio/actions/runs/50841680818) have materialized all 8 and 5 jobs respectively; at the latest observation production smoke and desktop-security had passed while other API/security jobs were queued or in progress. No overall pass is claimed. The prior PR #349 (8/8 API CI, 5/5 Security Scanning on head `615171c10fbab6b515c133f87870d05c5c566744`) and experimental PR #352 were closed as superseded by #354; neither was merged. Issue #86 remains open for persistence, multilingual graph coverage, deletion propagation, tenant isolation and retrieval evaluation.

**Module catalog/status PR #353.** PR [#353](https://github.com/helloinnovators1/odeistudio/pull/353) updates `docs/MODULE_CATALOG.md` and `docs/IMPLEMENTATION_STATUS.md`. The last reconciled 30-module counts (4 built foundations, 23 partial, 3 planned) are explicitly labeled historical rather than presented as a fresh recount. Its head is `6a265f36036ac1eab3741b66dee247c8e33a1c58`; Security Scanning [50841823732](https://github.com/helloinnovators1/odeistudio/actions/runs/50841823732) had four jobs successful (secret scan, desktop/web/Python audits) and CodeQL in progress. No overall pass or merge is claimed.

**Actions scheduler follow-up — issue #269.** On PR #354, API CI and Security Scanning were initially pending with empty Jobs API results; on a later poll all 8 API CI and 5 Security Scanning jobs materialized. This reproduces the intermittent zero-job state and demonstrates later job creation for this head, not a root cause or repository-wide resolution. Issue #269 remains open until representative runs across affected PRs complete normally.

**Automatic Vercel integration response.** The Vercel GitHub bot automatically attempted a deployment for PR #354 and reported the Hobby daily deployment limit: `api-deployments-free-per-day`, more than 100 deployments in 24 hours. This was an automatic integration event, not a manual deployment or quota bypass. No project settings or production environment were changed; issue [#84](https://github.com/helloinnovators1/odeistudio/issues/84) remains blocked.

No production deployment, database mutation, credential change, merge or NEXUS write-tool enablement was performed in this follow-up.


### 60.26 Final exact-head indexer CI/security result and row-count correction — 2026-12-21

- PR [#354](https://github.com/helloinnovators1/odeistudio/pull/354), head `e0019abb1b19b03afa757f4032287ca6dd6aaedf`: API CI [50841680867](https://github.com/helloinnovators1/odeistudio/actions/runs/50841680867) completed **8/8 jobs successful**; Security Scanning [50841680818](https://github.com/helloinnovators1/odeistudio/actions/runs/50841680818) completed **5/5 jobs successful**. The branch is draft/open/unmerged, stacked on PR #328's dependency/desktop-remediation base. It does not close issue #86 or establish persistent indexing, multilingual coverage, tenant isolation, semantic retrieval or production acceptance. The PR's own exact-head Desktop Release was not returned on its non-main base; PR #328's separate recorded desktop packaging pass is not a substitute for a final combined-head package run.
- PR [#353](https://github.com/helloinnovators1/odeistudio/pull/353), current head `b76ece988ae14409c5bebcd75c72ae987aac4344`: Security Scanning [50842222370](https://github.com/helloinnovators1/odeistudio/actions/runs/50842222370) had four jobs successful (web/desktop/Python dependency audits and secret scanning) with CodeQL still in progress at this observation. No overall pass is claimed yet.
- Experimental PRs #349 and #352 were closed as superseded by #354; neither was merged. Their prior checks remain historical branch evidence only.
- A row-level recount of all 30 module entries in `docs/MODULE_CATALOG.md` found **4 built foundations, 24 partial, 2 planned**. This corrects the stale executive count of 4/23/3, which did not match the inventory rows. PR #353 updates both the catalog and implementation status with this correction.
- No production deployment, MongoDB mutation, credential change, merge or NEXUS write-tool enablement was performed.


### 60.27 Reconciled exact-head CI, security and Companion evidence — 2026-12-21

This section supersedes earlier pending/in-progress observations in sections 60.25 and 60.26.

- PR [#354](https://github.com/helloinnovators1/odeistudio/pull/354), head `e0019abb1b19b03afa757f4032287ca6dd6aaedf`: API CI [50841680867](https://github.com/helloinnovators1/odeistudio/actions/runs/50841680867) completed **8/8 successful** and Security Scanning [50841680818](https://github.com/helloinnovators1/odeistudio/actions/runs/50841680818) completed **5/5 successful**. Combined exact-head API/security result: **13/13**. PR remains draft/open/unmerged; issue #86's persistence, multilingual, deletion propagation, tenant isolation and retrieval acceptance remain open.
- PR [#353](https://github.com/helloinnovators1/odeistudio/pull/353), head `b76ece988ae14409c5bebcd75c72ae987aac4344`: Security Scanning [50842222370](https://github.com/helloinnovators1/odeistudio/actions/runs/50842222370) completed **5/5 successful**, including CodeQL Python/TypeScript, web/desktop/Python dependency audits and secret scanning. PR remains draft/open/unmerged.
- Companion PR [#346](https://github.com/helloinnovators1/odeistudio/pull/346), head `ced158f26f2258ff48f31cce17a7b3e8ddcbfe5e`: API CI [50802993131], Security Scanning [50802993159] and API Container Build [50802993144] all completed successfully. This tests ambiguous terminal-journal-finalization recovery outcomes; issue #87 remains open.
- Companion PR [#350](https://github.com/helloinnovators1/odeistudio/pull/350), head `b05a7b772b2ae8fe85d46fb9a3a06cf72635ec0b`: API CI [50802682407], Security Scanning [50802682346] and API Container Build [50802682513] all completed successfully. This validates strict lease-timeout type/range checks and spawned-process lock release; issue #87 remains open.
- PRs #346 and #350 remain draft/open/unmerged. Their focused checks do not prove full multi-file transaction, rollback, fault-boundary, cross-platform or target-device acceptance.
- The 30-module catalog recount remains 4 built foundations, 24 partial and 2 planned. No feature PR is merged by these checks; no production deployment, data/credential/network mutation or NEXUS write-tool enablement was performed.


### 60.28 NEXUS continuation branch exact-head validation — 2026-12-21

- PR [#296](https://github.com/helloinnovators1/odeistudio/pull/296), current head `09c121241db3e25346882294032bdff601989900`, is draft/open/unmerged. Exact-head API CI [50639934823](https://github.com/helloinnovators1/odeistudio/actions/runs/50639934823), Security Scanning [50639934825](https://github.com/helloinnovators1/odeistudio/actions/runs/50639934825) and API Container Build [50639934834](https://github.com/helloinnovators1/odeistudio/actions/runs/50639934834) all completed successfully.
- This branch implements durable encrypted continuation, worker fencing, owner-scoped Stop/Resume and recovery safeguards. The live model-tool loop still lacks owner approval creation/decision plus atomic one-use consumption for write-capable tools, independent execution-result verification, periodic lease heartbeat/sweeper and full process-kill/restart/multi-worker fault acceptance.
- Keep all write-capable NEXUS tools disabled. CI success does not close issue #88 or establish staging/production acceptance.


### 60.29 Planned M28/M29 implementation decomposition — 2026-12-21

- Draft PR [#355](https://github.com/helloinnovators1/odeistudio/pull/355), head `023159d12a8d547b7ffe4992b298504a47ab8e7c`, adds `docs/M28_M29_AUTONOMOUS_AGENT_AND_EXPERIENCES.md`.
- The specification decomposes M28 into typed governed tools, live owner approval and atomic consumption, signed worker dispatch, isolated test/build evidence, bounded diagnosis/repair, interruption recovery and human acceptance.
- It decomposes M29 into a shared durable task/event API, Agents Window, authenticated CLI, cloud/background scheduler and privacy/retention controls. It also defines parallel dependencies with existing NEXUS, Companion, repository-indexing, ODID, MAC, MAD, MCP, provider and desktop tracks.
- Architecture reuses ODEI's MongoDB task/event, tenant authorization, approval, worker, Companion and audit boundaries; it does not introduce a competing orchestration stack or authorize write-capable tools.
- PR #355 is documentation-only, draft/open/unmerged. No workflow runs were returned for its exact head at this observation. No M28/M29 runtime implementation or production acceptance is claimed.


### 60.30 Newly detected web dependency security finding — 2026-12-21

- PR #355 exact-head Security Scanning run [50868656734](https://github.com/helloinnovators1/odeistudio/actions/runs/50868656734): CodeQL, Python dependency audit, desktop dependency audit and secret scanning passed; **Web dependency audit failed**.
- The failed job log identifies Monaco's transitive `dompurify@3.4.17` as affected by GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j. The npm audit output says a forced fix would downgrade Monaco to 0.53.0 (breaking), so do not apply that suggested downgrade.
- Draft PR [#356](https://github.com/helloinnovators1/odeistudio/pull/356), head `e0b9dc364e4bd79058d45f27bede33adce380208`, instead pins the transitive DOMPurify dependency to 3.5.1 via npm override and updates the lockfile while preserving Monaco 0.58.0. This is a proposed remediation only until exact-head npm ci, npm audit and full CI pass.
- PR #356 exact-head API CI [50868962517], Security Scanning [50868962521] and Desktop Release [50868962760] have been created and were queued at observation. PR #356 remains draft/open/unmerged.
- PR #355 is not security-green as a whole until the dependency finding is fixed and the relevant checks pass. No production deployment or merge was performed.


### 60.31 Follow-up exact-head security and dependency remediation status — 2026-12-21

- PR [#353](https://github.com/helloinnovators1/odeistudio/pull/353), head `3607a6ca852d58abf7606ba51cbaee7a153dadb9`: Security Scanning run [50868212265](https://github.com/helloinnovators1/odeistudio/actions/runs/50868212265) completed **5/5 successful**: secret scanning, CodeQL Python/TypeScript, Python dependency audit, Web dependency audit and Desktop dependency audit. The PR remains draft/open/unmerged.
- PR [#355](https://github.com/helloinnovators1/odeistudio/pull/355), head `023159d12a8d547b7ffe4992b298504a47ab8e7c`: Security Scanning run [50868656734](https://github.com/helloinnovators1/odeistudio/actions/runs/50868656734) completed **4/5 successful**. Web dependency audit failed on inherited `dompurify@3.4.17` through Monaco, reporting GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j. The log's forced fix would downgrade Monaco to 0.53.0; do not apply this breaking downgrade.
- Focused remediation PR [#356](https://github.com/helloinnovators1/odeistudio/pull/356), head `e0b9dc364e4bd79058d45f27bede33adce380208`, pins DOMPurify 3.5.1 through an npm override and lockfile update while retaining Monaco. At this observation its API CI [50868962517] was in progress, Security Scanning [50868962521] was in progress (desktop dependency audit passed; other jobs still running), and Desktop Release [50868962760] was queued/in progress. No exact-head overall pass is claimed.
- The failure and remediation evidence were recorded in PR #355 and issue #175 comments. Keep issue #175 open until a safe fix is merged and a fresh mainline audit passes.
- PR #355 remains documentation-only and draft/open/unmerged; it is not security-green while the inherited dependency audit fails. No merge, production deployment, or NEXUS write-tool enablement was performed.


### 60.32 PR #356 exact-head validation update — 2026-12-21

- Focused DOMPurify remediation PR #356 head `e0b9dc364e4bd79058d45f27bede33adce380208`: API CI [50868962517] passed all 8 jobs; Security Scanning [50868962521] passed all 5 jobs, including Web dependency audit. This validates the DOMPurify 3.5.1 override at that head.
- Desktop Release [50868962760] failed on Windows and Linux; macOS was queued at observation. Both failures are the existing desktop node-gyp patch guard rejecting the installed `node-gyp@13.1.0` install.js layout. Exact error: `Unsupported node-gyp install.js layout; refusing an unsafe partial patch`.
- This packaging failure is independent of the DOMPurify security fix. PR #356 is not fully green. The next remediation is to inspect the exact installed node-gyp 13.1.0 layout, add fixture-driven tests for the supported layouts, then rerun all desktop release targets. Do not weaken the fail-closed guard or apply an unverified textual replacement.
- The result and evidence are recorded in PR #356. No production deployment or merge was performed.


### 60.33 Consolidated desktop and DOMPurify remediation confirmed — 2026-12-21

- PR [#328](https://github.com/helloinnovators1/odeistudio/pull/328), exact head `598b6cab60b1ffcee15bf37557679bff9eb6337a`, contains both the DOMPurify 3.5.1 lockfile/override remediation and the native node-gyp 13.2.0 tar v8 async-iterable compatibility guard, with regression coverage.
- Rechecked exact-head workflows: API CI [50723576304] success; Security Scanning [50723576335] success; Desktop Release [50723576254] success. This is the consolidated candidate; it remains draft/open/unmerged and requires independent review and protected-main merge checks.
- Duplicate PR [#356](https://github.com/helloinnovators1/odeistudio/pull/356) was closed as superseded. Its desktop workflow failed because it was based on the older branch without the native tar v8 compatibility change. No code was merged by closing it.
- Upstream node-gyp 13.2.0 release notes confirm tar 8.0.2 and the extraction completion fix; this supports the chosen native-layout compatibility path. Source: https://github.com/nodejs/node-gyp/blob/v13.2.0/CHANGELOG.md
- Do not claim mainline vulnerability resolution or production readiness until PR #328 is reviewed/merged and fresh mainline CI/security checks pass.


### 60.33 Consolidated desktop + DOMPurify remediation supersedes PR #356 — 2026-12-21

- PR #356 was closed unmerged as a duplicate after confirming that PR [#328](https://github.com/helloinnovators1/odeistudio/pull/328) already contains the correct consolidated solution. Do not treat PR #356's Windows/Linux failure as the current desktop blocker.
- PR #328 exact head `598b6cab60b1ffcee15bf37557679bff9eb6337a` has three completed successful workflows:
  - API CI [50723576304]: 8/8 jobs passed.
  - Security Scanning [50723576335]: 5/5 jobs passed, including web dependency audit, desktop/Python audits, secret scanning and CodeQL.
  - Desktop Release [50723576254]: macOS, Linux and Windows packaging all passed; release-asset publishing was skipped as expected for this draft PR.
- PR #328 handles native node-gyp 13.2.0 tar-v8 async-iterable extraction without applying the legacy patch, retains a fail-closed legacy compatibility path, and adds fixture coverage. It also pins DOMPurify 3.5.1 through Monaco's dependency graph.
- PR #328 remains draft/open/unmerged. The passing workflows validate that feature-branch head, not mainline. Keep the DOMPurify issue open until merge and a fresh mainline security scan pass.
- A separate exploratory branch was created from the already-closed PR #356 base while checking whether a simpler dependency bump could replace the compatibility logic. Once PR #328's existing complete fix was verified, no PR was opened from that exploratory branch; it is not part of the recommended remediation.


### 60.34 Global research refresh — agent harnesses, durable execution and MCP governance — 2026-12-21

This research delta adds current 2026 literature and official documentation to the 20-domain ecosystem map. It is architectural research, not evidence that the corresponding ODEI capabilities are implemented.

#### New research evidence

- **Agentic software engineering survey (2026):** the research focus has moved from model-centric coding, through agent-centric tool use/planning, toward ecosystem composition and governance. The survey highlights interoperability and reproducibility limits when model/service scaffolding is opaque. Source: https://link.springer.com/article/10.1007/s41019-026-00371-9
- **Agent harness control plane (March 2026):** long-horizon coding-agent reliability depends on context ingress, action mediation, execution substrate, durable state, verification/review, recovery/debugging, delegation and governance/audit—not model quality alone. Source: https://research.chaitanya.science/papers/harness-native-software-engineering.pdf
- **OpenHands current architecture:** the Software Agent SDK, Agent Server, Automation Server, Agent Canvas and optional sandboxing are separated into composable layers; its docs cover automations, skills, plugins, MCP and model configuration. Reuse the separation-of-concerns patterns, not the whole runtime stack. Source: https://docs.openhands.dev/overview/introduction
- **MCP authorization specification:** HTTP-based MCP authorization is based on OAuth 2.1 and authorization-server metadata, with dynamic client registration as a SHOULD-level capability. ODEI must validate issuer, audience/resource, scopes, redirect/callback binding, token storage and tenant grants; protocol support alone is not authorization. Source: https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2025-03-26/basic/authorization.mdx
- **MCP security measurement (May 2026):** a measurement study reports significant authentication and dynamic-registration weaknesses among sampled remote MCP servers. Treat third-party MCP servers as untrusted integrations; require tenant-scoped grants, strict OAuth validation, schema validation, egress policy, secret isolation, quotas and audit. Source: https://arxiv.org/abs/2605.22333
- **Durable workflow guidance (Thoughtworks Technology Radar, April 2026):** agent workflows should persist progress/tool calls, recover after interruptions, support human-in-the-loop suspension and expose execution traces. MCP should not be the default for every integration; use it where interoperability and governance justify the abstraction cost, and prefer direct APIs/CLIs when they preserve fidelity. Source: https://www.thoughtworks.com/content/dam/thoughtworks/documents/radar/2026/04/tr_technology_radar_vol_34_en.pdf
- **Execution-control security research (June 2026):** a runtime needs explicit principal binding, scoped capabilities, grant-backed approval, canonical resources, data-flow authorization and deny-path audit. This supports ODEI's decision to enforce authorization in the execution control plane rather than relying on prompts or client-side approval UI. Source: https://arxiv.org/abs/2606.29073

#### Architecture decisions reaffirmed for ODEI

1. Keep the NEXUS orchestration/task model native to ODEI and MongoDB-backed; do not add a second orchestration framework merely to imitate a competitor.
2. Make every tool invocation a typed, versioned, server-authorized capability bound to principal, organization, project, run, resource and immutable approval evidence.
3. Persist continuation state and tool results before acknowledging progress; use idempotency keys, lease fencing, cancellation, replay-safe recovery and explicit terminal receipts.
4. Keep model output and retrieved repository text untrusted. Neither can grant permissions, approve a patch, select an unrestricted shell command or override policy.
5. Use MCP selectively. A direct API/CLI adapter is preferable when it offers clearer semantics, stronger provider guarantees or lower attack surface.
6. Keep write-capable tools disabled until atomic one-use approval, exact identity/project binding, restart recovery, independent result verification and adversarial tests pass.
7. Separate agent runtime, worker execution, UI, scheduler, provider adapters, audit and observability so local, desktop, cloud and background experiences share the same governed lifecycle.
8. Evaluate end-to-end task success, recovery, security invariants, retrieval provenance, cost/latency and human review—not only model benchmark scores.

#### ODEI implementation mapping

- **M06/M10/M14/M16/M17/M28:** durable agent harness, governed dispatcher, continuation, verification and repair.
- **M08/M13:** context ingress, repository provenance, incremental indexing and retrieval evaluation.
- **M15/M16:** isolated execution substrate and worker lifecycle.
- **M18/M22/M23:** principal-bound grants, MCP/API governance and external integration security.
- **M21/M26/M27:** traces, operational SLOs, adversarial regression and authenticated acceptance.
- **M29/M30:** shared runtime exposed through desktop, CLI, cloud/background agents and provider infrastructure.

No implementation status is upgraded by this research update. The module catalog remains 4 built foundations, 24 partial and 2 planned; all feature PRs remain subject to review, merge and production acceptance.


## 2.1 Research refresh — 2026-12-21

Recent literature reinforces that the agent harness—not the base model alone—is the operational unit that must be designed and evaluated. A July 2026 governance report on agent harnesses identifies bounded iteration, read-only parallelism, controlled writes, resumable sessions, scoped permissions, lifecycle hooks and trajectory retention as recurring reliability patterns. It also identifies prompt injection, credential exposure, memory poisoning, delegation privilege escalation and long action chains as runtime risks. Source: [Engineering and Governing the Agent Harness (UNU, 2026-07-21)](https://unu.edu/publication/engineering-and-governing-agent-harness-technology-and-policy-framework-runtime-layer).

A 2026 scoping survey of AI coding agents organizes systems by interaction paradigm, computational architecture, deployment form, orchestration and human oversight. It highlights repository context, planning, tool use, multi-agent coordination and benchmark limitations, and cautions that autonomy varies across bounded workflows. Source: [From Code Completion to Agentic Development (Springer, 2026)](https://link.springer.com/article/10.1007/s41019-026-00371-9).

Additional 2026 work emphasizes system-level evaluation: [Engineering Reliable Coding Agents](https://arxiv.org/abs/2608.13867) studies the combined model, harness, execution state, retrieval, memory, permissions and verification system; [Harness-Native Software Engineering](https://research.chaitanya.science/papers/harness-native-software-engineering.pdf) frames the harness control plane around context ingress, action mediation, execution, persistence, verification, recovery, delegation and governance. A December 2026 specification-driven engineering proposal separates specification quality, execution control and output assurance; it is a proposed framework, not proven production effectiveness: [Software Engineering 3.0](https://arxiv.org/abs/2612.25996).

Security research reinforces defense-in-depth for tool-using code agents. A November 2026 survey of code-agent security maps attack chains across untrusted inputs, tools, memory and supply chain, and recommends prevention, detection, containment and recovery rather than prompt-only safeguards. Source: [A focused survey of code agent security](https://www.sciencedirect.com/science/article/pii/S0950584926002776). A study of MCP code-execution designs reports potential coordination and token-efficiency benefits alongside a larger execution attack surface, supporting isolated execution and semantic authorization rather than unrestricted code execution: [From Tool Orchestration to Code Execution](https://arxiv.org/abs/2602.15945).

### Architecture consequences for ODEI

1. Treat NEXUS as a governed durable harness: persist task intent, plan version, actor/project scope, tool request, approval, execution receipt, verification evidence and recovery checkpoint as linked records.
2. Separate read-only discovery from state-changing capabilities. Parallelize bounded reads; require scoped, one-use authorization and explicit approval for writes and external side effects.
3. Bind every tool result to the exact principal, organization, project, run, tool schema/version, normalized arguments and idempotency key. Verify effects independently before reporting success.
4. Make interruption and recovery first-class: checkpoint at safe boundaries, fence stale workers, persist results before acknowledging, and test process death at every transition.
5. Treat repository files, issue text, browser pages, MCP responses, skills and model output as untrusted data. Enforce authorization and validation outside the model; sandbox execution and restrict egress.
6. Evaluate the complete model–harness pair with long-horizon tasks, fault injection, adversarial tool inputs, retrieval provenance, security regressions, latency and cost—not model benchmarks alone.
7. Keep M28/M29 runtime work aligned with ODEI's MongoDB task/event model and existing worker/approval architecture; do not add a competing orchestration framework as a substitute for missing lifecycle guarantees.

These are design implications derived from the cited research, not claims that ODEI has already implemented the corresponding capabilities.


## 2.1 Current external research additions and architecture decisions

The following primary and research sources were reviewed for this refresh. These references inform design decisions; they do not establish that ODEI has implemented or passed the corresponding controls.

| Research source | Findings relevant to ODEI | Required architecture consequence |
|---|---|---|
| [MCP Authorization specification](https://modelcontextprotocol.io/specification/2025-06-18/basic/authorization) | HTTP-based MCP authorization is based on OAuth security conventions and protected-resource / authorization-server metadata discovery. | ODID/MCP remote authorization must validate issuer, audience/resource, scopes, expiry and discovery metadata. Do not forward upstream bearer tokens blindly. |
| [OWASP MCP Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html) | Least privilege, narrow per-server credentials, short-lived tokens, tool-schema integrity, and server-enforced read-only controls are central. | Keep capability grants per tenant, principal, server and tool; enforce read-only at the downstream service/database, not only in model prompt or argument inspection. |
| [MCP Security Best Practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices) | Confused-deputy, consent binding, state-handle hijacking, URL validation and local command execution are material threats. | Bind continuation/approval handles to authenticated principal + tenant + project + operation + expiry; require explicit consent for local MCP configuration; validate OAuth URL schemes; sandbox local servers. |
| [OWASP Secure MCP Development guide](https://github.com/OWASP/MCP-Security-Testing-Guide/blob/main/04.%20Secure%20MCP%20Development.md) | Authentication and authorization must be checked at client, user, session, server, tool, downstream API and object levels. | Add object-level authorization at every tool dispatch and downstream call; never treat local transport or possession of a random handle as identity. |
| [MongoDB multi-tenant architecture guidance](https://www.mongodb.com/docs/atlas/build-multi-tenant-arch/) | Shared collections with a tenant key can scale but application-layer isolation must be correct; database-per-tenant offers stronger isolation at higher operational cost. | Choose and document ODEI tenancy model explicitly; enforce tenant predicates centrally, test cross-tenant negative cases, and index for tenant-scoped access. Avoid per-tenant collections in one database. |
| [MongoDB transactions](https://www.mongodb.com/docs/manual/core/transactions/) | Multi-document ACID transactions are supported on suitable replica-set/sharded deployments; single-document writes are already atomic. | Use transactions only where atomicity spans documents (approval consume + task/lease/evidence); test on the actual production topology. Do not infer transaction readiness from a successful connection. |
| [OpenHands Software Agent SDK paper](https://arxiv.org/abs/2511.03690) | Production agent architecture benefits from composable agent interfaces, portable sandboxed execution, lifecycle control and model-agnostic routing. | Reuse the architectural patterns, not an additional orchestration core: keep ODEI's durable task, approval, tenant and audit state authoritative. |
| [Survey of AI coding agents and ecosystems](https://link.springer.com/article/10.1007/s41019-026-00371-9) | Coding agents span IDE, CLI, task-agent and platform patterns; public evidence supports bounded task execution rather than dependable unrestricted end-to-end ownership. | Define autonomy as bounded, observable, permissioned tasks with measurable acceptance—not unrestricted production autonomy. |
| [Google Cloud AI workload security guidance](https://docs.cloud.google.com/kubernetes-engine/security/ai-security-best-practices) | AI workloads require isolation, workload identity, network policy and least-privilege access. | Run training and hostile-code execution outside public API processes with isolated workers, workload identity, default-deny egress, resource quotas and tenant-specific artifact permissions. |

### Cross-cutting acceptance tests derived from this research

1. **Authorization matrix:** deny cross-tenant, cross-project, wrong-owner, wrong-audience, expired, revoked and replayed credentials/handles for every API and tool route.
2. **Approval replay/race:** two or more concurrent workers cannot consume one approval; binding changes invalidate the approval; expired approvals cannot execute.
3. **MCP threat suite:** malicious tool descriptions, prompt-injected tool output, confused-deputy OAuth, forged state handles, unsafe authorization URLs, and local command/configuration injection are rejected or safely contained.
4. **Execution isolation:** verify filesystem, process, network, CPU, memory, time and artifact boundaries under adversarial workloads; test worker crash and lease expiry.
5. **MongoDB readiness:** validate replica-set/sharded transaction behavior, least-privilege roles, tenant indexes, backup/PITR and an actual restore drill before traffic cutover.
6. **Agent reliability:** evaluate task success, patch correctness, independent test verification, recovery after interruption, reproducibility, cost and human approval burden on representative repository tasks.
7. **Supply-chain release:** pin dependencies, generate SBOM/provenance, scan lockfiles and packaged artifacts, and require exact-head CI plus independent review.

These are new research-derived acceptance requirements, not claims of completed implementation. Existing production NO-GO gates remain unchanged.


### 60.35 Exact-head CI reconciliation and module-catalog source-of-truth warning — 2026-12-21

This entry records a fresh workflow inspection after the prior audit update. It distinguishes the current mainline baseline from open branch candidates.

#### Current module-count reconciliation

- `main:docs/MODULE_CATALOG.md` still reports the historical 4 built / 23 partial / 3 planned count and carries a 2026-12-03 status header.
- The corrected row-level inventory is on branch `docs/current-module-status-20261221`: 30 rows, 4 built foundations / 24 partial / 2 planned. That correction is not yet merged to main.
- PR #358 updates README status language/counts but does not itself update the canonical catalog. Keep PR #353 (catalog correction) and PR #358 (README reconciliation) coordinated; do not represent the corrected catalog as mainline state until the catalog PR is merged.
- The module classification still means foundations, not production-ready modules. Open PRs and green feature-branch checks are not merged implementation.

#### Fresh exact-head workflow evidence

- PR #351 audit-branch commit `4ef15567b62956fecab8f3e71d2d0227fc95fd5a` has a completed Security Scanning run `50994575158`. CodeQL, secret scanning, web dependency audit and Python dependency audit passed; Desktop dependency audit failed.
- The failing desktop audit reports `plist <5.0.1` (high severity) and nested `semver 7.0.0–7.8.5` (moderate), with the vulnerable dependency path through Electron packaging dependencies. Do not mark PR #351 fully green.
- PR #358 README commit `0135a70a8ebb6cfd2410d8c7f63c1da357109544` has completed Security Scanning run `50992981007`: CodeQL, secret scanning and Python audit passed; web dependency audit failed on vulnerable `dompurify <=3.4.18`; desktop audit failed on `plist <5.0.1` and nested `semver`.
- PR #358 Desktop Release run `50992981115` failed on Windows and Linux packaging; macOS was cancelled. This is not a successful desktop validation.
- The known consolidated candidate PR #328 records a separate exact-head green API/security/desktop matrix at `598b6cab60b1ffcee15bf37557679bff9eb6337a`, including DOMPurify 3.5.1 and the node-gyp/tar-v8 compatibility fix. PR #328 is still open/draft/unmerged. Its green run does not transfer to PR #351 or #358, and main remains vulnerable until the fix is merged and re-scanned.

#### Required follow-up

1. Coordinate the catalog correction in PR #353 with README reconciliation in PR #358; after merge, verify both files on main show the same 4/24/2 count and current date.
2. Rebase or otherwise integrate the reviewed dependency remediation from PR #328 into documentation PR validation branches without weakening audits; rerun exact-head web, desktop, API and security checks.
3. Inspect the PR #358 Windows/Linux packaging failures separately from dependency audit failures; do not assume the PR #328 fix alone resolves them.
4. Keep PR #351 and #358 unmerged until exact-head required checks and independent review are complete.
5. Preserve the production NO-GO gate until MongoDB, ODID, NEXUS write authorization, worker/Companion recovery and authenticated staging acceptance are evidenced.

This is a status/evidence reconciliation only. It does not claim that the failed checks have been fixed, that any PR is merged, or that production is ready.


## 60.35 Fresh dependency and desktop packaging diagnosis — 2026-12-21

### Exact-head failures rechecked

- PR #351 head `4ef15567b62956fecab8f3e71d2d0227fc95fd5a`: Security Scanning run [50994575158](https://github.com/helloinnovators1/odeistudio/actions/runs/50994575158) failed only the Desktop dependency audit. CodeQL, secret scanning, Web dependency audit and Python dependency audit passed. The desktop audit reports 8 transitive vulnerabilities (4 moderate, 4 high), including vulnerable `plist` and `semver` paths under the Electron Builder dependency tree.
- PR #358 head `0135a70a8ebb6cfd2410d8c7f63c1da357109544`: Security Scanning [50992981007](https://github.com/helloinnovators1/odeistudio/actions/runs/50992981007) failed Web and Desktop dependency audits. The web failure is DOMPurify `<=3.4.18` resolved through Monaco; the desktop failure reports the same Electron Builder transitive tree. CodeQL, Python dependency audit and secret scanning passed.
- PR #358 Desktop Release [50992981115](https://github.com/helloinnovators1/odeistudio/actions/runs/50992981115): Windows and Linux failed in `patch:node-gyp` because the script rejected the installed `node-gyp/lib/install.js` layout; macOS was cancelled and release publication was skipped. This is a real build failure, not a successful packaging result.

### Corrective code increment on PR #328

- Inspected the current patch script and found an existing `installedNodeGypVersion` helper that was not used for compatibility decisions.
- Official node-gyp v13.2.0 release notes state that this release upgrades its tar dependency to 8.0.2 and fixes download draining after extraction: https://github.com/nodejs/node-gyp/releases/tag/v13.2.0
- Updated `apps/desktop/scripts/patch-node-gyp.cjs` on PR #328 branch to recognize node-gyp 13.2.0+ as having native tar v8 support and to avoid applying the legacy patch to that version. The older-layout patch remains fail-closed for versions without the native support.
- Added a regression test covering version thresholds and proving the script leaves an unsupported legacy fixture unchanged when package metadata reports node-gyp 13.2.0.
- Commits: [37a08e4](https://github.com/helloinnovators1/odeistudio/commit/37a08e4953b3a3997a79cb0e782897fae1319998) and [631fa93](https://github.com/helloinnovators1/odeistudio/commit/631fa93f33e8e5e00c68c49057874dd1876744b1), plus test commit [7c074b2](https://github.com/helloinnovators1/odeistudio/commit/7c074b244b55d009040bde9467e331be318cd831).
- New PR #328 exact-head workflows were queued/pending at the time of this update: Desktop Release [50998187828](https://github.com/helloinnovators1/odeistudio/actions/runs/50998187828), API CI [50998188038](https://github.com/helloinnovators1/odeistudio/actions/runs/50998188038), Security Scanning [50998187975](https://github.com/helloinnovators1/odeistudio/actions/runs/50998187975). No pass is claimed until those runs complete.

### Remaining dependency and release gates

- The PR #328 branch still requires the exact-head desktop dependency audit to resolve the reported `plist`/`semver` tree, plus fresh Windows/macOS/Linux packaging checks. Do not suppress the audit or weaken the compatibility script.
- PR #358's DOMPurify finding must be fixed with a compatible Monaco/DOMPurify dependency and lockfile pair, then validated using clean `npm ci`, web tests/build and exact-head dependency audit. Do not use `npm audit fix --force` or claim the PR #328 desktop patch fixes the separate web dependency tree.
- PRs #351, #353 and #358 remain open/unmerged. This evidence update does not change mainline module status or production readiness.


## 60.36 Exact-head follow-up — 2026-12-22

- PR #353 module-status branch commit `839fde6c29a0f7e88b64ab1f3e4e9031b35bb36b`: Security Scanning run [50998856865](https://github.com/helloinnovators1/odeistudio/actions/runs/50998856865) completed with failure. Web dependency audit, Python dependency audit, secret scanning and CodeQL passed; Desktop dependency audit failed. The desktop audit reports `plist <5.0.1` (high severity) through Electron packaging dependencies and nested `semver 7.0.0–7.8.5` (moderate severity). A later documentation-only commit on that branch has no workflow run returned yet.
- PR #355 M28/M29 branch head `6e4662f30e17cf17c06b0088450fa7c35b5ebe3c`: API CI [50899087641](https://github.com/helloinnovators1/odeistudio/actions/runs/50899087641) passed; Security Scanning [50899087640](https://github.com/helloinnovators1/odeistudio/actions/runs/50899087640) and Desktop Release [50899087655](https://github.com/helloinnovators1/odeistudio/actions/runs/50899087655) failed. The DOMPurify override carried from PR #328 is therefore not sufficient evidence of a green complete branch. PR remains draft/unmerged.
- PR #358 README branch head `0135a70a8ebb6cfd2410d8c7f63c1da357109544`: Security Scanning [50992981007](https://github.com/helloinnovators1/odeistudio/actions/runs/50992981007) and Desktop Release [50992981115](https://github.com/helloinnovators1/odeistudio/actions/runs/50992981115) failed. PR #358 now points its desktop packaging reference to PR #328 and states the corrected 4/24/2 module count, but remains draft/unmerged.
- PR #328 remains the only cited candidate in this group with successful exact-head API CI, Security Scanning and Desktop Release on `598b6cab60b1ffcee15bf37557679bff9eb6337a`. It is still unmerged; its checks do not transfer to other branches or main.

These findings are branch-specific. The corrected 4 built / 24 partial / 2 planned catalog remains unmerged; production remains NO-GO. Do not weaken dependency audits or merge documentation/feature branches with failed exact-head checks.


## 60.37 Parallel implementation stack recheck — 2026-12-22

This section separates implementation present on feature branches from mainline completion and production acceptance.

- **PR #200 — lifecycle, cleanup and execution dependency gates.** Its documented head `ea69685cc62632ee8b8633cf488fa62478ccccc2` has API CI run [48999575723](https://github.com/helloinnovators1/odeistudio/actions/runs/48999575723), Security Scanning [48999575664](https://github.com/helloinnovators1/odeistudio/actions/runs/48999575664), API Container Build [48999575688](https://github.com/helloinnovators1/odeistudio/actions/runs/48999575688) and Desktop Release [48999575619](https://github.com/helloinnovators1/odeistudio/actions/runs/48999575619) all successful. The PR still documents outstanding owner-authorized project deletion coordinator, cross-resource cleanup sequencing, fault-injected restart recovery, independent review and target-device acceptance. It remains open/draft; no deletion API or production deployment is authorized.
- **PR #202 — broad NEXUS runtime integration.** The documented candidate head `27f6dd2c01512f280bf25f04e4e1b7a0b4622cab` has API Container Build and Security Scanning successful, but API CI and Desktop Release failed (runs [49464798012](https://github.com/helloinnovators1/odeistudio/actions/runs/49464798012), [49464797978](https://github.com/helloinnovators1/odeistudio/actions/runs/49464797978), [49464798060](https://github.com/helloinnovators1/odeistudio/actions/runs/49464798060), [49464798103](https://github.com/helloinnovators1/odeistudio/actions/runs/49464798103)). It contains substantial local Ollama, specialist-agent, dependency-gated plan execution, MCP grant and provider foundations. Its own source audit explicitly says the configured application MCP gateway is not consumed by the live NEXUS tool loop. Live authenticated plan→approval→execution→repair→Companion apply, production ODID/worker setup, live Ollama/Windows 10 acceptance and independent review remain open. Do not label this stack production-complete.
- **PR #252 — isolated model-training worker foundation.** Training Worker CI [50728044083](https://github.com/helloinnovators1/odeistudio/actions/runs/50728044083) and Security Scanning [50728044137](https://github.com/helloinnovators1/odeistudio/actions/runs/50728044137) passed on documented head `be1fa32f08264034567a78bdba357af2f10cf55e`. This is a local worker runtime/lease/capability/checkpoint/evaluation foundation, not production multi-host training, compute-provider orchestration or a fully integrated training control plane. PR remains open/draft and requires review and deployment acceptance.
- **PR #255 — responsive Studio shell.** It provides CSS-level responsive corrections for desktop, tablet and mobile layouts and a browser accessibility test. It does not change agent or API behavior. Its acceptance still requires fresh exact-head CI and representative viewport browser/device verification. Keep responsive UI work separate from claims about functional NEXUS completion.
- **PR #296 and #357 — NEXUS continuation and one-use approval foundation.** PR #296 provides durable encrypted continuation, stop/resume and worker fencing; PR #357 adds a concurrent real-MongoDB one-use approval race test. Neither integrates the trusted approval-consumer boundary into live model-tool dispatch or independently verifies side effects. The write-tool gate remains closed.
- **PR #328 — desktop dependency/packaging remediation.** Its exact-head API CI, security scan and desktop matrix passed. It remains unmerged; branch-specific success must not be generalized to main or other PRs.

### Current module/release consequence

The parallel work is real and broad, but its integration state is fragmented across draft branches. The module inventory's 4 built / 24 partial / 2 planned classification remains the conservative aggregate. No module should be promoted to complete solely because a feature branch contains substantial code or a subset of CI jobs passed. Each workstream still needs exact-head CI, independent review, protected-main integration, relevant security/recovery acceptance, and production validation before its status changes.


## 60.38 Governed-tool numeric canonicalization — 2026-12-22

A fresh source audit of `main` at blob `d26473864e362bd22bb3ae11a4e3c5c0f96cca96` confirms the governed dispatcher still lacks finite-number rejection and uses default JSON serialization for approval argument digests. This is a real fail-closed input-validation gap: NaN can evade ordinary numeric minimum/maximum comparisons, and nested non-finite values can be encoded using non-standard JSON.

The fix already exists in open PR #313, head `0c315aa8a5936abbf7388dec9fd3facd0722a77e`:
- reject NaN and positive/negative infinity for numeric tool arguments before approval or dispatch;
- set `allow_nan=False` for canonical argument digest serialization, covering nested non-finite values;
- add regression tests asserting invalid arguments reach neither handler nor audit sink.

Exact-head validation for PR #313 passed: API CI [50671918855](https://github.com/helloinnovators1/odeistudio/actions/runs/50671918855), API Container Build [50671918908](https://github.com/helloinnovators1/odeistudio/actions/runs/50671918908), and Security Scanning [50671918987](https://github.com/helloinnovators1/odeistudio/actions/runs/50671918987). This is a concrete validated fix candidate, but PR #313 remains open/unmerged; the vulnerable behavior remains on main until the change is integrated and mainline revalidated. No write-capable tool is enabled by this fix.


## Exact-head correction — 2026-12-22 (PR #328 and NEXUS validation slice)

- PR #328's current head is `7c074b244b55d009040bde9467e331be318cd831`, not the previously validated historical head `598b6cab60b1ffcee15bf37557679bff9eb6337a`. Fresh exact-head lookup shows API CI run [50998188038](https://github.com/helloinnovators1/odeistudio/actions/runs/50998188038) passed and Desktop Release [50998187828](https://github.com/helloinnovators1/odeistudio/actions/runs/50998187828) passed, but Security Scanning [50998187975](https://github.com/helloinnovators1/odeistudio/actions/runs/50998187975) failed its Desktop dependency audit. The prior 598b green result must not be attributed to the newer 7c074b head.
- PR #359 is a new narrow NEXUS hardening slice: reject boolean/non-numeric/non-finite/expired approval expiry and malformed approval IDs before calling the approval consumer, with regression tests proving no consumer, handler or audit call occurs. Head `65579977abbfc60f90735acc33885f7654dbc56f`; it is draft/open/unmerged. Its API Container Build completed successfully; API CI was still running/queued; Security Scanning had secret scanning pass but web and desktop dependency audits fail, with CodeQL still running at last inspection.
- The PR #359 security failures are inherited dependency-tree issues, not evidence that the NEXUS validation change caused them. The web audit reports DOMPurify `<=3.4.18` through Monaco; the desktop audit reports vulnerable `plist` and nested `semver` in Electron packaging dependencies. The retargeted base is PR #328's current branch, but its latest head itself has a failed desktop audit. The dependency remediation is therefore not complete on the current branch state.
- The corrected module count remains 4 built foundations, 24 partial and 2 planned on PR #353; mainline catalog is still historical at 4/23/3. No merge or production readiness claim is made. NEXUS write-capable tools remain disabled because the async approval lifecycle is still not wired into the live model-tool dispatcher.

This correction supersedes earlier statements that PR #328's current branch is security-green. Preserve the exact commit SHA for each workflow claim.


## 60.37 Agent authority propagation and least-agency research update — 2026-12-22

Newly reviewed primary/maintainer guidance:
- OWASP DevSecOps AI Agent and MCP Security (https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/) frames the control objective as least agency: task-scoped autonomy, short-lived scoped credentials, isolated execution, egress restrictions, explicit human approval for high-impact actions, pre-execution policy enforcement and audit records outside agent control.
- OWASP MCP Security Cheat Sheet (https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet) highlights tool poisoning/rug pulls, confused-deputy behavior, replay, OAuth audience validation, pinned tool definitions, output minimization and explicit approval for consequential effects.
- MongoDB's 2026 agent security architecture discussion (https://www.mongodb.com/company/blog/technical/three-questions-agent-security-has-to-answer) emphasizes carrying originating human authority across every tool hop, audience-bound token exchange rather than bearer-token passthrough, decision-level interception/audit, and infrastructure isolation.
- OpenHands current product architecture (https://docs.openhands.dev/overview/introduction) separates agent execution, automation scheduling, sandboxes, integrations and user-facing workspaces; ODEI can reuse these separation patterns without importing a competing orchestration system.

ODEI implementation implications:
1. Preserve the original actor, tenant, project and run identity through every model, tool, worker and provider boundary; where downstream APIs support delegation, mint audience-bound, least-scope credentials rather than forwarding a user's bearer token.
2. Add a deterministic pre-execution authorization decision outside model control. It must inspect canonical tool arguments and actual data flow, fail closed on policy unavailability, and write a tamper-resistant audit record unavailable to the agent.
3. Bind approval to a pinned tool schema/version/hash and exact canonical argument digest; reject replay, schema drift and changed arguments.
4. Keep execution isolation and network egress restrictions underneath approval prompts. Approval is not a sandbox.
5. Minimize MCP/tool outputs before placing them into model context; treat tool descriptions, issue text, repository files, logs and returned content as untrusted data.
6. Evaluate delegated-agent chains for authority narrowing: child agents must not gain broader privileges than their parent task or initiating principal.

PR #359 security remediation follow-up:
- Carried the tested DOMPurify 3.5.1 web manifest/lockfile from the desktop remediation branch into the NEXUS branch, because the PR merge-check security job still audited the vulnerable Monaco dependency tree.
- Added desktop package overrides for plist 5.0.1 and semver 7.8.6 to address the exact high/moderate advisories reported by the Electron packaging audit.
- Latest branch commit after these three manifest/lockfile updates: `9a8891f835be5c27bc90ac2cdb28623a6864a14d`. No workflow runs were returned yet for this exact head at the time of this note. These overrides are candidate remediations, not proof of a clean dependency graph; wait for npm install/audit, lockfile consistency and exact-head CI/security scans.

PR #359 remains draft/open/unmerged. Its API CI and API Container Build passed on the prior head, but those results must be rechecked against the new exact head. NEXUS write-capable tools remain disabled until live approval dispatch, durable crash reconciliation and independent side-effect verification pass.

## 60.39 Exact-head validation and live MCP boundary review — 2026-12-22

### PR #359 exact-head results (corrected)

- Latest head: `9a8891f835be5c27bc90ac2cdb28623a6864a14d`.
- API CI run [51018028265](https://github.com/helloinnovators1/odeistudio/actions/runs/51018028265): **passed**. Jobs include web test/build and browser E2E, Python lint/tests on Ubuntu and Windows across Python 3.10–3.12, MongoDB replica-set transaction integration, production smoke-script compatibility and desktop IPC security.
- API Container Build run [51018028310](https://github.com/helloinnovators1/odeistudio/actions/runs/51018028310): **passed**, including non-root image execution, read-only filesystem, dropped capabilities, liveness and fail-closed readiness.
- Security Scanning run [51018028307](https://github.com/helloinnovators1/odeistudio/actions/runs/51018028307): **passed**. CodeQL, web dependency audit, desktop dependency audit, Python dependency audit and secret scanning all passed.
- The carried DOMPurify 3.5.1 web override/lockfile and desktop plist 5.0.1 / semver 7.8.6 overrides therefore passed this exact-head workflow matrix. This is branch-specific evidence; PR #359 remains draft/open/unmerged and does not establish production readiness.

### Additional live source finding: MCP read-only annotation boundary

- Mainline `apps/api/odei_api/services/mcp_gateway.py` exposes configured MCP tools only when the remote tool catalogue includes `annotations.readOnlyHint === true` and does not set `destructiveHint === true`; it also rechecks the annotation and input-schema digest at call time.
- Mainline `apps/api/odei_api/services/nexus_inspection.py` registers these exposed MCP handlers as `workspace.read` with `approval_required=False`.
- The schema digest check is useful against schema drift, but the remote server's read-only annotation is still metadata supplied by that remote server. It is not independent proof that a tool has no side effects. An allowlisted MCP server can therefore be mistaken for a trusted read-only authority if its tool behavior is misrepresented.
- Required next control: add an operator-owned, tenant/project-scoped capability classification for each configured MCP server/tool; bind the approved classification to server identity, tool name and schema digest; deny tools with no explicit local read-only grant; treat the remote annotation as an additional consistency check, not the authorization source. Add adversarial tests where a tool claims read-only but is classified as write-capable or its classification/schema changes. Keep all MCP write tools disabled until the governed approval lifecycle is integrated and independently verified.
- This is a newly identified hardening requirement, not a claim that an exploit has occurred. It should be tracked as a distinct implementation slice before expanding MCP authority.

### Release boundary

PR #359's exact-head CI/security matrix is now green, superseding the earlier pending-check note for head `9a8891f...`. The PR is still unmerged and draft. The NEXUS live async approval-consumer bridge, crash reconciliation and independent side-effect verification remain incomplete. Do not enable write-capable tools or deploy to production on the strength of these checks alone.

## 60.40 MCP local read-only capability grant implementation — 2026-12-22

PR #360 (`fix/mcp-local-readonly-capability-grants-20261222`) implements the first fail-closed control identified in section 60.39:
- MCP server configuration now requires an explicit `read_only_tools` list, separately from `allowed_tools`.
- Every exposed tool must be locally classified as read-only; incomplete or unknown grants are rejected during configuration parsing.
- Discovery and dispatch both check the local grant. Remote `readOnlyHint` and the pinned input-schema digest remain defense-in-depth consistency checks, not authority grants.
- Regression tests exercise absent, partial and overbroad local grant lists.

**Scope limitation:** this is a deployment-scoped local grant, not yet an operator-managed tenant/project-specific registry. The final design must bind grants to organization/project, server identity, tool name and schema digest, and make the policy available to live dispatch. MCP write tools remain disabled.

**Migration:** existing non-empty `NEXUS_MCP_SERVERS_JSON` configurations must add `read_only_tools` explicitly for every currently allowed read-only tool before deploying this change. The application intentionally fails closed otherwise. No production configuration was changed.

PR #360 is draft/open; API CI, container and security workflows were running at the latest inspection. No successful validation is claimed until those exact-head runs complete.


## 60.41 Agentic security and configuration integrity research update — 2026-12-22

### External research update

The December 2026 OWASP agentic security guidance reinforces a least-agency model: agent permissions must be narrow, task-scoped and independently enforced. The 2026 OWASP Agentic Applications Top 10 and its prevention guidance emphasize provenance/SBOM and AI-BOM controls, dependency pinning, sandbox containment, inter-agent authentication, runtime monitoring, content-hash pinning for tools/prompts/configuration, staged rollout and emergency revocation.

The OWASP AI Agent and MCP security guidance additionally recommends:
- Distinct agent identities instead of reusing a developer's ambient credentials.
- Short-lived, audience- and scope-bound credentials, with no long-lived secrets in prompts or agent context.
- Treating repository issues, PR text, documentation, logs, tool descriptions and MCP responses as untrusted instruction-bearing content.
- Reviewing and pinning MCP tool definitions, and revalidating when schemas or server identities change.
- Deterministic pre-execution policy checks outside the model, plus an audit store the agent cannot alter.
- Independent human review for irreversible actions; agents must not approve or merge their own changes.

### New ODEI implementation implications

1. Reject duplicate JSON object keys in operator-controlled tool/provider configuration. Ambiguous last-key-wins parsing can silently override endpoint, identity or capability fields.
2. Record configuration provenance and immutable content digests for MCP servers, tool schemas, skills, prompts and model/provider profiles.
3. Separate agent identity from the initiating user's identity while preserving attributable delegation and limiting child-agent authority to the parent's task scope.
4. Introduce an emergency revocation path for tool grants, server identities, provider credentials and active execution leases.
5. Add CI policy checks for wildcard permissions, unpinned MCP servers, unreviewed instruction files and missing isolation declarations.
6. Continue to enforce network egress restrictions and OS-level sandboxing independently of approval prompts and gateway policy.

### Implementation evidence and limitation

PR #360 now rejects duplicate JSON object keys in the deployment-owned MCP configuration parser and adds regression tests for duplicate server IDs and duplicate read-only grant keys. It also requires operator-owned read-only tool grants rather than trusting a remote MCP `readOnlyHint` annotation. This is a deployment-scoped first layer only; tenant/project-specific grant administration, emergency revocation and complete live dispatch governance remain unfinished. Exact-head CI/security checks must pass before this slice is accepted.

### References

- OWASP GenAI Security Project, [OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/wp-content/uploads/2026/11/OWASP-Top-10-for-Agentic-Applications-2026-12.6-1-1.pdf).
- OWASP, [AI Agent and MCP Security](https://github.com/OWASP/DevSecOpsGuideline/blob/master/current-version/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security.md).
- OWASP, [Secure Coding with AI Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html).

These references are research inputs and acceptance criteria, not proof of production implementation.


## 60.42 NEXUS governed argument and desktop compatibility follow-up — 2026-12-22

### Governed tool argument validation

PR #363 extends numeric validation in the NEXUS governed-tool registry. In addition to validating approval metadata and top-level numeric constraints, its latest commits reject nested non-finite values during canonical JSON serialization and reject nested non-finite enum values. Regression tests cover nested object/array payloads and nested enum definitions.

The same PR carries forward the audited web DOMPurify 3.5.1 override and desktop dependency overrides from the dependency remediation branch. These are feature-branch changes and require exact-head API, container, security and desktop validation before acceptance.

### Desktop workflow failure found by exact-head validation

The PR #363 Desktop Release workflow exposed that the old `patch-node-gyp.cjs` script was still present on that branch. Although package overrides had been copied, the script still assumed the legacy node-gyp install.js source layout and failed on both Windows and Linux at the compatibility-patch step.

This is a real failure, not a transient queue status. The workflow logs show the web build succeeded before the desktop compatibility step failed; native packaging did not proceed.

### Corrective change

The audited node-gyp compatibility script and its regression tests were copied from the dependency-remediation branch into PR #363:
- Script commit: `a5f69508e39f9cd794033f9a65040b753bce8814`.
- Test commit: `fa82e4e169d5178c74b3b960095a86e3abdfa6ff`.

The script detects supported native tar-v8 node-gyp versions/source layout and avoids applying the legacy patch to an incompatible layout. The new exact-head workflow run must demonstrate the fix; no pass is claimed yet.

### Current acceptance boundary

- PR #363 remains open/unmerged. The latest head is `fa82e4e169d5178c74b3b960095a86e3abdfa6ff`; API CI, container build, Security Scanning and Desktop Release must all be checked on this exact head.
- PR #360 remains deployment-scoped. Tenant/project-specific MCP grants and emergency revocation remain open.
- The live NEXUS inspection route still does not connect a trusted approval consumer to its model-tool dispatch loop. Read-only inspection/proposal behavior must not be confused with the complete governed write lifecycle.
- NEXUS write-capable tools remain disabled until principal/project-bound approvals, atomic one-use consumption, encrypted continuation, restart recovery and independent side-effect verification pass end-to-end security tests.
- No production configuration, credentials, database records or deployment were changed.



## 60.43 Exact-head validation refresh — 2026-12-22

### PR #363 governed numeric validation and desktop remediation

PR #363 head `fa82e4e169d5178c74b3b960095a86e3abdfa6ff` completed all four required workflows successfully:
- API CI: run 51030552938 — success.
- Desktop Release: run 51030552960 — success.
- API Container Build: run 51030552820 — success.
- Security Scanning: run 51030553611 — success.

This validates the nested non-finite argument/schema regression changes and the carried desktop compatibility script on that exact branch head. PR #363 remains open and unmerged; these results do not establish mainline or production acceptance.

### Parallel remediation carried into PR #360

PR #360 had API CI, API Container Build and Security Scanning pass on its prior head, but Desktop Release failed (run 51026154364). The audited compatibility script and regression tests were copied from PR #363 into PR #360:
- Script commit: `a3aa691565d3b1ef8593b477f0642813ea97d747`.
- Test commit: `ae609533a570efa55f34a00e47a3eec97c319e07`.

PR #360's new head is `ae609533a570efa55f34a00e47a3eec97c319e07`; its fresh exact-head workflows had not yet appeared at the time of this refresh. Do not claim the desktop correction is validated until the new Desktop Release run succeeds.

### Continuing safety boundaries

The MCP local grants are deployment-owned read-only grants, not yet tenant/project-specific operator policy. The NEXUS inspection model-tool route still does not connect a trusted approval consumer to live dispatch. Do not enable write-capable tools, merge protected branches, or deploy production based on the above workflow successes alone.


## 60.44 Follow-up exact-head status — 2026-12-22

### PR #360 desktop matrix poll

On PR #360 head `ae609533a570efa55f34a00e47a3eec97c319e07`:
- API CI run 51032549706: success.
- API Container Build run 51032549783: success.
- Security Scanning run 51032549674: success.
- Desktop Release run 51032549838: Windows and Linux packaging jobs completed successfully; macOS packaging remained queued at the latest poll.

The desktop workflow is therefore incomplete. Do not report the full platform matrix green until macOS finishes.

### Documentation branch validation

The module catalogue update on PR #353 branch `docs/current-module-status-20261221` is now at commit `1bea3d17c81df22c6b869c4753912e42f13056ae`. Its API CI run 51033507099 and Security Scanning run 51033507066 were in progress at the latest poll. No success is claimed yet.

### PR metadata refresh

GitHub currently reports PRs #351 and #353 as mergeable, but both remain draft/open and require independent review and required checks. PR #354, #355, #357, #360, #361, #362 and #363 are also open/unmerged; PR #359 still reports a mergeability conflict. Mergeability is not approval.

### Safety and completeness boundary

The 30-module inventory remains 4 built foundations, 24 partial and 2 planned. Unmerged feature branches must not be counted as mainline implementation. The live NEXUS approval-consumer integration, tenant/project-scoped MCP policy, durable patch transactions, production worker acceptance and production ODID/MongoDB/deployment acceptance remain outstanding. No production write capability or production deployment is enabled by this documentation refresh.


## Exact-head security and desktop follow-up — 2026-12-22 (continued)

- PR #364 head `1afa28edbbfe4ef9f5e572bf1a72d13ce73b9b98`: API CI run 51034277784 and API Container Build run 51034277814 passed. Security Scanning run 51034277780 failed in both Desktop and Web dependency audits; Python dependency audit, CodeQL and secret scanning passed. Desktop audit identified vulnerable `plist <5.0.1` and `semver <=7.8.5` in the Electron Builder dependency tree. Web audit identified vulnerable `dompurify <=3.4.18` through Monaco. These failures are actionable dependency findings, not application-code scan findings.
- PR #365 was opened to carry the NEXUS validation slice plus web DOMPurify 3.5.1 lockfile/manifest remediation and desktop plist 5.0.1 / semver 7.8.6 overrides. Its exact head is `dd153cd68aeaf2f948346f316db7d59c886e2dc3`. API CI run 51038344001, Desktop Release 51038344018, Security Scanning 51038344023 and API Container Build 51038344118 were queued at the latest refresh; no result is claimed.
- PR #360 Desktop Release run 51032549838 had Linux and Windows package jobs succeed but macOS was cancelled. The cancelled macOS job was explicitly re-run (GitHub accepted the rerun); its new result is pending.
- PR #359 remains conflicted and requires a deliberate base/head reconciliation. Do not merge or infer that the lifecycle bridge is complete.

The ecosystem inventory remains 4 built foundations, 24 partial and 2 planned. Open feature branches and queued jobs do not change these classifications. No production release or NEXUS write-capability enablement is authorized by this status update.


## 60.45 Exact-head follow-up — 2026-12-22 (dependency and desktop matrix)

### PR #365 latest head and checks

Latest PR #365 head: `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6`. The desktop compatibility script now patches only the recognized legacy node-gyp/tar-v8 source layout; it treats an unfamiliar upstream layout as not requiring the legacy patch and rejects a partially matching layout. This avoids an unconditional failure on newer upstream layouts while refusing unsafe partial rewrites.

Fresh exact-head pull-request workflows:
- API CI run 51038968061: all eight jobs passed, including MongoDB integration, Windows and Ubuntu Python matrices, web, desktop security and production smoke.
- Security Scanning run 51038968010: all five jobs passed, including CodeQL, secret scanning, Python, desktop and web dependency audits.
- API Container Build run 51038968355: build-and-smoke passed.
- Desktop Release run 51038968020: Windows and Linux packaging passed, including compatibility patch step, native PTY rebuild, application packaging, packaged renderer verification, checksums and artifact upload. macOS job 157611875662 was queued at the latest poll and has not yet completed.

PR #365 is open, draft and currently reported mergeable. It is not merged. Do not claim the desktop matrix fully green until the macOS job passes. No production deployment or NEXUS write enablement is implied.

### PR #360 desktop matrix completion

PR #360 Desktop Release run 51032549838 now shows all three platform package jobs completed successfully: Windows job 157579866932, Linux job 157579867997 and macOS job 157579865077. This supersedes the prior snapshot that described macOS as queued. API CI, API Container Build and Security Scanning on PR #360's recorded head also passed. PR #360 remains draft/open/unmerged; its deployment-owned grants are not yet tenant/project-scoped and do not complete the live MCP governance lifecycle.

### Current pull request state and release boundary

PRs #351, #353, #360, #361, #362, #363, #364 and #365 are open and unmerged at this refresh; #351, #353, #360, #364 and #365 are draft. GitHub reports these PRs mergeable at the current metadata poll. Mergeability does not mean independent review, merge approval or release acceptance.

The module catalogue remains 4 built foundations, 24 partial and 2 planned. Feature branches and passing checks do not change mainline module classification. The live NEXUS approval-consumer bridge, durable patch-apply transaction/recovery, tenant/project-scoped MCP grant lifecycle, persistent worker acceptance and ODID/MongoDB/production deployment acceptance remain outstanding. Keep write-capable tools disabled and production deployment on hold until those gates have exact evidence.


## 60.46 Repository indexer provenance hardening — 2026-12-22

PR #354 (issue #86) received a follow-up fix on head `33eb723499d1e0cc3c4785220393e67a478a08e5`:
- The compiler host now captures the guarded file bytes that are actually parsed by the TypeScript compiler.
- File SHA-256 digests and total-byte accounting are derived from those same captured bytes, rather than reopening source files after parsing. This avoids a time-of-check/time-of-use provenance mismatch where symbols could describe one file version but the stored digest describe a later edit.
- The declaration file now matches the runtime function signature; tests assert total-byte accounting matches the indexed file snapshot.

PR #354's earlier head `e0019abb1b19b03afa757f4032287ca6dd6aaedf` passed API CI 8/8 and Security Scanning 5/5. No new exact-head workflow runs were returned for `33eb723499d1e0cc3c4785220393e67a478a08e5` at the latest poll, so the latest code changes remain unvalidated. PR #354 is draft/open, currently reported mergeable, and stacked on the desktop dependency remediation branch. It remains an offline TypeScript indexer, not persistent incremental multi-language indexing, tenant authorization or a production NEXUS search endpoint.

No mainline merge or production deployment is implied. The module inventory remains 4 built foundations, 24 partial and 2 planned.


## Session verification addendum — 2026-12-22

### Confirmed exact-head workflow evidence

- PR #365 head `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6`: API CI passed; Security Scanning passed; API Container Build passed; Desktop Release passed. Desktop packaging passed on macOS, Linux and Windows. The optional publish-release-assets job was skipped, as expected for a validation PR.
- PR #367 Security Scanning run `51128727481` completed successfully on the then-current tracker head. The documentation PR remains open and unmerged.
- PR #368 API CI run `51128611853` passed on its earlier head. Security Scanning run `51128612106` failed its web and desktop dependency audits because its original branch tree still contained vulnerable DOMPurify, plist and semver versions. The branch was retargeted to PR #365's dependency branch and the corresponding audited package manifests/lockfile were copied into its head tree. Additional registry-level approval expiry and ID validation tests were added after the earlier successful API run; those latest changes require fresh exact-head CI/security evidence.

### NEXUS governed registry hardening

PR #368 now contains:
- Approval-consumer callback type validation.
- Per-registry serialization around approval consumption.
- Process-local consumed-ID caching only after durable consumer success.
- Fail-closed behavior for consumer exceptions and false returns.
- Regression tests for retry after transient false/exception responses and concurrent replay.
- Registry-level rejection of boolean/non-numeric/non-finite/expired expiry values.
- Registry-level rejection of blank, non-string and oversized approval identifiers.

This remains a bounded registry correctness improvement. It does not add approval issuance, a durable MongoDB approval-intent store, crash-safe atomic consumption across processes, or live integration into the NEXUS route. The route still supplies no approval consumer, and write-capable tools remain disabled.

### Current safety and release boundaries

- PR #365 is not merged despite all recorded workflows passing.
- PR #367 and #368 are not merged.
- Production MongoDB issue #265 remains a no-go pending canonical-database confirmation, backup/restore proof, transaction and network/user hardening.
- Production API/frontend/ODID configuration issue #84 remains unresolved.
- GitHub Actions scheduling issue #269 remains tracked; queued or pending runs with empty job lists must not be represented as successful.
- Main branch ruleset issue #63 and project-deletion safety issue #170 remain acceptance gates.


### Approval hardening PR replacement

PR #368 was closed unmerged because its branch duplicated dependency changes against its stacked base and GitHub reported it non-mergeable. Its registry implementation and tests were preserved in PR #369, a clean branch based directly on PR #365's dependency-remediation branch. PR #369 head is `408976e2f6582fb3258010327cfecd55f38a3b6a`, and GitHub metadata reported mergeable=true. Exact-head API CI run `51136934499` and Security Scanning run `51136934530` were pending with no jobs at the latest poll. The approval fix is not yet validated or merged.


### Exact-head CI completion — PR #369

PR #369 head `408976e2f6582fb3258010327cfecd55f38a3b6a` completed:
- API CI run `51136934499`: all eight jobs passed.
- Security Scanning run `51136934530`: all five jobs passed.
- PR metadata reports mergeable=true; the PR remains draft/open/unmerged and is stacked on PR #365.
The passing results validate the current registry-level retry/replay/expiry/identifier changes, not a live production approval-to-execution workflow. Approval intents, durable cross-process one-use consumption, encrypted continuation and principal/project/task binding remain outstanding.

PR #367 latest Security Scanning run `51137123260` passed on head `124098b3990ad53acb8cdb96ab193237d1ada352`. PR #365 retains successful API CI, security, container and macOS/Linux/Windows Desktop Release results on head `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6`. All remain unmerged.


## 60.47 — 2026-12-22 exact-head evidence refresh and live NEXUS boundary

### Current module count

The branch-local canonical catalogue remains 30 modules: **4 built foundations, 24 partial, 2 planned**. “Built foundation” is not a production-readiness label. The latest catalogue and remediation tracker remain documentation PRs and have not been merged into mainline.

### Exact-head PR validation refresh

The following workflow runs were re-queried by exact commit SHA:

| Workstream / PR | Exact head | Workflow evidence |
|---|---|---|
| #365 dependency + desktop remediation | `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6` | API CI `51038968061`, Security `51038968010`, Container `51038968355`, Desktop `51038968020` all success |
| #369 NEXUS approval-consumer retry | `408976e2f6582fb3258010327cfecd55f38a3b6a` | API CI `51136961466`, Security `51136961219`, Container `51136961279` all success |
| #360 MCP local read-only grant | `ae609533a570efa55f34a00e47a3eec97c319e07` | API CI `51032549706`, Container `51032549783`, Security `51032549674`, Desktop `51032549838` all success |
| #361 MCP catalogue ambiguity | `7bb35a50ac76466368aed13f4d857e4a50fa2ad9` | API CI `51027109310`, Container `51027109350`, Security `51027109556` all success |
| #362 MCP numeric schema bounds | `d4f8334d5266dbb3c61e4ce7bbcc001e4b903211` | API CI `51028817352`, Container `51028817426`, Security `51028817432` all success |
| #363 governed numeric arguments | `fa82e4e169d5178c74b3b960095a86e3abdfa6ff` | API CI `51030552938`, Container `51030552820`, Security `51030553611`, Desktop `51030552960` all success |

The latest docs-only tracker commit `68aad4ba1e365bba52e2decdd6cdfe6bb7fab864` has Security Scanning run `51156451236` queued at this poll; it is not yet a pass. The module catalogue documentation commit `31ecd570390dcbf72f315adb9d7633f31dbf8f47` had no workflow run returned at the time of this poll. PR #353 is reported non-mergeable on the latest metadata refresh; resolve its branch/base conflict before treating the docs as merge-ready. PR #351 and #367 remain open/draft/unmerged.

### Live NEXUS source review

Mainline `apps/api/odei_api/services/nexus_inspection.py` was re-read. The authenticated attached-excerpt inspection route constructs `GovernedToolRegistry` with mode, organization, project and principal issuer/subject, plus durable audit callback. It does **not** pass an `approval_consumer`. Attached-excerpt tools and MCP tools are registered with `approval_required=False`. Patch proposals are stored separately and the response explicitly sets `application_enabled=False`.

The registry's approval-required path is therefore not connected to this live model-tool route. PR #369 improves retry behavior for a supplied consumer but does not add durable approval issuance, MongoDB-backed atomic cross-process consumption, continuation recovery or write execution. No write-capable tool should be enabled by this evidence.

### Immediate implementation lane

The next safe engineering increment is a server-owned approval-intent store and model-tool-loop adapter behind a disabled-by-default feature gate. It must bind exact issuer/subject, organization, project, task/run, tool name, canonical argument digest, expiry and policy version; use a MongoDB transaction/unique one-use claim; persist encrypted continuation and recoverable execution state; and emit an independently verifiable execution receipt. Add replica-set concurrency, transient failure, process-restart, tenant-crossing, stale-approval and side-effect/audit fault tests before any write-capable registration is considered.

Parallel workstreams remain: Companion transaction fault-injection and cross-platform acceptance; persistent multilingual repository indexing and deletion propagation; tenant/project-scoped MCP grants; MAC provider lifecycle and deployment reconciliation; MAD live telemetry/alert delivery; ODID staging identity; and desktop signing/update acceptance. No workstream is complete merely because its feature branch has green CI.

### Production and release boundary

This refresh did not merge PRs, alter production infrastructure, mutate MongoDB, rotate credentials, bypass Vercel quota, or enable NEXUS writes. MongoDB canonical-target/readiness and network/user-hardening gates, ODID/API production configuration, Actions scheduling, and branch-protection review requirements remain release blockers.


## 60.48 — 2026-12-22 latest workflow and PR metadata refresh

### Exact-head results

- PR #365 remains open, draft and unmerged; GitHub reports mergeable. On exact head `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6`, API CI run `51038968061`, Security Scanning run `51038968010`, API Container Build run `51038968355` and Desktop Release run `51038968020` are all completed successfully. The passing Desktop Release workflow is validation, not release-asset publication.
- PR #369 remains open, draft and unmerged; GitHub reports mergeable. On exact head `408976e2f6582fb3258010327cfecd55f38a3b6a`, API CI run `51136961466`, API Container Build run `51136961279` and Security Scanning run `51136961219` are all completed successfully. This validates registry-level retry/replay/expiry/identifier hardening only; it does not establish a durable live approval consumer or enable writes.
- PR #367 remains open, draft and unmerged; GitHub reports mergeable. Its latest exact head is `68aad4ba1e365bba52e2decdd6cdfe6bb7fab864`; Security Scanning run `51156451236` is now completed successfully. The tracker remains documentation, not module implementation.
- PR #351 remains open, draft and unmerged; GitHub reports mergeable. PR #353 remains open and draft; the prior metadata refresh reported it non-mergeable. Resolve its base conflict before relying on it as merge-ready.
- PR #354, #360, #361, #362 and #363 remain separate open feature branches. Previously recorded green checks do not substitute for a fresh exact-head check after any later commit.

### Implementation truth and safety gates

The live NEXUS inspection route remains read-only/review-only: it constructs a principal/project-bound governed registry but does not provide an approval consumer; current attached-excerpt and MCP registrations are not write-capable approvals; patch proposals explicitly return `application_enabled=False`. The retry-safe consumer implementation in PR #369 is a registry primitive, not the missing production approval-intent store, cross-process atomic claim, encrypted continuation recovery, or verified side-effect execution loop.

The module catalogue's branch-local count remains 30 entries: 4 built foundations, 24 partial and 2 planned. These are not 30 completed production modules. Unmerged PRs must be reported as branch work, not mainline implementation.

No PR was merged, no production database or deployment was modified, no Vercel quota was bypassed, and no NEXUS write-capable tool was enabled in this refresh.


## 60.49 — 2026-12-22 NEXUS multi-agent feature-branch reconciliation

### Issue #89 verified capability inventory

A fresh read of issue #89 confirms that the NEXUS runtime feature branch `feat/nexus-real-local-demo-runtime` contains a substantial governed multi-agent implementation, not yet integrated into protected `main`. The issue records feature-branch integrations for immutable snapshot/DAG provenance (#216, #226, #229), authenticated cancellation (#217, #219), Companion receipts and continuation consent (#220), authorization-boundary tests (#221), specialist role ceilings and durable child consent/identity/leases/checkpoints/revocation (#223–#225), a governed read-only specialist worker (#227), planner and review-only implementer (#230–#231), approved test-engineer run binding and isolated execution-worker bridge (#237–#239), bounded secret-redacted execution evidence (#240), and Anthropic governed tool-use conversion/replay (#241).

This means the multi-agent workstream is substantially implemented in a feature branch, but it is not a live production multi-agent service. Remaining acceptance includes independent per-child worktrees and concurrent workspace isolation, conflict resolution and human-reviewed merge handoff, parent/child result aggregation and richer progress/checkpoint history, persistent production worker hosting and monitoring, live provider/ODID acceptance, Companion apply and fresh-snapshot verification, and the complete owner-approved plan → proposal → apply → test → repair → acceptance journey. The alternative architecture in #222 is explicitly not to be merged wholesale; #228 is superseded; #232 needs exact-head revalidation.

### Catalogue reconciliation rule

M17 must describe the feature-branch specialist orchestration and worker foundations while retaining a partial status until independent worktrees, conflict controls and production acceptance pass. M10 remains partial because the live inspection route does not wire the durable approval consumer. M28 remains planned as a complete end-to-end autonomous agent loop even though substantial components exist in feature branches. Feature-branch integration is not protected-main integration.

### Safety boundary

No write-capable NEXUS tools, merge authority or deployment authority are granted to specialist agents by this finding. Owner approvals, isolated execution and Companion hash-checked application remain separate gates. No production deployment or protected-main merge was performed.


## 60.50 — 2026-12-22 tenant/project-scoped MCP read-only grants

PR #370 (`fix/mcp-tenant-project-scoped-grants-20261222`) adds explicit operator-owned organization/project scope pairs to the existing deployment-owned MCP read-only grants. The authenticated NEXUS inspection route now supplies its verified organization and project IDs when requesting MCP tools. The gateway exposes tools only for an exact configured pair, captures that scope in the handler, and rechecks it at dispatch. Configuration rejects missing, malformed, duplicate and excessive scope pairs. Regression tests cover cross-organization/project exposure denial and dispatch-time scope mismatch.

PR #370 is draft/open/unmerged, stacked on PR #360, head `5c20b8d3e481b02b7e02215645ca213b8a794dd0`. The exact-head workflow lookup returned no runs at the time of this update; no CI pass is claimed. This is static deployment-owned scoping, not a dynamic tenant grant-management API. It does not authorize write-capable tools. Revalidate the PR ancestry, API tests, security scans and container build before merge. The live NEXUS route remains read/proposal-only and production configuration is unchanged.


## 60.51 — 2026-12-22 PR metadata and workflow scheduling poll

- PR #370 latest head remains `5c20b8d3e481b02b7e02215645ca213b8a794dd0`; GitHub reports mergeable. Security Scanning run `51161992282`, API CI run `51161992306` and API Container Build run `51161992307` are queued, not completed. No pass is claimed.
- PR #351 latest audit-documentation head `72841b2e7c639775536e508cac8825cbabd30d25` reports mergeable, but the exact-head workflow query returned no runs.
- PR #353 latest module-catalogue head `8ee7601653965f1c538e6748ccfd64ef1a6eafa8` reports mergeable, but the exact-head workflow query returned no runs.
- PR #367 latest tracker head `3233b1aeab388fd28fee5dd3de66d469db81b9b9` reports non-mergeable; its exact-head workflow query returned no runs. Resolve ancestry/mergeability and revalidate before merge.

Queued is not passed. No PR was merged and no production state changed during this poll.


## 60.52 — 2026-12-22 PR #370 workflow progress

A subsequent exact-head poll for PR #370 head `5c20b8d3e481b02b7e02215645ca213b8a794dd0` shows API CI run `51161992306` still queued, while API Container Build run `51161992307` and Security Scanning run `51161992282` are in progress. None has completed; no passing result is claimed. The prior scheduling snapshot in section 60.51 is superseded for PR #370 by this poll.


## 60.49 — 2026-12-22 clean-mainline module catalogue refresh

A new documentation-only PR #371 was created from current `main` to avoid the prior module-catalogue branch's ancestry/mergeability issue.

- PR #371: https://github.com/helloinnovators1/odeistudio/pull/371
- Head: `6948a54cf794af2a36195dc171cc8dfd33f8b465`
- File: `docs/MODULE_CATALOG.md`
- GitHub initially reported mergeability as calculating/non-mergeable immediately after creation; a subsequent metadata poll reported `mergeable=true`.
- Exact-head workflow lookup returned no runs at the time of the poll. No CI success is claimed.
- The refresh corrects the stale mainline executive count to 4 built foundations, 24 partial and 2 planned; carries the row-level 30-module inventory; documents PR #365/#369 exact-head results; adds the Google Fonts cross-ecosystem design requirement; and reiterates the live NEXUS write-disable boundary.
- PR #371 remains draft/open/unmerged. It is documentation, not module code implementation.

The new branch does not close or supersede the need to reconcile code PRs and protected-main review requirements. No production or database change was made.

 
## 60.50 — Mainline catalogue PR dependency-audit correction (2026-12-22)

PR #371 is based directly on mainline and refreshes the 30-module catalogue. Its first Security Scanning run (51163033607) failed the Web and Desktop dependency audits: DOMPurify <=3.4.18 via Monaco, plist <5.0.1 and semver <=7.8.5 in the Electron Builder tree. The failure was confirmed from job logs, not inferred from PR metadata.

The branch now carries the already-tested dependency remediation from PR #365:
- apps/web/package.json: DOMPurify 3.5.1 override.
- apps/web/package-lock.json: lockfile pins DOMPurify 3.5.1.
- apps/desktop/package.json: plist 5.0.1, semver 7.8.6, root/nested node-gyp ^13.2.0 overrides.
- Commits: 3c9b2eaf090a7350f8fa0ee859a04cf950bce7b7, a9b3dae992cda5bcfeb220d35268fc69e2c6476b, 76a454715777cb714a08b25b146c6db77dff684a.

The new exact-head CI/security/desktop matrix for 76a454715777cb714a08b25b146c6db77dff684a is running: production-smoke-script passed; web, MongoDB integration, Python test jobs, desktop-security, dependency audits, CodeQL and platform packaging remain in progress or queued at the latest poll. No green result is claimed. The separate Vercel status failed with a build-rate-limit message; no preview or production deployment is claimed.

PR #371 remains open/draft/unmerged. This remediation does not alter production configuration or database state. NEXUS write-capable tools remain disabled pending the complete durable approval-to-execution lifecycle.

 
## 60.51 — Desktop Release failure root cause and corrective PR (2026-12-22)

After PR #371's API CI and Security Scanning suites passed, its Desktop Release workflow failed on Windows and Linux; macOS was cancelled after the matrix failure. The exact logs for jobs 158029672924 (Windows) and 158029673881 (Linux) show both failed at `npm run patch:node-gyp` with:
`Unsupported node-gyp install.js layout; refusing an unsafe partial patch`.

The failure was caused by a compatibility-script assumption, not a native compiler error: PR #371 resolves node-gyp 13.2.0 and tar 8.0.5, while the local patcher only recognizes the older node-gyp 13.1.x stream pipeline. I inspected the upstream node-gyp v13.2.0 `lib/install.js`; it already implements tar v8 input-stream handling using `tar.extract({ input: source.iterator(...) })` and `finished(source.resume())`.

Opened stacked corrective PR #372, targeting PR #371's dependency-remediated branch:
- Adds installed node-gyp/tar version detection.
- Skips the legacy source patch for pre-tar-v8 or node-gyp 13.2.0+.
- Retains the legacy compatibility patch for older node-gyp versions paired with tar 8.
- Adds regression tests for both paths.
- PR #372 head: `c32477d8877a6dc340de66632586f4b012037819`.

PR #372 was reported mergeable after initial GitHub metadata refresh. Its exact-head workflow runs had not yet appeared at the latest poll; no passing result is claimed. PR #371 remains open/draft/unmerged. No release assets were published and no production deployment occurred.

 
## 60.52 — Latest node-gyp compatibility fix and workflow scheduling (2026-12-22)

PR #372's latest head is `910214e2925f510890fce5ea4df4b224d4793517`. The version-aware compatibility dispatcher now inspects the tar package resolved beneath node-gyp before falling back to a root-hoisted tar package. Regression coverage uses node-gyp 13.2.0 with nested tar 8.0.5 and an unrelated root tar 7.9.9; a separate test retains the legacy node-gyp 13.1.0 + tar 8 patch path. The existing idempotency test remains.

For the latest PR #372 head, GitHub created API CI run 51173140823 and Security Scanning run 51173140867. Both are pending with zero jobs at the latest poll. This is consistent with Actions scheduling issue #269. No latest-head test pass is claimed. PR #372 is open/draft/mergeable and stacked on PR #371. PR #371's earlier exact-head API CI and Security Scanning passed, but its Desktop Release failed due to the now-targeted patcher mismatch. Desktop packaging remains unaccepted pending a successful validation on the corrected code.

 
## 60.53 — Mainline Desktop Release validation path (2026-12-22)

PR #372 was closed unmerged as superseded. Its stacked base targeted PR #371's documentation branch; the Desktop Release workflow is configured for pull requests targeting `main`, so no Desktop Release matrix was triggered for #372. The fix was transferred to mainline-based PR #373 to ensure the intended platform packaging workflow is eligible.

PR #373:
- URL: https://github.com/helloinnovators1/odeistudio/pull/373
- Branch: `fix/desktop-node-gyp-13-2-tar8-mainline-20261222`
- Head: `4d7e816112671c24a1267ee8571448c9bab84f9d`
- Changes: version-aware node-gyp/tar compatibility dispatcher, nested dependency resolution, upstream 13.2+ bypass, legacy 13.1.x patch retention, regression tests, and desktop node-gyp override `^13.2.0`.
- Exact-head push API CI and Security Scanning runs were created but pending at the latest poll. The Desktop Release pull_request run had not yet appeared at that poll. No exact-head green result is claimed.
- PR #373 remains open/draft; initial mergeability was false and requires a fresh metadata poll.
