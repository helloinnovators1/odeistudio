import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { afterEach, describe, expect, it } from "vitest";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const indexerScript = fileURLToPath(new URL("./index-typescript-repository.mjs", import.meta.url));
function indexTypescriptRepository(root: string) {
  const result = spawnSync(process.execPath, [indexerScript, root], { encoding: "utf8", timeout: 30_000 });
  if (result.status !== 0) throw new Error(result.stderr || `Indexer exited with status ${result.status}`);
  return JSON.parse(result.stdout);
}

const temporaryRoots = [];
function workspace() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "odei-ts-index-"));
  temporaryRoots.push(root);
  return root;
}
afterEach(() => {
  for (const root of temporaryRoots.splice(0)) fs.rmSync(root, { recursive: true, force: true });
});

describe("indexTypescriptRepository", () => {
  it("extracts compiler-resolved imports, declarations and cross-file symbol references", () => {
    const root = workspace();
    fs.mkdirSync(path.join(root, "src"));
    fs.writeFileSync(path.join(root, "tsconfig.json"), JSON.stringify({
      compilerOptions: { strict: true, module: "ESNext", moduleResolution: "Bundler", target: "ES2022" },
      include: ["src/**/*.ts"],
    }));
    fs.writeFileSync(path.join(root, "src", "service.ts"), [
      "export interface Account { id: string }",
      "export function loadAccount(id: string): Account { return { id }; }",
    ].join("\n"));
    fs.writeFileSync(path.join(root, "src", "consumer.ts"), [
      'import { loadAccount } from "./service";',
      "export const current = () => loadAccount('acct-1');",
    ].join("\n"));

    const index = indexTypescriptRepository(root);
    expect(index.indexer).toBe("typescript-compiler-api-v6");
    expect(index.files.map((file) => file.path)).toEqual(["src/consumer.ts", "src/service.ts"]);
    expect(index.total_bytes).toBe(index.files.reduce((total, file) => total + file.size_bytes, 0));
    expect(index.files.every((file) => file.sha256.length === 64)).toBe(true);
    expect(index.symbols.map((symbol) => symbol.name)).toEqual(expect.arrayContaining([
      "Account", "loadAccount", "current",
    ]));
    expect(index.imports).toContainEqual({
      from: "src/consumer.ts", to: "src/service.ts", specifier: "./service",
    });
    expect(index.references).toContainEqual(expect.objectContaining({
      from: "src/consumer.ts", to: "src/service.ts", symbol: "loadAccount",
    }));
  });

  it("excludes generated folders and symbolic links and produces content hashes", () => {
    const root = workspace();
    fs.mkdirSync(path.join(root, "node_modules"), { recursive: true });
    fs.writeFileSync(path.join(root, "node_modules", "ignored.ts"), "export const secret = 1;");
    fs.writeFileSync(path.join(root, "visible.ts"), "export const visible = 1;");
    const outside = path.join(os.tmpdir(), `odei-outside-${process.pid}.ts`);
    fs.writeFileSync(outside, "export const outside = 1;");
    try {
      fs.symlinkSync(outside, path.join(root, "linked.ts"));
    } catch {
      fs.rmSync(outside, { force: true });
      return;
    }
    const index = indexTypescriptRepository(root);
    expect(index.files.map((file) => file.path)).toEqual(["visible.ts"]);
    expect(index.files[0].sha256).toMatch(/^[a-f0-9]{64}$/);
    fs.rmSync(outside, { force: true });
  });

  it("does not index compiler-loaded TypeScript files from ignored dependency directories", () => {
    const root = workspace();
    fs.mkdirSync(path.join(root, "node_modules", "fixture-package"), { recursive: true });
    fs.writeFileSync(path.join(root, "node_modules", "fixture-package", "index.ts"),
      "export function dependencyOnly() { return true; }");
    fs.writeFileSync(path.join(root, "consumer.ts"), [
      'import { dependencyOnly } from "./node_modules/fixture-package/index";',
      "export const result = dependencyOnly();",
    ].join("\n"));
    const index = indexTypescriptRepository(root);
    expect(index.files.map((file) => file.path)).toEqual(["consumer.ts"]);
    expect(index.symbols.map((symbol) => symbol.name)).not.toContain("dependencyOnly");
    expect(index.imports).toEqual([]);
    expect(index.references).toEqual([]);
  });

  it("fails closed when indexing budgets are exceeded", () => {
    const root = workspace();
    fs.writeFileSync(path.join(root, "large.ts"), "x".repeat(2 * 1024 * 1024 + 1));
    const index = indexTypescriptRepository(root);
    expect(index.files).toEqual([]);
  });

  it("rejects malformed UTF-8 instead of indexing replacement characters", () => {
    const root = workspace();
    fs.writeFileSync(path.join(root, "invalid.ts"), Buffer.from([0x65, 0x78, 0x70, 0x6f, 0x72, 0x74, 0x20, 0x63, 0x6f, 0x6e, 0x73, 0x74, 0x20, 0x78, 0x20, 0x3d, 0x20, 0xc3, 0x28]));
    expect(() => indexTypescriptRepository(root)).toThrow();
  });

  it("excludes hard-linked source files", () => {
    const root = workspace();
    const outside = path.join(os.tmpdir(), `odei-hardlink-${process.pid}-${Date.now()}.ts`);
    fs.writeFileSync(outside, "export const external = 1;");
    try {
      fs.linkSync(outside, path.join(root, "linked.ts"));
    } catch {
      fs.rmSync(outside, { force: true });
      return;
    }

    const index = indexTypescriptRepository(root);
    expect(index.files).toEqual([]);
    expect(index.symbols).toEqual([]);
    fs.rmSync(outside, { force: true });
  });


  it("rejects a symbolic-link workspace root before traversing it", () => {
    const parent = workspace();
    const target = path.join(parent, "actual-workspace");
    const linkedRoot = path.join(parent, "workspace-link");
    fs.mkdirSync(target);
    fs.writeFileSync(path.join(target, "main.ts"), "export const safe = true;");
    try {
      fs.symlinkSync(target, linkedRoot, "dir");
    } catch {
      // Some Windows runners do not grant symlink creation to the test process.
      return;
    }

    expect(() => indexTypescriptRepository(linkedRoot)).toThrow(
      /Workspace root cannot contain a symbolic link/,
    );
  });


  it("rejects a workspace reached through a symbolic-link parent directory", () => {
    const parent = workspace();
    const actualParent = path.join(parent, "actual-parent");
    const linkedParent = path.join(parent, "linked-parent");
    const actualRoot = path.join(actualParent, "project");
    fs.mkdirSync(actualRoot, { recursive: true });
    fs.writeFileSync(path.join(actualRoot, "main.ts"), "export const safe = true;");
    try {
      fs.symlinkSync(actualParent, linkedParent, "dir");
    } catch {
      // Some Windows runners do not grant symlink creation to the test process.
      return;
    }

    expect(() => indexTypescriptRepository(path.join(linkedParent, "project"))).toThrow(
      /Workspace root cannot contain a symbolic link/,
    );
  });

});
