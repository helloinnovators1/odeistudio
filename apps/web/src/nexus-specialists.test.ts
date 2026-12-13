import { describe, expect, it, vi } from "vitest";

import {
  bindNexusSpecialistExecution,
  cancelNexusSpecialist,
  joinNexusSpecialist,
  listNexusSpecialists,
  spawnNexusSpecialist,
} from "./nexus-specialists";

const base = {
  apiBaseUrl: "https://api.example.test",
  organizationId: "org-a",
  projectId: "project-a",
  accessToken: "ephemeral-token",
};

function specialist(status = "queued") {
  return {
    child_agent_id: "child-1",
    parent_task_id: "task-one",
    role: "test_engineer",
    capabilities: ["workspace.inspect", "execution.run"],
    status,
    version: 1,
    execution_run_id: null,
    workspace_id: null,
  };
}

describe("NEXUS specialist transport", () => {
  it("spawns a least-privilege specialist with the parent task reference", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(
      new Response(JSON.stringify(specialist()), { status: 200 }),
    );
    const created = await spawnNexusSpecialist(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken,
      "task-one", "test_engineer", undefined, fetcher,
    );
    expect(created.role).toBe("test_engineer");
    expect(String(fetcher.mock.calls[0]?.[0])).toBe(
      "https://api.example.test/api/v1/organizations/org-a/projects/project-a/nexus/specialists",
    );
    expect(JSON.parse(String(fetcher.mock.calls[0]?.[1]?.body))).toEqual({
      parent_task_id: "task-one", role: "test_engineer",
    });
    expect(fetcher.mock.calls[0]?.[1]?.credentials).toBe("omit");
  });

  it("lists specialists for a single parent task", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(
      new Response(JSON.stringify({ specialists: [specialist(), { ...specialist("running"), child_agent_id: "child-2" }] }), { status: 200 }),
    );
    const items = await listNexusSpecialists(
      base.apiBaseUrl, base.organizationId, base.projectId,
      base.accessToken, "task-one", undefined, fetcher,
    );
    expect(items).toHaveLength(2);
    expect(String(fetcher.mock.calls[0]?.[0])).toContain("/nexus/specialists?parent_task_id=task-one");
    expect(fetcher.mock.calls[0]?.[1]?.cache).toBe("no-store");
  });

  it("joins a child and validates the bounded result payload", async () => {
    const joined = {
      ...specialist("completed"), execution_run_id: "run-1",
      result: { execution_run_id: "run-1", execution_status: "completed" },
      has_checkpoint: true,
    };
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify(joined), { status: 200 }));
    const result = await joinNexusSpecialist(
      base.apiBaseUrl, base.organizationId, base.projectId,
      base.accessToken, "child-1", undefined, fetcher,
    );
    expect(result.status).toBe("completed");
    expect(result.result?.execution_status).toBe("completed");
    expect(String(fetcher.mock.calls[0]?.[0])).toContain("/nexus/specialists/child-1/join");
  });

  it("binds only through the explicit execution binding endpoint", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      child_agent_id: "child-1", execution_run_id: "run-1",
      status: "queued", version: 2, dispatch_started: false,
    }), { status: 200 }));
    const result = await bindNexusSpecialistExecution(
      base.apiBaseUrl, base.organizationId, base.projectId,
      base.accessToken, "child-1", "run-1", undefined, fetcher,
    );
    expect(result.dispatch_started).toBe(false);
    expect(String(fetcher.mock.calls[0]?.[0])).toContain("/nexus/specialists/child-1/bind-execution");
    expect(JSON.parse(String(fetcher.mock.calls[0]?.[1]?.body))).toEqual({ execution_run_id: "run-1" });
  });

  it("cancels a queued or running child with DELETE", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      child_agent_id: "child-1", status: "cancelled", version: 3,
    }), { status: 200 }));
    const result = await cancelNexusSpecialist(
      base.apiBaseUrl, base.organizationId, base.projectId,
      base.accessToken, "child-1", undefined, fetcher,
    );
    expect(result.status).toBe("cancelled");
    expect(fetcher.mock.calls[0]?.[1]?.method).toBe("DELETE");
  });

  it("maps owner-consent failures without exposing server details", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      detail: { code: "SPECIALIST_OWNER_CONSENT_REQUIRED", message: "internal detail" },
    }), { status: 403 }));
    await expect(spawnNexusSpecialist(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken,
      "task-one", "investigator", undefined, fetcher,
    )).rejects.toThrow("The parent task needs active project-owner continuation consent.");
  });
});
