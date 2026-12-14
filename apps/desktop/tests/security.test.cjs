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
  assert.throws(() => literalGitPath("bad\\0path"), TypeError);
});

test("desktop build pins node-gyp with native tar v8 support", () => {
  const manifest = require("../package.json");
  assert.equal(manifest.overrides["node-gyp"], "^13.2.0");
  assert.equal(manifest.overrides.tar, "8.0.5");
  assert.equal(manifest.scripts["patch:node-gyp"], undefined);
});
