"""Security contract tests for the standalone specialist worker."""
import asyncio

from odei_api.specialist_agent_worker import SpecialistWorker, _ALLOWED_ROLES, _READ_TOOLS


class FakeIndexedTools:
    def schemas(self):
        return [
            {"name": name, "description": "read only", "parameters": {
                "type": "object", "properties": {}, "required": [], "additionalProperties": False,
            }}
            for name in (
                "list_indexed_repository_files",
                "search_indexed_repository",
                "read_indexed_repository_file",
                "read_indexed_repository_chunk",
                "propose_indexed_repository_file_change",
            )
        ]

    def execute(self, name, arguments):
        return "{}"


def test_specialist_worker_only_dispatches_read_only_roles_and_tools():
    worker = SpecialistWorker(
        store=None, snapshots=None, indexes=None, audit=None,
        worker_id="test-worker",
    )
    child = {
        "organization_id": "org-1",
        "project_id": "project-1",
        "child_id": "child-1",
        "child_issuer": "https://identity.example.test/",
        "child_subject": "nexus-specialist:child-1",
        "parent_task_id": "task-1",
        "role": "researcher",
        "model_id": "local",
        "snapshot_id": "snapshot-1",
        "snapshot_sha256": "a" * 64,
        "index_revision": 1,
    }
    registry = worker._registry(child, FakeIndexedTools(), asyncio.new_event_loop())
    names = {item["name"] for item in registry.schemas()}
    assert _ALLOWED_ROLES == ("researcher", "reviewer")
    assert names == set(_READ_TOOLS)
    assert "propose_indexed_repository_file_change" not in names
    assert "execution.run" not in worker._capability_set_for_test if hasattr(worker, "_capability_set_for_test") else True
