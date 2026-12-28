import { readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

export const REQUIRED_DOMPURIFY_VERSION = "3.5.2";
export const MONACO_DOMPURIFY_REEXPORT = "export { default } from 'dompurify';\n";

function parseStableVersion(value) {
  const match = typeof value === "string" && /^(\\d+)\\.(\\d+)\\.(\\d+)$/.exec(value);
  if (!match) {
    throw new Error(`Unsupported or non-stable DOMPurify version: ${String(value)}`);
  }
  return match.slice(1).map(Number);
}

export function isVersionAtLeast(version, minimum = REQUIRED_DOMPURIFY_VERSION) {
  const actual = parseStableVersion(version);
  const required = parseStableVersion(minimum);
  for (let index = 0; index < 3; index += 1) {
    if (actual[index] !== required[index]) return actual[index] > required[index];
  }
  return true;
}

export async function patchMonacoDomPurifyFile(vendorPath, installedVersion) {
  if (!isVersionAtLeast(installedVersion)) {
    throw new Error(`DOMPurify ${REQUIRED_DOMPURIFY_VERSION}+ is required; found ${String(installedVersion)}`);
  }

  const source = await readFile(vendorPath, "utf8");
  if (source === MONACO_DOMPURIFY_REEXPORT) return false;

  const versionMatch = source.match(/DOMPurify\\s+v?(\\d+\\.\\d+\\.\\d+)/i);
  if (!versionMatch) {
    throw new Error("Monaco's vendored DOMPurify version is unknown; refusing an unverified replacement");
  }
  if (isVersionAtLeast(versionMatch[1])) return false;

  await writeFile(vendorPath, MONACO_DOMPURIFY_REEXPORT, "utf8");
  const verified = await readFile(vendorPath, "utf8");
  if (verified !== MONACO_DOMPURIFY_REEXPORT) {
    throw new Error("Monaco DOMPurify replacement did not persist exactly");
  }
  return true;
}

async function findPackageVersion(entryPath, expectedName) {
  let directory = path.dirname(entryPath);
  while (true) {
    try {
      const packageJson = JSON.parse(await readFile(path.join(directory, "package.json"), "utf8"));
      if (packageJson.name === expectedName) return packageJson.version;
    } catch (error) {
      if (error && error.code !== "ENOENT" && !(error instanceof SyntaxError)) throw error;
    }
    const parent = path.dirname(directory);
    if (parent === directory) break;
    directory = parent;
  }
  throw new Error(`Could not locate package metadata for ${expectedName}`);
}

async function main() {
  const vendorPath = fileURLToPath(import.meta.resolve("monaco-editor/base/browser/dompurify/dompurify.js"));
  const dompurifyEntry = fileURLToPath(import.meta.resolve("dompurify"));
  const installedVersion = await findPackageVersion(dompurifyEntry, "dompurify");
  const changed = await patchMonacoDomPurifyFile(vendorPath, installedVersion);
  process.stdout.write(changed
    ? `Replaced Monaco's vendored DOMPurify with npm DOMPurify ${installedVersion}.\\n`
    : `Monaco already uses a verified DOMPurify ${installedVersion} module.\\n`);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  await main();
}
