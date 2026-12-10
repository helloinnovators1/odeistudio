# NEXUS local AI demo

The local demo now connects to an Ollama instance on the same computer. It does not use ODID, the cloud API, browser-held provider credentials, or a remote model endpoint.

## Start a local model

1. Install and start [Ollama](https://ollama.com/).
2. Pull a model, for example:

   ```powershell
   ollama pull qwen2.5-coder:7b
   ```

3. For browser mode, allow the exact local ODEI origin in Ollama's CORS configuration. For the default web development server:

   ```powershell
   $env:OLLAMA_ORIGINS="http://127.0.0.1:3002"
   ollama serve
   ```

   If the server is already running as a Windows service, configure the environment variable for that service and restart it. Do not use a wildcard origin. This CORS step is needed for browser mode only.

   For the deployed browser app at `https://zurios.vercel.app/odeistudio`, the origin value is `https://zurios.vercel.app` (origins do not include URL paths). Some browsers may additionally enforce Private Network Access; use the Electron desktop IPC path when browser-to-loopback access is blocked.

4. In ODEI Studio desktop, keep ODID sign-in disabled in MAC for local testing. NEXUS then opens its isolated local demo automatically. The Electron main process connects to Ollama through a constrained IPC bridge, so desktop mode does not require an `OLLAMA_ORIGINS` change.
5. In browser mode, open NEXUS in local demo mode, keep the default URL `http://127.0.0.1:11434`, select **Connect / refresh**, and choose an installed model.
6. Open a local workspace in ODEI Studio desktop, or pair the desktop companion when using browser mode. The workspace file index is bounded to 5,000 safe files. In Ask/Debug, explicitly attach up to five excerpts. In local Agent mode, the selected workspace is an explicit read-only scope; the model can page through file metadata and request individual safe files.
7. Tick the local-model consent checkbox and send a message.

## Local data and boundaries

- Model discovery and chat requests are restricted to HTTP loopback URLs (`localhost`, `127.0.0.1`, or `::1`). HTTPS or remote hosts are rejected by the local-demo transport.
- Chat uses Ollama's local `/api/chat` endpoint. Browser mode consumes the NDJSON stream directly. Electron desktop mode streams bounded response chunks from the main process to the renderer over a fixed IPC event channel; request IDs are validated, concurrent requests are capped, cancellation is propagated, and the main process enforces a response-byte ceiling. The model and conversation text are not sent to ODEI's cloud API.
- The desktop IPC bridge independently validates loopback-only origins, allows only `/api/tags` and `/api/chat`, limits request size and concurrency, and reconstructs a fixed read-only tool schema. It does not expose arbitrary HTTP requests to the renderer.
- Local demo conversation history is stored in IndexedDB on this browser/device. You can start a new local chat and reopen saved local conversations; they are not synchronized to the cloud project conversation store. Streamed assistant replies checkpoint locally every 512 characters and persist the partial response when a stream disconnects or is cancelled, so the visible partial work can be recovered after reload.
- Direct prompt context is opt-in and limited to five explicitly attached eligible files, with per-file and combined character limits. Local Agent can additionally inspect the selected workspace through a bounded 5,000-file metadata index, paginated listing, individual reads, and 20-file search pages. Sensitive directories, environment files, credential/token files and private-key/certificate files are excluded from both paths. Secret-like values, common provider tokens and database connection credentials are redacted before model/tool output is returned.
- In desktop mode, selected files are read through the existing Electron workspace bridge. In browser mode, the desktop companion must be paired first.
- Local Agent mode can call six bounded read-only tools: list/read/search the attached excerpts and list/read/search the explicitly selected workspace. Workspace listing and search are paginated and capped; individual file reads are limited to 8,000 characters and must match the safe workspace index. Arbitrary paths, shell/terminal commands, network calls and file writes are not registered. The selected local model must support Ollama tool calling.
- While local Agent tools run, NEXUS shows a live activity timeline with call number, registered tool name and started/completed/failed state. It deliberately omits tool arguments and file contents. This UI activity is an in-session view, not a separately durable execution-event log; the saved conversation remains device-local in IndexedDB.
- Local Plan and Debug modes provide model responses only; they do not create server task plans or run diagnostics. Local Agent mode uses the six bounded read-only tools described above. Shell commands, file writes, patch application and deployment remain behind the authenticated, governed NEXUS execution and patch-approval flows.
- Ollama must allow the exact origin used by the browser. A CORS failure is a local Ollama configuration issue, not a reason to disable browser security. Desktop mode uses IPC and does not need browser CORS configuration.

## Troubleshooting

- If no models appear, run `ollama list` and pull a model.
- If the model server cannot be reached, confirm `ollama serve` is listening on port `11434`.
- If the request is blocked by CORS, set `OLLAMA_ORIGINS` to the exact ODEI origin and restart Ollama.
- If workspace selection is empty, pair the desktop companion and open a local workspace first.
