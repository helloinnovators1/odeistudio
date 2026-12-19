import pytest
from pydantic import ValidationError

from odei_api.services.nexus_agent_state import (
    AgentControlPayload,
    AgentPreferencesPayload,
    QueueMessagePayload,
    _secure_preferences,
)


def test_agent_preferences_default_to_review_and_approval_safeguards():
    preferences = AgentPreferencesPayload()
    assert preferences.autoApproveModeTransitions is False
    assert preferences.autoAcceptWebSearch is False
    assert preferences.requireApprovalForTools is True
    assert preferences.requireApprovalForWorkspaceChanges is True


def test_agent_preferences_reject_unknown_fields_and_non_boolean_values():
    with pytest.raises(ValidationError):
        AgentPreferencesPayload.model_validate({"unexpected": True})
    with pytest.raises(ValidationError):
        AgentPreferencesPayload.model_validate({"submitWithCtrlEnter": "true"})


def test_agent_preferences_validate_model_and_message_behavior_enums():
    with pytest.raises(ValidationError):
        AgentPreferencesPayload.model_validate({"defaultModel": "arbitrary-provider"})
    with pytest.raises(ValidationError):
        AgentPreferencesPayload.model_validate({"newMessages": "drop-security"})


def test_queue_message_requires_bounded_content_and_idempotency_key():
    with pytest.raises(ValidationError):
        QueueMessagePayload.model_validate({
            "content": "hello", "behavior": "queue", "idempotency_key": "short",
        })
    with pytest.raises(ValidationError):
        QueueMessagePayload.model_validate({
            "content": "hello", "behavior": "execute-anything",
            "idempotency_key": "0123456789abcdef",
        })
    payload = QueueMessagePayload.model_validate({
        "content": "continue the current task", "behavior": "steer",
        "idempotency_key": "0123456789abcdef",
    })
    assert payload.behavior == "steer"


def test_server_enforces_approval_safeguards_even_if_client_requests_bypass():
    supplied = AgentPreferencesPayload.model_validate({
        "autoApproveModeTransitions": True,
        "autoAcceptWebSearch": True,
        "requireApprovalForTools": False,
        "requireApprovalForWorkspaceChanges": False,
    })
    saved = _secure_preferences(supplied)
    assert saved["autoApproveModeTransitions"] is False
    assert saved["autoAcceptWebSearch"] is False
    assert saved["requireApprovalForTools"] is True
    assert saved["requireApprovalForWorkspaceChanges"] is True


@pytest.mark.parametrize("action", ["steer", "interrupt"])
def test_agent_control_accepts_only_explicit_control_actions(action):
    control = AgentControlPayload.model_validate({
        "action": action, "content": "please focus on the failing test",
    })
    assert control.action == action


def test_agent_control_rejects_unknown_actions_and_empty_content():
    with pytest.raises(ValidationError):
        AgentControlPayload.model_validate({"action": "execute", "content": "run"})
    with pytest.raises(ValidationError):
        AgentControlPayload.model_validate({"action": "interrupt", "content": " "})
