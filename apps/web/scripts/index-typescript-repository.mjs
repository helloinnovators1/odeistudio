#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import process from "node:process";
import ts from "typescript";

const IGNORED = new Set([
  ".git", ".hg", ".svn", "node_modules", "vendor", "dist", "build", "coverage",
  ".next", ".nuxt", ".turbo", ".venv", "venv", "__pycache__", ".pytest_cache",
  ".idea", ".vscode", ".ssh", ".aws", ".azure", ".kube",
]);
const SOURCE_EXTENSIONS = new Set([".ts", ".tsx", ".mts", ".cts"]);
const MAX_FILES = 10_000;
const MAX_FILE_BYTES = 2 * 1024 * 1024;
const MAX_TOTAL_BYTES = 128 * 1024 * 1024;
const MAX_REFERENCES = 50_000;

function inside(root, candidate) {
  const relative = path.relative(root, candidate);
  return relative === "" || (!relative.startsWith(`..${path.sep}`) && relative !== ".." && !path.isAbsolute(relative));
}

function collectSources(root) {
  const files = [];
  let totalBytes = 0;
  const visit = (directory) => {
    const entries = fs.readdirSync(directory, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name));
    for (const entry of entries) {
      if (entry.isSymbolicLink() || (entry.isDirectory() && IGNORED.has(entry.name.toLowerCase()))) continue;
      const absolute = path.join(directory, entry.name);
      if (!inside(root, absolute)) continue;
      if (entry.isDirectory()) {
        visit(absolute);
        continue;
      }
      if (!entry.isFile() || !SOURCE_EXTENSIONS.has(path.extname(entry.name))) continue;
      if (entry.name.endsWith(".d.ts")) continue;
      const stat = fs.statSync(absolute);
      if (stat.size > MAX_FILE_BYTES) continue;
      totalBytes += stat.size;
      if (totalBytes > MAX_TOTAL_BYTES) throw new Error("TypeScript repository index exceeds the total byte budget.");
      files.push(absolute);
      if (files.length > MAX_FILES) throw new Error("TypeScript repository index exceeds the file-count budget.");
    }
  };
  visit(root);
  return { files, totalBytes };
}

function relative(root, file) {
  return path.relative(root, file).split(path.sep).join("/");
}

function declarationKind(node) {
  if (ts.isFunctionDeclaration(node)) return "function";
  if (ts.isMethodDeclaration(node)) return "method";
  if (ts.isClassDeclaration(node)) return "class";
  if (ts.isInterfaceDeclaration(node)) return "interface";
  if (ts.isTypeAliasDeclaration(node)) return "type";
  if (ts.isEnumDeclaration(node)) return "enum";
  if (ts.isVariableDeclaration(node) && node.initializer &&
      (ts.isArrowFunction(node.initializer) || ts.isFunctionExpression(node.initializer))) return "function";
  return null;
}

function declarationName(node) {
  if (ts.isVariableDeclaration(node) && ts.isIdentifier(node.name)) return node.name.text;
  return node.name && ts.isIdentifier(node.name) ? node.name.text : null;
}

function isDeclarationIdentifier(node) {
  const parent = node.parent;
  return !!parent && (
    (("name" in parent) && parent.name === node) ||
    ts.isImportSpecifier(parent) || ts.isExportSpecifier(parent) ||
    ts.isPropertyAccessExpression(parent) && parent.name === node ||
    ts.isPropertyAssignment(parent) && parent.name === node
  );
}

/**
 * Build a bounded, deterministic TypeScript symbol/module index.
 * This is an offline analysis artifact, not an authorization boundary or a replacement
 * for the server's tenant-bound repository snapshot and provenance checks.
 */
export function indexTypescriptRepository(workspaceRoot, configPath = "tsconfig.json") {
  const root = fs.realpathSync(workspaceRoot);
  if (!fs.statSync(root).isDirectory()) throw new TypeError("Workspace root must be a directory.");
  const discovered = collectSources(root);
  const configFile = path.resolve(root, configPath);
  let options = {
    allowJs: false,
    noEmit: true,
    skipLibCheck: true,
    target: ts.ScriptTarget.Latest,
    module: ts.ModuleKind.ESNext,
    moduleResolution: ts.ModuleResolutionKind.Bundler,
    strict: true,
  };
  if (fs.existsSync(configFile)) {
    const read = ts.readConfigFile(configFile, ts.sys.readFile);
    if (read.error) throw new Error(ts.flattenDiagnosticMessageText(read.error.messageText, "\n"));
    const parsed = ts.parseJsonConfigFileContent(read.config, ts.sys, path.dirname(configFile));
    if (parsed.errors.length) throw new Error(parsed.errors.map((item) => ts.flattenDiagnosticMessageText(item.messageText, "\n")).join("\n"));
    options = { ...options, ...parsed.options, noEmit: true };
  }

  const program = ts.createProgram({ rootNames: discovered.files, options });
  const checker = program.getTypeChecker();
  const sourceFiles = program.getSourceFiles().filter((file) =>
    inside(root, path.resolve(file.fileName)) && SOURCE_EXTENSIONS.has(path.extname(file.fileName)) &&
    !file.fileName.endsWith(".d.ts")
  );
  const symbols = [];
  const symbolByDeclaration = new Map();
  const imports = [];
  const references = [];
  const sourceSet = new Set(sourceFiles.map((file) => path.resolve(file.fileName)));

  for (const source of sourceFiles) {
    const sourcePath = relative(root, path.resolve(source.fileName));
    const visit = (node) => {
      const kind = declarationKind(node);
      const name = kind ? declarationName(node) : null;
      if (kind && name) {
        const record = {
          id: `${sourcePath}#${kind}:${name}@${node.getStart(source)}`,
          name,
          kind,
          path: sourcePath,
          start: node.getStart(source),
          end: node.getEnd(),
        };
        symbols.push(record);
        const symbol = checker.getSymbolAtLocation(ts.isVariableDeclaration(node) ? node.name : node.name);
        if (symbol) symbolByDeclaration.set(symbol, record);
      }
      if (ts.isImportDeclaration(node) && ts.isStringLiteral(node.moduleSpecifier)) {
        const specifier = node.moduleSpecifier.text;
        const resolved = ts.resolveModuleName(specifier, source.fileName, options, ts.sys).resolvedModule?.resolvedFileName;
        const target = resolved ? path.resolve(resolved) : null;
        if (target && sourceSet.has(target) && inside(root, target)) {
          imports.push({ from: sourcePath, to: relative(root, target), specifier });
        }
      }
      ts.forEachChild(node, visit);
    };
    visit(source);
  }

  for (const source of sourceFiles) {
    const sourcePath = relative(root, path.resolve(source.fileName));
    const visit = (node) => {
      if (ts.isIdentifier(node) && !isDeclarationIdentifier(node)) {
        const symbol = checker.getSymbolAtLocation(node);
        const target = symbol && symbolByDeclaration.get(symbol);
        if (target && target.path !== sourcePath && references.length < MAX_REFERENCES) {
          references.push({ from: sourcePath, to: target.path, symbol: target.name, symbol_id: target.id });
        }
      }
      ts.forEachChild(node, visit);
    };
    visit(source);
  }

  const fileRecords = discovered.files.map((file) => {
    const bytes = fs.readFileSync(file);
    return { path: relative(root, file), sha256: crypto.createHash("sha256").update(bytes).digest("hex"), size_bytes: bytes.length };
  }).sort((a, b) => a.path.localeCompare(b.path));

  const unique = (rows, key) => [...new Map(rows.map((row) => [key(row), row])).values()];
  return {
    schema_version: 1,
    indexer: "typescript-compiler-api",
    compiler_version: ts.version,
    total_bytes: discovered.totalBytes,
    files: fileRecords,
    symbols: symbols.sort((a, b) => a.path.localeCompare(b.path) || a.start - b.start),
    imports: unique(imports, (row) => `${row.from}\0${row.to}\0${row.specifier}`).sort((a, b) => a.from.localeCompare(b.from) || a.to.localeCompare(b.to)),
    references: unique(references, (row) => `${row.from}\0${row.symbol_id}`).sort((a, b) => a.from.localeCompare(b.from) || a.symbol.localeCompare(b.symbol)),
    truncated: references.length >= MAX_REFERENCES,
  };
}

if (process.argv[1] && path.resolve(process.argv[1]) === path.resolve(new URL(import.meta.url).pathname)) {
  const root = path.resolve(process.argv[2] ?? process.cwd());
  const config = process.argv[3] ?? "tsconfig.json";
  try {
    process.stdout.write(`${JSON.stringify(indexTypescriptRepository(root, config), null, 2)}\n`);
  } catch (error) {
    process.stderr.write(`${error instanceof Error ? error.message : "TypeScript indexing failed."}\n`);
    process.exitCode = 1;
  }
}
