import pytest
from pydantic import ValidationError

from odei_api.services.model_training_jobs import (
    _ALLOWED_TRANSITIONS,
    TrainingJobCreateRequest,
)


def test_training_job_request_rejects_unbounded_or_unknown_fields():
    with pytest.raises(ValidationError):
        TrainingJobCreateRequest(
            dataset_id="dataset-1",
            base_model_id="model-a",
            base_model_revision="main",
            method="lora_sft",
            recipe_id="odei-nexus-sft-v1",
            max_runtime_minutes=99_999,
        )
    with pytest.raises(ValidationError):
        TrainingJobCreateRequest(
            dataset_id="dataset-1",
            base_model_id="model-a",
            base_model_revision="main",
            method="lora_sft",
            recipe_id="odei-nexus-sft-v1",
            arbitrary_command="curl attacker",
        )


def test_training_job_request_accepts_bounded_lora_recipe():
    request = TrainingJobCreateRequest(
        dataset_id="dataset-1",
        base_model_id="model-a",
        base_model_revision="revision-sha",
        method="qlora_sft",
        recipe_id="odei-nexus-sft-v1",
        max_runtime_minutes=45,
        max_cost_usd=3.5,
        requested_accelerator="auto",
    )
    assert request.method == "qlora_sft"
    assert request.max_runtime_minutes == 45


def test_job_state_machine_allows_only_declared_transitions():
    assert "validating" in _ALLOWED_TRANSITIONS["draft"]
    assert "queued" in _ALLOWED_TRANSITIONS["validating"]
    assert "cancelled" in _ALLOWED_TRANSITIONS["queued"]
    assert "running" not in _ALLOWED_TRANSITIONS["draft"]
    assert "completed" not in _ALLOWED_TRANSITIONS["queued"]


def test_terminal_job_states_cannot_be_restarted():
    terminal_states = {"completed", "failed", "cancelled", "expired", "budget_exceeded"}
    assert all(state not in _ALLOWED_TRANSITIONS for state in terminal_states)
