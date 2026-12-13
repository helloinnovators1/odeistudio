"""Contract tests for authenticated NEXUS specialist-agent API routes."""
import pytest

from odei_api.config import get_settings
from odei_api.services.nexus_specialist_api import (
    SpecialistConsentRequest,
    SpecialistSpawnRequest,
    router,
)


def test_specialist_routes_use_configured_api_prefix():
    prefix = get_settings().api_prefix
    paths = {route.path for route in router.routes}
    assert (
        f"{prefix}/organizations/{{organization_id}}/projects/{{project_id}}/"
        "nexus/tasks/{task_id}/specialists"
    ) in paths
    assert (
        f"{prefix}/organizations/{{organization_id}}/projects/{{project_id}}/"
        "nexus/tasks/{task_id}/specialists/consent"
    ) in paths
    assert any(path.endswith("/specialists/consent/{consent_id}/revoke") for path in paths)


@pytest.mark.parametrize("payload", [
    {"expected_task_version": True, "roles": ["researcher"], "child_limit": 1},
    {"expected_task_version": 0, "roles": ["researcher"], "child_limit": True},
    {"expected_task_version": 0, "roles": ["unknown"], "child_limit": 1},
    {"expected_task_version": 0, "roles": [], "child_limit": 1},
    {"expected_task_version": 0, "roles": ["researcher"], "child_limit": 9},
])
def test_specialist_consent_rejects_invalid_or_non_strict_values(payload):
    with pytest.raises(ValueError):
        SpecialistConsentRequest.model_validate(payload)


def test_specialist_spawn_rejects_extra_authority_fields():
    with pytest.raises(ValueError):
        SpecialistSpawnRequest.model_validate({
            "consent_id": "consent-1",
            "role": "researcher",
            "goal": "Review authentication boundaries",
            "capabilities": ["execution.run"],
        })
