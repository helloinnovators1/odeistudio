import { useCallback, useEffect, useState } from "react";
import "./nexus-parent-mcp-panel.css";

interface ParentMcpGrant {
  grant_id: string;
  server_id: string;
  tool_name: string;
  schema_sha256: string;
  max_calls: number;
  calls_used: number;
  expires_at: string;
  status: string;
}

interface ParentMcpTool {
  name: string;
  description: string;
  parameters: Record<string, unknown>;
  server_id: string;
  tool_name: string;
  schema_sha256: string;
  granted: boolean;
  grant: ParentMcpGrant | null;
}

interface Props {
  apiBase: string;
  organizationId: string;
  projectId: string;
  conversationId: string;
  accessToken: string;
  onClose: () => void;
}

async function request<T>(
  url: string,
  accessToken: string,
  method: "GET" | "POST",
  body?: Record<string, unknown>,
  signal?: AbortSignal,
): Promise<T> {
  const response = await fetch(url, {
    method,
    headers: {
      Authorization: "Bearer " + accessToken,
      Accept: "application/json",
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    ...(body ? { body: JSON.stringify(body) } : {}),
    signal,
  });
  const payload = await response.json().catch(() => ({})) as {
    detail?: { message?: string; code?: string } | string;
  } & T;
  if (!response.ok) {
    const detail = payload.detail;
    const message = typeof detail === "string" ? detail
      : detail?.message || detail?.code || "The MCP grant request failed.";
    throw new Error(message);
  }
  return payload;
}

export default function NexusParentMcpPanel({
  apiBase, organizationId, projectId, conversationId, accessToken, onClose,
}: Props) {
  const [tools, setTools] = useState<ParentMcpTool[]>([]);
  const [loading, setLoading] = useState(false);
  const [busyKey, setBusyKey] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const base = apiBase.replace(/\/+$/, "")
    + "/api/v1/organizations/" + encodeURIComponent(organizationId)
    + "/projects/" + encodeURIComponent(projectId)
    + "/nexus/conversations/" + encodeURIComponent(conversationId);
  const refresh = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError("");
    try {
      const result = await request<{ tools: ParentMcpTool[] }>(
        base + "/mcp-tools", accessToken, "GET", undefined, signal,
      );
      if (!signal?.aborted) setTools(result.tools);
    } catch (cause) {
      if (!signal?.aborted) setError(cause instanceof Error ? cause.message : "Could not load MCP tools.");
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, [accessToken, base]);

  useEffect(() => {
    const controller = new AbortController();
    void refresh(controller.signal);
    return () => controller.abort();
  }, [refresh]);

  async function grant(tool: ParentMcpTool) {
    const key = tool.server_id + "/" + tool.tool_name;
    setBusyKey(key);
    setError("");
    setNotice("");
    try {
      await request(base + "/mcp-grants", accessToken, "POST", {
        server_id: tool.server_id,
        tool_name: tool.tool_name,
        schema_sha256: tool.schema_sha256,
        expires_in_seconds: 3600,
        max_calls: 100,
      });
      await refresh();
      setNotice("Read-only access granted for this conversation: " + key + ".");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not grant this MCP tool.");
    } finally {
      setBusyKey("");
    }
  }

  async function revoke(tool: ParentMcpTool) {
    if (!tool.grant) return;
    const key = tool.server_id + "/" + tool.tool_name;
    setBusyKey(key);
    setError("");
    setNotice("");
    try {
      await request(
        base + "/mcp-grants/" + encodeURIComponent(tool.grant.grant_id) + "/revoke",
        accessToken, "POST", {},
      );
      await refresh();
      setNotice("Access revoked. NEXUS will re-check the grant before every subsequent call.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not revoke this MCP grant.");
    } finally {
      setBusyKey("");
    }
  }

  return <section className="nexus-parent-mcp-panel" role="dialog" aria-modal="true" aria-labelledby="nexus-parent-mcp-title" aria-label="MCP conversation grants">
    <header>
      <div><strong id="nexus-parent-mcp-title">Governed MCP tools</strong><small>Project owner grants · read-only tools · one conversation</small></div>
      <button type="button" onClick={onClose} aria-label="Close MCP tools">×</button>
    </header>
    <p className="nexus-parent-mcp-notice">Tools are deployment-allowlisted and schema-checked. Granting permits NEXUS Agent mode to call only the selected read-only tool for this conversation. Each call consumes a quota and is audited.</p>
    {error && <p className="nexus-parent-mcp-error" role="alert">{error}</p>}
    {notice && <p className="nexus-parent-mcp-success" role="status">{notice}</p>}
    <div className="nexus-parent-mcp-toolbar">
      <span>{tools.length} configured tool{tools.length === 1 ? "" : "s"}</span>
      <button type="button" onClick={() => void refresh()} disabled={loading}>{loading ? "Refreshing…" : "Refresh"}</button>
    </div>
    {!loading && tools.length === 0 && !error && <p className="nexus-parent-mcp-empty">No deployment-allowlisted MCP tools are configured for this ODEI API.</p>}
    <div className="nexus-parent-mcp-list">
      {tools.map((tool) => {
        const key = tool.server_id + "/" + tool.tool_name;
        const busy = busyKey === key;
        return <article key={key}>
          <div className="nexus-parent-mcp-tool-title"><strong>{tool.tool_name}</strong><span>{tool.server_id}</span></div>
          <p>{tool.description}</p>
          <small>Schema SHA-256: <code>{tool.schema_sha256}</code></small>
          {tool.granted && tool.grant
            ? <div className="nexus-parent-mcp-grant">
                <span>Granted · {tool.grant.calls_used}/{tool.grant.max_calls} calls · expires {new Date(tool.grant.expires_at).toLocaleString()}</span>
                <button type="button" disabled={busy} onClick={() => void revoke(tool)}>{busy ? "Working…" : "Revoke"}</button>
              </div>
            : <button type="button" className="nexus-parent-mcp-grant-button" disabled={busy || loading} onClick={() => void grant(tool)}>{busy ? "Granting…" : "Grant read-only access for 1 hour"}</button>}
        </article>;
      })}
    </div>
  </section>;
}
