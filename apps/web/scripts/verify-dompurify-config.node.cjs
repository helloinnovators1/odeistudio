"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { afterEach, test } = require("node:test");
const {
  enablesUnsafeTemplateMode,
  findUnsafeTemplateMode,
  maskCommentsAndStrings,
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

test("rejects an enabled SAFE_FOR_TEMPLATES object property", () => {
  assert.equal(enablesUnsafeTemplateMode("sanitize(input, { SAFE_FOR_TEMPLATES: true });"), true);
});

test("allows explicit false SAFE_FOR_TEMPLATES configuration", () => {
  assert.equal(enablesUnsafeTemplateMode("sanitize(input, { SAFE_FOR_TEMPLATES: false });"), false);
});

test("ignores comments and string literals containing the option name", () => {
  const source = [
    "// SAFE_FOR_TEMPLATES: true",
    "/* { SAFE_FOR_TEMPLATES: true } */",
    'const documentation = "SAFE_FOR_TEMPLATES: true";',
    "const options = { USE_PROFILES: { html: true } };",
  ].join("\n");
  assert.equal(enablesUnsafeTemplateMode(source), false);
});

test("masks comments and strings while preserving executable object syntax", () => {
  const masked = maskCommentsAndStrings('/* SAFE_FOR_TEMPLATES: true */ const x = { SAFE_FOR_TEMPLATES: true };');
  assert.equal(masked.includes("SAFE_FOR_TEMPLATES"), true);
  assert.equal(enablesUnsafeTemplateMode(masked), true);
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

test("fails when the source directory is missing", () => {
  assert.throws(() => findUnsafeTemplateMode(path.join(os.tmpdir(), "odei-missing-source")), /source directory is missing/);
});
