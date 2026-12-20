"use strict";
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { CompanionHost } = require("../companion-host.cjs");

async function main() {
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), "odei-companion-runtime-"));
  const workspace = path.join(temp, "selected-workspace");
  const state = path.join(temp, "state");
  const localAppData = path.join(temp, "local-app-data");
  fs.mkdirSync(path.join(workspace, "src"), { recursive: true });
  fs.mkdirSync(state, { recursive: true });
  fs.mkdirSync(localAppData, { recursive: true });
  fs.writeFileSync(path.join(workspace, "README.md"), "ODEI bundled companion smoke test\n", "utf8");
  fs.writeFileSync(path.join(workspace, "src", "main.ts"), "export const smoke = true;\n", "utf8");
  fs.mkdirSync(path.join(workspace, ".git"), { recursive: true });
  fs.writeFileSync(path.join(workspace, ".git", "private"), "must-not-be-indexed", "utf8");

  const executable = path.resolve(__dirname, "../../api/dist", process.platform === "win32" ? "odei-companion.exe" : "odei-companion");
  if (!fs.existsSync(executable)) throw new Error("Bundled companion executable is missing: " + executable);
  const inherited = {};
  for (const key of ["PATH","Path","SYSTEMROOT","WINDIR","TEMP","TMP","HOME","USERPROFILE","APPDATA","PROGRAMFILES","SYSTEMDRIVE","COMSPEC","LANG","LC_ALL"]) {
    if (typeof process.env[key] === "string") inherited[key] = process.env[key];
  }
  inherited.LOCALAPPDATA = localAppData;
  inherited.XDG_STATE_HOME = state;
  const host = new CompanionHost({ executablePath: executable, origin: "https://odeistudio.vercel.app", environment: inherited });
  const watchdog = setTimeout(() => {
    process.stderr.write("Bundled companion runtime smoke test exceeded its 60-second deadline.\n");
    host.terminate();
    process.exit(124);
  }, 60_000);
  try {
    process.stdout.write("Starting bundled companion.\n");
    const status = await host.start(workspace);
    process.stdout.write("Companion authenticated and bound.\n");
    if (!status.connected || status.access !== "read-only" || !host.isBoundTo(workspace)) {
      throw new Error("Bundled companion did not bind the exact selected root in read-only mode");
    }
    process.stdout.write("Checking workspace inventory.\n");
    const files = await host.listFiles();
    if (!files.some(file => file.path === "README.md") || !files.some(file => file.path === "src/main.ts") ||
        files.some(file => String(file.path).startsWith(".git/"))) {
      throw new Error("Bundled companion returned an invalid or unsafe workspace inventory");
    }
    process.stdout.write("Checking scoped file reads.\n");
    const content = await host.readFile("README.md");
    if (content !== "ODEI bundled companion smoke test\n") throw new Error("Bundled companion read returned unexpected content");
    await host.readFile("src/main.ts");
    process.stdout.write("Checking read-only patch gate.\n");
    let challengeRejected = false;
    try { await host.createApplyChallenge(); }
    catch (error) { challengeRejected = /read-only|approval/i.test(String(error.message)); }
    if (!challengeRejected) throw new Error("Read-only companion unexpectedly issued a patch challenge");
    process.stdout.write("Stopping bundled companion.\n");
    await host.stop();
    if (host.status().connected || host.status().running) throw new Error("Bundled companion did not shut down cleanly");
    process.stdout.write("Bundled companion runtime smoke test passed.\n");
  } finally {
    clearTimeout(watchdog);
    await host.stop();
    fs.rmSync(temp, { recursive: true, force: true });
  }
}

// Node's built-in fetch keeps an idle undici connection pool alive after the
// companion has exited. This one-shot CI smoke process must terminate once all
// assertions and child cleanup have completed, rather than waiting for the
// global HTTP keep-alive timeout.
main().then(() => {
  process.stdout.write("", () => process.exit(0));
}).catch(error => {
  process.stderr.write(String(error && error.stack || error) + "\n", () => process.exit(1));
});
