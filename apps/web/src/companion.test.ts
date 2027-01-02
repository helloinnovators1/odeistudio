import { afterEach, describe, expect, it, vi } from "vitest";

import {
  connectToCompanion,
  applyApprovedWorkspacePatch,
  isCompanionAvailable,
  createWorkspaceApplyChallenge,
  previewWorkspacePatch,
  searchWorkspaceFiles,
} from "./companion";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("previewWorkspacePatch", () => {
  it("sends SHA-256 base hashes and validates a preview-only response", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      workspace_id: "workspace-1",
      mode: "preview_only",
      writes_performed: false,
      files: [{
        path: "main.py",
        operation: "update",
        base_sha256: "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        result_sha256: "0".repeat(64),
        content: "next",
        unified_diff: "-abc\\n+next\\n",
      }],
      total_content_bytes: 4,
      total_diff_bytes: 10,
    }), { status: 200, headers: { "Content-Type": "application/json" } }));
    vi.stubGlobal("fetch", fetchMock);

    const result = await previewWorkspacePatch(
      "session-token",
      "workspace-1",
      { "main.py": "next" },
      { "main.py": "abc" },
    );

    expect(result.mode).toBe("preview_only");
    expect(result.writes_performed).toBe(false);
    const request = fetchMock.mock.calls[0][0] as Request;
    expect(request.method).toBe("POST");
    expect(request.url).toContain("/v1/workspaces/workspace-1/patch-proposals");
    expect(request.headers.get("Authorization")).toBe("Bearer session-token");
    expect(await request.json()).toEqual({
      changes: { "main.py": "next" },
      expected_base_hashes: {
        "main.py": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
      },
    });
  });

  it("uses a null base hash for a new file", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      workspace_id: "workspace-1",
      mode: "preview_only",
      writes_performed: false,
      files: [{
        path: "new.py",
        operation: "create",
        base_sha256: null,
        result_sha256: "0".repeat(64),
        content: "new",
        unified_diff: "+new\\n",
      }],
      total_content_bytes: 3,
      total_diff_bytes: 4,
    }), { status: 200, headers: { "Content-Type": "application/json" } }));
    vi.stubGlobal("fetch", fetchMock);

    await previewWorkspacePatch(
      "session-token", "workspace-1", { "new.py": "new" }, { "new.py": null },
    );

    const request = fetchMock.mock.calls[0][0] as Request;
    expect(await request.json()).toEqual({
      changes: { "new.py": "new" },
      expected_base_hashes: { "new.py": null },
    });
  });

  it("rejects a missing base snapshot before making a request", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    await expect(previewWorkspacePatch(
      "session-token", "workspace-1", { "main.py": "next" }, {},
    )).rejects.toThrow("matching base content");
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("rejects a response that claims writes were performed", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      workspace_id: "workspace-1",
      mode: "preview_only",
      writes_performed: true,
      files: [],
      total_content_bytes: 0,
      total_diff_bytes: 0,
    }), { status: 200, headers: { "Content-Type": "application/json" } }));
    vi.stubGlobal("fetch", fetchMock);

    await expect(previewWorkspacePatch(
      "session-token", "workspace-1", { "main.py": "next" }, { "main.py": "abc" },
    )).rejects.toThrow("invalid patch preview response");
  });
});


describe("signed companion patch application", () => {
  it("requests a fresh challenge using the paired local session", async () => {
    const challenge = "C".repeat(43);
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      workspace_id: "workspace-1", challenge, expires_in: 60,
    }), { status: 200 }));
    const result = await createWorkspaceApplyChallenge(
      "local-session", "workspace-1", fetchMock,
    );
    expect(result.challenge).toBe(challenge);
    const request = fetchMock.mock.calls[0][0] as Request;
    expect(request.method).toBe("POST");
    expect(request.url).toContain("/v1/workspaces/workspace-1/apply-challenge");
    expect(request.headers.get("Authorization")).toBe("Bearer local-session");
  });

  it("sends the signed multi-file approval batch to the selected workspace", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      workspace_id: "workspace-1",
      proposal_id: "proposal-1",
      proposal_version: 2,
      applied: true,
      transaction_semantics: "per-file-atomic-with-compensating-rollback",
      rollback_required: false,
      files: [
        { path: "main.py", operation: "update", result_sha256: "b".repeat(64), applied: true, durability_confirmed: true },
        { path: "README.md", operation: "create", result_sha256: "c".repeat(64), applied: true, durability_confirmed: true },
      ],
    }), { status: 200 }));
    const files = [
      { path: "main.py", operation: "update" as const,
        base_sha256: "a".repeat(64), result_sha256: "b".repeat(64),
        content: "print('new')", unified_diff: "-old\\n+new\\n" },
      { path: "README.md", operation: "create" as const,
        base_sha256: null, result_sha256: "c".repeat(64),
        content: "hello", unified_diff: "+hello\\n" },
    ];
    const result = await applyApprovedWorkspacePatch(
      "local-session", "workspace-1", {
        organizationId: "org-1", projectId: "project-1",
        proposalId: "proposal-1", proposalVersion: 2,
        challenge: "C".repeat(43), capability: "signed-capability", files,
      },
      fetchMock,
    );
    expect(result.applied).toBe(true);
    expect(result.files).toHaveLength(2);
    const request = fetchMock.mock.calls[0][0] as Request;
    expect(request.url).toContain("/v1/workspaces/workspace-1/apply-patch");
    expect(request.headers.get("Authorization")).toBe("Bearer local-session");
    expect(await request.json()).toMatchObject({
      organization_id: "org-1",
      project_id: "project-1",
      proposal_id: "proposal-1",
      proposal_version: 2,
      capability: "signed-capability",
      files: [
        { path: "main.py", operation: "update" },
        { path: "README.md", operation: "create" },
      ],
    });
  });

  it("surfaces paths that need manual recovery after incomplete batch rollback", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      detail: {
        code: "PATCH_BATCH_RECOVERY_REQUIRED",
        message: "Patch batch failed and automatic rollback was incomplete.",
        rollback_failures: ["src/main.py", "README.md"],
      },
    }), { status: 500 }));
    const file = {
      path: "src/main.py", operation: "update" as const,
      base_sha256: "a".repeat(64), result_sha256: "b".repeat(64),
      content: "updated", unified_diff: "",
    };
    await expect(applyApprovedWorkspacePatch(
      "local-session", "workspace-1", {
        organizationId: "org-1", projectId: "project-1",
        proposalId: "proposal-1", proposalVersion: 2,
        challenge: "C".repeat(43), capability: "signed-capability", files: [file],
      }, fetchMock,
    )).rejects.toThrow("Recovery is required for: src/main.py, README.md");
  });

  it("rejects a response for a different proposal or workspace", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      workspace_id: "other-workspace",
      proposal_id: "proposal-1",
      proposal_version: 2,
      applied: true,
      files: [{
        path: "main.py", operation: "update",
        result_sha256: "b".repeat(64), applied: true,
      }],
    }), { status: 200 }));
    const file = {
      path: "main.py", operation: "update" as const,
      base_sha256: "a".repeat(64), result_sha256: "b".repeat(64),
      content: "new", unified_diff: "",
    };
    await expect(applyApprovedWorkspacePatch(
      "local-session", "workspace-1", {
        organizationId: "org-1", projectId: "project-1",
        proposalId: "proposal-1", proposalVersion: 2,
        challenge: "C".repeat(43), capability: "signed-capability", files: [file],
      },
      fetchMock,
    )).rejects.toThrow("invalid multi-file patch application result");
  });
});


describe("searchWorkspaceFiles", () => {
  it("sends an authenticated abortable exact-search request and validates provenance", async () => {
    const controller = new AbortController();
    const response = {
      workspace_id: "workspace-1",
      matches: [{
        path: "src/main.ts", line: 12, snippet: "const value = NEXUS;",
        content_sha256: "a".repeat(64), index_version: "literal-search-v2",
      }],
      scanned_files: 4, bytes_scanned: 12_345, skipped_files: 1,
      truncated: false, index_version: "literal-search-v2",
    };
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(response), {
      status: 200, headers: { "Content-Type": "application/json" },
    }));
    vi.stubGlobal("fetch", fetchMock);

    const result = await searchWorkspaceFiles(
      "local-session", "workspace-1", "  NEXUS  ", controller.signal,
    );
    expect(result).toEqual(response);
    const request = fetchMock.mock.calls[0][0] as Request;
    expect(request.method).toBe("GET");
    expect(request.url).toContain("/v1/workspaces/workspace-1/search?");
    expect(request.url).toContain("q=NEXUS");
    expect(request.headers.get("Authorization")).toBe("Bearer local-session");
    controller.abort();
    expect(request.signal.aborted).toBe(true);
  });

  it("rejects invalid queries and malformed or cross-workspace search responses", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    await expect(searchWorkspaceFiles("token", "workspace-1", "  "))
      .rejects.toThrow("1–200");
    await expect(searchWorkspaceFiles("token", "workspace-1", "x".repeat(201)))
      .rejects.toThrow("1–200");
    await expect(searchWorkspaceFiles("token", "workspace-1", "x" + String.fromCharCode(0)))
      .rejects.toThrow("1–200");
    expect(fetchMock).not.toHaveBeenCalled();

    fetchMock.mockResolvedValueOnce(new Response(JSON.stringify({
      workspace_id: "other-workspace", matches: [], scanned_files: 0,
      bytes_scanned: 0, skipped_files: 0, truncated: false, index_version: "v2",
    }), { status: 200 }));
    await expect(searchWorkspaceFiles("token", "workspace-1", "NEXUS"))
      .rejects.toThrow("invalid workspace search response");

    fetchMock.mockResolvedValueOnce(new Response(JSON.stringify({
      workspace_id: "workspace-1",
      matches: [{
        path: "../.env", line: 1, snippet: "secret",
        content_sha256: "a".repeat(64), index_version: "v2",
      }],
      scanned_files: 1, bytes_scanned: 6, skipped_files: 0,
      truncated: false, index_version: "v2",
    }), { status: 200 }));
    await expect(searchWorkspaceFiles("token", "workspace-1", "NEXUS"))
      .rejects.toThrow("invalid workspace search response");
  });
});


describe("optional local companion detection", () => {
  it("reports an available companion when its health endpoint is healthy", async () => {
    const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify({ status: "ok" }), { status: 200 }));
    await expect(isCompanionAvailable(fetcher)).resolves.toBe(true);
    expect(fetcher).toHaveBeenCalledTimes(1);
  });

  it("reports offline instead of throwing when no companion is installed or running", async () => {
    const fetcher = vi.fn().mockRejectedValue(new TypeError("Failed to fetch"));
    await expect(isCompanionAvailable(fetcher)).resolves.toBe(false);
    expect(fetcher).toHaveBeenCalledTimes(1);
  });

  it("reports offline for an unhealthy companion response", async () => {
    const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify({ status: "starting" }), { status: 200 }));
    await expect(isCompanionAvailable(fetcher)).resolves.toBe(false);
  });
});


describe("connectToCompanion", () => {
  it("does not probe loopback when the browser explicitly denies local-network access", async () => {
    const query = vi.fn().mockResolvedValue({ state: "denied" });
    vi.stubGlobal("navigator", { permissions: { query } });
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    await expect(connectToCompanion()).rejects.toThrow(
      "Loopback access is blocked. Allow Local Network Access",
    );

    expect(query).toHaveBeenCalledWith({ name: "loopback-network" });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("checks companion health when the browser has not denied local-network access", async () => {
    const query = vi.fn().mockResolvedValue({ state: "granted" });
    vi.stubGlobal("navigator", { permissions: { query } });
    const fetchMock = vi.fn().mockResolvedValue(new Response(
      JSON.stringify({ status: "ok" }),
      { status: 200, headers: { "Content-Type": "application/json" } },
    ));
    vi.stubGlobal("fetch", fetchMock);

    await expect(connectToCompanion()).resolves.toBeUndefined();

    expect(query).toHaveBeenCalledWith({ name: "loopback-network" });
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect((fetchMock.mock.calls[0][0] as Request).url).toContain("/health");
  });
});
