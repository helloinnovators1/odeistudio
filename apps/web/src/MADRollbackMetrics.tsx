import { useCallback, useEffect, useMemo, useState } from "react";
import { getWorkspaceRollbackMetrics, type WorkspaceRollbackMetrics } from "./companion";

interface Props {
  token: string;
  workspaceId: string;
}

function formatDuration(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined || !Number.isFinite(seconds)) return "—";
  return seconds < 1 ? (seconds * 1000).toFixed(1) + " ms" : seconds.toFixed(2) + " s";
}

export default function MADRollbackMetrics({ token, workspaceId }: Props) {
  const [metrics, setMetrics] = useState<WorkspaceRollbackMetrics | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const refresh = useCallback(async (signal?: AbortSignal) => {
    setBusy(true);
    setError("");
    try {
      const result = await getWorkspaceRollbackMetrics(token, workspaceId, signal);
      if (!signal?.aborted) setMetrics(result);
    } catch (cause) {
      if (!signal?.aborted) setError(cause instanceof Error ? cause.message : "Rollback telemetry could not be loaded.");
    } finally {
      if (!signal?.aborted) setBusy(false);
    }
  }, [token, workspaceId]);

  useEffect(() => {
    const controller = new AbortController();
    void refresh(controller.signal);
    return () => controller.abort();
  }, [refresh]);

  const failureProfiles = useMemo(() => {
    const counts = new Map<string, number>();
    for (const event of metrics?.events ?? []) {
      const key = event.state === "conflict" ? "Recovery conflicts" : "Compensating rollbacks";
      counts.set(key, (counts.get(key) ?? 0) + 1);
    }
    return [...counts.entries()];
  }, [metrics]);

  return (
    <section className="mad-rollback" aria-labelledby="mad-rollback-title">
      <div className="mad-rollback-heading">
        <div>
          <h2 id="mad-rollback-title">Operational rollback &amp; recovery telemetry</h2>
          <p className="settings-note">Metrics are read from this selected workspace’s durable transaction journal. No sample or synthetic events are displayed.</p>
        </div>
        <button type="button" disabled={busy} onClick={() => void refresh()}>{busy ? "Refreshing…" : "Refresh"}</button>
      </div>
      {error && <p role="alert" className="mac-demo-error">{error}</p>}
      {metrics && !metrics.available && (
        <p className="mad-rollback-empty" role="status">{metrics.reason ?? "Durable rollback telemetry is not configured for this companion session."}</p>
      )}
      {metrics?.available && <>
        <div className="mad-rollback-cards">
          <article><span>Rollback / recovery events</span><strong>{metrics.rollback_events ?? 0}</strong><small>{metrics.complete ? "Complete journal sample" : "Latest " + metrics.sample_limit + " transactions"}</small></article>
          <article><span>Files reverted</span><strong>{metrics.reverted_file_count ?? 0}</strong><small>Recorded in durable receipts</small></article>
          <article><span>Mean recovery duration</span><strong>{formatDuration(metrics.mean_recovery_seconds)}</strong><small>{metrics.mean_recovery_seconds == null ? "No completed recovery samples" : "Completed recovery events"}</small></article>
          <article><span>Unresolved conflicts</span><strong>{metrics.conflicted_transactions ?? 0}</strong><small>Journal state: conflict</small></article>
        </div>
        <div className="mad-rollback-breakdown">
          <div><h3>Recovery profile</h3><p className="settings-note">The current journal does not persist agent identity, so this view reports transaction outcomes and does not attribute failures to individual agents.</p>
            {failureProfiles.length ? <ul>{failureProfiles.map(([label, count]) => <li key={label}><span>{label}</span><strong>{count}</strong></li>)}</ul> : <p>No rollback or recovery events recorded.</p>}
            <p className="settings-note">Transactions: {metrics.transactions ?? 0} · Committed: {metrics.committed_transactions ?? 0} · Pending: {metrics.pending_transactions ?? 0}</p>
          </div>
          <div><h3>NEXUS recovery execution trail</h3>
            {metrics.events?.length ? <div className="mad-rollback-table-wrap"><table><thead><tr><th>Event</th><th>Timestamp (UTC)</th><th>Files</th><th>Diagnostic</th><th>Risk</th></tr></thead><tbody>
              {metrics.events.map((event) => <tr key={event.id}><td><code>{event.id}</code></td><td>{event.timestamp}</td><td>{[...event.files, ...event.failed_files].join(", ") || "—"}</td><td>{event.trigger_reason}</td><td><span className={"mad-risk mad-risk-" + event.impact_score.toLowerCase()}>{event.impact_score}</span></td></tr>)}
            </tbody></table></div> : <p>No rollback events have been recorded for this workspace.</p>}
          </div>
        </div>
        <p className="settings-note">Source: {metrics.source}. Recovery duration is measured from journal prepare to terminal recovery receipt; it is not an end-to-end agent MTTR. Event history is limited to the latest {metrics.sample_limit} transactions.</p>
      </>}
    </section>
  );
}
