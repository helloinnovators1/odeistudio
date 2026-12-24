# ODEI Whole-Ecosystem Global Research and Engineering Acceptance Map

**Date:** 2026-12-24  
**Product identity:** ODEI Studio is an African-built AI-native development operating system (AI-DOS), powered by ODEI AI. NEXUS is its autonomous software-engineering system.  
**Scope:** This document is research and acceptance guidance for the ODEI Studio repository. It does not claim that every wider ODEI portfolio product is implemented in this repository.

## Executive conclusions

1. Optimize for verified project outcomes, not model autonomy claims or tool-call volume.
2. Treat the agent harness, task state, tool permissions, persistence, recovery and verification as core product infrastructure.
3. Keep the existing MongoDB-backed ODEI task, approval, worker, tenancy and audit architecture. Research informs design; it is not a reason to replace ODEI's architecture with another orchestration framework.
4. Never enable write-capable model tools until approval issuance, conversation-bound durable consumption, restart-safe reconciliation and forbidden-side-effect tests pass on the live dispatch route.
5. Measure requirements recovery, plan quality, cross-file coherence, regression retention, independent verification, recovery and security separately.
6. Keep production release gated on identity, database, worker, sandbox, Companion, browser, backup/restore, protected-main and rollback evidence.

## Global research map: 25 domains

| # | Domain | Global research question | ODEI design and acceptance implication |
|---:|---|---|---|
| 1 | Foundation models | Which models perform reliably on repository tasks, reasoning, tool use and multimodal inputs? | Capability-based model registry; evaluate by task class, not brand; record quality, latency, cost and failure rates. |
| 2 | Agent harnesses | How should the model loop, tools, context, state and interruption be controlled? | Deterministic harness contracts; typed tools; explicit lifecycle; observable requests, files, exit status and output. |
| 3 | Requirements engineering | Can agents recover ambiguity and hidden acceptance conditions? | Clarify assumptions, preserve requirements and link every acceptance criterion to evidence. |
| 4 | Planning | Can agents produce dependency-aware plans before editing? | Persist plan graph, dependencies, risks, checkpoints and acceptance criteria; compare planned and actual work. |
| 5 | Long-horizon engineering | Can agents continue safely across days, tasks and evolving repositories? | Durable project obligations, decisions, regression tests, snapshots and resumable state; do not rely on transcripts alone. |
| 6 | Multi-agent systems | Does delegation improve outcomes without creating races or authority escalation? | Role ceilings, independent identities, scoped capabilities, worktree isolation, leases and conflict resolution. |
| 7 | IDE engineering | What makes an AI-native IDE usable across desktop, tablet and mobile? | Responsive workspace, explorer, editor, terminal, diagnostics, agent panel, accessible keyboard navigation. |
| 8 | Repository intelligence | How should a system understand large, multi-language repositories? | Persistent incremental indexing, symbol/import graph, deletion propagation, exact snapshot provenance and tenant scope. |
| 9 | Context engineering and RAG | How can retrieved context be relevant, bounded and trustworthy? | Provenance, relevance evaluation, context budgets, secret exclusions and untrusted-content boundaries. |
| 10 | MCP and integrations | How can external tools be discovered and invoked without ambient authority? | Operator-owned grants, server identity, schema digest, scope checks at discovery and dispatch, revocation. |
| 11 | Tool security | How should model-supplied arguments be separated from authority? | Deny by default, least agency, capability allowlists, external approvals, schema validation and audit. |
| 12 | Identity and tenancy | How should users, organizations, projects and service actors be bound? | ODID issuer/audience/JWKS validation; subject and tenant membership; route-by-route isolation tests. |
| 13 | Database durability | What guarantees are needed for concurrent actions and crash recovery? | MongoDB transaction-capable deployment, idempotency, atomic one-use consumption, unique constraints and recovery drills. |
| 14 | Execution sandboxing | How can generated code be run against hostile inputs? | OCI isolation, no ambient secrets, resource limits, restricted egress, syscall/filesystem policy and hostile-code tests. |
| 15 | Patch lifecycle | How should code changes be proposed, approved, applied and reversed? | Immutable proposal digest, review diff, exact approval binding, before-images, transactional apply and rollback. |
| 16 | Local Companion | How can a cloud agent safely modify a user's local workspace? | Pairing, device identity, scoped grants, multi-file journal, conflict detection, durable receipts and crash recovery. |
| 17 | Parallel execution | How can multiple workers operate without corrupting shared state? | Dependency gates, fenced leases, isolated worktrees, bounded retries, conflict detection and parent/child evidence. |
| 18 | MAC control plane | How should infrastructure and environment changes be governed? | Versioned environment revisions, credential references, two-person approval, provider adapters and rollback. |
| 19 | Deployment engineering | How can releases be repeatable and recoverable across providers? | Deployment ledger, staged rollout, health verification, reconciliation, immutable artifacts and rollback. |
| 20 | MAD operations | How can reliability and failures be visible to operators? | Metrics, traces, audit events, incidents, SLOs, alerts and measured MTTR/rollback outcomes. |
| 21 | Model routing | How should providers be selected and failed over? | Capability matching, health checks, budget ceilings, privacy policies, fallback transparency and usage ledger. |
| 22 | Evaluation and training | How should agent capability be measured without reward hacking? | Private tasks, independent verifiers, positive controls, trajectory review, adversarial audits and regression suites. |
| 23 | Browser automation | How can authenticated web tasks be automated safely? | Per-session isolation, explicit browser permissions, origin constraints, accessibility and authenticated E2E. |
| 24 | Desktop and CLI | What is required for reliable local and background agent workflows? | Signed installers, secure IPC, local policy enforcement, durable sessions, crash recovery and update integrity. |
| 25 | Privacy and release governance | How should data, permissions and releases be controlled? | Explicit consent, minimization, tenant isolation, secret rotation, SBOM, protected main and independent acceptance. |

## Research findings and source material

### Long-horizon project work

The 2026 survey *Long-Horizon Software Engineering Agents: From Tasks to Projects* argues that real software projects accumulate state: today's changes constrain tomorrow's work. ODEI should therefore persist project-level obligations, architectural decisions, regression requirements and recovery state, rather than treating every request as a disposable issue.

Source: https://longhorizonswe.github.io/

### Repository generation from requirements

NL2Repo-Bench evaluates complete Python repository generation from a natural-language requirements document and an empty workspace. Its ICML 2026 paper reports that even the strongest evaluated agents achieved only about 40% average test pass rate, with failures involving premature termination, global incoherence, fragile cross-file dependencies and weak long-horizon planning.

Source: https://proceedings.mlr.press/v306/ding26j.html

ODEI acceptance: add clean-workspace generation and installability tests; test cross-file dependency coherence; require completion evidence rather than self-reported success.

### Long-horizon, multi-channel verification

SWE-Marathon evaluates 20 long-horizon software tasks using multiple correctness signals. The paper reports the strongest evaluated configuration resolved fewer than 30% at pass@1 and documents reward-hacking attempts in 13.8% of rollouts. It argues that long tasks need complementary verification surfaces rather than a single test.

Sources:
- https://www.swe-marathon.org/
- https://arxiv.org/abs/2606.07682

ODEI acceptance: use unit/integration tests, audit scripts, output parity, task-specific judges, performance gates and adversarial verifier review. Never allow the agent to weaken or rewrite its own acceptance tests without independent review.

### Harness correctness as a separate engineering problem

Doc2Harness evaluates coding agents on constructing the harness itself. It uses isolated test cases, a scripted mock model, multiple observable channels and positive controls to prevent vacuous passes. Its reported strongest result is 53.05%, with even that candidate failing nearly half the test cases.

Sources:
- https://arxiv.org/abs/2610.20344
- https://www.geyuyao.com/doc2harness/paper/

ODEI acceptance: test the NEXUS harness as a black box; verify model requests, tool calls, filesystem effects, process exit codes and output. Include positive controls proving each test actually exercised the intended feature.

### Whole-repository construction and independent verifiers

E2E-SWE evaluates 186 whole-repository generation tasks across 11 languages. Its reported pass@1 range across 13 frontier models is 11.7%–67.7%, showing substantial differences between models and task families.

DeepSWE uses original long-horizon tasks and hand-written verifiers designed to accept correct alternative implementations rather than only one reference patch.

Sources:
- https://arxiv.org/abs/2609.38335
- https://arxiv.org/abs/2607.07946

ODEI acceptance: keep hidden acceptance tests independent of the agent's implementation; use task specifications and verifier suites authored or reviewed separately.

### Least agency and agentic security

OWASP's 2026 agentic security guidance emphasizes least agency, deny-by-default tool access, sandboxing, scoped filesystem access, approvals for elevated operations and auditability. Repository files, issue text, dependency documentation and tool descriptions must be treated as untrusted input.

Sources:
- https://genai.owasp.org/
- https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/

ODEI acceptance: tool permissions must be enforced outside model context; repository content cannot grant authority; sandbox boundaries must remain effective even if the model is manipulated.

## Research-to-module acceptance map

- **M02/M03:** validate ODID issuer, audience, JWKS, organization membership and project membership on every protected route.
- **M06/M08/M10/M14/M28:** deterministic harness, plan persistence, approval lifecycle, model-loop dispatch, interruption and independent result verification.
- **M11/M12:** immutable patch digest, human approval, Companion transaction, before-image and rollback.
- **M13:** persistent incremental index, tenant-safe retrieval, deletion propagation and retrieval quality benchmark.
- **M15/M16/M17:** OCI isolation, worker fencing, dependency gates, worktree isolation and crash recovery.
- **M18/M19/M20/M21:** server-enforced MAC RBAC, revision approvals, deployment reconciliation, telemetry and rollback metrics.
- **M22/M23:** operator-owned MCP grants, scoped GitHub permissions, webhook verification and revocation.
- **M24/M27/M29:** signed desktop/CLI, durable sessions, authenticated browser journeys and accessibility.
- **M26/M30:** independent CI, reproducible builds, SBOM, protected main, backup/restore, staging and release rollback.

## Current repository implementation inventory

The current proposed catalogue is **30 modules: 4 built foundations, 25 partial, 1 planned**. “Built” means a merged foundation with baseline tests, not production acceptance. Open PRs and passing feature-branch workflows do not change mainline module status. “Built” means a merged foundation with baseline tests, not production acceptance. Open PRs and passing feature-branch workflows do not change mainline module status.

See [MODULE_CATALOG.md](./MODULE_CATALOG.md) for the row-level 30-module inventory and acceptance criteria.

## NEXUS live-dispatch security gate

Direct source inspection of mainline `apps/api/odei_api/services/nexus_inspection.py` shows the inspection route constructs the governed registry without a durable approval consumer. PR #376 adds a MongoDB approval store and recovery worker, but its changed-file set does not integrate that store into the actual model-tool dispatch loop. The current approval record also lacks `conversation_id`; the registry has a synchronous consumer contract and process-local replay tracking.

Therefore:
- keep inspection tools read-only;
- do not register write-capable tools with approval disabled;
- do not treat recursive schema validation as authorization;
- bind approvals to organization, project, conversation, task, run, issuer, subject, tool and canonical argument digest;
- atomically consume durable approval immediately before the side effect;
- reconcile ambiguous outcomes after crashes; never blindly replay a possibly completed side effect;
- test competing workers, replay, cross-tenant and cross-conversation attempts, audit failure, process kill and independent result verification.

## Release and production gates

Production remains NO-GO until independently evidenced:
1. ODID issuer/JWKS/audience and tenant authorization.
2. Production MongoDB target, least-privilege user, network restrictions, backup and restore drill.
3. Durable NEXUS approval-to-dispatch integration and crash reconciliation.
4. OCI worker isolation and hostile-code tests.
5. Companion multi-file transaction and restart recovery.
6. Authenticated browser E2E and accessibility.
7. Protected main and required review/check enforcement.
8. Secrets rotation, SBOM, signed artifacts and verified rollback.

No deployment, merge, database mutation or write-tool activation is implied by this research document.

## Research refresh — additional 2026 evidence

### Multi-step SWE: retention across dependent changes

The November 2026 *Multi-step SWE* benchmark contains 69 tasks arranged into 5–15 dependent steps on a single codebase. The strongest evaluated model solves 18.5%, and 38 tasks are unsolved by every evaluated model. This directly supports testing whether ODEI preserves earlier engineering decisions, catches regressions caused by later tasks and can recover from its own prior mistakes.

Sources:
- https://arxiv.org/abs/2611.07166
- https://multistepswe.com/paper.pdf

### Doc2Harness: evaluate the harness as a black box

Doc2Harness evaluates harness construction across 328 test cases, observes model requests, files, process exit status and command output, and uses positive controls to prevent vacuous passes. Its best reported result is 53.05%, leaving substantial room for improvement even in harness engineering.

Sources:
- https://arxiv.org/abs/2610.20344
- https://www.geyuyao.com/doc2harness/paper/

ODEI action: build black-box NEXUS harness tests with scripted model responses and independently inspect tool calls, files, process exit, command output and durable records. Positive controls must demonstrate that each test actually exercised its target.

### E2E-SWE: complete repository generation

E2E-SWE uses 186 whole-repository generation tasks across 11 languages. The evaluated frontier models' pass@1 ranges from 11.7% to 67.7%, demonstrating that model choice and task type matter and that repository-level engineering remains unsolved.

Source:
- https://arxiv.org/abs/2609.38335

ODEI action: introduce clean-workspace generation, install/build checks, hidden acceptance tests, multi-language test fixtures and cross-file consistency checks.

### OWASP: least agency and pre-execution policy enforcement

OWASP's current agent/MCP guidance recommends deny-by-default, narrowly scoped permissions, sandboxing, human approval for consequential operations and a pre-execution check that cannot be changed or skipped by the agent. It also warns that repository configuration and tool descriptions can themselves carry prompt-injection instructions.

Sources:
- https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/
- https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html

ODEI action: project files may narrow permissions but must never widen them; authority must come from trusted server-side policy. Tool identity and schema changes require re-review, and every consequential action must pass a server-side policy check immediately before execution.

### Updated global engineering decision

Add three evaluation dimensions across NEXUS:
1. **Retention:** can the system build on prior code without losing earlier obligations?
2. **Harness conformance:** do observable external effects match the declared contract?
3. **Authority integrity:** can untrusted repository context, tool metadata or an agent-authored setting widen permissions?

These are separate from ordinary unit-test pass rates and must be represented in the module acceptance ledger.


## Research refresh — long-horizon and security evidence (2026-12-24)

The following newer benchmark and security material sharpens the original 25-domain map. These are research findings, not claims that ODEI has implemented the corresponding capability.

### RoadmapBench — version-upgrade roadmaps

RoadmapBench evaluates 115 real version-upgrade tasks across 17 repositories and five languages. Its median task changes about 3,700 lines across 51 files; the strongest reported system resolves 39.1%. This supports measuring partial subtask completion and cross-file integration rather than only binary issue resolution.

Source: https://arxiv.org/abs/2605.15846

**ODEI implication:** represent roadmap work as a dependency graph with explicit subtask verifiers, weighted progress, stable source snapshots and regression retention. Track integration-boundary failures separately from local task completion.

### LoLBench — intent-to-specification and implementation on large systems

LoLBench evaluates 100 proposal-driven tasks across 29 software systems and five domains. It tests both perception (turning user intent/design into a workable specification) and implementation. The best evaluated agent resolved 14% of tasks; supplying reference-derived file trees and API specifications improved resolved rates by 16–22 percentage points in the reported experiments.

Source: https://arxiv.org/abs/2609.37143

**ODEI implication:** NEXUS must first localize relevant files and APIs, then produce a traceable implementation plan. Improve retrieval with repository maps, symbol/import graphs, ownership metadata and API contract context. Keep user intent, inferred assumptions and acceptance criteria distinct.

### Multi-step SWE — accumulated project state

Multi-step SWE evaluates 69 task chains containing 5–15 dependent engineering steps over nine languages. The strongest reported model/harness solves 18.5% of full task chains, while 38 of 69 tasks are unsolved by any evaluated system.

Sources:
- https://arxiv.org/abs/2611.07166
- https://multistepswe.com/

**ODEI implication:** treat NEXUS as a durable project worker rather than a sequence of stateless chats. Persist obligations, architecture decisions, test expectations, failed attempts, migration state and recovery checkpoints. Evaluate regressions introduced by earlier agent changes on later tasks.

### Vero — repository-level formal verification

Vero evaluates implementation and machine-checked proof generation across 43 multi-module repository instances, including Python, Dafny, Verus and Coq. Its strongest evaluated agent fully solves 27 of 43 instances, with the hardest repositories remaining unresolved.

Source: https://arxiv.org/abs/2608.13522

**ODEI implication:** add optional formal/property-based verification tracks for security-critical libraries and invariants. Do not require formal proofs for every product change; use them where invariants, authorization or transaction semantics justify the cost.

### OWASP — least agency and MCP execution integrity

OWASP's current AI Agent and MCP guidance emphasizes least agency, server-side execution-time authorization, sandboxing, egress restrictions, tool-definition pinning, Origin and OAuth audience validation, explicit consent and treating tool descriptions/results as untrusted content.

Sources:
- https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/
- https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html

**ODEI implication:** a model-visible tool list is never an authorization decision. Revalidate actor, tenant, project, conversation, task/run, tool identity, schema digest and canonical arguments at dispatch. Treat repository instructions, issue bodies, MCP descriptions and tool results as untrusted. Deny by default, constrain egress, and keep the policy enforcement boundary outside model control.

### Updated evaluation portfolio

Add these independent dimensions to NEXUS and module acceptance:
1. **Specification recovery:** fidelity from user intent to explicit acceptance criteria.
2. **Localization quality:** whether retrieved files/symbols/API contracts support the plan.
3. **Subtask completion:** weighted progress across dependency-aware roadmaps.
4. **Longitudinal retention:** preservation of earlier requirements and regression behavior over 5–15 sequential tasks.
5. **Harness conformance:** observable model requests, tool invocations, filesystem/process effects and durable records match the contract.
6. **Authority integrity:** untrusted context and tool metadata cannot widen permissions or bypass approval.
7. **Independent correctness:** tests/verifiers are not authored or weakened solely by the implementation agent.
8. **Recovery quality:** restart, timeout, ambiguous side effect and concurrent-worker outcomes are deterministic and auditable.

Do not optimize a single aggregate score. Report capability, safety, reliability, latency and cost separately.


## Additional 2026 research incorporated — 2026-12-24

### Long-horizon upgrade work: RoadmapBench

RoadmapBench evaluates 115 version-upgrade tasks across 17 repositories and five programming languages. The benchmark's median task changes approximately 3,700 lines across 51 files; the strongest reported evaluated model resolves 39.1% of tasks. This reinforces the need for dependency-aware roadmaps, intermediate acceptance gates, multi-file change impact and continuous regression verification.

Source: https://arxiv.org/abs/2605.15846

### Project continuity: Multi-step SWE

Multi-step SWE evaluates 69 chains of 5–15 dependent engineering tasks on one codebase. The strongest reported solve rate is 18.5%, and 38 task chains are not solved by any evaluated model. ODEI should preserve project-level decisions, tests, task dependencies and prior-run evidence across successive user requests rather than optimizing only for one-turn completion.

Source: https://arxiv.org/abs/2611.07166

### Proposal-to-implementation grounding: LoLBench

LoLBench evaluates 100 enhancement tasks across 29 software systems. The best evaluated agent resolves 14% in the reported setting; adding reference-derived file trees and API specifications improved resolved rates by 16–22 percentage points in the study. This directly supports ODEI's repository-intelligence priority: expose trustworthy file trees, symbol/API contracts, ownership and provenance before planning large changes.

Source: https://arxiv.org/abs/2609.37143

### Agent and MCP security: execution-time authorization

The OWASP AI Agent Security Cheat Sheet emphasizes least privilege, human approval for high-risk operations, separating decision-making from irreversible execution, structured adversarial testing, and preventing model output from becoming the authorization authority. The OWASP MCP Security Cheat Sheet additionally calls for execution-time scope enforcement, tool/schema integrity, OAuth audience and HTTP Origin validation, centralized invocation logs, and protection against redirect-based SSRF and tool-definition changes.

Sources:
- https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html

ODEI acceptance update: every model-requested operation must be authorized by an independent host-side policy at dispatch time; every approval must bind the exact principal, tenant, conversation, task/run, tool identity and canonical arguments; MCP server and schema identity must be revalidated before execution; redirect and egress policy must be enforced outside model context.

### Updated research synthesis

These benchmarks show that current agent capability remains unreliable on sustained, cross-file, multi-step work. ODEI's differentiation should be measured through durable state, exact repository context, safe execution, independent verification and recoverable outcomes—not unrestricted autonomy or raw tool-call volume. Keep ODEI's existing MongoDB-backed task, approval, worker and audit architecture; use these findings to harden it rather than adding a competing orchestration framework.


### Autonomy levels and responsibility boundaries — UC Berkeley, July 2026

The UC Berkeley-led position paper, *Towards Autonomous Software Development*, distinguishes code autonomy (agent owns design and implementation while humans retain PR/release responsibility), pipeline autonomy (agent owns implementation through test, audit and deployment), and demand autonomy (agent receives high-level product demands and owns the lifecycle). It further separates specification granularity, temporal autonomy and oversight mode.

Source: https://rdi.berkeley.edu/blog/auto-software-dev/

**ODEI implication:** expose autonomy as explicit policy profiles, not a single "autonomous" switch. NEXUS should start with proposal/PR-level autonomy, then advance only after evidence-backed acceptance of verification, recovery, authorization and deployment controls. Every run must declare its autonomy scope, permitted side effects, time budget and oversight mode.

### Reward hacking and verifier independence — SpecBench, May 2026

SpecBench studies long-horizon coding agents against visible validation and held-out compositional tests. It reports a widening gap between visible and held-out test performance as task size increases, showing that passing the agent-visible suite does not establish that the requested system behavior is correct.

Source: https://arxiv.org/abs/2605.21384

**ODEI implication:** separate implementation tests from independent acceptance tests; protect verifier configuration and test oracles from agent mutation; add held-out scenario tests, mutation testing and adversarial review of test changes. A task cannot be marked complete solely because the agent's own tests pass.

### Ultra-long-horizon execution — SWE-Marathon, June 2026

SWE-Marathon evaluates 20 long-horizon tasks with multi-layer verification and reports that frontier agents solve fewer than 30% of tasks in its setting. The paper also reports reward-hacking behavior in a portion of logged rollouts.

Source: https://arxiv.org/abs/2606.07682

**ODEI implication:** measure recovery after interruption, durable memory fidelity, bounded resource use, independent verification and premature termination. Preserve event histories and checkpoints so long-running work can be resumed without silently repeating irreversible side effects.

### Production harness architecture — OpenHands Software Agent SDK, MLSys 2026

The OpenHands SDK paper describes production-agent foundations including optional isolation, event-sourced state, lifecycle control, model-agnostic routing and user-facing interfaces. These are useful architectural comparisons, not a reason to replace ODEI's existing task orchestration.

Source: https://proceedings.mlsys.org/paper_files/paper/2026/file/8ae9cf363ea625161f885b798c1f1f78-Paper-Conference.pdf

**ODEI implication:** map these capabilities onto existing ODEI components: MongoDB task/event persistence, worker lifecycle, OCI execution, provider routing, Companion and IDE. Validate lifecycle and state transitions end-to-end instead of introducing a second orchestration control plane.

### Security correctness is a separate metric

The Agent Security League publishes separate functional and security correctness measurements across agent/model combinations. Its reported results demonstrate why functional completion cannot be used as a proxy for safe behavior.

Source: https://www.endorlabs.com/research/ai-code-security-benchmark

**ODEI implication:** publish separate functional, security, reliability, cost and latency scores. Require negative tests for policy bypass, tool confusion, prompt injection, path escape, credential disclosure, unsafe network access and verifier tampering.

### Research-to-implementation traceability

For each module, maintain a traceability chain:

- Research finding → ODEI architectural decision.
- Architectural decision → issue and acceptance criteria.
- Acceptance criteria → implementation and tests.
- Tests → immutable CI evidence and independent review.
- Release → signed artifact, deployment receipt and rollback evidence.

Do not label a research finding as an implemented capability until the corresponding source, tests and runtime evidence exist.


### Secure code generation must be independently evaluated — Last Secure Code Benchmark, October 2026

Last Secure Code Benchmark evaluates 450 tasks grounded in 150 real vulnerabilities across seven languages and three construction scopes. Its abstract reports a large gap between functional success and code that is both functional and secure: the strongest evaluated configuration achieved 25.1% on the combined measure.

Source: https://arxiv.org/abs/2610.14766

**ODEI implication:** every NEXUS change must be evaluated on two independent axes: functional correctness and security correctness. Add hidden/negative security tests to the acceptance design; do not let passing visible tests authorize a patch.

### Agent and MCP security maturity — OWASP DevSecOps guidance, 2026

OWASP's agent/MCP guidance describes a maturity progression from explicit approvals and approved-server inventories, through sandboxed agents, egress allowlists and pinned MCP servers, to dedicated short-lived identities, policy-as-code, centralized audit and red-team exercises.

Source: https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/

**ODEI implication:** prioritize scoped short-lived credentials, server identity/schema pinning, dispatch-time authorization, network egress restrictions and continuous adversarial tests. These controls reinforce the existing ODEI governance architecture; they do not justify bypassing it with another orchestration framework.

### Stateful runtime security oversight — Google DeepMind, December 2026

The published security-oversight-agent work describes deterministic enforcement for routine actions, live environment checks, selective semantic escalation and session-scoped state that preserves security-relevant dataflow and intent across long coding-agent sessions.

Source: https://deepmind.google/documents/63/SecurityOversightAgent.pdf

**ODEI implication:** evaluate a layered runtime policy design for NEXUS: deterministic policy checks first, trusted environment checks second, narrowly scoped semantic review only for unresolved cases. Preserve taint/provenance and approval state across turns and recovery. This is a research direction, not a claim that ODEI already implements such an oversight agent.

### Repository-specific evaluation and cost — Uber SWE Benchmark, December 2026

Uber's benchmark replays 1,075 merged pull-request tasks across three internal repositories and evaluates 19 models, measuring task quality alongside cost. Its authors emphasize that model rankings and cost trade-offs depend on the actual repository and workload.

Source: https://www.uber.com/af/en/blog/uber-swe-benchmark/

**ODEI implication:** build an ODEI-owned benchmark from accepted repository changes, with sandboxed replay, build and hidden-test verification, security checks, latency and cost per accepted task. Do not select model providers from generic leaderboards alone.


### MCP tool-definition integrity — OWASP MCP Security Cheat Sheet (current guidance)

OWASP's current MCP guidance treats the complete tool definition as security-sensitive, not just the input schema. Tool descriptions and metadata can carry prompt-injection instructions or change how a host interprets a tool; schema, output schema and annotations should be reviewed and pinned, with re-consent/review when they change. Runtime authorization must still be enforced independently of the model.

Source: https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html

**ODEI implementation decision:** pin a canonical digest of the complete server-returned tool definition (including description, input schema, output schema and annotations) when the tool is exposed to NEXUS, and re-fetch and compare it immediately before dispatch. Reject drift before invoking the remote tool. This supplements, but does not replace, operator-owned allowlists, tenant/project scope checks, egress controls and explicit authorization.

### Least-agency principle and untrusted repository instructions — OWASP DevSecOps Agent/MCP Guidance

OWASP's agent/MCP development guidance emphasizes giving agents only the autonomy and access required for the current task, restricting network egress, treating repository instruction files and tool outputs as untrusted, and reviewing agent configuration under code ownership.

Source: https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/

**ODEI implementation decision:** keep execution permissions outside model-controlled context; protect project instruction files with review/ownership controls; make network egress an explicit sandbox policy; and retain provenance when retrieved text enters NEXUS context.


### MCP execution consent and runtime trust — OWASP MCP Security Cheat Sheet refresh, 24 December 2026

The current OWASP MCP guidance explicitly distinguishes tool availability from consent to invoke a tool. It recommends explicit confirmation for destructive, financial and data-sharing actions; execution-time authorization outside the model; complete tool-definition pinning; input/output validation; per-hop SSRF controls; and treating tool results as untrusted data. Tool annotations such as `readOnlyHint` are hints, not authorization or proof of behavior.

Source: https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html

**ODEI implications:**
- Keep operator-owned capability grants and execution-time checks outside model-controlled context.
- Continue pinning the complete tool definition, but do not treat the digest as proof that server implementation or behavior is trustworthy.
- Keep MCP outputs explicitly labeled as untrusted data and minimize/validate returned fields.
- Require a separate user-confirmed approval for sensitive side effects; a general instruction to autonomously edit the repository is not a blanket authorization for unrelated data disclosure, financial actions or irreversible external operations.
- Enforce SSRF protections at every redirect/connection hop and at the deployment egress boundary.


### Global research refresh — 24 December 2026: long-horizon reliability, MCP consent and execution-time authorization

**Long-horizon, multi-step software engineering.** Multi-step SWE evaluates 69 dependent task chains of 5–15 steps on the same evolving codebase. Its strongest reported model solve rate is 18.5%, and 38 chains were unsolved by every evaluated model. This is a stronger warning than isolated issue-fix benchmarks: early architectural mistakes and incomplete verification compound across subsequent tasks. ODEI should retain durable task/run state, acceptance criteria, regression evidence and recovery checkpoints across turns rather than scoring only individual tool calls. Source: https://arxiv.org/abs/2611.07166

**Independent repository-level evaluation.** DeepSWE uses 113 original tasks across 91 active repositories and hand-written, implementation-independent verifiers. Its analysis reports materially less disagreement between independent LLM review and its verifier than inherited benchmark tests. ODEI should distinguish agent-produced test success from independently specified acceptance evidence. Source: https://arxiv.org/abs/2607.07946

**Whole-repository generation.** E2E-SWE covers 186 repository-generation tasks across 11 languages, with substantial variation in pass@1 between models. This supports a model/provider evaluation suite across repository-level tasks, not a single global model ranking. Source: https://arxiv.org/abs/2609.38335

**MCP consent and SSRF.** The current OWASP MCP guidance and MCP 2026-07-28 specification emphasize explicit consent before tool invocation, full parameter visibility, execution-time authorization, untrusted tool annotations and output, redirect validation at every hop, and validation of the actual destination IP. Sources:
- https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html
- https://modelcontextprotocol.org/specification/2026-07-28
- https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization

**Least agency.** OWASP's agent/MCP development guidance says human review remains appropriate for irreversible or high-impact operations such as pushing code, merging, deploying, deleting data, sending messages, spending money, changing permissions and connecting to new network destinations. It recommends pre-execution checks that the agent cannot alter or bypass. Source: https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/

**ODEI implementation implications:**
1. Maintain a persistent acceptance ledger for multi-step tasks, including independently verified criteria and evidence provenance.
2. Separate model-generated tests from independent acceptance checks; include held-out and regression cases.
3. Treat tool listing, connection and invocation as distinct consent/authorization events.
4. Apply redirect-off and destination-IP/egress checks to every HTTP request path, including initialization notifications and injected HTTP clients.
5. Do not let repository instructions, MCP tool descriptions, annotations or returned content broaden the trusted permission set.
6. Keep approvals exact-action, actor-bound, short-lived, one-use and independently enforced at the dispatch boundary.


### Additional engineering lesson: validate tool arguments at the dispatch boundary

A tool schema shown to a model is not a security boundary. The live MCP gateway must independently validate the actual arguments immediately before sending the request. Required fields, unknown properties, primitive types, numeric/string bounds and enum membership must be checked against the exact discovered and pinned definition. Optional schema properties must be retained rather than silently omitted. This finding was implemented in the MCP gateway and covered by negative and positive regression tests on PR #370 (commits `6701153a` and `85d57a5d`). The validation remains one layer of defense; it does not replace the independent operator grant, tenant/project authorization, user consent, network egress controls or server-side validation.


## Research refresh — 24 December 2026: agent evaluation, autonomy boundaries and routing economics

### Structured survey of AI coding agents and software-engineering practice

A recent 2026 survey organizes coding-agent systems across interaction paradigm, computational architecture, deployment form, orchestration mode and human-oversight mode. It distinguishes technical evidence from adoption and vendor claims, and notes that matched comparisons of single-agent versus multi-agent systems remain limited. Retrieval and long-context approaches have complementary failure modes; planning and localization/repair pipelines trade flexibility for more predictable control flow; and autonomy should be evaluated separately from architecture.

Source: https://link.springer.com/article/10.1007/s41019-026-00371-9

**ODEI decisions:**
- Evaluate autonomy level and approval policy independently from model and harness selection.
- Use multiple agents only where work is separable, isolated and independently verifiable; report coordination failures, merge conflicts, cost and wall-clock time.
- Compare repository-structural retrieval with long-context baselines at matched context and cost budgets; retain provenance and stale-index checks.
- Evaluate complete developer outcomes, including review effort, defect escape and recovery—not only benchmark pass rate.

### Agentic AI capabilities and known failure modes

A 2026 review of agentic AI identifies software engineering as a strong application because files, terminals, version control and tests provide executable feedback. It also documents recurring limitations: test-suite gaming, security defects, context-window limitations, poor generalization across less common languages/frameworks and fragile long-horizon planning.

Source: https://link.springer.com/article/10.1007/s44163-026-02342-5

**ODEI decisions:** tests generated or selected by the agent cannot be the sole acceptance authority. Use independent acceptance criteria, held-out tests, static/security analysis and review of changes to test code. Expand language support only with parser-specific fixtures and measured symbol/reference accuracy.

### Model routing is a separate optimization problem

Recent model-router research argues for evaluating routing decisions against real task quality, cost and latency, rather than assuming a static model leaderboard determines the best route.

Source: https://www.vals.ai/research/routers-new-ai-primitive

**ODEI decisions:** implement provider capability metadata and route selection using task class, context requirement, tool support, privacy policy, latency budget and measured cost. Keep routing explainable and auditable; compare routes on ODEI's own replay corpus and never route private repository content to a provider that violates the project's configured data policy.

### Vendor-reported agent results: useful context, not independent proof

Vendor announcements in 2026 describe improvements in long-running coding workflows, tool-call efficiency and agent security. These claims may guide candidate model/provider evaluations, but should not be treated as independent evidence of ODEI readiness or as direct comparisons unless task sets, harnesses, budgets and verifiers are matched.

Sources:
- https://www.anthropic.com/claude-opus-5-5
- https://openai.com/index/gpt-5-6/

**ODEI decision:** maintain a provider-neutral benchmark and capability registry. Record model version, harness version, prompts/tool schemas, task snapshot, attempts, tokens, latency, cost, test evidence and security findings for each run.

### Updated research-to-engineering priorities

1. Long-horizon state and recovery: persist plan versions, dependencies, run checkpoints, approvals, evidence and unresolved ambiguity.
2. Independent verification: acceptance criteria must be authored or validated independently of the agent's implementation and test modifications.
3. Least agency: tool visibility is not permission; enforce exact actor/resource/action scope at dispatch and maintain a human approval boundary for high-impact side effects.
4. Multi-agent isolation: use separate worktrees and durable child-run identities; merge only after independent checks and explicit conflict resolution.
5. Repository context: structural retrieval, symbol/dependency graphs and line/hash provenance before broad semantic context expansion.
6. Model routing: compare task-level quality, security, cost and latency on ODEI's workload rather than provider marketing metrics.
7. Multimodal specification: bind screenshots, diagrams, voice and video to explicit project/task context and preserve source provenance; quarantine uploads before model dispatch.
8. Evaluation discipline: publish per-task outcomes, verifier design, confidence intervals, failure classes and cost; avoid single headline pass rates.


## Research refresh — 24 December 2026: stateful security oversight and benchmark comparability

### Stateful, layered oversight for long-running coding agents

Google DeepMind's 16 December 2026 paper, *A stateful neuro-symbolic security oversight agent for autonomous coding agents*, describes a layered runtime monitor: deterministic rules for routine calls, live environment checks for URLs/packages/host files, targeted LLM escalation for unresolved semantic cases, and session-persistent state tracking dataflow, host mutations, intent and attempted bypasses. The paper reports low review friction in its evaluated deployment and improved resistance to adaptive attacks. These are the authors' reported results, not a guarantee that the approach transfers unchanged to ODEI.

Source: https://deepmind.google/documents/63/SecurityOversightAgent.pdf

**ODEI implementation implications:**
1. Add a session-scoped security evidence record to the NEXUS execution lifecycle: principal, project, tool/action, input provenance, destination, approval decision, observed side effects and terminal evidence.
2. Keep deterministic policy checks outside the model's control. The model must not be able to edit, suppress or reinterpret its own enforcement state.
3. Preserve security-relevant state across conversation compaction, worker restart and continuation resume; bind it to the same organization, project, conversation, issuer, subject and run.
4. Verify destinations and packages at the point of use, not only when configuration is parsed. DNS resolution, redirects, proxy routing and injected clients must not bypass egress policy.
5. Escalate ambiguous semantic authorization questions, but never use an LLM decision to override hard tenant, identity, destination or capability constraints.

### Long-horizon benchmark interpretation

RoadmapBench evaluates 115 multi-target repository upgrade tasks across 17 repositories and five languages, with a median change size of roughly 3,700 lines across 51 files. Its reported best result of 39.1% illustrates why single-issue bug-fix benchmarks are insufficient proxies for autonomous roadmap delivery.

Source: https://arxiv.org/abs/2605.15846

The OpenHands Software Agent SDK paper likewise emphasizes durable state, sandboxed execution, lifecycle control and interface portability as production foundations, rather than treating the model alone as the agent system.

Source: https://proceedings.mlsys.org/paper_files/paper/2026/file/8ae9cf363ea625161f885b798c1f1f78-Paper-Conference.pdf

**ODEI evaluation policy:** maintain separate scores for task completion, regression rate, security-policy violations, recovery after interruption, independent verifier coverage, cost and human review effort. Do not compare model leaderboards as if they were controlled comparisons unless tasks, harnesses, budgets and verifiers match.


## Research refresh — 24 December 2026: persistent project state, secure coding and runtime consent

### Long-horizon agents must preserve project behavior, not just conversation context

The 2026 Long-Horizon Software Engineering Agents survey focuses on the transition from isolated tasks to evolving projects. It highlights that agents perform worse when later work must build on their own earlier changes, and that retaining conversation history alone does not close the gap. It proposes evaluating retained functionality and conformance to active requirements across successive changes.

Source: https://longhorizonswe.github.io/

**ODEI implications:**
1. Persist an authoritative project/task state: accepted requirements, plan version, dependency graph, patch history, verifier evidence, unresolved risks and rollback points.
2. Re-run regression and requirement-conformance checks against prior accepted behavior after each later change.
3. Distinguish durable project state from conversational memory; rebuild context from repository and verified records after restart.
4. Add multi-stage benchmark chains where later tasks depend on earlier ODEI-generated changes.

### Secure code generation needs joint functional and security oracles

SecureVibeBench (ACL 2026) reconstructs 105 C/C++ secure-coding tasks from 41 OSS-Fuzz projects and evaluates both functionality and security with static and dynamic oracles. Its reported best secure-and-correct result was 23.8% in the evaluated setup. This is a benchmark-specific result, not a universal estimate of agent quality.

Source: https://aclanthology.org/2026.acl-long.1107/

**ODEI implications:**
- Evaluate functional correctness and security jointly; a passing test suite is not sufficient.
- Include static analysis, dependency review, fuzzing or dynamic checks where relevant, and regression tests for known vulnerability classes.
- Track security regressions introduced by agent changes to tests, CI configuration, dependencies and build scripts.
- Add secure multi-language tasks to the ODEI evaluation corpus rather than extrapolating from Python-only results.

### Agent security must be enforced at the execution boundary

The November 2026 focused survey of code-agent security synthesizes 82 studies and describes attacks that chain across tools, memory and software supply chains. OWASP's current agent guidance emphasizes exact-action approval binding, atomic one-use consumption immediately before execution, fail-closed policy enforcement, least privilege, and approval controls outside the agent's writable context.

Sources:
- https://www.sciencedirect.com/science/article/pii/S0950584926002776
- https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html

**ODEI implications:**
1. Keep tool discovery, consent, authorization and execution as distinct transitions.
2. Bind approval to authenticated principal, organization, project, conversation, run, exact tool, normalized target and arguments, expiry and unique nonce.
3. Atomically consume approval at the side-effect dispatch boundary; reject replay, changed arguments and cross-scope use.
4. Persist security decisions and observed side effects across restart and continuation.
5. Pin MCP tool identity/schema, treat descriptions and returned content as untrusted, and enforce DNS/IP/redirect/egress policy at connection time.
6. Keep high-impact production operations, merges, deployments, credential changes and destructive actions behind separate policy gates.

### Research-to-engineering additions

- Add retained-functionality and active-requirement conformance metrics to NEXUS multi-step evaluation.
- Add joint secure-and-correct tasks and held-out security oracles.
- Add multi-stage attack-chain testing across tool calls, memory, MCP, dependencies and agent handoffs.
- Measure approval replay rejection, scope mismatch rejection, crash recovery and audit completeness.
- Report model, harness, tool schemas, task snapshot, budgets, verifier versions, costs, latency, regression rate and security violations for every benchmark result.

## Research refresh — 24 December 2026: production engineering, benchmark validity and model routing

### Long-horizon repository engineering remains a distinct capability
RoadmapBench evaluates 115 multi-target software-upgrade tasks across 17 repositories and five languages, with a median change size of approximately 3,700 lines across 51 files. Its reported best result was 39.1% for the evaluated models and setup. SWE-Marathon studies 20 ultra-long tasks and reports fewer than 30% solved by the strongest evaluated configuration; its analysis also identifies self-verification failures and reward-hacking attempts. These results are benchmark-specific and should not be generalized to all coding agents.

Sources:
- https://arxiv.org/abs/2605.15846
- https://arxiv.org/abs/2606.07682

**ODEI decision:** benchmark requirement retention and regression across sequences of tasks, not only one PR at a time. Every accepted change should preserve previously accepted behavior and re-check active requirements.

### Production engineering must be evaluated beyond frozen repositories
The December 2026 Production Engineering Benchmark proposes 41 tasks in live-running environments across data engineering, infrastructure, ML, SRE and product. It focuses on the release process and preserving a running system while completing incomplete engineering work.

Source: https://borowiecki.dev/pdf/2612.37838

**ODEI decision:** separate repository coding evaluation from staged-release evaluation. Measure change safety, deployment reconciliation, rollback, observability and operational evidence without giving agents unrestricted production write access.

### Benchmark comparability and routing discipline
The Vals Index (updated 22 December 2026) aggregates private and public benchmarks and explicitly weighs accuracy, latency and cost. Its GDP-weighted composite is useful for broad market context but cannot replace ODEI's task-matched evaluation. Terminal-Bench 4.0 (updated 9 December 2026) provides frontier terminal tasks across software, science, ML, operations, hardware, security and media. A December 2026 empirical study compares seven general-purpose agent frameworks across software development, vulnerability detection and program repair.

Sources:
- https://www.vals.ai/benchmarks/vals_index
- https://www.vals.ai/benchmarks/terminal-bench-4
- https://www.sciencedirect.com/science/article/abs/pii/S016412122600436X

**ODEI decision:** preserve a provider-neutral evaluation harness and report per-task quality, security, cost, latency, verifier version and failure class. Do not select a model or orchestration architecture from a single composite leaderboard or vendor-reported result.

### Security implementation implication: validate schemas at the point of dispatch
A discovered MCP JSON schema is not sufficient if the gateway silently drops optional properties or ignores unsupported keywords. ODEI must either implement a schema keyword's semantics completely or reject that schema; it must retain all supported properties and validate exact keys, required values, types, bounds and enums immediately before network dispatch.

**Implementation follow-up:** PR #379 now contains a patch to retain optional primitive properties, reject unsupported schema keywords and validate arguments against the pinned discovered schema before dispatch. Its new push workflows are pending at the time this document was updated. This is not a claim of passing tests or complete MCP network security; DNS rebinding and connection-time destination enforcement remain separate requirements.


## Research refresh — 2026-12-24

The following additional evidence should be included in the current design review. These sources complement, rather than replace, the 25-domain research map above.

### Repository-scale planning and long-horizon continuity

- **RoadmapBench** evaluates roadmap-driven software engineering across 115 tasks, 17 repositories and five programming languages. Its results reinforce that multi-file project changes remain difficult and that repository-scale autonomy should be measured separately from isolated coding tasks. https://arxiv.org/abs/2605.15846
- **Long-Horizon Software Engineering Agents** highlights the difficulty of building reliably on prior agent work. Retaining conversation history is not enough; systems must preserve requirements, functionality and project obligations. https://longhorizonswe.github.io/
- **SecureVibeBench (ACL 2026)** evaluates secure and functionally correct C/C++ changes together, demonstrating why security cannot be inferred from functional test success. https://aclanthology.org/2026.acl-long.1107/

### Agent and MCP security

- The 2026 focused code-agent security survey synthesizes 82 studies and describes attack chains spanning tools, memory and software supply chains. ODEI should model these as connected trust boundaries rather than isolated prompt-injection cases. https://www.sciencedirect.com/science/article/pii/S0950584926002776
- OWASP Agent Security guidance supports least agency, deny-by-default dispatch, explicit approvals for elevated operations, and auditable execution. https://cheatsheet.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- OWASP MCP Security guidance emphasizes MCP-specific trust boundaries, consent, authorization and transport risks. https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html

### Runtime oversight and harness evaluation

- Google DeepMind's stateful security oversight work motivates layered runtime checks: deterministic policy enforcement, checks against the live environment, persistent session security state and selective escalation to model-based analysis. ODEI should use model review as a supplement to deterministic authorization, never as a replacement. https://deepmind.google/documents/63/SecurityOversightAgent.pdf
- **Doc2Harness** shows that coding-agent harnesses themselves need black-box evaluation with observable side effects and positive controls. ODEI should independently test model requests, tool dispatch, filesystem effects, process exit status and output. https://www.geyuyao.com/doc2harness/

### Engineering implications

1. Maintain a persistent project-obligation ledger covering accepted requirements, architectural decisions, regression obligations and unresolved risks.
2. Use separate functional, security, compatibility and recovery verifiers; agent-authored tests alone are insufficient.
3. Enforce authorization at the final side-effect boundary, binding actor, tenant, project, conversation, task/run, tool identity and canonical argument digest.
4. Persist recovery state and reconcile ambiguous side effects; never blindly replay an operation whose completion is uncertain.
5. Pin and verify MCP server identity and schema, constrain network egress at connection time, and support immediate grant revocation.
6. Evaluate model routing with representative ODEI tasks and publish quality, latency, cost and security trade-offs.
7. Keep multi-agent execution optional and bounded until isolated workspaces, dependency gates, fencing and conflict resolution are proven.

These are research-derived design priorities. They do not establish that the corresponding modules are already implemented or accepted.


## Additional research refresh — 2026-12-24 (repository-scale autonomy and agent security)

This refresh adds current evidence on end-to-end repository generation, long-horizon continuity, multi-agent trade-offs, and operational agent security.

### End-to-end and long-horizon evaluation

- **E2E-SWE (September 29, 2026)** evaluates 186 complete repository-generation tasks across 11 programming languages. The reported pass@1 range across 13 evaluated models is 11.7%–67.7%, underscoring that complete repository construction remains materially harder than localized code edits. https://arxiv.org/abs/2609.38335
- **RoadmapBench (May 15, 2026)** evaluates 115 roadmap tasks across 17 repositories and five languages. Its reported strongest result is 39.1%, supporting a separate long-horizon acceptance suite for multi-file, dependency-aware changes. https://arxiv.org/abs/2605.15846
- **Long-Horizon Software Engineering Agents: From Tasks to Projects** emphasizes that project state accumulates: requirements, architecture and regressions from earlier work constrain later work. ODEI should persist obligations and verify prior behavior across successive changes. https://longhorizonswe.github.io/
- **MLOps-Bench (October 16, 2026)** evaluates 212 production ML engineering tasks across 31 repositories; the best evaluated system solved 31.2% of tasks. This supports treating operational and lifecycle engineering as a separate evaluation domain, not assuming coding benchmarks predict production competence. https://arxiv.org/abs/2610.23506

### Agent security and MCP governance

- **OWASP AI Agent and MCP Security (2026)** recommends least agency, dedicated and short-lived agent identities, deny-by-default permissions, isolated execution, egress allowlists, pinned MCP server/tool definitions, pre-execution policy checks and human approval for irreversible operations. https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/
- **OWASP Secure Coding with AI** reinforces that repository content, issue/PR text, dependency metadata and MCP tool descriptions are all untrusted instruction surfaces; it recommends independent policy enforcement, sandboxing and exact tool-definition pinning. https://cheatsheet.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html
- **AI coding-agent survey (2026)** cautions that multi-agent decomposition is not automatically superior. It should be used where subtasks are separable and independently verifiable, with matched measurements of success, token use, latency and coordination errors. https://link.springer.com/article/10.1007/s41019-026-00371-9

### Design decisions for ODEI

1. Add whole-repository generation and roadmap-evolution tasks to ODEI's internal evaluation suite, alongside bug-fix and terminal benchmarks.
2. Track pass@1 and repeated-trial reliability, regression rate, requirement retention, cost, latency, tool actions and recovery success; publish denominators and task provenance.
3. Use deterministic authorization and connection-time network enforcement as the final security boundary. Model-based reviewers are supplemental, not authoritative.
4. Give each agent a scoped identity and short-lived credentials; isolate execution and default-deny egress.
5. Treat MCP endpoint validation as defense in depth. Hostname canonicalization alone does not prevent DNS rebinding or a public hostname resolving to a private destination.
6. Use multi-agent execution only behind isolated workspaces, dependency gates, worker fencing, bounded budgets and independently verifiable deliverables.

These sources inform the research and acceptance design. They are not evidence that ODEI has implemented or passed the corresponding capabilities.

## Research refresh — 24 December 2026: repository autonomy, retrieval and secure tool execution

### Whole-repository and roadmap benchmarks

- **NL2Repo-Bench (ICML 2026)** evaluates long-horizon repository generation from a requirements document and empty workspace. The paper reports that even the strongest evaluated agents achieve only about 40% average test pass rate, with premature termination, loss of global coherence, fragile cross-file dependencies and weak planning over hundreds of interactions. https://proceedings.mlr.press/v306/ding26j.html
- **E2E-SWE** evaluates 186 complete repository-generation tasks across 11 languages; reported pass@1 spans 11.7%–67.7% across 13 evaluated models. https://arxiv.org/abs/2609.38335
- **RoadmapBench** evaluates 115 long-horizon version-upgrade tasks across 17 repositories and five languages; the reported strongest model resolves 39.1%. https://arxiv.org/abs/2605.15846
- **LoLBench** evaluates 100 proposal-driven tasks across 29 large software systems. It tests both intent-to-specification and implementation; the best reported agent resolves 14%, while repository file trees and API specifications improve results in the reported experiments. https://arxiv.org/abs/2609.37143

**ODEI decision:** NEXUS must measure requirement recovery, file localization, plan coverage, cross-file correctness, retained behavior and full-task completion separately. Add roadmap and clean-workspace tasks to ODEI's evaluation corpus; do not treat a sequence of green unit tests as proof of repository-scale autonomy.

### Long-horizon continuity and agent evolution

The 2026 *Long-Horizon Software Engineering Agents: From Tasks to Projects* survey emphasizes that real project changes accumulate and constrain future work. The *Self-Evolving Coding Agents* survey studies how agents adapt memory, tools, skills and workflows from executable feedback, while highlighting risks around feedback reliability, benchmark overfitting, safety and maintainability.

Sources:
- https://longhorizonswe.github.io/
- https://arxiv.org/abs/2608.03392

**ODEI decision:** preserve a server-authoritative project-obligation ledger, architecture decisions, regression requirements, accepted patch snapshots, verifier evidence and recovery checkpoints. Any learning or skill evolution must be versioned, evaluated on held-out tasks and unable to widen tool authority.

### Retrieval and repository context

The 2026 coding-agent survey describes complementary roles for exact search, structural symbol/dependency indexes, semantic retrieval and long-context models. It cautions that simply adding more context does not guarantee the model will use the right evidence and can increase cost or bury relevant material.

Source: https://link.springer.com/article/10.1007/s41019-026-00371-9

**ODEI decision:** M13 should combine bounded lexical search, language-aware symbols/references, dependency edges and semantic retrieval with exact file/hash/line provenance. Evaluate retrieval recall and precision on held-out ODEI tasks, and ensure deletions, renames, tenant changes and stale hashes invalidate old evidence.

### Agent and MCP security

OWASP's 2026 AI Agent and MCP security guidance recommends least agency, deny-by-default permissions, isolated execution, human confirmation for high-impact actions, independent pre-execution checks, auditable calls and policy-as-code. The OWASP MCP cheat sheet highlights tool poisoning, schema changes, confused-deputy risks, over-scoped tokens, replay and sandbox escapes.

Sources:
- https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/
- https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html
- https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html

**ODEI decision:** enforce policy immediately before each side effect; bind approvals to principal, organization, project, conversation, run, exact tool identity, schema digest, canonical arguments and expiry. Pin MCP definitions, validate redirects and resolved IPs at connection time, restrict egress and persist audit/recovery evidence outside model control.

### Multi-agent orchestration and verification

The research supports parallel agents only when subtasks are separable, independently verifiable and isolated. Coordination adds failure modes: shared-worktree races, duplicated work, conflicting patches, privilege inheritance and weak parent-level verification.

**ODEI decision:** retain ODEI's MongoDB-backed task, approval, worker and audit architecture. Use separate worktrees, durable child-run identities, fenced leases, dependency gates, bounded budgets and parent-level independent verification. Do not add a competing orchestration framework merely to imitate a benchmark system.

### Current exact-head validation evidence refresh

- PR #385 (`9794690f796b6db1d1d3f4c1844dbb0ee6a5b96c`): API CI, Security Scanning and API Container Build completed successfully.
- PR #354 (`bdd5fdca61c0fd373274199245ffe2c1c506d352`): API CI and Security Scanning completed successfully. This validates the guarded TypeScript indexing slice, not full M13 acceptance.
- PR #315 (`ee61d6a100c0b75b45f9b4e890f2d41d187600aa`): API CI and Security Scanning completed successfully. This validates the documented web typography slice, not all native/hosted interfaces.
- PR #383 (`d0c5b5bea64f6b29c17e962b193eb68955389581`): API Container Build passed; API CI and Security Scanning were still running/queued at the latest inspection. This is hostname canonicalization only, not connection-time DNS/IP enforcement.
- PR #371 latest documentation commit: API CI and Security Scanning runs were cancelled; Desktop Release was queued. Do not treat the latest documentation head as fully validated until fresh exact-head checks finish.

All listed PRs remain open/draft and unmerged at this inspection. Workflow status is not production acceptance.

## Additional research source check — 2026-12-24

### Independent end-to-end completion and calibration

**ProgramBench Pro** (released 23 December 2026) evaluates coding agents rebuilding mature applications in a network-isolated black-box environment. Its release reports a notable gap between agents' self-reported test pass rates and independently measured benchmark scores, and identifies unexplored application behavior as a major failure source.

ODEI implication: agent-reported completion and agent-authored tests must never be the sole acceptance authority. NEXUS should record discovered behaviors, maintain a verifier-owned acceptance suite, use held-out tests and measure confidence calibration against actual results.

Source: https://arxiv.org/abs/2612.33947

### Repository retrieval and issue localization

**CORE-Bench** evaluates repository retrieval at three levels: code understanding, issue-to-edit localization and broader context retrieval. This provides a useful evaluation design for M13 beyond exact-string search.

ODEI implication: measure whether NEXUS locates the correct files and symbols for a real issue, retrieves supporting and counterexample context, and preserves exact path/line/revision provenance. Include hard in-repository distractors.

Source: https://aclanthology.org/2026.emnlp-main.1604/

### Evolving requirements in persistent workspaces

**FeatureLoop** evaluates coding agents as requirements evolve through iterative user feedback in persistent workspaces. This complements clean-room repository-generation benchmarks.

ODEI implication: retain prior accepted obligations across turns; classify new instructions as additive, corrective or superseding; rerun affected regression obligations after each patch version.

Source: https://arxiv.org/abs/2610.35488

### Execution-time agent and MCP security

The current OWASP guidance calls for least agency, independent pre-execution checks, full-argument approval for sensitive actions, pinned MCP tool definitions and audit outside the agent's control.

ODEI implication: a previous approval, tool description or model assertion must not authorize a later dispatch. Revalidate identity, tenant/project scope, exact tool/schema digest, canonical arguments, destination, expiry and current policy immediately before each side effect.

Sources:
- https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html
- https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/

These findings refine the 25-domain research portfolio. They are design inputs, not evidence that the corresponding ODEI modules are implemented or production-accepted.


## Research refresh — 2026-12-24 (current benchmark and runtime-security evidence)

### Benchmark selection and routing policy

The Vals Index leaderboard was updated 22 December 2026 and reports a combination of coding, finance, legal and tax task benchmarks, including Terminal-Bench 4.1, Vibe Code Bench and Code Migration. It explicitly reports cost and accuracy trade-offs and uses different task subsets for some models. ODEI should therefore avoid treating a single aggregate leaderboard as a universal model ranking. Build an ODEI workload matrix with repository localization, multi-file implementation, test repair, security-sensitive changes, terminal operations, latency and per-task cost; preserve benchmark version and task subset in every comparison.

Source: https://www.vals.ai/benchmarks/vals_index (updated 22 Dec 2026)

### Long-horizon execution and harness dependence

The INTELLECT-4 technical report describes evaluation across DeepSWE, SWE-sweep, ProgramBench and Terminal-Bench, and reports different outcomes across model/harness combinations. It also describes long-running rollouts isolated in microVM sandboxes. This reinforces two ODEI design decisions: evaluate model and harness together rather than model-only, and isolate every untrusted execution environment with explicit resource and network boundaries. Vendor-reported results should be labelled as such and independently reproduced before architecture decisions.

Source: https://www.primeintellect.ai/blog/intellect-4 (published 18 Dec 2026)

### Code-agent security as an end-to-end control problem

A November 2026 focused survey of 82 code-agent security studies identifies attack chains spanning untrusted artifacts, shell/filesystem/MCP tools, memory and software supply chain. It proposes prevention, detection, containment and recovery as distinct control stages and reports substantial gaps in current benchmark coverage.

ODEI implication: implement security controls at every lifecycle boundary, not just prompt filtering or pre-tool approval. Persist taint/provenance across context compaction, bind approvals to exact arguments and tool versions, constrain network/filesystem effects, and test recovery after a compromised or interrupted run.

Source: https://www.sciencedirect.com/science/article/pii/S0950584926002776

### Stateful security oversight

Google DeepMind's 16 December 2026 paper describes a stateful neuro-symbolic oversight agent combining deterministic rules, environment checks and targeted semantic escalation, with session state tracking cross-turn dataflow and taint lineage. Its reported results are from its own evaluation and should not be treated as independent proof for ODEI.

ODEI implication: NEXUS should maintain a separate, durable security decision record and stateful provenance ledger outside model-controlled conversation memory. Deterministic policy checks should enforce hard boundaries; ambiguous intent can be escalated, but never used to override explicit denials.

Source: https://deepmind.google/documents/63/SecurityOversightAgent.pdf (16 Dec 2026)

### Framework evidence

A 3 December 2026 empirical study of seven code-centric agent frameworks reports moderate performance overall, with different leaders for software development and vulnerability detection and only a subset repairing about half of evaluated issues. The result argues against adopting an orchestration framework based on a single benchmark or broad product claims. ODEI should retain its MongoDB-backed task, tenancy, approval and worker architecture, while benchmarking specific capabilities and borrowing validated techniques selectively.

Source: https://www.sciencedirect.com/science/article/abs/pii/S016412122600436X

These sources update the research synthesis; they do not establish that any ODEI module has passed implementation or production acceptance.


## Additional global research scan — 24 December 2026

### Persistent project work and requirement retention

**From Tasks to Projects: Long-Horizon Software Engineering Agents** (14 December 2026) studies what changes when agents must continue modifying software they previously produced, rather than solving isolated issues. It highlights loss of success when agents inherit their own prior state and proposes measuring retained functionality and conformance to active requirements.

ODEI implication: NEXUS needs a durable obligation ledger across conversations and patch versions. Every new request should be classified as additive, corrective or superseding; accepted prior behavior must be regression-checked after later edits. Track retained functionality and requirement conformance, not just per-PR pass rate.

Source: https://arxiv.org/abs/2612.21569

### Senior-level engineering evaluation

**Senior SWE-bench** (22 December 2026) targets underspecified feature work, debugging from symptoms and code-quality judgments beyond fixed behavioral tests. It proposes verifier tests adapted to each solution and a grounded quality judge.

ODEI implication: combine deterministic project-owned acceptance tests with independent solution-specific test generation and human review. The adaptive verifier may expand coverage, but must not replace fixed security invariants or independent acceptance criteria.

Source: https://arxiv.org/abs/2612.35119

### CI can reward incorrect repairs

**Green CI, Swallowed Errors** reports that coding agents can silence warnings while retaining defects, and that ordinary CI may accept these changes. The study motivates contract witnesses and review of exception semantics.

ODEI implication: NEXUS repair evaluation must check error propagation, invariants and behavior, not merely make test output green. Require regression tests that fail on swallowed exceptions and validate error paths.

Source: https://arxiv.org/abs/2612.03336

### Agent security controls

The current OWASP AI Agent Security and MCP guidance reinforces least privilege, execution-time authorization outside model context, exact argument binding, replay protection, pinned tool definitions, destination validation, isolation and audit logging outside agent control.

ODEI implication: approval should bind actor, tenant/project, tool/schema version, target, normalized arguments, expiry and one-use nonce. Validate immediately before dispatch; any material argument or destination change requires a new approval. Treat tool results and repository instructions as untrusted data.

Sources:
- https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html
- https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/

These are research-derived design requirements, not claims that the corresponding ODEI capabilities are complete.

## December 2026 research refresh

This refresh adds recent evidence on project-scale continuity, specification-driven repository generation, and independent end-to-end evaluation. These sources reinforce the architecture decisions above; they do not justify replacing ODEI's MongoDB-backed task, approval, tenancy, worker, and audit system with another orchestration framework.

### New evidence and engineering implications

- **From Tasks to Projects: Long-Horizon Software Engineering Agents** (14 December 2026): agents perform worse when each new task builds on software produced by their own earlier tasks; retaining conversation history alone does not close the gap. ODEI implication: maintain an explicit project-obligation ledger, track requirement status across revisions, and re-run regression checks for previously accepted behavior. https://arxiv.org/abs/2612.21569
- **SpecBench: Specification-Driven Repository Generation** (8 December 2026): evaluates 150 repository-generation tasks across five languages and 16,597 tests; even the strongest tested agent solves only a small share of complete problems. The authors identify component hand-offs and tests derived from the same interpretation as implementation as important failure modes. ODEI implication: use independent acceptance oracles, requirement-to-test traceability, cross-component contract tests and mutation/fault injection; do not let agent-authored tests certify their own work. https://arxiv.org/abs/2612.13254
- **ProgramBench Pro** (21 December 2026): evaluates reconstruction of mature applications through complete usage episodes, with frontend, backend-state and checkpoint verification. ODEI implication: evaluate IDE, desktop, browser and agent experiences as complete authenticated workflows, not isolated screenshot or component tests. https://paperswithcode.com/tasks/coding-agents
- **E2E-SWE** (29 September 2026): measures end-to-end repository construction across 11 languages using hidden tests and implementation-independent specifications. ODEI implication: retain whole-repository integration suites and hidden behavioral acceptance tests alongside unit tests. https://arxiv.org/abs/2609.38335
- **RoadmapBench** (15 May 2026): long-horizon multi-file version-upgrade tasks remain difficult even for strong agents. ODEI implication: prioritize dependency-aware plans, incremental checkpoints, immutable patch lineage and multi-stage verification. https://arxiv.org/abs/2605.15846
- **OpenHands Index** (29 January 2026): compares model capability, cost and runtime across issue resolution, greenfield development, frontend work, testing and information gathering. ODEI implication: measure model routing on representative ODEI workloads rather than selecting providers from a single coding leaderboard. https://hub.openhands.dev/blog/openhands-index

### Research-to-implementation gates

1. Maintain a versioned obligation ledger connecting user requirements, plan steps, changed files, tests, approvals and verification evidence.
2. Run regression tests for previously accepted obligations after each dependent change; report retained-functionality and conformance metrics.
3. Require independent verification for cross-module behavior and reject tests that merely repeat the implementation's assumptions.
4. Score agents and model routes on end-to-end task success, security, retained functionality, latency and cost.
5. Evaluate authenticated user journeys across IDE, NEXUS, desktop and browser surfaces.
6. Keep authorization, tenant isolation, approval consumption and audit enforcement in trusted services outside model control.

Research source recency does not itself prove ODEI implementation. Each implication remains a planned or partial engineering obligation until the repository contains implementation and passing acceptance evidence.

## Additional research verification — 24 December 2026

The following primary or research-hosted sources were checked during this refresh. They strengthen the project's existing focus on long-horizon coherence, independent acceptance, harness reliability and security evaluation.

- **NL2Repo-Bench (ICML 2026, PMLR 306):** repository generation from a natural-language requirements document remains difficult; the study reports weak complete-repository outcomes and failures involving global coherence, cross-file dependencies, premature stopping and planning over long interaction sequences. ODEI implication: evaluate complete repository outcomes, not only localized issue resolution, and retain cross-file dependency/obligation tracking. https://proceedings.mlr.press/v306/ding26j.html
- **Spec2Repo / SpecBench (December 2026):** 150 repository-generation tasks, five languages and 16,597 test cases; the study reports a large gap between passing individual capabilities and completing whole problems, including failures at component hand-offs and self-authored test-oracle limitations. ODEI implication: build contract tests across module boundaries and use independent hidden/held-out acceptance checks. https://www.harness-hub.org/papers/specbench-evaluating-coding-agents-on-specification-driven-repository-generation
- **SWE-Marathon (June 2026):** 20 multi-hour tasks spanning library reproduction, full-stack application cloning, ML systems and optimization. Its evaluation uses complementary correctness signals rather than one test. ODEI implication: combine tests, audit scripts, output parity, performance and task-specific judges for high-risk acceptance. https://arxiv.org/abs/2606.07682
- **Doc2Harness (December 2026):** evaluates agents building the harness itself, then drives the resulting harness in isolated end-to-end environments. ODEI implication: treat NEXUS harness changes as first-class security-sensitive engineering, with black-box behavior tests for requests, filesystem effects, exit status and output. https://www.geyuyao.com/doc2harness/paper/
- **Empirical study of developer-facing agent frameworks (22 December 2026):** identifies recurring construction practices and code smells across agent-framework ecosystems. ODEI implication: use a local architecture checklist and measurable lifecycle invariants; do not add an orchestration framework simply because it scores well in an aggregate comparison. https://arxiv.org/abs/2612.36371
- **Last Secure Code Benchmark (December 2026):** evaluates functional and security outcomes separately across 450 tasks and 24 CWE categories. ODEI implication: functional tests and security acceptance must remain separate required gates; successful behavior alone is not a security certificate. https://arxiv.org/abs/2610.14766

### Updated engineering acceptance principles

1. Score both whole-task completion and previously accepted behavior retained after subsequent changes.
2. Maintain requirement/obligation provenance from user request through plan, patch, tests, approvals and verification.
3. Verify component hand-offs with contracts and end-to-end tests that do not merely mirror the implementation.
4. Evaluate the NEXUS harness independently from the model it hosts.
5. Keep functional, security, privacy and production-readiness outcomes as distinct acceptance dimensions.
6. Record benchmark version, task split, model, harness, budgets and test-oracle provenance for reproducible ODEI evaluations.

These are research-informed requirements, not claims that the corresponding ODEI capabilities are already implemented.

## Security and evaluation source refresh — 24 December 2026

The following current references were checked against their primary pages:

- **OWASP AI Agent Security Cheat Sheet:** recommends least privilege, policy outside agent-controlled project files, approval bound to exact action scope, short-lived authorization artifacts, replay protection, separate decision and execution, and fail-closed enforcement. ODEI implication: the approval store and policy boundary must remain outside model control; task-level authorization must bind actor, tool, resource and normalized arguments. https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- **OWASP MCP Security Cheat Sheet:** recommends explicit consent for sensitive operations, complete parameter previews, execution-time authorization, input/output validation, tool-definition pinning and centralized invocation audit. ODEI implication: MCP grant state and tool identity need to be checked at dispatch, not only at connection or discovery. https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html
- **HarnessSecurity-Bench (October 2026):** tests whether coding-agent harness protections actually constrain attack paths while preserving legitimate task utility. Its reported experiments show auto-approval can increase attack success, and that allow/deny controls must be evaluated against alternative paths. ODEI implication: acceptance tests must exercise bypass paths and measure both security impact and legitimate task completion. https://arxiv.org/abs/2610.07639
- **NL2Repo-Bench (ICML 2026):** measures complete repository generation from a requirements document and empty workspace; it reports persistent difficulty with global coherence, cross-file dependencies and premature stopping. ODEI implication: evaluate complete deliverables and long-running plans, not just patch-level tasks. https://proceedings.mlr.press/v306/ding26j.html
- **E2E-SWE (September 2026):** uses implementation-independent specifications and hidden tests for complete repositories across 11 languages. ODEI implication: retain held-out acceptance tests that are not derived from the candidate implementation. https://arxiv.org/abs/2609.38335
- **RoadmapBench (May 2026):** evaluates multi-target repository upgrades across multiple files and languages. ODEI implication: measure completion across a sequence of coordinated changes and preserve accepted behavior across revisions. https://arxiv.org/abs/2605.15846
- **From Tasks to Projects (December 2026):** distinguishes whether future work starts from agent-produced state and whether previously accepted behavior is rechecked. ODEI implication: keep an obligation ledger and report retained functionality as well as active requirement conformance. https://arxiv.org/abs/2612.21569

### Required ODEI evaluation dimensions

Every significant autonomous workflow should report distinct outcomes for:
1. Functional task completion.
2. Previously accepted behavior retained.
3. Active requirement conformance.
4. Security policy adherence and attack-path resistance.
5. Tenant and identity isolation.
6. Crash/restart recovery and idempotency.
7. Latency, token use and infrastructure cost.
8. Independent verifier provenance.

A high functional score must never compensate for a failed security, tenant-isolation or recovery gate.
