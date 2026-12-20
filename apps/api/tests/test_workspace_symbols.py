from __future__ import annotations

import pytest

from odei_api.services import workspace_symbols
from odei_api.services.workspace_symbols import (
    MAX_NESTING_DEPTH,
    MAX_SOURCE_BYTES,
    WorkspaceSymbolError,
    extract_python_symbols,
)


def test_extracts_module_class_function_and_import_symbols_with_parent_scopes():
    source = """import pathlib
from typing import Any

class Worker:
    def run(self, value, *, enabled=False):
        async def nested(item):
            return item
        return value
"""
    result = extract_python_symbols(source)
    symbols = result["symbols"]

    assert result["index_version"] == "python-ast-v1"
    assert result["parse_error"] is None
    assert [(item["kind"], item["name"], item["parent"]) for item in symbols] == [
        ("import", "pathlib", None),
        ("import_from", "Any", None),
        ("class", "Worker", None),
        ("function", "run", "Worker"),
        ("async_function", "nested", "run"),
    ]
    run = next(item for item in symbols if item["name"] == "run")
    assert run["arguments"] == ["self", "value", "enabled"]


def test_syntax_errors_return_location_without_echoing_source():
    source = 'SECRET_VALUE = "not-for-response"\ndef broken(:\n'
    result = extract_python_symbols(source)
    assert result["symbols"] == []
    assert result["parse_error"]["line"] == 2
    assert "not-for-response" not in repr(result)


def test_rejects_oversized_and_nul_source():
    with pytest.raises(WorkspaceSymbolError, match="128 KB"):
        extract_python_symbols("x" * (MAX_SOURCE_BYTES + 1))
    with pytest.raises(WorkspaceSymbolError, match="non-NUL"):
        extract_python_symbols("x\x00y")


def test_symbol_output_is_bounded_and_reports_truncation():
    source = "\n".join(f"def function_{index}(): pass" for index in range(1_050))
    result = extract_python_symbols(source)
    assert result["symbol_count"] == 1_000
    assert result["truncated"] is True


def test_nested_scope_depth_is_bounded_within_python_parser_limits():
    source = "".join(
        ("    " * depth) + f"class Level{depth}:\n"
        for depth in range(MAX_NESTING_DEPTH + 2)
    )
    # Keep the deepest suite inside CPython's indentation-stack limit.
    source += ("    " * (MAX_NESTING_DEPTH + 2)) + "pass\n"
    result = extract_python_symbols(source)
    assert result["parse_error"] is None
    assert result["symbol_count"] == MAX_NESTING_DEPTH
    assert result["truncated"] is True

def test_parser_recursion_exhaustion_returns_a_bounded_parse_error(monkeypatch):
    def exhausted(_source: str):
        raise RecursionError("parser recursion limit")

    monkeypatch.setattr(workspace_symbols.ast, "parse", exhausted)
    result = extract_python_symbols("x = 1")

    assert result["symbols"] == []
    assert result["symbol_count"] == 0
    assert result["truncated"] is False
    assert result["parse_error"] == {
        "line": None, "offset": None, "kind": "parser_recursion_limit",
    }


def test_ast_visitor_recursion_exhaustion_returns_a_bounded_error(monkeypatch):
    def exhausted(_self, _node):
        raise RecursionError("visitor recursion limit")

    monkeypatch.setattr(workspace_symbols._SymbolVisitor, "visit", exhausted)
    result = extract_python_symbols("x = 1")

    assert result["symbols"] == []
    assert result["symbol_count"] == 0
    assert result["truncated"] is False
    assert result["parse_error"] == {
        "line": None, "offset": None, "kind": "visitor_recursion_limit",
    }
