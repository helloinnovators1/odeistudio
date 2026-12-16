import { useCallback, useEffect, useState } from "react";
import {
  getMadExecutionMetrics,
  listMadIncidents,
  transitionMadIncident,
  type MadIncident,
  type MadMetrics,
} from "./mad-operations";
import "./mad-operations-panel.css";

interface Props {
  apiBase: string;
  token: string | null;
}

function when(value: string): string {
  const date = new Date(value);
  return Number.isFinite(date.getTime()) ? date.toLocaleString() : "Unknown";
}

export default function MadOperationsPanel({ apiBase, token }: Props) {
  const [metrics, setMetrics] = useState<MadMetrics | null>(null);
  const [incidents, setIncidents] = useState<MadIncident[]>([]);
  const [loading, setLoading] = useState(false);
  const [busyIncident, setBusyIncident] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [includeResolved, setIncludeResolved] = useState(false);
  const configured = Boolean(apiBase.trim() && token);

  const refresh = useCallback(async (signal?: AbortSignal) => {
    if (!configured || !token) return;
    setLoading(true);
    setError("");
    try {
      const [nextMetrics, nextIncidents] = await Promise.all([
        getMadExecutionMetrics(apiBase, token, fetch, signal),
        listMadIncidents(apiBase, token, { includeResolved, limit: 100, signal }),
      ]);
      if (!signal?.aborted) {
        setMetrics(nextMetrics);
        setIncidents(nextIncidents);
        setNotice("");
      }
    } catch (cause) {
      if (!signal?.aborted) setError(cause instanceof Error ? cause.message : "MAD could not load operational data.");
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, [apiBase, configured, includeResolved, token]);

  useEffect(() => {
    if (!configured) return;
    const controller = new AbortController();
    void refresh(controller.signal);
    const poll = window.setInterval(() => void refresh(), 30_000);
    return () => {
      window.clearInterval(poll);
      controller.abort();
    };
  }, [configured, refresh]);

  async function transition(incident: MadIncident, action: "acknowledge" | "resolve" | "reopen") {
    if (!token) return;
    setBusyIncident(incident.incident_id);
    setError("");
    setNotice("");
    try {
      await transitionMadIncident(apiBase, token, incident, action);
      await refresh();
      setNotice("Incident " + incident.incident_id + " updated and audited.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The incident transition failed.");
    } finally {
      setBusyIncident(null);
    }
  }

  if (!configured) {
    return <section className="mad-ops-panel" aria-label="MAD operations">
      <div className="mad-ops-empty"><strong>MAD requires an authenticated operator session</strong>
        <p>Configure the ODEI API URL and sign in with an ODID identity granted the MAD operator scopes. No demo metrics are shown as live operational data.</p>
      </div>
    </section>;
  }

  return <section className="mad-ops-panel" aria-label="MAD operations">
    <div className="mad-ops-toolbar">
      <div><strong>Operational health</strong><small>{metrics ? "Observed " + when(metrics.observed_at) + " · " + metrics.freshness : "Live API data"}</small></div>
      <button type="button" onClick={() => void refresh()} disabled={loading}>{loading ? "Refreshing…" : "Refresh"}</button>
    </div>
    {error && <p className="mad-ops-error" role="alert">{error}</p>}
    {notice && <p className="mad-ops-notice" role="status">{notice}</p>}
    {metrics && <div className="mad-ops-grid">
      <article><small>Execution workers</small><strong>{metrics.workers.fresh}/{metrics.workers.known}</strong><span>{metrics.workers.state} · {metrics.workers.stale} stale</span></article>
      <article><small>Execution queue</small><strong>{metrics.queue.queued} queued</strong><span>{metrics.queue.active} active · {metrics.queue.state}</span></article>
      <article><small>Specialist workers</small><strong>{metrics.specialist_workers.fresh}/{metrics.specialist_workers.known}</strong><span>{metrics.specialist_workers.state} · {metrics.specialist_workers.stale} stale</span></article>
      <article><small>Specialist queue</small><strong>{metrics.specialist_queue.queued} queued</strong><span>{metrics.specialist_queue.running} running · {metrics.specialist_queue.state}</span></article>
      <article><small>Completed · 24h</small><strong>{metrics.executions_24h.completed}</strong><span>{metrics.executions_24h.failed} failed · {metrics.executions_24h.cancelled} cancelled</span></article>
      <article><small>Active alerts</small><strong>{metrics.alerts.length}</strong><span>{metrics.alerts.filter((item) => item.severity === "critical").length} critical</span></article>
    </div>}
    <div className="mad-ops-toolbar mad-ops-incidents-heading">
      <strong>Incidents</strong>
      <label><input type="checkbox" checked={includeResolved} onChange={(event) => setIncludeResolved(event.target.checked)} /> Include resolved</label>
    </div>
    {incidents.length === 0 && !loading && <p className="mad-ops-muted">No incidents in this view.</p>}
    <div className="mad-ops-incidents">
      {incidents.map((incident) => <article className="mad-ops-incident" key={incident.incident_id}>
        <div className="mad-ops-incident-title">
          <span className={"mad-ops-severity " + incident.severity}>{incident.severity}</span>
          <strong>{incident.summary}</strong>
          <span className="mad-ops-status">{incident.status}</span>
        </div>
        <small>{incident.incident_id} · Updated {when(incident.updated_at)} · v{incident.version}</small>
        <p>Runbook: <code>{incident.runbook}</code></p>
        {incident.assignee && <small>Assignee: {incident.assignee}</small>}
        <div className="mad-ops-actions">
          {incident.status === "firing" && <button type="button" disabled={busyIncident === incident.incident_id} onClick={() => void transition(incident, "acknowledge")}>Acknowledge</button>}
          {incident.status !== "resolved" && <button type="button" disabled={busyIncident === incident.incident_id} onClick={() => void transition(incident, "resolve")}>Resolve</button>}
          {incident.status === "resolved" && <button type="button" disabled={busyIncident === incident.incident_id} onClick={() => void transition(incident, "reopen")}>Reopen</button>}
        </div>
      </article>)}
    </div>
    <p className="mad-ops-footnote">Incident changes use version checks and are committed with audit records by the API.</p>
  </section>;
}
