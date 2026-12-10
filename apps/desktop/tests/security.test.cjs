const test = require("node:test");
const assert = require("node:assert/strict");
const { pathToFileURL } = require("node:url");
const path = require("node:path");
const { isTrustedAppFrame, literalGitPath, validateLocalOllamaBaseUrl, validateLocalOllamaChatPayload } = require("../security.cjs");

const APP = "https://zurios.vercel.app/odeistudio?window=ide";

test("trusts ODEI base route and nested routes", () => {
  assert.equal(isTrustedAppFrame("https://zurios.vercel.app/odeistudio", APP), true);
  assert.equal(isTrustedAppFrame("https://zurios.vercel.app/odeistudio/nexus?tab=chat", APP), true);
});

test("rejects same-origin sibling apps and path-prefix tricks", () => {
  assert.equal(isTrustedAppFrame("https://zurios.vercel.app/", APP), false);
  assert.equal(isTrustedAppFrame("https://zurios.vercel.app/zurios", APP), false);
  assert.equal(isTrustedAppFrame("https://zurios.vercel.app/odeistudio-evil", APP), false);
});

test("local development is allowed only when it is the configured app origin", () => {
  const LOCAL_APP = "http://127.0.0.1:3002/?window=ide";
  assert.equal(isTrustedAppFrame("http://127.0.0.1:3002/", LOCAL_APP), true);
  assert.equal(isTrustedAppFrame("http://127.0.0.1:3002/nexus", LOCAL_APP), true);
  assert.equal(isTrustedAppFrame("http://localhost:3002/", LOCAL_APP), false);
  assert.equal(isTrustedAppFrame("http://[::1]:3002/", LOCAL_APP), false);
  assert.equal(isTrustedAppFrame("http://localhost:3002/", APP), false);
  assert.equal(isTrustedAppFrame("https://evil.example/odeistudio", APP), false);
  assert.equal(isTrustedAppFrame("not a url", APP), false);
});

test("packaged file renderer trusts only its own resource directory", () => {
  const appFile = path.join(__dirname, "..", "fixtures", "web", "index.html");
  const appUrl = pathToFileURL(appFile).toString();
  assert.equal(isTrustedAppFrame(appUrl, appUrl), true);
  assert.equal(isTrustedAppFrame(pathToFileURL(path.join(path.dirname(appFile), "assets", "index.js")).toString(), appUrl), true);
  assert.equal(isTrustedAppFrame(pathToFileURL(path.join(path.dirname(appFile), "..", "outside.html")).toString(), appUrl), false);
  assert.equal(isTrustedAppFrame(pathToFileURL(path.join(path.dirname(appFile) + "-sibling", "index.html")).toString(), appUrl), false);
  assert.equal(isTrustedAppFrame("https://evil.example/", appUrl), false);
});

test("Git paths are forced to literal pathspecs", () => {
  assert.equal(literalGitPath("src/file.ts"), ":(literal)src/file.ts");
  assert.equal(literalGitPath(":(glob)**/secret"), ":(literal):(glob)**/secret");
  assert.equal(literalGitPath("a\\b.txt"), ":(literal)a/b.txt");
  assert.throws(() => literalGitPath(""), TypeError);
  assert.throws(() => literalGitPath("bad\0path"), TypeError);
});


test("node-gyp tar v8 compatibility patch is safe and idempotent", () => {
  const fs = require("node:fs");
  const os = require("node:os");
  const { patchNodeGypInstallFile } = require("../scripts/patch-node-gyp.cjs");
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "odei-node-gyp-patch-"));
  const fixture = path.join(directory, "install.js");
  const source = [
    "const { Transform, promises: { pipeline } } = require('stream')",
    "            await pipeline(",
    "              res.body,",
    "              // content checksum",
    "              new ShaSum((_, checksum) => {",
    "                const filename = path.basename(release.tarballUrl).trim()",
    "                contentShasums[filename] = checksum",
    "                log.verbose('content checksum', filename, checksum)",
    "              }),",
    "              tar.extract({",
    "                strip: 1,",
    "                cwd: tarExtractDir,",
    "                filter: isValid,",
    "                onwarn",
    "              })",
    "            )",
  ].join("\n");
  try {
    fs.writeFileSync(fixture, source);
    assert.equal(patchNodeGypInstallFile(fixture), true);
    const patched = fs.readFileSync(fixture, "utf8");
    assert.match(patched, /PassThrough/);
    assert.match(patched, /input: tarballStream/);
    assert.match(patched, /Promise\.all/);
    assert.equal(patchNodeGypInstallFile(fixture), false);
  } finally {
    fs.rmSync(directory, { recursive: true, force: true });
  }
});


test("desktop local AI accepts only loopback Ollama origins", () => {
  assert.equal(validateLocalOllamaBaseUrl("http://127.0.0.1:11434"), "http://127.0.0.1:11434");
  assert.equal(validateLocalOllamaBaseUrl("http://localhost:11434/"), "http://localhost:11434");
  assert.equal(validateLocalOllamaBaseUrl("http://[::1]:11434"), "http://[::1]:11434");
  for (const value of [
    "https://127.0.0.1:11434",
    "http://192.168.1.10:11434",
    "http://127.0.0.1.evil.example:11434",
    "http://user:pass@127.0.0.1:11434",
    "http://127.0.0.1:11434/api",
    "http://127.0.0.1:11434/?redirect=1",
  ]) {
    assert.throws(() => validateLocalOllamaBaseUrl(value), /loopback/);
  }
});

test("desktop local AI reconstructs only the bounded read-only Ollama tool registry", () => {
  const payload = {
    model: "qwen2.5-coder:7b",
    stream: false,
    messages: [
      { role: "system", content: "Local agent." },
      { role: "user", content: "Find a function." },
      {
        role: "assistant",
        content: "",
        tool_calls: [{
          id: "call-1",
          function: { name: "search_attached_files", arguments: { query: "greet" } },
        }],
      },
      { role: "tool", tool_name: "search_attached_files", content: "{\"matches\":[]}" },
    ],
    tools: [
      { type: "function", function: { name: "list_attached_files" } },
      { type: "function", function: { name: "read_attached_file" } },
      { type: "function", function: { name: "search_attached_files" } },
      { type: "function", function: { name: "list_workspace_files" } },
      { type: "function", function: { name: "read_workspace_file" } },
      { type: "function", function: { name: "search_workspace_files" } },
    ],
    options: { num_predict: 999999, temperature: 2 },
  };
  const safe = validateLocalOllamaChatPayload(payload);
  assert.equal(safe.options.num_predict, 2048);
  assert.deepEqual(safe.tools.map((tool) => tool.function.name).sort(), [
    "list_attached_files", "list_workspace_files", "read_attached_file",
    "read_workspace_file", "search_attached_files", "search_workspace_files",
  ]);
  assert.equal(safe.messages[3].tool_name, "search_attached_files");
  assert.throws(() => validateLocalOllamaChatPayload({
    ...payload,
    tools: [{ type: "function", function: { name: "run_shell_command" } }],
  }), /fixed read-only tool registry/);
  assert.throws(() => validateLocalOllamaChatPayload({
    ...payload,
    messages: [{ role: "assistant", content: "", tool_calls: [{
      function: { name: "run_shell_command", arguments: { command: "whoami" } },
    }] }],
  }), /unregistered tool/);
  assert.throws(() => validateLocalOllamaChatPayload({
    ...payload,
    messages: [{ role: "tool", tool_name: "run_shell_command", content: "done" }],
  }), /not registered/);
  assert.throws(() => validateLocalOllamaChatPayload({
    ...payload,
    shell: "whoami",
  }), /unsupported fields/);
});

test("local model registry accepts bounded workspace reads but never arbitrary execution tools", () => {
  const names = [
    "list_attached_files", "read_attached_file", "search_attached_files",
    "list_workspace_files", "read_workspace_file", "search_workspace_files",
  ];
  const payload = {
    model: "qwen2.5-coder:7b",
    stream: false,
    messages: [{ role: "user", content: "Inspect the selected workspace." }],
    tools: names.map((name) => ({
      type: "function",
      function: { name, parameters: { type: "object" } },
    })),
  };
  const safe = validateLocalOllamaChatPayload(payload);
  assert.equal(safe.tools.length, 6);
  assert.deepEqual(
    safe.tools.map((tool) => tool.function.name).sort(),
    [...names].sort(),
  );
  assert.throws(() => validateLocalOllamaChatPayload({
    ...payload,
    tools: [...payload.tools.slice(0, 5), {
      type: "function",
      function: { name: "run_shell_command", parameters: { type: "object" } },
    }],
  }), /unregistered tool/);
});
