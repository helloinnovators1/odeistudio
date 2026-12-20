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
  signal?: AbortSignal;
  conversationId?: string;
  modelId?: string;
  mode?: "ask" | "debug" | "agent";
  executionRepairTaskId?: string;
  executionRepairRunId?: string;
  executionRepairConsent?: true;
  attachmentIds?: string[];
}

export interface NexusModel {
  id: string;
  label: string;
  provider: string;
  model: string;
  is_default: boolean;
  supports_images: boolean;
}

export async function listNexusModels(
  apiBaseUrl: string, organizationIdValue: string, projectIdValue: string,
  accessTokenValue: string, fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusModel[]> {
  const base = normalizeApiBaseUrl(apiBaseUrl);
  const organizationId = requireIdentifier(organizationIdValue, "Organization ID");
  const projectId = requireIdentifier(projectIdValue, "Project ID");
  if (/[\r\n]/.test(accessTokenValue)) throw new TypeError("A valid in-memory access token is required.");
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
    if (typeof item.id !== "string" || !/^[a-z0-9][a-z0-9._-]{0,63}$/.test(item.id) || ids.has(item.id) || typeof item.label !== "string" || !item.label.trim() || item.label.length > 80 || typeof item.provider !== "string" || typeof item.model !== "string" || typeof item.is_default !== "boolean" || typeof item.supports_images !== "boolean") throw new NexusChatTransportError("NEXUS returned an invalid model entry contract.", response.status);
    ids.add(item.id);
    return item as unknown as NexusModel;
  });
  if (models.filter((item) => item.is_default).length > 1) throw new NexusChatTransportError("NEXUS returned multiple default models.", response.status);
  return models;
}

export interface NexusChatUsage {
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
}

export interface NexusChatUsageTotals extends NexusChatUsage {
  request_count: number;
}

export async function getNexusUsageTotals(
  apiBaseUrlValue: string, organizationIdValue: string, projectIdValue: string,
  accessTokenValue: string, fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusChatUsageTotals> {
  const base = normalizeApiBaseUrl(apiBaseUrlValue);
  const organizationId = requireIdentifier(organizationIdValue, "Organization ID");
  const projectId = requireIdentifier(projectIdValue, "Project ID");
  if (/[\r\n]/.test(accessTokenValue)) throw new TypeError("A valid in-memory access token is required.");
  const token = accessTokenValue.trim();
  if (!token || token.length > 16_384 || /[\r\n]/.test(token)) {
    throw new TypeError("A valid in-memory access token is required.");
  }
  const response = await fetcher(
    base + "/api/v1/organizations/" + encodeURIComponent(organizationId)
      + "/projects/" + encodeURIComponent(projectId) + "/nexus/usage",
    {
      method: "GET",
      headers: { Authorization: "Bearer " + token, Accept: "application/json" },
      cache: "no-store", credentials: "omit", redirect: "error", signal,
    },
  );
  const raw = await response.text();
  if (raw.length > 16_000) throw new NexusChatTransportError("NEXUS returned oversized usage totals.", response.status);
  let payload: Record<string, unknown>;
  try {
    const parsed: unknown = raw ? JSON.parse(raw) : {};
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error("invalid");
    payload = parsed as Record<string, unknown>;
  } catch {
    throw new NexusChatTransportError("NEXUS returned invalid usage totals.", response.status);
  }
  if (!response.ok) {
    const detail = payload.detail && typeof payload.detail === "object"
      ? payload.detail as Record<string, unknown> : payload;
    const code = typeof detail.code === "string" ? detail.code : undefined;
    throw new NexusChatTransportError("NEXUS could not load durable usage totals.", response.status, code);
  }
  if (payload.source !== "provider_response_ledger" ||
      !Number.isSafeInteger(payload.request_count) || (payload.request_count as number) < 0 ||
      !Number.isSafeInteger(payload.input_tokens) || (payload.input_tokens as number) < 0 ||
      !Number.isSafeInteger(payload.output_tokens) || (payload.output_tokens as number) < 0 ||
      !Number.isSafeInteger(payload.total_tokens) ||
      (payload.total_tokens as number) < (payload.input_tokens as number) + (payload.output_tokens as number)) {
    throw new NexusChatTransportError("NEXUS returned invalid durable usage totals.", response.status);
  }
  return {
    request_count: payload.request_count as number,
    input_tokens: payload.input_tokens as number,
    output_tokens: payload.output_tokens as number,
    total_tokens: payload.total_tokens as number,
  };
}

export interface NexusChatResponse {
  answer: string;
  model: string;
  read_only: true;
  tools_executed: 0;
  conversation_persisted: boolean;
  conversation_id?: string | null;
  usage?: NexusChatUsage;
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
  if (/[\r\n]/.test(request.accessToken)) throw new TypeError("A valid in-memory access token is required.");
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
        ...(request.attachmentIds?.length ? { attachment_ids: request.attachmentIds } : {}),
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


const allowedNexusInspectionTools = new Set([
  "list_attached_excerpts", "read_attached_excerpt", "search_attached_excerpts",
  "propose_attached_file_change",
]);

function parseNexusChatInspectionPayload(
  payload: Record<string, unknown>, status: number, conversationId: string,
): NexusChatInspectionResponse {
  if (
    payload.status === "waiting" &&
    typeof payload.run_id === "string" && payload.run_id.length > 0 &&
    Number.isSafeInteger(payload.continuation_version) &&
    (payload.continuation_version as number) >= 1 &&
    payload.conversation_id === conversationId &&
    payload.read_only === true && payload.resumable === true
  ) {
    return {
      status: "waiting",
      run_id: payload.run_id,
      continuation_version: payload.continuation_version as number,
      conversation_id: conversationId,
      read_only: true,
      resumable: true,
    };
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
  if (!proposalIsValid ||
    typeof payload.answer !== "string" || !payload.answer.trim() ||
    typeof payload.model !== "string" || payload.read_only !== true ||
    typeof payload.tools_executed !== "number" || !Number.isInteger(payload.tools_executed) ||
    payload.tools_executed < 0 || payload.tools_executed > 12 ||
    !Array.isArray(payload.tool_names) ||
    payload.tool_names.length > payload.tools_executed ||
    payload.tool_names.some((name) => typeof name !== "string" || !allowedNexusInspectionTools.has(name)) ||
    payload.conversation_persisted !== true || payload.conversation_id !== conversationId
  ) {
    throw new NexusChatTransportError("NEXUS returned an invalid inspection response contract.", status);
  }
  return payload as unknown as NexusChatInspectionCompletedResponse;
}

async function lifecyclePost(
  apiBaseUrlValue: string, organizationIdValue: string, projectIdValue: string,
  accessTokenValue: string, path: string, body: Record<string, unknown>,
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<Record<string, unknown>> {
  const base = normalizeApiBaseUrl(apiBaseUrlValue);
  const organizationId = requireIdentifier(organizationIdValue, "Organization ID");
  const projectId = requireIdentifier(projectIdValue, "Project ID");
  if (/[\r\n]/.test(accessTokenValue)) throw new TypeError("A valid in-memory access token is required.");
  const token = accessTokenValue.trim();
  if (!token || token.length > 16_384 || /[\r\n]/.test(token)) {
    throw new TypeError("A valid in-memory access token is required.");
  }
  const response = await fetcher(
    `${base}/api/v1/organizations/${encodeURIComponent(organizationId)}/projects/${encodeURIComponent(projectId)}${path}`,
    {
      method: "POST",
      headers: {
        Authorization: "Bearer " + token,
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify(body),
      cache: "no-store", credentials: "omit", redirect: "error", signal,
    },
  );
  const raw = await response.text();
  if (raw.length > MAX_RESPONSE_CHARS) {
    throw new NexusChatTransportError("NEXUS returned an oversized lifecycle response.", response.status);
  }
  let payload: Record<string, unknown>;
  try {
    const parsed: unknown = raw ? JSON.parse(raw) : {};
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error("invalid");
    payload = parsed as Record<string, unknown>;
  } catch {
    throw new NexusChatTransportError("NEXUS returned invalid lifecycle data.", response.status);
  }
  if (!response.ok) {
    const detail = payload.detail && typeof payload.detail === "object"
      ? payload.detail as Record<string, unknown> : payload;
    const code = typeof detail.code === "string" ? detail.code : undefined;
    throw new NexusChatTransportError(
      code === "NEXUS_AGENT_NOT_RUNNING" ? "There is no active Agent run to stop."
        : code === "NEXUS_CONTINUATION_NOT_RECOVERABLE" ? "This Agent checkpoint is no longer recoverable."
        : "NEXUS could not complete the Agent lifecycle request.",
      response.status, code,
    );
  }
  return payload;
}

export async function requestNexusAgentStop(
  apiBaseUrl: string, organizationId: string, projectId: string,
  conversationId: string, accessToken: string, fetcher: typeof fetch = fetch,
): Promise<NexusAgentStopResponse> {
  const conversation = requireIdentifier(conversationId, "Conversation ID");
  const payload = await lifecyclePost(
    apiBaseUrl, organizationId, projectId, accessToken,
    `/nexus/conversations/${encodeURIComponent(conversation)}/stop`, {},
    fetcher,
  );
  if (
    payload.status !== "stopping" || typeof payload.run_id !== "string" ||
    !Number.isSafeInteger(payload.continuation_version) ||
    (payload.continuation_version as number) < 1 || payload.stop_requested !== true
  ) throw new NexusChatTransportError("NEXUS returned an invalid stop acknowledgement.", 200);
  return payload as unknown as NexusAgentStopResponse;
}

export async function resumeNexusAgent(
  apiBaseUrl: string, organizationId: string, projectId: string,
  runId: string, conversationId: string, expectedVersion: number,
  cloudModelConsent: boolean, accessToken: string,
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusChatInspectionResponse> {
  const run = requireIdentifier(runId, "Agent run ID");
  const conversation = requireIdentifier(conversationId, "Conversation ID");
  if (!Number.isSafeInteger(expectedVersion) || expectedVersion < 1) {
    throw new TypeError("A valid continuation version is required.");
  }
  if (cloudModelConsent !== true) {
    throw new TypeError("Explicit cloud-model consent is required before resuming an Agent run.");
  }
  const payload = await lifecyclePost(
    apiBaseUrl, organizationId, projectId, accessToken,
    `/nexus/agent-runs/${encodeURIComponent(run)}/resume`,
    { conversation_id: conversation, expected_version: expectedVersion, cloud_model_consent: cloudModelConsent },
    fetcher, signal,
  );
  return parseNexusChatInspectionPayload(payload, 200, conversation);
}


export async function getNexusPendingContinuation(
  apiBaseUrl: string, organizationId: string, projectId: string,
  conversationId: string, accessToken: string, fetcher: typeof fetch = fetch,
): Promise<NexusAgentSuspensionResponse | null> {
  const conversation = requireIdentifier(conversationId, "Conversation ID");
  const payload = await conversationRequest(
    apiBaseUrl, organizationId, projectId, accessToken,
    `/${encodeURIComponent(conversation)}/continuation`, "GET",
    undefined, undefined, fetcher,
  );
  if (payload.status === "none" && payload.resumable === false) return null;
  if (
    payload.status !== "waiting" || typeof payload.run_id !== "string" ||
    !Number.isSafeInteger(payload.continuation_version) ||
    (payload.continuation_version as number) < 1 ||
    payload.conversation_id !== conversation || payload.resumable !== true
  ) throw new NexusChatTransportError("NEXUS returned invalid continuation status.", 200);
  return {
    status: "waiting",
    run_id: payload.run_id,
    continuation_version: payload.continuation_version as number,
    conversation_id: conversation,
    read_only: true,
    resumable: true,
  };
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
  if (/[\r\n]/.test(accessTokenValue)) throw new TypeError("A valid in-memory access token is required.");
  const token = accessTokenValue.trim();
  if (!token || token.length > 16_384 || /[\r\n]/.test(token)) throw new TypeError("A valid in-memory access token is required.");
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
  usage?: NexusChatUsage;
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
  if (/[\r\n]/.test(request.accessToken)) throw new TypeError("A valid in-memory access token is required.");
  const accessToken = request.accessToken.trim();
  if (!accessToken || accessToken.length > 16_384 || /[\r\n]/.test(accessToken)) throw new TypeError("A valid in-memory access token is required.");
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
        ...(request.attachmentIds?.length ? { attachment_ids: request.attachmentIds } : {}),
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
      let usage: NexusChatUsage | undefined;
      if (payload.usage !== undefined) {
        if (!payload.usage || typeof payload.usage !== "object" || Array.isArray(payload.usage)) {
          throw new NexusChatTransportError("NEXUS returned invalid usage data.", response.status);
        }
        const item = payload.usage as Record<string, unknown>;
        if (
          !Number.isSafeInteger(item.input_tokens) || (item.input_tokens as number) < 0 ||
          !Number.isSafeInteger(item.output_tokens) || (item.output_tokens as number) < 0 ||
          !Number.isSafeInteger(item.total_tokens) || (item.total_tokens as number) < (item.input_tokens as number) + (item.output_tokens as number) ||
          payload.usage_persisted !== true
        ) throw new NexusChatTransportError("NEXUS returned invalid or non-durable usage data.", response.status);
        usage = item as unknown as NexusChatUsage;
      }
      result = {
        model: payload.model,
        conversation_id: conversationId,
        conversation_persisted: true,
        ...(usage ? { usage } : {}),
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

export interface NexusChatInspectionCompletedResponse {
  status?: "completed";
  answer: string;
  model: string;
  read_only: true;
  tools_executed: number;
  tool_names: string[];
  conversation_persisted: true;
  conversation_id: string;
  run_id?: string;
  resumed?: boolean;
  repair_iteration?: number | null;
  max_repair_iterations?: number | null;
  patch_proposal?: NexusChatInspectionProposal | null;
}

export interface NexusAgentSuspensionResponse {
  status: "waiting";
  run_id: string;
  continuation_version: number;
  conversation_id: string;
  read_only: true;
  resumable: true;
}

export type NexusChatInspectionResponse =
  | NexusChatInspectionCompletedResponse
  | NexusAgentSuspensionResponse;

export interface NexusAgentStopResponse {
  status: "stopping";
  run_id: string;
  continuation_version: number;
  stop_requested: true;
}

export async function sendNexusChatInspection(
  request: NexusChatRequest,
  fetcher: typeof fetch = fetch,
): Promise<NexusChatInspectionResponse> {
  const apiBaseUrl = normalizeApiBaseUrl(request.apiBaseUrl);
  const organizationId = requireIdentifier(request.organizationId, "Organization ID");
  const projectId = requireIdentifier(request.projectId, "Project ID");
  const conversationId = requireIdentifier(request.conversationId ?? "", "Conversation ID");
  if (/[\r\n]/.test(request.accessToken)) throw new TypeError("A valid in-memory access token is required.");
  const accessToken = request.accessToken.trim();
  if (!accessToken || accessToken.length > 16_384 || /[\r\n]/.test(accessToken)) throw new TypeError("A valid in-memory access token is required.");
  if (request.cloudModelConsent !== true) throw new TypeError("Explicit cloud-model consent is required.");
  if (!Array.isArray(request.messages) || request.messages.length < 1 || request.messages.length > 20 ||
      request.messages.at(-1)?.role !== "user") {
    throw new TypeError("A bounded conversation ending in a user message is required.");
  }
  const workspaceFiles = request.workspaceFiles ?? [];
  if (!Array.isArray(workspaceFiles) || workspaceFiles.length < 1 || workspaceFiles.length > 5) {
    throw new TypeError("Attach between one and five file excerpts before enabling inspection.");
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
        conversation_id: conversationId,
        mode: "agent",
        ...(request.modelId ? { model_id: request.modelId } : {}),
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
  return parseNexusChatInspectionPayload(payload, response.status, conversationId);
}
