"use strict";

// CVE-2026-155438 affects DOMPurify <= 3.5.1 when SAFE_FOR_TEMPLATES is
// enabled and declarative partial updates are supported. Keep this mode
// disabled in ODEI-owned browser code until a vendor-tagged fix is verified.
//
// This source guard detects executable object-property settings, not mentions
// in comments/strings or an explicit false setting. It does not prove that a
// dependency or Monaco's shipped bundle is patched; those require inspection.
const fs = require("node:fs");
const path = require("node:path");

const extensions = new Set([".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"]);

// Remove comments and quoted/template text before checking executable syntax.
// Preserve line breaks so diagnostics remain stable. Template expressions are
// intentionally ignored; DOMPurify options should be ordinary object literals.
function maskCommentsAndStrings(source) {
  let output = "";
  let state = "code";
  for (let i = 0; i < source.length; i += 1) {
    const char = source[i];
    const next = source[i + 1];
    if (state === "code") {
      if (char === "/" && next === "/") {
        output += "  ";
        i += 1;
        state = "line-comment";
      } else if (char === "/" && next === "*") {
        output += "  ";
        i += 1;
        state = "block-comment";
      } else if (char === "'" || char === '"' || char === String.fromCharCode(96)) {
        output += " ";
        state = char === "'" ? "single-string" : char === '"' ? "double-string" : "template";
      } else {
        output += char;
      }
      continue;
    }
    if (state === "line-comment") {
      if (char === "\n") {
        output += "\n";
        state = "code";
      } else output += " ";
      continue;
    }
    if (state === "block-comment") {
      if (char === "*" && next === "/") {
        output += "  ";
        i += 1;
        state = "code";
      } else output += char === "\n" ? "\n" : " ";
      continue;
    }
    const delimiter = state === "single-string" ? "'" : state === "double-string" ? '"' : String.fromCharCode(96);
    if (char === "\\") {
      output += "  ";
      i += 1;
    } else if (char === delimiter) {
      output += " ";
      state = "code";
    } else output += char === "\n" ? "\n" : " ";
  }
  return output;
}

function enablesUnsafeTemplateMode(source) {
  const executable = maskCommentsAndStrings(source);
  return /\bSAFE_FOR_TEMPLATES\s*:(?!\s*false\b)/.test(executable);
}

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
      if (enablesUnsafeTemplateMode(fs.readFileSync(fullPath, "utf8"))) {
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
        "Remove SAFE_FOR_TEMPLATES: true from: " +
        violations.join(", "),
    );
  }
  process.stdout.write(
    "DOMPurify configuration guard passed: ODEI web source does not enable SAFE_FOR_TEMPLATES.\n",
  );
}

module.exports = { findUnsafeTemplateMode, enablesUnsafeTemplateMode, maskCommentsAndStrings };
