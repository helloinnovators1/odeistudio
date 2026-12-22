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

function isNativeTarV8CompatibleVersion(version) {
  const match = /^(\d+)\.(\d+)\.(\d+)(?:\+[0-9A-Za-z.-]+)?$/.exec(version);
  if (!match) return false;
  const [major, minor, patch] = match.slice(1).map(Number);
  return major > 13 || (major === 13 && (minor > 2 || (minor === 2 && patch >= 0)));
}

function hasNativeTarV8StreamSupport(source) {
  // node-gyp 13.2.0+ consumes the tarball through tar's async-iterable
  // input API and drains the remaining source for checksum verification.
  return source.includes("source.iterator({ destroyOnReturn: false })")
    && source.includes("finished(source.resume())")
    && /input:\s*source\.iterator\(/.test(source);
}

function patchNodeGypInstallFile(filePath) {
  if (!fs.existsSync(filePath)) {
    throw new Error(`node-gyp install.js was not found: ${filePath}`);
  }
  let source = fs.readFileSync(filePath, "utf8");
  if (source.includes("tar v8 consumes input streams via its options object")) return false;

  // node-gyp 13.2.0 upgraded its tar dependency to v8 and fixed download
  // draining after extraction. Do not apply the legacy patch to that layout.
  const version = installedNodeGypVersion(filePath);
  if (version && isNativeTarV8CompatibleVersion(version)) return false;
  if (hasNativeTarV8StreamSupport(source)) return false;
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

module.exports = {
  patchNodeGypInstallFile,
  hasNativeTarV8StreamSupport,
  isNativeTarV8CompatibleVersion,
};
