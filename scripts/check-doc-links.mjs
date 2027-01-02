import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ARCHIVE_INDEXES = new Set([
  "docs/upstream/INDEX.md",
  "docs/upstream/MIRROR_INDEX.md",
  "docs/upstream/ARCHIVE_REFERENCE_GAPS_2026-12-31.md",
]);
const DOC_EXTENSIONS = new Set([".md", ".mdx", ".rst", ".txt"]);

function walkMarkdown(root, directory, output = []) {
  if (!fs.existsSync(directory)) return output;
  for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
    const absolute = path.join(directory, entry.name);
    const relative = path.relative(root, absolute).split(path.sep).join("/");
    if (entry.isSymbolicLink()) continue;
    if (entry.isDirectory()) {
      if (relative === "docs/upstream/mirror" || relative.startsWith("docs/upstream/mirror/")) continue;
      walkMarkdown(root, absolute, output);
    } else if (entry.isFile() && DOC_EXTENSIONS.has(path.extname(entry.name).toLowerCase())) {
      if (relative.startsWith("docs/upstream/") && !ARCHIVE_INDEXES.has(relative)) continue;
      output.push(relative);
    }
  }
  return output;
}

function markdownLinkTargets(content) {
  const targets = [];
  let inFence = false;
  let fenceMarker = "";
  for (const originalLine of content.split(/\r?\n/)) {
    const fence = originalLine.match(/^\s*(`{3,}|~{3,})/);
    if (fence) {
      const marker = fence[1][0];
      if (!inFence) {
        inFence = true;
        fenceMarker = marker;
      } else if (marker === fenceMarker) {
        inFence = false;
        fenceMarker = "";
      }
      continue;
    }
    if (inFence) continue;
    const line = originalLine.replace(/`+[^\`]*`+/g, "");
    const expression = /!?\[[^\]]+\]\((<[^>]+>|[^)\s]+)(?:\s+["'][^)]*["'])?\)/g;
    let match;
    while ((match = expression.exec(line)) !== null) {
      targets.push(match[1].replace(/^<|>$/g, ""));
    }
  }
  return targets;
}

function firstSymlinkComponent(root, target) {
  const relative = path.relative(root, target);
  let current = root;
  for (const part of relative.split(path.sep).filter(Boolean)) {
    current = path.join(current, part);
    try {
      if (fs.lstatSync(current).isSymbolicLink()) return current;
    } catch (error) {
      if (error?.code === "ENOENT" || error?.code === "ENOTDIR") return null;
      throw error;
    }
  }
  return null;
}

function resolveLocalTarget(root, sourceFile, rawTarget) {
  if (!rawTarget || /^(?:https?:|mailto:|tel:|data:|ftp:|\/\/)/i.test(rawTarget)) return null;
  if (rawTarget.startsWith("#")) return null;
  let decoded;
  try {
    decoded = decodeURIComponent(rawTarget);
  } catch {
    return { target: rawTarget, reason: "invalid percent-encoding" };
  }
  const withoutQueryOrFragment = decoded.split("#", 1)[0].split("?", 1)[0];
  if (!withoutQueryOrFragment) return null;
  const absolute = withoutQueryOrFragment.startsWith("/")
    ? path.resolve(root, "." + withoutQueryOrFragment)
    : path.resolve(root, path.dirname(sourceFile), withoutQueryOrFragment);
  const relative = path.relative(root, absolute);
  if (relative.startsWith("..") || path.isAbsolute(relative)) {
    return { target: rawTarget, reason: "target escapes repository root" };
  }
  if (firstSymlinkComponent(root, absolute)) {
    return { target: rawTarget, reason: "target traverses a symbolic link" };
  }
  if (fs.existsSync(absolute)) {
    if (fs.statSync(absolute).isDirectory()) {
      const candidates = ["README.md", "index.md", "INDEX.md"].map(name => path.join(absolute, name));
      for (const candidate of candidates) {
        if (firstSymlinkComponent(root, candidate)) {
          return { target: rawTarget, reason: "target traverses a symbolic link" };
        }
        if (fs.existsSync(candidate)) return null;
      }
      return { target: rawTarget, reason: "directory has no README/index document" };
    }
    return null;
  }
  return { target: rawTarget, reason: "target does not exist" };
}

export function validateCanonicalDocLinks(root) {
  const repositoryRoot = path.resolve(root);
  const files = [
    ...["README.md"].filter(name => fs.existsSync(path.join(repositoryRoot, name))),
    ...walkMarkdown(repositoryRoot, path.join(repositoryRoot, "apps")),
    ...walkMarkdown(repositoryRoot, path.join(repositoryRoot, "docs")),
  ];
  const broken = [];
  for (const file of [...new Set(files)].sort()) {
    const content = fs.readFileSync(path.join(repositoryRoot, file), "utf8");
    for (const rawTarget of markdownLinkTargets(content)) {
      const result = resolveLocalTarget(repositoryRoot, file, rawTarget);
      if (result) broken.push({ file, ...result });
    }
  }
  return { files: [...new Set(files)].sort(), broken };
}

const invokedPath = process.argv[1] ? path.resolve(process.argv[1]) : "";
if (invokedPath === fileURLToPath(import.meta.url)) {
  const result = validateCanonicalDocLinks(process.cwd());
  if (result.broken.length) {
    for (const item of result.broken) {
      process.stderr.write(`BROKEN ${item.file}: ${item.target} (${item.reason})\n`);
    }
    process.stderr.write(`Checked ${result.files.length} canonical documentation files; found ${result.broken.length} broken local links.\n`);
    process.exitCode = 1;
  } else {
    process.stdout.write(`Validated local Markdown links in ${result.files.length} canonical documentation files. Historical upstream snapshots are tracked separately in docs/upstream/ARCHIVE_REFERENCE_GAPS_2026-12-31.md.\n`);
  }
}
