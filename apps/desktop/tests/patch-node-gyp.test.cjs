"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const test = require("node:test");

const {
  patchNodeGypInstallFile,
  hasNativeTarV8StreamSupport,
  isNativeTarV8CompatibleVersion,
} = require("../scripts/patch-node-gyp.cjs");

const LEGACY = `const { Transform, promises: { pipeline } } = require('stream')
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
            )`;

function fixture(version, source) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "odei-node-gyp-"));
  const packageDir = path.join(root, "node_modules", "node-gyp");
  const libDir = path.join(packageDir, "lib");
  fs.mkdirSync(libDir, { recursive: true });
  fs.writeFileSync(path.join(packageDir, "package.json"), JSON.stringify({ version }));
  const installFile = path.join(libDir, "install.js");
  fs.writeFileSync(installFile, source);
  return { root, installFile, cleanup: () => fs.rmSync(root, { recursive: true, force: true }) };
}

test("recognizes node-gyp versions with native tar v8 stream support", () => {
  assert.equal(isNativeTarV8CompatibleVersion("13.2.0"), true);
  assert.equal(isNativeTarV8CompatibleVersion("14.0.0"), true);
  assert.equal(isNativeTarV8CompatibleVersion("13.1.9"), false);
  assert.equal(isNativeTarV8CompatibleVersion("13.2.0-beta.1"), false);
});

test("recognizes native tar v8 stream implementation without relying on version metadata", () => {
  const source = "input: source.iterator({ destroyOnReturn: false }); finished(source.resume())";
  assert.equal(hasNativeTarV8StreamSupport(source), true);
  assert.equal(hasNativeTarV8StreamSupport("input: source.iterator()"), false);
});

test("does not rewrite node-gyp 13.2+ native implementation", () => {
  const source = "const result = source.iterator({ destroyOnReturn: false }); finished(source.resume()); input: source.iterator(";
  const f = fixture("13.2.0", source);
  try {
    assert.equal(patchNodeGypInstallFile(f.installFile), false);
    assert.equal(fs.readFileSync(f.installFile, "utf8"), source);
  } finally { f.cleanup(); }
});

test("patches the known legacy install layout exactly once", () => {
  const f = fixture("13.1.0", LEGACY);
  try {
    assert.equal(patchNodeGypInstallFile(f.installFile), true);
    const patched = fs.readFileSync(f.installFile, "utf8");
    assert.match(patched, /tar v8 consumes input streams via its options object/);
    assert.match(patched, /input: tarballStream/);
    assert.equal(patchNodeGypInstallFile(f.installFile), false);
  } finally { f.cleanup(); }
});

test("fails closed on an unknown install layout and leaves it untouched", () => {
  const source = "module.exports = 'unknown';";
  const f = fixture("13.1.0", source);
  try {
    assert.throws(() => patchNodeGypInstallFile(f.installFile), /Unsupported node-gyp install.js layout/);
    assert.equal(fs.readFileSync(f.installFile, "utf8"), source);
  } finally { f.cleanup(); }
});

test("fails closed when installed package metadata is malformed", () => {
  const f = fixture("13.1.0", LEGACY);
  try {
    fs.writeFileSync(path.join(path.dirname(f.installFile), "..", "package.json"), "{");
    assert.throws(() => patchNodeGypInstallFile(f.installFile), /Unable to read installed node-gyp package metadata/);
  } finally { f.cleanup(); }
});
