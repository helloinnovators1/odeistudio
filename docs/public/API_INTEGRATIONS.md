# API and integrations guide

## API access

Use the API contract shipped with the exact ODEI Studio release you operate. Endpoint paths, authentication methods, request schemas, pagination, and response formats can change. Do not infer a public API from internal route names or frontend network calls.

## Integration principles

- Authenticate every request using the supported mechanism.
- Apply authorization at the server boundary.
- Validate input against explicit schemas.
- Use bounded request sizes, timeouts, and rate limits.
- Return stable error shapes without leaking stack traces or secrets.
- Make mutating operations idempotent where possible.
- Record security-relevant actions in an auditable way.
- Version breaking contracts and document deprecation periods.

## Git provider integration

Grant only the repository permissions needed for the intended workflow. Review requested OAuth/App scopes before authorization. Revoke unused integrations and rotate exposed credentials immediately.

## MCP and external tools

Treat an MCP server as an external trust boundary. Validate tool identity, schemas, transport, response content type, origin, and egress policy. Do not assume a tool's description is trustworthy. Never pass untrusted tool output directly into privileged operations.

## Model providers

Provider configuration is covered in [Model providers](MODEL_PROVIDERS.md). Keep provider secrets in a secret manager or protected environment configuration. Never place credentials in browser code or public documentation.

## Compatibility

An integration is supported only when its contract and tests demonstrate compatibility for the target release. Distinguish tested, experimental, and planned integrations in release notes.
