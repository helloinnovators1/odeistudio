import pytest
from pydantic import ValidationError

from odei_api.services.nexus_skills import (
    SkillImportPayload,
    SkillStatePayload,
    _ALLOWED_CAPABILITIES,
    _SKILL_ID,
)


def test_skill_import_accepts_bounded_declarative_manifest():
    skill = SkillImportPayload(
        skill_id="review-python",
        name="Python Review",
        description="Review Python changes",
        instructions="Review correctness, safety and tests.",
        source="third-party",
        capabilities=["workspace.read"],
    )
    assert skill.enabled if hasattr(skill, "enabled") else skill.source == "third-party"
    assert set(skill.capabilities) <= _ALLOWED_CAPABILITIES


def test_skill_import_rejects_unknown_fields_and_invalid_sources():
    with pytest.raises(ValidationError):
        SkillImportPayload(
            skill_id="review-python", name="Review", description="Review",
            instructions="Do not bypass safeguards.", executable="python",
        )
    with pytest.raises(ValidationError):
        SkillImportPayload(
            skill_id="review-python", name="Review", description="Review",
            instructions="Review.", source="remote-url",
        )


def test_skill_identifiers_and_capabilities_are_allowlisted():
    assert _SKILL_ID.fullmatch("review-python")
    assert not _SKILL_ID.fullmatch("../escape")
    assert not _SKILL_ID.fullmatch("A_skill")
    assert "workspace.write" not in _ALLOWED_CAPABILITIES


def test_skill_enable_flag_is_strict_boolean():
    assert SkillStatePayload(enabled=True).enabled is True
    with pytest.raises(ValidationError):
        SkillStatePayload(enabled="true")
