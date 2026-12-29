import { describe, expect, it } from "vitest";
import {
  CHAT_PANEL_SIDE_STORAGE_KEY,
  DEFAULT_EDITOR_FONT_SIZE,
  EDITOR_FONT_SIZE_STORAGE_KEY,
  normalizeEditorFontSize,
  readEditorFontSize,
  writeEditorFontSize,
  DEFAULT_CHAT_PANEL_SIDE,
  isToggleNexusChatShortcut,
  languageForPath,
  normalizeChatPanelSide,
  readChatPanelSide,
  writeChatPanelSide,
} from "./ide-preferences";

describe("NEXUS chat panel preference", () => {
  it("defaults to the right and normalizes invalid values", () => {
    expect(DEFAULT_CHAT_PANEL_SIDE).toBe("right");
    expect(normalizeChatPanelSide("left")).toBe("left");
    expect(normalizeChatPanelSide("unexpected")).toBe("right");
  });

  it("reads and writes the selected side using the stable preference key", () => {
    const values = new Map<string, string>();
    const storage = {
      getItem: (key: string) => values.get(key) ?? null,
      setItem: (key: string, value: string) => values.set(key, value),
    };
    writeChatPanelSide("left", storage);
    expect(values.get(CHAT_PANEL_SIDE_STORAGE_KEY)).toBe("left");
    expect(readChatPanelSide(storage)).toBe("left");
  });

  it("fails safely when browser storage is unavailable", () => {
    expect(readChatPanelSide({
      getItem: () => { throw new Error("blocked"); },
    })).toBe("right");
    expect(() => writeChatPanelSide("left", {
      setItem: () => { throw new Error("blocked"); },
    })).not.toThrow();
  });

  it("recognizes Command+I and Ctrl+I but not unrelated shortcuts", () => {
    expect(isToggleNexusChatShortcut({
      key: "i", metaKey: true, ctrlKey: false, altKey: false, shiftKey: false,
    })).toBe(true);
    expect(isToggleNexusChatShortcut({
      key: "I", metaKey: false, ctrlKey: true, altKey: false, shiftKey: false,
    })).toBe(true);
    expect(isToggleNexusChatShortcut({
      key: "i", metaKey: true, ctrlKey: false, altKey: false, shiftKey: true,
    })).toBe(false);
  });

  it("maps common source extensions to Monaco languages", () => {
    expect(languageForPath("src/App.tsx")).toBe("typescript");
    expect(languageForPath("server/main.py")).toBe("python");
    expect(languageForPath("README.md")).toBe("markdown");
    expect(languageForPath("notes.unknown")).toBe("plaintext");
  });
});


describe("IDE editor font-size preference", () => {
  it("defaults to 13px and accepts only supported sizes", () => {
    expect(DEFAULT_EDITOR_FONT_SIZE).toBe(13);
    expect(normalizeEditorFontSize("12")).toBe(12);
    expect(normalizeEditorFontSize(14)).toBe(14);
    expect(normalizeEditorFontSize(16)).toBe(16);
    expect(normalizeEditorFontSize("100")).toBe(13);
    expect(normalizeEditorFontSize("invalid")).toBe(13);
  });

  it("persists the selected font size using a stable browser key", () => {
    const values = new Map<string, string>();
    const storage = {
      getItem: (key: string) => values.get(key) ?? null,
      setItem: (key: string, value: string) => values.set(key, value),
    };
    writeEditorFontSize(16, storage);
    expect(values.get(EDITOR_FONT_SIZE_STORAGE_KEY)).toBe("16");
    expect(readEditorFontSize(storage)).toBe(16);
  });

  it("fails safely when browser storage is unavailable", () => {
    expect(readEditorFontSize({
      getItem: () => { throw new Error("blocked"); },
    })).toBe(13);
    expect(() => writeEditorFontSize(14, {
      setItem: () => { throw new Error("blocked"); },
    })).not.toThrow();
  });
});
