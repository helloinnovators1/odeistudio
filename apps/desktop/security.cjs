const path = require("node:path");
const { fileURLToPath } = require("node:url");

const pathWithinBase = (pathname, basePath) => {
  const base = basePath.replace(/[/]+$/, "") || "/";
  if (base === "/") return true;
  const candidate = pathname.replace(/[/]+$/, "") || "/";
  return candidate === base || candidate.startsWith(base + "/");
};

function isTrustedAppFrame(frameUrl, appUrl) {
  try {
    const frame = new URL(frameUrl);
    const app = new URL(appUrl);
    if (app.protocol === "file:") {
      if (frame.protocol !== "file:") return false;
      const appPath = path.resolve(fileURLToPath(app));
      const framePath = path.resolve(fileURLToPath(frame));
      const appDir = path.dirname(appPath);
      const relative = path.relative(appDir, framePath);
      return framePath === appPath || (
        relative !== "" && relative !== ".." &&
        !relative.startsWith(".." + path.sep) && !path.isAbsolute(relative)
      );
    }
    return frame.protocol === app.protocol &&
      frame.origin === app.origin &&
      pathWithinBase(frame.pathname, app.pathname);
  } catch {
    return false;
  }
}

function literalGitPath(relativePath) {
  if (typeof relativePath !== "string" || !relativePath || relativePath.includes("\0")) {
    throw new TypeError("A non-empty repository-relative Git path is required");
  }
  return ":(literal)" + relativePath.replace(/\\/g, "/");
}


const LOCAL_MODEL_TOOL_NAMES = new Set([
  "list_attached_files",
  "read_attached_file",
  "search_attached_files",
  "list_workspace_files",
  "read_workspace_file",
  "search_workspace_files",
]);
const LOCAL_MODEL_TOOLS = [
  {
    type: "function",
    function: {
      name: "list_attached_files",
      description: "List only files explicitly attached by the user.",
      parameters: { type: "object", properties: {}, required: [], additionalProperties: false },
    },
  },
  {
    type: "function",
    function: {
      name: "read_attached_file",
      description: "Read a bounded excerpt from one explicitly attached file.",
      parameters: {
        type: "object",
        properties: { path: { type: "string" } },
        required: ["path"],
        additionalProperties: false,
      },
    },
  },
  {
    type: "function",
    function: {
      name: "search_attached_files",
      description: "Search literal text only inside explicitly attached file excerpts.",
      parameters: {
        type: "object",
        properties: { query: { type: "string" } },
        required: ["query"],
        additionalProperties: false,
      },
    },
  },
  {
    type: "function",
    function: {
      name: "list_workspace_files",
      description: "List bounded file metadata from the explicitly selected local workspace; no file contents are returned.",
      parameters: {
        type: "object",
        properties: {
          offset: { type: "integer", minimum: 0, maximum: 5000 },
          limit: { type: "integer", minimum: 1, maximum: 100 },
        },
        required: [],
        additionalProperties: false,
      },
    },
  },
  {
    type: "function",
    function: {
      name: "read_workspace_file",
      description: "Read one bounded, non-sensitive file from the explicitly selected local workspace.",
      parameters: {
        type: "object",
        properties: { path: { type: "string" } },
        required: ["path"],
        additionalProperties: false,
      },
    },
  },
  {
    type: "function",
    function: {
      name: "search_workspace_files",
      description: "Search a bounded page of safe files in the explicitly selected local workspace.",
      parameters: {
        type: "object",
        properties: {
          query: { type: "string" },
          offset: { type: "integer", minimum: 0, maximum: 5000 },
        },
        required: ["query"],
        additionalProperties: false,
      },
    },
  },
];

function validateLocalOllamaBaseUrl(value) {
  if (typeof value !== "string" || !value.trim() || value.length > 2048) {
    throw new TypeError("A valid loopback Ollama URL is required");
  }
  let url;
  try { url = new URL(value.trim()); } catch { throw new TypeError("A valid loopback Ollama URL is required"); }
  const hostname = url.hostname.toLowerCase();
  if (
    url.protocol !== "http:" ||
    !["localhost", "127.0.0.1", "[::1]"].includes(hostname) ||
    url.username || url.password || url.search || url.hash ||
    !["", "/"].includes(url.pathname)
  ) {
    throw new TypeError("Desktop local AI accepts HTTP only on localhost or a loopback IP");
  }
  return url.origin;
}

function validateLocalOllamaChatPayload(payload) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw new TypeError("Local model chat payload must be an object");
  }
  const allowedKeys = new Set(["model", "stream", "messages", "tools", "options"]);
  if (Object.keys(payload).some((key) => !allowedKeys.has(key))) {
    throw new TypeError("Local model chat payload contains unsupported fields");
  }
  if (typeof payload.model !== "string" || !payload.model.trim() || payload.model.length > 200) {
    throw new TypeError("A valid local model name is required");
  }
  if (typeof payload.stream !== "boolean") {
    throw new TypeError("Local model stream flag must be boolean");
  }
  if (!Array.isArray(payload.messages) || payload.messages.length < 1 || payload.messages.length > 24) {
    throw new TypeError("Local model conversation is outside its message limit");
  }
  let totalCharacters = 0;
  const messages = payload.messages.map((message) => {
    if (!message || typeof message !== "object" || Array.isArray(message)) {
      throw new TypeError("Local model message is invalid");
    }
    const role = message.role;
    if (!["system", "user", "assistant", "tool"].includes(role) ||
        typeof message.content !== "string" || message.content.length > 40_000) {
      throw new TypeError("Local model message is invalid");
    }
    const allowedMessageKeys = new Set(["role", "content", "tool_name", "tool_calls"]);
    if (Object.keys(message).some((key) => !allowedMessageKeys.has(key))) {
      throw new TypeError("Local model message contains unsupported fields");
    }
    totalCharacters += message.content.length;
    const safe = { role, content: message.content };
    if (role === "tool") {
      if (typeof message.tool_name !== "string" || !LOCAL_MODEL_TOOL_NAMES.has(message.tool_name)) {
        throw new TypeError("Local model tool reply is not registered");
      }
      safe.tool_name = message.tool_name;
    } else if (message.tool_name !== undefined) {
      throw new TypeError("Only tool messages may include a tool name");
    }
    if (message.tool_calls !== undefined) {
      if (role !== "assistant" || !Array.isArray(message.tool_calls) ||
          message.tool_calls.length < 1 || message.tool_calls.length > 4) {
        throw new TypeError("Local model tool calls are invalid");
      }
      safe.tool_calls = message.tool_calls.map((call) => {
        const fn = call && typeof call === "object" && !Array.isArray(call) ? call.function : null;
        if (!fn || typeof fn !== "object" || Array.isArray(fn) ||
            typeof fn.name !== "string" || !LOCAL_MODEL_TOOL_NAMES.has(fn.name)) {
          throw new TypeError("Local model requested an unregistered tool");
        }
        let args = fn.arguments;
        if (typeof args === "string") {
          if (args.length > 4096) throw new TypeError("Local model tool arguments are oversized");
          try { args = JSON.parse(args); } catch { throw new TypeError("Local model tool arguments are invalid"); }
        }
        if (!args || typeof args !== "object" || Array.isArray(args) ||
            JSON.stringify(args).length > 4096) {
          throw new TypeError("Local model tool arguments are invalid");
        }
        const id = typeof call.id === "string" && call.id.length <= 128 ? call.id : undefined;
        return {
          ...(id ? { id } : {}),
          type: "function",
          function: { name: fn.name, arguments: args },
        };
      });
    }
    return safe;
  });
  if (totalCharacters > 80_000) {
    throw new TypeError("Local model conversation exceeds its character budget");
  }
  const hasTools = payload.tools !== undefined;
  if (hasTools) {
    if (!Array.isArray(payload.tools) || payload.tools.length !== LOCAL_MODEL_TOOLS.length) {
      throw new TypeError("Local Agent must use the fixed read-only tool registry");
    }
    const names = payload.tools.map((item) => item?.function?.name);
    if (new Set(names).size !== LOCAL_MODEL_TOOL_NAMES.size ||
        names.some((name) => !LOCAL_MODEL_TOOL_NAMES.has(name))) {
      throw new TypeError("Local Agent requested an unregistered tool");
    }
  }
  if (!hasTools && messages.some((message) => message.role === "tool" || message.tool_calls)) {
    throw new TypeError("Tool messages require the fixed local read-only tool registry");
  }
  const safePayload = {
    model: payload.model.trim(),
    stream: payload.stream,
    messages,
    ...(hasTools ? { tools: LOCAL_MODEL_TOOLS } : {}),
    options: { num_predict: 2048 },
  };
  if (JSON.stringify(safePayload).length > 96_000) {
    throw new TypeError("Local model request exceeds its payload limit");
  }
  return safePayload;
}

module.exports = { isTrustedAppFrame, literalGitPath, validateLocalOllamaBaseUrl, validateLocalOllamaChatPayload };
