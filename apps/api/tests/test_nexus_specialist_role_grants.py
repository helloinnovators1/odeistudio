"""Least-privilege NEXUS specialist role grant regression tests."""
import pytest

from odei_api.services.nexus_capabilities import (
    NexusCapabilityDenied,
    derive_specialist_capabilities,
    specialist_roles,
)


def test_specialist_roles_are_explicit_and_stable():
    assert specialist_roles() == ("investigator", "planner", "reviewer", "test_engineer")


def test_investigator_receives_only_intersection_with_parent_grant():
    parent = {
        "workspace.inspect", "workspace.read", "patch.propose",
        "execution.run", "task.plan",
    }
    child = derive_specialist_capabilities(
        "investigator", parent_capabilities=parent, owner_consent=True,
    )
    assert child == frozenset({"workspace.inspect", "workspace.read"})
    assert "patch.propose" not in child
    assert "execution.run" not in child


def test_test_engineer_cannot_gain_capabilities_absent_from_parent_grant():
    child = derive_specialist_capabilities(
        "test_engineer",
        parent_capabilities={"workspace.inspect", "task.plan"},
        owner_consent=True,
    )
    assert child == frozenset({"workspace.inspect"})


def test_test_engineer_receives_only_explicit_approved_execution_grant():
    child = derive_specialist_capabilities(
        "test_engineer",
        parent_capabilities={"workspace.inspect", "execution.run", "task.plan"},
        owner_consent=True,
    )
    assert child == frozenset({"workspace.inspect", "execution.run"})


@pytest.mark.parametrize(
    "role,parent,consent",
    [
        ("investigator", {"workspace.inspect"}, False),
        ("root", {"workspace.inspect"}, True),
        ("reviewer", {"execution.run"}, True),
        ("planner", {"workspace.inspect"}, True),
        ("investigator", {"admin.all"}, True),
    ],
)
def test_invalid_or_unauthorized_specialist_grants_fail_closed(role, parent, consent):
    with pytest.raises(NexusCapabilityDenied):
        derive_specialist_capabilities(
            role, parent_capabilities=parent, owner_consent=consent,
        )


def test_child_grant_is_immutable_and_does_not_mutate_parent():
    parent = {"workspace.inspect", "workspace.read", "execution.run"}
    original = set(parent)
    child = derive_specialist_capabilities(
        "reviewer", parent_capabilities=parent, owner_consent=True,
    )
    assert isinstance(child, frozenset)
    assert parent == original
    assert child == frozenset({"workspace.inspect", "workspace.read"})
