export interface BrowserWorkspaceFile { path: string; size: number }
export interface BrowserDirectoryHandle {
  readonly name: string;
  values(): AsyncIterableIterator<FileSystemHandle>;
  getDirectoryHandle(name: string): Promise<BrowserDirectoryHandle>;
  getFileHandle(name: string): Promise<{ getFile(): Promise<File> }>;
}
type DirectoryPickerWindow = Window & {
  showDirectoryPicker?: (options?: { mode?: "read" | "readwrite" }) => Promise<BrowserDirectoryHandle>;
  showOpenFilePicker?: (options?: { multiple?: boolean }) => Promise<Array<{ getFile(): Promise<File> }>>;
};
const MAX_FILES = 25_000;
const MAX_FILE_BYTES = 2 * 1024 * 1024;
const OMIT_DIRECTORY_NAMES = new Set([".git", "node_modules", ".next", "dist", "build", "coverage"]);
export async function pickBrowserDirectory(): Promise<BrowserDirectoryHandle> {
  const picker = (window as DirectoryPickerWindow).showDirectoryPicker;
  if (!picker) throw new Error("Folder access is not supported by this browser. Use the ODEI Desktop app or connect the local companion.");
  return picker.call(window, { mode: "read" });
}
export async function listBrowserDirectory(handle: BrowserDirectoryHandle): Promise<BrowserWorkspaceFile[]> {
  const files: BrowserWorkspaceFile[] = [];
  async function visit(directory: BrowserDirectoryHandle, prefix: string, depth: number): Promise<void> {
    if (depth > 64) throw new Error("The selected folder is nested too deeply to index safely.");
    for await (const entry of directory.values()) {
      if (entry.kind === "directory") {
        if (OMIT_DIRECTORY_NAMES.has(entry.name)) continue;
        await visit(entry as BrowserDirectoryHandle, prefix ? prefix + "/" + entry.name : entry.name, depth + 1);
      } else if (entry.kind === "file") {
        if (files.length >= MAX_FILES) throw new Error("This folder contains more than 25,000 files. Select a smaller project folder to keep Explorer responsive.");
        const file = await (entry as FileSystemFileHandle).getFile();
        files.push({ path: prefix ? prefix + "/" + entry.name : entry.name, size: file.size });
      }
    }
  }
  await visit(handle, "", 0);
  return files.sort((a, b) => a.path < b.path ? -1 : a.path > b.path ? 1 : 0);
}
export async function readBrowserWorkspaceFile(handle: BrowserDirectoryHandle, path: string, signal?: AbortSignal): Promise<string> {
  const checkAborted = () => {
    if (signal?.aborted) throw new DOMException("The operation was aborted.", "AbortError");
  };
  checkAborted();
  const segments = path.split("/");
  if (!path || path.length > 4096 || segments.some(part => !part || part === "." || part === ".." || part.includes("\\"))) throw new Error("The requested file path is invalid.");
  let directory = handle;
  for (const segment of segments.slice(0, -1)) {
    checkAborted();
    directory = await directory.getDirectoryHandle(segment);
  }
  checkAborted();
  const file = await directory.getFileHandle(segments[segments.length - 1]).then(item => item.getFile());
  checkAborted();
  if (file.size > MAX_FILE_BYTES) throw new Error("This file is larger than the 2 MB browser preview limit. Use the desktop app for large files.");
  const content = await file.text();
  checkAborted();
  return content;
}
export async function pickBrowserFiles(): Promise<Array<{ path: string; content: string; size: number }>> {
  const picker = (window as DirectoryPickerWindow).showOpenFilePicker;
  if (!picker) throw new Error("File picker is not supported by this browser. Use Open Folder or the ODEI Desktop app.");
  const handles = await picker.call(window, { multiple: true });
  const result: Array<{ path: string; content: string; size: number }> = [];
  for (const handle of handles.slice(0, 20)) {
    const file = await handle.getFile();
    if (file.size > MAX_FILE_BYTES) throw new Error(file.name + " exceeds the 2 MB browser preview limit.");
    result.push({ path: file.name, content: await file.text(), size: file.size });
  }
  return result;
}
