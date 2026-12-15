"""Tests for the NEXUS specialist-agent lifecycle security primitives."""
import pytest

from odei_api.services.nexus_agent_roles import specialist_capabilities
from odei_api.services.nexus_specialist_agents import (
    SpecialistAgentError,
    _canonical_checkpoint,
    _validate_snapshot_binding,
)


def test_specialist_checkpoint_is_canonical_and_hashed():
    first, first_digest = _canonical_checkpoint({"step": "inspect", "files": ["README.md"]})
    second, second_digest = _canonical_checkpoint({"files": ["README.md"], "step": "inspect"})
    assert first == second
    assert first_digest == second_digest
    assert len(first_digest) == 64


@pytest.mark.parametrize("checkpoint", [
    {"api_token": "do-not-store"},
    {"nested": {"private_key": "do-not-store"}},
    {"items": [object()]},
    {"not_finite": float("nan")},
    {"not_finite": float("inf")},
])
def test_specialist_checkpoint_rejects_secrets_and_non_json_values(checkpoint):
    with pytest.raises((TypeError, ValueError)):
        _canonical_checkpoint(checkpoint)


def test_child_role_capabilities_remain_least_privilege():
    assert specialist_capabilities("planner") == frozenset({
        "workspace.inspect", "workspace.read", "task.plan", "mcp.read",
    })
    assert specialist_capabilities("researcher") == frozenset({
        "workspace.inspect", "workspace.read", "mcp.read",
    })
    assert "execution.run" not in specialist_capabilities("implementer")
    assert "execution.run" not in specialist_capabilities("reviewer")
    assert specialist_capabilities("test_engineer") == frozenset({
        "execution.run", "tests.run", "build.run", "lint.run",
    })


def test_unknown_specialist_role_fails_closed():
    with pytest.raises(ValueError):
        specialist_capabilities("operator")


def test_specialist_agent_error_is_a_runtime_error():
    assert issubclass(SpecialistAgentError, RuntimeError)



def test_specialist_snapshot_binding_requires_complete_immutable_provenance():
    _validate_snapshot_binding(
        snapshot_id="snapshot-123",
        snapshot_sha256="a" * 64,
        index_revision=3,
        index_revision_id="revision-123",
    )


@pytest.mark.parametrize("values", [
    {"snapshot_id": "", "snapshot_sha256": "a" * 64, "index_revision": 1, "index_revision_id": "rev-1"},
    {"snapshot_id": "snapshot-1", "snapshot_sha256": "not-a-hash", "index_revision": 1, "index_revision_id": "rev-1"},
    {"snapshot_id": "snapshot-1", "snapshot_sha256": "a" * 64, "index_revision": True, "index_revision_id": "rev-1"},
    {"snapshot_id": "snapshot-1", "snapshot_sha256": "a" * 64, "index_revision": 1, "index_revision_id": ""},
])
def test_specialist_snapshot_binding_rejects_incomplete_or_malformed_provenance(values):
    with pytest.raises(ValueError):
        _validate_snapshot_binding(**values)
