import { NexusChatTransportError } from "./nexus-chat";

export type NexusPatchProposalStatus = "pending" | "approved" | "rejected";

export interface NexusPatchProposalSummary {
  proposal_id: string;
  title: string;
  status: NexusPatchProposalStatus;
  version: number;
  file_count: number;
  created_at: string;
  updated_at: string;
  source_run_id?: string | null;
  source_kind?: "worker_diff" | "agent_repair" | null;
  source_snapshot_sha256?: string | null;
  proposal_source?: "cloud_model" | "local_model";
}

export interface NexusPatchProposalFile {
  path: string;
  operation: "create" | "update" | "delete";
  base_sha256: string | null;
  result_sha256: string | null;
  content: string | null;
  unified_diff: string;
}

export interface NexusPatchProposal extends NexusPatchProposalSummary {
  files: NexusPatchProposalFile[];
  can_decide: boolean;
  application_enabled: false;
}

export interface NexusPatchProposalList {
  proposals: NexusPatchProposalSummary[];
  limit: 30;
  can_decide: boolean;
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

function validateSummary(value: unknown): NexusPatchProposalSummary {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new NexusChatTransportError("NEXUS returned an invalid patch proposal.", 200);
  }
  const item = value as Record<string, unknown>;
  if (
    typeof item.proposal_id !== "string" || !item.proposal_id ||
    typeof item.title !== "string" ||
    !["pending", "approved", "rejected"].includes(String(item.status)) ||
    typeof item.version !== "number" || !Number.isInteger(item.version) || item.version < 0 ||
    typeof item.file_count !== "number" || !Number.isInteger(item.file_count) || item.file_count < 1 || item.file_count > 20 ||
    typeof item.created_at !== "string" || typeof item.updated_at !== "string" ||
    (item.source_run_id !== undefined && item.source_run_id !== null
      && (typeof item.source_run_id !== "string" || item.source_run_id.length > 128)) ||
    (item.source_kind !== undefined && item.source_kind !== null
      && !["worker_diff", "agent_repair"].includes(String(item.source_kind))) ||
    (item.source_snapshot_sha256 !== undefined && item.source_snapshot_sha256 !== null
      && (typeof item.source_snapshot_sha256 !== "string" || !/^[0-9a-f]{64}$/.test(item.source_snapshot_sha256))) ||
    (item.proposal_source !== undefined && !["cloud_model", "local_model"].includes(String(item.proposal_source)))
  ) throw new NexusChatTransportError("NEXUS returned an invalid patch proposal contract.", 200);
  return item as unknown as NexusPatchProposalSummary;
}

function validateDetail(value: unknown): NexusPatchProposal {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new NexusChatTransportError("NEXUS returned an invalid patch proposal detail.", 200);
  }
  const item = value as Record<string, unknown>;
  const summary = validateSummary(item);
  if (
    !Array.isArray(item.files) || item.files.length !== summary.file_count ||
    typeof item.can_decide !== "boolean" || item.application_enabled !== false
  ) throw new NexusChatTransportError("NEXUS returned an invalid patch review contract.", 200);
  const files = item.files.map((value) => {
    if (!value || typeof value !== "object" || Array.isArray(value)) {
      throw new NexusChatTransportError("NEXUS returned an invalid patch file.", 200);
    }
    const file = value as Record<string, unknown>;
    if (
      typeof file.path !== "string" || !file.path ||
      !["create", "update", "delete"].includes(String(file.operation)) ||
      !(typeof file.base_sha256 === "string" || file.base_sha256 === null) ||
      !(typeof file.result_sha256 === "string" || file.result_sha256 === null) ||
      !(typeof file.content === "string" || file.content === null) ||
      typeof file.unified_diff !== "string" || file.unified_diff.length > 8_000_000
    ) throw new NexusChatTransportError("NEXUS returned an invalid patch file contract.", 200);
    for (const hash of [file.base_sha256, file.result_sha256]) {
      if (hash !== null && !/^[0-9a-f]{64}$/.test(hash)) {
        throw new NexusChatTransportError("NEXUS returned an invalid patch hash.", 200);
      }
    }
    return file as unknown as NexusPatchProposalFile;
  });
  if (new Set(files.map((file) => file.path.toLocaleLowerCase("en-US"))).size !== files.length) {
    throw new NexusChatTransportError("NEXUS returned duplicate patch paths.", 200);
  }
  return { ...summary, files, can_decide: item.can_decide, application_enabled: false };
}

async function request(
  apiBaseUrl: string,
  organizationId: string,
  projectId: string,
  accessToken: string,
  path: string,
  method: "GET" | "POST",
  body?: unknown,
  fetcher: typeof fetch = fetch,
  signal?: AbortSignal,
): Promise<Record<string, unknown>> {
  const token = accessToken.trim();
  if (!token || token.length > 16_384 || /[\r\n]/.test(token)) {
    throw new TypeError("A valid in-memory access token is required.");
  }
  const response = await fetcher(
    `${normalizeBase(apiBaseUrl)}/api/v1/organizations/${encodeURIComponent(organizationId)}/projects/${encodeURIComponent(projectId)}/nexus/patch-proposals${path}`,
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
  if (raw.length > 8_500_000) {
    throw new NexusChatTransportError("NEXUS returned an oversized patch proposal response.", response.status);
  }
  let payload: Record<string, unknown>;
  try {
    const parsed: unknown = raw ? JSON.parse(raw) : {};
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error("invalid");
    payload = parsed as Record<string, unknown>;
  } catch {
    throw new NexusChatTransportError("NEXUS returned invalid patch proposal data.", response.status);
  }
  if (!response.ok) {
    const detail = payload.detail && typeof payload.detail === "object"
      ? payload.detail as Record<string, unknown> : payload;
    const code = typeof detail.code === "string" ? detail.code : undefined;
    const messages: Record<string, string> = {
      EXECUTION_CHANGES_NOT_REVIEWABLE: "This run has no safe, reviewable text changes to propose.",
      EXECUTION_RUN_NOT_FOUND: "The completed execution run was not found in this project.",
      EXECUTION_ARTIFACT_NOT_FOUND: "The stored execution artifact is unavailable.",
      PROJECT_OWNER_REQUIRED: "Only the project owner can approve or reject this proposal.",
      PATCH_PROPOSAL_VERSION_CONFLICT: "The proposal changed. Reload it before deciding.",
      PATCH_PROPOSAL_NOT_FOUND: "Patch proposal was not found or is not visible to this identity.",
    };
    throw new NexusChatTransportError(
      messages[code ?? ""] ?? "NEXUS could not complete the patch proposal request.",
      response.status, code,
    );
  }
  return payload;
}

export async function listNexusPatchProposals(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusPatchProposalList> {
  const payload = await request(apiBaseUrl, organizationId, projectId, accessToken, "", "GET", undefined, fetcher, signal);
  if (!Array.isArray(payload.proposals) || payload.proposals.length > 30 ||
      payload.limit !== 30 || typeof payload.can_decide !== "boolean") {
    throw new NexusChatTransportError("NEXUS returned an invalid patch proposal list.", 200);
  }
  const proposals = payload.proposals.map(validateSummary);
  if (new Set(proposals.map((item) => item.proposal_id)).size !== proposals.length) {
    throw new NexusChatTransportError("NEXUS returned duplicate patch proposal IDs.", 200);
  }
  return { proposals, limit: 30, can_decide: payload.can_decide };
}

export async function getNexusPatchProposal(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, proposalId: string, fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusPatchProposal> {
  const id = proposalId.trim();
  if (!id || id.length > 128) throw new TypeError("A valid patch proposal ID is required.");
  const payload = await request(apiBaseUrl, organizationId, projectId, accessToken, "/" + encodeURIComponent(id), "GET", undefined, fetcher, signal);
  return validateDetail(payload);
}

async function decide(
  decision: "approve" | "reject",
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, proposalId: string, expectedVersion: number,
  fetcher: typeof fetch, signal?: AbortSignal,
): Promise<NexusPatchProposalSummary> {
  const id = proposalId.trim();
  if (!id || id.length > 128 || !Number.isInteger(expectedVersion) || expectedVersion < 0) {
    throw new TypeError("A valid proposal ID and version are required.");
  }
  const payload = await request(
    apiBaseUrl, organizationId, projectId, accessToken,
    `/${encodeURIComponent(id)}/${decision}`, "POST",
    { expected_version: expectedVersion }, fetcher, signal,
  );
  if (payload.decision_recorded !== true || payload.application_enabled !== false) {
    throw new NexusChatTransportError("NEXUS returned an invalid proposal decision contract.", 200);
  }
  return validateSummary(payload);
}

export function approveNexusPatchProposal(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, proposalId: string, expectedVersion: number,
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusPatchProposalSummary> {
  return decide("approve", apiBaseUrl, organizationId, projectId, accessToken, proposalId, expectedVersion, fetcher, signal);
}

export function rejectNexusPatchProposal(
  apiBaseUrl: string, organizationId: string, projectId: string,
  accessToken: string, proposalId: string, expectedVersion: number,
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusPatchProposalSummary> {
  return decide("reject", apiBaseUrl, organizationId, projectId, accessToken, proposalId, expectedVersion, fetcher, signal);
}


export interface NexusPatchApplyCapability {
  capability: string;
  expires_at: number;
  workspace_id: string;
  companion_challenge: string;
  proposal_id: string;
  proposal_version: number;
  patch_sha256: string;
  application_enabled: false;
}

export async function createNexusPatchApplyCapability(
  apiBaseUrl: string,
  organizationId: string,
  projectId: string,
  accessToken: string,
  proposalId: string,
  expectedVersion: number,
  workspaceId: string,
  companionChallenge: string,
  fetcher: typeof fetch = fetch,
  signal?: AbortSignal,
): Promise<NexusPatchApplyCapability> {
  const id = proposalId.trim();
  if (
    !id || id.length > 128 || !Number.isInteger(expectedVersion) || expectedVersion < 0 ||
    !workspaceId || workspaceId.length > 128 ||
    !/^[A-Za-z0-9_-]{32,128}$/.test(companionChallenge)
  ) {
    throw new TypeError("A valid approved proposal, selected workspace and fresh companion challenge are required.");
  }
  const payload = await request(
    apiBaseUrl, organizationId, projectId, accessToken,
    "/" + encodeURIComponent(id) + "/apply-capability",
    "POST",
    {
      expected_version: expectedVersion,
      workspace_id: workspaceId,
      companion_challenge: companionChallenge,
      confirm_apply: true,
    },
    fetcher,
    signal,
  );
  const nowSeconds = Math.floor(Date.now() / 1000);
  if (
    typeof payload.capability !== "string" || !payload.capability ||
    payload.capability.length > 8_192 ||
    typeof payload.expires_at !== "number" || !Number.isSafeInteger(payload.expires_at) ||
    payload.expires_at <= nowSeconds || payload.expires_at > nowSeconds + 300 ||
    payload.workspace_id !== workspaceId ||
    payload.companion_challenge !== companionChallenge ||
    payload.proposal_id !== id ||
    payload.proposal_version !== expectedVersion ||
    typeof payload.patch_sha256 !== "string" || !/^[0-9a-f]{64}$/.test(payload.patch_sha256) ||
    payload.application_enabled !== false
  ) {
    throw new NexusChatTransportError("NEXUS returned an invalid local apply capability.", 200);
  }
  return payload as unknown as NexusPatchApplyCapability;
}


export async function createNexusPatchProposalFromExecution(
  apiBaseUrl: string,
  organizationId: string,
  projectId: string,
  accessToken: string,
  taskId: string,
  runId: string,
  fetcher: typeof fetch = fetch,
  signal?: AbortSignal,
): Promise<{ proposal: NexusPatchProposalSummary; already_exists: boolean }> {
  const task = taskId.trim();
  const run = runId.trim();
  if (!task || task.length > 128 || !run || run.length > 128) {
    throw new TypeError("A valid task and execution run are required.");
  }
  const payload = await request(
    apiBaseUrl, organizationId, projectId, accessToken,
    "/from-execution/" + encodeURIComponent(task) + "/" + encodeURIComponent(run),
    "POST", {}, fetcher, signal,
  );
  if (typeof payload.already_exists !== "boolean" || payload.application_enabled !== false) {
    throw new NexusChatTransportError("NEXUS returned an invalid worker proposal contract.", 200);
  }
  return { proposal: validateSummary(payload), already_exists: payload.already_exists };
}

export interface NexusLocalPatchProposalInput {
  title: string;
  baseFiles: Record<string, string>;
  changes: Record<string, string>;
  localModelStorageConsent: boolean;
}

export interface NexusLocalPatchProposalCreated {
  proposal_id: string;
  title: string;
  status: "pending";
  version: 0;
  files: NexusPatchProposalFile[];
  total_content_bytes: number;
  total_diff_bytes: number;
  application_enabled: false;
  proposal_source: "local_model";
}

/**
 * Upload a local-model-authored diff only after a separate, explicit user
 * consent to store that local output on the authenticated ODEI server.
 * Cloud-model consent is deliberately false and is never reused here.
 */
export async function createLocalNexusPatchProposal(
  apiBaseUrl: string,
  organizationId: string,
  projectId: string,
  accessToken: string,
  input: NexusLocalPatchProposalInput,
  fetcher: typeof fetch = fetch,
  signal?: AbortSignal,
): Promise<NexusLocalPatchProposalCreated> {
  if (input.localModelStorageConsent !== true) {
    throw new TypeError("Explicit consent to send local-model output to ODEI for review is required.");
  }
  const paths = Object.keys(input.changes);
  if (!input.title.trim() || input.title.length > 160 || paths.length < 1 || paths.length > 20) {
    throw new TypeError("A title and between 1 and 20 proposed file changes are required.");
  }
  if (Object.keys(input.baseFiles).length !== paths.length ||
      paths.some((path) => !Object.prototype.hasOwnProperty.call(input.baseFiles, path))) {
    throw new TypeError("Local proposals may modify existing files only; every changed path requires a current base file.");
  }
  for (const path of paths) {
    if (typeof input.baseFiles[path] !== "string" || typeof input.changes[path] !== "string" ||
        input.baseFiles[path].length > 8_000 || input.changes[path].length > 8_000) {
      throw new TypeError("Local proposal base files and changes must be bounded text.");
    }
  }
  if (!globalThis.crypto?.subtle) {
    throw new Error("Secure SHA-256 support is unavailable; local patch proposal upload is disabled.");
  }
  const expectedBaseHashes: Record<string, string | null> = {};
  for (const path of paths) {
    if (Object.prototype.hasOwnProperty.call(input.baseFiles, path)) {
      const bytes = new TextEncoder().encode(input.baseFiles[path]);
      const digest = await globalThis.crypto.subtle.digest("SHA-256", bytes);
      expectedBaseHashes[path] = Array.from(new Uint8Array(digest), (byte) =>
        byte.toString(16).padStart(2, "0"),
      ).join("");
    } else {
      expectedBaseHashes[path] = null;
    }
  }
  const payload = await request(
    apiBaseUrl, organizationId, projectId, accessToken, "", "POST",
    {
      title: input.title,
      base_files: input.baseFiles,
      changes: input.changes,
      expected_base_hashes: expectedBaseHashes,
      cloud_model_consent: false,
      local_model_consent: true,
      proposal_source: "local_model",
      mode: "agent",
    },
    fetcher, signal,
  );
  if (
    typeof payload.proposal_id !== "string" || !payload.proposal_id ||
    payload.status !== "pending" || payload.version !== 0 ||
    !Array.isArray(payload.files) || payload.files.length !== paths.length ||
    payload.application_enabled !== false || payload.proposal_source !== "local_model" ||
    typeof payload.total_content_bytes !== "number" || typeof payload.total_diff_bytes !== "number"
  ) {
    throw new NexusChatTransportError("NEXUS returned an invalid local patch proposal contract.", 200);
  }
  return payload as unknown as NexusLocalPatchProposalCreated;
}

