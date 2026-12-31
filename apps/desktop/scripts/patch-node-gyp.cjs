"use strict";

const fs = require("node:fs");
const path = require("node:path");

const IMPORT_OLD = "const { Transform, promises: { pipeline } } = require('stream')";
const IMPORT_NEW = "const { Transform, PassThrough, promises: { pipeline } } = require('stream')";
const PATCH_MARKER = "tar v8 consumes input streams via its options object";

function buildTarV8Pipeline(indent) {
  return [
    "// tar v8 consumes input streams via its options object rather than a legacy writable extraction stream.",
    "const tarballStream = new PassThrough()",
    "const extraction = tar.extract({",
    "  input: tarballStream,",
    "  strip: 1,",
    "  cwd: tarExtractDir,",
    "  filter: isValid,",
    "  onwarn",
    "})",
    "await Promise.all([",
    "  extraction,",
    "  pipeline(",
    "    res.body,",
    "    // content checksum",
    "    new ShaSum((_, checksum) => {",
    "      const filename = path.basename(release.tarballUrl).trim()",
    "      contentShasums[filename] = checksum",
    "      log.verbose('content checksum', filename, checksum)",
    "    }),",
    "    tarballStream",
    "  )",
    "])"
  ].map((line) => indent + line).join("\n");
}

function patchNodeGypInstallFile(filePath) {
  if (!fs.existsSync(filePath)) {
    throw new Error("node-gyp install.js was not found: " + filePath);
  }
  let source = fs.readFileSync(filePath, "utf8");
  if (source.includes(PATCH_MARKER)) return false;

  // node-gyp 13.2+ already uses tar's input iterator API and drains the
  // checksum stream explicitly. Do not rewrite this upstream-compatible path.
  if (source.includes("input: source.iterator({ destroyOnReturn: false })")
    && source.includes("await finished(source.resume())")) {
    return false;
  }

  if (!source.includes(IMPORT_OLD)) {
    throw new Error("Unsupported node-gyp stream import; refusing an unsafe partial patch");
  }

  const pipelinePattern = /^([ \t]*)await pipeline\(\s*res\.body,[\s\S]*?tar\.extract\(\{[\s\S]*?\}\)\s*\n\1\)/m;
  const match = source.match(pipelinePattern);
  if (!match || !match[0].includes("new ShaSum") || !match[0].includes("tar.extract({")) {
    throw new Error("Unsupported node-gyp download pipeline; refusing an unsafe partial patch");
  }

  const indent = match[1];
  source = source.replace(IMPORT_OLD, IMPORT_NEW);
  source = source.replace(pipelinePattern, buildTarV8Pipeline(indent));
  fs.writeFileSync(filePath, source, "utf8");
  return true;
}

if (require.main === module) {
  const installFile = path.join(__dirname, "..", "node_modules", "node-gyp", "lib", "install.js");
  const changed = patchNodeGypInstallFile(installFile);
  process.stdout.write(changed
    ? "Applied tar v8 stream compatibility patch to node-gyp.\n"
    : "node-gyp tar v8 compatibility patch is already applied.\n");
}

module.exports = { patchNodeGypInstallFile };
