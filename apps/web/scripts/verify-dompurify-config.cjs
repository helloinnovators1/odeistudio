"use strict";

// CVE-2026-155438 affects DOMPurify <= 3.5.1 when SAFE_FOR_TEMPLATES is
// enabled and declarative partial updates are supported. No fixed npm release
// was available when this guard was added. Keep the vulnerable mode disabled
// in ODEI-owned browser code until a vendor-tagged fix is verified.
//
// This is a narrow configuration guard, not a substitute for upgrading the
// dependency or inspecting Monaco's shipped bundle when a fixed release lands.
const fs = require("node:fs");
const path = require("node:path");

const sourceRoot = path.resolve(__dirname, "..", "src");
const forbidden = /\\bSAFE_FOR_TEMPLATES\\b/;
const extensions = new Set([".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"]);
const violations = [];

function visit(directory) {
  for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
    const fullPath = path.join(directory, entry.name);
    if (entry.isDirectory()) {
      visit(fullPath);
      continue;
    }
    if (!entry.isFile() || !extensions.has(path.extname(entry.name))) continue;
    const source = fs.readFileSync(fullPath, "utf8");
    if (forbidden.test(source)) {
      violations.push(path.relative(sourceRoot, fullPath));
    }
  }
}

if (!fs.existsSync(sourceRoot)) {
  throw new Error("Web source directory is missing; cannot verify DOMPurify configuration.");
}

visit(sourceRoot);
if (violations.length > 0) {
  throw new Error(
    "Unsafe DOMPurify template mode is prohibited until a fixed release is verified. " +
      "Remove SAFE_FOR_TEMPLATES usage from: " +
      violations.join(", "),
  );
}

process.stdout.write(
  "DOMPurify configuration guard passed: ODEI web source does not enable SAFE_FOR_TEMPLATES.\n",
);
