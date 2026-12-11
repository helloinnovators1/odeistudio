from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pytest

from odei_api.services.workspace_changes import (
    WorkspaceChangeError,
    capture_workspace_changes,
)


def archive_with(**files: bytes) -> bytes:
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, value in files.items():
            archive.writestr(name, value)
    return stream.getvalue()


def test_capture_workspace_changes_returns_hashed_review_payload(tmp_path):
    archive = archive_with(**{"README.md": b"before", "remove.txt": b"gone"})
    (tmp_path / "README.md").write_text("after", encoding="utf-8")
    (tmp_path / "new.txt").write_text("added", encoding="utf-8")

    result = capture_workspace_changes(archive, tmp_path)

    assert result["status"] == "ready"
    assert result["changed_file_count"] == 3
    assert result["base_files"] == {"README.md": "before", "remove.txt": "gone"}
    assert result["changes"] == {"README.md": "after", "new.txt": "added", "remove.txt": None}
    assert len(result["expected_base_hashes"]["README.md"]) == 64
    assert result["expected_base_hashes"]["new.txt"] is None


def test_capture_workspace_changes_reports_unchanged_workspace(tmp_path):
    archive = archive_with(**{"README.md": b"same"})
    (tmp_path / "README.md").write_bytes(b"same")

    result = capture_workspace_changes(archive, tmp_path)

    assert result["status"] == "unchanged"
    assert result["changed_file_count"] == 0
    assert result["changes"] == {}


@pytest.mark.parametrize("name", [".env", "id_rsa", "secrets/token.txt", ".ssh/config", "../escape.txt"])
def test_capture_workspace_changes_rejects_credential_and_traversal_paths(tmp_path, name):
    archive = archive_with(**{name: b"secret"})
    with pytest.raises(WorkspaceChangeError):
        capture_workspace_changes(archive, tmp_path)


def test_capture_workspace_changes_rejects_worker_created_symlinks(tmp_path):
    archive = archive_with(**{"README.md": b"before"})
    target = tmp_path.parent / "outside.txt"
    target.write_text("outside", encoding="utf-8")
    try:
        (tmp_path / "link.txt").symlink_to(target)
    except OSError:
        pytest.skip("symlink creation is unavailable on this runner")

    with pytest.raises(WorkspaceChangeError, match="symbolic link|link or special"):
        capture_workspace_changes(archive, tmp_path)


def test_capture_workspace_changes_rejects_binary_and_oversized_files(tmp_path):
    archive = archive_with(**{"README.md": b"before"})
    (tmp_path / "binary.dat").write_bytes(b"\x00\x01")

    with pytest.raises(WorkspaceChangeError, match="binary"):
        capture_workspace_changes(archive, tmp_path)


def test_capture_workspace_changes_rejects_nested_new_files_until_supported(tmp_path):
    archive = archive_with(**{"README.md": b"before"})
    nested = tmp_path / "new"
    nested.mkdir()
    (nested / "file.txt").write_text("new", encoding="utf-8")
    with pytest.raises(WorkspaceChangeError, match="workspace-root paths"):
        capture_workspace_changes(archive, tmp_path)
