"""Safe worker admission and lease-fenced execution session.

This coordinator admits one signed job and provides fencing checks around
caller-controlled work. It intentionally does not spawn processes or train.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping

from .contract import EnvelopeReplayGuard, verify_envelope
from .leases import LeaseStore


class WorkerAdmissionError(RuntimeError):
    """A worker job could not be safely admitted."""


def _freeze(value: Any) -> Any:
    """Recursively freeze admitted data so callers cannot rewrite its identity."""
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_freeze(item) for item in value)
    return value


@dataclass(frozen=True)
class WorkerSession:
    payload: Mapping[str, Any]
    owner_id: str
    fencing_token: int


class WorkerCoordinator:
    def __init__(
        self,
        *,
        lease_database: str | Path,
        replay_database: str | Path,
        signing_secret: bytes,
    ):
        self.leases = LeaseStore(lease_database)
        self.replay_guard = EnvelopeReplayGuard(replay_database)
        self.signing_secret = signing_secret

    def admit(
        self,
        envelope: Mapping[str, Any],
        *,
        owner_id: str,
        lease_ttl_seconds: int = 60,
        now: int | None = None,
    ) -> WorkerSession:
        payload = verify_envelope(envelope, self.signing_secret, now=now)
        token = self.leases.claim(
            payload["job_id"], owner_id, lease_ttl_seconds, now=now
        )
        try:
            self.replay_guard.consume(payload, now=now)
        except Exception:
            self.leases.release(payload["job_id"], owner_id, token)
            raise
        return WorkerSession(
            payload=_freeze(payload),
            owner_id=owner_id,
            fencing_token=token,
        )

    def assert_current(self, session: WorkerSession, *, now: int | None = None) -> None:
        self.leases.assert_current(
            session.payload["job_id"], session.owner_id,
            session.fencing_token, now=now,
        )

    def renew(
        self, session: WorkerSession, ttl_seconds: int = 60, *, now: int | None = None
    ) -> None:
        self.leases.renew(
            session.payload["job_id"], session.owner_id,
            session.fencing_token, ttl_seconds, now=now,
        )

    def release(self, session: WorkerSession) -> None:
        self.leases.release(
            session.payload["job_id"], session.owner_id, session.fencing_token
        )
