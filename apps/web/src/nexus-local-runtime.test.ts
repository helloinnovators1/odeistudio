import { describe, expect, it, vi } from "vitest";
import {
  listLocalNexusModels,
  runLocalNexusAgent,
  streamLocalNexusChat,
  type NexusLocalMessage,
  type NexusLocalAgentActivity,
} from "./nexus-local-runtime";

describe("local NEXUS model runtime", () => {
  it("uses the constrained desktop IPC bridge when running inside ODEI desktop", async () => {
    const original = Object.getOwnPropertyDescriptor(globalThis, "window");
    const listModels = vi.fn().mockResolvedValue([{ name: "qwen2.5-coder:7b", size: 1234 }]);
    const chat = vi.fn();
    const chatStream = vi.fn(async (
      _baseUrl: string,
      _payload: Record<string, unknown>,
      _requestId: string,
      onChunk: (chunk: Uint8Array) => void,
      onDone: (error?: string) => void,
    ) => {
      const encoder = new TextEncoder();
      for (const line of [
        JSON.stringify({ message: { content: "Desktop " }, done: false }),
        JSON.stringify({ message: { content: "Ollama." }, done: false }),
        JSON.stringify({ message: { content: "" }, done: true }),
      ]) onChunk(encoder.encode(line + "\n"));
      onDone();
      return { status: 200, contentType: "application/x-ndjson" };
    });
    const cancel = vi.fn().mockResolvedValue(true);
    Object.defineProperty(globalThis, "window", {
      configurable: true,
      value: { odeiDesktop: { localModel: { listModels, chat, chatStream, cancel } } },
    });
    try {
      const models = await listLocalNexusModels("http://127.0.0.1:11434");
      expect(models).toEqual([{ name: "qwen2.5-coder:7b", size: 1234 }]);
      let answer = "";
      await streamLocalNexusChat({
        baseUrl: "http://127.0.0.1:11434",
        model: "qwen2.5-coder:7b",
        messages: [{ role: "user", content: "Say hello." }],
        onDelta: (delta) => { answer += delta; },
      });
      expect(answer).toBe("Desktop Ollama.");
      expect(listModels).toHaveBeenCalledWith("http://127.0.0.1:11434");
      expect(chatStream).toHaveBeenCalledWith(
        "http://127.0.0.1:11434",
        expect.objectContaining({ model: "qwen2.5-coder:7b", stream: true }),
        expect.any(String),
        expect.any(Function),
        expect.any(Function),
      );
      expect(chat).not.toHaveBeenCalled();
    } finally {
      if (original) Object.defineProperty(globalThis, "window", original);
      else Reflect.deleteProperty(globalThis, "window");
    }
  });

  it("preserves delayed desktop IPC chunks before a later disconnect event", async () => {
    const original = Object.getOwnPropertyDescriptor(globalThis, "window");
    const partial = "Partial local answer recovered after reconnect. ".repeat(16);
    const chatStream = vi.fn(async (
      _baseUrl: string,
      _payload: Record<string, unknown>,
      _requestId: string,
      onChunk: (chunk: Uint8Array) => void,
      onDone: (error?: string) => void,
    ) => {
      setTimeout(() => {
        onChunk(new TextEncoder().encode(JSON.stringify({
          message: { content: partial }, done: false,
        }) + "\n"));
      }, 0);
      setTimeout(() => onDone("simulated local model disconnect"), 25);
      return { status: 200, contentType: "application/x-ndjson" };
    });
    Object.defineProperty(globalThis, "window", {
      configurable: true,
      value: { odeiDesktop: { localModel: { listModels: vi.fn(), chat: vi.fn(), chatStream, cancel: vi.fn() } } },
    });
    try {
      let answer = "";
      await expect(streamLocalNexusChat({
        baseUrl: "http://127.0.0.1:11434",
        model: "qwen2.5-coder:7b",
        messages: [{ role: "user", content: "Recover a partial answer." }],
        onDelta: (delta) => { answer += delta; },
      })).rejects.toThrow("local model reported an error");
      expect(answer).toBe(partial);
      expect(chatStream).toHaveBeenCalledTimes(1);
    } finally {
      if (original) Object.defineProperty(globalThis, "window", original);
      else Reflect.deleteProperty(globalThis, "window");
    }
  });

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
      workspaceFiles: [{ path: "src/app.ts", content: "export function greet() {}\\nOPENAI_API_KEY=supersecretlocalvalue\\nAWS_SECRET_ACCESS_KEY=superawssecret\\nGITHUB_TOKEN=ghp_123456789012345678901234567890\\nMONGODB_URI=mongodb+srv://user:superdbsecret@cluster.example/db" }],
      onDelta: (delta) => { answer += delta; },
    }, fetcher);
    expect(answer).toBe("Found the function.");
    const body = JSON.parse(String(fetcher.mock.calls[0][1]?.body));
    expect(body.stream).toBe(true);
    expect(body.messages[0].role).toBe("system");
    expect(body.messages[1].content).toContain("src/app.ts");
    expect(body.messages[1].content).toContain("export function greet()");
    expect(body.messages[1].content).not.toContain("supersecretlocalvalue");
    expect(body.messages[1].content).not.toContain("superawssecret");
    expect(body.messages[1].content).not.toContain("ghp_123456789012345678901234567890");
    expect(body.messages[1].content).not.toContain("superdbsecret");
  });

  it("does not mutate the persisted conversation while attaching workspace context", async () => {
    const messages = [{ role: "user" as const, content: "Explain this file." }];
    const original = structuredClone(messages);
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(
      JSON.stringify({ message: { content: "Answer." }, done: true }) + "\n",
      { status: 200 },
    ));
    await streamLocalNexusChat({
      baseUrl: "http://127.0.0.1:11434",
      model: "model",
      messages,
      workspaceFiles: [{ path: "src/app.ts", content: "export const answer = 42;" }],
      onDelta: () => {},
    }, fetcher);
    expect(messages).toEqual(original);
    const body = JSON.parse(String(fetcher.mock.calls[0][1]?.body));
    expect(body.messages.at(-1).content).toContain("src/app.ts");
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


describe("local NEXUS Agent tools", () => {
  it("executes only bounded read-only tools over the explicitly attached files", async () => {
    const fetcher = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(new Response(JSON.stringify({
        message: {
          role: "assistant",
          content: "",
          tool_calls: [{
            function: { name: "search_attached_files", arguments: { query: "greet" } },
          }],
        },
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({
        message: { role: "assistant", content: "I found greet() in src/app.ts.", tool_calls: [] },
      }), { status: 200 }));
    const activities: NexusLocalAgentActivity[] = [];
    const result = await runLocalNexusAgent({
      baseUrl: "http://127.0.0.1:11434",
      model: "qwen2.5-coder:7b",
      messages: [{ role: "user", content: "Find the greet function." }],
      workspaceFiles: [{ path: "src/app.ts", content: "export function greet() {}" }],
      onToolActivity: (activity) => activities.push(activity),
    }, fetcher);
    expect(activities).toEqual([
      { call_number: 1, tool_name: "search_attached_files", status: "started" },
      { call_number: 1, tool_name: "search_attached_files", status: "completed" },
    ]);
    expect(result).toMatchObject({
      answer: "I found greet() in src/app.ts.",
      tool_calls: 1,
      tool_names: ["search_attached_files"],
    });
    const secondRequest = JSON.parse(String(fetcher.mock.calls[1][1]?.body));
    expect(secondRequest.messages.some((item: { role: string; content?: string; tool_name?: string }) =>
      item.role === "tool" && item.tool_name === "search_attached_files" && item.content?.includes("src/app.ts"))).toBe(true);
    expect(secondRequest.tools).toHaveLength(6);
    expect(JSON.stringify(secondRequest.tools)).not.toMatch(/shell|terminal|execute_command/i);
  });

  it("exposes local proposal submission only with separate consent and creates a review-only proposal", async () => {
    const fetcher = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(new Response(JSON.stringify({
        message: {
          role: "assistant", content: "",
          tool_calls: [{
            function: {
              name: "propose_workspace_changes",
              arguments: {
                title: "Improve main module",
                changes: { "src/main.ts": "export const ready = true;" },
              },
            },
          }],
        },
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({
        message: { role: "assistant", content: "I created a pending review proposal." },
      }), { status: 200 }));
    const onProposeChanges = vi.fn().mockResolvedValue({
      proposal_id: "proposal-local-1", title: "Improve main module",
    });
    const result = await runLocalNexusAgent({
      baseUrl: "http://127.0.0.1:11434",
      model: "qwen2.5-coder:7b",
      messages: [{ role: "user", content: "Propose a fix to main.ts." }],
      workspaceFiles: [],
      availableWorkspaceFiles: [{ path: "src/main.ts", size: 64 }],
      readWorkspaceFile: vi.fn().mockResolvedValue("export const ready = false;"),
      localModelStorageConsent: true,
      onProposeChanges,
    }, fetcher);
    expect(result.proposal_ids).toEqual(["proposal-local-1"]);
    expect(result.tool_names).toContain("propose_workspace_changes");
    expect(onProposeChanges).toHaveBeenCalledWith(
      "Improve main module", { "src/main.ts": "export const ready = true;" },
    );
    const firstRequest = JSON.parse(String(fetcher.mock.calls[0][1]?.body));
    expect(firstRequest.tools.some((tool: { function?: { name?: string } }) =>
      tool.function?.name === "propose_workspace_changes")).toBe(true);
    const secondRequest = JSON.parse(String(fetcher.mock.calls[1][1]?.body));
    const toolReply = secondRequest.messages.find((item: { role: string; tool_name?: string }) =>
      item.role === "tool" && item.tool_name === "propose_workspace_changes");
    expect(toolReply.content).toContain("pending_owner_review");
    expect(toolReply.content).toContain("application_enabled");
  });

  it("limits each local Agent request to one review proposal", async () => {
    const call = {
      function: {
        name: "propose_workspace_changes",
        arguments: { title: "One proposal", changes: { "src/main.ts": "changed" } },
      },
    };
    const fetcher = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(new Response(JSON.stringify({
        message: { role: "assistant", content: "", tool_calls: [call] },
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({
        message: { role: "assistant", content: "", tool_calls: [call] },
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({
        message: { role: "assistant", content: "One proposal is ready for review." },
      }), { status: 200 }));
    const onProposeChanges = vi.fn().mockResolvedValue({
      proposal_id: "proposal-once", title: "One proposal",
    });
    const result = await runLocalNexusAgent({
      baseUrl: "http://127.0.0.1:11434",
      model: "model",
      messages: [{ role: "user", content: "Propose a change." }],
      workspaceFiles: [],
      availableWorkspaceFiles: [{ path: "src/main.ts", size: 10 }],
      readWorkspaceFile: vi.fn().mockResolvedValue("before"),
      localModelStorageConsent: true,
      onProposeChanges,
    }, fetcher);
    expect(onProposeChanges).toHaveBeenCalledOnce();
    expect(result.proposal_ids).toEqual(["proposal-once"]);
    const thirdRequest = JSON.parse(String(fetcher.mock.calls[2][1]?.body));
    const failedProposalReply = thirdRequest.messages.find((item: { role: string; tool_name?: string; content?: string }) =>
      item.role === "tool" && item.tool_name === "propose_workspace_changes" &&
      item.content?.includes("Only one review proposal"));
    expect(failedProposalReply).toBeDefined();
  });

  it("does not expose local proposal tools when the explicit storage consent is absent", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      message: {
        role: "assistant", content: "",
        tool_calls: [{
          function: {
            name: "propose_workspace_changes",
            arguments: { title: "No consent", changes: { "src/main.ts": "changed" } },
          },
        }],
      },
    }), { status: 200 }));
    await expect(runLocalNexusAgent({
      baseUrl: "http://127.0.0.1:11434",
      model: "model",
      messages: [{ role: "user", content: "Propose a change." }],
      workspaceFiles: [{ path: "src/main.ts", content: "base" }],
    }, fetcher)).rejects.toThrow("unregistered tool");
    const body = JSON.parse(String(fetcher.mock.calls[0][1]?.body));
    expect(body.tools.some((tool: { function?: { name?: string } }) =>
      tool.function?.name === "propose_workspace_changes")).toBe(false);
  });

  it("lets local Agent read only files in the explicitly selected workspace index", async () => {
    const fetcher = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(new Response(JSON.stringify({
        message: {
          role: "assistant", content: "",
          tool_calls: [{
            function: { name: "read_workspace_file", arguments: { path: "src/main.ts" } },
          }],
        },
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({
        message: { role: "assistant", content: "I inspected src/main.ts safely." },
      }), { status: 200 }));
    const readWorkspaceFile = vi.fn().mockResolvedValue(
      "export const ready = true;\\nOPENAI_API_KEY=private-workspace-secret",
    );
    const result = await runLocalNexusAgent({
      baseUrl: "http://127.0.0.1:11434",
      model: "qwen2.5-coder:7b",
      messages: [{ role: "user", content: "Inspect the main module." }],
      workspaceFiles: [],
      availableWorkspaceFiles: [
        { path: "src/main.ts", size: 64 },
        { path: ".env.production", size: 32 },
      ],
      readWorkspaceFile,
    }, fetcher);

    expect(result.answer).toBe("I inspected src/main.ts safely.");
    expect(result.tool_names).toContain("read_workspace_file");
    expect(readWorkspaceFile).toHaveBeenCalledOnce();
    expect(readWorkspaceFile).toHaveBeenCalledWith("src/main.ts", undefined);
    const secondRequest = JSON.parse(String(fetcher.mock.calls[1][1]?.body));
    const toolReply = secondRequest.messages.find((item: { role: string }) => item.role === "tool");
    expect(toolReply.content).toContain("src/main.ts");
    expect(toolReply.content).toContain("[REDACTED]");
    expect(toolReply.content).not.toContain("private-workspace-secret");
    expect(JSON.stringify(secondRequest.tools)).not.toMatch(/shell|terminal|execute_command|write_file/i);
  });

  it("pages workspace search through only the requested safe-file window", async () => {
    const fetcher = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(new Response(JSON.stringify({
        message: {
          role: "assistant", content: "",
          tool_calls: [{
            function: { name: "search_workspace_files", arguments: { query: "needle", offset: 1 } },
          }],
        },
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({
        message: { role: "assistant", content: "Found the requested symbol in src/b.ts." },
      }), { status: 200 }));
    const readWorkspaceFile = vi.fn(async (path: string) =>
      path === "src/b.ts" ? "export const needle = true;" : "not read",
    );
    await runLocalNexusAgent({
      baseUrl: "http://127.0.0.1:11434",
      model: "model",
      messages: [{ role: "user", content: "Search for needle." }],
      workspaceFiles: [],
      availableWorkspaceFiles: [
        { path: "src/a.ts", size: 20 },
        { path: "src/b.ts", size: 30 },
      ],
      readWorkspaceFile,
    }, fetcher);
    expect(readWorkspaceFile).toHaveBeenCalledOnce();
    expect(readWorkspaceFile).toHaveBeenCalledWith("src/b.ts", undefined);
    const secondRequest = JSON.parse(String(fetcher.mock.calls[1][1]?.body));
    const toolReply = secondRequest.messages.find((item: { role: string }) => item.role === "tool");
    expect(toolReply.content).toContain("src/b.ts");
    expect(toolReply.content).toContain("needle");
    expect(toolReply.content).toContain('"next_offset":null');
  });

  it("requires a bounded workspace reader before exposing un-attached file metadata", async () => {
    const fetcher = vi.fn<typeof fetch>();
    await expect(runLocalNexusAgent({
      baseUrl: "http://127.0.0.1:11434",
      model: "model",
      messages: [{ role: "user", content: "Inspect this workspace." }],
      workspaceFiles: [],
      availableWorkspaceFiles: [{ path: "src/main.ts", size: 100 }],
    }, fetcher)).rejects.toThrow("workspace file reader is required");
    expect(fetcher).not.toHaveBeenCalled();
  });

  it("rejects workspace reads outside the selected safe-file index", async () => {
    const fetcher = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(new Response(JSON.stringify({
        message: {
          role: "assistant", content: "",
          tool_calls: [{
            function: { name: "read_workspace_file", arguments: { path: "src/other.ts" } },
          }],
        },
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({
        message: { role: "assistant", content: "The requested file was not in the selected workspace." },
      }), { status: 200 }));
    const readWorkspaceFile = vi.fn();
    const activities: NexusLocalAgentActivity[] = [];
    await runLocalNexusAgent({
      baseUrl: "http://127.0.0.1:11434",
      model: "model",
      messages: [{ role: "user", content: "Read another file." }],
      workspaceFiles: [],
      availableWorkspaceFiles: [{ path: "src/main.ts", size: 64 }],
      readWorkspaceFile,
      onToolActivity: (activity) => activities.push(activity),
    }, fetcher);
    expect(activities).toEqual([
      { call_number: 1, tool_name: "read_workspace_file", status: "started" },
      { call_number: 1, tool_name: "read_workspace_file", status: "failed" },
    ]);
    expect(readWorkspaceFile).not.toHaveBeenCalled();
    const secondRequest = JSON.parse(String(fetcher.mock.calls[1][1]?.body));
    expect(secondRequest.messages.some((item: { role: string; content?: string }) =>
      item.role === "tool" && item.content?.includes("not in the explicitly selected workspace"))).toBe(true);
  });

  it("rejects unregistered tool calls instead of executing arbitrary actions", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      message: {
        role: "assistant",
        content: "",
        tool_calls: [{ function: { name: "run_shell_command", arguments: { command: "whoami" } } }],
      },
    }), { status: 200 }));
    await expect(runLocalNexusAgent({
      baseUrl: "http://127.0.0.1:11434",
      model: "model",
      messages: [{ role: "user", content: "Run a command." }],
      workspaceFiles: [{ path: "README.md", content: "project" }],
    }, fetcher)).rejects.toThrow("unregistered tool");
  });
});

describe("local repository path boundary", () => {
  it("rejects sensitive or traversal paths before a local model request", async () => {
    const fetcher = vi.fn<typeof fetch>();
    for (const path of [
      "../.env", ".env.production.local", "config/credentials.json",
      "secrets/service-account.json", "keys/id_rsa", "keys/access_key_id", "config/password.txt", "config/database_url.txt", "server.key",
      "private/client_secret.json", ".ssh/known_hosts",
    ]) {
      await expect(streamLocalNexusChat({
        baseUrl: "http://127.0.0.1:11434",
        model: "model",
        messages: [{ role: "user", content: "Read this." }],
        workspaceFiles: [{ path, content: "secret" }],
        onDelta: () => {},
      }, fetcher)).rejects.toThrow("safe, workspace-relative");
    }
    expect(fetcher).not.toHaveBeenCalled();
  });

});
