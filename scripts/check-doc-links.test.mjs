import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import { validateCanonicalDocLinks } from "./check-doc-links.mjs";

function fixture(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "odei-doc-links-"));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  fs.mkdirSync(path.join(root, "docs", "upstream"), { recursive: true });
  fs.mkdirSync(path.join(root, "apps", "web"), { recursive: true });
  fs.writeFileSync(path.join(root, "docs", "guide.md"), "# Guide\n");
  fs.writeFileSync(path.join(root, "docs", "upstream", "INDEX.md"), "[Guide](../guide.md)\n");
  fs.writeFileSync(path.join(root, "docs", "upstream", "ARCHIVE_REFERENCE_GAPS_2026-12-31.md"), "# Archive gaps\n");
  return root;
}

test("accepts existing local links and ignores external URLs", t => {
  const root = fixture(t);
  fs.writeFileSync(path.join(root, "README.md"), "[Guide](docs/guide.md) [GitHub](https://github.com)\n");
  const result = validateCanonicalDocLinks(root);
  assert.deepEqual(result.broken, []);
});

test("reports missing local targets and repository traversal", t => {
  const root = fixture(t);
  fs.writeFileSync(path.join(root, "README.md"), "[Missing](docs/missing.md) [Escape](../outside.md)\n");
  const result = validateCanonicalDocLinks(root);
  assert.equal(result.broken.length, 2);
  assert.match(result.broken[0].reason, /does not exist|escapes/);
});

test("ignores links inside fenced code blocks", t => {
  const root = fixture(t);
  fs.writeFileSync(path.join(root, "README.md"), "Valid [Guide](docs/guide.md)\n\n```md\n[Fake](missing.md)\n```\n");
  const result = validateCanonicalDocLinks(root);
  assert.deepEqual(result.broken, []);
});

test("excludes uncurated upstream snapshots but validates archive indexes", t => {
  const root = fixture(t);
  fs.writeFileSync(path.join(root, "docs", "upstream", "old-source.md"), "[Missing](not-mirrored.md)\n");
  fs.writeFileSync(path.join(root, "docs", "upstream", "INDEX.md"), "[Gap register](ARCHIVE_REFERENCE_GAPS_2026-12-31.md)\n");
  const result = validateCanonicalDocLinks(root);
  assert.deepEqual(result.broken, []);
  assert.ok(result.files.includes("docs/upstream/INDEX.md"));
  assert.ok(!result.files.includes("docs/upstream/old-source.md"));
});

test("rejects local links that traverse file or directory symlinks", t => {
  const root = fixture(t);
  const outside = fs.mkdtempSync(path.join(os.tmpdir(), "odei-doc-links-outside-"));
  t.after(() => fs.rmSync(outside, { recursive: true, force: true }));
  fs.writeFileSync(path.join(outside, "secret.md"), "# Outside\n");
  try {
    fs.symlinkSync(path.join(outside, "secret.md"), path.join(root, "docs", "external.md"));
    fs.symlinkSync(outside, path.join(root, "docs", "external-dir"), "dir");
  } catch (error) {
    if (["EPERM", "EACCES", "ENOTSUP", "EINVAL"].includes(error?.code)) {
      t.skip("symlinks are unavailable on this platform");
      return;
    }
    throw error;
  }
  fs.writeFileSync(
    path.join(root, "docs", "guide.md"),
    "[External file](external.md) [External directory](external-dir/secret.md)\n",
  );
  const result = validateCanonicalDocLinks(root);
  assert.equal(result.broken.length, 2);
  assert.ok(result.broken.every(item => item.reason === "target traverses a symbolic link"));
});
