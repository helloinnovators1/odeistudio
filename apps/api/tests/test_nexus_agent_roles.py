from __future__ import annotations

import pytest

from odei_api.services.governed_tool_registry import (
    GovernedToolError,
    GovernedToolRegistry,
    ToolDefinition,
)
from odei_api.services.nexus_capabilities import NexusCapabilityPolicy
from odei_api.services.nexus_agent_roles import (
    UnknownNexusAgentRole,
    specialist_capabilities,
    specialist_roles,
)


def _registry(ceiling: frozenset[str]) -> GovernedToolRegistry:
    return GovernedToolRegistry(
        mode="agent",
        organization_id="org-1",
        project_id="project-1",
        actor_issuer="https://identity.example",
        actor_subject="child-agent-1",
        audit_sink=lambda _event: None,
        capability_ceiling=ceiling,
    )


def test_specialist_profiles_are_server_defined_and_narrow() -> None:
    assert specialist_roles() == ("planner", "researcher", "implementer", "reviewer", "test_engineer")
    assert specialist_capabilities("planner") == frozenset({
        "workspace.inspect", "workspace.read", "task.plan", "mcp.read",
    })
    assert specialist_capabilities("researcher") == frozenset({
        "workspace.inspect", "workspace.read", "mcp.read",
    })
    assert specialist_capabilities("implementer") == frozenset({
        "workspace.inspect", "workspace.read", "patch.propose", "execution.read", "mcp.read",
    })
    assert specialist_capabilities("reviewer") == frozenset({
        "workspace.inspect", "workspace.read", "execution.read", "mcp.read",
    })
    assert specialist_capabilities("test_engineer") == frozenset({
        "execution.run", "tests.run", "build.run", "lint.run",
    })


def test_unknown_role_fails_closed() -> None:
    with pytest.raises(UnknownNexusAgentRole):
        specialist_capabilities("root")
    with pytest.raises(UnknownNexusAgentRole):
        specialist_capabilities("")


def test_registry_rejects_capability_outside_child_role_ceiling() -> None:
    registry = _registry(specialist_capabilities("researcher"))
    with pytest.raises(GovernedToolError, match="outside this agent"):
        registry.register(ToolDefinition(
            name="propose_patch",
            capability="patch.propose",
            schema={"type": "object", "properties": {}, "required": [], "additionalProperties": False},
            handler=lambda _args: {"ok": True},
            approval_required=False,
        ))


def test_registry_accepts_capability_inside_child_role_ceiling() -> None:
    registry = _registry(specialist_capabilities("implementer"))
    registry.register(ToolDefinition(
        name="propose_patch",
        capability="patch.propose",
        schema={"type": "object", "properties": {}, "required": [], "additionalProperties": False},
        handler=lambda _args: {"ok": True},
        approval_required=False,
    ))


def test_registry_rejects_ceiling_that_exceeds_mode_policy() -> None:
    with pytest.raises(ValueError, match="frozen subset"):
        _registry(frozenset({"execution.run", "admin"}))


def test_mcp_read_requires_agent_mode_and_preserves_optional_schema_fields() -> None:
    assert NexusCapabilityPolicy.allows("agent", "mcp.read")
    assert not NexusCapabilityPolicy.allows("ask", "mcp.read")
    registry = _registry(specialist_capabilities("researcher"))
    registry.register(ToolDefinition(
        name="mcp_docs_search",
        capability="mcp.read",
        schema={
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": [],
            "additionalProperties": False,
        },
        handler=lambda _args: "read-only",
        approval_required=False,
        strict=False,
    ))
    assert registry.schemas()[0]["name"] == "mcp_docs_search"
