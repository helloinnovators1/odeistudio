import { describe, expect, it, vi } from "vitest";
import { getDemoDataFixtures, getDemoDataState, validateDemoDataFixtures, removeDemoData, seedDemoData, updateDemoDataSettings } from "./mac-demo-data";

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

describe("MAC synthetic fixture preview", () => {
  it("requests the read-only preview with bearer-only transport and validates fixture data", async () => {
    const payload = {fixtures: [{_id: "demo-project-001", kind: "project", demo_marker: "odei-demo-v1"}], enabled: false, hidden: true, configured_visible: false};
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({demo_data: payload}), {status: 200}));
    const result = await getDemoDataFixtures("https://api.example.test", "memory-token", fetcher);
    expect(result.configured_visible).toBe(false);
    expect(result.fixtures).toHaveLength(1);
    const [url, init] = fetcher.mock.calls[0]!;
    expect(url).toBe("https://api.example.test/api/v1/mac/demo-data/fixtures");
    expect(init?.method).toBe("GET");
    expect(init?.credentials).toBe("omit");
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer memory-token");
  });
  it("rejects preview payloads with malformed fixture markers", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({demo_data: {fixtures: [{_id: "x", kind: "project", demo_marker: 4}], enabled: false, hidden: false, configured_visible: false}}), {status: 200}));
    await expect(getDemoDataFixtures("https://api.example.test", "token", fetcher)).rejects.toThrow("invalid fixture preview");
  });
});

describe("MAC fixture integrity validation", () => {
  it("returns bounded integrity checks over bearer-only read transport", async () => {
    const payload = {valid: true, fixture_count: 6, module_counts: {project: 2, task: 2, execution: 1, incident: 1}, checks: [{id: "marker", label: "Marker", passed: true, details: "All fixture records carry the marker."}], source: "persisted", seeded: true, enabled: false, hidden: true, configured_visible: false};
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({demo_data: payload}), {status: 200}));
    const result = await validateDemoDataFixtures("https://api.example.test", "memory-token", fetcher);
    expect(result.valid).toBe(true);
    expect(result.checks[0]?.passed).toBe(true);
    const [url, init] = fetcher.mock.calls[0]!;
    expect(url).toBe("https://api.example.test/api/v1/mac/demo-data/validate");
    expect(init?.method).toBe("GET");
    expect(init?.credentials).toBe("omit");
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer memory-token");
  });
  it("rejects malformed validation report fields", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({demo_data: {valid: true, fixture_count: 6, module_counts: {}, checks: [{id: "bad", label: "Bad", passed: "yes", details: ""}], source: "persisted", seeded: true, enabled: false, hidden: false, configured_visible: false}}), {status: 200}));
    await expect(validateDemoDataFixtures("https://api.example.test", "token", fetcher)).rejects.toThrow("invalid report");
  });
});
