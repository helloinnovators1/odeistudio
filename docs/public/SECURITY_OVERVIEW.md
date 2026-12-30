# Security overview

## Security objectives

ODEI Studio's security model is intended to protect account access, project isolation, repository integrations, credentials, local workspace data, agent execution, and deployment environments.

## Core controls

- Authentication and server-side authorization
- Organization and project scoping
- Least-privilege integration permissions
- Validated input schemas and bounded resource use
- Governed tool execution and explicit approval for sensitive actions
- Auditability of privileged actions
- Secure secret storage and redacted logging
- Dependency, static-analysis, and secret scanning
- Backup and recovery procedures
- Responsible vulnerability reporting

## Autonomous agent safety

Agent-generated intent is untrusted until validated by policy. Tool execution must be authorized by the backend. Approval must be bound to the correct organization, project, conversation, issuer, and subject; it must be consumed safely at dispatch and remain safe across restarts and concurrent requests.

Do not enable write-capable agent tools until approval-to-dispatch, one-time consumption, restart recovery, tenant binding, and audit evidence have passed the relevant security and concurrency tests.

## Reporting vulnerabilities

Do not publish exploit details, credentials, or sensitive logs in public issues. Use the repository's designated private vulnerability-reporting channel if one is configured. If no private channel is available, contact the maintainers privately through an established trusted channel and provide a minimal reproducible report.

## Scope and disclosure

This page is a high-level public overview. Detailed threat models, internal incident records, private endpoints, infrastructure topology, and remediation evidence belong in access-controlled internal documentation.
