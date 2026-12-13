"""Validation tests for durable NEXUS specialist-agent records."""
import pytest

from odei_api.services.nexus_specialist_agents import _grant, _id


def test_specialist_grant_is_sorted_and_deduplicated_only_when_valid():
    assert _grant("investigator", ("workspace.read", "workspace.inspect")) == [
        "workspace.inspect", "workspace.read",
    ]


@pytest.mark.parametrize(
    "role,grant",
    [
        ("unknown", ("workspace.inspect",)),
        ("investigator", ()),
        ("investigator", ["workspace.inspect"]),
        ("investigator", ("",)),
        ("investigator", ("x" * 65,)),
        ("investigator", ("workspace.inspect", "workspace.inspect")),
        ("investigator", ("execution.run",)),
    ],
)
def test_invalid_specialist_grants_fail_closed(role, grant):
    with pytest.raises(ValueError):
        _grant(role, grant)


@pytest.mark.parametrize("value", ["", "../other", "a b", "x" * 129, None])
def test_specialist_resource_ids_reject_path_and_malformed_values(value):
    with pytest.raises(ValueError):
        _id(value, "child_agent_id")


def test_specialist_resource_ids_accept_opaque_safe_ids():
    assert _id("child.agent-01:run_2", "child_agent_id") == "child.agent-01:run_2"
