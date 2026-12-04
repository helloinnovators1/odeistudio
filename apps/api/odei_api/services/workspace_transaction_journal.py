"""Durable, crash-recoverable journal for approved workspace patch batches.

The journal stores bounded before-images only in a private local state directory.
It never resolves workspace paths or performs filesystem writes itself; callers
must recover through the retained native workspace handle and hash-guarded patch
primitive. A pending record is durable before the first workspace mutation.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import sqlite3
import stat
import time
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any

MAX_FILES = 20
MAX_TOTAL_BYTES = 5 * 1024 * 1024
_SCHEMA = """
CREATE TABLE IF NOT EXISTS patch_transactions (
    transaction_id TEXT PRIMARY KEY,
    root_key TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('pending', 'committed', 'recovered', 'conflict')),
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    payload_json TEXT NOT NULL,
    receipt_json TEXT
);
CREATE INDEX IF NOT EXISTS patch_transactions_root_state
    ON patch_transactions(root_key, state, created_at);
"""
_LEASE_SCHEMA = """
CREATE TABLE IF NOT EXISTS workspace_lifecycle (
    root_key TEXT PRIMARY KEY,
    state TEXT NOT NULL CHECK (state IN ('active', 'deleting')),
    updated_at REAL NOT NULL
);
"""


class WorkspaceJournalError(RuntimeError):
    """The durable workspace journal is unavailable or inconsistent."""


class WorkspaceJournalConflict(WorkspaceJournalError):
    """A pending transaction cannot be safely recovered without overwriting edits."""


def default_journal_path() -> Path:
    """Return the per-user companion state path without creating it."""
    if os.name == "nt":
        base = os.getenv("LOCALAPPDATA") or os.getenv("APPDATA")
        if not base:
            raise WorkspaceJournalError("A per-user application data directory is unavailable")
        return Path(base) / "ODEI" / "companion" / "workspace-journal.sqlite3"
    base = os.getenv("XDG_STATE_HOME")
    root = Path(base).expanduser() if base else Path.home() / ".local" / "state"
    return root / "odei" / "companion" / "workspace-journal.sqlite3"


def workspace_root_key(selected_path: str | os.PathLike[str], identity: str) -> str:
    """Hash a canonical selected-root locator and native identity; never persist its path."""
    if not isinstance(identity, str) or not identity or len(identity) > 512:
        raise ValueError("A bounded native workspace identity is required")
    canonical = os.path.normcase(os.path.abspath(os.path.expanduser(os.fspath(selected_path))))
    material = (os.name + "\\0" + canonical + "\\0" + identity).encode("utf-8", "strict")
    return hashlib.sha256(material).hexdigest()


class DurableWorkspaceJournal:
    """SQLite-backed write-ahead journal with FULL synchronous durability."""

    def __init__(self, path: str | os.PathLike[str]):
        self.path = Path(path).expanduser()
        self._prepare_parent()
        self._initialize()

    def _prepare_parent(self) -> None:
        parent = self.path.parent
        parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if os.name != "nt":
            metadata = os.lstat(parent)
            if not stat.S_ISDIR(metadata.st_mode) or stat.S_ISLNK(metadata.st_mode):
                raise WorkspaceJournalError("Journal state directory is not a safe directory")
            os.chmod(parent, 0o700)
        if self.path.is_symlink():
            raise WorkspaceJournalError("Journal database must not be a symbolic link")
        if self.lease_path.is_symlink():
            raise WorkspaceJournalError("Workspace lease database must not be a symbolic link")

    @property
    def lease_path(self) -> Path:
        """Separate SQLite file so a filesystem lease never blocks journal writes."""
        return self.path.with_name(f"{self.path.stem}.leases.sqlite3")

    def _connect(self) -> sqlite3.Connection:
        if self.path.is_symlink():
            raise WorkspaceJournalError("Journal database must not be a symbolic link")
        connection = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout = 10000")
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA synchronous = FULL")
        if os.name != "nt":
            os.chmod(self.path, 0o600)
        return connection

    def _lease_connect(self) -> sqlite3.Connection:
        """Connect to the durable lifecycle registry (not held during file writes)."""
        if self.lease_path.is_symlink():
            raise WorkspaceJournalError("Workspace lease database must not be a symbolic link")
        connection = sqlite3.connect(self.lease_path, timeout=30, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout = 30000")
        connection.execute("PRAGMA synchronous = FULL")
        if os.name != "nt":
            os.chmod(self.lease_path, 0o600)
        return connection

    def _root_lease_connect(self, root_key: str) -> sqlite3.Connection:
        """Open the independent crash-released lock database for one hashed root."""
        if not isinstance(root_key, str) or re.fullmatch(r"[a-f0-9]{64}", root_key) is None:
            raise ValueError("Workspace root key is invalid")
        path = self.path.with_name(f"{self.path.stem}.leases.{root_key}.sqlite3")
        if path.is_symlink():
            raise WorkspaceJournalError("Workspace root lease database must not be a symbolic link")
        connection = sqlite3.connect(path, timeout=30, isolation_level=None)
        connection.execute("PRAGMA busy_timeout = 30000")
        connection.execute("PRAGMA synchronous = FULL")
        if os.name != "nt":
            os.chmod(path, 0o600)
        return connection

    def _initialize(self) -> None:
        try:
            with closing(self._connect()) as connection:
                connection.execute("PRAGMA journal_mode = WAL")
                connection.executescript(_SCHEMA)
            with closing(self._lease_connect()) as connection:
                connection.execute("PRAGMA journal_mode = WAL")
                connection.executescript(_LEASE_SCHEMA)
        except (OSError, sqlite3.Error) as exc:
            raise WorkspaceJournalError("Could not initialize the durable workspace journal") from exc

    @contextmanager
    def write_lease(self, root_key: str) -> Iterator[None]:
        """Hold a cross-process, crash-released lease for exactly one workspace root.

        The per-root lock database is separate from both the before-image journal
        and the shared lifecycle registry. Its SQLite write lock serializes writers
        and deletion for this root only; other roots use independent lock files.
        """
        connection = self._root_lease_connect(root_key)
        try:
            connection.execute("BEGIN IMMEDIATE")
            with closing(self._lease_connect()) as lifecycle:
                # Preserve the existing active-state record, but commit this short
                # admission check before the filesystem lease is held for its duration.
                lifecycle.execute("BEGIN IMMEDIATE")
                row = lifecycle.execute(
                    "SELECT state FROM workspace_lifecycle WHERE root_key=?", (root_key,)
                ).fetchone()
                if row is None:
                    lifecycle.execute(
                        "INSERT INTO workspace_lifecycle(root_key, state, updated_at) "
                        "VALUES (?, 'active', ?)", (root_key, time.time()),
                    )
                elif row["state"] != "active":
                    lifecycle.rollback()
                    raise WorkspaceJournalError(
                        "Workspace writes are fenced by the deletion barrier"
                    )
                lifecycle.commit()
            yield
            connection.commit()
        except Exception:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    def begin_deletion(self, root_key: str) -> bool:
        """Durably fence new writers after all existing per-root leases drain.

        This internal primitive must only be called after the owner-authorized
        server-side project tombstone has committed. Acquiring this root's lock
        waits for its in-flight writer; unrelated workspace roots remain unlocked.
        The lifecycle tombstone is committed before releasing the root lock, so a
        subsequent writer must observe it and fail closed.
        """
        root_connection = self._root_lease_connect(root_key)
        try:
            root_connection.execute("BEGIN IMMEDIATE")
            with closing(self._lease_connect()) as lifecycle:
                lifecycle.execute("BEGIN IMMEDIATE")
                row = lifecycle.execute(
                    "SELECT state FROM workspace_lifecycle WHERE root_key=?", (root_key,)
                ).fetchone()
                if row is not None and row["state"] == "deleting":
                    lifecycle.commit()
                    root_connection.commit()
                    return False
                lifecycle.execute(
                    "INSERT INTO workspace_lifecycle(root_key, state, updated_at) VALUES (?, 'deleting', ?) "
                    "ON CONFLICT(root_key) DO UPDATE SET state='deleting', updated_at=excluded.updated_at",
                    (root_key, time.time()),
                )
                lifecycle.commit()
            root_connection.commit()
            return True
        except Exception:
            if root_connection.in_transaction:
                root_connection.rollback()
            raise
        finally:
            root_connection.close()

    def lifecycle_state(self, root_key: str) -> str | None:
        """Return lifecycle state for an exact workspace identity."""
        if not isinstance(root_key, str) or re.fullmatch(r"[a-f0-9]{64}", root_key) is None:
            raise ValueError("Workspace root key is invalid")
        try:
            with closing(self._lease_connect()) as connection:
                row = connection.execute(
                    "SELECT state FROM workspace_lifecycle WHERE root_key=?", (root_key,)
                ).fetchone()
        except sqlite3.Error as exc:
            raise WorkspaceJournalError("Could not read workspace lifecycle state") from exc
        return row["state"] if row else None

    @staticmethod
    def _validate_payload(files: list[dict[str, Any]], before_images: list[str | None]) -> str:
        """Validate the complete write-ahead manifest before persisting any source text."""
        if not isinstance(files, list) or not 1 <= len(files) <= MAX_FILES:
            raise ValueError("A journal transaction must contain between 1 and 20 files")
        if not isinstance(before_images, list) or len(files) != len(before_images):
            raise ValueError("Every journaled file must have exactly one before-image")
        from odei_api.services.patch_proposals import validate_patch_path

        aggregate_bytes = 0
        normalized = []
        seen_paths: set[str] = set()
        for item, before in zip(files, before_images, strict=True):
            if not isinstance(item, dict) or set(item) != {
                "path", "operation", "base_sha256", "result_sha256", "content",
            }:
                raise ValueError("Journal patch fields are invalid")
            if not isinstance(item["path"], str) or len(item["path"]) > 1024:
                raise ValueError("Journal patch path is invalid")
            try:
                validate_patch_path(item["path"])
            except (TypeError, ValueError) as exc:
                raise ValueError("Journal patch path is invalid") from exc
            path_key = item["path"].casefold()
            if path_key in seen_paths:
                raise ValueError("Journal transaction contains duplicate paths")
            seen_paths.add(path_key)

            operation = item["operation"]
            base_hash = item["base_sha256"]
            result_hash = item["result_sha256"]
            content = item["content"]
            if before is not None and not isinstance(before, str):
                raise ValueError("Journal before-image must be UTF-8 text or null")
            if content is not None and not isinstance(content, str):
                raise ValueError("Journal patch content must be UTF-8 text or null")
            for value in (before, content):
                if value is not None:
                    try:
                        encoded = value.encode("utf-8", errors="strict")
                    except UnicodeEncodeError as exc:
                        raise ValueError("Journal content must be valid UTF-8") from exc
                    if "\x00" in value or len(encoded) > 1_048_576:
                        raise ValueError("Journal content is binary or exceeds the per-file limit")
                    aggregate_bytes += len(encoded)

            def valid_hash(value: Any) -> bool:
                return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None
            before_hash = (
                hashlib.sha256(before.encode("utf-8")).hexdigest()
                if before is not None else None
            )
            content_hash = (
                hashlib.sha256(content.encode("utf-8")).hexdigest()
                if content is not None else None
            )
            if operation == "create":
                valid = (
                    before is None and base_hash is None and content is not None
                    and valid_hash(result_hash) and result_hash == content_hash
                )
            elif operation == "update":
                valid = (
                    before is not None and valid_hash(base_hash) and base_hash == before_hash
                    and content is not None and valid_hash(result_hash) and result_hash == content_hash
                )
            elif operation == "delete":
                valid = (
                    before is not None and valid_hash(base_hash) and base_hash == before_hash
                    and content is None and result_hash is None
                )
            else:
                valid = False
            if not valid:
                raise ValueError("Journal patch operation or content hashes are inconsistent")
            normalized.append({"patch": item, "before": before})

        if aggregate_bytes > MAX_TOTAL_BYTES:
            raise ValueError("Journal transaction exceeds the aggregate before-image and patch limit")
        return json.dumps(normalized, ensure_ascii=False, separators=(",", ":"))

    def prepare(
        self, root_key: str, files: list[dict[str, Any]], before_images: list[str | None]
    ) -> str:
        """Commit the complete write-ahead record before any target file is changed."""
        if not isinstance(root_key, str) or len(root_key) != 64:
            raise ValueError("Workspace root key is invalid")
        payload = self._validate_payload(files, before_images)
        transaction_id = secrets.token_urlsafe(24)
        now = time.time()
        try:
            with closing(self._connect()) as connection:
                connection.execute(
                    "INSERT INTO patch_transactions "
                    "(transaction_id, root_key, state, created_at, updated_at, payload_json) "
                    "VALUES (?, ?, 'pending', ?, ?, ?)",
                    (transaction_id, root_key, now, now, payload),
                )
        except sqlite3.Error as exc:
            raise WorkspaceJournalError("Could not durably prepare workspace transaction") from exc
        return transaction_id

    def finish(self, transaction_id: str, *, state: str, receipt: dict[str, Any]) -> None:
        """Persist a terminal transaction state and compact away source before-images."""
        if state not in {"committed", "recovered", "conflict"}:
            raise ValueError("Journal terminal state is invalid")
        receipt_json = json.dumps(receipt, ensure_ascii=False, separators=(",", ":"))
        if len(receipt_json.encode("utf-8")) > 64 * 1024:
            raise ValueError("Transaction receipt exceeds its size limit")
        try:
            with closing(self._connect()) as connection:
                cursor = connection.execute(
                    "UPDATE patch_transactions SET state=?, updated_at=?, "
                    "payload_json=CASE WHEN ?='conflict' THEN payload_json ELSE '[]' END, "
                    "receipt_json=? WHERE transaction_id=? AND state IN ('pending', 'conflict')",
                    (state, time.time(), state, receipt_json, transaction_id),
                )
                if cursor.rowcount != 1:
                    raise WorkspaceJournalError("Pending transaction was not found")
        except sqlite3.Error as exc:
            raise WorkspaceJournalError("Could not finalize workspace transaction") from exc

    def pending(self, root_key: str) -> list[dict[str, Any]]:
        """Return verified pending records for one exact selected workspace identity."""
        try:
            with closing(self._connect()) as connection:
                rows = connection.execute(
                    "SELECT transaction_id, payload_json FROM patch_transactions "
                    "WHERE root_key=? AND state IN ('pending', 'conflict') ORDER BY created_at",
                    (root_key,),
                ).fetchall()
        except sqlite3.Error as exc:
            raise WorkspaceJournalError("Could not read pending workspace transactions") from exc
        results = []
        for row in rows:
            try:
                payload = json.loads(row["payload_json"])
                if not isinstance(payload, list) or not 1 <= len(payload) <= MAX_FILES:
                    raise ValueError("invalid payload")
                for entry in payload:
                    if not isinstance(entry, dict) or set(entry) != {"patch", "before"}:
                        raise ValueError("invalid entry")
                results.append({"transaction_id": row["transaction_id"], "files": payload})
            except (TypeError, ValueError, json.JSONDecodeError) as exc:
                raise WorkspaceJournalError("Pending workspace journal record is corrupt") from exc
        return results

    def receipt(self, root_key: str, transaction_id: str) -> dict[str, Any] | None:
        """Read one transaction receipt only within the matching selected root."""
        if not isinstance(transaction_id, str) or not 1 <= len(transaction_id) <= 128:
            raise ValueError("Transaction ID is invalid")
        try:
            with closing(self._connect()) as connection:
                row = connection.execute(
                    "SELECT state, receipt_json FROM patch_transactions "
                    "WHERE root_key=? AND transaction_id=?",
                    (root_key, transaction_id),
                ).fetchone()
        except sqlite3.Error as exc:
            raise WorkspaceJournalError("Could not read workspace transaction receipt") from exc
        if row is None:
            return None
        receipt = json.loads(row["receipt_json"]) if row["receipt_json"] else None
        return {"transaction_id": transaction_id, "state": row["state"], "receipt": receipt}

    def close(self) -> None:
        """Connections are short-lived; provided for lifecycle symmetry."""

