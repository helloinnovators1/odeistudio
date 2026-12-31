# Configuration and privacy

## Configuration classes

Separate configuration into:

1. Public build-time settings that are safe to expose.
2. Server-side non-secret operational settings.
3. Secret values such as API keys, database credentials, signing keys, and webhook secrets.
4. User/project preferences and scoped integration settings.

Only the first class belongs in browser-delivered bundles.

## Secret handling

- Use a managed secret store or protected environment variables.
- Never commit populated .env files.
- Never log secret values.
- Restrict access by service, environment, and role.
- Rotate credentials after suspected exposure.
- Use separate credentials for development, staging, and production.
- Avoid sharing secrets in support tickets or prompts.

## Privacy and data minimization

Collect only information needed to provide the feature. Explain what project context, files, prompts, telemetry, and provider requests are processed. Give users clear controls where supported. Respect local file exclusions and avoid indexing sensitive folders.

## Data boundaries

- Do not assume a local model means all data is private; local logs and network services still matter.
- Do not assume a hosted model provider has the same retention policy as another provider.
- Do not upload source code or customer data to an external provider without the applicable authorization and disclosure.
- Apply tenant isolation to stored conversations, projects, files, and audit events.

## User responsibility

Review provider terms, organizational policies, and applicable law before processing regulated or confidential data. This guide is not legal advice.
