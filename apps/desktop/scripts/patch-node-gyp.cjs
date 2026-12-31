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

const NATIVE_TAR8_MARKER = "input: source.iterator({ destroyOnReturn: false })";

function patchNodeGypInstallFile(filePath) {
  if (!fs.existsSync(filePath)) {
    throw new Error(`node-gyp install.js was not found: ${filePath}`);
  }
  let source = fs.readFileSync(filePath, "utf8");
  const packageRoot = path.dirname(path.dirname(filePath));
  const nodeGypPackagePath = path.join(packageRoot, "package.json");
  if (fs.existsSync(nodeGypPackagePath)) {
    const nodeGypPackage = JSON.parse(fs.readFileSync(nodeGypPackagePath, "utf8"));
    const [nodeGypMajor, nodeGypMinor] = String(nodeGypPackage.version || "").split(".").map(Number);
    const tarEntry = require.resolve("tar", { paths: [packageRoot] });
    let tarDirectory = path.dirname(tarEntry);
    let tarPackage = null;
    for (let depth = 0; depth < 5; depth += 1) {
      const candidate = path.join(tarDirectory, "package.json");
      if (fs.existsSync(candidate)) {
        const metadata = JSON.parse(fs.readFileSync(candidate, "utf8"));
        if (metadata.name === "tar") {
          tarPackage = metadata;
          break;
        }
      }
      const parent = path.dirname(tarDirectory);
      if (parent === tarDirectory) break;
      tarDirectory = parent;
    }
    if (!tarPackage) throw new Error("Could not identify the installed tar package version");
    const tarMajor = Number(String(tarPackage.version || "").split(".")[0]);
    // node-gyp 13.2+ implements the tar v8 async-iterator API natively.
    // Do not rewrite an unknown upstream layout when the installed pair is compatible.
    if (Number.isFinite(nodeGypMajor) && Number.isFinite(nodeGypMinor)
        && (nodeGypMajor > 13 || (nodeGypMajor === 13 && nodeGypMinor >= 2))
        && tarMajor >= 8) return false;
  }
  if (
    source.includes("tar v8 consumes input streams via its options object") ||
    source.includes(NATIVE_TAR8_MARKER)
  ) return false;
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

module.exports = { patchNodeGypInstallFile };
