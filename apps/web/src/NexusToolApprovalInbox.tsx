import { useCallback, useEffect, useState, type FormEvent } from "react";

interface ApprovalItem {
  approval_id: string;
  tool_name: string;
  tool_description: string;
  arguments: Record<string, unknown>;
  arguments_sha256: string;
  status: "pending" | "approved" | "denied" | "consumed" | "expired";
  version: number;
  created_at: string;
  expires_at: string;
}

interface Props {
  apiBaseUrl: string;
  organizationId: string;
  projectId: string;
  accessToken: string;
}

export default function NexusToolApprovalInbox({ apiBaseUrl, organizationId, projectId, accessToken }: Props) {
  const [items, setItems] = useState<ApprovalItem[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [toolName, setToolName] = useState("");
  const [toolDescription, setToolDescription] = useState("");
  const [argumentsText, setArgumentsText] = useState("{}");
  const base = apiBaseUrl.replace(/\/+$/, "");
  const path = `${base}/api/v1/organizations/${encodeURIComponent(organizationId)}/projects/${encodeURIComponent(projectId)}/nexus/tool-approvals`;

  const refresh = useCallback(async () => {
    if (!base || !organizationId || !projectId || !accessToken) return;
    setBusy(true);
    setError("");
    try {
      const response = await fetch(path, {
        headers: { Authorization: `Bearer ${accessToken}`, Accept: "application/json" },
        cache: "no-store", credentials: "omit", redirect: "error",
      });
      const payload = await response.json() as { items?: ApprovalItem[]; detail?: { message?: string } };
      if (!response.ok || !Array.isArray(payload.items)) throw new Error(payload.detail?.message || "Could not load pending tool approvals.");
      setItems(payload.items);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load pending tool approvals.");
    } finally {
      setBusy(false);
    }
  }, [base, organizationId, projectId, accessToken, path]);

  useEffect(() => { void refresh(); }, [refresh]);

  const requestApproval = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const parsed = JSON.parse(argumentsText) as unknown;
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        throw new Error("Arguments must be a JSON object.");
      }
      const response = await fetch(path, {
        method: "POST",
        headers: { Authorization: `Bearer ${accessToken}`, Accept: "application/json", "Content-Type": "application/json" },
        body: JSON.stringify({
          tool_name: toolName.trim(),
          tool_description: toolDescription.trim(),
          arguments: parsed,
        }),
        cache: "no-store", credentials: "omit", redirect: "error",
      });
      const payload = await response.json() as { detail?: { message?: string } };
      if (!response.ok) throw new Error(payload.detail?.message || "The approval request could not be recorded.");
      setToolName("");
      setToolDescription("");
      setArgumentsText("{}");
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The approval request failed.");
    } finally {
      setBusy(false);
    }
  };

  const decide = async (item: ApprovalItem, decision: "approve" | "deny") => {
    setBusy(true);
    setError("");
    try {
      const response = await fetch(`${path}/${encodeURIComponent(item.approval_id)}/decision`, {
        method: "POST",
        headers: { Authorization: `Bearer ${accessToken}`, Accept: "application/json", "Content-Type": "application/json" },
        body: JSON.stringify({ expected_version: item.version, decision }),
        cache: "no-store", credentials: "omit", redirect: "error",
      });
      const payload = await response.json() as { detail?: { message?: string } };
      if (!response.ok) throw new Error(payload.detail?.message || "The approval decision was not accepted.");
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The approval decision failed.");
      await refresh();
    } finally {
      setBusy(false);
    }
  };

  return <section className="nexus-tool-approval" aria-label="NEXUS tool approval inbox">
    <div className="nexus-tool-approval-heading">
      <div><strong>TOOL APPROVALS</strong><small>Review exact model-requested actions before execution. Approved actions are matched to exact arguments and consumed once by the governed runtime before handler execution. Write-capable tools remain disabled pending security and recovery acceptance.</small></div>
      <button type="button" className="nexus-secondary-button" onClick={() => void refresh()} disabled={busy}>{busy ? "Refreshing…" : "Refresh"}</button>
    </div>
    <form className="nexus-tool-approval-request" onSubmit={(event) => void requestApproval(event)}>
      <strong>REQUEST AN EXACT ACTION APPROVAL</strong>
      <label>Tool name<input value={toolName} onChange={(event) => setToolName(event.target.value)} maxLength={128} required placeholder="e.g. execution.run" /></label>
      <label>Action description<input value={toolDescription} onChange={(event) => setToolDescription(event.target.value)} maxLength={1000} required placeholder="Describe the requested operation" /></label>
      <label>Exact arguments (JSON)<textarea value={argumentsText} onChange={(event) => setArgumentsText(event.target.value)} rows={4} required spellCheck={false} /></label>
      <button type="submit" disabled={busy || !toolName.trim() || !toolDescription.trim()}>{busy ? "Saving…" : "Create approval request"}</button>
      <small>Creating a request does not execute or authorize an unregistered tool. Approval is scoped to these exact arguments, expires after 15 minutes, and can be consumed only once.</small>
    </form>
    {error && <p className="nexus-error" role="alert">{error}</p>}
    {items.length === 0 ? <p className="nexus-tool-approval-empty">{busy ? "Loading approvals…" : "No pending tool approvals."}</p> :
      items.map((item) => <article className="nexus-tool-approval-item" key={item.approval_id}>
        <div className="nexus-tool-approval-title"><strong>{item.tool_name}</strong><span>{item.status.toUpperCase()}</span></div>
        <p>{item.tool_description}</p>
        <pre>{JSON.stringify(item.arguments, null, 2)}</pre>
        <small>Expires {new Date(item.expires_at).toLocaleString()}</small>
        <small>SHA-256 · {item.arguments_sha256}</small>
        {item.status === "pending" && <div className="nexus-tool-approval-actions">
          <button type="button" onClick={() => void decide(item, "deny")} disabled={busy}>Reject</button>
          <button type="button" onClick={() => void decide(item, "approve")} disabled={busy}>Approve request</button>
        </div>}
      </article>)}
  </section>;
}
