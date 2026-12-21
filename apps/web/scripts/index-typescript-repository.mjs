#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import process from "node:process";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { API } = require("typescript/unstable/sync");
const { ModuleKind, ScriptTarget, SyntaxKind, SymbolFlags } = require("typescript/unstable/ast");

const IGNORED = new Set([".git", ".hg", ".svn", "node_modules", "vendor", "dist", "build", "coverage", ".next", ".nuxt", ".turbo", ".venv", "venv", "__pycache__", ".pytest_cache", ".idea", ".vscode", ".ssh", ".aws", ".azure", ".kube"]);
const EXTENSIONS = new Set([".ts", ".tsx", ".mts", ".cts"]);
const MAX_FILES = 10_000, MAX_FILE_BYTES = 2 * 1024 * 1024, MAX_TOTAL_BYTES = 128 * 1024 * 1024, MAX_REFERENCES = 50_000;

function inside(root, candidate) {
  const rel = path.relative(root, candidate);
  return rel === "" || (rel !== ".." && !rel.startsWith(`..${path.sep}`) && !path.isAbsolute(rel));
}
function relative(root, file) { return path.relative(root, file).split(path.sep).join("/"); }
function collectSources(root) {
  const files = [];
  let totalBytes = 0;
  const visit = (directory) => {
    const entries = fs.readdirSync(directory, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name));
    for (const entry of entries) {
      if (entry.isSymbolicLink() || (entry.isDirectory() && IGNORED.has(entry.name.toLowerCase()))) continue;
      const absolute = path.join(directory, entry.name);
      if (!inside(root, absolute)) continue;
      if (entry.isDirectory()) { visit(absolute); continue; }
      if (!entry.isFile() || !EXTENSIONS.has(path.extname(entry.name)) || entry.name.endsWith(".d.ts")) continue;
      const info = fs.lstatSync(absolute);
      if (!info.isFile() || info.nlink !== 1 || info.size > MAX_FILE_BYTES) continue;
      totalBytes += info.size;
      if (totalBytes > MAX_TOTAL_BYTES) throw new Error("TypeScript repository index exceeds the total byte budget.");
      files.push(absolute);
      if (files.length > MAX_FILES) throw new Error("TypeScript repository index exceeds the file-count budget.");
    }
  };
  visit(root);
  return { files, totalBytes };
}
function declarationKind(node) {
  switch (node.kind) {
    case SyntaxKind.FunctionDeclaration: return "function";
    case SyntaxKind.MethodDeclaration: return "method";
    case SyntaxKind.ClassDeclaration: return "class";
    case SyntaxKind.InterfaceDeclaration: return "interface";
    case SyntaxKind.TypeAliasDeclaration: return "type";
    case SyntaxKind.EnumDeclaration: return "enum";
    case SyntaxKind.VariableDeclaration:
      return node.initializer && [SyntaxKind.ArrowFunction, SyntaxKind.FunctionExpression].includes(node.initializer.kind) ? "function" : null;
    default: return null;
  }
}
function declarationName(node) {
  const name = node.name;
  return name?.kind === SyntaxKind.Identifier ? name.text : null;
}

/** Offline TypeScript 7 compiler index; not an authorization boundary. */
export function indexTypescriptRepository(workspaceRoot) {
  const suppliedRoot = path.resolve(workspaceRoot);
  if (fs.lstatSync(suppliedRoot).isSymbolicLink()) throw new TypeError("Workspace root cannot be a symbolic link.");
  const root = fs.realpathSync(suppliedRoot);
  if (!fs.statSync(root).isDirectory()) throw new TypeError("Workspace root must be a directory.");
  const discovered = collectSources(root);
  const api = new API();
  let snapshot;
  let program;
  try {
    const compilerOptions = {
      allowJs: false, noEmit: true, skipLibCheck: true, strict: true,
      target: ScriptTarget.ES2022, module: ModuleKind.ESNext,
      moduleResolution: "bundler",
    };
    snapshot = api.createSnapshot({
      createPrograms: [{ rootFiles: discovered.files, compilerOptions }],
    });
    program = snapshot.operation.createdPrograms[0];
    if (!program) throw new Error("TypeScript compiler did not create an index program.");
    const checker = program.getProject().checker;
    // Only index files admitted by the bounded, symlink-aware discovery pass.
    // The compiler may load additional project-local dependency files; those are
    // needed for type checking but must never silently expand indexed scope.
    const discoveredSet = new Set(discovered.files.map((file) => path.resolve(file)));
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
        if (node.kind === SyntaxKind.ImportDeclaration && node.moduleSpecifier?.kind === SyntaxKind.StringLiteral) {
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
        if (node.kind === SyntaxKind.Identifier) {
          let symbol = checker.getSymbolAtLocation(node);
          if (symbol && (symbol.flags & SymbolFlags.Alias)) symbol = checker.getAliasedSymbol(symbol);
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
      const bytes = fs.readFileSync(file);
      return { path: relative(root, file), sha256: crypto.createHash("sha256").update(bytes).digest("hex"), size_bytes: bytes.length };
    }).sort((a, b) => a.path.localeCompare(b.path));
    const unique = (rows, key) => [...new Map(rows.map((row) => [key(row), row])).values()];
    return {
      schema_version: 1, indexer: "typescript-compiler-api-v7", compiler_version: "7.x",
      total_bytes: discovered.totalBytes, files,
      symbols: symbols.sort((a, b) => a.path.localeCompare(b.path) || a.start - b.start),
      imports: unique(imports, (row) => `${row.from}\0${row.to}\0${row.specifier}`).sort((a, b) => a.from.localeCompare(b.from) || a.to.localeCompare(b.to)),
      references: unique(references, (row) => `${row.from}\0${row.symbol_id}`).sort((a, b) => a.from.localeCompare(b.from) || a.symbol.localeCompare(b.symbol)),
      truncated: referencesTruncated,
    };
  } finally {
    program?.dispose();
    snapshot?.dispose();
    api.close();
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
