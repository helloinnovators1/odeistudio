"use strict";

const fs = require("node:fs");
const path = require("node:path");

const IMPORT_OLD = "const { Transform, promises: { pipeline } } = require('stream')";
const IMPORT_NEW = "const { Transform, PassThrough, promises: { pipeline } } = require('stream')";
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


function installedNodeGypVersion(filePath) {
  const packagePath = path.join(path.dirname(filePath), "..", "package.json");
  if (!fs.existsSync(packagePath)) return null;
  try {
    return JSON.parse(fs.readFileSync(packagePath, "utf8")).version || null;
  } catch {
    throw new Error("Unable to read installed node-gyp package metadata; refusing an unsafe patch");
  }
}

function isNativeTarV8NodeGyp(version) {
  const match = /^(\\d+)\\.(\\d+)\\.(\\d+)(?:[-+].*)?$/.exec(version);
  if (!match) return false;
  const [, major, minor] = match.map(Number);
  return major > 13 || (major === 13 && minor >= 2);
}

function patchNodeGypInstallFile(filePath) {
  if (!fs.existsSync(filePath)) {
    throw new Error(`node-gyp install.js was not found: ${filePath}`);
  }
  const version = installedNodeGypVersion(filePath);
  if (version && isNativeTarV8NodeGyp(version)) return false;
  let source = fs.readFileSync(filePath, "utf8");
  if (source.includes("tar v8 consumes input streams via its options object")) return false;
  if (!source.includes(IMPORT_OLD) || !source.includes(PIPELINE_OLD)) {
    throw new Error("Unsupported node-gyp install.js layout; refusing an unsafe partial patch");
  }
  source = source.replace(IMPORT_OLD, IMPORT_NEW).replace(PIPELINE_OLD, PIPELINE_NEW);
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

module.exports = { patchNodeGypInstallFile, isNativeTarV8NodeGyp };
