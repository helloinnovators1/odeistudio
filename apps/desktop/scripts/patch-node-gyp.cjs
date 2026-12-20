"use strict";

const fs = require("node:fs");
const path = require("node:path");

const IMPORT_OLD = "const { Transform, promises: { pipeline } } = require('stream')";
const IMPORT_OLD_WITH_FINISHED = "const { Transform, promises: { finished, pipeline } } = require('stream')";
const IMPORT_NEW = "const { Transform, PassThrough, promises: { pipeline } } = require('stream')";
const IMPORT_NEW_WITH_FINISHED = "const { Transform, PassThrough, promises: { finished, pipeline } } = require('stream')";
const PIPELINE_OLD = `            await pipeline(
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
const PIPELINE_NEW = `            // tar v8 consumes input streams via its options object rather than
            // exposing the legacy Node.js writable extraction stream.
            const tarballStream = new PassThrough()
            const extraction = tar.extract({
              input: tarballStream,
              strip: 1,
              cwd: tarExtractDir,
              filter: isValid,
              onwarn
            })
            await Promise.all([
              extraction,
              pipeline(
                res.body,
                // content checksum
                new ShaSum((_, checksum) => {
                  const filename = path.basename(release.tarballUrl).trim()
                  contentShasums[filename] = checksum
                  log.verbose('content checksum', filename, checksum)
                }),
                tarballStream
              )
            ])`;

function patchNodeGypInstallFile(filePath) {
  if (!fs.existsSync(filePath)) {
    throw new Error(`node-gyp install.js was not found: ${filePath}`);
  }
  let source = fs.readFileSync(filePath, "utf8");

  // node-gyp 13.2+ already uses tar v8's iterator-based input API. Do not
  // rewrite upstream code that has already adopted the compatible interface.
  if (source.includes("input:") && source.includes("source.iterator(")) {
    return false;
  }

  // Keep the older compatibility patch for node-gyp releases that still pipe
  // directly into tar.extract() as a writable stream.
  if (source.includes("tar v8 consumes input streams via its options object")) return false;
  const importPair = source.includes(IMPORT_OLD_WITH_FINISHED)
    ? [IMPORT_OLD_WITH_FINISHED, IMPORT_NEW_WITH_FINISHED]
    : [IMPORT_OLD, IMPORT_NEW];
  if (!source.includes(importPair[0]) || !source.includes(PIPELINE_OLD)) {
    const packagePath = path.join(path.dirname(filePath), "..", "package.json");
    let nodeGypVersion = "unknown";
    try {
      const packageJson = require(path.join(path.dirname(filePath), "..", "node_modules", "node-gyp", "package.json"));
      nodeGypVersion = packageJson.version || nodeGypVersion;
    } catch {
      // Preserve the original safe failure if package metadata cannot be read.
    }
    const relevantLines = source.split(/\\r?\\n/).filter((line) =>
      /tar\\.extract|input:|iterator\\(|await pipeline|promises:/.test(line)
    ).slice(0, 24);
    throw new Error(
      `Unsupported node-gyp ${nodeGypVersion} install.js layout; refusing an unsafe partial patch.\\n` +
      `Relevant upstream lines:\\n${relevantLines.join("\\n")}`
    );
  }
  source = source.replace(importPair[0], importPair[1]).replace(PIPELINE_OLD, PIPELINE_NEW);
  fs.writeFileSync(filePath, source, "utf8");
  return true;
}

if (require.main === module) {
  const installFile = path.join(__dirname, "..", "node_modules", "node-gyp", "lib", "install.js");
  const changed = patchNodeGypInstallFile(installFile);
  process.stdout.write(changed
    ? "Applied tar v8 stream compatibility patch to node-gyp.\n"
    : "node-gyp already uses a tar v8-compatible extraction API.\n");
}

module.exports = { patchNodeGypInstallFile };
