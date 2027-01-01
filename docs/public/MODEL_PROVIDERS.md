# Model providers

## Provider strategy

ODEI Studio is designed for provider flexibility across hosted APIs and local inference environments. Examples in the broader ecosystem include OpenAI, Anthropic, Google Gemini, DeepSeek, Groq, Together, Fireworks, Mistral, Azure-hosted models, Ollama, LM Studio, vLLM, llama.cpp, LiteLLM gateways, and custom endpoints.

This list is a compatibility target, not a claim that every provider or model is currently integrated, certified, or available in every deployment.

## Capability dimensions

Evaluate each provider/model combination for:

- Text generation and streaming
- Tool/function calling
- Structured output or JSON mode
- Image input and other multimodal inputs
- Context-window limits
- Token and usage reporting
- Cancellation and timeout behavior
- Rate limits and retry semantics
- Data retention, residency, and training policies
- Regional availability and cost

## Configuration

1. Select a provider supported by the deployed release.
2. Store credentials in protected server-side configuration.
3. Select an exact model identifier supported by that provider.
4. Configure conservative timeouts, output limits, and retry behavior.
5. Run a non-sensitive smoke test.
6. Verify tool-call and streaming behavior separately.
7. Monitor usage and provider errors.

## Local inference

Local inference can reduce external data transfer but introduces hardware, model licensing, patching, availability, and operational responsibilities. Bind local endpoints to trusted interfaces, restrict network access, and do not expose unauthenticated inference services to the public internet.

## Model selection

A model selector is only a user-facing choice. The server must validate the provider/model pair, allowed capabilities, tenant policy, and budget before dispatch. Unsupported capabilities should fail explicitly rather than silently degrading security.
