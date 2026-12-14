import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { NexusTask } from "./nexus-tasks";

interface SpecialistModel {
  id: string;
  label: string;
  provider: string;
  is_default: boolean;
  requires_cloud_consent: boolean;
}

interface SpecialistPlanArtifact {
  title: string;
  summary: string;
  steps: Array<{
    id: string;
    title: string;
    description: string;
    acceptance_criteria: string[];
    depends_on: string[];
  }>;
}

interface SpecialistLifecycleEvent {
  event: string;
  occurred_at: string;
  reason?: string | null;
  attempt?: number | null;
  checkpoint_sha256?: string | null;
  artifact_refs: string[];
}

interface SpecialistToolEvent {
  action: string;
  outcome: "started" | "success" | "failure" | "denied";
  occurred_at: string;
  tool_name: string;
  arguments_sha256?: string;
}

interface SpecialistExecutionRun {
  run_id: string;
  task_id: string;
  profile_id: string;
  snapshot_id: string | null;
  snapshot_sha256: string;
  plan_step_id: string | null;
  specialist_agent_id: string | null;
  status: string;
}

interface SpecialistSummary {
  state: "idle" | "running" | "completed" | "finished_with_issues";
  total: number;
  queued: number;
  running: number;
  completed: number;
  failed: number;
  cancelled: number;
  successful: number;
  has_failures: boolean;
  all_terminal: boolean;
  outcomes: Array<{
    child_id: string | null;
    role: string | null;
    status: string | null;
    output_summary: string | null;
    artifact_refs: string[];
  }>;
}

interface SpecialistChild {
  child_id: string;
  plan_artifact: SpecialistPlanArtifact | null;
  consent_id: string | null;
  consent_status: string;
  role: "planner" | "researcher" | "implementer" | "reviewer" | "test_engineer" | string;
  execution_run_id?: string | null;
  capabilities: string[];
  status: string;
  version: number;
  attempt: number;
  output_summary: string | null;
  artifact_refs: string[];
  snapshot_id: string | null;
  snapshot_sha256: string | null;
  index_revision: number | null;
  model_id: string | null;
  cloud_model_consent: boolean;
  events?: SpecialistLifecycleEvent[];
  tool_events?: SpecialistToolEvent[];
  created_at: string;
  updated_at: string;
}

interface Props {
  apiBaseUrl: string;
  organizationId: string;
  projectId: string;
  accessToken: string;
  task: NexusTask;
  models: SpecialistModel[];
  selectedModelId: string;
  onProposalCreated?: (proposalId: string) => void;
}

const ACTIVE_TASK_STATUSES = new Set(["approved", "executing", "validating", "repairing"]);

function specialistBase(apiBaseUrl: string, organizationId: string, projectId: string, taskId: string): string {
  const base = new URL(apiBaseUrl);
  const localHttp = base.protocol === "http:" &&
    (base.hostname === "localhost" || base.hostname === "127.0.0.1" || base.hostname === "[::1]");
  if ((base.protocol !== "https:" && !localHttp) || base.username || base.password || base.search || base.hash) {
    throw new TypeError("A secure NEXUS API URL is required.");
  }
  return `${base.toString().replace(/\/+$/, "")}/api/v1/organizations/${encodeURIComponent(organizationId)}/projects/${encodeURIComponent(projectId)}/nexus/tasks/${encodeURIComponent(taskId)}/specialists`;
}

async function requestJson<T>(
  url: string,
  token: string,
  method: "GET" | "POST",
  body?: Record<string, unknown>,
): Promise<T> {
  const response = await fetch(url, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/json",
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    ...(body ? { body: JSON.stringify(body) } : {}),
    cache: "no-store",
    credentials: "omit",
    redirect: "error",
  });
  const raw = await response.text();
  if (raw.length > 32_000) throw new Error("NEXUS specialist response exceeded the safe size limit.");
  let payload: unknown;
  try { payload = raw ? JSON.parse(raw) : {}; } catch { throw new Error("NEXUS returned an invalid specialist response."); }
  if (!response.ok) {
    const record = payload && typeof payload === "object" ? payload as Record<string, unknown> : {};
    const detail = record.detail && typeof record.detail === "object"
      ? record.detail as Record<string, unknown> : record;
    const message = typeof detail.message === "string" ? detail.message
      : typeof detail.code === "string" ? detail.code.replaceAll("_", " ").toLowerCase()
      : "The specialist request was rejected.";
    throw new Error(message);
  }
  return payload as T;
}

export function NexusSpecialistPanel({
  apiBaseUrl, organizationId, projectId, accessToken, task, models, selectedModelId,
  onProposalCreated,
}: Props) {
  const [children, setChildren] = useState<SpecialistChild[]>([]);
  const [summary, setSummary] = useState<SpecialistSummary | null>(null);
  const [role, setRole] = useState<"planner" | "researcher" | "implementer" | "reviewer" | "test_engineer">("researcher");
  const [executionRuns, setExecutionRuns] = useState<SpecialistExecutionRun[]>([]);
  const [selectedExecutionRunIds, setSelectedExecutionRunIds] = useState<string[]>([]);
  const [goal, setGoal] = useState(task.goal.slice(0, 2_000));
  const [modelId, setModelId] = useState(selectedModelId);
  const [cloudConsent, setCloudConsent] = useState(false);
  const [localProposalConsent, setLocalProposalConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const onProposalCreatedRef = useRef(onProposalCreated);
  const notifiedProposalIdsRef = useRef(new Set<string>());
  const initializedChildrenRef = useRef(false);
  const parentSelectedModelRef = useRef(selectedModelId);

  const base = useMemo(
    () => specialistBase(apiBaseUrl, organizationId, projectId, task.task_id),
    [apiBaseUrl, organizationId, projectId, task.task_id],
  );
  const executionsUrl = useMemo(
    () => base.replace(/\/nexus\/tasks\/[^/]+\/specialists$/, "/executions"),
    [base],
  );
  const isTestEngineer = role === "test_engineer";
  const selectedModel = models.find((item) => item.id === modelId);
  const cloudConsentRequired = !isTestEngineer && (selectedModel?.requires_cloud_consent ?? true);
  const requiresLocalProposalConsent = role === "implementer" && !cloudConsentRequired;
  const eligibleExecutionRuns = useMemo(
    () => executionRuns.filter((run) =>
      run.task_id === task.task_id && run.status === "queued"
      && Boolean(run.plan_step_id) && Boolean(run.snapshot_id) && Boolean(run.snapshot_sha256)
      && !run.specialist_agent_id,
    ),
    [executionRuns, task.task_id],
  );
  const canDispatch = ACTIVE_TASK_STATUSES.has(task.status) && Boolean(goal.trim())
    && (isTestEngineer
      ? selectedExecutionRunIds.length > 0
        && selectedExecutionRunIds.length <= Math.max(0, 8 - children.length)
        && selectedExecutionRunIds.every((id) => eligibleExecutionRuns.some((run) => run.run_id === id))
      : Boolean(modelId) && (!cloudConsentRequired || cloudConsent)
        && (!requiresLocalProposalConsent || localProposalConsent));

  const refreshExecutionRuns = useCallback(async () => {
    try {
      const result = await requestJson<{ runs: SpecialistExecutionRun[] }>(
        `${executionsUrl}?limit=100`, accessToken, "GET",
      );
      setExecutionRuns(Array.isArray(result.runs) ? result.runs : []);
    } catch (cause) {
      setExecutionRuns([]);
      setError(cause instanceof Error ? cause.message : "Approved execution runs could not be loaded.");
    }
  }, [executionsUrl, accessToken]);

  const refresh = useCallback(async (quiet = false): Promise<SpecialistChild[] | null> => {
    if (!quiet) setLoading(true);
    setError("");
    try {
      const result = await requestJson<{ children: SpecialistChild[]; summary?: SpecialistSummary }>(base, accessToken, "GET");
      if (!Array.isArray(result.children)) throw new Error("NEXUS returned an invalid specialist list.");
      setChildren(result.children);
      setSummary(result.summary ?? null);
      if (!initializedChildrenRef.current) {
        for (const item of result.children) {
          for (const proposalId of item.artifact_refs ?? []) {
            notifiedProposalIdsRef.current.add(proposalId);
          }
        }
        initializedChildrenRef.current = true;
      } else {
        for (const item of result.children) {
          for (const proposalId of item.artifact_refs ?? []) {
            if (notifiedProposalIdsRef.current.has(proposalId)) continue;
            notifiedProposalIdsRef.current.add(proposalId);
            onProposalCreatedRef.current?.(proposalId);
          }
        }
      }
      return result.children;
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Specialist status could not be loaded.");
      return null;
    } finally {
      if (!quiet) setLoading(false);
    }
  }, [base, accessToken]);

  useEffect(() => {
    onProposalCreatedRef.current = onProposalCreated;
  }, [onProposalCreated]);

  useEffect(() => {
    setGoal(task.goal.slice(0, 2_000));
    setExecutionRuns([]);
    setSelectedExecutionRunIds([]);
    initializedChildrenRef.current = false;
    notifiedProposalIdsRef.current.clear();
    setCloudConsent(false);
    setLocalProposalConsent(false);
    void refresh();
  }, [task.task_id, task.goal, refresh]);

  useEffect(() => {
    if (role === "test_engineer") void refreshExecutionRuns();
  }, [role, task.task_id, refreshExecutionRuns]);

  useEffect(() => {
    const eligibleIds = new Set(eligibleExecutionRuns.map((run) => run.run_id));
    setSelectedExecutionRunIds((current) => current.filter((id) => eligibleIds.has(id)));
  }, [eligibleExecutionRuns]);

  useEffect(() => {
    if (!children.some((child) => child.status === "queued" || child.status === "running")) return;
    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible") void refresh(true);
    }, 5_000);
    return () => window.clearInterval(timer);
  }, [children, refresh]);

  useEffect(() => {
    setCloudConsent(false);
    setLocalProposalConsent(false);
  }, [selectedModelId, task.task_id]);

  useEffect(() => {
    if (parentSelectedModelRef.current !== selectedModelId) {
      parentSelectedModelRef.current = selectedModelId;
      setModelId(models.some((item) => item.id === selectedModelId) ? selectedModelId : "");
      setCloudConsent(false);
      setLocalProposalConsent(false);
    } else if (!models.some((item) => item.id === modelId)) {
      setModelId(
        models.some((item) => item.id === selectedModelId)
          ? selectedModelId
          : models.find((item) => item.is_default)?.id ?? models[0]?.id ?? "",
      );
    }
  }, [models, selectedModelId, modelId]);

  async function spawnSpecialist() {
    if (!canDispatch || busy) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      if (isTestEngineer) {
        let consentId: string | null = null;
        const created: string[] = [];
        try {
          const consent = await requestJson<{ consent_id: string }>(
            `${base}/consent`, accessToken, "POST",
            {
              expected_task_version: task.version,
              roles: ["test_engineer"],
              child_limit: selectedExecutionRunIds.length,
              expires_in_seconds: 3_600,
            },
          );
          if (!consent.consent_id) throw new Error("NEXUS did not return a specialist consent ID.");
          consentId = consent.consent_id;
          for (const executionRunId of selectedExecutionRunIds) {
            const child = await requestJson<{ child_id: string; status: string }>(
              base, accessToken, "POST",
              {
                consent_id: consent.consent_id,
                role: "test_engineer",
                goal: goal.trim(),
                model_id: "test-runner",
                cloud_model_consent: false,
                local_model_storage_consent: false,
              },
            );
            await requestJson(
              `${base}/${encodeURIComponent(child.child_id)}/execution-run`,
              accessToken, "POST", { execution_run_id: executionRunId },
            );
            created.push(child.child_id);
          }
        } catch (cause) {
          if (consentId) {
            try {
              await requestJson(
                `${base}/consent/${encodeURIComponent(consentId)}/revoke`,
                accessToken, "POST",
              );
            } catch {
              // Preserve the original error; any partially-created child remains visible for owner revocation.
            }
          }
          setSelectedExecutionRunIds([]);
          await Promise.all([refresh(), refreshExecutionRuns()]);
          throw cause;
        }
        setSelectedExecutionRunIds([]);
        await Promise.all([refresh(), refreshExecutionRuns()]);
        setNotice(
          `Spawned ${created.length} test-engineer child agent(s) for approved runs. The isolated worker will claim each when its dependency gate is ready.`,
        );
      } else {
        const consent = await requestJson<{ consent_id: string }>(
          `${base}/consent`, accessToken, "POST",
          {
            expected_task_version: task.version,
            roles: [role],
            child_limit: 1,
            expires_in_seconds: 3_600,
          },
        );
        if (!consent.consent_id) throw new Error("NEXUS did not return a specialist consent ID.");
        const child = await requestJson<{ child_id: string; status: string }>(
          base, accessToken, "POST",
          {
            consent_id: consent.consent_id,
            role,
            goal: goal.trim(),
            model_id: modelId,
            cloud_model_consent: cloudConsent,
            local_model_storage_consent: localProposalConsent,
          },
        );
        setNotice(`Specialist ${child.child_id} was queued. The worker will claim it when its pinned context and lease checks pass.`);
        await refresh();
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Specialist could not be spawned.");
    } finally {
      setBusy(false);
    }
  }

  async function revokeConsent(consentId: string) {
    if (!consentId || busy) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await requestJson<{ status: string }>(
        `${base}/consent/${encodeURIComponent(consentId)}/revoke`,
        accessToken, "POST",
      );
      setNotice("Specialist consent revoked. Queued children are cancelled and active leases are fenced.");
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Specialist consent could not be revoked.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="nexus-specialist-panel" aria-label="NEXUS specialist agents">
      <div className="nexus-task-heading">
        <strong>SPECIALIST AGENTS</strong>
        <span>{children.length} child{children.length === 1 ? "" : "ren"}</span>
        <button type="button" className="nexus-secondary-button" onClick={() => void refresh()} disabled={loading || busy}>
          {loading ? "Refreshing…" : "Refresh"}
        </button>
      </div>
      {summary && summary.total > 0 && (
        <div className="nexus-specialist-summary" role="status" aria-live="polite">
          <strong>Team outcome · {summary.state.replaceAll("_", " ")}</strong>
          <span>{summary.successful} completed · {summary.queued} queued · {summary.running} running · {summary.failed} failed · {summary.cancelled} cancelled</span>
          {summary.has_failures && <small>One or more specialist children did not complete successfully. Review each child result before continuing.</small>}
          {summary.all_terminal && !summary.has_failures && <small>All specialist children have reached a terminal state.</small>}
        </div>
      )}
      <p className="nexus-task-safety">
        Planner children submit review-only plans; researchers inspect the pinned repository. Implementers may read secret-redacted test/build/lint evidence for this same task and immutable snapshot before proposing owner-review patches. Reviewers may read the same evidence to assess results. Test engineers may execute only a pre-existing owner-approved plan-step run through the isolated sandbox. No arbitrary shell, model-created runs, direct workspace writes or automatic merge-back.
      </p>
      <label>
        Specialist role
        <select value={role} disabled={busy} onChange={(event) => {
          setRole(event.target.value as "planner" | "researcher" | "implementer" | "reviewer" | "test_engineer");
          setCloudConsent(false);
          setLocalProposalConsent(false);
        }}>
          <option value="planner">Planner · create a review-only task plan</option>
          <option value="researcher">Researcher · inspect and investigate</option>
          <option value="implementer">Implementer · prepare an owner-review patch proposal</option>
          <option value="reviewer">Reviewer · inspect repository and execution evidence</option>
          <option value="test_engineer">Test engineer · run an approved test/build/lint step</option>
        </select>
      </label>
      <label>
        Specialist goal
        <textarea value={goal} maxLength={2_000} rows={3} disabled={busy}
          onChange={(event) => setGoal(event.target.value)} />
      </label>
      {isTestEngineer ? (
        <>
          <fieldset className="nexus-specialist-consent" disabled={busy || eligibleExecutionRuns.length === 0 || children.length >= 8}>
            <legend>Owner-approved execution runs · {Math.max(0, 8 - children.length)} child slots remaining</legend>
            {eligibleExecutionRuns.map((run) => (
              <label key={run.run_id}>
                <input
                  type="checkbox"
                  checked={selectedExecutionRunIds.includes(run.run_id)}
                  disabled={!selectedExecutionRunIds.includes(run.run_id)
                    && selectedExecutionRunIds.length >= Math.max(0, 8 - children.length)}
                  onChange={(event) => setSelectedExecutionRunIds((current) =>
                    event.target.checked
                      ? [...current, run.run_id]
                      : current.filter((id) => id !== run.run_id),
                  )}
                />
                {run.plan_step_id} · {run.profile_id} · {run.run_id.slice(0, 8)}
              </label>
            ))}
            {eligibleExecutionRuns.length === 0 && <p>No queued, unbound approved plan-step runs.</p>}
          </fieldset>
          <p className="nexus-task-safety">
            This role does not call a model. Select one or more queued, owner-requested runs for this task and pinned snapshots. Each child is separately consented and bound; dependency gates and server-approved profiles still apply.
          </p>
        </>
      ) : (
      <>
      <label>
        Model
        <select value={modelId} disabled={busy || models.length === 0}
          onChange={(event) => {
            setModelId(event.target.value);
            setCloudConsent(false);
            setLocalProposalConsent(false);
          }}>
          {models.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
          {models.length === 0 && <option value="">No configured model</option>}
        </select>
      </label>
      {cloudConsentRequired ? (
        <label className="nexus-specialist-consent">
          <input type="checkbox" checked={cloudConsent} disabled={busy}
            onChange={(event) => setCloudConsent(event.target.checked)} />
          I explicitly approve sending this task goal, pinned repository context{role === "reviewer" || role === "implementer" ? ", and same-task secret-redacted execution evidence" : ""} to the selected remote cloud model.
        </label>
      ) : (
        <p className="nexus-task-safety">This model is configured as loopback-local. Repository context stays on the local model endpoint.</p>
      )}
      </>
      )}
      {requiresLocalProposalConsent && (
        <label className="nexus-specialist-consent">
          <input type="checkbox" checked={localProposalConsent} disabled={busy}
            onChange={(event) => setLocalProposalConsent(event.target.checked)} />
          I explicitly approve storing a local-model patch proposal on the ODEI server for owner review. This does not apply code.
        </label>
      )}
      <div className="nexus-specialist-actions">
        <button type="button" className="nexus-secondary-button" onClick={() => void spawnSpecialist()}
          disabled={!canDispatch || busy || (!isTestEngineer && models.length === 0)}>
          {busy ? "Working…" : "Spawn specialist"}
        </button>
      </div>
      {!ACTIVE_TASK_STATUSES.has(task.status) && (
        <p className="nexus-task-safety">Approve the parent task plan before spawning a specialist.</p>
      )}
      {error && <p className="nexus-error" role="alert">{error}</p>}
      {notice && <p className="nexus-task-safety" role="status">{notice}</p>}
      {children.length > 0 && (
        <ul className="nexus-specialist-list">
          {children.map((child) => {
            const childConsentId = child.consent_id;
            return (
            <li key={child.child_id}>
              <div className="nexus-task-heading">
                <strong>{child.role} · {child.child_id.slice(0, 8)}</strong>
                <span>{child.status.replaceAll("_", " ")}</span>
              </div>
              <small>{child.role === "test_engineer" ? "Approved execution run: " + (child.execution_run_id ?? "binding pending") : "Model: " + (child.model_id ?? "legacy")} · Attempt {child.attempt} · Index revision {child.index_revision ?? "—"}</small>
              {child.snapshot_sha256 && <small>Snapshot: {child.snapshot_sha256.slice(0, 16)}…</small>}
              {child.output_summary && <p>{child.output_summary}</p>}
              {(child.tool_events?.length ?? 0) > 0 && (
                <ol className="nexus-specialist-events" aria-label={`${child.role} tool activity`}>
                  {(child.tool_events ?? []).map((event, index) => (
                    <li key={`${event.action}-${event.occurred_at}-${index}`}>
                      <time dateTime={event.occurred_at}>{new Date(event.occurred_at).toLocaleTimeString()}</time>
                      <span>{event.tool_name} · {event.action.replace("nexus.tool.", "")}</span>
                      <small>{event.outcome}</small>
                    </li>
                  ))}
                </ol>
              )}
                            {(child.events?.length ?? 0) > 0 && (
                <ol className="nexus-specialist-events" aria-label={`${child.role} lifecycle events`}>
                  {(child.events ?? []).map((event, index) => (
                    <li key={`${event.event}-${event.occurred_at}-${index}`}>
                      <time dateTime={event.occurred_at}>{new Date(event.occurred_at).toLocaleTimeString()}</time>
                      <span>{event.event.replace(/^specialist\\./, "").replaceAll(".", " ").replaceAll("_", " ")}</span>
                      {event.reason && <small>{event.reason.replaceAll("_", " ")}</small>}
                      {event.attempt && <small>Attempt {event.attempt}</small>}
                    </li>
                  ))}
                </ol>
              )}
              {child.artifact_refs.length > 0 && (
                <p>Review-only proposal ID: {child.artifact_refs.join(", ")}</p>
              )}
              {child.plan_artifact && (
                <div className="nexus-specialist-plan">
                  <strong>Plan proposal · {child.plan_artifact.title}</strong>
                  <p>{child.plan_artifact.summary}</p>
                  <ol>
                    {child.plan_artifact.steps.map((step) => (
                      <li key={step.id}>
                        <strong>{step.title}</strong>
                        <p>{step.description}</p>
                        <small>Acceptance: {step.acceptance_criteria.join(" · ")}</small>
                        {step.depends_on.length > 0 && <small>Depends on: {step.depends_on.join(", ")}</small>}
                      </li>
                    ))}
                  </ol>
                  <small>Review-only artifact. It has not changed the parent task or executed anything.</small>
                </div>
              )}
              {child.consent_status === "active" && childConsentId && (
                <button type="button" className="nexus-secondary-button"
                  onClick={() => void revokeConsent(childConsentId)} disabled={busy}>
                  Revoke this child's consent
                </button>
              )}
            </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
