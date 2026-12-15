"""Contract tests for authenticated parent-run MCP owner controls."""
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from odei_api.security.auth import Principal
from odei_api.services.nexus_parent_mcp_api import (
    ParentRunMcpGrantRequest,
    _load_parent_run,
    _require_owner,
)


def principal(*, issuer="https://identity.example.test", subject="owner-1"):
    return Principal(issuer=issuer, subject=subject)


def test_parent_mcp_controls_require_exact_current_project_owner():
    _require_owner(
        {"owner_issuer": "https://identity.example.test", "owner_subject": "owner-1"},
        principal(),
    )
    with pytest.raises(HTTPException) as exc:
        _require_owner(
            {"owner_issuer": "https://identity.example.test", "owner_subject": "another-owner"},
            principal(),
        )
    assert exc.value.status_code == 403
    assert exc.value.detail["code"] == "NEXUS_PARENT_MCP_OWNER_REQUIRED"


class ParentRunStore:
    def __init__(self, record):
        self.record = record
        self.requested = None

    async def get_for_owner(self, **kwargs):
        self.requested = kwargs
        if self.record is None:
            return None
        expected = {
            "organization_id": self.record["organization_id"],
            "project_id": self.record["project_id"],
            "task_id": self.record["task_id"],
            "run_id": self.record["run_id"],
            "actor_issuer": self.record["actor_issuer"],
            "actor_subject": self.record["actor_subject"],
        }
        return self.record if kwargs == expected else None


def request_with_run(record):
    store = ParentRunStore(record)
    return SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(nexus_parent_run_store=store))), store


@pytest.mark.asyncio
async def test_parent_mcp_grant_requires_exact_running_owner_run():
    record = {
        "organization_id": "org-1", "project_id": "project-1",
        "task_id": "task-1", "run_id": "run-1",
        "actor_issuer": "https://identity.example.test",
        "actor_subject": "owner-1", "status": "running",
    }
    request, store = request_with_run(record)
    result = await _load_parent_run(
        request, "org-1", "project-1", "task-1", "run-1", principal(),
    )
    assert result is record
    assert store.requested["actor_subject"] == "owner-1"


@pytest.mark.asyncio
async def test_parent_mcp_grant_rejects_foreign_and_terminal_runs():
    record = {
        "organization_id": "org-1", "project_id": "project-1",
        "task_id": "task-1", "run_id": "run-1",
        "actor_issuer": "https://identity.example.test",
        "actor_subject": "owner-1", "status": "running",
    }
    request, _ = request_with_run(record)
    with pytest.raises(HTTPException) as foreign:
        await _load_parent_run(
            request, "org-2", "project-1", "task-1", "run-1", principal(),
        )
    assert foreign.value.status_code == 404

    record["status"] = "completed"
    request, _ = request_with_run(record)
    with pytest.raises(HTTPException) as terminal:
        await _load_parent_run(
            request, "org-1", "project-1", "task-1", "run-1", principal(),
        )
    assert terminal.value.status_code == 409


def test_parent_mcp_grant_request_is_strict_and_bounded():
    request = ParentRunMcpGrantRequest(
        server_id="docs", tool_name="search_docs", schema_sha256="a" * 64,
        expires_in_seconds=600, max_calls=20,
    )
    assert request.max_calls == 20
    with pytest.raises(ValueError):
        ParentRunMcpGrantRequest(
            server_id="docs", tool_name="search_docs", schema_sha256="a" * 64,
            max_calls=20, allow_write=True,
        )
    with pytest.raises(ValueError):
        ParentRunMcpGrantRequest(
            server_id="docs", tool_name="search_docs", schema_sha256="a" * 64,
            expires_in_seconds=30,
        )
