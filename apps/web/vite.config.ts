import {defineConfig, loadEnv} from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({mode}) => {
  const env = loadEnv(mode, ".", "VITE_");
  const runtime = globalThis as typeof globalThis & {
    process?: { env?: Record<string, string | undefined> };
  };
  const isVercelPreview = runtime.process?.env?.VERCEL_ENV === "preview";
  const isDesktopBuild = runtime.process?.env?.VITE_DESKTOP_BUILD === "true";
  const configuredBase = isDesktopBuild
    ? "./"
    : isVercelPreview
      ? "/"
      : env.VITE_BASE_PATH?.trim() || (mode === "production" ? "/odeistudio/" : "/");
  const base = configuredBase === "./" || configuredBase === "/"
    ? configuredBase
    : `/${configuredBase.split("/").filter(Boolean).join("/")}/`;

  return {
    base,
    plugins: [react()],
  };
});
