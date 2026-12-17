# NEXUS model provider configuration

NEXUS resolves provider credentials on the API server. The browser receives only
model IDs and display metadata; it must never send API keys or provider URLs.

## Supported routes

- `openai`: the official OpenAI SDK and Responses API.
- `openai-responses-compatible`: an HTTPS endpoint that implements the OpenAI
  Responses API contract. HTTP is accepted only for loopback development.
- `anthropic`: the native Anthropic Messages API, adapted to the small Responses
  contract used by NEXUS planning, chat and streamed text output.

The native Anthropic adapter translates NEXUS system instructions and user /
assistant messages to Anthropic Messages requests. Streaming text deltas are
translated back into the event contract consumed by the existing NEXUS SSE route.
Provider-side prompt storage is not requested: NEXUS requires `store=false` and
rejects attempts to enable storage through this adapter.

## API server configuration

Install dependencies from `apps/api/pyproject.toml`, then provision credentials
in the API process environment or secret manager. Do not commit real values.

Example `NEXUS_MODELS_JSON`:

```json
[
  {
    "id": "openai-main",
    "label": "OpenAI",
    "provider": "openai",
    "model": "gpt-4.1",
    "api_key_env": "OPENAI_API_KEY",
    "default": true
  },
  {
    "id": "claude",
    "label": "Claude",
    "provider": "anthropic",
    "model": "claude-sonnet-model",
    "api_key_env": "ANTHROPIC_API_KEY"
  },
  {
    "id": "compatible-local",
    "label": "Compatible endpoint",
    "provider": "openai-responses-compatible",
    "model": "configured-model-id",
    "api_key_env": "NEXUS_COMPATIBLE_KEY",
    "base_url": "https://gateway.example/v1"
  }
]
```

For an Anthropic route, `api_key_env` defaults to `ANTHROPIC_API_KEY` when
omitted. For OpenAI routes it defaults to `OPENAI_API_KEY`. Only routes with
non-empty server-side credentials are returned by the authenticated model
catalog. Catalog validation rejects unknown fields, duplicate IDs, multiple
defaults, invalid environment variable names and custom base URLs on native
providers.

When `NEXUS_MODELS_JSON` is empty, the legacy `OPENAI_API_KEY` +
`ODEI_MODEL` configuration remains available as the default OpenAI route.

## Operational boundaries

A configured route proves only that its configuration is syntactically valid
and its credential is present. It does not prove that a model ID is valid,
that the provider is reachable, or that quotas and billing are configured.
Run authenticated staging calls and streaming checks for every provisioned
model before enabling it for users.

DeepSeek, Llama, vLLM and Ollama are not native adapters in this change. They
may be evaluated through the compatible route only when the chosen deployment
implements the required Responses API behavior. Their compatibility, streaming,
tool behavior, data handling, latency and cost must be separately verified.

This adapter does not add usage metering, per-tenant budgets, provider failover,
model health checks, tool calling, image input or embeddings. Those remain
separate acceptance items in the NEXUS implementation register.

## Additional compatible provider routes

The server-side model route registry also accepts these provider IDs through
the same OpenAI Responses-compatible transport adapter:

- custom
- deepseek
- groq
- together
- fireworks
- mistral
- azure-openai
- vllm
- lm-studio
- llama-cpp
- litellm

Each route requires a deployment-owned model ID, server-side api_key_env and
an explicit safe base_url. HTTPS is required for remote endpoints; HTTP is
allowed only for loopback development. This is protocol-level compatibility,
not a provider-native adapter or proof of live provider compatibility.
Run provider-specific authenticated staging tests for streaming, tool schemas,
cancellation, quotas, data handling, latency and cost before enabling a model.
Ollama remains a separate local desktop runtime and is not activated by these
cloud-compatible routes.
