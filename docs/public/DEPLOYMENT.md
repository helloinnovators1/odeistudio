# Deployment guide

## Deployment principles

Deployments must be reproducible, observable, reversible, and isolated by environment. Keep development, preview, staging, and production resources separate. Never use production credentials in previews.

## Hosting targets

ODEI's portability goals include:

- **Vercel:** suitable for supported frontend and serverless/edge workloads; verify runtime, duration, streaming, filesystem, and background-worker constraints before selecting it for an API or agent worker.
- **Namecheap:** may provide domain registration, DNS, and hosting products; verify the exact plan's runtime and deployment capabilities.
- **Bluehost:** may provide shared, VPS, or dedicated hosting depending on plan; verify language/runtime, process supervision, database connectivity, and resource limits.
- **VPS:** offers greater control but requires OS hardening, patching, firewalling, backups, monitoring, and process management.
- **Docker:** provides repeatable packaging; images must be scanned, pinned, and built reproducibly.
- **Kubernetes:** may suit larger deployments but adds cluster, network, identity, storage, and upgrade complexity.

These are deployment patterns, not confirmations that every ODEI component runs on every plan.

## Deployment checklist

- Confirm supported runtime and build commands.
- Review environment variables and secret references.
- Verify database connectivity and migration compatibility.
- Confirm TLS, DNS, CORS, cookie, and trusted-origin settings.
- Configure health checks, logs, metrics, and alerting.
- Verify background workers and scheduled jobs separately from web requests.
- Test backups and restore procedures.
- Run security and dependency scans.
- Deploy to preview/staging and run authenticated smoke tests.
- Promote only after approval and release gates pass.
- Keep a tested rollback path.

## Vercel-specific considerations

Use the repository-linked project and the intended production branch. Verify team/project ownership, root directory, environment scopes, build settings, deployment protection, and quota before deploying. Do not assume a successful frontend build means database-backed agent workflows are healthy.

## Domain and DNS

Manage domain registration and DNS separately from application runtime. Use TLS, minimum required DNS records, controlled changes, and documented ownership. Avoid publishing internal hostnames or private IP ranges.
