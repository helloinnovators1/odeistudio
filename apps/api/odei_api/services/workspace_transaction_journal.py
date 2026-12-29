"""Durable, crash-recoverable journal for approved workspace patch batches.

The journal stores bounded before-images only in a private local state directory.
It never resolves workspace paths or performs filesystem writes itself; callers
must recover through the retained native workspace handle and hash-guarded patch
primitive. A pending record is durable before the first workspace mutation.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import secrets
import sqlite3
import stat
import time
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any

MAX_FILES = 20
MAX_TOTAL_BYTES = 5 * 1024 * 1024
MAX_RECEIPT_BYTES = 64 * 1024
MAX_JOURNAL_PAYLOAD_BYTES = MAX_TOTAL_BYTES * 6 + MAX_FILES * 4096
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


def _reject_non_finite_json_constant(value: str) -> None:
    raise ValueError(f"Non-finite JSON constant: {value}")


def _parse_finite_json_float(value: str) -> float:
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError("JSON number is outside the finite float range")
    return parsed


def _reject_duplicate_json_object_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON object key: {key}")
        result[key] = value
    return result


def _strict_json_loads(value: Any, *, max_bytes: int) -> Any:
    """Decode bounded UTF-8 JSON without ambiguous keys or non-finite numbers."""
    if not isinstance(value, str):
        raise TypeError("Persisted JSON must be UTF-8 text")
    try:
        if len(value.encode("utf-8")) > max_bytes:
            raise ValueError("Persisted JSON exceeds its size limit")
    except UnicodeEncodeError as exc:
        raise ValueError("Persisted JSON is not valid UTF-8 text") from exc
    return json.loads(
        value,
        parse_constant=_reject_non_finite_json_constant,
        parse_float=_parse_finite_json_float,
        object_pairs_hook=_reject_duplicate_json_object_keys,
    )


class WorkspaceJournalError(RuntimeError):
    """The durable workspace journal is unavailable or inconsistent."""


class WorkspaceJournalConflict(WorkspaceJournalError):
    """A pending transaction cannot be safely recovered without overwriting edits."""


def _validate_root_key(root_key: Any) -> str:
    """Require the canonical lowercase SHA-256 workspace identity."""
    if not isinstance(root_key, str) or re.fullmatch(r"[a-f0-9]{64}", root_key) is None:
        raise ValueError("Workspace root key is invalid")
    return root_key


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


class DurableWorkspaceLease:
    """Cross-process, crash-released exclusive lease for one selected workspace.

    Each root has a separate SQLite lock database. BEGIN IMMEDIATE is held for
    the complete filesystem transaction; the OS releases the lock if the
    companion process exits or crashes. The database file remains as a stable
    lock identity, while no stale owner/expiry record can strand the workspace.
    """

    def __init__(self, directory: str | os.PathLike[str], *, timeout_seconds: float = 30):
        if not 0.1 <= timeout_seconds <= 300:
            raise ValueError("Workspace lease timeout is invalid")
        self.directory = Path(directory).expanduser()
        self.timeout_seconds = timeout_seconds
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        if os.name != "nt":
            metadata = os.lstat(self.directory)
            if not stat.S_ISDIR(metadata.st_mode) or stat.S_ISLNK(metadata.st_mode):
                raise WorkspaceJournalError("Workspace lease directory is not safe")
            os.chmod(self.directory, 0o700)

    @contextmanager
    def acquire(self, root_key: str):
        if not isinstance(root_key, str) or not re.fullmatch(r"[a-f0-9]{64}", root_key):
            raise ValueError("Workspace lease root identity is invalid")
        path = self.directory / f"{root_key}.sqlite3"
        if path.is_symlink():
            raise WorkspaceJournalError("Workspace lease database must not be a symbolic link")
        connection = None
        try:
            connection = sqlite3.connect(
                path, timeout=self.timeout_seconds, isolation_level=None
            )
            connection.execute(
                f"PRAGMA busy_timeout = {int(self.timeout_seconds * 1000)}"
            )
            connection.execute(
                "CREATE TABLE IF NOT EXISTS workspace_lease "
                "(id INTEGER PRIMARY KEY CHECK (id = 1), generation INTEGER NOT NULL)"
            )
            connection.execute(
                "INSERT OR IGNORE INTO workspace_lease (id, generation) VALUES (1, 0)"
            )
            connection.commit()
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                "UPDATE workspace_lease SET generation = generation + 1 WHERE id = 1"
            )
            if os.name != "nt":
                os.chmod(path, 0o600)
            yield
            connection.commit()
        except sqlite3.OperationalError as exc:
            if connection is not None:
                connection.rollback()
            if "locked" in str(exc).casefold() or "busy" in str(exc).casefold():
                raise WorkspaceJournalError(
                    "The selected workspace is busy in another companion process"
                ) from exc
            raise WorkspaceJournalError("Could not acquire the durable workspace lease") from exc
        except Exception:
            if connection is not None:
                connection.rollback()
            raise
        finally:
            if connection is not None:
                connection.close()


def default_lease_directory() -> Path:
    """Return the private per-user directory for cross-process workspace locks."""
    return default_journal_path().parent / "workspace-leases"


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

    def _initialize(self) -> None:
        try:
            with closing(self._connect()) as connection:
                connection.execute("PRAGMA journal_mode = WAL")
                connection.executescript(_SCHEMA)
        except (OSError, sqlite3.Error) as exc:
            raise WorkspaceJournalError("Could not initialize the durable workspace journal") from exc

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
            if any(
                path_key.startswith(existing + "/") or existing.startswith(path_key + "/")
                for existing in seen_paths
            ):
                raise ValueError("Journal transaction contains file/parent path conflicts")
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
        payload_json = json.dumps(normalized, ensure_ascii=False, separators=(",", ":"))
        try:
            if len(payload_json.encode("utf-8")) > MAX_JOURNAL_PAYLOAD_BYTES:
                raise ValueError("Journal transaction exceeds its serialized payload limit")
        except UnicodeEncodeError as exc:
            raise ValueError("Journal payload must be valid UTF-8") from exc
        return payload_json

    def prepare(
        self, root_key: str, files: list[dict[str, Any]], before_images: list[str | None]
    ) -> str:
        """Commit the complete write-ahead record before any target file is changed."""
        root_key = _validate_root_key(root_key)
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
        """Persist transaction progress and compact before-images only after resolution."""
        if state not in {"committed", "recovered", "conflict"}:
            raise ValueError("Journal terminal state is invalid")
        if not isinstance(transaction_id, str) or not 1 <= len(transaction_id) <= 128:
            raise ValueError("Transaction ID is invalid")
        if not isinstance(receipt, dict):
            raise TypeError("Transaction receipt must be an object")
        try:
            receipt_json = json.dumps(
                receipt, ensure_ascii=False, separators=(",", ":"), allow_nan=False
            )
        except (TypeError, ValueError, UnicodeEncodeError) as exc:
            raise ValueError("Transaction receipt must contain finite JSON values") from exc
        if len(receipt_json.encode("utf-8")) > 64 * 1024:
            raise ValueError("Transaction receipt exceeds its size limit")
        try:
            with closing(self._connect()) as connection:
                cursor = connection.execute(
                    "UPDATE patch_transactions SET state=?, updated_at=?, "
                    "payload_json=CASE WHEN ?='conflict' THEN payload_json ELSE '[]' END, "
                    "receipt_json=? WHERE transaction_id=? AND (state='pending' "
                    "OR (state='conflict' AND ? IN ('recovered', 'conflict')))",
                    (state, time.time(), state, receipt_json, transaction_id, state),
                )
                if cursor.rowcount != 1:
                    raise WorkspaceJournalError("Pending transaction was not found or recoverable conflict transition is invalid")
        except sqlite3.Error as exc:
            raise WorkspaceJournalError("Could not finalize workspace transaction") from exc

    def pending(self, root_key: str) -> list[dict[str, Any]]:
        """Return verified pending records for one exact selected workspace identity."""
        root_key = _validate_root_key(root_key)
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
                payload = _strict_json_loads(
                    row["payload_json"], max_bytes=MAX_JOURNAL_PAYLOAD_BYTES
                )
                if not isinstance(payload, list) or not 1 <= len(payload) <= MAX_FILES:
                    raise ValueError("invalid payload")
                patches: list[dict[str, Any]] = []
                before_images: list[str | None] = []
                for entry in payload:
                    if not isinstance(entry, dict) or set(entry) != {"patch", "before"}:
                        raise ValueError("invalid entry")
                    patches.append(entry["patch"])
                    before_images.append(entry["before"])
                # Re-validate the complete persisted manifest on every recovery read.
                # SQLite corruption or local tampering must not bypass path/hash/size checks.
                self._validate_payload(patches, before_images)
                results.append({"transaction_id": row["transaction_id"], "files": payload})
            except (TypeError, ValueError, json.JSONDecodeError, RecursionError) as exc:
                raise WorkspaceJournalError("Pending workspace journal record is corrupt") from exc
        return results

    def receipt(self, root_key: str, transaction_id: str) -> dict[str, Any] | None:
        """Read one transaction receipt only within the matching selected root."""
        root_key = _validate_root_key(root_key)
        if not isinstance(transaction_id, str) or not 1 <= len(transaction_id) <= 128:
            raise ValueError("Transaction ID is invalid")
        try:
            with closing(self._connect()) as connection:
                row = connection.execute(
                    "SELECT state, payload_json, receipt_json FROM patch_transactions "
                    "WHERE root_key=? AND transaction_id=?",
                    (root_key, transaction_id),
                ).fetchone()
        except sqlite3.Error as exc:
            raise WorkspaceJournalError("Could not read workspace transaction receipt") from exc
        if row is None:
            return None
        state = row["state"]
        if state not in {"pending", "committed", "recovered", "conflict"}:
            raise WorkspaceJournalError("Workspace transaction state is corrupt")
        raw_payload = row["payload_json"]
        if not isinstance(raw_payload, str):
            raise WorkspaceJournalError("Workspace transaction payload is corrupt")
        # finish() compacts before-images only after a committed/recovered
        # outcome. A conflict must retain them for a later safe retry.
        if state in {"committed", "recovered"} and raw_payload != "[]":
            raise WorkspaceJournalError("Finalized workspace transaction payload is corrupt")
        if state in {"pending", "conflict"} and raw_payload == "[]":
            raise WorkspaceJournalError("Recoverable workspace transaction payload is missing")
        if state == "pending" and row["receipt_json"] is not None:
            raise WorkspaceJournalError("Pending workspace transaction receipt is corrupt")
        if state != "pending" and row["receipt_json"] is None:
            raise WorkspaceJournalError("Terminal workspace transaction receipt is missing")

        raw_receipt = row["receipt_json"]
        try:
            receipt = (
                _strict_json_loads(raw_receipt, max_bytes=MAX_RECEIPT_BYTES)
                if raw_receipt is not None else None
            )
        except (TypeError, ValueError, json.JSONDecodeError, RecursionError) as exc:
            raise WorkspaceJournalError("Workspace transaction receipt is corrupt") from exc
        if (state == "pending" and receipt is not None) or (
            state != "pending" and not isinstance(receipt, dict)
        ):
            raise WorkspaceJournalError("Workspace transaction receipt is corrupt")
        return {"transaction_id": transaction_id, "state": state, "receipt": receipt}

    def close(self) -> None:
        """Connections are short-lived; provided for lifecycle symmetry."""

