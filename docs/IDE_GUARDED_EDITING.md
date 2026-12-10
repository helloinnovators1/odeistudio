# Guarded IDE editing

When the web IDE is paired with the local companion and a workspace is selected,
Monaco permits edits in an in-memory draft. The editor does not write directly
to the workspace.

Each opened tab retains its original file contents separately from its draft.
The status bar distinguishes read-only mode, guarded editing, and unsaved
memory-only drafts. Users can discard a draft to restore the original snapshot.

The Preview patch action compares the draft against the original file snapshot
and requests a preview-only unified diff from the companion. A preview does not
write, approve, stage, or commit files. Applying patches remains disabled until
the governed approval and transactional apply workflow is implemented and
accepted.

Without an authenticated paired companion and selected workspace, Monaco stays
read-only. The native desktop workspace remains read-only in this increment.
