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
