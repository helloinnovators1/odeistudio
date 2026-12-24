# ODEI Studio Autonomous Engineering Update — 2026-12-23

## Scope

This update records repository work performed against `helloinnovators1/odeistudio`. It supplements the 30-module catalogue and 25-domain global research programme; it does not replace their acceptance criteria.

## NEXUS dispatch acceptance work — PR #377

Pull request [#377](https://github.com/helloinnovators1/odeistudio/pull/377) adds MongoDB replica-set integration tests to the dependency-gated execution workflow:

- Reject execution runs belonging to another organization or project.
- Reject runs owned by a different authenticated requester.
- Reject stale/nonexistent execution-run references.
- Reject runs already claimed by another worker.
- Assert rejected workflow creation leaves no partial parallel group/job rows and no unintended dispatch gate.
- Simulate an expired predecessor lease and a worker restart using a newly constructed store.
- Verify the previous worker's lease token is fenced.
- Verify a dependent run remains blocked until the replacement worker records predecessor completion.

The API CI MongoDB integration job ran a real MongoDB 7.0 replica set (`rs0`), set `MONGODB_TEST_URI=mongodb://127.0.0.1:27017/?replicaSet=rs0`, verified transaction rollback and commit, and executed the configured integration suite: **34 tests passed in 6.93 seconds**. This confirms the configured MongoDB integration suite ran against a live replica set on this commit. It does not close all issue #195 acceptance: transaction retry/unknown-commit behavior, deletion-drain integration, broader competing-worker races and additional fault injection remain open.

### Exact-head validation

Latest PR #377 head: `579a5076e059863b2f6807233dec9e88a000bf89`.

- API CI run [51287751801](https://github.com/helloinnovators1/odeistudio/actions/runs/51287751801): success.
- API Container Build run [51287751928](https://github.com/helloinnovators1/odeistudio/actions/runs/51287751928): success.
- Security Scanning run [51287752055](https://github.com/helloinnovators1/odeistudio/actions/runs/51287752055): success.

The initial PR #377 head `361bc8ec580e477c22059a1c19852eb565675056` had a Security Scanning failure because the desktop npm audit found high-severity `plist <5.0.1` and nested `semver 7.0.0–7.8.5` resolutions. The follow-up commit `579a5076e059863b2f6807233dec9e88a000bf89` carries the dependency overrides: `plist: 5.0.1`, `semver: 7.8.6`, `node-gyp: ^13.2.0` (including nested `@electron/rebuild`), `tar: 8.0.5`, and `minimatch: ^11.0.9`. All three exact-head workflows now report success.

PR #377 remains open, draft and unmerged, stacked on PR #200. Keep issue #195 open for transaction retry/unknown-commit acceptance, deletion-drain integration, competing-worker races and further fault injection. The API CI `mongodb-integration` job log confirms the replica set was started and initialized, transaction rollback/commit were verified, and the configured MongoDB integration suite passed 34 tests. This is evidence for the configured suite only, not a complete sign-off of issue #195.

## Desktop compatibility reconciliation — PRs #371 and #373

PR #371 (`76a454715777cb714a08b25b146c6db77dff684a`) still has a recorded failed Desktop Release run `51167838221`. Passing checks on a separate PR do not transfer to #371.

PR #373 addresses the node-gyp 13.2/tar 8 compatibility failure on a clean-mainline branch. Latest exact-head `250f69e86f57a998c679a10148f26cfb6c8e08c9` has:

- API CI run [51175072926](https://github.com/helloinnovators1/odeistudio/actions/runs/51175072926): success.
- Security Scanning run [51175072963](https://github.com/helloinnovators1/odeistudio/actions/runs/51175072963): success.
- Desktop Release run [51175073083](https://github.com/helloinnovators1/odeistudio/actions/runs/51175073083): success.

PR #373 remains open and unmerged. Re-run the required workflows on #371's own current head after reconciling dependency ordering; #373's results are evidence for its own commit only.

## Other exact-head evidence

- PR #365 dependency remediation: previously rechecked exact-head API CI, Security Scanning, API Container Build and Desktop Release as successful. PR remains open/unmerged; verify its current head again before merge.
- PR #376 durable governed approval store: exact-head API CI, API Container Build and Security Scanning were successful on `89ee491012cc81c2a255bd3720a08236498898e5`. PR remains open/unmerged.
- PR #367 research/remediation documentation: Security Scanning run [51287790557](https://github.com/helloinnovators1/odeistudio/actions/runs/51287790557) succeeded on head `178991b3384d156c26c6bbed56f704177fd89d17`. This is a documentation-branch result, not product feature acceptance.

## NEXUS live approval-to-execution boundary

PR #376 supplies a MongoDB-backed approval-intent store with exact organization, project, task, run, actor issuer/subject, tool and canonical argument-digest binding; transactional one-use consumption; unique claim ownership; terminal completion fencing; and stale-claim transition to `recovery_required`.

It is not yet connected to the live `nexus_inspection` route. The route does not yet provide an approval consumer to `GovernedToolRegistry`; the runtime's synchronous consumer contract and async durable store need a deliberate integration design. Missing acceptance includes authenticated owner approval issuance, server-owned trusted approval envelope, encrypted continuation state, durable dispatch intent, atomic dispatch protocol, worker crash reconciliation and independent side-effect verification.

**NEXUS write-capable tools must remain disabled.** Do not bridge the interfaces with a permissive or process-local callback.

## Parallel programme and safety boundaries

Continue independent workstreams in the canonical tracker: NEXUS durable approvals/dispatch/recovery; repository indexing and retrieval; Companion transactional apply; tenant-scoped MCP; ODID and project isolation; OCI execution and worker fleet; MAC/MAD; IDE/desktop; model providers; browser QA and release governance.

Production remains NO-GO pending verification of the canonical MongoDB target, data/backup/migration state, transaction support, restricted network access and database-user scope. Do not seed or mutate an uncertain production database. Do not change production traffic, credentials or deployment settings without verified readiness and rollback gates.

## Status semantics

A source change is not a test result. A green workflow is not a merge. A merged change is not production acceptance. Record exact commit SHA and workflow evidence for each acceptance decision.


## Live repository re-check — 2026-12-23 (latest)

The following PR metadata and workflow records were re-fetched from GitHub for this update. All listed PRs remain open and unmerged.

| PR | Current head | Base | Current exact-head evidence | Interpretation |
|---|---|---|---|---|
| #365 | `d8cf4d33d41cc9c9fdf315dd8e782ef3a83714b6` | `main` | API CI, Security Scanning, API Container Build and Desktop Release passed (runs 51038968061, 51038968010, 51038968355, 51038968020) | Dependency remediation branch validated; not merged |
| #367 | `54ea46a1958835f51f7e0091c6ba761af833e88c` | `fix/nexus-and-dependency-audit-20261222` | Security Scanning run 51289037088 pending; five jobs queued (secret scan, web audit, desktop audit, Python audit, CodeQL) | Latest research addendum is not yet security-validated |
| #371 | `76a454715777cb714a08b25b146c6db77dff684a` | `main` | API CI and Security Scanning passed (51167838234, 51167838278); Desktop Release failed (51167838221) | Not green; do not borrow PR #373's result |
| #373 | `250f69e86f57a998c679a10148f26cfb6c8e08c9` | `main` | API CI, Security Scanning and Desktop Release passed (51175072926, 51175072963, 51175073083) | Desktop compatibility fix validated on its own branch |
| #376 | `89ee491012cc81c2a255bd3720a08236498898e5` | `fix/nexus-approval-consumer-retry-dependency-base-20261222` | API CI, API Container Build and Security Scanning passed (51244575694, 51244575689, 51244575763) | Durable approval store validated on feature branch; live route integration remains absent |
| #377 | `579a5076e059863b2f6807233dec9e88a000bf89` | `feat/project-deletion-drain-mainline-20261209` | API CI, API Container Build and Security Scanning passed (51287751801, 51287751928, 51287752055) | Dispatch acceptance tests validated on stacked feature branch |

### Dependency and integration observations

- PR #367 is based on PR #365's dependency-remediation branch; it is not a clean-mainline documentation PR. Merge order and branch ancestry must be reconciled before merging.
- PR #376 is based on the approval-consumer retry branch; preserve the prerequisite dependency and avoid merging a duplicate implementation from older retry branches.
- PR #377 is based on the project-deletion-drain integration line; it is not standalone mainline work. Review its dependency stack and unique test coverage before merging.
- PR #371 has its own failed Desktop Release workflow. PR #373's passing desktop matrix is a separate branch and does not clear that failure.
- The latest PR #367 security run is pending with five queued jobs. Do not report it as passed until all jobs complete successfully.

### Open acceptance register rechecked

- Issue #86 — project-scoped repository intelligence: keep open for multilingual indexing, persistent incremental updates, deletion propagation, tenant isolation, retrieval quality/provenance and authenticated UI acceptance.
- Issue #87 — Companion transactions: keep open for complete fault-boundary injection, concurrent modifications, platform parity and durable receipt/recovery acceptance.
- Issue #88 — governed NEXUS loop: keep open for end-to-end authorization, cancellation, isolated worker execution, test evidence, bounded repair and human acceptance.
- Issue #195 — dependency dispatch: PR #377 adds live replica-set tests; transaction retry/unknown-commit, deletion drain and broader concurrency/fault injection remain.
- Issue #265 — production MongoDB readiness: keep production NO-GO until canonical data target, backup/restore, transaction support, network restrictions and database-user scope are verified.
- Issue #84 — production deployment: API/ODID/worker production configuration and authenticated staging acceptance remain unverified.
- Issue #170 — project deletion lifecycle: do not enable deletion until execution drain, Companion barriers, archive validation, GridFS recovery and audit atomicity pass together.
- Issue #63 — protected-main acceptance: verify actual required check contexts and independent review with a demonstration PR.

## Research and benchmark programme — acceptance translation

The global research refresh now includes additional late-2026 signals from Doc2Harness, E2E-SWE, the harness-design empirical study, CompactionBench, Coding Agent Index methodology and RepoCBench. Translate them into a deterministic ODEI benchmark with:
- observable traces of model requests, tool authorization, durable state transitions, worker exits, filesystem effects, test commands/output and evidence artifacts;
- repository Q&A, bug-fix, feature-evolution, whole-repository, terminal and restart/recovery tasks;
- pass@1, regression rate, policy violation rate, unauthorized side-effect rate, recovery success, latency, token/cost and human-review rejection metrics;
- multilingual suites only for languages whose index, retrieval, reference and test pipelines are actually implemented;
- context-budget and compaction experiments that preserve provenance and rehydrate approval state from trusted storage.

Do not compare scores across unrelated benchmark distributions as if they were a single leaderboard. Pin model, harness, task set, time budget and verifier version for every ODEI run.

## Autonomous work boundary

Safe repository documentation, tests and isolated feature-branch changes may proceed independently. Do not merge stacked branches, change protected-main rules, alter production secrets/network/database/traffic, or enable NEXUS write-capable tools without their explicit acceptance gates and required owner/reviewer authorization.
