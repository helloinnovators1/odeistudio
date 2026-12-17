const path = require("node:path");
const os = require("node:os");
const fs = require("node:fs");
const { execFile } = require("node:child_process");
const { promisify } = require("node:util");
const { app, BrowserWindow, WebContentsView, dialog, ipcMain, shell } = require("electron");
const pty = require("node-pty");
const { isTrustedAppFrame, literalGitPath, validateLocalOllamaBaseUrl, validateLocalOllamaChatPayload } = require("./security.cjs");
const { pathToFileURL } = require("node:url");

const execFileAsync = promisify(execFile);
const PACKAGED_RENDERER = path.join(process.resourcesPath, "web", "index.html");
const APP_URL = process.env.ODEI_DESKTOP_URL || (app.isPackaged
  ? (fs.existsSync(PACKAGED_RENDERER)
    ? `${pathToFileURL(PACKAGED_RENDERER).toString()}?window=ide`
    : (() => { throw new Error("Packaged ODEI renderer is missing from resources/web"); })())
  : "https://zurios.vercel.app/odeistudio?window=ide");
const MAX_TERMINALS = 4;
const terminals = new Map();
const localModelRequests = new Map();
let mainWindow;
let selectedWorkspace = null;
let browserView = null;
let browserState = { url: "about:blank", canGoBack: false, canGoForward: false, loading: false };

function trusted(event) {
  if (!mainWindow || event.sender !== mainWindow.webContents || event.senderFrame !== event.sender.mainFrame) {
    throw new Error("Untrusted ODEI desktop IPC sender");
  }
  if (!isTrustedAppFrame(event.senderFrame.url, APP_URL)) {
    throw new Error("ODEI desktop API is unavailable outside the application route");
  }
}
function handle(channel, fn) {
  ipcMain.handle(channel, async (event, ...args) => { trusted(event); return fn(...args); });
}
function safeWebUrl(value) {
  const url = new URL(String(value));
  if (!["http:", "https:"].includes(url.protocol)) throw new Error("Only HTTP and HTTPS URLs are allowed");
  return url.toString();
}
function requireWorkspace() {
  if (!selectedWorkspace) throw new Error("Select a local workspace first");
  if (!fs.existsSync(selectedWorkspace) || !fs.statSync(selectedWorkspace).isDirectory()) {
    selectedWorkspace = null;
    throw new Error("The selected workspace is no longer available");
  }
  return selectedWorkspace;
}
async function git(args, options = {}) {
  const cwd = requireWorkspace();
  try {
    const result = await execFileAsync("git", ["-C", cwd, ...args], {
      cwd, windowsHide: true, timeout: 15000, maxBuffer: 4 * 1024 * 1024,
      env: { ...process.env, GIT_OPTIONAL_LOCKS: "0", GIT_TERMINAL_PROMPT: "0" },
      ...options,
    });
    return result.stdout;
  } catch (error) {
    const detail = String(error.stderr || error.message || "Git operation failed").slice(0, 4000);
    throw new Error(detail);
  }
}
function validateGitPaths(paths) {
  if (!Array.isArray(paths) || paths.length < 1 || paths.length > 100) throw new Error("Select between 1 and 100 paths");
  return paths.map((item) => {
    if (typeof item !== "string" || !item || item.includes("\0") || path.isAbsolute(item)) throw new Error("Invalid repository-relative path");
    const normalized = item.replace(/\\/g, "/");
    if (normalized.split("/").some((part) => part === ".." || part === "")) throw new Error("Path traversal is not allowed");
    return normalized;
  });
}
function readDesktopSettings() {
  const file = path.join(app.getPath("userData"), "odei-settings.json");
  try {
    const parsed = JSON.parse(fs.readFileSync(file, "utf8"));
    return { odidSignInEnabled: parsed?.odidSignInEnabled === true };
  } catch {
    return { odidSignInEnabled: false };
  }
}
function writeDesktopSettings(settings) {
  if (!settings || typeof settings.odidSignInEnabled !== "boolean") {
    throw new Error("ODID sign-in setting must be a boolean");
  }
  const directory = app.getPath("userData");
  const file = path.join(directory, "odei-settings.json");
  const temporary = file + ".tmp";
  const contents = JSON.stringify({ odidSignInEnabled: settings.odidSignInEnabled }, null, 2) + "\n";
  fs.writeFileSync(temporary, contents, { encoding: "utf8", mode: 0o600 });
  try { fs.chmodSync(temporary, 0o600); } catch {}
  fs.renameSync(temporary, file);
  return { odidSignInEnabled: settings.odidSignInEnabled };
}

async function readLocalModelResponse(response, maxBytes) {
  if (!response.body) return "";
  const reader = response.body.getReader();
  const chunks = [];
  let totalBytes = 0;
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      totalBytes += value.byteLength;
      if (totalBytes > maxBytes) {
        await reader.cancel();
        throw new Error("Local model response exceeded its size limit");
      }
      chunks.push(Buffer.from(value));
    }
  } finally {
    reader.releaseLock();
  }
  return Buffer.concat(chunks, totalBytes).toString("utf8");
}

function publishBrowserState() {
  if (!browserView || !mainWindow) return;
  browserState = {
    url: browserView.webContents.getURL(),
    canGoBack: browserView.webContents.canGoBack(),
    canGoForward: browserView.webContents.canGoForward(),
    loading: browserView.webContents.isLoading(),
  };
  mainWindow.webContents.send("odei:browser:state", browserState);
}
function createMainWindow() {
  mainWindow = new BrowserWindow({
    width: 1440, height: 900, minWidth: 760, minHeight: 560,
    title: "OIPTECH Core",
    backgroundColor: "#f3f4f6",
    autoHideMenuBar: true,
    titleBarStyle: "hidden",
    titleBarOverlay: { color: "#f3f4f6", symbolColor: "#59616b", height: 38 },
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"),
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true,
      webSecurity: true,
      spellcheck: true,
    },
  });
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    try { void shell.openExternal(safeWebUrl(url)); } catch {}
    return { action: "deny" };
  });
  mainWindow.webContents.on("will-navigate", (event, target) => {
    if (!isTrustedAppFrame(target, APP_URL)) event.preventDefault();
  });
  mainWindow.on("closed", () => {
    for (const terminal of terminals.values()) terminal.kill();
    terminals.clear();
    for (const controller of localModelRequests.values()) controller.abort();
    localModelRequests.clear();
    if (browserView) { browserView.webContents.close(); browserView = null; }
    mainWindow = null;
  });
  mainWindow.loadURL(APP_URL);
}

handle("odei:settings:get", () => readDesktopSettings());
handle("odei:settings:set-odid-sign-in", (enabled) => {
  if (typeof enabled !== "boolean") throw new Error("ODID sign-in setting must be a boolean");
  return writeDesktopSettings({ ...readDesktopSettings(), odidSignInEnabled: enabled });
});

handle("odei:local-model:list", async (baseUrl) => {
  const base = validateLocalOllamaBaseUrl(baseUrl);
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 10_000);
  try {
    const response = await fetch(base + "/api/tags", {
      method: "GET",
      headers: { Accept: "application/json" },
      redirect: "error",
      signal: controller.signal,
    });
    const body = await readLocalModelResponse(response, 64 * 1024);
    if (!response.ok) throw new Error("Ollama model discovery failed");
    let payload;
    try { payload = JSON.parse(body); } catch { throw new Error("Ollama returned invalid model metadata"); }
    if (!payload || !Array.isArray(payload.models) || payload.models.length > 100) {
      throw new Error("Ollama returned an invalid model list");
    }
    const seen = new Set();
    return payload.models.map((item) => {
      if (!item || typeof item !== "object" || Array.isArray(item) ||
          typeof item.name !== "string" || !item.name.trim() ||
          item.name.length > 200 || seen.has(item.name)) {
        throw new Error("Ollama returned an invalid model entry");
      }
      seen.add(item.name);
      return {
        name: item.name,
        ...(typeof item.modified_at === "string" ? { modified_at: item.modified_at } : {}),
        ...(typeof item.size === "number" && Number.isFinite(item.size) ? { size: item.size } : {}),
      };
    });
  } finally {
    clearTimeout(timeout);
  }
});
handle("odei:local-model:chat", async (baseUrl, payload, requestId) => {
  const base = validateLocalOllamaBaseUrl(baseUrl);
  if (typeof requestId !== "string" || !/^[A-Za-z0-9_-]{16,128}$/.test(requestId)) {
    throw new Error("Local model request ID is invalid");
  }
  if (localModelRequests.has(requestId)) throw new Error("Local model request ID is already active");
  if (localModelRequests.size >= 2) throw new Error("Too many local model requests are already active");
  const safePayload = validateLocalOllamaChatPayload(payload);
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 5 * 60 * 1000);
  localModelRequests.set(requestId, controller);
  try {
    const response = await fetch(base + "/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: safePayload.stream ? "application/x-ndjson" : "application/json" },
      body: JSON.stringify(safePayload),
      redirect: "error",
      signal: controller.signal,
    });
    const body = await readLocalModelResponse(response, safePayload.stream ? 1024 * 1024 : 96 * 1024);
    return {
      status: response.status,
      contentType: response.headers.get("content-type") || "application/json",
      body,
    };
  } catch (cause) {
    if (controller.signal.aborted) throw new Error("Local model request was cancelled or timed out");
    throw new Error("Could not reach Ollama on this device");
  } finally {
    clearTimeout(timeout);
    localModelRequests.delete(requestId);
  }
});
ipcMain.handle("odei:local-model:chat-stream", async (event, baseUrl, payload, requestId) => {
  trusted(event);
  const base = validateLocalOllamaBaseUrl(baseUrl);
  if (typeof requestId !== "string" || !/^[A-Za-z0-9_-]{16,128}$/.test(requestId)) {
    throw new Error("Local model request ID is invalid");
  }
  if (localModelRequests.has(requestId)) throw new Error("Local model request ID is already active");
  if (localModelRequests.size >= 2) throw new Error("Too many local model requests are already active");
  const safePayload = validateLocalOllamaChatPayload(payload);
  if (!safePayload.stream) throw new Error("Streaming transport requires a streaming Ollama request");
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 5 * 60 * 1000);
  localModelRequests.set(requestId, controller);
  try {
    const response = await fetch(base + "/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/x-ndjson" },
      body: JSON.stringify(safePayload),
      redirect: "error",
      signal: controller.signal,
    });
    const sender = event.sender;
    void (async () => {
      let totalBytes = 0;
      try {
        if (response.body) {
          const reader = response.body.getReader();
          try {
            while (true) {
              const { value, done } = await reader.read();
              if (done) break;
              totalBytes += value.byteLength;
              if (totalBytes > 1024 * 1024) {
                await reader.cancel();
                throw new Error("Local model response exceeded its size limit");
              }
              if (!sender.isDestroyed()) sender.send("odei:local-model:chunk", { requestId, chunk: value });
            }
          } finally {
            reader.releaseLock();
          }
        }
        if (!sender.isDestroyed()) sender.send("odei:local-model:chunk", { requestId, done: true });
      } catch (cause) {
        if (!sender.isDestroyed()) sender.send("odei:local-model:chunk", {
          requestId,
          error: controller.signal.aborted ? "Local model request was cancelled or timed out" :
            (cause instanceof Error ? cause.message : "Local model streaming failed"),
        });
      } finally {
        clearTimeout(timeout);
        localModelRequests.delete(requestId);
      }
    })();
    return {
      status: response.status,
      contentType: response.headers.get("content-type") || "application/x-ndjson",
    };
  } catch (cause) {
    clearTimeout(timeout);
    localModelRequests.delete(requestId);
    if (controller.signal.aborted) throw new Error("Local model request was cancelled or timed out");
    throw new Error("Could not reach Ollama on this device");
  }
});
handle("odei:local-model:cancel", (requestId) => {
  if (typeof requestId !== "string") return false;
  const controller = localModelRequests.get(requestId);
  if (!controller) return false;
  controller.abort();
  return true;
});

handle("odei:window:minimize", () => { mainWindow.minimize(); return true; });
handle("odei:window:toggle-maximize", () => {
  if (mainWindow.isMaximized()) mainWindow.unmaximize(); else mainWindow.maximize();
  return mainWindow.isMaximized();
});
handle("odei:window:close", () => { mainWindow.close(); return true; });
handle("odei:window:state", () => ({ minimized: mainWindow.isMinimized(), maximized: mainWindow.isMaximized(), focused: mainWindow.isFocused() }));

function listWorkspaceFiles(root) {
  const ignored = new Set([".git", "node_modules", ".next", "dist", "build", "coverage", ".turbo", ".venv", "__pycache__"]);
  const files = [];
  const pending = [""];
  let totalBytes = 0;
  while (pending.length && files.length < 5000 && totalBytes < 50 * 1024 * 1024) {
    const relative = pending.pop();
    const absolute = path.join(root, relative);
    const entries = fs.readdirSync(absolute, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name));
    for (const entry of entries) {
      if (ignored.has(entry.name) || entry.isSymbolicLink()) continue;
      const childRelative = relative ? path.join(relative, entry.name) : entry.name;
      if (entry.isDirectory()) pending.push(childRelative);
      else if (entry.isFile()) {
        const size = fs.statSync(path.join(root, childRelative)).size;
        if (size > 2 * 1024 * 1024) continue;
        files.push({ path: childRelative.split(path.sep).join("/"), size });
        totalBytes += size;
        if (files.length >= 5000 || totalBytes >= 50 * 1024 * 1024) break;
      }
    }
  }
  return files.sort((a, b) => a.path.localeCompare(b.path));
}
function safeWorkspaceFile(relativePath) {
  const root = requireWorkspace();
  if (typeof relativePath !== "string" || !relativePath || relativePath.includes(String.fromCharCode(0)) || path.isAbsolute(relativePath)) {
    throw new Error("Invalid workspace-relative file path");
  }
  const parts = relativePath.split(String.fromCharCode(92)).join("/").split("/");
  if (parts.some((part) => !part || part === "." || part === ".." || part.includes(":"))) throw new Error("Path traversal or alternate data streams are not allowed");
  let current = root;
  for (const part of parts) {
    current = path.join(current, part);
    const stat = fs.lstatSync(current);
    if (stat.isSymbolicLink()) throw new Error("Symbolic links are not opened by the workspace explorer");
  }
  const resolved = fs.realpathSync(current);
  const relative = path.relative(root, resolved);
  if (relative.startsWith(".." + path.sep) || relative === ".." || path.isAbsolute(relative) || !fs.statSync(resolved).isFile()) throw new Error("Selected path is not a regular workspace file");
  return resolved;
}
handle("odei:workspace:select", async () => {
  const result = await dialog.showOpenDialog(mainWindow, { title: "Open ODEI workspace", properties: ["openDirectory", "createDirectory"] });
  if (result.canceled || !result.filePaths[0]) return null;
  selectedWorkspace = fs.realpathSync(result.filePaths[0]);
  return { name: path.basename(selectedWorkspace) };
});


const LOCAL_ODEI_REPOSITORY = "https://github.com/helloinnovators1/odeistudio.git";
const localBuildState = { status: "idle", task: null, startedAt: null, finishedAt: null, exitCode: null, output: "" };
let localBuildActive = false;
let localBuildStarting = false;
let localCheckoutPromise = null;

function localRunnerEnvironment() {
  const allowedKeys = [
    "PATH", "Path", "HOME", "USERPROFILE", "HOMEDRIVE", "HOMEPATH",
    "TEMP", "TMP", "TMPDIR", "SystemRoot", "WINDIR", "APPDATA",
    "LOCALAPPDATA", "ProgramFiles", "ProgramFiles(x86)", "ComSpec", "PATHEXT",
    "SSL_CERT_FILE", "SSL_CERT_DIR", "NODE_EXTRA_CA_CERTS",
  ];
  const env = {};
  for (const key of allowedKeys) {
    if (typeof process.env[key] === "string") env[key] = process.env[key];
  }
  return { ...env, GIT_TERMINAL_PROMPT: "0", CI: "1", npm_config_fund: "false", npm_config_audit: "false" };
}
async function runLocalProcess(command, args, cwd, timeout = 15 * 60 * 1000) {
  try {
    const result = await execFileAsync(command, args, {
      cwd, windowsHide: true, timeout, maxBuffer: 16 * 1024 * 1024,
      env: localRunnerEnvironment(),
    });
    return { stdout: result.stdout || "", stderr: result.stderr || "", exitCode: 0 };
  } catch (error) {
    const stdout = String(error.stdout || "");
    const stderr = String(error.stderr || error.message || "Local process failed");
    return { stdout, stderr, exitCode: Number.isInteger(error.code) ? error.code : 1, timedOut: error.killed === true };
  }
}
async function verifyODEIRepository(root) {
  const top = (await runLocalProcess("git", ["rev-parse", "--show-toplevel"], root, 15000));
  if (top.exitCode !== 0 || fs.realpathSync(String(top.stdout).trim()) !== fs.realpathSync(root)) {
    throw new Error("The selected folder must be the ODEI Studio repository root");
  }
  const remote = await runLocalProcess("git", ["remote", "get-url", "origin"], root, 15000);
  if (remote.exitCode !== 0 || String(remote.stdout).trim().replace(/\.git$/, "") !== LOCAL_ODEI_REPOSITORY.replace(/\.git$/, "")) {
    throw new Error("Local build runner only accepts the helloinnovators1/odeistudio origin");
  }
}
handle("odei:workspace:checkout-odei", async () => {
  if (localBuildActive || localBuildStarting) throw new Error("Wait for the active local build task to finish before updating the checkout");
  if (localCheckoutPromise) return localCheckoutPromise;
  localCheckoutPromise = (async () => {
  const workspaces = path.join(app.getPath("userData"), "workspaces");
  const destination = path.join(workspaces, "odeistudio");
  fs.mkdirSync(workspaces, { recursive: true });
  if (fs.existsSync(destination)) {
    if (fs.lstatSync(destination).isSymbolicLink()) throw new Error("The managed ODEI checkout cannot be a symbolic link");
    if (!fs.existsSync(path.join(destination, ".git"))) throw new Error("The ODEI checkout destination exists but is not a Git repository; move it before retrying");
    await verifyODEIRepository(destination);
    const status = await runLocalProcess("git", ["status", "--porcelain"], destination, 15000);
    if (status.exitCode !== 0) throw new Error("Could not inspect the existing ODEI checkout");
    if (String(status.stdout).trim()) throw new Error("The existing ODEI checkout has local changes. Commit or preserve them before updating; no files were overwritten");
    const currentBranch = await runLocalProcess("git", ["branch", "--show-current"], destination, 15000);
    if (currentBranch.exitCode !== 0 || String(currentBranch.stdout).trim() !== "main") {
      throw new Error("The existing ODEI checkout is not on main. Switch it to main manually; no branch was changed.");
    }
    const pull = await runLocalProcess("git", ["pull", "--ff-only", "origin", "main"], destination, 120000);
    if (pull.exitCode !== 0) throw new Error((pull.stderr || pull.stdout || "Could not fast-forward the ODEI checkout").slice(0, 3000));
  } else {
    const clone = await runLocalProcess("git", ["clone", "--depth", "1", "--branch", "main", LOCAL_ODEI_REPOSITORY, destination], workspaces, 180000);
    if (clone.exitCode !== 0) {
      try { fs.rmSync(destination, { recursive: true, force: true }); } catch {}
      throw new Error((clone.stderr || clone.stdout || "Could not clone ODEI Studio").slice(0, 3000));
    }
    await verifyODEIRepository(destination);
  }
  selectedWorkspace = fs.realpathSync(destination);
  return { name: path.basename(destination), path: destination, branch: "main", repository: "helloinnovators1/odeistudio" };
  })();
  try { return await localCheckoutPromise; } finally { localCheckoutPromise = null; }
});
handle("odei:build:status", () => ({ ...localBuildState }));
handle("odei:build:run", async (task) => {
  if (localCheckoutPromise) throw new Error("Wait for the ODEI checkout to finish before starting a build");
  const pathEntries = String(process.env.PATH || "").split(path.delimiter).filter(Boolean);
  const systemNode = process.platform === "win32"
    ? (process.env.ODEI_NODE_EXECUTABLE && fs.existsSync(process.env.ODEI_NODE_EXECUTABLE)
      ? process.env.ODEI_NODE_EXECUTABLE
      : pathEntries.map((entry) => path.join(entry, "node.exe")).find((candidate) => fs.existsSync(candidate)))
    : null;
  const npmCliCandidates = [
    process.env.npm_execpath,
    ...(systemNode ? [path.join(path.dirname(systemNode), "node_modules", "npm", "bin", "npm-cli.js")] : []),
    ...pathEntries.map((entry) => path.join(entry, "node_modules", "npm", "bin", "npm-cli.js")),
  ];
  const npmCli = process.platform === "win32"
    ? npmCliCandidates.find((candidate) => typeof candidate === "string" && fs.existsSync(candidate))
    : null;
  if (process.platform === "win32" && (!systemNode || !npmCli)) {
    throw new Error("Could not locate the system Node.js and npm CLI. Install Node.js 22 with npm 10, ensure it is on PATH, and restart ODEI Studio.");
  }
  const npmCommand = process.platform === "win32" ? systemNode : "npm";
  const npmPrefix = process.platform === "win32" ? [npmCli] : [];
  const allowed = {
    "web:install": { command: npmCommand, args: [...npmPrefix, "ci"], cwd: "apps/web", timeout: 15 * 60 * 1000 },
    "web:test": { command: npmCommand, args: [...npmPrefix, "run", "test"], cwd: "apps/web", timeout: 10 * 60 * 1000 },
    "web:build": { command: npmCommand, args: [...npmPrefix, "run", "build"], cwd: "apps/web", timeout: 10 * 60 * 1000 },
  };
  if (typeof task !== "string" || !Object.prototype.hasOwnProperty.call(allowed, task)) {
    throw new Error("Choose one of the approved local tasks: web:install, web:test, web:build");
  }
  if (localBuildActive || localBuildStarting) throw new Error("A local build task is already running");
  localBuildStarting = true;
  let root;
  let spec;
  let workingDirectory;
  try {
    root = fs.realpathSync(requireWorkspace());
    await verifyODEIRepository(root);
    spec = allowed[task];
    workingDirectory = path.join(root, spec.cwd);
    if (!fs.existsSync(path.join(workingDirectory, "package.json"))) throw new Error("The expected ODEI web package is missing");
    if (task !== "web:install" && !fs.existsSync(path.join(workingDirectory, "node_modules"))) {
      throw new Error("Web dependencies are not installed. Run web:install first");
    }
  } catch (error) {
    localBuildStarting = false;
    throw error;
  }
  localBuildActive = true;
  localBuildStarting = false;
  Object.assign(localBuildState, { status: "running", task, startedAt: new Date().toISOString(), finishedAt: null, exitCode: null, output: "" });
  mainWindow?.webContents.send("odei:build:state", { ...localBuildState });
  try {
    const result = await runLocalProcess(spec.command, spec.args, workingDirectory, spec.timeout);
    const output = [result.stdout, result.stderr].filter(Boolean).join("\n").slice(-500000);
    Object.assign(localBuildState, {
      status: result.exitCode === 0 ? "succeeded" : "failed",
      finishedAt: new Date().toISOString(),
      exitCode: result.exitCode,
      output,
    });
    return { ...localBuildState, timedOut: result.timedOut === true };
  } finally {
    localBuildActive = false;
    mainWindow?.webContents.send("odei:build:state", { ...localBuildState });
  }
});

handle("odei:workspace:current", () => selectedWorkspace ? ({ name: path.basename(selectedWorkspace) }) : null);
handle("odei:workspace:files", () => listWorkspaceFiles(requireWorkspace()));
handle("odei:workspace:read-file", (relativePath) => {
  const filePath = safeWorkspaceFile(relativePath);
  const stat = fs.statSync(filePath);
  if (stat.size > 1024 * 1024) throw new Error("Files larger than 1 MB are not opened in the text editor");
  const content = fs.readFileSync(filePath);
  if (content.includes(0)) throw new Error("Binary files cannot be opened in the text editor");
  return content.toString("utf8");
});

handle("odei:git:status", async () => {
  const root = (await git(["rev-parse", "--show-toplevel"])).trim();
  const selected = fs.realpathSync(requireWorkspace());
  if (fs.realpathSync(root) !== selected) throw new Error("Select the repository root, not a parent or nested folder");
  const branch = (await git(["branch", "--show-current"])).trim() || "(detached HEAD)";
  const raw = await git(["status", "--porcelain=v1", "--untracked-files=all"]);
  const files = raw.split(/\r?\n/).filter(Boolean).map((line) => ({
    index: line.slice(0, 1), worktree: line.slice(1, 2), path: line.slice(3),
    staged: line[0] !== " " && line[0] !== "?", unstaged: line[1] !== " ",
    untracked: line.startsWith("??"),
  }));
  return { branch, files, clean: files.length === 0 };
});
handle("odei:git:diff", async (filePath) => {
  const args = ["diff", "--no-ext-diff", "--no-color"];
  if (filePath) args.push("--", ...validateGitPaths([filePath]).map(literalGitPath));
  const [unstaged, staged] = await Promise.all([
    git(args), git(["diff", "--cached", "--no-ext-diff", "--no-color", ...(filePath ? ["--", ...validateGitPaths([filePath]).map(literalGitPath)] : [])]),
  ]);
  return { unstaged, staged };
});
handle("odei:git:stage", async (paths) => {
  const safe = validateGitPaths(paths);
  await git(["add", "--", ...safe.map(literalGitPath)]);
  return { staged: safe };
});
handle("odei:git:unstage", async (paths) => {
  const safe = validateGitPaths(paths);
  await git(["reset", "--", ...safe.map(literalGitPath)]);
  return { unstaged: safe };
});
handle("odei:git:commit", async (message) => {
  if (typeof message !== "string" || !message.trim() || message.length > 500) throw new Error("Enter a commit message (maximum 500 characters)");
  await git(["commit", "-m", message.trim()]);
  return { commit: (await git(["rev-parse", "HEAD"])).trim(), summary: (await git(["show", "--no-patch", "--format=%s", "HEAD"])).trim() };
});

handle("odei:browser:create", () => {
  if (browserView) return browserState;
  browserView = new WebContentsView({ webPreferences: { nodeIntegration: false, contextIsolation: true, sandbox: true, webSecurity: true } });
  browserView.webContents.setWindowOpenHandler(({ url }) => {
    try { void shell.openExternal(safeWebUrl(url)); } catch {}
    return { action: "deny" };
  });
  browserView.webContents.on("will-navigate", (event, target) => {
    try { safeWebUrl(target); } catch { event.preventDefault(); }
  });
  for (const event of ["did-navigate", "did-navigate-in-page", "did-start-loading", "did-stop-loading", "did-fail-load"]) {
    browserView.webContents.on(event, publishBrowserState);
  }
  mainWindow.contentView.addChildView(browserView);
  browserView.setBounds({ x: 0, y: 0, width: 0, height: 0 });
  return browserState;
});
handle("odei:browser:navigate", async (value) => {
  if (!browserView) throw new Error("Create the native browser view first");
  const url = safeWebUrl(value);
  await browserView.webContents.loadURL(url);
  publishBrowserState();
  return browserState;
});
handle("odei:browser:back", () => { if (browserView?.webContents.canGoBack()) browserView.webContents.goBack(); return true; });
handle("odei:browser:forward", () => { if (browserView?.webContents.canGoForward()) browserView.webContents.goForward(); return true; });
handle("odei:browser:reload", () => { browserView?.webContents.reload(); return true; });
handle("odei:browser:set-bounds", (bounds) => {
  if (!browserView || !bounds || ![bounds.x, bounds.y, bounds.width, bounds.height].every(Number.isFinite)) return false;
  const x = Math.max(0, Math.round(bounds.x)), y = Math.max(0, Math.round(bounds.y));
  const width = Math.max(0, Math.min(10000, Math.round(bounds.width)));
  const height = Math.max(0, Math.min(10000, Math.round(bounds.height)));
  browserView.setBounds({ x, y, width, height });
  return true;
});
handle("odei:browser:close", () => {
  if (browserView) { mainWindow.contentView.removeChildView(browserView); browserView.webContents.close(); browserView = null; }
  return true;
});
handle("odei:open-external", async (value) => { await shell.openExternal(safeWebUrl(value)); return true; });

handle("odei:terminal:open", (options = {}) => {
  const cwd = requireWorkspace();
  if (terminals.size >= MAX_TERMINALS) throw new Error("Maximum of four terminal sessions reached");
  const cols = Math.max(40, Math.min(300, Number(options.cols) || 100));
  const rows = Math.max(10, Math.min(100, Number(options.rows) || 28));
  const shellPath = process.platform === "win32" ? (process.env.ComSpec || "powershell.exe") : (process.env.SHELL || "/bin/bash");
  const id = require("node:crypto").randomUUID();
  const terminal = pty.spawn(shellPath, [], {
    name: "xterm-256color", cols, rows, cwd,
    env: { ...process.env, TERM: "xterm-256color" },
  });
  terminals.set(id, terminal);
  terminal.onData((data) => mainWindow?.webContents.send("odei:terminal:data", { id, data }));
  terminal.onExit(({ exitCode }) => { terminals.delete(id); mainWindow?.webContents.send("odei:terminal:data", { id, exitCode }); });
  return { id, cwd: path.basename(cwd), shell: path.basename(shellPath) };
});
handle("odei:terminal:write", (id, data) => {
  const terminal = terminals.get(id);
  if (!terminal || typeof data !== "string" || data.length > 65536) throw new Error("Terminal session or input is invalid");
  terminal.write(data); return true;
});
handle("odei:terminal:resize", (id, cols, rows) => {
  const terminal = terminals.get(id);
  if (!terminal) throw new Error("Terminal session not found");
  terminal.resize(Math.max(40, Math.min(300, Math.floor(cols))), Math.max(10, Math.min(100, Math.floor(rows))));
  return true;
});
handle("odei:terminal:close", (id) => { const terminal = terminals.get(id); if (terminal) { terminal.kill(); terminals.delete(id); } return true; });

app.whenReady().then(() => {
  createMainWindow();
  app.on("activate", () => { if (BrowserWindow.getAllWindows().length === 0) createMainWindow(); });
});
app.on("window-all-closed", () => { if (process.platform !== "darwin") app.quit(); });
