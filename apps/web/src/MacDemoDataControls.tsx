import { useCallback, useEffect, useState } from "react";
import {
  getDemoDataState, getDemoDataFixtures, removeDemoData, seedDemoData, updateDemoDataSettings,
  type MacDemoDataState, type MacDemoFixturePreview,
} from "./mac-demo-data";

interface Props { apiBase: string; token: string; }

export default function MacDemoDataControls({ apiBase, token }: Props) {
  const [state, setState] = useState<MacDemoDataState | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [preview, setPreview] = useState<MacDemoFixturePreview | null>(null);
  const [previewBusy, setPreviewBusy] = useState(false);
  const refresh = useCallback(async () => {
    setBusy(true); setError(""); setNotice("");
    try { setState(await getDemoDataState(apiBase, token)); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not load MAC demo-data state."); }
    finally { setBusy(false); }
  }, [apiBase, token]);
  useEffect(() => { void refresh(); }, [refresh]);
  const action = async (work: () => Promise<MacDemoDataState>, message: string) => {
    setBusy(true); setError(""); setNotice(""); setPreview(null);
    try { setState(await work()); setNotice(message); }
    catch (e) { setError(e instanceof Error ? e.message : "MAC operation failed."); }
    finally { setBusy(false); }
  };
  const previewFixtures = async () => { setPreviewBusy(true); setError(""); try { setPreview(await getDemoDataFixtures(apiBase, token)); } catch (e) { setError(e instanceof Error ? e.message : "Could not preview synthetic fixtures."); } finally { setPreviewBusy(false); } };
  if (!apiBase) return <p className="settings-note">MAC demo-data controls are unavailable: configure VITE_ODEI_API_BASE_URL.</p>;
  return <section className="mac-demo-controls" aria-labelledby="mac-demo-title">
    <h2 id="mac-demo-title">Synthetic demo fixtures</h2>
    <p className="settings-note">Platform-operator controls. Synthetic records only. All mutations are server-authorized and audited.</p>
    {busy && <p role="status">Working…</p>}
    {error && <p role="alert" className="mac-demo-error">{error}</p>}
    {notice && <p role="status" className="mac-demo-notice">{notice}</p>}
    {state && <>
      <dl className="mac-demo-state">
        <div><dt>Fixture records</dt><dd>{state.fixture_count}</dd></div>
        <div><dt>Seeded</dt><dd>{state.seeded ? "Yes" : "No"}</dd></div>
        <div><dt>Enabled</dt><dd>{state.enabled ? "ON" : "OFF"}</dd></div>
        <div><dt>Visibility</dt><dd>{state.hidden ? "Hidden" : "Visible"}</dd></div>
      </dl>
      <div className="mac-demo-actions">
        <button type="button" disabled={busy} onClick={() => void action(() => seedDemoData(apiBase, token), "Synthetic demo fixtures seeded/refreshed.")}>Seed / refresh</button>
        <button type="button" disabled={busy || !state.seeded} onClick={() => void action(() => updateDemoDataSettings(apiBase, token, { enabled: !state.enabled }), state.enabled ? "Demo data disabled." : "Demo data enabled.")}>{state.enabled ? "Turn OFF" : "Turn ON"}</button>
        <button type="button" disabled={busy} onClick={() => void action(() => updateDemoDataSettings(apiBase, token, { hidden: !state.hidden }), state.hidden ? "Demo data unhidden." : "Demo data hidden.")}>{state.hidden ? "Unhide" : "Hide"}</button>
        <button type="button" disabled={busy || !state.fixture_count} onClick={() => { if (window.confirm("Remove all synthetic demo fixtures? This cannot be undone. It will also turn demo data OFF and hide it.")) void action(() => removeDemoData(apiBase, token), "Demo fixtures removed; data is disabled and hidden."); }}>Remove all</button>
        <button type="button" disabled={busy} onClick={() => void refresh()}>Refresh status</button>
        <button type="button" disabled={busy || previewBusy} onClick={() => void previewFixtures()}>{previewBusy ? "Loading preview…" : "Preview fixtures"}</button>
      </div>
    </>}
    {preview && <section className="mac-demo-preview" aria-label="Synthetic demo fixture preview">
      <h3>Fixture preview · {preview.fixtures.length} records</h3>
      <p className="settings-note">Configured demo mode: {preview.configured_visible ? "ON" : "OFF"}. Product modules are not yet universally wired to these flags; MAC preview is read-only and available when hidden.</p>
      <ul>{preview.fixtures.map(fixture => <li key={fixture._id}><strong>{fixture.kind.replace(/_/g, " ")}</strong> · {String(fixture.name ?? fixture.title ?? fixture.profile ?? fixture._id)} <span className="mac-demo-label">Synthetic demo</span></li>)}</ul>
    </section>}
  </section>;
}
