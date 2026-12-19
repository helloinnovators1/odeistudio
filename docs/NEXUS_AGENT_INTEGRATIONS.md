# NEXUS Agent Integrations

This document describes the authenticated integration surfaces added to NEXUS.

## Skill registry

All endpoints require an ODID bearer token and project membership.

- `GET /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/skills`
- `POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/skills`
- `PATCH /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/skills/{skill_id}`
- `DELETE /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/skills/{skill_id}`

Imports are declarative manifests. The API rejects unknown fields and unsupported capabilities. Imported instructions are bounded, redacted, disabled by default, and never executed as code. Third-party manifests require the user's `importThirdPartyConfigs` preference. A manifest's declared capabilities do not grant server-side tool access.

## Per-user MCP credentials

Configure the deployment-owned allowlist with `NEXUS_MCP_SERVERS_JSON`. Client requests cannot supply MCP URLs, tool names or server configuration.

Set `NEXUS_MCP_CREDENTIALS_ENCRYPTION_KEY` to the base64 encoding of exactly 32 random bytes. Generate a key with:

```sh
python -c "import base64,secrets; print(base64.b64encode(secrets.token_bytes(32)).decode())"
```

Authenticated APIs:

- `GET /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/mcp-connections`
- `PUT /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/mcp-connections/{server_id}/credential`
- `DELETE /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/mcp-connections/{server_id}/credential`

The PUT body accepts an `access_token`. Tokens are encrypted with AES-256-GCM and associated with the exact organization, project, identity issuer, identity subject and allowlisted server ID. Read APIs return connection status only. The current implementation supports bearer credentials; interactive OAuth authorization-code flow and refresh-token rotation are not included.

## Cloud-agent skill synchronization

Cloud synchronization is opt-in and disabled by default. Configure both:

- `NEXUS_CLOUD_AGENT_SYNC_URL`: public HTTPS endpoint implementing the ODEI sync event contract.
- `NEXUS_CLOUD_AGENT_SYNC_TOKEN`: a random secret of at least 32 ASCII characters.

The worker sends JSON with `event_id`, `organization_id`, `project_id`, `owner_key`, `event_type` and `payload`. It sends the event ID as `Idempotency-Key` and the protocol version as `X-ODEI-Sync-Version: 1`. The receiver must deduplicate repeated event IDs because delivery is at-least-once. Successful 2xx responses acknowledge delivery. Non-retryable 4xx responses fail the event; network errors, 408, 425, 429 and 5xx responses are retried with bounded backoff.

The worker sends only enabled skill manifests and a pseudonymous owner key. Disabling synchronization queues an empty, revoking snapshot. The remote endpoint must enforce tenant and owner scoping and must not interpret skill instructions as executable code.

The endpoint and token must be configured in the API deployment before cloud synchronization can be enabled. No external cloud provider is assumed by this protocol.

## Remaining integration work

- Add Studio settings UI for importing, browsing and managing skill manifests.
- Add Studio UI for managing per-user MCP credentials.
- Implement interactive MCP OAuth and token refresh if required by selected providers.
- Connect the cloud sync endpoint to the actual cloud-agent service and verify delivery end-to-end.
- Complete authenticated end-to-end approval, side-effect reconciliation and rollback acceptance before registering any write-capable agent tools; write execution remains disabled.


## Generic tool approvals

Authenticated project-scoped endpoints:

- `POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/tool-approvals` — persist a pending request with tool name, description, exact arguments and canonical SHA-256 digest.
- `GET /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/tool-approvals?status=pending` — list the caller's approval inbox.
- `POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/tool-approvals/{approval_id}/decision` — approve or deny using the current record version.
- `POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/tool-approvals/{approval_id}/consume` — atomically consume an approved, unexpired, exact-argument authorization once.

Approval requests expire after 15 minutes. The API rejects unknown request fields, non-canonical JSON, stale decision versions, mismatched arguments and repeated consumption. The inbox is scoped to the authenticated owner identity, organization and project. The decision and consumption events are audited.

The live governed model-tool dispatcher now resolves exactly one approval matching the authenticated principal, project, tool name and canonical argument digest, then atomically consumes it before the handler is invoked. The Studio approval inbox is available. No write-capable handlers are currently registered; enabling them remains gated on full authenticated approval, side-effect journal, restart recovery and independent verification acceptance.

## Encrypted agent continuation checkpoints

The API supports a dedicated key setting for encrypted continuation state:

- `NEXUS_AGENT_CHECKPOINT_ENCRYPTION_KEY`: base64 encoding of exactly 32 random bytes. Generate it independently from the MCP credential key.

The checkpoint encryption primitive uses AES-256-GCM and authenticates the organization, project, ODID issuer, ODID subject, and unique agent run ID as associated data. It rejects scope substitution, unsupported formats, oversized payloads, tampering and missing keys. Provider continuation IDs, message history and pending tool arguments must be stored only inside the encrypted payload.

**Integration status:** encrypted MongoDB checkpoint persistence is integrated and bound to the exact organization, project, ODID issuer, ODID subject and run. The live inspection worker claims a fenced lease before model execution and renews it at persisted provider/tool boundaries. A failed run releases its checkpoint as paused; a process crash leaves a lease that can be reclaimed only after expiry.

The inspection endpoint accepts resume_run_id with the original conversation ID and mode. It restores the encrypted workspace snapshot, original model selection and prior provider history without appending a duplicate user turn. Only provider_requested, tool_results_recorded, steered and final_answer phases are replay-safe. Pending tool calls must first be reconciled; they are never blindly replayed.

Authenticated run and recovery APIs:

- GET /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/agent-runs — list ready, paused and claimed run metadata scoped to the caller. It never returns encrypted continuation payloads or lease tokens.
- POST /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/agent-runs/{run_id}/reconcile — explicitly reuse authenticated successful results, skip undispatched calls and mark ambiguous calls skipped without replay. The action is audited and scoped to the exact run owner.
- GET /api/v1/organizations/{organization_id}/projects/{project_id}/nexus/tool-executions — inspect non-sensitive execution-journal metadata.

The Studio NEXUS panel lists recoverable runs, requests fresh cloud-model consent before resuming, and exposes an explicit no-replay reconciliation action for pending calls. A missing journal intent or a failed handler is not proof that no side effect occurred; both are reported as ambiguous and require independent external-state verification. Expired dispatches and explicitly skipped ambiguous calls are never replayed. Reconciliation preserves the warning in recovered model history. Write-capable tools remain disabled until an external side-effect reconciliation protocol and full security/recovery acceptance pass. Configure this key before enabling checkpoint persistence.


### Tool approval argument encryption

Persisted approval arguments are encrypted with AES-256-GCM using the dedicated `NEXUS_TOOL_APPROVAL_ENCRYPTION_KEY` (base64-encoded 32-byte key). Authenticated additional data binds the ciphertext to organization, project, ODID issuer and subject, approval ID, and the approval-arguments purpose. MongoDB stores ciphertext only; the authenticated owner-scoped inbox decrypts arguments for review. Consumption verifies the stored ciphertext and exact arguments before the atomic one-use state transition. Configure an independently generated key through the deployment secret manager; do not reuse the MCP credentials or agent checkpoint key. Existing plaintext approval records require a controlled migration or expiry/revocation before this implementation is enabled in production.
