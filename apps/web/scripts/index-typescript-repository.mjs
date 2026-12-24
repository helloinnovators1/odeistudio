#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import process from "node:process";
import { fileURLToPath } from "node:url";
import ts from "typescript";

const IGNORED = new Set([".git", ".hg", ".svn", "node_modules", "vendor", "dist", "build", "coverage", ".next", ".nuxt", ".turbo", ".venv", "venv", "__pycache__", ".pytest_cache", ".idea", ".vscode", ".ssh", ".aws", ".azure", ".kube"]);
const EXTENSIONS = new Set([".ts", ".tsx", ".mts", ".cts"]);
const MAX_FILES = 10_000, MAX_ENTRIES = 20_000, MAX_FILE_BYTES = 2 * 1024 * 1024, MAX_TOTAL_BYTES = 128 * 1024 * 1024, MAX_REFERENCES = 50_000;

function inside(root, candidate) {
  const rel = path.relative(root, candidate);
  return rel === "" || (rel !== ".." && !rel.startsWith(`..${path.sep}`) && !path.isAbsolute(rel));
}
function relative(root, file) { return path.relative(root, file).split(path.sep).join("/"); }
function rejectLinkedPathComponents(candidate) {
  const parsed = path.parse(candidate);
  let current = parsed.root;
  for (const component of candidate.slice(parsed.root.length).split(path.sep).filter(Boolean)) {
    current = path.join(current, component);
    const info = fs.lstatSync(current);
    if (info.isSymbolicLink()) {
      throw new TypeError("Workspace root path cannot contain a symbolic link or junction.");
    }
  }
}
function collectSources(root) {
  const files = [];
  const pendingDirectories = [root];
  let totalBytes = 0;
  let examinedEntries = 0;

  // Enumerate incrementally and iteratively: readdirSync materializes an entire
  // directory before a budget can be checked, and recursive traversal can exhaust
  // the JS call stack on adversarially deep directory trees.
  while (pendingDirectories.length > 0) {
    const directory = pendingDirectories.pop();
    const entries = [];
    const handle = fs.opendirSync(directory);
    try {
      let entry;
      while ((entry = handle.readSync()) !== null) {
        examinedEntries += 1;
        if (examinedEntries > MAX_ENTRIES) {
          throw new Error("TypeScript repository index exceeds the directory-entry budget.");
        }
        entries.push(entry);
      }
    } finally {
      handle.closeSync();
    }

    entries.sort((a, b) => a.name.localeCompare(b.name));
    const childDirectories = [];
    for (const entry of entries) {
      if (entry.isSymbolicLink() || (entry.isDirectory() && IGNORED.has(entry.name.toLowerCase()))) continue;
      const absolute = path.join(directory, entry.name);
      if (!inside(root, absolute)) continue;
      if (entry.isDirectory()) {
        childDirectories.push(absolute);
        continue;
      }
      if (!entry.isFile() || !EXTENSIONS.has(path.extname(entry.name)) || entry.name.endsWith(".d.ts")) continue;
      const info = fs.lstatSync(absolute);
      if (!info.isFile() || info.nlink !== 1 || info.size > MAX_FILE_BYTES) continue;
      totalBytes += info.size;
      if (totalBytes > MAX_TOTAL_BYTES) throw new Error("TypeScript repository index exceeds the total byte budget.");
      files.push(absolute);
      if (files.length > MAX_FILES) throw new Error("TypeScript repository index exceeds the file-count budget.");
    }
    // Stack order preserves deterministic depth-first traversal.
    for (let index = childDirectories.length - 1; index >= 0; index -= 1) {
      pendingDirectories.push(childDirectories[index]);
    }
  }
  files.sort((a, b) => relative(root, a).localeCompare(relative(root, b)));
  return { files, totalBytes };
}
function readStableFile(root, file) {
  const canonical = fs.realpathSync(file);
  if (!inside(root, canonical)) throw new Error("TypeScript source escaped the workspace root.");
  const beforePath = fs.lstatSync(canonical);
  if (!beforePath.isFile() || beforePath.nlink !== 1 || beforePath.size > MAX_FILE_BYTES) {
    throw new Error("TypeScript source is linked, non-regular or oversized.");
  }
  const flags = fs.constants.O_RDONLY
    | (fs.constants.O_NOFOLLOW ?? 0)
    | (fs.constants.O_CLOEXEC ?? 0)
    | (fs.constants.O_NONBLOCK ?? 0);
  const descriptor = fs.openSync(canonical, flags);
  try {
    const before = fs.fstatSync(descriptor);
    if (!before.isFile() || before.nlink !== 1 || before.size > MAX_FILE_BYTES
      || before.dev !== beforePath.dev || before.ino !== beforePath.ino) {
      throw new Error("TypeScript source changed before it could be read safely.");
    }
    const chunks = [];
    let total = 0;
    while (total <= MAX_FILE_BYTES) {
      const buffer = Buffer.alloc(Math.min(65_536, MAX_FILE_BYTES + 1 - total));
      const count = fs.readSync(descriptor, buffer, 0, buffer.length, null);
      if (count === 0) break;
      chunks.push(buffer.subarray(0, count));
      total += count;
    }
    const after = fs.fstatSync(descriptor);
    if (total > MAX_FILE_BYTES || total !== before.size
      || before.dev !== after.dev || before.ino !== after.ino
      || before.size !== after.size || before.mtimeMs !== after.mtimeMs
      || before.ctimeMs !== after.ctimeMs) {
      throw new Error("TypeScript source changed while it was being read.");
    }
    return Buffer.concat(chunks);
  } finally {
    fs.closeSync(descriptor);
  }
}

function declarationKind(node) {
  switch (node.kind) {
    case ts.SyntaxKind.FunctionDeclaration: return "function";
    case ts.SyntaxKind.MethodDeclaration: return "method";
    case ts.SyntaxKind.ClassDeclaration: return "class";
    case ts.SyntaxKind.InterfaceDeclaration: return "interface";
    case ts.SyntaxKind.TypeAliasDeclaration: return "type";
    case ts.SyntaxKind.EnumDeclaration: return "enum";
    case ts.SyntaxKind.VariableDeclaration:
      return node.initializer && [ts.SyntaxKind.ArrowFunction, ts.SyntaxKind.FunctionExpression].includes(node.initializer.kind) ? "function" : null;
    default: return null;
  }
}
function declarationName(node) {
  const name = node.name;
  return name?.kind === ts.SyntaxKind.Identifier ? name.text : null;
}

/** Offline TypeScript 6 compiler index; not an authorization boundary. */
export function indexTypescriptRepository(workspaceRoot) {
  const suppliedRoot = path.resolve(workspaceRoot);
  // A final-component lstat is insufficient: an ancestor may be a symlink or
  // Windows junction, causing an apparently ordinary workspace to escape its
  // lexical path boundary. Reject every component before canonicalization.
  rejectLinkedPathComponents(suppliedRoot);
  const root = fs.realpathSync(suppliedRoot);
  if (!fs.statSync(root).isDirectory()) throw new TypeError("Workspace root must be a directory.");
  const discovered = collectSources(root);
  let program;
  try {
    const compilerOptions = {
      allowJs: false, noEmit: true, skipLibCheck: true, strict: true,
      target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ESNext,
      moduleResolution: ts.ModuleResolutionKind.Bundler,
    };
    // Override compiler reads for admitted workspace files so a path swapped to a
    // symlink, hard link or changing file after discovery is rejected at read time.
    const discoveredSet = new Set(discovered.files.map((file) => path.resolve(file)));
    // Hash the exact bytes supplied to the compiler. Re-reading files after
    // parsing could pair symbols from one version with a digest from another.
    const indexedBytes = new Map();
    const host = ts.createCompilerHost(compilerOptions);
    const originalGetSourceFile = host.getSourceFile.bind(host);
    host.getSourceFile = (fileName, languageVersionOrOptions, onError, shouldCreateNewSourceFile) => {
      const absolute = path.resolve(fileName);
      if (!discoveredSet.has(absolute)) {
        return originalGetSourceFile(fileName, languageVersionOrOptions, onError, shouldCreateNewSourceFile);
      }
      const bytes = readStableFile(root, absolute);
      indexedBytes.set(absolute, bytes);
      // Buffer.toString("utf8") silently replaces malformed byte sequences.
      // Reject them so the compiler never indexes replacement characters while
      // the persisted digest represents different source bytes.
      const text = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
      return ts.createSourceFile(
        fileName, text, languageVersionOrOptions, true,
      );
    };
    program = ts.createProgram(discovered.files, compilerOptions, host);
    const checker = program.getTypeChecker();
    // Compiler-loaded dependencies can support type resolution, but only admitted
    // workspace files are included in the resulting index.
    const sourceFiles = program.getSourceFiles().filter((file) => {
      const absolute = path.resolve(file.fileName);
      return discoveredSet.has(absolute);
    });
    const sourceSet = new Set(sourceFiles.map((file) => path.resolve(file.fileName)));
    const symbols = [], imports = [], references = [], declarationRecords = new Map(), symbolRecords = new Map();
    let referencesTruncated = false;

    for (const source of sourceFiles) {
      const from = relative(root, path.resolve(source.fileName));
      const visit = (node) => {
        const kind = declarationKind(node), name = kind ? declarationName(node) : null;
        if (kind && name) {
          const record = { id: `${from}#${kind}:${name}@${node.getStart(source)}`, name, kind, path: from, start: node.getStart(source), end: node.getEnd() };
          symbols.push(record);
          const declared = checker.getSymbolAtLocation(node.name);
          if (declared) {
            symbolRecords.set(declared, record);
            for (const declaration of declared.getDeclarations()) declarationRecords.set(declaration, record);
          }
        }
        if (node.kind === ts.SyntaxKind.ImportDeclaration && node.moduleSpecifier?.kind === ts.SyntaxKind.StringLiteral) {
          const specifier = node.moduleSpecifier.text;
          const moduleSymbol = checker.getSymbolAtLocation(node.moduleSpecifier);
          const targetDeclaration = moduleSymbol?.getDeclarations().find((declaration) => {
            const targetFile = path.resolve(declaration.getSourceFile().fileName);
            return sourceSet.has(targetFile) && targetFile !== path.resolve(source.fileName);
          });
          if (targetDeclaration) {
            const targetPath = relative(root, path.resolve(targetDeclaration.getSourceFile().fileName));
            imports.push({ from, to: targetPath, specifier });
          }
        }
        node.forEachChild(visit);
      };
      source.forEachChild(visit);
    }

    for (const source of sourceFiles) {
      const from = relative(root, path.resolve(source.fileName));
      const visit = (node) => {
        if (node.kind === ts.SyntaxKind.Identifier) {
          let symbol = checker.getSymbolAtLocation(node);
          if (symbol && (symbol.flags & ts.SymbolFlags.Alias)) symbol = checker.getAliasedSymbol(symbol);
          const declarations = symbol?.getDeclarations() ?? [];
          const target = declarations.map((declaration) => declarationRecords.get(declaration) ?? symbolRecords.get(symbol)).find(Boolean);
          if (target && target.path !== from) {
            if (references.length < MAX_REFERENCES) {
              references.push({ from, to: target.path, symbol: target.name, symbol_id: target.id });
            } else {
              referencesTruncated = true;
            }
          }
        }
        node.forEachChild(visit);
      };
      source.forEachChild(visit);
    }

    const files = discovered.files.map((file) => {
      const absolute = path.resolve(file);
      const bytes = indexedBytes.get(absolute);
      if (!bytes) throw new Error("A discovered TypeScript file was not captured by the compiler snapshot.");
      return { path: relative(root, file), sha256: crypto.createHash("sha256").update(bytes).digest("hex"), size_bytes: bytes.length };
    }).sort((a, b) => a.path.localeCompare(b.path));
    const indexedTotalBytes = files.reduce((total, file) => total + file.size_bytes, 0);
    const unique = (rows, key) => [...new Map(rows.map((row) => [key(row), row])).values()];
    return {
      schema_version: 1, indexer: "typescript-compiler-api-v6", compiler_version: ts.version,
      total_bytes: indexedTotalBytes, files,
      symbols: symbols.sort((a, b) => a.path.localeCompare(b.path) || a.start - b.start),
      imports: unique(imports, (row) => `${row.from}\0${row.to}\0${row.specifier}`).sort((a, b) => a.from.localeCompare(b.from) || a.to.localeCompare(b.to)),
      references: unique(references, (row) => `${row.from}\0${row.symbol_id}`).sort((a, b) => a.from.localeCompare(b.from) || a.symbol.localeCompare(b.symbol)),
      truncated: referencesTruncated,
    };
  } finally {
    // The TypeScript 6 compiler API does not expose disposable Program handles.
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    const root = path.resolve(process.argv[2] ?? process.cwd());
    process.stdout.write(`${JSON.stringify(indexTypescriptRepository(root), null, 2)}\n`);
  } catch (error) {
    process.stderr.write(`${error instanceof Error ? error.message : "TypeScript indexing failed."}\n`);
    process.exitCode = 1;
  }
}
