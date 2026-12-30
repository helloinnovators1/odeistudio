import assert from "node:assert/strict";
import { mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import {
  isVersionAtLeast,
  MONACO_DOMPURIFY_REEXPORT,
  patchMonacoDomPurifyFile,
} from "./patch-monaco-dompurify.mjs";

async function withFixture(source, callback) {
  const directory = await mkdtemp(path.join(os.tmpdir(), "odei-monaco-dompurify-"));
  const filePath = path.join(directory, "dompurify.js");
  try {
    await writeFile(filePath, source, "utf8");
    await callback(filePath);
  } finally {
    await rm(directory, { recursive: true, force: true });
  }
}

test("DOMPurify version comparison accepts stable patched versions only", () => {
  assert.equal(isVersionAtLeast("3.5.2"), true);
  assert.equal(isVersionAtLeast("3.6.0"), true);
  assert.equal(isVersionAtLeast("4.0.0"), true);
  assert.equal(isVersionAtLeast("3.5.1"), false);
  assert.equal(isVersionAtLeast("3.4.17"), false);
  assert.throws(() => isVersionAtLeast("3.5.2-rc.1"), /non-stable/);
});

test("replaces a known vulnerable Monaco vendored sanitizer with the patched npm module", async () => {
  await withFixture("/*! @license DOMPurify 3.4.17 | example fixture */\nexport default {};", async (filePath) => {
    assert.equal(await patchMonacoDomPurifyFile(filePath, "3.5.2"), true);
    assert.equal(await readFile(filePath, "utf8"), MONACO_DOMPURIFY_REEXPORT);
  });
});

test("leaves a vendored sanitizer at the required version unchanged", async () => {
  const source = "/*! @license DOMPurify 3.5.2 | example fixture */\nexport default {};";
  await withFixture(source, async (filePath) => {
    assert.equal(await patchMonacoDomPurifyFile(filePath, "3.5.2"), false);
    assert.equal(await readFile(filePath, "utf8"), source);
  });
});

test("is idempotent after the vendored module has been replaced", async () => {
  await withFixture(MONACO_DOMPURIFY_REEXPORT, async (filePath) => {
    assert.equal(await patchMonacoDomPurifyFile(filePath, "3.5.2"), false);
    assert.equal(await readFile(filePath, "utf8"), MONACO_DOMPURIFY_REEXPORT);
  });
});

test("fails closed when the installed npm DOMPurify is below the security floor", async () => {
  await assert.rejects(
    patchMonacoDomPurifyFile("/path-that-must-not-be-read", "3.5.1"),
    /3.5.2\+ is required/,
  );
});

test("fails closed when Monaco's bundled version cannot be identified", async () => {
  await withFixture("export default {};", async (filePath) => {
    await assert.rejects(
      patchMonacoDomPurifyFile(filePath, "3.5.2"),
      /version is unknown/,
    );
  });
});
