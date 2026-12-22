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

function patchNodeGypInstallFile(filePath) {
  if (!fs.existsSync(filePath)) {
    throw new Error(`node-gyp install.js was not found: ${filePath}`);
  }
  let source = fs.readFileSync(filePath, "utf8");
  if (source.includes("tar v8 consumes input streams via its options object")) return false;
  if (!source.includes(IMPORT_OLD) || !source.includes(PIPELINE_OLD)) {
    throw new Error("Unsupported node-gyp install.js layout; refusing an unsafe partial patch");
  }
  source = source.replace(IMPORT_OLD, IMPORT_NEW).replace(PIPELINE_OLD, PIPELINE_NEW);
  fs.writeFileSync(filePath, source, "utf8");
  return true;
}

function isAtLeastVersion(actual, minimum) {
  const parse = (value) => {
    const match = typeof value === "string" && value.match(/^(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?/);
    return match ? {
      parts: match.slice(1, 4).map(Number),
      prerelease: match[4] || null,
    } : null;
  };
  const left = parse(actual);
  const right = parse(minimum);
  if (!left || !right) return false;
  for (let index = 0; index < 3; index += 1) {
    if (left.parts[index] !== right.parts[index]) return left.parts[index] > right.parts[index];
  }
  return left.prerelease === null || right.prerelease !== null;
}

function patchInstalledNodeGyp(nodeModulesDirectory) {
  const nodeGypDirectory = path.join(nodeModulesDirectory, "node-gyp");
  const nestedTarDirectory = path.join(nodeGypDirectory, "node_modules", "tar");
  const rootTarDirectory = path.join(nodeModulesDirectory, "tar");
  const tarDirectory = fs.existsSync(path.join(nestedTarDirectory, "package.json"))
    ? nestedTarDirectory
    : rootTarDirectory;
  const nodeGypPackage = JSON.parse(fs.readFileSync(path.join(nodeGypDirectory, "package.json"), "utf8"));
  const tarPackage = JSON.parse(fs.readFileSync(path.join(tarDirectory, "package.json"), "utf8"));
  const tarMajor = Number(String(tarPackage.version).split(".")[0]);
  if (!Number.isInteger(tarMajor) || tarMajor < 1) {
    throw new Error("Installed tar version is invalid; refusing an unsafe compatibility decision");
  }
  if (tarMajor < 8) return false;

  // node-gyp 13.2.0 includes the upstream tar v8 input-stream compatibility
  // fix. Do not apply the older local patch to its changed install.js layout.
  if (isAtLeastVersion(nodeGypPackage.version, "13.2.0")) return false;

  const installFile = path.join(nodeGypDirectory, "lib", "install.js");
  return patchNodeGypInstallFile(installFile);
}

if (require.main === module) {
  const nodeModulesDirectory = path.join(__dirname, "..", "node_modules");
  const changed = patchInstalledNodeGyp(nodeModulesDirectory);
  process.stdout.write(changed
    ? "Applied tar v8 stream compatibility patch to legacy node-gyp.\n"
    : "Installed node-gyp already supports its resolved tar version; no patch needed.\n");
}

module.exports = { patchNodeGypInstallFile, patchInstalledNodeGyp, isAtLeastVersion };
