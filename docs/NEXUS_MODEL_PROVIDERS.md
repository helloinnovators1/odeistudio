# NEXUS model provider routing

NEXUS model routes are configured server-side in `NEXUS_MODELS_JSON`. The browser may select only a model ID already present in the authenticated server catalog; it cannot submit provider URLs or API keys. Credentials are read from server environment variables and are never returned by the model-catalog API.

## Google Gemini through the OpenAI-compatible endpoint

The API accepts `gemini` as an OpenAI-compatible provider identifier. Configure a server-side route like:

```json
[
  {
    "id": "gemini-flash",
    "label": "Gemini Flash",
    "provider": "gemini",
    "model": "gemini-2.5-flash",
    "api_key_env": "GEMINI_API_KEY",
    "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "default": false
  }
]
```

Set `GEMINI_API_KEY` only in the API server's secret environment. Do not use a `VITE_*` variable or put credentials in browser configuration. The route uses Google's OpenAI-compatible API surface via the existing OpenAI client adapter; it is not a separate native Gemini SDK adapter.

Because this endpoint is remote, NEXUS requires affirmative cloud-model consent before sending prompts or workspace context. A route appears in the model picker only when its server-side credential is configured.

## Other compatible providers

The same adapter supports server-configured compatible endpoints for DeepSeek, Groq, Together, Fireworks, Mistral, Azure OpenAI, vLLM, LM Studio, llama.cpp, LiteLLM and custom gateways. Each route must specify a safe HTTPS `base_url` (HTTP is permitted only for loopback/local development) and an environment-variable name for its server-held credential. Compatibility in the catalog is not proof that every model supports every modality, structured output or tool-calling feature; validate those capabilities against the exact model and deployment before enabling them.

## Operational limits

- Keep credentials in server-side secret storage; never return them to the client or log them.
- Keep provider endpoints deployment-owned; never accept a client-supplied URL.
- Use cloud consent for remote routes. Loopback routes are classified as local.
- Validate actual model availability, tool-call behavior, streaming, output limits, rate limits, usage metering and failover in staging.
- This adapter adds routing compatibility; it does not itself provision Gemini credentials, configure billing, or establish live-provider acceptance.
