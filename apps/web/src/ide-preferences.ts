export type ChatPanelSide = "left" | "right";

export const CHAT_PANEL_SIDE_STORAGE_KEY = "odei.nexus.chatPanelSide";
export const DEFAULT_CHAT_PANEL_SIDE: ChatPanelSide = "right";

export function normalizeChatPanelSide(value: unknown): ChatPanelSide {
  return value === "left" || value === "right" ? value : DEFAULT_CHAT_PANEL_SIDE;
}

export function readChatPanelSide(storage?: Pick<Storage, "getItem">): ChatPanelSide {
  try {
    const target = storage ?? (typeof window === "undefined" ? undefined : window.localStorage);
    return normalizeChatPanelSide(target?.getItem(CHAT_PANEL_SIDE_STORAGE_KEY));
  } catch {
    return DEFAULT_CHAT_PANEL_SIDE;
  }
}

export function writeChatPanelSide(
  side: ChatPanelSide,
  storage?: Pick<Storage, "setItem">,
): void {
  try {
    const target = storage ?? (typeof window === "undefined" ? undefined : window.localStorage);
    target?.setItem(CHAT_PANEL_SIDE_STORAGE_KEY, normalizeChatPanelSide(side));
  } catch {
    // The preference remains active in memory if browser storage is unavailable.
  }
}

export function isToggleNexusChatShortcut(
  event: Pick<KeyboardEvent, "key" | "metaKey" | "ctrlKey" | "altKey" | "shiftKey">,
): boolean {
  return (
    (event.metaKey || event.ctrlKey) &&
    !event.altKey &&
    !event.shiftKey &&
    event.key.toLowerCase() === "i"
  );
}

export function languageForPath(path: string): string {
  const extension = path.split(".").pop()?.toLowerCase() ?? "";
  const languages: Record<string, string> = {
    c: "c", cc: "cpp", cpp: "cpp", cs: "csharp", css: "css",
    go: "go", html: "html", java: "java", js: "javascript",
    json: "json", jsx: "javascript", md: "markdown", mjs: "javascript",
    php: "php", py: "python", rb: "ruby", rs: "rust", sh: "shell",
    sql: "sql", toml: "ini", ts: "typescript", tsx: "typescript",
    xml: "xml", yaml: "yaml", yml: "yaml",
  };
  return languages[extension] ?? "plaintext";
}


export type EditorFontSize = 12 | 13 | 14 | 16;
export const EDITOR_FONT_SIZE_STORAGE_KEY = "odei.ide.editorFontSize";
export const DEFAULT_EDITOR_FONT_SIZE: EditorFontSize = 13;

export function normalizeEditorFontSize(value: unknown): EditorFontSize {
  const parsed = typeof value === "number" ? value : Number(value);
  return parsed === 12 || parsed === 14 || parsed === 16
    ? parsed
    : DEFAULT_EDITOR_FONT_SIZE;
}

export function readEditorFontSize(storage?: Pick<Storage, "getItem">): EditorFontSize {
  try {
    const target = storage ?? (typeof window === "undefined" ? undefined : window.localStorage);
    return normalizeEditorFontSize(target?.getItem(EDITOR_FONT_SIZE_STORAGE_KEY));
  } catch {
    return DEFAULT_EDITOR_FONT_SIZE;
  }
}

export function writeEditorFontSize(
  size: EditorFontSize,
  storage?: Pick<Storage, "setItem">,
): void {
  try {
    const target = storage ?? (typeof window === "undefined" ? undefined : window.localStorage);
    target?.setItem(EDITOR_FONT_SIZE_STORAGE_KEY, String(normalizeEditorFontSize(size)));
  } catch {
    // Keep the selected value active in memory if browser storage is unavailable.
  }
}


export const EDITOR_WORD_WRAP_STORAGE_KEY = "odei.ide.editorWordWrap";
export const DEFAULT_EDITOR_WORD_WRAP = true;

export function normalizeEditorWordWrap(value: unknown): boolean {
  return value === true || value === "true";
}

export function readEditorWordWrap(storage?: Pick<Storage, "getItem">): boolean {
  try {
    const target = storage ?? (typeof window === "undefined" ? undefined : window.localStorage);
    const stored = target?.getItem(EDITOR_WORD_WRAP_STORAGE_KEY);
    return stored === null || stored === undefined ? DEFAULT_EDITOR_WORD_WRAP : normalizeEditorWordWrap(stored);
  } catch {
    return DEFAULT_EDITOR_WORD_WRAP;
  }
}

export function writeEditorWordWrap(enabled: boolean, storage?: Pick<Storage, "setItem">): void {
  try {
    const target = storage ?? (typeof window === "undefined" ? undefined : window.localStorage);
    target?.setItem(EDITOR_WORD_WRAP_STORAGE_KEY, String(normalizeEditorWordWrap(enabled)));
  } catch {
    // Keep the selected value active in memory if browser storage is unavailable.
  }
}
