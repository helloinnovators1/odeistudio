import pytest
from pydantic import ValidationError

from odei_api.services.nexus_agent_state import AgentPreferencesPayload, DEFAULT_PREFERENCES


def test_agent_preferences_defaults_are_conservative():
    value = AgentPreferencesPayload()
    assert value.autoApproveModeTransitions is False
    assert value.requireApprovalForTools is True
    assert value.requireApprovalForWorkspaceChanges is True
    assert value.autoAcceptWebSearch is False
    assert value.defaultModel == "provider-default"
    assert DEFAULT_PREFERENCES["syncSkillsForCloudAgents"] is False


def test_agent_preferences_accept_only_supported_enum_values():
    assert AgentPreferencesPayload(defaultModel="local-first").defaultModel == "local-first"
    with pytest.raises(ValidationError):
        AgentPreferencesPayload(defaultModel="arbitrary-model")
    with pytest.raises(ValidationError):
        AgentPreferencesPayload(newMessages="drop-current-user-message")


def test_agent_preferences_reject_unknown_fields_and_non_boolean_flags():
    with pytest.raises(ValidationError):
        AgentPreferencesPayload(isAdmin=True)
    with pytest.raises(ValidationError):
        AgentPreferencesPayload(requireApprovalForTools="false")
