import { describe, expect, it, vi } from "vitest";
import {
  NexusRepositorySearchError,
  searchNexusRepository,
} from "./repository-intelligence";

const validResult = {
  path: "src/auth.ts",
  line: 42,
  snippet: "requireProjectAccess()",
  sha256: "a".repeat(64),
  revision: 7,
  snapshot_id: "snapshot-e2e",
};

function response(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("searchNexusRepository", () => {
  it("sends an authenticated, no-store, tenant-scoped exact search and validates provenance", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(response({
      revision: 7,
      limit: 20,
      mode: "exact",
      results: [validResult],
    }));

    const result = await searchNexusRepository(
      "https://api.example.test", "org-a", "project-a",
      "access-token", "requireProjectAccess", 20, fetcher,
    );

    const [url, init] = fetcher.mock.calls[0];
    expect(url).toBe(
      "https://api.example.test/api/v1/organizations/org-a/projects/project-a/repository-index/search?q=requireProjectAccess&limit=20",
    );
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer access-token");
    expect(init).toMatchObject({
      method: "GET", cache: "no-store", credentials: "omit", redirect: "error",
    });
    expect(result.results[0]).toEqual(validResult);
  });

  it("encodes query text while rejecting unsafe tenant path identifiers", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(response({
      revision: 1, limit: 5, mode: "exact", results: [],
    }));
    await searchNexusRepository(
      "https://api.example.test/", "org-a_1", "project.one-1",
      "token", "hello world", 5, fetcher,
    );
    const url = new URL(fetcher.mock.calls[0][0] as string);
    expect(url.pathname).toContain("/org-a_1/projects/project.one-1/");
    expect(url.searchParams.get("q")).toBe("hello world");
    await expect(searchNexusRepository(
      "https://api.example.test", "org-a", "project/one", "token", "needle", 5, fetcher,
    )).rejects.toThrow("safe 1 to 128 character path identifier");
    await expect(searchNexusRepository(
      "https://api.example.test", "../org", "project-a", "token", "needle", 5, fetcher,
    )).rejects.toThrow("safe 1 to 128 character path identifier");
  });

  it("fails closed when result provenance is incomplete or inconsistent", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(response({
      revision: 7, limit: 20, mode: "exact",
      results: [{ ...validResult, sha256: "not-a-hash" }],
    }));
    await expect(searchNexusRepository(
      "https://api.example.test", "org-a", "project-a",
      "token", "needle", 20, fetcher,
    )).rejects.toBeInstanceOf(NexusRepositorySearchError);
  });

  it("maps stale-index errors without exposing the upstream body", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(response({
      detail: { code: "REPOSITORY_INDEX_STALE", message: "internal details" },
    }, 409));
    await expect(searchNexusRepository(
      "https://api.example.test", "org-a", "project-a",
      "token", "needle", 20, fetcher,
    )).rejects.toMatchObject({
      status: 409,
      code: "REPOSITORY_INDEX_STALE",
      message: "The repository index is stale. Refresh it before searching.",
    });
  });

  it("rejects invalid queries, limits, identifiers and API origins before network access", async () => {
    const fetcher = vi.fn<typeof fetch>();
    const base = ["https://api.example.test", "org-a", "project-a", "token"] as const;
    await expect(searchNexusRepository(...base, " ", 20, fetcher)).rejects.toThrow();
    await expect(searchNexusRepository(...base, "needle", 101, fetcher)).rejects.toThrow();
    await expect(searchNexusRepository(
      "http://api.example.test", "org-a", "project-a", "token", "needle", 20, fetcher,
    )).rejects.toThrow();
    expect(fetcher).not.toHaveBeenCalled();
  });
});
