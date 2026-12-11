export interface NexusContextFile {
  path: string;
  content: string;
}

export function isNexusContextPathAllowed(path: string): boolean {
  try {
    validateRelativePath(path);
    return true;
  } catch {
    return false;
  }
}

export type NexusContextReader = (path: string, signal?: AbortSignal) => Promise<string>;

export const MAX_NEXUS_CONTEXT_FILES = 5;
export const MAX_NEXUS_CONTEXT_FILE_CHARS = 8_000;
export const MAX_NEXUS_CONTEXT_TOTAL_CHARS = 40_000;

export const MAX_NEXUS_TASK_CONTEXT_CHARS = 24_000;

/** Format only caller-selected excerpts for an approval-ready task plan. */
export function formatNexusTaskContext(excerpts: NexusContextFile[]): string {
  const context = excerpts
    .map((file) => "Selected file: " + file.path + "\n" + file.content)
    .join("\n\n");
  if (context.length > MAX_NEXUS_TASK_CONTEXT_CHARS) {
    throw new TypeError("Selected plan context exceeds the 24,000-character task limit. Remove files or shorten the selection.");
  }
  return context;
}

const EXCLUDED_DIRECTORIES = new Set([
  ".git", ".hg", ".svn", ".venv", "venv", "node_modules", "__pycache__",
  ".next", "dist", "build", "coverage", ".ssh", ".aws", ".azure", ".gnupg",
  ".docker", ".kube", ".terraform", ".config", ".secrets", ".credentials",
]);
const EXCLUDED_NAMES = new Set([
  ".env", ".npmrc", ".pypirc", ".netrc", ".envrc", ".git-credentials",
  "credentials", "secrets", "private_keys", "private-keys",
  "service_accounts", "service-accounts", "id_rsa", "id_ed25519",
  "id_ecdsa", "id_dsa", "known_hosts", "credentials.json",
  "secrets.json", "secret.json", "service-account.json",
  "service_account.json", "application_default_credentials.json",
  "terraform.tfstate", "terraform.tfstate.backup",
]);
const SENSITIVE_NAME = /(?:^|[._-])(?:api[_-]?key|access[_-]?key(?:[_-]?id)?|access[_-]?token|refresh[_-]?token|client[_-]?secret|password|passwd|secret|secrets|credential|credentials|private[_-]?key|database[_-]?url|mongo(?:db)?[_-]?uri|redis[_-]?url|connection[_-]?string|token)(?:[._-]|$)/i;
const SENSITIVE_SUFFIXES = [
  ".pem", ".key", ".p12", ".pfx", ".crt", ".cer", ".der", ".ppk",
  ".jks", ".keystore", ".kdbx", ".mobileprovision", ".gpg", ".pgp",
  ".asc", ".p8", ".p7b", ".p7c", ".p7m", ".p7s",
];

function validateRelativePath(path: string): string {
  const clean = path.trim();
  const parts = clean.split("/");
  const lowered = parts.map((part) => part.toLowerCase());
  const basename = lowered[lowered.length - 1] ?? "";
  const sensitive = lowered.some((part) =>
    EXCLUDED_DIRECTORIES.has(part) || EXCLUDED_NAMES.has(part) ||
    part.startsWith(".env") || SENSITIVE_NAME.test(part) ||
    SENSITIVE_SUFFIXES.some((suffix) => part.endsWith(suffix))
  );
  if (
    !clean || clean.length > 1_024 || clean.startsWith("/") ||
    clean.includes("\\") || clean.includes("\0") ||
    parts.some((part) => !part || part === "." || part === ".." || part.includes(":")) ||
    /^[a-z]:/i.test(clean) || sensitive || basename === "secrets.json"
  ) {
    throw new TypeError("Selected context paths must be safe workspace-relative paths.");
  }
  return clean;
}

/**
 * Read only paths explicitly selected by the user. Never enumerate a workspace
 * here: the caller must provide the selected path list and an authorized reader.
 */
export async function loadNexusWorkspaceExcerpts(
  selectedPaths: string[],
  readFile: NexusContextReader,
  activeFile?: NexusContextFile | null,
  signal?: AbortSignal,
): Promise<NexusContextFile[]> {
  if (!Array.isArray(selectedPaths) || selectedPaths.length < 1 || selectedPaths.length > MAX_NEXUS_CONTEXT_FILES) {
    throw new TypeError("Select between one and five workspace files.");
  }

  const normalized = selectedPaths.map(validateRelativePath);
  const seen = new Set<string>();
  for (const path of normalized) {
    const folded = path.toLocaleLowerCase("en-US");
    if (seen.has(folded)) throw new TypeError("A workspace file may only be attached once.");
    seen.add(folded);
  }

  const result: NexusContextFile[] = [];
  let total = 0;
  for (const path of normalized) {
    if (signal?.aborted) throw new DOMException("Context loading was cancelled.", "AbortError");
    const content = activeFile?.path === path ? activeFile.content : await readFile(path, signal);
    if (signal?.aborted) throw new DOMException("Context loading was cancelled.", "AbortError");
    if (typeof content !== "string" || content.length > MAX_NEXUS_CONTEXT_FILE_CHARS) {
      throw new TypeError(`Selected file ${path} exceeds the 8,000-character context limit.`);
    }
    total += path.length + content.length;
    if (total > MAX_NEXUS_CONTEXT_TOTAL_CHARS) {
      throw new TypeError("Selected workspace files exceed the 40,000-character context budget.");
    }
    result.push({ path, content });
  }
  return result;
}
