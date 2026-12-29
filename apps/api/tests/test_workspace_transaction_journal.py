from __future__ import annotations

import hashlib
import os

import pytest

from odei_api.services.workspace_transaction_journal import (
    DurableWorkspaceJournal,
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


@pytest.mark.parametrize("root_key", ["g" * 64, "A" * 64, "0" * 63, None, True])
def test_journal_rejects_noncanonical_root_keys_on_every_lookup(tmp_path, root_key):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    patch = _patch("main.py", "old", "new")
    with pytest.raises(ValueError, match="root key"):
        journal.prepare(root_key, [patch], ["old"])
    with pytest.raises(ValueError, match="root key"):
        journal.pending(root_key)
    with pytest.raises(ValueError, match="root key"):
        journal.receipt(root_key, "transaction-id")


@pytest.mark.parametrize(
    "paths",
    [
        ("src", "src/main.py"),
        ("src/main.py", "src"),
        ("SRC", "src/main.py"),
        ("src/main.py", "SRC"),
    ],
)
def test_journal_rejects_file_parent_path_collisions(tmp_path, paths):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    patches = [_patch(path, "old", "new") for path in paths]

    with pytest.raises(ValueError, match="file/parent path conflicts"):
        journal.prepare("e" * 64, patches, ["old", "old"])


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
    root_key = registry._grants[workspace_id].root_key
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

    # Once the external edit is reconciled to the approved post-image, a
    # subsequent startup recovery must finish the retained conflict record.
    (project / "main.py").write_text("after", encoding="utf-8")
    retry_registry = WorkspaceHandleRegistry(journal=journal)
    try:
        recovered_id = retry_registry.register_selected_root(
            project, allow_patch_apply=True
        )
        assert retry_registry.read_text(recovered_id, "main.py") == "before"
        assert (project / "deleted.txt").read_text(encoding="utf-8") == "preserve me"
        assert not (project / "created.txt").exists()
        assert journal.pending(root_key) == []
    finally:
        retry_registry.close()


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



def test_conflicted_transaction_can_be_rechecked_and_recovered(tmp_path):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    root_key = "a" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    journal.finish(
        transaction_id, state="conflict",
        receipt={"recovery_conflicts": ["main.py"]},
    )

    # A later recovery pass may discover that the external conflict was
    # resolved. It must be able to finalize the retained write-ahead record.
    journal.finish(
        transaction_id, state="recovered",
        receipt={"recovered": True, "restored_paths": []},
    )

    assert journal.pending(root_key) == []
    assert journal.receipt(root_key, transaction_id) == {
        "transaction_id": transaction_id,
        "state": "recovered",
        "receipt": {"recovered": True, "restored_paths": []},
    }


def test_conflicted_transaction_cannot_be_relabelled_as_committed(tmp_path):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    root_key = "b" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    journal.finish(
        transaction_id, state="conflict",
        receipt={"recovery_conflicts": ["main.py"]},
    )

    with pytest.raises(WorkspaceJournalError, match="recoverable conflict"):
        journal.finish(transaction_id, state="committed", receipt={"ok": True})

    assert journal.pending(root_key)[0]["transaction_id"] == transaction_id
    assert journal.receipt(root_key, transaction_id)["state"] == "conflict"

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



def test_pending_revalidates_corrupt_persisted_manifest_before_recovery(tmp_path):
    import sqlite3

    database = tmp_path / "journal.sqlite3"
    journal = DurableWorkspaceJournal(database)
    root_key = "6" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("src/main.py", "before", "after")], ["before"]
    )
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE patch_transactions SET payload_json=? WHERE transaction_id=?",
            (
                (
                    '[{"patch":{"path":"../escape","operation":"delete","base_sha256":null,'
                    '"result_sha256":null,"content":null},"before":"secret"}]'
                ),
                transaction_id,
            ),
        )

    with pytest.raises(WorkspaceJournalError, match="corrupt"):
        journal.pending(root_key)


def test_receipt_rejects_corrupt_json_and_non_object_values(tmp_path):
    import sqlite3

    database = tmp_path / "journal.sqlite3"
    journal = DurableWorkspaceJournal(database)
    root_key = "7" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    journal.finish(transaction_id, state="committed", receipt={"ok": True})

    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE patch_transactions SET receipt_json=? WHERE transaction_id=?",
            ("not-json", transaction_id),
        )
    with pytest.raises(WorkspaceJournalError, match="receipt is corrupt"):
        journal.receipt(root_key, transaction_id)


@pytest.mark.parametrize("receipt", [None, [], "text"])
def test_finish_rejects_non_object_receipts(tmp_path, receipt):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    transaction_id = journal.prepare(
        "8" * 64, [_patch("main.py", "before", "after")], ["before"]
    )
    with pytest.raises(TypeError, match="receipt"):
        journal.finish(transaction_id, state="committed", receipt=receipt)


def test_finish_rejects_non_finite_receipt_values(tmp_path):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    transaction_id = journal.prepare(
        "8" * 64, [_patch("main.py", "before", "after")], ["before"]
    )
    with pytest.raises(ValueError, match="receipt"):
        journal.finish(
            transaction_id, state="committed", receipt={"value": float("nan")}
        )


@pytest.mark.parametrize("terminal_state", ["committed", "recovered", "conflict"])
def test_terminal_journal_state_cannot_be_rewritten(tmp_path, terminal_state):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    root_key = "9" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    original_receipt = {"state": terminal_state}
    journal.finish(transaction_id, state=terminal_state, receipt=original_receipt)

    with pytest.raises(WorkspaceJournalError, match="Pending transaction was not found"):
        journal.finish(
            transaction_id,
            state="committed" if terminal_state != "committed" else "recovered",
            receipt={"state": "rewritten"},
        )

    assert journal.receipt(root_key, transaction_id) == {
        "transaction_id": transaction_id,
        "state": terminal_state,
        "receipt": original_receipt,
    }


@pytest.mark.parametrize("transaction_id", [None, [], {}, "", "x" * 129])
def test_finish_rejects_invalid_transaction_ids_before_database_update(tmp_path, transaction_id):
    journal = DurableWorkspaceJournal(tmp_path / "journal.sqlite3")
    with pytest.raises(ValueError, match="Transaction ID"):
        journal.finish(
            transaction_id, state="committed", receipt={"ok": True}
        )

@pytest.mark.parametrize("state,receipt_json", [
    ("pending", '{"ok": true}'),
    ("committed", None),
    ("recovered", "null"),
    ("conflict", '"not-an-object"'),
    ("invalid", '{"ok": true}'),
])
def test_receipt_rejects_inconsistent_or_invalid_persisted_state(
    tmp_path, state, receipt_json,
):
    import sqlite3

    database = tmp_path / "journal.sqlite3"
    journal = DurableWorkspaceJournal(database)
    root_key = "a" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    with sqlite3.connect(database) as connection:
        connection.execute("PRAGMA ignore_check_constraints = ON")
        connection.execute(
            "UPDATE patch_transactions SET state=?, receipt_json=? WHERE transaction_id=?",
            (state, receipt_json, transaction_id),
        )

    with pytest.raises(WorkspaceJournalError, match="corrupt|missing"):
        journal.receipt(root_key, transaction_id)



@pytest.mark.parametrize(
    "state,payload_json",
    [
        ("committed", '[{"patch":{},"before":"before"}]'),
        ("recovered", '[{"patch":{},"before":"before"}]'),
        ("conflict", "[]"),
        ("pending", "[]"),
    ],
)
def test_receipt_rejects_payload_inconsistent_with_transaction_state(
    tmp_path, state, payload_json,
):
    import sqlite3

    database = tmp_path / "journal.sqlite3"
    journal = DurableWorkspaceJournal(database)
    root_key = "b" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    if state != "pending":
        journal.finish(transaction_id, state=state, receipt={"state": state})
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE patch_transactions SET payload_json=? WHERE transaction_id=?",
            (payload_json, transaction_id),
        )

    with pytest.raises(WorkspaceJournalError, match="payload is (corrupt|missing)"):
        journal.receipt(root_key, transaction_id)

@pytest.mark.parametrize("receipt_json", [
    '{"value": NaN}',
    '{"value": Infinity}',
    '{"value": -Infinity}',
])
def test_receipt_rejects_non_finite_persisted_json_constants(tmp_path, receipt_json):
    import sqlite3

    database = tmp_path / "journal.sqlite3"
    journal = DurableWorkspaceJournal(database)
    root_key = "b" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    journal.finish(transaction_id, state="committed", receipt={"ok": True})
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE patch_transactions SET receipt_json=? WHERE transaction_id=?",
            (receipt_json, transaction_id),
        )

    with pytest.raises(WorkspaceJournalError, match="receipt is corrupt"):
        journal.receipt(root_key, transaction_id)


@pytest.mark.parametrize("receipt_json", [
    '{"ok": true, "ok": false}',
    '{"outer": {"value": 1, "value": 2}}',
    '{"value": 1e9999}',
    '{"value": -1e9999}',
])
def test_receipt_rejects_ambiguous_or_overflowing_json_numbers(tmp_path, receipt_json):
    import sqlite3

    database = tmp_path / "journal.sqlite3"
    journal = DurableWorkspaceJournal(database)
    root_key = "c" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    journal.finish(transaction_id, state="committed", receipt={"ok": True})
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE patch_transactions SET receipt_json=? WHERE transaction_id=?",
            (receipt_json, transaction_id),
        )

    with pytest.raises(WorkspaceJournalError, match="receipt is corrupt"):
        journal.receipt(root_key, transaction_id)


@pytest.mark.parametrize("receipt_json", [
    " " * (64 * 1024 + 1),
    "[" * 1100 + "0" + "]" * 1100,
])
def test_receipt_rejects_oversized_or_excessively_nested_persisted_json(
    tmp_path, receipt_json,
):
    import sqlite3

    database = tmp_path / "journal.sqlite3"
    journal = DurableWorkspaceJournal(database)
    root_key = "d" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    journal.finish(transaction_id, state="committed", receipt={"ok": True})
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE patch_transactions SET receipt_json=? WHERE transaction_id=?",
            (receipt_json, transaction_id),
        )

    with pytest.raises(WorkspaceJournalError, match="receipt is corrupt"):
        journal.receipt(root_key, transaction_id)


def test_pending_rejects_duplicate_keys_in_persisted_manifest(tmp_path):
    import sqlite3

    database = tmp_path / "journal.sqlite3"
    journal = DurableWorkspaceJournal(database)
    root_key = "e" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    with sqlite3.connect(database) as connection:
        raw = connection.execute(
            "SELECT payload_json FROM patch_transactions WHERE transaction_id=?",
            (transaction_id,),
        ).fetchone()[0]
        corrupted = raw.replace(
            '"path":"main.py"', '"path":"other.py","path":"main.py"', 1
        )
        assert corrupted != raw
        connection.execute(
            "UPDATE patch_transactions SET payload_json=? WHERE transaction_id=?",
            (corrupted, transaction_id),
        )

    with pytest.raises(WorkspaceJournalError, match="Pending workspace journal record is corrupt"):
        journal.pending(root_key)


@pytest.mark.parametrize("corrupted_payload,max_bytes", [
    (" " * 65, 64),
    ("[" * 1100 + "0" + "]" * 1100, 5000),
    (b"\xff", 64),
])
def test_pending_rejects_oversized_nested_or_non_text_payload(
    tmp_path, monkeypatch, corrupted_payload, max_bytes,
):
    import sqlite3

    from odei_api.services import workspace_transaction_journal as journal_module

    database = tmp_path / "journal.sqlite3"
    journal = DurableWorkspaceJournal(database)
    root_key = "f" * 64
    transaction_id = journal.prepare(
        root_key, [_patch("main.py", "before", "after")], ["before"]
    )
    monkeypatch.setattr(journal_module, "MAX_JOURNAL_PAYLOAD_BYTES", max_bytes)
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE patch_transactions SET payload_json=? WHERE transaction_id=?",
            (sqlite3.Binary(corrupted_payload) if isinstance(corrupted_payload, bytes) else corrupted_payload, transaction_id),
        )

    with pytest.raises(WorkspaceJournalError, match="Pending workspace journal record is corrupt"):
        journal.pending(root_key)


def test_prepare_rejects_serialized_payload_over_limit_before_journal_write(
    tmp_path, monkeypatch,
):
    import sqlite3

    from odei_api.services import workspace_transaction_journal as journal_module

    database = tmp_path / "journal.sqlite3"
    journal = DurableWorkspaceJournal(database)
    monkeypatch.setattr(journal_module, "MAX_JOURNAL_PAYLOAD_BYTES", 64)

    with pytest.raises(ValueError, match="serialized payload limit"):
        journal.prepare(
            "1" * 64, [_patch("main.py", "before", "after")], ["before"]
        )

    with sqlite3.connect(database) as connection:
        assert connection.execute(
            "SELECT COUNT(*) FROM patch_transactions"
        ).fetchone()[0] == 0

def _hold_workspace_lease_in_child(directory, root_key, acquired):
    from threading import Event

    from odei_api.services.workspace_transaction_journal import DurableWorkspaceLease

    lease = DurableWorkspaceLease(directory, timeout_seconds=5)
    with lease.acquire(root_key):
        acquired.set()
        Event().wait(30)


def test_workspace_lease_is_exclusive_across_processes_and_released_after_crash(tmp_path):
    import multiprocessing

    from odei_api.services.workspace_transaction_journal import DurableWorkspaceLease

    context = multiprocessing.get_context("spawn")
    directory = str(tmp_path / "workspace-leases")
    root_key = "9" * 64
    acquired = context.Event()
    owner = context.Process(
        target=_hold_workspace_lease_in_child,
        args=(directory, root_key, acquired),
    )
    owner.start()
    try:
        assert acquired.wait(10), "child process did not acquire the workspace lease"
        contender = DurableWorkspaceLease(directory, timeout_seconds=0.2)
        with pytest.raises(WorkspaceJournalError, match="busy"), contender.acquire(root_key):
            pytest.fail("a second process entered an already leased workspace")
    finally:
        if owner.is_alive():
            owner.terminate()
        owner.join(10)

    assert owner.exitcode is not None
    # The SQLite write lock must be released by the OS even when the owner
    # process is terminated without running the context manager's cleanup.
    with DurableWorkspaceLease(directory, timeout_seconds=1).acquire(root_key):
        pass



def test_failed_commit_receipt_persistence_leaves_batch_recoverable_after_restart(
    tmp_path, monkeypatch,
):
    from odei_api.services.workspace_handles import WorkspaceHandleRegistry

    project = tmp_path / "project"
    project.mkdir()
    (project / "main.py").write_text("before", encoding="utf-8")
    (project / "deleted.txt").write_text("preserve me", encoding="utf-8")
    journal = DurableWorkspaceJournal(tmp_path / "state" / "journal.sqlite3")
    registry = WorkspaceHandleRegistry(journal=journal)
    workspace_id = registry.register_selected_root(project, allow_patch_apply=True)
    root_key = registry._grants[workspace_id].root_key
    real_finish = journal.finish

    def fail_commit_receipt(transaction_id, *, state, receipt):
        if state == "committed":
            raise WorkspaceJournalError("injected commit receipt persistence failure")
        return real_finish(transaction_id, state=state, receipt=receipt)

    monkeypatch.setattr(journal, "finish", fail_commit_receipt)
    with pytest.raises(WorkspaceJournalError, match="commit receipt persistence failure"):
        registry.apply_patch_batch(workspace_id, _batch_for_recovery(project))

    # All namespace operations completed, but the commit receipt did not.
    # The durable before-images must remain available for startup recovery.
    assert (project / "main.py").read_text(encoding="utf-8") == "after"
    assert not (project / "deleted.txt").exists()
    assert (project / "created.txt").read_text(encoding="utf-8") == "created"
    pending = journal.pending(root_key)
    assert len(pending) == 1
    assert len(pending[0]["files"]) == 3
    registry.close()

    monkeypatch.setattr(journal, "finish", real_finish)
    restarted = WorkspaceHandleRegistry(journal=journal)
    try:
        recovered_id = restarted.register_selected_root(
            project, allow_patch_apply=True
        )
        assert restarted.read_text(recovered_id, "main.py") == "before"
        assert restarted.read_text(recovered_id, "deleted.txt") == "preserve me"
        assert not (project / "created.txt").exists()
        assert journal.pending(root_key) == []
        receipt = journal.receipt(root_key, pending[0]["transaction_id"])
        assert receipt == {
            "transaction_id": pending[0]["transaction_id"],
            "state": "recovered",
            "receipt": {
                "recovered": True,
                "restored_paths": ["created.txt", "deleted.txt", "main.py"],
            },
        }
    finally:
        restarted.close()

def test_recovery_receipt_persistence_failure_is_retryable_after_restart(
    tmp_path, monkeypatch,
):
    from odei_api.services import workspace_patch_apply
    from odei_api.services.workspace_handles import WorkspaceHandleRegistry

    project = tmp_path / "project"
    project.mkdir()
    (project / "main.py").write_text("before", encoding="utf-8")
    (project / "deleted.txt").write_text("preserve me", encoding="utf-8")
    journal = DurableWorkspaceJournal(tmp_path / "state" / "journal.sqlite3")
    first = WorkspaceHandleRegistry(journal=journal)
    workspace_id = first.register_selected_root(project, allow_patch_apply=True)
    root_key = first._grants[workspace_id].root_key
    real_apply = workspace_patch_apply.apply_single_file_patch
    calls = {"count": 0}

    def interrupt_batch(grant, item):
        calls["count"] += 1
        if calls["count"] == 3:
            raise KeyboardInterrupt("simulated abrupt termination")
        return real_apply(grant, item)

    monkeypatch.setattr(workspace_patch_apply, "apply_single_file_patch", interrupt_batch)
    with pytest.raises(KeyboardInterrupt):
        first.apply_patch_batch(workspace_id, _batch_for_recovery(project))
    first.close()
    monkeypatch.setattr(workspace_patch_apply, "apply_single_file_patch", real_apply)

    real_finish = journal.finish

    def fail_recovered_receipt(transaction_id, *, state, receipt):
        if state == "recovered":
            raise WorkspaceJournalError("injected recovery receipt persistence failure")
        return real_finish(transaction_id, state=state, receipt=receipt)

    monkeypatch.setattr(journal, "finish", fail_recovered_receipt)
    recovering = WorkspaceHandleRegistry(journal=journal)
    try:
        with pytest.raises(
            WorkspaceJournalError, match="recovery receipt persistence failure"
        ):
            recovering.register_selected_root(project, allow_patch_apply=True)
    finally:
        recovering.close()

    # Filesystem rollback completed, but the durable journal must retain its
    # before-images because the terminal recovery receipt was not persisted.
    assert (project / "main.py").read_text(encoding="utf-8") == "before"
    assert (project / "deleted.txt").read_text(encoding="utf-8") == "preserve me"
    assert not (project / "created.txt").exists()
    pending = journal.pending(root_key)
    assert len(pending) == 1
    assert len(pending[0]["files"]) == 3

    monkeypatch.setattr(journal, "finish", real_finish)
    restarted = WorkspaceHandleRegistry(journal=journal)
    try:
        recovered_id = restarted.register_selected_root(
            project, allow_patch_apply=True
        )
        assert restarted.read_text(recovered_id, "main.py") == "before"
        assert restarted.read_text(recovered_id, "deleted.txt") == "preserve me"
        assert not (project / "created.txt").exists()
        assert journal.pending(root_key) == []
        receipt = journal.receipt(root_key, pending[0]["transaction_id"])
        assert receipt["state"] == "recovered"
        assert receipt["receipt"]["recovered"] is True
    finally:
        restarted.close()
