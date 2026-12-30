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

test("node-gyp native tar v8 layouts are recognized without applying the legacy patch", () => {
  const {
    hasNativeTarV8StreamSupport,
    isNativeTarV8CompatibleVersion,
  } = require("../scripts/patch-node-gyp.cjs");
  assert.equal(isNativeTarV8CompatibleVersion("13.2.0"), true);
  assert.equal(isNativeTarV8CompatibleVersion("13.2.1"), true);
  assert.equal(isNativeTarV8CompatibleVersion("14.0.0"), true);
  assert.equal(isNativeTarV8CompatibleVersion("13.1.9"), false);
  assert.equal(isNativeTarV8CompatibleVersion("not-a-version"), false);
  assert.equal(hasNativeTarV8StreamSupport([
    "source.iterator({ destroyOnReturn: false })",
    "finished(source.resume())",
    "input: source.iterator(",
  ].join("\\n")), true);
  assert.equal(hasNativeTarV8StreamSupport("input: source"), false);
});


test("desktop dependency overrides exclude audited vulnerable tar and semver ranges", () => {
  const fs = require("node:fs");
  const manifest = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "package.json"), "utf8"));
  const tarRange = manifest.overrides?.tar;
  const semverRange = manifest.overrides?.semver;
  const builderTarRange = manifest.overrides?.["app-builder-lib"]?.tar;
  const builderSemverRange = manifest.overrides?.["app-builder-lib"]?.semver;

  // Require a minimum tar version newer than the audited <=8.2.0 range.
  assert.equal(tarRange, "^8.2.3");
  assert.equal(builderTarRange, "^8.2.3");
  // The audit reports semver 7.0.0–7.8.5 as affected.
  assert.equal(semverRange, "^7.8.6");
  assert.equal(builderSemverRange, "^7.8.6");
});
