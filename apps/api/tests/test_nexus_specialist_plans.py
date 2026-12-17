"""Validation tests for review-only planner specialist artifacts."""
import pytest

from odei_api.services.nexus_specialist_plans import (
    SpecialistPlanError,
    validate_specialist_plan,
)


def valid_plan():
    return {
        "title": "Harden project authentication",
        "summary": "Review the existing flow, identify gaps, then propose bounded remediation.",
        "steps": [
            {
                "id": "inspect",
                "title": "Inspect authentication",
                "description": "Review the current authentication and authorization boundaries.",
                "acceptance_criteria": ["Relevant routes and policies are documented."],
                "depends_on": [],
            },
            {
                "id": "recommend",
                "title": "Prepare recommendations",
                "description": "Produce prioritized, testable recommendations for owner review.",
                "acceptance_criteria": ["Each recommendation has a verification criterion."],
                "depends_on": ["inspect"],
            },
        ],
    }


def test_validates_bounded_dependency_aware_plan():
    plan = validate_specialist_plan(valid_plan())
    assert len(plan["steps"]) == 2
    assert plan["steps"][1]["depends_on"] == ["inspect"]


@pytest.mark.parametrize("mutate", [
    lambda plan: plan.update({"shell_command": "rm -rf /"}),
    lambda plan: plan["steps"][0].update({"command": "pytest"}),
    lambda plan: plan["steps"][0].update({"id": "BAD ID"}),
    lambda plan: plan["steps"][0].update({"depends_on": ["missing"]}),
    lambda plan: plan["steps"][0].update({"depends_on": ["recommend"]}),
    lambda plan: plan["steps"][1].update({"depends_on": ["recommend"]}),
    lambda plan: plan.update({"steps": []}),
])
def test_rejects_executable_or_invalid_plan_shapes(mutate):
    plan = valid_plan()
    mutate(plan)
    with pytest.raises(SpecialistPlanError):
        validate_specialist_plan(plan)
