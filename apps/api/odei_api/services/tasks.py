"""NEXUS durable-task domain model and guarded state transitions.

Persistence and HTTP exposure are intentionally separate. Callers must enforce
identity, organization membership, task ownership and approval policy.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from enum import Enum


class TaskStatus(str, Enum):
    CREATED = "created"
    CONTEXT_GATHERING = "context_gathering"
    PLANNING = "planning"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    EXECUTING = "executing"
    VALIDATING = "validating"
    REPAIRING = "repairing"
    REVIEW_READY = "review_ready"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class TaskStepStatus(str, Enum):
    BLOCKED = "blocked"
    READY = "ready"
    RUNNING = "running"
    VALIDATING = "validating"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


TERMINAL_STATUSES = {TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED, TaskStatus.EXPIRED}
_ALLOWED_STEP_CAPABILITIES = {
    "workspace.inspect", "tests.run", "build.run", "lint.run", "repository.review",
}
ALLOWED_TRANSITIONS: dict[TaskStatus, set[TaskStatus]] = {
    TaskStatus.CREATED: {TaskStatus.CONTEXT_GATHERING, TaskStatus.CANCELLED, TaskStatus.FAILED},
    TaskStatus.CONTEXT_GATHERING: {TaskStatus.PLANNING, TaskStatus.CANCELLED, TaskStatus.FAILED},
    TaskStatus.PLANNING: {TaskStatus.AWAITING_APPROVAL, TaskStatus.EXECUTING, TaskStatus.CANCELLED, TaskStatus.FAILED},
    TaskStatus.AWAITING_APPROVAL: {TaskStatus.APPROVED, TaskStatus.CANCELLED, TaskStatus.EXPIRED},
    TaskStatus.APPROVED: {TaskStatus.EXECUTING, TaskStatus.CANCELLED, TaskStatus.EXPIRED},
    TaskStatus.EXECUTING: {TaskStatus.VALIDATING, TaskStatus.REPAIRING, TaskStatus.REVIEW_READY, TaskStatus.CANCELLED, TaskStatus.FAILED},
    TaskStatus.VALIDATING: {TaskStatus.REPAIRING, TaskStatus.REVIEW_READY, TaskStatus.CANCELLED, TaskStatus.FAILED},
    TaskStatus.REPAIRING: {TaskStatus.EXECUTING, TaskStatus.VALIDATING, TaskStatus.REVIEW_READY, TaskStatus.CANCELLED, TaskStatus.FAILED},
    TaskStatus.REVIEW_READY: {TaskStatus.COMPLETED, TaskStatus.CANCELLED},
    TaskStatus.COMPLETED: set(), TaskStatus.FAILED: set(), TaskStatus.CANCELLED: set(), TaskStatus.EXPIRED: set(),
}
_STEP_TRANSITIONS = {
    TaskStepStatus.BLOCKED: {TaskStepStatus.CANCELLED},
    TaskStepStatus.READY: {TaskStepStatus.RUNNING, TaskStepStatus.CANCELLED},
    TaskStepStatus.RUNNING: {TaskStepStatus.VALIDATING, TaskStepStatus.FAILED, TaskStepStatus.CANCELLED},
    TaskStepStatus.VALIDATING: {TaskStepStatus.SUCCEEDED, TaskStepStatus.FAILED, TaskStepStatus.CANCELLED},
    TaskStepStatus.FAILED: {TaskStepStatus.READY, TaskStepStatus.CANCELLED},
    TaskStepStatus.SUCCEEDED: set(), TaskStepStatus.CANCELLED: set(),
}


class InvalidTaskTransition(ValueError):
    """Raised when a task or task step attempts an illegal transition."""


@dataclass(frozen=True)
class TaskStep:
    id: str
    title: str
    description: str
    depends_on: tuple[str, ...] = ()
    acceptance_criteria: tuple[str, ...] = ()
    status: TaskStepStatus = TaskStepStatus.BLOCKED
    attempts: int = 0
    output_summary: str | None = None
    updated_at: datetime | None = None
    verified_criteria: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    execution_id: str | None = None
    idempotency_key: str | None = None
    capability_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", self.id):
            raise ValueError("step id must be a stable lowercase identifier")
        if self.execution_id is not None and (
            not isinstance(self.execution_id, str) or not self.execution_id.strip()
            or len(self.execution_id) > 128
            or any(ord(char) < 32 or ord(char) == 127 for char in self.execution_id)
        ):
            raise ValueError("step execution_id must be a bounded non-empty identifier")
        if self.capability_id is not None and self.capability_id not in _ALLOWED_STEP_CAPABILITIES:
            raise ValueError("step capability_id is not supported")
        if self.idempotency_key is not None and (
            not isinstance(self.idempotency_key, str) or not self.idempotency_key.strip()
            or len(self.idempotency_key) > 256
            or any(ord(char) < 32 or ord(char) == 127 for char in self.idempotency_key)
        ):
            raise ValueError("step idempotency_key must be a bounded non-empty string")
        if self.execution_id is not None and self.idempotency_key is None:
            raise ValueError("step execution_id requires a durable idempotency key")
        if not isinstance(self.title, str) or not self.title.strip() or len(self.title) > 120:
            raise ValueError("step title must contain 1 to 120 characters")
        if not isinstance(self.description, str) or not self.description.strip() or len(self.description) > 2_000:
            raise ValueError("step description must contain 1 to 2,000 characters")
        if not isinstance(self.depends_on, tuple) or len(self.depends_on) > 11:
            raise ValueError("step dependencies must be a tuple of at most 11 identifiers")
        if any(not isinstance(dep, str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", dep) for dep in self.depends_on):
            raise ValueError("step dependencies must be stable step identifiers")
        if len(set(self.depends_on)) != len(self.depends_on) or self.id in self.depends_on:
            raise ValueError("step dependencies must be unique and cannot include itself")
        if not isinstance(self.acceptance_criteria, tuple) or not 1 <= len(self.acceptance_criteria) <= 8:
            raise ValueError("each step requires 1 to 8 acceptance criteria")
        if any(not isinstance(item, str) or not item.strip() or len(item) > 500 for item in self.acceptance_criteria):
            raise ValueError("acceptance criteria must contain 1 to 500 characters")
        if not isinstance(self.status, TaskStepStatus) or isinstance(self.attempts, bool) or not 0 <= self.attempts <= 4:
            raise ValueError("step status or attempt count is invalid")
        if not isinstance(self.verified_criteria, tuple) or any(item not in self.acceptance_criteria for item in self.verified_criteria):
            raise ValueError("verified criteria must be selected from the acceptance criteria")
        if not isinstance(self.evidence_refs, tuple) or len(self.evidence_refs) > 16:
            raise ValueError("step evidence references must be a tuple of at most 16 items")
        if any(not isinstance(item, str) or not item.strip() or len(item) > 512 for item in self.evidence_refs):
            raise ValueError("step evidence references must be bounded non-empty strings")
        if len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise ValueError("step evidence references must be unique")
        if self.status is TaskStepStatus.SUCCEEDED and set(self.verified_criteria) != set(self.acceptance_criteria):
            raise ValueError("a succeeded step must verify every acceptance criterion")
        if self.output_summary is not None and (not isinstance(self.output_summary, str) or len(self.output_summary) > 4_000):
            raise ValueError("step output summary exceeds 4,000 characters")


def validate_plan_steps(steps: tuple[TaskStep, ...]) -> None:
    if not isinstance(steps, tuple) or not 1 <= len(steps) <= 12:
        raise ValueError("a structured task plan must contain 1 to 12 steps")
    by_id = {step.id: step for step in steps}
    if len(by_id) != len(steps):
        raise ValueError("task step identifiers must be unique")
    if any(dep not in by_id for step in steps for dep in step.depends_on):
        raise ValueError("task step dependencies must reference steps in this plan")
    visiting: set[str] = set()
    visited: set[str] = set()
    def visit(step_id: str) -> None:
        if step_id in visiting:
            raise ValueError("task step dependencies contain a cycle")
        if step_id in visited:
            return
        visiting.add(step_id)
        for dependency in by_id[step_id].depends_on:
            visit(dependency)
        visiting.remove(step_id)
        visited.add(step_id)
    for step_id in by_id:
        visit(step_id)


def identity_owner_key(issuer: str, subject: str) -> str:
    if not issuer.strip() or not subject.strip():
        raise ValueError("issuer and subject must not be empty")
    return json.dumps([issuer, subject], ensure_ascii=False, separators=(",", ":"))


@dataclass(frozen=True)
class TaskStepReport:
    id: str
    title: str
    status: str
    attempts: int
    verified_criteria: tuple[str, ...]
    evidence_refs: tuple[str, ...]
    output_summary: str | None = None
    execution_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", self.id):
            raise ValueError("report step id is invalid")
        if not isinstance(self.title, str) or not self.title.strip() or len(self.title) > 120:
            raise ValueError("report step title is invalid")
        if self.status not in {status.value for status in TaskStepStatus}:
            raise ValueError("report step status is invalid")
        if isinstance(self.attempts, bool) or not isinstance(self.attempts, int) or not 0 <= self.attempts <= 4:
            raise ValueError("report step attempts are invalid")
        if (not isinstance(self.verified_criteria, tuple) or len(self.verified_criteria) > 8
                or any(not isinstance(value, str) or not value.strip() or len(value) > 500
                       for value in self.verified_criteria)):
            raise ValueError("report step verified criteria are invalid")
        if not isinstance(self.evidence_refs, tuple) or len(self.evidence_refs) > 16:
            raise ValueError("report step evidence exceeds its bounds")
        if any(not isinstance(value, str) or not value.strip() or len(value) > 512
               for value in self.evidence_refs):
            raise ValueError("report step evidence references are invalid")
        if self.output_summary is not None and (not isinstance(self.output_summary, str) or len(self.output_summary) > 4_000):
            raise ValueError("report step summary exceeds its bounds")
        if self.execution_id is not None and (
            not isinstance(self.execution_id, str) or not self.execution_id.strip()
            or len(self.execution_id) > 128
        ):
            raise ValueError("report step execution reference is invalid")


@dataclass(frozen=True)
class TaskFinalReport:
    outcome: str
    summary: str
    generated_at: datetime
    steps: tuple[TaskStepReport, ...]
    evidence_refs: tuple[str, ...]
    unresolved_criteria: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.outcome not in {"review_ready", "failed", "cancelled", "expired"}:
            raise ValueError("final report outcome is invalid")
        if not isinstance(self.summary, str) or not self.summary.strip() or len(self.summary) > 2_000:
            raise ValueError("final report summary is invalid")
        if (not isinstance(self.generated_at, datetime) or self.generated_at.tzinfo is None
                or self.generated_at.utcoffset() is None):
            raise ValueError("final report timestamp must be timezone-aware")
        if not 1 <= len(self.steps) <= 12:
            raise ValueError("final report must contain one to twelve step results")
        if len(self.steps) != len({step.id for step in self.steps}):
            raise ValueError("final report step identifiers must be unique")
        if not isinstance(self.evidence_refs, tuple) or len(self.evidence_refs) > 192:
            raise ValueError("final report evidence exceeds its bounds")
        if (not isinstance(self.unresolved_criteria, tuple) or len(self.unresolved_criteria) > 96
                or any(not isinstance(value, str) or not value.strip() or len(value) > 500
                       for value in self.unresolved_criteria)):
            raise ValueError("final report unresolved criteria are invalid")
        if any(not isinstance(value, str) or not value.strip() or len(value) > 512
               for value in self.evidence_refs):
            raise ValueError("final report evidence references are invalid")


@dataclass(frozen=True)
class TaskRecord:
    id: str
    organization_id: str
    project_id: str
    owner_id: str
    goal: str
    status: TaskStatus = TaskStatus.CREATED
    plan: str | None = None
    version: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None
    plan_steps: tuple[TaskStep, ...] = ()
    repair_iterations: int = 0
    final_report: TaskFinalReport | None = None
    autonomous_continuation_enabled: bool = False
    autonomous_continuation_granted_by: str | None = None
    autonomous_continuation_granted_at: datetime | None = None
    autonomous_continuation_revoked_at: datetime | None = None
    autonomous_continuation_workspace_upload_consent: bool = False
    autonomous_continuation_execution_consent: bool = False
    conversation_id: str | None = None

    def __post_init__(self) -> None:
        for field_name in ("id", "organization_id", "project_id", "owner_id", "goal"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must not be empty")
        if self.conversation_id is not None and (
            not isinstance(self.conversation_id, str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", self.conversation_id)
        ):
            raise ValueError("conversation_id must be a bounded identifier")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 0:
            raise ValueError("version must not be negative")
        if isinstance(self.repair_iterations, bool) or not isinstance(self.repair_iterations, int) or not 0 <= self.repair_iterations <= 3:
            raise ValueError("repair iteration count must be between zero and three")
        if self.plan_steps:
            validate_plan_steps(self.plan_steps)
        if (not isinstance(self.autonomous_continuation_enabled, bool)
                or not isinstance(self.autonomous_continuation_workspace_upload_consent, bool)
                or not isinstance(self.autonomous_continuation_execution_consent, bool)):
            raise TypeError("autonomous continuation authorization and consent flags must be boolean")
        if (self.autonomous_continuation_granted_by is None) != (self.autonomous_continuation_granted_at is None):
            raise TypeError("autonomous continuation grant identity and timestamp must be stored together")
        if self.autonomous_continuation_enabled and (
            not self.autonomous_continuation_granted_by
            or self.autonomous_continuation_granted_at is None
            or self.autonomous_continuation_revoked_at is not None
            or not self.autonomous_continuation_workspace_upload_consent
            or not self.autonomous_continuation_execution_consent
        ):
            raise ValueError("enabled autonomous continuation requires an active owner grant and both execution consents")
        if (not self.autonomous_continuation_enabled
                and (self.autonomous_continuation_workspace_upload_consent
                     or self.autonomous_continuation_execution_consent)):
            raise ValueError("disabled autonomous continuation cannot retain active execution consents")
        for timestamp in (self.autonomous_continuation_granted_at, self.autonomous_continuation_revoked_at):
            if timestamp is not None and (not isinstance(timestamp, datetime) or timestamp.tzinfo is None or timestamp.utcoffset() is None):
                raise ValueError("autonomous continuation timestamps must be timezone-aware")
        if self.autonomous_continuation_granted_by is not None and (
            not isinstance(self.autonomous_continuation_granted_by, str)
            or not self.autonomous_continuation_granted_by.strip()
            or len(self.autonomous_continuation_granted_by) > 512
        ):
            raise ValueError("autonomous continuation grant identity is invalid")
        if self.final_report is not None:
            expected_outcome = "review_ready" if self.status in {TaskStatus.REVIEW_READY, TaskStatus.COMPLETED} else self.status.value
            if self.status not in {TaskStatus.REVIEW_READY, TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED, TaskStatus.EXPIRED} or self.final_report.outcome != expected_outcome:
                raise ValueError("final report outcome must match a terminal or review-ready task state")


def build_task_final_report(
    status: TaskStatus, steps: tuple[TaskStep, ...], *, generated_at: datetime | None = None,
) -> TaskFinalReport | None:
    """Build a durable terminal report from persisted task-step state."""
    if status not in {TaskStatus.FAILED, TaskStatus.CANCELLED, TaskStatus.EXPIRED} or not steps:
        return None
    now = generated_at or datetime.now(timezone.utc)
    results = tuple(TaskStepReport(
        id=step.id, title=step.title, status=step.status.value,
        attempts=step.attempts, verified_criteria=step.verified_criteria,
        evidence_refs=step.evidence_refs, output_summary=step.output_summary,
        execution_id=step.execution_id,
    ) for step in steps)
    unresolved = tuple(
        f"{step.id}: {criterion}"[:500]
        for step in steps for criterion in step.acceptance_criteria
        if criterion not in step.verified_criteria
    )
    evidence = tuple(dict.fromkeys(ref for step in steps for ref in step.evidence_refs))
    completed = sum(step.status is TaskStepStatus.SUCCEEDED for step in steps)
    summary = (
        f"Task {status.value} before all plan steps passed. "
        f"{completed} of {len(steps)} steps were verified; {len(unresolved)} acceptance criteria remain unresolved."
    )
    return TaskFinalReport(
        outcome=status.value, summary=summary, generated_at=now,
        steps=results, evidence_refs=evidence, unresolved_criteria=unresolved,
    )


def transition_task(task: TaskRecord, next_status: TaskStatus, *, expected_version: int, plan: str | None = None) -> TaskRecord:
    if task.version != expected_version:
        raise InvalidTaskTransition("Task version conflict; reload before retrying")
    if next_status not in ALLOWED_TRANSITIONS[task.status]:
        raise InvalidTaskTransition(f"Transition from {task.status.value} to {next_status.value} is not allowed")
    if next_status == TaskStatus.AWAITING_APPROVAL and not (plan or task.plan):
        raise InvalidTaskTransition("A task plan is required before requesting approval")
    if (next_status in {TaskStatus.REVIEW_READY, TaskStatus.COMPLETED} and task.plan_steps
            and any(step.status is not TaskStepStatus.SUCCEEDED for step in task.plan_steps)):
        raise InvalidTaskTransition("Every structured plan step must succeed before review or completion")
    now = datetime.now(timezone.utc)
    steps = task.plan_steps
    if next_status in {TaskStatus.CANCELLED, TaskStatus.FAILED, TaskStatus.EXPIRED} and steps:
        terminal_step = TaskStepStatus.FAILED if next_status is TaskStatus.FAILED else TaskStepStatus.CANCELLED
        steps = tuple(replace(step, status=terminal_step, updated_at=now)
                      if step.status not in {TaskStepStatus.SUCCEEDED, TaskStepStatus.CANCELLED}
                      else step for step in steps)
    final_report = task.final_report
    if next_status in {TaskStatus.FAILED, TaskStatus.CANCELLED, TaskStatus.EXPIRED}:
        final_report = build_task_final_report(next_status, steps, generated_at=now)
    elif next_status is TaskStatus.EXECUTING:
        final_report = None
    continuation_enabled = task.autonomous_continuation_enabled
    continuation_revoked_at = task.autonomous_continuation_revoked_at
    if next_status in {TaskStatus.REVIEW_READY, TaskStatus.COMPLETED, TaskStatus.REPAIRING,
                       TaskStatus.FAILED, TaskStatus.CANCELLED, TaskStatus.EXPIRED} and continuation_enabled:
        continuation_enabled = False
        continuation_revoked_at = now
    return replace(task, status=next_status, plan=plan if plan is not None else task.plan,
                   plan_steps=steps, final_report=final_report, version=task.version + 1,
                   autonomous_continuation_enabled=continuation_enabled,
                   autonomous_continuation_revoked_at=continuation_revoked_at,
                   autonomous_continuation_workspace_upload_consent=(
                       task.autonomous_continuation_workspace_upload_consent if continuation_enabled else False
                   ),
                   autonomous_continuation_execution_consent=(
                       task.autonomous_continuation_execution_consent if continuation_enabled else False
                   ),
                   created_at=task.created_at or now, updated_at=now)


def transition_task_step(task: TaskRecord, step_id: str, next_status: TaskStepStatus, *,
                         expected_version: int, output_summary: str | None = None,
                         verified_criteria: tuple[str, ...] | None = None,
                         evidence_refs: tuple[str, ...] | None = None,
                         execution_id: str | None = None,
                         idempotency_key: str | None = None) -> TaskRecord:
    """Apply one versioned step transition and release newly-unblocked successors."""
    if task.version != expected_version:
        raise InvalidTaskTransition("Task version conflict; reload before retrying")
    if not task.plan_steps:
        raise InvalidTaskTransition("Task has no structured plan steps")
    if task.status not in {TaskStatus.EXECUTING, TaskStatus.VALIDATING, TaskStatus.REPAIRING}:
        raise InvalidTaskTransition("Task must be executing, validating, or repairing before step updates")
    by_id = {step.id: step for step in task.plan_steps}
    current = by_id.get(step_id)
    if current is None:
        raise KeyError("Task step not found")
    if next_status is TaskStepStatus.RUNNING:
        if any(by_id[dep].status is not TaskStepStatus.SUCCEEDED for dep in current.depends_on):
            raise InvalidTaskTransition("Step dependencies have not all succeeded")
        if current.attempts >= 4:
            raise InvalidTaskTransition("Step attempt limit reached")
    if next_status not in _STEP_TRANSITIONS[current.status]:
        raise InvalidTaskTransition(f"Step transition from {current.status.value} to {next_status.value} is not allowed")
    if (next_status is TaskStepStatus.SUCCEEDED and
            (verified_criteria is None or set(verified_criteria) != set(current.acceptance_criteria)
             or len(verified_criteria) != len(current.acceptance_criteria))):
        raise InvalidTaskTransition("Every acceptance criterion must have explicit verification before a step succeeds")
    if next_status is TaskStepStatus.SUCCEEDED and (not evidence_refs or not isinstance(evidence_refs, tuple)):
        raise InvalidTaskTransition("Verification evidence references are required before a step succeeds")
    if evidence_refs is not None and (not isinstance(evidence_refs, tuple) or len(evidence_refs) > 16
            or any(not isinstance(item, str) or not item.strip() or len(item) > 512 for item in evidence_refs)):
        raise InvalidTaskTransition("Verification evidence references are invalid")
    now = datetime.now(timezone.utc)
    changed = replace(current, status=next_status,
                      attempts=current.attempts + (1 if next_status is TaskStepStatus.RUNNING else 0),
                      output_summary=output_summary if output_summary is not None else current.output_summary,
                      verified_criteria=tuple(verified_criteria) if next_status is TaskStepStatus.SUCCEEDED
                      else () if next_status in {TaskStepStatus.READY, TaskStepStatus.RUNNING} else current.verified_criteria,
                      evidence_refs=tuple(evidence_refs) if evidence_refs is not None
                      else () if next_status in {TaskStepStatus.READY, TaskStepStatus.RUNNING} else current.evidence_refs,
                      execution_id=execution_id if execution_id is not None
                      else None if next_status in {TaskStepStatus.READY, TaskStepStatus.RUNNING}
                      else current.execution_id,
                      idempotency_key=idempotency_key if idempotency_key is not None
                      else None if next_status is TaskStepStatus.READY else current.idempotency_key,
                      updated_at=now)
    updated = [changed if step.id == step_id else step for step in task.plan_steps]
    states = {step.id: step for step in updated}
    if next_status is TaskStepStatus.SUCCEEDED:
        updated = [replace(step, status=TaskStepStatus.READY, updated_at=now)
                   if step.status is TaskStepStatus.BLOCKED
                   and all(states[dep].status is TaskStepStatus.SUCCEEDED for dep in step.depends_on)
                   else step for step in updated]
    return replace(task, plan_steps=tuple(updated), version=task.version + 1,
                   created_at=task.created_at or now, updated_at=now)
