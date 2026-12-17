import { expect, test } from "@playwright/test";

const issuer = "https://identity.example.test";
const api = "https://api.example.test";
const apiCors = { "Access-Control-Allow-Origin": "http://127.0.0.1:3004" };

test("ODID PKCE browser journey authenticates and loads tenant-scoped projects", async ({ page }) => {
  await page.route(`${issuer}/.well-known/openid-configuration`, (route) => route.fulfill({
    status: 200,
    headers: apiCors,
    contentType: "application/json",
    body: JSON.stringify({
      issuer,
      authorization_endpoint: `${issuer}/authorize`,
      token_endpoint: `${issuer}/token`,
      code_challenge_methods_supported: ["S256"],
    }),
  }));

  await page.route(`${issuer}/authorize**`, async (route) => {
    const authorization = new URL(route.request().url());
    expect(authorization.searchParams.get("response_type")).toBe("code");
    expect(authorization.searchParams.get("code_challenge_method")).toBe("S256");
    expect(authorization.searchParams.get("client_id")).toBe("odei-studio-e2e");
    const state = authorization.searchParams.get("state");
    expect(state).toBeTruthy();
    const callback = new URL("http://127.0.0.1:3004/auth/callback");
    callback.searchParams.set("code", "e2e-authorization-code");
    callback.searchParams.set("state", state!);
    await route.fulfill({
      status: 200,
      contentType: "text/html",
      body: `<!doctype html><html><body><script>window.location.replace(${JSON.stringify(callback.toString())})</script></body></html>`,
    });
  });

  await page.route(`${issuer}/token`, async (route) => {
    const body = new URLSearchParams(route.request().postData() ?? "");
    expect(body.get("grant_type")).toBe("authorization_code");
    expect(body.get("code")).toBe("e2e-authorization-code");
    expect(body.get("code_verifier")).toMatch(/^[A-Za-z0-9_-]{43,128}$/);
    await route.fulfill({
      status: 200,
      headers: apiCors,
      contentType: "application/json",
      body: JSON.stringify({
        access_token: "e2e-access-token",
        token_type: "Bearer",
        expires_in: 3600,
        scope: "studio.read projects.read",
      }),
    });
  });

  await page.route(`${api}/api/v1/organizations`, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    await route.fulfill({
      status: 200,
      headers: apiCors,
      contentType: "application/json",
      body: JSON.stringify({
        organizations: [{ organization_id: "org-e2e", role: "owner" }],
        limit: 100,
      }),
    });
  });

  await page.route(`${api}/api/v1/organizations/org-e2e/projects`, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    await route.fulfill({
      status: 200,
      headers: apiCors,
      contentType: "application/json",
      body: JSON.stringify({
        projects: [{
          project_id: "project-e2e",
          organization_id: "org-e2e",
          name: "Authenticated E2E Project",
          description: "Browser acceptance fixture",
          status: "active",
          owner: { issuer, subject: "e2e-user" },
          created_at: "2026-01-01T00:00:00+00:00",
          updated_at: "2026-01-01T00:00:00+00:00",
        }],
        limit: 100,
      }),
    });
  });

  let projectAuthorization = "";
  await page.route(`${api}/api/v1/organizations/org-e2e/projects/project-e2e/**`, async (route) => {
    projectAuthorization = route.request().headers().authorization ?? "";
    expect(projectAuthorization).toBe("Bearer e2e-access-token");
    await route.fulfill({
      status: 200,
      headers: apiCors,
      contentType: "application/json",
      body: JSON.stringify({ conversations: [], proposals: [], limit: 100 }),
    });
  });


  const companionCors = {
    "Access-Control-Allow-Origin": "http://127.0.0.1:3004",
    "Access-Control-Allow-Headers": "authorization,content-type",
    "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
  };
  await page.route("http://127.0.0.1:8765/**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    if (request.method() === "OPTIONS") {
      await route.fulfill({ status: 204, headers: companionCors });
      return;
    }
    const headers = { ...companionCors, "Content-Type": "application/json" };
    if (url.pathname === "/health") {
      await route.fulfill({ status: 200, headers, body: JSON.stringify({ status: "ok" }) });
    } else if (url.pathname === "/v1/pair" && request.method() === "POST") {
      expect(JSON.parse(request.postData() ?? "{}")).toEqual({ code: "e2e-companion-code" });
      await route.fulfill({ status: 200, headers, body: JSON.stringify({
        access_token: "companion-e2e-token", token_type: "Bearer", expires_in: 3600,
        permissions: ["workspace:read", "patch:apply"],
      }) });
    } else if (url.pathname === "/v1/workspaces") {
      expect(request.headers().authorization).toBe("Bearer companion-e2e-token");
      await route.fulfill({ status: 200, headers, body: JSON.stringify({
        workspaces: [{ workspace_id: "workspace-e2e", name: "NEXUS E2E Workspace", access: "approval-gated" }],
      }) });
    } else if (url.pathname === "/v1/workspaces/workspace-e2e/files") {
      expect(request.headers().authorization).toBe("Bearer companion-e2e-token");
      await route.fulfill({ status: 200, headers, body: JSON.stringify({
        files: [{ path: "src/main.ts", size: 29 }],
      }) });
    } else if (url.pathname === "/v1/workspaces/workspace-e2e/file") {
      expect(request.headers().authorization).toBe("Bearer companion-e2e-token");
      expect(url.searchParams.get("path")).toBe("src/main.ts");
      await route.fulfill({ status: 200, headers, body: JSON.stringify({
        content: "export const ready = false;",
      }) });
    } else {
      await route.fulfill({ status: 404, headers, body: JSON.stringify({ detail: "Not found" }) });
    }
  });

  await page.route("http://127.0.0.1:11434/api/tags", async (route) => {
    await route.fulfill({
      status: 200,
      headers: { "Access-Control-Allow-Origin": "http://127.0.0.1:3004", "Content-Type": "application/json" },
      body: JSON.stringify({ models: [{ name: "qwen2.5-coder:7b" }] }),
    });
  });
  let localAgentCalls = 0;
  let cloudAgentRequests = 0;
  page.on("request", (request) => {
    const url = new URL(request.url());
    if (url.origin === "https://api.example.test" && url.pathname.includes("/nexus/chat")) cloudAgentRequests += 1;
  });
  await page.route("http://127.0.0.1:11434/api/chat", async (route) => {
    if (route.request().method() === "OPTIONS") {
      await route.fulfill({ status: 204, headers: {
        "Access-Control-Allow-Origin": "http://127.0.0.1:3004",
        "Access-Control-Allow-Headers": "content-type",
        "Access-Control-Allow-Methods": "POST,OPTIONS",
      } });
      return;
    }
    localAgentCalls += 1;
    const requestBody = route.request().postDataJSON() as {
      model?: string; stream?: boolean; tools?: Array<{ function?: { name?: string } }>;
    };
    expect(requestBody.model).toBe("qwen2.5-coder:7b");
    expect(requestBody.stream).toBe(false);
    expect(requestBody.tools?.some((tool) => tool.function?.name === "propose_workspace_changes")).toBe(true);
    const message = localAgentCalls === 1
      ? {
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
        }
      : { role: "assistant", content: "Created one pending review-only proposal." };
    await route.fulfill({
      status: 200,
      headers: { "Access-Control-Allow-Origin": "http://127.0.0.1:3004", "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });
  });

  await page.route("https://api.example.test/api/v1/organizations/org-e2e/nexus/privacy-preferences", async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
      preferences: { share_chats: false, share_coding_sessions: false, share_code_snippets: false },
      version: 0, collection_active: false, collection_status: "disabled",
      notice_version: "2026-12-10", updated_at: null, saved: false,
    }) });
  });

  await page.route("https://api.example.test/api/v1/organizations/org-e2e/projects/project-e2e/nexus/models", async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
      models: [{ id: "cloud-e2e", label: "Cloud E2E", provider: "test", model: "cloud-e2e", is_default: true, requires_cloud_consent: true }],
    }) });
  });

  let madMetricsRequestSeen = false;
  let madIncidentsRequestSeen = false;
  let macConnectionsRequestSeen = false;
  await page.route(`${api}/api/v1/mac/provider-connections/staging**`, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    macConnectionsRequestSeen = true;
    await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({ connections: [] }) });
  });
  await page.route(`${api}/api/v1/mad/execution-metrics`, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    madMetricsRequestSeen = true;
    await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
      observed_at: "2026-12-16T00:00:00Z", freshness: "fresh", worker_stale_after_seconds: 60,
      workers: { state: "healthy", known: 1, fresh: 1, stale: 0, stopping: 0 },
      queue: { state: "healthy", queued: 0, active: 1, oldest_queued_at: null },
      specialist_workers: { state: "healthy", known: 1, fresh: 1, stale: 0, stopping: 0 },
      specialist_queue: { state: "healthy", queued: 0, running: 1 },
      executions_24h: { completed: 2, failed: 0, cancelled: 0 }, alerts: [],
    }) });
  });
  await page.route(`${api}/api/v1/mad/incidents**`, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    madIncidentsRequestSeen = true;
    await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({ incidents: [] }) });
  });

  const proposalUrl = "https://api.example.test/api/v1/organizations/org-e2e/projects/project-e2e/nexus/patch-proposals";
  const proposalSummary = {
    proposal_id: "proposal-local-e2e", title: "Improve main module", status: "pending",
    version: 0, file_count: 1, created_at: "2026-12-12T00:00:00+00:00",
    updated_at: "2026-12-12T00:00:00+00:00", proposal_source: "local_model",
  };
  const proposalFile = {
    path: "src/main.ts", operation: "update", base_sha256: "a".repeat(64),
    result_sha256: "b".repeat(64), content: "export const ready = true;",
    unified_diff: "@@ -1 +1 @@\\n-export const ready = false;\\n+export const ready = true;",
  };
  let localProposalCreated = false;
  await page.route(proposalUrl, async (route) => {
    const request = route.request();
    expect(request.headers().authorization).toBe("Bearer e2e-access-token");
    if (request.method() === "POST") {
      const payload = request.postDataJSON() as Record<string, unknown>;
      expect(payload.cloud_model_consent).toBe(false);
      expect(payload.local_model_consent).toBe(true);
      expect(payload.proposal_source).toBe("local_model");
      expect(payload.mode).toBe("agent");
      expect(payload.base_files).toEqual({ "src/main.ts": "export const ready = false;" });
      expect(payload.changes).toEqual({ "src/main.ts": "export const ready = true;" });
      expect((payload.expected_base_hashes as Record<string, string>)["src/main.ts"]).toMatch(/^[0-9a-f]{64}$/);
      localProposalCreated = true;
      await route.fulfill({ status: 201, headers: apiCors, contentType: "application/json", body: JSON.stringify({
        ...proposalSummary, files: [proposalFile], total_content_bytes: 29, total_diff_bytes: 80,
        application_enabled: false, proposal_source: "local_model",
      }) });
    } else {
      await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
        proposals: localProposalCreated ? [proposalSummary] : [], limit: 30, can_decide: true,
      }) });
    }
  });
  await page.route(proposalUrl + "/proposal-local-e2e", async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
      ...proposalSummary, files: [proposalFile], can_decide: true, application_enabled: false,
    }) });
  });

  let repositoryRefreshRequestSeen = false;
  const repositoryIndexState = {
    indexed: true, stale: false, organization_id: "org-e2e", project_id: "project-e2e",
    revision: 7, snapshot_id: "snapshot-e2e", snapshot_sha256: "b".repeat(64),
    indexed_at: "2026-12-12T00:00:00Z", expires_at: "2026-12-13T00:00:00Z",
    file_count: 42, total_bytes: 12345, symbol_count: 20, reference_count: 30,
    import_count: 15, chunk_count: 50, embedding_model: "text-embedding-3-small",
    chunk_limit_reached: false, analysis_truncated: false,
  };
  await page.route(`${api}/api/v1/organizations/org-e2e/projects/project-e2e/repository-index`, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    if (route.request().method() === "GET") {
      await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify(repositoryIndexState) });
      return;
    }
    expect(route.request().method()).toBe("POST");
    const payload = route.request().postDataJSON() as Record<string, unknown>;
    expect(payload.cloud_embedding_consent).toBe(true);
    repositoryRefreshRequestSeen = true;
    await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
      ...repositoryIndexState,
      update: { changed: 4, unchanged: 38, removed: 1, skipped: 2, total_bytes: 12345 },
    }) });
  });

  let repositorySemanticSearchSeen = false;
  await page.route(`${api}/api/v1/organizations/org-e2e/projects/project-e2e/repository-index/semantic-search`, async (route) => {
    expect(route.request().method()).toBe("POST");
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    const payload = route.request().postDataJSON() as Record<string, unknown>;
    expect(payload.cloud_model_consent).toBe(true);
    expect(payload.query).toBe("Where is project authorization enforced?");
    repositorySemanticSearchSeen = true;
    await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
      limit: 10, embedding_model: "text-embedding-3-small",
      results: [{
        path: "src/auth.ts", line_start: 40, snippet: "requireProjectAccess()",
        score: 0.92, sha256: "a".repeat(64), revision: 7, snapshot_id: "snapshot-e2e",
      }],
    }) });
  });

  let indexedAgentRequestSeen = false;
  const agentConversationUrl = `${api}/api/v1/organizations/org-e2e/projects/project-e2e/nexus/conversations`;
  await page.route(agentConversationUrl, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    if (route.request().method() === "GET") {
      await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
        conversations: [], limit: 30,
      }) });
      return;
    }
    expect(route.request().method()).toBe("POST");
    const payload = route.request().postDataJSON() as Record<string, unknown>;
    const now = "2026-12-12T00:00:00Z";
    await route.fulfill({ status: 201, headers: apiCors, contentType: "application/json", body: JSON.stringify({
      conversation_id: "indexed-agent-e2e", organization_id: "org-e2e",
      project_id: "project-e2e", title: String(payload.title), messages: [],
      version: 0, created_at: now, updated_at: now,
    }) });
  });
  await page.route(`${api}/api/v1/organizations/org-e2e/projects/project-e2e/nexus/chat/inspect`, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    expect(route.request().method()).toBe("POST");
    const payload = route.request().postDataJSON() as Record<string, unknown>;
    expect(payload.mode).toBe("agent");
    expect(payload.workspace_files).toEqual([]);
    expect(payload.cloud_model_consent).toBe(true);
    expect(payload.cloud_repository_context_consent).toBe(true);
    expect(payload.conversation_id).toBe("indexed-agent-e2e");
    indexedAgentRequestSeen = true;
    await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
      answer: "I searched the current indexed project and found the tenant authorization boundary.",
      model: "cloud-e2e", read_only: true, tools_executed: 2,
      tool_names: ["search_indexed_repository", "read_indexed_repository_file"],
      conversation_persisted: true, conversation_id: "indexed-agent-e2e",
    }) });
  });

  let parentMcpGrantActive = false;
  const parentMcpToolsUrl = `${api}/api/v1/organizations/org-e2e/projects/project-e2e/nexus/conversations/indexed-agent-e2e/mcp-tools`;
  await page.route(parentMcpToolsUrl, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    const grant = parentMcpGrantActive ? {
      grant_id: "grant-parent-e2e", server_id: "docs", tool_name: "search_docs",
      schema_sha256: "a".repeat(64), max_calls: 100, calls_used: 0,
      expires_at: "2026-12-17T00:00:00Z", status: "active",
    } : null;
    await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
      conversation_id: "indexed-agent-e2e",
      tools: [{
        name: "mcp_docs_search", description: "Search approved documentation.",
        parameters: { type: "object", properties: { query: { type: "string" } }, required: ["query"], additionalProperties: false },
        server_id: "docs", tool_name: "search_docs", schema_sha256: "a".repeat(64),
        granted: parentMcpGrantActive, grant,
      }],
    }) });
  });
  await page.route(`${api}/api/v1/organizations/org-e2e/projects/project-e2e/nexus/conversations/indexed-agent-e2e/mcp-grants`, async (route) => {
    expect(route.request().method()).toBe("POST");
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    const payload = route.request().postDataJSON() as Record<string, unknown>;
    expect(payload).toMatchObject({ server_id: "docs", tool_name: "search_docs", schema_sha256: "a".repeat(64), expires_in_seconds: 3600, max_calls: 100 });
    parentMcpGrantActive = true;
    await route.fulfill({ status: 201, headers: apiCors, contentType: "application/json", body: JSON.stringify({
      grant_id: "grant-parent-e2e", conversation_id: "indexed-agent-e2e",
      server_id: "docs", tool_name: "search_docs", schema_sha256: "a".repeat(64),
      expires_at: "2026-12-17T00:00:00Z", max_calls: 100, status: "active",
    }) });
  });
  await page.route(`${api}/api/v1/organizations/org-e2e/projects/project-e2e/nexus/conversations/indexed-agent-e2e/mcp-grants/grant-parent-e2e/revoke`, async (route) => {
    expect(route.request().method()).toBe("POST");
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    parentMcpGrantActive = false;
    await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({ grant_id: "grant-parent-e2e", status: "revoked" }) });
  });

  await page.route(`${api}/api/v1/organizations/org-e2e/projects/project-e2e/repository-index/search**`, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    await route.fulfill({
      status: 200,
      headers: apiCors,
      contentType: "application/json",
      body: JSON.stringify({
        revision: 7,
        limit: 20,
        mode: "exact",
        results: [{
          path: "src/auth.ts", line: 42, snippet: "requireProjectAccess()",
          sha256: "a".repeat(64), revision: 7, snapshot_id: "snapshot-e2e",
        }],
      }),
    });
  });

  const taskBase = "https://api.example.test/api/v1/organizations/org-e2e/projects/project-e2e/tasks";
  const taskRoot = taskBase + "/task-local-e2e";
  const taskStep = {
    id: "verify_tests", capability_id: "tests.run", execution_id: null, idempotency_key: null,
    evidence_refs: [], title: "Run the project tests", description: "Run the approved test suite and verify its result.",
    depends_on: [], acceptance_criteria: ["All project tests pass."], verified_criteria: [],
    status: "ready", attempts: 0, output_summary: null, updated_at: null,
  };
  let currentTask = {
    task_id: "task-local-e2e", organization_id: "org-e2e", project_id: "project-e2e",
    owner_id: "owner-e2e", goal: "Run the project tests safely.", status: "awaiting_approval",
    plan: "1. Run the project test suite. 2. Verify the stored test result.",
    plan_steps: [taskStep], final_report: null, repair_iterations: 0,
    autonomous_continuation: {
      enabled: false, granted_at: null, revoked_at: null,
      workspace_upload_consent: false, execution_consent: false,
    },
    version: 0, created_at: "2026-12-11T00:00:00+00:00", updated_at: "2026-12-11T00:00:00+00:00",
  };
  let executionRequestBody: Record<string, unknown> | null = null;
  let workerCompletionEnabled = false;
  let taskApprovalRequestSeen = false;
  let artifactsRequestSeen = false;
  let diagnosticsRequestSeen = false;
  let taskReconciliationRequestSeen = false;
  const taskRequestsObserved: string[] = [];
  page.on("request", (request) => {
    const url = request.url();
    if (url.includes("/api/v1/organizations/org-e2e/projects/project-e2e/tasks/task-local-e2e")) {
      const observed = `${request.method()} ${new URL(url).pathname}`;
      taskRequestsObserved.push(observed);
      console.log("NEXUS_E2E_TASK_REQUEST", observed);
    }
  });
  const executionRun = {
    run_id: "run-local-e2e", organization_id: "org-e2e", project_id: "project-e2e",
    task_id: "task-local-e2e", profile_id: "python-tests", snapshot_sha256: "c".repeat(64),
    status: "queued", version: 0, attempts: 0, max_attempts: 3, cancel_requested: false,
    created_at: "2026-12-11T00:00:00+00:00", updated_at: "2026-12-11T00:00:00+00:00",
    repository_review: null, repository_merge_available: false, repository_merge_approval: null,
  };
  await page.route(taskBase, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    expect(route.request().method()).toBe("POST");
    const payload = route.request().postDataJSON() as Record<string, unknown>;
    expect(payload.cloud_model_consent).toBe(true);
    expect(payload.model_id).toBe("cloud-e2e");
    expect(String(payload.project_context)).toContain("src/main.ts");
    currentTask = { ...currentTask, goal: String(payload.task) };
    await route.fulfill({ status: 201, headers: apiCors, contentType: "application/json", body: JSON.stringify(currentTask) });
  });
  await page.route(taskRoot, async (route) => {
    const request = route.request();
    if (request.method() === "GET") taskReconciliationRequestSeen = true;
    expect(request.headers().authorization).toBe("Bearer e2e-access-token");
    await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify(currentTask) });
  });
  await page.route(taskRoot + "/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname.slice(taskRoot.length);
    // Mark the approval request before assertions so an auth/header mismatch
    // fails at its actual boundary instead of appearing as a missing request.
    if (path === "/approve" && request.method() === "POST") taskApprovalRequestSeen = true;
    expect(request.headers().authorization).toBe("Bearer e2e-access-token");
    if (path === "/approve" && request.method() === "POST") {
      const payload = request.postDataJSON() as Record<string, unknown>;
      expect(payload.expected_version).toBe(0);
      currentTask = { ...currentTask, status: "approved", version: 1, updated_at: "2026-12-11T00:01:00+00:00" };
      await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify(currentTask) });
    } else if (path === "/events" && request.method() === "GET") {
      await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({ events: [] }) });
    } else if (path === "/executions" && request.method() === "POST") {
      // Fulfil the deterministic execution fixture first. Assertions run after
      // the UI receives the response, avoiding unresolved requests when a
      // request-contract assertion fails.
      executionRequestBody = request.postDataJSON() as Record<string, unknown>;
      currentTask = {
        ...currentTask, status: "executing", version: 2,
        plan_steps: [{ ...taskStep, status: "running", attempts: 1,
          execution_id: "run-local-e2e", idempotency_key: "task-local-e2e:verify_tests:attempt-1",
          updated_at: "2026-12-11T00:02:00+00:00" }],
        updated_at: "2026-12-11T00:02:00+00:00",
      };
      await route.fulfill({ status: 201, headers: apiCors, contentType: "application/json", body: JSON.stringify({
        run_id: "run-local-e2e", status: "queued", task_id: "task-local-e2e",
        profile_id: "python-tests", plan_step_id: "verify_tests",
        idempotency_key: "task-local-e2e:verify_tests:attempt-1",
        snapshot: {
          snapshot_id: "snapshot-local-e2e", organization_id: "org-e2e", project_id: "project-e2e",
          task_id: "task-local-e2e", sha256: "c".repeat(64), file_count: 1,
          total_bytes: 29, archive_bytes: 512, created_at: "2026-12-11T00:02:00+00:00",
          expires_at: "2026-12-12T00:02:00+00:00",
        },
      }) });
    } else if (path === "/executions/run-local-e2e" && request.method() === "GET") {
      if (workerCompletionEnabled) {
        currentTask = {
          ...currentTask, status: "review_ready", version: 3,
          plan_steps: [{ ...taskStep, status: "succeeded", attempts: 1,
            execution_id: "run-local-e2e", idempotency_key: "task-local-e2e:verify_tests:attempt-1",
            verified_criteria: ["All project tests pass."],
            evidence_refs: ["run-local-e2e:stdout"], output_summary: "All project tests passed.",
            updated_at: "2026-12-12T00:03:00+00:00" }],
          final_report: {
            outcome: "review_ready", summary: "All configured verification criteria passed.",
            generated_at: "2026-12-12T00:03:00+00:00",
            steps: [{ id: "verify_tests", title: "Run the project tests", status: "succeeded",
              attempts: 1, verified_criteria: ["All project tests pass."],
              evidence_refs: ["run-local-e2e:stdout"], output_summary: "All project tests passed.",
              execution_id: "run-local-e2e" }],
            evidence_refs: ["run-local-e2e:stdout"], unresolved_criteria: [],
          },
          updated_at: "2026-12-12T00:03:00+00:00",
        };
        await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
          ...executionRun, status: "completed", version: 1,
          updated_at: "2026-12-12T00:03:00+00:00",
        }) });
      } else {
        await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify(executionRun) });
      }
    } else if (path === "/executions/run-local-e2e/events" && request.method() === "GET") {
      await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
        events: [], has_more: false, next_after_version: -1,
      }) });
    } else if (path === "/executions/run-local-e2e/artifacts" && request.method() === "GET") {
      await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
        artifact_id: "artifact-local-e2e", run_id: "run-local-e2e", exit_code: 0,
        duration_ms: 1200, timed_out: false, stdout_truncated: false, stderr_truncated: false,
        stdout_bytes: 25, stderr_bytes: 0, created_at: "2026-12-12T00:03:00+00:00",
        stdout: "1 passed; all tests passed", stderr: "", workspace_changes_status: "unchanged",
      }) });
    } else if (path === "/executions/run-local-e2e/diagnostics" && request.method() === "GET") {
      await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
        run_id: "run-local-e2e", category: "succeeded", summary: "All project tests passed.",
        exit_code: 0, duration_ms: 1200, timed_out: false,
        signals: [], evidence: ["pytest: 1 passed"], next_step: "Ready for owner review.",
      }) });
    } else {
      await route.fulfill({ status: 404, headers: apiCors, contentType: "application/json", body: JSON.stringify({ detail: "Not found" }) });
    }
  });

  await page.route("https://api.example.test/**", async (route) => {
    if (route.request().method() === "OPTIONS") {
      await route.fulfill({ status: 204, headers: {
        ...apiCors,
        "Access-Control-Allow-Headers": "authorization,content-type",
        "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
      } });
      return;
    }
    await route.fallback();
  });
  // Keep the owner-approval route explicit: this security boundary must be
  // intercepted independently of the wildcard task/execution route matcher.
  await page.route(taskRoot + "/approve", async (route) => {
    const request = route.request();
    taskApprovalRequestSeen = true;
    expect(request.method()).toBe("POST");
    expect(request.headers().authorization).toBe("Bearer e2e-access-token");
    const payload = request.postDataJSON() as Record<string, unknown>;
    expect(payload.expected_version).toBe(0);
    currentTask = { ...currentTask, status: "approved", version: 1, updated_at: "2026-12-11T00:01:00+00:00" };
    await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify(currentTask) });
  });

  // Match execution dispatch explicitly as well. The broad task wildcard also
  // handles events and run reads, but the authenticated browser journey must
  // prove the exact POST contract and return a deterministic queued run.
  await page.route(taskRoot + "/executions", async (route) => {
    const request = route.request();
    expect(request.method()).toBe("POST");
    expect(request.headers().authorization).toBe("Bearer e2e-access-token");
    executionRequestBody = request.postDataJSON() as Record<string, unknown>;
    currentTask = {
      ...currentTask, status: "executing", version: 2,
      plan_steps: [{ ...taskStep, status: "running", attempts: 1,
        execution_id: "run-local-e2e", idempotency_key: "task-local-e2e:verify_tests:attempt-1",
        updated_at: "2026-12-11T00:02:00+00:00" }],
      updated_at: "2026-12-11T00:02:00+00:00",
    };
    await route.fulfill({ status: 201, headers: apiCors, contentType: "application/json", body: JSON.stringify({
      run_id: "run-local-e2e", status: "queued", task_id: "task-local-e2e",
      profile_id: "python-tests", plan_step_id: "verify_tests",
      idempotency_key: "task-local-e2e:verify_tests:attempt-1",
      snapshot: {
        snapshot_id: "snapshot-local-e2e", organization_id: "org-e2e", project_id: "project-e2e",
        task_id: "task-local-e2e", sha256: "c".repeat(64), file_count: 1,
        total_bytes: 29, archive_bytes: 512, created_at: "2026-12-11T00:02:00+00:00",
        expires_at: "2026-12-12T00:02:00+00:00",
      },
    }) });
  });

  // Explicit GET handlers are registered after the broad task wildcard so
  // polling and reconciliation cannot be shadowed by a route registered for
  // task mutation. The run read advances the deterministic worker fixture;
  // the subsequent task read returns the durable reconciled task.
  await page.route(taskRoot + "/executions/run-local-e2e", async (route) => {
    const request = route.request();
    console.log("NEXUS_E2E_EXACT_RUN_HANDLER", workerCompletionEnabled ? "completed" : "queued");
    expect(request.method()).toBe("GET");
    expect(request.headers().authorization).toBe("Bearer e2e-access-token");
    if (workerCompletionEnabled) {
      currentTask = {
        ...currentTask, status: "review_ready", version: 3,
        plan_steps: [{ ...taskStep, status: "succeeded", attempts: 1,
          execution_id: "run-local-e2e", idempotency_key: "task-local-e2e:verify_tests:attempt-1",
          verified_criteria: ["All project tests pass."],
          evidence_refs: ["run-local-e2e:stdout"], output_summary: "All project tests passed.",
          updated_at: "2026-12-12T00:03:00+00:00" }],
        final_report: {
          outcome: "review_ready", summary: "All configured verification criteria passed.",
          generated_at: "2026-12-12T00:03:00+00:00",
          steps: [{ id: "verify_tests", title: "Run the project tests", status: "succeeded",
            attempts: 1, verified_criteria: ["All project tests pass."],
            evidence_refs: ["run-local-e2e:stdout"], output_summary: "All project tests passed.",
            execution_id: "run-local-e2e" }],
          evidence_refs: ["run-local-e2e:stdout"], unresolved_criteria: [],
        },
        updated_at: "2026-12-12T00:03:00+00:00",
      };
      await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
        ...executionRun, status: "completed", version: 1,
        updated_at: "2026-12-12T00:03:00+00:00",
      }) });
    } else {
      await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify(executionRun) });
    }
  });
  // Keep terminal-run evidence endpoints explicit as well. This makes the
  // completion path observable and prevents generic task wildcard routing
  // from masking artifact/diagnostic retrieval in the authenticated journey.
  await page.route(taskRoot + "/executions/run-local-e2e/events", async (route) => {
    expect(route.request().method()).toBe("GET");
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
      events: [], has_more: false, next_after_version: -1,
    }) });
  });
  await page.route(taskRoot + "/executions/run-local-e2e/artifacts", async (route) => {
    artifactsRequestSeen = true;
    expect(route.request().method()).toBe("GET");
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
      artifact_id: "artifact-local-e2e", run_id: "run-local-e2e", exit_code: 0,
      duration_ms: 1200, timed_out: false, stdout_truncated: false, stderr_truncated: false,
      stdout_bytes: 25, stderr_bytes: 0, created_at: "2026-12-12T00:03:00+00:00",
      stdout: "1 passed; all tests passed", stderr: "", workspace_changes_status: "unchanged",
    }) });
  });
  await page.route(taskRoot + "/executions/run-local-e2e/diagnostics", async (route) => {
    diagnosticsRequestSeen = true;
    expect(route.request().method()).toBe("GET");
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    await route.fulfill({ status: 200, headers: apiCors, contentType: "application/json", body: JSON.stringify({
      run_id: "run-local-e2e", category: "succeeded", summary: "All project tests passed.",
      exit_code: 0, duration_ms: 1200, timed_out: false,
      signals: [], evidence: ["pytest: 1 passed"], next_step: "Ready for owner review.",
    }) });
  });



  await page.addInitScript(() => {
    const originalQuery = navigator.permissions.query.bind(navigator.permissions);
    navigator.permissions.query = ((descriptor: PermissionDescriptor) => {
      if (String(descriptor.name) === "loopback-network") {
        return Promise.resolve({ state: "granted" } as PermissionStatus);
      }
      return originalQuery(descriptor);
    }) as typeof navigator.permissions.query;
  });
  await page.goto("/");
  // The app boots into the ODEI home screen; opening New Chat mounts NEXUS.
  await page.getByRole("button", { name: "New Chat" }).first().click();
  await expect(page.getByRole("button", { name: "Sign in with ODID" })).toBeEnabled();
  await page.getByRole("button", { name: "Sign in with ODID" }).click();

  await expect(page.getByText(/Signed in · access and optional refresh tokens held in memory/)).toBeVisible();

  // The Studio Projects launcher must use the ODID token, then hand the
  // selected tenant/project directly into the already-mounted NEXUS panel.
  await page.getByRole("button", { name: "Open ODEI Studio Window" }).click();
  await page.getByRole("button", { name: "Show apps" }).click();
  const apps = page.getByRole("dialog", { name: "Apps" });
  await apps.getByRole("button", { name: /Projects/ }).click();
  const projectsDialog = page.getByRole("dialog", { name: "Projects" });
  await expect(projectsDialog).toBeVisible();
  await projectsDialog.getByRole("button", { name: "Open in NEXUS" }).click();

  await expect(page.getByText("Project: Authenticated E2E Project")).toBeVisible();
  await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();

  // Search through the actual authenticated NEXUS UI and render the full
  // source citation returned by the project-scoped API.
  expect(projectAuthorization).toBe("Bearer e2e-access-token");
  const repositorySearch = page.getByRole("region", { name: "Project repository search" });
  await expect(repositorySearch).toBeVisible();
  await expect(repositorySearch).toContainText("42 files");
  await repositorySearch.getByLabel(/I explicitly consent to sending eligible repository text chunks/).check();
  await repositorySearch.getByRole("button", { name: "Refresh repository index" }).click();
  await expect.poll(() => repositoryRefreshRequestSeen).toBe(true);
  await expect(repositorySearch).toContainText("revision 7");
  await repositorySearch.getByRole("searchbox", { name: "SEARCH PROJECT REPOSITORY" }).fill("needle");
  await repositorySearch.getByRole("button", { name: "Search index" }).click();
  const citation = repositorySearch.locator(".nexus-repository-search-result");
  await expect(citation).toContainText("src/auth.ts:42");
  await expect(citation).toContainText("requireProjectAccess()");
  await expect(citation).toContainText("SHA-256 " + "a".repeat(64));
  await expect(citation).toContainText("Snapshot snapshot-e2e");
  await expect(citation).toContainText("Revision 7");

  const semanticSearch = repositorySearch.getByRole("searchbox", { name: "SEMANTIC REPOSITORY SEARCH" });
  await semanticSearch.fill("Where is project authorization enforced?");
  await repositorySearch.getByLabel(/I explicitly consent to sending this search query/).check();
  await repositorySearch.getByRole("button", { name: "Semantic search" }).click();
  await expect.poll(() => repositorySemanticSearchSeen).toBe(true);
  const semanticCitation = repositorySearch.locator(".nexus-repository-search-result").filter({ hasText: "score 0.920" });
  await expect(semanticCitation).toContainText("src/auth.ts:40");
  await expect(semanticCitation).toContainText("Snapshot snapshot-e2e");

  // Pair a loopback companion, select a real workspace file, and exercise the
  // authenticated local Ollama Agent -> server-side review-only proposal path.
  await page.getByRole("button", { name: "Connect local companion" }).click();
  await expect(page.getByLabel("One-time pairing code")).toBeVisible();
  await page.getByLabel("One-time pairing code").fill("e2e-companion-code");
  const workspaceInventoryResponse = page.waitForResponse((response) =>
    response.url() === "http://127.0.0.1:8765/v1/workspaces/workspace-e2e/files"
      && response.status() === 200,
  );
  await page.getByRole("button", { name: "Pair device" }).click();
  await page.locator("#workspace-select").selectOption("workspace-e2e");
  const inventoryResponse = await workspaceInventoryResponse;
  const inventory = await inventoryResponse.json() as { files?: Array<{ path: string }> };
  expect(inventory.files?.some((file) => file.path === "src/main.ts")).toBe(true);
  const workspaceFile = page.locator('[data-tree-path="src/main.ts"]');
  await expect(workspaceFile).toBeVisible();
  // On narrow layouts the NEXUS pane occupies the active workspace view.
  // Switch to Explorer before selecting a file, then return to NEXUS.
  await page.getByRole("button", { name: "Close NEXUS chat" }).click();
  const explorerTab = page.getByRole("button", { name: "Explorer", exact: true });
  if (await explorerTab.isVisible()) await explorerTab.click();
  await workspaceFile.click();
  const nexusRailButton = page.locator('.activity-rail button[aria-label="Open Agents and NEXUS"]');
  if (await nexusRailButton.isVisible()) await nexusRailButton.click();
  else await page.getByRole("button", { name: "NEXUS", exact: true }).click();
  await expect(page.getByRole("complementary", { name: "NEXUS AI chat panel" })).toBeVisible();
  await page.getByLabel("Attach active file excerpt: src/main.ts").check();

  await page.getByLabel("NEXUS mode", { exact: true }).selectOption("agent");
  await page.getByLabel("Use local Ollama for Agent mode").check();
  await expect(page.getByRole("button", { name: "New local Agent conversation" })).toBeEnabled();
  await page.getByRole("button", { name: "Connect / refresh" }).click();
  await expect(page.getByLabel("Local Agent model")).toHaveValue("qwen2.5-coder:7b");
  await page.getByLabel(/I explicitly consent to sending locally generated diffs/).check();
  await page.getByLabel(/I consent to sending this request/).check();
  await expect(page.getByRole("textbox", { name: "NEXUS message" })).toBeEnabled();
  await page.getByRole("textbox", { name: "NEXUS message" }).fill("Propose a safe update to src/main.ts.");
  await page.getByRole("button", { name: "Send", exact: true }).click();

  const review = page.getByRole("region", { name: "NEXUS patch proposal review" });
  await expect(review).toBeVisible();
  await expect(review).toContainText("Improve main module");
  await expect(review).toContainText("Proposal origin: local Ollama Agent");
  await expect(review).toContainText("pending");
  await expect(review.getByRole("button", { name: "Approve proposal" })).toBeVisible();
  await expect(page.locator(".nexus-local-agent-timeline")).toContainText("review-only proposal tool");
  expect(localAgentCalls).toBe(2);
  expect(cloudAgentRequests).toBe(0);

  // Exercise cloud Agent mode with no manually attached files. The current
  // indexed snapshot is supplied only after a separate repository-context consent.
  await page.getByLabel("Use local Ollama for Agent mode").uncheck();
  await page.getByLabel("Attach active file excerpt: src/main.ts").uncheck();
  await repositorySearch.getByLabel(/I explicitly consent to sending this project's indexed source chunks/).check();
  await page.getByLabel(/I consent to sending this request/).check();
  await page.getByRole("textbox", { name: "NEXUS message" }).fill("Inspect the project authorization boundary using the repository index.");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await expect(page.getByText(/I searched the current indexed project and found the tenant authorization boundary/)).toBeVisible();
  await expect.poll(() => indexedAgentRequestSeen).toBe(true);
  expect(cloudAgentRequests).toBe(1);

  // Parent-run MCP access is an explicit, conversation-scoped owner grant.
  await page.getByRole("button", { name: "MCP Tools" }).click();
  const mcpDialog = page.getByRole("dialog", { name: "Governed MCP tools" });
  await expect(mcpDialog).toBeVisible();
  await mcpDialog.getByRole("button", { name: /Grant read-only access/ }).click();
  await expect(mcpDialog.getByText(/Granted · 0\/100 calls/)).toBeVisible();
  await mcpDialog.getByRole("button", { name: "Revoke" }).click();
  await expect(mcpDialog.getByRole("button", { name: /Grant read-only access/ })).toBeVisible();
  await mcpDialog.getByRole("button", { name: "Close MCP tools" }).click();

  // Exercise the cloud-planned task approval boundary and the separately
  // consented, server-profile-selected execution dispatch.
  await page.getByLabel("NEXUS mode", { exact: true }).selectOption("ask");
  await expect(page.getByLabel("NEXUS model", { exact: true })).toHaveValue("cloud-e2e");
  await page.getByLabel(/I consent to sending this request/).check();
  // Re-select the file excerpt for this separate planning request. The earlier
  // Agent request consumed its own consent; context must never carry over silently.
  await page.getByLabel("Attach active file excerpt: src/main.ts").check();
  await page.getByRole("textbox", { name: "NEXUS message" }).fill("Run the project tests and verify the result.");
  await page.getByRole("button", { name: "Plan task" }).click();
  const taskPlan = page.getByRole("region", { name: "NEXUS task plan" });
  await expect(taskPlan).toBeVisible();
  await expect(taskPlan).toContainText("awaiting approval");
  await expect(taskPlan).toContainText("Run the project tests");
  await taskPlan.getByRole("button", { name: "Approve plan" }).click();
  await expect.poll(() => taskApprovalRequestSeen, { message: `Approval endpoint request was not intercepted. Observed task requests: ${taskRequestsObserved.join(" | ") || "(none)"}` }).toBe(true);
  await expect(taskPlan.getByText("approved", { exact: true })).toHaveText("approved");
  await expect(page.locator(".nexus-execution-controls")).toContainText("local files are visible to the paired companion");
  const uploadConsent = page.getByLabel("I explicitly authorize uploading a filtered snapshot of this selected workspace to ODEI for this task.");
  const executionConsent = page.getByLabel("I explicitly authorize running the selected server-approved command profile against that snapshot in an isolated sandbox.");
  const runStep = taskPlan.getByRole("button", { name: "Run next ready plan step" });
  await expect(runStep).toBeDisabled();
  await uploadConsent.check();
  await executionConsent.check();
  await expect(runStep).toBeEnabled();
  await runStep.click();
  const executionResult = page.locator(".nexus-execution-result");
  await expect(executionResult).toContainText("QUEUED");
  await expect(executionResult).toContainText("python-tests");
  expect(executionRequestBody).not.toBeNull();
  expect(executionRequestBody?.plan_step_id).toBe("verify_tests");
  expect(executionRequestBody?.expected_task_version).toBe(1);
  expect(executionRequestBody?.workspace_upload_consent).toBe(true);
  expect(executionRequestBody?.execution_consent).toBe(true);
  expect(executionRequestBody?.repository_publish_consent).toBe(false);
  expect(typeof executionRequestBody?.snapshot_zip_base64).toBe("string");
  expect(executionRequestBody?.profile_id).toBeUndefined();
  expect(executionRequestBody?.expected_task_version).toBe(1);
  expect(executionRequestBody?.workspace_upload_consent).toBe(true);
  expect(executionRequestBody?.execution_consent).toBe(true);
  expect(executionRequestBody?.repository_publish_consent).toBe(false);

  // Advance the deterministic worker fixture only after the queued dispatch
  // has been asserted. The panel must retrieve terminal artifacts/diagnostics,
  // refresh the durable task, and render its artifact-backed final report.
  workerCompletionEnabled = true;
  console.log("NEXUS_E2E_WORKER_COMPLETION_ENABLED");
  const verificationReport = page.getByRole("region", { name: "Durable task final report" });
  await expect(verificationReport).toContainText("review ready", { timeout: 15_000 });
  await expect(verificationReport).toContainText("All configured verification criteria passed.");
  await expect(verificationReport).toContainText("All project tests pass.");
  await expect(page.locator(".nexus-execution-result")).toContainText("COMPLETED");
  await expect(page.locator(".nexus-execution-result")).toContainText("1 passed; all tests passed");
  await expect(page.getByRole("region", { name: "Execution diagnostics" })).toContainText("All project tests passed.");
  expect(artifactsRequestSeen, "terminal artifacts must be retrieved").toBe(true);
  expect(diagnosticsRequestSeen, "terminal diagnostics must be retrieved").toBe(true);
  expect(taskReconciliationRequestSeen, "durable task detail must be reconciled").toBe(true);

  // ODID identity must remain distinct from the companion token after NEXUS
  // is hidden. The Studio shell's MAD console must use the ODID bearer.
  await page.getByRole("button", { name: "Open ODEI Studio Window" }).click();
  await page.getByRole("button", { name: "Show apps" }).click();
  await page.getByRole("button", { name: /MAD/ }).click();
  await expect(page.getByText("Operational health")).toBeVisible();
  await expect.poll(() => madMetricsRequestSeen).toBe(true);
  await expect.poll(() => madIncidentsRequestSeen).toBe(true);

  // MAC provider operations must receive the ODID bearer, never the local
  // companion pairing token held by the workspace connector.
  await page.getByRole("button", { name: "Close MAD Console" }).click();
  await page.getByRole("button", { name: "Open ODEI Studio Window" }).click();
  await page.getByRole("button", { name: "Show apps" }).click();
  const macApps = page.getByRole("dialog", { name: "Apps" });
  await macApps.getByRole("button", { name: /MAC/ }).click();
  const macDialog = page.getByRole("dialog", { name: "MAC PLATFORM CONSOLE" });
  await expect(macDialog).toBeVisible();
  await macDialog.getByLabel("Organization ID").fill("org-e2e");
  await macDialog.getByRole("button", { name: "Refresh connections" }).click();
  await expect.poll(() => macConnectionsRequestSeen).toBe(true);
});
