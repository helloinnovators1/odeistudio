import json
from types import SimpleNamespace

import pytest

from odei_api.services.planning import (
    MAX_CONTEXT_CHARS,
    MAX_TASK_CHARS,
    PlanningError,
    create_task_plan,
)
from odei_api.services.tasks import TaskStepStatus

VALID_PLAN = {
    "summary": "Inspect the API, implement the change, and verify the result.",
    "steps": [
        {"id": "inspect", "capability_id": "workspace.inspect", "title": "Inspect the API", "description": "Read the route and service contracts.",
         "depends_on": [], "acceptance_criteria": ["Relevant route and persistence code are identified."]},
        {"id": "implement", "capability_id": "tests.run", "title": "Implement the change", "description": "Add the guarded implementation.",
         "depends_on": ["inspect"], "acceptance_criteria": ["The behavior is covered by tests.", "No tenant boundary is weakened."]},
    ],
}


class FakeResponses:
    def __init__(self, output: str):
        self.output = output
        self.last_call = None

    def create(self, **kwargs):
        self.last_call = kwargs
        return SimpleNamespace(output_text=self.output)


class FakeClient:
    def __init__(self, output: str):
        self.responses = FakeResponses(output)


def test_creates_structured_plan_with_dependency_and_acceptance_contract() -> None:
    client = FakeClient(json.dumps(VALID_PLAN))
    plan = create_task_plan(client, model="test-model", task="Improve project indexing",
                            project_context="FastAPI project", cloud_model_consent=True)
    assert plan.model == "test-model"
    assert len(plan.steps) == 2
    assert plan.steps[0].status is TaskStepStatus.READY
    assert plan.steps[1].status is TaskStepStatus.BLOCKED
    assert plan.steps[1].depends_on == ("inspect",)
    assert "Acceptance:" in plan.text
    assert "tools" not in client.responses.last_call
    assert client.responses.last_call["store"] is False
    assert client.responses.last_call["text"]["format"]["strict"] is True


def test_rejects_invalid_dependency_cycle() -> None:
    plan = json.loads(json.dumps(VALID_PLAN))
    plan["steps"][0]["depends_on"] = ["implement"]
    with pytest.raises(PlanningError, match="dependency graph"):
        create_task_plan(FakeClient(json.dumps(plan)), model="model", task="task", cloud_model_consent=True)


def test_rejects_non_structured_model_output() -> None:
    with pytest.raises(PlanningError, match="structured plan JSON"):
        create_task_plan(FakeClient("Goal\\nImplement safe indexing"), model="model", task="task", cloud_model_consent=True)


def test_rejects_empty_task_and_oversized_task() -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        create_task_plan(FakeClient("{}"), model="model", task=" ", cloud_model_consent=True)
    with pytest.raises(ValueError, match="exceeds"):
        create_task_plan(FakeClient("{}"), model="model", task="x" * (MAX_TASK_CHARS + 1), cloud_model_consent=True)


def test_bounds_context_and_requires_explicit_consent() -> None:
    client = FakeClient(json.dumps(VALID_PLAN))
    with pytest.raises(PlanningError, match="consent"):
        create_task_plan(client, model="model", task="task")
    create_task_plan(client, model="model", task="task", project_context="x" * (MAX_CONTEXT_CHARS + 100), cloud_model_consent=True)
    assert len(client.responses.last_call["input"]) < MAX_CONTEXT_CHARS + 500
