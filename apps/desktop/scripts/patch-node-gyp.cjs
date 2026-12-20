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

function hasNativeTarV8Support(version) {
  const match = /^(\\d+)\\.(\\d+)\\.(\\d+)/.exec(String(version));
  if (!match) return false;
  const major = Number(match[1]);
  const minor = Number(match[2]);
  const patch = Number(match[3]);
  return major > 13 || (major === 13 && (minor > 2 || (minor === 2 && patch >= 0)));
}

function installedNodeGypVersion(filePath) {
  const packagePath = path.join(path.dirname(filePath), "..", "package.json");
  if (!fs.existsSync(packagePath)) return null;
  try {
    return JSON.parse(fs.readFileSync(packagePath, "utf8")).version || null;
  } catch {
    throw new Error("Unable to read installed node-gyp package metadata; refusing an unsafe patch");
  }
}

function patchNodeGypInstallFile(filePath) {
  if (!fs.existsSync(filePath)) {
    throw new Error(`node-gyp install.js was not found: ${filePath}`);
  }
  const version = installedNodeGypVersion(filePath);
  // node-gyp 13.2.0+ uses tar's async-iterable API and supports tar v8 natively.
  // Prefer the package version contract to brittle source-layout matching.
  if (version && hasNativeTarV8Support(version)) return false;

  let source = fs.readFileSync(filePath, "utf8");
  if (source.includes("tar v8 consumes input streams via its options object")) return false;

  if (
    source.includes("source.iterator({ destroyOnReturn: false })") &&
    source.includes("finished(source.resume())")
  ) {
    return false;
  }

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
    ? "Applied tar v8 stream compatibility patch to node-gyp.\\n"
    : "node-gyp tar v8 compatibility is already satisfied.\\n");
}

module.exports = { patchNodeGypInstallFile, hasNativeTarV8Support };
