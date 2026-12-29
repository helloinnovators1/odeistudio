from __future__ import annotations

import hashlib
import multiprocessing
import os
import sqlite3
from pathlib import Path

import pytest

from odei_api.services.workspace_handles import WorkspaceHandleRegistry
from odei_api.services.workspace_transaction_journal import (
    DurableWorkspaceJournal,
    DurableWorkspaceLease,
)


def _crash_during_recovery_after_first_restore(
    project_path: str, journal_path: str, lease_path: str, crash_after: int = 1
) -> None:
    """Terminate after one recovery mutation, before its receipt can be finalized."""
    from odei_api.services import workspace_patch_apply

    original_apply = workspace_patch_apply.apply_single_file_patch
    calls = 0

    def apply_then_terminate(grant, item):
        nonlocal calls
        result = original_apply(grant, item)
        calls += 1
        if calls == crash_after:
            # The first reverse-order recovery mutation is durable, but this
            # process dies before it can record progress in the transaction.
            os._exit(74)
        return result

    workspace_patch_apply.apply_single_file_patch = apply_then_terminate
    registry = WorkspaceHandleRegistry(
        journal=DurableWorkspaceJournal(journal_path),
        lease=DurableWorkspaceLease(lease_path, timeout_seconds=5),
    )
    registry.register_selected_root(project_path, allow_patch_apply=True)
    os._exit(75)


def _recovery_batch(project):
    before = (project / "main.py").read_text(encoding="utf-8")
    deleted = (project / "deleted.txt").read_text(encoding="utf-8")
    return [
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


def test_recovery_can_restart_after_real_process_death_mid_rollback(tmp_path):
    from odei_api.services.workspace_patch_apply import apply_single_file_patch

    project = tmp_path / "project"
    project.mkdir()
    (project / "main.py").write_text("before", encoding="utf-8")
    (project / "deleted.txt").write_text("preserve me", encoding="utf-8")
    journal_path = tmp_path / "state" / "journal.sqlite3"
    lease_path = tmp_path / "state" / "leases"
    journal = DurableWorkspaceJournal(journal_path)
    lease = DurableWorkspaceLease(lease_path, timeout_seconds=5)

    # Create a legitimate pending write-ahead transaction with all three
    # approved post-images present, as if the original batch process died
    # after its last file mutation but before committing the receipt.
    registry = WorkspaceHandleRegistry(journal=journal, lease=lease)
    workspace_id = registry.register_selected_root(project, allow_patch_apply=True)
    grant = registry._grants[workspace_id]
    batch = _recovery_batch(project)
    transaction_id = journal.prepare(
        grant.root_key,
        batch,
        ["before", "preserve me", None],
    )
    for item in batch:
        apply_single_file_patch(grant, item)
    root_key = grant.root_key
    registry.close()

    context = multiprocessing.get_context("spawn")
    worker = context.Process(
        target=_crash_during_recovery_after_first_restore,
        args=(str(project), str(journal_path), str(lease_path)),
    )
    worker.start()
    worker.join(30)
    if worker.is_alive():
        worker.terminate()
        worker.join(10)
        raise AssertionError("recovery crash-injection child did not terminate")
    assert worker.exitcode == 74

    # Recovery removed the created file, then died before restoring the
    # deleted file and original update. The durable transaction remains pending.
    assert not (project / "created.txt").exists()
    assert not (project / "deleted.txt").exists()
    assert (project / "main.py").read_text(encoding="utf-8") == "after"
    assert journal.pending(root_key)[0]["transaction_id"] == transaction_id

    # A second fresh process context must safely recognize the already-restored
    # create operation and complete the remaining reverse-order recovery.
    restarted = WorkspaceHandleRegistry(
        journal=DurableWorkspaceJournal(journal_path),
        lease=DurableWorkspaceLease(lease_path, timeout_seconds=5),
    )
    try:
        recovered_id = restarted.register_selected_root(
            project, allow_patch_apply=True
        )
        assert restarted.read_text(recovered_id, "main.py") == "before"
        assert restarted.read_text(recovered_id, "deleted.txt") == "preserve me"
        assert not (project / "created.txt").exists()
        assert journal.pending(root_key) == []
        with sqlite3.connect(journal_path) as connection:
            state, payload = connection.execute(
                "SELECT state, payload_json FROM patch_transactions WHERE transaction_id=?",
                (transaction_id,),
            ).fetchone()
        assert state == "recovered"
        assert payload == "[]"
    finally:
        restarted.close()

@pytest.mark.parametrize("crash_after", [2, 3])
def test_recovery_restarts_after_each_later_rollback_boundary(tmp_path, crash_after):
    """Exercise crashes after restoring the delete and update operations too."""
    from odei_api.services.workspace_patch_apply import apply_single_file_patch

    project = tmp_path / "project"
    project.mkdir()
    (project / "main.py").write_text("before", encoding="utf-8")
    (project / "deleted.txt").write_text("preserve me", encoding="utf-8")
    journal_path = tmp_path / "state" / "journal.sqlite3"
    lease_path = tmp_path / "state" / "leases"
    journal = DurableWorkspaceJournal(journal_path)
    lease = DurableWorkspaceLease(lease_path, timeout_seconds=5)

    registry = WorkspaceHandleRegistry(journal=journal, lease=lease)
    workspace_id = registry.register_selected_root(project, allow_patch_apply=True)
    grant = registry._grants[workspace_id]
    batch = _recovery_batch(project)
    transaction_id = journal.prepare(
        grant.root_key, batch, ["before", "preserve me", None]
    )
    for item in batch:
        apply_single_file_patch(grant, item)
    root_key = grant.root_key
    registry.close()

    context = multiprocessing.get_context("spawn")
    worker = context.Process(
        target=_crash_during_recovery_after_first_restore,
        args=(str(project), str(journal_path), str(lease_path), crash_after),
    )
    worker.start()
    worker.join(30)
    if worker.is_alive():
        worker.terminate()
        worker.join(10)
        raise AssertionError("recovery crash-injection child did not terminate")
    assert worker.exitcode == 74

    # Reverse recovery order is create, delete, then update. The filesystem
    # must reflect exactly the durable mutations completed before process death.
    assert not (project / "created.txt").exists()
    if crash_after >= 2:
        assert (project / "deleted.txt").read_text(encoding="utf-8") == "preserve me"
    else:
        assert not (project / "deleted.txt").exists()
    if crash_after >= 3:
        assert (project / "main.py").read_text(encoding="utf-8") == "before"
    else:
        assert (project / "main.py").read_text(encoding="utf-8") == "after"
    assert journal.pending(root_key)[0]["transaction_id"] == transaction_id

    restarted = WorkspaceHandleRegistry(
        journal=DurableWorkspaceJournal(journal_path),
        lease=DurableWorkspaceLease(lease_path, timeout_seconds=5),
    )
    try:
        recovered_id = restarted.register_selected_root(
            project, allow_patch_apply=True
        )
        assert restarted.read_text(recovered_id, "main.py") == "before"
        assert restarted.read_text(recovered_id, "deleted.txt") == "preserve me"
        assert not (project / "created.txt").exists()
        assert journal.pending(root_key) == []
        with sqlite3.connect(journal_path) as connection:
            state, payload = connection.execute(
                "SELECT state, payload_json FROM patch_transactions WHERE transaction_id=?",
                (transaction_id,),
            ).fetchone()
        assert state == "recovered"
        assert payload == "[]"
    finally:
        restarted.close()


def _crash_during_forward_batch_after_apply(
    project_path: str, journal_path: str, lease_path: str, crash_after: int,
) -> None:
    """Die after a real forward filesystem mutation, before the batch receipt."""
    from odei_api.services import workspace_patch_apply

    original_apply = workspace_patch_apply.apply_single_file_patch
    calls = 0

    def apply_then_terminate(grant, item):
        nonlocal calls
        # The journal prepare step must already be durable before the first
        # filesystem mutation is attempted.
        if crash_after == 0:
            os._exit(76)
        result = original_apply(grant, item)
        calls += 1
        if calls == crash_after:
            os._exit(76)
        return result

    workspace_patch_apply.apply_single_file_patch = apply_then_terminate
    registry = WorkspaceHandleRegistry(
        journal=DurableWorkspaceJournal(journal_path),
        lease=DurableWorkspaceLease(lease_path, timeout_seconds=5),
    )
    workspace_id = registry.register_selected_root(
        project_path, allow_patch_apply=True
    )
    registry.apply_patch_batch(workspace_id, _recovery_batch(Path(project_path)))
    os._exit(77)


@pytest.mark.parametrize("crash_after", [0, 1, 2, 3])
def test_forward_batch_process_death_recovers_every_applied_prefix(tmp_path, crash_after):
    """A fresh process must roll back any prefix after abrupt forward-apply death."""
    project = tmp_path / "project"
    project.mkdir()
    (project / "main.py").write_text("before", encoding="utf-8")
    (project / "deleted.txt").write_text("preserve me", encoding="utf-8")
    journal_path = tmp_path / "state" / "journal.sqlite3"
    lease_path = tmp_path / "state" / "leases"

    context = multiprocessing.get_context("spawn")
    worker = context.Process(
        target=_crash_during_forward_batch_after_apply,
        args=(str(project), str(journal_path), str(lease_path), crash_after),
    )
    worker.start()
    worker.join(30)
    if worker.is_alive():
        worker.terminate()
        worker.join(10)
        raise AssertionError("forward batch crash-injection child did not terminate")
    assert worker.exitcode == 76

    if crash_after == 0:
        # No filesystem operation ran, but the prepared write-ahead record
        # must already exist and remain pending for startup recovery.
        with sqlite3.connect(journal_path) as connection:
            state = connection.execute(
                "SELECT state FROM patch_transactions"
            ).fetchone()[0]
        assert state == "pending"

    # The durable journal must exist before any mutation. The observed tree is
    # exactly the prefix that the child completed before abrupt process death.
    if crash_after >= 1:
        assert (project / "main.py").read_text(encoding="utf-8") == "after"
    else:
        assert (project / "main.py").read_text(encoding="utf-8") == "before"
    if crash_after >= 2:
        assert not (project / "deleted.txt").exists()
    else:
        assert (project / "deleted.txt").read_text(encoding="utf-8") == "preserve me"
    if crash_after >= 3:
        assert (project / "created.txt").read_text(encoding="utf-8") == "created"
    else:
        assert not (project / "created.txt").exists()

    restarted = WorkspaceHandleRegistry(
        journal=DurableWorkspaceJournal(journal_path),
        lease=DurableWorkspaceLease(lease_path, timeout_seconds=5),
    )
    try:
        recovered_id = restarted.register_selected_root(
            project, allow_patch_apply=True
        )
        assert restarted.read_text(recovered_id, "main.py") == "before"
        assert restarted.read_text(recovered_id, "deleted.txt") == "preserve me"
        assert not (project / "created.txt").exists()
    finally:
        restarted.close()

def _crash_after_forward_receipt_commit(
    project_path: str, journal_path: str, lease_path: str,
) -> None:
    """Die after the committed receipt is durable but before apply returns."""
    original_finish = DurableWorkspaceJournal.finish

    def finish_then_terminate(self, transaction_id, *, state, receipt):
        original_finish(self, transaction_id, state=state, receipt=receipt)
        if state == "committed":
            # SQLite FULL-synchronous journal commit and receipt compaction
            # have completed; simulate process death before the caller sees
            # the successful batch response.
            os._exit(78)

    DurableWorkspaceJournal.finish = finish_then_terminate
    registry = WorkspaceHandleRegistry(
        journal=DurableWorkspaceJournal(journal_path),
        lease=DurableWorkspaceLease(lease_path, timeout_seconds=5),
    )
    workspace_id = registry.register_selected_root(
        project_path, allow_patch_apply=True
    )
    registry.apply_patch_batch(workspace_id, _recovery_batch(Path(project_path)))
    os._exit(79)


def test_forward_batch_crash_after_committed_receipt_preserves_commit(tmp_path):
    """A crash after terminal receipt commit must not roll back approved files."""
    project = tmp_path / "project"
    project.mkdir()
    (project / "main.py").write_text("before", encoding="utf-8")
    (project / "deleted.txt").write_text("preserve me", encoding="utf-8")
    journal_path = tmp_path / "state" / "journal.sqlite3"
    lease_path = tmp_path / "state" / "leases"

    context = multiprocessing.get_context("spawn")
    worker = context.Process(
        target=_crash_after_forward_receipt_commit,
        args=(str(project), str(journal_path), str(lease_path)),
    )
    worker.start()
    worker.join(30)
    if worker.is_alive():
        worker.terminate()
        worker.join(10)
        raise AssertionError("post-commit crash-injection child did not terminate")
    assert worker.exitcode == 78

    # The commit receipt is already terminal and the forward post-images must
    # remain intact even though the process never returned its success result.
    assert (project / "main.py").read_text(encoding="utf-8") == "after"
    assert not (project / "deleted.txt").exists()
    assert (project / "created.txt").read_text(encoding="utf-8") == "created"
    with sqlite3.connect(journal_path) as connection:
        state, payload, receipt_json = connection.execute(
            "SELECT state, payload_json, receipt_json FROM patch_transactions"
        ).fetchone()
    assert state == "committed"
    assert payload == "[]"
    assert receipt_json is not None

    # A fresh process context must recognize the committed terminal record and
    # must not interpret it as pending work to roll back.
    restarted = WorkspaceHandleRegistry(
        journal=DurableWorkspaceJournal(journal_path),
        lease=DurableWorkspaceLease(lease_path, timeout_seconds=5),
    )
    try:
        recovered_id = restarted.register_selected_root(
            project, allow_patch_apply=True
        )
        assert restarted.read_text(recovered_id, "main.py") == "after"
        assert restarted.read_text(recovered_id, "created.txt") == "created"
        assert not (project / "deleted.txt").exists()
        assert restarted._journal.pending(restarted._grants[recovered_id].root_key) == []
    finally:
        restarted.close()

