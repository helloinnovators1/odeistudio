"""Bounded symbol, reference, import and retrieval-chunk analysis for repository files."""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

_IDENTIFIER = re.compile(r"\b[A-Za-z_$][A-Za-z0-9_$]*\b")
_JS_DEFINITIONS = (
    ("function", re.compile(r"\b(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)")),
    ("class", re.compile(r"\b(?:export\s+)?class\s+([A-Za-z_$][\w$]*)")),
    ("variable", re.compile(r"\b(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)")),
)
_JS_IMPORT_SITES = re.compile(r"\bfrom\b|\bimport\b|\brequire\b")
_MAX_SYMBOLS_PER_FILE = 2_000
_MAX_REFERENCES_PER_FILE = 5_000
_MAX_IMPORTS_PER_FILE = 500
_MAX_TOTAL_SYMBOLS = 25_000
_MAX_TOTAL_REFERENCES = 50_000
_MAX_TOTAL_IMPORTS = 10_000
_MAX_CHUNK_CHARS = 3_000


@dataclass(frozen=True)
class FileAnalysis:
    symbols: tuple[dict[str, Any], ...]
    references: tuple[dict[str, Any], ...]
    imports: tuple[str, ...]
    chunks: tuple[dict[str, Any], ...]


def _python_analysis(path: str, content: str) -> tuple[list[dict], list[tuple[str, int]], list[str]]:
    try:
        tree = ast.parse(content, filename=path)
    except (SyntaxError, ValueError):
        return [], [], []

    symbols: list[dict] = []
    loaded: list[tuple[str, int]] = []
    imports: list[str] = []

    class Visitor(ast.NodeVisitor):
        def __init__(self):
            self.scope: list[str] = []

        def visit_FunctionDef(self, node: ast.FunctionDef):
            qualified = ".".join([*self.scope, node.name])
            symbols.append({
                "name": node.name, "qualified_name": qualified,
                "kind": "function", "line": node.lineno,
            })
            self.scope.append(node.name)
            self.generic_visit(node)
            self.scope.pop()

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
            qualified = ".".join([*self.scope, node.name])
            symbols.append({
                "name": node.name, "qualified_name": qualified,
                "kind": "function", "line": node.lineno,
            })
            self.scope.append(node.name)
            self.generic_visit(node)
            self.scope.pop()

        def visit_ClassDef(self, node: ast.ClassDef):
            qualified = ".".join([*self.scope, node.name])
            symbols.append({
                "name": node.name, "qualified_name": qualified,
                "kind": "class", "line": node.lineno,
            })
            self.scope.append(node.name)
            self.generic_visit(node)
            self.scope.pop()

        def visit_Import(self, node: ast.Import):
            for alias in node.names:
                imports.append(alias.name)

        def visit_ImportFrom(self, node: ast.ImportFrom):
            if node.module:
                imports.append("." * node.level + node.module)

        def visit_Name(self, node: ast.Name):
            if isinstance(node.ctx, ast.Load):
                loaded.append((node.id, node.lineno))
            self.generic_visit(node)

    visitor = Visitor()
    visitor.visit(tree)
    return symbols[:_MAX_SYMBOLS_PER_FILE], loaded[:_MAX_REFERENCES_PER_FILE], imports[:_MAX_IMPORTS_PER_FILE]


def _javascript_code_mask(content: str) -> str:
    """Mask comments and quoted text while preserving offsets and line numbers."""
    masked = list(content)
    state = "code"
    quote = ""
    escaped = False
    index = 0
    while index < len(content):
        char = content[index]
        following = content[index + 1] if index + 1 < len(content) else ""
        if state == "code":
            if char == "/" and following == "/":
                masked[index] = masked[index + 1] = " "
                state = "line_comment"
                index += 2
                continue
            if char == "/" and following == "*":
                masked[index] = masked[index + 1] = " "
                state = "block_comment"
                index += 2
                continue
            if char in {"'", '"', "`"}:
                quote = char
                masked[index] = " "
                state = "quoted"
                escaped = False
        elif state == "line_comment":
            if char == "\n":
                state = "code"
            else:
                masked[index] = " "
        elif state == "block_comment":
            if char == "*" and following == "/":
                masked[index] = masked[index + 1] = " "
                state = "code"
                index += 2
                continue
            if char != "\n":
                masked[index] = " "
        else:
            if char == "\n":
                # Keep line positions stable even in multiline strings/templates.
                masked[index] = "\n"
            else:
                masked[index] = " "
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                state = "code"
        index += 1
    return "".join(masked)


def _javascript_imports(content: str, code: str) -> list[str]:
    """Extract module specifiers only from code tokens, never comments or string prose."""
    imports: list[str] = []
    for match in _JS_IMPORT_SITES.finditer(code):
        index = match.end()
        while index < len(content) and content[index].isspace():
            index += 1
        token = match.group(0)
        if token == "require" or (
            token == "import" and (index >= len(content) or content[index] != "'")
            and (index >= len(content) or content[index] != '"')
        ):
            if index >= len(content) or content[index] != "(":
                # Static side-effect imports use: import "./module.js".
                if token != "import" or index >= len(content) or content[index] not in {"'", '"'}:
                    continue
            else:
                index += 1
                while index < len(content) and content[index].isspace():
                    index += 1
        if index >= len(content) or content[index] not in {"'", '"'}:
            continue
        quote = content[index]
        index += 1
        start = index
        escaped = False
        while index < len(content):
            char = content[index]
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                imports.append(content[start:index])
                break
            index += 1
    return list(dict.fromkeys(imports))[:_MAX_IMPORTS_PER_FILE]


def _javascript_analysis(content: str) -> tuple[list[dict], list[str]]:
    code = _javascript_code_mask(content)
    symbols: list[dict] = []
    for kind, pattern in _JS_DEFINITIONS:
        for match in pattern.finditer(code):
            symbols.append({
                "name": match.group(1),
                "qualified_name": match.group(1),
                "kind": kind,
                "line": code.count("\n", 0, match.start()) + 1,
            })
            if len(symbols) >= _MAX_SYMBOLS_PER_FILE:
                break
        if len(symbols) >= _MAX_SYMBOLS_PER_FILE:
            break
    return symbols, _javascript_imports(content, code)


def _chunks(content: str, *, max_chunks: int) -> tuple[dict[str, Any], ...]:
    """Build no more than max_chunks; callers request one overflow chunk to detect truncation."""
    if max_chunks <= 0:
        return ()
    chunks: list[dict[str, Any]] = []
    current: list[str] = []
    current_chars = 0
    start_line = 1
    for line_number, line in enumerate(content.splitlines(), start=1):
        if current and current_chars + len(line) + 1 > _MAX_CHUNK_CHARS:
            chunks.append({
                "chunk_index": len(chunks),
                "line_start": start_line,
                "text": "\\n".join(current),
            })
            if len(chunks) >= max_chunks:
                return tuple(chunks)
            current = []
            current_chars = 0
            start_line = line_number
        if len(line) > _MAX_CHUNK_CHARS:
            line = line[:_MAX_CHUNK_CHARS]
        current.append(line)
        current_chars += len(line) + 1
    if current and len(chunks) < max_chunks:
        chunks.append({
            "chunk_index": len(chunks),
            "line_start": start_line,
            "text": "\\n".join(current),
        })
    return tuple(chunks)


def analyze_repository(files: list[dict[str, Any]], *, max_chunks: int = 500) -> dict[str, Any]:
    """Analyze already-sanitized file records and create bounded cross-file references."""
    if not 1 <= max_chunks <= 2_000:
        raise ValueError("max_chunks must be between 1 and 2000")
    analyses: dict[str, dict[str, Any]] = {}
    global_names: set[str] = set()
    symbol_total = 0
    reference_candidates_total = 0
    reference_total = 0
    import_total = 0
    analysis_truncated = False
    for record in files:
        path, content = record.get("path"), record.get("content")
        if not isinstance(path, str) or not isinstance(content, str):
            continue
        suffix = PurePosixPath(path).suffix.casefold()
        if suffix == ".py":
            symbols, loaded, imports = _python_analysis(path, content)
        elif suffix in {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts"}:
            symbols, imports = _javascript_analysis(content)
            loaded = []
        else:
            symbols, imports, loaded = [], [], []
        symbol_remaining = max(0, _MAX_TOTAL_SYMBOLS - symbol_total)
        import_remaining = max(0, _MAX_TOTAL_IMPORTS - import_total)
        reference_remaining = max(0, _MAX_TOTAL_REFERENCES - reference_candidates_total)
        if len(symbols) > symbol_remaining or len(imports) > import_remaining or len(loaded) > reference_remaining:
            analysis_truncated = True
        symbols = symbols[:symbol_remaining]
        loaded = loaded[:reference_remaining]
        bounded_imports = list(dict.fromkeys(imports))[:import_remaining]
        symbol_total += len(symbols)
        reference_candidates_total += len(loaded)
        import_total += len(bounded_imports)
        for symbol in symbols:
            symbol["path"] = path
            global_names.add(symbol["name"])
        analyses[path] = {
            "symbols": symbols,
            "loaded": loaded,
            "imports": bounded_imports,
            "content": content,
        }

    all_symbols = [
        symbol
        for analysis in analyses.values()
        for symbol in analysis["symbols"]
    ]
    definition_lines = {
        (symbol["path"], symbol["line"], symbol["name"])
        for symbol in all_symbols
    }
    references_by_file: dict[str, list[dict[str, Any]]] = {}
    for path, analysis in analyses.items():
        content = analysis["content"]
        refs: list[dict[str, Any]] = []
        suffix = PurePosixPath(path).suffix.casefold()
        if suffix == ".py":
            candidates = analysis["loaded"]
        elif suffix in {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts"}:
            masked_lines = _javascript_code_mask(content).splitlines()
            candidates = (
                (match.group(0), line_number)
                for line_number, line in enumerate(masked_lines, start=1)
                for match in _IDENTIFIER.finditer(line)
            )
        else:
            # Unknown/document formats still contribute retrieval chunks, but
            # must not be treated as source code for symbol-reference edges.
            candidates = ()
        seen: set[tuple[str, int]] = set()
        for name, line_number in candidates:
            key = (name, line_number)
            if (
                name not in global_names
                or key in seen
                or (path, line_number, name) in definition_lines
            ):
                continue
            if len(refs) >= _MAX_REFERENCES_PER_FILE or reference_total >= _MAX_TOTAL_REFERENCES:
                analysis_truncated = True
                break
            seen.add(key)
            refs.append({"name": name, "path": path, "line": line_number})
            reference_total += 1
        references_by_file[path] = refs

    chunks: list[dict[str, Any]] = []
    chunk_limit_reached = False
    for path in sorted(analyses):
        remaining = max_chunks - len(chunks)
        # Retain at most one overflow chunk to determine whether the global
        # output limit was reached; never materialize every chunk in a large file.
        file_chunks = _chunks(analyses[path]["content"], max_chunks=remaining + 1)
        if len(file_chunks) > remaining:
            chunk_limit_reached = True
        chunks.extend({"path": path, **chunk} for chunk in file_chunks[:remaining])
        if chunk_limit_reached:
            break

    return {
        "symbols": all_symbols,
        "references": [
            reference
            for path in sorted(references_by_file)
            for reference in references_by_file[path]
        ],
        "imports": [
            {"path": path, "module": module}
            for path in sorted(analyses)
            for module in analyses[path]["imports"]
        ],
        "chunks": chunks,
        "chunk_limit_reached": chunk_limit_reached,
        "analysis_truncated": analysis_truncated,
    }
