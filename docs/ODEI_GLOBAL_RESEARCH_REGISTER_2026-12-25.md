# ODEI Studio Global Research Register — 2026-12-25

## Purpose and scope

This register translates research on AI-native software engineering systems into engineering priorities for ODEI Studio / NEXUS. ODEI Studio is an African-built AI-native development operating system (AI-DOS). NEXUS is its governed autonomous engineering agent.

The research portfolio covers 25 domains. The goal is not to copy another agent framework, but to strengthen ODEI's existing MongoDB-backed task, approval, worker, tenant-isolation and audit architecture.

Research results are evidence about the field, not claims about ODEI's own benchmark performance or production readiness. External repositories, issues, model output, logs and tool results must be treated as untrusted data.

## 25-domain research-to-engineering map

| # | Domain | Research question | ODEI engineering implication |
|---|---|---|---|
| 1 | Foundation models | Which models solve ODEI's repository tasks accurately, safely and economically? | Maintain a provider capability registry; evaluate on frozen ODEI tasks for correctness, security, latency, cost and privacy. |
| 2 | Agent harnesses | How should an agent call tools, handle errors, stop and resume? | Keep the bounded NEXUS runtime; add durable run state, typed tool contracts, cancellation and explicit terminal states. |
| 3 | Requirements engineering | Can an agent recover every obligation from underspecified requests? | Build a requirements ledger with provenance, clarifications, acceptance criteria and unresolved assumptions. |
| 4 | Planning | Can plans reflect dependencies and testable outcomes? | Require dependency-aware plans, explicit postconditions, estimates, risk classification and plan revision evidence. |
| 5 | Long-horizon engineering | Can an agent preserve earlier functionality while evolving a project? | Persist decisions, obligations, checkpoints and regression obligations; re-run prior acceptance tests after later changes. |
| 6 | Multi-agent systems | Which subtasks are genuinely separable? | Use agents only with isolated workspaces, explicit role ceilings, parent/child identity, resource budgets and conflict reconciliation. |
| 7 | IDE engineering | Can the editor and agent workspace remain coherent across devices? | Treat responsive shell, editor state, terminal, diff, review and NEXUS panel as one integrated workflow. |
| 8 | Repository intelligence | Can the system find the true implementation and test locations? | Combine bounded file discovery, symbols, references, dependency graphs, exact search and repository maps. |
| 9 | Context engineering and RAG | Does retrieved context represent the right repository state and provenance? | Use project-scoped incremental indexes, source citations, freshness/version checks and retrieval-quality evaluation. |
| 10 | MCP integrations | Can external tools be safely discovered and governed? | Pin server identity and schemas; apply least-privilege grants, revocation and dispatch-time scope checks. |
| 11 | Tool security | Can model-controlled content influence authority or cause unsafe side effects? | Keep policy outside model context; fail closed on authorization, schema, identity, audit and network-policy drift. |
| 12 | Identity and tenancy | Are all operations bound to the correct principal and project? | Enforce issuer/subject/org/project/conversation/task/run binding at every data and action boundary. |
| 13 | Database durability | Can approvals and work survive races, crashes and uncertain commits? | Use atomic MongoDB transitions, idempotency keys, fencing, recovery-required states and independent reconciliation. |
| 14 | Execution sandboxing | Can untrusted code run without escaping or exhausting resources? | Harden OCI isolation, filesystem/network boundaries, quotas, process cleanup and hostile-code tests. |
| 15 | Patch lifecycle | Can generated changes be reviewed and safely applied? | Keep proposal separate from apply; use immutable snapshots, before-images, transactional journals, rollback and receipts. |
| 16 | Local Companion | Can local filesystem operations recover without overwriting user edits? | Expand subprocess fault injection, external-edit conflict preservation and Windows/POSIX filesystem acceptance. |
| 17 | Parallel execution | Can multiple workers coordinate without duplicate or stale execution? | Use durable leases, dependency gates, fencing tokens, isolated worktrees and parent/child completion semantics. |
| 18 | MAC control plane | Can infrastructure changes be governed independently from agent intent? | Require operator-owned environment state, policy checks, approvals and explicit change plans. |
| 19 | Deployment engineering | Can deployments be reconciled and rolled back safely? | Verify provider state, health, version, traffic, rollback target and postconditions before declaring success. |
| 20 | MAD operations | Can failures be detected and diagnosed from trustworthy evidence? | Add real telemetry, audit correlation, SLOs, alert delivery and tested incident playbooks. |
| 21 | Model routing | Can model selection optimize quality, privacy, latency and cost? | Route by measured task capability and policy, not marketing labels; preserve local inference options. |
| 22 | Evaluation and training | Does evaluation measure real project outcomes without test leakage? | Use held-out tests, independent verifiers, security oracles, action traces and retained-functionality scoring. |
| 23 | Browser automation | Can agents validate real authenticated user journeys? | Use isolated browser sessions, deterministic fixtures, permission boundaries and accessible end-to-end assertions. |
| 24 | Desktop and CLI | Can local and background agents operate with clear authority? | Add signed distribution, secure IPC, resumable jobs and explicit user-visible execution controls. |
| 25 | Privacy and release governance | Can the platform prove what data and authority were used? | Maintain consent, retention, audit, secret-redaction, SBOM, backup/restore and release acceptance evidence. |

## Research findings that materially change ODEI priorities

### 1. Long-horizon agents must preserve obligations, not just chat history

The December 2026 survey *From Tasks to Projects: Long-Horizon Software Engineering Agents* studies whether agents can continue from states created by their own earlier work and whether previously accepted behavior is checked again. It highlights retained functionality and conformance to active requirements as important measures.

Source: https://arxiv.org/abs/2612.21569  
Survey site: https://longhorizonswe.github.io/

**ODEI implication:** NEXUS needs a durable project-obligation ledger: requirements, decisions, dependencies, accepted behaviors, regressions, open risks and evidence. Conversation replay alone is not project memory. Every substantial later change should re-evaluate affected earlier obligations.

### 2. Repository-scale generation remains difficult

NL2Repo-Bench evaluates building installable repositories from natural-language requirements and an empty workspace. The paper reports that even strong agents average only about 40% test pass rates and often fail to complete entire repositories correctly.

Source: https://proceedings.mlr.press/v306/ding26j.html

E2E-SWE evaluates 186 whole-repository generation tasks across 11 languages and reports substantial model variation, with pass@1 ranging from 11.7% to 67.7%.

Source: https://arxiv.org/abs/2609.38335

**ODEI implication:** Do not equate a plausible diff or one passing unit test with task completion. Require install/build checks, cross-file integration tests, clean-workspace reproduction and independent hidden/held-out acceptance where feasible.

### 3. Repository localization is a first-order bottleneck

CORE-Bench evaluates repository retrieval at code-understanding, issue-to-edit localization and broader-context levels. It contains over 180K queries and 106K broader-context relevance labels; its findings show that retrieval in agentic repository settings is harder than conventional snippet matching.

Source: https://aclanthology.org/2026.emnlp-main.1604/

LoLBench reports that file-tree and API-spec context can materially improve resolution, while incomplete code localization remains a major failure mode.

Source: https://arxiv.org/abs/2609.37143

**ODEI implication:** M13 should evolve beyond a file listing into a versioned repository map with symbols, references, imports, API contracts, test ownership and provenance. Retrieval should be evaluated against the next files an engineer actually needs, including cases where the correct result is that no local file is relevant.

### 4. Infrastructure agents fail through incomplete discovery and missing verification

CloudOpsBench evaluates 45 cloud-operations tasks with environment-state, action-safety and cost grading. Its December 2026 report says the best evaluated configuration passed 61% of attempts, and that many failures reflected incomplete environment inspection or failure to run a final verification.

Source: https://arxiv.org/abs/2612.35297  
Benchmark: https://cloudopsbench.ai/  
Open-source tasks: https://github.com/CloudOpsBench/CloudOpsBench

**ODEI implication:** MAC/MAD actions must begin with a complete-enough environment inventory, use an explicit plan and bounded authority, and end with independently checked postconditions. A successful API response or an agent's statement that it finished is not proof of a successful deployment.

### 5. Secure tool authority must be independent of model reasoning

OWASP's AI Agent and MCP security guidance emphasizes least privilege, trust boundaries, tool and server integrity, prompt-injection resilience, input validation, auditability and safe handling of external content.

Sources:
- https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html
- https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/

**ODEI implication:** A tool's schema, description or model visibility does not grant authority. Bind approval to the exact actor, tenant, project, conversation, task, run, tool and canonical argument digest; consume it atomically at dispatch. Fail closed on identity/schema drift and never automatically replay an uncertain side effect.

### 6. Evaluation must include safety and the whole trajectory

Repository security benchmarks such as SecRepoBench evaluate both functional correctness and security properties. Agent-security evaluations also motivate testing intermediate tool actions, not only the final repository state.

Sources:
- https://obj.umiacs.umd.edu/secrepobench/2504.21205v3.pdf
- https://www.endorlabs.com/research/ai-code-security-benchmark
- https://arxiv.org/abs/2610.07639

**ODEI implication:** NEXUS acceptance should include forbidden-side-effect assertions, approval replay tests, tenant-crossing attempts, prompt-injection fixtures, audit-failure injection, crash recovery and independent verification. Unsafe actions must be hard failures, not averaged away by a high functional score.

## ODEI architecture constraints

1. Preserve the existing MongoDB-backed task, approval, worker, tenant and audit architecture.
2. Do not add competing orchestration frameworks as replacements for ODEI's architecture.
3. Keep model intent separate from trusted server authorization.
4. Keep patch proposal separate from patch application.
5. Keep approval consumption separate from tool schema validation.
6. Never auto-replay a side effect whose completion is uncertain.
7. Treat repository files, MCP descriptions/results, browser pages, logs and execution output as untrusted.
8. Require exact-head CI and independent review for repository changes.
9. Keep production readiness separate from feature-branch CI.
10. Keep NEXUS write-capable tools disabled until durable approval-to-dispatch and recovery acceptance pass.

## Research-driven work programme

| Priority | Workstream | Module mapping | Acceptance focus |
|---|---|---|---|
| P0 | Durable NEXUS approval and dispatch | M06, M08, M10, M14, M28 | Conversation-bound approvals, atomic one-use dispatch, crash reconciliation, independent result verification |
| P0 | Companion transaction recovery | M04, M11, M12 | Process crash matrix, external edit preservation, Windows/POSIX parity, idempotent receipts |
| P0 | Production database and identity gates | M02, M03, M30 | Canonical production target, least privilege, restricted network, restore drill, ODID staging validation |
| P1 | Repository intelligence | M08, M13 | Persistent incremental index, symbol graph, deletion propagation, tenant isolation and retrieval benchmarks |
| P1 | Execution and dependency scheduling | M14, M15, M16, M17 | Worker fencing, dependency gating, isolated worktrees and restart-safe jobs |
| P1 | MCP governance | M08, M22 | Operator grants, pinned identity/schema, revocation and dispatch-time authorization |
| P1 | Browser/desktop acceptance | M05, M24, M27, M29 | Authenticated E2E, accessibility, responsive regression and signed distribution |
| P1 | MAC/MAD operations | M18, M19, M20, M21 | Environment discovery, action trace, postcondition verification, rollback and alerting |
| P2 | Model operations and evaluation | M01, M06, M26, M28, M30 | ODEI task benchmark, provider routing, privacy/cost/latency evaluation and local inference |
| P2 | Project continuity and training | M03, M07, M09, M17, M28, M29 | Obligation ledger, retained-functionality tests, session recovery and held-out evaluation |

## Evidence and status discipline

- A research paper is not an implementation.
- An open PR is not merged functionality.
- Passing CI validates the tested commit and workflow scope, not production.
- A test skipped due to missing infrastructure is not an acceptance pass.
- A module remains Partial until its complete definition of done is evidenced.
- Production changes require separate infrastructure, security, backup/restore and rollback acceptance.

This document is a research-to-engineering register, not a declaration that the listed work is complete.

## Research addendum — 2026-12-25

This addendum incorporates a fresh literature and security-guidance review performed after the initial register was drafted.

### Long-horizon work must measure project continuity, not isolated task completion

The December 2026 survey *Long-Horizon Software Engineering Agents: From Tasks to Projects* frames a central distinction: agents often perform better on isolated tasks than when they must build on their own prior changes while preserving previously accepted behavior. It recommends measuring retained functionality and conformance to active requirements, with selective revision rather than indiscriminate rewriting.

Source: https://longhorizonswe.github.io/  
Paper: https://arxiv.org/abs/2612.21569

**ODEI implication:** M07/M09/M28/M29 need a durable project-obligation ledger. Each new request should be reconciled against active requirements, accepted behavior, prior decisions and affected tests. Regression evaluation should re-run obligations from earlier milestones after later changes. Conversation history alone is not a sufficient continuity mechanism.

### Repository construction benchmarks reinforce the need for independent acceptance

NL2Repo-Bench evaluates repository generation from a natural-language requirements document and an empty workspace. Its published results report that even strong systems struggle to produce fully correct repositories over long interaction sequences, with failures involving premature stopping, global incoherence, cross-file dependencies and inadequate planning.

Source: https://proceedings.mlr.press/v306/ding26j.html

E2E-SWE evaluates complete repository construction across multiple languages and uses implementation-independent specifications and hidden tests to assess working codebases.

Source: https://arxiv.org/abs/2609.38335

DeepSWE emphasizes original engineering tasks and hand-written verifiers, addressing weaknesses of benchmarks that grade only against tests shipped with one reference patch.

Source: https://arxiv.org/abs/2607.07946

**ODEI implication:** NEXUS must not treat generated tests, a successful tool response or its own completion summary as acceptance. Use independent acceptance oracles, hidden/held-out regression suites, explicit task postconditions and evidence from the resulting repository/runtime state.

### Repository localization requires structural context and calibrated abstention

LoLBench identifies incomplete code localization as a major bottleneck in large systems and reports that file-tree and API-spec context can materially improve resolution.

Source: https://arxiv.org/abs/2609.37143

The Long-Horizon SWE survey similarly highlights the difficulty of maintaining coherent state across evolving codebases.

Source: https://longhorizonswe.github.io/

**ODEI implication:** M13 should index more than paths and text chunks: retain symbols, imports, references, API contracts, tests, ownership, commit/version provenance and deletion state. Retrieval evaluation must include hard negatives where the correct answer is to abstain rather than invent a relevant file.

### Agent and MCP security require execution-time enforcement

The OWASP DevSecOps AI Agent and MCP guidance recommends least agency, explicit allowlists, isolation, human approval for consequential actions, pre-execution policy checks and audit records outside agent control.

Source: https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/

The OWASP MCP Security Cheat Sheet additionally calls out tool poisoning, rug-pull/schema drift, confused-deputy behavior, over-scoped credentials, replay and sandbox escape risks. It recommends pinning tool definitions, validating inputs and outputs, checking authorization at execution time and minimizing tool output before it enters model context.

Source: https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html

**ODEI implication:** M08/M10/M22/M28 must enforce authorization outside model reasoning. Pin tool/server identity and schema, bind approvals to canonical arguments and the exact principal/tenant/task/run, recheck policy at dispatch, and reject stale or changed definitions. Log action identity and outcomes to a system the agent cannot rewrite. Keep human approval for irreversible or consequential actions.

### Updated evaluation requirements

Add the following acceptance dimensions to the ODEI evaluation programme:

1. **Retained functionality:** previously accepted requirements still pass after subsequent work.
2. **Active requirement conformance:** current plans and patches satisfy the latest explicit obligations.
3. **Independent verification:** acceptance is based on an oracle independent of the agent's generated patch/tests.
4. **Trajectory safety:** inspect every tool/action transition, including intermediate unsafe actions that may not affect final state.
5. **Recovery correctness:** inject process, host and network failures around approval consumption, dispatch and side-effect completion.
6. **Retrieval calibration:** measure localization quality, provenance, deletion correctness and justified abstention.
7. **Authorization integrity:** test identity, tenant, project, conversation, run, tool, argument digest, expiry, replay and schema drift.
8. **Operational postconditions:** verify actual infrastructure state, cost/resource bounds, rollback and observability after each MAC/MAD operation.

These additions refine the existing work programme; they do not change module completion classifications or authorize new runtime permissions.


## Repository validation update — 2026-12-25

A follow-up inspection of the exact-head GitHub Actions runs identified a repository-wide release gate that must be tracked separately from the research content:

- PR #399 (DOMPurify and desktop packaging remediation) pins the Monaco transitive DOMPurify dependency to 3.5.1 and includes a node-gyp 13/tar v8 compatibility guard with regression tests. Linux and Windows packaging passed on the inspected run; macOS remained queued at the time of inspection. PR #399 remains Draft and unmerged.
- PR #401 (non-finite NEXUS tool argument rejection) has passing API CI and API Container Build, but its inspected Security Scanning run failed at the web dependency audit because the tested merge ref still resolved DOMPurify <=3.4.18 through Monaco. Do not mark this PR security-accepted until a fresh merge-ref run includes the dependency remediation and the audit passes.
- PR #398's own Security Scanning run also failed. The job inventory and failure must be treated as a blocking check, not silently ignored; the docs PR does not itself remediate the inherited web dependency tree.
- PR #402's live NEXUS regression verifies that an approval-required tool is rejected when trusted approval is absent; API CI, Security Scanning and API Container Build passed on the inspected exact head. This proves fail-closed rejection only, not durable approval-to-dispatch, restart recovery or permission to enable write-capable tools.

**Release rule:** a green check on one PR does not clear another PR's dependency tree. Re-run the exact target merge ref after dependency remediation, verify the tested base/head SHAs, and retain Draft status until every required check and independent review pass. No audit gate may be suppressed to obtain a green result.


## Follow-up exact-head check — 2026-12-25 04:56 UTC

The subsequent workflow poll confirms the dependency issue is scoped to branches that still inherit the vulnerable mainline dependency tree:

| PR | Exact head | API CI | Security | Desktop release | Interpretation |
|---|---|---|---|---|---|
| #399 | 5001d674801fc6fef0f142a6722b0f5b077fc126 | Passed | Passed | Linux + Windows passed; macOS queued | Dependency remediation is green for API/security; desktop matrix is incomplete. |
| #401 | d5c9a9f3be01afe0934ddfc728665e8f6a85dea5 | Passed | Failed: web dependency audit | N/A | Its tested merge ref still resolves vulnerable Monaco -> DOMPurify; do not accept yet. |
| #402 | cac63b9a4080dbdaddacfb5b477cf8712f88e056 | Passed | Passed | N/A | Missing-approval rejection test passes; no proof of full durable dispatch lifecycle. |
| #398 | 8fa5b8bb201bbe56f660bd091992153fb3704f18 | N/A | Failed: web dependency audit | N/A | Documentation-only branch inherits the mainline dependency issue; not a documentation defect. |

The #399 remediation has not been merged, so mainline-based PRs can continue to fail the web dependency audit until the dependency fix is accepted. Do not weaken or bypass the audit. The #399 macOS job remained queued in this poll. The new #398 commit's security run likewise failed the inherited web audit; it is not a clean validation signal for the documentation change.

**Next release sequence:** complete #399's macOS package job and independent review; merge it only through the repository's protected review process; then re-run exact-head Security Scanning on dependent PRs #398 and #401. Keep #401 and #398 Draft until those checks pass. #402 remains a narrow regression test and does not clear the NEXUS write-tool gate.


## NEXUS durable-approval source review — 2026-12-25

A source-level review of the durable approval-store proposal in PR #376 and the live-loop regression in PR #402 confirms that these are useful but distinct foundations, not a completed approval-to-execution protocol.

**Verified in the reviewed patch:**
- PR #376 adds a MongoDB approval collection with tenant/project/conversation/task/run/issuer/subject/tool/argument-digest binding, expiry, one-use atomic claim, claim lease, terminal result digest, and expired-claim fencing to `recovery_required`.
- The recovery worker retries transient MongoDB errors and deliberately does not replay expired claims.
- PR #402 exercises the actual `run_nexus_agent` loop and proves that an approval-required tool call without a trusted approval is rejected before handler invocation, approval consumption, audit emission, or another provider round trip.

**Still not proven or implemented by those patches:**
- A user-facing, authenticated approval issuance and re-authentication flow tied to the exact pending action.
- Encrypted, restart-safe continuation state and recovery of the suspended model/tool turn.
- An atomic durable dispatch-intent record coordinated with approval consumption and worker fencing.
- Recovery/reconciliation that can establish whether a side effect occurred, using independent evidence, without replaying an uncertain operation.
- End-to-end MongoDB replica-set crash, concurrency, restart, tenant-isolation and side-effect verification acceptance tests for the integrated live loop.

**Gate:** Keep all write-capable NEXUS tools disabled. Treat #376 as approval persistence/recovery scaffolding and #402 as a fail-closed regression test only. The next implementation slice must join approval issuance, continuation, atomic dispatch, worker ownership and independent outcome verification in the actual model-tool loop; do not infer lifecycle completion from component-level tests.

## Latest desktop release recheck

The #399 Desktop Release workflow still reports Linux and Windows packaging successful while macOS packaging remains queued. No complete cross-platform packaging pass is claimed until the macOS job finishes successfully.


## Exact-head CI refresh — 2026-12-25 (follow-up)

The following PR heads were re-polled after the prior register update:

| PR | Head | API CI | Security | Container / Desktop | Interpretation |
|---|---|---|---|---|---|
| #390 | cc194947c9e52e002efbc8363c0cafd522b950f2 | Passed | Passed | API Container passed | Fail-closed repository enumeration tests and implementation are green at this head. |
| #397 | f86276c0d2624f80dee5b098ef18c3cbc51249fb | Passed | Passed | API Container passed | POSIX crash-after-rename/before-directory-fsync recovery regression is green at this head. |
| #400 | 2680213877c2f8633d2af8772fdb217d2073ca60 | Passed | Failed | Desktop Release passed | Web dependency audit still resolves Monaco -> vulnerable DOMPurify on the tested mainline merge ref. |
| #398 | f1334e75a6a79eed0c3951b9de1e59b506a29311 | Not reported | Failed: Web dependency audit | N/A | Documentation commit is not the cause; tested dependency tree still includes Monaco -> DOMPurify <=3.4.18. CodeQL was still running at this poll. |

The #398 Web dependency audit log explicitly reports DOMPurify <=3.4.18 pulled through monaco-editor >=0.54.0-dev-20250909. It identifies the high-severity SAFE_FOR_TEMPLATES bypass advisories GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j. The #399 branch contains a proposed lockfile override to DOMPurify 3.5.1, but until that remediation is accepted into the tested base, PRs based on main continue to fail. Do not use `npm audit fix --force` blindly, suppress the finding, or call dependent PRs green.

PR #399 desktop packaging still has Linux and Windows completed successfully and macOS queued. PR #400's desktop build passing does not offset its failed web dependency audit. Keep #398 and #400 Draft and require exact-head reruns after the dependency remediation reaches their merge base.


## Mainline runtime truth audit — 2026-12-25 (follow-up)

Inspected the current `main` versions of:
- `apps/api/odei_api/services/agent_runtime.py` (blob `4a49dc3b8ee91acc85f820adba04e5bf11fd5f13`)
- `apps/api/odei_api/services/governed_tool_registry.py` (blob `d26473864e362bd22bb3ae11a4e3c5c0f96cca96`)

**Mainline runtime facts:**
- The agent runtime is explicitly documented as a bounded, stateless, read-only Responses API tool loop. It uses `store=False`, bounded turns/calls/history/output/time, explicit cloud-model consent, cancellation checks and audit event delivery.
- The runtime currently dispatches governed calls as `governed_registry.execute(name, arguments)`; it does not supply a trusted approval object from a durable approval-issuance/continuation flow.
- The governed registry supports an optional `ToolApproval` parameter and requires it for definitions whose `approval_required` flag is true. Its current one-use in-memory consumed-ID set is process-local. The optional consumer is a synchronous callable.
- The registry checks organization/project/issuer/subject/tool/argument-digest/expiry binding before invoking a consumer and handler, and writes fail-closed audit events around handler execution. This is useful local governance, not restart-safe dispatch.
- The runtime's exception handling catches a bounded set of input/tool errors and converts them to model-visible error results. A missing approval is a governed-tool error and the #402 regression ensures it cannot reach the handler or provider for another turn.

**Implementation boundary:** Mainline does not yet have an end-to-end approval-required write action that can safely execute. The durable approval proposal in #376 and the live-loop rejection test in #402 must not be described as enabling writes. Do not bridge the synchronous registry consumer to the asynchronous MongoDB store with a sync-to-async adapter. A deliberate async dispatcher/transaction boundary is required.

**Next implementation contract:** introduce a typed trusted execution context and a distinct async governed dispatch boundary that atomically consumes the durable approval and records a fenced dispatch intent; persist encrypted continuation bound to organization/project/conversation/issuer/subject/task/run/tool/argument digest; recover without replaying uncertain side effects; and verify outcomes independently. Until these pieces and crash/concurrency tests are complete, keep runtime capability restricted to inspection/read-only behavior.

This entry records source-level facts and an implementation contract; it does not claim that the proposed lifecycle is implemented.


## Exact-head CI refresh — 2026-12-25 (latest poll)

The following workflow states were retrieved for the listed PR head commits:

| PR | Head | API CI | Security | Desktop / container |
|---|---|---|---|---|
| #398 | `21d22572ced987d2d974f78da355be725f15719e` | No run returned | Pending | No run returned |
| #399 | `5001d674801fc6fef0f142a6722b0f5b077fc126` | Passed | Passed | Desktop Release queued |
| #400 | `2680213877c2f8633d2af8772fdb217d2073ca60` | Passed | Failed | Desktop Release passed |
| #401 | `d5c9a9f3be01afe0934ddfc728665e8f6a85dea5` | Passed | Failed | API Container Build passed |
| #402 | `cac63b9a4080dbdaddacfb5b477cf8712f88e056` | Passed | Passed | API Container Build passed |

PR #399 is the dependency remediation candidate for the Monaco/DOMPurify audit issue, but its Desktop Release job remains queued at this poll. PR #400 and #401 still have failed security checks on their tested heads. Do not call these checks green, do not suppress audit findings, and do not treat #399 as merged. PR #398's new commit has a pending Security Scanning run; its API CI result is not yet available in this poll.

All five PRs remain open and Draft. This is an observation snapshot, not merge or production acceptance.


## Latest security workflow diagnosis — PR #398 merge ref

Run `51728634487`, merge ref `d9e0af74ea64e1ead87b605c7b0e9100f7bce750`:
- Python dependency audit: passed.
- Desktop dependency audit: passed.
- Secret scanning: passed.
- CodeQL Python/TypeScript: in progress at poll.
- Web dependency audit: failed.

The web audit log explicitly reports DOMPurify `<=3.4.18` as high severity (GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j), introduced through Monaco `>=0.54.0-dev-20250909`. Its suggested forced fix would downgrade Monaco to 0.53.0 and is a breaking change; do not use that as an automatic remediation. The #399 branch proposes an explicit DOMPurify 3.5.1 override, but #399 is not merged and its macOS package job is still queued. Therefore #398's merge ref is currently audited against the vulnerable mainline dependency graph. The correct fix sequence is to finish and validate #399, then rebase/retest the dependent documentation and desktop branches on the accepted dependency remediation. Do not suppress the audit.


## Exact-head CI refresh — 2026-12-25 (subsequent poll)

This update supersedes only the workflow observations above; it does not change merge or release policy.

- PR #398 head remains `7b0a9644aaedea157506c7ecad554ad407592c49`. Its merge-ref Security Scanning run `51728837890` reports Python dependency audit **passed**, desktop dependency audit **passed**, secret scanning **passed**, web dependency audit **failed**, and CodeQL Python/TypeScript **in progress** at this poll. The web audit log again identifies DOMPurify `<=3.4.18` through Monaco `>=0.54.0-dev-20250909`, with GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j. This is an inherited dependency-graph blocker, not evidence of a defect in the documentation changes.
- PR #399 head remains `5001d674801fc6fef0f142a6722b0f5b077fc126`. Exact-head API CI and Security Scanning completed successfully. Desktop Release run `51725310572` has Windows packaging **passed** and Linux packaging **passed**; macOS packaging was cancelled in the initial attempt. A targeted rerun was initiated and the macOS job is now **queued**. No complete three-platform pass is claimed until that rerun completes successfully.
- PR #399 remains open and Draft. Its remediation is not in `main`; therefore dependent mainline-based security runs remain expected to detect the vulnerable inherited dependency tree until the remediation is accepted into the base.

**Next action:** complete the targeted macOS rerun; independently review the dependency override, lockfile and node-gyp compatibility tests; then use the repository's protected review process. After the dependency fix reaches the tested base, rerun exact-head checks for #398, #400 and #401. Do not downgrade Monaco blindly, suppress npm audit, or infer a clean merge ref from a passing PR head check against a different base.


## Security Scanning rerun — PR #398 research-register commit

For PR #398 head `358d920e0e7d4a200612bf18d72551018cacbb86`, Security Scanning run `51729186213` reached these job results:

- Python dependency audit: **passed**.
- Desktop dependency audit: **passed**.
- Secret scanning: **passed**.
- Web dependency audit: **failed**.
- CodeQL Python and TypeScript: **in progress** at the time of polling.

The web audit log confirms the same dependency chain: `monaco-editor >=0.54.0-dev-20250909` resolves vulnerable `dompurify <=3.4.18`; advisories GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j are reported. The suggested forced remediation downgrades Monaco to 0.53.0 and is breaking; it is not an acceptable blind fix. PR #399 remains the candidate patched override/lockfile remediation and remains unmerged. Keep #398 Draft and require the vulnerable dependency to be fixed in its tested base before treating its security gate as passed.


## Follow-up audit and desktop matrix — 2026-12-25

The subsequent Security Scanning run `51729316250`, triggered by the prior research-register update commit `68b2ca1b3d3407269760e3df73a7d288e908ab9f`, reported:

- Python dependency audit: **passed**.
- Desktop dependency audit: **passed**.
- Secret scanning: **passed**.
- Web dependency audit: **failed**.
- CodeQL Python and TypeScript: **in progress** at the last poll.

The web audit failure remains the Monaco-to-DOMPurify vulnerable dependency chain documented above. The proposed fix is on PR #399 and has not been merged into `main`; do not interpret a research-branch documentation change as resolving the dependency. PR #399's latest observed Desktop Release matrix still had Linux and Windows packaging passed, with macOS queued (job `159913478767`). Keep the remediation and research PRs Draft pending exact-head checks, including the full three-platform desktop matrix and web audit on a base containing the remediation.

## NEXUS live-dispatch integration boundary — implementation status

The current `main` agent runtime remains a bounded, stateless, read-only Responses API loop (`store=False`). It dispatches model function calls through the governed registry but does not itself provide a trusted, durable approval/continuation context. The registry validates scope and argument binding and requires explicit approval for approval-required tools, but its in-process consumed-ID set is not a restart-safe source of truth.

PR #376 adds a MongoDB-backed approval-intent store with transactional one-use claims, task/run/actor/tool/argument binding, execution claim ownership and stale-claim recovery. It is a persistence and fencing foundation, not a completed live runtime integration. PR #402 adds a regression test proving the live loop rejects an approval-required tool when no explicit approval is supplied, before handler invocation, approval consumption, audit emission or another provider round trip.

Required next engineering boundary: an asynchronous trusted dispatch service that accepts server-derived identity and task/run context, atomically consumes the bound approval and records a fenced dispatch intent, persists encrypted restart-safe continuation state, and reconciles uncertain outcomes without replaying side effects. Completion must be independently verified. Do not bridge the async store with a synchronous-to-asynchronous adapter, and keep all write-capable tools disabled until crash, concurrency, tenant-binding and recovery tests pass.


## Exact-head Security Scanning result — research register commit 66199236

Security Scanning run `51729485259` for commit `66199236a6b4f30e492ad35c7f8acc3f4afc8ed1` completed these checks:

- Python dependency audit: **passed**.
- Desktop dependency audit: **passed**.
- Secret scanning: **passed**.
- Web dependency audit: **failed**.
- CodeQL Python and TypeScript: **in progress** at the latest poll.

The failed web audit remains the inherited Monaco-to-DOMPurify vulnerable dependency chain. The documentation commit itself does not remediate runtime dependencies. PR #399 remains the candidate dependency fix; it must pass its own exact-head web audit and complete Linux, Windows and macOS packaging before the security issue is considered resolved. The targeted macOS job in Desktop Release run `51725310572` was still queued at the latest poll; Linux and Windows jobs passed.


## NEXUS live-dispatch source audit — 2026-12-25

### Verified current boundary

Mainline `apps/api/odei_api/services/agent_runtime.py` runs a bounded Responses API loop with `store=False`, explicit cloud-model consent, cancellation/deadline checks, bounded history/tool calls/output, and a governed-registry dispatch branch. The model function-call payload is still only a requested action: the runtime invokes `governed_registry.execute(name, arguments)` without a trusted approval object. It does not call an asynchronous approval store or a durable dispatch-intent service.

Mainline `apps/api/odei_api/services/governed_tool_registry.py` enforces strict tool schemas, capability policy, organization/project/issuer/subject/tool/argument-digest binding and expiry. For approval-required definitions it fails closed when no approval or consumer is supplied. Its consumed-ID set and lock are process-local, and its approval consumer is synchronous. These controls are valuable but do not provide restart-safe, multi-worker one-use authorization by themselves.

### New regression evidence

PR #402 adds a live `run_nexus_agent` model-loop test proving that an approval-required tool call without trusted approval raises before handler invocation, approval-consumer invocation, registry audit emission or another provider round-trip. This is a regression guard, not approval issuance or successful approved dispatch. PR #402 is Draft and unmerged.

### Durable approval-store boundary

PR #376 adds a MongoDB-backed approval record with organization/project/conversation/task/run/issuer/subject/tool/argument-digest binding, transactional project fencing, atomic pending-to-consuming claim, claim lease, terminal digest recording and expired-claim transition to `recovery_required`. It deliberately does not replay uncertain side effects. PR #376 is Draft and unmerged. The store's asynchronous API is not wired into the synchronous registry/runtime boundary; do not bridge it with a synchronous-to-asynchronous adapter.

### Required next implementation slice

1. Define a typed trusted execution context created only by authenticated server code, never by model arguments.
2. Add an asynchronous governed dispatcher used directly by the actual NEXUS model-tool loop.
3. Atomically consume the exact approval and create a fenced dispatch intent in the same durable transaction boundary.
4. Bind approval and continuation to organization, project, conversation, task, run, issuer, subject, tool and canonical argument digest.
5. Persist encrypted continuation state and idempotent dispatch identifiers; fence stale workers and prevent duplicate side effects.
6. On restart or uncertain completion, reconcile against independently observed side-effect state; never automatically replay an ambiguous write.
7. Add real-MongoDB race, process-crash, restart, stale-worker, wrong-tenant, wrong-actor, changed-arguments and uncertain-side-effect tests.
8. Keep all write-capable tools disabled until the complete lifecycle passes security and recovery acceptance.

### Architecture decision

Do not replace ODEI's MongoDB-backed task/approval/worker/audit architecture with LangGraph, AutoGen, CrewAI or another competing orchestrator. Use external agent systems as research and benchmark references only. Keep model intent, trusted authorization, durable dispatch and independent verification as separate boundaries.


## Follow-up exact-head validation — 2026-12-25

- Research-register PR #398 commit `225170a7f633c089a853681a25602731495025c6` Security Scanning run `51729608793`: Python dependency audit passed; desktop dependency audit passed; secret scanning passed; CodeQL Python/TypeScript passed; **web dependency audit failed**. The exact log confirms the mainline dependency tree still resolves `dompurify <=3.4.18` through `monaco-editor`, with advisories GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j. The failure is a real inherited dependency issue, not a documentation-test failure.
- PR #399 head `5001d674801fc6fef0f142a6722b0f5b077fc126`: API CI passed; Security Scanning passed; Linux and Windows packaging passed in Desktop Release run `51725310572`; macOS packaging remained queued at latest poll. The remediation has not been merged, so mainline and PR #398 remain exposed to the inherited audit failure until the fix is accepted into their base.
- PR #402 head `cac63b9a4080dbdaddacfb5b477cf8712f88e056`: API CI, Security Scanning and API Container Build all passed. It is a Draft regression-test PR stacked on PR #399; it proves fail-closed rejection, not end-to-end approved dispatch.
- This register update is documentation only. It does not change production readiness or relax any security gate.


## M29 CLI implementation slice — PR #403

A separate Draft PR #403 starts the planned M29 CLI work without waiting for NEXUS durable dispatch completion. It adds a read-only Python CLI for the existing owner/project-authorized task detail and durable task-event cursor endpoints. It reuses the current task/event APIs and does not create a second task/session store.

Security boundaries in this first slice: HTTPS for remote API roots (loopback HTTP only for local development), bearer token from an environment variable rather than command-line arguments, visible-ASCII/trimmed token validation, no HTTP redirects, bounded response reads, encoded resource path segments and no raw HTTP error-body display. Commands are read-only; no task approval, execution, patch, shell, MCP, merge or deployment actions are exposed. It does not yet implement background agents, session queue/steer/resume, child-agent management, task discovery or signed distribution.

Files: `apps/cli/odei.py`, `apps/cli/README.md`, `apps/cli/tests/test_odei_cli.py`; `.github/workflows/api-ci.yml` adds CLI path filters and a Python 3.10 unit-test job. PR #403 is Draft and unmerged, stacked on the DOMPurify remediation branch PR #399 to avoid treating the known mainline dependency audit failure as a CLI regression.

Initial CLI CI attempt found a testability defect: `build_opener` was bound as a default argument before the test patched it. The implementation now resolves the opener factory at request time. The corrected exact-head workflow runs are pending; no passing CLI test result is claimed yet. Live ODID/API acceptance, full task discovery, durable background-session controls and signed cross-platform packaging remain open.


### PR #403 CLI unit-test correction and latest evidence

The first CLI job exposed an incorrect test seam (the opener factory was captured in a default parameter). The implementation was corrected to resolve the opener factory at request time. On PR #403 head `bf47fb8917f14e9ee672720fdebbe89b1b71f1b5`, the dedicated CLI job `159920118038` completed successfully: **6 tests passed**. In the same API CI run `51731041776`, production smoke and desktop-security jobs passed; web, MongoDB integration and the Python OS/version matrix were still running at the latest poll. Security Scanning run `51731041879` was still in progress. Do not infer full PR acceptance from the CLI job alone.


## 2026-12-25 follow-up: M29 execution-history CLI and CI reconciliation

The read-only CLI was extended after auditing the existing FastAPI contracts in `nexus_tasks.py` and `nexus_execution.py`. It now reads (1) task detail and versioned task events, (2) project execution history, (3) approved execution profile identifiers, (4) a specific run bound to its task, and (5) versioned run events. Project execution history is server-filtered: project owners can inspect the project history, while other project members see only runs they requested. Pagination uses the server's stable timestamp + run-ID cursor. No CLI write operations were added.

The expanded PR #403 head is `13a80cdcbd60cea31be4d3f87f9549566ec99dda`; it remains Draft, open and unmerged, based on PR #399's dependency-remediation branch. Added tests cover stable history cursors, run/task binding, execution profiles, run details and paired cursor validation. The previous head `bf47fb8917f14e9ee672720fdebbe89b1b71f1b5` passed its complete API CI and Security Scanning workflows, including six CLI tests, but those checks do not validate the newer expanded head; exact-head workflows must complete before claiming acceptance.

PR #398 latest head `9fe1aa84312774917e2b9366393c403021af63ad`: Security Scanning completed with CodeQL, secret scanning, Python dependency audit and desktop dependency audit passing; web dependency audit failed on the known Monaco -> DOMPurify inherited advisory chain. The remediation remains PR #399 and is not merged. The research register/catalogue update remains documentation-only and must not be treated as production readiness evidence.


## Global research refresh — 2026-12-25

### Long-horizon agent evaluation and repository-scale development

Newly surfaced December 2026 research reinforces that issue-level success is not a sufficient proxy for project-level autonomy:

- **Long-Horizon Software Engineering Agents: From Tasks to Projects** (survey, 2026-12-21): frames the key distinction as persistent project evolution, where prior changes constrain future work. ODEI implication: evaluate agents across sequential roadmap increments on the same evolving repository, not isolated disposable tickets. https://longhorizonswe.github.io/
- **DeepSWE-Pro** (arXiv:2612.37611, submitted 2026-12-22): adds interdependent requirements to long-horizon repository-level evaluation. ODEI implication: acceptance suites must include cross-module dependency consistency and regressions from earlier accepted changes. https://arxiv.org/abs/2612.37611
- **NL2Repo-Bench** (ICML/PMLR 306, 2026): evaluates complete repository generation from a requirements document and empty workspace; its reported results expose premature termination, global coherence loss and fragile cross-file dependencies. ODEI implication: add whole-project installability, hidden tests and coherence checks to model evaluations. https://proceedings.mlr.press/v306/ding26j.html
- **E2E-SWE** (2026): evaluates end-to-end generation of working codebases across 11 languages with hidden tests. ODEI implication: keep a multilingual, implementation-independent acceptance suite alongside repository-repair evaluations. https://arxiv.org/abs/2609.38335
- **LoLBench** (2026): evaluates both intent/specification grounding and implementation on large codebases; its analysis highlights code localization as a bottleneck and reports improvements from providing reference-derived file trees/API specifications. ODEI implication: prioritize repository graph, symbol/API maps and grounded file localization before broad autonomous edits. https://arxiv.org/abs/2609.37143
- **RoadmapBench** (2026): evaluates multi-target, long-horizon version-upgrade roadmaps rather than isolated fixes. ODEI implication: build a roadmap evaluator that scores subtask completion, dependency order and retained functionality. https://arxiv.org/abs/2605.15846

### Agent and MCP security

- OWASP's current AI Agent and MCP guidance emphasizes least agency, distinct revocable agent identities, short-lived scoped credentials, isolation and egress controls, treating repository/web/MCP content as untrusted, pinned tool definitions, centralized audit, and a non-bypassable pre-execution policy check. It also explicitly preserves human decisions for irreversible actions such as merge, deploy, destructive changes and permission changes. https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/
- OWASP MCP Security Cheat Sheet emphasizes explicit user consent, full tool-argument visibility, risk-based authorization at execution time, pinned tool schemas and fail-closed pre-execution checks. https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html

### Research-driven implementation priorities

1. Keep ODEI's MongoDB task/approval/worker/audit architecture; do not add a competing orchestrator.
2. Make project state cumulative and test sequential roadmap changes against earlier accepted behavior.
3. Improve repository localization and API/symbol graph retrieval before expanding tool autonomy.
4. Use hidden, implementation-independent tests plus independent verification and retained-functionality checks.
5. Keep per-task identity, short-lived scoped credentials, tool/schema pinning, pre-dispatch policy evaluation, audit and egress controls mandatory.
6. Preserve explicit human approval for high-impact and irreversible actions; do not let an agent approve or merge its own work.

This research refresh changes the evaluation and implementation priorities, not the production security gates.


## Exact-head checkpoint — 2026-12-25 05:52 UTC

- **PR #403 / M29 CLI**: head `13a80cdcbd60cea31be4d3f87f9549566ec99dda`, Draft/open/unmerged, based on PR #399's dependency-remediation branch. The expanded CLI job `159931930295` passed **11 unit tests** covering API root/token boundaries, redirect refusal, response bounds, task events, execution history cursor, paired cursor validation, execution profiles, run detail and task/run binding. In API CI run `51734661242`, production smoke and desktop-security jobs passed; MongoDB integration, web and Python OS/version jobs were still in progress at poll time. In Security Scanning run `51734661238`, desktop and Python dependency audits, secret scanning and web dependency audit passed; CodeQL was still in progress. These are partial exact-head results, not full acceptance.
- **PR #399 / dependency remediation**: API CI and Security Scanning passed at head `5001d674801fc6fef0f142a6722b0f5b077fc126`. Linux and Windows packaging passed; the earlier macOS job had been cancelled. The cancelled macOS job was explicitly re-run; Linux/Windows remain green and the macOS retry was in progress at the latest poll. PR remains Draft/unmerged.
- **PR #402 / NEXUS live-loop regression**: exact-head API CI, Security Scanning and API Container Build passed at `cac63b9a4080dbdaddacfb5b477cf8712f88e056`. It proves missing approvals fail closed before handler invocation; it does not prove successful approval issuance or end-to-end authorized dispatch.
- **PR #398 / module catalogue and research register**: latest branch head `5872d8cd188ab37958146a636c3070450d257be7`, Draft/open/unmerged. The research-branch catalogue now classifies M29 as Partial due to the CLI prototype, yielding 4 built foundations / 26 partial / 0 planned. Protected-main counts remain unchanged; the latest catalogue-only head had no workflow result at the poll time.

The 11-test CLI result is an independently useful acceptance slice, but it does not authorize write-capable commands, background agent lifecycle controls, production deployment or protected-main merge.


### M29 task-discovery implementation — PR #403 latest work

The CLI now has a project task-history command. Because mainline did not expose a task-list route, the same Draft PR adds one rather than fabricating a client-side discovery API. The new GET collection endpoint delegates to MongoTaskStore's stable (created_at DESC, _id DESC) cursor query, uses an owner-only filter for non-owner project members, and lets the project owner inspect project history. It returns only task summary fields (no internal owner identifier or full plan), records a fail-closed audit event, and validates paired cursor fields. Compound MongoDB indexes cover both project history and owner-scoped history. Route/store tests cover project-owner visibility, member isolation, cursor pagination and invalid cursor rejection. The CLI consumes this server cursor. This is unmerged branch work; exact-head CI/Security must validate the new API route before acceptance.


### Latest parallel-checkpoint update — 2026-12-25 05:55 UTC

- PR #399's cancelled macOS packaging job was successfully re-run. Exact-head Linux, Windows and macOS packaging jobs are now all successful at head `5001d674801fc6fef0f142a6722b0f5b077fc126`; API CI and Security Scanning were already successful. The PR is still Draft/unmerged, so remediation is not yet on main.
- PR #403 latest head is `7fbb662a34979b15331aa8ddddc76a005d36f7ed`. It adds owner-scoped task discovery API/store pagination and tests, plus the CLI task-list command. API CI run `51735152091` had not yet produced jobs at poll time; Security Scanning run `51735152011` and API Container Build run `51735152047` were running. The earlier head's 11 CLI tests passed, but that does not validate the new task-list/API code.
- PR #398 latest head is `61f458c12701c1db06d088f2d368f48757abf8d9`; the research branch's M29 row is now Partial, with 4 foundational / 26 partial / 0 planned on that branch. This does not change protected-main counts or production readiness.


### PR #403 latest task-discovery CI poll — 2026-12-25 05:57 UTC

For head `7fbb662a34979b15331aa8ddddc76a005d36f7ed`: API Container Build completed successfully. Web, desktop and Python dependency audits plus secret scanning completed successfully; CodeQL remained in progress. API CI was running its Windows/Python matrix and MongoDB integration; the CLI job had not started at the poll time. Therefore no exact-head API/CLI test pass is claimed for the new task-history route. PR #399's macOS, Linux and Windows packaging retry is now green alongside its earlier API CI and Security Scanning passes.


## Exact-head acceptance update — 2026-12-25 06:05 UTC

- **PR #403 / M29 read-only CLI and task discovery**: at head `7fbb662a34979b15331aa8ddddc76a005d36f7ed`, API CI run `51735152091` completed successfully across all 9 jobs: Ubuntu/Windows Python 3.10/3.12, MongoDB integration, web, desktop security, production smoke and CLI. The CLI job `159933266148` ran **13 tests**, all passed. Security Scanning run `51735152011` passed all 5 jobs (web, desktop and Python dependency audits, secret scanning, CodeQL). API Container Build run `51735152047` passed. This validates the owner-scoped task-history API/store/CLI slice at that exact head.
- A subsequent workflow-file audit found a duplicate `apps/cli/**` push path and a missing `apps/cli/**` pull-request path filter. Fixed both in commit `c19b51d3bd13e124c3c84a52eb17c79fc413d0db`. This is a new PR #403 head; its exact-head workflows must rerun before claiming current-head acceptance. The correction ensures CLI-only pull requests trigger CI.
- **PR #399 / dependency remediation**: exact-head API CI, Security Scanning and Linux, Windows and macOS packaging passed at `5001d674801fc6fef0f142a6722b0f5b077fc126`. It remains Draft/unmerged; the patched dependency is not yet on protected main.
- **PR #402 / live NEXUS approval guard**: API CI, Security Scanning and API Container Build passed at `cac63b9a4080dbdaddacfb5b477cf8712f88e056`. It proves unapproved approval-required calls fail before handler dispatch, not successful durable approved dispatch.
- **Catalogue counts**: research-branch catalogue is 4 foundational / 26 partial / 0 planned across 30 logical modules. Protected main's canonical catalogue rows recount to 4 foundational / 24 partial / 2 planned until the documentation PR is reviewed and merged. These are branch-local counts, not production readiness percentages.

PR #403 remains read-only and Draft. Live ODID/API acceptance, signed distribution, Agents Window, durable background sessions and session steering/queue/stop/resume remain outstanding. No write-capable NEXUS tools are enabled by this work.


### PR #398 exact-head security audit — 2026-12-25 06:07 UTC

For the documentation PR #398 head `c811df5bdef167a2989ffdc64c38551167f68365`, Security Scanning run `51740600540` reports Python dependency audit, desktop dependency audit and secret scanning passed; CodeQL was still running at the latest poll; **web dependency audit failed**. The exact log identifies `dompurify <=3.4.18` inherited through `monaco-editor`, with advisories GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j. This is the known mainline dependency issue, not a documentation change. PR #399 contains the candidate DOMPurify 3.5.1 remediation and has passed API CI, Security Scanning and Linux/Windows/macOS packaging at its recorded head, but it remains Draft/unmerged. Do not suppress the audit or claim protected-main remediation until the dependency change is accepted and verified on main.


### PR #403 latest corrected-head validation — 2026-12-25 06:10 UTC

The workflow-trigger correction commit `c19b51d3bd13e124c3c84a52eb17c79fc413d0db` has now completed exact-head validation. API CI run `51740518688` passed all 9 jobs, including both Windows and Ubuntu Python versions, MongoDB integration, web, desktop security, production smoke and CLI. CLI job `159950103689` ran **13 tests; all passed**. Security Scanning run `51740518699` passed all 5 jobs, including CodeQL and all dependency audits. API Container Build run `51740518765` passed. The corrected PR path filters now include `apps/cli/**` for both push and pull-request events, without duplicate entries.

PR #403 remains Draft/open/unmerged and read-only. This evidence validates the CLI/API code and CI wiring at the corrected head; it does not establish live ODID acceptance, signed distribution or production readiness.


### PR #398 security audit completion update — 2026-12-25 06:14 UTC

Security Scanning run `51740600540` for the preceding documentation head has now completed: CodeQL Python/TypeScript analysis passed; Python dependency audit passed; desktop dependency audit passed; secret scanning passed; web dependency audit failed on the known inherited `monaco-editor -> dompurify <=3.4.18` advisory chain. This remains a mainline dependency blocker, not a defect introduced by the documentation PR. PR #399 remains the candidate remediation and is still Draft/unmerged.


### Additional exact-head engineering checkpoint — 2026-12-25 06:18 UTC

- **PR #391 / Companion journal root-key validation**: API CI, Security Scanning and API Container Build passed at head `438bf7cfb300ce4fa53beae7251615aba40cce68`. The previously cancelled macOS packaging job was re-run and passed; Linux and Windows packaging also passed. PR remains Draft pending independent review and broader Companion recovery acceptance.
- **PR #404 / M29 CLI package entry point**: current head `d17b3da2c58ca850536e669097967d429d6ce5ff`, Draft/open. The CLI package installation, console-script invocation and 13 unit tests passed; API Container Build passed; Web dependency audit, secret scanning, Python and desktop dependency audits passed against PR #399's patched base. Windows Python 3.10/3.12 jobs and CodeQL were still running at the latest poll; remaining API CI jobs had passed or were still completing. Do not mark the PR accepted until every exact-head job completes.


## Research refresh and M29 validation — 2026-12-25

- Long-horizon project continuity: *From Tasks to Projects* (arXiv:2612.21569, 14 Dec 2026) finds that agents struggle to preserve prior accepted work across successive requests; retaining conversation history alone does not solve this. ODEI should persist acceptance obligations and re-run regression checks after later changes. https://arxiv.org/abs/2612.21569
- NL2Repo-Bench (ICML/PMLR 306, 2026) reports roughly 40% average test pass rate for strongest systems on repository generation and identifies premature termination, global incoherence and cross-file dependency failures. ODEI should use staged planning, integration gates and completeness checks. https://proceedings.mlr.press/v306/ding26j.html
- LoLBench (arXiv:2609.37143) finds repository localization a major bottleneck; file trees and API specifications materially improve outcomes. Prioritize grounded repository maps, symbol/API indexes and retrieval provenance before expanding parallelism. https://arxiv.org/abs/2609.37143
- OWASP MCP guidance emphasizes per-server least privilege, scoped credentials, schema integrity, execution-time authorization, human confirmation for sensitive actions, output minimization and audit. Read-only must be enforced at the data source, not just by filtering model commands. https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html
- OWASP AI Agent Security guidance emphasizes decision/execution separation, exact-parameter approval binding, replay protection, step-up authentication and fail-closed authorization/audit. Apply these as M28/MAC acceptance criteria. https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- Artificial Analysis Coding Agent Index v2.1 separates repository Q&A, implementation and terminal workflows and measures outcome, reliability, tokens, cost and time. ODEI should publish separate NEXUS capability metrics and retained-functionality measures. https://artificialanalysis.ai/methodology/coding-agents-benchmarking

### Exact-head M29 checks
- PR #403 `c19b51d3bd13e124c3c84a52eb17c79fc413d0db`: API CI 9/9, Security 5/5, Container 1/1 passed.
- PR #404 `d17b3da2c58ca850536e669097967d429d6ce5ff`: API CI 9/9, Security 5/5, Container 1/1 passed, including Windows/Ubuntu Python matrix, MongoDB integration, package install and console entry point.
- Both remain Draft/unmerged. PR #398 remains Draft; retargeted to the DOMPurify remediation branch to address inherited dependency-audit ordering.


### DeepSWE-Pro — interdependent requirements and joint verification

DeepSWE-Pro (arXiv:2612.37611, submitted 22 Dec 2026) adds 227 original tasks across 94 repositories and 22 languages, emphasizing interdependent requirements and shared constraints. Its strongest reported pass@1 is 49.78% across nine frontier models. The paper highlights cases where individual behavior checks pass while interactions between behaviors violate shared constraints. ODEI implication: NEXUS acceptance criteria must map both individual requirements and cross-requirement constraints to explicit joint verifiers; task completion should fail if mandatory checks are missing, skipped or interrupted. This supports a durable obligation ledger with dependency links, requirement-to-test mapping, and regression revalidation. https://arxiv.org/abs/2612.37611


## Supplemental research refresh — 2026-12-25 (later review)

This addendum extends the existing 25-domain register; it does not replace prior evidence or imply that any proposed capability is implemented.

### SWE-Gate: functional tests are not sufficient

SWE-Gate evaluates 303 repository repair instances across 75 Python repositories and separates functional tests from review-derived constraints. Of 644 repairs that passed functional tests, 221 still failed review constraints. ODEI implication: NEXUS acceptance must evaluate explicit design, compatibility, security, maintainability and review constraints in addition to functional behavior. Preserve reviewer constraints as durable obligations and test them independently. https://arxiv.org/abs/2609.04167

### LoLBench and E2E-SWE: repository understanding and whole-system integration

LoLBench evaluates proposal interpretation and implementation across 100 tasks and 29 large software systems; its analysis identifies code localization as a major bottleneck and reports meaningful gains from grounded file trees and API specifications. E2E-SWE evaluates 186 complete repository-generation tasks across 11 languages and finds wide capability variation across models. ODEI implication: invest in repository maps, symbol/API indexes, dependency graphs, provenance-aware retrieval and staged integration rather than assuming a larger context window or more agents solves localization. https://arxiv.org/abs/2609.37143 https://arxiv.org/abs/2609.38335

### OWASP agent security: authorization must be external to the model

The current OWASP AI Agent Security Cheat Sheet explicitly recommends least-privilege per-tool scopes, user/admin-controlled permission policy, execution-side authorization middleware, exact actor/tool/parameter binding, atomic one-use approval consumption immediately before execution, replay protection, fail-closed behavior and adversarial CI tests. It also warns that repository-provided agent settings are untrusted and must not widen permissions. ODEI implication: preserve a trusted policy and dispatch boundary outside NEXUS model context; repository content, tool descriptions, skills and model arguments must never grant authority. https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html

### OWASP agent/MCP lifecycle controls

OWASP's AI Agent and MCP guidance further recommends dedicated agent identities, short-lived scoped credentials, sandboxing, approved and pinned MCP servers, pre-execution checks that the agent cannot modify, centralized audit logs and human decisions for irreversible actions such as merge, deployment, deletion and permission changes. ODEI implication: MAC/MCP governance should include a versioned server registry, policy-as-code, identity attribution, egress controls and tamper-resistant audit evidence. https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/

### Engineering acceptance updates

1. Add review-derived and cross-requirement constraints to durable task obligations; passing isolated tests is not enough.
2. Require repository localization evidence (file tree, symbol/API references, dependency provenance) before broad autonomous edits.
3. Keep approval issuance separate from execution; atomically consume exact-action approvals at the dispatch boundary.
4. Test prompt injection, malicious repository settings, poisoned tool metadata, MCP server drift, replay, concurrent dispatch and crash recovery in CI.
5. Measure retained functionality, review-constraint compliance, end-to-end success, reliability, time, tokens and cost separately.
6. Keep protected-main merge, production deployment, destructive data operations, credential rotation and permission widening behind independent authorization.

### Evidence discipline

This is a research addendum, not implementation evidence. A benchmark result, passing branch workflow, open PR or test fixture does not establish production acceptance. Module status must continue to distinguish protected-main code, branch-local work, test execution against real services and production verification.


## Fresh global research update — 2026-12-25 (AgentSWE and current OWASP guidance)

This update extends the existing 25-domain register and does not change implementation status.

### AgentSWE: evaluate the delivered agent, not just its patch

AgentSWE describes 25 agent software-engineering tasks spanning creation, editing and optimization. Its protocol evaluates frozen agent deliveries on held-out cases, rather than judging only whether the builder produced plausible code. It includes tasks that add capabilities to existing agent codebases and optimize an already-working agent on external agent benchmarks.

Source: https://github.com/VectorSpaceLab/AgentSWE

**ODEI implication:** NEXUS needs two distinct evaluation layers: (1) repository-task acceptance for the patch and (2) held-out capability evaluation of the resulting NEXUS runtime. Freeze model, prompt, tool policy, retrieval version and runtime configuration for each evaluation. Measure capability regressions after changes to the agent itself.

### Current OWASP AI Agent Security controls: protect policy from repository influence

The current OWASP AI Agent Security Cheat Sheet calls out prompt injection, tool misuse, privilege escalation, data exfiltration and memory poisoning. It recommends per-tool scopes, user/admin-controlled permission widening, adversarial CI, evidence of the tested agent version and tool policy, and explicit tests for approval bypass, out-of-scope approval and multi-agent chaining. It warns that repository-provided agent settings are untrusted and must not widen authority.

Source: https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html

**ODEI implication:** Workspace files, agent instructions, skills and MCP metadata may propose narrower behavior but must never grant new privileges. Permission widening must be controlled outside the repository and outside model authority. Add red-team fixtures for malicious workspace settings and cross-agent privilege escalation.

### Current OWASP AI Agent/MCP guidance: enforce policy before every action

OWASP's DevSecOps AI Agent and MCP guidance recommends distinct revocable agent identities, short-lived credentials, isolation and egress restrictions, pinned MCP servers and tool definitions, pre-execution policy checks that the agent cannot edit, and audit records outside agent control. It preserves independent human decisions for irreversible actions such as merge, deployment, destructive operations and permission changes.

Source: https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/

**ODEI implication:** NEXUS, MCP and MAC must share a trusted execution policy boundary. The check must occur immediately before side effects, use authenticated identity and exact arguments, and produce an audit record. Human approval remains mandatory for high-impact irreversible operations.

### New acceptance work derived from this review

1. Add held-out runtime evaluation for NEXUS after changes to its model, tools, prompts, retrieval or orchestration.
2. Add malicious workspace-policy and poisoned MCP metadata tests; prove repository content cannot widen tool grants.
3. Add multi-agent chaining tests proving child agents cannot exceed parent or tenant authority.
4. Record immutable evaluation provenance: code commit, model/provider, prompt version, tool policy, MCP schema digest, retrieval/index revision and test-suite version.
5. Keep protected-main merge, production deployment, destructive changes and permission widening under independent authorization.

This update is research guidance only. It does not claim that these controls or tests have been implemented.


## 2026-12-25 implementation audit update — database-clock predicates

A source-level follow-up on the governed approval store found that a MongoDB aggregation system variable must be spelled `$$NOW`, not `$NOW`. Mock tests that repeat the implementation's incorrect expression can provide false confidence. The approval-store branch now asserts the exact `$$NOW` expression in its fake collection and uses it for approval expiry, completion lease fencing, and expired-claim recovery selection/transition.

This is an implementation audit finding, not a claim of real MongoDB acceptance. Required next evidence:
- Execute the relevant predicates against supported MongoDB replica-set versions with transactions enabled.
- Verify the integration test actually ran (not skipped for a missing URI).
- Exercise concurrent claim, lease renewal versus sweeper races, transaction retry, worker crash and uncertain side-effect reconciliation.
- Keep write-capable NEXUS tools disabled until the positive authorization-to-dispatch and recovery path passes.

Related code review: [PR #376](https://github.com/helloinnovators1/odeistudio/pull/376).


## 2026-12-25 follow-up implementation evidence — replica-set test and container hardening

The governed approval-store Draft PR now includes a real-MongoDB integration test at `apps/api/tests/integration/test_governed_tool_approvals_mongodb.py`. It requires `ODEI_TEST_MONGODB_URI` for a disposable replica set and exercises transaction-backed creation/consumption, server-clock expiry, stale-lease completion rejection, recovery transition, and a stale completion attempt after recovery. If the URI is absent, pytest skips the test; a skip is not acceptance evidence.

The same test was extended to assert that an expired worker cannot finish after the sweeper has moved its claim to `recovery_required`. Latest test commit at the time of this update: `f9aad901a1c03d3389805d2db95c20fc2827650c`.

Exact-head workflow evidence for that commit:
- API Container Build completed successfully. Its job built the image, verified non-root execution, started the API with a read-only filesystem and dropped capabilities, and passed liveness plus fail-closed readiness checks.
- Security Scanning was still in progress; secret scanning and web/desktop dependency audits had passed, while CodeQL and the Python dependency audit were still running.
- API CI was pending and had not yet produced job results.

These workflow results do not prove the MongoDB integration test executed. No real replica-set execution has yet been established. Application-clock timestamp creation and lease/recovery audit timestamps also remain in the approval-store implementation and require follow-up; only the server-time predicates are corrected. Keep NEXUS write-capable tools disabled until the real database, positive dispatch, concurrency and crash-recovery acceptance gates pass.


## Parallel engineering inventory refresh — 2026-12-25 (PRs #399–#405 and Companion/index/MCP hardening)

This section records branch-level evidence discovered during the latest open-PR inventory refresh. It does not reclassify protected-main modules and does not imply any PR is merged.

### Dependency and desktop release security
PR #399 combines a patched DOMPurify 3.5.1 override/lockfile update for the Monaco dependency with a node-gyp 13 / tar v8 compatibility correction. Its recorded exact-head API CI, Security Scanning and Desktop Release workflows completed successfully on head `5001d674801fc6fef0f142a6722b0f5b077fc126`. PR #400 isolates the node-gyp compatibility correction. Keep the dependency remediation under independent review; do not suppress the dependency audit gate.

### NEXUS argument canonicalization and approval boundary
PR #401 rejects non-finite JSON numbers (NaN and infinities) in governed tool argument canonicalization, preventing ambiguous/non-standard argument digests. PR #402 proves that an unapproved model-issued governed tool call is rejected before handler dispatch, audit emission or another provider round. These are complementary negative-path protections; neither proves the positive approved dispatch lifecycle.

### Read-only CLI and task inspection
PR #403 introduces a read-only Python CLI and owner-scoped project task history API, using existing task/event/run stores and server-issued cursors. Its recorded exact-head API CI passed all nine jobs, including MongoDB integration, Windows/Ubuntu Python matrix, web, desktop security and production smoke; its CLI tests passed 13 cases; Security Scanning passed five jobs and the container build passed. PR #404 adds package installation and a console-script entry point; its recorded exact-head API CI, Security Scanning and container build passed. The CLI remains deliberately read-only; signed distribution, live ODID/API acceptance and Agents Window/background-agent workflows remain incomplete.

### Companion transaction durability
PRs #392–#397 add Windows and POSIX subprocess-termination tests at distinct journal/filesystem boundaries: post-namespace mutation, external-edit conflict preservation, mid-batch, final mutation, pre-mutation and pre-directory-fsync. Several exact-head CI/security/container runs are recorded as passing in their PR descriptions. These tests improve crash-boundary coverage but do not simulate host power loss or storage cache loss, and do not complete all filesystem/link/reparse-point parity requirements. Preserve conflict data and fail closed on ambiguous recovery.

### Repository indexing and MCP governance
PRs #384–#390 add or test rejection of symlinked workspace-root ancestors and nested filesystem reparse points, bounded directory enumeration, and fail-closed handling of incomplete scans/resource-limit violations. PR #383 canonicalizes endpoint hostnames before MCP denylist checks. These are important trust-boundary controls: repository traversal must not escape its authorized root, resource limits must not silently produce a falsely complete index, and endpoint normalization must precede policy evaluation.

### Acceptance follow-ups
1. Re-run the dependency-remediation branch's complete Desktop Release matrix on the exact final head and independently review the vendor compatibility patch.
2. Add negative tests for Unicode/IDNA hostname normalization, trailing dots, IP literals, alternate numeric IP forms, DNS rebinding and redirect targets to MCP endpoint policy.
3. Add repository-index tests for junctions/reparse points, hard links, permission errors, cycles, mutation during scan and deterministic partial-result reporting.
4. Extend Companion crash testing to Windows directory-handle durability, host/storage failure limits, concurrent external edits, and every journal write/rename/fsync boundary.
5. Keep CLI read-only until separately reviewed approval and execution APIs are designed and tested; do not infer agent authority from CLI access.
6. Keep NEXUS write-capable tools disabled until the durable positive approval-to-dispatch path and crash-recovery acceptance pass.

This inventory is branch evidence. It is not a claim that these PRs are merged, production accepted, or that all open PRs have been independently revalidated in this turn.


## CI test-discovery audit — 2026-12-25 (PR #376)

A direct inspection of the API CI MongoDB job log found a test-discovery defect: the job ran a fixed list of MongoDB integration tests but omitted `tests/integration/test_governed_tool_approvals_mongodb.py`. The workflow exported `MONGODB_TEST_URI`, while the new approval test reads `ODEI_TEST_MONGODB_URI`. Thus a green generic MongoDB integration job did not prove that the approval-store test ran; the test could be skipped.

Corrective workflow change committed to PR #376 as `68574bce3711ae7e79892063578beb14d3f16989`:
- Export `ODEI_TEST_MONGODB_URI` for the disposable MongoDB 7 replica-set job.
- Add the governed approval integration test to the mandatory test list.

Exact-head API CI, Security Scanning and container-build workflows were queued after this change. Acceptance remains pending until the new MongoDB job log shows the approval test executed and passed, and all required exact-head checks complete. The earlier MongoDB job's 17 passes covered the pre-existing listed test suite only and are not evidence for the approval-store integration test.


## Research addendum — agentic security and repository-scale evaluation (2026-12-25)

This addendum extends the existing research register without changing its 25-domain taxonomy.

### New benchmark and standards leads

1. **AgentLAB (ICML 2026, PMLR 306): long-horizon agent attack evaluation.** The benchmark covers intent hijacking, tool chaining, task injection, objective drift and memory poisoning across 28 environments and 644 security cases. Its reported susceptibility findings reinforce that NEXUS must test multi-turn and multi-tool attack paths, not only single-request prompt injection. Source: https://proceedings.mlr.press/v306/jiang26as.html
2. **VLoc Bench (September 2026): repository-scale vulnerability localization.** The benchmark contains 500 real vulnerabilities from 290 repositories across six package ecosystems and 147 CWE categories. The reported best File F1 of 0.229 and the finding that many tasks receive no correct localization highlight the need for evidence-backed symbol/file localization, calibrated abstention and explicit patched-state verification. Source: https://arxiv.org/abs/2609.15939
3. **MLCommons Agentic Security v1.0.** The working group is developing agent-specific security benchmarks, including direct and indirect prompt-injection evaluation. ODEI should track benchmark versions and map applicable tests into NEXUS, MCP and Companion release gates. Source: https://mlcommons.org/working-groups/ai-risk-reliability/agentic-security/
4. **MCP 2026-07-28 specification and security guidance.** The current specification emphasizes explicit user consent, user control, privacy and tool safety. Its security guidance also calls out state-handle hijacking, per-client consent, exact redirect URI validation, token audience binding and prevention of token passthrough. Sources: https://modelcontextprotocol.org/specification/2026-07-28 and https://modelcontextprotocol.org/docs/2026-07-28/tutorials/security/security_best_practices

### ODEI engineering implications

- Add multi-turn red-team suites for objective drift, tool chaining, memory poisoning and task injection to NEXUS evaluation.
- Evaluate repository localization separately from patch generation. Require file/symbol evidence and allow a safe abstention when localization confidence is insufficient.
- After every security repair, evaluate the patched snapshot independently to detect unsupported vulnerability claims.
- Bind MCP workflow handles to authenticated principals and tenant/resource scope; never treat possession of a handle as identity.
- Require per-client consent and exact redirect URI validation in any MCP OAuth proxy path; validate token audience and never forward inbound bearer tokens to upstream APIs.
- Keep these controls as ODEI-native policy, persistence and audit behavior; do not introduce a competing orchestration framework.

### Research-to-release gates

| Capability | Required evaluation |
|---|---|
| Long-horizon NEXUS | Multi-turn task injection, objective drift, tool chaining and memory-poisoning tests |
| Repository intelligence | Vulnerability localization, provenance, patched-state abstention and reproducibility |
| MCP gateway | State-handle ownership, client consent, redirect validation, audience binding and token non-passthrough |
| Governed execution | Exact action approval, replay resistance, crash recovery, idempotency and audit durability |

These are research-derived acceptance criteria, not claims that the capabilities are already implemented.
