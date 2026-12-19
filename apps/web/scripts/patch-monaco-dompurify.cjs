"use strict";

const fs = require("node:fs");
const path = require("node:path");

const packageRoot = path.resolve(__dirname, "..");
const monacoSanitizer = path.join(
  packageRoot,
  "node_modules",
  "monaco-editor",
  "esm",
  "vs",
  "base",
  "browser",
  "dompurify",
  "dompurify.js",
);
const replacement = "export { default } from 'dompurify';\n";

if (!fs.existsSync(monacoSanitizer)) {
  throw new Error(
    "Expected Monaco ESM DOMPurify module was not found; refusing an unverified sanitizer patch.",
  );
}

const current = fs.readFileSync(monacoSanitizer, "utf8");
if (current === replacement) {
  process.stdout.write("Monaco ESM DOMPurify module already redirects to the locked package.\n");
} else {
  if (!current.includes("DOMPurify") && !current.includes("dompurify")) {
    throw new Error(
      "Monaco sanitizer module has an unexpected layout; refusing to replace it.",
    );
  }
  fs.writeFileSync(monacoSanitizer, replacement, "utf8");
  process.stdout.write(
    "Redirected Monaco ESM sanitizer to the locked top-level DOMPurify package.\n",
  );
}
