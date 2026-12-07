"""Lease-owning worker supervisor for durable NEXUS parallel jobs."""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from pymongo.errors import PyMongoError

from odei_api.services.parallel_jobs import (
    MongoParallelJobStore,
    ParallelJob,
    ParallelJobConflict,
)

logger = logging.getLogger(__name__)


class RetryableParallelJobError(RuntimeError):
    """A transient dependency failure that may be retried within the job budget."""


JobHandler = Callable[
    [
        ParallelJob,
        dict[str, Any],
        dict[str, Any] | None,
        Callable[[dict[str, Any]], Awaitable[None]],
        Callable[[], Awaitable[bool]],
    ],
    Awaitable[dict[str, Any] | None],
]


class ParallelJobWorker:
    """Run one job with heartbeat, checkpoint restore, cancellation and bounded retries."""

    def __init__(
        self,
        store: MongoParallelJobStore,
        *,
        worker_id: str,
        handler: JobHandler,
        lease_seconds: int = 60,
        heartbeat_seconds: int = 15,
        retry_base_seconds: int = 5,
        heartbeats: Any | None = None,
    ) -> None:
        if not 5 <= lease_seconds <= 600:
            raise ValueError("lease_seconds must be between 5 and 600")
        if not 1 <= heartbeat_seconds < lease_seconds:
            raise ValueError("heartbeat_seconds must be positive and shorter than the lease")
        if not 0 <= retry_base_seconds <= 300:
            raise ValueError("retry_base_seconds must be between 0 and 300")
        if not callable(handler):
            raise TypeError("handler must be callable")
        self.store = store
        self.worker_id = worker_id
        self.handler = handler
        self.lease_seconds = lease_seconds
        self.heartbeat_seconds = heartbeat_seconds
        self.retry_base_seconds = retry_base_seconds
        self.heartbeats = heartbeats

    async def run_once(self) -> str | None:
        job = await self.store.claim_next(
            worker_id=self.worker_id, lease_seconds=self.lease_seconds,
        )
        if job is None:
            return None
        lease_token = job.lease_token
        if not lease_token:
            logger.error("Claimed parallel job has no lease token (job_id=%s)", job.id)
            return "lease_invalid"

        claimed = await self.store.get_claimed(
            organization_id=job.organization_id, project_id=job.project_id,
            job_id=job.id, worker_id=self.worker_id, lease_token=lease_token,
        )
        if claimed is None:
            return "lease_lost"
        payload = claimed.get("payload", {})
        checkpoint = claimed.get("checkpoint")
        if claimed.get("cancel_requested"):
            # A tombstone can win after lease claim but before handler execution.
            # Propagate cancellation to linked durable work without running user code.
            cancel_before_start = getattr(self.handler, "cancel_before_start", None)
            if (
                isinstance(payload, dict)
                and payload.get("execution_run_id")
                and not callable(cancel_before_start)
            ):
                # A linked durable execution must never be acknowledged as
                # cancelled when this worker was constructed without its
                # cancellation-propagation capability.
                logger.error(
                    "Linked pre-start cancellation handler is unavailable (job_id=%s)",
                    job.id,
                )
                try:
                    await self.store.finish(
                        organization_id=job.organization_id, job_id=job.id,
                        worker_id=self.worker_id, lease_token=lease_token,
                        expected_version=int(claimed["version"]), outcome="failed",
                    )
                except ParallelJobConflict:
                    return "lease_lost"
                return "failed"
            if callable(cancel_before_start):
                if not isinstance(payload, dict):
                    logger.error(
                        "Pre-start cancellation has an invalid linked payload (job_id=%s)",
                        job.id,
                    )
                    try:
                        await self.store.finish(
                            organization_id=job.organization_id, job_id=job.id,
                            worker_id=self.worker_id, lease_token=lease_token,
                            expected_version=int(claimed["version"]), outcome="failed",
                        )
                    except ParallelJobConflict:
                        return "lease_lost"
                    return "failed"
                try:
                    await cancel_before_start(job, payload, checkpoint)
                except ParallelJobConflict:
                    return "lease_lost"
                except (RetryableParallelJobError, PyMongoError) as exc:
                    logger.warning(
                        "Could not propagate pre-start cancellation (job_id=%s, error=%s)",
                        job.id, type(exc).__name__,
                    )
                    return "cancel_pending"
                except (ValueError, TypeError, KeyError) as exc:
                    # A rejected or malformed linked reference is not proof that
                    # the durable NEXUS execution was cancelled. Never acknowledge
                    # the parent job as cancelled when propagation did not succeed.
                    logger.error(
                        "Pre-start cancellation could not be confirmed (job_id=%s, error=%s)",
                        job.id, type(exc).__name__,
                    )
                    try:
                        await self.store.finish(
                            organization_id=job.organization_id, job_id=job.id,
                            worker_id=self.worker_id, lease_token=lease_token,
                            expected_version=int(claimed["version"]), outcome="failed",
                        )
                    except ParallelJobConflict:
                        return "lease_lost"
                    return "failed"
            try:
                await self.store.finish(
                    organization_id=job.organization_id, job_id=job.id,
                    worker_id=self.worker_id, lease_token=lease_token,
                    expected_version=int(claimed["version"]), outcome="cancelled",
                )
            except ParallelJobConflict:
                return "lease_lost"
            return "cancelled"
        if not isinstance(payload, dict):
            await self._finish(job, lease_token, job.version, "failed")
            return "failed"

        current_version = int(claimed["version"])
        stopped = asyncio.Event()
        heartbeat_task = asyncio.create_task(self._heartbeat(job, lease_token, stopped))
        outcome = "failed"
        retry_delay: int | None = None
        shutdown_cancelled = False
        await self._publish_heartbeat("busy")

        async def save_checkpoint(value: dict[str, Any]) -> None:
            nonlocal current_version
            if stopped.is_set():
                # A cancellation signal stops heartbeats; allow the handler to
                # observe it, but never persist another checkpoint.
                cancelled = await self.store.cancellation_requested(
                    organization_id=job.organization_id, job_id=job.id,
                    worker_id=self.worker_id, lease_token=lease_token,
                )
                if cancelled:
                    return
                raise ParallelJobConflict("worker lost its lease")
            saved = await self.store.checkpoint(
                organization_id=job.organization_id, job_id=job.id,
                worker_id=self.worker_id, lease_token=lease_token,
                expected_version=current_version, checkpoint=value,
            )
            current_version = saved.version

        async def cancellation_requested() -> bool:
            cancelled = await self.store.cancellation_requested(
                organization_id=job.organization_id, job_id=job.id,
                worker_id=self.worker_id, lease_token=lease_token,
            )
            if stopped.is_set() and not cancelled:
                raise ParallelJobConflict("worker no longer owns its lease")
            return cancelled

        try:
            result = await self.handler(
                job, payload, checkpoint, save_checkpoint, cancellation_requested,
            )
            cancelled = await cancellation_requested()
            outcome = (
                "cancelled"
                if cancelled or (isinstance(result, dict) and result.get("outcome") == "cancelled")
                else "completed"
            )
        except (RetryableParallelJobError, PyMongoError) as exc:
            retry_delay = min(
                900, self.retry_base_seconds * (2 ** max(0, job.attempt - 1)),
            )
            logger.warning(
                "Parallel job dependency failed transiently (job_id=%s, error=%s)",
                job.id, type(exc).__name__,
            )
        except asyncio.CancelledError:
            # Process shutdown is not a user cancellation. Release for another worker.
            retry_delay = 0
            shutdown_cancelled = True
        except ParallelJobConflict:
            outcome = "lease_lost"
        except (OSError, RuntimeError, ValueError, TypeError, KeyError) as exc:
            logger.warning(
                "Parallel job handler failed (job_id=%s, error=%s)",
                job.id, type(exc).__name__,
            )
            outcome = "failed"
        finally:
            # Signal the heartbeat loop and let its owned stop waiter finish
            # naturally. Cancelling the parent task here races child-waiter
            # cleanup on Windows/Python 3.10 and can strand worker shutdown.
            stopped.set()
            await heartbeat_task
            await self._publish_heartbeat("idle")

        try:
            if retry_delay is not None:
                await self.store.retry(
                    organization_id=job.organization_id, job_id=job.id,
                    worker_id=self.worker_id, lease_token=lease_token,
                    expected_version=current_version, delay_seconds=retry_delay,
                )
                if shutdown_cancelled:
                    raise asyncio.CancelledError
                return "retry_scheduled"
            if outcome == "lease_lost":
                return outcome
            await self.store.finish(
                organization_id=job.organization_id, job_id=job.id,
                worker_id=self.worker_id, lease_token=lease_token,
                expected_version=current_version, outcome=outcome,
            )
        except ParallelJobConflict:
            logger.warning("Parallel job finalization lost lease ownership (job_id=%s)", job.id)
            return "lease_lost"
        return outcome

    async def _publish_heartbeat(self, status: str) -> None:
        if self.heartbeats is None:
            return
        try:
            await self.heartbeats.heartbeat(worker_id=self.worker_id, status=status)
        except Exception as exc:  # noqa: BLE001 - telemetry failures must not stop execution
            logger.warning("Parallel worker heartbeat failed (error=%s)", type(exc).__name__)

    async def _finish(
        self, job: ParallelJob, lease_token: str, expected_version: int, outcome: str,
    ) -> None:
        await self.store.finish(
            organization_id=job.organization_id, job_id=job.id,
            worker_id=self.worker_id, lease_token=lease_token,
            expected_version=expected_version, outcome=outcome,
        )

    async def _heartbeat(
        self, job: ParallelJob, lease_token: str, stopped: asyncio.Event,
    ) -> None:
        # Keep one waiter alive for the whole heartbeat loop. Recreating an
        # Event.wait() coroutine under wait_for() for every interval can race
        # with task cancellation on Python 3.10 when shutdown sets ``stopped``
        # at the same time as the timeout expires. asyncio.wait() leaves this
        # waiter untouched on timeout and lets the finally block own cleanup.
        stop_waiter = asyncio.create_task(stopped.wait())
        try:
            while not stopped.is_set():
                done, _ = await asyncio.wait(
                    {stop_waiter}, timeout=self.heartbeat_seconds,
                )
                if stop_waiter in done or stopped.is_set():
                    return
                try:
                    await self.store.heartbeat(
                        organization_id=job.organization_id, job_id=job.id,
                        worker_id=self.worker_id, lease_token=lease_token,
                        lease_seconds=self.lease_seconds,
                    )
                except (ParallelJobConflict, PyMongoError):
                    stopped.set()
                    return
        finally:
            if not stop_waiter.done():
                stop_waiter.cancel()
                try:
                    await stop_waiter
                except asyncio.CancelledError:
                    pass

    async def serve(self, *, idle_seconds: float = 1.0) -> None:
        if not 0.1 <= idle_seconds <= 30:
            raise ValueError("idle_seconds must be between 0.1 and 30")
        try:
            await self._publish_heartbeat("idle")
            while True:
                try:
                    result = await self.run_once()
                except (PyMongoError, OSError) as exc:
                    logger.warning(
                        "Parallel worker storage unavailable (error=%s)",
                        type(exc).__name__,
                    )
                    await asyncio.sleep(max(idle_seconds, 2.0))
                    continue
                if result is None:
                    await asyncio.sleep(idle_seconds)
        finally:
            if self.heartbeats is not None:
                try:
                    await self.heartbeats.mark_stopped(worker_id=self.worker_id)
                except Exception as exc:  # noqa: BLE001 - shutdown telemetry must never mask worker cleanup
                    logger.warning("Parallel worker shutdown heartbeat failed (error=%s)", type(exc).__name__)
