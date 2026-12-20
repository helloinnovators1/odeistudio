const test=require("node:test"),assert=require("node:assert/strict");
const {validateOrigin,safeRelativePath,childEnvironment,companionExitMessage}=require("../companion-host.cjs");
test("companion startup errors preserve bounded child stderr diagnostics",()=>{assert.equal(companionExitMessage("ImportError: missing module"),"Companion exited before pairing: ImportError: missing module");assert.equal(companionExitMessage("x".repeat(700)).length,"Companion exited before pairing: ".length+500);assert.equal(companionExitMessage(""),"Companion exited before pairing")});
test("companion origin permits exact HTTPS and loopback HTTP only",()=>{assert.equal(validateOrigin("https://odeistudio.vercel.app"),"https://odeistudio.vercel.app");assert.equal(validateOrigin("http://127.0.0.1:3002"),"http://127.0.0.1:3002");for(const v of ["http://example.com","https://example.com/path","file:///tmp/app"])assert.throws(()=>validateOrigin(v))});
test("companion file bridge rejects traversal",()=>{assert.equal(safeRelativePath("src/main.ts"),"src/main.ts");assert.equal(safeRelativePath("src\\main.ts"),"src/main.ts");for(const v of ["","../secret","src/../secret","/etc/passwd","C:\\secret","a//b","a/./b","a\0b"])assert.throws(()=>safeRelativePath(v))});
test("companion child gets only required environment and public verification keys",()=>{const e=childEnvironment({PATH:"/usr/bin",ODEI_PATCH_APPROVAL_ISSUER:"https://api.example",ODEI_PATCH_APPROVAL_PUBLIC_KEYS:"{}",ODEI_PATCH_APPROVAL_PRIVATE_KEY:"secret",MONGODB_URI:"secret",API_SECRET:"secret"},"https://odeistudio.vercel.app",4321);assert.equal(e.PATH,"/usr/bin");assert.equal(e.ODEI_COMPANION_PORT,"4321");assert.equal(e.ODEI_PATCH_APPROVAL_PUBLIC_KEYS,"{}");assert.equal(e.ODEI_PATCH_APPROVAL_PRIVATE_KEY,undefined);assert.equal(e.MONGODB_URI,undefined);assert.equal(e.API_SECRET,undefined)});

const { CompanionHost } = require("../companion-host.cjs");
test("native patch application stays disabled unless issuer and pinned public keys are both configured", () => {
  const missingKeys = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: { ODEI_PATCH_APPROVAL_ISSUER: "https://api.example" } });
  const complete = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: { ODEI_PATCH_APPROVAL_ISSUER: "https://api.example", ODEI_PATCH_APPROVAL_PUBLIC_KEYS: "{}" } });
  assert.equal(missingKeys.allowPatchApply, false);
  assert.equal(complete.allowPatchApply, true);
});
test("read-only desktop workspaces reject apply challenges and patch writes", async () => {
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  await assert.rejects(host.createApplyChallenge(), /read-only/);
  await assert.rejects(host.applyApprovedPatch({}), /not enabled/);
});
test("approved native patch bridge rejects unsafe paths and malformed file operations before transport", async () => {
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  host.access = "approval-gated";
  await assert.rejects(host.applyApprovedPatch({
    organizationId: "org", projectId: "project", proposalId: "proposal", proposalVersion: 1,
    challenge: "C".repeat(43), capability: "signed", files: [{
      path: "../outside.txt", operation: "update", base_sha256: "a".repeat(64),
      result_sha256: "b".repeat(64), content: "x",
    }],
  }), /traversal/);
});
test("partial signing configuration is omitted rather than starting a broken writable companion", () => {
  const env = childEnvironment({ ODEI_PATCH_APPROVAL_ISSUER: "https://api.example" }, "https://odeistudio.vercel.app", 8765);
  assert.equal(env.ODEI_PATCH_APPROVAL_ISSUER, undefined);
  assert.equal(env.ODEI_PATCH_APPROVAL_PUBLIC_KEYS, undefined);
});

test("native apply challenge is POSTed only for an approval-gated workspace", async () => {
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  host.access = "approval-gated"; host.port = 8765; host.token = "main-process-only"; host.workspaceId = "workspace-1";
  host.sessionExpiresAt = Date.now() + 120_000;
  host.requestAt = async (port, route, options) => {
    assert.equal(port, 8765);
    assert.equal(route, "/v1/workspaces/workspace-1/apply-challenge");
    assert.equal(options.method, "POST");
    assert.equal(options.token, "main-process-only");
    return { workspace_id: "workspace-1", challenge: "C".repeat(43), expires_in: 60 };
  };
  const challenge = await host.createApplyChallenge();
  assert.equal(challenge.workspace_id, "workspace-1");
});
test("native apply bridge forwards only bounded patch fields and validates durable receipt", async () => {
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  host.access = "approval-gated"; host.port = 8765; host.token = "main-process-only"; host.workspaceId = "workspace-1";
  host.sessionExpiresAt = Date.now() + 120_000;
  host.requestAt = async (_port, route, options) => {
    if (route.endsWith("/apply-patch")) {
      assert.equal(route, "/v1/workspaces/workspace-1/apply-patch");
      assert.equal(options.method, "POST");
      assert.equal(options.timeoutMs, 60_000);
      assert.equal(options.body.files[0].unified_diff, undefined);
      return {
        workspace_id: "workspace-1", proposal_id: "proposal-1", proposal_version: 2,
        applied: true, transaction_id: "transaction-1",
        transaction_semantics: "durable-write-ahead-journal-with-crash-recovery",
        rollback_required: false,
        files: [{ path: "src/main.ts", operation: "update", result_sha256: "b".repeat(64), applied: true, durability_confirmed: true }],
      };
    }
    assert.equal(route, "/v1/workspaces/workspace-1/transactions/transaction-1");
    return { workspace_id: "workspace-1", transaction_id: "transaction-1", state: "committed",
      receipt: { file_count: 1, applied_paths: ["src/main.ts"] } };
  };
  const result = await host.applyApprovedPatch({
    organizationId: "org-1", projectId: "project-1", proposalId: "proposal-1",
    proposalVersion: 2, challenge: "C".repeat(43), capability: "signed-capability",
    files: [{ path: "src/main.ts", operation: "update", base_sha256: "a".repeat(64),
      result_sha256: "b".repeat(64), content: "new", unified_diff: "not-forwarded" }],
  });
  assert.equal(result.transaction_id, "transaction-1");
  assert.equal(result.receipt_verified, true);
});

const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
test("companion binding distinguishes same-named folders by canonical root", () => {
  const base = fs.mkdtempSync(path.join(os.tmpdir(), "odei-binding-"));
  const first = path.join(base, "one", "workspace");
  const second = path.join(base, "two", "workspace");
  fs.mkdirSync(first, { recursive: true });
  fs.mkdirSync(second, { recursive: true });
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  host.child = { exitCode: null, killed: false };
  host.token = "session";
  host.workspaceId = "opaque-workspace-id";
  host.workspaceRoot = fs.realpathSync(first);
  try {
    assert.equal(host.isBoundTo(first), true);
    assert.equal(host.isBoundTo(second), false);
  } finally {
    host.terminate();
    fs.rmSync(base, { recursive: true, force: true });
  }
});


test("companion renews an expiring session inside the main process before workspace requests", async () => {
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  host.port = 8765;
  host.token = "old-main-process-session";
  host.workspaceId = "workspace-1";
  host.sessionExpiresAt = Date.now() + 30_000;
  host.requestAt = async (_port, route, options) => {
    if (route === "/v1/session/renew") {
      assert.equal(options.method, "POST");
      assert.equal(options.token, "old-main-process-session");
      return { access_token: "rotated-main-process-session", token_type: "Bearer", expires_in: 3600 };
    }
    assert.equal(route, "/v1/workspaces/workspace-1/files");
    assert.equal(options.token, "rotated-main-process-session");
    return { workspace_id: "workspace-1", files: [] };
  };
  const result = await host.request("/v1/workspaces/workspace-1/files");
  assert.deepEqual(result.files, []);
  assert.equal(host.token, "rotated-main-process-session");
  assert.ok(host.sessionExpiresAt > Date.now() + 3_000_000);
});

test("companion revokes its main-process bearer session before graceful shutdown", async () => {
  const { EventEmitter } = require("node:events");
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  const child = new EventEmitter();
  child.exitCode = null;
  child.killed = false;
  child.kill = (signal) => {
    assert.equal(signal, "SIGTERM");
    child.killed = true;
    setImmediate(() => { child.exitCode = 0; child.emit("exit", 0, null); });
  };
  host.child = child;
  host.port = 8765;
  host.token = "revoked-on-stop";
  host.workspaceId = "workspace-1";
  host.workspaceRoot = "/selected/workspace";
  let revoked = false;
  host.requestAt = async (port, route, options) => {
    assert.equal(port, 8765);
    assert.equal(route, "/v1/session/revoke");
    assert.equal(options.method, "POST");
    assert.equal(options.token, "revoked-on-stop");
    revoked = true;
    return null;
  };
  await host.stop();
  assert.equal(revoked, true);
  assert.equal(host.status().connected, false);
  assert.equal(host.status().running, false);
  assert.equal(host.token, null);
});


test("native workspace search uses the paired main-process session and validates bounded provenance", async () => {
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  host.port = 8765; host.token = "main-process-only"; host.workspaceId = "workspace-1";
  host.sessionExpiresAt = Date.now() + 120_000;
  host.requestAt = async (_port, route, options) => {
    assert.match(route, /^\/v1\/workspaces\/workspace-1\/search\?/);
    assert.match(route, /q=needle/);
    assert.equal(options.token, "main-process-only");
    return { workspace_id: "workspace-1", matches: [{ path: "src/main.ts", line: 2, snippet: "needle", content_sha256: "a".repeat(64), index_version: "literal-search-v2" }], scanned_files: 1, bytes_scanned: 20, skipped_files: 0, truncated: false, index_version: "literal-search-v2" };
  };
  const result = await host.searchFiles("needle");
  assert.equal(result.matches[0].path, "src/main.ts");
  host.requestAt = async () => ({ workspace_id: "workspace-1", matches: [{ path: "../outside", line: 1, snippet: "x", content_sha256: "a".repeat(64), index_version: "v2" }], scanned_files: 1, bytes_scanned: 1, skipped_files: 0, truncated: false, index_version: "v2" });
  await assert.rejects(host.searchFiles("needle"), /invalid workspace search response/i);
});

test("native patch bridge fails closed when the durable transaction receipt is missing or uncommitted", async () => {
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  host.access = "approval-gated"; host.port = 8765; host.token = "main-process-only"; host.workspaceId = "workspace-1";
  host.sessionExpiresAt = Date.now() + 120_000;
  host.requestAt = async (_port, route) => {
    if (route.endsWith("/apply-patch")) {
      return {
        workspace_id: "workspace-1", proposal_id: "proposal-1", proposal_version: 2,
        applied: true, transaction_id: "transaction-unverified",
        transaction_semantics: "durable-write-ahead-journal-with-crash-recovery",
        rollback_required: false,
        files: [{ path: "src/main.ts", operation: "update", result_sha256: "b".repeat(64), applied: true, durability_confirmed: true }],
      };
    }
    return { workspace_id: "workspace-1", transaction_id: "transaction-unverified", state: "pending",
      receipt: { file_count: 1, applied_paths: ["src/main.ts"] } };
  };
  await assert.rejects(host.applyApprovedPatch({
    organizationId: "org-1", projectId: "project-1", proposalId: "proposal-1",
    proposalVersion: 2, challenge: "C".repeat(43), capability: "signed-capability",
    files: [{ path: "src/main.ts", operation: "update", base_sha256: "a".repeat(64),
      result_sha256: "b".repeat(64), content: "new" }],
  }), /transaction-unverified.*before retrying/i);
});



test("native patch bridge rejects a file operation without confirmed durability", async () => {
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  host.access = "approval-gated"; host.port = 8765; host.token = "main-process-only"; host.workspaceId = "workspace-1";
  host.sessionExpiresAt = Date.now() + 120_000;
  host.requestAt = async () => ({
    workspace_id: "workspace-1", proposal_id: "proposal-1", proposal_version: 1,
    applied: true, transaction_id: "transaction-uncertain",
    transaction_semantics: "durable-write-ahead-journal-with-crash-recovery",
    rollback_required: false,
    files: [{
      path: "src/main.ts", operation: "update", result_sha256: "b".repeat(64),
      applied: true, durability_confirmed: false,
    }],
  });
  await assert.rejects(host.applyApprovedPatch({
    organizationId: "org-1", projectId: "project-1", proposalId: "proposal-1",
    proposalVersion: 1, challenge: "C".repeat(43), capability: "signed-capability",
    files: [{
      path: "src/main.ts", operation: "update", base_sha256: "a".repeat(64),
      result_sha256: "b".repeat(64), content: "new",
    }],
  }), /confirmed filesystem durability/);
});

test("companion bridge preserves structured recovery details and transaction identifiers", async () => {
  const host = new CompanionHost({
    executablePath: "unused",
    origin: "https://odeistudio.vercel.app",
    environment: {},
    fetchImpl: async () => ({
      status: 503,
      ok: false,
      json: async () => ({
        detail: {
          code: "PATCH_DURABILITY_UNCONFIRMED",
          message: "Filesystem durability could not be confirmed.",
          transaction_id: "transaction-uncertain",
          paths: ["src/main.ts"],
        },
      }),
    }),
  });
  await assert.rejects(
    host.requestAt(8765, "/v1/workspaces/workspace-1/apply-patch", { method: "POST" }),
    error => error.status === 503
      && error.code === "PATCH_DURABILITY_UNCONFIRMED"
      && error.transactionId === "transaction-uncertain"
      && error.paths[0] === "src/main.ts"
      && /durability could not be confirmed/.test(error.message),
  );
});


test("companion never automatically replays a POST after a 401 response", async () => {
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  host.port = 8765; host.token = "session"; host.workspaceId = "workspace-1";
  host.sessionExpiresAt = Date.now() + 120_000;
  let calls = 0, restarts = 0;
  host.requestAt = async () => {
    calls += 1;
    const error = new Error("unauthorized");
    error.status = 401;
    throw error;
  };
  host.stop = async () => { restarts += 1; };
  host.launch = async () => { restarts += 1; };
  await assert.rejects(host.request("/v1/workspaces/workspace-1/apply-patch", {
    method: "POST", body: { proposal_id: "proposal-1" },
  }), error => error.status === 401);
  assert.equal(calls, 1);
  assert.equal(restarts, 0);
});

test("companion may renew and retry an idempotent GET after a 401 response", async () => {
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  host.port = 8765; host.token = "old-session"; host.workspaceId = "workspace-1";
  host.workspaceRoot = "/selected/workspace";
  host.sessionExpiresAt = Date.now() + 120_000;
  let calls = 0, restarts = 0;
  host.requestAt = async (_port, _route, options) => {
    calls += 1;
    if (calls === 1) {
      const error = new Error("unauthorized");
      error.status = 401;
      throw error;
    }
    assert.equal(options.token, "new-session");
    return { files: [] };
  };
  host.stop = async () => { restarts += 1; };
  host.launch = async () => { restarts += 1; host.token = "new-session"; };
  const result = await host.request("/v1/workspaces/workspace-1/files");
  assert.deepEqual(result.files, []);
  assert.equal(calls, 2);
  assert.equal(restarts, 2);
});


test("concurrent companion requests share one rotating session renewal", async () => {
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  host.port = 8765; host.token = "old-session"; host.workspaceId = "workspace-1";
  host.sessionExpiresAt = Date.now() + 30_000;
  let renewals = 0, reads = 0;
  host.requestAt = async (_port, route, options) => {
    if (route === "/v1/session/renew") {
      renewals += 1;
      assert.equal(options.token, "old-session");
      await new Promise(resolve => setImmediate(resolve));
      return { access_token: "rotated-session", token_type: "Bearer", expires_in: 3600 };
    }
    reads += 1;
    assert.equal(options.token, "rotated-session");
    return { workspace_id: "workspace-1", files: [] };
  };
  const [first, second] = await Promise.all([
    host.request("/v1/workspaces/workspace-1/files"),
    host.request("/v1/workspaces/workspace-1/files"),
  ]);
  assert.deepEqual(first.files, []);
  assert.deepEqual(second.files, []);
  assert.equal(renewals, 1);
  assert.equal(reads, 2);
  assert.equal(host.token, "rotated-session");
});


test("concurrent companion GETs share one unauthorized-session recovery", async () => {
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  host.port = 8765; host.token = "expired-session"; host.workspaceId = "workspace-1";
  host.workspaceRoot = "/selected/workspace";
  host.sessionExpiresAt = Date.now() + 120_000;
  let requests = 0, stops = 0, launches = 0;
  host.requestAt = async (_port, _route, options) => {
    requests += 1;
    if (requests <= 2) {
      const error = new Error("unauthorized");
      error.status = 401;
      throw error;
    }
    assert.equal(options.token, "repaired-session");
    return { workspace_id: "workspace-1", files: [] };
  };
  host.stop = async () => {
    stops += 1;
    await new Promise(resolve => setImmediate(resolve));
  };
  host.launch = async () => {
    launches += 1;
    host.port = 9876;
    host.token = "repaired-session";
    host.workspaceId = "workspace-1";
  };
  const [first, second] = await Promise.all([
    host.request("/v1/workspaces/workspace-1/files"),
    host.request("/v1/workspaces/workspace-1/files"),
  ]);
  assert.deepEqual(first.files, []);
  assert.deepEqual(second.files, []);
  assert.equal(requests, 4);
  assert.equal(stops, 1);
  assert.equal(launches, 1);
});


test("concurrent failed token renewals share one companion re-pair operation", async () => {
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  host.port = 8765; host.token = "expired-session"; host.workspaceId = "workspace-1";
  host.workspaceRoot = "/selected/workspace";
  host.sessionExpiresAt = Date.now() + 30_000;
  let renewals = 0, reads = 0, stops = 0, launches = 0;
  host.requestAt = async (_port, route, options) => {
    if (route === "/v1/session/renew") {
      renewals += 1;
      assert.equal(options.token, "expired-session");
      await new Promise(resolve => setImmediate(resolve));
      const error = new Error("renewal rejected");
      error.status = 401;
      throw error;
    }
    reads += 1;
    assert.equal(options.token, "repaired-session");
    return { workspace_id: "workspace-1", files: [] };
  };
  host.stop = async () => {
    stops += 1;
    await new Promise(resolve => setImmediate(resolve));
  };
  host.launch = async () => {
    launches += 1;
    host.port = 9876;
    host.token = "repaired-session";
    host.workspaceId = "workspace-1";
    host.sessionExpiresAt = Date.now() + 3_600_000;
  };
  const [first, second] = await Promise.all([
    host.request("/v1/workspaces/workspace-1/files"),
    host.request("/v1/workspaces/workspace-1/files"),
  ]);
  assert.deepEqual(first.files, []);
  assert.deepEqual(second.files, []);
  assert.equal(renewals, 1);
  assert.equal(stops, 1);
  assert.equal(launches, 1);
  assert.equal(reads, 2);
});


test("explicit companion stop cancels an in-flight automatic session recovery", async () => {
  const { EventEmitter } = require("node:events");
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  const child = new EventEmitter();
  child.exitCode = null;
  child.killed = false;
  child.kill = () => { child.killed = true; };
  host.child = child;
  host.workspaceRoot = "/selected/workspace";
  let launches = 0;
  host.launch = async () => { launches += 1; };
  const recovery = host.recoverSession();
  await new Promise(resolve => setImmediate(resolve));
  const explicitStop = host.stop();
  child.exitCode = 0;
  child.emit("exit", 0, null);
  const [recoveryResult, stopResult] = await Promise.allSettled([recovery, explicitStop]);
  assert.equal(recoveryResult.status, "rejected");
  assert.match(recoveryResult.reason.message, /superseded/i);
  assert.equal(stopResult.status, "fulfilled");
  assert.equal(launches, 0);
  assert.equal(host.child, null);
});

test("a newer companion start supersedes an older automatic recovery", async () => {
  const { EventEmitter } = require("node:events");
  const base = fs.mkdtempSync(path.join(os.tmpdir(), "odei-recovery-generation-"));
  const newRoot = path.join(base, "new-workspace");
  fs.mkdirSync(newRoot);
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  const child = new EventEmitter();
  child.exitCode = null;
  child.killed = false;
  child.kill = () => { child.killed = true; };
  host.child = child;
  host.workspaceRoot = base;
  let launches = 0;
  host.launch = async (root, options = {}) => {
    launches += 1;
    if (options.recoveryGeneration !== undefined &&
        options.recoveryGeneration !== host.recoveryGeneration) {
      throw new Error("stale recovery must not launch");
    }
    host.workspaceRoot = root;
    return host.status();
  };
  try {
    const recovery = host.recoverSession();
    await new Promise(resolve => setImmediate(resolve));
    const newerStart = host.start(newRoot);
    child.exitCode = 0;
    child.emit("exit", 0, null);
    const [recoveryResult, startResult] = await Promise.allSettled([recovery, newerStart]);
    assert.equal(recoveryResult.status, "rejected");
    assert.match(recoveryResult.reason.message, /superseded/i);
    assert.equal(startResult.status, "fulfilled");
    assert.equal(launches, 1);
  } finally {
    host.terminate();
    fs.rmSync(base, { recursive: true, force: true });
  }
});


test("a superseded companion startup cannot restore a session or stop its replacement", async () => {
  const { EventEmitter } = require("node:events");
  const { PassThrough } = require("node:stream");
  const base = fs.mkdtempSync(path.join(os.tmpdir(), "odei-startup-generation-"));
  const oldRoot = path.join(base, "old-workspace");
  const newRoot = path.join(base, "new-workspace");
  fs.mkdirSync(oldRoot);
  fs.mkdirSync(newRoot);
  fs.writeFileSync(path.join(base, "fake-companion"), "test fixture");
  const children = [];
  const host = new CompanionHost({
    executablePath: path.join(base, "fake-companion"),
    origin: "https://odeistudio.vercel.app",
    environment: {},
    freePortImpl: async () => 8765 + children.length,
    spawnImpl: () => {
      const child = new EventEmitter();
      child.stdout = new PassThrough();
      child.stderr = new PassThrough();
      child.exitCode = null;
      child.killed = false;
      child.kill = () => {
        child.killed = true;
        child.exitCode = 0;
        child.emit("exit", 0, null);
      };
      children.push(child);
      setImmediate(() => child.stdout.write("one-time pairing code\nabcdefghijklmnopqrstuvwx\n"));
      return child;
    },
  });
  let releaseOldPair;
  const oldPair = new Promise(resolve => { releaseOldPair = resolve; });
  let pairCalls = 0;
  host.requestAt = async (_port, route) => {
    if (route === "/health") return { status: "ok" };
    if (route === "/v1/pair") {
      pairCalls += 1;
      if (pairCalls === 1) return oldPair;
      return { access_token: "new-session", token_type: "Bearer", expires_in: 3600, permissions: ["workspace:read"] };
    }
    if (route === "/v1/workspaces") {
      return { workspaces: [{ workspace_id: "new-workspace-id", name: "new-workspace", access: "read-only" }] };
    }
    return null;
  };
  try {
    host.workspaceRoot = oldRoot;
    host.workspaceId = "old-workspace-id";
    host.token = "old-session";
    const recovery = host.recoverSession();
    while (pairCalls === 0) await new Promise(resolve => setImmediate(resolve));
    const replacement = host.start(newRoot);
    const replacementResult = await replacement;
    assert.equal(replacementResult.connected, true);
    assert.equal(host.workspaceRoot, fs.realpathSync(newRoot));
    assert.equal(host.token, "new-session");
    assert.equal(children.length, 2);
    releaseOldPair({
      access_token: "stale-session", token_type: "Bearer", expires_in: 3600,
      permissions: ["workspace:read"],
    });
    await assert.rejects(recovery, /superseded/i);
    assert.equal(host.child, children[1]);
    assert.equal(host.token, "new-session");
    assert.equal(host.workspaceRoot, fs.realpathSync(newRoot));
  } finally {
    host.terminate();
    fs.rmSync(base, { recursive: true, force: true });
  }
});


test("a newer workspace start supersedes an in-flight startup without waiting for it", async () => {
  const { EventEmitter } = require("node:events");
  const { PassThrough } = require("node:stream");
  const base = fs.mkdtempSync(path.join(os.tmpdir(), "odei-start-supersede-"));
  const oldRoot = path.join(base, "old-workspace");
  const newRoot = path.join(base, "new-workspace");
  fs.mkdirSync(oldRoot);
  fs.mkdirSync(newRoot);
  const executablePath = path.join(base, "fake-companion");
  fs.writeFileSync(executablePath, "test fixture");
  const children = [];
  const host = new CompanionHost({
    executablePath,
    origin: "https://odeistudio.vercel.app",
    environment: {},
    freePortImpl: async () => 9000 + children.length,
    spawnImpl: () => {
      const child = new EventEmitter();
      child.stdout = new PassThrough();
      child.stderr = new PassThrough();
      child.exitCode = null;
      child.killed = false;
      child.kill = () => {
        child.killed = true;
        child.exitCode = 0;
        child.emit("exit", 0, null);
      };
      children.push(child);
      setImmediate(() => child.stdout.write("one-time pairing code\nabcdefghijklmnopqrstuvwx\n"));
      return child;
    },
  });
  let releaseOldPair;
  const oldPair = new Promise(resolve => { releaseOldPair = resolve; });
  let pairCalls = 0;
  host.requestAt = async (_port, route) => {
    if (route === "/health") return { status: "ok" };
    if (route === "/v1/pair") {
      pairCalls += 1;
      if (pairCalls === 1) return oldPair;
      return { access_token: "replacement-session", token_type: "Bearer", expires_in: 3600, permissions: ["workspace:read"] };
    }
    if (route === "/v1/workspaces") {
      return { workspaces: [{ workspace_id: "replacement-id", name: "new-workspace", access: "read-only" }] };
    }
    return null;
  };
  try {
    const oldStart = host.start(oldRoot);
    while (pairCalls === 0) await new Promise(resolve => setImmediate(resolve));
    const newStart = host.start(newRoot);
    const newResult = await newStart;
    assert.equal(newResult.connected, true);
    assert.equal(host.workspaceRoot, fs.realpathSync(newRoot));
    assert.equal(host.token, "replacement-session");
    assert.equal(children.length, 2);
    releaseOldPair({
      access_token: "stale-start-session", token_type: "Bearer", expires_in: 3600,
      permissions: ["workspace:read"],
    });
    await assert.rejects(oldStart, /superseded/i);
    assert.equal(host.child, children[1]);
    assert.equal(host.workspaceRoot, fs.realpathSync(newRoot));
    assert.equal(host.token, "replacement-session");
    children[0].stderr.write("late stale stderr");
    children[0].emit("error", new Error("late stale child error"));
    assert.equal(host.lastError, null);
    children[0].exitCode = 1;
    children[0].emit("exit", 1, null);
    assert.equal(host.child, children[1]);
    assert.equal(host.token, "replacement-session");
    assert.equal(host.workspaceRoot, fs.realpathSync(newRoot));
  } finally {
    host.terminate();
    fs.rmSync(base, { recursive: true, force: true });
  }
});


test("companion exit aborts startup while pairing response is still pending", async () => {
  const { EventEmitter } = require("node:events");
  const { PassThrough } = require("node:stream");
  const base = fs.mkdtempSync(path.join(os.tmpdir(), "odei-startup-exit-pairing-"));
  const root = path.join(base, "workspace");
  fs.mkdirSync(root);
  const executablePath = path.join(base, "fake-companion");
  fs.writeFileSync(executablePath, "test fixture");
  let child;
  const host = new CompanionHost({
    executablePath,
    origin: "https://odeistudio.vercel.app",
    environment: {},
    freePortImpl: async () => 8765,
    spawnImpl: () => {
      child = new EventEmitter();
      child.stdout = new PassThrough();
      child.stderr = new PassThrough();
      child.exitCode = null;
      child.killed = false;
      child.kill = () => {
        child.killed = true;
        child.exitCode = 0;
        child.emit("exit", 0, null);
      };
      setImmediate(() => child.stdout.write("one-time pairing code\nabcdefghijklmnopqrstuvwx\n"));
      return child;
    },
  });
  let releasePair;
  const pendingPair = new Promise(resolve => { releasePair = resolve; });
  let pairStarted = false;
  host.requestAt = async (_port, route) => {
    if (route === "/health") return { status: "ok" };
    if (route === "/v1/pair") {
      pairStarted = true;
      return pendingPair;
    }
    throw new Error("Unexpected companion route: " + route);
  };
  try {
    const starting = host.start(root);
    for (let attempt = 0; !pairStarted && attempt < 100; attempt++) await new Promise(resolve => setImmediate(resolve));
    assert.equal(pairStarted, true, "pairing request should begin before the child failure");
    child.exitCode = 1;
    child.emit("exit", 1, null);
    await assert.rejects(starting, /companion exited during startup/i);
    assert.equal(host.child, null);
    assert.equal(host.token, null);
    assert.equal(host.workspaceId, null);
    assert.equal(host.workspaceRoot, null);
    releasePair({
      access_token: "late-session", token_type: "Bearer", expires_in: 3600,
      permissions: ["workspace:read"],
    });
    await new Promise(resolve => setImmediate(resolve));
    assert.equal(host.token, null);
    assert.equal(host.workspaceId, null);
    assert.equal(host.workspaceRoot, null);
  } finally {
    host.terminate();
    fs.rmSync(base, { recursive: true, force: true });
  }
});

test("companion process error aborts startup while pairing response is still pending", async () => {
  const { EventEmitter } = require("node:events");
  const { PassThrough } = require("node:stream");
  const base = fs.mkdtempSync(path.join(os.tmpdir(), "odei-startup-exit-pairing-"));
  const root = path.join(base, "workspace");
  fs.mkdirSync(root);
  const executablePath = path.join(base, "fake-companion");
  fs.writeFileSync(executablePath, "test fixture");
  let child;
  const host = new CompanionHost({
    executablePath,
    origin: "https://odeistudio.vercel.app",
    environment: {},
    freePortImpl: async () => 8765,
    spawnImpl: () => {
      child = new EventEmitter();
      child.stdout = new PassThrough();
      child.stderr = new PassThrough();
      child.exitCode = null;
      child.killed = false;
      child.kill = () => {
        child.killed = true;
        child.exitCode = 0;
        child.emit("exit", 0, null);
      };
      setImmediate(() => child.stdout.write("one-time pairing code\nabcdefghijklmnopqrstuvwx\n"));
      return child;
    },
  });
  let releasePair;
  const pendingPair = new Promise(resolve => { releasePair = resolve; });
  let pairStarted = false;
  host.requestAt = async (_port, route) => {
    if (route === "/health") return { status: "ok" };
    if (route === "/v1/pair") {
      pairStarted = true;
      return pendingPair;
    }
    throw new Error("Unexpected companion route: " + route);
  };
  try {
    const starting = host.start(root);
    for (let attempt = 0; !pairStarted && attempt < 100; attempt++) await new Promise(resolve => setImmediate(resolve));
    assert.equal(pairStarted, true, "pairing request should begin before the child failure");
    child.emit("error", new Error("simulated companion process error"));
    await assert.rejects(starting, /companion exited during startup \(exit\/error event\)/i);
    assert.equal(host.child, null);
    assert.equal(host.token, null);
    assert.equal(host.workspaceId, null);
    assert.equal(host.workspaceRoot, null);
    releasePair({
      access_token: "late-session", token_type: "Bearer", expires_in: 3600,
      permissions: ["workspace:read"],
    });
    await new Promise(resolve => setImmediate(resolve));
    assert.equal(host.token, null);
    assert.equal(host.workspaceId, null);
    assert.equal(host.workspaceRoot, null);
  } finally {
    host.terminate();
    fs.rmSync(base, { recursive: true, force: true });
  }
});

test("companion startup fails promptly when a healthy child never emits its pairing code", async () => {
  const fs = require("node:fs");
  const os = require("node:os");
  const path = require("node:path");
  const { EventEmitter } = require("node:events");
  const { PassThrough } = require("node:stream");
  const base = fs.mkdtempSync(path.join(os.tmpdir(), "odei-pairing-timeout-"));
  const root = path.join(base, "workspace");
  const executable = path.join(base, "fake-companion");
  fs.mkdirSync(root);
  fs.writeFileSync(executable, "test fixture");
  const child = new EventEmitter();
  child.stdout = new PassThrough();
  child.stderr = new PassThrough();
  child.exitCode = null;
  child.killed = false;
  child.kill = () => {
    child.killed = true;
    child.exitCode = 0;
    child.emit("exit", 0, null);
  };
  const host = new CompanionHost({
    executablePath: executable,
    origin: "https://odeistudio.vercel.app",
    environment: {},
    pairingCodeTimeoutMs: 25,
    freePortImpl: async () => 8765,
    spawnImpl: () => child,
  });
  host.requestAt = async (_port, route) => {
    if (route === "/health") return { status: "ok" };
    throw new Error("Pairing must not begin without a code");
  };
  try {
    await assert.rejects(
      host.start(root),
      /did not emit its one-time pairing code before the startup deadline/,
    );
    assert.equal(child.killed, true);
    assert.equal(host.child, null);
    assert.equal(host.token, null);
  } finally {
    host.terminate();
    fs.rmSync(base, { recursive: true, force: true });
  }
});
