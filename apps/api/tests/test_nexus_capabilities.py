import pytest

from odei_api.services.nexus_capabilities import (
    MODES,
    NexusCapabilityDenied,
    NexusCapabilityPolicy,
)


@pytest.mark.parametrize(
    ("mode", "allowed"),
    [
        ("ask", {"chat.read"}),
        ("plan", {"task.plan"}),
        ("agent", {"workspace.inspect", "workspace.read", "patch.propose", "execution.run"}),
        ("debug", {"chat.debug"}),
    ],
)
def test_each_nexus_mode_exposes_only_its_explicit_capabilities(mode, allowed):
    assert NexusCapabilityPolicy.capabilities(mode) == frozenset(allowed)
    for capability in allowed:
        assert NexusCapabilityPolicy.allows(mode, capability)
    for other_mode in MODES - {mode}:
        for capability in allowed:
            assert not NexusCapabilityPolicy.allows(other_mode, capability)


@pytest.mark.parametrize("mode", ["", "unknown", "ADMIN", None])
def test_unknown_or_invalid_mode_fails_closed(mode):
    assert NexusCapabilityPolicy.capabilities(mode) == frozenset()
    assert not NexusCapabilityPolicy.allows(mode, "chat.read")
    with pytest.raises(NexusCapabilityDenied):
        NexusCapabilityPolicy.require(mode, "chat.read")


@pytest.mark.parametrize(
    ("mode", "capability"),
    [
        ("ask", "execution.run"),
        ("ask", "workspace.read"),
        ("plan", "execution.run"),
        ("plan", "patch.propose"),
        ("debug", "execution.run"),
        ("debug", "workspace.read"),
        ("agent", "chat.admin"),
        ("agent", "shell.unrestricted"),
        ("agent", "network.unrestricted"),
    ],
)
def test_sensitive_or_unknown_capabilities_are_not_implicitly_granted(mode, capability):
    assert not NexusCapabilityPolicy.allows(mode, capability)
    with pytest.raises(NexusCapabilityDenied):
        NexusCapabilityPolicy.require(mode, capability)


def test_capability_sets_are_immutable_to_callers():
    capabilities = NexusCapabilityPolicy.capabilities("agent")
    with pytest.raises(AttributeError):
        capabilities.add("shell.unrestricted")
