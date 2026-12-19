export type NexusComposerSuggestion =
  | { kind: "mode"; label: string; value: string; mode: "ask" | "plan" | "agent" | "debug" }
  | { kind: "file"; label: string; value: string };

const MODES = [
  { mode: "ask", label: "/ask", description: "Read-only research and explanation" },
  { mode: "plan", label: "/plan", description: "Create an approval-ready task plan" },
  { mode: "agent", label: "/agent", description: "Inspect selected files and propose changes" },
  { mode: "debug", label: "/debug", description: "Read-only diagnostics and debugging" },
] as const;

export function getNexusComposerSuggestions(
  draft: string,
  filePaths: readonly string[],
): NexusComposerSuggestion[] {
  const match = /(?:^|\\s)([@/])([^\\s]*)$/.exec(draft);
  if (!match) return [];
  const query = match[2].toLowerCase();
  if (match[1] === "/") {
    return MODES.filter((item) => item.mode.startsWith(query) || item.label.slice(1).startsWith(query))
      .map((item) => ({ kind: "mode" as const, label: item.label, value: item.description, mode: item.mode }))
      .slice(0, 4);
  }
  const unique = new Set<string>();
  return filePaths.filter((path) => {
    if (typeof path !== "string" || !path || path.length > 1_024 || unique.has(path)) return false;
    unique.add(path);
    return path.toLowerCase().includes(query);
  }).slice(0, 8).map((path) => ({ kind: "file" as const, label: path, value: path }));
}

export function applyNexusComposerSuggestion(draft: string, suggestion: NexusComposerSuggestion): string {
  if (!/(?:^|\\s)[@/][^\\s]*$/.test(draft)) return draft;
  return draft.replace(/(?:^|\\s)([@/])([^\\s]*)$/, (token) => {
    const leadingSpace = token.startsWith(" ") ? " " : "";
    return leadingSpace + (suggestion.kind === "file" ? "@" + suggestion.value : suggestion.label) + " ";
  });
}
