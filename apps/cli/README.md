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

## Commands

Run from the repository root:

```bash
python apps/cli/odei.py task show --organization ORG_ID --project PROJECT_ID --task TASK_ID
python apps/cli/odei.py task events --organization ORG_ID --project PROJECT_ID --task TASK_ID --after-version 0 --limit 50
```

The events command uses the durable task version cursor returned by the API.
The CLI never follows HTTP redirects, limits response size to 1 MB, and does
not print response bodies for HTTP failures.

## Scope and limitations

- Read-only task inspection; no task listing endpoint is assumed.
- No session steering, queueing, resume, child-agent management or background
  worker controls are exposed by this increment.
- API authorization and audit behavior remain authoritative.
- This is a source-level CLI prototype, not a signed installer or a production
  distribution. Live ODID/API acceptance is still required.


## Run the unit tests

From the repository root:

```bash
PYTHONPATH=apps/cli python -m unittest discover -s apps/cli/tests -v
```
