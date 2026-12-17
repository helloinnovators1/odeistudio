# ODEI Studio Operational Gap Register — 2026-12-12

**Scope:** ODEI Studio, with immediate priority on the NEXUS Chat Panel and governed autonomous-agent lifecycle.  
**Purpose:** Turn existing implementation and CI evidence into a sequenced, auditable completion queue. This register does not treat a green CI run, a configured secret, or an open PR as production acceptance.

## Follow-up verification — 2026-12-17

This section supersedes earlier status observations where they conflict. It records the exact state inspected during the 2026-12-17 continuation; it does not mark the release gates below complete.

### GitHub pull requests and CI

- **PR #250 — model-training foundation:** head `295e5ed5eb51776004907e38c3389a105922f84f`. API CI passed all eight jobs (web, Ubuntu/Windows Python 3.10/3.12, desktop security, MongoDB integration and production-smoke script); API container build passed; Security Scanning passed all five jobs. Desktop packaging is not complete: Linux passed, Windows was still running, and macOS was queued at the last poll. No independent review was present in the inspected review collection. Auto-merge enablement was attempted but the GitHub action returned an error; do not assume it is enabled.
- **PR #251 — isolated training worker:** the original branch remained 6 commits behind and 38 ahead of its updated base. It was not force-pushed.
- **PR #252 — reconciled isolated training worker:** replacement branch `feat/isolated-training-worker-reconciled`, head `2d9d45ed767f2d5d93b62fba4d9423f526ce50cd`, based on PR #250 head `295e5ed5eb51776004907e38c3389a105922f84f`. The compare reports 18 commits ahead and 0 behind, with the same 18 worker files preserved from #251. Training Worker CI passed. Security Scanning was still running (secret scanning and dependency audits passed; CodeQL was still running). PR #251 remains open pending full verification of #252.
- **PR #202 — NEXUS local AI runtime** and **PR #244 — Gemini routing:** API CI, API container build and Security Scanning passed on their inspected heads. Linux and Windows desktop packaging passed; macOS reruns were queued. PR #244 remains stacked on #202. PR #202 has squash auto-merge enabled, but the inspected review collection was empty; no merge is claimed.
- No PR was merged during this verification. Protected review and exact-head required checks remain mandatory.

### Vercel deployment and environment inventory

A fresh read-only inspection found that a dedicated Vercel project `odeistudio-api` now exists and is linked to `helloinnovators1/odeistudio` (project ID `prj_sHIOYMcXhv6KaNjvoxf6WY6tfuLh`). Its latest deployment was READY but had no production target; the project reports `live=false` and SSO protection enabled for deployments except custom domains. This is not production API acceptance.

- API project environment keys: `MONGODB_DATABASE` and `CORS_ALLOWED_ORIGINS`; `hiddenProductionEnvCount=0`.
- During this continuation, `MONGODB_DATABASE=odei_studio` was added to the API project for production, preview and development. This does not supply a database connection.
- API project still lacks `MONGODB_URI`, `AUTH_ISSUER`, `AUTH_AUDIENCE`, `AUTH_JWKS_URL`, `AUTH_ALLOWED_CLIENT_IDS`, model-provider configuration and the remaining worker deployment configuration.
- The web project still has `MONGODB_URI` stored as a sensitive variable, `MONGODB_DATABASE`, `VITE_ODID_REDIRECT_URI` and `VITE_BASE_PATH`. The secret value was not read or copied. Do not expose it in the frontend; provision the API's server-only database secret through the approved secret boundary.
- The web project still lacks `VITE_ODEI_API_BASE_URL`, `VITE_ODID_ISSUER`, `VITE_ODID_CLIENT_ID`, `VITE_ODID_API_RESOURCE` and `VITE_ODID_SCOPES`. Do not point the frontend at a preview-only API deployment or invent identity metadata.
- No production deployment, domain change, secret read, or production promotion was performed.

### Remaining release blockers

1. Finish PR #250 desktop packaging, including macOS, and verify the exact head.
2. Finish PR #252 security scanning, then retire the now-redundant #251 only after replacement checks and review are established.
3. Complete protected review/merge sequencing for #202, #244, #250 and dependent work.
4. Provision the API-only database credential and real ODID/auth/provider settings; then deploy and verify a production API.
5. Complete the hardened execution-worker deployment and authenticated end-to-end NEXUS acceptance.
6. Complete multi-file companion transaction/rollback/recovery, repository indexing, specialist delegation, browser E2E/accessibility, target Windows 10 acceptance and staging/production recovery drills.

## Current verified repository state

The following open PR heads were inspected on 2026-12-12. Their required CI/security/packaging checks were completed successfully at the inspected heads; the release-assets job was intentionally skipped. This does not imply that they have merged or passed independent human review.

| PR | Scope | Base | Head | Merge status |
|---|---|---|---|---|
| [#187](https://github.com/helloinnovators1/odeistudio/pull/187) | Anthropic provider adapter | main | 2a6ec04c008e5246c1759bcd179b6f6fca74f583 | Open; squash auto-merge enabled |
| [#190](https://github.com/helloinnovators1/odeistudio/pull/190) | Governed code-diff review | main | 91dcffcd6414e953b7ffec4e735d361e381d50da | Open; squash auto-merge enabled |
| [#192](https://github.com/helloinnovators1/odeistudio/pull/192) | Python AST workspace symbols | main | 727712a1328e316fe40dd87ce10d71b97c25e534 | Open; squash auto-merge enabled |
| [#202](https://github.com/helloinnovators1/odeistudio/pull/202) | NEXUS local AI runtime | main | 02dd4f436fbec244fb60547fef7890092c847352 | Open; squash auto-merge enabled |
| [#205](https://github.com/helloinnovators1/odeistudio/pull/205) | Architecture documentation | main | 85267436bf504063f4b538b51b90b0c8a6713f58 | Open; squash auto-merge enabled |
| [#207](https://github.com/helloinnovators1/odeistudio/pull/207) | Desktop local checkout/build runner | feat/nexus-real-local-demo-runtime | ca24e755a67c6b10d73fc01c166a708c508c628e | Open; stacked on #202 |
| [#208](https://github.com/helloinnovators1/odeistudio/pull/208) | Dependency-aware plan-step orchestration | feat/nexus-real-local-demo-runtime | 25340335d6d5b29eebd42331e30aa27680deb3fe | Open; stacked on #202 |\n| [#209](https://github.com/helloinnovators1/odeistudio/pull/209) | Operational gap register, DOMPurify 3.5.1 override, node-gyp tar v8 patcher compatibility and regression test | main | bb2a6fdda21dc528df987e48686de9a539afd728 | Open; squash auto-merge enabled; exact-head checks mostly passed, Windows packaging still running at last poll |

Independent review collections for #187, #190, #192, #202 and #205 were empty at inspection. Do not bypass branch protection or manufacture an approval. PR #207 and #208 must not be retargeted to main before their runtime foundation is integrated and their exact-head checks are rerun against the new base.



## Latest hosting and PR verification (2026-12-12)

A read-only inspection of the connected Vercel team confirmed:

- The ODEI Studio project is odeistudio (prj_NWP3i6HFCJb7UKpbyy79lWOPqnUd) and is linked to helloinnovators1/odeistudio.
- Its latest production deployment is READY, but it is built from main commit aceae134b7eb5acfeaa826aab2ecffd886bc4d06 (before PRs #187, #190, #192, #202, #205 and #209 were merged). This proves the frontend deployment exists; it does not prove the newer agent runtime is deployed.
- The deployment aliases include odeistudio.vercel.app. The configured base path remains /odeistudio/.
- Environment metadata (decrypted values deliberately not requested) currently shows only MONGODB_URI, MONGODB_DATABASE=odei_studio, VITE_ODID_REDIRECT_URI, and VITE_BASE_PATH. The sensitive MongoDB value remains unread.
- No VITE_ODEI_API_BASE_URL, VITE_ODID_ISSUER, VITE_ODID_CLIENT_ID, VITE_ODID_API_RESOURCE, or VITE_ODID_SCOPES variables were present in the visible project environment inventory. No API hostname or ODID registration details are to be inferred.
- The API container and execution worker are not evidenced as deployed by this Vercel frontend project. The dedicated API and worker hosting/health/identity gates remain open.

PR #209 exact head bb2a6fdda21dc528df987e48686de9a539afd728 now has successful web, Python, desktop dependency audits, secret scanning, CodeQL, MongoDB integration, desktop security, production smoke, Ubuntu tests, Windows Python tests, Linux packaging and macOS packaging. Windows packaging was still in progress at the last exact-head poll. The previous failed Linux packaging run was superseded by the corrected passing run. No independent PR reviews were present for the open PRs at the last review-collection check.

## Completion sequence

### Gate A — protected merge and branch reconciliation

1. Obtain the required independent review(s) for #202 and #205 and allow protected auto-merge when all repository rules are satisfied.
2. After #202 merges, rebase/reconcile #207 and #208 onto the resulting mainline; resolve conflicts without dropping tests or authorization checks.
3. Run all required checks on the reconciled exact heads. Preserve the desktop local-runner boundary and worker-side server capability policy.
4. Merge #187, #190 and #192 only through their protected review and CI gates. Verify each feature on main after merge.
5. Confirm the DOMPurify remediation tracked by issue #175 is present on main and rerun the dependency/security audit there.

**Acceptance evidence:** merged PR SHA, mainline workflow runs for that SHA, required review state, and feature-level smoke tests.

### Gate B — real NEXUS autonomous execution lifecycle

The product lifecycle must be connected end to end, not merely represented by separate UI and API features:

1. Request parsing and project/tenant binding from verified server identity.
2. Repository context retrieval: explicit file/folder context now exists; full repository indexing, semantic retrieval, dependency graph and symbol index integration must be verified and completed.
3. Durable dependency-aware plan with step-level acceptance criteria and resumable checkpoints.
4. Capability selection from a deployment-owned allowlist; model output is never authorization.
5. Explicit, separate consent for workspace upload and code execution, with owner approval at the appropriate boundary.
6. Immutable snapshot creation and tenant/task-bound execution lease.
7. Sandboxed worker execution using digest-pinned profiles; no arbitrary shell or host credential access.
8. Typed streaming events, cancellation, bounded/redacted artifacts and durable conversation/task history.
9. Test/build verification and bounded repair proposal. A failed or unsupported check must stop for review; no silent success.
10. Reviewable diff, companion apply with durable multi-file transaction journal and rollback/recovery before claiming multi-file apply is operational.
11. Evidence-backed completion report and restart recovery tests.

**Acceptance evidence:** authenticated browser journey from request to approved execution, worker logs/audit events with secrets redacted, artifact-backed test results, companion apply/rollback recovery, cancellation race tests and process-restart reconstruction. Local Ollama acceptance and hosted cloud-model acceptance must be tested separately.

### Gate C — production API and worker infrastructure

The API container foundation already exists at `apps/api/Dockerfile` and starts `odei_api.main:app` through `odei_api.container_entrypoint`. The execution worker is a separate process documented in `docs/EXECUTION_WORKER.md`. Do not rebuild these foundations or route browser traffic to the unrelated Zuri API.

Required deployment actions:

- Deploy the ODEI API image from this repository to a dedicated HTTPS service with immutable image provenance, health checks, logs, metrics and rollback.
- Deploy a separate hardened execution-worker service. Do not run the worker inside the API web process or on the user's desktop.
- Provide the same transaction-capable MongoDB replica set to API and worker using server-only secret injection.
- Configure reviewed `EXECUTION_PROFILES_JSON` with digest-pinned images, commands and resource/network limits; configure safe `NEXUS_CAPABILITY_PROFILES_JSON` on the worker. Missing/invalid registries must fail closed.
- Provision an OCI runtime and isolated private workspace root; use rootless execution and a hardened isolation boundary where supported. Do not mount a Docker socket or host credential directories into task containers.
- Configure backups, restore tests, GridFS orphan reconciliation, retention, alerting, on-call ownership and incident/rollback procedures.
- Run staging acceptance before production traffic.

Required API configuration (values are deployment-specific and must not be guessed): `MONGODB_URI`, `MONGODB_DATABASE=odei_studio`, `AUTH_ISSUER`, `AUTH_AUDIENCE`, `AUTH_JWKS_URL`, `AUTH_ALLOWED_CLIENT_IDS`, `CORS_ALLOWED_ORIGINS`, and at least one reviewed server-side model route such as `NEXUS_MODELS_JSON` with its provider credential. Keep all credentials out of browser variables and logs.

**Acceptance evidence:** deployed API and worker version/digest, live/readiness health, transaction-capable MongoDB handshake, authenticated API smoke, worker heartbeat, real approved run, cancellation, restart recovery, backup restore and rollback drill.

### Gate D — ODID production identity

The API verifier is deliberately fail-closed. The ODID service owner must supply a real issuer and versioned access-token contract compatible with the verifier, JWKS URI, audience, registered client IDs, scopes, exact redirect URI and subject/membership semantics.

- Register the exact production callback `https://odeistudio.vercel.app/auth/callback` with the identity provider.
- Obtain approved `VITE_ODID_ISSUER`, `VITE_ODID_CLIENT_ID`, `VITE_ODID_API_RESOURCE` and `VITE_ODID_SCOPES`; set `VITE_ODEI_API_BASE_URL` only to the deployed ODEI API.
- Configure matching API issuer, audience, JWKS, client allowlist and exact HTTPS CORS origins.
- Verify PKCE S256, state/nonce, expiry, key rotation, revoked/invalid tokens, 401/403 boundaries, tenant membership and project access.
- Keep `VITE_BASE_PATH=/odeistudio/` and Zuri OS root/SSO configuration unchanged.

**Acceptance evidence:** successful production-like sign-in and authenticated NEXUS calls, plus negative tests for invalid issuer/audience/client, expired token, unknown signing key and cross-tenant access.

### Gate E — target-device and full product acceptance

- Test the packaged desktop app on the user's actual Windows 10 build 18362 device; hosted Windows CI is not a substitute.
- Test local Ollama model discovery, streaming, cancellation, context, restart and constrained tool execution on the target device.
- Test browser accessibility, responsive layouts, keyboard navigation, visual regression and mobile/tablet layouts.
- Verify MAC least-privilege operator controls, MAD audit-derived metrics, ODID settings and ecosystem navigation.
- Exercise update, rollback, data migration, backup restore and recovery drills.

## Explicit non-completion rules

- A PR with green checks is **implemented and CI-verified**, not merged or production-operational.
- A secret variable existing in a hosting dashboard is not proof that a running service can connect with it.
- A static SPA returning HTTP 200 is not proof of a working API, identity provider, model route or execution worker.
- A hosted Windows package is not physical Windows 10 acceptance.
- A task marked approved is not executed; a worker run marked successful is not complete until validation and owner review finish.
- Never fabricate ODID metadata, API hostnames, provider credentials, deployment profiles, independent reviews or test evidence.
- Do not weaken tenant isolation, owner approval, sandbox restrictions, branch protection or audit requirements to accelerate delivery.

## Existing authoritative references

- [Production and Deployment Readiness](PRODUCTION_READINESS.md)
- [Deployment and Environment Strategy](DEPLOYMENT.md)
- [NEXUS Chat Panel Operationalisation](NEXUS_CHAT_OPERATIONALIZATION.md)
- [NEXUS Execution Worker Operations](EXECUTION_WORKER.md)
- [ODEI Identity Integration Contract](IDENTITY_INTEGRATION.md)
- [Canonical production blocker register, issue #84](https://github.com/helloinnovators1/odeistudio/issues/84)
