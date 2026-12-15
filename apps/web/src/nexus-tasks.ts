import { NexusChatTransportError } from "./nexus-chat";

export interface NexusTaskStep {
  id: string;
  capability_id: string | null;
  execution_id: string | null;
  idempotency_key: string | null;
  evidence_refs: string[];
  title: string;
  description: string;
  depends_on: string[];
  acceptance_criteria: string[];
  verified_criteria: string[];
  status: "blocked" | "ready" | "running" | "validating" | "succeeded" | "failed" | "cancelled";
  attempts: number;
  output_summary: string | null;
  updated_at: string | null;
}

export interface NexusTaskFinalReport {
  outcome: "review_ready" | "failed" | "cancelled" | "expired";
  summary: string;
  generated_at: string;
  steps: Array<{ id: string; title: string; status: string; attempts: number;
    verified_criteria: string[]; evidence_refs: string[]; output_summary: string | null; execution_id: string | null }>;
  evidence_refs: string[];
  unresolved_criteria: string[];
}

export interface NexusTask {
  task_id: string;
  organization_id: string;
  project_id: string;
  owner_id: string;
  goal: string;
  conversation_id: string | null;
  status: string;
  plan: string | null;
  plan_steps: NexusTaskStep[];
  final_report: NexusTaskFinalReport | null;
  repair_iterations: number;
  autonomous_continuation?: { enabled: boolean; granted_at: string | null; revoked_at: string | null; workspace_upload_consent: boolean; execution_consent: boolean };
  version: number;
  created_at: string | null;
  updated_at: string | null;
}

function normalizeBase(value: string): string {
  let url: URL;
  try { url = new URL(value); } catch { throw new TypeError("A valid NEXUS API base URL is required."); }
  const localHttp = url.protocol === "http:" &&
    (url.hostname === "localhost" || url.hostname === "127.0.0.1" || url.hostname === "[::1]");
  if ((url.protocol !== "https:" && !localHttp) || url.username || url.password || url.search || url.hash) {
    throw new TypeError("NEXUS API must use HTTPS (or loopback HTTP) without URL credentials or query parameters.");
  }
  return url.toString().replace(/\/+$/, "");
}

function requireIdentifier(value: string, label: string): string {
  const identifier = value.trim();
  if (!/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$/.test(identifier)) {
    throw new TypeError(label + " must be a valid identifier.");
  }
  return identifier;
}

function validateTask(value: unknown): NexusTask {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new NexusChatTransportError("NEXUS returned an invalid task.", 200);
  }
  const item = value as Record<string, unknown>;
  const repairIterations = item.repair_iterations === undefined ? 0 : item.repair_iterations;
  if (typeof repairIterations !== "number" || !Number.isInteger(repairIterations) || repairIterations < 0 || repairIterations > 3) {
    throw new NexusChatTransportError("NEXUS returned an invalid repair budget counter.", 200);
  }
  const rawReport = item.final_report ?? null;
  let finalReport: NexusTaskFinalReport | null = null;
  if (rawReport !== null) {
    if (!rawReport || typeof rawReport !== "object" || Array.isArray(rawReport)) {
      throw new NexusChatTransportError("NEXUS returned an invalid final report.", 200);
    }
    const report = rawReport as Record<string, unknown>;
    if (typeof report.outcome !== "string" || !["review_ready", "failed", "cancelled", "expired"].includes(report.outcome)
      || typeof report.summary !== "string" || report.summary.length > 2_000
      || typeof report.generated_at !== "string" || !Number.isFinite(Date.parse(report.generated_at))
      || !Array.isArray(report.steps) || report.steps.length < 1 || report.steps.length > 12
      || !Array.isArray(report.evidence_refs) || !report.evidence_refs.every((value) => typeof value === "string")
      || !Array.isArray(report.unresolved_criteria) || !report.unresolved_criteria.every((value) => typeof value === "string")) {
      throw new NexusChatTransportError("NEXUS returned an invalid final report contract.", 200);
    }
    const reportSteps = report.steps.map((raw) => {
      if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
        throw new NexusChatTransportError("NEXUS returned an invalid final report step.", 200);
      }
      const step = raw as Record<string, unknown>;
      if (typeof step.id !== "string" || typeof step.title !== "string" || typeof step.status !== "string"
        || typeof step.attempts !== "number" || !Number.isInteger(step.attempts) || step.attempts < 0 || step.attempts > 4
        || !Array.isArray(step.verified_criteria) || !step.verified_criteria.every((value) => typeof value === "string")
        || !Array.isArray(step.evidence_refs) || !step.evidence_refs.every((value) => typeof value === "string")
        || !(typeof step.output_summary === "string" || step.output_summary === null)
        || !(typeof step.execution_id === "string" || step.execution_id === null)) {
        throw new NexusChatTransportError("NEXUS returned an invalid final report step contract.", 200);
      }
      return step;
    });
    finalReport = { ...report, steps: reportSteps } as NexusTaskFinalReport;
  }
  const rawSteps = item.plan_steps === undefined ? [] : item.plan_steps;
  if (!Array.isArray(rawSteps) || rawSteps.length > 12) {
    throw new NexusChatTransportError("NEXUS returned invalid structured plan steps.", 200);
  }
  const planSteps = rawSteps.map((raw): NexusTaskStep => {
    if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
      throw new NexusChatTransportError("NEXUS returned an invalid plan step.", 200);
    }
    const step = raw as Record<string, unknown>;
    const acceptanceCriteria = step.acceptance_criteria;
    const statuses = ["blocked", "ready", "running", "validating", "succeeded", "failed", "cancelled"];
    const evidenceRefs = step.evidence_refs === undefined ? [] : step.evidence_refs;
    if (typeof step.id !== "string" || !/^[a-z][a-z0-9_-]{0,63}$/.test(step.id)
      || !(typeof step.capability_id === "string" || step.capability_id === null || step.capability_id === undefined)
      || !(typeof step.execution_id === "string" || step.execution_id === null || step.execution_id === undefined)
      || !(typeof step.idempotency_key === "string" || step.idempotency_key === null || step.idempotency_key === undefined)
      || !Array.isArray(evidenceRefs) || !evidenceRefs.every((value) => typeof value === "string")
      || typeof step.title !== "string" || step.title.length > 120
      || typeof step.description !== "string" || step.description.length > 2_000
      || !Array.isArray(step.depends_on) || step.depends_on.length > 11
      || !step.depends_on.every((value) => typeof value === "string")
      || !Array.isArray(acceptanceCriteria) || acceptanceCriteria.length < 1
      || acceptanceCriteria.length > 8
      || !acceptanceCriteria.every((value) => typeof value === "string" && value.length <= 500)
      || !Array.isArray(step.verified_criteria) || !step.verified_criteria.every((value) => typeof value === "string" && acceptanceCriteria.includes(value))
      || typeof step.status !== "string" || !statuses.includes(step.status)
      || typeof step.attempts !== "number" || !Number.isInteger(step.attempts) || step.attempts < 0 || step.attempts > 4
      || !(typeof step.output_summary === "string" || step.output_summary === null || step.output_summary === undefined)
      || !(typeof step.updated_at === "string" || step.updated_at === null || step.updated_at === undefined)) {
      throw new NexusChatTransportError("NEXUS returned an invalid plan step contract.", 200);
    }
    return {
      ...step,
      capability_id: (step.capability_id as string | null | undefined) ?? null,
      execution_id: (step.execution_id as string | null | undefined) ?? null,
      idempotency_key: (step.idempotency_key as string | null | undefined) ?? null,
      evidence_refs: evidenceRefs as string[],
      output_summary: step.output_summary ?? null,
      updated_at: step.updated_at ?? null,
    } as NexusTaskStep;
  });
  if (new Set(planSteps.map((step) => step.id)).size !== planSteps.length
    || planSteps.some((step) => step.depends_on.some((id) => !planSteps.some((candidate) => candidate.id === id)))) {
    throw new NexusChatTransportError("NEXUS returned an invalid plan dependency graph.", 200);
  }
  const rawContinuation = item.autonomous_continuation ?? { enabled: false, granted_at: null, revoked_at: null, workspace_upload_consent: false, execution_consent: false };
  if (!rawContinuation || typeof rawContinuation !== "object" || Array.isArray(rawContinuation)) {
    throw new NexusChatTransportError("NEXUS returned invalid autonomous continuation consent.", 200);
  }
  const continuation = rawContinuation as Record<string, unknown>;
  if (typeof continuation.enabled !== "boolean"
    || !(typeof continuation.granted_at === "string" || continuation.granted_at === null)
    || !(typeof continuation.revoked_at === "string" || continuation.revoked_at === null)
    || typeof continuation.workspace_upload_consent !== "boolean"
    || typeof continuation.execution_consent !== "boolean"
    || (continuation.enabled && (!continuation.workspace_upload_consent || !continuation.execution_consent))
    || (!continuation.enabled && (continuation.workspace_upload_consent || continuation.execution_consent))) {
    throw new NexusChatTransportError("NEXUS returned an invalid autonomous continuation consent contract.", 200);
  }
  if (
    typeof item.task_id !== "string" || !item.task_id ||
    typeof item.organization_id !== "string" || typeof item.project_id !== "string" ||
    typeof item.owner_id !== "string" || typeof item.goal !== "string" ||
    !(typeof item.conversation_id === "string" || item.conversation_id === null || item.conversation_id === undefined) ||
    typeof item.status !== "string" ||
    !(typeof item.plan === "string" || item.plan === null) ||
    (typeof item.plan === "string" && item.plan.length > 32_000) ||
    typeof item.version !== "number" || !Number.isInteger(item.version) ||
    !(typeof item.created_at === "string" || item.created_at === null) ||
    !(typeof item.updated_at === "string" || item.updated_at === null)
  ) throw new NexusChatTransportError("NEXUS returned an invalid task contract.", 200);
  return { ...item, conversation_id: (item.conversation_id as string | null | undefined) ?? null,
    plan_steps: planSteps, final_report: finalReport, repair_iterations: repairIterations,
    autonomous_continuation: continuation } as unknown as NexusTask;
}

async function taskRequest(
  apiBaseUrl: string,
  organizationId: string,
  projectId: string,
  accessToken: string,
  path: string,
  method: "POST" | "GET",
  body?: unknown,
  signal?: AbortSignal,
  fetcher: typeof fetch = fetch,
): Promise<NexusTask> {
  const token = accessToken.trim();
  if (!token || token.length > 16_384 || /[\r\n]/.test(token)) {
    throw new TypeError("A valid in-memory access token is required.");
  }
  const response = await fetcher(
    `${normalizeBase(apiBaseUrl)}/api/v1/organizations/${encodeURIComponent(organizationId)}/projects/${encodeURIComponent(projectId)}/tasks${path}`,
    {
      method,
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "application/json",
        ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      },
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
      cache: "no-store",
      credentials: "omit",
      redirect: "error",
      signal,
    },
  );
  const raw = await response.text();
  if (raw.length > 40_000) throw new NexusChatTransportError("NEXUS returned an oversized task response.", response.status);
  let payload: Record<string, unknown>;
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error("invalid");
    payload = parsed as Record<string, unknown>;
  } catch {
    throw new NexusChatTransportError("NEXUS returned invalid task data.", response.status);
  }
  if (!response.ok) {
    const detail = payload.detail && typeof payload.detail === "object"
      ? payload.detail as Record<string, unknown> : payload;
    const code = typeof detail.code === "string" ? detail.code : undefined;
    const messages: Record<string, string> = {
      PROJECT_OWNER_APPROVAL_REQUIRED: "Only the project owner can approve this plan.",
      PROJECT_OWNER_REQUIRED: "Only the project owner can change autonomous continuation consent.",
      CONTINUATION_EXECUTION_CONSENT_REQUIRED: "Separate workspace-upload and code-execution consent are required.",
      TASK_VERSION_OR_STATE_CONFLICT: "The task changed. Reload it before trying again.",
      CLOUD_MODEL_CONSENT_REQUIRED: "Explicit cloud-model consent is required.",
      MODEL_NOT_CONFIGURED: "The NEXUS model provider is not configured.",
    };
    throw new NexusChatTransportError(
      messages[code ?? ""] ?? "NEXUS could not complete the task request.",
      response.status, code,
    );
  }
  return validateTask(payload);
}

export function createNexusTask(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, task: string, projectContext = "",
  signal?: AbortSignal, fetcher: typeof fetch = fetch, modelId?: string,
  cloudRepositoryContextConsent = false, conversationIdValue?: string,
): Promise<NexusTask> {
  const goal = task.trim();
  if (!goal || goal.length > 8_000) throw new TypeError("Task description must contain 1 to 8,000 characters.");
  if (projectContext.length > 24_000) throw new TypeError("Selected project context exceeds 24,000 characters.");
  const conversationId = conversationIdValue ? requireIdentifier(conversationIdValue, "Conversation ID") : undefined;
  return taskRequest(
    apiBaseUrl, organizationId, projectId, accessToken, "", "POST",
    { task: goal, project_context: projectContext, cloud_model_consent: true, cloud_repository_context_consent: cloudRepositoryContextConsent, ...(modelId ? { model_id: modelId } : {}), ...(conversationId ? { conversation_id: conversationId } : {}) },
    signal, fetcher,
  );
}

export async function recoverNexusTaskForConversation(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, conversationIdValue: string,
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusTask | null> {
  const base = normalizeBase(apiBaseUrl);
  const organization = requireIdentifier(organizationId, "Organization ID");
  const project = requireIdentifier(projectId, "Project ID");
  const conversationId = requireIdentifier(conversationIdValue, "Conversation ID");
  const token = accessToken.trim();
  if (!token || token.length > 16_384 || /[\r\n]/.test(token)) {
    throw new TypeError("A valid in-memory access token is required.");
  }
  const response = await fetcher(
    base + "/api/v1/organizations/" + encodeURIComponent(organization) +
      "/projects/" + encodeURIComponent(project) + "/nexus/conversations/" +
      encodeURIComponent(conversationId) + "/task",
    { method: "GET", headers: { Authorization: "Bearer " + token, Accept: "application/json" },
      cache: "no-store", credentials: "omit", redirect: "error", signal },
  );
  const raw = await response.text();
  if (raw.length > 48_000) throw new NexusChatTransportError("NEXUS returned oversized conversation task data.", response.status);
  let payload: Record<string, unknown>;
  try {
    const parsed: unknown = raw ? JSON.parse(raw) : {};
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error("invalid");
    payload = parsed as Record<string, unknown>;
  } catch {
    throw new NexusChatTransportError("NEXUS returned invalid conversation task data.", response.status);
  }
  if (!response.ok) throw new NexusChatTransportError("NEXUS could not recover the task for this conversation.", response.status);
  if (payload.task === null) return null;
  const task = validateTask(payload.task);
  if (task.organization_id !== organization || task.project_id !== project ||
    task.conversation_id !== conversationId) {
    throw new NexusChatTransportError("NEXUS returned a task outside the active conversation scope.", response.status);
  }
  return task;
}

export function getNexusTask(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, taskId: string, fetcher: typeof fetch = fetch,
  signal?: AbortSignal,
): Promise<NexusTask> {
  return taskRequest(
    apiBaseUrl, organizationId, projectId, accessToken,
    "/" + encodeURIComponent(taskId), "GET", undefined, signal, fetcher,
  );
}

export function approveNexusTask(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, taskId: string, expectedVersion: number,
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusTask> {
  return taskRequest(
    apiBaseUrl, organizationId, projectId, accessToken,
    "/" + encodeURIComponent(taskId) + "/approve", "POST",
    { expected_version: expectedVersion }, signal, fetcher,
  );
}

export function setNexusTaskAutonomousContinuation(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, taskId: string, expectedVersion: number, enabled: boolean,
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusTask> {
  return taskRequest(
    apiBaseUrl, organizationId, projectId, accessToken,
    "/" + encodeURIComponent(taskId) + "/autonomous-continuation", "POST",
    { expected_task_version: expectedVersion, enabled,
      workspace_upload_consent: enabled, execution_consent: enabled }, signal, fetcher,
  );
}

export function retryNexusTaskStep(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, taskId: string, stepId: string, expectedVersion: number,
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusTask> {
  if (!stepId || !/^[a-z][a-z0-9_-]{0,63}$/.test(stepId)) {
    throw new TypeError("A valid plan step identifier is required.");
  }
  return taskRequest(
    apiBaseUrl, organizationId, projectId, accessToken,
    "/" + encodeURIComponent(taskId) + "/steps/" + encodeURIComponent(stepId) + "/retry",
    "POST", { expected_task_version: expectedVersion, repair_consent: true }, signal, fetcher,
  );
}

export function cancelNexusTask(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, taskId: string, expectedVersion: number,
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusTask> {
  return taskRequest(
    apiBaseUrl, organizationId, projectId, accessToken,
    "/" + encodeURIComponent(taskId) + "/cancel", "POST",
    { expected_version: expectedVersion }, signal, fetcher,
  );
}


export interface NexusTaskEvent {
  event_id: string;
  type: string;
  version: number;
  from_status: string | null;
  to_status: string | null;
  step_id: string | null;
  released_step_ids: string[];
  occurred_at: string;
}

export async function listNexusTaskEvents(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, taskId: string, afterVersion = -1,
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusTaskEvent[]> {
  const token = accessToken.trim();
  if (!token || token.length > 16_384 || /[\r\n]/.test(token)) {
    throw new TypeError("A valid in-memory access token is required.");
  }
  if (!Number.isInteger(afterVersion) || afterVersion < -1) {
    throw new TypeError("Task event cursor must be an integer greater than or equal to -1.");
  }
  const url = `${normalizeBase(apiBaseUrl)}/api/v1/organizations/${encodeURIComponent(organizationId)}`
    + `/projects/${encodeURIComponent(projectId)}/tasks/${encodeURIComponent(taskId)}/events`
    + `?after_version=${afterVersion}&limit=100`;
  const response = await fetcher(url, {
    method: "GET", headers: { Authorization: `Bearer ${token}`, Accept: "application/json" },
    cache: "no-store", credentials: "omit", redirect: "error", signal,
  });
  const raw = await response.text();
  if (raw.length > 32_000) throw new NexusChatTransportError("NEXUS returned oversized task history.", response.status);
  let payload: Record<string, unknown>;
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error("invalid");
    payload = parsed as Record<string, unknown>;
  } catch {
    throw new NexusChatTransportError("NEXUS returned invalid task history.", response.status);
  }
  if (!response.ok || !Array.isArray(payload.events) || payload.events.length > 100) {
    throw new NexusChatTransportError("NEXUS could not load task history.", response.status);
  }
  return payload.events.map((rawEvent): NexusTaskEvent => {
    if (!rawEvent || typeof rawEvent !== "object" || Array.isArray(rawEvent)) {
      throw new NexusChatTransportError("NEXUS returned an invalid task event.", response.status);
    }
    const event = rawEvent as Record<string, unknown>;
    if (typeof event.event_id !== "string" || typeof event.type !== "string"
      || !Number.isInteger(event.version) || (event.version as number) < 0
      || !(typeof event.from_status === "string" || event.from_status === null)
      || !(typeof event.to_status === "string" || event.to_status === null)
      || !(typeof event.step_id === "string" || event.step_id === null || event.step_id === undefined)
      || !(Array.isArray(event.released_step_ids) && event.released_step_ids.every((id) => typeof id === "string"))
      || typeof event.occurred_at !== "string") {
      throw new NexusChatTransportError("NEXUS returned an invalid task event contract.", response.status);
    }
    return { ...event, step_id: event.step_id ?? null, released_step_ids: event.released_step_ids } as NexusTaskEvent;
  });
}
