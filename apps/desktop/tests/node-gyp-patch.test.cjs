"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const test = require("node:test");
const { patchNodeGypInstallFile } = require("../scripts/patch-node-gyp.cjs");

const fixture = `'use strict'
const { Transform, promises: { pipeline } } = require('stream')
async function install() {
  await pipeline(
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
  )
}
`;

test("patches the known node-gyp stream pipeline and is idempotent", (context) => {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "odei-node-gyp-patch-"));
  context.after(() => fs.rmSync(directory, { recursive: true, force: true }));
  const filePath = path.join(directory, "install.js");
  fs.writeFileSync(filePath, fixture, "utf8");

  assert.equal(patchNodeGypInstallFile(filePath), true);
  const patched = fs.readFileSync(filePath, "utf8");
  assert.match(patched, /Transform, PassThrough/);
  assert.match(patched, /tar v8 consumes input streams via its options object/);
  assert.match(patched, /input: tarballStream/);
  assert.match(patched, /await Promise\.all\(\[/);
  assert.equal(patchNodeGypInstallFile(filePath), false);
});

test("refuses unknown node-gyp source without modifying it", (context) => {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "odei-node-gyp-unknown-"));
  context.after(() => fs.rmSync(directory, { recursive: true, force: true }));
  const filePath = path.join(directory, "install.js");
  const source = "const unexpected = true;\n";
  fs.writeFileSync(filePath, source, "utf8");

  assert.throws(
    () => patchNodeGypInstallFile(filePath),
    /Unsupported node-gyp stream import/,
  );
  assert.equal(fs.readFileSync(filePath, "utf8"), source);
});


test("leaves node-gyp's native tar v8 iterator adapter unchanged", (context) => {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "odei-node-gyp-native-"));
  context.after(() => fs.rmSync(directory, { recursive: true, force: true }));
  const filePath = path.join(directory, "install.js");
  const source = `const { Transform, promises: { finished, pipeline } } = require('stream')
await pipeline(
  res.body,
  async (source) => {
    await tar.extract({ input: source.iterator({ destroyOnReturn: false }) })
    await finished(source.resume())
  }
)
`;
  fs.writeFileSync(filePath, source, "utf8");

  assert.equal(patchNodeGypInstallFile(filePath), false);
  assert.equal(fs.readFileSync(filePath, "utf8"), source);
});
