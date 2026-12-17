import pytest
from pydantic import ValidationError

from odei_api.services.nexus_preferences import AgentPreferencesPayload


def test_agent_preferences_defaults_are_conservative():
    value = AgentPreferencesPayload()
    assert value.auto_approve_mode_transitions is False
    assert value.require_approval_for_tools is True
    assert value.require_approval_for_workspace_changes is True
    assert value.auto_accept_web_search is False
    assert value.default_model == "provider-default"


def test_agent_preferences_accept_only_supported_enum_values():
    assert AgentPreferencesPayload(default_model="local-first").default_model == "local-first"
    with pytest.raises(ValidationError):
        AgentPreferencesPayload(default_model="arbitrary-model")
    with pytest.raises(ValidationError):
        AgentPreferencesPayload(new_messages="drop-current-user-message")


def test_agent_preferences_reject_unknown_fields_and_untrusted_permission_flags():
    with pytest.raises(ValidationError):
        AgentPreferencesPayload(is_admin=True)
    with pytest.raises(ValidationError):
        AgentPreferencesPayload(require_approval_for_tools="false")
