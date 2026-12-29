import {defineConfig, loadEnv, type Plugin} from "vite";
import react from "@vitejs/plugin-react";

function resolvedModulePath(specifier: string): string {
  const resolved = new URL(import.meta.resolve(specifier));
  if (resolved.protocol !== "file:") {
    throw new Error(`Expected a file URL while resolving ${specifier}`);
  }
  const pathname = decodeURIComponent(resolved.pathname);
  return pathname.startsWith("/") && /^[A-Za-z]:/.test(pathname.slice(1)) ? pathname.slice(1) : pathname;
}

function verifyMonacoDomPurifyBuildGraph(): Plugin {
  const monacoVendorPath = resolvedModulePath(
    "monaco-editor/base/browser/dompurify/dompurify.js",
  );
  const patchedDomPurifyPath = resolvedModulePath("dompurify");
  const normalize = (value: string) => value.split("?")[0].replaceAll(String.fromCharCode(92), "/");

  return {
    name: "odei-verify-monaco-dompurify-build-graph",
    apply: "build" as const,
    generateBundle(_options, bundle) {
      const moduleIds = [...this.getModuleIds()];
      const normalizedVendorPath = normalize(monacoVendorPath);
      const vendorId = moduleIds.find((id) => {
        const candidate = normalize(id);
        return candidate === normalizedVendorPath
          || candidate.endsWith("/monaco-editor/esm/vs/base/browser/dompurify/dompurify.js");
      });
      if (!vendorId) {
        const relevantModules = moduleIds.filter((id) => /monaco|dompurify/i.test(id));
        throw new Error(
          `Monaco DOMPurify module is absent from the production bundle graph; related modules: ${relevantModules.join(", ") || "none"}`,
        );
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

      const renderedModuleIds = Object.values(bundle)
        .filter((output) => output.type === "chunk")
        .flatMap((output) =>
          Object.entries(output.modules)
            .filter(([, module]) => module.renderedLength > 0)
            .map(([id]) => normalize(id)),
        );
      // Rollup may inline a pure re-export wrapper and report renderedLength=0
      // for that wrapper even though its patched dependency is emitted. Verify
      // graph reachability from a rendered Monaco consumer instead of requiring
      // the wrapper to survive as a standalone chunk module.
      const patchedRendered = renderedModuleIds.includes(normalize(patchedImportId));
      const renderedMonacoConsumer = (vendorInfo?.importers ?? []).some((id) =>
        renderedModuleIds.includes(normalize(id)),
      );
      if (!patchedRendered || !renderedMonacoConsumer) {
        const renderedSanitizerModules = renderedModuleIds.filter((id) => /monaco|dompurify/i.test(id));
        throw new Error(
          [
            "Patched Monaco DOMPurify dependency is not reachable from rendered production code.",
            `patchedRendered=${patchedRendered}; renderedMonacoConsumer=${renderedMonacoConsumer}`,
            `vendorId=${vendorId}`,
            `patchedImportId=${patchedImportId}`,
            `vendorImporters=${(vendorInfo?.importers ?? []).join(", ") || "none"}`,
            `renderedSanitizerModules=${renderedSanitizerModules.join(", ") || "none"}`,
          ].join("\\n"),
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
