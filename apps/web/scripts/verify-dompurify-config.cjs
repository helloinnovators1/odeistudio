"use strict";

// CVE-2026-155438 affects DOMPurify <= 3.5.1 when SAFE_FOR_TEMPLATES is
// enabled and declarative partial updates are supported. Keep this mode
// disabled in ODEI-owned browser code until a vendor-tagged fix is verified.
//
// Parse source with the already-required TypeScript compiler API so comments,
// strings, regex literals and computed object keys are handled as syntax,
// rather than approximated with a text search. This does not prove that a
// dependency or Monaco's emitted bundle is patched; those require inspection.
const fs = require("node:fs");
const path = require("node:path");
const typescriptModule = require("typescript");
// TypeScript 7 exposes its compiler namespace through the default export in
// CommonJS consumers. Keep compatibility with releases that expose it directly.
const ts = typescriptModule.ScriptTarget
  ? typescriptModule
  : typescriptModule.default;
if (!ts?.ScriptTarget || !ts?.createSourceFile || !ts?.forEachChild) {
  throw new Error("The installed TypeScript package does not expose the compiler API required by the DOMPurify guard.");
}

const extensions = new Set([".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"]);

function scriptKindForPath(fileName) {
  switch (path.extname(fileName).toLowerCase()) {
    case ".jsx":
      return ts.ScriptKind.JSX;
    case ".tsx":
      return ts.ScriptKind.TSX;
    case ".ts":
      return ts.ScriptKind.TS;
    default:
      return ts.ScriptKind.JS;
  }
}

function staticStringValue(expression) {
  const current = unwrapExpression(expression);
  if (ts.isStringLiteral(current) || ts.isNoSubstitutionTemplateLiteral(current)) {
    return current.text;
  }
  // Resolve simple compile-time concatenation so bracket writes and
  // reflection calls cannot evade the guard with split string literals.
  if (
    ts.isBinaryExpression(current) &&
    current.operatorToken.kind === ts.SyntaxKind.PlusToken
  ) {
    const left = staticStringValue(current.left);
    const right = staticStringValue(current.right);
    if (left !== undefined && right !== undefined) return left + right;
  }
  return undefined;
}

function propertyNameText(name) {
  if (ts.isIdentifier(name)) return name.text;
  if (ts.isStringLiteral(name) || ts.isNoSubstitutionTemplateLiteral(name)) {
    return name.text;
  }
  if (ts.isComputedPropertyName(name)) {
    return staticStringValue(name.expression);
  }
  return undefined;
}

function unwrapExpression(expression) {
  let current = expression;
  while (
    ts.isParenthesizedExpression(current) ||
    ts.isAsExpression(current) ||
    ts.isTypeAssertionExpression(current) ||
    ts.isSatisfiesExpression(current) ||
    ts.isNonNullExpression(current)
  ) {
    current = current.expression;
  }
  return current;
}

function enablesUnsafeTemplateMode(source, fileName = "inline.ts") {
  const sourceFile = ts.createSourceFile(
    fileName,
    source,
    ts.ScriptTarget.Latest,
    true,
    scriptKindForPath(fileName),
  );
  if (sourceFile.parseDiagnostics.length > 0) {
    throw new Error(`Cannot parse source for DOMPurify guard: ${fileName}`);
  }

  let unsafe = false;
  function visit(node) {
    if (unsafe) return;
    if (
      ts.isPropertyAssignment(node) &&
      propertyNameText(node.name) === "SAFE_FOR_TEMPLATES"
    ) {
      const initializer = unwrapExpression(node.initializer);
      if (initializer.kind !== ts.SyntaxKind.FalseKeyword) {
        unsafe = true;
        return;
      }
    }
    if (
      ts.isShorthandPropertyAssignment(node) &&
      node.name.text === "SAFE_FOR_TEMPLATES"
    ) {
      unsafe = true;
      return;
    }
    // Object-literal methods and getters also create a truthy/readable
    // SAFE_FOR_TEMPLATES property without a PropertyAssignment node.
    if (
      (ts.isMethodDeclaration(node) || ts.isGetAccessorDeclaration(node)) &&
      ts.isObjectLiteralExpression(node.parent) &&
      propertyNameText(node.name) === "SAFE_FOR_TEMPLATES"
    ) {
      unsafe = true;
      return;
    }
    // Also reject post-construction mutation, including bracket notation and
    // logical/bitwise assignment operators. Object-literal-only scanning
    // would miss: options.SAFE_FOR_TEMPLATES = true.
    if (
      ts.isBinaryExpression(node) &&
      node.operatorToken.kind >= ts.SyntaxKind.FirstAssignment &&
      node.operatorToken.kind <= ts.SyntaxKind.LastAssignment
    ) {
      const target = node.left;
      const propertyName =
        ts.isPropertyAccessExpression(target)
          ? target.name.text
          : ts.isElementAccessExpression(target) &&
              target.argumentExpression &&
              staticStringValue(target.argumentExpression) !== undefined
            ? staticStringValue(target.argumentExpression)
            : undefined;
      if (propertyName === "SAFE_FOR_TEMPLATES") {
        unsafe = true;
        return;
      }
    }
    // Increment/decrement are also writes and must not bypass the guard.
    if (ts.isPrefixUnaryExpression(node) || ts.isPostfixUnaryExpression(node)) {
      const operator = node.operator;
      if (
        (operator === ts.SyntaxKind.PlusPlusToken || operator === ts.SyntaxKind.MinusMinusToken) &&
        (ts.isPropertyAccessExpression(node.operand) || ts.isElementAccessExpression(node.operand))
      ) {
        const target = node.operand;
        const propertyName = ts.isPropertyAccessExpression(target)
          ? target.name.text
          : target.argumentExpression &&
              staticStringValue(target.argumentExpression) !== undefined
            ? staticStringValue(target.argumentExpression)
            : undefined;
        if (propertyName === "SAFE_FOR_TEMPLATES") {
          unsafe = true;
          return;
        }
      }
    }
    // Static-key reflection APIs can mutate a property without an assignment
    // expression (for example Object.defineProperty(options, "SAFE_FOR_TEMPLATES", ...)).
    if (
      ts.isCallExpression(node) &&
      (ts.isPropertyAccessExpression(node.expression) || ts.isElementAccessExpression(node.expression))
    ) {
      const callee = node.expression;
      const receiver = callee.expression.getText(sourceFile);
      const method = ts.isPropertyAccessExpression(callee)
        ? callee.name.text
        : callee.argumentExpression &&
            staticStringValue(callee.argumentExpression) !== undefined
          ? staticStringValue(callee.argumentExpression)
          : undefined;
      const isMutationApi =
        (receiver === "Object" && (method === "defineProperty" || method === "defineProperties" || method === "assign")) ||
        (receiver === "Reflect" && (method === "defineProperty" || method === "set"));
      const key = node.arguments[1];
      if (
        isMutationApi &&
        key &&
        staticStringValue(key) === "SAFE_FOR_TEMPLATES"
      ) {
        unsafe = true;
        return;
      }
      // Object.assign(target, { SAFE_FOR_TEMPLATES: ... }) and
      // Object.defineProperties(target, { SAFE_FOR_TEMPLATES: descriptor })
      // mutate the target without a direct assignment expression.
      if (
        receiver === "Object" &&
        (method === "assign" || method === "defineProperties") &&
        node.arguments.slice(1).some((argument) => {
          const candidate = unwrapExpression(argument);
          if (!ts.isObjectLiteralExpression(candidate)) return false;
          return candidate.properties.some((property) => {
            if (
              (ts.isPropertyAssignment(property) ||
                ts.isShorthandPropertyAssignment(property) ||
                ts.isMethodDeclaration(property) ||
                ts.isGetAccessorDeclaration(property)) &&
              propertyNameText(property.name) === "SAFE_FOR_TEMPLATES"
            ) {
              return true;
            }
            return false;
          });
        })
      ) {
        unsafe = true;
        return;
      }
    }
    ts.forEachChild(node, visit);
  }
  visit(sourceFile);
  return unsafe;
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
      if (!entry.isFile() || !extensions.has(path.extname(entry.name).toLowerCase())) continue;
      if (enablesUnsafeTemplateMode(fs.readFileSync(fullPath, "utf8"), fullPath)) {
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
        "Remove SAFE_FOR_TEMPLATES: true or shorthand configuration from: " +
        violations.join(", "),
    );
  }
  process.stdout.write(
    "DOMPurify configuration guard passed: ODEI web source does not enable SAFE_FOR_TEMPLATES.\n",
  );
}

module.exports = { enablesUnsafeTemplateMode, findUnsafeTemplateMode, propertyNameText };
