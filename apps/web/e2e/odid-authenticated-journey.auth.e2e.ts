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
      models: [{ id: "cloud-e2e", label: "Cloud E2E", provider: "test", model: "cloud-e2e", is_default: true }],
    }) });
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

  await page.addInitScript(() => {
    const originalQuery = navigator.permissions.query.bind(navigator.permissions);
    navigator.permissions.query = ((descriptor: PermissionDescriptor) => {
      if ("name" in descriptor && descriptor.name === "loopback-network") {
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
  const organization = page.locator("#nexus-org-id");
  await expect(organization).toContainText("org-e2e · owner");
  await organization.selectOption("org-e2e");
  await page.getByRole("button", { name: "Load projects" }).click();

  const project = page.locator("#nexus-project-id");
  await expect(project).toContainText("Authenticated E2E Project");
  await project.selectOption("project-e2e");
  await expect(page.getByText("Project: Authenticated E2E Project")).toBeVisible();
  await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();

  // Search through the actual authenticated NEXUS UI and render the full
  // source citation returned by the project-scoped API.
  expect(projectAuthorization).toBe("Bearer e2e-access-token");
  const repositorySearch = page.getByRole("region", { name: "Project repository search" });
  await expect(repositorySearch).toBeVisible();
  await repositorySearch.getByRole("searchbox", { name: "SEARCH PROJECT REPOSITORY" }).fill("needle");
  await repositorySearch.getByRole("button", { name: "Search index" }).click();
  const citation = repositorySearch.locator(".nexus-repository-search-result");
  await expect(citation).toContainText("src/auth.ts:42");
  await expect(citation).toContainText("requireProjectAccess()");
  await expect(citation).toContainText("SHA-256 " + "a".repeat(64));
  await expect(citation).toContainText("Snapshot snapshot-e2e");
  await expect(citation).toContainText("Revision 7");

  // Pair a loopback companion, select a real workspace file, and exercise the
  // authenticated local Ollama Agent -> server-side review-only proposal path.
  await page.getByRole("button", { name: "Connect local companion" }).click();
  await expect(page.getByLabel("One-time pairing code")).toBeVisible();
  await page.getByLabel("One-time pairing code").fill("e2e-companion-code");
  await page.getByRole("button", { name: "Pair device" }).click();
  await page.locator("#workspace-select").selectOption("workspace-e2e");
  const workspaceFile = page.locator('[data-tree-path="src/main.ts"]');
  await expect(workspaceFile).toBeVisible();
  await workspaceFile.click();
  await page.getByLabel("Attach active file excerpt: src/main.ts").check();

  await page.getByRole("combobox", { name: "NEXUS mode" }).selectOption("agent");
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
});
