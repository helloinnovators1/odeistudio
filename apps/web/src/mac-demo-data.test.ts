import { describe, expect, it, vi } from "vitest";
import { getDemoDataState, removeDemoData, seedDemoData, updateDemoDataSettings } from "./mac-demo-data";

const state = { enabled: false, hidden: false, seeded: false, fixture_count: 0, updated_at: null };
const ok = (payload: unknown) => new Response(JSON.stringify({ demo_data: payload }), { status: 200 });

describe("MAC demo-data transport", () => {
  it("uses bearer-only requests and no ambient credentials", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(ok(state));
    await getDemoDataState("https://api.example.test/", "memory-token", fetcher);
    const [url, init] = fetcher.mock.calls[0]!;
    expect(url).toBe("https://api.example.test/api/v1/mac/demo-data");
    expect(init?.credentials).toBe("omit");
    expect(init?.cache).toBe("no-store");
    expect(init?.redirect).toBe("error");
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer memory-token");
  });
  it("covers seed, toggle, hide and delete endpoints", async () => {
    const fetcher = vi.fn<typeof fetch>().mockImplementation(async () => ok(state));
    await seedDemoData("https://api.example.test", "token", fetcher);
    await updateDemoDataSettings("https://api.example.test", "token", { enabled: true }, fetcher);
    await updateDemoDataSettings("https://api.example.test", "token", { hidden: true }, fetcher);
    await removeDemoData("https://api.example.test", "token", fetcher);
    expect(fetcher.mock.calls.map(call => call[1]?.method)).toEqual(["POST", "PATCH", "PATCH", "DELETE"]);
    expect(fetcher.mock.calls.map(call => String(call[0])).map(url => url.split("/").pop())).toEqual(["seed", "demo-data", "demo-data", "demo-data"]);
  });
  it("bounds response bodies and rejects oversized payloads", async () => {
    const oversized = vi.fn<typeof fetch>().mockResolvedValue(new Response("x".repeat(128_001)));
    await expect(getDemoDataState("https://api.example.test", "token", oversized)).rejects.toThrow("oversized response");
  });
  it("rejects insecure bases and maps permission denial", async () => {
    const fetcher = vi.fn<typeof fetch>();
    await expect(getDemoDataState("http://api.example.test", "token", fetcher)).rejects.toThrow("HTTPS");
    expect(fetcher).not.toHaveBeenCalled();
    fetcher.mockResolvedValue(new Response(JSON.stringify({ detail: { message: "MAC role denied" } }), { status: 403 }));
    await expect(getDemoDataState("https://api.example.test", "token", fetcher)).rejects.toThrow("MAC role denied");
  });
});
