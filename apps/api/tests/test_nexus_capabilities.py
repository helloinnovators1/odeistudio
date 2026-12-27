from __future__ import annotations

import pytest

from odei_api.services.nexus_capabilities import (
    NexusCapabilityDenied,
    NexusCapabilityPolicy,
)


@pytest.mark.parametrize(
    ("mode", "capability"),
    [
        ([], "chat.read"),
        ({}, "chat.read"),
        (None, "chat.read"),
        ("ask", []),
        ("ask", {}),
        ("ask", None),
    ],
)
def test_malformed_runtime_values_are_denied_without_type_errors(mode, capability):
    assert NexusCapabilityPolicy.allows(mode, capability) is False
    with pytest.raises(NexusCapabilityDenied):
        NexusCapabilityPolicy.require(mode, capability)


@pytest.mark.parametrize("mode", [[], {}, None, 1])
def test_capability_listing_returns_empty_for_malformed_mode(mode):
    assert NexusCapabilityPolicy.capabilities(mode) == frozenset()


@pytest.mark.parametrize(
    ("mode", "capability", "expected"),
    [
        ("ask", "chat.read", True),
        ("ask", "workspace.read", False),
        ("plan", "task.plan", True),
        ("debug", "chat.debug", True),
        ("agent", "patch.propose", True),
        ("unknown", "chat.read", False),
    ],
)
def test_valid_mode_capability_matrix_is_unchanged(mode, capability, expected):
    assert NexusCapabilityPolicy.allows(mode, capability) is expected
