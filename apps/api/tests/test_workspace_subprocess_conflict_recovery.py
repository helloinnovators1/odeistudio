from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys

import pytest


@pytest.mark.parametrize("external_content", ["edited by user", ""])
def test_subprocess_crash_recovery_never_overwrites_external_edit(
    tmp_path, external_content,
):
    """A real process exit followed by a user edit must become a visible conflict."""
    from odei_api.services.workspace_handles import WorkspaceHandleRegistry
    from odei_api.services.workspace_patch_apply import WorkspacePatchRecoveryRequired
    from odei_api.services.workspace_transaction_journal import DurableWorkspaceJournal

    project = tmp_path / "project"
    project.mkdir()
    target = project / "main.py"
    target.write_text("before", encoding="utf-8")
    patch = {
        "path": "main.py",
        "operation": "update",
        "base_sha256": hashlib.sha256(b"before").hexdigest(),
        "result_sha256": hashlib.sha256(b"agent version").hexdigest(),
        "content": "agent version",
    }
    database = tmp_path / "state" / "journal.sqlite3"
    api_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(
        value for value in (api_root, env.get("PYTHONPATH", "")) if value
    )
    child = r"""
import json
import os
import sys

from odei_api.services import workspace_patch_apply
from odei_api.services.workspace_handles import WorkspaceHandleRegistry
from odei_api.services.workspace_transaction_journal import DurableWorkspaceJournal

project, database, encoded_patch = sys.argv[1:4]
patch = json.loads(encoded_patch)
original_apply = workspace_patch_apply.apply_single_file_patch

def apply_then_exit(grant, item):
    result = original_apply(grant, item)
    if item["path"] == patch["path"]:
        os._exit(73)
    return result

workspace_patch_apply.apply_single_file_patch = apply_then_exit
registry = WorkspaceHandleRegistry(journal=DurableWorkspaceJournal(database))
workspace_id = registry.register_selected_root(project, allow_patch_apply=True)
registry.apply_patch_batch(workspace_id, [patch])
os._exit(74)
"""
    completed = subprocess.run(
        [sys.executable, "-c", child, str(project), str(database), json.dumps(patch)],
        cwd=api_root,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert completed.returncode == 73, completed.stderr
    assert target.read_text(encoding="utf-8") == "agent version"

    # A different process/user edits the file after the agent process dies.
    target.write_text(external_content, encoding="utf-8")

    restarted = WorkspaceHandleRegistry(journal=DurableWorkspaceJournal(database))
    try:
        with pytest.raises(WorkspacePatchRecoveryRequired, match="conflicts"):
            restarted.register_selected_root(project, allow_patch_apply=True)
        assert target.read_text(encoding="utf-8") == external_content
    finally:
        restarted.close()


def test_subprocess_crash_recovers_entire_multifile_batch_after_second_operation(
    tmp_path,
):
    """A real process exit mid-batch must restore every file from the write-ahead journal."""
    from odei_api.services.workspace_handles import WorkspaceHandleRegistry
    from odei_api.services.workspace_transaction_journal import DurableWorkspaceJournal

    project = tmp_path / "project"
    project.mkdir()
    (project / "main.py").write_text("before", encoding="utf-8")
    (project / "deleted.txt").write_text("preserve me", encoding="utf-8")
    patches = [
        {
            "path": "main.py",
            "operation": "update",
            "base_sha256": hashlib.sha256(b"before").hexdigest(),
            "result_sha256": hashlib.sha256(b"after").hexdigest(),
            "content": "after",
        },
        {
            "path": "deleted.txt",
            "operation": "delete",
            "base_sha256": hashlib.sha256(b"preserve me").hexdigest(),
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
    database = tmp_path / "state" / "journal.sqlite3"
    api_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(
        value for value in (api_root, env.get("PYTHONPATH", "")) if value
    )
    child = r"""
import json
import os
import sys

from odei_api.services import workspace_patch_apply
from odei_api.services.workspace_handles import WorkspaceHandleRegistry
from odei_api.services.workspace_transaction_journal import DurableWorkspaceJournal

project, database, encoded_patches = sys.argv[1:4]
patches = json.loads(encoded_patches)
original_apply = workspace_patch_apply.apply_single_file_patch
calls = {"count": 0}

def apply_then_exit_after_second(grant, item):
    result = original_apply(grant, item)
    calls["count"] += 1
    if calls["count"] == 2:
        os._exit(73)
    return result

workspace_patch_apply.apply_single_file_patch = apply_then_exit_after_second
registry = WorkspaceHandleRegistry(journal=DurableWorkspaceJournal(database))
workspace_id = registry.register_selected_root(project, allow_patch_apply=True)
registry.apply_patch_batch(workspace_id, patches)
os._exit(74)
"""
    completed = subprocess.run(
        [
            sys.executable, "-c", child, str(project), str(database),
            json.dumps(patches),
        ],
        cwd=api_root,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert completed.returncode == 73, completed.stderr

    # The child died after update + delete, before the third create and before
    # the transaction's terminal commit record could be persisted.
    assert (project / "main.py").read_text(encoding="utf-8") == "after"
    assert not (project / "deleted.txt").exists()
    assert not (project / "created.txt").exists()

    restarted = WorkspaceHandleRegistry(journal=DurableWorkspaceJournal(database))
    try:
        recovered_id = restarted.register_selected_root(
            project, allow_patch_apply=True
        )
        assert restarted.read_text(recovered_id, "main.py") == "before"
        assert restarted.read_text(recovered_id, "deleted.txt") == "preserve me"
        assert not (project / "created.txt").exists()
    finally:
        restarted.close()



def test_subprocess_crash_after_final_filesystem_operation_recovers_batch(
    tmp_path,
):
    """A crash after every file mutation but before commit still rolls back all files."""
    from odei_api.services.workspace_handles import WorkspaceHandleRegistry
    from odei_api.services.workspace_transaction_journal import DurableWorkspaceJournal

    project = tmp_path / "project"
    project.mkdir()
    (project / "main.py").write_text("before", encoding="utf-8")
    (project / "deleted.txt").write_text("preserve me", encoding="utf-8")
    patches = [
        {
            "path": "main.py",
            "operation": "update",
            "base_sha256": hashlib.sha256(b"before").hexdigest(),
            "result_sha256": hashlib.sha256(b"after").hexdigest(),
            "content": "after",
        },
        {
            "path": "deleted.txt",
            "operation": "delete",
            "base_sha256": hashlib.sha256(b"preserve me").hexdigest(),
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
    database = tmp_path / "state" / "journal.sqlite3"
    api_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(
        value for value in (api_root, env.get("PYTHONPATH", "")) if value
    )
    child = r"""
import json
import os
import sys

from odei_api.services import workspace_patch_apply
from odei_api.services.workspace_handles import WorkspaceHandleRegistry
from odei_api.services.workspace_transaction_journal import DurableWorkspaceJournal

project, database, encoded_patches = sys.argv[1:4]
patches = json.loads(encoded_patches)
original_apply = workspace_patch_apply.apply_single_file_patch
calls = {"count": 0}

def apply_then_exit_after_third(grant, item):
    result = original_apply(grant, item)
    calls["count"] += 1
    if calls["count"] == 3:
        os._exit(73)
    return result

workspace_patch_apply.apply_single_file_patch = apply_then_exit_after_third
registry = WorkspaceHandleRegistry(journal=DurableWorkspaceJournal(database))
workspace_id = registry.register_selected_root(project, allow_patch_apply=True)
registry.apply_patch_batch(workspace_id, patches)
os._exit(74)
"""
    completed = subprocess.run(
        [
            sys.executable, "-c", child, str(project), str(database),
            json.dumps(patches),
        ],
        cwd=api_root,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert completed.returncode == 73, completed.stderr

    # All filesystem operations completed, but the process died before the
    # batch could write its terminal transaction record.
    assert (project / "main.py").read_text(encoding="utf-8") == "after"
    assert not (project / "deleted.txt").exists()
    assert (project / "created.txt").read_text(encoding="utf-8") == "created"

    restarted = WorkspaceHandleRegistry(journal=DurableWorkspaceJournal(database))
    try:
        recovered_id = restarted.register_selected_root(
            project, allow_patch_apply=True
        )
        assert restarted.read_text(recovered_id, "main.py") == "before"
        assert restarted.read_text(recovered_id, "deleted.txt") == "preserve me"
        assert not (project / "created.txt").exists()
    finally:
        restarted.close()



def test_subprocess_crash_before_first_filesystem_mutation_recovers_pending_batch(
    tmp_path,
):
    """A prepared write-ahead record is safely finalized after a pre-mutation crash."""
    from odei_api.services.workspace_handles import WorkspaceHandleRegistry
    from odei_api.services.workspace_transaction_journal import DurableWorkspaceJournal

    project = tmp_path / "project"
    project.mkdir()
    (project / "main.py").write_text("before", encoding="utf-8")
    patches = [
        {
            "path": "main.py",
            "operation": "update",
            "base_sha256": hashlib.sha256(b"before").hexdigest(),
            "result_sha256": hashlib.sha256(b"after").hexdigest(),
            "content": "after",
        }
    ]
    database = tmp_path / "state" / "journal.sqlite3"
    api_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(
        value for value in (api_root, env.get("PYTHONPATH", "")) if value
    )
    child = r"""
import json
import os
import sys

from odei_api.services import workspace_patch_apply
from odei_api.services.workspace_handles import WorkspaceHandleRegistry
from odei_api.services.workspace_transaction_journal import DurableWorkspaceJournal

project, database, encoded_patches = sys.argv[1:4]
patches = json.loads(encoded_patches)

def exit_before_mutation(grant, item):
    os._exit(73)

workspace_patch_apply.apply_single_file_patch = exit_before_mutation
registry = WorkspaceHandleRegistry(journal=DurableWorkspaceJournal(database))
workspace_id = registry.register_selected_root(project, allow_patch_apply=True)
registry.apply_patch_batch(workspace_id, patches)
os._exit(74)
"""
    completed = subprocess.run(
        [
            sys.executable, "-c", child, str(project), str(database),
            json.dumps(patches),
        ],
        cwd=api_root,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert completed.returncode == 73, completed.stderr
    assert (project / "main.py").read_text(encoding="utf-8") == "before"

    restarted = WorkspaceHandleRegistry(journal=DurableWorkspaceJournal(database))
    try:
        recovered_id = restarted.register_selected_root(
            project, allow_patch_apply=True
        )
        assert restarted.read_text(recovered_id, "main.py") == "before"
    finally:
        restarted.close()



@pytest.mark.skipif(os.name != "posix", reason="POSIX directory fsync boundary")
def test_subprocess_crash_after_atomic_rename_before_directory_fsync_recovers(
    tmp_path,
):
    """A crash after rename but before parent-directory fsync is recoverable."""
    from odei_api.services.workspace_handles import WorkspaceHandleRegistry
    from odei_api.services.workspace_transaction_journal import DurableWorkspaceJournal

    project = tmp_path / "project"
    project.mkdir()
    target = project / "main.py"
    target.write_text("before", encoding="utf-8")
    patches = [
        {
            "path": "main.py",
            "operation": "update",
            "base_sha256": hashlib.sha256(b"before").hexdigest(),
            "result_sha256": hashlib.sha256(b"after").hexdigest(),
            "content": "after",
        }
    ]
    database = tmp_path / "state" / "journal.sqlite3"
    api_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(
        value for value in (api_root, env.get("PYTHONPATH", "")) if value
    )
    child = r"""
import json
import os
import stat
import sys

from odei_api.services.handles import WorkspaceHandleRegistry
from odei_api.services.workspace_transaction_journal import DurableWorkspaceJournal

project, database, encoded_patches = sys.argv[1:4]
patches = json.loads(encoded_patches)
original_fsync = os.fsync

def exit_before_directory_fsync(descriptor):
    if stat.S_ISDIR(os.fstat(descriptor).st_mode):
        os._exit(73)
    original_fsync(descriptor)

os.fsync = exit_before_directory_fsync
registry = WorkspaceHandleRegistry(journal=DurableWorkspaceJournal(database))
workspace_id = registry.register_selected_root(project, allow_patch_apply=True)
registry.apply_patch_batch(workspace_id, patches)
os._exit(74)
"""
    # Import paths are resolved relative to the API package root in the child.
    child = child.replace(
        "odei_api.services.handles",
        "odei_api.services.workspace_handles",
    )
    completed = subprocess.run(
        [
            sys.executable, "-c", child, str(project), str(database),
            json.dumps(patches),
        ],
        cwd=api_root,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert completed.returncode == 73, completed.stderr
    # The atomic namespace replacement occurred; its parent-directory fsync
    # was deliberately interrupted before the transaction could be finalized.
    assert target.read_text(encoding="utf-8") == "after"

    restarted = WorkspaceHandleRegistry(journal=DurableWorkspaceJournal(database))
    try:
        recovered_id = restarted.register_selected_root(
            project, allow_patch_apply=True
        )
        assert restarted.read_text(recovered_id, "main.py") == "before"
    finally:
        restarted.close()
