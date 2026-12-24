from __future__ import annotations

import hashlib
import multiprocessing
import os

import pytest

from odei_api.services.workspace_transaction_journal import (
    DurableWorkspaceJournal,
    DurableWorkspaceLease,
    WorkspaceJournalError,
    workspace_root_key,
)


def _patch(path: str, before: str, after: str) -> dict:
    return {
        "path": path,
        "operation": "update",
        "base_sha256": hashlib.sha256(before.encode()).hexdigest(),
        "result_sha256": hashlib.sha256(after.encode()).hexdigest(),
        "content": after,
    }


def test_pending_before_images_survive_journal_reopen(tmp_path):
    database = tmp_path / "private" / "journal.sqlite3"
    root_key = "a" * 64
    patch = _patch("src/main.py", "before", "after")
    journal = DurableWorkspaceJournal(database)

    transaction_id = journal.prepare(root_key, [patch], ["before"])
    del journal

    reopened = DurableWorkspaceJournal(database)
    pending = reopened.pending(root_key)
    assert len(pending) == 1
    assert pending[0]["transaction_id"] == transaction_id
    assert pending[0]["files"] == [{"patch": patch, "before": "before"}]


def test_terminal_commit_compacts_before_images_and_keeps_receipt(tmp_path):
    database = tmp_path / "journal.sqlite3"
    journal = DurableWorkspaceJournal(database)
    transaction_id = journal.prepare("b" * 64, [_patch("main.py", "old", "new")], ["old"])

    journal.finish(
        transaction_id, state="committed",
        receipt={"applied": ["main.py"], "rollback_required": False},
    )

    assert journal.pending("b" * 64) == []
    import sqlite3
    with sqlite3.connect(database) as connection:
        state, payload, receipt = connection.execute(
            "SELECT state, payload_json, receipt_json FROM patch_transactions WHERE transaction_id=?",
            (transaction_id,),
        ).fetchone()
    assert state == "committed"
    assert payload == "[]"
    assert '"main.py"' in receipt


@pytest.mark.parametrize("transaction_id", ["", " ", "../escape", "x" * 129, None, 7])
def test_finish_rejects_invalid_transaction_identifiers_without_finalizing(tmp_path, transaction_id):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    root_key = "f" * 64
    valid_id = journal.prepare(root_key, [_patch("main.py", "before", "after")], ["before"])

    with pytest.raises(ValueError, match="Transaction ID"):
        journal.finish(
            transaction_id, state="committed", receipt={"applied": ["main.py"]}
        )

    assert len(journal.pending(root_key)) == 1
    assert journal.receipt(root_key, valid_id)["state"] == "pending"


@pytest.mark.parametrize(
    "receipt",
    [
        None,
        [],
        {"value": float("nan")},
        {"nested": [float("inf")]},
        {"nested": {"value": float("-inf")}},
        {"value": object()},
    ],
)
def test_finish_rejects_non_object_or_non_finite_receipts_without_finalizing(tmp_path, receipt):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    root_key = "f" * 64
    transaction_id = journal.prepare(root_key, [_patch("main.py", "before", "after")], ["before"])

    expected_error = TypeError if not isinstance(receipt, dict) else ValueError
    with pytest.raises(expected_error, match="receipt"):
        journal.finish(transaction_id, state="committed", receipt=receipt)

    assert len(journal.pending(root_key)) == 1
    assert journal.receipt(root_key, transaction_id)["state"] == "pending"


def test_finish_rejects_unhashable_terminal_state_without_leaking_type_error(tmp_path):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    root_key = "f" * 64
    transaction_id = journal.prepare(root_key, [_patch("main.py", "before", "after")], ["before"])

    with pytest.raises(ValueError, match="terminal state"):
        journal.finish(transaction_id, state=[], receipt={"applied": []})

    assert len(journal.pending(root_key)) == 1


@pytest.mark.parametrize("transaction_id", [" ", "../escape", "x" * 129, None, 7])
def test_receipt_rejects_noncanonical_transaction_identifiers(tmp_path, transaction_id):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    with pytest.raises(ValueError, match="Transaction ID"):
        journal.receipt("d" * 64, transaction_id)


def test_pending_revalidates_persisted_manifest_before_recovery(tmp_path):
    import sqlite3

    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    root_key = "e" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    with sqlite3.connect(journal.path) as connection:
        connection.execute(
            "UPDATE patch_transactions SET payload_json=? WHERE transaction_id=?",
            ('[{"patch":{"path":"../outside.py","operation":"update",'
             '"base_sha256":"' + hashlib.sha256(b"before").hexdigest() +
             '","result_sha256":"' + hashlib.sha256(b"after").hexdigest() +
             '","content":"after"},"before":"before"}]', transaction_id),
        )

    with pytest.raises(WorkspaceJournalError, match="corrupt"):
        journal.pending(root_key)


def test_journal_rejects_oversized_or_mismatched_before_images(tmp_path):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    patch = _patch("main.py", "old", "new")
    with pytest.raises(ValueError, match="exactly one"):
        journal.prepare("c" * 64, [patch], [])
    huge = "x" * (5 * 1024 * 1024 + 1)
    with pytest.raises(ValueError, match="per-file limit"):
        journal.prepare("c" * 64, [patch], [huge])


def test_journal_rejects_invalid_root_identity_and_payload(tmp_path):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    with pytest.raises(ValueError, match="root key"):
        journal.prepare("not-a-root-key", [_patch("main.py", "old", "new")], ["old"])
    with pytest.raises(ValueError, match="between 1 and 20"):
        journal.prepare("d" * 64, [], [])


def test_root_key_is_stable_for_same_selection_and_does_not_expose_path(tmp_path):
    selected = tmp_path / "my-project"
    selected.mkdir()
    first = workspace_root_key(selected, "native-file-id-1")
    second = workspace_root_key(selected, "native-file-id-1")
    other_identity = workspace_root_key(selected, "native-file-id-2")
    assert first == second
    assert first != other_identity
    assert str(selected) not in first


@pytest.mark.skipif(os.name == "nt", reason="POSIX state-directory permission check")
def test_journal_creates_private_state_directory_and_database(tmp_path):
    database = tmp_path / "state" / "journal.sqlite3"
    DurableWorkspaceJournal(database)
    assert (database.parent.stat().st_mode & 0o777) == 0o700
    assert (database.stat().st_mode & 0o777) == 0o600


@pytest.mark.skipif(os.name == "nt", reason="POSIX symlink ancestor test")
def test_workspace_lease_rejects_symlinked_state_directory_ancestor(tmp_path):
    actual_parent = tmp_path / "actual-parent"
    actual_parent.mkdir()
    linked_parent = tmp_path / "linked-parent"
    try:
        linked_parent.symlink_to(actual_parent, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlinks are unavailable on this platform")

    with pytest.raises(WorkspaceJournalError, match="symbolic link or reparse point"):
        DurableWorkspaceLease(linked_parent / "leases")

    assert not (actual_parent / "leases").exists()


@pytest.mark.skipif(os.name == "nt", reason="POSIX symlink ancestor test")
def test_journal_rejects_symlinked_state_directory_ancestor(tmp_path):
    actual_parent = tmp_path / "actual-parent"
    actual_parent.mkdir()
    linked_parent = tmp_path / "linked-parent"
    try:
        linked_parent.symlink_to(actual_parent, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlinks are unavailable on this platform")

    with pytest.raises(WorkspaceJournalError, match="symbolic link or reparse point"):
        DurableWorkspaceJournal(linked_parent / "state" / "journal.sqlite3")

    assert not (actual_parent / "state").exists()


def test_journal_refuses_symlink_database(tmp_path):
    target = tmp_path / "target.sqlite3"
    target.touch()
    link = tmp_path / "journal.sqlite3"
    link.symlink_to(target)
    with pytest.raises(WorkspaceJournalError, match="symbolic link"):
        DurableWorkspaceJournal(link)


def _batch_for_recovery(project):
    before = (project / "main.py").read_text(encoding="utf-8")
    deleted = (project / "deleted.txt").read_text(encoding="utf-8")
    return [
        {
            "path": "main.py", "operation": "update",
            "base_sha256": hashlib.sha256(before.encode()).hexdigest(),
            "result_sha256": hashlib.sha256(b"after").hexdigest(),
            "content": "after",
        },
        {
            "path": "deleted.txt", "operation": "delete",
            "base_sha256": hashlib.sha256(deleted.encode()).hexdigest(),
            "result_sha256": None, "content": None,
        },
        {
            "path": "created.txt", "operation": "create",
            "base_sha256": None,
            "result_sha256": hashlib.sha256(b"created").hexdigest(),
            "content": "created",
        },
    ]


def test_registry_recovers_interrupted_batch_after_process_restart(tmp_path, monkeypatch):
    from odei_api.services import workspace_patch_apply
    from odei_api.services.workspace_handles import WorkspaceHandleRegistry

    project = tmp_path / "project"
    project.mkdir()
    (project / "main.py").write_text("before", encoding="utf-8")
    (project / "deleted.txt").write_text("preserve me", encoding="utf-8")
    journal = DurableWorkspaceJournal(tmp_path / "state" / "journal.sqlite3")
    first_registry = WorkspaceHandleRegistry(journal=journal)
    workspace_id = first_registry.register_selected_root(project, allow_patch_apply=True)
    real_apply = workspace_patch_apply.apply_single_file_patch
    calls = {"count": 0}

    def simulate_process_crash(grant, item):
        calls["count"] += 1
        if calls["count"] == 3:
            raise KeyboardInterrupt("simulated abrupt process termination")
        return real_apply(grant, item)

    monkeypatch.setattr(workspace_patch_apply, "apply_single_file_patch", simulate_process_crash)
    with pytest.raises(KeyboardInterrupt):
        first_registry.apply_patch_batch(workspace_id, _batch_for_recovery(project))
    # Capture the real platform-specific identity key. A synthetic placeholder
    # made the Windows pending-journal assertion vacuous.
    root_key = first_registry._grants[workspace_id].root_key
    first_registry.close()
    monkeypatch.setattr(workspace_patch_apply, "apply_single_file_patch", real_apply)

    assert (project / "main.py").read_text(encoding="utf-8") == "after"
    assert not (project / "deleted.txt").exists()
    assert not (project / "created.txt").exists()

    restarted_registry = WorkspaceHandleRegistry(journal=journal)
    try:
        recovered_id = restarted_registry.register_selected_root(
            project, allow_patch_apply=True
        )
        assert restarted_registry.read_text(recovered_id, "main.py") == "before"
        assert not (project / "created.txt").exists()
        assert (project / "deleted.txt").read_text(encoding="utf-8") == "preserve me"
        assert journal.pending(root_key) == []
    finally:
        restarted_registry.close()


def test_crash_recovery_preserves_external_edits_and_blocks_workspace_open(tmp_path, monkeypatch):
    from odei_api.services import workspace_patch_apply
    from odei_api.services.workspace_handles import WorkspaceHandleRegistry
    from odei_api.services.workspace_patch_apply import WorkspacePatchRecoveryRequired

    project = tmp_path / "project"
    project.mkdir()
    (project / "main.py").write_text("before", encoding="utf-8")
    (project / "deleted.txt").write_text("preserve me", encoding="utf-8")
    journal = DurableWorkspaceJournal(tmp_path / "state" / "journal.sqlite3")
    registry = WorkspaceHandleRegistry(journal=journal)
    workspace_id = registry.register_selected_root(project, allow_patch_apply=True)
    real_apply = workspace_patch_apply.apply_single_file_patch
    calls = {"count": 0}

    def simulate_process_crash(grant, item):
        calls["count"] += 1
        if calls["count"] == 3:
            raise KeyboardInterrupt("simulated abrupt process termination")
        return real_apply(grant, item)

    monkeypatch.setattr(workspace_patch_apply, "apply_single_file_patch", simulate_process_crash)
    with pytest.raises(KeyboardInterrupt):
        registry.apply_patch_batch(workspace_id, _batch_for_recovery(project))
    registry.close()
    monkeypatch.setattr(workspace_patch_apply, "apply_single_file_patch", real_apply)

    (project / "main.py").write_text("edited by user", encoding="utf-8")
    restarted_registry = WorkspaceHandleRegistry(journal=journal)
    try:
        with pytest.raises(WorkspacePatchRecoveryRequired, match="conflicts"):
            restarted_registry.register_selected_root(
                project, allow_patch_apply=True
            )
        assert (project / "main.py").read_text(encoding="utf-8") == "edited by user"
        assert (project / "deleted.txt").read_text(encoding="utf-8") == "preserve me"
        assert not (project / "created.txt").exists()
    finally:
        restarted_registry.close()


def test_conflicted_transaction_keeps_recovery_payload_and_scoped_receipt(tmp_path):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    root_key = "e" * 64
    patch = _patch("main.py", "before", "after")
    transaction_id = journal.prepare(root_key, [patch], ["before"])
    journal.finish(
        transaction_id, state="conflict",
        receipt={"recovery_conflicts": ["main.py"]},
    )

    pending = journal.pending(root_key)
    assert pending[0]["transaction_id"] == transaction_id
    assert pending[0]["files"] == [{"patch": patch, "before": "before"}]
    assert journal.receipt(root_key, transaction_id) == {
        "transaction_id": transaction_id,
        "state": "conflict",
        "receipt": {"recovery_conflicts": ["main.py"]},
    }
    assert journal.receipt("f" * 64, transaction_id) is None

def test_journal_rejects_casefolded_duplicate_paths_and_traversal(tmp_path):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    first = _patch("src/Main.py", "old", "new")
    second = _patch("src/main.py", "old", "new")
    with pytest.raises(ValueError, match="duplicate paths"):
        journal.prepare("1" * 64, [first, second], ["old", "old"])
    unsafe = _patch("../outside.py", "old", "new")
    with pytest.raises(ValueError, match="path is invalid"):
        journal.prepare("2" * 64, [unsafe], ["old"])


def test_journal_rejects_before_image_hash_mismatch_and_invalid_operation(tmp_path):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    patch = _patch("main.py", "old", "new")
    with pytest.raises(ValueError, match="hashes are inconsistent"):
        journal.prepare("3" * 64, [patch], ["different"])
    invalid = {**patch, "operation": "move"}
    with pytest.raises(ValueError, match="operation or content hashes"):
        journal.prepare("4" * 64, [invalid], ["old"])


def test_journal_enforces_combined_before_and_after_byte_budget(tmp_path):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    before = "b" * (900 * 1024)
    after = "a" * (900 * 1024)
    patches = [
        {
            "path": f"module_{index}.py", "operation": "update",
            "base_sha256": hashlib.sha256(before.encode()).hexdigest(),
            "result_sha256": hashlib.sha256(after.encode()).hexdigest(),
            "content": after,
        }
        for index in range(3)
    ]
    with pytest.raises(ValueError, match="aggregate"):
        journal.prepare("5" * 64, patches, [before, before, before])


@pytest.mark.skipif(os.name != "posix", reason="POSIX directory-fsync crash boundary")
@pytest.mark.parametrize(
    ("operation", "crash_on_fsync"),
    [("update", 2), ("delete", 1), ("create", 2)],
)
def test_restart_recovers_crash_after_namespace_mutation_before_directory_flush(
    tmp_path, monkeypatch, operation, crash_on_fsync,
):
    from odei_api.services.workspace_handles import WorkspaceHandleRegistry

    project = tmp_path / "project"
    project.mkdir()
    (project / "main.py").write_text("before", encoding="utf-8")
    (project / "deleted.py").write_text("preserve", encoding="utf-8")
    journal = DurableWorkspaceJournal(tmp_path / "state" / "journal.sqlite3")
    registry = WorkspaceHandleRegistry(journal=journal)
    workspace_id = registry.register_selected_root(project, allow_patch_apply=True)

    if operation == "update":
        item = {
            "path": "main.py", "operation": "update",
            "base_sha256": hashlib.sha256(b"before").hexdigest(),
            "result_sha256": hashlib.sha256(b"after").hexdigest(),
            "content": "after",
        }
    elif operation == "delete":
        item = {
            "path": "deleted.py", "operation": "delete",
            "base_sha256": hashlib.sha256(b"preserve").hexdigest(),
            "result_sha256": None, "content": None,
        }
    else:
        item = {
            "path": "created.py", "operation": "create",
            "base_sha256": None,
            "result_sha256": hashlib.sha256(b"created").hexdigest(),
            "content": "created",
        }

    real_fsync = os.fsync
    calls = {"count": 0}

    def crash_at_flush_boundary(descriptor):
        calls["count"] += 1
        if calls["count"] == crash_on_fsync:
            raise KeyboardInterrupt("simulated host crash at filesystem flush boundary")
        return real_fsync(descriptor)

    monkeypatch.setattr(os, "fsync", crash_at_flush_boundary)
    with pytest.raises(KeyboardInterrupt):
        registry.apply_patch_batch(workspace_id, [item])
    registry.close()
    monkeypatch.setattr(os, "fsync", real_fsync)

    restarted = WorkspaceHandleRegistry(journal=journal)
    try:
        recovered_id = restarted.register_selected_root(project, allow_patch_apply=True)
        if operation == "update":
            assert restarted.read_text(recovered_id, "main.py") == "before"
        elif operation == "delete":
            assert restarted.read_text(recovered_id, "deleted.py") == "preserve"
        else:
            assert not (project / "created.py").exists()
        pending = journal.pending(
            workspace_root_key(
                project,
                f"posix:{os.stat(project).st_dev}:{os.stat(project).st_ino}",
            ) if os.name != "nt" else "0" * 64
        )
        assert pending == []
    finally:
        restarted.close()


@pytest.mark.skipif(os.name == "nt", reason="POSIX namespace fault-injection boundary")
@pytest.mark.parametrize("operation", ["create", "update", "delete"])
def test_batch_compensates_when_native_namespace_operation_mutates_then_raises(
    tmp_path, monkeypatch, operation,
):
    from odei_api.services import workspace_patch_apply
    from odei_api.services.workspace_handles import WorkspaceHandleRegistry

    project = tmp_path / "project"
    project.mkdir()
    target = project / "target.py"
    before = "before"
    after = "after"
    if operation != "create":
        target.write_text(before, encoding="utf-8")
    content = after if operation != "delete" else None
    patch = {
        "path": "target.py",
        "operation": operation,
        "base_sha256": hashlib.sha256(before.encode()).hexdigest() if operation != "create" else None,
        "result_sha256": hashlib.sha256(after.encode()).hexdigest() if content is not None else None,
        "content": content,
    }
    registry = WorkspaceHandleRegistry(
        journal=DurableWorkspaceJournal(tmp_path / "state" / "journal.sqlite3")
    )
    workspace_id = registry.register_selected_root(project, allow_patch_apply=True)
    calls = {"count": 0}

    if operation == "create":
        original = workspace_patch_apply.os.unlink

        def fail_after_create(path, *args, **kwargs):
            if isinstance(path, str) and path.startswith(".odei-") and calls["count"] == 0:
                calls["count"] += 1
                raise OSError("injected cleanup failure after hard-link create")
            return original(path, *args, **kwargs)

        monkeypatch.setattr(workspace_patch_apply.os, "unlink", fail_after_create)
    elif operation == "update":
        original = workspace_patch_apply.os.replace

        def replace_then_fail(*args, **kwargs):
            result = original(*args, **kwargs)
            if calls["count"] == 0:
                calls["count"] += 1
                raise OSError("injected failure after atomic replacement")
            return result

        monkeypatch.setattr(workspace_patch_apply.os, "replace", replace_then_fail)
    else:
        original = workspace_patch_apply.os.unlink

        def unlink_then_fail(path, *args, **kwargs):
            result = original(path, *args, **kwargs)
            if path == "target.py" and calls["count"] == 0:
                calls["count"] += 1
                raise OSError("injected failure after atomic deletion")
            return result

        monkeypatch.setattr(workspace_patch_apply.os, "unlink", unlink_then_fail)

    try:
        with pytest.raises(workspace_patch_apply.WorkspacePatchBatchError) as caught:
            registry.apply_patch_batch(workspace_id, [patch])
        assert caught.value.rollback_complete is True
        if operation == "create":
            assert not target.exists()
        else:
            assert target.read_text(encoding="utf-8") == before
    finally:
        registry.close()


@pytest.mark.skipif(os.name != "nt", reason="Windows native handle fault-injection boundary")
@pytest.mark.parametrize("operation", ["create", "update", "delete"])
def test_windows_batch_compensates_when_native_namespace_operation_mutates_then_raises(
    tmp_path, monkeypatch, operation,
):
    from odei_api.services import windows_file_handles
    from odei_api.services.workspace_handles import WorkspaceHandleRegistry
    from odei_api.services.workspace_patch_apply import WorkspacePatchBatchError

    project = tmp_path / "project"
    project.mkdir()
    target = project / "target.py"
    before = "before"
    after = "after"
    if operation != "create":
        target.write_text(before, encoding="utf-8")
    content = after if operation != "delete" else None
    patch = {
        "path": "target.py",
        "operation": operation,
        "base_sha256": hashlib.sha256(before.encode()).hexdigest() if operation != "create" else None,
        "result_sha256": hashlib.sha256(after.encode()).hexdigest() if content is not None else None,
        "content": content,
    }
    registry = WorkspaceHandleRegistry(
        journal=DurableWorkspaceJournal(tmp_path / "state" / "journal.sqlite3")
    )
    workspace_id = registry.register_selected_root(project, allow_patch_apply=True)
    calls = {"count": 0}

    if operation == "delete":
        original = windows_file_handles._mark_for_delete

        def mark_then_fail(kernel32, handle):
            result = original(kernel32, handle)
            if calls["count"] == 0:
                calls["count"] += 1
                raise OSError("injected failure after native delete disposition")
            return result

        monkeypatch.setattr(windows_file_handles, "_mark_for_delete", mark_then_fail)
    else:
        original = windows_file_handles._rename_relative

        def rename_then_fail(*args, **kwargs):
            result = original(*args, **kwargs)
            if calls["count"] == 0:
                calls["count"] += 1
                raise OSError("injected failure after native relative rename")
            return result

        monkeypatch.setattr(windows_file_handles, "_rename_relative", rename_then_fail)

    try:
        with pytest.raises(WorkspacePatchBatchError) as caught:
            registry.apply_patch_batch(workspace_id, [patch])
        assert caught.value.rollback_complete is True
        if operation == "create":
            assert not target.exists()
        else:
            assert target.read_text(encoding="utf-8") == before
    finally:
        registry.close()


@pytest.mark.parametrize(
    "timeout_seconds",
    [
        True,
        False,
        "1",
        None,
        float("nan"),
        float("inf"),
        float("-inf"),
        0.099,
        300.001,
        10**1000,
    ],
)
def test_durable_workspace_lease_rejects_invalid_timeout_types_and_values(
    tmp_path, timeout_seconds,
):
    directory = tmp_path / "lease-state"

    with pytest.raises(ValueError, match="lease timeout"):
        DurableWorkspaceLease(directory, timeout_seconds=timeout_seconds)

    # Invalid configuration must fail before creating any persistent state.
    assert not directory.exists()


@pytest.mark.parametrize("timeout_seconds", [0.1, 1, 30.0, 300])
def test_durable_workspace_lease_accepts_finite_numeric_timeout_boundaries(
    tmp_path, timeout_seconds,
):
    directory = tmp_path / "lease-state"

    lease = DurableWorkspaceLease(directory, timeout_seconds=timeout_seconds)

    assert lease.timeout_seconds == timeout_seconds
    assert directory.is_dir()


def _hold_workspace_lease(directory, root_key, acquired, release):
    with DurableWorkspaceLease(directory, timeout_seconds=0.2).acquire(root_key):
        acquired.put(True)
        release.wait(10)


def test_durable_workspace_lease_releases_after_holder_process_termination(tmp_path):
    context = multiprocessing.get_context("spawn")
    acquired = context.Queue()
    release = context.Event()
    root_key = "c" * 64
    directory = tmp_path / "cross-process-leases"
    holder = context.Process(
        target=_hold_workspace_lease,
        args=(directory, root_key, acquired, release),
    )

    holder.start()
    try:
        assert acquired.get(timeout=15) is True
    finally:
        if holder.is_alive():
            holder.terminate()
        holder.join(timeout=10)

    assert not holder.is_alive()

    # Existing contention coverage checks exclusion; this verifies that abrupt
    # process termination releases SQLite's OS lock and does not strand the root.
    recovered_lease = DurableWorkspaceLease(directory, timeout_seconds=1)
    with recovered_lease.acquire(root_key):
        pass

    acquired.close()
    acquired.join_thread()


@pytest.mark.parametrize("root_key", [
    "", "g" * 64, "A" * 64, "a" * 63, "a" * 65, None, 7,
])
def test_journal_rejects_noncanonical_root_keys_at_every_boundary(tmp_path, root_key):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    patch = _patch("main.py", "before", "after")

    with pytest.raises(ValueError, match="root key"):
        journal.prepare(root_key, [patch], ["before"])
    with pytest.raises(ValueError, match="root key"):
        journal.pending(root_key)
    with pytest.raises(ValueError, match="root key"):
        journal.receipt(root_key, "transaction-1")

@pytest.mark.parametrize("transaction_id", ["../escape", "bad/id", "x" * 129, ""])
def test_pending_rejects_noncanonical_persisted_transaction_identifier(
    tmp_path, transaction_id,
):
    import sqlite3

    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    root_key = "9" * 64
    original_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    with sqlite3.connect(journal.path) as connection:
        connection.execute(
            "UPDATE patch_transactions SET transaction_id=? WHERE transaction_id=?",
            (transaction_id, original_id),
        )

    with pytest.raises(WorkspaceJournalError, match="corrupt"):
        journal.pending(root_key)


def test_receipt_rejects_noncanonical_root_identity(tmp_path):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")

    with pytest.raises(ValueError, match="root key"):
        journal.receipt("A" * 64, "transaction-1")


@pytest.mark.parametrize("corrupt_receipt", ["{", "[]", '"not-an-object"'])
def test_receipt_fails_closed_on_corrupted_persisted_json(tmp_path, corrupt_receipt):
    import sqlite3

    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    root_key = "b" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    journal.finish(transaction_id, state="committed", receipt={"ok": True})
    with sqlite3.connect(journal.path) as connection:
        connection.execute(
            "UPDATE patch_transactions SET receipt_json=? WHERE transaction_id=?",
            (corrupt_receipt, transaction_id),
        )

    with pytest.raises(WorkspaceJournalError, match="receipt is corrupt"):
        journal.receipt(root_key, transaction_id)


def test_receipt_fails_closed_on_invalid_persisted_terminal_state(tmp_path):
    import sqlite3

    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    root_key = "c" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    journal.finish(transaction_id, state="committed", receipt={"ok": True})
    with sqlite3.connect(journal.path) as connection:
        connection.execute("PRAGMA ignore_check_constraints = ON")
        connection.execute(
            "UPDATE patch_transactions SET state='unknown' WHERE transaction_id=?",
            (transaction_id,),
        )

    with pytest.raises(WorkspaceJournalError, match="receipt has an invalid state"):
        journal.receipt(root_key, transaction_id)


@pytest.mark.parametrize(
    "corrupt_receipt",
    ['{"value":NaN}', '{"value":Infinity}', '{"value":-Infinity}'],
)
def test_receipt_rejects_nonfinite_constants_in_persisted_json(
    tmp_path, corrupt_receipt,
):
    import sqlite3

    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    root_key = "d" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    journal.finish(transaction_id, state="committed", receipt={"ok": True})
    with sqlite3.connect(journal.path) as connection:
        connection.execute(
            "UPDATE patch_transactions SET receipt_json=? WHERE transaction_id=?",
            (corrupt_receipt, transaction_id),
        )

    with pytest.raises(WorkspaceJournalError, match="receipt is corrupt"):
        journal.receipt(root_key, transaction_id)


def test_receipt_rejects_oversized_persisted_json(tmp_path):
    import sqlite3

    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    root_key = "e" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    journal.finish(transaction_id, state="committed", receipt={"ok": True})
    with sqlite3.connect(journal.path) as connection:
        connection.execute(
            "UPDATE patch_transactions SET receipt_json=? WHERE transaction_id=?",
            ('{"data":"' + ("x" * (64 * 1024)) + '"}', transaction_id),
        )

    with pytest.raises(WorkspaceJournalError, match="receipt is corrupt"):
        journal.receipt(root_key, transaction_id)


def test_receipt_rejects_non_text_persisted_storage(tmp_path):
    import sqlite3

    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    root_key = "f" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    journal.finish(transaction_id, state="committed", receipt={"ok": True})
    with sqlite3.connect(journal.path) as connection:
        connection.execute(
            "UPDATE patch_transactions SET receipt_json=? WHERE transaction_id=?",
            (sqlite3.Binary(b'{"ok":true}'), transaction_id),
        )

    with pytest.raises(WorkspaceJournalError, match="receipt is corrupt"):
        journal.receipt(root_key, transaction_id)



def test_workspace_lease_rejects_noncanonical_root_key_before_database_creation(tmp_path):
    lease_directory = tmp_path / "leases"
    lease = DurableWorkspaceLease(lease_directory)

    with pytest.raises(ValueError, match="root identity"), lease.acquire("../outside"):
        pytest.fail("invalid root identity must never acquire a lease")

    assert list(lease_directory.iterdir()) == []


@pytest.mark.skipif(os.name == "nt", reason="POSIX symlink protection")
def test_workspace_lease_refuses_symlink_database_without_touching_target(tmp_path):
    lease_directory = tmp_path / "leases"
    lease = DurableWorkspaceLease(lease_directory)
    root_key = "a" * 64
    target = tmp_path / "unrelated.sqlite3"
    sentinel = b"do not modify this database"
    target.write_bytes(sentinel)
    (lease_directory / f"{root_key}.sqlite3").symlink_to(target)

    with pytest.raises(WorkspaceJournalError, match="symbolic link"), lease.acquire(root_key):
        pytest.fail("a symlinked lock database must never be opened")

    assert target.read_bytes() == sentinel


@pytest.mark.parametrize("state_kind", ["lease", "journal"])
def test_state_path_rejects_reparse_point_metadata_before_creating_descendants(
    tmp_path, monkeypatch, state_kind,
):
    from types import SimpleNamespace

    import odei_api.services.workspace_transaction_journal as journal_module

    state_root = tmp_path / "state-root"
    state_root.mkdir()
    actual_lstat = journal_module.os.lstat

    def simulated_lstat(path):
        metadata = actual_lstat(path)
        if os.fspath(path) == os.fspath(state_root):
            return SimpleNamespace(
                st_mode=metadata.st_mode,
                st_file_attributes=0x400,
            )
        return metadata

    monkeypatch.setattr(journal_module.os, "lstat", simulated_lstat)

    with pytest.raises(WorkspaceJournalError, match="symbolic link or reparse point"):
        if state_kind == "lease":
            DurableWorkspaceLease(state_root / "leases")
        else:
            DurableWorkspaceJournal(state_root / "journal" / "journal.sqlite3")

    assert not (state_root / "leases").exists()
    assert not (state_root / "journal").exists()


@pytest.mark.parametrize("state_kind", ["lease", "journal"])
def test_database_files_reject_windows_reparse_metadata_before_sqlite_use(
    tmp_path, monkeypatch, state_kind,
):
    """A regular-looking database path with Windows reparse metadata must fail closed."""
    from types import SimpleNamespace

    import odei_api.services.workspace_transaction_journal as journal_module

    database = tmp_path / "state" / "journal.sqlite3"
    lease_directory = tmp_path / "leases"
    root_key = "a" * 64

    if state_kind == "lease":
        lease = DurableWorkspaceLease(lease_directory)
        with lease.acquire(root_key):
            pass
        database = lease_directory / f"{root_key}.sqlite3"
    else:
        DurableWorkspaceJournal(database)

    actual_lstat = journal_module.os.lstat

    def simulated_lstat(path):
        metadata = actual_lstat(path)
        if os.fspath(path) == os.fspath(database):
            return SimpleNamespace(
                st_mode=metadata.st_mode,
                st_file_attributes=0x400,
            )
        return metadata

    monkeypatch.setattr(journal_module.os, "lstat", simulated_lstat)

    with pytest.raises(WorkspaceJournalError, match="regular non-reparse file"):
        if state_kind == "lease":
            with lease.acquire(root_key):
                pytest.fail("reparse-point lease database must not be opened")
        else:
            DurableWorkspaceJournal(database)


@pytest.mark.skipif(os.name == "nt", reason="POSIX hard-link metadata protection")
def test_companion_refuses_hard_link_patch_target_without_modifying_either_name(tmp_path):
    from odei_api.services.workspace_handles import WorkspaceHandleRegistry

    project = tmp_path / "project"
    project.mkdir()
    original = project / "original.py"
    alias = project / "alias.py"
    original.write_text("trusted original", encoding="utf-8")
    os.link(original, alias)
    journal = DurableWorkspaceJournal(tmp_path / "state" / "journal.sqlite3")
    registry = WorkspaceHandleRegistry(journal=journal)
    workspace_id = registry.register_selected_root(project, allow_patch_apply=True)
    patch = _patch("alias.py", "trusted original", "untrusted replacement")

    try:
        with pytest.raises(ValueError, match="Hard-linked patch targets are not permitted"):
            registry.apply_patch_batch(workspace_id, [patch])

        assert original.read_text(encoding="utf-8") == "trusted original"
        assert alias.read_text(encoding="utf-8") == "trusted original"
        assert original.stat().st_ino == alias.stat().st_ino
        assert journal.pending(registry._grants[workspace_id].root_key) == []
    finally:
        registry.close()


@pytest.mark.skipif(os.name != "nt", reason="Windows hard-link metadata protection")
def test_companion_refuses_windows_hard_link_patch_target_without_modifying_either_name(
    tmp_path,
):
    """The Windows handle-based reader must reject aliases to the same inode."""
    from odei_api.services.windows_file_handles import UnsafeWindowsPath
    from odei_api.services.workspace_handles import WorkspaceHandleRegistry

    project = tmp_path / "project"
    project.mkdir()
    original = project / "original.py"
    alias = project / "alias.py"
    original.write_text("trusted original", encoding="utf-8")
    os.link(original, alias)
    journal = DurableWorkspaceJournal(tmp_path / "state" / "journal.sqlite3")
    registry = WorkspaceHandleRegistry(journal=journal)
    workspace_id = registry.register_selected_root(project, allow_patch_apply=True)
    patch = _patch("alias.py", "trusted original", "untrusted replacement")

    try:
        with pytest.raises(UnsafeWindowsPath, match="Hard-linked patch targets are not permitted"):
            registry.apply_patch_batch(workspace_id, [patch])

        assert original.read_text(encoding="utf-8") == "trusted original"
        assert alias.read_text(encoding="utf-8") == "trusted original"
        assert original.stat().st_ino == alias.stat().st_ino
        assert journal.pending(registry._grants[workspace_id].root_key) == []
    finally:
        registry.close()


def test_finish_rejects_receipt_with_lone_surrogate_as_validation_error(tmp_path):
    """Unpaired Unicode surrogates must not escape as raw encoding failures."""
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    root_key = "b" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )

    with pytest.raises(ValueError, match="valid UTF-8 JSON values"):
        journal.finish(
            transaction_id,
            state="committed",
            receipt={"message": "invalid-\ud800"},
        )

    pending = journal.pending(root_key)
    assert len(pending) == 1
    assert pending[0]["transaction_id"] == transaction_id



def test_prepare_rejects_lone_surrogate_in_manifest_path_before_persistence(tmp_path):
    """A path that cannot be encoded as UTF-8 must never reach SQLite persistence."""
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    root_key = "c" * 64
    patch = _patch("src/invalid-\ud800.py", "before", "after")

    with pytest.raises(ValueError, match="valid UTF-8"):
        journal.prepare(root_key, [patch], ["before"])

    assert journal.pending(root_key) == []

@pytest.mark.parametrize(
    "corrupt_manifest",
    [
        '[{"patch":{"path":"main.py","path":"other.py","operation":"update",'
        '"base_sha256":"' + hashlib.sha256(b"before").hexdigest() + '",'
        '"result_sha256":"' + hashlib.sha256(b"after").hexdigest() + '",'
        '"content":"after"},"before":"before"}]',
        '[{"patch":{"path":"main.py","operation":"update",'
        '"base_sha256":"' + hashlib.sha256(b"before").hexdigest() + '",'
        '"result_sha256":"' + hashlib.sha256(b"after").hexdigest() + '",'
        '"content":"after","extra":NaN},"before":"before"}]',
        '[{"patch":{"path":"main.py","operation":"update",'
        '"base_sha256":"' + hashlib.sha256(b"before").hexdigest() + '",'
        '"result_sha256":"' + hashlib.sha256(b"after").hexdigest() + '",'
        '"content":"after"},"before":"before","extra":Infinity}]',
    ],
)
def test_pending_rejects_ambiguous_or_nonstandard_json_manifests(
    tmp_path, corrupt_manifest,
):
    import sqlite3

    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    root_key = "8" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    with sqlite3.connect(journal.path) as connection:
        connection.execute(
            "UPDATE patch_transactions SET payload_json=? WHERE transaction_id=?",
            (corrupt_manifest, transaction_id),
        )

    with pytest.raises(WorkspaceJournalError, match="corrupt"):
        journal.pending(root_key)
