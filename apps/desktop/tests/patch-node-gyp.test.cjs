"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const test = require("node:test");
const { patchNodeGypInstallFile } = require("../scripts/patch-node-gyp.cjs");

const legacyInstallSource = [
  "const { Transform, promises: { pipeline } } = require('stream')",
  "async function install() {",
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
  "}",
].join("\n");

function withInstallFile(source, callback) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "odei-node-gyp-"));
  const file = path.join(root, "install.js");
  try {
    fs.writeFileSync(file, source, "utf8");
    callback(file);
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
}

test("legacy node-gyp extraction is patched once and then remains idempotent", () => {
  withInstallFile(legacyInstallSource, (file) => {
    assert.equal(patchNodeGypInstallFile(file), true);
    const patched = fs.readFileSync(file, "utf8");
    assert.match(patched, /input: tarballStream/);
    assert.match(patched, /tar v8 consumes input streams via its options object/);
    assert.equal(patchNodeGypInstallFile(file), false);
  });
});

test("modern iterator-based node-gyp extraction is left unchanged", () => {
  const modern = "const options = { input: stream };\nsource.iterator();\n";
  withInstallFile(modern, (file) => {
    assert.equal(patchNodeGypInstallFile(file), false);
    assert.equal(fs.readFileSync(file, "utf8"), modern);
  });
});
