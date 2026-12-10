import { describe, expect, it, vi } from "vitest";
import {
  listLocalNexusModels,
  streamLocalNexusChat,
  type NexusLocalMessage,
} from "./nexus-local-runtime";

describe("local NEXUS model runtime", () => {
  it("accepts only loopback Ollama URLs before making a request", async () => {
    const fetcher = vi.fn<typeof fetch>();
    await expect(listLocalNexusModels("https://remote.example", fetcher)).rejects.toThrow("loopback");
    await expect(listLocalNexusModels("http://192.168.1.5:11434", fetcher)).rejects.toThrow("loopback");
    expect(fetcher).not.toHaveBeenCalled();
  });

  it("loads installed Ollama models without sending credentials", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      models: [{ name: "qwen2.5-coder:7b", size: 1234 }],
    }), { status: 200 }));
    const models = await listLocalNexusModels("http://127.0.0.1:11434/", fetcher);
    expect(models).toEqual([{ name: "qwen2.5-coder:7b", size: 1234 }]);
    const [url, init] = fetcher.mock.calls[0];
    expect(url).toBe("http://127.0.0.1:11434/api/tags");
    expect(init?.credentials).toBe("omit");
    expect(init?.cache).toBe("no-store");
    expect(new Headers(init?.headers).has("Authorization")).toBe(false);
  });

  it("streams a real local model response and supplies only explicitly attached excerpts", async () => {
    const payload = [
      JSON.stringify({ message: { content: "Found " }, done: false }),
      JSON.stringify({ message: { content: "the function." }, done: false }),
      JSON.stringify({ message: { content: "" }, done: true }),
    ].join("\n") + "\n";
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(payload, {
      status: 200, headers: { "Content-Type": "application/x-ndjson" },
    }));
    let answer = "";
    await streamLocalNexusChat({
      baseUrl: "http://localhost:11434",
      model: "qwen2.5-coder:7b",
      messages: [{ role: "user", content: "Explain this file." }],
      workspaceFiles: [{ path: "src/app.ts", content: "export function greet() {}" }],
      onDelta: (delta) => { answer += delta; },
    }, fetcher);
    expect(answer).toBe("Found the function.");
    const body = JSON.parse(String(fetcher.mock.calls[0][1]?.body));
    expect(body.stream).toBe(true);
    expect(body.messages[0].role).toBe("system");
    expect(body.messages[1].content).toContain("src/app.ts");
    expect(body.messages[1].content).toContain("export function greet()");
  });

  it("rejects an incomplete model stream", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(
      JSON.stringify({ message: { content: "partial" }, done: false }) + "\n",
      { status: 200 },
    ));
    await expect(streamLocalNexusChat({
      baseUrl: "http://127.0.0.1:11434",
      model: "model",
      messages: [{ role: "user", content: "Hi" }],
      onDelta: () => {},
    }, fetcher)).rejects.toThrow("without a completed answer");
  });

  it("rejects oversized or invalid conversation history before sending", async () => {
    const fetcher = vi.fn<typeof fetch>();
    const messages: NexusLocalMessage[] = [{
      id: "1", role: "user", content: "x".repeat(8_001), mode: "ask",
    }];
    await expect(streamLocalNexusChat({
      baseUrl: "http://127.0.0.1:11434",
      model: "model",
      messages: messages.map(({ role, content }) => ({ role, content })),
      onDelta: () => {},
    }, fetcher)).rejects.toThrow("1 to 8,000");
    expect(fetcher).not.toHaveBeenCalled();
  });
});
