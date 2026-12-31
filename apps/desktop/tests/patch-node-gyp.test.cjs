"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { patchNodeGypInstallFile } = require("../scripts/patch-node-gyp.cjs");

function withFixture(source, run) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "odei-node-gyp-patch-"));
  const file = path.join(dir, "install.js");
  fs.writeFileSync(file, source, "utf8");
  try {
    run(file);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}

const supportedInstallSource = [
  "const { Transform, promises: { pipeline } } = require('stream')",
  "async function go() {",
  "  await pipeline(",
  "    res.body,",
  "    new ShaSum((_, checksum) => {",
  "      contentShasums.file = checksum",
  "    }),",
  "    tar.extract({",
  "      strip: 1,",
  "      cwd: tarExtractDir,",
  "      filter: isValid,",
  "      onwarn",
  "    })",
  "  )",
  "}",
  ""
].join("\n");

test("patches the node-gyp tar v8 download pipeline and is idempotent", () => {
  withFixture(supportedInstallSource, (file) => {
    assert.equal(patchNodeGypInstallFile(file), true);
    const patched = fs.readFileSync(file, "utf8");
    assert.match(patched, /PassThrough/);
    assert.match(patched, /input: tarballStream/);
    assert.match(patched, /Promise\.all/);
    assert.match(patched, /tar v8 consumes input streams/);
    assert.equal(patchNodeGypInstallFile(file), false);
  });
});

test("leaves node-gyp 13.2 native tar v8 support unchanged", () => {
  const upstreamSupported = [
    "const { Transform, promises: { finished, pipeline } } = require('stream')",
    "async function go() {",
    "  await pipeline(",
    "    res.body,",
    "    new ShaSum(() => {}),",
    "    async (source) => {",
    "      await tar.extract({",
    "        input: source.iterator({ destroyOnReturn: false }),",
    "        strip: 1",
    "      })",
    "      await finished(source.resume())",
    "    }",
    "  )",
    "}",
    ""
  ].join("\n");
  withFixture(upstreamSupported, (file) => {
    assert.equal(patchNodeGypInstallFile(file), false);
    assert.equal(fs.readFileSync(file, "utf8"), upstreamSupported);
  });
});

test("refuses an unknown node-gyp layout without modifying it", () => {
  const unsupported = "const { Transform } = require('stream')\n";
  withFixture(unsupported, (file) => {
    assert.throws(() => patchNodeGypInstallFile(file), /Unsupported node-gyp stream import/);
    assert.equal(fs.readFileSync(file, "utf8"), unsupported);
  });
});
