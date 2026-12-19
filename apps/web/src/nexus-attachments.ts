export interface NexusImageAttachment {
  attachment_id: string;
  mime_type: "image/jpeg" | "image/png" | "image/webp" | "image/gif";
  byte_size: number;
  sha256: string;
  scan_status: "quarantined" | "clean" | "rejected" | "review_required";
  model_usable: boolean;
  width?: number;
  height?: number;
}

const MAX_IMAGE_BYTES = 10 * 1024 * 1024;
const ALLOWED_TYPES = new Set(["image/jpeg", "image/png", "image/webp", "image/gif"]);

function apiBase(value: string): string {
  const url = new URL(value);
  const loopback = url.protocol === "http:" && ["localhost", "127.0.0.1", "[::1]"].includes(url.hostname);
  if ((url.protocol !== "https:" && !loopback) || url.username || url.password || url.search || url.hash) {
    throw new TypeError("NEXUS API must use HTTPS (or loopback HTTP) without URL credentials or query parameters.");
  }
  return url.toString().replace(/\/+$/, "");
}

function identifier(value: string, label: string): string {
  const clean = value.trim();
  if (!clean || clean.length > 128) throw new TypeError(label + " is invalid.");
  return clean;
}

function tokenValue(value: string): string {
  const token = value.trim();
  if (!token || token.length > 16_384 || /[\r\n]/.test(token)) throw new TypeError("A valid in-memory access token is required.");
  return token;
}

async function readJson(response: Response): Promise<Record<string, unknown>> {
  const raw = await response.text();
  if (raw.length > 8_000) throw new Error("NEXUS returned an oversized attachment response.");
  let value: unknown;
  try { value = raw ? JSON.parse(raw) : {}; } catch { throw new Error("NEXUS returned invalid attachment data."); }
  if (!value || typeof value !== "object" || Array.isArray(value)) throw new Error("NEXUS returned invalid attachment data.");
  return value as Record<string, unknown>;
}

export async function uploadNexusImageAttachment(
  apiBaseUrl: string, organizationIdValue: string, projectIdValue: string,
  conversationIdValue: string, accessTokenValue: string, file: File,
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusImageAttachment> {
  const base = apiBase(apiBaseUrl);
  const organizationId = identifier(organizationIdValue, "Organization ID");
  const projectId = identifier(projectIdValue, "Project ID");
  const conversationId = identifier(conversationIdValue, "Conversation ID");
  const token = tokenValue(accessTokenValue);
  if (!(file instanceof Blob) || !ALLOWED_TYPES.has(file.type) || file.size < 1 || file.size > MAX_IMAGE_BYTES) {
    throw new TypeError("Choose a JPEG, PNG, WebP or GIF image between 1 byte and 10 MiB.");
  }
  const url = base + "/api/v1/organizations/" + encodeURIComponent(organizationId)
    + "/projects/" + encodeURIComponent(projectId) + "/nexus/conversations/"
    + encodeURIComponent(conversationId) + "/attachments";
  const response = await fetcher(url, {
    method: "POST",
    headers: { Authorization: "Bearer " + token, "Content-Type": file.type, Accept: "application/json" },
    body: file, cache: "no-store", credentials: "omit", redirect: "error", signal,
  });
  const payload = await readJson(response);
  if (!response.ok) throw new Error("NEXUS image upload failed (" + response.status + ").");
  if (typeof payload.attachment_id !== "string" || !/^[a-f0-9]{32}$/.test(payload.attachment_id)
    || payload.mime_type !== file.type || payload.byte_size !== file.size
    || typeof payload.sha256 !== "string" || !/^[a-f0-9]{64}$/.test(payload.sha256)
    || payload.scan_status !== "quarantined" || payload.model_usable !== false) {
    throw new Error("NEXUS returned an invalid quarantined attachment contract.");
  }
  return payload as unknown as NexusImageAttachment;
}

export async function listNexusImageAttachments(
  apiBaseUrl: string, organizationIdValue: string, projectIdValue: string,
  conversationIdValue: string, accessTokenValue: string,
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<NexusImageAttachment[]> {
  const base = apiBase(apiBaseUrl);
  const organizationId = identifier(organizationIdValue, "Organization ID");
  const projectId = identifier(projectIdValue, "Project ID");
  const conversationId = identifier(conversationIdValue, "Conversation ID");
  const token = tokenValue(accessTokenValue);
  const url = base + "/api/v1/organizations/" + encodeURIComponent(organizationId)
    + "/projects/" + encodeURIComponent(projectId) + "/nexus/conversations/"
    + encodeURIComponent(conversationId) + "/attachments";
  const response = await fetcher(url, {
    method: "GET", headers: { Authorization: "Bearer " + token, Accept: "application/json" },
    cache: "no-store", credentials: "omit", redirect: "error", signal,
  });
  const payload = await readJson(response);
  if (!response.ok) throw new Error("NEXUS could not load image attachments (" + response.status + ").");
  if (!Array.isArray(payload.attachments) || payload.attachments.length > 8) {
    throw new Error("NEXUS returned an invalid attachment list.");
  }
  const ids = new Set<string>();
  return payload.attachments.map((value) => {
    if (!value || typeof value !== "object" || Array.isArray(value)) throw new Error("NEXUS returned invalid attachment metadata.");
    const item = value as Record<string, unknown>;
    if (typeof item.attachment_id !== "string" || !/^[a-f0-9]{32}$/.test(item.attachment_id)
      || ids.has(item.attachment_id)
      || typeof item.mime_type !== "string" || !ALLOWED_TYPES.has(item.mime_type)
      || !Number.isSafeInteger(item.byte_size) || (item.byte_size as number) < 1 || (item.byte_size as number) > MAX_IMAGE_BYTES
      || typeof item.sha256 !== "string" || !/^[a-f0-9]{64}$/.test(item.sha256)
      || !["quarantined", "clean", "rejected", "review_required"].includes(String(item.scan_status))
      || typeof item.model_usable !== "boolean"
      || (item.model_usable && item.scan_status !== "clean")
      || (item.model_usable && (
        !Number.isSafeInteger(item.width) || (item.width as number) < 1 || (item.width as number) > 8192
        || !Number.isSafeInteger(item.height) || (item.height as number) < 1 || (item.height as number) > 8192
      ))) {
      throw new Error("NEXUS returned invalid attachment metadata.");
    }
    ids.add(item.attachment_id);
    return item as unknown as NexusImageAttachment;
  });
}

export async function deleteNexusImageAttachment(
  apiBaseUrl: string, organizationIdValue: string, projectIdValue: string,
  conversationIdValue: string, attachmentIdValue: string, accessTokenValue: string,
  fetcher: typeof fetch = fetch, signal?: AbortSignal,
): Promise<void> {
  const base = apiBase(apiBaseUrl);
  const organizationId = identifier(organizationIdValue, "Organization ID");
  const projectId = identifier(projectIdValue, "Project ID");
  const conversationId = identifier(conversationIdValue, "Conversation ID");
  const attachmentId = identifier(attachmentIdValue, "Attachment ID");
  const token = tokenValue(accessTokenValue);
  const url = base + "/api/v1/organizations/" + encodeURIComponent(organizationId)
    + "/projects/" + encodeURIComponent(projectId) + "/nexus/conversations/"
    + encodeURIComponent(conversationId) + "/attachments/" + encodeURIComponent(attachmentId);
  const response = await fetcher(url, {
    method: "DELETE", headers: { Authorization: "Bearer " + token, Accept: "application/json" },
    cache: "no-store", credentials: "omit", redirect: "error", signal,
  });
  if (!response.ok) throw new Error("NEXUS could not remove the quarantined image (" + response.status + ").");
  const payload = await readJson(response);
  if (payload.attachment_id !== attachmentId || payload.deleted !== true) {
    throw new Error("NEXUS returned an invalid attachment deletion confirmation.");
  }
}
