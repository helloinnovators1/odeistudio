import pytest

from odei_api.services.nexus_capabilities import (
    MODES,
    NexusCapabilityDenied,
    NexusCapabilityPolicy,
)


def test_capability_policy_fails_closed_for_unknown_modes_and_capabilities():
    assert not NexusCapabilityPolicy.allows("unknown", "workspace.read")
    assert not NexusCapabilityPolicy.allows("agent", "shell.execute")
    assert not NexusCapabilityPolicy.allows("ask", "workspace.write")
    assert not NexusCapabilityPolicy.allows("ask", "mcp.read")
    assert not NexusCapabilityPolicy.allows("debug", "web.fetch")
    assert not NexusCapabilityPolicy.allows("agent", "workspace.write")
    assert not NexusCapabilityPolicy.allows("agent", "execution.run")
    assert not NexusCapabilityPolicy.allows("agent", "mcp.admin")
    assert not NexusCapabilityPolicy.allows("agent", "skills.install")


@pytest.mark.parametrize(
    ("mode", "capability"),
    [
        ("ask", "chat.read"),
        ("plan", "task.plan"),
        ("agent", "workspace.inspect"),
        ("agent", "workspace.read"),
        ("agent", "patch.propose"),
        ("agent", "mcp.read"),
        ("agent", "web.search"),
        ("agent", "web.fetch"),
        ("agent", "skills.read"),
        ("debug", "chat.debug"),
    ],
)
def test_only_explicit_mode_capabilities_are_granted(mode, capability):
    assert mode in MODES
    assert NexusCapabilityPolicy.allows(mode, capability)
    NexusCapabilityPolicy.require(mode, capability)


@pytest.mark.parametrize("mode", ["ask", "agent"])
def test_write_execution_is_denied_until_release_gates_pass(mode):
    assert not NexusCapabilityPolicy.allows(mode, "execution.run")
    with pytest.raises(NexusCapabilityDenied):
        NexusCapabilityPolicy.require(mode, "execution.run")


def test_denied_capability_raises_server_side_permission_error():
    with pytest.raises(NexusCapabilityDenied):
        NexusCapabilityPolicy.require("ask", "execution.run")
