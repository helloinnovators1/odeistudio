"""Least-privilege capability profiles for NEXUS specialist agents.

Profiles are ceilings, not grants by themselves. The parent task must still obtain
owner consent and bind the child identity, project, task and expiry before creating
a registry with one of these ceilings.
"""
from __future__ import annotations

from typing import Final


class UnknownNexusAgentRole(ValueError):
    """A requested specialist role has no server-defined capability profile."""


_ROLE_CAPABILITIES: Final[dict[str, frozenset[str]]] = {
    "planner": frozenset({"workspace.inspect", "workspace.read", "task.plan", "mcp.read"}),
    "researcher": frozenset({"workspace.inspect", "workspace.read", "mcp.read"}),
    "implementer": frozenset({"workspace.inspect", "workspace.read", "patch.propose", "execution.read", "mcp.read"}),
    "reviewer": frozenset({"workspace.inspect", "workspace.read", "execution.read", "mcp.read"}),
    "test_engineer": frozenset({
        "execution.run", "tests.run", "build.run", "lint.run",
    }),
}


def specialist_capabilities(role: str) -> frozenset[str]:
    """Return an immutable, server-owned capability ceiling for a child role."""
    if not isinstance(role, str) or role not in _ROLE_CAPABILITIES:
        raise UnknownNexusAgentRole("specialist role is not supported")
    return _ROLE_CAPABILITIES[role]


def specialist_roles() -> tuple[str, ...]:
    """Return supported role identifiers in stable order."""
    return tuple(_ROLE_CAPABILITIES)
