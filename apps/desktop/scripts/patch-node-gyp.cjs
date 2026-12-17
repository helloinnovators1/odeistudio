"use strict";

const fs = require("node:fs");
const path = require("node:path");

const IMPORT_PATTERN =
  /const\s+\{\s*Transform,\s*promises:\s*\{\s*pipeline\s*\}\s*\}\s*=\s*require\((['"])stream\1\)/;
const PIPELINE_PATTERN =
  /^(?<indent>[ \t]*)await pipeline\(\s*res\.body,\s*\/\/ content checksum\s*new ShaSum\(\(_, checksum\) => \{[\s\S]*?\}\),\s*tar\.extract\(\{\s*strip:\s*1,\s*cwd:\s*tarExtractDir,\s*filter:\s*isValid,\s*onwarn\s*\}\)\s*\)/m;
const PATCH_MARKER = "tar v8 consumes input streams via its options object";

function patchNodeGypInstallFile(filePath) {
  if (!fs.existsSync(filePath)) {
    throw new Error(`node-gyp install.js was not found: ${filePath}`);
  }

  let source = fs.readFileSync(filePath, "utf8");
  if (source.includes(PATCH_MARKER)) return false;

  const importMatch = source.match(IMPORT_PATTERN);
  if (!importMatch) {
    throw new Error(
      "Unsupported node-gyp stream import; refusing an unsafe partial patch",
    );
  }

  const pipelineMatch = source.match(PIPELINE_PATTERN);
  if (!pipelineMatch) {
    throw new Error(
      "Unsupported node-gyp download/extraction pipeline; refusing an unsafe partial patch",
    );
  }

  const indent = pipelineMatch.groups.indent;
  const nested = indent + "  ";
  const replacement = [
    `${indent}// ${PATCH_MARKER} rather than a writable extraction stream.`,
    `${indent}const tarballStream = new PassThrough()`,
    `${indent}const extraction = tar.extract({`,
    `${nested}input: tarballStream,`,
    `${nested}strip: 1,`,
    `${nested}cwd: tarExtractDir,`,
    `${nested}filter: isValid,`,
    `${nested}onwarn`,
    `${indent}})`,
    `${indent}await Promise.all([`,
    `${nested}extraction,`,
    `${nested}pipeline(`,
    `${nested}  res.body,`,
    `${nested}  // content checksum`,
    `${nested}  new ShaSum((_, checksum) => {`,
    `${nested}    const filename = path.basename(release.tarballUrl).trim()`,
    `${nested}    contentShasums[filename] = checksum`,
    `${nested}    log.verbose('content checksum', filename, checksum)`,
    `${nested}  }),`,
    `${nested}  tarballStream`,
    `${nested})`,
    `${indent}])`,
  ].join("\n");

  source = source.replace(importMatch[0], importMatch[0].replace(
    "Transform,",
    "Transform, PassThrough,",
  ));
  source = source.replace(PIPELINE_PATTERN, replacement);
  fs.writeFileSync(filePath, source, "utf8");
  return true;
}

if (require.main === module) {
  const installFile = path.join(
    __dirname,
    "..",
    "node_modules",
    "node-gyp",
    "lib",
    "install.js",
  );
  const changed = patchNodeGypInstallFile(installFile);
  process.stdout.write(
    changed
      ? "Applied guarded tar v8 compatibility patch to node-gyp.\n"
      : "node-gyp tar v8 compatibility patch is already applied.\n",
  );
}

module.exports = { patchNodeGypInstallFile };
