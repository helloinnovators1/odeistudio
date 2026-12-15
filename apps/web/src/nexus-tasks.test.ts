import { describe, expect, it, vi } from "vitest";

import {
  approveNexusTask,
  cancelNexusTask,
  createNexusTask,
  getNexusTask,
  recoverNexusTaskForConversation,
  listNexusTaskEvents,
  retryNexusTaskStep,
  setNexusTaskAutonomousContinuation,
} from "./nexus-tasks";

const base = {
  apiBaseUrl: "https://api.example.test",
  organizationId: "org-a",
  projectId: "project-a",
  accessToken: "ephemeral-token",
};

function task(status = "awaiting_approval") {
  return {
    task_id: "task-one",
    organization_id: "org-a",
    project_id: "project-a",
    owner_id: "identity-owner-key",
    goal: "Add robust tests",
    status,
    plan: "1. Inspect the affected module\n2. Propose focused tests",
    plan_steps: [{
      id: "inspect", title: "Inspect the module", description: "Read the relevant code.",
      depends_on: [], acceptance_criteria: ["The relevant code is identified."], verified_criteria: [],
      status: "ready", attempts: 0, output_summary: null, updated_at: null,
    }],
    version: status === "approved" ? 2 : 1,
    created_at: "2026-11-21T00:00:00Z",
    updated_at: "2026-11-21T00:00:00Z",
  };
}

describe("NEXUS task transport", () => {

  it("recovers a durable task by its saved conversation without needing an in-memory task id", async () => {
    const savedTask = { ...task(), conversation_id: "conversation-1" };
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      task: savedTask,
    }), { status: 200 }));
    const recovered = await recoverNexusTaskForConversation(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken,
      "conversation-1", fetcher,
    );
    expect(recovered?.task_id).toBe("task-one");
    expect(String(fetcher.mock.calls[0][0])).toContain(
      "/nexus/conversations/conversation-1/task",
    );
    expect(fetcher.mock.calls[0][1]?.cache).toBe("no-store");
    const empty = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({ task: null }), { status: 200 }));
    expect(await recoverNexusTaskForConversation(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken,
      "conversation-1", empty,
    )).toBeNull();
  });

  it("creates an approval-ready task with explicit cloud consent", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify(task()), { status: 200 }));
    const result = await createNexusTask(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken,
      "Add robust tests", "Selected file excerpt", undefined, fetcher, "fast", false, "conversation-1",
    );
    expect(result.status).toBe("awaiting_approval");
    expect(result.plan_steps[0].id).toBe("inspect");
    const [url, init] = fetcher.mock.calls[0];
    expect(String(url)).toBe("https://api.example.test/api/v1/organizations/org-a/projects/project-a/tasks");
    expect(JSON.parse(String(init?.body))).toMatchObject({
      task: "Add robust tests",
      project_context: "Selected file excerpt",
      cloud_model_consent: true,
      cloud_repository_context_consent: false,
      model_id: "fast",
      conversation_id: "conversation-1",
    });
    expect(init?.credentials).toBe("omit");
    expect(init?.cache).toBe("no-store");
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer ephemeral-token");
  });

  it("sends repository context to the task planner only after explicit consent", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(
      new Response(JSON.stringify(task()), { status: 200 }),
    );
    await createNexusTask(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken,
      "Find the authentication boundary", "", undefined, fetcher, "fast", true,
    );
    expect(JSON.parse(String(fetcher.mock.calls[0][1]?.body))).toMatchObject({
      cloud_model_consent: true,
      cloud_repository_context_consent: true,
    });
  });

  it("persists autonomous continuation consent with task-version concurrency", async () => {
    const enabledTask = { ...task("approved"), autonomous_continuation: {
      enabled: true, granted_at: "2026-12-11T12:00:00Z", revoked_at: null,
      workspace_upload_consent: true, execution_consent: true,
    } };
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(
      new Response(JSON.stringify(enabledTask), { status: 200 }),
    );
    const updated = await setNexusTaskAutonomousContinuation(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken,
      "task-one", 2, true, fetcher,
    );
    expect(updated.autonomous_continuation?.enabled).toBe(true);
    expect(String(fetcher.mock.calls[0]?.[0])).toBe(
      "https://api.example.test/api/v1/organizations/org-a/projects/project-a/tasks/task-one/autonomous-continuation",
    );
    expect(JSON.parse(String(fetcher.mock.calls[0]?.[1]?.body))).toEqual({
      expected_task_version: 2, enabled: true,
      workspace_upload_consent: true, execution_consent: true,
    });
  });

  it("loads and approves tasks using optimistic versions", async () => {
    const fetcher = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(new Response(JSON.stringify(task()), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(task("approved")), { status: 200 }));
    const loaded = await getNexusTask(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken, "task-one", fetcher,
    );
    const approved = await approveNexusTask(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken,
      loaded.task_id, loaded.version, fetcher,
    );
    expect(approved.status).toBe("approved");
    expect(fetcher.mock.calls[1][1]?.method).toBe("POST");
    expect(JSON.parse(String(fetcher.mock.calls[1][1]?.body))).toEqual({ expected_version: 1 });
  });

  it("loads a durable artifact-backed final report from the task record", async () => {
    const reported = {
      ...task("review_ready"),
      final_report: {
        outcome: "review_ready", summary: "All plan steps passed.",
        generated_at: "2026-12-11T10:00:00Z",
        steps: [{ id: "verify", title: "Run tests", status: "succeeded", attempts: 1,
          verified_criteria: ["All tests pass"],
          evidence_refs: ["execution-artifact://artifact-1/stdout"], output_summary: "4 passed", execution_id: "run-verify-1" }],
        evidence_refs: ["execution-artifact://artifact-1/stdout"], unresolved_criteria: [],
      },
    };
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify(reported), { status: 200 }));
    const loaded = await getNexusTask(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken, "task-one", fetcher,
    );
    expect(loaded.final_report?.outcome).toBe("review_ready");
    expect(loaded.final_report?.steps[0].verified_criteria).toEqual(["All tests pass"]);
    expect(loaded.final_report?.evidence_refs).toEqual(["execution-artifact://artifact-1/stdout"]);
    expect(loaded.final_report?.steps[0].execution_id).toBe("run-verify-1");
  });

  it("cancels tasks and maps owner-only approval failures safely", async () => {
    const cancelFetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify(task("cancelled")), { status: 200 }));
    const controller = new AbortController();
    const cancelled = await cancelNexusTask(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken,
      "task-one", 1, cancelFetcher, controller.signal,
    );
    expect(cancelled.status).toBe("cancelled");
    expect(cancelFetcher.mock.calls[0][1]?.signal).toBe(controller.signal);
    const forbidden = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      detail: { code: "PROJECT_OWNER_APPROVAL_REQUIRED", message: "internal details" },
    }), { status: 403 }));
    await expect(approveNexusTask(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken,
      "task-one", 1, forbidden,
    )).rejects.toThrow("Only the project owner can approve this plan.");
  });

  it("passes an abort signal to task history restoration requests", async () => {
    const fetcher = vi.fn<typeof fetch>()
      .mockResolvedValue(new Response(JSON.stringify(task()), { status: 200 }));
    const controller = new AbortController();
    await getNexusTask(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken,
      "task-one", fetcher, controller.signal,
    );
    expect(fetcher.mock.calls[0]?.[1]?.signal).toBe(controller.signal);
  });
});


  it("rejects malformed structured task dependency references", async () => {
    const malformed = JSON.parse(JSON.stringify(task())) as { plan_steps: Array<{ depends_on: string[] }> };
    malformed.plan_steps[0].depends_on = ["missing-step"];
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify(malformed), { status: 200 }));
    await expect(getNexusTask(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken,
      "task-one", fetcher,
    )).rejects.toThrow("dependency graph");
  });

  it("loads bounded, ordered task events with step identifiers", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify({
      events: [{ event_id: "event-1", type: "task.step.status_changed", version: 4,
        from_status: "ready", to_status: "running", step_id: "inspect", released_step_ids: [],
        occurred_at: "2026-12-10T00:00:00Z" }],
      has_more: false, next_after_version: 4,
    }), { status: 200 }));
    const events = await listNexusTaskEvents(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken,
      "task-one", 3, fetcher,
    );
    expect(events[0]?.step_id).toBe("inspect");
    expect(String(fetcher.mock.calls[0]?.[0])).toContain("after_version=3&limit=100");
    expect(fetcher.mock.calls[0]?.[1]?.credentials).toBe("omit");
  });


  it("prepares a failed plan step for a bounded retry with explicit consent", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(
      new Response(JSON.stringify(task("repairing")), { status: 200 }),
    );
    await retryNexusTaskStep(
      base.apiBaseUrl, base.organizationId, base.projectId, base.accessToken,
      "task-one", "inspect", 5, fetcher,
    );
    expect(String(fetcher.mock.calls[0]?.[0])).toBe(
      "https://api.example.test/api/v1/organizations/org-a/projects/project-a/tasks/task-one/steps/inspect/retry",
    );
    expect(JSON.parse(String(fetcher.mock.calls[0]?.[1]?.body))).toEqual({
      expected_task_version: 5, repair_consent: true,
    });
  });
