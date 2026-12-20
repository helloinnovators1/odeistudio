"use strict";
const path = require("node:path");
const fs = require("node:fs");
const net = require("node:net");
const readline = require("node:readline");
const { spawn } = require("node:child_process");

function companionExitMessage(lastError) {
  const detail = typeof lastError === "string" ? lastError.trim().slice(0, 500) : "";
  return detail ? "Companion exited before pairing: " + detail : "Companion exited before pairing";
}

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
function isSafeExactRelativePath(value) {
  try { return safeRelativePath(value) === value; }
  catch { return false; }
}
function childEnvironment(source, origin, port) {
  const keys = ["PATH","Path","SYSTEMROOT","WINDIR","TEMP","TMP","HOME","USERPROFILE","LOCALAPPDATA","APPDATA","PROGRAMFILES","SYSTEMDRIVE","COMSPEC","LANG","LC_ALL","XDG_STATE_HOME"];
  const env = {};
  for (const key of keys) if (typeof source[key] === "string") env[key] = source[key];
  env.PYTHONUNBUFFERED = "1";
  env.ODEI_COMPANION_ALLOWED_ORIGINS = origin;
  env.ODEI_COMPANION_PORT = String(port);
  if (typeof source.ODEI_PATCH_APPROVAL_ISSUER === "string" && source.ODEI_PATCH_APPROVAL_ISSUER &&
      typeof source.ODEI_PATCH_APPROVAL_PUBLIC_KEYS === "string" && source.ODEI_PATCH_APPROVAL_PUBLIC_KEYS) {
    env.ODEI_PATCH_APPROVAL_ISSUER = source.ODEI_PATCH_APPROVAL_ISSUER;
    env.ODEI_PATCH_APPROVAL_PUBLIC_KEYS = source.ODEI_PATCH_APPROVAL_PUBLIC_KEYS;
  }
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
  constructor({
    executablePath, origin, environment = process.env, fetchImpl = fetch,
    spawnImpl = spawn, freePortImpl = freePort, pairingCodeTimeoutMs = 12_000,
  }) {
    this.executablePath = executablePath; this.origin = validateOrigin(origin);
    this.environment = environment; this.fetchImpl = fetchImpl; this.spawnImpl = spawnImpl; this.freePortImpl = freePortImpl;
    this.pairingCodeTimeoutMs = Number.isInteger(pairingCodeTimeoutMs) && pairingCodeTimeoutMs > 0
      ? Math.min(pairingCodeTimeoutMs, 60_000) : 12_000;
    this.child = null; this.port = null; this.token = null; this.workspaceId = null; this.renewing = null; this.recovering = null; this.recoveryGeneration = 0;
    this.workspaceName = null; this.workspaceRoot = null; this.sessionExpiresAt = 0; this.access = "read-only"; this.allowPatchApply = Boolean(environment.ODEI_PATCH_APPROVAL_ISSUER && environment.ODEI_PATCH_APPROVAL_PUBLIC_KEYS); this.lastError = null; this.starting = null;
  }
  status() {
    return { running: Boolean(this.child && this.child.exitCode === null && !this.child.killed),
      connected: Boolean(this.token && this.workspaceId), workspaceId: this.workspaceId,
      workspaceName: this.workspaceName, access: this.access, error: this.lastError };
  }
  isBoundTo(selectedRoot) {
    try { return Boolean(this.status().connected && this.workspaceRoot && this.workspaceRoot === fs.realpathSync(selectedRoot)); }
    catch { return false; }
  }
  start(selectedRoot) {
    let root;
    try {
      root = fs.realpathSync(selectedRoot);
      if (!fs.statSync(root).isDirectory()) throw new Error("Selected workspace is not a directory");
    } catch (error) {
      const rejected = Promise.reject(error);
      rejected.catch(() => {});
      return rejected;
    }
    if (this.child && this.workspaceRoot === root && this.workspaceId) return Promise.resolve(this.status());
    const generation = ++this.recoveryGeneration;
    const starting = this.launch(root, { recoveryGeneration: generation });
    const result = starting.finally(() => {
      if (this.starting === result) this.starting = null;
    });
    // Attach to the exact promise returned to callers. A competing workspace
    // start may supersede it before its original caller resumes.
    result.catch(() => {});
    this.starting = result;
    return result;
  }
  async launch(root, options = {}) {
    const generation = options.recoveryGeneration === undefined
      ? this.recoveryGeneration : options.recoveryGeneration;
    await this.stop({ recoveryGeneration: generation });
    const assertCurrent = () => {
      if (this.recoveryGeneration !== generation) throw new Error("Companion startup was superseded");
    };
    assertCurrent();
    if (!this.executablePath || !fs.existsSync(this.executablePath)) throw new Error("Bundled ODEI companion executable is missing");
    const port = await this.freePortImpl();
    assertCurrent();
    const args = ["--workspace-root", root, "--port", String(port)];
    if (this.allowPatchApply) args.push("--allow-patch-apply");
    const child = this.spawnImpl(this.executablePath, args, {
      cwd: path.dirname(this.executablePath), windowsHide: true, stdio: ["ignore", "pipe", "pipe"],
      env: childEnvironment(this.environment, this.origin, port),
    });
    this.child = child; this.port = port; this.lastError = null;
    const assertChildCurrent = () => {
      assertCurrent();
      if (this.child !== child) throw new Error("Companion was replaced during startup");
      if (child.exitCode !== null) throw new Error("Companion exited during startup");
    };
    let awaitingCode = false, codeSeen = false, resolveCode, rejectCode, codeTimer;
    const codeReady = new Promise((resolve, reject) => {
      resolveCode = value => { if (codeTimer) clearTimeout(codeTimer); resolve(value); };
      rejectCode = error => { if (codeTimer) clearTimeout(codeTimer); reject(error); };
      codeTimer = setTimeout(
        () => rejectCode(new Error("Companion did not emit its one-time pairing code before the startup deadline")),
        this.pairingCodeTimeoutMs,
      );
    });
    const childUnavailable = new Promise(resolve => { child.once("exit", resolve); child.once("error", resolve); });
    const requestWhileChildAlive = async (...args) => {
      const childExited = Symbol("companion-exited");
      const result = await Promise.race([
        this.requestAt(...args),
        childUnavailable.then(() => childExited),
      ]);
      if (result === childExited) {
        assertCurrent();
        throw new Error("Companion exited during startup (exit/error event)");
      }
      assertChildCurrent();
      return result;
    };
    const lines = readline.createInterface({ input: child.stdout });
    lines.on("line", line => {
      if (line.includes("one-time pairing code")) { awaitingCode = true; return; }
      if (awaitingCode && !codeSeen && /^[A-Za-z0-9_-]{20,128}$/.test(line.trim())) { codeSeen = true; resolveCode(line.trim()); }
    });
    child.stderr.on("data", chunk => { const message = String(chunk).trim(); if (this.child === child && message) this.lastError = message.slice(0, 500); });
    child.once("error", error => { rejectCode(error); if (this.child === child) this.lastError = error.message; });
    child.once("exit", (code, signal) => {
      lines.close(); if (!codeSeen) rejectCode(new Error(companionExitMessage(this.lastError)));
      if (this.child === child) {
        this.child = null; this.port = null; this.token = null; this.workspaceId = null; this.workspaceName = null; this.workspaceRoot = null; this.sessionExpiresAt = 0; this.renewing = null; this.access = "read-only";
        if (code !== 0 && code !== null) this.lastError = "Companion exited (" + code + (signal ? ", " + signal : "") + ")";
      }
    });
    try {
      const code = await Promise.all([codeReady, this.waitHealthy(port, child)]).then(values => values[0]);
      assertCurrent();
      const pair = await requestWhileChildAlive(port, "/v1/pair", { method: "POST", body: { code } });
      assertChildCurrent();
      if (!pair || typeof pair.access_token !== "string" || !pair.access_token ||
          pair.token_type !== "Bearer" || !Number.isInteger(pair.expires_in) || pair.expires_in < 1 || pair.expires_in > 86_400 ||
          !Array.isArray(pair.permissions) || !pair.permissions.includes("workspace:read")) throw new Error("Invalid companion pairing response");
      const list = await requestWhileChildAlive(port, "/v1/workspaces", { token: pair.access_token });
      assertChildCurrent();
      if (!list || !Array.isArray(list.workspaces) || list.workspaces.length !== 1) throw new Error("Companion did not register exactly one selected workspace");
      const workspace = list.workspaces[0];
      const expectedAccess = this.allowPatchApply ? ["read-only", "approval-gated"] : ["read-only"];
      if (!workspace || typeof workspace.workspace_id !== "string" || workspace.name !== path.basename(root) || !expectedAccess.includes(workspace.access)) throw new Error("Companion workspace binding does not match the selected folder or configured write policy");
      assertChildCurrent();
      this.token = pair.access_token; this.workspaceId = workspace.workspace_id; this.workspaceName = workspace.name; this.workspaceRoot = root; this.access = workspace.access; this.sessionExpiresAt = Date.now() + Math.max(1, Number(pair.expires_in) || 3600) * 1000;
      return this.status();
    } catch (error) {
      if (this.recoveryGeneration === generation && this.child === child) {
        this.lastError = String(error && error.message || error).slice(0, 500);
        await this.stop({ recoveryGeneration: generation });
      }
      throw error;
    }
  }
  async waitHealthy(port, child) {
    const deadline = Date.now() + 12_000;
    while (Date.now() < deadline) {
      if (this.child !== child || child.exitCode !== null) throw new Error("Companion exited during startup");
      try { const result = await this.requestAt(port, "/health"); if (result && result.status === "ok") return; } catch {}
      const remaining = deadline - Date.now();
      if (remaining > 0) await new Promise(resolve => setTimeout(resolve, Math.min(250, remaining)));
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
      cache: "no-store", redirect: "error", signal: AbortSignal.timeout(options.timeoutMs || 4000),
    });
    if (response.status === 204) return null;
    const body = await response.json().catch(() => null);
    if (!response.ok) {
      const detail = body && body.detail;
      const message = typeof detail === "string"
        ? detail
        : detail && typeof detail.message === "string"
          ? detail.message
          : "Companion HTTP " + response.status;
      const error = new Error(message);
      error.status = response.status;
      if (detail && typeof detail === "object" && !Array.isArray(detail)) {
        if (typeof detail.code === "string") error.code = detail.code;
        if (typeof detail.transaction_id === "string") error.transactionId = detail.transaction_id;
        if (Array.isArray(detail.paths)) error.paths = detail.paths.slice(0, 20);
      }
      throw error;
    }
    return body;
  }
  async renewSession() {
    // Coalesce concurrent requests so one rotating bearer token is never
    // renewed twice with the same predecessor token.
    if (this.renewing) return this.renewing;
    const port = this.port, token = this.token;
    const renewal = (async () => {
      const renewed = await this.requestAt(port, "/v1/session/renew", { method: "POST", token });
      if (!renewed || typeof renewed.access_token !== "string" || !renewed.access_token ||
          renewed.token_type !== "Bearer" || !Number.isInteger(renewed.expires_in) || renewed.expires_in < 1) {
        throw new Error("Invalid companion session renewal");
      }
      // A stop/re-pair may have superseded this request while it was in flight.
      if (this.port !== port || this.token !== token) {
        throw new Error("Companion session changed during renewal");
      }
      this.token = renewed.access_token;
      this.sessionExpiresAt = Date.now() + renewed.expires_in * 1000;
    })();
    this.renewing = renewal;
    try { await renewal; }
    finally { if (this.renewing === renewal) this.renewing = null; }
  }
  recoverSession() {
    if (this.recovering) return this.recovering;
    const root = this.workspaceRoot;
    if (!root) {
      const rejected = Promise.reject(new Error("Companion session expired and workspace binding is unavailable"));
      rejected.catch(() => {});
      return rejected;
    }
    const generation = ++this.recoveryGeneration;
    let recovery;
    recovery = (async () => {
      try {
        await this.stop({ recoveryGeneration: generation });
        if (this.recoveryGeneration !== generation) throw new Error("Companion recovery was superseded");
        await this.launch(root, { recoveryGeneration: generation });
      } finally {
        if (this.recovering === recovery) this.recovering = null;
      }
    })();
    // This is the shared promise returned to all callers; handle a rejection
    // immediately even when its first caller awaits only after another start.
    recovery.catch(() => {});
    this.recovering = recovery;
    return recovery;
  }
  async request(route, options = {}) {
    if (this.recovering) await this.recovering;
    if (!this.port || !this.token || !this.workspaceId) throw new Error("Selected workspace companion is not paired");
    if (this.sessionExpiresAt && Date.now() >= this.sessionExpiresAt - 60_000) {
      try { await this.renewSession(); }
      catch {
        // All callers that observed the same failed single-flight renewal must
        // share one re-pair operation rather than racing separate child launches.
        await this.recoverSession();
      }
    }
    const requestPort = this.port;
    const requestToken = this.token;
    try { return await this.requestAt(requestPort, route, { ...options, token: requestToken }); }
    catch (error) {
      // Never replay a non-idempotent request after an authentication failure:
      // the caller must reconcile the operation before deciding whether to retry.
      const method = String(options.method || "GET").toUpperCase();
      if (error.status !== 401 || method !== "GET") throw error;
      // Concurrent expired-session GETs share one stop/re-pair cycle. A request
      // that lost the race waits for that cycle rather than killing its new child.
      if (this.recovering) await this.recovering;
      else if (this.port === requestPort && this.token === requestToken) await this.recoverSession();
      return this.requestAt(this.port, route, { ...options, token: this.token });
    }
  }
  async createApplyChallenge() {
    if (this.access !== "approval-gated") throw new Error("The selected workspace is read-only or signed patch approval is not configured");
    const result = await this.request("/v1/workspaces/" + encodeURIComponent(this.workspaceId) + "/apply-challenge", { method: "POST" });
    if (!result || result.workspace_id !== this.workspaceId || typeof result.challenge !== "string" ||
        !/^[A-Za-z0-9_-]{32,128}$/.test(result.challenge) || !Number.isInteger(result.expires_in) ||
        result.expires_in < 1 || result.expires_in > 120) throw new Error("Companion returned an invalid apply challenge");
    return result;
  }
  async applyApprovedPatch(input) {
    if (this.access !== "approval-gated") throw new Error("The selected workspace is not enabled for approved patch application");
    if (!input || typeof input !== "object" || Array.isArray(input)) throw new TypeError("Approved patch request is invalid");
    const { organizationId, projectId, proposalId, proposalVersion, challenge, capability, files } = input;
    if (![organizationId, projectId, proposalId].every(v => typeof v === "string" && v.length > 0 && v.length <= 128) ||
        !Number.isInteger(proposalVersion) || proposalVersion < 0 ||
        typeof challenge !== "string" || !/^[A-Za-z0-9_-]{32,128}$/.test(challenge) ||
        typeof capability !== "string" || !capability || capability.length > 8192 ||
        !Array.isArray(files) || files.length < 1 || files.length > 20) throw new TypeError("Approved patch request is outside the supported limits");
    let totalBytes = 0;
    const seen = new Set();
    const normalized = files.map(file => {
      if (!file || typeof file !== "object") throw new TypeError("Approved patch file is invalid");
      const relative = safeRelativePath(file.path);
      const folded = relative.toLocaleLowerCase("en-US");
      if (seen.has(folded)) throw new TypeError("Approved patch contains duplicate paths");
      seen.add(folded);
      if (!["create", "update", "delete"].includes(file.operation) ||
          !(file.base_sha256 === null || (typeof file.base_sha256 === "string" && /^[a-f0-9]{64}$/.test(file.base_sha256))) ||
          !(file.result_sha256 === null || (typeof file.result_sha256 === "string" && /^[a-f0-9]{64}$/.test(file.result_sha256))) ||
          !(file.content === null || typeof file.content === "string")) throw new TypeError("Approved patch file fields are invalid");
      if (file.operation === "create" && (file.base_sha256 !== null || file.content === null || file.result_sha256 === null)) throw new TypeError("Create operation fields are invalid");
      if (file.operation === "update" && (file.base_sha256 === null || file.content === null || file.result_sha256 === null)) throw new TypeError("Update operation fields are invalid");
      if (file.operation === "delete" && (file.base_sha256 === null || file.content !== null || file.result_sha256 !== null)) throw new TypeError("Delete operation fields are invalid");
      totalBytes += file.content === null ? 0 : Buffer.byteLength(file.content, "utf8");
      return { path: relative, operation: file.operation, base_sha256: file.base_sha256, result_sha256: file.result_sha256, content: file.content };
    });
    if (totalBytes > 5 * 1024 * 1024) throw new TypeError("Approved patch exceeds the 5 MB aggregate content limit");
    const result = await this.request("/v1/workspaces/" + encodeURIComponent(this.workspaceId) + "/apply-patch", {
      method: "POST", timeoutMs: 60_000,
      body: { organization_id: organizationId, project_id: projectId, proposal_id: proposalId,
        proposal_version: proposalVersion, companion_challenge: challenge, capability, files: normalized },
    });
    if (!result || result.workspace_id !== this.workspaceId || result.proposal_id !== proposalId ||
        result.proposal_version !== proposalVersion || result.applied !== true ||
        result.transaction_semantics !== "durable-write-ahead-journal-with-crash-recovery" ||
        typeof result.transaction_id !== "string" || !result.transaction_id || result.transaction_id.length > 128 ||
        result.rollback_required !== false || !Array.isArray(result.files) || result.files.length !== normalized.length ||
        result.files.some((item, index) => !item || item.path !== normalized[index].path ||
          item.operation !== normalized[index].operation ||
          item.result_sha256 !== (normalized[index].result_sha256 || "") || item.applied !== true ||
          item.durability_confirmed !== true)) throw new Error("Companion returned a patch without confirmed filesystem durability");
    let receiptVerified = false;
    try {
      const receipt = await this.request("/v1/workspaces/" + encodeURIComponent(this.workspaceId) +
        "/transactions/" + encodeURIComponent(result.transaction_id));
      receiptVerified = Boolean(receipt && receipt.workspace_id === this.workspaceId &&
        receipt.transaction_id === result.transaction_id && receipt.state === "committed" &&
        receipt.receipt && receipt.receipt.file_count === normalized.length &&
        Array.isArray(receipt.receipt.applied_paths) && receipt.receipt.applied_paths.length === normalized.length &&
        receipt.receipt.applied_paths.every((value, index) => value === normalized[index].path));
    } catch {}
    if (!receiptVerified) {
      throw new Error(
        "Patch transaction was applied but its durable receipt could not be verified; inspect transaction " +
        result.transaction_id + " before retrying."
      );
    }
    return { ...result, receipt_verified: true };
  }
  async listFiles() {
    const result = await this.request("/v1/workspaces/" + encodeURIComponent(this.workspaceId) + "/files");
    if (!result || result.workspace_id !== this.workspaceId || !Array.isArray(result.files)) throw new Error("Invalid companion file inventory");
    return result.files;
  }
  async searchFiles(query, limit = 50) {
    if (typeof query !== "string" || !query.trim() || query.length > 200 || query.includes("\0") ||
        !Number.isInteger(limit) || limit < 1 || limit > 50) throw new TypeError("Workspace search query or result limit is invalid");
    const params = new URLSearchParams({ q: query.trim(), limit: String(limit) });
    const result = await this.request("/v1/workspaces/" + encodeURIComponent(this.workspaceId) + "/search?" + params.toString());
    if (!result || result.workspace_id !== this.workspaceId || !Array.isArray(result.matches) || result.matches.length > limit ||
        !Number.isInteger(result.scanned_files) || result.scanned_files < 0 ||
        !Number.isInteger(result.bytes_scanned) || result.bytes_scanned < 0 || result.bytes_scanned > 20_000_000 ||
        !Number.isInteger(result.skipped_files) || result.skipped_files < 0 || typeof result.truncated !== "boolean" ||
        typeof result.index_version !== "string" || result.matches.some(item => !item ||
          typeof item.path !== "string" || !isSafeExactRelativePath(item.path) ||
          !Number.isInteger(item.line) || item.line < 1 || typeof item.snippet !== "string" || item.snippet.length > 500 ||
          typeof item.content_sha256 !== "string" || !/^[a-f0-9]{64}$/.test(item.content_sha256) ||
          typeof item.index_version !== "string")) throw new Error("Companion returned an invalid workspace search response");
    return result;
  }
  async readFile(value) {
    const relative = safeRelativePath(value), query = new URLSearchParams({ path: relative });
    const result = await this.request("/v1/workspaces/" + encodeURIComponent(this.workspaceId) + "/file?" + query);
    if (!result || result.workspace_id !== this.workspaceId || result.path !== relative || typeof result.content !== "string") throw new Error("Invalid companion file response");
    return result.content;
  }
  async stop(options = {}) {
    if (options.recoveryGeneration === undefined) this.recoveryGeneration += 1;
    else if (this.recoveryGeneration !== options.recoveryGeneration) throw new Error("Companion recovery was superseded");
    const child = this.child, port = this.port, token = this.token;
    this.token = null; this.workspaceId = null; this.workspaceName = null; this.workspaceRoot = null; this.sessionExpiresAt = 0; this.renewing = null; this.access = "read-only"; this.port = null;
    if (port && token) { try { await this.requestAt(port, "/v1/session/revoke", { method: "POST", token }); } catch {} }
    if (!child || child.exitCode !== null) { if (this.child === child) this.child = null; return; }
    await new Promise(resolve => {
      let done = false, timer;
      const finish = () => { if (done) return; done = true; if (timer) clearTimeout(timer); resolve(); };
      child.once("exit", finish);
      try { child.kill("SIGTERM"); } catch { finish(); return; }
      timer = setTimeout(() => {
        try { child.kill("SIGKILL"); } catch { finish(); return; }
        timer = setTimeout(finish, 1000);
      }, 1500);
      if (timer.unref) timer.unref();
    });
    if (this.child === child) this.child = null;
  }
  terminate() {
    this.recoveryGeneration += 1;
    this.recovering = null;
    this.renewing = null;
    const child = this.child; this.token = null; this.workspaceId = null; this.workspaceName = null; this.workspaceRoot = null; this.port = null; this.child = null;
    if (child && child.exitCode === null) { try { child.kill("SIGKILL"); } catch {} }
  }
}
module.exports = { CompanionHost, validateOrigin, safeRelativePath, childEnvironment, freePort, companionExitMessage };
