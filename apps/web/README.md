# ODEI Studio web workspace

Run `npm install` and `npm run dev` in this directory. The dev server binds to `127.0.0.1:3002`. Configure `ODEI_COMPANION_ALLOWED_ORIGINS` to the exact browser origin; never use wildcard origins.

## Current workspace

The React/TypeScript/Vite client uses Monaco for read-only source inspection. It includes a local companion connection/pairing flow, project explorer, multiple open tabs, a bottom status/output surface and the NEXUS chat panel. Command+I (macOS) or Ctrl+I (Windows/Linux) toggles NEXUS chat. Settings lets the user choose Left or Right; the preference is stored locally in this browser and defaults to Right.

The editor itself remains read-only: no direct Save, rename or delete action is exposed. The NEXUS UI currently applies an approved one-file proposal through the paired local companion after project-owner approval, explicit local write opt-in, a fresh companion challenge and a valid short-lived API-signed capability. Separately, the companion backend supports signed batches up to 20 files with durable before-image journaling, per-file atomic replacement, reverse-order hash-guarded compensation and startup recovery. The UI does not yet expose this multi-file backend contract, and the batch is not a single filesystem-wide atomic transaction.

## NEXUS Chat

The panel is connected to the provider-neutral ODID Authorization Code + PKCE browser foundation, server-authorized organization/project selection, explicit per-request cloud consent, a working composer, streamed responses, cancellation, durable project-scoped conversation history and bounded read-only inspection of explicitly attached excerpts.

NEXUS can create persisted patch proposals and present diffs for project-owner approval. Read-only inspection tools can list/read/literal-search only the one-to-five excerpts attached by the user. They do not grant arbitrary workspace-root access or upload a full workspace automatically.

Actual ODID issuer/client/redirect/resource/scope configuration, production API issuer/JWKS/CORS settings, MongoDB deployment and model-provider credentials are environment prerequisites. The browser PKCE helper has not been validated against a real ODID staging issuer. The companion apply path has passed GitHub Windows/Ubuntu CI but has not been installed and tested on the user's Windows 10 build 18362 device.

### Server-side model catalog

The authenticated project-scoped `GET /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/models` endpoint returns only model IDs and display metadata for routes whose server-side credentials are configured. The NEXUS panel loads this catalog after project selection and sends only the selected `model_id`; it never sends provider keys or provider URLs.

Configure `NEXUS_MODELS_JSON` on the API server with 1–32 allowlisted entries. Supported routes are `openai` and `openai-responses-compatible`. The latter must implement the OpenAI Responses API and requires an HTTPS `base_url` (loopback HTTP is allowed only for local development) and an `api_key_env` name whose value is provisioned in the server process environment. Example:

```json
[
  {
    "id": "default",
    "label": "Default model",
    "provider": "openai",
    "model": "gpt-4.1",
    "api_key_env": "OPENAI_API_KEY",
    "default": true
  },
  {
    "id": "fast",
    "label": "Fast model",
    "provider": "openai-responses-compatible",
    "model": "provider/model-id",
    "api_key_env": "NEXUS_FAST_MODEL_KEY",
    "base_url": "https://gateway.example/v1"
  }
]
```

When `NEXUS_MODELS_JSON` is empty, the legacy `OPENAI_API_KEY` + `ODEI_MODEL` configuration remains the single default route. Missing credentials remove a route from the catalog; malformed entries fail closed. At most one model can be marked default. Model metadata is not proof that a provider is reachable: a real authenticated model call and provider health check are still required. This first routing increment supports OpenAI and OpenAI Responses-API-compatible endpoints; it does not yet implement native Anthropic, Google, local-model, or ODEI AI Gateway adapters.

## Explicit capability boundaries

| Capability | Current status |
|---|---|
| Local companion connect and one-time pairing | Implemented |
| Explicit workspace selection and bounded file listing/read/search | Implemented |
| Monaco source viewing | Implemented, read-only |
| Multiple open tabs | Implemented |
| NEXUS panel left/right preference and shortcut | Implemented |
| ODID PKCE browser foundation and callback | Implemented; real provider configuration/staging remains open |
| Authorized organization/project selection | Implemented |
| Composer, cloud consent and send interaction | Implemented |
| SSE streaming and browser cancellation | Implemented; upstream provider cancellation is best-effort |
| Durable owner-scoped conversation history | Implemented |
| Attached-excerpt NEXUS read-only tools | Implemented; no whole-workspace tools |
| Persisted patch proposals and owner decisions | Implemented |
| Signed one-file local companion apply | Implemented; explicit opt-in and matched signing configuration required |
| Multi-file apply | Companion backend supports signed batches up to 20 files with a durable before-image journal, per-file atomic replacement, reverse-order hash-guarded compensation and startup recovery; NEXUS UI still exposes one-file Apply. This is recoverable multi-file application, not a single filesystem-wide atomic transaction. |
| Terminal, shell, isolated command/test execution | Not implemented |
| LSP diagnostics and test runner | Not connected |
| Agents Window, CLI, cloud/background agents | Not implemented |
| MAC/MAD execution and production deployment | Not implemented |

## Security and data handling

- Companion calls are loopback-only, origin/host checked and initiated by user action.
- Pairing credentials and API access tokens are held in memory; access tokens are not written to browser storage, cookies or URLs.
- The browser sends only explicitly attached bounded excerpts to NEXUS after affirmative cloud-model consent.
- The companion only accesses roots explicitly selected by the user. Local apply additionally requires the `patch:apply` capability, project-owner approval, a short-lived signed token, a fresh one-use challenge and a live base-hash match.
- No chat or companion route exposes shell execution or arbitrary network tools.
- Do not enable direct browser-side writes. Any future write capability must preserve handle-relative Windows and descriptor-relative POSIX protections, explicit review, authorization, audit and recovery.

## Remaining dependencies

1. Configure and staging-test the real ODID issuer/client/redirect/resource/scope and token lifecycle.
2. Configure production API issuer/JWKS/audience/client allowlist, CORS, MongoDB replica set and model credentials.
3. Install and validate the companion on the user's Windows 10 build 18362 environment; scan explicitly selected folders and test a real browser-to-companion apply flow.
4. Complete cross-platform fault-injection, crash/restart and target-device acceptance for the existing companion transaction journal; expose governed multi-file apply in the UI only after the durable NEXUS approval-to-dispatch and recovery gates pass.
5. Implement isolated command/test execution, then agent orchestration, CLI, background/cloud agents and MAC/MAD.
6. Complete production hosting, observability, backups, incident and deployment/rollback runbooks.


## Hosted IDE and optional local companion

The hosted ODEI Studio IDE is intended to remain usable when no local companion is installed. The companion is an optional, separate local service required only for explicitly local workspace/file capabilities; it is not installed automatically by opening the hosted website. Mainline companion pairing still requires a running local companion. The improved hosted-mode health detection, offline/install-required messaging and no-remote-fallback behavior are under draft [PR #641](https://github.com/helloinnovators1/odeistudio/pull/641) and must not be treated as merged until that PR lands.