import { expect, test } from "@playwright/test";

const companion = "http://127.0.0.1:8765";

test("hosted IDE pairs only after explicit companion check and scopes workspace selection to granted access", async ({ page }) => {
  const calls: Array<{ method: string; path: string; authorization: string | null; body: string | null }> = [];
  await page.route(`${companion}/**`, async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    calls.push({
      method: request.method(),
      path: url.pathname,
      authorization: request.headers().authorization ?? null,
      body: request.postData(),
    });

    if (url.pathname === "/health" && request.method() === "GET") {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ status: "ok" }) });
      return;
    }
    if (url.pathname === "/v1/pair" && request.method() === "POST") {
      expect(JSON.parse(request.postData() ?? "{}")).toEqual({ code: "ODEI-PAIR-123" });
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          access_token: "mock-companion-session",
          token_type: "Bearer",
          expires_in: 900,
          permissions: ["workspace:read"],
        }),
      });
      return;
    }
    if (url.pathname === "/v1/workspaces" && request.method() === "GET") {
      expect(request.headers().authorization).toBe("Bearer mock-companion-session");
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          workspaces: [{ workspace_id: "workspace-allowed", name: "Selected project", access: "read-only" }],
        }),
      });
      return;
    }
    if (url.pathname === "/v1/workspaces/workspace-allowed/files" && request.method() === "GET") {
      expect(request.headers().authorization).toBe("Bearer mock-companion-session");
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ files: [{ path: "README.md", size: 24 }] }),
      });
      return;
    }
    if (url.pathname === "/v1/session/revoke" && request.method() === "POST") {
      expect(request.headers().authorization).toBe("Bearer mock-companion-session");
      await route.fulfill({ status: 204, body: "" });
      return;
    }
    await route.fulfill({ status: 404, contentType: "application/json", body: JSON.stringify({ detail: "Unexpected companion request" }) });
  });

  await page.goto("/?window=ide");
  await expect(page.locator(".connection-status")).toContainText("Not connected (optional)");
  await expect(page.getByRole("button", { name: "Check local companion" })).toBeVisible();
  await page.getByRole("button", { name: "Check local companion" }).click();

  await expect(page.getByLabel("One-time pairing code")).toBeVisible();
  await page.getByLabel("One-time pairing code").fill("ODEI-PAIR-123");
  await page.getByRole("button", { name: "Pair device" }).click();

  await expect(page.locator(".connection-status")).toContainText("Paired. Select a folder that you explicitly chose in the companion.");
  const workspace = page.locator("#workspace-select");
  await expect(workspace).toContainText("Selected project");
  await workspace.selectOption("workspace-allowed");
  await expect(page.getByRole("tree", { name: "Workspace files" })).toContainText("README.md");
  await expect(page.locator(".statusbar")).toContainText("Companion connected");

  expect(calls.map(({ method, path }) => [method, path])).toEqual([
    ["GET", "/health"],
    ["POST", "/v1/pair"],
    ["GET", "/v1/workspaces"],
    ["GET", "/v1/workspaces/workspace-allowed/files"],
  ]);
  expect(calls.filter((call) => call.path !== "/health").every((call) =>
    call.path === "/v1/pair" ? call.authorization === null : call.authorization === "Bearer mock-companion-session",
  )).toBe(true);
  expect(calls.every((call) => call.path !== "/v1/apply-patch")).toBe(true);
});

test("invalid companion permission contracts fail closed before exposing a workspace", async ({ page }) => {
  let workspaceRequests = 0;
  await page.route(`${companion}/health`, (route) => route.fulfill({
    status: 200,
    contentType: "application/json",
    body: JSON.stringify({ status: "ok" }),
  }));
  await page.route(`${companion}/v1/pair`, (route) => route.fulfill({
    status: 200,
    contentType: "application/json",
    body: JSON.stringify({
      access_token: "overprivileged-session",
      token_type: "Bearer",
      expires_in: 900,
      permissions: ["workspace:read", "shell:execute"],
    }),
  }));
  await page.route(`${companion}/v1/workspaces`, (route) => {
    workspaceRequests += 1;
    return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ workspaces: [] }) });
  });

  await page.goto("/?window=ide");
  await page.getByRole("button", { name: "Check local companion" }).click();
  await page.getByLabel("One-time pairing code").fill("ODEI-PAIR-123");
  await page.getByRole("button", { name: "Pair device" }).click();

  await expect(page.getByRole("status").getByText("Companion returned an invalid pairing permission contract.")).toBeVisible();
  await expect(page.locator("#workspace-select")).toHaveCount(0);
  expect(workspaceRequests).toBe(0);
});

test("failed workspace discovery revokes the just-issued companion session", async ({ page }) => {
  let revokeRequests = 0;
  await page.route(`${companion}/health`, (route) => route.fulfill({
    status: 200,
    contentType: "application/json",
    body: JSON.stringify({ status: "ok" }),
  }));
  await page.route(`${companion}/v1/pair`, (route) => route.fulfill({
    status: 200,
    contentType: "application/json",
    body: JSON.stringify({
      access_token: "short-lived-session",
      token_type: "Bearer",
      expires_in: 300,
      permissions: ["workspace:read"],
    }),
  }));
  await page.route(`${companion}/v1/workspaces`, (route) => route.fulfill({
    status: 503,
    contentType: "application/json",
    body: JSON.stringify({ detail: "Workspace discovery temporarily unavailable" }),
  }));
  await page.route(`${companion}/v1/session/revoke`, (route) => {
    revokeRequests += 1;
    expect(route.request().headers().authorization).toBe("Bearer short-lived-session");
    return route.fulfill({ status: 204, body: "" });
  });

  await page.goto("/?window=ide");
  await page.getByRole("button", { name: "Check local companion" }).click();
  await page.getByLabel("One-time pairing code").fill("ODEI-PAIR-123");
  await page.getByRole("button", { name: "Pair device" }).click();

  await expect(page.getByRole("status").getByText("Workspace discovery temporarily unavailable")).toBeVisible();
  await expect(page.locator("#workspace-select")).toHaveCount(0);
  expect(revokeRequests).toBe(1);
});


test("explicitly denied Local Network Access prevents every companion loopback request", async ({ page }) => {
  const requests: string[] = [];
  await page.addInitScript(() => {
    Object.defineProperty(navigator, "permissions", {
      configurable: true,
      value: {
        query: async () => ({
          state: "denied",
          onchange: null,
          addEventListener() {},
          removeEventListener() {},
          dispatchEvent() { return true; },
        }),
      },
    });
  });
  await page.route(`${companion}/**`, async (route) => {
    requests.push(new URL(route.request().url()).pathname);
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ status: "ok" }) });
  });

  await page.goto("/?window=ide");
  await page.getByRole("button", { name: "Check local companion" }).click();

  await expect(page.getByRole("status").getByText(/Loopback access is blocked/)).toBeVisible();
  expect(requests).toEqual([]);
});
