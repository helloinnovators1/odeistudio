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
    // The configured app origin is the only IPC-capable origin. Local development
    // works by configuring APP_URL to the local server, not by trusting arbitrary
    // localhost ports while the production app is loaded.
    return frame.origin === app.origin && pathWithinBase(frame.pathname, app.pathname);
  } catch {
    return false;
  }
}

module.exports = { isTrustedAppFrame };
