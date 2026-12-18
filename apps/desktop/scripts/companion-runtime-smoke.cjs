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
  try {
    const status = await host.start(workspace);
    if (!status.connected || status.access !== "read-only" || !host.isBoundTo(workspace)) {
      throw new Error("Bundled companion did not bind the exact selected root in read-only mode");
    }
    const files = await host.listFiles();
    if (!files.some(file => file.path === "README.md") || !files.some(file => file.path === "src/main.ts") ||
        files.some(file => String(file.path).startsWith(".git/"))) {
      throw new Error("Bundled companion returned an invalid or unsafe workspace inventory");
    }
    const content = await host.readFile("README.md");
    if (content !== "ODEI bundled companion smoke test\n") throw new Error("Bundled companion read returned unexpected content");
    await host.readFile("src/main.ts");
    let challengeRejected = false;
    try { await host.createApplyChallenge(); }
    catch (error) { challengeRejected = /read-only|approval/i.test(String(error.message)); }
    if (!challengeRejected) throw new Error("Read-only companion unexpectedly issued a patch challenge");
    await host.stop();
    if (host.status().connected || host.status().running) throw new Error("Bundled companion did not shut down cleanly");
    process.stdout.write("Bundled companion runtime smoke test passed.\n");
  } finally {
    await host.stop();
    fs.rmSync(temp, { recursive: true, force: true });
  }
}

main().catch(error => {
  process.stderr.write(String(error && error.stack || error) + "\n");
  process.exitCode = 1;
});
