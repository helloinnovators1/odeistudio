import { expect, test } from "@playwright/test";

const issuer = "https://identity.example.test";
const api = "https://api.example.test";

test("ODID PKCE browser journey authenticates and loads tenant-scoped projects", async ({ page }) => {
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
      contentType: "application/json",
      body: JSON.stringify({ conversations: [], proposals: [], limit: 100 }),
    });
  });

  await page.route(`${api}/api/v1/organizations/org-e2e/projects/project-e2e/repository-index/search**`, async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer e2e-access-token");
    await route.fulfill({
      status: 200,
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
});

test("ODID provider-denied callback clears PKCE state and returns a safe error", async ({ page }) => {
  let authorizationRequests = 0;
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
    authorizationRequests += 1;
    const authorization = new URL(route.request().url());
    const state = authorization.searchParams.get("state");
    expect(state).toBeTruthy();
    const callback = new URL("http://127.0.0.1:3004/auth/callback");
    callback.searchParams.set("error", "access_denied");
    callback.searchParams.set("state", state!);
    await route.fulfill({
      status: 200,
      contentType: "text/html",
      body: `<!doctype html><html><body><script>window.location.replace(${JSON.stringify(callback.toString())})</script></body></html>`,
    });
  });

  await page.goto("/");
  await page.getByRole("button", { name: "New Chat" }).first().click();
  await page.getByRole("button", { name: "Sign in with ODID" }).click();

  await expect(page.getByRole("alert")).toContainText("ODID authorization was not completed.");
  await expect(page).toHaveURL(/\/auth\/callback$/);
  await expect(page.getByRole("button", { name: "Sign in with ODID" })).toBeEnabled();
  // The callback handler removes the one-time transaction before handling
  // provider errors; retrying must begin a fresh authorization transaction.
  await page.getByRole("button", { name: "Sign in with ODID" }).click();
  await expect.poll(() => authorizationRequests).toBe(2);
  await expect(page.getByRole("alert")).toContainText("ODID authorization was not completed.");
});

test("ODID callback state mismatch is rejected in the browser before token exchange", async ({ page }) => {
  let tokenRequests = 0;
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
    const callback = new URL("http://127.0.0.1:3004/auth/callback");
    callback.searchParams.set("code", "attacker-supplied-code");
    callback.searchParams.set("state", "attacker-controlled-state");
    await route.fulfill({
      status: 200,
      contentType: "text/html",
      body: `<!doctype html><html><body><script>window.location.replace(${JSON.stringify(callback.toString())})</script></body></html>`,
    });
  });
  await page.route(`${issuer}/token`, async (route) => {
    tokenRequests += 1;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ access_token: "unexpected", token_type: "Bearer", expires_in: 300 }),
    });
  });

  await page.goto("/");
  await page.getByRole("button", { name: "New Chat" }).first().click();
  await page.getByRole("button", { name: "Sign in with ODID" }).click();

  await expect(page.getByRole("alert")).toContainText("ODID login state is invalid or expired.");
  await expect(page).toHaveURL(/\/auth\/callback$/);
  expect(tokenRequests).toBe(0);
});

