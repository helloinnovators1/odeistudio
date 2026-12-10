# NEXUS local AI demo

The local demo now connects to an Ollama instance on the same computer. It does not use ODID, the cloud API, browser-held provider credentials, or a remote model endpoint.

## Start a local model

1. Install and start [Ollama](https://ollama.com/).
2. Pull a model, for example:

   ```powershell
   ollama pull qwen2.5-coder:7b
   ```

3. Allow the exact local ODEI development origin in Ollama's CORS configuration. For the default web development server:

   ```powershell
   $env:OLLAMA_ORIGINS="http://127.0.0.1:3002"
   ollama serve
   ```

   If the server is already running as a Windows service, configure the environment variable for that service and restart it. Do not use a wildcard origin.

4. Open NEXUS in local demo mode, keep the default URL `http://127.0.0.1:11434`, select **Connect / refresh**, and choose an installed model.
5. Pair the ODEI desktop companion to the local workspace. Explicitly select the files to attach; NEXUS reads only those selected files and enforces the existing context limits.
6. Tick the local-model consent checkbox and send a message.

## Local data and boundaries

- Model discovery and chat requests are restricted to HTTP loopback URLs (`localhost`, `127.0.0.1`, or `::1`). HTTPS or remote hosts are rejected by the local-demo transport.
- Chat is streamed from Ollama's local `/api/chat` endpoint. The model and conversation text are not sent to ODEI's cloud API.
- Local demo conversation history is stored in IndexedDB on this browser/device. You can start a new local chat and reopen saved local conversations; they are not synchronized to the cloud project conversation store.
- Repository context is opt-in and limited to five explicitly selected, eligible files, with per-file and combined character limits. Sensitive directories, environment files, credentials files and private-key files are excluded.
- Local Agent mode can call three bounded tools: list the attached files, read an attached file, and search attached excerpts. Tool execution is limited to the current explicit attachment set; arbitrary paths, shell/terminal commands, network calls and file writes are not registered. The selected local model must support Ollama tool calling.
- Local Plan and Debug modes provide model responses only; they do not create server task plans or run diagnostics. Local Agent mode executes only the three read-only excerpt tools. Shell commands, file writes, patch application and deployment remain behind the authenticated, governed NEXUS execution and patch-approval flows.
- Ollama must allow the exact origin used by the browser. A CORS failure is a local Ollama configuration issue, not a reason to disable browser security.

## Troubleshooting

- If no models appear, run `ollama list` and pull a model.
- If the model server cannot be reached, confirm `ollama serve` is listening on port `11434`.
- If the request is blocked by CORS, set `OLLAMA_ORIGINS` to the exact ODEI origin and restart Ollama.
- If workspace selection is empty, pair the desktop companion and open a local workspace first.
