from __future__ import annotations

import os

import pytest

from odei_api.services.workspace_transaction_journal import (
    DurableWorkspaceLease,
    WorkspaceJournalError,
)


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
