"use strict";

// CVE-2026-155438 affects DOMPurify <= 3.5.1 when SAFE_FOR_TEMPLATES is
// enabled and declarative partial updates are supported. Keep this mode
// disabled in ODEI-owned browser code until a vendor-tagged fix is verified.
//
// This guard is deliberately narrow. It does not prove that a dependency or
// Monaco's shipped bundle is patched; those still require bundle inspection.
const fs = require("node:fs");
const path = require("node:path");

const forbidden = /\\bSAFE_FOR_TEMPLATES\\b/;
const extensions = new Set([".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"]);

function findUnsafeTemplateMode(sourceRoot) {
  if (!fs.existsSync(sourceRoot)) {
    throw new Error("Web source directory is missing; cannot verify DOMPurify configuration.");
  }
  const violations = [];
  function visit(directory) {
    for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
      const fullPath = path.join(directory, entry.name);
      if (entry.isDirectory()) {
        visit(fullPath);
        continue;
      }
      if (!entry.isFile() || !extensions.has(path.extname(entry.name))) continue;
      if (forbidden.test(fs.readFileSync(fullPath, "utf8"))) {
        violations.push(path.relative(sourceRoot, fullPath));
      }
    }
  }
  visit(sourceRoot);
  return violations.sort();
}

if (require.main === module) {
  const sourceRoot = path.resolve(__dirname, "..", "src");
  const violations = findUnsafeTemplateMode(sourceRoot);
  if (violations.length > 0) {
    throw new Error(
      "Unsafe DOMPurify template mode is prohibited until a fixed release is verified. " +
        "Remove SAFE_FOR_TEMPLATES usage from: " +
        violations.join(", "),
    );
  }
  process.stdout.write(
    "DOMPurify configuration guard passed: ODEI web source does not enable SAFE_FOR_TEMPLATES.\\n",
  );
}

module.exports = { findUnsafeTemplateMode };
