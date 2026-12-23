# ODEI Studio Autonomous Engineering Update — 2026-12-23

## Scope

This update records repository work performed against `helloinnovators1/odeistudio`. It supplements the 30-module catalogue and 25-domain global research programme; it does not replace their acceptance criteria.

## New NEXUS dispatch acceptance work

Pull request [#377](https://github.com/helloinnovators1/odeistudio/pull/377) adds MongoDB replica-set integration tests to the dependency-gated execution workflow:

- Reject execution runs belonging to another organization or project.
- Reject runs owned by a different authenticated requester.
- Reject stale/nonexistent execution-run references.
- Reject runs already claimed by another worker.
- Assert rejected workflow creation leaves no partial parallel group/job rows and no unintended dispatch gate.
- Simulate an expired predecessor lease and a worker restart using a newly constructed store.
- Verify the previous worker's lease token is fenced.
- Verify a dependent run remains blocked until the replacement worker records predecessor completion.

The tests require `MONGODB_TEST_URI` against a MongoDB replica set. Their presence in the branch is not proof that the integration tests executed successfully.

## Exact-head CI observation and remediation

Initial PR #377 head `361bc8ec580e477c22059a1c19852eb565675056` produced:

- API CI run `51286393268`: success.
- API Container Build run `51286393241`: success.
- Security Scanning run `51286393249`: failure.

The security failure was isolated to the Desktop dependency audit. Its npm audit found high-severity `plist <5.0.1` and vulnerable nested `semver 7.0.0–7.8.5` resolutions. Secret scanning, CodeQL, Python dependency audit and Web dependency audit all passed.

A follow-up commit `579a5076e059863b2f6807233dec9e88a000bf89` updates `apps/desktop/package.json` to carry the already-audited overrides used by the dependency-remediation work:

- `plist: 5.0.1`
- `semver: 7.8.6`
- `node-gyp: ^13.2.0`, including the nested `@electron/rebuild` override
- `tar: 8.0.5`
- existing `minimatch: ^11.0.9`

This is a remediation commit, not a verified fix yet. No workflow run had appeared for this new head when recorded. The desktop dependency audit must pass on the exact new head before the PR can be considered validated.

## Current PR state

- PR #377 is open and draft, stacked on PR #200.
- Latest known head: `579a5076e059863b2f6807233dec9e88a000bf89`.
- The latest PR metadata reported `mergeable=false`; investigate/reconcile the branch state before merge consideration.
- PR #200 remains open and unmerged; PR #377 must not be treated as a mainline implementation.
- Keep issue #195 open for transaction retry/unknown-commit acceptance, deletion-drain integration, competing-worker races and further fault injection.

## Parallel programme and safety boundaries

Continue the independent workstreams in the canonical tracker: NEXUS durable approvals/dispatch/recovery; repository indexing and retrieval; Companion transactional apply; tenant-scoped MCP; ODID and project isolation; OCI execution and worker fleet; MAC/MAD; IDE/desktop; model providers; browser QA and release governance.

Do not enable NEXUS write-capable tools until the live approval-to-execution lifecycle, restart recovery, worker fencing, independent side-effect verification and authenticated owner acceptance pass. Do not alter production MongoDB, credentials, network access, deployment traffic or production releases without the documented readiness and rollback gates.

## Status semantics

A source change is not a test result. A green workflow is not a merge. A merged change is not production acceptance. Record exact commit SHA and workflow evidence for each acceptance decision.
