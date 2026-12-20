# Collaboration WebSocket load-test gate

The current ODEI local companion exposes paired-session HTTP APIs and an authenticated,
one-time-ticket Server-Sent Events stream for workspace tree refreshes. It does **not**
currently expose the collaborative room WebSocket protocol for shared cursors or text
mutations. Therefore no claim of multi-user WebSocket collaboration or 200-user
acceptance is made by this increment.

The Locust worker in `apps/api/tests/load/locustfile.py` is deliberately protocol-configurable.
It refuses to start unless the deployed collaboration endpoint, bearer-token pool, and
exact server-approved cursor/text frame schemas are supplied. This avoids inventing an
endpoint or allowing unauthenticated room joins.

## Install

```bash
python -m pip install -r apps/api/tests/load/requirements-test.txt
```

## Configure against a deployed test environment

Set these values only with dedicated test credentials and an isolated test tenant:

- `ODEI_COLLAB_WS_PATH`: exact implemented WebSocket path; may contain `{room_id}`.
- `ODEI_COLLAB_BEARER_TOKENS`: semicolon-separated short-lived test bearer tokens.
- `ODEI_COLLAB_ROOM_ID`: isolated load-test room identifier.
- `ODEI_COLLAB_CURSOR_FRAME_JSON`: exact JSON frame accepted by the server.
- `ODEI_COLLAB_TEXT_FRAME_JSON`: exact JSON frame accepted by the server.
- `ODEI_COLLAB_ORIGIN`: approved browser origin, if the gateway validates Origin.

Frame string values may use `$username`, `$room_id`, `$timestamp`, `$line`,
`$column`, and `$delta` markers.

## Run

```bash
locust -f apps/api/tests/load/locustfile.py --host=https://your-isolated-test-host
locust -f apps/api/tests/load/locustfile.py --host=https://your-isolated-test-host --headless -u 50 -r 5 -t 1m --only-summary
```

The worker records connection and send latency/failures. Before making this a CI gate,
implement and security-review the actual collaboration gateway, add receive/broadcast
latency measurements, isolate tenant rooms, enforce per-user quotas, and run staged
capacity tests. Do not point this test at production or use production tokens.
