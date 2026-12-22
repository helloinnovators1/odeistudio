const test = require("node:test");
const assert = require("node:assert/strict");
const { pathToFileURL } = require("node:url");
const path = require("node:path");
const { isTrustedAppFrame, literalGitPath } = require("../security.cjs");

const APP = "https://zurios.vercel.app/odeistudio?window=ide";

test("trusts ODEI base route and nested routes", () => {
  assert.equal(isTrustedAppFrame("https://zurios.vercel.app/odeistudio", APP), true);
  assert.equal(isTrustedAppFrame("https://zurios.vercel.app/odeistudio/nexus?tab=chat", APP), true);
});

test("rejects same-origin sibling apps and path-prefix tricks", () => {
  assert.equal(isTrustedAppFrame("https://zurios.vercel.app/", APP), false);
  assert.equal(isTrustedAppFrame("https://zurios.vercel.app/zurios", APP), false);
  assert.equal(isTrustedAppFrame("https://zurios.vercel.app/odeistudio-evil", APP), false);
});

test("local development is allowed only when it is the configured app origin", () => {
  const LOCAL_APP = "http://127.0.0.1:3002/?window=ide";
  assert.equal(isTrustedAppFrame("http://127.0.0.1:3002/", LOCAL_APP), true);
  assert.equal(isTrustedAppFrame("http://127.0.0.1:3002/nexus", LOCAL_APP), true);
  assert.equal(isTrustedAppFrame("http://localhost:3002/", LOCAL_APP), false);
  assert.equal(isTrustedAppFrame("http://[::1]:3002/", LOCAL_APP), false);
  assert.equal(isTrustedAppFrame("http://localhost:3002/", APP), false);
  assert.equal(isTrustedAppFrame("https://evil.example/odeistudio", APP), false);
  assert.equal(isTrustedAppFrame("not a url", APP), false);
});

test("packaged file renderer trusts only its own resource directory", () => {
  const appFile = path.join(__dirname, "..", "fixtures", "web", "index.html");
  const appUrl = pathToFileURL(appFile).toString();
  assert.equal(isTrustedAppFrame(appUrl, appUrl), true);
  assert.equal(isTrustedAppFrame(pathToFileURL(path.join(path.dirname(appFile), "assets", "index.js")).toString(), appUrl), true);
  assert.equal(isTrustedAppFrame(pathToFileURL(path.join(path.dirname(appFile), "..", "outside.html")).toString(), appUrl), false);
  assert.equal(isTrustedAppFrame(pathToFileURL(path.join(path.dirname(appFile) + "-sibling", "index.html")).toString(), appUrl), false);
  assert.equal(isTrustedAppFrame("https://evil.example/", appUrl), false);
});

test("Git paths are forced to literal pathspecs", () => {
  assert.equal(literalGitPath("src/file.ts"), ":(literal)src/file.ts");
  assert.equal(literalGitPath(":(glob)**/secret"), ":(literal):(glob)**/secret");
  assert.equal(literalGitPath("a\\b.txt"), ":(literal)a/b.txt");
  assert.throws(() => literalGitPath(""), TypeError);
  assert.throws(() => literalGitPath("bad\0path"), TypeError);
});


test("node-gyp tar v8 compatibility patch is safe and idempotent", () => {
  const fs = require("node:fs");
  const os = require("node:os");
  const { patchNodeGypInstallFile } = require("../scripts/patch-node-gyp.cjs");
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "odei-node-gyp-patch-"));
  const fixture = path.join(directory, "install.js");
  const source = [
    "const { Transform, promises: { pipeline } } = require('stream')",
    "            await pipeline(",
    "              res.body,",
    "              // content checksum",
    "              new ShaSum((_, checksum) => {",
    "                const filename = path.basename(release.tarballUrl).trim()",
    "                contentShasums[filename] = checksum",
    "                log.verbose('content checksum', filename, checksum)",
    "              }),",
    "              tar.extract({",
    "                strip: 1,",
    "                cwd: tarExtractDir,",
    "                filter: isValid,",
    "                onwarn",
    "              })",
    "            )",
  ].join("\n");
  try {
    fs.writeFileSync(fixture, source);
    assert.equal(patchNodeGypInstallFile(fixture), true);
    const patched = fs.readFileSync(fixture, "utf8");
    assert.match(patched, /PassThrough/);
    assert.match(patched, /input: tarballStream/);
    assert.match(patched, /Promise\.all/);
    assert.equal(patchNodeGypInstallFile(fixture), false);
  } finally {
    fs.rmSync(directory, { recursive: true, force: true });
  }
});


test("node-gyp 13.2+ uses its upstream tar v8 compatibility without the legacy patch", () => {
  const fs = require("node:fs");
  const os = require("node:os");
  const { patchInstalledNodeGyp } = require("../scripts/patch-node-gyp.cjs");
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "odei-node-gyp-upstream-"));
  const nodeGyp = path.join(directory, "node-gyp");
  const tar = path.join(directory, "tar");
  try {
    fs.mkdirSync(path.join(nodeGyp, "lib"), { recursive: true });
    fs.mkdirSync(path.join(nodeGyp, "node_modules", "tar"), { recursive: true });
    fs.mkdirSync(tar, { recursive: true });
    fs.writeFileSync(path.join(nodeGyp, "package.json"), JSON.stringify({ version: "13.2.0" }));
    // The node-gyp-resolved tar must win over an unrelated root hoist.
    fs.writeFileSync(path.join(tar, "package.json"), JSON.stringify({ version: "7.9.9" }));
    fs.writeFileSync(path.join(nodeGyp, "node_modules", "tar", "package.json"), JSON.stringify({ version: "8.0.5" }));
    // The upstream 13.2 layout intentionally does not match the old patch's
    // string anchors. The compatibility dispatcher must skip it safely.
    fs.writeFileSync(path.join(nodeGyp, "lib", "install.js"), "const upstreamTarInput = true;\n");
    assert.equal(patchInstalledNodeGyp(directory), false);
    assert.equal(fs.readFileSync(path.join(nodeGyp, "lib", "install.js"), "utf8"), "const upstreamTarInput = true;\n");
  } finally {
    fs.rmSync(directory, { recursive: true, force: true });
  }
});

test("legacy node-gyp still receives the tar v8 compatibility patch", () => {
  const fs = require("node:fs");
  const os = require("node:os");
  const { patchInstalledNodeGyp } = require("../scripts/patch-node-gyp.cjs");
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "odei-node-gyp-legacy-"));
  const nodeGyp = path.join(directory, "node-gyp");
  const tar = path.join(directory, "tar");
  const source = [
    "const { Transform, promises: { pipeline } } = require('stream')",
    "            await pipeline(",
    "              res.body,",
    "              // content checksum",
    "              new ShaSum((_, checksum) => {",
    "                const filename = path.basename(release.tarballUrl).trim()",
    "                contentShasums[filename] = checksum",
    "                log.verbose('content checksum', filename, checksum)",
    "              }),",
    "              tar.extract({",
    "                strip: 1,",
    "                cwd: tarExtractDir,",
    "                filter: isValid,",
    "                onwarn",
    "              })",
    "            )",
  ].join("\n");
  try {
    fs.mkdirSync(path.join(nodeGyp, "lib"), { recursive: true });
    fs.mkdirSync(tar, { recursive: true });
    fs.writeFileSync(path.join(nodeGyp, "package.json"), JSON.stringify({ version: "13.1.0" }));
    fs.writeFileSync(path.join(tar, "package.json"), JSON.stringify({ version: "8.0.5" }));
    const installFile = path.join(nodeGyp, "lib", "install.js");
    fs.writeFileSync(installFile, source);
    assert.equal(patchInstalledNodeGyp(directory), true);
    assert.match(fs.readFileSync(installFile, "utf8"), /input: tarballStream/);
  } finally {
    fs.rmSync(directory, { recursive: true, force: true });
  }
});
