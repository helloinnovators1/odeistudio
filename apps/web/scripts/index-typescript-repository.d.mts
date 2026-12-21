export interface TypeScriptIndexedFile { path: string; sha256: string; size_bytes: number }
export interface TypeScriptIndexedSymbol {
  id: string; name: string; kind: "function" | "method" | "class" | "interface" | "type" | "enum";
  path: string; start: number; end: number;
}
export interface TypeScriptImportEdge { from: string; to: string; specifier: string }
export interface TypeScriptReferenceEdge { from: string; to: string; symbol: string; symbol_id: string }
export interface TypeScriptRepositoryIndex {
  schema_version: 1;
  indexer: "typescript-compiler-api";
  compiler_version: string;
  total_bytes: number;
  files: TypeScriptIndexedFile[];
  symbols: TypeScriptIndexedSymbol[];
  imports: TypeScriptImportEdge[];
  references: TypeScriptReferenceEdge[];
  truncated: boolean;
}
export function indexTypescriptRepository(workspaceRoot: string, configPath?: string): TypeScriptRepositoryIndex;
