import { describe, expect, it } from "vitest";
import { listBrowserDirectory, readBrowserWorkspaceFile, type BrowserDirectoryHandle } from "./browser-workspace";

function fileEntry(name: string, contents: string): FileSystemFileHandle {
  const file = new File([contents], name, { type: "text/plain" });
  return { kind: "file", name, getFile: async () => file } as unknown as FileSystemFileHandle;
}
function directory(name: string, entries: FileSystemHandle[]): BrowserDirectoryHandle {
  return {
    kind: "directory",
    name,
    async *values() { for (const entry of entries) yield entry; },
    async getDirectoryHandle(child: string) {
      const entry = entries.find(item => item.kind === "directory" && item.name === child);
      if (!entry) throw new Error("Directory not found");
      return entry as unknown as BrowserDirectoryHandle;
    },
    async getFileHandle(child: string) {
      const entry = entries.find(item => item.kind === "file" && item.name === child);
      if (!entry) throw new Error("File not found");
      return { getFile: () => (entry as FileSystemFileHandle).getFile() };
    },
  } as unknown as BrowserDirectoryHandle;
}
describe("browser-selected local workspace", () => {
  it("recursively lists the selected directory while excluding generated dependency folders", async () => {
    const src = directory("src", [fileEntry("main.ts", "export {};")]) as unknown as FileSystemDirectoryHandle;
    const deps = directory("node_modules", [fileEntry("ignored.js", "ignored")]) as unknown as FileSystemDirectoryHandle;
    const root = directory("project", [src, deps, fileEntry("README.md", "hello")]);
    await expect(listBrowserDirectory(root)).resolves.toEqual([
      { path: "README.md", size: 5 },
      { path: "src/main.ts", size: 10 },
    ]);
  });
  it("reads only a validated path beneath the selected directory", async () => {
    const src = directory("src", [fileEntry("main.ts", "export {};")]);
    const root = directory("project", [src]);
    await expect(readBrowserWorkspaceFile(root, "src/main.ts")).resolves.toBe("export {};");
    await expect(readBrowserWorkspaceFile(root, "../secrets.txt")).rejects.toThrow("invalid");
    await expect(readBrowserWorkspaceFile(root, "src/../secrets.txt")).rejects.toThrow("invalid");
  });
  it("honors an already-aborted NEXUS context read", async () => {
    const root = directory("project", [fileEntry("README.md", "hello")]);
    const controller = new AbortController();
    controller.abort();
    await expect(readBrowserWorkspaceFile(root, "README.md", controller.signal))
      .rejects.toMatchObject({ name: "AbortError" });
  });
  it("rejects oversized files instead of loading them into the editor", async () => {
    const large = new File(["x".repeat(2 * 1024 * 1024 + 1)], "large.txt");
    const root = directory("project", [{
      kind: "file", name: "large.txt", getFile: async () => large,
    } as unknown as FileSystemFileHandle]);
    await expect(readBrowserWorkspaceFile(root, "large.txt")).rejects.toThrow("2 MB");
  });
});
