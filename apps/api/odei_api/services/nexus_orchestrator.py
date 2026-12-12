"""Approval-aware, idempotency-keyed NEXUS plan-step orchestration.

The worker composition root must inject a trusted dispatcher and verifier.
Model text is never interpreted as a command by this module.
"""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Protocol

from odei_api.services.tasks import InvalidTaskTransition, TaskRecord, TaskStep, TaskStepStatus


@dataclass(frozen=True)
class StepDispatchResult:
    execution_id: str
    output_summary: str
    def __post_init__(self):
        if not isinstance(self.execution_id, str) or not self.execution_id or len(self.execution_id) > 128:
            raise ValueError("execution_id must be a bounded non-empty string")
        if not isinstance(self.output_summary, str) or len(self.output_summary) > 4000:
            raise ValueError("output_summary must be bounded")

@dataclass(frozen=True)
class StepVerificationResult:
    verified_criteria: tuple[str, ...]
    evidence_refs: tuple[str, ...] = ()
    def __post_init__(self):
        if not isinstance(self.verified_criteria, tuple) or not isinstance(self.evidence_refs, tuple):
            raise TypeError("verification results must use tuples")
        if any(not isinstance(item, str) or not item.strip() or len(item) > 500
               for item in self.verified_criteria):
            raise ValueError("verified criteria must be bounded non-empty strings")
        if len(self.verified_criteria) > 8 or len(set(self.verified_criteria)) != len(self.verified_criteria):
            raise ValueError("verified criteria must be unique and limited to 8 items")
        if any(not isinstance(x, str) or not x.strip() or len(x) > 512 for x in self.evidence_refs):
            raise ValueError("evidence references must be bounded non-empty strings")
        if len(self.evidence_refs) > 16 or len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise ValueError("evidence references must be unique and limited to 16 items")

class StepStore(Protocol):
    async def transition_step(self, *, organization_id: str, project_id: str, task_id: str,
        step_id: str, next_status: TaskStepStatus, expected_version: int, actor_id: str,
        output_summary: str | None = None, verified_criteria: tuple[str, ...] | None = None,
        evidence_refs: tuple[str, ...] | None = None, execution_id: str | None = None,
        idempotency_key: str | None = None, audit_event: dict | None = None) -> TaskRecord: ...
    async def get(self, *, organization_id: str, task_id: str) -> TaskRecord | None: ...

Dispatcher = Callable[[TaskRecord, TaskStep, str], Awaitable[StepDispatchResult]]
Verifier = Callable[[TaskRecord, TaskStep, StepDispatchResult], Awaitable[StepVerificationResult]]

@dataclass(frozen=True)
class StepOrchestrationResult:
    task: TaskRecord
    step_id: str | None
    execution_id: str | None
    outcome: str
    evidence_refs: tuple[str, ...] = ()

def next_ready_step(task: TaskRecord) -> TaskStep | None:
    by_id = {step.id: step for step in task.plan_steps}
    return next((step for step in task.plan_steps
        if step.status is TaskStepStatus.READY and all(
            by_id[dep].status is TaskStepStatus.SUCCEEDED for dep in step.depends_on)), None)

def step_idempotency_key(task: TaskRecord, step: TaskStep) -> str:
    return f"nexus:{task.organization_id}:{task.project_id}:{task.id}:{step.id}:{step.attempts + 1}"

async def execute_next_ready_step(*, task: TaskRecord, store: StepStore,
    dispatcher: Dispatcher, verifier: Verifier, actor_id: str) -> StepOrchestrationResult:
    """Execute exactly one ready step; callers must supply approved worker adapters."""
    if task.status.value != "executing":
        raise InvalidTaskTransition("Task must be executing before step dispatch")
    if not actor_id or not actor_id.strip():
        raise ValueError("actor_id is required")
    if any(step.status is TaskStepStatus.RUNNING for step in task.plan_steps):
        raise InvalidTaskTransition("Running step requires idempotent recovery before dispatch")
    step = next_ready_step(task)
    if step is None:
        return StepOrchestrationResult(task, None, None, "no_ready_step")
    key = step_idempotency_key(task, step)
    running = await store.transition_step(organization_id=task.organization_id,
        project_id=task.project_id, task_id=task.id, step_id=step.id,
        next_status=TaskStepStatus.RUNNING, expected_version=task.version, actor_id=actor_id,
        idempotency_key=key)
    claimed = next(item for item in running.plan_steps if item.id == step.id)
    try:
        result = await dispatcher(running, claimed, key)
        validating = await store.transition_step(organization_id=task.organization_id,
            project_id=task.project_id, task_id=task.id, step_id=step.id,
            next_status=TaskStepStatus.VALIDATING, expected_version=running.version,
            actor_id=actor_id, output_summary=result.output_summary,
            execution_id=result.execution_id)
        validating_step = next(item for item in validating.plan_steps if item.id == step.id)
        verification = await verifier(validating, validating_step, result)
        if (len(verification.verified_criteria) != len(step.acceptance_criteria)
            or set(verification.verified_criteria) != set(step.acceptance_criteria)
            or not verification.evidence_refs):
            failed = await store.transition_step(organization_id=task.organization_id,
                project_id=task.project_id, task_id=task.id, step_id=step.id,
                next_status=TaskStepStatus.FAILED, expected_version=validating.version,
                actor_id=actor_id, output_summary=result.output_summary,
                evidence_refs=verification.evidence_refs)
            return StepOrchestrationResult(failed, step.id, result.execution_id,
                "verification_failed", verification.evidence_refs)
        succeeded = await store.transition_step(organization_id=task.organization_id,
            project_id=task.project_id, task_id=task.id, step_id=step.id,
            next_status=TaskStepStatus.SUCCEEDED, expected_version=validating.version,
            actor_id=actor_id, output_summary=result.output_summary,
            verified_criteria=verification.verified_criteria,
            evidence_refs=verification.evidence_refs)
        return StepOrchestrationResult(succeeded, step.id, result.execution_id,
            "verified", verification.evidence_refs)
    except Exception:
        latest = await store.get(organization_id=task.organization_id, task_id=task.id)
        if latest is not None:
            current = next((item for item in latest.plan_steps if item.id == step.id), None)
            if current is not None and current.status in {TaskStepStatus.RUNNING, TaskStepStatus.VALIDATING}:
                await store.transition_step(organization_id=task.organization_id,
                    project_id=task.project_id, task_id=task.id, step_id=step.id,
                    next_status=TaskStepStatus.FAILED, expected_version=latest.version,
                    actor_id=actor_id, output_summary="Worker or verifier failed; inspect execution evidence.")
        raise
