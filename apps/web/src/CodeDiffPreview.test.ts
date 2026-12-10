import { describe, expect, it } from "vitest";
import { parseUnifiedDiff } from "./CodeDiffPreview";

describe("parseUnifiedDiff", () => {
  it("tracks old and new line numbers across context, additions and deletions", () => {
    const { rows } = parseUnifiedDiff([
      "--- a/src/main.ts",
      "+++ b/src/main.ts",
      "@@ -1,2 +1,3 @@",
      " const retained = true;",
      "-const removed = true;",
      "+const added = true;",
      "+const additional = false;",
    ].join("\n"));

    expect(rows.map((row) => row.kind)).toEqual([
      "meta", "meta", "hunk", "context", "deletion", "addition", "addition",
    ]);
    expect(rows[3]).toMatchObject({ oldLine: 1, newLine: 1, text: "const retained = true;" });
    expect(rows[4]).toMatchObject({ oldLine: 2, newLine: null, text: "const removed = true;" });
    expect(rows[5]).toMatchObject({ oldLine: null, newLine: 2, text: "const added = true;" });
    expect(rows[6]).toMatchObject({ oldLine: null, newLine: 3, text: "const additional = false;" });
  });

  it("recognizes multiple hunks and no-newline metadata", () => {
    const { rows } = parseUnifiedDiff([
      "@@ -4 +4 @@",
      "-old",
      "+new",
      "\\ No newline at end of file",
      "@@ -20,2 +20,2 @@",
      " context",
    ].join("\n"));

    expect(rows.filter((row) => row.kind === "hunk")).toHaveLength(2);
    expect(rows.find((row) => row.text === "\\ No newline at end of file")).toMatchObject({ kind: "meta", text: "\\ No newline at end of file" });
    expect(rows.at(-1)).toMatchObject({ kind: "context", oldLine: 20, newLine: 20 });
  });

  it("returns no rows for an empty diff", () => {
    expect(parseUnifiedDiff("")).toEqual({ rows: [], truncated: false });
  });

  it("caps rendered rows and source characters while reporting truncation", () => {
    const { rows, truncated } = parseUnifiedDiff(
      Array.from({ length: 10_050 }, (_, index) => `+line_${index}`).join("\n"),
    );
    expect(rows).toHaveLength(10_000);
    expect(truncated).toBe(true);

    const oversized = parseUnifiedDiff("x".repeat(1_000_001));
    expect(oversized.rows.length).toBeLessThanOrEqual(10_000);
    expect(oversized.truncated).toBe(true);
  });
});
