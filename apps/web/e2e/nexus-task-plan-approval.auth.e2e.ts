import { expect, test } from "@playwright/test";

const issuer = "https://identity.example.test";
const api = "https://api.example.test";
const timestamp = "2027-01-02T00:00:00Z";

test("authenticated NEXUS task plan can be created and owner-approved without executing", async ({ page }) => {
  let taskCreated = false;
  let taskApproved = false;
  let executionDispatches = 0;
  let taskRequestAuthorization = "";
  let createPayload: Record<string, unknown> | null = null;
  let approvePayload: Record<string, unknown> | null = null;
  let taskRecord = {
    task_id: "task-e2e",
    organization_id: "org-conversation-e2e",
    project_id: "project-conversation-e2e",
    owner_id: "conversation-e2e-user",
    goal: "Improve the NEXUS composer layout",
    status: "awaiting_approval",
    plan: "1. Inspect responsive composer constraints.\\n2. Implement and verify the layout changes.",
    version: 1,
    created_at: timestamp,
    updated_at: timestamp,
  };

  await page.route(`${issuer}/.well-known/openid-configuration`, (route) => route.fulfill({
    status: 200,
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
    const state = authorization.searchParams.get("state");
    expect(state).toBeTruthy();
    const callback = new URL("http://127.0.0.1:3004/auth/callback");
    callback.searchParams.set("code", "conversation-e2e-code");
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
    expect(body.get("code")).toBe("conversation-e2e-code");
    expect(body.get("code_verifier")).toMatch(/^[A-Za-z0-9_-]{43,128}$/);
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        access_token: "conversation-e2e-access-token",
        token_type: "Bearer",
        expires_in: 3600,
        scope: "studio.read projects.read",
      }),
    });
  });

  await page.route(`${api}/api/v1/organizations`, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer conversation-e2e-access-token");
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        organizations: [{ organization_id: "org-conversation-e2e", role: "owner" }],
        limit: 100,
      }),
    });
  });

  await page.route(`${api}/api/v1/organizations/org-conversation-e2e/projects`, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer conversation-e2e-access-token");
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        projects: [{
          project_id: "project-conversation-e2e",
          organization_id: "org-conversation-e2e",
          name: "Conversation Lifecycle Project",
          description: "Isolated browser acceptance fixture",
          status: "active",
          owner: { issuer, subject: "conversation-e2e-user" },
          created_at: timestamp,
          updated_at: timestamp,
        }],
        limit: 100,
      }),
    });
  });

  // Catch-all project fixture keeps unrelated read-only panels deterministic.
  await page.route(`${api}/api/v1/organizations/org-conversation-e2e/projects/project-conversation-e2e/**`, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer conversation-e2e-access-token");
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ conversations: [], proposals: [], limit: 30, can_decide: false }),
    });
  });

  await page.route(`${api}/api/v1/organizations/org-conversation-e2e/projects/project-conversation-e2e/executions**`, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer conversation-e2e-access-token");
    if (route.request().method() === "POST") executionDispatches += 1;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ runs: [], has_more: false, next_cursor: null }),
    });
  });

  await page.route(`${api}/api/v1/organizations/org-conversation-e2e/projects/project-conversation-e2e/nexus/models`, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer conversation-e2e-access-token");
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ models: [], default_model_id: null }),
    });
  });

  await page.route(`${api}/api/v1/organizations/org-conversation-e2e/projects/project-conversation-e2e/nexus/patch-proposals**`, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer conversation-e2e-access-token");
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ proposals: [], limit: 30, can_decide: false }),
    });
  });

  await page.route(`${api}/api/v1/organizations/org-conversation-e2e/projects/project-conversation-e2e/tasks**`, async (route) => {
    const request = route.request();
    taskRequestAuthorization = request.headers().authorization ?? "";
    const url = new URL(request.url());
    const basePath = "/api/v1/organizations/org-conversation-e2e/projects/project-conversation-e2e/tasks";
    if (request.method() === "POST" && url.pathname === basePath) {
      createPayload = JSON.parse(request.postData() ?? "{}");
      expect(createPayload).toMatchObject({
        task: "Improve the NEXUS composer layout",
        project_context: "",
        cloud_model_consent: true,
      });
      taskCreated = true;
      taskRecord = { ...taskRecord, goal: String(createPayload.task) };
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(taskRecord) });
      return;
    }
    if (request.method() === "POST" && url.pathname === basePath + "/task-e2e/approve") {
      expect(taskCreated).toBe(true);
      approvePayload = JSON.parse(request.postData() ?? "{}");
      expect(approvePayload).toEqual({ expected_version: 1 });
      taskApproved = true;
      taskRecord = { ...taskRecord, status: "approved", version: 2, updated_at: timestamp };
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(taskRecord) });
      return;
    }
    await route.fulfill({ status: 404, contentType: "application/json", body: JSON.stringify({ detail: "Unexpected task request" }) });
  });

  await page.goto("/");
  await page.getByRole("button", { name: "New Chat" }).first().click();
  await expect(page.getByRole("button", { name: "Sign in with ODID" })).toBeEnabled();
  await page.getByRole("button", { name: "Sign in with ODID" }).click();

  await expect(page.getByText(/Signed in · access and optional refresh tokens held in memory/)).toBeVisible();
  const organization = page.locator("#nexus-org-id");
  await expect(organization).toContainText("org-conversation-e2e · owner");
  await organization.selectOption("org-conversation-e2e");
  await page.getByRole("button", { name: "Load projects" }).click();

  const project = page.locator("#nexus-project-id");
  await expect(project).toContainText("Conversation Lifecycle Project");
  await project.selectOption("project-conversation-e2e");
  await expect(page.getByText("Project: Conversation Lifecycle Project")).toBeVisible();

  const consent = page.getByRole("checkbox", { name: /I consent to sending this request/ });
  await expect(consent).toBeVisible();
  await consent.check();
  const composer = page.getByRole("textbox", { name: "NEXUS message" });
  await composer.fill("Improve the NEXUS composer layout");
  await page.getByRole("button", { name: "Plan task", exact: true }).click();

  const plan = page.locator(".nexus-task-plan");
  await expect(plan).toBeVisible();
  await expect(plan).toContainText("Improve the NEXUS composer layout");
  await expect(plan).toContainText("Inspect responsive composer constraints");
  expect(taskCreated).toBe(true);
  expect(taskRequestAuthorization).toBe("Bearer conversation-e2e-access-token");
  expect(createPayload).toMatchObject({
    task: "Improve the NEXUS composer layout",
    project_context: "",
    cloud_model_consent: true,
  });

  await plan.getByRole("button", { name: "Approve plan" }).click();
  await expect(plan.locator(".nexus-task-heading span")).toHaveText("approved");
  await expect(page.getByText("Project owner approval recorded. You may now select a local workspace snapshot and explicitly authorize isolated execution.")).toBeVisible();
  expect(taskApproved).toBe(true);
  expect(approvePayload).toEqual({ expected_version: 1 });
  expect(executionDispatches).toBe(0);
});
