# NEXUS parent-conversation MCP grants

Status: implemented on the PR #202 feature branch; not yet deployed or accepted against a live MCP server.

## API

All endpoints require a valid ODID bearer token, project membership, current project ownership, and ownership of the addressed saved conversation.

- `GET /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/conversations/{conversation_id}/mcp-tools`
  - Returns the deployment-allowlisted tool catalogue and active grants for this conversation.
- `POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/conversations/{conversation_id}/mcp-grants`
  - Body: `server_id`, `tool_name`, `schema_sha256`, `expires_in_seconds` (60–28,800; default 3,600), and `max_calls` (1–10,000; default 100).
  - Grants exactly one current read-only tool to the parent conversation.
- `POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/conversations/{conversation_id}/mcp-grants/{grant_id}/revoke`
  - Revokes the active grant. A subsequent invocation is denied even if the model received the tool schema earlier in the same run.

## Security invariants

1. Server URLs and credentials are deployment-owned through `NEXUS_MCP_SERVERS_JSON`; browser requests cannot add endpoints or credentials.
2. Only tools explicitly configured by the deployment and annotated `readOnlyHint: true` (without `destructiveHint: true`) are exposed.
3. Tool schemas are narrowed to bounded primitive JSON schemas. A grant includes the exact SHA-256 schema digest; a changed schema is not exposed under an old grant.
4. Grants are scoped to organization, project, saved conversation, actor issuer/subject, server, tool and schema digest. The conversation scope is represented in the existing grant store using a deterministic hash-derived parent binding.
5. Only the current project owner who owns the conversation can create or revoke grants.
6. Every invocation atomically consumes quota and revalidates expiry, revocation, identity, tenant/project, server/tool and schema immediately before dispatch.
7. Grant creation, revocation, tool consumption and governed tool start/completion/failure are durably audited. If grant or audit storage is unavailable, dispatch fails closed.
8. MCP descriptions and results are untrusted reference data. Secrets are redacted and tool output is bounded before it enters the model context.

## User workflow

1. Open a saved NEXUS conversation in a project.
2. Open **MCP Tools** in the NEXUS header.
3. Review the configured read-only tool and explicitly grant it for one hour (100 calls by default).
4. Use NEXUS **Agent** mode. The tool is available only in that conversation and only while its grant remains valid.
5. Revoke it from the same panel at any time.

The browser UI does not enable write-capable MCP tools. Those require a separate approval, execution, verification and rollback contract.

## Acceptance still required

- Configure at least one real deployment-owned HTTPS MCP server and server credential in a dedicated API/worker environment.
- Validate tool discovery, owner grant, tool call, quota exhaustion, expiry, revocation during a run, schema drift and tenant isolation against that live server.
- Deploy the ODEI API and persistent workers with ODID issuer/audience/JWKS configured.
- Run authenticated browser and backend acceptance against the deployed services. Mocked CI fixtures are contract tests, not live integration proof.
