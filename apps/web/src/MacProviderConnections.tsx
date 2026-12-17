import { useCallback, useEffect, useState, type FormEvent } from "react";

interface Props { apiBase: string; token: string; }
interface DiscoveredProject { id: string; name: string; }
interface ProviderConnection {
  connection_id: string;
  organization_id: string;
  environment: string;
  provider: string;
  account_id: string;
  account_username: string | null;
  resource_id: string;
  resource_name: string;
  status: "authenticated" | "degraded" | "revoked";
  capabilities: string[];
  deployment_permission_verified: boolean;
  credential_version: number;
  last_health_check: string | null;
  last_health_error: string | null;
}

function normalizedBase(value: string): string {
  let url: URL;
  try { url = new URL(value); } catch { throw new Error("Configure a valid ODEI API URL."); }
  const loopback = ["localhost", "127.0.0.1", "[::1]"].includes(url.hostname);
  if ((url.protocol !== "https:" && !(url.protocol === "http:" && loopback))
    || url.username || url.password || url.search || url.hash) {
    throw new Error("MAC provider connections require HTTPS (or loopback HTTP) and a clean API URL.");
  }
  return url.toString().replace(/\/+$/, "");
}

async function readBounded(response: Response): Promise<string> {
  const maxBytes = 128_000;
  const declared = Number(response.headers.get("Content-Length"));
  if (Number.isFinite(declared) && declared > maxBytes) throw new Error("MAC provider API returned an oversized response.");
  if (!response.body) {
    const raw = await response.text();
    if (new TextEncoder().encode(raw).byteLength > maxBytes) throw new Error("MAC provider API returned an oversized response.");
    return raw;
  }
  const reader = response.body.getReader();
  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      total += value.byteLength;
      if (total > maxBytes) { await reader.cancel(); throw new Error("MAC provider API returned an oversized response."); }
      chunks.push(value);
    }
  } finally { reader.releaseLock(); }
  const bytes = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) { bytes.set(chunk, offset); offset += chunk.byteLength; }
  try { return new TextDecoder("utf-8", { fatal: true }).decode(bytes); }
  catch { throw new Error("MAC provider API returned invalid UTF-8."); }
}

async function call<T>(base: string, token: string, path: string, method = "GET", body?: unknown): Promise<T> {
  if (!token || token.length > 8192 || !/^[A-Za-z0-9\-._~+/]+=*$/.test(token)) {
    throw new Error("An active in-memory ODID access token is required.");
  }
  const response = await fetch(normalizedBase(base) + "/api/v1/mac/provider-connections" + path, {
    method,
    headers: { Accept: "application/json", Authorization: "Bearer " + token,
      ...(body === undefined ? {} : { "Content-Type": "application/json" }) },
    body: body === undefined ? undefined : JSON.stringify(body),
    credentials: "omit", cache: "no-store", redirect: "error",
  });
  const raw = await readBounded(response);
  let payload: unknown;
  try { payload = JSON.parse(raw); } catch { throw new Error("MAC provider API returned invalid JSON."); }
  if (!response.ok) {
    const detail = (payload as { detail?: { message?: unknown; code?: unknown } | string } | null)?.detail;
    const message = typeof detail === "string" ? detail
      : detail && typeof detail.message === "string" ? detail.message
      : detail && typeof detail.code === "string" ? detail.code
      : "MAC provider request failed (" + response.status + ").";
    throw new Error(message);
  }
  return payload as T;
}

export default function MacProviderConnections({ apiBase, token }: Props) {
  const [organizationId, setOrganizationId] = useState("");
  const [environment, setEnvironment] = useState("staging");
  const [credential, setCredential] = useState("");
  const [projectId, setProjectId] = useState("");
  const [projects, setProjects] = useState<DiscoveredProject[]>([]);
  const [accountLabel, setAccountLabel] = useState("");
  const [rotationCredential, setRotationCredential] = useState("");
  const [connections, setConnections] = useState<ProviderConnection[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const refresh = useCallback(async () => {
    if (!organizationId.trim()) return;
    setBusy(true); setError("");
    try {
      const result = await call<{ connections: ProviderConnection[] }>(
        apiBase, token,
        "/" + encodeURIComponent(environment) + "?organization_id=" + encodeURIComponent(organizationId.trim()),
      );
      setConnections(result.connections);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load provider connections.");
    } finally { setBusy(false); }
  }, [apiBase, token, organizationId, environment]);

  useEffect(() => { setConnections([]); setProjects([]); setProjectId(""); setAccountLabel(""); setCredential(""); setRotationCredential(""); }, [organizationId, environment]);

  async function discoverVercel() {
    if (!organizationId.trim() || !credential) {
      setError("Enter the organization ID and Vercel token before discovery."); return;
    }
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await call<{
        account: { id: string; username: string | null };
        projects: DiscoveredProject[];
        project_inventory_truncated: boolean;
      }>(
        apiBase, token, "/" + encodeURIComponent(environment) + "/vercel/discover", "POST",
        { organization_id: organizationId.trim(), credential },
      );
      setAccountLabel(result.account.username || result.account.id);
      setProjects(result.projects);
      setProjectId(result.projects[0]?.id ?? "");
      setNotice(
        "Authenticated " + (result.account.username || result.account.id)
        + " · discovered " + result.projects.length + " visible projects"
        + (result.project_inventory_truncated ? " (first 100 returned; pagination is not yet implemented)." : "."),
      );
    } catch (cause) {
      setProjects([]); setProjectId("");
      setError(cause instanceof Error ? cause.message : "Vercel project discovery failed.");
    } finally { setBusy(false); }
  }

  async function connectVercel(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!organizationId.trim() || !credential || !projectId.trim()) {
      setError("Organization, Vercel token and project ID are required."); return;
    }
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await call<{ connection: ProviderConnection }>(
        apiBase, token, "/" + encodeURIComponent(environment) + "/vercel", "POST",
        { organization_id: organizationId.trim(), credential, project_id: projectId.trim() },
      );
      setConnections((current) => [result.connection, ...current.filter((item) => item.connection_id !== result.connection.connection_id)]);
      setCredential("");
      setNotice("Vercel account authenticated and selected project access verified. Deployment permission remains unverified.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Vercel connection failed.");
    } finally { setBusy(false); }
  }

  async function health(connection: ProviderConnection) {
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await call<{ connection: ProviderConnection }>(
        apiBase, token,
        "/" + encodeURIComponent(environment) + "/" + connection.connection_id + "/health?organization_id=" + encodeURIComponent(organizationId.trim()),
        "POST",
      );
      setConnections((current) => current.map((item) => item.connection_id === connection.connection_id ? result.connection : item));
      setNotice("Provider health check completed.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Health check failed.");
    } finally { setBusy(false); }
  }

  async function rotate(connection: ProviderConnection) {
    if (!rotationCredential) { setError("Enter the replacement scoped Vercel token first."); return; }
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await call<{ connection: ProviderConnection }>(
        apiBase, token,
        "/" + encodeURIComponent(environment) + "/" + connection.connection_id + "/credential?organization_id=" + encodeURIComponent(organizationId.trim()),
        "PUT", { credential: rotationCredential },
      );
      setConnections((current) => current.map((item) => item.connection_id === connection.connection_id ? result.connection : item));
      setRotationCredential("");
      setNotice("Credential rotated and revalidated. The previous credential is no longer stored by ODEI.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Credential rotation failed.");
    } finally { setBusy(false); }
  }

  async function revoke(connection: ProviderConnection) {
    if (!window.confirm("Revoke this ODEI connection? Its encrypted credential will be erased from the connection record.")) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await call<{ connection: ProviderConnection }>(
        apiBase, token,
        "/" + encodeURIComponent(environment) + "/" + connection.connection_id + "?organization_id=" + encodeURIComponent(organizationId.trim()),
        "DELETE",
      );
      setConnections((current) => current.map((item) => item.connection_id === connection.connection_id ? result.connection : item));
      setNotice("Connection revoked and stored credential erased.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Connection revocation failed.");
    } finally { setBusy(false); }
  }

  return <section className="mac-provider-connections" aria-labelledby="mac-provider-connections-title">
    <h2 id="mac-provider-connections-title">Online provider connections</h2>
    <p className="settings-note">Credentials are sent to the authenticated ODEI API over HTTPS and encrypted server-side. They are never saved in this browser, local storage, VITE configuration or deployment receipts. Only enter a scoped provider token.</p>
    <div className="mac-provider-fields">
      <label>Organization ID<input value={organizationId} onChange={(event) => setOrganizationId(event.target.value)} autoComplete="off" maxLength={128} /></label>
      <label>Environment<select value={environment} onChange={(event) => setEnvironment(event.target.value)}><option value="development">Development</option><option value="staging">Staging</option><option value="production">Production</option></select></label>
    </div>
    <form onSubmit={(event) => void connectVercel(event)} className="mac-provider-connect-form">
      <h3>Connect Vercel</h3>
      <label>Scoped Vercel API token<input type="password" value={credential} onChange={(event) => { setCredential(event.target.value); setProjects([]); setProjectId(""); setAccountLabel(""); }} autoComplete="new-password" maxLength={16384} /></label>
      <label>Discovered Vercel project<select value={projectId} onChange={(event) => setProjectId(event.target.value)} disabled={!projects.length}><option value="">Discover projects first</option>{projects.map((project) => <option key={project.id} value={project.id}>{project.name} · {project.id}</option>)}</select></label>{accountLabel && <p className="settings-note">Authenticated account: {accountLabel}</p>}
      <div className="mac-provider-actions"><button type="button" disabled={busy || !token || !apiBase || !credential || !organizationId.trim()} onClick={() => void discoverVercel()}>Discover account & projects</button><button type="submit" disabled={busy || !token || !apiBase || !projectId}>Authenticate & connect</button><button type="button" disabled={busy || !organizationId.trim()} onClick={() => void refresh()}>Refresh connections</button></div>
    </form>
    {busy && <p role="status">Working…</p>}
    {error && <p role="alert" className="mac-demo-error">{error}</p>}
    {notice && <p role="status" className="mac-demo-notice">{notice}</p>}
    <div className="mac-provider-connection-list">
      {connections.map((connection) => <article className="mac-provider-connection" key={connection.connection_id}>
        <div className="mac-provider-connection-heading"><strong>{connection.provider} · {connection.resource_name}</strong><span>{connection.status}</span></div>
        <p className="settings-note">Account: {connection.account_username || connection.account_id} · Project: {connection.resource_id} · Credential version: {connection.credential_version}</p>
        <p className="settings-note">Account/project access: verified · Deployment permission: {connection.deployment_permission_verified ? "verified by a successful READY deployment" : "not yet verified"}</p>
        {connection.last_health_error && <p className="mac-demo-error">Last health check reported a provider error.</p>}
        <div className="mac-provider-actions">
          <button type="button" disabled={busy || connection.status === "revoked"} onClick={() => void health(connection)}>Check health</button>
          <button type="button" disabled={busy || connection.status === "revoked"} onClick={() => void rotate(connection)}>Rotate credential</button>
          <button type="button" disabled={busy || connection.status === "revoked"} onClick={() => void revoke(connection)}>Revoke</button>
        </div>
      </article>)}
      {!connections.length && <p className="settings-note">No provider connections loaded for this organization and environment.</p>}
    </div>
    <label className="mac-provider-rotation-field">Replacement Vercel token (used only when rotating a selected connection)<input type="password" value={rotationCredential} onChange={(event) => setRotationCredential(event.target.value)} autoComplete="new-password" maxLength={16384} /></label>
  </section>;
}
