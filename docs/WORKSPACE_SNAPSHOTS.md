# Safe Workspace Snapshot Ingestion

**Historical initial-design note:** the opening statement below predates the later authenticated execution/snapshot integration. The repository now contains authenticated snapshot ingestion/storage and approved-profile execution routes as documented in [NEXUS Execution API](EXECUTION_API.md) and [Execution Engine](EXECUTION_ENGINE.md). Production object-store topology, retention, backup/restore and staging acceptance remain separate release gates.

This module accepts a bounded ZIP byte stream and extracts it into a fresh, random direct child of a worker-owned workspace root. It never calls ZIP extractall and never trusts archive paths.

Controls include compressed archive size, entry count, per-file and aggregate expanded size, compression ratio, supported compression methods, encrypted-entry rejection, normalized case-insensitive duplicate rejection, Windows-reserved path rejection, path traversal and absolute-path rejection, symlink/special-file rejection, file/directory prefix conflict detection, known credential-path exclusions (.env files other than safe templates, VCS/SSH/cloud credential directories, private-key and registry credential files), plus content scanning for common private-key headers, AWS/GitHub/Slack/Google key formats and high-confidence secret assignments, exclusive file creation, no-follow final file opens where supported, content hashing, and cleanup on failure.

The resulting digest is a deterministic manifest digest over sorted normalized relative paths, file sizes and per-file SHA-256 hashes. It is not a digest of the raw ZIP container.

**Historical initial-design limitation (superseded):** this paragraph described the pre-integration validator and must not be read as current route status. The authenticated execution API now validates the archive after verifying the caller, tenant/project/task scope and the separate workspace-upload and code-execution consent requirements, then stores the original archive in MongoDB GridFS with tenant-scoped manifest metadata. The worker extracts into a private worker-owned root and treats the snapshot as immutable sandbox input, not as a writable path on the user's local machine. Production object-store topology, retention/cleanup scheduling, backup/restore and staging acceptance remain open.


## Durable API storage

The authenticated execution API now validates the archive before storing its original bytes in MongoDB GridFS. Tenant-scoped metadata records the content-manifest digest and expiry. Metadata is not TTL-deleted independently of its GridFS blob; scheduled cleanup must remove expired blobs and preserve snapshots still referenced by active runs. See EXECUTION_API.md.


Content scanning is heuristic and intentionally conservative. It catches common high-confidence formats but cannot prove that a workspace contains no secrets. Production deployments still need a managed DLP/secret-scanning policy and operator review; do not treat this scanner as a substitute for secret management.
