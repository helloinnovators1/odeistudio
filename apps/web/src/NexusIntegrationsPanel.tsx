import { useCallback, useEffect, useState, type FormEvent } from "react";
import "./nexus-integrations.css";

type Skill = {
  skill_id: string;
  name: string;
  description: string;
  source: "local" | "third-party";
  version: string;
  capabilities: string[];
  enabled: boolean;
  trust: string;
  revision: number;
};

type McpConnection = {
  server_id: string;
  connected: boolean;
  updated_at: string | null;
};

interface Props {
  apiBaseUrl: string;
  organizationId: string;
  projectId: string;
  accessToken: string;
}

export default function NexusIntegrationsPanel({
  apiBaseUrl,
  organizationId,
  projectId,
  accessToken,
}: Props) {
  const [skills, setSkills] = useState<Skill[]>([]);
  const [connections, setConnections] = useState<McpConnection[]>([]);
  const [skillId, setSkillId] = useState("");
  const [skillName, setSkillName] = useState("");
  const [skillDescription, setSkillDescription] = useState("");
  const [skillInstructions, setSkillInstructions] = useState("");
  const [skillSource, setSkillSource] = useState<"local" | "third-party">("local");
  const [credentials, setCredentials] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const base = apiBaseUrl.trim().replace(/\/+$/, "");
  const root = `${base}/api/v1/organizations/${encodeURIComponent(organizationId)}/projects/${encodeURIComponent(projectId)}/nexus`;

  const request = useCallback(async (path: string, init: RequestInit = {}) => {
    const response = await fetch(root + path, {
      ...init,
      credentials: "omit",
      redirect: "error",
      cache: "no-store",
      headers: {
        Authorization: `Bearer ${accessToken}`,
        Accept: "application/json",
        ...(init.body ? { "Content-Type": "application/json" } : {}),
        ...init.headers,
      },
    });
    const raw = await response.text();
    if (raw.length > 32_000) throw new Error("NEXUS returned an oversized integrations response.");
    let payload: Record<string, unknown> = {};
    try {
      const parsed: unknown = raw ? JSON.parse(raw) : {};
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) payload = parsed as Record<string, unknown>;
    } catch {
      throw new Error("NEXUS returned invalid integrations data.");
    }
    if (!response.ok) {
      const detail = payload.detail && typeof payload.detail === "object"
        ? payload.detail as Record<string, unknown>
        : payload;
      const message = typeof detail.message === "string"
        ? detail.message
        : "NEXUS integrations request failed.";
      throw new Error(message);
    }
    return payload;
  }, [root, accessToken]);

  const refresh = useCallback(async () => {
    setBusy(true);
    setError("");
    try {
      const [skillPayload, mcpPayload] = await Promise.all([
        request("/skills"),
        request("/mcp-connections"),
      ]);
      setSkills(Array.isArray(skillPayload.items) ? skillPayload.items as Skill[] : []);
      setConnections(Array.isArray(mcpPayload.items) ? mcpPayload.items as McpConnection[] : []);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load NEXUS integrations.");
    } finally {
      setBusy(false);
    }
  }, [request]);

  useEffect(() => { void refresh(); }, [refresh]);

  async function importSkill(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await request("/skills", {
        method: "POST",
        body: JSON.stringify({
          skill_id: skillId.trim(),
          name: skillName.trim(),
          description: skillDescription.trim(),
          instructions: skillInstructions,
          source: skillSource,
          version: "1.0.0",
          capabilities: [],
        }),
      });
      setSkillId("");
      setSkillName("");
      setSkillDescription("");
      setSkillInstructions("");
      setSkillSource("local");
      setNotice("Skill imported as disabled and untrusted. Review it before enabling.");
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Skill import failed.");
    } finally {
      setBusy(false);
    }
  }

  async function setSkillEnabled(skill: Skill, enabled: boolean) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await request(`/skills/${encodeURIComponent(skill.skill_id)}`, {
        method: "PATCH",
        body: JSON.stringify({ enabled }),
      });
      setNotice(enabled ? `Enabled ${skill.name}.` : `Disabled ${skill.name}.`);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Skill update failed.");
    } finally {
      setBusy(false);
    }
  }

  async function deleteSkill(skill: Skill) {
    if (!window.confirm(`Delete skill "${skill.name}" from this project?`)) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await request(`/skills/${encodeURIComponent(skill.skill_id)}`, { method: "DELETE" });
      setNotice(`Deleted ${skill.name}.`);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Skill deletion failed.");
    } finally {
      setBusy(false);
    }
  }

  async function saveCredential(serverId: string) {
    const token = credentials[serverId] ?? "";
    if (token.length < 16 || token.length > 8_192) {
      setError("MCP bearer credentials must contain 16 to 8,192 characters.");
      return;
    }
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await request(`/mcp-connections/${encodeURIComponent(serverId)}/credential`, {
        method: "PUT",
        body: JSON.stringify({ access_token: token }),
      });
      setCredentials(current => ({ ...current, [serverId]: "" }));
      setNotice(`Credential saved for ${serverId}. The secret is not returned by the API.`);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "MCP credential save failed.");
    } finally {
      setBusy(false);
    }
  }

  async function deleteCredential(serverId: string) {
    if (!window.confirm(`Disconnect MCP server "${serverId}" for this project?`)) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await request(`/mcp-connections/${encodeURIComponent(serverId)}/credential`, { method: "DELETE" });
      setNotice(`Disconnected ${serverId}.`);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "MCP disconnect failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="nexus-integrations" aria-label="NEXUS skills and MCP integrations">
      <header className="nexus-integrations-heading">
        <div><strong>SKILLS & MCP INTEGRATIONS</strong><p>Project-scoped configuration. Imported skills are untrusted instructions and never grant permissions.</p></div>
        <button type="button" className="nexus-link-button" onClick={() => void refresh()} disabled={busy}>Refresh</button>
      </header>

      {error && <p className="nexus-error" role="alert">{error}</p>}
      {notice && <p className="nexus-integrations-notice" role="status">{notice}</p>}

      <section className="nexus-integrations-section">
        <h3>Skill registry <span>{skills.length}/50</span></h3>
        {skills.length === 0 && <p className="nexus-muted">No project skills have been imported.</p>}
        {skills.map(skill => (
          <article className="nexus-integration-item" key={skill.skill_id}>
            <div className="nexus-integration-item-copy">
              <strong>{skill.name}</strong>
              <p>{skill.description}</p>
              <small>{skill.skill_id} · v{skill.version} · {skill.source} · {skill.trust} · revision {skill.revision}</small>
            </div>
            <div className="nexus-integration-item-actions">
              <button type="button" disabled={busy} onClick={() => void setSkillEnabled(skill, !skill.enabled)}>{skill.enabled ? "Disable" : "Enable"}</button>
              <button type="button" disabled={busy} onClick={() => void deleteSkill(skill)}>Delete</button>
            </div>
          </article>
        ))}
        <form className="nexus-skill-import" onSubmit={importSkill}>
          <h4>Import declarative skill</h4>
          <label>Skill ID<input required minLength={2} maxLength={48} pattern="[a-z][a-z0-9-]{1,47}" value={skillId} onChange={e => setSkillId(e.target.value)} placeholder="code-review" /></label>
          <label>Name<input required maxLength={96} value={skillName} onChange={e => setSkillName(e.target.value)} /></label>
          <label>Description<input required maxLength={500} value={skillDescription} onChange={e => setSkillDescription(e.target.value)} /></label>
          <label>Instructions<textarea required maxLength={6000} rows={4} value={skillInstructions} onChange={e => setSkillInstructions(e.target.value)} /></label>
          <label>Source<select value={skillSource} onChange={e => setSkillSource(e.target.value as "local" | "third-party")}><option value="local">Local / first-party</option><option value="third-party">Third-party import</option></select></label>
          <button type="submit" disabled={busy || !skillId.trim() || !skillName.trim() || !skillDescription.trim() || !skillInstructions.trim()}>{busy ? "Working…" : "Import skill"}</button>
        </form>
      </section>

      <section className="nexus-integrations-section">
        <h3>MCP connections <span>{connections.filter(item => item.connected).length}/{connections.length} connected</span></h3>
        <p className="nexus-muted">Only deployment-allowlisted servers appear here. Bearer credentials are encrypted per user/project and never displayed again.</p>
        {connections.length === 0 && <p className="nexus-muted">No MCP servers are allowlisted by this deployment.</p>}
        {connections.map(connection => (
          <article className="nexus-integration-item" key={connection.server_id}>
            <div className="nexus-integration-item-copy">
              <strong>{connection.server_id}</strong>
              <small>{connection.connected ? `Connected · updated ${connection.updated_at ?? "recently"}` : "Not connected"}</small>
            </div>
            <div className="nexus-integration-credential">
              <input type="password" autoComplete="off" spellCheck={false} aria-label={`Bearer credential for ${connection.server_id}`} placeholder="Paste bearer credential" value={credentials[connection.server_id] ?? ""} onChange={e => setCredentials(current => ({ ...current, [connection.server_id]: e.target.value }))} />
              <button type="button" disabled={busy || (credentials[connection.server_id] ?? "").length < 16} onClick={() => void saveCredential(connection.server_id)}>Save</button>
              {connection.connected && <button type="button" disabled={busy} onClick={() => void deleteCredential(connection.server_id)}>Disconnect</button>}
            </div>
          </article>
        ))}
      </section>
      <p className="nexus-integrations-footnote">OAuth authorization-code flow, refresh-token rotation and server-side MCP execution approval remain separate capabilities; they are not implied by storing a bearer credential.</p>
    </section>
  );
}
