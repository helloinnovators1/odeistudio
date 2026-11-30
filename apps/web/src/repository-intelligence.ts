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
