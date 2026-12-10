"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const test = require("node:test");

const { patchNodeGypInstallFile } = require("../scripts/patch-node-gyp.cjs");

function withFixture(source, callback) {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "odei-node-gyp-patch-"));
  const filePath = path.join(directory, "install.js");
  fs.writeFileSync(filePath, source, "utf8");
  try {
    return callback(filePath);
  } finally {
    fs.rmSync(directory, { recursive: true, force: true });
  }
}

const legacyImport = "const { Transform, promises: { pipeline } } = require('stream')";
const legacyPipeline = `            await pipeline(
              res.body,
              // content checksum
              new ShaSum((_, checksum) => {
                const filename = path.basename(release.tarballUrl).trim()
                contentShasums[filename] = checksum
                log.verbose('content checksum', filename, checksum)
              }),
              tar.extract({
                strip: 1,
                cwd: tarExtractDir,
                filter: isValid,
                onwarn
              })
            )`;

test("patches the known legacy node-gyp tar extraction layout exactly once", () => {
  withFixture(legacyImport + "\n" + legacyPipeline, (filePath) => {
    assert.equal(patchNodeGypInstallFile(filePath), true);
    const patched = fs.readFileSync(filePath, "utf8");
    assert.match(patched, /PassThrough/);
    assert.match(patched, /tar v8 consumes input streams via its options object/);
    assert.equal(patchNodeGypInstallFile(filePath), false);
  });
});

test("accepts node-gyp releases with native tar v8 iterator support without patching", () => {
  const source = [
    "const { Transform, promises: { finished, pipeline } } = require('stream')",
    "await tar.extract({",
    "  input: source.iterator({ destroyOnReturn: false }),",
    "})",
  ].join("\n");
  withFixture(source, (filePath) => {
    assert.equal(patchNodeGypInstallFile(filePath), false);
    assert.equal(fs.readFileSync(filePath, "utf8"), source);
  });
});

test("refuses unknown node-gyp layouts without changing the file", () => {
  const source = "const install = () => 'unknown layout';\n";
  withFixture(source, (filePath) => {
    assert.throws(
      () => patchNodeGypInstallFile(filePath),
      /Unsupported node-gyp install\.js layout/,
    );
    assert.equal(fs.readFileSync(filePath, "utf8"), source);
  });
});

test("fails clearly when node-gyp install.js is missing", () => {
  const missing = path.join(os.tmpdir(), "odei-node-gyp-install-missing.js");
  assert.throws(() => patchNodeGypInstallFile(missing), /was not found/);
});

test("skips patching when node-gyp 13.2+ is paired with tar v8", () => {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "odei-node-gyp-native-"));
  const packageRoot = path.join(directory, "node_modules", "node-gyp");
  const lib = path.join(packageRoot, "lib");
  const tarRoot = path.join(directory, "node_modules", "tar");
  fs.mkdirSync(lib, { recursive: true });
  fs.mkdirSync(tarRoot, { recursive: true });
  fs.writeFileSync(path.join(tarRoot, "index.js"), "module.exports = {};\\n", "utf8");
  const installFile = path.join(lib, "install.js");
  const original = "const upstreamInstall = true;\\n";
  fs.writeFileSync(installFile, original, "utf8");
  fs.writeFileSync(path.join(packageRoot, "package.json"), JSON.stringify({
    name: "node-gyp", version: "13.2.0",
  }), "utf8");
  fs.writeFileSync(path.join(tarRoot, "package.json"), JSON.stringify({
    name: "tar", version: "8.0.5",
  }), "utf8");
  try {
    assert.equal(patchNodeGypInstallFile(installFile), false);
    assert.equal(fs.readFileSync(installFile, "utf8"), original);
  } finally {
    fs.rmSync(directory, { recursive: true, force: true });
  }
});

