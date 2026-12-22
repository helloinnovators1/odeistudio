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


test("node-gyp native tar v8 async-iterable layout is recognized without patching", () => {
  const fs = require("node:fs");
  const os = require("node:os");
  const { patchNodeGypInstallFile, hasNativeTarV8StreamSupport } = require("../scripts/patch-node-gyp.cjs");
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "odei-node-gyp-native-tar8-"));
  const fixture = path.join(directory, "install.js");
  const source = [
    "const { Transform, promises: { finished, pipeline } } = require('stream')",
    "            await pipeline(",
    "              res.body,",
    "              new ShaSum((_, checksum) => {}),",
    "              async (source) => {",
    "                await tar.extract({",
    "                  input: source.iterator({ destroyOnReturn: false }),",
    "                  strip: 1,",
    "                  cwd: tarExtractDir",
    "                })",
    "                await finished(source.resume())",
    "              }",
    "            )",
  ].join("\n");
  try {
    fs.writeFileSync(fixture, source);
    assert.equal(hasNativeTarV8StreamSupport(source), true);
    assert.equal(patchNodeGypInstallFile(fixture), false);
    assert.equal(fs.readFileSync(fixture, "utf8"), source);
  } finally {
    fs.rmSync(directory, { recursive: true, force: true });
  }
});


test("node-gyp 13.2.0+ uses native tar v8 support without compatibility patching", () => {
  const fs = require("node:fs");
  const os = require("node:os");
  const {
    patchNodeGypInstallFile,
    isNativeTarV8CompatibleVersion,
  } = require("../scripts/patch-node-gyp.cjs");
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "odei-node-gyp-version-"));
  const packageDirectory = path.join(directory, "node_modules", "node-gyp");
  const libraryDirectory = path.join(packageDirectory, "lib");
  const fixture = path.join(libraryDirectory, "install.js");
  const unsupportedLegacyLayout = "upstream implementation intentionally differs from the legacy patch fixture";
  try {
    fs.mkdirSync(libraryDirectory, { recursive: true });
    fs.writeFileSync(path.join(packageDirectory, "package.json"), JSON.stringify({ version: "13.2.0" }));
    fs.writeFileSync(fixture, unsupportedLegacyLayout);

    assert.equal(isNativeTarV8CompatibleVersion("13.1.9"), false);
    assert.equal(isNativeTarV8CompatibleVersion("13.2.0"), true);
  assert.equal(isNativeTarV8CompatibleVersion("13.2.0+build.5"), true);
  assert.equal(isNativeTarV8CompatibleVersion("13.2.0-rc.1"), false);
    assert.equal(isNativeTarV8CompatibleVersion("13.2.1"), true);
    assert.equal(isNativeTarV8CompatibleVersion("14.0.0"), true);
    assert.equal(isNativeTarV8CompatibleVersion("not-semver"), false);
    assert.equal(patchNodeGypInstallFile(fixture), false);
    assert.equal(fs.readFileSync(fixture, "utf8"), unsupportedLegacyLayout);
  } finally {
    fs.rmSync(directory, { recursive: true, force: true });
  }
});


test("node-gyp 13.2.0+ native tar v8 layout is detected without legacy patching", () => {
  const fs = require("node:fs");
  const os = require("node:os");
  const {
    patchNodeGypInstallFile,
    hasNativeTarV8StreamSupport,
    isNativeTarV8CompatibleVersion,
  } = require("../scripts/patch-node-gyp.cjs");
  assert.equal(isNativeTarV8CompatibleVersion("13.2.0"), true);
  assert.equal(isNativeTarV8CompatibleVersion("13.2.1"), true);
  assert.equal(isNativeTarV8CompatibleVersion("14.0.0"), true);
  assert.equal(isNativeTarV8CompatibleVersion("13.1.9"), false);
  assert.equal(isNativeTarV8CompatibleVersion("12.0.0"), false);
  assert.equal(isNativeTarV8CompatibleVersion("not-a-version"), false);
  const nativeSource = [
    "const extraction = tar.extract({",
    "  input: source.iterator({ destroyOnReturn: false }),",
    "})",
    "await finished(source.resume())",
  ].join("\\n");
  assert.equal(hasNativeTarV8StreamSupport(nativeSource), true);
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "odei-node-gyp-native-"));
  const packageDirectory = path.join(directory, "node_modules", "node-gyp");
  const libraryDirectory = path.join(packageDirectory, "lib");
  const installFile = path.join(libraryDirectory, "install.js");
  try {
    fs.mkdirSync(libraryDirectory, { recursive: true });
    fs.writeFileSync(path.join(packageDirectory, "package.json"), JSON.stringify({ version: "13.2.0" }));
    fs.writeFileSync(installFile, "/* native tar v8 install layout */\\n");
    assert.equal(patchNodeGypInstallFile(installFile), false);
    assert.equal(fs.readFileSync(installFile, "utf8"), "/* native tar v8 install layout */\\n");
  } finally {
    fs.rmSync(directory, { recursive: true, force: true });
  }
});
