import { useEffect, useState } from "react";

type BuildTask = "web:install" | "web:test" | "web:build";
type BuildState = {
  status: string; task: string | null; startedAt: string | null;
  finishedAt: string | null; exitCode: number | null; output: string;
};
const TASKS: Array<{ id: BuildTask; label: string }> = [
  { id: "web:install", label: "Install web dependencies" },
  { id: "web:test", label: "Run web tests" },
  { id: "web:build", label: "Build web app" },
];

export function LocalBuildRunner() {
  const desktop = window.odeiDesktop;
  const supportsBuildRunner = Boolean(
    desktop
    && typeof desktop.workspace?.checkoutODEI === "function"
    && typeof desktop.build?.run === "function"
    && typeof desktop.build?.status === "function"
    && typeof desktop.build?.onState === "function"
  );
  const [workspace, setWorkspace] = useState("");
  const [checkoutReady, setCheckoutReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [state, setState] = useState<BuildState>({
    status: "idle", task: null, startedAt: null, finishedAt: null, exitCode: null, output: "",
  });
  useEffect(() => {
    if (!desktop || !supportsBuildRunner) return;
    let active = true;
    void desktop.workspace.current().then((current) => {
      if (active && current) setWorkspace(current.name);
    }).catch(() => undefined);
    void desktop.build.status().then((current) => {
      if (active) setState(current);
    }).catch(() => undefined);
    const unsubscribe = desktop.build.onState((next) => {
      if (active) setState(next);
    });
    return () => { active = false; unsubscribe(); };
  }, [desktop, supportsBuildRunner]);
  if (!desktop || !supportsBuildRunner) return null;

  const checkout = async () => {
    setBusy(true); setMessage("");
    try {
      const result = await desktop.workspace.checkoutODEI();
      setWorkspace(result.name);
      setCheckoutReady(result.repository === "helloinnovators1/odeistudio" && result.branch === "main");
      window.dispatchEvent(new Event("odei:workspace-changed"));
      setMessage(`Checked out ${result.repository} (${result.branch}) locally.`);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Local checkout failed.");
    } finally { setBusy(false); }
  };
  const run = async (task: BuildTask) => {
    setBusy(true); setMessage("");
    try {
      const result = await desktop.build.run(task);
      setState(result);
      setMessage(result.status === "succeeded"
        ? `${task} completed successfully.`
        : `${task} failed (exit ${result.exitCode ?? "unknown"}).`);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Local build task failed.");
    } finally { setBusy(false); }
  };
  return (
    <section className="nexus-workspace-search" aria-label="Local checkout and build runner">
      <div className="nexus-workspace-search-row">
        <strong>LOCAL CHECKOUT & BUILD RUNNER</strong>
        <button type="button" onClick={() => void checkout()} disabled={busy}>
          {busy ? "Working…" : checkoutReady ? "Update ODEI checkout" : "Checkout ODEI Studio"}
        </button>
      </div>
      <p className="nexus-muted">
        {workspace ? `Selected local workspace: ${workspace}` : "Clone the ODEI Studio main branch into this device's app workspace."}
      </p>
      <div className="nexus-workspace-search-row">
        {TASKS.map((task) => (
          <button key={task.id} type="button" onClick={() => void run(task.id)}
            disabled={busy || !checkoutReady || state.status === "running"}>
            {task.label}
          </button>
        ))}
      </div>
      <p className="nexus-muted" role="status">
        {state.status === "running" ? `Running ${state.task}…` : state.task ? `${state.task}: ${state.status}` : "No local build has run yet."}
      </p>
      {message && <p className={state.status === "failed" ? "nexus-error" : "nexus-muted"} role="status">{message}</p>}
      {state.output && <pre style={{ maxHeight: 220, overflow: "auto", whiteSpace: "pre-wrap", fontSize: 11 }}>{state.output}</pre>}
      <p className="nexus-muted">Only the fixed ODEI repository and approved web install/test/build tasks are enabled. Arbitrary shell commands are not accepted by this runner.</p>
    </section>
  );
}
