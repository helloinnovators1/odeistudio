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
            [{
                "path": "src/main.py", "line_start": 1, "text": "x" * 8_000,
                "sha256": "a" * 64, "revision": 4, "snapshot_id": "snapshot-4",
            }] * 251,
            revision=4, snapshot_id="snapshot-4", snapshot_sha256="c" * 64,
        )


def test_indexed_repository_tool_schemas_are_strict():
    schemas = IndexedRepositoryTools.schemas()
    assert {item["name"] for item in schemas} == {
        "list_indexed_repository_files",
        "search_indexed_repository",
        "read_indexed_repository_chunk",
    }
    assert all(item["parameters"]["additionalProperties"] is False for item in schemas)
