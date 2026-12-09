interface CodeDiffPreviewProps {
  filename: string;
  diff: string;
}

type DiffRow = {
  kind: "addition" | "deletion" | "context" | "hunk" | "meta";
  oldLine: number | null;
  newLine: number | null;
  prefix: string;
  text: string;
};

export function parseUnifiedDiff(source: string): DiffRow[] {
  const rows: DiffRow[] = [];
  let oldLine: number | null = null;
  let newLine: number | null = null;

  for (const line of source.split(/\r?\n/)) {
    const hunk = /^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/.exec(line);
    if (hunk) {
      oldLine = Number(hunk[1]);
      newLine = Number(hunk[2]);
      rows.push({ kind: "hunk", oldLine: null, newLine: null, prefix: "@@", text: line });
      continue;
    }
    if (line.startsWith("--- ") || line.startsWith("+++ ") || line.startsWith("diff ") || line.startsWith("index ")) {
      rows.push({ kind: "meta", oldLine: null, newLine: null, prefix: " ", text: line });
      continue;
    }
    if (line.startsWith("\\ No newline")) {
      rows.push({ kind: "meta", oldLine: null, newLine: null, prefix: " ", text: line });
      continue;
    }
    if (line.startsWith("+")) {
      rows.push({ kind: "addition", oldLine: null, newLine, prefix: "+", text: line.slice(1) });
      if (newLine !== null) newLine += 1;
      continue;
    }
    if (line.startsWith("-")) {
      rows.push({ kind: "deletion", oldLine, newLine: null, prefix: "-", text: line.slice(1) });
      if (oldLine !== null) oldLine += 1;
      continue;
    }
    if (line.startsWith(" ")) {
      rows.push({ kind: "context", oldLine, newLine, prefix: " ", text: line.slice(1) });
      if (oldLine !== null) oldLine += 1;
      if (newLine !== null) newLine += 1;
      continue;
    }
    if (line.length > 0) rows.push({ kind: "meta", oldLine: null, newLine: null, prefix: " ", text: line });
  }
  return rows;
}

export default function CodeDiffPreview({ filename, diff }: CodeDiffPreviewProps) {
  const rows = parseUnifiedDiff(diff);
  const additions = rows.filter((row) => row.kind === "addition").length;
  const deletions = rows.filter((row) => row.kind === "deletion").length;

  return (
    <section className="code-diff-preview" aria-label={`Code diff for ${filename}`}>
      <header className="code-diff-toolbar">
        <strong className="code-diff-file" title={filename}>{filename}</strong>
        <span className="code-diff-counts" aria-label={`${additions} additions and ${deletions} deletions`}>
          <span className="code-diff-count-add">+{additions}</span>
          <span className="code-diff-count-delete">−{deletions}</span>
        </span>
      </header>
      {rows.length === 0 ? <p className="code-diff-empty">No textual differences.</p> : (
        <div className="code-diff-scroll" role="region" aria-label="Scrollable unified diff" tabIndex={0}>
          {rows.map((row, index) => (
            <div className={`code-diff-row is-${row.kind}`} key={index}>
              <span className="code-diff-line-number">{row.oldLine ?? ""}</span>
              <span className="code-diff-line-number">{row.newLine ?? ""}</span>
              <span className="code-diff-prefix" aria-hidden="true">{row.prefix}</span>
              <code>{row.text || " "}</code>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
