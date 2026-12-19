"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { afterEach, test } = require("node:test");
const {
  enablesUnsafeTemplateMode,
  findUnsafeTemplateMode,
} = require("./verify-dompurify-config.cjs");

const temporaryRoots = [];
function fixture() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "odei-dompurify-"));
  temporaryRoots.push(root);
  return root;
}
afterEach(() => {
  for (const root of temporaryRoots.splice(0)) {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test("allows source that does not enable SAFE_FOR_TEMPLATES", () => {
  const root = fixture();
  fs.mkdirSync(path.join(root, "nested"));
  fs.writeFileSync(path.join(root, "nested", "safe.ts"), "const options = { USE_PROFILES: { html: true } };");
  assert.deepEqual(findUnsafeTemplateMode(root), []);
});

test("rejects enabled identifier and quoted object properties", () => {
  assert.equal(enablesUnsafeTemplateMode("sanitize(input, { SAFE_FOR_TEMPLATES: true });"), true);
  assert.equal(enablesUnsafeTemplateMode('sanitize(input, { "SAFE_FOR_TEMPLATES": true });'), true);
});

test("rejects computed keys and shorthand properties", () => {
  assert.equal(enablesUnsafeTemplateMode('sanitize(input, { ["SAFE_FOR_TEMPLATES"]: true });'), true);
  assert.equal(enablesUnsafeTemplateMode("const SAFE_FOR_TEMPLATES = true; sanitize(input, { SAFE_FOR_TEMPLATES });"), true);
});

test("rejects object-literal method and getter property bypasses", () => {
  assert.equal(enablesUnsafeTemplateMode("sanitize(input, { SAFE_FOR_TEMPLATES() { return false; } });"), true);
  assert.equal(enablesUnsafeTemplateMode("sanitize(input, { get SAFE_FOR_TEMPLATES() { return false; } });"), true);
  assert.equal(enablesUnsafeTemplateMode('sanitize(input, { get ["SAFE_FOR_TEMPLATES"]() { return false; } });'), true);
  assert.equal(enablesUnsafeTemplateMode("class Options { get SAFE_FOR_TEMPLATES() { return false; } }"), false);
});

test("rejects post-construction property and bracket mutations", () => {
  assert.equal(enablesUnsafeTemplateMode("options.SAFE_FOR_TEMPLATES = true;"), true);
  assert.equal(enablesUnsafeTemplateMode('options["SAFE_FOR_TEMPLATES"] = true;'), true);
  assert.equal(enablesUnsafeTemplateMode('options["SAFE_FOR_" + "TEMPLATES"] = true;'), true);
  assert.equal(enablesUnsafeTemplateMode("options[`SAFE_FOR_TEMPLATES`] = true;"), true);
  assert.equal(enablesUnsafeTemplateMode('sanitize(input, { ["SAFE_FOR_" + "TEMPLATES"]: true });'), true);
  assert.equal(enablesUnsafeTemplateMode("options.SAFE_FOR_TEMPLATES ||= true;"), true);
  assert.equal(enablesUnsafeTemplateMode("options.SAFE_FOR_TEMPLATES &&= true;"), true);
  assert.equal(enablesUnsafeTemplateMode("options.SAFE_FOR_TEMPLATES ??= true;"), true);
  assert.equal(enablesUnsafeTemplateMode("options.SAFE_FOR_TEMPLATES++;"), true);
  assert.equal(enablesUnsafeTemplateMode("--options[`SAFE_FOR_TEMPLATES`];"), true);
  assert.equal(enablesUnsafeTemplateMode('Object.defineProperty(options, "SAFE_FOR_TEMPLATES", { value: true });'), true);
  assert.equal(enablesUnsafeTemplateMode('Object.defineProperty(options, "SAFE_FOR_" + "TEMPLATES", { value: true });'), true);
  assert.equal(enablesUnsafeTemplateMode('Reflect.defineProperty(options, `SAFE_FOR_TEMPLATES`, { value: true });'), true);
  assert.equal(enablesUnsafeTemplateMode('Reflect.set(options, "SAFE_FOR_TEMPLATES", true);'), true);
  assert.equal(enablesUnsafeTemplateMode('Object.assign(options, { SAFE_FOR_TEMPLATES: true });'), true);
  assert.equal(enablesUnsafeTemplateMode('Object.assign(options, { ["SAFE_FOR_TEMPLATES"]: false });'), true);
  assert.equal(enablesUnsafeTemplateMode('Object.defineProperties(options, { SAFE_FOR_TEMPLATES: { value: true } });'), true);
  assert.equal(enablesUnsafeTemplateMode('Object["defineProperty"](options, "SAFE_FOR_TEMPLATES", { value: true });'), true);
  assert.equal(enablesUnsafeTemplateMode('Reflect[`set`](options, "SAFE_FOR_TEMPLATES", true);'), true);
  assert.equal(enablesUnsafeTemplateMode("options.SAFE_FOR_TEMPLATES = false;"), true);
});

test("allows an explicit false literal, including typed false", () => {
  assert.equal(enablesUnsafeTemplateMode("sanitize(input, { SAFE_FOR_TEMPLATES: false });"), false);
  assert.equal(enablesUnsafeTemplateMode("sanitize(input, { SAFE_FOR_TEMPLATES: (false as const) });"), false);
});

test("ignores comments, string literals, and regular-expression literals", () => {
  const source = [
    "// SAFE_FOR_TEMPLATES: true",
    "/* { SAFE_FOR_TEMPLATES: true } */",
    'const documentation = "SAFE_FOR_TEMPLATES: true";',
    "const pattern = /SAFE_FOR_TEMPLATES: true/;",
    "const options = { USE_PROFILES: { html: true } };",
  ].join("\n");
  assert.equal(enablesUnsafeTemplateMode(source), false);
});

test("finds enabled mode in nested JavaScript and TypeScript source", () => {
  const root = fixture();
  fs.mkdirSync(path.join(root, "nested"));
  fs.writeFileSync(
    path.join(root, "nested", "unsafe.tsx"),
    "sanitize(input, { SAFE_FOR_TEMPLATES: true });",
  );
  assert.deepEqual(findUnsafeTemplateMode(root), ["nested/unsafe.tsx"]);
});

test("ignores non-source files", () => {
  const root = fixture();
  fs.writeFileSync(path.join(root, "notes.md"), "SAFE_FOR_TEMPLATES: true");
  assert.deepEqual(findUnsafeTemplateMode(root), []);
});

test("fails closed when source cannot be parsed", () => {
  assert.throws(() => enablesUnsafeTemplateMode("const broken = {", "broken.ts"), /Cannot parse source/);
});

test("fails when the source directory is missing", () => {
  assert.throws(() => findUnsafeTemplateMode(path.join(os.tmpdir(), "odei-missing-source")), /source directory is missing/);
});
