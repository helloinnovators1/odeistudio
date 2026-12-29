import {defineConfig, loadEnv, type Plugin} from "vite";
import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";

function verifyMonacoDomPurifyBuildGraph(): Plugin {
  const monacoVendorPath = fileURLToPath(
    import.meta.resolve("monaco-editor/base/browser/dompurify/dompurify.js"),
  );
  const patchedDomPurifyPath = fileURLToPath(import.meta.resolve("dompurify"));
  const normalize = (value: string) => value.split("?")[0].replaceAll(String.fromCharCode(92), "/");

  return {
    name: "odei-verify-monaco-dompurify-build-graph",
    apply: "build" as const,
    generateBundle() {
      const moduleIds = [...this.getModuleIds()];
      const vendorId = moduleIds.find((id) => normalize(id) === normalize(monacoVendorPath));
      if (!vendorId) {
        throw new Error("Monaco DOMPurify module is absent from the production bundle graph");
      }

      const vendorInfo = this.getModuleInfo(vendorId);
      const imports = vendorInfo?.importedIds ?? [];
      const patchedImportId = imports.find(
        (id) => normalize(id) === normalize(patchedDomPurifyPath),
      );
      if (!patchedImportId || !this.getModuleInfo(patchedImportId)) {
        throw new Error(
          "Monaco production bundle does not resolve its sanitizer through the patched npm DOMPurify module",
        );
      }
    },
  };
}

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
    plugins: [react(), verifyMonacoDomPurifyBuildGraph()],
  };
});
