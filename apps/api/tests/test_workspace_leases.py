from __future__ import annotations

import hashlib
import multiprocessing
import os

import pytest

from odei_api.services.workspace_handles import WorkspaceHandleRegistry
from odei_api.services.workspace_transaction_journal import (
    DurableWorkspaceJournal,
    DurableWorkspaceLease,
    WorkspaceJournalError,
)


def _hold_workspace_lease(directory, root_key, ready, release):
    lease = DurableWorkspaceLease(directory, timeout_seconds=5)
    with lease.acquire(root_key):
        ready.set()
        release.wait(10)


def test_workspace_lease_is_exclusive_across_processes_and_released_on_crash(tmp_path):
    directory = tmp_path / "leases"
    root_key = "1" * 64
    context = multiprocessing.get_context("spawn")
    ready = context.Event()
    release = context.Event()
    process = context.Process(
        target=_hold_workspace_lease,
        args=(str(directory), root_key, ready, release),
    )
    process.start()
    try:
        assert ready.wait(10), "child process did not acquire the workspace lease"
        lease = DurableWorkspaceLease(directory, timeout_seconds=0.2)
        with pytest.raises(WorkspaceJournalError, match="busy in another"):
            with lease.acquire(root_key):
                pytest.fail("two processes acquired the same workspace lease")
    finally:
        process.terminate()
        process.join(10)
    assert not process.is_alive()
    with DurableWorkspaceLease(directory, timeout_seconds=1).acquire(root_key):
        pass


def test_workspace_lease_excludes_a_second_connection_for_same_root(tmp_path):
    lease = DurableWorkspaceLease(tmp_path / "leases", timeout_seconds=0.1)
    root_key = "a" * 64

    with lease.acquire(root_key):
        with pytest.raises(WorkspaceJournalError, match="busy in another"):
            with lease.acquire(root_key):
                pytest.fail("a second process/connection entered an active lease")

    with lease.acquire(root_key):
        pass


def test_workspace_leases_are_independent_per_root(tmp_path):
    lease = DurableWorkspaceLease(tmp_path / "leases", timeout_seconds=0.1)

    with lease.acquire("b" * 64):
        with lease.acquire("c" * 64):
            pass


def test_workspace_lease_rejects_untrusted_root_keys_and_symlinks(tmp_path):
    directory = tmp_path / "leases"
    lease = DurableWorkspaceLease(directory)

    with pytest.raises(ValueError, match="root identity"):
        with lease.acquire("../outside"):
            pass

    if os.name != "nt":
        target = directory / ("d" * 64 + ".sqlite3")
        target.touch()
        link = directory / ("e" * 64 + ".sqlite3")
        link.symlink_to(target)
        with pytest.raises(WorkspaceJournalError, match="symbolic link"):
            with lease.acquire("e" * 64):
                pass


@pytest.mark.skipif(os.name == "nt", reason="POSIX state-directory permission check")
def test_workspace_lease_state_is_private(tmp_path):
    directory = tmp_path / "leases"
    lease = DurableWorkspaceLease(directory)
    with lease.acquire("f" * 64):
        pass
    database = directory / ("f" * 64 + ".sqlite3")
    assert (directory.stat().st_mode & 0o777) == 0o700
    assert (database.stat().st_mode & 0o777) == 0o600


@pytest.mark.skipif(os.name == "nt", reason="POSIX native workspace handle integration")
def test_registry_holds_durable_lease_across_local_patch_transaction(tmp_path):
    workspace = tmp_path / "selected"
    workspace.mkdir()
    lease = DurableWorkspaceLease(tmp_path / "lease-state", timeout_seconds=0.1)
    journal = DurableWorkspaceJournal(tmp_path / "journal-state" / "journal.sqlite3")
    registry = WorkspaceHandleRegistry(journal=journal, lease=lease)
    workspace_id = registry.register_selected_root(workspace, allow_patch_apply=True)
    content = "created under durable lease"
    result = registry.apply_patch(workspace_id, {
        "path": "new.py",
        "operation": "create",
        "base_sha256": None,
        "result_sha256": hashlib.sha256(content.encode()).hexdigest(),
        "content": content,
    })
    assert result["applied"] is True
    assert (workspace / "new.py").read_text(encoding="utf-8") == content
    assert list((tmp_path / "lease-state").glob("*.sqlite3"))
    registry.revoke(workspace_id)
