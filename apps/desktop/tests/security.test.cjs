const test = require("node:test");
const assert = require("node:assert/strict");
const { isTrustedAppFrame } = require("../security.cjs");

const APP = "https://zurios.vercel.app/odeistudio?window=ide";
const ORIGINS = ["https://zurios.vercel.app", "http://127.0.0.1:3002", "http://localhost:3002"];

test("trusts ODEI base route and nested routes", () => {
  assert.equal(isTrustedAppFrame("https://zurios.vercel.app/odeistudio", APP, ORIGINS), true);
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
