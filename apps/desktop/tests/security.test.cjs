const test = require("node:test");
const assert = require("node:assert/strict");
const { isTrustedAppFrame, literalGitPath } = require("../security.cjs");

const APP = "https://zurios.vercel.app/odeistudio?window=ide";

test("trusts ODEI base route and nested routes", () => {
  assert.equal(isTrustedAppFrame("https://zurios.vercel.app/odeistudio", APP), true);
  assert.equal(isTrustedAppFrame("https://zurios.vercel.app/odeistudio/nexus?tab=chat", APP, ORIGINS), true);
});

test("rejects same-origin sibling apps and path-prefix tricks", () => {
  assert.equal(isTrustedAppFrame("https://zurios.vercel.app/", APP, ORIGINS), false);
  assert.equal(isTrustedAppFrame("https://zurios.vercel.app/zurios", APP, ORIGINS), false);
  assert.equal(isTrustedAppFrame("https://zurios.vercel.app/odeistudio-evil", APP, ORIGINS), false);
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

test("Git paths are forced to literal pathspecs", () => {
  assert.equal(literalGitPath("src/file.ts"), ":(literal)src/file.ts");
  assert.equal(literalGitPath(":(glob)**/secret"), ":(literal):(glob)**/secret");
  assert.equal(literalGitPath("a\\b.txt"), ":(literal)a/b.txt");
  assert.throws(() => literalGitPath(""), TypeError);
});
