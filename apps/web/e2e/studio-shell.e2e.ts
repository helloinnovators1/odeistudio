import { expect, test } from "@playwright/test";

test("ODEI Studio is the first screen and opens the workspace", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle("ODEI Studio");
  await expect(page.getByRole("region", { name: "ODEI Studio Window" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "What are we building today?" })).toBeVisible();
  await page.getByRole("button", { name: "Automations" }).click();
  const automations = page.getByRole("dialog", { name: "Automations" });
  await expect(automations).toBeVisible();
  await expect(automations).toContainText("Live scheduling and background execution require the automation service to be configured.");
  await automations.getByLabel("Automation name").fill("Review open pull requests");
  await automations.getByRole("button", { name: "Save automation draft" }).click();
  await expect(page.getByRole("status")).toContainText("Automation draft saved locally; live scheduling is not configured.");
  await automations.getByRole("button").first().click();
  const popupPromise = page.context().waitForEvent("page");
  await page.getByRole("button", { name: "Open IDE in independent window" }).click();
  const ide = await popupPromise;
  await ide.waitForLoadState("domcontentloaded");
  await expect(ide.locator(".ide-titlebar")).toBeVisible();
  const panel = ide.locator('aside[aria-label="NEXUS AI chat panel"]');
  await expect(panel).toBeVisible();
  await expect(panel.getByRole("button", { name: "Exit demo" })).toBeVisible();
  await expect(panel.getByRole("textbox", { name: "NEXUS message" })).toBeVisible();
  await expect(panel).toContainText("LOCAL AI DEMO");
});

test("NEXUS keyboard shortcut opens the chat panel", async ({ page }) => {
  await page.goto("/");
  await page.keyboard.press("Control+i");
  await expect(page.locator('aside[aria-label="NEXUS AI chat panel"]')).toBeVisible();
});

test("the workspace shell has no horizontal overflow at 320px", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 720 });
  await page.goto("/");
  const dimensions = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    document: document.documentElement.scrollWidth,
  }));
  expect(dimensions.document).toBeLessThanOrEqual(dimensions.viewport);
});

test("NEXUS local AI demo remains isolated until a loopback model is connected", async ({ page }) => {
  const apiRequests: string[] = [];
  page.on("request", (request) => {
    const url = new URL(request.url());
    if (url.pathname.includes("/api/") && !["127.0.0.1", "localhost"].includes(url.hostname)) {
      apiRequests.push(request.url());
    }
  });
  await page.goto("/");
  await page.locator(".studio-quick-actions button").nth(1).click();
  const panel = page.getByRole("complementary", { name: "NEXUS AI chat panel" });
  await expect(panel).toBeVisible();
  await expect(panel.getByRole("button", { name: "Exit demo" })).toBeVisible();
  await expect(panel).toContainText("LOCAL AI DEMO");
  await expect(panel).toContainText("Connect to Ollama running on this computer.");
  await expect(panel.getByRole("button", { name: "Connect / refresh" })).toBeVisible();
  await expect(panel.getByRole("textbox", { name: "NEXUS message" })).toBeDisabled();
  expect(apiRequests).toEqual([]);
});

test("workspace and NEXUS remain within common narrow and desktop viewports", async ({ page }) => {
  for (const width of [320, 360, 390, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/");
    await page.locator(".studio-quick-actions button").nth(1).click();
    const nexusPanel = page.getByRole("complementary", { name: "NEXUS AI chat panel" });
    if (width <= 900) {
      await page.getByRole("navigation", { name: "Workspace views" })
        .getByRole("button", { name: "NEXUS" }).click();
    } else if (!(await nexusPanel.isVisible())) {
      await page.locator(".titlebar-actions").getByRole("button", { name: /^NEXUS/ }).click();
    }
    await expect(nexusPanel).toBeVisible();

    const dimensions = await page.evaluate(() => ({
      viewport: document.documentElement.clientWidth,
      document: document.documentElement.scrollWidth,
    }));
    expect(dimensions.document, `horizontal overflow at ${width}px`).toBeLessThanOrEqual(dimensions.viewport);
  }
});

test("settings dialog manages keyboard focus and restores its opener", async ({ page }) => {
  await page.goto("/");
  await page.locator(".studio-quick-actions button").nth(1).click();
  const opener = page.getByRole("button", { name: "Open settings" });
  await opener.focus();
  await page.keyboard.press("Enter");

  const dialog = page.getByRole("dialog", { name: "WORKSPACE SETTINGS" });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByRole("button", { name: "Close settings" })).toBeFocused();

  await page.keyboard.press("Shift+Tab");
  await expect(dialog.getByRole("button", { name: "Done" })).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(dialog.getByRole("button", { name: "Close settings" })).toBeFocused();

  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
  await expect(opener).toBeFocused();
});

test("all enabled top-level controls expose accessible names", async ({ page }) => {
  await page.goto("/");
  const unnamed = await page.locator("button:not([disabled])").evaluateAll((buttons) =>
    buttons.filter((button) => {
      const element = button as HTMLButtonElement;
      return !(
        element.getAttribute("aria-label")?.trim() ||
        element.getAttribute("aria-labelledby")?.trim() ||
        element.innerText.trim() ||
        element.getAttribute("title")?.trim()
      );
    }).length,
  );
  expect(unnamed).toBe(0);
});


test("ODEI title bar exposes IDE, app launcher, overflow menu and window controls", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Open IDE in independent window" })).toBeVisible();
  const apps = page.getByRole("button", { name: "Show apps" });
  await apps.click();
  await expect(page.getByRole("dialog", { name: "Apps" })).toBeVisible();
  await expect(page.getByRole("dialog", { name: "Apps" }).getByRole("button", { name: /NEXUS/ })).toBeVisible();
  await apps.click();
  const more = page.getByRole("button", { name: "More options" });
  await more.click();
  await expect(page.getByRole("menu", { name: "IDE options" })).toBeVisible();
  await expect(page.getByRole("menuitem", { name: "Minimize window" })).toBeVisible();
  await expect(page.getByRole("menuitem", { name: "Maximize window" })).toBeVisible();
  await expect(page.getByRole("menuitem", { name: "Close ODEI Studio" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Minimize ODEI Studio" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Maximize ODEI Studio" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Close ODEI Studio" })).toBeVisible();
});


test("IDE opens the full workbench in a separate independent window", async ({ page, context }) => {
  await page.goto("/");
  const popupPromise = context.waitForEvent("page");
  await page.getByRole("button", { name: "Open IDE in independent window" }).click();
  const ideWindow = await popupPromise;
  await ideWindow.waitForLoadState("domcontentloaded");
  await expect(ideWindow).toHaveURL(/window=ide/);
  await expect(ideWindow.locator(".ide-titlebar")).toBeVisible();
  await expect(ideWindow.locator(".explorer-pane")).toBeVisible();
  await expect(ideWindow.locator(".editor-column")).toBeVisible();
  await expect(ideWindow.getByRole("complementary", { name: "NEXUS AI chat panel" })).toBeVisible();
  await expect(page.getByRole("region", { name: "ODEI Studio Window" })).toBeVisible();
  await ideWindow.close();
});


test("all application menus expose actionable commands and Help opens shortcuts", async ({ page }) => {
  await page.goto("/");
  for (const menu of ["File", "Edit", "Selection", "View", "Go", "Run", "Terminal", "Help"]) {
    await page.getByRole("button", { name: menu, exact: true }).click();
    await expect(page.getByRole("menu", { name: `${menu} menu` })).toBeVisible();
    await expect(page.getByRole("menuitem").first()).toBeVisible();
    await page.getByRole("button", { name: menu, exact: true }).click();
  }
  await page.getByRole("button", { name: "Help", exact: true }).click();
  await page.getByRole("menuitem", { name: "Keyboard Shortcuts" }).click();
  await expect(page.getByRole("dialog", { name: "KEYBOARD SHORTCUTS" })).toBeVisible();
  await page.getByRole("button", { name: "Done" }).click();
});


test("IDE workbench activity rail controls open their matching panels", async ({ page }) => {
  await page.goto("/?window=ide");
  await expect(page.locator(".ide-titlebar")).toBeVisible();
  await page.locator('.activity-rail button[aria-label="Search workspace files"]').click();
  await expect(page.locator('.ide-explorer-toolbar button[aria-label="Search view"]')).toHaveAttribute("aria-pressed", "true");
  await page.locator('.activity-rail button[aria-label="Source control status"]').click();
  await expect(page.locator('.ide-explorer-toolbar button[aria-label="Source Control view"]')).toHaveAttribute("aria-pressed", "true");
  await page.locator('.activity-rail button[aria-label="Open Agents and NEXUS"]').click();
  await expect(page.getByRole("complementary", { name: "NEXUS AI chat panel" })).toBeVisible();
});

test("reference IDE browser tab supports navigation, history, reload and external open", async ({ page }) => {
  await page.goto("/?window=ide");
  await expect(page.getByRole("tab", { name: "◎ Browser Tab" })).toBeVisible();
  await page.getByRole("textbox", { name: "Browser address" }).fill("https://example.com");
  await page.getByRole("button", { name: "Navigate browser" }).click();
  await expect(page.locator(".browser-frame")).toHaveAttribute("src", "https://example.com/");
  await expect(page.getByRole("button", { name: "Browser back" })).toBeEnabled();
  await page.getByRole("button", { name: "Browser back" }).click();
  await expect(page.locator(".browser-frame")).toHaveAttribute("src", "http://127.0.0.1:3003");
  await page.getByRole("button", { name: "Reload browser" }).click();
  await page.getByRole("button", { name: "Browser developer tools information" }).click();
  await expect(page.locator(".browser-tools-note")).toContainText("Press F12");
  await expect(page.getByRole("button", { name: "Minimize IDE window" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Maximize IDE window" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Close IDE window" })).toBeVisible();
  await page.getByRole("button", { name: "Minimize IDE window" }).click();
  await expect(page.getByText("OIPTECH Core is minimized")).toBeVisible();
  await page.getByRole("button", { name: "Restore window" }).click();
  await expect(page.getByRole("tab", { name: "◎ Browser Tab" })).toBeVisible();
});

test("OIPTECH Core Explorer view toolbar switches views and offers working guidance", async ({ page }) => {
  await page.goto("/?window=ide");
  await page.getByRole("button", { name: "Source Control view" }).click();
  await expect(page.getByText("Actual Git status, staging, diffs and commits require the native ODEI desktop host.")).toBeVisible();
  await page.getByRole("button", { name: "Extensions view" }).click();
  await expect(page.getByText("Extensions are not installed into this browser workspace.")).toBeVisible();
  await page.getByRole("button", { name: "Explorer view", exact: true }).click();
  await expect(page.getByText("Connect the companion to see your selected folders.")).toBeVisible();
  await page.getByRole("button", { name: "Terminal", exact: true }).click();
  await page.getByRole("menuitem", { name: "Show Terminal Panel" }).click();
  await expect(page.getByRole("button", { name: "Open NEXUS execution console" })).toBeVisible();
});


test("compact workspace navigation switches focused surfaces without stacking panels", async ({ page }) => {
  for (const width of [320, 360, 390, 768, 900]) {
    await page.setViewportSize({ width, height: 800 });
    await page.goto("/?window=ide");
    const nav = page.getByRole("navigation", { name: "Workspace views" });
    await expect(nav).toBeVisible();
    await nav.getByRole("button", { name: "Explorer" }).click();
    await expect(page.locator(".explorer-pane")).toBeVisible();
    await expect(page.locator(".editor-column")).toBeHidden();
    await nav.getByRole("button", { name: "Editor" }).click();
    await expect(page.locator(".editor-column")).toBeVisible();
    await expect(page.locator(".explorer-pane")).toBeHidden();
    await nav.getByRole("button", { name: "NEXUS" }).click();
    await expect(page.getByRole("complementary", { name: "NEXUS AI chat panel" })).toBeVisible();
    await expect(page.locator(".editor-column")).toBeHidden();
    const dimensions = await page.evaluate(() => ({ viewport: document.documentElement.clientWidth, document: document.documentElement.scrollWidth }));
    expect(dimensions.document).toBeLessThanOrEqual(dimensions.viewport);
  }
});

test("NEXUS shortcut toggles the panel and mobile focus view", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 800 });
  await page.goto("/?window=ide");
  await expect(page.locator('aside[aria-label="NEXUS AI chat panel"]')).toBeVisible();
  await page.keyboard.press("Control+i");
  await expect(page.locator(".workbench")).toHaveClass(/mobile-editor/);
  await expect(page.locator('aside[aria-label="NEXUS AI chat panel"]')).toBeHidden();
  await page.keyboard.press("Control+i");
  await expect(page.locator(".workbench")).toHaveClass(/mobile-nexus/);
  await expect(page.locator('aside[aria-label="NEXUS AI chat panel"]')).toBeVisible();
  await page.keyboard.press("Control+i");
  await expect(page.locator(".workbench")).toHaveClass(/mobile-editor/);
});
test("first-window and IDE layouts stay within the viewport across phone, tablet and desktop widths", async ({ page }) => {
  const widths = [320, 360, 390, 430, 600, 650, 768, 850, 900, 901, 1024, 1180, 1280, 1440, 1920];
  for (const width of widths) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/");
    await expect(page.getByRole("region", { name: "ODEI Studio Window" })).toBeVisible();
    let dimensions = await page.evaluate(() => ({
      viewport: document.documentElement.clientWidth,
      document: document.documentElement.scrollWidth,
      home: document.querySelector(".studio-home")?.getBoundingClientRect().width ?? 0,
    }));
    expect(dimensions.document, `first-window horizontal overflow at ${width}px`).toBeLessThanOrEqual(dimensions.viewport);
    expect(dimensions.home, `first-window width mismatch at ${width}px`).toBeLessThanOrEqual(width);

    await page.goto("/?window=ide");
    await expect(page.locator(".ide-titlebar")).toBeVisible();
    if (width <= 900) {
      await expect(page.getByRole("navigation", { name: "Workspace views" })).toBeVisible();
    } else {
      await expect(page.getByRole("navigation", { name: "Workspace views" })).toBeHidden();
    }
    dimensions = await page.evaluate(() => ({
      viewport: document.documentElement.clientWidth,
      document: document.documentElement.scrollWidth,
      shell: document.querySelector(".ide-shell")?.getBoundingClientRect().width ?? 0,
    }));
    expect(dimensions.document, `IDE horizontal overflow at ${width}px`).toBeLessThanOrEqual(dimensions.viewport);
    expect(dimensions.shell, `IDE shell width mismatch at ${width}px`).toBeLessThanOrEqual(width);
  }
});

test("touch controls and compact home composer remain usable on narrow phones", async ({ page }) => {
  for (const width of [320, 360, 390]) {
    await page.setViewportSize({ width, height: 740 });
    await page.goto("/");
    const prompt = page.getByRole("textbox", { name: "Describe what you want to build" });
    await expect(prompt).toBeVisible();
    await expect(page.locator(".studio-home-nav .studio-nav-item").first()).toBeVisible();
    const promptBox = await prompt.boundingBox();
    expect(promptBox?.width ?? 0).toBeGreaterThan(200);
    await page.goto("/?window=ide");
    const mobileNav = page.getByRole("navigation", { name: "Workspace views" });
    for (const name of ["Explorer", "Editor", "NEXUS"]) {
      const button = mobileNav.getByRole("button", { name });
      await expect(button).toBeVisible();
      const box = await button.boundingBox();
      expect(box?.height ?? 0).toBeGreaterThanOrEqual(32);
    }
  }
});


test("desktop with ODID disabled opens local NEXUS and inspects an explicitly selected workspace file", async ({ page }) => {
  await page.addInitScript(() => {
    const reads: string[] = [];
    const chats: Array<Record<string, any>> = [];
    (window as any).odeiDesktop = {
      settings: {
        get: async () => ({ odidSignInEnabled: false }),
        setODIDSignIn: async (enabled: boolean) => ({ odidSignInEnabled: enabled }),
      },
      window: {
        minimize: async () => true, toggleMaximize: async () => true,
        close: async () => true, state: async () => ({ minimized: false, maximized: false, focused: true }),
      },
      workspace: {
        select: async () => ({ name: "demo-workspace" }),
        current: async () => ({ name: "demo-workspace" }),
        files: async () => [{ path: "src/app.ts", size: 36 }],
        readFile: async (path: string) => { reads.push(path); return 'export const greeting = "hello";'; },
        checkoutODEI: async () => ({
          name: "odeistudio", path: "C:/Users/test/AppData/Roaming/ODEI Studio/workspaces/odeistudio",
          branch: "main", repository: "helloinnovators1/odeistudio",
        }),
      },
      build: {
        run: async (task: string) => ({
          status: "succeeded", task, startedAt: "2026-12-11T00:00:00.000Z",
          finishedAt: "2026-12-11T00:00:01.000Z", exitCode: 0, output: "web build passed",
        }),
        status: async () => ({
          status: "idle", task: null, startedAt: null, finishedAt: null, exitCode: null, output: "",
        }),
        onState: () => () => {},
      },
      git: {
        status: async () => ({ branch: "main", clean: true, files: [] }),
        diff: async () => ({ unstaged: "", staged: "" }),
        stage: async (paths: string[]) => ({ staged: paths }),
        unstage: async (paths: string[]) => ({ unstaged: paths }),
        commit: async () => ({ commit: "abc123", summary: "test" }),
      },
      terminal: {
        open: async () => ({ id: "terminal-1", cwd: "C:/demo-workspace", shell: "powershell" }),
        write: async () => true, resize: async () => true, close: async () => true,
        onData: () => () => {},
      },
      browser: {
        create: async () => ({ url: "about:blank", canGoBack: false, canGoForward: false, loading: false }),
        navigate: async (url: string) => ({ url, canGoBack: false, canGoForward: false, loading: false }),
        back: async () => true, forward: async () => true, reload: async () => true,
        setBounds: async () => true, close: async () => true, onState: () => () => {},
      },
      localModel: {
        listModels: async () => [{ name: "qwen2.5-coder:7b", size: 1234 }],
        chat: async (_baseUrl: string, payload: any) => {
          chats.push(payload);
          const usedTool = payload.messages.some((message: any) => message.role === "tool");
          const result = usedTool
            ? { message: { content: "Found greeting from the attached workspace file." }, done: true }
            : {
                message: {
                  content: "",
                  tool_calls: [{
                    id: "local-call-1",
                    function: { name: "read_attached_file", arguments: { path: "src/app.ts" } },
                  }],
                },
                done: true,
              };
          return { status: 200, contentType: "application/json", body: JSON.stringify(result) };
        },
        cancel: async () => true,
      },
      openExternal: async () => true,
      __reads: reads,
      __chats: chats,
    };
  });

  await page.goto("/?window=ide");
  const panel = page.getByRole("complementary", { name: "NEXUS AI chat panel" });
  await expect(panel.getByRole("button", { name: "Exit demo" })).toBeVisible();
  await expect(panel).toContainText("LOCAL AI DEMO");
  await expect(panel).toContainText("Local workspace: demo-workspace");
  const localRunner = panel.getByRole("region", { name: "Local checkout and build runner" });
  await expect(localRunner).toBeVisible();
  await localRunner.getByRole("button", { name: "Checkout ODEI Studio" }).click();
  await expect(localRunner).toContainText("Checked out helloinnovators1/odeistudio (main) locally.");
  await localRunner.getByRole("button", { name: "Build web app" }).click();
  await expect(panel.getByRole("status").filter({ hasText: "web:build completed successfully." })).toBeVisible();
  await panel.getByRole("button", { name: "Connect / refresh" }).click();
  await expect(panel.getByLabel("Local model")).toHaveValue("qwen2.5-coder:7b");

  const picker = panel.locator("summary", { hasText: "Select workspace files to attach" });
  await expect(picker).toBeVisible();
  await picker.click();
  await panel.getByRole("checkbox", { name: "src/app.ts" }).check();
  await panel.getByLabel("NEXUS mode").selectOption("agent");
  await panel.getByRole("checkbox", { name: /I consent to sending this request/ }).check();
  await panel.getByRole("textbox", { name: "NEXUS message" }).fill("Read the greeting export in the selected file.");
  await panel.getByRole("button", { name: "Send", exact: true }).click();

  await expect(panel.getByText("Found greeting from the attached workspace file.")).toBeVisible();
  await expect(panel).toContainText("Local Agent completed 1 read-only tool call");
  const calls = await page.evaluate(() => ({
    reads: (window as any).odeiDesktop.__reads,
    chats: (window as any).odeiDesktop.__chats,
  }));
  expect(calls.reads).toContain("src/app.ts");
  expect(calls.chats).toHaveLength(2);
  expect(calls.chats[1].messages.some((message: any) =>
    message.role === "tool" && message.tool_name === "read_attached_file"
  )).toBe(true);
});

test("local NEXUS conversation survives a full IDE reload in device-local IndexedDB", async ({ page }) => {
  await page.addInitScript(() => {
    (window as any).odeiDesktop = {
      settings: {
        get: async () => ({ odidSignInEnabled: false }),
        setODIDSignIn: async (enabled: boolean) => ({ odidSignInEnabled: enabled }),
      },
      window: {
        minimize: async () => true, toggleMaximize: async () => true,
        close: async () => true, state: async () => ({ minimized: false, maximized: false, focused: true }),
      },
      workspace: {
        select: async () => ({ name: "persistence-workspace" }),
        current: async () => ({ name: "persistence-workspace" }),
        files: async () => [{ path: "src/app.ts", size: 36 }],
        readFile: async () => 'export const greeting = "hello";',
      },
      localModel: {
        listModels: async () => [{ name: "qwen2.5-coder:7b", size: 1234 }],
        chat: async (_baseUrl: string, payload: any) => {
          const usedTool = payload.messages.some((message: any) => message.role === "tool");
          const result = usedTool
            ? { message: { content: "Persisted answer from local Ollama." }, done: true }
            : {
                message: {
                  content: "",
                  tool_calls: [{
                    id: "persistence-read-1",
                    function: { name: "read_attached_file", arguments: { path: "src/app.ts" } },
                  }],
                },
                done: true,
              };
          return {
            status: 200, contentType: "application/json",
            body: JSON.stringify(result),
          };
        },
        cancel: async () => true,
      },
      openExternal: async () => true,
    };
  });

  await page.goto("/?window=ide");
  const panel = page.getByRole("complementary", { name: "NEXUS AI chat panel" });
  await expect(panel.getByRole("button", { name: "Exit demo" })).toBeVisible();
  await expect(panel).toContainText("Saved conversations stay on this browser/device.");
  await panel.getByRole("button", { name: "Connect / refresh" }).click();
  await expect(panel.getByLabel("Local model")).toHaveValue("qwen2.5-coder:7b");
  await panel.locator("summary", { hasText: "Select workspace files to attach" }).click();
  await panel.getByRole("checkbox", { name: "src/app.ts" }).check();
  await panel.getByLabel("NEXUS mode").selectOption("agent");
  await panel.getByRole("checkbox", { name: /I consent to sending this request/ }).check();
  await panel.getByRole("textbox", { name: "NEXUS message" }).fill("Read the greeting export and explain it.");
  await panel.getByRole("button", { name: "Send", exact: true }).click();
  await expect(panel.getByText("Persisted answer from local Ollama.")).toBeVisible();
  await expect(panel).toContainText("Local Agent completed 1 read-only tool call");
  await expect(panel).toContainText("Saved conversations stay on this browser/device.");

  await page.reload();
  const restoredPanel = page.getByRole("complementary", { name: "NEXUS AI chat panel" });
  await expect(restoredPanel).toContainText("Read the greeting export and explain it.");
  await expect(restoredPanel.getByText("Persisted answer from local Ollama.")).toBeVisible();
  await expect(restoredPanel).toContainText("Restored your most recent local NEXUS conversation.");
});

test("local NEXUS checkpoints a partial streamed answer so a disconnect can be recovered after reload", async ({ page }) => {
  await page.addInitScript(() => {
    const partial = "Partial local answer recovered after reconnect. ".repeat(16);
    (window as any).__nexusStreamEvents = [];
    (window as any).odeiDesktop = {
      settings: {
        get: async () => ({ odidSignInEnabled: false }),
        setODIDSignIn: async (enabled: boolean) => ({ odidSignInEnabled: enabled }),
      },
      window: {
        minimize: async () => true, toggleMaximize: async () => true,
        close: async () => true, state: async () => ({ minimized: false, maximized: false, focused: true }),
      },
      workspace: { current: async () => null, files: async () => [], readFile: async () => "" },
      localModel: {
        listModels: async () => [{ name: "qwen2.5-coder:7b" }],
        chat: async () => ({ status: 500, contentType: "application/json", body: "{}" }),
        chatStream: async (
          _baseUrl: string,
          _payload: Record<string, unknown>,
          _requestId: string,
          onChunk: (chunk: Uint8Array) => void,
          onDone: (error?: string) => void,
        ) => {
          // Electron's invoke resolves with response metadata first; stream
          // chunks arrive later through the independent IPC event channel.
          setTimeout(() => {
            (window as any).__nexusStreamEvents.push("chunk");
            onChunk(new TextEncoder().encode(JSON.stringify({
              message: { content: partial }, done: false,
            }) + "\n"));
          }, 0);
          // Deliver the disconnect as a later IPC event so the consumer has
          // a chance to process and checkpoint the already-received chunk.
          setTimeout(() => {
            (window as any).__nexusStreamEvents.push("done:error");
            onDone("simulated local model disconnect");
          }, 250);
          return { status: 200, contentType: "application/x-ndjson" };
        },
        cancel: async () => true,
      },
      openExternal: async () => true,
    };
  });

  await page.goto("/?window=ide");
  const panel = page.getByRole("complementary", { name: "NEXUS AI chat panel" });
  await expect(panel.getByRole("button", { name: "Exit demo" })).toBeVisible();
  await panel.getByRole("button", { name: "Connect / refresh" }).click();
  await expect(panel.getByLabel("Local model")).toHaveValue("qwen2.5-coder:7b");
  await panel.getByRole("checkbox", { name: /I consent to sending this request/ }).check();
  await panel.getByRole("textbox", { name: "NEXUS message" }).fill("Explain how the local stream handles disconnects.");
  const sendButton = panel.getByRole("button", { name: "Send", exact: true });
  await expect(sendButton).toBeEnabled();
  await sendButton.click();
  const partialPhrase = "Partial local answer recovered after reconnect.";
  const partialCount = async (container: typeof panel) =>
    Number(await container.locator(".nexus-message-assistant").last().evaluate(
      (node, phrase) => (node.textContent ?? "").split(phrase).length - 1,
      partialPhrase,
    ));
  // Assert the stream's terminal failure first so a missing partial assistant
  // message reports the actual bridge/parser error rather than masking it.
  await expect(panel.getByRole("alert")).toContainText("local model reported an error");
  await expect.poll(() => page.evaluate(() => (window as any).__nexusStreamEvents)).toEqual(["chunk", "done:error"]);
  await expect(panel.locator(".nexus-message-assistant").last()).toBeVisible();
  await expect.poll(() => partialCount(panel)).toBe(16);

  await page.reload();
  const restored = page.getByRole("complementary", { name: "NEXUS AI chat panel" });
  await expect(restored.locator(".nexus-message-assistant").last()).toBeVisible();
  await expect.poll(() => partialCount(restored)).toBe(16);
  await expect(restored).toContainText("Restored your most recent local NEXUS conversation.");
});

test("local NEXUS Agent can inspect safe files in the selected workspace without manual file attachments", async ({ page }) => {
  await page.addInitScript(() => {
    const reads: string[] = [];
    const chats: Array<Record<string, any>> = [];
    (window as any).odeiDesktop = {
      settings: {
        get: async () => ({ odidSignInEnabled: false }),
        setODIDSignIn: async (enabled: boolean) => ({ odidSignInEnabled: enabled }),
      },
      window: {
        minimize: async () => true, toggleMaximize: async () => true,
        close: async () => true, state: async () => ({ minimized: false, maximized: false, focused: true }),
      },
      workspace: {
        current: async () => ({ name: "whole-workspace" }),
        files: async () => [
          { path: "README.md", size: 80 },
          { path: "src/main.ts", size: 120 },
          { path: ".env.production", size: 30 },
        ],
        readFile: async (path: string) => {
          reads.push(path);
          return "export const boot = true;\\nOPENAI_API_KEY=private-workspace-secret";
        },
      },
      localModel: {
        listModels: async () => [{ name: "qwen2.5-coder:7b" }],
        chat: async (_baseUrl: string, payload: any) => {
          chats.push(payload);
          const toolMessages = payload.messages.filter((message: any) => message.role === "tool");
          const lastTool = toolMessages.at(-1);
          const result = toolMessages.length === 0
            ? {
                message: {
                  content: "",
                  tool_calls: [{
                    id: "workspace-list-1",
                    function: { name: "list_workspace_files", arguments: { offset: 0, limit: 25 } },
                  }],
                },
                done: true,
              }
            : lastTool.tool_name === "list_workspace_files"
              ? {
                  message: {
                    content: "",
                    tool_calls: [{
                      id: "workspace-read-1",
                      function: { name: "read_workspace_file", arguments: { path: "src/main.ts" } },
                    }],
                  },
                  done: true,
                }
              : { message: { content: "The selected workspace boot module exports boot=true." }, done: true };
          return { status: 200, contentType: "application/json", body: JSON.stringify(result) };
        },
        cancel: async () => true,
      },
      openExternal: async () => true,
      __reads: reads,
      __chats: chats,
    };
  });

  await page.goto("/?window=ide");
  const panel = page.getByRole("complementary", { name: "NEXUS AI chat panel" });
  await expect(panel).toContainText("Local workspace: whole-workspace");
  await panel.getByRole("button", { name: "Connect / refresh" }).click();
  await expect(panel.getByLabel("Local model")).toHaveValue("qwen2.5-coder:7b");
  await panel.getByLabel("NEXUS mode").selectOption("agent");
  await panel.getByRole("checkbox", { name: /I consent to sending this request/ }).check();
  await panel.getByRole("textbox", { name: "NEXUS message" }).fill("Inspect the main module in this workspace.");
  await panel.getByRole("button", { name: "Send", exact: true }).click();

  await expect(panel.getByText("The selected workspace boot module exports boot=true.")).toBeVisible();
  await expect(panel).toContainText("Local Agent completed 2 read-only tool call");
  const activity = panel.getByRole("region", { name: "Local Agent tool activity" });
  await expect(activity).toContainText("list workspace files");
  await expect(activity).toContainText("read workspace file");
  await expect(activity).toContainText("Completed · read-only local tool");
  const state = await page.evaluate(() => ({
    reads: (window as any).odeiDesktop.__reads,
    chats: (window as any).odeiDesktop.__chats,
  }));
  expect(state.reads).toEqual(["src/main.ts"]);
  expect(state.chats).toHaveLength(3);
  expect(state.chats[0].tools.map((item: any) => item.function.name)).toContain("list_workspace_files");
  expect(state.chats[0].tools.map((item: any) => item.function.name)).toContain("read_workspace_file");
  const listingReply = state.chats[1].messages.find((item: any) => item.role === "tool");
  expect(listingReply.content).toContain("src/main.ts");
  expect(listingReply.content).not.toContain(".env.production");
  expect(JSON.stringify(state.chats)).not.toContain("private-workspace-secret");
});
