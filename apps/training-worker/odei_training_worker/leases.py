"""SQLite-backed local fencing tokens for a single worker host.

Released and expired rows are retained so fencing tokens are never reused.
This is single-host coordination only; multi-host claims require a shared
transactional lease service with equivalent compare-and-set semantics.
"""
from __future__ import annotations

import sqlite3
import time
from pathlib import Path


class LeaseError(RuntimeError):
    """Lease ownership or fencing validation failed."""


def _validate_ttl(ttl_seconds: int) -> None:
    if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or not 1 <= ttl_seconds <= 3600:
        raise LeaseError("lease TTL must be between 1 and 3600 seconds")


def _validate_identity(job_id: str, owner_id: str) -> None:
    if (
        not isinstance(job_id, str) or not job_id.strip() or len(job_id) > 128
        or not isinstance(owner_id, str) or not owner_id.strip() or len(owner_id) > 128
    ):
        raise LeaseError("invalid lease identity")


def _validate_fencing_token(fencing_token: int) -> None:
    if isinstance(fencing_token, bool) or not isinstance(fencing_token, int) or fencing_token < 1:
        raise LeaseError("invalid lease fencing token")


def _current_time(now: int | None) -> int:
    if now is None:
        return int(time.time())
    if isinstance(now, bool) or not isinstance(now, int) or now < 0:
        raise LeaseError("invalid lease clock value")
    return now


class LeaseStore:
    def __init__(self, database: str | Path):
        self.database = str(database)
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS worker_leases (
                    job_id TEXT PRIMARY KEY,
                    fencing_token INTEGER NOT NULL,
                    owner_id TEXT NOT NULL,
                    expires_at INTEGER NOT NULL
                )
            """)

    def _connect(self):
        connection = sqlite3.connect(self.database, timeout=10, isolation_level="IMMEDIATE")
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA synchronous=FULL")
        return connection

    def claim(self, job_id: str, owner_id: str, ttl_seconds: int, *, now: int | None = None) -> int:
        _validate_identity(job_id, owner_id)
        _validate_ttl(ttl_seconds)
        current = _current_time(now)
        with self._connect() as connection:
            row = connection.execute(
                "SELECT fencing_token, expires_at FROM worker_leases WHERE job_id=?",
                (job_id,),
            ).fetchone()
            if row and row[1] > current:
                raise LeaseError("job already has an active lease")
            token = (row[0] + 1) if row else 1
            connection.execute("""
                INSERT INTO worker_leases(job_id, fencing_token, owner_id, expires_at)
                VALUES(?, ?, ?, ?)
                ON CONFLICT(job_id) DO UPDATE SET
                    fencing_token=excluded.fencing_token,
                    owner_id=excluded.owner_id,
                    expires_at=excluded.expires_at
            """, (job_id, token, owner_id, current + ttl_seconds))
            return token

    def renew(self, job_id: str, owner_id: str, fencing_token: int, ttl_seconds: int, *, now: int | None = None) -> None:
        _validate_identity(job_id, owner_id)
        _validate_fencing_token(fencing_token)
        _validate_ttl(ttl_seconds)
        current = _current_time(now)
        with self._connect() as connection:
            result = connection.execute("""
                UPDATE worker_leases SET expires_at=?
                WHERE job_id=? AND owner_id=? AND fencing_token=? AND expires_at>?
            """, (current + ttl_seconds, job_id, owner_id, fencing_token, current))
            if result.rowcount != 1:
                raise LeaseError("lease lost; stale worker is fenced")

    def assert_current(self, job_id: str, owner_id: str, fencing_token: int, *, now: int | None = None) -> None:
        _validate_identity(job_id, owner_id)
        _validate_fencing_token(fencing_token)
        current = _current_time(now)
        with self._connect() as connection:
            row = connection.execute("""
                SELECT 1 FROM worker_leases
                WHERE job_id=? AND owner_id=? AND fencing_token=? AND expires_at>?
            """, (job_id, owner_id, fencing_token, current)).fetchone()
        if not row:
            raise LeaseError("lease lost; stale worker is fenced")

    def release(self, job_id: str, owner_id: str, fencing_token: int) -> None:
        _validate_identity(job_id, owner_id)
        _validate_fencing_token(fencing_token)
        # Retain the row and fencing token. Deleting it would allow a future
        # claimant to reuse token 1 and could make stale work indistinguishable.
        with self._connect() as connection:
            result = connection.execute("""
                UPDATE worker_leases SET expires_at=0
                WHERE job_id=? AND owner_id=? AND fencing_token=?
            """, (job_id, owner_id, fencing_token))
            if result.rowcount != 1:
                raise LeaseError("cannot release a lease owned by another worker")
