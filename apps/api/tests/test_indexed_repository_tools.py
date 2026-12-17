import hashlib
import json

import pytest

from odei_api.services.indexed_repository_tools import (
    IndexedRepositoryToolError,
    IndexedRepositoryTools,
)


def make_tools():
    return IndexedRepositoryTools(
        [
            {
                "path": "apps/api/main.py", "line_start": 10,
                "text": "def require_project_access():\n    verify_tenant()\n",
                "sha256": "a" * 64, "revision": 4, "snapshot_id": "snapshot-4",
            },
            {
                "path": "apps/web/src/panel.tsx", "line_start": 20,
                "text": "export function NexusPanel() {\n  return null;\n}\n",
                "sha256": "b" * 64, "revision": 4, "snapshot_id": "snapshot-4",
            },
        ],
        revision=4, snapshot_id="snapshot-4", snapshot_sha256="c" * 64,
    )


def test_indexed_repository_tools_list_search_and_read_with_snapshot_provenance():
    tools = make_tools()
    listed = json.loads(tools.execute("list_indexed_repository_files", {}))
    assert listed["chunk_count"] == 2
    assert {item["path"] for item in listed["files"]} == {
        "apps/api/main.py", "apps/web/src/panel.tsx",
    }
    assert listed["snapshot_sha256"] == "c" * 64

    found = json.loads(tools.execute("search_indexed_repository", {"query": "verify_tenant"}))
    assert found["matches"][0]["path"] == "apps/api/main.py"
    assert found["matches"][0]["line"] == 11
    assert found["matches"][0]["revision"] == 4
    assert found["matches"][0]["snapshot_id"] == "snapshot-4"

    read = json.loads(tools.execute(
        "read_indexed_repository_chunk",
        {"path": "apps/api/main.py", "line_start": 10},
    ))
    assert "require_project_access" in read["text"]
    assert read["snapshot_sha256"] == "c" * 64


def test_indexed_repository_tools_reject_unindexed_paths_and_unknown_tools():
    tools = make_tools()
    with pytest.raises(IndexedRepositoryToolError, match="not in the active"):
        tools.execute("read_indexed_repository_chunk", {
            "path": "../outside.py", "line_start": 1,
        })
    with pytest.raises(IndexedRepositoryToolError, match="not registered"):
        tools.execute("run_shell", {"command": "whoami"})


@pytest.mark.parametrize("path", ["../outside.py", "/etc/passwd", "src\\..\\secret.py"])
def test_indexed_repository_tools_reject_unsafe_index_paths(path):
    with pytest.raises(IndexedRepositoryToolError):
        IndexedRepositoryTools(
            [{
                "path": path, "line_start": 1, "text": "x",
                "sha256": "a" * 64, "revision": 4, "snapshot_id": "snapshot-4",
            }],
            revision=4, snapshot_id="snapshot-4", snapshot_sha256="c" * 64,
        )


def test_indexed_repository_tools_reject_wrong_revision_and_oversized_context():
    with pytest.raises(IndexedRepositoryToolError, match="provenance"):
        IndexedRepositoryTools(
            [{
                "path": "src/main.py", "line_start": 1, "text": "x",
                "sha256": "a" * 64, "revision": 3, "snapshot_id": "snapshot-3",
            }],
            revision=4, snapshot_id="snapshot-4", snapshot_sha256="c" * 64,
        )
    with pytest.raises(IndexedRepositoryToolError, match="budget"):
        IndexedRepositoryTools(
            [
                {
                    "path": "src/main.py", "line_start": line_start, "text": "x" * 8_000,
                    "sha256": "a" * 64, "revision": 4, "snapshot_id": "snapshot-4",
                }
                for line_start in range(1, 252)
            ],
            revision=4, snapshot_id="snapshot-4", snapshot_sha256="c" * 64,
        )


def test_indexed_repository_tool_schemas_are_strict():
    schemas = IndexedRepositoryTools.schemas()
    assert {item["name"] for item in schemas} == {
        "list_indexed_repository_files",
        "search_indexed_repository",
        "read_indexed_repository_chunk",
        "read_indexed_repository_file",
        "propose_indexed_repository_file_change",
    }
    assert all(item["parameters"]["additionalProperties"] is False for item in schemas)


def test_indexed_repository_tools_read_full_snapshot_file_and_capture_review_only_proposal(tmp_path):
    original = "def require_project_access():\\n    return True\\n"
    target = tmp_path / "src" / "auth.py"
    target.parent.mkdir()
    target.write_text(original, encoding="utf-8")
    digest = hashlib.sha256(original.encode("utf-8")).hexdigest()
    tools = IndexedRepositoryTools(
        [], revision=9, snapshot_id="snapshot-9", snapshot_sha256="d" * 64,
    )
    tools.bind_snapshot(tmp_path, {"src/auth.py": digest})

    listed = json.loads(tools.execute("list_indexed_repository_files", {}))
    assert listed["files"] == [{"path": "src/auth.py", "indexed_chunks": 0}]
    read = json.loads(tools.execute("read_indexed_repository_file", {"path": "src/auth.py"}))
    assert read["content"] == original
    assert read["sha256"] == digest
    assert read["snapshot_id"] == "snapshot-9"

    replacement = "def require_project_access():\\n    return verify_tenant_membership()\\n"
    result = json.loads(tools.execute(
        "propose_indexed_repository_file_change",
        {"path": "src/auth.py", "content": replacement},
    ))
    assert result["proposal_captured"] is True
    assert result["mode"] == "review_only"
    assert result["writes_performed"] is False
    assert tools.proposal_base_files == {"src/auth.py": original}
    assert tools.proposed_changes == {"src/auth.py": replacement}
    assert target.read_text(encoding="utf-8") == original


def test_indexed_repository_tools_reject_changed_snapshot_file_hash(tmp_path):
    target = tmp_path / "src" / "auth.py"
    target.parent.mkdir()
    target.write_text("print('changed')", encoding="utf-8")
    tools = IndexedRepositoryTools(
        [], revision=9, snapshot_id="snapshot-9", snapshot_sha256="d" * 64,
    )
    tools.bind_snapshot(tmp_path, {"src/auth.py": "a" * 64})
    with pytest.raises(IndexedRepositoryToolError, match="hash no longer matches"):
        tools.execute("read_indexed_repository_file", {"path": "src/auth.py"})


def test_indexed_repository_tools_reject_unindexed_snapshot_file_and_sensitive_patch_path(tmp_path):
    target = tmp_path / "src" / "main.py"
    target.parent.mkdir()
    target.write_text("print('ok')", encoding="utf-8")
    digest = hashlib.sha256(b"print('ok')").hexdigest()
    tools = IndexedRepositoryTools(
        [], revision=9, snapshot_id="snapshot-9", snapshot_sha256="d" * 64,
    )
    tools.bind_snapshot(tmp_path, {"src/main.py": digest})
    with pytest.raises(IndexedRepositoryToolError, match="not in the active"):
        tools.execute("read_indexed_repository_file", {"path": ".env"})
    with pytest.raises(IndexedRepositoryToolError, match="patch-eligible"):
        tools.execute("propose_indexed_repository_file_change", {
            "path": ".env", "content": "SECRET=changed",
        })
