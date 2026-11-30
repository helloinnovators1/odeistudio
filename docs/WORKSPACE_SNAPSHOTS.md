# Safe Workspace Snapshot Ingestion

This module accepts a bounded ZIP byte stream and extracts it into a fresh, random direct child of a worker-owned workspace root. It never calls ZIP extractall and never trusts archive paths.

Controls include compressed archive size, entry count, per-file and aggregate expanded size, compression ratio, supported compression methods, encrypted-entry rejection, normalized case-insensitive duplicate rejection, Windows-reserved path rejection, path traversal and absolute-path rejection, symlink/special-file rejection, file/directory prefix conflict detection, known credential-path exclusions (.env files other than safe templates, VCS/SSH/cloud credential directories, private-key and registry credential files), plus content scanning for common private-key headers, AWS/GitHub/Slack/Google key formats and high-confidence secret assignments, exclusive file creation, no-follow final file opens where supported, content hashing, and cleanup on failure.

The resulting digest is a deterministic manifest digest over sorted normalized relative paths, file sizes and per-file SHA-256 hashes. It is not a digest of the raw ZIP container.

This module is not yet wired to an authenticated upload route or object store. The caller must enforce explicit user consent, tenant/project authorization, approved workspace version and retention policy. The worker root must be private to the worker process. The snapshot is an input to a disposable sandbox, not a writable path on the user's local machine.


## Durable API storage

The authenticated execution API now validates the archive before storing its original bytes in MongoDB GridFS. Tenant-scoped metadata records the content-manifest digest and expiry. Metadata is not TTL-deleted independently of its GridFS blob; scheduled cleanup must remove expired blobs and preserve snapshots still referenced by active runs. See EXECUTION_API.md.


Content scanning is heuristic and intentionally conservative. It catches common high-confidence formats but cannot prove that a workspace contains no secrets. Production deployments still need a managed DLP/secret-scanning policy and operator review; do not treat this scanner as a substitute for secret management.
### Crash recovery for GridFS uploads

The API creates a durable, tenant/project-scoped upload intent in the same transaction as the project write fence **before** starting the non-transactional GridFS upload. The GridFS file metadata carries that intent ID. After the upload completes, the snapshot metadata and the intent's committed state are written atomically in a MongoDB transaction.

The long-lived snapshot-retention worker runs bounded upload-intent reconciliation before expiry cleanup:

- A completed GridFS `files` record is matched against its intent's snapshot, tenant, project, task, digest and byte-length fields.
- The blob is read and its byte length and SHA-256 are verified before recovery.
- For an active project, the reconciler atomically publishes the missing snapshot metadata and completes the intent.
- For a project with a committed deletion tombstone, the unpublished blob and intent are discarded.
- Mismatched or corrupt records are quarantined and are not silently published or deleted.
- Claiming and state transitions are conditional so a concurrent uploader and reconciler cannot both publish the same intent.

**Known boundary:** an upload interrupted before GridFS creates its completed `files` record may leave incomplete GridFS chunks and a pending intent. The reconciler intentionally leaves these untouched because an upload may still be in flight; safe chunk reaping requires a separately coordinated upload lease and worker-shutdown contract. Do not run an unscoped age-based GridFS chunk purge.

This recovery path does not expose or enable project deletion. Owner authorization, the server-to-companion deletion command, durable companion barrier, active-run/parallel-job/merge drain, and full resumable cleanup acceptance remain separate release gates.
