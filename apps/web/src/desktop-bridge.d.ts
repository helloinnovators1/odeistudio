export {};

type ODEIGitFile = { index: string; worktree: string; path: string; staged: boolean; unstaged: boolean; untracked: boolean };
type ODEIGitStatus = { branch: string; clean: boolean; files: ODEIGitFile[] };
type ODEIBrowserState = { url: string; canGoBack: boolean; canGoForward: boolean; loading: boolean };
type ODEIWorkspaceSearchResponse = { workspace_id: string; matches: Array<{ path: string; line: number; snippet: string; content_sha256: string; index_version: string }>; scanned_files: number; bytes_scanned: number; skipped_files: number; truncated: boolean; index_version: string };
declare global {
  interface Window {
    odeiDesktop?: {
      settings: { get(): Promise<{ odidSignInEnabled: boolean }>; setODIDSignIn(enabled: boolean): Promise<{ odidSignInEnabled: boolean }> };
      window: { minimize(): Promise<boolean>; toggleMaximize(): Promise<boolean>; close(): Promise<boolean>; state(): Promise<{ minimized: boolean; maximized: boolean; focused: boolean }> };
      workspace: { select(): Promise<{ name: string } | null>; current(): Promise<{ name: string } | null>; files(): Promise<Array<{ path: string; size: number }>>; searchFiles(query: string, limit?: number): Promise<ODEIWorkspaceSearchResponse>; readFile(path: string): Promise<string>; companionState(): Promise<{ running: boolean; connected: boolean; workspaceId: string | null; workspaceName: string | null; access: "read-only" | "approval-gated"; error: string | null }>; restartCompanion(): Promise<{ running: boolean; connected: boolean; workspaceId: string | null; workspaceName: string | null; access: "read-only" | "approval-gated"; error: string | null }>; stopCompanion(): Promise<{ running: boolean; connected: boolean; workspaceId: string | null; workspaceName: string | null; access: "read-only" | "approval-gated"; error: string | null }>; createApplyChallenge(): Promise<{ workspace_id: string; challenge: string; expires_in: number }>; applyApprovedPatch(request: { organizationId: string; projectId: string; proposalId: string; proposalVersion: number; challenge: string; capability: string; files: Array<{ path: string; operation: "create" | "update" | "delete"; base_sha256: string | null; result_sha256: string | null; content: string | null }> }): Promise<{ workspace_id: string; proposal_id: string; proposal_version: number; applied: true; transaction_id: string; receipt_verified: boolean; transaction_semantics: "durable-write-ahead-journal-with-crash-recovery"; rollback_required: false; files: Array<{ path: string; operation: "create" | "update" | "delete"; applied: true; durability_confirmed: boolean }> }> };
      git: { status(): Promise<ODEIGitStatus>; diff(path?: string): Promise<{ unstaged: string; staged: string }>; stage(paths: string[]): Promise<{ staged: string[] }>; unstage(paths: string[]): Promise<{ unstaged: string[] }>; commit(message: string): Promise<{ commit: string; summary: string }> };
      terminal: { open(options?: { cols?: number; rows?: number }): Promise<{ id: string; cwd: string; shell: string }>; write(id: string, data: string): Promise<boolean>; resize(id: string, cols: number, rows: number): Promise<boolean>; close(id: string): Promise<boolean>; onData(listener: (payload: { id: string; data?: string; exitCode?: number }) => void): () => void };
      browser: { create(): Promise<ODEIBrowserState>; navigate(url: string): Promise<ODEIBrowserState>; back(): Promise<boolean>; forward(): Promise<boolean>; reload(): Promise<boolean>; setBounds(bounds: { x: number; y: number; width: number; height: number }): Promise<boolean>; close(): Promise<boolean>; onState(listener: (state: ODEIBrowserState) => void): () => void };
      openExternal(url: string): Promise<boolean>;
    };
  }
}
