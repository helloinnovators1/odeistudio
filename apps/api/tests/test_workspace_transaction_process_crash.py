from __future__ import annotations

import hashlib
import multiprocessing
import os
from pathlib import Path

from odei_api.services.workspace_transaction_journal import (
    DurableWorkspaceJournal,
    DurableWorkspaceLease,
)


def _terminate_after_first_workspace_mutation(project_path: str, journal_path: str, lease_path: str) -> None:
    """Child-process target: durably prepare a batch, mutate one file, then die."""
    from odei_api.services import workspace_patch_apply
    from odei_api.services.workspace_handles import WorkspaceHandleRegistry

    project = Path(project_path)
    journal = DurableWorkspaceJournal(journal_path)
    lease = DurableWorkspaceLease(lease_path, timeout_seconds=5)
    registry = WorkspaceHandleRegistry(journal=journal, lease=lease)
    workspace_id = registry.register_selected_root(project, allow_patch_apply=True)
    original_apply = workspace_patch_apply.apply_single_file_patch

    def apply_then_terminate(grant, item):
        original_apply(grant, item)
        # Simulate OS/process death after the first atomic namespace mutation,
        # before the batch can finish or run its in-process compensation.
        os._exit(73)

    workspace_patch_apply.apply_single_file_patch = apply_then_terminate
    before = (project / "main.py").read_text(encoding="utf-8")
    deleted = (project / "deleted.txt").read_text(encoding="utf-8")
    batch = [
        {
            "path": "main.py",
            "operation": "update",
            "base_sha256": hashlib.sha256(before.encode()).hexdigest(),
            "result_sha256": hashlib.sha256(b"after").hexdigest(),
            "content": "after",
        },
        {
            "path": "deleted.txt",
            "operation": "delete",
            "base_sha256": hashlib.sha256(deleted.encode()).hexdigest(),
            "result_sha256": None,
            "content": None,
        },
        {
            "path": "created.txt",
            "operation": "create",
            "base_sha256": None,
            "result_sha256": hashlib.sha256(b"created").hexdigest(),
            "content": "created",
        },
    ]
    registry.apply_patch_batch(workspace_id, batch)
    os._exit(74)


def test_real_process_death_after_first_batch_mutation_recovers_on_restart(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    (project / "main.py").write_text("before", encoding="utf-8")
    (project / "deleted.txt").write_text("preserve me", encoding="utf-8")
    journal_path = tmp_path / "state" / "journal.sqlite3"
    lease_path = tmp_path / "state" / "leases"

    # Initialize durable state before the child starts so both processes use
    # the same on-disk journal and lock identity.
    DurableWorkspaceJournal(journal_path)
    context = multiprocessing.get_context("spawn")
    worker = context.Process(
        target=_terminate_after_first_workspace_mutation,
        args=(str(project), str(journal_path), str(lease_path)),
    )
    worker.start()
    worker.join(30)

    if worker.is_alive():
        worker.terminate()
        worker.join(10)
        raise AssertionError("crash-injection child did not terminate within 30 seconds")

    assert worker.exitcode == 73
    # The first post-image exists, but the later delete/create operations never
    # ran. The pending write-ahead manifest must survive the real process exit.
    assert (project / "main.py").read_text(encoding="utf-8") == "after"
    assert (project / "deleted.txt").read_text(encoding="utf-8") == "preserve me"
    assert not (project / "created.txt").exists()

    journal = DurableWorkspaceJournal(journal_path)
    lease = DurableWorkspaceLease(lease_path, timeout_seconds=5)
    restarted = None
    try:
        restarted = __import__(
            "odei_api.services.workspace_handles", fromlist=["WorkspaceHandleRegistry"]
        ).WorkspaceHandleRegistry(journal=journal, lease=lease)
        workspace_id = restarted.register_selected_root(project, allow_patch_apply=True)
        grant = restarted._grants[workspace_id]
        assert restarted.read_text(workspace_id, "main.py") == "before"
        assert restarted.read_text(workspace_id, "deleted.txt") == "preserve me"
        assert not (project / "created.txt").exists()
        assert journal.pending(grant.root_key) == []
        receipts = journal.receipt(grant.root_key, next(
            row["transaction_id"]
            for row in _pending_receipt_ids(journal, grant.root_key)
        ))
        assert receipts is not None
        assert receipts["state"] == "recovered"
    finally:
        if restarted is not None:
            restarted.close()


def _pending_receipt_ids(journal: DurableWorkspaceJournal, root_key: str) -> list[dict[str, str]]:
    """Read the durable row identifier for the just-recovered transaction."""
    import sqlite3

    with sqlite3.connect(journal.path) as connection:
        rows = connection.execute(
            "SELECT transaction_id FROM patch_transactions WHERE root_key=? ORDER BY created_at DESC LIMIT 1",
            (root_key,),
        ).fetchall()
    return [{"transaction_id": row[0]} for row in rows]
