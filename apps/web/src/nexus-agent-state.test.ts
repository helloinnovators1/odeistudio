import { describe, expect, it, vi } from "vitest";
import {
  enqueueNexusAgentMessage,
  getNexusAgentPreferences,
  putNexusAgentPreferences,
  requestNexusAgentControl,
} from "./nexus-chat";
import { DEFAULT_AGENT_PREFERENCES } from "./agent-preferences";

const args = {
  base: "https://api.example.com",
  organization: "org-1",
  project: "project-1",
  token: "eyJhbGciOi.test-token",
  conversation: "conversation-1",
};

describe("NEXUS authenticated agent state transport", () => {
  it("loads user-scoped preferences without caching credentials or responses", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(
      JSON.stringify({ preferences: DEFAULT_AGENT_PREFERENCES, version: 3 }),
      { status: 200 },
    ));
    const value = await getNexusAgentPreferences(
      args.base, args.organization, args.project, args.token, fetcher,
    );
    expect(value).toEqual(DEFAULT_AGENT_PREFERENCES);
    expect(fetcher).toHaveBeenCalledWith(
      expect.stringContaining("/nexus/agent-preferences"),
      expect.objectContaining({
        method: "GET", cache: "no-store", credentials: "omit",
        headers: expect.objectContaining({ Authorization: "Bearer " + args.token }),
      }),
    );
  });

  it("saves preferences through the authenticated API", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(
      JSON.stringify({ preferences: DEFAULT_AGENT_PREFERENCES, version: 4 }),
      { status: 200 },
    ));
    await putNexusAgentPreferences(
      args.base, args.organization, args.project, args.token,
      DEFAULT_AGENT_PREFERENCES, fetcher,
    );
    expect(fetcher).toHaveBeenCalledWith(
      expect.stringContaining("/nexus/agent-preferences"),
      expect.objectContaining({ method: "PUT", cache: "no-store", credentials: "omit" }),
    );
  });

  it("submits an idempotent durable queued message with the API contract", async () => {
    const item = {
      queue_id: "queue-1", conversation_id: args.conversation,
      content: "continue", behavior: "queue", status: "pending",
      version: 0, created_at: "2026-12-17T00:00:00Z", updated_at: "2026-12-17T00:00:00Z",
    };
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(
      JSON.stringify({ item }), { status: 200 },
    ));
    const result = await enqueueNexusAgentMessage(
      args.base, args.organization, args.project, args.token,
      args.conversation, "continue", "queue", "0123456789abcdef", fetcher,
    );
    expect(result.queue_id).toBe("queue-1");
    const [, init] = fetcher.mock.calls[0];
    expect(JSON.parse(String(init?.body))).toEqual({
      content: "continue", behavior: "queue", idempotency_key: "0123456789abcdef",
    });
  });

  it("persists interruption intent without claiming provider cancellation", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(
      JSON.stringify({
        queue_item_id: "control-1", status: "requested", action: "interrupt",
        conversation_id: args.conversation, version: 0,
      }), { status: 200 },
    ));
    const result = await requestNexusAgentControl(
      args.base, args.organization, args.project, args.token,
      args.conversation, "stop current run", "interrupt", fetcher,
    );
    expect(result.status).toBe("requested");
    expect(fetcher).toHaveBeenCalledWith(
      expect.stringContaining("/control"),
      expect.objectContaining({ method: "POST", cache: "no-store" }),
    );
  });

  it("rejects invalid idempotency keys before making a request", async () => {
    const fetcher = vi.fn<typeof fetch>();
    await expect(enqueueNexusAgentMessage(
      args.base, args.organization, args.project, args.token,
      args.conversation, "continue", "queue", "bad", fetcher,
    )).rejects.toThrow("idempotency key");
    expect(fetcher).not.toHaveBeenCalled();
  });
});
