const path = require("node:path");
const fs = require("node:fs");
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

function captureWorkspaceIdentity(root) {
  const canonical = fs.realpathSync(root);
  const metadata = fs.lstatSync(canonical);
  if (metadata.isSymbolicLink() || !metadata.isDirectory()) {
    throw new Error("Selected workspace root is not a stable directory");
  }
  return {
    path: canonical,
    device: String(metadata.dev),
    inode: String(metadata.ino),
    created: Number(metadata.birthtimeMs),
  };
}

function assertWorkspaceIdentity(root, identity) {
  if (!identity || typeof identity.path !== "string") {
    throw new Error("Selected workspace identity is unavailable");
  }
  const metadata = fs.lstatSync(root);
  const canonical = fs.realpathSync(root);
  if (
    metadata.isSymbolicLink() || !metadata.isDirectory() ||
    canonical !== identity.path || String(metadata.dev) !== identity.device ||
    String(metadata.ino) !== identity.inode ||
    Number(metadata.birthtimeMs) !== identity.created
  ) {
    throw new Error("Selected workspace root changed after it was opened");
  }
  return canonical;
}

function literalGitPath(relativePath) {
  if (typeof relativePath !== "string" || !relativePath || relativePath.includes("\0")) {
    throw new TypeError("A non-empty repository-relative Git path is required");
  }
  return ":(literal)" + relativePath.replace(/\\/g, "/");
}

module.exports = { isTrustedAppFrame, literalGitPath, captureWorkspaceIdentity, assertWorkspaceIdentity };
