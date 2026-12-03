export interface MacDemoFixture { _id: string; kind: string; demo_marker: string; [key: string]: unknown; }
export interface MacDemoDataValidationCheck { id: string; label: string; passed: boolean; details: string; }
export interface MacDemoDataValidation { valid: boolean; fixture_count: number; module_counts: Record<string, number>; checks: MacDemoDataValidationCheck[]; source: "template" | "persisted"; seeded: boolean; enabled: boolean; hidden: boolean; configured_visible: boolean; }
export interface MacDemoFixturePreview { fixtures: MacDemoFixture[]; enabled: boolean; hidden: boolean; configured_visible: boolean; }

export interface MacDemoDataState {
  enabled: boolean;
  hidden: boolean;
  seeded: boolean;
  fixture_count: number;
  updated_at: string | null;
}
type Fetcher = typeof fetch;

function apiBase(value: string): string {
  let parsed: URL;
  try { parsed = new URL(value); } catch { throw new TypeError("Configure a valid ODEI API base URL."); }
  const loopback = ["localhost", "127.0.0.1", "[::1]"].includes(parsed.hostname);
  if ((parsed.protocol !== "https:" && !(parsed.protocol === "http:" && loopback))
    || parsed.username || parsed.password || parsed.search || parsed.hash) {
    throw new TypeError("Demo-data MAC API must use HTTPS or loopback HTTP, without URL credentials.");
  }
  return parsed.toString().replace(/\/+$/, "");
}

async function readBounded(response: Response): Promise<string> {
  const maxBytes = 128_000;
  const header = Number(response.headers.get("Content-Length"));
  if (Number.isFinite(header) && header > maxBytes) throw new Error("MAC demo-data API returned an oversized response.");
  if (!response.body) {
    const raw = await response.text();
    if (new TextEncoder().encode(raw).byteLength > maxBytes) throw new Error("MAC demo-data API returned an oversized response.");
    return raw;
  }
  const reader = response.body.getReader();
  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    while (true) {
      const {done, value} = await reader.read();
      if (done) break;
      total += value.byteLength;
      if (total > maxBytes) { await reader.cancel(); throw new Error("MAC demo-data API returned an oversized response."); }
      chunks.push(value);
    }
  } finally { reader.releaseLock(); }
  const bytes = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) { bytes.set(chunk, offset); offset += chunk.byteLength; }
  try { return new TextDecoder("utf-8", {fatal: true}).decode(bytes); }
  catch { throw new Error("MAC demo-data API returned invalid UTF-8."); }
}

async function request(base: string, token: string, method: string, path: string, body: unknown, fetcher: Fetcher): Promise<MacDemoDataState> {
  if (!token || token.length > 8192 || !/^[A-Za-z0-9\-._~+/]+=*$/.test(token)) throw new TypeError("An in-memory ODID access token is required.");
  const response = await fetcher(apiBase(base) + "/api/v1/mac/demo-data" + path, {
    method, headers: { Accept: "application/json", Authorization: "Bearer " + token, ...(body === undefined ? {} : { "Content-Type": "application/json" }) },
    body: body === undefined ? undefined : JSON.stringify(body),
    credentials: "omit", cache: "no-store", redirect: "error",
  });
  const raw = await readBounded(response);
  let payload: unknown;
  try { payload = JSON.parse(raw); } catch { throw new Error("MAC demo-data API returned invalid JSON."); }
  if (!response.ok) {
    const detail = (payload as {detail?: {message?: unknown} | string})?.detail;
    const message = typeof detail === "string" ? detail : detail && typeof detail.message === "string" ? detail.message : response.status === 403 ? "Your verified MAC role cannot manage demo data." : "MAC demo-data request failed (" + response.status + ").";
    throw new Error(message);
  }
  const state = (payload as {demo_data?: unknown}).demo_data;
  if (!state || typeof state !== "object" || Array.isArray(state)) throw new Error("MAC demo-data API returned an invalid state.");
  const item = state as Partial<MacDemoDataState>;
  if (typeof item.enabled !== "boolean" || typeof item.hidden !== "boolean" || typeof item.seeded !== "boolean" || typeof item.fixture_count !== "number") throw new Error("MAC demo-data API returned an invalid state.");
  return item as MacDemoDataState;
}
export function getDemoDataState(base: string, token: string, fetcher: Fetcher = fetch) { return request(base, token, "GET", "", undefined, fetcher); }
export function updateDemoDataSettings(base: string, token: string, changes: {enabled?: boolean; hidden?: boolean}, fetcher: Fetcher = fetch) { return request(base, token, "PATCH", "", changes, fetcher); }
export function seedDemoData(base: string, token: string, fetcher: Fetcher = fetch) { return request(base, token, "POST", "/seed", {}, fetcher); }
export function removeDemoData(base: string, token: string, fetcher: Fetcher = fetch) { return request(base, token, "DELETE", "", undefined, fetcher); }

export async function getDemoDataFixtures(base: string, token: string, fetcher: Fetcher = fetch): Promise<MacDemoFixturePreview> {
  if (!token || token.length > 8192 || !/^[A-Za-z0-9._~+/=-]+$/.test(token)) throw new TypeError("An in-memory ODID access token is required.");
  const response = await fetcher(apiBase(base) + "/api/v1/mac/demo-data/fixtures", {
    method: "GET", headers: {Accept: "application/json", Authorization: "Bearer " + token},
    credentials: "omit", cache: "no-store", redirect: "error",
  });
  const raw = await readBounded(response);
  let payload: unknown;
  try { payload = JSON.parse(raw); } catch { throw new Error("MAC demo-data API returned invalid JSON."); }
  if (!response.ok) {
    const detail = (payload as {detail?: {message?: unknown} | string})?.detail;
    const message = typeof detail === "string" ? detail : detail && typeof detail.message === "string" ? detail.message : response.status === 403 ? "Your verified MAC role cannot preview demo fixtures." : "MAC fixture preview failed (" + response.status + ").";
    throw new Error(message);
  }
  const preview = (payload as {demo_data?: unknown}).demo_data as Partial<MacDemoFixturePreview> | undefined;
  if (!preview || !Array.isArray(preview.fixtures) || preview.fixtures.length > 100 || typeof preview.enabled !== "boolean" || typeof preview.hidden !== "boolean" || typeof preview.configured_visible !== "boolean" || preview.fixtures.some(item => !item || typeof item !== "object" || typeof item._id !== "string" || typeof item.kind !== "string" || typeof item.demo_marker !== "string")) throw new Error("MAC demo-data API returned an invalid fixture preview.");
  return preview as MacDemoFixturePreview;
}

export async function validateDemoDataFixtures(base: string, token: string, fetcher: Fetcher = fetch): Promise<MacDemoDataValidation> {
  if (!token || token.length > 8192 || !/^[A-Za-z0-9._~+/=-]+$/.test(token)) throw new TypeError("An in-memory ODID access token is required.");
  const response = await fetcher(apiBase(base) + "/api/v1/mac/demo-data/validate", {
    method: "GET", headers: {Accept: "application/json", Authorization: "Bearer " + token},
    credentials: "omit", cache: "no-store", redirect: "error",
  });
  const raw = await readBounded(response);
  let payload: unknown;
  try { payload = JSON.parse(raw); } catch { throw new Error("MAC fixture validation API returned invalid JSON."); }
  if (!response.ok) {
    const detail = (payload as {detail?: {message?: unknown} | string})?.detail;
    const message = typeof detail === "string" ? detail : detail && typeof detail.message === "string" ? detail.message : response.status === 403 ? "Your verified MAC role cannot validate demo fixtures." : "MAC fixture validation failed (" + response.status + ").";
    throw new Error(message);
  }
  const report = (payload as {demo_data?: unknown})?.demo_data as Partial<MacDemoDataValidation> | undefined;
  if (!report || typeof report.valid !== "boolean" || !Number.isInteger(report.fixture_count) || report.fixture_count! < 0 || report.fixture_count! > 100 || !report.module_counts || typeof report.module_counts !== "object" || Object.values(report.module_counts).some(count => !Number.isInteger(count) || count < 0 || count > 100) || Object.values(report.module_counts).reduce((sum, count) => sum + count, 0) !== report.fixture_count || !Array.isArray(report.checks) || report.checks.length > 20 || report.checks.some(check => !check || typeof check.id !== "string" || typeof check.label !== "string" || typeof check.passed !== "boolean" || typeof check.details !== "string") || (report.source !== "template" && report.source !== "persisted") || typeof report.seeded !== "boolean" || typeof report.enabled !== "boolean" || typeof report.hidden !== "boolean" || typeof report.configured_visible !== "boolean") throw new Error("MAC fixture validation API returned an invalid report.");
  return report as MacDemoDataValidation;
}
