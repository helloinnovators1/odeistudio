import { NexusChatTransportError } from "./nexus-chat";

export type NexusSpecialistRole = "investigator" | "planner" | "test_engineer" | "reviewer";
export type NexusSpecialistStatus = "queued" | "running" | "completed" | "failed" | "cancelled";

export interface NexusSpecialist {
  child_agent_id: string;
  parent_task_id: string;
  role: NexusSpecialistRole;
  capabilities: string[];
  status: NexusSpecialistStatus;
  version: number;
  execution_run_id: string | null;
  workspace_id: string | null;
}

export interface NexusSpecialistJoin extends NexusSpecialist {
  result: Record<string, unknown> | null;
  has_checkpoint: boolean;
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

function validateSpecialist(value: unknown): NexusSpecialist {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new NexusChatTransportError("NEXUS returned an invalid specialist.", 200);
  }
  const item = value as Record<string, unknown>;
  const roles = ["investigator", "planner", "test_engineer", "reviewer"];
  const statuses = ["queued", "running", "completed", "failed", "cancelled"];
  if (typeof item.child_agent_id !== "string" || !item.child_agent_id
    || typeof item.parent_task_id !== "string" || !item.parent_task_id
    || typeof item.role !== "string" || !roles.includes(item.role)
    || !Array.isArray(item.capabilities) || !item.capabilities.every((cap) => typeof cap === "string")
    || typeof item.status !== "string" || !statuses.includes(item.status)
    || typeof item.version !== "number" || !Number.isInteger(item.version) || item.version < 0
    || !(typeof item.execution_run_id === "string" || item.execution_run_id === null)
    || !(typeof item.workspace_id === "string" || item.workspace_id === null)) {
    throw new NexusChatTransportError("NEXUS returned an invalid specialist contract.", 200);
  }
  return item as unknown as NexusSpecialist;
}

async function specialistRequest<T>(
  apiBaseUrl: string,
  organizationId: string,
  projectId: string,
  accessToken: string,
  path: string,
  method: "GET" | "POST" | "DELETE",
  body: unknown,
  validate: (value: unknown) => T,
  signal?: AbortSignal,
  fetcher: typeof fetch = fetch,
): Promise<T> {
  const token = accessToken.trim();
  if (!token || token.length > 16_384 || /[\r\n]/.test(token)) {
    throw new TypeError("A valid in-memory access token is required.");
  }
  const response = await fetcher(
    `${normalizeBase(apiBaseUrl)}/api/v1/organizations/${encodeURIComponent(organizationId)}/projects/${encodeURIComponent(projectId)}/nexus/specialists${path}`,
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
  if (raw.length > 40_000) throw new NexusChatTransportError("NEXUS returned an oversized specialist response.", response.status);
  let payload: Record<string, unknown>;
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error("invalid");
    payload = parsed as Record<string, unknown>;
  } catch {
    throw new NexusChatTransportError("NEXUS returned invalid specialist data.", response.status);
  }
  if (!response.ok) {
    const detail = payload.detail && typeof payload.detail === "object"
      ? payload.detail as Record<string, unknown> : payload;
    const code = typeof detail.code === "string" ? detail.code : undefined;
    const messages: Record<string, string> = {
      SPECIALIST_OWNER_CONSENT_REQUIRED: "The parent task needs active project-owner continuation consent.",
      SPECIALIST_ROLE_NOT_AUTHORIZED: "The selected specialist role is not authorized by the parent grant.",
      SPECIALIST_ROLE_CANNOT_EXECUTE: "Only a test engineer with an explicit execution grant can bind a run.",
      SPECIALIST_EXECUTION_PROFILE_NOT_ALLOWED: "Select a queued run created from an approved test, build or lint profile.",
      SPECIALIST_EXECUTION_BINDING_CONFLICT: "The specialist or execution run changed. Refresh the specialist list.",
      SPECIALIST_NOT_FOUND: "The specialist was not found for this project and requester.",
      SPECIALIST_ALREADY_TERMINAL: "This specialist has already finished.",
    };
    throw new NexusChatTransportError(
      messages[code ?? ""] ?? "NEXUS could not complete the specialist request.",
      response.status, code,
    );
  }
  return validate(payload);
}

export async function listNexusSpecialists(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, parentTaskId: string, signal?: AbortSignal,
  fetcher: typeof fetch = fetch,
): Promise<NexusSpecialist[]> {
  const payload = await specialistRequest(
    apiBaseUrl, organizationId, projectId, accessToken,
    `?parent_task_id=${encodeURIComponent(parentTaskId)}`, "GET", undefined,
    (value) => {
      if (!value || typeof value !== "object" || Array.isArray(value)
        || !Array.isArray((value as Record<string, unknown>).specialists)) {
        throw new NexusChatTransportError("NEXUS returned an invalid specialist list.", 200);
      }
      const items = (value as { specialists: unknown[] }).specialists;
      if (items.length > 32) throw new NexusChatTransportError("NEXUS returned too many specialists.", 200);
      return items.map(validateSpecialist);
    }, signal, fetcher,
  );
  return payload;
}

export function spawnNexusSpecialist(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, parentTaskId: string, role: NexusSpecialistRole,
  signal?: AbortSignal, fetcher: typeof fetch = fetch,
): Promise<NexusSpecialist> {
  return specialistRequest(
    apiBaseUrl, organizationId, projectId, accessToken, "", "POST",
    { parent_task_id: parentTaskId, role }, validateSpecialist, signal, fetcher,
  );
}

export function joinNexusSpecialist(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, childAgentId: string, signal?: AbortSignal,
  fetcher: typeof fetch = fetch,
): Promise<NexusSpecialistJoin> {
  return specialistRequest(
    apiBaseUrl, organizationId, projectId, accessToken,
    `/${encodeURIComponent(childAgentId)}/join`, "GET", undefined,
    (value) => {
      const item = validateSpecialist(value);
      const raw = value as Record<string, unknown>;
      if (!(raw.result === null || (raw.result && typeof raw.result === "object" && !Array.isArray(raw.result)))
        || typeof raw.has_checkpoint !== "boolean") {
        throw new NexusChatTransportError("NEXUS returned an invalid specialist result.", 200);
      }
      return { ...item, result: raw.result as Record<string, unknown> | null, has_checkpoint: raw.has_checkpoint };
    }, signal, fetcher,
  );
}

export function cancelNexusSpecialist(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, childAgentId: string, signal?: AbortSignal,
  fetcher: typeof fetch = fetch,
): Promise<{ child_agent_id: string; status: NexusSpecialistStatus; version: number }> {
  return specialistRequest(
    apiBaseUrl, organizationId, projectId, accessToken,
    `/${encodeURIComponent(childAgentId)}`, "DELETE", undefined,
    (value) => {
      if (!value || typeof value !== "object" || Array.isArray(value)) {
        throw new NexusChatTransportError("NEXUS returned an invalid cancellation result.", 200);
      }
      const item = value as Record<string, unknown>;
      if (typeof item.child_agent_id !== "string"
        || typeof item.status !== "string" || item.status !== "cancelled"
        || typeof item.version !== "number" || !Number.isInteger(item.version)) {
        throw new NexusChatTransportError("NEXUS returned an invalid cancellation contract.", 200);
      }
      return item as { child_agent_id: string; status: NexusSpecialistStatus; version: number };
    }, signal, fetcher,
  );
}

export function bindNexusSpecialistExecution(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, childAgentId: string, executionRunId: string,
  signal?: AbortSignal, fetcher: typeof fetch = fetch,
): Promise<{ child_agent_id: string; execution_run_id: string; status: NexusSpecialistStatus; version: number; dispatch_started: boolean }> {
  return specialistRequest(
    apiBaseUrl, organizationId, projectId, accessToken,
    `/${encodeURIComponent(childAgentId)}/bind-execution`, "POST",
    { execution_run_id: executionRunId },
    (value) => {
      if (!value || typeof value !== "object" || Array.isArray(value)) {
        throw new NexusChatTransportError("NEXUS returned an invalid specialist binding.", 200);
      }
      const item = value as Record<string, unknown>;
      if (typeof item.child_agent_id !== "string" || typeof item.execution_run_id !== "string"
        || typeof item.status !== "string" || !["queued", "running"].includes(item.status)
        || typeof item.version !== "number" || !Number.isInteger(item.version)
        || typeof item.dispatch_started !== "boolean") {
        throw new NexusChatTransportError("NEXUS returned an invalid specialist binding contract.", 200);
      }
      return item as { child_agent_id: string; execution_run_id: string; status: NexusSpecialistStatus; version: number; dispatch_started: boolean };
    }, signal, fetcher,
  );
}
