"""Validation tests for durable NEXUS specialist-agent records."""
import pytest

from odei_api.services.nexus_specialist_agents import (
    SpecialistAgentConflict,
    _actor_id,
    _grant,
    _id,
    _safe_child_payload,
    _validate_execution_run_binding,
)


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



def test_canonical_identity_owner_key_is_accepted():
    owner_key = '["https://issuer.example","subject-123"]'
    assert _actor_id(owner_key) == owner_key


@pytest.mark.parametrize("value", ["", "x" * 1025, "actor\nforged"])
def test_invalid_actor_identity_is_rejected(value):
    with pytest.raises(ValueError):
        _actor_id(value)



def test_specialist_checkpoint_is_bounded_and_secret_fields_are_rejected():
    assert _safe_child_payload({"summary": "safe"}, "checkpoint") == {"summary": "safe"}
    with pytest.raises(ValueError):
        _safe_child_payload({"api_token": "sensitive"}, "checkpoint")
    with pytest.raises(ValueError):
        _safe_child_payload({"bad": object()}, "checkpoint")



def _approved_run():
    return {
        "status": "queued",
        "task_id": "parent-task",
        "snapshot_id": "snapshot-1",
        "plan_step_id": "verify",
        "requester_issuer": "https://issuer.example",
        "requester_subject": "subject-123",
    }


def _queued_child():
    return {
        "status": "queued",
        "parent_task_id": "parent-task",
        "spawned_by": '["https://issuer.example","subject-123"]',
    }


def test_specialist_binding_accepts_only_parent_owners_approved_queued_plan_run():
    _validate_execution_run_binding(
        _queued_child(), _approved_run(),
        '["https://issuer.example","subject-123"]',
    )


@pytest.mark.parametrize(
    "run,actor_id",
    [
        ({**_approved_run(), "status": "running"}, '["https://issuer.example","subject-123"]'),
        ({**_approved_run(), "task_id": "other-task"}, '["https://issuer.example","subject-123"]'),
        ({**_approved_run(), "snapshot_id": None}, '["https://issuer.example","subject-123"]'),
        ({**_approved_run(), "plan_step_id": None}, '["https://issuer.example","subject-123"]'),
        ({**_approved_run(), "requester_subject": "other-owner"}, '["https://issuer.example","subject-123"]'),
        (_approved_run(), '["https://issuer.example","other-subject"]'),
    ],
)
def test_specialist_binding_rejects_unapproved_cross_task_or_non_owner_run(run, actor_id):
    with pytest.raises(PermissionError):
        _validate_execution_run_binding(_queued_child(), run, actor_id)


def test_specialist_binding_rejects_already_claimed_child():
    child = {**_queued_child(), "status": "running"}
    with pytest.raises(SpecialistAgentConflict):
        _validate_execution_run_binding(
            child, _approved_run(), '["https://issuer.example","subject-123"]',
        )
