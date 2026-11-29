const pathWithinBase = (pathname, basePath) => {
  const base = basePath.replace(/\\/+$/, "") || "/";
  if (base === "/") return true;
  const candidate = pathname.replace(/\\/+$/, "") || "/";
  return candidate === base || candidate.startsWith(base + "/");
};

function isTrustedAppFrame(frameUrl, appUrl, allowedOrigins = []) {
  try {
    const frame = new URL(frameUrl);
    const app = new URL(appUrl);
    if (frame.origin === app.origin) return pathWithinBase(frame.pathname, app.pathname);
    if (!allowedOrigins.includes(frame.origin)) return false;
    // Explicit local development origins are trusted independently of production base paths.
    return frame.origin.startsWith("http://localhost:") || frame.origin.startsWith("http://127.0.0.1:") || frame.origin.startsWith("http://[::1]:");
  } catch {
    return false;
  }
}

module.exports = { isTrustedAppFrame };
