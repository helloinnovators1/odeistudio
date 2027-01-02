import { expect, test } from "@playwright/test";

const issuer = "https://identity.example.test";
const api = "https://api.example.test";
const timestamp = "2027-01-02T00:00:00Z";

test("authenticated NEXUS conversation can be created, streamed, reloaded and deleted", async ({ page }) => {
  let savedMessages: Array<{
    message_id: string;
    role: "user" | "assistant";
    content: string;
    mode: "ask";
    created_at: string;
  }> = [];
  let conversationCreated = false;
  let conversationDeleted = false;
  let streamRequested = false;
  let streamFulfilled = false;
  let streamResponseStatus = 0;
  let streamResponseContentType = "";
  let streamResponseBody = "";
  let streamRequestAuthorization = "";
  let streamRequestAccept = "";
  let streamRequestContentType = "";
  let streamRequestPayload: Record<string, unknown> | null = null;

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

  await page.route(`${api}/api/v1/organizations/org-conversation-e2e/projects/project-conversation-e2e/nexus/conversations**`, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer conversation-e2e-access-token");
    const request = route.request();
    const method = request.method();
    const url = new URL(request.url());
    const basePath = "/api/v1/organizations/org-conversation-e2e/projects/project-conversation-e2e/nexus/conversations";

    if (method === "POST" && url.pathname === basePath) {
      expect(JSON.parse(request.postData() ?? "{}")).toEqual({ title: "Explain the project architecture" });
      conversationCreated = true;
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          conversation_id: "conversation-e2e",
          organization_id: "org-conversation-e2e",
          project_id: "project-conversation-e2e",
          title: "Explain the project architecture",
          messages: [],
          version: 1,
          created_at: timestamp,
          updated_at: timestamp,
        }),
      });
      return;
    }

    if (method === "GET" && url.pathname === basePath) {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          conversations: conversationCreated && !conversationDeleted ? [{
            conversation_id: "conversation-e2e",
            title: "Explain the project architecture",
            version: 2,
            message_count: savedMessages.length,
            updated_at: timestamp,
          }] : [],
          limit: 30,
        }),
      });
      return;
    }

    if (method === "GET" && url.pathname === `${basePath}/conversation-e2e`) {
      expect(conversationCreated).toBe(true);
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          conversation_id: "conversation-e2e",
          organization_id: "org-conversation-e2e",
          project_id: "project-conversation-e2e",
          title: "Explain the project architecture",
          messages: savedMessages,
          version: 2,
          created_at: timestamp,
          updated_at: timestamp,
        }),
      });
      return;
    }

    if (method === "DELETE" && url.pathname === `${basePath}/conversation-e2e`) {
      conversationDeleted = true;
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ conversation_id: "conversation-e2e", deleted: true }),
      });
      return;
    }

    await route.fulfill({ status: 404, contentType: "application/json", body: JSON.stringify({ detail: "Unexpected conversation request" }) });
  });

  await page.route(`${api}/api/v1/organizations/org-conversation-e2e/projects/project-conversation-e2e/nexus/chat/stream`, async (route) => {
    streamRequested = true;
    const request = route.request();
    const headers = request.headers();
    streamRequestAuthorization = headers.authorization ?? "";
    streamRequestAccept = headers.accept ?? "";
    streamRequestContentType = headers["content-type"] ?? "";
    streamRequestPayload = JSON.parse(request.postData() ?? "{}");
    savedMessages = [
      {
        message_id: "message-user-e2e",
        role: "user",
        content: "Explain the project architecture",
        mode: "ask",
        created_at: timestamp,
      },
      {
        message_id: "message-assistant-e2e",
        role: "assistant",
        content: "The project is organized into a web client, API and governed worker.",
        mode: "ask",
        created_at: timestamp,
      },
    ];
    await route.fulfill({
      status: 200,
      headers: { "Content-Type": "text/event-stream; charset=utf-8", "Cache-Control": "no-store" },
      body: [
        'event: delta\ndata: {"delta":"The project is organized into a web client, "}\n\n',
        'event: delta\ndata: {"delta":"API and governed worker."}\n\n',
        'event: done\ndata: {"model":"e2e-model","conversation_id":"conversation-e2e","conversation_persisted":true,"read_only":true,"tools_executed":0}\n\n',
      ].join(""),
    });
    streamFulfilled = true;
  });

  page.on("response", async (response) => {
    if (response.url().endsWith("/nexus/chat/stream")) {
      streamResponseStatus = response.status();
      streamResponseContentType = response.headers()["content-type"] ?? "";
      streamResponseBody = await response.text();
    }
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
  await composer.fill("Explain the project architecture");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await expect.poll(() => streamRequested, { message: "NEXUS chat/stream request was not issued" }).toBe(true);
  await expect.poll(() => streamFulfilled, { message: "NEXUS chat/stream fixture did not finish fulfilling the response" }).toBe(true);
  await expect.poll(() => streamResponseStatus, { message: "Browser did not receive the NEXUS stream response" }).toBe(200);
  expect(streamResponseContentType).toContain("text/event-stream");
  await expect.poll(() => streamResponseBody.length, { message: "NEXUS stream response body was empty" }).toBeGreaterThan(0);

  expect(streamRequestAuthorization).toBe("Bearer conversation-e2e-access-token");
  expect(streamRequestAccept).toBe("text/event-stream");
  expect(streamRequestContentType).toContain("application/json");
  expect(streamRequestPayload).toMatchObject({
    conversation_id: "conversation-e2e",
    cloud_model_consent: true,
    mode: "ask",
    messages: [{ role: "user", content: "Explain the project architecture" }],
  });
  console.log("NEXUS conversation browser diagnostics", {
    streamRequestPayload,
    streamResponseBody,
    errorsAfterDelay: await page.locator(".nexus-error").allTextContents(),
    alerts: await page.getByRole("alert").allTextContents(),
    errors: await page.locator(".nexus-error").allTextContents(),
    transcript: await page.locator(".nexus-transcript").innerText(),
  });
  await expect(page.locator(".nexus-message-assistant")).toContainText("The project is organized into a web client, API and governed worker.");
  await expect(page.locator("#nexus-conversation-id")).toContainText("Explain the project architecture");
  expect(conversationCreated).toBe(true);

  await page.getByRole("button", { name: "New", exact: true }).click();
  await page.locator("#nexus-conversation-id").selectOption("conversation-e2e");
  await expect(page.locator(".nexus-message-user")).toContainText("Explain the project architecture");
  await expect(page.locator(".nexus-message-assistant")).toContainText("The project is organized into a web client, API and governed worker.");

  page.once("dialog", (dialog) => dialog.accept());
  await page.getByRole("button", { name: "Delete", exact: true }).click();
  await expect(page.locator("#nexus-conversation-id")).toHaveValue("");
  await expect(page.locator(".nexus-message-user")).toHaveCount(0);
  expect(conversationDeleted).toBe(true);
});
