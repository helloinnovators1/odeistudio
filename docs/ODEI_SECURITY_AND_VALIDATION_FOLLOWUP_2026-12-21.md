# ODEI security and validation follow-up — 2026-12-21

## PR #327 — ODID PKCE callback security

Correction head: `ea9bbea07a46b9179792d8cf10e3ad820d43cd2d`.

- API CI run `50724766821`: all 8 jobs passed.
- Security Scanning run `50724766804`: all 5 jobs passed, including CodeQL Python and TypeScript.
- Desktop Release run `50724766803`: Windows, Linux and macOS packaging passed; GitHub release asset publication was skipped.
- Invalid callback state preserves the legitimate pending PKCE transaction. Only a fully state-bound callback consumes it.
- PR remains Draft/open/unmerged pending independent review. Production ODID issuer/client/resource/scopes and authenticated production acceptance remain outstanding.

Evidence comment: https://github.com/helloinnovators1/odeistudio/pull/327#issuecomment-7901528882

## PR #252 — training worker subprocess secret isolation

Security review found that the hardware capability probe inherited the entire parent environment when invoking `nvidia-smi` and `rocm-smi`. This could expose unrelated cloud/API credentials to external executables.

Correction:
- Resolve the executable in the parent process.
- Launch the child with only `LC_ALL=C`.
- Add a regression test that sets AWS/OpenAI secret variables and verifies neither is passed to the child.
- Preserve bounded timeout and captured output.

Latest head: `be1fa32f08264034567a78bdba357af2f10cf55e`.

Exact-head validation:
- Training Worker CI run `50728044083`: `isolated-worker-tests` completed successfully.
- Security Scanning run `50728044137`: this was an intermediate poll only; it was subsequently completed successfully (see the final exact-head result below).
- The dedicated worker tests passed; security scanning has not completed and is not counted as a pass.

Evidence comment: https://github.com/helloinnovators1/odeistudio/pull/252#issuecomment-7901546195

Training remains disabled. This package still does not provide VM/container isolation, OS-enforced resource quotas, shared multi-host fencing, framework-specific GPU allocation acceptance, remote artifact promotion, or production training orchestration.

## Production MongoDB gate

Fresh read-only Atlas inspection confirms:
- Production-named cluster `ODEICluster` is FREE and IDLE in AWS `AF_SOUTH_1`.
- Database `odei_studio` has 41 collections; all 41 returned zero documents.
- Project access list includes `0.0.0.0/0`.

No data, credentials, cluster settings or access rules were changed. Confirm the canonical production source, backup/restore evidence and deployment egress before any migration or traffic cutover. Evidence is recorded in issue #265, comment `7901072110`.

## Safety gates

- Keep NEXUS write-capable tools disabled until encrypted continuation, exact principal/project/tool/argument binding, atomic one-use approvals, lease fencing, restart recovery and independently verified results pass end-to-end tests.
- Keep training execution disabled until isolated worker enforcement, resource limits, signed worker identity, checkpoint/recovery, evaluation and artifact promotion pass.
- Do not promote production or alter the production database until source identity and backup/restore acceptance are verified.


## PR #255 responsive Studio/IDE validation refresh

Exact head `048897d34cbb90a48e30e8b6023354972feae3c3` completed:
- API CI run `50147773444`: 8/8 jobs passed, including web E2E and MongoDB integration.
- Security Scanning run `50147773459`: 5/5 jobs passed, including CodeQL Python/TypeScript and dependency/secret audits.
- Desktop Release run `50147773491`: Windows, Linux and macOS packaging passed; GitHub release asset publication skipped.

The web E2E viewport matrix includes mobile, tablet, short desktop and wide desktop sizes and checks horizontal overflow for Studio home and IDE entry. This is automated viewport evidence, not full authenticated real-device, keyboard/screen-reader or production acceptance. PR #255 remains Draft/unmerged. Evidence comment: https://github.com/helloinnovators1/odeistudio/pull/255#issuecomment-7901588110

## PR #252 security workflow latest poll

Security Scanning run `50728044137` has now created all five jobs. Secret scanning, Python dependency audit, desktop dependency audit and web dependency audit passed. CodeQL Python/TypeScript was still in progress at this intermediate poll; the later completed exact-head result below supersedes this snapshot. Dedicated Training Worker CI `50728044083` passed.


## PR #252 — completed exact-head security scan

A later poll confirmed Security Scanning run `50728044137` completed successfully:
- Secret scanning: passed.
- CodeQL Python and TypeScript: passed.
- Desktop dependency audit: passed.
- Web dependency audit: passed.
- Python dependency audit: passed.

Dedicated Training Worker CI run `50728044083` also passed (`isolated-worker-tests`). Latest PR head remains `be1fa32f08264034567a78bdba357af2f10cf55e`. Evidence comment: https://github.com/helloinnovators1/odeistudio/pull/252#issuecomment-7901608983

This is exact-head CI evidence for the subprocess environment-isolation change, not proof of production training isolation. OS-enforced sandboxing, quotas, multi-host fencing, GPU allocation acceptance, artifact promotion and recovery remain outstanding. Training execution remains disabled.

## Exact-head status refresh — other active work

- PR #308 head `f0b2686b2db96e6d67a31647d33dbaa2e7dbf313`: API CI, API Container Build and Security Scanning completed successfully. The API CI had 8 successful jobs; container build passed; security had 5 successful jobs.
- PR #303 head `a3e7f4022adf417a65c24a01637d55a55948177b`: API CI (8 jobs), API Container Build, Security Scanning (5 jobs) and Desktop Release (Windows/macOS/Linux packaging) passed; release asset publication skipped.
- PR #255 head `048897d34cbb90a48e30e8b6023354972feae3c3`: API CI (8 jobs), Security Scanning (5 jobs), and Windows/macOS/Linux packaging passed; release asset publication skipped.

All remain Draft/open/unmerged in the reviewed state. Passing PR workflows does not equal protected-main merge, production deployment or end-to-end acceptance.


## Repository-wide continuation audit — 2026-12-21

This entry reconciles the current workstream priorities against the open acceptance issues. It does not change production state.

### NEXUS governed tool lifecycle — issue #88
- Scope remains: typed/versioned tool registry; per-tool capability and schema validation; explicit durable lifecycle states; cancellation/idempotency/audit; deployment-owned build/test profiles; structured diagnostics; bounded repair iterations; and human review before merge/deployment.
- PR #308 closes a resumed Agent lease when request initialization aborts or persisted continuation state is malformed. Its recorded exact-head API CI (8 jobs), container build, and security scan passed in the prior evidence ledger. This is a targeted lease-cleanup correction, not completion of the approval-to-write lifecycle.
- Remaining acceptance: authenticated plan → owner approval → worker dispatch → durable continuation → proposal → second approval → Companion apply → fresh snapshot → isolated build/test → diagnostics → revised proposal → human acceptance; fault injection for restart, lease expiry, duplicates, concurrency, cancellation, timeouts and audit failures.
- Write-capable tools remain disabled until those gates pass.

### Companion multi-file transactions — issue #87
- Still requires exact per-file manifests and approval binding, durable journal/before-images, staged writes, ordered commit, reverse rollback, idempotent receipts, restart recovery, external-edit conflict detection, and Windows/POSIX path-handle protections.
- Required tests include injected failures at journal/write/rename/flush boundaries, traversal, symlink/reparse and hard-link cases, case-fold collisions, concurrent edits, and crashes before/during/after commit.
- No multi-file transactional completion is claimed by the current single-file apply foundations.

### Repository intelligence — issue #86
- Existing foundations include project-scoped indexed chunks, snapshot provenance/stale checks and exact/semantic search pathways; PR #192 adds bounded Python AST inspection only.
- Still required: language-aware parsing and references/dependency graphs, incremental indexing, generated/vendor/secret/binary exclusions, deletion propagation, multi-tenant isolation tests, measured retrieval quality and authenticated UI provenance acceptance.
- Semantic retrieval remains partial until a configured embedding provider/index is exercised end-to-end.

### Training worker — PR #252 final status correction
- Dedicated Training Worker CI run 50728044083 passed.
- Security Scanning run 50728044137 subsequently completed with all five jobs passed: secret scanning, CodeQL Python, CodeQL TypeScript, Desktop dependency audit, Web dependency audit and Python dependency audit.
- This verifies the PR's current subprocess-environment isolation change, not a production sandbox. Training stays disabled pending OS-enforced isolation, quotas, signed envelopes, multi-host lease fencing, checkpoint/recovery, evaluation and artifact promotion.

### Production and release gates
- MongoDB issue #265 remains a production NO-GO until canonical data-source identity, expected data state, migrations/indexes, transaction/change-stream support, backup/restore, egress restriction, least-privilege runtime users and authenticated non-production smoke tests are evidenced.
- No production database, network allowlist, credentials, traffic routing or Vercel deployment quota was modified or bypassed in this audit.
- Draft PRs remain open for independent review; green CI is not a merge or production-acceptance signal.
