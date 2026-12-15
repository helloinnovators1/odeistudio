import type { NexusTask } from "./nexus-tasks";
export interface NexusChatMessage {
  role: "user" | "assistant";
  content: string;
}

export interface NexusWorkspaceExcerpt {
  path: string;
  content: string;
}

export interface NexusChatRequest {
  apiBaseUrl: string;
  organizationId: string;
  projectId: string;
  accessToken: string;
  messages: NexusChatMessage[];
  workspaceFiles?: NexusWorkspaceExcerpt[];
  cloudModelConsent: true;
  cloudRepositoryContextConsent?: true;
  signal?: AbortSignal;
  conversationId?: string;
  modelId?: string;
  mode?: "ask" | "debug" | "agent";
  executionRepairTaskId?: string;
  executionRepairRunId?: string;
  executionRepairConsent?: true;
  parentTaskId?: string;
  parentRunId?: string;
}

export interface NexusModel {
  id: string;
  label: string;
  provider: string;
  model: string;
  is_default: boolean;
  requires_cloud_consent: boolean;
}

export async function listNexusModels(
  apiBaseUrl: string, organizationIdValue: string, projectIdValue: string,
  accessTokenValue: string, fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusModel[]> {
  const base = normalizeApiBaseUrl(apiBaseUrl);
  const organizationId = requireIdentifier(organizationIdValue, "Organization ID");
  const projectId = requireIdentifier(projectIdValue, "Project ID");
  const token = accessTokenValue.trim();
  if (!token || token.length > 16_384 || /[\r\n]/.test(token)) throw new TypeError("A valid in-memory access token is required.");
  const url = base + "/api/v1/organizations/" + encodeURIComponent(organizationId) + "/projects/" + encodeURIComponent(projectId) + "/nexus/models";
  const response = await fetcher(url, {
    method: "GET",
    headers: { Authorization: "Bearer " + token, Accept: "application/json" },
    cache: "no-store", credentials: "omit", redirect: "error", signal,
  });
  const raw = await response.text();
  if (raw.length > 32_000) throw new NexusChatTransportError("NEXUS returned an oversized model catalog.", response.status);
  let payload: Record<string, unknown>;
  try {
    const parsed: unknown = raw ? JSON.parse(raw) : {};
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error("invalid");
    payload = parsed as Record<string, unknown>;
  } catch { throw new NexusChatTransportError("NEXUS returned invalid model catalog data.", response.status); }
  if (!response.ok) {
    const detail = payload.detail && typeof payload.detail === "object" ? payload.detail as Record<string, unknown> : payload;
    const code = typeof detail.code === "string" ? detail.code : undefined;
    throw new NexusChatTransportError(code === "MODEL_CATALOG_UNAVAILABLE" ? "The NEXUS model catalog is unavailable." : "NEXUS could not load available models.", response.status, code);
  }
  if (!Array.isArray(payload.models) || payload.models.length > 32) throw new NexusChatTransportError("NEXUS returned an invalid model catalog contract.", response.status);
  const ids = new Set<string>();
  const models = payload.models.map((value) => {
    if (!value || typeof value !== "object" || Array.isArray(value)) throw new NexusChatTransportError("NEXUS returned an invalid model entry.", response.status);
    const item = value as Record<string, unknown>;
    if (typeof item.id !== "string" || !/^[a-z0-9][a-z0-9._-]{0,63}$/.test(item.id) || ids.has(item.id) || typeof item.label !== "string" || !item.label.trim() || item.label.length > 80 || typeof item.provider !== "string" || typeof item.model !== "string" || typeof item.is_default !== "boolean" || typeof item.requires_cloud_consent !== "boolean") throw new NexusChatTransportError("NEXUS returned an invalid model entry contract.", response.status);
    ids.add(item.id);
    return item as unknown as NexusModel;
  });
  if (models.filter((item) => item.is_default).length > 1) throw new NexusChatTransportError("NEXUS returned multiple default models.", response.status);
  return models;
}

export interface NexusChatResponse {
  answer: string;
  model: string;
  read_only: true;
  tools_executed: 0;
  conversation_persisted: boolean;
  conversation_id?: string | null;
}

export class NexusChatTransportError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code?: string,
  ) {
    super(message);
    this.name = "NexusChatTransportError";
  }
}

const MAX_RESPONSE_CHARS = 32_000;

function normalizeApiBaseUrl(value: string): string {
  let url: URL;
  try {
    url = new URL(value);
  } catch {
    throw new TypeError("A valid NEXUS API base URL is required.");
  }
  const localHttp = url.protocol === "http:" &&
    (url.hostname === "localhost" || url.hostname === "127.0.0.1" || url.hostname === "[::1]");
  if ((url.protocol !== "https:" && !localHttp) ||
      url.username || url.password || url.search || url.hash) {
    throw new TypeError("NEXUS API must use HTTPS (or loopback HTTP) without URL credentials or query parameters.");
  }
  return url.toString().replace(/\/+$/, "");
}

function requireIdentifier(value: string, label: string): string {
  const clean = value.trim();
  if (!clean || clean.length > 128) {
    throw new TypeError(`${label} must contain 1 to 128 characters.`);
  }
  return clean;
}

export async function sendNexusChat(
  request: NexusChatRequest,
  fetcher: typeof fetch = fetch,
): Promise<NexusChatResponse> {
  const apiBaseUrl = normalizeApiBaseUrl(request.apiBaseUrl);
  const organizationId = requireIdentifier(request.organizationId, "Organization ID");
  const projectId = requireIdentifier(request.projectId, "Project ID");
  const accessToken = request.accessToken.trim();
  if (!accessToken || accessToken.length > 16_384) {
    throw new TypeError("A valid in-memory access token is required.");
  }
  if (request.cloudModelConsent !== true) {
    throw new TypeError("Explicit cloud-model consent is required.");
  }
  if (!Array.isArray(request.messages) || request.messages.length < 1 || request.messages.length > 20) {
    throw new TypeError("Conversation must contain between 1 and 20 messages.");
  }
  let totalCharacters = 0;
  for (const message of request.messages) {
    if (
      !message || !["user", "assistant"].includes(message.role) ||
      typeof message.content !== "string" || !message.content.trim() ||
      message.content.length > 8_000
    ) {
      throw new TypeError("Each message must have a valid role and contain 1 to 8,000 characters.");
    }
    totalCharacters += message.content.length;
  }
  if (request.messages[request.messages.length - 1]?.role !== "user") {
    throw new TypeError("The final conversation message must be from the user.");
  }
  const workspaceFiles = request.workspaceFiles ?? [];
  if (!Array.isArray(workspaceFiles) || workspaceFiles.length > 5) {
    throw new TypeError("At most five workspace excerpts may be sent.");
  }
  for (const file of workspaceFiles) {
    if (
      !file || typeof file.path !== "string" || !file.path.trim() || file.path.length > 1_024 ||
      typeof file.content !== "string" || file.content.length > 8_000
    ) {
      throw new TypeError("Each workspace excerpt must have a valid path and at most 8,000 characters.");
    }
    totalCharacters += file.path.length + file.content.length;
  }
  if (totalCharacters > 40_000) {
    throw new TypeError("Combined conversation and workspace context exceeds 40,000 characters.");
  }

  const response = await fetcher(
    `${apiBaseUrl}/api/v1/organizations/${encodeURIComponent(organizationId)}/projects/${encodeURIComponent(projectId)}/nexus/chat`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${accessToken}`,
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify({
        messages: request.messages,
        workspace_files: request.workspaceFiles ?? [],
        cloud_model_consent: true,
        mode: request.mode ?? "ask",
        ...(request.modelId ? { model_id: request.modelId } : {}),
        ...(request.conversationId ? { conversation_id: request.conversationId } : {}),
      }),
      cache: "no-store",
      credentials: "omit",
      redirect: "error",
      signal: request.signal,
    },
  );

  const raw = await response.text();
  if (raw.length > MAX_RESPONSE_CHARS) {
    throw new NexusChatTransportError("NEXUS returned an oversized response.", response.status);
  }
  let payload: Record<string, unknown> = {};
  try {
    const parsed: unknown = raw ? JSON.parse(raw) : {};
    if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
      payload = parsed as Record<string, unknown>;
    }
  } catch {
    throw new NexusChatTransportError("NEXUS returned an invalid response.", response.status);
  }

  if (!response.ok) {
    const code = typeof payload.code === "string" ? payload.code : undefined;
    const safeMessages: Record<string, string> = {
      CLOUD_MODEL_CONSENT_REQUIRED: "Explicit cloud-model consent is required.",
      PROJECT_STORE_UNAVAILABLE: "Project authorization is temporarily unavailable.",
      MODEL_NOT_CONFIGURED: "The NEXUS model provider is not configured.",
      NEXUS_CHAT_UNAVAILABLE: "NEXUS chat is temporarily unavailable.",
    };
    throw new NexusChatTransportError(
      safeMessages[code ?? ""] ?? "NEXUS could not complete the chat request.",
      response.status,
      code,
    );
  }

  const proposal = payload.patch_proposal;
  const proposalIsValid = proposal === undefined || proposal === null || (
    typeof proposal === "object" && !Array.isArray(proposal) &&
    typeof (proposal as Record<string, unknown>).proposal_id === "string" &&
    typeof (proposal as Record<string, unknown>).title === "string" &&
    (proposal as Record<string, unknown>).status === "pending" &&
    typeof (proposal as Record<string, unknown>).version === "number" &&
    Number.isInteger((proposal as Record<string, unknown>).version) &&
    typeof (proposal as Record<string, unknown>).file_count === "number" &&
    Number.isInteger((proposal as Record<string, unknown>).file_count) &&
    typeof (proposal as Record<string, unknown>).created_at === "string" &&
    typeof (proposal as Record<string, unknown>).updated_at === "string" &&
    typeof (proposal as Record<string, unknown>).can_decide === "boolean" &&
    (proposal as Record<string, unknown>).application_enabled === false
  );
  if (
    !proposalIsValid ||
    typeof payload.answer !== "string" || !payload.answer.trim() ||
    typeof payload.model !== "string" || payload.read_only !== true ||
    payload.tools_executed !== 0 || typeof payload.conversation_persisted !== "boolean" ||
    (request.conversationId && (payload.conversation_persisted !== true || payload.conversation_id !== request.conversationId))
  ) {
    throw new NexusChatTransportError("NEXUS returned an unexpected response contract.", response.status);
  }
  return payload as unknown as NexusChatResponse;
}


export interface NexusConversationMessage {
  message_id: string;
  role: "user" | "assistant";
  content: string;
  mode?: "ask" | "plan" | "agent" | "debug";
  created_at: string;
}

export interface NexusConversationSummary {
  conversation_id: string;
  title: string;
  version: number;
  message_count: number;
  updated_at: string;
}

export interface NexusConversation {
  conversation_id: string;
  organization_id: string;
  project_id: string;
  title: string;
  messages: NexusConversationMessage[];
  version: number;
  created_at: string;
  updated_at: string;
}

async function conversationRequest(
  apiBaseUrlValue: string,
  organizationIdValue: string,
  projectIdValue: string,
  accessTokenValue: string,
  path: string,
  method: "GET" | "POST" | "DELETE",
  body?: unknown,
  signal?: AbortSignal,
  fetcher: typeof fetch = fetch,
): Promise<Record<string, unknown>> {
  const base = normalizeApiBaseUrl(apiBaseUrlValue);
  const organizationId = requireIdentifier(organizationIdValue, "Organization ID");
  const projectId = requireIdentifier(projectIdValue, "Project ID");
  const token = accessTokenValue.trim();
  if (!token || token.length > 16_384) throw new TypeError("A valid in-memory access token is required.");
  const response = await fetcher(
    `${base}/api/v1/organizations/${encodeURIComponent(organizationId)}/projects/${encodeURIComponent(projectId)}/nexus/conversations${path}`,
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
  if (raw.length > 7_000_000) throw new NexusChatTransportError("NEXUS returned oversized conversation data.", response.status);
  let payload: Record<string, unknown>;
  try {
    const parsed: unknown = raw ? JSON.parse(raw) : {};
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error("invalid");
    payload = parsed as Record<string, unknown>;
  } catch {
    throw new NexusChatTransportError("NEXUS returned invalid conversation data.", response.status);
  }
  if (!response.ok) {
    const detail = payload.detail && typeof payload.detail === "object"
      ? payload.detail as Record<string, unknown> : payload;
    const code = typeof detail.code === "string" ? detail.code : undefined;
    throw new NexusChatTransportError(
      code === "CONVERSATION_NOT_FOUND" ? "Conversation was not found."
        : code === "CONVERSATION_VERSION_CONFLICT" ? "Conversation changed. Reload its history."
        : "NEXUS could not access conversation history.",
      response.status, code,
    );
  }
  return payload;
}

function validateConversation(value: unknown): NexusConversation {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new NexusChatTransportError("NEXUS returned an invalid conversation.", 200);
  }
  const item = value as Record<string, unknown>;
  if (
    typeof item.conversation_id !== "string" || !item.conversation_id ||
    typeof item.organization_id !== "string" || typeof item.project_id !== "string" ||
    typeof item.title !== "string" || !Array.isArray(item.messages) ||
    item.messages.length > 200 || typeof item.version !== "number" || !Number.isInteger(item.version) ||
    typeof item.created_at !== "string" || typeof item.updated_at !== "string"
  ) throw new NexusChatTransportError("NEXUS returned an invalid conversation contract.", 200);
  const messages = item.messages.map((entry) => {
    if (!entry || typeof entry !== "object" || Array.isArray(entry)) {
      throw new NexusChatTransportError("NEXUS returned an invalid conversation message.", 200);
    }
    const message = entry as Record<string, unknown>;
    if (
      typeof message.message_id !== "string" ||
      (message.role !== "user" && message.role !== "assistant") ||
      typeof message.content !== "string" || message.content.length > 16_000 ||
      (message.mode !== undefined && !["ask", "plan", "agent", "debug"].includes(String(message.mode))) ||
      typeof message.created_at !== "string"
    ) throw new NexusChatTransportError("NEXUS returned an invalid conversation message.", 200);
    return message as unknown as NexusConversationMessage;
  });
  return { ...item, messages } as unknown as NexusConversation;
}

export async function createNexusConversation(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, title: string, fetcher: typeof fetch = fetch,
  signal?: AbortSignal,
): Promise<NexusConversation> {
  const payload = await conversationRequest(
    apiBaseUrl, organizationId, projectId, accessToken, "", "POST",
    { title: title.trim().slice(0, 120) }, signal, fetcher,
  );
  return validateConversation(payload);
}

export async function listNexusConversations(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, fetcher: typeof fetch = fetch,
): Promise<NexusConversationSummary[]> {
  const payload = await conversationRequest(
    apiBaseUrl, organizationId, projectId, accessToken, "?limit=30", "GET",
    undefined, undefined, fetcher,
  );
  if (!Array.isArray(payload.conversations) || payload.conversations.length > 30) {
    throw new NexusChatTransportError("NEXUS returned an invalid conversation list.", 200);
  }
  return payload.conversations.map((value) => {
    if (!value || typeof value !== "object" || Array.isArray(value)) {
      throw new NexusChatTransportError("NEXUS returned an invalid conversation summary.", 200);
    }
    const item = value as Record<string, unknown>;
    if (
      typeof item.conversation_id !== "string" || !item.conversation_id ||
      typeof item.title !== "string" || typeof item.version !== "number" || !Number.isInteger(item.version) ||
      typeof item.message_count !== "number" || !Number.isInteger(item.message_count) || item.message_count < 0 ||
      typeof item.updated_at !== "string"
    ) throw new NexusChatTransportError("NEXUS returned an invalid conversation summary.", 200);
    return item as unknown as NexusConversationSummary;
  });
}

export async function getNexusConversation(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, conversationId: string, fetcher: typeof fetch = fetch,
): Promise<NexusConversation> {
  const id = requireIdentifier(conversationId, "Conversation ID");
  const payload = await conversationRequest(
    apiBaseUrl, organizationId, projectId, accessToken,
    `/${encodeURIComponent(id)}`, "GET", undefined, undefined, fetcher,
  );
  return validateConversation(payload);
}


export async function deleteNexusConversation(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, conversationId: string, fetcher: typeof fetch = fetch,
): Promise<void> {
  const id = requireIdentifier(conversationId, "Conversation ID");
  const payload = await conversationRequest(
    apiBaseUrl, organizationId, projectId, accessToken,
    "/" + encodeURIComponent(id), "DELETE", undefined, undefined, fetcher,
  );
  if (payload.conversation_id !== id || payload.deleted !== true) {
    throw new NexusChatTransportError("NEXUS did not confirm conversation deletion.", 200);
  }
}


export interface NexusChatStreamResult {
  model: string;
  conversation_id: string;
  conversation_persisted: true;
}

export async function sendNexusChatStream(
  request: NexusChatRequest,
  onDelta: (delta: string) => void,
  fetcher: typeof fetch = fetch,
): Promise<NexusChatStreamResult> {
  const apiBaseUrl = normalizeApiBaseUrl(request.apiBaseUrl);
  const organizationId = requireIdentifier(request.organizationId, "Organization ID");
  const projectId = requireIdentifier(request.projectId, "Project ID");
  const conversationId = requireIdentifier(request.conversationId ?? "", "Conversation ID");
  const repairFieldsPresent = request.executionRepairTaskId !== undefined ||
    request.executionRepairRunId !== undefined || request.executionRepairConsent !== undefined;
  if (repairFieldsPresent && (
    !request.executionRepairTaskId || !request.executionRepairRunId ||
    request.executionRepairConsent !== true
  )) throw new TypeError("Execution-guided repair requires a task, failed run and explicit consent.");
  if (request.executionRepairTaskId) requireIdentifier(request.executionRepairTaskId, "Task ID");
  if (request.executionRepairRunId) requireIdentifier(request.executionRepairRunId, "Execution run ID");
  const accessToken = request.accessToken.trim();
  if (!accessToken || accessToken.length > 16_384) throw new TypeError("A valid in-memory access token is required.");
  if (request.cloudModelConsent !== true) throw new TypeError("Explicit cloud-model consent is required.");
  if (!Array.isArray(request.messages) || request.messages.length < 1 || request.messages.length > 20) {
    throw new TypeError("Conversation must contain between 1 and 20 messages.");
  }
  let totalCharacters = 0;
  for (const message of request.messages) {
    if (!message || !["user", "assistant"].includes(message.role) ||
        typeof message.content !== "string" || !message.content.trim() ||
        message.content.length > 8_000) {
      throw new TypeError("Each message must have a valid role and contain 1 to 8,000 characters.");
    }
    totalCharacters += message.content.length;
  }
  if (request.messages[request.messages.length - 1]?.role !== "user") throw new TypeError("The final conversation message must be from the user.");
  const workspaceFiles = request.workspaceFiles ?? [];
  if (!Array.isArray(workspaceFiles) || workspaceFiles.length > 5) throw new TypeError("At most five workspace excerpts may be sent.");
  for (const file of workspaceFiles) {
    if (!file || typeof file.path !== "string" || !file.path.trim() || file.path.length > 1_024 ||
        typeof file.content !== "string" || file.content.length > 8_000) {
      throw new TypeError("Each workspace excerpt must have a valid path and at most 8,000 characters.");
    }
    totalCharacters += file.path.length + file.content.length;
  }
  if (totalCharacters > 40_000) throw new TypeError("Combined conversation and workspace context exceeds 40,000 characters.");

  const response = await fetcher(
    `${apiBaseUrl}/api/v1/organizations/${encodeURIComponent(organizationId)}/projects/${encodeURIComponent(projectId)}/nexus/chat/stream`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${accessToken}`,
        "Content-Type": "application/json",
        Accept: "text/event-stream",
      },
      body: JSON.stringify({
        messages: request.messages,
        workspace_files: workspaceFiles,
        cloud_model_consent: true,
        conversation_id: conversationId,
        mode: request.mode ?? "ask",
        ...(request.modelId ? { model_id: request.modelId } : {}),
      }),
      cache: "no-store",
      credentials: "omit",
      redirect: "error",
      signal: request.signal,
    },
  );

  if (!response.ok) {
    const raw = await response.text();
    let payload: Record<string, unknown> = {};
    try {
      const parsed: unknown = raw ? JSON.parse(raw) : {};
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) payload = parsed as Record<string, unknown>;
    } catch { /* Use a safe generic error. */ }
    const detail = payload.detail && typeof payload.detail === "object"
      ? payload.detail as Record<string, unknown> : payload;
    const code = typeof detail.code === "string" ? detail.code : undefined;
    throw new NexusChatTransportError(
      code === "MODEL_NOT_CONFIGURED" ? "The NEXUS model provider is not configured."
        : code === "CONVERSATION_VERSION_CONFLICT" ? "Conversation changed. Reload its history."
        : "NEXUS could not start the streamed response.",
      response.status, code,
    );
  }
  if (!response.headers.get("content-type")?.includes("text/event-stream") || !response.body) {
    throw new NexusChatTransportError("NEXUS did not return an event stream.", response.status);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let totalOutput = 0;
  let result: NexusChatStreamResult | null = null;
  function dispatch(block: string): void {
    let eventName = "message";
    const data: string[] = [];
    for (const line of block.split(/\r?\n/)) {
      if (line.startsWith("event:")) eventName = line.slice(6).trim();
      else if (line.startsWith("data:")) data.push(line.slice(5).trimStart());
    }
    if (!data.length) return;
    let payload: Record<string, unknown>;
    try {
      const parsed: unknown = JSON.parse(data.join("\n"));
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error("invalid");
      payload = parsed as Record<string, unknown>;
    } catch {
      throw new NexusChatTransportError("NEXUS returned a malformed stream event.", response.status);
    }
    if (eventName === "delta") {
      if (typeof payload.delta !== "string") throw new NexusChatTransportError("NEXUS returned an invalid text delta.", response.status);
      totalOutput += payload.delta.length;
      if (totalOutput > 16_000) throw new NexusChatTransportError("NEXUS streamed an oversized response.", response.status);
      onDelta(payload.delta);
    } else if (eventName === "error") {
      throw new NexusChatTransportError(
        typeof payload.message === "string" ? payload.message : "NEXUS streaming failed.",
        response.status,
      );
    } else if (eventName === "done") {
      if (
        typeof payload.model !== "string" ||
        payload.conversation_id !== conversationId ||
        payload.conversation_persisted !== true ||
        payload.read_only !== true || payload.tools_executed !== 0
      ) throw new NexusChatTransportError("NEXUS returned an invalid stream completion contract.", response.status);
      result = {
        model: payload.model,
        conversation_id: conversationId,
        conversation_persisted: true,
      };
    }
  }

  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer = (buffer + decoder.decode(value, { stream: true })).replace(/\r\n/g, "\n");
      if (buffer.length > 65_536 && !buffer.includes("\n\n")) {
        throw new NexusChatTransportError("NEXUS returned an oversized stream event.", response.status);
      }
      let boundary = buffer.indexOf("\n\n");
      if (boundary > 65_536) throw new NexusChatTransportError("NEXUS returned an oversized stream event.", response.status);
      while (boundary >= 0) {
        dispatch(buffer.slice(0, boundary).replace(/\r$/, ""));
        buffer = buffer.slice(boundary + 2);
        boundary = buffer.indexOf("\n\n");
        if (boundary > 65_536) throw new NexusChatTransportError("NEXUS returned an oversized stream event.", response.status);
      }
    }
    buffer += decoder.decode();
    if (buffer.trim()) dispatch(buffer);
  } catch (cause) {
    try { await reader.cancel(); } catch { /* The stream may already be closed. */ }
    throw cause;
  } finally {
    reader.releaseLock();
  }
  if (!result) throw new NexusChatTransportError("NEXUS stream ended without a completion event.", response.status);
  return result;
}


export interface NexusChatInspectionProposal {
  proposal_id: string;
  title: string;
  status: "pending";
  version: number;
  file_count: number;
  created_at: string;
  updated_at: string;
  can_decide: boolean;
  application_enabled: false;
}

export interface NexusChatInspectionResponse {
  answer: string;
  model: string;
  read_only: true;
  tools_executed: number;
  tool_names: string[];
  conversation_persisted: true;
  conversation_id: string;
  repair_iteration?: number | null;
  max_repair_iterations?: number | null;
  patch_proposal?: NexusChatInspectionProposal | null;
  task_plan?: NexusTask | null;
}

export async function sendNexusChatInspection(
  request: NexusChatRequest,
  fetcher: typeof fetch = fetch,
): Promise<NexusChatInspectionResponse> {
  const apiBaseUrl = normalizeApiBaseUrl(request.apiBaseUrl);
  const organizationId = requireIdentifier(request.organizationId, "Organization ID");
  const projectId = requireIdentifier(request.projectId, "Project ID");
  const conversationId = requireIdentifier(request.conversationId ?? "", "Conversation ID");
  if (Boolean(request.parentTaskId) !== Boolean(request.parentRunId)) {
    throw new TypeError("A parent task ID and prepared parent run ID must be supplied together.");
  }
  if (request.parentTaskId) requireIdentifier(request.parentTaskId, "Parent task ID");
  if (request.parentRunId) requireIdentifier(request.parentRunId, "Parent run ID");
  const accessToken = request.accessToken.trim();
  if (!accessToken || accessToken.length > 16_384) throw new TypeError("A valid in-memory access token is required.");
  if (request.cloudModelConsent !== true) throw new TypeError("Explicit cloud-model consent is required.");
  if (!Array.isArray(request.messages) || request.messages.length < 1 || request.messages.length > 20 ||
      request.messages.at(-1)?.role !== "user") {
    throw new TypeError("A bounded conversation ending in a user message is required.");
  }
  const workspaceFiles = request.workspaceFiles ?? [];
  if (!Array.isArray(workspaceFiles) || workspaceFiles.length > 5 ||
      (workspaceFiles.length < 1 && request.cloudRepositoryContextConsent !== true)) {
    throw new TypeError("Attach file excerpts or explicitly consent to the indexed repository context.");
  }
  let total = 0;
  for (const message of request.messages) {
    if (!message || !["user", "assistant"].includes(message.role) ||
        typeof message.content !== "string" || !message.content.trim() || message.content.length > 8_000) {
      throw new TypeError("Each message must have a valid role and contain 1 to 8,000 characters.");
    }
    total += message.content.length;
  }
  for (const file of workspaceFiles) {
    if (!file || typeof file.path !== "string" || !file.path.trim() || file.path.length > 1_024 ||
        typeof file.content !== "string" || file.content.length > 8_000) {
      throw new TypeError("Each attached excerpt must have a valid relative path and at most 8,000 characters.");
    }
    total += file.path.length + file.content.length;
  }
  if (total > 40_000) throw new TypeError("Combined conversation and workspace context exceeds 40,000 characters.");

  const response = await fetcher(
    `${apiBaseUrl}/api/v1/organizations/${encodeURIComponent(organizationId)}/projects/${encodeURIComponent(projectId)}/nexus/chat/inspect`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${accessToken}`,
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify({
        messages: request.messages,
        workspace_files: workspaceFiles,
        cloud_model_consent: true,
        cloud_repository_context_consent: request.cloudRepositoryContextConsent === true,
        conversation_id: conversationId,
        mode: "agent",
        ...(request.modelId ? { model_id: request.modelId } : {}),
        ...(request.parentTaskId && request.parentRunId ? {
          parent_task_id: request.parentTaskId,
          parent_run_id: request.parentRunId,
        } : {}),
        ...(request.executionRepairTaskId && request.executionRepairRunId && request.executionRepairConsent === true ? {
          execution_repair_task_id: request.executionRepairTaskId,
          execution_repair_run_id: request.executionRepairRunId,
          execution_repair_consent: true,
        } : {}),
      }),
      cache: "no-store",
      credentials: "omit",
      redirect: "error",
      signal: request.signal,
    },
  );
  const raw = await response.text();
  if (raw.length > 64_000) throw new NexusChatTransportError("NEXUS returned an oversized inspection response.", response.status);
  let payload: Record<string, unknown>;
  try {
    const parsed: unknown = raw ? JSON.parse(raw) : {};
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error("invalid");
    payload = parsed as Record<string, unknown>;
  } catch {
    throw new NexusChatTransportError("NEXUS returned an invalid inspection response.", response.status);
  }
  if (!response.ok) {
    const detail = payload.detail && typeof payload.detail === "object"
      ? payload.detail as Record<string, unknown> : payload;
    const code = typeof detail.code === "string" ? detail.code : undefined;
    throw new NexusChatTransportError(
      code === "MODEL_NOT_CONFIGURED" ? "The NEXUS model provider is not configured."
        : code === "ATTACHED_EXCERPT_REQUIRED" ? "Attach a file excerpt before enabling inspection."
        : "NEXUS could not inspect the attached excerpts.",
      response.status, code,
    );
  }
  const allowedTools = new Set([
    "list_attached_excerpts", "read_attached_excerpt", "search_attached_excerpts",
    "propose_attached_file_change",
    "list_indexed_repository_files", "search_indexed_repository", "read_indexed_repository_chunk",
    "read_indexed_repository_file", "propose_indexed_repository_file_change",
    "create_nexus_execution_plan",
  ]);
  const isAllowedToolName = (name: unknown): boolean =>
    typeof name === "string" && (allowedTools.has(name) || /^mcp_[a-z0-9_-]{1,60}$/.test(name));
  const proposal = payload.patch_proposal;
  const taskPlan = payload.task_plan;
  const taskPlanIsValid = taskPlan === undefined || taskPlan === null || (
    typeof taskPlan === "object" && !Array.isArray(taskPlan) &&
    typeof (taskPlan as Record<string, unknown>).task_id === "string" &&
    typeof (taskPlan as Record<string, unknown>).status === "string" &&
    typeof (taskPlan as Record<string, unknown>).version === "number" &&
    Number.isInteger((taskPlan as Record<string, unknown>).version) &&
    Array.isArray((taskPlan as Record<string, unknown>).plan_steps)
  );
  const proposalIsValid = proposal === undefined || proposal === null || (
    typeof proposal === "object" && !Array.isArray(proposal) &&
    typeof (proposal as Record<string, unknown>).proposal_id === "string" &&
    typeof (proposal as Record<string, unknown>).title === "string" &&
    (proposal as Record<string, unknown>).status === "pending" &&
    typeof (proposal as Record<string, unknown>).version === "number" &&
    Number.isInteger((proposal as Record<string, unknown>).version) &&
    typeof (proposal as Record<string, unknown>).file_count === "number" &&
    Number.isInteger((proposal as Record<string, unknown>).file_count) &&
    typeof (proposal as Record<string, unknown>).created_at === "string" &&
    typeof (proposal as Record<string, unknown>).updated_at === "string" &&
    typeof (proposal as Record<string, unknown>).can_decide === "boolean" &&
    (proposal as Record<string, unknown>).application_enabled === false
  );
  if (!proposalIsValid || !taskPlanIsValid ||
    typeof payload.answer !== "string" || !payload.answer.trim() ||
    typeof payload.model !== "string" || payload.read_only !== true ||
    typeof payload.tools_executed !== "number" || !Number.isInteger(payload.tools_executed) ||
    payload.tools_executed < 0 || payload.tools_executed > 12 ||
    !Array.isArray(payload.tool_names) ||
    payload.tool_names.length > payload.tools_executed ||
    payload.tool_names.some((name) => !isAllowedToolName(name)) ||
    payload.conversation_persisted !== true || payload.conversation_id !== conversationId
  ) {
    throw new NexusChatTransportError("NEXUS returned an invalid inspection response contract.", response.status);
  }
  return payload as unknown as NexusChatInspectionResponse;
}


export interface NexusParentAgentRun {
  run_id: string;
  task_id: string;
  conversation_id: string;
  status: "prepared" | "running" | "completed" | "failed" | "cancelled";
  expires_at: string | null;
  mcp_grants: "not_granted" | "not_recovered";
}

export interface NexusParentMcpTool {
  name: string;
  description: string;
  parameters: Record<string, unknown>;
  server_id: string;
  tool_name: string;
  schema_sha256: string;
}

async function parentRunRequest(
  apiBaseUrlValue: string,
  organizationIdValue: string,
  projectIdValue: string,
  accessTokenValue: string,
  taskIdValue: string,
  runIdValue: string,
  suffix: string,
  method: "GET" | "POST",
  body?: unknown,
  fetcher: typeof fetch = fetch,
  signal?: AbortSignal,
): Promise<Record<string, unknown>> {
  const base = normalizeApiBaseUrl(apiBaseUrlValue);
  const organizationId = requireIdentifier(organizationIdValue, "Organization ID");
  const projectId = requireIdentifier(projectIdValue, "Project ID");
  const taskId = requireIdentifier(taskIdValue, "Task ID");
  const runId = requireIdentifier(runIdValue, "Parent run ID");
  const token = accessTokenValue.trim();
  if (!token || token.length > 16_384 || /[\r\n]/.test(token)) {
    throw new TypeError("A valid in-memory access token is required.");
  }
  const url = `${base}/api/v1/organizations/${encodeURIComponent(organizationId)}/projects/${encodeURIComponent(projectId)}/nexus/tasks/${encodeURIComponent(taskId)}/agent-runs/${encodeURIComponent(runId)}${suffix}`;
  const response = await fetcher(url, {
    method,
    headers: {
      Authorization: "Bearer " + token,
      Accept: "application/json",
      ...(body === undefined ? {} : { "Content-Type": "application/json" }),
    },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    cache: "no-store", credentials: "omit", redirect: "error", signal,
  });
  const raw = await response.text();
  if (raw.length > 128_000) throw new NexusChatTransportError("NEXUS returned oversized parent-run data.", response.status);
  let payload: Record<string, unknown>;
  try {
    const parsed: unknown = raw ? JSON.parse(raw) : {};
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error("invalid");
    payload = parsed as Record<string, unknown>;
  } catch {
    throw new NexusChatTransportError("NEXUS returned invalid parent-run data.", response.status);
  }
  if (!response.ok) {
    const detail = payload.detail && typeof payload.detail === "object"
      ? payload.detail as Record<string, unknown> : payload;
    const code = typeof detail.code === "string" ? detail.code : undefined;
    throw new NexusChatTransportError(
      code === "SPECIALIST_OWNER_REQUIRED" ? "Only the current project owner can manage parent-run MCP grants."
        : code === "PARENT_AGENT_RUN_NOT_GRANTABLE" ? "This parent run is no longer available for grants."
          : code === "MCP_TOOL_SCHEMA_NOT_CURRENT" ? "The MCP tool schema changed. Reload the catalogue before granting."
            : "NEXUS could not manage the parent-agent run.",
      response.status, code,
    );
  }
  return payload;
}

export async function prepareNexusParentAgentRun(
  apiBaseUrlValue: string,
  organizationIdValue: string,
  projectIdValue: string,
  accessTokenValue: string,
  taskIdValue: string,
  conversationIdValue: string,
  fetcher: typeof fetch = fetch,
  signal?: AbortSignal,
): Promise<NexusParentAgentRun> {
  const base = normalizeApiBaseUrl(apiBaseUrlValue);
  const organizationId = requireIdentifier(organizationIdValue, "Organization ID");
  const projectId = requireIdentifier(projectIdValue, "Project ID");
  const taskId = requireIdentifier(taskIdValue, "Task ID");
  const conversationId = requireIdentifier(conversationIdValue, "Conversation ID");
  const token = accessTokenValue.trim();
  if (!token || token.length > 16_384) throw new TypeError("A valid in-memory access token is required.");
  const response = await fetcher(
    `${base}/api/v1/organizations/${encodeURIComponent(organizationId)}/projects/${encodeURIComponent(projectId)}/nexus/tasks/${encodeURIComponent(taskId)}/agent-runs`,
    {
      method: "POST",
      headers: { Authorization: "Bearer " + token, "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ conversation_id: conversationId }),
      cache: "no-store", credentials: "omit", redirect: "error", signal,
    },
  );
  const raw = await response.text();
  if (raw.length > 16_000) throw new NexusChatTransportError("NEXUS returned oversized parent-run data.", response.status);
  let payload: Record<string, unknown>;
  try {
    const parsed: unknown = raw ? JSON.parse(raw) : {};
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error("invalid");
    payload = parsed as Record<string, unknown>;
  } catch {
    throw new NexusChatTransportError("NEXUS returned invalid parent-run data.", response.status);
  }
  if (!response.ok) {
    const detail = payload.detail && typeof payload.detail === "object"
      ? payload.detail as Record<string, unknown> : payload;
    const code = typeof detail.code === "string" ? detail.code : undefined;
    throw new NexusChatTransportError(
      code === "TASK_NOT_APPROVED" ? "Approve the task before preparing a parent-agent run."
        : code === "CONVERSATION_NOT_FOUND" ? "The saved conversation was not found."
          : "NEXUS could not prepare the parent-agent run.",
      response.status, code,
    );
  }
  if (
    typeof payload.run_id !== "string" || !payload.run_id ||
    payload.task_id !== taskId || payload.conversation_id !== conversationId ||
    payload.status !== "prepared" || typeof payload.expires_at !== "string" ||
    payload.mcp_grants !== "not_granted"
  ) throw new NexusChatTransportError("NEXUS returned an invalid prepared parent-run contract.", response.status);
  return payload as unknown as NexusParentAgentRun;
}

export interface NexusParentAgentRunRecovery {
  run: NexusParentAgentRun | null;
  active_grants: Array<{ grant_id: string; server_id: string; tool_name: string; schema_sha256: string; expires_at: string }>;
}

export async function recoverNexusParentAgentRun(
  apiBaseUrlValue: string, organizationIdValue: string, projectIdValue: string,
  accessTokenValue: string, taskIdValue: string, conversationIdValue: string,
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusParentAgentRunRecovery> {
  const base = normalizeApiBaseUrl(apiBaseUrlValue);
  const organizationId = requireIdentifier(organizationIdValue, "Organization ID");
  const projectId = requireIdentifier(projectIdValue, "Project ID");
  const taskId = requireIdentifier(taskIdValue, "Task ID");
  const conversationId = requireIdentifier(conversationIdValue, "Conversation ID");
  const token = accessTokenValue.trim();
  if (!token || token.length > 16_384) throw new TypeError("A valid in-memory access token is required.");
  const url = base + "/api/v1/organizations/" + encodeURIComponent(organizationId) + "/projects/" + encodeURIComponent(projectId) + "/nexus/tasks/" + encodeURIComponent(taskId) + "/agent-runs?conversation_id=" + encodeURIComponent(conversationId);
  const response = await fetcher(url, { method: "GET", headers: { Authorization: "Bearer " + token, Accept: "application/json" }, cache: "no-store", credentials: "omit", redirect: "error", signal });
  const raw = await response.text();
  if (raw.length > 32_000) throw new NexusChatTransportError("NEXUS returned oversized parent-run recovery data.", response.status);
  let payload: Record<string, unknown>;
  try { const parsed: unknown = raw ? JSON.parse(raw) : {}; if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error("invalid"); payload = parsed as Record<string, unknown>; }
  catch { throw new NexusChatTransportError("NEXUS returned invalid parent-run recovery data.", response.status); }
  if (!response.ok) throw new NexusChatTransportError("NEXUS could not recover the prepared Agent run.", response.status);
  if (!Array.isArray(payload.active_grants) || payload.active_grants.length > 128) throw new NexusChatTransportError("NEXUS returned an invalid active-grant recovery contract.", response.status);
  const active_grants = payload.active_grants.map((value) => {
    if (!value || typeof value !== "object" || Array.isArray(value)) throw new NexusChatTransportError("NEXUS returned an invalid active grant.", response.status);
    const item = value as Record<string, unknown>;
    if (typeof item.grant_id !== "string" || !item.grant_id || typeof item.server_id !== "string" || typeof item.tool_name !== "string" || typeof item.schema_sha256 !== "string" || !/^[a-f0-9]{64}$/.test(item.schema_sha256) || typeof item.expires_at !== "string") throw new NexusChatTransportError("NEXUS returned an invalid active grant contract.", response.status);
    return item as NexusParentAgentRunRecovery["active_grants"][number];
  });
  if (payload.run === null) { if (active_grants.length) throw new NexusChatTransportError("NEXUS returned grants without a prepared parent run.", response.status); return { run: null, active_grants: [] }; }
  if (!payload.run || typeof payload.run !== "object" || Array.isArray(payload.run)) throw new NexusChatTransportError("NEXUS returned an invalid recovered parent run.", response.status);
  const run = payload.run as Record<string, unknown>;
  if (typeof run.run_id !== "string" || !run.run_id || run.task_id !== taskId || run.conversation_id !== conversationId ||
      !["prepared", "running", "completed", "failed", "cancelled"].includes(String(run.status)) ||
      !(typeof run.expires_at === "string" || run.expires_at === null) ||
      (run.status === "prepared" && (typeof run.expires_at !== "string" || run.mcp_grants !== "recovered")) ||
      (run.status !== "prepared" && (run.mcp_grants !== "not_recovered" || active_grants.length !== 0))) {
    throw new NexusChatTransportError("NEXUS returned an invalid recovered parent-run contract.", response.status);
  }
  return { run: run as unknown as NexusParentAgentRun, active_grants };
}

export async function listNexusParentRunMcpTools(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, taskId: string, runId: string,
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusParentMcpTool[]> {
  const payload = await parentRunRequest(
    apiBaseUrl, organizationId, projectId, accessToken, taskId, runId,
    "/mcp-tools", "GET", undefined, fetcher, signal,
  );
  if (!Array.isArray(payload.tools) || payload.tools.length > 128) {
    throw new NexusChatTransportError("NEXUS returned an invalid parent MCP catalogue.", 200);
  }
  return payload.tools.map((value) => {
    if (!value || typeof value !== "object" || Array.isArray(value)) {
      throw new NexusChatTransportError("NEXUS returned an invalid parent MCP tool.", 200);
    }
    const item = value as Record<string, unknown>;
    if (
      typeof item.name !== "string" || !/^mcp_[a-z0-9_-]{1,60}$/.test(item.name) ||
      typeof item.description !== "string" || item.description.length > 1_000 ||
      !item.parameters || typeof item.parameters !== "object" || Array.isArray(item.parameters) ||
      typeof item.server_id !== "string" || typeof item.tool_name !== "string" ||
      typeof item.schema_sha256 !== "string" || !/^[a-f0-9]{64}$/.test(item.schema_sha256)
    ) throw new NexusChatTransportError("NEXUS returned an invalid parent MCP tool contract.", 200);
    return item as unknown as NexusParentMcpTool;
  });
}

export async function grantNexusParentRunMcpTool(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, taskId: string, runId: string,
  tool: Pick<NexusParentMcpTool, "server_id" | "tool_name" | "schema_sha256">,
  options: { expiresInSeconds?: number; maxCalls?: number } = {},
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<{ grant_id: string; run_id: string; status: "active" }> {
  const payload = await parentRunRequest(
    apiBaseUrl, organizationId, projectId, accessToken, taskId, runId,
    "/mcp-grants", "POST",
    {
      server_id: requireIdentifier(tool.server_id, "MCP server ID"),
      tool_name: requireIdentifier(tool.tool_name, "MCP tool name"),
      schema_sha256: tool.schema_sha256,
      expires_in_seconds: options.expiresInSeconds ?? 3_600,
      max_calls: options.maxCalls ?? 100,
    },
    fetcher, signal,
  );
  if (typeof payload.grant_id !== "string" || payload.run_id !== runId || payload.status !== "active") {
    throw new NexusChatTransportError("NEXUS did not confirm the parent MCP grant.", 200);
  }
  return payload as { grant_id: string; run_id: string; status: "active" };
}

export async function revokeNexusParentRunMcpTool(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, taskId: string, runId: string, grantId: string,
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<void> {
  const payload = await parentRunRequest(
    apiBaseUrl, organizationId, projectId, accessToken, taskId, runId,
    `/mcp-grants/${encodeURIComponent(requireIdentifier(grantId, "MCP grant ID"))}/revoke`,
    "POST", {}, fetcher, signal,
  );
  if (payload.grant_id !== grantId || payload.run_id !== runId || payload.status !== "revoked") {
    throw new NexusChatTransportError("NEXUS did not confirm the parent MCP grant revocation.", 200);
  }
}


export async function cancelNexusParentAgentRun(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, taskId: string, runId: string,
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<void> {
  const payload = await parentRunRequest(
    apiBaseUrl, organizationId, projectId, accessToken, taskId, runId,
    "/cancel", "POST", {}, fetcher, signal,
  );
  if (payload.run_id !== runId || payload.status !== "cancelled" ||
      typeof payload.revoked_mcp_grants !== "number" || !Number.isInteger(payload.revoked_mcp_grants)) {
    throw new NexusChatTransportError("NEXUS did not confirm parent-run cancellation.", 200);
  }
}
