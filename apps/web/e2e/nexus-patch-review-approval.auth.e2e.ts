import { expect, test } from "@playwright/test";

const issuer = "https://identity.example.test";
const api = "https://api.example.test";
const timestamp = "2027-01-02T00:00:00Z";
const basePath = "/api/v1/organizations/org-patch-e2e/projects/project-patch-e2e/nexus/patch-proposals";

type Decision = "pending" | "approved" | "rejected";
const decisions: Record<string, Decision> = {
  "proposal-approve-e2e": "pending",
  "proposal-reject-e2e": "pending",
};
const versions: Record<string, number> = {
  "proposal-approve-e2e": 1,
  "proposal-reject-e2e": 1,
};

function summary(proposalId: string) {
  return {
    proposal_id: proposalId,
    title: proposalId === "proposal-approve-e2e" ? "Improve composer spacing" : "Adjust workspace navigation",
    status: decisions[proposalId],
    version: versions[proposalId],
    file_count: 1,
    created_at: timestamp,
    updated_at: timestamp,
  };
}

function detail(proposalId: string) {
  return {
    ...summary(proposalId),
    files: [{
      path: proposalId === "proposal-approve-e2e" ? "apps/web/src/composer.css" : "apps/web/src/navigation.css",
      operation: "update",
      base_sha256: "a".repeat(64),
      result_sha256: "b".repeat(64),
      content: ".nexus-composer { gap: 12px; }",
      unified_diff: "--- a/apps/web/src/composer.css\n+++ b/apps/web/src/composer.css\n@@ -1 +1 @@\n-gap: 8px;\n+gap: 12px;",
    }],
    can_decide: true,
    application_enabled: false,
  };
}

test("authenticated project owner can review, approve and reject patch proposals without local writes", async ({ page }) => {
  let decisionRequests = 0;
  let applyCapabilityRequests = 0;
  let companionRequests = 0;
  const authorizationHeaders: string[] = [];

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
    callback.searchParams.set("code", "patch-review-e2e-code");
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
    expect(body.get("code")).toBe("patch-review-e2e-code");
    expect(body.get("code_verifier")).toMatch(/^[A-Za-z0-9_-]{43,128}$/);
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        access_token: "patch-review-e2e-access-token",
        token_type: "Bearer",
        expires_in: 3600,
        scope: "studio.read projects.read",
      }),
    });
  });

  await page.route(`${api}/api/v1/organizations`, async (route) => {
    authorizationHeaders.push(route.request().headers().authorization ?? "");
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        organizations: [{ organization_id: "org-patch-e2e", role: "owner" }],
        limit: 100,
      }),
    });
  });

  await page.route(`${api}/api/v1/organizations/org-patch-e2e/projects`, async (route) => {
    authorizationHeaders.push(route.request().headers().authorization ?? "");
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        projects: [{
          project_id: "project-patch-e2e",
          organization_id: "org-patch-e2e",
          name: "Patch Review Project",
          description: "Isolated authenticated patch review fixture",
          status: "active",
          owner: { issuer, subject: "patch-review-e2e-user" },
          created_at: timestamp,
          updated_at: timestamp,
        }],
        limit: 100,
      }),
    });
  });

  // Deterministic responses for unrelated project-scoped panels.
  await page.route(`${api}/api/v1/organizations/org-patch-e2e/projects/project-patch-e2e/**`, async (route) => {
    authorizationHeaders.push(route.request().headers().authorization ?? "");
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ conversations: [], runs: [], profiles: [], models: [], limit: 30, has_more: false, next_cursor: null }),
    });
  });

  await page.route(`${api}${basePath}**`, async (route) => {
    const request = route.request();
    authorizationHeaders.push(request.headers().authorization ?? "");
    const path = new URL(request.url()).pathname;
    if (request.method() === "GET" && path === basePath) {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          proposals: [summary("proposal-approve-e2e"), summary("proposal-reject-e2e")],
          limit: 30,
          can_decide: true,
        }),
      });
      return;
    }

    const detailId = Object.keys(decisions).find((proposalId) => path === `${basePath}/${proposalId}`);
    if (request.method() === "GET" && detailId) {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(detail(detailId)) });
      return;
    }

    const decisionMatch = path.match(new RegExp(`^${basePath}/(proposal-approve-e2e|proposal-reject-e2e)/(approve|reject)$`));
    if (request.method() === "POST" && decisionMatch) {
      const [, proposalId, decision] = decisionMatch;
      const payload = JSON.parse(request.postData() ?? "{}");
      expect(payload).toEqual({ expected_version: 1 });
      expect(decisions[proposalId]).toBe("pending");
      decisions[proposalId] = decision === "approve" ? "approved" : "rejected";
      versions[proposalId] = 2;
      decisionRequests += 1;
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ ...summary(proposalId), decision_recorded: true, application_enabled: false }),
      });
      return;
    }

    if (path.endsWith("/apply-capability")) {
      applyCapabilityRequests += 1;
      await route.fulfill({ status: 403, contentType: "application/json", body: JSON.stringify({ detail: "Local apply is not part of this review journey" }) });
      return;
    }

    await route.fulfill({ status: 404, contentType: "application/json", body: JSON.stringify({ detail: "Unexpected patch proposal request" }) });
  });

  await page.route("http://127.0.0.1:8765/**", async (route) => {
    companionRequests += 1;
    await route.abort();
  });

  await page.goto("/");
  await page.getByRole("button", { name: "New Chat" }).first().click();
  await expect(page.getByRole("button", { name: "Sign in with ODID" })).toBeEnabled();
  await page.getByRole("button", { name: "Sign in with ODID" }).click();

  await expect(page.getByText(/Signed in · access and optional refresh tokens held in memory/)).toBeVisible();
  const organization = page.locator("#nexus-org-id");
  await expect(organization).toContainText("org-patch-e2e · owner");
  await organization.selectOption("org-patch-e2e");
  await page.getByRole("button", { name: "Load projects" }).click();

  const project = page.locator("#nexus-project-id");
  await expect(project).toContainText("Patch Review Project");
  await project.selectOption("project-patch-e2e");
  await expect(page.getByText("Project: Patch Review Project")).toBeVisible();

  const proposals = page.getByLabel("PATCH PROPOSALS");
  await expect(proposals).toBeVisible();
  await expect(proposals.locator("option")).toHaveCount(3);
  await proposals.selectOption("proposal-approve-e2e");

  const review = page.getByRole("region", { name: "NEXUS patch proposal review" });
  await expect(review).toBeVisible();
  await expect(review).toContainText("Improve composer spacing");
  await expect(review).toContainText("apps/web/src/composer.css");
  await expect(review).toContainText("gap: 12px");
  await expect(review).toContainText("Proposal ID: proposal-approve-e2e · Version 1");

  await review.getByRole("button", { name: "Approve proposal" }).click();
  await expect(review.locator(".nexus-task-heading span")).toHaveText("approved");
  await expect(page.getByText("Project owner approval recorded. The local file remains unchanged until you explicitly apply the approved change.")).toBeVisible();
  await expect(review).toContainText("Proposal ID: proposal-approve-e2e · Version 2");
  await expect(review).toContainText("Pair the local companion and select the target workspace before applying this approved change.");
  await expect(review.getByRole("button", { name: /Apply all/ })).toHaveCount(0);

  await proposals.selectOption("proposal-reject-e2e");
  await expect(review).toContainText("Adjust workspace navigation");
  await expect(review).toContainText("apps/web/src/navigation.css");
  await review.getByRole("button", { name: "Reject", exact: true }).click();
  await expect(review.locator(".nexus-task-heading span")).toHaveText("rejected");
  await expect(page.getByText("Patch proposal rejected. The local file is unchanged.")).toBeVisible();
  await expect(review).toContainText("Proposal ID: proposal-reject-e2e · Version 2");

  expect(decisionRequests).toBe(2);
  expect(applyCapabilityRequests).toBe(0);
  expect(companionRequests).toBe(0);
  expect(authorizationHeaders.length).toBeGreaterThan(0);
  expect(authorizationHeaders.every((header) => header === "Bearer patch-review-e2e-access-token")).toBe(true);
});
