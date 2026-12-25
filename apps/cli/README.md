# ODEI CLI (initial read-only slice)

The first CLI increment provides authenticated inspection of durable NEXUS task
records and their ordered lifecycle events. It intentionally has no command to
approve tasks, execute code, apply patches, merge, deploy, or invoke arbitrary
tools. Those capabilities must not be added until their server-side governance
and durable approval/recovery contracts are accepted.

## Requirements

- Python 3.10+
- An ODEI API environment with the NEXUS task routes enabled.
- A valid ODID access token with access to the selected organization/project.

## Configure

Set the API root (including the API prefix) and access token in the current
shell. Use HTTPS except for loopback development:

```powershell
$env:ODEI_API_URL = "https://your-odei-api.example/api/v1"
$env:ODEI_ACCESS_TOKEN = "<short-lived ODID access token>"
```

For local development only:

```powershell
$env:ODEI_API_URL = "http://127.0.0.1:8000/api/v1"
```

Do not commit tokens, put them in command-line arguments, or paste them into
logs. Prefer short-lived tokens and clear the environment variable when done.

## Install

Install the source package from the repository root (Python 3.10+):

```bash
python -m pip install --editable ./apps/cli --no-deps
odei --help
```

The package has no runtime third-party dependencies. The editable install is a developer workflow; signed installers and platform-specific distribution are not part of this increment. Remove it with `python -m pip uninstall odei-cli`.

## Commands

After installation, run from any working directory:

```bash
odei task list --organization ORG_ID --project PROJECT_ID --limit 50
odei task show --organization ORG_ID --project PROJECT_ID --task TASK_ID
odei task events --organization ORG_ID --project PROJECT_ID --task TASK_ID --after-version 0 --limit 50
odei execution list --organization ORG_ID --project PROJECT_ID --limit 50
odei execution list --organization ORG_ID --project PROJECT_ID --before-created-at "2026-12-24T12:00:00+00:00" --before-run-id RUN_ID
odei execution show --organization ORG_ID --project PROJECT_ID --task TASK_ID --run RUN_ID
odei execution events --organization ORG_ID --project PROJECT_ID --task TASK_ID --run RUN_ID --after-version 0 --limit 50
odei execution profiles --organization ORG_ID --project PROJECT_ID
```

The events command uses the durable task version cursor returned by the API.
The CLI never follows HTTP redirects, limits response size to 1 MB, and does
not print response bodies for HTTP failures.

## Scope and limitations

- Read-only task inspection, project execution history, execution profiles and run lifecycle events. Execution history uses the API's owner/member scope and stable timestamp/run-ID pagination cursor.
- No task approval, execution creation, cancellation, session steering, queueing,
  resume, child-agent management or background worker controls are exposed.
- API authorization and audit behavior remain authoritative.
- This is a source-level CLI prototype, not a signed installer or a production
  distribution. Live ODID/API acceptance is still required.


## Run the unit tests

From the repository root:

```bash
PYTHONPATH=apps/cli python -m unittest discover -s apps/cli/tests -v
```
