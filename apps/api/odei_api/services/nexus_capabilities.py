"""Central server-side capability policy for NEXUS interaction modes."""
from __future__ import annotations

from typing import Final

MODES: Final[frozenset[str]] = frozenset({"ask", "plan", "agent", "debug"})

# Capabilities are intentionally narrow. New tools require an explicit grant.
_MODE_CAPABILITIES: Final[dict[str, frozenset[str]]] = {
    "ask": frozenset({"chat.read"}),
    "plan": frozenset({"task.plan"}),
    "agent": frozenset({"workspace.inspect", "workspace.read", "patch.propose", "task.plan", "execution.run"}),
    "debug": frozenset({"chat.debug"}),
}

class NexusCapabilityDenied(PermissionError):
    """The selected NEXUS mode does not grant the requested capability."""

class NexusCapabilityPolicy:
    """Fail-closed authorization for server-side NEXUS capabilities."""

    @staticmethod
    def allows(mode: str, capability: str) -> bool:
        return mode in MODES and capability in _MODE_CAPABILITIES.get(mode, frozenset())

    @classmethod
    def require(cls, mode: str, capability: str) -> None:
        if not cls.allows(mode, capability):
            raise NexusCapabilityDenied(f"Mode {mode!r} does not grant capability {capability!r}")

    @staticmethod
    def capabilities(mode: str) -> frozenset[str]:
        return _MODE_CAPABILITIES.get(mode, frozenset())

# Specialist roles are deliberately narrower than the parent agent. A child receives
# only the intersection of this role allow-list and capabilities explicitly granted
# to the parent by the server-side task approval record.
_SPECIALIST_ROLE_CAPABILITIES: Final[dict[str, frozenset[str]]] = {
    "investigator": frozenset({"workspace.inspect", "workspace.read"}),
    "planner": frozenset({"task.plan"}),
    "test_engineer": frozenset({"workspace.inspect", "execution.run", "tests.run", "build.run", "lint.run"}),
    "reviewer": frozenset({"workspace.inspect", "workspace.read", "repository.review"}),
}
_SPECIALIST_CAPABILITY_UNIVERSE: Final[frozenset[str]] = frozenset({
    "chat.read", "chat.debug", "task.plan", "workspace.inspect", "workspace.read",
    "patch.propose", "execution.run", "tests.run", "build.run", "lint.run",
    "repository.review",
})


def derive_specialist_capabilities(
    role: str,
    *,
    parent_capabilities: frozenset[str] | set[str] | tuple[str, ...],
    owner_consent: bool,
) -> frozenset[str]:
    """Derive a non-escalating, role-bound child grant from a trusted parent grant.

    The caller must supply capabilities read from the server-side parent/task
    authorization record—not model output. Explicit owner consent is mandatory.
    Unknown roles/capabilities fail closed; no child inherits the parent's full
    capability set.
    """
    if owner_consent is not True:
        raise NexusCapabilityDenied("Explicit owner consent is required to spawn a specialist")
    role_capabilities = _SPECIALIST_ROLE_CAPABILITIES.get(role)
    if role_capabilities is None:
        raise NexusCapabilityDenied("Specialist role is not supported")
    if not isinstance(parent_capabilities, (frozenset, set, tuple)):
        raise NexusCapabilityDenied("Parent capability grant is invalid")
    if any(not isinstance(item, str) or item not in _SPECIALIST_CAPABILITY_UNIVERSE
           for item in parent_capabilities):
        raise NexusCapabilityDenied("Parent capability grant contains an unknown capability")
    child_capabilities = role_capabilities.intersection(parent_capabilities)
    if not child_capabilities:
        raise NexusCapabilityDenied("Parent grant does not authorize this specialist role")
    return frozenset(child_capabilities)


def specialist_roles() -> tuple[str, ...]:
    """Return the stable list of supported specialist roles."""
    return tuple(sorted(_SPECIALIST_ROLE_CAPABILITIES))
