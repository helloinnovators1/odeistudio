# Architecture overview

This is a public, high-level description. It intentionally omits internal network topology, secret locations, security-sensitive implementation details, and operational runbooks.

## Conceptual layers

- **Experience layer:** Studio shell, IDE, project navigation, NEXUS chat and settings.
- **Application/API layer:** authenticated application endpoints and domain services.
- **Agent orchestration domain:** task understanding, planning, routing, permissions, execution coordination, verification, and recovery.
- **Persistence layer:** durable project/task/conversation state using the configured data services.
- **Execution layer:** governed workers and explicitly enabled tools.
- **Integration layer:** model providers, repository hosting, MCP-compatible tools, and deployment platforms.
- **Operations layer:** telemetry, audit records, deployment health, rollback visibility, and support workflows.

This is a conceptual map, not a guarantee that each layer is independently deployed or complete.

## Architectural principles

### Tenant and project boundaries

Every request and persisted object must be scoped to the authenticated organization, project, and relevant principal. Authorization must be enforced server-side, not inferred from client-supplied identifiers.

### Durable workflows

Long-running agent work needs durable state, explicit transitions, idempotent dispatch, interruption recovery, and audit evidence. Process-local state is not sufficient for restart-safe workflows.

### Tool governance

Tools should declare capabilities and input schemas. Authorization, approval, policy evaluation, and audit should be enforced at the trusted execution boundary. User-interface hiding is not authorization.

### Provider abstraction

Provider integrations should expose explicit capabilities and normalized errors without pretending all providers support identical features.

### Observability

Operational records should make it possible to understand task state, failures, verification outcomes, and recovery without exposing secrets or unnecessary personal data.

## Readiness

Architecture diagrams and implementation status should be updated against code and tests. Planned components must be labeled as planned; partial safeguards must not be described as complete security controls.
