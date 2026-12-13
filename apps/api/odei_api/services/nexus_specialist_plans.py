"""Strict, bounded, review-only plans proposed by NEXUS planner specialists."""
from __future__ import annotations

import re
from typing import Any

_PLAN_ID = re.compile(r"^[a-z][a-z0-9_-]{0,31}$")
_STEP_KEYS = {"id", "title", "description", "acceptance_criteria", "depends_on"}


class SpecialistPlanError(ValueError):
    """A proposed specialist plan is malformed or exceeds its safety bounds."""


def validate_specialist_plan(value: dict[str, Any]) -> dict[str, Any]:
    """Validate a small dependency-aware plan artifact; never accept executable commands."""
    if not isinstance(value, dict) or set(value) != {"title", "summary", "steps"}:
        raise SpecialistPlanError("plan must contain only title, summary and steps")
    title, summary, steps = value["title"], value["summary"], value["steps"]
    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 160:
        raise SpecialistPlanError("plan title is invalid")
    if not isinstance(summary, str) or not 1 <= len(summary.strip()) <= 2_000:
        raise SpecialistPlanError("plan summary is invalid")
    if not isinstance(steps, list) or not 1 <= len(steps) <= 12:
        raise SpecialistPlanError("plan must contain between one and twelve steps")

    normalized: list[dict[str, Any]] = []
    ids: set[str] = set()
    for step in steps:
        if not isinstance(step, dict) or set(step) != _STEP_KEYS:
            raise SpecialistPlanError("each plan step must use the strict supported fields")
        step_id = step["id"]
        step_title = step["title"]
        description = step["description"]
        criteria = step["acceptance_criteria"]
        dependencies = step["depends_on"]
        if not isinstance(step_id, str) or not _PLAN_ID.fullmatch(step_id):
            raise SpecialistPlanError("plan step ID is invalid")
        if step_id in ids:
            raise SpecialistPlanError("plan step IDs must be unique")
        ids.add(step_id)
        if not isinstance(step_title, str) or not 1 <= len(step_title.strip()) <= 160:
            raise SpecialistPlanError("plan step title is invalid")
        if not isinstance(description, str) or not 1 <= len(description.strip()) <= 1_000:
            raise SpecialistPlanError("plan step description is invalid")
        if (
            not isinstance(criteria, list) or not 1 <= len(criteria) <= 4
            or any(not isinstance(item, str) or not 1 <= len(item.strip()) <= 400 for item in criteria)
        ):
            raise SpecialistPlanError("plan acceptance criteria are invalid")
        if (
            not isinstance(dependencies, list) or len(dependencies) > 12
            or any(not isinstance(item, str) or not _PLAN_ID.fullmatch(item) for item in dependencies)
            or len(set(dependencies)) != len(dependencies)
        ):
            raise SpecialistPlanError("plan dependencies are invalid")
        normalized.append({
            "id": step_id,
            "title": step_title.strip(),
            "description": description.strip(),
            "acceptance_criteria": [item.strip() for item in criteria],
            "depends_on": dependencies,
        })

    by_id = {step["id"]: step for step in normalized}
    for step in normalized:
        if any(dependency not in by_id or dependency == step["id"] for dependency in step["depends_on"]):
            raise SpecialistPlanError("plan contains an unknown or self-referencing dependency")

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(step_id: str) -> None:
        if step_id in visiting:
            raise SpecialistPlanError("plan dependencies contain a cycle")
        if step_id in visited:
            return
        visiting.add(step_id)
        for dependency in by_id[step_id]["depends_on"]:
            visit(dependency)
        visiting.remove(step_id)
        visited.add(step_id)

    for step_id in by_id:
        visit(step_id)

    return {
        "title": title.strip(),
        "summary": summary.strip(),
        "steps": normalized,
    }
