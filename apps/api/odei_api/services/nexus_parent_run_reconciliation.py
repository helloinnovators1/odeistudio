"""Autonomous, transaction-safe recovery for abandoned NEXUS parent runs."""
from __future__ import annotations

import asyncio
import logging
from typing import Any
from uuid import uuid4

logger = logging.getLogger(__name__)


async def reconcile_expired_parent_runs_once(
    *, mongo_client: Any, run_store: Any, grant_store: Any,
    audit_store: Any, batch_size: int = 100,
) -> int:
    """Reconcile one bounded batch; every state, grant and audit change is atomic."""
    candidates = await run_store.list_expired_leases(limit=batch_size)
    reconciled_count = 0
    for candidate in candidates:
        try:
            async with mongo_client.start_session() as session:
                async def transaction(active_session: Any, candidate: Any = candidate) -> bool:
                    record = await run_store.reconcile_expired_lease(
                        organization_id=candidate["organization_id"],
                        project_id=candidate["project_id"],
                        task_id=candidate["task_id"],
                        run_id=candidate["run_id"],
                        actor_issuer=candidate["actor_issuer"],
                        actor_subject=candidate["actor_subject"],
                        session=active_session,
                    )
                    # A concurrent heartbeat or another supervisor may have won.
                    # Never revoke grants or audit a transition that did not occur.
                    if record is None:
                        return False
                    await grant_store.revoke_all_for_run(
                        organization_id=record["organization_id"],
                        project_id=record["project_id"],
                        parent_task_id=record["task_id"],
                        parent_run_id=record["run_id"],
                        revoked_by_issuer=record["actor_issuer"],
                        revoked_by_subject=record["actor_subject"],
                        session=active_session,
                    )
                    await audit_store.append(
                        organization_id=record["organization_id"],
                        actor_issuer=record["actor_issuer"],
                        actor_subject=record["actor_subject"],
                        action="nexus.parent_run.reconcile",
                        target_type="nexus_parent_run",
                        target_id=record["run_id"],
                        outcome="success",
                        request_id=uuid4().hex,
                        metadata={
                            "recovery_reason": "execution_lease_expired",
                            "initiator": "nexus_reconciliation_worker",
                        },
                        session=active_session,
                    )
                    return True

                changed = await session.with_transaction(transaction)
            if changed:
                reconciled_count += 1
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - isolate a failed candidate; keep the supervisor alive.
            # A failed transaction leaves the run/grants untouched and is retried
            # on a later sweep. Do not log owner data, run IDs or provider payloads.
            logger.warning("NEXUS parent-run reconciliation attempt failed (%s)", type(exc).__name__)
    return reconciled_count


async def run_parent_run_reconciliation(
    *, mongo_client: Any, run_store: Any, grant_store: Any,
    audit_store: Any, interval_seconds: float = 30.0,
    batch_size: int = 100,
) -> None:
    """Continuously reconcile expired leases; safe across multiple API workers."""
    if not 1.0 <= interval_seconds <= 300.0:
        raise ValueError("parent-run reconciliation interval must be between 1 and 300 seconds")
    while True:
        try:
            await reconcile_expired_parent_runs_once(
                mongo_client=mongo_client, run_store=run_store,
                grant_store=grant_store, audit_store=audit_store,
                batch_size=batch_size,
            )
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - a transient sweep failure must not kill the supervisor.
            logger.warning("NEXUS parent-run reconciliation sweep failed (%s)", type(exc).__name__)
        await asyncio.sleep(interval_seconds)
