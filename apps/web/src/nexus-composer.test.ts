import { describe, expect, it } from "vitest";
import { applyNexusComposerSuggestion, getNexusComposerSuggestions } from "./nexus-composer";

describe("NEXUS contextual composer suggestions", () => {
  it("suggests matching slash modes only at the trailing token", () => {
    expect(getNexusComposerSuggestions("please /de", [])).toEqual([
      { kind: "mode", label: "/debug", value: "Read-only diagnostics and debugging", mode: "debug" },
    ]);
    expect(getNexusComposerSuggestions("use /debug now", [])).toEqual([]);
  });

  it("suggests deduplicated workspace paths for an @ token", () => {
    expect(getNexusComposerSuggestions("inspect @src/ma", [
      "src/main.ts", "src/main.ts", "src/map.ts", "README.md",
    ]).map((item) => item.label)).toEqual(["src/main.ts", "src/map.ts"]);
  });

  it("applies a file suggestion without losing the preceding prompt", () => {
    const suggestions = getNexusComposerSuggestions("inspect @src/", ["src/main.ts"]);
    expect(applyNexusComposerSuggestion("inspect @src/", suggestions[0])).toBe("inspect @src/main.ts ");
  });

  it("does not rewrite a draft after the trigger token has moved", () => {
    expect(applyNexusComposerSuggestion("inspect @src/ now", {
      kind: "file", label: "src/main.ts", value: "src/main.ts",
    })).toBe("inspect @src/ now");
  });
});
