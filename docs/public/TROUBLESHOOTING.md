# Troubleshooting

## Before investigating

Record the deployed version/commit, environment, time window, affected feature, and reproduction steps. Redact tokens, personal information, customer data, private URLs, and connection strings.

## Common categories

### Application does not start
- Confirm runtime versions match the checked-out revision.
- Inspect startup logs for missing configuration.
- Verify required services are reachable.
- Check whether a migration is required.

### Database connection fails
- Confirm the correct environment-specific URI is configured.
- Verify DNS, TLS, firewall rules, and database user permissions.
- Check connection limits and service health.
- Never paste the full connection URI into an issue.

### Model provider fails
- Verify provider/model compatibility.
- Check credentials in the server-side secret store.
- Review rate limits, quotas, timeouts, and regional availability.
- Test a simple non-sensitive request before enabling tools.

### Streaming or tool call fails
- Confirm the provider supports the requested capability.
- Inspect redacted server logs and request identifiers.
- Verify tool schema and response validation.
- Do not retry mutating operations blindly; determine whether the first request completed.

### Deployment is unhealthy
- Check build output, runtime logs, health checks, database readiness, and background worker status independently.
- Compare preview and production environment variables without exposing their values.
- Use the documented rollback process if the release is unsafe.

## Escalation report

Include:
- ODEI version/commit and deployment environment
- Operating system and relevant runtime versions
- Minimal reproduction steps
- Expected and actual behavior
- Redacted logs and request IDs
- Tests already run

Never attach secrets or unredacted production data.
