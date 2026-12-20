"""Bounded Python AST extraction for an explicitly selected workspace file.

Only structural metadata is returned. Source text, comments, literals, and
secret values are never included in symbol records.
"""
from __future__ import annotations

import ast
from typing import Any

MAX_SOURCE_BYTES = 128 * 1024
MAX_SYMBOLS = 1_000
# CPython's tokenizer has a finite indentation-stack limit. Keep our advertised
# scope bound below that parser limit so valid deeply nested input is testable
# consistently on supported Python versions and platforms.
MAX_NESTING_DEPTH = 22
INDEX_VERSION = "python-ast-v1"


class WorkspaceSymbolError(ValueError):
    """The requested source cannot be safely parsed within configured bounds."""


class _SymbolVisitor(ast.NodeVisitor):
    def __init__(self) -> None:
        self.symbols: list[dict[str, Any]] = []
        self.scopes: list[str] = []
        self.truncated = False

    def _append(self, item: dict[str, Any]) -> bool:
        if len(self.symbols) >= MAX_SYMBOLS:
            self.truncated = True
            return False
        self.symbols.append(item)
        return True

    def _visit_scope(self, node: ast.AST, *, kind: str, name: str) -> None:
        parent = self.scopes[-1] if self.scopes else None
        depth = len(self.scopes)
        item: dict[str, Any] = {
            "kind": kind,
            "name": name,
            "parent": parent,
            "line": getattr(node, "lineno", 1),
            "end_line": getattr(node, "end_lineno", getattr(node, "lineno", 1)),
        }
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = node.args
            item["arguments"] = [
                arg.arg
                for arg in (
                    list(args.posonlyargs) + list(args.args)
                    + ([args.vararg] if args.vararg else [])
                    + list(args.kwonlyargs)
                    + ([args.kwarg] if args.kwarg else [])
                )
            ]
        if not self._append(item):
            return
        if depth + 1 >= MAX_NESTING_DEPTH:
            self.truncated = True
            return
        self.scopes.append(name)
        for child in node.body:
            self.visit(child)
        self.scopes.pop()

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._visit_scope(node, kind="class", name=node.name)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_scope(node, kind="function", name=node.name)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_scope(node, kind="async_function", name=node.name)

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            if not self._append({
                "kind": "import",
                "name": alias.asname or alias.name,
                "module": alias.name,
                "parent": self.scopes[-1] if self.scopes else None,
                "line": node.lineno,
                "end_line": node.end_lineno,
            }):
                return

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        module = node.module or ""
        for alias in node.names:
            if not self._append({
                "kind": "import_from",
                "name": alias.asname or alias.name,
                "module": module,
                "parent": self.scopes[-1] if self.scopes else None,
                "line": node.lineno,
                "end_line": node.end_lineno,
            }):
                return


def extract_python_symbols(source: str) -> dict[str, Any]:
    """Parse bounded UTF-8 source into structural symbols without returning source."""
    if not isinstance(source, str) or "\x00" in source:
        raise WorkspaceSymbolError("Python source must be non-NUL text")
    try:
        source_size = len(source.encode("utf-8", errors="strict"))
    except UnicodeEncodeError as exc:
        raise WorkspaceSymbolError("Python source must be valid UTF-8") from exc
    if source_size > MAX_SOURCE_BYTES:
        raise WorkspaceSymbolError("Python source exceeds the 128 KB symbol-index limit")

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return {
            "index_version": INDEX_VERSION,
            "symbols": [],
            "symbol_count": 0,
            "truncated": False,
            "parse_error": {"line": exc.lineno, "offset": exc.offset},
        }
    except RecursionError:
        # Parsing precedes AST traversal. Bound parser-stack exhaustion too,
        # rather than allowing deeply nested hostile input to escape the
        # companion's structured inspection response.
        return {
            "index_version": INDEX_VERSION,
            "symbols": [],
            "symbol_count": 0,
            "truncated": False,
            "parse_error": {
                "line": None, "offset": None, "kind": "parser_recursion_limit",
            },
        }

    visitor = _SymbolVisitor()
    try:
        visitor.visit(tree)
    except RecursionError:
        # AST traversal is recursive too: deeply nested expressions and
        # statement containers can exhaust Python recursion after parsing
        # succeeds. Keep hostile source inside the structured API contract.
        return {
            "index_version": INDEX_VERSION,
            "symbols": [],
            "symbol_count": 0,
            "truncated": False,
            "parse_error": {
                "line": None, "offset": None, "kind": "visitor_recursion_limit",
            },
        }
    return {
        "index_version": INDEX_VERSION,
        "symbols": visitor.symbols,
        "symbol_count": len(visitor.symbols),
        "truncated": visitor.truncated,
        "parse_error": None,
    }
