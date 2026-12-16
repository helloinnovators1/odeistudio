import { useCallback, useEffect, useState, type FormEvent } from "react";
import { createNexusProject, listNexusOrganizations, listNexusProjects, type NexusOrganization, type NexusProject } from "./projects";
import "./studio-projects-panel.css";

interface Props {
  apiBase: string;
  token: string | null;
  onSelect: (organizationId: string, projectId: string) => void;
  onSignIn: () => void;
}

export default function StudioProjectsPanel({ apiBase, token, onSelect, onSignIn }: Props) {
  const [organizations, setOrganizations] = useState<NexusOrganization[]>([]);
  const [organizationId, setOrganizationId] = useState("");
  const [projects, setProjects] = useState<NexusProject[]>([]);
  const [loading, setLoading] = useState(false);
  const [creating, setCreating] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const configured = Boolean(apiBase.trim() && token);

  const refresh = useCallback(async (signal?: AbortSignal) => {
    if (!token || !apiBase.trim()) return;
    setLoading(true);
    setError("");
    try {
      const orgs = await listNexusOrganizations(apiBase, token, fetch, signal);
      if (signal?.aborted) return;
      setOrganizations(orgs.organizations);
      const selected = orgs.organizations.some((item) => item.organization_id === organizationId)
        ? organizationId
        : orgs.organizations[0]?.organization_id ?? "";
      setOrganizationId(selected);
      if (!selected) setProjects([]);
    } catch (cause) {
      if (!signal?.aborted) setError(cause instanceof Error ? cause.message : "Could not load authorized organizations.");
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, [apiBase, organizationId, token]);

  useEffect(() => {
    if (!configured) return;
    const controller = new AbortController();
    void refresh(controller.signal);
    return () => controller.abort();
  }, [configured, refresh]);

  useEffect(() => {
    if (!token || !apiBase.trim() || !organizationId) return;
    const controller = new AbortController();
    setLoading(true);
    setError("");
    void listNexusProjects(apiBase, organizationId, token, fetch, controller.signal)
      .then((result) => { if (!controller.signal.aborted) setProjects(result.projects); })
      .catch((cause) => { if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : "Could not load projects."); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [apiBase, organizationId, token]);

  async function createProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token || !organizationId || !name.trim()) return;
    setCreating(true);
    setError("");
    setNotice("");
    try {
      const created = await createNexusProject(apiBase, organizationId, token, { name, description });
      setProjects((current) => [created, ...current.filter((item) => item.project_id !== created.project_id)]);
      setName("");
      setDescription("");
      setNotice("Project created and stored in your authorized organization.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Project creation failed.");
    } finally {
      setCreating(false);
    }
  }

  if (!configured) {
    return <section className="studio-projects-panel"><div className="studio-projects-empty">
      <strong>Projects require an authenticated ODID session</strong>
      <p>Sign in to NEXUS with an organization identity. Projects are loaded from the tenant-scoped API; local companion pairing is not an organization identity.</p><button type="button" onClick={onSignIn}>Open NEXUS sign-in</button>
    </div></section>;
  }

  return <section className="studio-projects-panel" aria-label="Organization projects">
    <div className="studio-projects-toolbar">
      <label>Organization<select value={organizationId} onChange={(event) => setOrganizationId(event.target.value)} disabled={loading || organizations.length === 0}>
        {organizations.map((item) => <option key={item.organization_id} value={item.organization_id}>{item.organization_id} · {item.role}</option>)}
      </select></label>
      <button type="button" onClick={() => void refresh()} disabled={loading}>{loading ? "Refreshing…" : "Refresh"}</button>
    </div>
    {error && <p className="studio-projects-error" role="alert">{error}</p>}
    {notice && <p className="studio-projects-notice" role="status">{notice}</p>}
    {organizations.length === 0 && !loading && !error && <p className="studio-projects-muted">No active organization memberships are available to this identity.</p>}
    <div className="studio-projects-list">
      {projects.map((project) => <article key={project.project_id}>
        <div><strong>{project.name}</strong><small>{project.description || "No description"} · Updated {new Date(project.updated_at).toLocaleDateString()}</small><code>{project.project_id}</code></div>
        <button type="button" onClick={() => onSelect(project.organization_id, project.project_id)}>Open in NEXUS</button>
      </article>)}
      {projects.length === 0 && organizationId && !loading && <p className="studio-projects-muted">No projects yet in this organization.</p>}
    </div>
    <form className="studio-projects-create" onSubmit={createProject}>
      <strong>Create project</strong>
      <label>Project name<input value={name} onChange={(event) => setName(event.target.value)} maxLength={120} required placeholder="e.g. ODEI customer portal" /></label>
      <label>Description<textarea value={description} onChange={(event) => setDescription(event.target.value)} maxLength={2000} rows={2} placeholder="What is this project for?" /></label>
      <button type="submit" disabled={!organizationId || !name.trim() || creating}>{creating ? "Creating…" : "Create project"}</button>
    </form>
  </section>;
}
