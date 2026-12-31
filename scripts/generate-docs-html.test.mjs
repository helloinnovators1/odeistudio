import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const script = fileURLToPath(new URL("./generate-docs-html.mjs", import.meta.url));

function fixture() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "odei-public-docs-"));
  fs.mkdirSync(path.join(root, "docs", "public"), { recursive: true });
  fs.mkdirSync(path.join(root, "docs", "internal"), { recursive: true });
  fs.mkdirSync(path.join(root, "docs", "upstream", "mirror"), { recursive: true });
  fs.mkdirSync(path.join(root, "docs", "html", "internal"), { recursive: true });
  fs.writeFileSync(path.join(root, "docs", "public", "README.md"),
    "# Public docs\n\nSee [model providers](MODEL_PROVIDERS.md).\n");
  fs.writeFileSync(path.join(root, "docs", "public", "MODEL_PROVIDERS.md"),
    "# Model providers\n\nPublic guide.\n");
  fs.writeFileSync(path.join(root, "docs", "internal", "SECRET.md"), "# Internal secret\n");
  fs.writeFileSync(path.join(root, "docs", "upstream", "mirror", "PRIVATE.md"), "# Private mirror\n");
  fs.writeFileSync(path.join(root, "docs", "html", "internal", "STALE.html"), "stale generated page");
  fs.writeFileSync(path.join(root, "README.md"), "# Repository readme not in public docs allowlist\n");
  return root;
}

test("publishes only docs/public, removes stale output, and rewrites local Markdown links", (t) => {
  const root = fixture();
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));

  const result = spawnSync(process.execPath, [script, root], { encoding: "utf8" });
  assert.equal(result.status, 0, result.stderr);
  const summary = JSON.parse(result.stdout);
  assert.equal(summary.generated, 2);

  const output = path.join(root, "docs", "html");
  assert.ok(fs.existsSync(path.join(output, "public", "README.html")));
  assert.ok(fs.existsSync(path.join(output, "public", "MODEL_PROVIDERS.html")));
  assert.ok(!fs.existsSync(path.join(output, "internal", "SECRET.html")));
  assert.ok(!fs.existsSync(path.join(output, "upstream", "mirror", "PRIVATE.html")));
  assert.ok(!fs.existsSync(path.join(output, "internal", "STALE.html")));

  const html = fs.readFileSync(path.join(output, "public", "README.html"), "utf8");
  assert.match(html, /dompurify@3\.5\.2/);
  assert.match(html, /marked@18\.4\.5\/lib\/marked\.umd\.js/);
  assert.ok(!html.includes("https://cdn.jsdelivr.net/npm/marked/marked.min.js"));
  const encoded = html.match(/atob\("([^"]+)"\)/)?.[1];
  assert.ok(encoded, "generated page should contain its encoded Markdown source");
  assert.match(Buffer.from(encoded, "base64").toString("utf8"), /\]\(MODEL_PROVIDERS\.html\)/);
});

test("fails closed when a public document links outside docs/public", (t) => {
  const root = fixture();
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  fs.writeFileSync(path.join(root, "docs", "public", "README.md"),
    "# Public docs\n\n[Private](../../internal/SECRET.md)\n");

  const result = spawnSync(process.execPath, [script, root], { encoding: "utf8" });
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /Public documentation link escapes docs\/public/);
  assert.deepEqual(fs.readdirSync(path.join(root, "docs", "html")), []);
});

test("fails closed when a public document links to a missing public page", (t) => {
  const root = fixture();
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  fs.writeFileSync(path.join(root, "docs", "public", "README.md"),
    "# Public docs\n\n[Missing](MISSING.md)\n");

  const result = spawnSync(process.execPath, [script, root], { encoding: "utf8" });
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /Public documentation link target does not exist/);
  assert.deepEqual(fs.readdirSync(path.join(root, "docs", "html")), []);
});

test("fails closed and leaves no generated pages when a restricted path is inside docs/public", (t) => {
  const root = fixture();
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  fs.mkdirSync(path.join(root, "docs", "public", ".private-notes"), { recursive: true });
  fs.writeFileSync(path.join(root, "docs", "public", ".private-notes", "SECRET.md"), "# Do not publish\n");

  const result = spawnSync(process.execPath, [script, root], { encoding: "utf8" });
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /Restricted publication path rejected/);
  assert.deepEqual(fs.readdirSync(path.join(root, "docs", "html")), []);
});

test("public library discovers only generated public pages and links to public sources", () => {
  const libraryPath = path.resolve(path.dirname(script), "../docs/index.html");
  const library = fs.readFileSync(libraryPath, "utf8");
  assert.ok(library.includes('x.path.startsWith("docs/html/public/")'));
  assert.ok(!library.includes('x.path.startsWith("docs/html/")'));
  assert.ok(library.includes("dompurify@3.5.2"));
  assert.ok(library.includes("marked@18.4.5/lib/marked.umd.js"));
  assert.ok(library.includes('replace(/^docs\\/html\\/public\\//,"docs/public/")'));
  assert.ok(library.includes("/tree/'+BRANCH+'/docs/public"));
});

test("fails closed for symlinks inside the public source tree", (t) => {
  const root = fixture();
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  fs.symlinkSync(path.join(root, "docs", "internal"),
    path.join(root, "docs", "public", "linked-internal"), "dir");

  const result = spawnSync(process.execPath, [script, root], { encoding: "utf8" });
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /Symbolic links are not allowed in public documentation/);
  assert.deepEqual(fs.readdirSync(path.join(root, "docs", "html")), []);
});

test("rejects a symlinked docs parent before clearing generated output", (t) => {
  const root = fixture();
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const docs = path.join(root, "docs");
  const target = path.join(root, "docs-target");
  fs.renameSync(docs, target);
  try {
    fs.symlinkSync(target, docs, "dir");
  } catch (error) {
    if (["EPERM", "EACCES", "ENOTSUP", "EINVAL"].includes(error?.code)) {
      t.skip("directory symlinks are unavailable on this platform");
      return;
    }
    throw error;
  }

  const stale = path.join(target, "html", "internal", "STALE.html");
  const result = spawnSync(process.execPath, [script, root], { encoding: "utf8" });
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /Documentation root must be a real directory/);
  assert.equal(fs.readFileSync(stale, "utf8"), "stale generated page");
});

test("rejects a symlink as the public documentation root", (t) => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "odei-public-root-link-"));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  fs.mkdirSync(path.join(root, "docs", "internal"), { recursive: true });
  fs.symlinkSync(path.join(root, "docs", "internal"),
    path.join(root, "docs", "public"), "dir");

  const result = spawnSync(process.execPath, [script, root], { encoding: "utf8" });
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /must be a real directory/);
  assert.deepEqual(fs.readdirSync(path.join(root, "docs", "html")), []);
});
