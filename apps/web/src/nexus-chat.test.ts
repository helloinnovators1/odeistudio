import { describe, expect, it, vi } from "vitest";
import {
  NexusChatTransportError,
  sendNexusChat,
  sendNexusChatStream,
  sendNexusChatInspection,
  requestNexusAgentStop,
  resumeNexusAgent,
  getNexusPendingContinuation,
  createNexusConversation,
  deleteNexusConversation,
  listNexusConversations,
  getNexusConversation,
  listNexusModels,
  getNexusUsageTotals,
  type NexusChatRequest,
  type NexusChatInspectionResponse,
  type NexusChatInspectionCompletedResponse,
} from "./nexus-chat";

const base: NexusChatRequest = {
  apiBaseUrl: "https://api.example.test/",
  organizationId: "org-a",
  projectId: "project-a",
  accessToken: "ephemeral-token",
  messages: [{ role: "user", content: "Explain this project." }],
  cloudModelConsent: true,
};

function assertInspectionCompleted(
  result: NexusChatInspectionResponse,
): asserts result is NexusChatInspectionCompletedResponse {
  if (result.status === "waiting") throw new Error("Expected a completed inspection response.");
}

function okResponse(overrides: Record<string, unknown> = {}) {
  return new Response(JSON.stringify({
    answer: "This is a read-only explanation.",
    model: "test-model",
    read_only: true,
    tools_executed: 0,
    conversation_persisted: false,
    ...overrides,
  }), { status: 200, headers: { "Content-Type": "application/json" } });
}

describe("NEXUS chat transport", () => {
  it("loads a project-authorized model catalog without exposing credentials", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      models: [{ id: "fast", label: "Fast model", provider: "openai-compatible", model: "vendor/fast", is_default: true, supports_images: false }],
      default_model_id: "fast",
    }), { status: 200 }));
    const models = await listNexusModels(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken, fetcher,
    );
    expect(models[0]).toMatchObject({ id: "fast", label: "Fast model", is_default: true });
    const [url, init] = fetcher.mock.calls[0];
    expect(String(url)).toContain("/nexus/models");
    expect(init?.method).toBe("GET");
    expect(init?.credentials).toBe("omit");
    expect(init?.cache).toBe("no-store");
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer ephemeral-token");
  });

  it("sends only the selected model identifier, never provider credentials", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(okResponse());
    await sendNexusChat({ ...base, modelId: "fast" }, fetcher);
    const body = JSON.parse(String(fetcher.mock.calls[0][1]?.body));
    expect(body.model_id).toBe("fast");
    expect(body).not.toHaveProperty("api_key");
    expect(body).not.toHaveProperty("base_url");
  });
  it("sends the authenticated, consented project-scoped request without credentials or caching", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(okResponse());
    const result = await sendNexusChat(base, fetcher);
    expect(result.answer).toContain("read-only");
    const [url, init] = fetcher.mock.calls[0];
    expect(url).toBe("https://api.example.test/api/v1/organizations/org-a/projects/project-a/nexus/chat");
    expect(init?.credentials).toBe("omit");
    expect(init?.cache).toBe("no-store");
    expect(init?.redirect).toBe("error");
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer ephemeral-token");
    expect(JSON.parse(String(init?.body))).toMatchObject({ cloud_model_consent: true });
  });

  it("binds a chat response to a durable owner-scoped conversation", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(okResponse({
      conversation_persisted: true,
      conversation_id: "conversation-1",
    }));
    const result = await sendNexusChat({ ...base, conversationId: "conversation-1" }, fetcher);
    expect(result.conversation_persisted).toBe(true);
    expect(JSON.parse(String(fetcher.mock.calls[0][1]?.body))).toMatchObject({
      conversation_id: "conversation-1",
    });
  });

  it("creates, lists and loads durable conversations using bearer-only requests", async () => {
    const item = {
      conversation_id: "conversation-1",
      organization_id: "org-a",
      project_id: "project-a",
      title: "First chat",
      messages: [{
        message_id: "message-1", role: "user", content: "Hello",
        created_at: "2026-11-21T00:00:00Z",
      }],
      version: 1,
      created_at: "2026-11-21T00:00:00Z",
      updated_at: "2026-11-21T00:00:00Z",
    };
    const fetcher = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(new Response(JSON.stringify(item), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ conversations: [{ conversation_id: item.conversation_id, title: item.title, version: item.version, message_count: 1, updated_at: item.updated_at }], limit: 30 }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(item), { status: 200 }));
    const created = await createNexusConversation(base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken, "First chat", fetcher);
    const listed = await listNexusConversations(base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken, fetcher);
    const loaded = await getNexusConversation(base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken, "conversation-1", fetcher);
    expect(created.conversation_id).toBe("conversation-1");
    expect(listed).toHaveLength(1);
    expect(loaded.messages[0].content).toBe("Hello");
    for (const [, init] of fetcher.mock.calls) {
      expect(init?.credentials).toBe("omit");
      expect(init?.cache).toBe("no-store");
      expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer ephemeral-token");
    }
  });

  it("deletes only the selected owner-scoped conversation and requires confirmation", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      conversation_id: "conversation-1", deleted: true,
    }), { status: 200 }));
    await expect(deleteNexusConversation(base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken, "conversation-1", fetcher)).resolves.toBeUndefined();
    expect(fetcher.mock.calls[0][1]?.method).toBe("DELETE");
    expect(fetcher.mock.calls[0][1]?.credentials).toBe("omit");
  });


  it("sends attachment references only as opaque IDs in the streamed chat request", async () => {
    const events = [
      'event: delta\ndata: {"delta":"Image understood"}\n\n',
      'event: done\ndata: {"model":"vision-model","conversation_id":"chat-one","conversation_persisted":true,"read_only":true,"tools_executed":0}\n\n',
    ].join("");
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(
      new ReadableStream<Uint8Array>({ start(controller) {
        controller.enqueue(new TextEncoder().encode(events));
        controller.close();
      } }),
      { status: 200, headers: { "Content-Type": "text/event-stream" } },
    ));
    await sendNexusChatStream(
      { ...base, conversationId: "chat-one", attachmentIds: ["a".repeat(32)] },
      () => undefined, fetcher,
    );
    const body = JSON.parse(String(fetcher.mock.calls[0][1]?.body));
    expect(body.attachment_ids).toEqual(["a".repeat(32)]);
    expect(body).not.toHaveProperty("image_data");
    expect(body).not.toHaveProperty("data_url");
  });

  it("returns only durably persisted provider token usage", async () => {
    const events = [
      'event: delta\ndata: {"delta":"Metered"}\n\n',
      'event: done\ndata: {"model":"metered-model","conversation_id":"chat-one","conversation_persisted":true,"read_only":true,"tools_executed":0,"usage_persisted":true,"usage":{"input_tokens":40,"output_tokens":10,"total_tokens":50}}\n\n',
    ].join("");
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(
      new ReadableStream<Uint8Array>({ start(controller) {
        controller.enqueue(new TextEncoder().encode(events));
        controller.close();
      } }),
      { status: 200, headers: { "Content-Type": "text/event-stream" } },
    ));
    const result = await sendNexusChatStream({ ...base, conversationId: "chat-one" }, () => undefined, fetcher);
    expect(result.usage).toEqual({ input_tokens: 40, output_tokens: 10, total_tokens: 50 });
  });

  it("rejects usage that the server did not durably persist", async () => {
    const events = [
      'event: done\ndata: {"model":"metered-model","conversation_id":"chat-one","conversation_persisted":true,"read_only":true,"tools_executed":0,"usage":{"input_tokens":40,"output_tokens":10,"total_tokens":50}}\n\n',
    ].join("");
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(
      new ReadableStream<Uint8Array>({ start(controller) {
        controller.enqueue(new TextEncoder().encode(events));
        controller.close();
      } }),
      { status: 200, headers: { "Content-Type": "text/event-stream" } },
    ));
    await expect(sendNexusChatStream({ ...base, conversationId: "chat-one" }, () => undefined, fetcher)).rejects.toThrow("non-durable usage");
  });

  it("parses incremental SSE deltas and validates durable completion", async () => {
    const events = [
      'event: status\ndata: {"status":"generating"}\n\n',
      'event: delta\ndata: {"delta":"Hello "}\n\n',
      'event: delta\ndata: {"delta":"world"}\n\n',
      'event: done\ndata: {"model":"test-model","conversation_id":"chat-one","conversation_persisted":true,"read_only":true,"tools_executed":0}\n\n',
    ].join("");
    const encoded = new TextEncoder().encode(events);
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(
      new ReadableStream<Uint8Array>({ start(controller) {
        controller.enqueue(encoded.slice(0, 31));
        controller.enqueue(encoded.slice(31));
        controller.close();
      } }),
      { status: 200, headers: { "Content-Type": "text/event-stream" } },
    ));
    let answer = "";
    const result = await sendNexusChatStream(
      { ...base, conversationId: "chat-one" },
      (delta) => { answer += delta; },
      fetcher,
    );
    expect(answer).toBe("Hello world");
    expect(result.conversation_persisted).toBe(true);
    const [url, init] = fetcher.mock.calls[0];
    expect(String(url)).toContain("/nexus/chat/stream");
    expect(init?.credentials).toBe("omit");
    expect(init?.cache).toBe("no-store");
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer ephemeral-token");
  });

  it("parses CRLF-delimited SSE and rejects oversized event blocks", async () => {
    const crlf = [
      `event: delta\r\ndata: ${JSON.stringify({ delta: "hello" })}\r\n\r\n`,
      `event: done\r\ndata: ${JSON.stringify({ model: "test", conversation_id: "chat-one", conversation_persisted: true, read_only: true, tools_executed: 0 })}\r\n\r\n`,
    ].join("");
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(crlf, {
      status: 200, headers: { "Content-Type": "text/event-stream" },
    }));
    let answer = "";
    await sendNexusChatStream({ ...base, conversationId: "chat-one" }, (delta) => { answer += delta; }, fetcher);
    expect(answer).toBe("hello");
    const oversized = vi.fn<typeof fetch>().mockResolvedValue(new Response(
      `event: delta\ndata: ${"x".repeat(70_000)}\n\n`,
      { status: 200, headers: { "Content-Type": "text/event-stream" } },
    ));
    await expect(sendNexusChatStream(
      { ...base, conversationId: "chat-one" }, () => undefined, oversized,
    )).rejects.toThrow("oversized stream event");
  });
  it("rejects stream errors and completion events for a different conversation", async () => {
    const makeResponse = (payload: string) => new Response(payload, {
      status: 200, headers: { "Content-Type": "text/event-stream" },
    });
    const errorFetcher = vi.fn<typeof fetch>().mockResolvedValue(makeResponse(
      'event: error\ndata: {"message":"NEXUS failed"}\n\n',
    ));
    await expect(sendNexusChatStream(
      { ...base, conversationId: "chat-one" }, () => undefined, errorFetcher,
    )).rejects.toThrow("NEXUS failed");
    const mismatchFetcher = vi.fn<typeof fetch>().mockResolvedValue(makeResponse(
      'event: done\ndata: {"model":"test","conversation_id":"other-chat","conversation_persisted":true,"read_only":true,"tools_executed":0}\n\n',
    ));
    await expect(sendNexusChatStream(
      { ...base, conversationId: "chat-one" }, () => undefined, mismatchFetcher,
    )).rejects.toThrow("invalid stream completion contract");
  });

  it("sends explicit read-only attached-excerpt inspection requests and validates tool provenance", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      answer: "The attached file defines hello().", model: "test-model", read_only: true,
      tools_executed: 2, tool_names: ["list_attached_excerpts", "read_attached_excerpt"],
      conversation_persisted: true, conversation_id: "conversation-1",
    }), { status: 200 }));
    const result = await sendNexusChatInspection({
      ...base, conversationId: "conversation-1",
      workspaceFiles: [{ path: "src/main.py", content: "def hello(): pass" }],
    }, fetcher);
    assertInspectionCompleted(result);
    expect(result.tools_executed).toBe(2);
    expect(result.tool_names).toContain("read_attached_excerpt");
    expect(String(fetcher.mock.calls[0][0])).toContain("/nexus/chat/inspect");
    expect(fetcher.mock.calls[0][1]?.credentials).toBe("omit");
    const unsafe = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      answer: "x", model: "test", read_only: true, tools_executed: 1,
      tool_names: ["run_shell"], conversation_persisted: true, conversation_id: "conversation-1",
    }), { status: 200 }));
    await expect(sendNexusChatInspection({
      ...base, conversationId: "conversation-1", workspaceFiles: [{ path: "src/main.py", content: "x" }],
    }, unsafe)).rejects.toThrow("invalid inspection response contract");
  });



  it("sends explicit failed-run repair consent and validates the bounded iteration response", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      answer: "A minimal repair proposal is ready.", model: "test-model", read_only: true,
      tools_executed: 2, tool_names: ["read_attached_excerpt", "propose_attached_file_change"],
      conversation_persisted: true, conversation_id: "conversation-1",
      repair_iteration: 2, max_repair_iterations: 3,
    }), { status: 200 }));
    const result = await sendNexusChatInspection({
      ...base, conversationId: "conversation-1",
      workspaceFiles: [{ path: "src/main.py", content: "print('old')" }],
      executionRepairTaskId: "task-1", executionRepairRunId: "run-1",
      executionRepairConsent: true,
    }, fetcher);
    assertInspectionCompleted(result);
    expect(result.repair_iteration).toBe(2);
    const body = JSON.parse(String(fetcher.mock.calls[0][1]?.body));
    expect(body).toMatchObject({
      execution_repair_task_id: "task-1",
      execution_repair_run_id: "run-1",
      execution_repair_consent: true,
    });
  });

  it("accepts only a persisted review-only proposal from attached-file tool inspection", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      answer: "I prepared a patch proposal.", model: "test-model", read_only: true,
      tools_executed: 1, tool_names: ["propose_attached_file_change"],
      conversation_persisted: true, conversation_id: "conversation-1",
      patch_proposal: {
        proposal_id: "proposal-1", title: "Update selected file", status: "pending",
        version: 0, file_count: 1, created_at: "2026-11-21T00:00:00Z",
        updated_at: "2026-11-21T00:00:00Z", can_decide: true, application_enabled: false,
      },
    }), { status: 200 }));
    const result = await sendNexusChatInspection({
      ...base, conversationId: "conversation-1",
      workspaceFiles: [{ path: "src/main.py", content: "print('old')" }],
    }, fetcher);
    assertInspectionCompleted(result);
    expect(result.patch_proposal?.proposal_id).toBe("proposal-1");
    const unsafe = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      answer: "x", model: "test", read_only: true, tools_executed: 1,
      tool_names: ["propose_attached_file_change"], conversation_persisted: true,
      conversation_id: "conversation-1",
      patch_proposal: {
        proposal_id: "proposal-1", title: "Unsafe", status: "pending",
        version: 0, file_count: 1, created_at: "now", updated_at: "now",
        can_decide: true, application_enabled: true,
      },
    }), { status: 200 }));
    await expect(sendNexusChatInspection({
      ...base, conversationId: "conversation-1",
      workspaceFiles: [{ path: "src/main.py", content: "x" }],
    }, unsafe)).rejects.toThrow("invalid inspection response contract");
  });


  it("accepts a durable safe-boundary suspension response from Agent inspection", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      status: "waiting", run_id: "run-1", continuation_version: 4,
      conversation_id: "conversation-1", read_only: true, resumable: true,
    }), { status: 200 }));
    const result = await sendNexusChatInspection({
      ...base, conversationId: "conversation-1",
      workspaceFiles: [{ path: "src/main.py", content: "print('ready')" }],
    }, fetcher);
    expect(result).toMatchObject({
      status: "waiting", run_id: "run-1",
      continuation_version: 4, resumable: true,
    });
  });

  it("requests a project-scoped durable Agent stop without exposing credentials", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      status: "stopping", run_id: "run-1",
      continuation_version: 3, stop_requested: true,
    }), { status: 200 }));
    const result = await requestNexusAgentStop(
      base.apiBaseUrl, base.organizationId, base.projectId,
      "conversation-1", base.accessToken, fetcher,
    );
    expect(result).toMatchObject({ status: "stopping", run_id: "run-1", continuation_version: 3 });
    const [url, init] = fetcher.mock.calls[0];
    expect(String(url)).toContain("/nexus/conversations/conversation-1/stop");
    expect(init?.method).toBe("POST");
    expect(init?.credentials).toBe("omit");
    expect(init?.cache).toBe("no-store");
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer ephemeral-token");
  });

  it("refuses to resume an Agent checkpoint without fresh cloud-model consent", async () => {
    const fetcher = vi.fn<typeof fetch>();
    await expect(resumeNexusAgent(
      base.apiBaseUrl, base.organizationId, base.projectId,
      "run-1", "conversation-1", 4, false, base.accessToken, fetcher,
    )).rejects.toThrow("Explicit cloud-model consent is required");
    expect(fetcher).not.toHaveBeenCalled();
  });

  it("resumes a claimed Agent checkpoint with explicit consent and exact version", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      answer: "The recovered Agent completed the task.", model: "test-model",
      read_only: true, tools_executed: 0, tool_names: [],
      conversation_persisted: true, conversation_id: "conversation-1",
      run_id: "run-1", resumed: true,
    }), { status: 200 }));
    const result = await resumeNexusAgent(
      base.apiBaseUrl, base.organizationId, base.projectId,
      "run-1", "conversation-1", 4, true, base.accessToken, fetcher,
    );
    expect(result).toMatchObject({
      answer: "The recovered Agent completed the task.",
      run_id: "run-1", resumed: true,
    });
    const [url, init] = fetcher.mock.calls[0];
    expect(String(url)).toContain("/nexus/agent-runs/run-1/resume");
    expect(JSON.parse(String(init?.body))).toEqual({
      conversation_id: "conversation-1",
      expected_version: 4,
      cloud_model_consent: true,
    });
    expect(init?.credentials).toBe("omit");
    expect(init?.cache).toBe("no-store");
  });


  it("restores only owner-scoped waiting Agent continuation metadata", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      status: "waiting", run_id: "run-1", continuation_version: 8,
      conversation_id: "conversation-1", resumable: true,
    }), { status: 200 }));
    const waiting = await getNexusPendingContinuation(
      base.apiBaseUrl, base.organizationId, base.projectId,
      "conversation-1", base.accessToken, fetcher,
    );
    expect(waiting).toMatchObject({
      status: "waiting", run_id: "run-1", continuation_version: 8,
    });
    expect(String(fetcher.mock.calls[0][0])).toContain("/nexus/conversations/conversation-1/continuation");
    const none = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      status: "none", resumable: false,
    }), { status: 200 }));
    await expect(getNexusPendingContinuation(
      base.apiBaseUrl, base.organizationId, base.projectId,
      "conversation-1", base.accessToken, none,
    )).resolves.toBeNull();
  });

  it("requires explicit attached excerpts before repository inspection", async () => {
    const fetcher = vi.fn<typeof fetch>();
    await expect(sendNexusChatInspection({ ...base, conversationId: "chat-one" }, fetcher))
      .rejects.toThrow("Attach between one and five");
    expect(fetcher).not.toHaveBeenCalled();
  });
  it("allows HTTP only for loopback development endpoints", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(okResponse());
    await sendNexusChat({ ...base, apiBaseUrl: "http://127.0.0.1:8000" }, fetcher);
    expect(fetcher).toHaveBeenCalledOnce();
    await expect(sendNexusChat({ ...base, apiBaseUrl: "http://api.example.test" }, fetcher))
      .rejects.toThrow("must use HTTPS");
  });

  it("rejects URL credentials and malformed resource identifiers before network access", async () => {
    const fetcher = vi.fn<typeof fetch>();
    await expect(sendNexusChat({ ...base, apiBaseUrl: "https://user:pass@example.test" }, fetcher))
      .rejects.toThrow("without URL credentials");
    await expect(sendNexusChat({ ...base, projectId: " " }, fetcher)).rejects.toThrow("Project ID");
    expect(fetcher).not.toHaveBeenCalled();
  });

  it("requires explicit consent, a bounded conversation and a final user message", async () => {
    const fetcher = vi.fn<typeof fetch>();
    await expect(sendNexusChat({ ...base, cloudModelConsent: false as true }, fetcher))
      .rejects.toThrow("Explicit cloud-model consent");
    await expect(sendNexusChat({
      ...base, messages: [{ role: "assistant", content: "Not a user turn" }],
    }, fetcher)).rejects.toThrow("final conversation message");
    await expect(sendNexusChat({ ...base, messages: Array(21).fill(base.messages[0]) }, fetcher))
      .rejects.toThrow("between 1 and 20");
    expect(fetcher).not.toHaveBeenCalled();
  });

  it("limits selected workspace excerpts", async () => {
    const fetcher = vi.fn<typeof fetch>();
    await expect(sendNexusChat({
      ...base, workspaceFiles: Array(6).fill({ path: "a.txt", content: "x" }),
    }, fetcher)).rejects.toThrow("At most five");
    expect(fetcher).not.toHaveBeenCalled();
  });

  it("enforces server-aligned per-message, per-file and combined input bounds before network access", async () => {
    const fetcher = vi.fn<typeof fetch>();
    await expect(sendNexusChat({
      ...base, messages: [{ role: "user", content: "x".repeat(8_001) }],
    }, fetcher)).rejects.toThrow("1 to 8,000");
    await expect(sendNexusChat({
      ...base, workspaceFiles: [{ path: "large.txt", content: "x".repeat(8_001) }],
    }, fetcher)).rejects.toThrow("at most 8,000");
    await expect(sendNexusChat({
      ...base,
      messages: [{ role: "user", content: "x".repeat(8_000) }],
      workspaceFiles: [{ path: "large.txt", content: "y".repeat(8_000) },
        { path: "second.txt", content: "z".repeat(8_000) },
        { path: "third.txt", content: "w".repeat(8_000) },
        { path: "fourth.txt", content: "v".repeat(8_000) },
        { path: "fifth.txt", content: "u".repeat(8_000) }],
    }, fetcher)).rejects.toThrow("40,000 characters");
    expect(fetcher).not.toHaveBeenCalled();
  });

  it("maps server errors to safe messages without echoing response bodies", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(
      JSON.stringify({ code: "MODEL_NOT_CONFIGURED", detail: "private provider diagnostics" }),
      { status: 503 },
    ));
    await expect(sendNexusChat(base, fetcher)).rejects.toMatchObject({
      name: "NexusChatTransportError",
      status: 503,
      code: "MODEL_NOT_CONFIGURED",
      message: "The NEXUS model provider is not configured.",
    } satisfies Partial<NexusChatTransportError>);
  });

  it("rejects malformed and oversized success contracts", async () => {
    const malformed = vi.fn<typeof fetch>().mockResolvedValue(okResponse({ tools_executed: 1 }));
    await expect(sendNexusChat(base, malformed)).rejects.toThrow("unexpected response contract");
    const oversized = vi.fn<typeof fetch>().mockResolvedValue(new Response("x".repeat(32_001), { status: 200 }));
    await expect(sendNexusChat(base, oversized)).rejects.toThrow("oversized response");
  });
});


describe("NEXUS durable usage totals", () => {
  it("loads owner-scoped project ledger totals without caching or credentials in the URL", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      source: "provider_response_ledger",
      request_count: 3,
      input_tokens: 250,
      output_tokens: 70,
      total_tokens: 320,
    }), { status: 200, headers: { "Content-Type": "application/json" } }));
    const totals = await getNexusUsageTotals(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken, fetcher,
    );
    expect(totals).toEqual({
      request_count: 3, input_tokens: 250,
      output_tokens: 70, total_tokens: 320,
    });
    const [url, init] = fetcher.mock.calls[0];
    expect(String(url)).toContain("/nexus/usage");
    expect(String(url)).not.toContain("ephemeral-token");
    expect(init?.method).toBe("GET");
    expect(init?.cache).toBe("no-store");
    expect(init?.credentials).toBe("omit");
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer ephemeral-token");
  });

  it("rejects totals that do not reconcile or claim an unrecognized source", async () => {
    const inconsistent = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      source: "provider_response_ledger",
      request_count: 2, input_tokens: 100, output_tokens: 50, total_tokens: 149,
    }), { status: 200 }));
    await expect(getNexusUsageTotals(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken, inconsistent,
    )).rejects.toThrow("invalid durable usage totals");
    const untrusted = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      source: "client_estimate", request_count: 0,
      input_tokens: 0, output_tokens: 0, total_tokens: 0,
    }), { status: 200 }));
    await expect(getNexusUsageTotals(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken, untrusted,
    )).rejects.toThrow("invalid durable usage totals");
  });
});


describe("NEXUS Agent lifecycle transport credentials", () => {

  it("rejects newline bearer tokens across conversation, chat and inspection transports", async () => {
    const fetcher = vi.fn<typeof fetch>();
    const malformed = "token\nInjected: value";
    await expect(listNexusConversations(
      base.apiBaseUrl, base.organizationId, base.projectId, malformed, fetcher,
    )).rejects.toThrow("valid in-memory access token");
    await expect(sendNexusChatStream(
      { ...base, accessToken: malformed, conversationId: "conversation-1" }, () => undefined, fetcher,
    )).rejects.toThrow("valid in-memory access token");
    await expect(sendNexusChatInspection(
      { ...base, accessToken: malformed, conversationId: "conversation-1",
        workspaceFiles: [{ path: "README.md", content: "safe excerpt" }] }, fetcher,
    )).rejects.toThrow("valid in-memory access token");
    expect(fetcher).not.toHaveBeenCalled();
  });



  it("rejects leading and trailing CR/LF in raw credentials before trimming", async () => {
    const fetcher = vi.fn<typeof fetch>();
    for (const token of ["\ntoken", "token\n", "\rtoken", "token\r"]) {
      await expect(listNexusModels(
        base.apiBaseUrl, base.organizationId, base.projectId, token, fetcher,
      )).rejects.toThrow("valid in-memory access token");
      await expect(getNexusUsageTotals(
        base.apiBaseUrl, base.organizationId, base.projectId, token, fetcher,
      )).rejects.toThrow("valid in-memory access token");
      await expect(sendNexusChat(
        { ...base, accessToken: token, conversationId: "conversation-1" }, fetcher,
      )).rejects.toThrow("valid in-memory access token");
    }
    expect(fetcher).not.toHaveBeenCalled();
  });

  it("rejects carriage returns and line feeds before issuing stop or resume requests", async () => {
    const fetcher = vi.fn<typeof fetch>();
    for (const token of ["token\nInjected: value", "token\rInjected: value"]) {
      await expect(requestNexusAgentStop(
        base.apiBaseUrl, base.organizationId, base.projectId,
        "conversation-1", token, fetcher,
      )).rejects.toThrow("valid in-memory access token");
      await expect(resumeNexusAgent(
        base.apiBaseUrl, base.organizationId, base.projectId,
        "run-1", "conversation-1", 2, true, token, fetcher,
      )).rejects.toThrow("valid in-memory access token");
    }
    expect(fetcher).not.toHaveBeenCalled();
  });
});
