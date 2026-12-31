# Deployment and Environment Strategy

## Environments
- **Local:** developer-controlled, disposable data where possible.
- **Preview:** isolated per branch/PR, non-production credentials and limited data.
- **Staging:** production-like topology with synthetic or masked data.
- **Production:** controlled changes, approvals, monitoring, backup and recovery.

## Configuration
Separate non-sensitive configuration from secrets. Validate required keys at startup and fail with actionable, non-sensitive errors. Keep environment templates free of values, for example `.env.example`; never commit populated local env files.

## Secret injection
Use a managed secret manager or KMS-backed vault. Inject secrets server-side at runtime with least privilege and rotation. Do not expose server secrets to browser bundles, client telemetry or agent prompts.

## Deployment workflow
Build immutable artifact → scan dependencies and image → deploy to preview/staging → health check → smoke/integration tests → approval → production rollout → verify metrics → rollback if defined thresholds fail.

## Provider abstraction
Represent deployment targets through adapters and capability declarations. ODEI Studio must remain compatible with Vercel as a separate frontend/deployment adapter, while Namecheap and Bluehost provide distinct registrar/DNS/hosting capabilities where their official APIs and account products permit. A separate adapter boundary does not mean unsupported or excluded. Implement provider-specific deployment, logs, domains and environment operations only when the official API and granted permissions support them.

## Operations
Document service ownership, health endpoints, logs, metrics, alerts, backup schedule, recovery time/point objectives, incident contacts and rollback procedure before production launch.


## MongoDB topology and readiness

The API's readiness check verifies both a live MongoDB ping and transaction-capable topology (`setName` for a replica set or `msg=isdbgrid` for mongos). A standalone MongoDB server returns 503 with `transactions: unsupported`, because NEXUS task state, lifecycle events and audit events are committed in a multi-collection transaction. Use a supported replica set or sharded cluster in staging/production. A successful CI replica-set test is not evidence that the target Atlas cluster is connected or correctly configured.

## Production release gate

Use [Production and Deployment Readiness](PRODUCTION_READINESS.md) as the authoritative, evidence-backed go/no-go checklist and [Multi-provider Hosting, Domain and Infrastructure Deployment Matrix](PROVIDER_DEPLOYMENT_MATRIX.md) for registrar/DNS, Vercel, API/worker hosting, database, storage, secrets and operational provider selection. Production remains NO-GO until the identity, database, secrets, hardened worker, MAC/MAD, browser/device, observability, governance, staging and rollback gates have been independently accepted. A green CI run is necessary but is not production acceptance.
