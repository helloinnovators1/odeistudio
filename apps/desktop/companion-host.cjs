"use strict";
const path = require("node:path");
const fs = require("node:fs");
const net = require("node:net");
const readline = require("node:readline");
const { spawn } = require("node:child_process");

function validateOrigin(value) {
  let url;
  try { url = new URL(value); } catch { throw new TypeError("Invalid companion origin"); }
  const loopback = ["127.0.0.1", "localhost", "::1"].includes(url.hostname);
  if (!["https:", ...(loopback ? ["http:"] : [])].includes(url.protocol) ||
      !url.hostname || url.username || url.password || url.pathname !== "/" ||
      url.search || url.hash || value !== url.origin) throw new TypeError("Companion origin must be an exact HTTPS origin (HTTP only for loopback)");
  return value;
}
function safeRelativePath(value) {
  if (typeof value !== "string" || !value || value.length > 1024 || value.includes("\0") || path.isAbsolute(value)) throw new TypeError("Invalid workspace-relative path");
  const normalized = value.replace(/\\/g, "/");
  if (normalized.startsWith("//") || /^[A-Za-z]:\//.test(normalized) || normalized.split("/").some(part => !part || part === "." || part === "..")) throw new TypeError("Workspace path traversal is not allowed");
  return normalized;
}
function childEnvironment(source, origin, port) {
  const keys = ["PATH","Path","SYSTEMROOT","WINDIR","TEMP","TMP","HOME","USERPROFILE","LOCALAPPDATA","APPDATA","PROGRAMFILES","SYSTEMDRIVE","COMSPEC","LANG","LC_ALL","XDG_STATE_HOME"];
  const env = {};
  for (const key of keys) if (typeof source[key] === "string") env[key] = source[key];
  env.PYTHONUNBUFFERED = "1";
  env.ODEI_COMPANION_ALLOWED_ORIGINS = origin;
  env.ODEI_COMPANION_PORT = String(port);
  for (const key of ["ODEI_PATCH_APPROVAL_ISSUER","ODEI_PATCH_APPROVAL_PUBLIC_KEYS"]) if (source[key]) env[key] = source[key];
  return env;
}
async function freePort() {
  const server = net.createServer();
  await new Promise((resolve, reject) => { server.once("error", reject); server.listen(0, "127.0.0.1", resolve); });
  const address = server.address();
  const port = address && typeof address === "object" ? address.port : 0;
  await new Promise(resolve => server.close(resolve));
  if (!port) throw new Error("Could not allocate companion port");
  return port;
}
class CompanionHost {
  constructor({ executablePath, origin, environment = process.env, fetchImpl = fetch }) {
    this.executablePath = executablePath; this.origin = validateOrigin(origin);
    this.environment = environment; this.fetchImpl = fetchImpl;
    this.child = null; this.port = null; this.token = null; this.workspaceId = null;
    this.workspaceName = null; this.workspaceRoot = null; this.sessionExpiresAt = 0; this.lastError = null; this.starting = null;
  }
  status() {
    return { running: Boolean(this.child && this.child.exitCode === null && !this.child.killed),
      connected: Boolean(this.token && this.workspaceId), workspaceId: this.workspaceId,
      workspaceName: this.workspaceName, access: "read-only", error: this.lastError };
  }
  async start(selectedRoot) {
    if (this.starting) await this.starting;
    const root = fs.realpathSync(selectedRoot);
    if (!fs.statSync(root).isDirectory()) throw new Error("Selected workspace is not a directory");
    if (this.child && this.workspaceRoot === root && this.workspaceId) return this.status();
    this.starting = this.launch(root);
    try { return await this.starting; } finally { this.starting = null; }
  }
  async launch(root) {
    await this.stop();
    if (!this.executablePath || !fs.existsSync(this.executablePath)) throw new Error("Bundled ODEI companion executable is missing");
    const port = await freePort();
    const child = spawn(this.executablePath, ["--workspace-root", root, "--port", String(port)], {
      cwd: root, windowsHide: true, stdio: ["ignore", "pipe", "pipe"],
      env: childEnvironment(this.environment, this.origin, port),
    });
    this.child = child; this.port = port; this.lastError = null;
    let awaitingCode = false, codeSeen = false, resolveCode, rejectCode;
    const codeReady = new Promise((resolve, reject) => { resolveCode = resolve; rejectCode = reject; });
    const lines = readline.createInterface({ input: child.stdout });
    lines.on("line", line => {
      if (line.includes("one-time pairing code")) { awaitingCode = true; return; }
      if (awaitingCode && !codeSeen && /^[A-Za-z0-9_-]{20,128}$/.test(line.trim())) { codeSeen = true; resolveCode(line.trim()); }
    });
    child.stderr.on("data", chunk => { const message = String(chunk).trim(); if (message) this.lastError = message.slice(0, 500); });
    child.once("error", error => { rejectCode(error); this.lastError = error.message; });
    child.once("exit", (code, signal) => {
      lines.close(); if (!codeSeen) rejectCode(new Error("Companion exited before pairing"));
      if (this.child === child) {
        this.child = null; this.port = null; this.token = null; this.workspaceId = null; this.workspaceName = null; this.workspaceRoot = null; this.sessionExpiresAt = 0;
        if (code !== 0 && code !== null) this.lastError = "Companion exited (" + code + (signal ? ", " + signal : "") + ")";
      }
    });
    try {
      const code = await Promise.all([codeReady, this.waitHealthy(port, child)]).then(values => values[0]);
      const pair = await this.requestAt(port, "/v1/pair", { method: "POST", body: { code } });
      if (!pair || typeof pair.access_token !== "string" || !pair.access_token ||
          pair.token_type !== "Bearer" || !Array.isArray(pair.permissions) || !pair.permissions.includes("workspace:read")) throw new Error("Invalid companion pairing response");
      const list = await this.requestAt(port, "/v1/workspaces", { token: pair.access_token });
      if (!list || !Array.isArray(list.workspaces) || list.workspaces.length !== 1) throw new Error("Companion did not register exactly one selected workspace");
      const workspace = list.workspaces[0];
      if (!workspace || typeof workspace.workspace_id !== "string" || workspace.name !== path.basename(root) || workspace.access !== "read-only") throw new Error("Companion workspace binding does not match the selected read-only folder");
      this.token = pair.access_token; this.workspaceId = workspace.workspace_id; this.workspaceName = workspace.name; this.workspaceRoot = root; this.sessionExpiresAt = Date.now() + Math.max(1, Number(pair.expires_in) || 3600) * 1000;
      return this.status();
    } catch (error) {
      this.lastError = String(error && error.message || error).slice(0, 500);
      await this.stop(); throw error;
    }
  }
  async waitHealthy(port, child) {
    for (let i = 0; i < 48; i++) {
      if (this.child !== child || child.exitCode !== null) throw new Error("Companion exited during startup");
      try { const result = await this.requestAt(port, "/health"); if (result && result.status === "ok") return; } catch {}
      await new Promise(resolve => setTimeout(resolve, 250));
    }
    throw new Error("Companion did not become healthy within 12 seconds");
  }
  async requestAt(port, route, options = {}) {
    if ((!route.startsWith("/v1/") && route !== "/health") || route.startsWith("//")) throw new TypeError("Companion route is not permitted");
    const headers = { Origin: this.origin };
    if (options.token) headers.Authorization = "Bearer " + options.token;
    if (options.body !== undefined) headers["Content-Type"] = "application/json";
    const response = await this.fetchImpl("http://127.0.0.1:" + port + route, {
      method: options.method || "GET", headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      cache: "no-store", redirect: "error", signal: AbortSignal.timeout(4000),
    });
    if (response.status === 204) return null;
    const body = await response.json().catch(() => null);
    if (!response.ok) { const error = new Error(body && typeof body.detail === "string" ? body.detail : "Companion HTTP " + response.status); error.status = response.status; throw error; }
    return body;
  }
  async renewSession() {
    const renewed = await this.requestAt(this.port, "/v1/session/renew", { method: "POST", token: this.token });
    if (!renewed || typeof renewed.access_token !== "string" || !renewed.access_token ||
        renewed.token_type !== "Bearer" || !Number.isInteger(renewed.expires_in) || renewed.expires_in < 1) {
      throw new Error("Invalid companion session renewal");
    }
    this.token = renewed.access_token;
    this.sessionExpiresAt = Date.now() + renewed.expires_in * 1000;
  }
  async request(route) {
    if (!this.port || !this.token || !this.workspaceId) throw new Error("Selected workspace companion is not paired");
    if (this.sessionExpiresAt && Date.now() >= this.sessionExpiresAt - 60_000) {
      try { await this.renewSession(); }
      catch {
        const root = this.workspaceRoot;
        if (!root) throw new Error("Companion session expired and workspace binding is unavailable");
        await this.stop();
        await this.launch(root);
      }
    }
    try { return await this.requestAt(this.port, route, { token: this.token }); }
    catch (error) {
      if (error.status !== 401) throw error;
      const root = this.workspaceRoot;
      if (!root) throw error;
      await this.stop();
      await this.launch(root);
      return this.requestAt(this.port, route, { token: this.token });
    }
  }
  async listFiles() {
    const result = await this.request("/v1/workspaces/" + encodeURIComponent(this.workspaceId) + "/files");
    if (!result || result.workspace_id !== this.workspaceId || !Array.isArray(result.files)) throw new Error("Invalid companion file inventory");
    return result.files;
  }
  async readFile(value) {
    const relative = safeRelativePath(value), query = new URLSearchParams({ path: relative });
    const result = await this.request("/v1/workspaces/" + encodeURIComponent(this.workspaceId) + "/file?" + query);
    if (!result || result.workspace_id !== this.workspaceId || result.path !== relative || typeof result.content !== "string") throw new Error("Invalid companion file response");
    return result.content;
  }
  async stop() {
    const child = this.child, port = this.port, token = this.token;
    this.token = null; this.workspaceId = null; this.workspaceName = null; this.workspaceRoot = null; this.sessionExpiresAt = 0; this.port = null;
    if (port && token) { try { await this.requestAt(port, "/v1/session/revoke", { method: "POST", token }); } catch {} }
    if (!child || child.exitCode !== null) { if (this.child === child) this.child = null; return; }
    await new Promise(resolve => {
      let done = false, timer;
      const finish = () => { if (done) return; done = true; if (timer) clearTimeout(timer); resolve(); };
      child.once("exit", finish);
      try { child.kill("SIGTERM"); } catch { finish(); return; }
      timer = setTimeout(() => { try { child.kill("SIGKILL"); } catch {} finish(); }, 1500);
      if (timer.unref) timer.unref();
    });
    if (this.child === child) this.child = null;
  }
  terminate() {
    const child = this.child; this.token = null; this.workspaceId = null; this.workspaceName = null; this.workspaceRoot = null; this.port = null; this.child = null;
    if (child && child.exitCode === null) { try { child.kill("SIGTERM"); } catch {} }
  }
}
module.exports = { CompanionHost, validateOrigin, safeRelativePath, childEnvironment, freePort };
