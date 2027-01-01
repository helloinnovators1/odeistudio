# Getting started

This guide describes a safe path from repository checkout to a local development environment. Exact commands can vary by the current project tooling; verify package scripts and supported versions in the repository before running them.

## 1. Prerequisites

- Git
- A supported Python runtime for the API and automation components (the project has exercised Python 3.10 and 3.12 in CI; verify the current workflow matrix)
- Node.js for frontend tooling and documentation scripts
- A MongoDB deployment for features that require persistent application state
- Provider credentials only if you intend to test a remote model provider

Do not put secrets in source files, screenshots, issue descriptions, or shell history.

## 2. Obtain the source

```bash
git clone https://github.com/helloinnovators1/odeistudio.git
cd odeistudio
```

Use a feature branch for changes. Do not commit directly to protected branches.

## 3. Inspect the project

Before installing dependencies, inspect the repository's current manifests, README, environment examples, and CI workflows. Use the versions and scripts declared by the checked-out revision rather than copying commands from an old guide.

Useful inspection commands:

```bash
git status --short
git branch --show-current
git log -5 --oneline
```

## 4. Configure local services

- Start with documented example environment files, if present.
- Replace placeholders locally; never commit populated environment files.
- Use a dedicated development database and non-production credentials.
- Restrict database network access and create a least-privilege application user.
- Configure only the model provider needed for the test you are running.

## 5. Run validation

Use the repository's current documented test commands and CI workflows. At minimum, validate the affected area, run relevant unit/integration tests, and inspect the final diff.

```bash
git diff --check
git status --short
```

The commands above are generic Git checks, not a substitute for project test suites.

## 6. First safe workflow

1. Open a non-production project or sample workspace.
2. Start with read-only exploration.
3. Ask NEXUS to explain a bounded task.
4. Review any proposed plan before execution.
5. Keep write-capable operations disabled unless the complete approval and recovery lifecycle is verified for the deployed revision.
6. Inspect changes and run tests yourself.

## Troubleshooting

See [Troubleshooting](TROUBLESHOOTING.md). For security-sensitive problems, do not paste tokens, connection strings, private source, or customer data into public issues.
