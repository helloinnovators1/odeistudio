"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const test = require("node:test");

const { patchNodeGypInstallFile } = require("../scripts/patch-node-gyp.cjs");

const LEGACY_IMPORT = "const { Transform, promises: { pipeline } } = require('stream')";
const LEGACY_PIPELINE = `            await pipeline(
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

function withInstallFile(source, callback) {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "odei-node-gyp-patch-"));
  const file = path.join(directory, "install.js");
  try {
    fs.writeFileSync(file, source, "utf8");
    callback(file);
  } finally {
    fs.rmSync(directory, { recursive: true, force: true });
  }
}

test("recognizes node-gyp upstream tar v8 iterator compatibility without rewriting", () => {
  const source = [
    "const { Transform, promises: { finished, pipeline } } = require('stream')",
    "await pipeline(res.body, async (source) => {",
    "  await tar.extract({ input: source.iterator({ destroyOnReturn: false }) })",
    "  await finished(source.resume())",
    "})",
  ].join("\n");
  withInstallFile(source, (file) => {
    assert.equal(patchNodeGypInstallFile(file), false);
    assert.equal(fs.readFileSync(file, "utf8"), source);
  });
});

test("patches the known legacy node-gyp tar extraction layout", () => {
  const source = LEGACY_IMPORT + "\n" + LEGACY_PIPELINE;
  withInstallFile(source, (file) => {
    assert.equal(patchNodeGypInstallFile(file), true);
    const patched = fs.readFileSync(file, "utf8");
    assert.match(patched, /PassThrough/);
    assert.match(patched, /input: tarballStream/);
    assert.match(patched, /pipeline\(/);
    assert.equal(patchNodeGypInstallFile(file), false);
  });
});

test("rejects an unknown node-gyp install layout without modifying it", () => {
  const source = "module.exports = async function install() {};";
  withInstallFile(source, (file) => {
    assert.throws(
      () => patchNodeGypInstallFile(file),
      /Unsupported node-gyp install\.js layout/,
    );
    assert.equal(fs.readFileSync(file, "utf8"), source);
  });
});

test("rejects a missing node-gyp install file", () => {
  assert.throws(
    () => patchNodeGypInstallFile(path.join(os.tmpdir(), "odei-missing-node-gyp-install.js")),
    /node-gyp install\.js was not found/,
  );
});
