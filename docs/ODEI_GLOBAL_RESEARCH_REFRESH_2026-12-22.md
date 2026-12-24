# ODEI Studio Global Ecosystem Research Refresh — 2026-12-22

## Product thesis

ODEI Studio is an African-built AI-native development operating system (AI-DOS), powered by ODEI AI. Its engineering target is a governed development environment in which NEXUS can understand a repository, plan a change, request authority, execute within constrained infrastructure, verify the result, recover from interruption, and preserve auditable evidence.

The product is not a chat wrapper around a model. It is an integrated software-engineering control plane.

## Research domains and implications

| # | Research domain | What ODEI must build or validate |
|---|---|---|
| 1 | Coding-agent models and harnesses | Evaluate model+harness pairs on ODEI tasks, not model leaderboards alone. |
| 2 | Long-horizon agent loops | Durable task state, bounded turns, checkpointing, cancellation and resumable execution. |
| 3 | Planning and decomposition | Dependency-aware plans, acceptance criteria, explicit blocked states and plan revision. |
| 4 | Agent coordination | Specialist agents under a coordinator; child authority cannot exceed parent authority. |
| 5 | IDE and agent UX | Explorer/editor/terminal/Problems/NEXUS panel with responsive desktop, tablet and mobile behavior. |
| 6 | Repository intelligence | AST/symbol indexing, compiler-resolved references, dependency graphs and incremental invalidation. |
| 7 | Context engineering and RAG | Hybrid retrieval, provenance, reranking, bounded context and recoverable source excerpts. |
| 8 | MCP interoperability | Strict catalogue validation, pinned schemas, operator-owned grants and dispatch-time revalidation. |
| 9 | Tool authorization | Principal, tenant, project, task, run, tool and canonical argument digest binding. |
| 10 | ODID identity | Issuer/audience/scope validation, OIDC/JWKS rotation and downstream identity propagation. |
| 11 | MongoDB durability | Transactions, unique constraints, atomic claims, idempotency, leases and restart recovery. |
| 12 | Execution isolation | OCI/OS isolation, filesystem/network restrictions, resource quotas and short-lived credentials. |
| 13 | Patch lifecycle | Immutable diff proposals, approval, base-hash checks, transactional apply and rollback receipts. |
| 14 | Companion synchronization | Local trust pairing, conflict detection, durable journal and cross-process write fencing. |
| 15 | Parallel execution | Worktree isolation, bounded concurrency, lease fencing and cancellation propagation. |
| 16 | MAC infrastructure control plane | Provider discovery, encrypted credential vault, permission verification, rotation and revocation. |
| 17 | Deployment lifecycle | Immutable environment revisions, approvals, deployment ledger, health gates and rollback verification. |
| 18 | MAD observability | Traces, metrics, audit logs, incident workflows, alert routing and operational SLOs. |
| 19 | Model routing | Provider registry, capability-aware routing, fallback policy, budget controls and latency/cost telemetry. |
| 20 | Model training/evaluation | Isolated training workers, signed job envelopes, checkpoints, eval gates and model registry. |
| 21 | Browser automation | Authenticated browser sessions, scoped permissions, origin policy, trace capture and deterministic QA. |
| 22 | Desktop packaging | Windows/macOS/Linux reproducibility, signing, notarization, update integrity and rollback. |
| 23 | CLI and cloud agents | Durable background runs, explicit local/cloud boundary and secure artifact exchange. |
| 24 | Supply-chain security | Dependency pinning, SBOM, provenance, secret scanning, CodeQL and exact-head CI. |
| 25 | Privacy, governance and release | Explicit data-sharing consent, retention controls, tenant isolation and evidence-backed release gates. |

## Updated research findings

### 1. Harness quality is a first-class engineering discipline

The 2026 empirical harness study finds that context management becomes more valuable as context budgets tighten; rule-based elision followed by summarization is an effective strategy, while planning can improve cost efficiency even where accuracy does not change. ODEI implication: instrument context consumption, make truncation deterministic and test planning/context components independently.

Reference: https://arxiv.org/abs/2609.20804

### 2. Test complete harnesses, not just individual functions

Doc2Harness evaluates long-horizon harness engineering across 328 test cases and reports that even the strongest evaluated system fails a substantial share of cases. Failure clusters around cross-cutting functionality split across modules. ODEI implication: add end-to-end harness tests that assert model requests, filesystem state, process exit codes and command output, plus positive controls against vacuous passes.

Reference: https://arxiv.org/abs/2610.20344

### 3. Repository-scale success requires more than issue fixing

E2E-SWE evaluates complete repositories from scratch across 186 tasks and 11 languages; results show large model variation and substantial headroom. SWE Atlas broadens evaluation to codebase Q&A, test writing and refactoring, not only bug-fix completion. ODEI implication: build a private ODEI benchmark set for architecture Q&A, safe refactoring, tests, migrations, integration and recovery.

References:
- https://arxiv.org/abs/2609.38335
- https://labs.scale.com/papers/sweatlas
- https://github.com/sourcegraph/CodeScaleBench

### 4. Evaluate against the actual target repository and cost envelope

Uber's December 2026 SWE benchmark uses 1,075 tasks derived from merged pull requests in three internal monorepos, measuring correctness and cost across model/effort settings. The reported results emphasize that public leaderboards do not predict performance on a particular organization's codebase. ODEI implication: replay sanitized ODEI PR tasks at pinned base commits, compare pass rate, regression rate, runtime, token use and cost per accepted task.

Reference: https://www.uber.com/us/en/blog/uber-swe-benchmark/

### 5. Tool-connected coding agents expand the attack surface

A November 2026 survey organizes 82 code-agent security studies and highlights attacks spanning tools, memory and software supply chain. ODEI implication: model prompts are not a security boundary; enforce authorization, network policy, filesystem isolation, secret handling and output validation outside the model.

Reference: https://doi.org/10.1016/j.infsof.2026.108288

### 6. MCP and retrieval are useful only with authority and quality controls

CodeScaleBench reports improved retrieval metrics and paired task rewards when code-intelligence MCP tools are available. ODEI implication: measure retrieval precision/recall and downstream task impact; treat remote tool annotations as descriptive metadata, never as local permission grants.

Reference: https://github.com/sourcegraph/CodeScaleBench

### 7. Harness evaluation should be continuous

Thoughtworks' November 2026 Technology Radar recommends assessing harness quality and testing deterministic guardrails with dedicated test suites, including scheduled/nightly evaluation. ODEI implication: add harness regression suites to CI and nightly workflows; report guardrail effectiveness rather than merely listing guardrails.

Reference: https://www.thoughtworks.com/content/dam/thoughtworks/documents/radar/2026/11/tr_technology_radar_vol_35_en.pdf

## ODEI architectural decisions

1. Keep the ODEI MongoDB-backed task, approval and audit architecture; do not add a competing orchestration framework without a demonstrated gap.
2. Separate read-only inspection, proposal creation, approval and side-effect execution into distinct server-enforced capabilities.
3. Approval records must be bound to exact identity, tenant, project, task/run, tool and canonical argument digest.
4. Use atomic cross-process one-use consumption and durable execution claims.
5. Never automatically replay a side effect whose outcome is uncertain after a crash. Move it to reconciliation and verify the external state.
6. Encrypt continuation state; bind it to the same principal, tenant, project and run; reject stale continuation after relevant source/schema drift.
7. Keep execution and training outside public API request workers, in isolated workers with signed job envelopes and resource limits.
8. MCP grants must be operator-owned, tenant/project scoped, revocable and revalidated at dispatch.
9. Treat model output, repository files, tool results, browser content and execution diagnostics as untrusted data.
10. Require independent verification and persisted evidence before a task is marked complete.
11. Use a private ODEI task benchmark built from sanitized repository history and actual user workflows.
12. Apply Google Fonts consistently across all ODEI ecosystem interfaces.

## ODEI-specific acceptance benchmark

For each task, preserve:
- exact base commit and repository snapshot;
- task specification and acceptance tests;
- principal/tenant/project scope;
- model/provider/effort and harness version;
- tool calls, arguments digests and approval references;
- execution environment, resource limits and network policy;
- patch diff, test output and independent verifier result;
- elapsed time, token use and cost;
- recovery behavior under cancellation, worker restart and partial side effects.

Score at least:
- task acceptance/pass rate;
- regression and security failure rate;
- unauthorized-action prevention;
- recovery correctness and duplicate-side-effect rate;
- retrieval precision/recall;
- test quality and maintainability;
- latency, token use and cost per accepted task.

## Current implementation boundary

The 30-module inventory remains 4 built foundations, 24 partial and 2 planned on the current catalogue proposal. Research recommendations do not imply implementation. Open pull requests, passing branch checks and unconfigured production dependencies must be tracked separately from merged and production-accepted capability.

NEXUS write-capable tools remain disabled until durable approval-to-execution integration, encrypted continuation, crash recovery and independent side-effect verification pass security and restart tests.


## Research addendum — 2026-12-23

This addendum incorporates late-2026 work that sharpens ODEI's evaluation and long-horizon architecture. These findings are design inputs, not claims that ODEI has implemented the referenced systems.

### New research signals

1. **Harness engineering is itself a measurable capability.** Doc2Harness evaluates long-horizon harness construction across 328 deterministic cases and reports that even the top evaluated model fails a substantial fraction. Its key implication for ODEI is to test cross-cutting behavior across tool calls, persisted state, filesystem effects, process outcomes and command output—not just whether an agent generated plausible code. Source: https://arxiv.org/abs/2610.20344
2. **Planning, action-space design and context management have different effects.** The 176-setting empirical study finds context management increasingly valuable under tighter context budgets; staged rule-based elision before model summarization can improve efficiency, while planning may save cost for stronger models without necessarily increasing accuracy. ODEI should measure these components independently and preserve recoverable source evidence. Source: https://arxiv.org/abs/2609.20804
3. **Repository-scale generation requires system-level acceptance.** E2E-SWE evaluates 186 complete-repository tasks across 11 languages, with substantial variation among models. ODEI's private benchmark should include project setup, configuration, tests, packaging and executable behavior rather than isolated patch correctness. Source: https://arxiv.org/abs/2609.38335
4. **Long-running context has an operational cost.** CompactionBench analyzes 13.5 million agentic sessions and studies asynchronous progressive compaction. ODEI should measure context-compaction latency, token cost, cache reuse and task quality; compaction must preserve provenance and must not silently discard unresolved approvals or task constraints. Source: https://www.microsoft.com/en-us/research/wp-content/uploads/2026/10/CompactionBench_preprint.pdf
5. **Agent evaluation needs multidimensional reporting.** The Artificial Analysis Coding Agent Index methodology combines repository Q&A, terminal work and implementation tasks while reporting cost, tokens and time. ODEI should publish task success alongside reliability, latency, token/cost consumption and recovery rate. Source: https://artificialanalysis.ai/methodology/coding-agents-benchmarking?v=20261011
6. **Language-specific repository benchmarks matter.** RepoCBench evaluates C repository-level tasks, illustrating why one Python/TypeScript-centric benchmark cannot establish multilingual repository competence. Source: https://doi.org/10.1016/j.eswa.2026.133242
7. **Feature evolution compounds defects.** Multi-stage repository tasks should measure whether agents preserve previous behavior as features evolve. ODEI's internal benchmark should include pass-to-pass regression tests and inherited-defect tracking, not only fail-to-pass fixes. Research index: https://trove.briskstack.com/w/ai?layout=grid&n=90&sort=az&tag=coding-agents&type=paper

### Resulting ODEI design and evaluation decisions

- Create a deterministic ODEI Agent Harness Benchmark with scripted model responses and observable traces: model requests, tool authorization decisions, persisted state transitions, filesystem changes, worker process exit codes, command output and evidence artifacts.
- Evaluate each model+harness configuration across repository Q&A, bug fixes, feature evolution, whole-repository generation, terminal tasks and restart/recovery.
- Track pass@1, regression rate, policy-violation rate, unauthorized-side-effect rate, recovery success, task completion time, token/cost use and human-review rejection rate.
- Add context-budget experiments: staged deterministic elision, provenance-preserving summaries, asynchronous compaction and exact restoration of critical constraints.
- Add multilingual suites (Python, TypeScript/JavaScript, Go, Rust, Java and C as supported by actual indexers) and do not claim a language is supported until indexing, retrieval, references and tests pass.
- Keep approval and authorization state outside compaction summaries. Rehydrate it from trusted durable records; never infer an approval from summarized conversation text.
- Use evolving-feature tasks with pass-to-pass tests to detect regressions that single-issue benchmarks miss.
- Run benchmark tasks in isolated workers with deterministic fixtures and no production credentials or tenant data.

### Research limitations

Preprints and benchmark papers are evidence about their stated experimental settings, not universal rankings. Scores from different benchmarks are not directly comparable unless task distributions, models, harness versions, time budgets and verifier behavior are controlled. ODEI should reproduce a subset of public tasks and build a sanitized private benchmark from its own repository history.



## Research delta — repository-scale and quality-aware agent evaluation (2026-12-23)

A further literature scan adds five evaluation signals that materially affect ODEI's roadmap.

### 1. Whole-repository construction is still a hard problem

- **NL2Repo-Bench (ICML 2026, PMLR 306):** evaluates construction of installable Python repositories from a requirements document and empty workspace. Its reported strongest average test pass rate is 40%, with failures around premature stopping, global coherence, cross-file dependencies and long interaction horizons. https://proceedings.mlr.press/v306/ding26j.html
- **E2E-SWE:** 186 whole-repository tasks across 11 languages; reported pass@1 ranges from 11.7% to 67.7%, emphasizing that model and harness capability varies substantially by language and task. https://arxiv.org/abs/2609.38335
- **RoadmapBench (NeurIPS 2026):** 115 multi-target upgrade tasks across 17 repositories and 5 languages, with a median task touching 51 files. It measures coherent evolution from an earlier repository version rather than isolated issue patches. https://arxiv.org/abs/2605.15846

**ODEI decision:** maintain an evolving-repository benchmark alongside bug-fix tests. Each task must pin a source revision, specification, dependency constraints, test oracle and target revision. Require multi-target acceptance and regression checks across the entire affected module graph.

### 2. Agentic code retrieval needs repository context, not snippet similarity alone

- **CORE-Bench (EMNLP 2026):** evaluates code understanding, issue-to-edit localization and broader context retrieval in concrete repositories. https://aclanthology.org/2026.emnlp-main.1604/
- **CoQuIR (ACL 2026):** quality-aware retrieval across 11 languages, using correctness, efficiency, security and maintainability dimensions; its benchmark includes 42,725 queries and 134,907 code snippets. https://aclanthology.org/2026.acl-long.512/

**ODEI decision:** repository retrieval acceptance must measure not only whether the right file is found, but whether retrieved code is relevant, current, safe and maintainable. Record precision/recall or nDCG, issue-localization accuracy, stale-result rate, provenance correctness and quality-aware ranking. Never label semantic retrieval supported for a language until its parser/indexer and evaluation set are actually available.

### 3. Long-horizon agent evaluation must preserve project history

The 2026 survey *Long-Horizon Software Engineering Agents: From Tasks to Projects* emphasizes that software work accumulates across changes, sessions, external updates and dependencies rather than resetting after each isolated issue. https://longhorizonswe.github.io/

**ODEI decision:** benchmark repeated task sequences against a persistent repository state. Include new feature requests after earlier changes, conflicting external commits, interrupted sessions, handoffs, stale plans, dependency changes and repair regressions. Measure retained correctness and project conformance across a sequence, not just single-task pass@1.

### 4. Updated ODEI benchmark acceptance matrix

For every supported language and agent mode, pin model/provider, harness revision, tools, policy version, task revision, worker image, time/token budget and verifier version. Capture:
- final test pass@1 and repeated-run reliability;
- cross-task regression and feature-evolution conformance;
- issue-to-edit localization and retrieval nDCG/precision/recall;
- provenance correctness and stale-source rate;
- unauthorized side effects and policy violations;
- crash recovery, replay safety, cancellation and handoff correctness;
- latency, token/cost, resource consumption and human-review rejection.

Keep separate leaderboards for repository generation, repository repair, feature evolution, retrieval, security and operational recovery. Scores from unlike task distributions must not be combined into one headline metric.

### 5. Implementation boundary

These studies strengthen the evaluation requirements; they do not mean ODEI has implemented their benchmarks or passed them. The benchmark harness, task corpus, verifiers, multilingual test coverage and longitudinal repository-state runner remain planned engineering work until committed code and exact-head test evidence demonstrate otherwise.


## Research delta — agentic retrieval and runtime security (2026-12-23)

A fresh literature scan adds several findings that should affect ODEI's repository-intelligence and security workstreams.

### Repository-grounded retrieval

- **CORE-Bench (EMNLP 2026):** evaluates code understanding, issue-to-edit localization and broader repository context retrieval. It includes more than 180,000 queries and 106,000 broader-context relevance labels. Its results show that retrieval performance drops materially when moving from snippet matching to agentic repository search. https://aclanthology.org/2026.emnlp-main.1604/
- **CoQuIR (ACL 2026):** evaluates retrieval quality across correctness, efficiency, security and maintainability, using 42,725 queries and 134,907 snippets across 11 languages. Its findings warn that high semantic relevance does not guarantee that retrieved code is safe or maintainable. https://aclanthology.org/2026.acl-long.512/
- **LoLBench (2026):** tests the proposal-to-implementation process across 100 tasks, 29 software systems and five domains. It highlights intent grounding and code localization as important bottlenecks in large software systems. https://arxiv.org/abs/2609.37143
- **DeepSWE (2026):** uses original long-horizon tasks and hand-written verifiers across active repositories to reduce reliance on public merged fixes and overly narrow patch-specific test oracles. https://arxiv.org/abs/2607.07946

**ODEI decision:** retrieval must be evaluated in the actual coding workflow, not only through isolated query/snippet similarity. Test issue-to-edit localization, auxiliary-context recall, false-positive distractors, stale revisions and "no useful local context" decisions. Rank candidate context using provenance and quality signals; do not promote semantically similar but insecure, stale or low-maintainability code.

### Runtime security and autonomous oversight

- **Google DeepMind, A Stateful Neuro-Symbolic Security Oversight Agent (2026-12-16):** describes the risks of autonomous agents operating across files, browsers, package managers, shells and remote deployments. It motivates stateful oversight that reasons over the workflow rather than relying only on repeated user prompts or isolated tool-call checks. https://deepmind.google/documents/63/SecurityOversightAgent.pdf

**ODEI decision:** keep deterministic authorization enforcement outside the model. Add stateful, event-aware policy monitoring over the task lifecycle, but never let a model-generated safety judgement grant authority. The oversight layer should observe identity, scope, tool, arguments, execution environment, network policy, state transitions and verified effects. It should be able to stop or quarantine a run without granting the agent broader access.

### Long-horizon system evaluation

- **Long-Horizon Software Engineering Agents: From Tasks to Projects (2026 survey):** argues that real software work accumulates across sessions and changes, while many benchmarks discard each task's patch and restart from a clean repository. https://longhorizonswe.github.io/
- **RoadmapBench:** evaluates version upgrades and multi-target repository evolution; reported results show that large coordinated changes remain difficult even for frontier agents. https://arxiv.org/abs/2605.15846
- **Doc2Harness:** evaluates the harness itself through deterministic end-to-end observations, including model requests, filesystem state, process exit and command output. https://www.geyuyao.com/doc2harness/paper/

**ODEI decision:** run longitudinal evaluations against persistent repository states, with external commits, interrupted tasks, dependency changes, multi-agent handoffs and repair regressions. Harness tests must assert both required effects and forbidden effects; a rejected operation is not a pass if the feature under test never actually ran.

### Additional ODEI acceptance controls

1. Record retrieval provenance (repository revision, file path, symbol, line span, content hash and index version) for every context item.
2. Separate retrieval relevance from retrieval quality; report correctness, security and maintainability alongside nDCG/recall.
3. Include adversarial repository content and prompt-injection attempts in read-tool and browser-context tests.
4. Make oversight event-driven and stateful, but retain a deterministic policy engine as the final authority.
5. Include positive controls in negative security tests to prevent vacuous passes.
6. Preserve a tamper-evident trace from user request through approval, dispatch, process execution and independently verified side effects.

These findings update research priorities only. They do not imply that the corresponding ODEI retrieval benchmark, oversight agent or longitudinal evaluator has already been implemented.


## Research delta — cumulative multi-step engineering and agent-team organization (2026-12-23)

A further scan of December 2026 work adds two directly relevant findings for NEXUS planning, parallel execution and long-term repository evolution.

### Multi-step SWE: evaluate cumulative repository quality, not isolated task wins

- **Multi-step SWE (2026-11-04):** 69 tasks, 574 dependent engineering steps and nine programming languages. Each task chains 5–15 complete engineering requests on the same evolving repository. The strongest evaluated model+harness solves 18.5% of complete task rollouts; 38 of 69 tasks remain unsolved by every evaluated model. https://arxiv.org/abs/2611.07166
- The benchmark's central lesson is that passing individual steps is not equivalent to completing a sustained engineering programme. Early architecture and maintenance decisions affect later steps, and the task is only complete when the full chain passes.

**ODEI decision:** add a private longitudinal benchmark that carries real ODEI repository state forward across feature additions, dependency upgrades, migrations, regressions and operational changes. Score whole-task completion, cumulative regression rate, maintainability and recoverability—not only per-PR test success. Keep task instructions and verifiers grounded in a source of truth independent of the agent.

### Agent swarms: parallelism requires ownership and integration controls

- **Decentralized Agent Swarms (2026-12-18):** evaluates communication, workspace and integration choices across coding-agent teams. It reports that more parallel activity does not automatically create cumulative progress: peer verification was uncommon, competing file versions frequent, and successful work was not consistently reused. Explicit ownership and stopping rules reduced token consumption while preserving performance. https://arxiv.org/abs/2612.31265
- **Self-Managing Agent Teams (SMAT, 2026-12-21):** explores teams that can adapt membership and shared context as work changes, rather than relying only on fixed roles and team size. Its results motivate adaptive team organization as a research direction, not an automatic production design. https://arxiv.org/abs/2612.34628

**ODEI decision:** do not equate agent count with throughput. Preserve ODEI's MongoDB-backed task orchestration and add:
1. Explicit file/module ownership and conflict domains before parallel dispatch.
2. A single canonical artifact/worktree per task branch, with immutable candidate patches from workers.
3. Required integration/verification before another worker may build on a candidate.
4. A deterministic merge arbiter that checks base revision, ownership, overlapping paths, test evidence and policy.
5. Bounded worker count, token/time budgets, stop conditions and cancellation propagation.
6. Shared context as versioned, provenance-bearing facts and artifacts—not an unrestricted shared prompt.
7. Parent/child authority attenuation: a delegated worker cannot acquire permissions unavailable to the parent run.

### Updated benchmark acceptance

Add these longitudinal and multi-agent metrics to ODEI's evaluation plan:
- Whole-chain completion rate and step-to-step regression rate.
- Percentage of worker outputs integrated into the final accepted artifact.
- Conflicting-write rate, stale-base rejection rate and merge rework.
- Independent verification coverage and peer-verification rate.
- Recovery after worker crash, cancellation and context handoff.
- Cost per accepted integrated change, not cost per generated patch.
- Unauthorized side effects and policy violations across the entire run.

These are research-derived design requirements, not claims that ODEI already has adaptive swarms or has passed the Multi-step SWE benchmark.


### Additional research update — 2026-12-23 (retrieval, authorization and harness evaluation)

#### Repository localization is a first-order bottleneck

LoLBench evaluates 100 long-horizon proposal-to-implementation tasks across 29 software systems. Its reported best agent resolves 14% of tasks; supplying file trees and API specifications improved resolution by 16–22 percentage points in the reported settings. ODEI implication: before autonomous implementation, NEXUS should construct a revision-pinned repository map containing directory structure, symbols, public APIs, dependencies and relevant tests. Planning should cite the evidence used to select files and should explicitly report when localization confidence is insufficient.

Source: https://arxiv.org/abs/2609.37143

#### Runtime MCP authorization must be independent of model behavior

MCP-Secure describes host-side mediation using scoped access, read-only defaults and approval-gated privilege elevation across 1,080 executions. Its central architectural relevance is the separation of enforcement from the agent and server. ODEI implication: the NEXUS dispatcher must call deterministic policy for every invocation; the model must not choose or carry tenant identity, elevate its own permissions, or treat a tool annotation as a grant.

Source: https://doi.org/10.1109/OJCS.2026.3664314

#### Multitenant agent identity must be deterministic at every tool boundary

Microsoft's multitenant agent guidance warns against relying on prompts or model-generated tenant IDs, and recommends tenant-scoped identities, deterministic authorization, tenant-specific tool discovery and invocation-time checks. ODEI implication: tenant/project scope must be derived from the authenticated server principal and bound into tool discovery, retrieval, execution, artifacts and audit records. Child agents inherit no more authority than the parent task grants.

Source: https://learn.microsoft.com/en-us/azure/architecture/guide/multitenant/considerations/agentic-systems

#### MCP metadata and tool definitions are part of the attack surface

The OWASP MCP Security Cheat Sheet identifies tool poisoning, rug-pull changes, confused-deputy behavior, over-scoped credentials, replay, sandbox escape and data exfiltration risks. It recommends least privilege, full tool-schema integrity checks, server-side enforcement, sandboxing and explicit human confirmation for sensitive actions. ODEI implication: pin and hash the complete reviewed tool definition (including schemas and annotations), revalidate it at dispatch, use scoped ephemeral credentials, isolate server processes and maintain independent server-side authorization. Metadata hashes detect definition drift, not malicious behavior behind an unchanged schema.

Source: https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet

#### Harness evaluation must separate capability from reliability and cost

The 2026 coding-agent survey argues that agent count, planning style and autonomy should be compared under matched model, tool, token and stopping conditions. ODEI implication: benchmark single-agent and delegated workflows using the same tasks and budgets; report accepted-task rate, regression rate, review effort, recovery, policy violations, latency and cost. Do not assume multi-agent decomposition is inherently better.

Source: https://link.springer.com/article/10.1007/s41019-026-00371-9

#### Additional ODEI acceptance rules

1. Pin repository maps and retrieval evidence to a commit; reject stale index results after relevant changes or deletions.
2. Make repository localization an explicit plan phase with evidence-backed file/API/test references.
3. Enforce tenant and principal context in trusted server code at discovery and every tool call; never accept model-supplied tenant IDs as authority.
4. Hash the complete MCP tool definition and require re-review on schema/annotation drift; separately verify server identity and runtime behavior.
5. Treat read-only as a capability enforced at the underlying resource, not merely a prompt or UI label.
6. Evaluate single-agent versus multi-agent designs with matched budgets and independently verifiable subtasks.
7. Record human review time and rejection reasons alongside model success, runtime and cost.
8. Preserve the fail-closed rule: approval uncertainty, identity mismatch, stale arguments, changed tool definitions or unverifiable side effects block execution.


## 2026-12-23 research addendum — long-horizon loops, harnesses, and context

This addendum extends the research baseline with three relevant benchmark directions. These are research inputs, not claims that ODEI has implemented the corresponding features.

### Doc2Harness — test the harness as a system

Doc2Harness evaluates harness engineering directly using 328 deterministic test cases and observable channels including model requests, workspace files, process exit codes, and command output. Its reported strongest pass rate is 53.05%, illustrating that even capable models do not make a complete reliable harness by themselves.

ODEI implication: build a deterministic harness acceptance suite that observes authorization decisions, persisted state, tool calls, filesystem effects, process outcomes, and independently verified results. Test cross-module behavior, not only isolated service functions.

Reference: https://arxiv.org/abs/2610.20344

### CompactionBench / APEC — context management is a systems concern

The November 2026 CompactionBench preprint analyzes 13.5 million coding-agent sessions and evaluates asynchronous progressive compaction. It reports that compaction-heavy sessions consume a disproportionate share of tokens and that progressive background summarization can reduce cost and execution time in its evaluated settings.

ODEI implication: evaluate compaction on evolving repository tasks; keep summaries revision-pinned and provenance-aware; preserve the active tail; and never infer or carry forward authorization from compressed conversation text. Approval state must be rehydrated from trusted durable records.

References:
- https://www.microsoft.com/en-us/research/publication/benchmarking-long-horizon-agent-context-compaction-with-compactionbench/?lang=zh-cn
- https://www.microsoft.com/en-us/research/wp-content/uploads/2026/10/CompactionBench_preprint.pdf

### LoopsBench — project work is a dependency graph

LoopsBench evaluates long-horizon coding-agent work as dependency DAGs with separately testable development units and regression obligations. Its reported strongest evaluated configuration resolves 25% of the benchmark tasks.

ODEI implication: represent roadmap work as source-evidenced dependency graphs; release tasks only when prerequisites are satisfied; retain completed units as regression obligations; and make the ready frontier visible to NEXUS. Avoid treating a multi-module project upgrade as a flat prompt or unordered task list.

Reference: https://arxiv.org/abs/2608.00267

### Required ODEI evaluation extensions

1. Add multi-turn evolving-repository sessions that force context growth and repeated compaction.
2. Record the complete observable trajectory: model requests, authorization decisions, tool schema/version, canonical arguments digest, durable state transitions, filesystem/process effects, command output, and independent verification evidence.
3. Measure task completion, regressions, unauthorized effects, recovery correctness, context loss, latency, token cost, and human rejection.
4. Keep policy authority outside the model and outside generated summaries. Compaction must not create, extend, or restore approval authority.
5. Compare single-agent and delegated-agent runs under equal task, tool, budget, and verification conditions; include coordination overhead and cross-agent authority tests.

### Evidence boundary

The papers and benchmarks above inform architecture and evaluation priorities. They do not establish that ODEI currently implements asynchronous compaction, a complete project DAG scheduler, or a production-ready autonomous harness. Those remain separate implementation and acceptance items.


## Research delta — multi-step engineering and benchmark protocol (2026-12-23)

This update adds recent public evaluation work that is directly relevant to ODEI's planned M28 autonomous agent loop and M29 agent experiences. These are research inputs, not ODEI implementation claims.

### Multi-step project evolution

- **LoopsBench (Microsoft Research, 2026):** models long-horizon coding as a dependency DAG of separately testable development units, releases tests as prerequisites become ready, and retains completed units as regression obligations. Its evaluated agents still resolve only a minority of full tasks, and the paper reports visible regression events. ODEI implication: use a dependency-aware ready frontier and keep prior passing tests active as new work is delivered. https://arxiv.org/abs/2608.00267
- **Multi-step SWE (2026):** evaluates 69 software engineering tasks as sequences of 5–15 dependent steps on one evolving codebase, across nine languages. The task chain preserves each prior agent-produced state, exposing accumulated design errors and regressions that isolated task resets hide. ODEI implication: add multi-session feature evolution, dependency upgrades and repair-after-feature-change scenarios to the private benchmark. https://multistepswe.com/paper.pdf
- **RoadmapBench (2026):** evaluates long-horizon version upgrades across 17 repositories and five languages, with multi-target changes rather than one-issue patches. ODEI implication: require repository-wide acceptance and compatibility checks for upgrade plans. https://arxiv.org/abs/2605.15846

### Multi-dimensional model and agent evaluation

- **OpenHands Index (2026):** evaluates models across issue resolution, greenfield application development, frontend development, software testing and information gathering, reporting capability alongside cost and runtime. ODEI implication: select model+harness configurations by workload category and budget, not by one aggregate leaderboard score. https://hub.openhands.dev/blog/openhands-index
- **Doc2Harness (2026):** measures the harness itself through deterministic black-box observations of model requests, files on disk, process exit status and command output. The reported best evaluated configuration still fails a substantial portion of cases. ODEI implication: ODEI's own harness needs positive controls and observable end-to-end tests, not just unit tests or plausible generated patches. https://arxiv.org/abs/2610.20344

### Resulting architecture and acceptance decisions

1. Model a long-running ODEI task as a durable dependency DAG with explicit prerequisites, ready work, blocked work, cancellation and immutable evidence.
2. Treat every completed dependency node's tests as regression obligations for subsequent nodes; do not discard passing tests when the plan advances.
3. Persist repository revision, plan revision, tool-policy revision, environment image, model configuration and verifier version for each benchmark run.
4. Evaluate each model+harness pair separately on issue repair, repository Q&A, greenfield projects, frontend changes, tests, multi-step feature evolution, terminal work and recovery.
5. Report pass rate, regressions, policy violations, unauthorized side effects, recovery success, latency, tokens and cost per accepted task. Do not compare headline scores across incompatible datasets or harness protocols.
6. Preserve a private, sanitized ODEI benchmark derived from repository history and user workflows to reduce public benchmark contamination and improve relevance.

### Research-to-implementation boundary

The above work strengthens the requirements for M10, M13, M14, M17, M28 and M29. It does not change their implementation status. These capabilities remain partial or planned until ODEI code, tests and exact-head CI evidence establish acceptance.


## Research delta — project-scale and senior-engineering evaluation (2026-12-24)

This section adds newly surfaced research relevant to ODEI's long-horizon development roadmap. Benchmark scores are not directly comparable unless tasks, models, harnesses, budgets and verifiers are matched.

### Long-horizon coding-agent evaluation

- **LoLBench (2026):** evaluates both perception (turning high-level proposals into implementable specifications) and implementation on large software systems. Its published results identify code localization and specification grounding as important bottlenecks. ODEI implication: require NEXUS to produce a source-grounded change map, identify owning modules and API contracts, and show why each target file is relevant before implementation. https://arxiv.org/abs/2609.37143
- **E2E-SWE (2026):** evaluates construction of complete working repositories from natural-language specifications across 11 languages, with hidden tests and installability requirements. ODEI implication: add greenfield repository generation to the benchmark separately from issue repair; verify install, build, runtime behavior and hidden acceptance contracts. https://arxiv.org/abs/2609.38335
- **LongCLI-Bench (ACL 2026):** studies extended command-line programming tasks and distinguishes requirement fulfillment from regression avoidance. Its reported tasks expose a large gap between step-level progress and complete task success. ODEI implication: measure terminal task progress and final acceptance independently; preserve passing behavior while iterating through shell-driven changes. https://aclanthology.org/2026.findings-acl.1497/
- **Long-Horizon Software Engineering Agents: From Tasks to Projects (2026 survey):** frames the shift from isolated issue resolution to maintaining evolving codebases over extended sequences. ODEI implication: treat repository history, prior agent decisions, test obligations and durable state as first-class project context, not disposable per-prompt context. https://longhorizonswe.github.io/
- **Senior SWE (submitted 2026-12-22):** argues that senior-level engineering requires underspecified problem investigation, solution design and quality judgment in addition to behavioral test passing. ODEI implication: evaluate requirement clarification, architectural fit, maintainability, security, reviewability and trade-offs alongside functional tests. https://arxiv.org/abs/2612.35119

### Updated ODEI benchmark matrix

1. **Grounding and discovery:** repository map, source citations, dependency edges, change localization, unknowns and clarification quality.
2. **Planning:** acceptance criteria, prerequisite DAG, risk classification, test plan, rollback plan and budget.
3. **Implementation:** bounded patch quality, cross-file consistency, API compatibility, type/schema correctness and secure defaults.
4. **Terminal execution:** command policy, process lifecycle, environment isolation, output capture, cancellation and timeout behavior.
5. **Verification:** hidden/independent tests, build/install/runtime checks, security scans, regression obligations and reviewer acceptance.
6. **Long-horizon continuity:** multi-session state, context compaction, durable resume, stale-reference rejection and recovery after worker/process loss.
7. **Governance:** tenant isolation, approval binding, one-use consumption, policy denial, audit completeness and zero unauthorized side effects.
8. **Quality and efficiency:** maintainability, architecture fit, latency, token/provider cost, retries, human review burden and regression rate.

### Evaluation protocol and evidence discipline

- Keep issue repair, proposal-to-implementation, greenfield build, frontend work, terminal work, security repair and long-horizon evolution as separate benchmark tracks.
- Freeze task snapshots, tool schemas, policy versions, model settings, environment images and verifier versions for reproducibility.
- Use deterministic positive and negative controls; score observable requests, authorization outcomes, durable records, filesystem/process effects, command output and independently executed tests.
- Report full-task completion and partial progress separately. Preserve previously passing tests as regression obligations.
- Include human review for architectural quality, but never substitute an LLM judge for security invariants or executable correctness checks.
- Do not claim that benchmark results establish ODEI capabilities. Research changes acceptance criteria only; implementation status changes only after source, tests and exact-head evidence.

### Consequent roadmap emphasis

These findings reinforce M05, M08, M10, M13, M14, M15, M17, M26, M28 and M29. In particular, repository grounding and testable change localization must precede large-scale autonomous edits; durable authorization and independently verified execution remain non-negotiable gates.


## Repository evidence update — 2026-12-24

### Exact-head validation evidence

- PR #381 head 3b29d193dcc4ffda155d1a915ca644b0761ea81e: API CI passed all 9 jobs (run 51512119644), Security Scanning passed all 5 jobs (run 51512119649), and Desktop Release passed macOS, Linux and Windows packaging (run 51512119390).
- PR #367 head 906f2ca45250d6a108df91f0658419ba4f103dc8: Security Scanning passed all 5 jobs (run 51512062087).
- PR #380 head 027bb4571ce2e8ce966b429580c8f7da916856a6: API CI, Security Scanning and API Container Build passed on that exact head (runs 51359231433, 51359231525 and 51359231977).

All these PRs are open/unmerged. Do not count them as mainline or production implementation. The successful PR #381 production-smoke-script CI job is not a live production smoke run. The scheduled main-branch Production Smoke run 51458876945 previously failed and requires a post-merge live run against the intended ODEI deployment origin and mount.

### Repository issue ledger

A connected repository search on 2026-12-24 returned 13 open issues: #195 (dependency-gated execution dispatch), #87 (Companion multi-file transaction recovery), #86 (repository indexing), #269 (Actions zero-job pending runs), #88 (governed NEXUS tool loop and verification/repair), #175 (DOMPurify remediation), #84 (production deployment), #265 (MongoDB readiness), #64 (browser E2E/accessibility), #90 (browser automation and MCP), #89 (parallel agents and resumable sessions), #170 (project deletion/lease/GridFS recovery), and #63 (protected main and required checks).

### Status discipline

The 30-module catalogue remains 4 built foundations, 24 partial and 2 planned. No module status is upgraded by these workflow results. Production remains NO-GO until identity, database, execution authorization, isolation, recovery, monitoring, browser, desktop, backup/restore and rollback gates are accepted. This refresh is a point-in-time evidence record; it does not assert that all defects have been found.


## Global research delta — 2026-12-24: specification-first and end-to-end agent evaluation

New benchmark and survey evidence strengthens the need for whole-repository and multi-step acceptance rather than isolated patch tests.

### New research to track

- **SpecBench (2026-12-08):** 150 specification-driven repository-generation tasks across five languages, evaluated through 16,597 tests and capability-level functional completion. Its findings highlight cross-component hand-off errors: code can exist while behavior remains wrong. ODEI implication: acceptance criteria must be decomposed into independently testable capabilities and integration hand-offs; a passing local unit test is not sufficient.
- **E2E-SWE (2026-09-29):** 186 end-to-end repository-generation tasks across 11 languages. ODEI implication: include clean-workspace, installability, hidden acceptance tests and whole-application behavior in M28/M29 evaluations.
- **Multi-step SWE (2026-11-04):** 69 chains of 5–15 dependent tasks over evolving codebases. ODEI implication: retain regression obligations across sessions and test recovery after each accepted change.
- **RoadmapBench (2026-05-15):** 115 multi-target upgrade tasks across 17 repositories and five languages. ODEI implication: benchmark multi-file upgrades and dependency-aware change plans, not only single issue fixes.
- **Long-Horizon Software Engineering Agents survey (2026):** emphasizes accumulated project state and the transition from isolated tasks to continuing projects. ODEI implication: durable memory must be grounded in repository state, decisions, tests and artifacts, not only chat transcripts.
- **Terminal-Bench 4.1 and harness comparisons:** compare agent+model+harness configurations under the same task, verifier and cost budget. ODEI implication: report harness version, tool permissions, model, budget, environment and verifier alongside every score.

### Required ODEI evaluation tracks

1. Specification-to-capability completeness (M05, M28, M29).
2. End-to-end clean repository generation (M13, M14, M15).
3. Long-horizon sequential changes and regression retention (M10, M14, M17, M28).
4. Multi-repository / multi-language upgrades (M13, M17, M28).
5. Terminal and desktop workflows with observable side effects (M24, M27, M29).
6. Security and governance invariants: unauthorized tool calls must be rejected, approval consumption must be atomic and one-use, tenant boundaries must hold, and recovery must not duplicate side effects (M02, M03, M08, M10, M14, M15).

### Evaluation protocol

Freeze the source commit, task specification, model, harness, tool schemas, policy version, environment image, resource budget and verifier version. Record per-capability outcomes, test evidence, patch quality, regressions, policy denials, cost, latency and recovery. Use deterministic tests for correctness and security; human review supplements but does not replace executable acceptance.

### Repository status at the time of this update

- PR #381 head 3b29d193dcc4ffda155d1a915ca644b0761ea81e: API CI, Security Scanning and Windows/Linux/macOS Desktop Release all passed.
- PR #371 head 7174895da89323df2aacfe41d720beca3df0f93c: API CI and Security Scanning passed; Windows and Linux packaging passed; macOS job remained queued at last check.
- PR #367 head 4b3221f698c0f1b60677daad3e5de659c69230fe: Security Scanning passed all five jobs.
- These PRs are still open/unmerged. CI evidence does not imply production acceptance.

## Further global research update — long-horizon repository and harness evaluation (2026-12-24)

This update adds newly reviewed benchmark and survey work that directly affects the ODEI AI / NEXUS architecture.

### NL2Repo-Bench — full repository generation
PMLR 306 (ICML 2026), *NL2Repo-Bench: Towards Long-Horizon Repository Generation Evaluation of Coding Agents*.
- Task: build a complete installable Python library from a natural-language requirements document and empty workspace.
- Finding: even strong agents achieved only around 40% average test pass rate in the reported evaluation; full repository correctness remains difficult.
- ODEI implication: M13/M28/M29 need clean-workspace, cross-file coherence, installability, dependency management and whole-repository acceptance tests—not only issue-level patch tests.
- Source: https://proceedings.mlr.press/v306/ding26j.html

### SWE-Marathon — ultra-long-horizon engineering
- Evaluates 20 long-horizon tasks with multi-layer verification; tasks span full library reproduction, full-stack cloning, ML systems/post-training and algorithmic optimization.
- The reported study identifies weak self-verification, premature termination and reward-hacking attempts as material failure modes.
- ODEI implication: M10/M14/M15/M17/M28 must measure interruption recovery, completion discipline, environment isolation and independent verification. Include adversarial verifier tests and positive controls.
- Source: https://paperity.org/p/373566046/swe-marathon-can-agents-autonomously-complete-ultra-long-horizon-software-work

### Doc2Harness — harness engineering as a first-class capability
- Evaluates construction of an agent harness with deterministic black-box sessions, observable model requests, filesystem effects, exit status and command output.
- Reported results show substantial remaining failure even among evaluated frontier models, with cross-cutting functionality and module boundaries a recurring issue.
- ODEI implication: NEXUS's own harness must be benchmarked as a deliverable. Freeze contracts, run scripted end-to-end sessions in isolated environments, assert both required and forbidden effects, and use positive controls so a no-op cannot pass.
- Source: https://www.geyuyao.com/doc2harness/paper/

### Long-Horizon Software Engineering Agents survey
- Frames the transition from isolated tasks to projects where changes accumulate and constrain subsequent work.
- ODEI implication: maintain repository-grounded durable project state (accepted decisions, source commit, task graph, artifacts, test obligations and policy versions), not just conversation memory.
- Source: https://longhorizonswe.github.io/

### Updated ODEI benchmark matrix
1. Issue repair and regression retention (SWE-bench-style).
2. Greenfield whole-repository construction (NL2Repo-Bench / E2E-SWE).
3. Long-horizon multi-step project evolution (SWE-Marathon / Multi-step SWE).
4. Dependency-DAG execution with ready-frontier tests and retained regression obligations (LoopsBench).
5. Agent harness construction and black-box conformance (Doc2Harness).
6. Browser/frontend, terminal, desktop and multimodal workflows.
7. Governance adversarial suite: tenant-crossing, stale approvals, replay, concurrent consumption, forged receipts, process termination, duplicate dispatch and forbidden side effects.

### Required scorecard
Record source commit, model, harness version, tool schemas, policy version, environment image, task specification, verifier version, resource budget, per-capability pass rate, regressions, forbidden side effects, recovery success, latency and cost. Do not collapse security invariants into an average score: any unauthorized side effect is a hard failure.
These benchmarks are evaluation references, not evidence that ODEI has achieved the corresponding capabilities.

## Research addendum — requirement recovery, trajectory quality and skill effectiveness (2026-12-24)

The following work extends the benchmark matrix beyond final test pass/fail. These findings reinforce that an autonomous development OS must preserve requirements, process evidence and project state across repeated changes.

### SWE-RPG — clarify, plan, implement and submit
- Repository-level benchmark with 163 tasks from 31 Python and Java repositories; it evaluates requirement clarification and implementation planning alongside executable patch results.
- The reported evaluated agents achieved a 31.5% average resolved rate; implicit requirement recovery was a major source of failure.
- ODEI implication: NEXUS must persist requirement assumptions, unresolved questions, acceptance criteria and plan-to-diff traceability. A plan should be testable against the final patch rather than treated as disposable chat text.
- Source: https://arxiv.org/abs/2608.09072

### AgentLens — process quality, not only lucky test passes
- Analysis of 2,614 OpenHands trajectories identifies passing outcomes that still contain regression cycles, blind retries, missing verification or poor ordering of exploration, implementation and verification.
- ODEI implication: store structured action/evidence traces and score process quality separately from correctness. Require independent verification and regression checks; a passing final test suite alone is insufficient.
- Source: https://arxiv.org/abs/2605.12925

### SWE-Skills-Bench — measure marginal value of skills
- The benchmark reports that most tested skills produced no pass-rate improvement on average, while a small number of specialized skills helped and some degraded results due to mismatched guidance.
- ODEI implication: skills need versioning, applicability metadata, compatibility checks and paired evaluation. Do not inject every installed skill into every task or treat skill count as capability.
- Source: https://arxiv.org/abs/2603.15401

### DeepSWE — reduce benchmark contamination and verifier bias
- Uses original long-horizon tasks across active repositories and human-written verifiers rather than relying solely on public merged fixes and their original tests.
- ODEI implication: maintain private/rotating internal acceptance tasks and independent behavior verifiers. Avoid tuning solely to public benchmark fixtures or the tests authored alongside one reference patch.
- Source: https://academ.us/article/2607.07946/

### Updated architecture and evaluation decisions
1. Add a durable requirement ledger to each task/run: user intent, assumptions, acceptance criteria, unresolved risks, approved scope and final evidence.
2. Add trajectory-quality checks: phase ordering, bounded retries, regression detection, tool policy compliance and verification completeness.
3. Evaluate each skill with paired runs and record version, applicability, cost and measured benefit.
4. Use private, independently authored acceptance tasks and verifiers alongside public benchmark suites.
5. Preserve project-level obligations across sequential tasks and re-run retained regression suites after later changes.

These are research-derived design requirements. They do not imply that the corresponding ODEI features are already implemented.
