const path = require("node:path");
const os = require("node:os");
const fs = require("node:fs");
const { execFile } = require("node:child_process");
const { promisify } = require("node:util");
const { app, BrowserWindow, WebContentsView, dialog, ipcMain, shell } = require("electron");
const pty = require("node-pty");
const { isTrustedAppFrame, literalGitPath, captureWorkspaceIdentity, assertWorkspaceIdentity } = require("./security.cjs");
const { pathToFileURL } = require("node:url");
const { CompanionHost, safeRelativePath } = require("./companion-host.cjs");

const execFileAsync = promisify(execFile);
const PACKAGED_RENDERER = path.join(process.resourcesPath, "web", "index.html");
const APP_URL = process.env.ODEI_DESKTOP_URL || (app.isPackaged
  ? (fs.existsSync(PACKAGED_RENDERER)
    ? `${pathToFileURL(PACKAGED_RENDERER).toString()}?window=ide`
    : (() => { throw new Error("Packaged ODEI renderer is missing from resources/web"); })())
  : "https://zurios.vercel.app/odeistudio?window=ide");
const COMPANION_ORIGIN = process.env.ODEI_DESKTOP_COMPANION_ORIGIN || (() => { try { const u = new URL(APP_URL); return u.protocol === "https:" ? u.origin : "https://odeistudio.vercel.app"; } catch { return "https://odeistudio.vercel.app"; } })();
const COMPANION_EXECUTABLE = process.env.ODEI_COMPANION_EXECUTABLE || path.join(app.isPackaged ? process.resourcesPath : path.resolve(__dirname, "../api/dist"), app.isPackaged ? "companion" : "", process.platform === "win32" ? "odei-companion.exe" : "odei-companion");
const companionHost = new CompanionHost({ executablePath: COMPANION_EXECUTABLE, origin: COMPANION_ORIGIN });
const MAX_TERMINALS = 4;
const terminals = new Map();
let mainWindow;
let selectedWorkspace = null;
let selectedWorkspaceIdentity = null;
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
  try {
    return assertWorkspaceIdentity(selectedWorkspace, selectedWorkspaceIdentity);
  } catch {
    selectedWorkspace = null;
    selectedWorkspaceIdentity = null;
    void companionHost.stop();
    throw new Error("The selected workspace changed or is no longer available. Reopen the folder before continuing.");
  }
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
  if (parts.some((part) => !part || part === "." || part === "..")) throw new Error("Path traversal is not allowed");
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
  selectedWorkspaceIdentity = captureWorkspaceIdentity(selectedWorkspace);
  try { await companionHost.start(selectedWorkspace); }
  catch (error) { console.warn("ODEI companion startup unavailable:", String(error.message || error).slice(0, 300)); }
  return { name: path.basename(selectedWorkspace), companion: companionHost.status() };
});
handle("odei:workspace:current", () => selectedWorkspace ? ({ name: path.basename(selectedWorkspace) }) : null);
function selectedCompanionState() {
  const status = companionHost.status();
  if (!selectedWorkspace || !companionHost.isBoundTo(selectedWorkspace)) {
    return { ...status, connected: false, workspaceId: null, workspaceName: null, access: "read-only" };
  }
  return status;
}
handle("odei:workspace:files", async () => {
  const root = requireWorkspace();
  return companionHost.isBoundTo(root) ? companionHost.listFiles() : listWorkspaceFiles(root);
});
handle("odei:workspace:search", async (query, limit = 50) => {
  const root = requireWorkspace();
  if (!companionHost.isBoundTo(root)) await companionHost.start(root);
  if (!companionHost.isBoundTo(root)) throw new Error("The companion is not bound to the selected workspace.");
  return companionHost.searchFiles(query, limit);
});
handle("odei:workspace:companion-state", () => selectedCompanionState());
handle("odei:workspace:companion-restart", async () => { await companionHost.start(requireWorkspace()); return selectedCompanionState(); });
handle("odei:workspace:companion-stop", async () => { await companionHost.stop(); return selectedCompanionState(); });
handle("odei:workspace:companion-apply-challenge", async () => {
  const root = requireWorkspace();
  if (!companionHost.isBoundTo(root)) await companionHost.start(root);
  return companionHost.createApplyChallenge();
});
handle("odei:workspace:companion-apply-patch", async (request) => {
  const root = requireWorkspace();
  if (!companionHost.isBoundTo(root)) throw new Error("The companion is no longer bound to the selected workspace. Request a new challenge and capability.");
  if (companionHost.status().access !== "approval-gated") throw new Error("The selected workspace is read-only; signed patch approval is not configured.");
  if (!request || !Array.isArray(request.files) || request.files.length < 1 || request.files.length > 20) {
    throw new TypeError("A bounded approved patch file list is required.");
  }
  const summary = request.files.map((file) => {
    if (!file || !["create", "update", "delete"].includes(file.operation)) throw new TypeError("Invalid approved patch operation.");
    return file.operation.toUpperCase() + " " + safeRelativePath(file.path).slice(0, 160);
  }).join("\n");
  const confirmation = await dialog.showMessageBox(mainWindow, {
    type: "warning",
    title: "Apply approved NEXUS changes?",
    message: "Apply " + request.files.length + " approved file operation(s) to the currently selected workspace?",
    detail: summary + "\n\nThe companion will validate the owner-signed capability, one-time challenge and current base hashes, then journal the batch before changing files.",
    buttons: ["Apply approved changes", "Cancel"],
    defaultId: 1,
    cancelId: 1,
    noLink: true,
  });
  if (confirmation.response !== 0) throw new Error("Native patch application was cancelled.");
  return companionHost.applyApprovedPatch(request);
});
handle("odei:workspace:read-file", async (relativePath) => {
  const root = requireWorkspace();
  if (companionHost.isBoundTo(root)) return companionHost.readFile(relativePath);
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
  app.on("activate", () => { if (BrowserWindow.getAllWindows().length === 0) { createMainWindow(); if (selectedWorkspace) void companionHost.start(selectedWorkspace).catch((error) => { console.warn("ODEI companion restart unavailable:", String(error.message || error).slice(0, 300)); }); } });
});
let companionShutdownInProgress = false;
let companionShutdownComplete = false;
app.on("before-quit", (event) => {
  if (companionShutdownComplete) return;
  event.preventDefault();
  if (companionShutdownInProgress) return;
  companionShutdownInProgress = true;
  void companionHost.stop().finally(() => {
    companionShutdownComplete = true;
    app.quit();
  });
});
process.on("exit", () => { companionHost.terminate(); });
app.on("window-all-closed", () => {
  if (process.platform === "darwin") void companionHost.stop();
  else app.quit();
});
