# Bounded Python workspace symbol inspection

ODEI's local companion exposes a paired-session-protected endpoint for extracting structural metadata from one file in an explicitly selected workspace:

`GET /v1/workspaces/{workspace_id}/symbols?path=src/module.py`

The request requires the same exact configured browser origin and short-lived companion bearer session as other workspace inspection APIs. The path is relative to the retained native workspace handle; clients cannot select an arbitrary host path.

## Response contract

The response contains:

- workspace ID and relative file path;
- SHA-256 of the exact source snapshot inspected;
- index version (`python-ast-v1`);
- bounded symbols for classes, functions, async functions and imports;
- parent-scope names and source line ranges;
- argument names for functions;
- a truncation indicator and syntax-error line/offset, where applicable.

It does not return source text, comments, literal values, decorator expressions, or environment variables. The parser is limited to 128 KiB per file, 1,000 symbols, and 22 nested scopes.

## Deliberate limits

This is Python AST extraction, not a whole-repository Tree-sitter implementation. It does not parse TypeScript, JavaScript, Rust, Go, or other languages. It is an on-demand file inspection endpoint, not a durable tenant/project semantic index, embedding store, or claim of repository-wide semantic retrieval. Those require separate language parsers, persistence, lifecycle authorization, and retrieval-quality evaluation.

The endpoint is read-only. It does not execute source, modify files, authorize patch application, or bypass the signed approval and durable journal path.
