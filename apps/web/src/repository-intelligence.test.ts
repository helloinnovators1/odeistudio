import { describe, expect, it, vi } from "vitest";
import {
  NexusRepositorySearchError,
  searchNexusRepository,
  getNexusRepositoryIndexState,
  refreshNexusRepositoryIndex,
  searchNexusRepositorySemantically,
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


describe("NEXUS repository index lifecycle", () => {
  const state = {
    indexed: true, stale: false, organization_id: "org-a", project_id: "project-a",
    revision: 3, snapshot_id: "snapshot-a", snapshot_sha256: "b".repeat(64),
    indexed_at: "2026-12-12T00:00:00Z", expires_at: "2026-12-13T00:00:00Z",
    file_count: 42, total_bytes: 12345, symbol_count: 20, reference_count: 30,
    import_count: 15, chunk_count: 50, embedding_model: "text-embedding-3-small",
    chunk_limit_reached: false, analysis_truncated: false,
  };

  it("reads authenticated tenant-scoped index state without caching", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(response(state));
    const result = await getNexusRepositoryIndexState(
      "https://api.example.test", "org-a", "project-a", "token", fetcher,
    );
    expect(fetcher.mock.calls[0][0]).toBe(
      "https://api.example.test/api/v1/organizations/org-a/projects/project-a/repository-index",
    );
    expect(fetcher.mock.calls[0][1]).toMatchObject({
      method: "GET", cache: "no-store", credentials: "omit", redirect: "error",
    });
    expect(new Headers(fetcher.mock.calls[0][1]?.headers).get("Authorization")).toBe("Bearer token");
    expect(result).toMatchObject({ indexed: true, revision: 3, snapshot_id: "snapshot-a" });
  });

  it("refreshes only with explicit cloud embedding consent and validates update evidence", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(response({
      ...state,
      update: { changed: 4, unchanged: 38, removed: 1, skipped: 2, total_bytes: 12345 },
    }));
    await expect(refreshNexusRepositoryIndex(
      "https://api.example.test", "org-a", "project-a", "token", false, fetcher,
    )).rejects.toThrow("Explicit cloud embedding consent");
    expect(fetcher).not.toHaveBeenCalled();
    const result = await refreshNexusRepositoryIndex(
      "https://api.example.test", "org-a", "project-a", "token", true, fetcher,
    );
    expect(fetcher.mock.calls[0][1]).toMatchObject({
      method: "POST", cache: "no-store", credentials: "omit", redirect: "error",
      body: JSON.stringify({ cloud_embedding_consent: true }),
    });
    expect(result.update).toEqual({
      changed: 4, unchanged: 38, removed: 1, skipped: 2, total_bytes: 12345,
    });
  });

  it("rejects incomplete index state and refresh evidence", async () => {
    const invalidState = vi.fn<typeof fetch>().mockResolvedValue(response({
      indexed: true, stale: false, revision: 0,
    }));
    await expect(getNexusRepositoryIndexState(
      "https://api.example.test", "org-a", "project-a", "token", invalidState,
    )).rejects.toThrow("incomplete repository index provenance");
    const invalidRefresh = vi.fn<typeof fetch>().mockResolvedValue(response({
      ...state, update: { changed: 1 },
    }));
    await expect(refreshNexusRepositoryIndex(
      "https://api.example.test", "org-a", "project-a", "token", true, invalidRefresh,
    )).rejects.toThrow("incomplete repository index refresh evidence");
  });
});


describe("NEXUS semantic repository search", () => {
  it("requires consent and sends a bounded authenticated query to the semantic endpoint", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(response({
      limit: 5, embedding_model: "text-embedding-3-small",
      results: [{
        path: "src/auth.ts", line_start: 40, snippet: "requireProjectAccess()",
        score: 0.92, sha256: "c".repeat(64), revision: 3, snapshot_id: "snapshot-a",
      }],
    }));
    await expect(searchNexusRepositorySemantically(
      "https://api.example.test", "org-a", "project-a", "token", "project access", false, 5, fetcher,
    )).rejects.toThrow("Explicit cloud model consent");
    expect(fetcher).not.toHaveBeenCalled();
    const result = await searchNexusRepositorySemantically(
      "https://api.example.test", "org-a", "project-a", "token", "project access", true, 5, fetcher,
    );
    expect(fetcher.mock.calls[0][0]).toBe(
      "https://api.example.test/api/v1/organizations/org-a/projects/project-a/repository-index/semantic-search",
    );
    expect(fetcher.mock.calls[0][1]).toMatchObject({
      method: "POST", cache: "no-store", credentials: "omit", redirect: "error",
      body: JSON.stringify({ query: "project access", cloud_model_consent: true, limit: 5 }),
    });
    expect(result.results[0].score).toBe(0.92);
  });

  it("rejects semantic results without valid source provenance", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(response({
      limit: 10, embedding_model: "text-embedding-3-small",
      results: [{
        path: "../outside", line_start: 0, snippet: "bad", score: 4,
        sha256: "invalid", revision: 0, snapshot_id: "",
      }],
    }));
    await expect(searchNexusRepositorySemantically(
      "https://api.example.test", "org-a", "project-a", "token", "query", true, 10, fetcher,
    )).rejects.toThrow("incomplete semantic repository provenance");
  });
});
