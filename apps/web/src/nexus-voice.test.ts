import { describe, expect, it, vi } from "vitest";
import { createNexusSpeechRecognition, type NexusSpeechRecognition } from "./nexus-voice";

class FakeRecognition implements NexusSpeechRecognition {
  continuous = true;
  interimResults = false;
  lang = "";
  onresult: NexusSpeechRecognition["onresult"] = null;
  onend: NexusSpeechRecognition["onend"] = null;
  onerror: NexusSpeechRecognition["onerror"] = null;
  start = vi.fn();
  stop = vi.fn();
  abort = vi.fn();
}

describe("createNexusSpeechRecognition", () => {
  it("returns null when the browser does not expose speech recognition", () => {
    expect(createNexusSpeechRecognition({} as Window, "en-US")).toBeNull();
  });

  it("configures the native constructor for editable interim dictation", () => {
    const target = { SpeechRecognition: FakeRecognition } as unknown as Window;
    const result = createNexusSpeechRecognition(target, "en-GB");
    expect(result).toBeInstanceOf(FakeRecognition);
    expect(result?.continuous).toBe(false);
    expect(result?.interimResults).toBe(true);
    expect(result?.lang).toBe("en-GB");
  });

  it("supports the WebKit-prefixed browser constructor", () => {
    const target = { webkitSpeechRecognition: FakeRecognition } as unknown as Window;
    expect(createNexusSpeechRecognition(target, "fr-FR")?.lang).toBe("fr-FR");
  });
});
