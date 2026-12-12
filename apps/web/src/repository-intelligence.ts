export interface NexusRepositorySearchResult {
  path: string;
  line: number;
  snippet: string;
  sha256: string;
  revision: number;
  snapshot_id: string;
}

export interface NexusRepositorySearchResponse {
  revision: number;
  limit: number;
  mode: "exact";
  results: NexusRepositorySearchResult[];
}

export class NexusRepositorySearchError extends Error {
  constructor(message: string, readonly status: number, readonly code?: string) {
    super(message);
    this.name = "NexusRepositorySearchError";
  }
}

const MAX_RESPONSE_CHARS = 128_000;

function apiBase(value: string): string {
  let url: URL;
  try {
    url = new URL(value);
  } catch {
    throw new TypeError("A valid NEXUS API base URL is required.");
  }
  const loopback = url.protocol === "http:" &&
    ["localhost", "127.0.0.1", "[::1]"].includes(url.hostname);
  if ((url.protocol !== "https:" && !loopback) || url.username || url.password || url.search || url.hash) {
    throw new TypeError("NEXUS API must use HTTPS (or loopback HTTP) without URL credentials or query parameters.");
  }
  return url.toString().replace(/\/+$/, "");
}

function safeIdentifier(value: string, label: string): string {
  const clean = value.trim();
  // These values occupy individual API path segments. Reject separators and
  // reserved path syntax instead of relying on percent-encoding to survive
  // proxies and ASGI path normalization.
  if (!/^[A-Za-z0-9][A-Za-z0-9._~-]{0,127}$/.test(clean) || clean !== value) {
    throw new TypeError(`${label} must be a safe 1 to 128 character path identifier.`);
  }
  return clean;
}

function parsePayload(raw: string, status: number): Record<string, unknown> {
  if (raw.length > MAX_RESPONSE_CHARS) {
    throw new NexusRepositorySearchError("NEXUS returned an oversized repository search response.", status);
  }
  try {
    const value: unknown = JSON.parse(raw);
    if (value && typeof value === "object" && !Array.isArray(value)) {
      return value as Record<string, unknown>;
    }
  } catch {
    // Do not expose an untrusted upstream response body.
  }
  throw new NexusRepositorySearchError("NEXUS returned an invalid repository search response.", status);
}

function safeError(payload: Record<string, unknown>, status: number): NexusRepositorySearchError {
  const detail = payload.detail && typeof payload.detail === "object" && !Array.isArray(payload.detail)
    ? payload.detail as Record<string, unknown>
    : {};
  const code = typeof detail.code === "string" ? detail.code
    : typeof payload.code === "string" ? payload.code : undefined;
  const messages: Record<string, string> = {
    AUTH_REQUIRED: "Sign in before searching a project repository.",
    ORGANIZATION_ACCESS_DENIED: "You do not have active access to this organization.",
    PROJECT_NOT_FOUND: "The selected project is unavailable.",
    REPOSITORY_INDEX_NOT_FOUND: "This project does not have a repository index yet.",
    REPOSITORY_INDEX_STALE: "The repository index is stale. Refresh it before searching.",
    WORKSPACE_SNAPSHOT_NOT_FOUND: "Upload an authorized workspace snapshot before indexing this project.",
    MODEL_NOT_CONFIGURED: "The repository embedding provider is not configured.",
    CLOUD_EMBEDDING_CONSENT_REQUIRED: "Explicit cloud embedding consent is required before indexing repository content.",
    CLOUD_MODEL_CONSENT_REQUIRED: "Explicit cloud model consent is required before semantic repository search.",
    SEMANTIC_SEARCH_UNAVAILABLE: "Semantic repository search is temporarily unavailable.",
    REPOSITORY_STORE_UNAVAILABLE: "Repository search is temporarily unavailable.",
    PROJECT_STORE_UNAVAILABLE: "Project authorization is temporarily unavailable.",
  };
  return new NexusRepositorySearchError(
    messages[code ?? ""] ?? "NEXUS could not complete repository search.",
    status,
    code,
  );
}

function validResult(value: unknown, revision: number): value is NexusRepositorySearchResult {
  if (!value || typeof value !== "object" || Array.isArray(value)) return false;
  const row = value as Record<string, unknown>;
  return typeof row.path === "string" && row.path.length > 0 && row.path.length <= 1_024 &&
    !row.path.startsWith("/") && !row.path.includes("\\") &&
    !row.path.split("/").some((part) => !part || part === "." || part === "..") &&
    Number.isSafeInteger(row.line) && (row.line as number) > 0 &&
    typeof row.snippet === "string" && row.snippet.length <= 500 &&
    typeof row.sha256 === "string" && /^[a-f0-9]{64}$/.test(row.sha256) &&
    row.revision === revision &&
    typeof row.snapshot_id === "string" && row.snapshot_id.length > 0 && row.snapshot_id.length <= 128;
}

/** Search the authenticated project's current index; source hashes and snapshot provenance are mandatory. */
export async function searchNexusRepository(
  apiBaseUrl: string,
  organizationId: string,
  projectId: string,
  accessToken: string,
  query: string,
  limit = 20,
  fetcher: typeof fetch = fetch,
  signal?: AbortSignal,
): Promise<NexusRepositorySearchResponse> {
  const organization = safeIdentifier(organizationId, "Organization ID");
  const project = safeIdentifier(projectId, "Project ID");
  const token = accessToken.trim();
  if (!token || token.length > 16_384 || /[\r\n]/.test(token)) {
    throw new TypeError("A valid in-memory access token is required.");
  }
  if (typeof query !== "string" || !query.trim() || query.trim().length > 512) {
    throw new TypeError("Repository search query must contain 1 to 512 characters.");
  }
  if (!Number.isSafeInteger(limit) || limit < 1 || limit > 100) {
    throw new TypeError("Repository search limit must be between 1 and 100.");
  }
  const url = new URL(
    `${apiBase(apiBaseUrl)}/api/v1/organizations/${encodeURIComponent(organization)}/projects/${encodeURIComponent(project)}/repository-index/search`,
  );
  url.searchParams.set("q", query.trim());
  url.searchParams.set("limit", String(limit));
  const response = await fetcher(url.toString(), {
    method: "GET",
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/json",
    },
    cache: "no-store",
    credentials: "omit",
    redirect: "error",
    signal,
  });
  const payload = parsePayload(await response.text(), response.status);
  if (!response.ok) throw safeError(payload, response.status);
  const revision = payload.revision;
  if (
    !Number.isSafeInteger(revision) || (revision as number) < 1 ||
    payload.limit !== limit || payload.mode !== "exact" ||
    !Array.isArray(payload.results) || payload.results.length > limit ||
    !payload.results.every((item) => validResult(item, revision as number))
  ) {
    throw new NexusRepositorySearchError("NEXUS returned incomplete or invalid repository provenance.", response.status);
  }
  return payload as unknown as NexusRepositorySearchResponse;
}


export interface NexusRepositoryIndexState {
  indexed: boolean;
  stale: boolean;
  organization_id?: string;
  project_id?: string;
  revision?: number;
  snapshot_id?: string;
  snapshot_sha256?: string;
  indexed_at?: string;
  expires_at?: string;
  file_count?: number;
  total_bytes?: number;
  symbol_count?: number;
  reference_count?: number;
  import_count?: number;
  chunk_count?: number;
  embedding_model?: string;
  chunk_limit_reached?: boolean;
  analysis_truncated?: boolean;
}

export interface NexusRepositoryIndexRefreshResult extends NexusRepositoryIndexState {
  indexed: true;
  update: {
    changed: number;
    unchanged: number;
    removed: number;
    skipped: number;
    total_bytes: number;
  };
}

function repositoryIndexUrl(apiBaseUrl: string, organizationId: string, projectId: string): string {
  const organization = safeIdentifier(organizationId, "Organization ID");
  const project = safeIdentifier(projectId, "Project ID");
  return `${apiBase(apiBaseUrl)}/api/v1/organizations/${encodeURIComponent(organization)}/projects/${encodeURIComponent(project)}/repository-index`;
}

function validateIndexState(payload: Record<string, unknown>, status: number): NexusRepositoryIndexState {
  if (typeof payload.indexed !== "boolean" || typeof payload.stale !== "boolean") {
    throw new NexusRepositorySearchError("NEXUS returned an invalid repository index state.", status);
  }
  if (payload.indexed) {
    if (
      !Number.isSafeInteger(payload.revision) || (payload.revision as number) < 1 ||
      typeof payload.snapshot_id !== "string" || !payload.snapshot_id ||
      typeof payload.snapshot_sha256 !== "string" || !/^[a-f0-9]{64}$/.test(payload.snapshot_sha256) ||
      !Number.isSafeInteger(payload.file_count) || (payload.file_count as number) < 0 ||
      !Number.isSafeInteger(payload.chunk_count) || (payload.chunk_count as number) < 0
    ) {
      throw new NexusRepositorySearchError("NEXUS returned incomplete repository index provenance.", status);
    }
  }
  return payload as unknown as NexusRepositoryIndexState;
}

/** Read authenticated index freshness and provenance for the selected project. */
export async function getNexusRepositoryIndexState(
  apiBaseUrl: string,
  organizationId: string,
  projectId: string,
  accessToken: string,
  fetcher: typeof fetch = fetch,
  signal?: AbortSignal,
): Promise<NexusRepositoryIndexState> {
  const token = accessToken.trim();
  if (!token || token.length > 16_384 || /[\r\n]/.test(token)) {
    throw new TypeError("A valid in-memory access token is required.");
  }
  const response = await fetcher(repositoryIndexUrl(apiBaseUrl, organizationId, projectId), {
    method: "GET",
    headers: { Authorization: `Bearer ${token}`, Accept: "application/json" },
    cache: "no-store",
    credentials: "omit",
    redirect: "error",
    signal,
  });
  const payload = parsePayload(await response.text(), response.status);
  if (!response.ok) throw safeError(payload, response.status);
  return validateIndexState(payload, response.status);
}

/** Build or refresh the durable index from the latest immutable workspace snapshot. */
export async function refreshNexusRepositoryIndex(
  apiBaseUrl: string,
  organizationId: string,
  projectId: string,
  accessToken: string,
  cloudEmbeddingConsent: boolean,
  fetcher: typeof fetch = fetch,
  signal?: AbortSignal,
): Promise<NexusRepositoryIndexRefreshResult> {
  if (cloudEmbeddingConsent !== true) {
    throw new TypeError("Explicit cloud embedding consent is required.");
  }
  const token = accessToken.trim();
  if (!token || token.length > 16_384 || /[\r\n]/.test(token)) {
    throw new TypeError("A valid in-memory access token is required.");
  }
  const response = await fetcher(repositoryIndexUrl(apiBaseUrl, organizationId, projectId), {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/json",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ cloud_embedding_consent: true }),
    cache: "no-store",
    credentials: "omit",
    redirect: "error",
    signal,
  });
  const payload = parsePayload(await response.text(), response.status);
  if (!response.ok) throw safeError(payload, response.status);
  const state = validateIndexState({ ...payload, stale: false }, response.status);
  const update = payload.update;
  if (
    !state.indexed || !update || typeof update !== "object" || Array.isArray(update) ||
    !["changed", "unchanged", "removed", "skipped", "total_bytes"].every((key) =>
      Number.isSafeInteger((update as Record<string, unknown>)[key]) &&
      ((update as Record<string, number>)[key] >= 0))
  ) {
    throw new NexusRepositorySearchError("NEXUS returned incomplete repository index refresh evidence.", response.status);
  }
  return { ...state, indexed: true, stale: false, update: update as NexusRepositoryIndexRefreshResult["update"] };
}


export interface NexusRepositorySemanticResult {
  path: string;
  line_start: number;
  snippet: string;
  score: number;
  sha256: string;
  revision: number;
  snapshot_id: string;
}

export interface NexusRepositorySemanticResponse {
  results: NexusRepositorySemanticResult[];
  limit: number;
  embedding_model: string;
}

/** Semantic retrieval sends the query to the configured cloud embedding provider only after explicit consent. */
export async function searchNexusRepositorySemantically(
  apiBaseUrl: string,
  organizationId: string,
  projectId: string,
  accessToken: string,
  query: string,
  cloudModelConsent: boolean,
  limit = 10,
  fetcher: typeof fetch = fetch,
  signal?: AbortSignal,
): Promise<NexusRepositorySemanticResponse> {
  if (cloudModelConsent !== true) throw new TypeError("Explicit cloud model consent is required.");
  const token = accessToken.trim();
  if (!token || token.length > 16_384 || /[\r\n]/.test(token)) {
    throw new TypeError("A valid in-memory access token is required.");
  }
  if (typeof query !== "string" || !query.trim() || query.trim().length > 512) {
    throw new TypeError("Semantic repository query must contain 1 to 512 characters.");
  }
  if (!Number.isSafeInteger(limit) || limit < 1 || limit > 50) {
    throw new TypeError("Semantic repository search limit must be between 1 and 50.");
  }
  const url = new URL(`${repositoryIndexUrl(apiBaseUrl, organizationId, projectId)}/semantic-search`);
  const response = await fetcher(url.toString(), {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/json",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ query: query.trim(), cloud_model_consent: true, limit }),
    cache: "no-store",
    credentials: "omit",
    redirect: "error",
    signal,
  });
  const payload = parsePayload(await response.text(), response.status);
  if (!response.ok) throw safeError(payload, response.status);
  if (
    payload.limit !== limit || typeof payload.embedding_model !== "string" ||
    !payload.embedding_model || !Array.isArray(payload.results) || payload.results.length > limit ||
    !payload.results.every((item) => {
      if (!item || typeof item !== "object" || Array.isArray(item)) return false;
      const row = item as Record<string, unknown>;
      return typeof row.path === "string" && row.path.length > 0 && row.path.length <= 1_024 &&
        !row.path.startsWith("/") && !row.path.includes("\\") &&
        !row.path.split("/").some((part) => !part || part === "." || part === "..") &&
        Number.isSafeInteger(row.line_start) && (row.line_start as number) > 0 &&
        typeof row.snippet === "string" && row.snippet.length <= 500 &&
        typeof row.score === "number" && Number.isFinite(row.score) && row.score >= -1 && row.score <= 1 &&
        typeof row.sha256 === "string" && /^[a-f0-9]{64}$/.test(row.sha256) &&
        Number.isSafeInteger(row.revision) && (row.revision as number) > 0 &&
        typeof row.snapshot_id === "string" && row.snapshot_id.length > 0 && row.snapshot_id.length <= 128;
    })
  ) {
    throw new NexusRepositorySearchError("NEXUS returned incomplete semantic repository provenance.", response.status);
  }
  return payload as unknown as NexusRepositorySemanticResponse;
}
