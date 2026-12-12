import pytest

from odei_api.services.tasks import (
    InvalidTaskTransition,
    TaskRecord,
    TaskStatus,
    identity_owner_key,
    transition_task,
)


def make_task() -> TaskRecord:
    return TaskRecord(
        id="task-1", organization_id="org-1", project_id="project-1",
        owner_id="user-1", goal="Add a health endpoint",
    )


def test_task_can_progress_through_planning_and_approval() -> None:
    task = make_task()
    task = transition_task(task, TaskStatus.CONTEXT_GATHERING, expected_version=0)
    task = transition_task(task, TaskStatus.PLANNING, expected_version=1)
    task = transition_task(
        task, TaskStatus.AWAITING_APPROVAL, expected_version=2,
        plan="Inspect API, implement route, add tests",
    )
    assert task.status is TaskStatus.AWAITING_APPROVAL
    assert task.version == 3
    assert task.plan


def test_approval_cannot_be_requested_without_a_plan() -> None:
    task = transition_task(make_task(), TaskStatus.CONTEXT_GATHERING, expected_version=0)
    task = transition_task(task, TaskStatus.PLANNING, expected_version=1)
    with pytest.raises(InvalidTaskTransition, match="plan is required"):
        transition_task(task, TaskStatus.AWAITING_APPROVAL, expected_version=2)


def test_rejects_illegal_transition() -> None:
    with pytest.raises(InvalidTaskTransition, match="not allowed"):
        transition_task(make_task(), TaskStatus.COMPLETED, expected_version=0)


def test_rejects_stale_version() -> None:
    with pytest.raises(InvalidTaskTransition, match="version conflict"):
        transition_task(make_task(), TaskStatus.CONTEXT_GATHERING, expected_version=4)


def test_terminal_task_cannot_be_reopened() -> None:
    task = make_task()
    task = transition_task(task, TaskStatus.CONTEXT_GATHERING, expected_version=0)
    task = transition_task(task, TaskStatus.PLANNING, expected_version=1)
    task = transition_task(task, TaskStatus.EXECUTING, expected_version=2)
    task = transition_task(task, TaskStatus.REVIEW_READY, expected_version=3)
    task = transition_task(task, TaskStatus.COMPLETED, expected_version=4)
    with pytest.raises(InvalidTaskTransition):
        transition_task(task, TaskStatus.EXECUTING, expected_version=5)


def test_autonomous_continuation_is_revoked_at_review_boundary() -> None:
    from datetime import datetime, timezone

    from odei_api.services.tasks import TaskStep, TaskStepStatus

    task = TaskRecord(
        id="task-consent", organization_id="org-1", project_id="project-1",
        owner_id="owner-1", goal="Complete plan", status=TaskStatus.EXECUTING,
        version=2, plan_steps=(TaskStep(
            "verify", "Verify", "Run checks", (), ("Checks pass",), TaskStepStatus.SUCCEEDED,
            verified_criteria=("Checks pass",), evidence_refs=("test://checks",),
        ),), autonomous_continuation_enabled=True,
        autonomous_continuation_granted_by="owner-1",
        autonomous_continuation_granted_at=datetime.now(timezone.utc),
        autonomous_continuation_workspace_upload_consent=True,
        autonomous_continuation_execution_consent=True,
    )
    reviewed = transition_task(task, TaskStatus.REVIEW_READY, expected_version=2)
    assert reviewed.autonomous_continuation_enabled is False
    assert reviewed.autonomous_continuation_revoked_at is not None
    assert reviewed.autonomous_continuation_workspace_upload_consent is False
    assert reviewed.autonomous_continuation_execution_consent is False


def test_autonomous_continuation_requires_a_complete_active_owner_grant() -> None:
    from dataclasses import replace
    from datetime import datetime, timezone

    task = make_task()
    with pytest.raises(ValueError, match="active owner grant"):
        replace(task, autonomous_continuation_enabled=True)
    granted = replace(
        task, autonomous_continuation_enabled=True,
        autonomous_continuation_granted_by="owner-1",
        autonomous_continuation_granted_at=datetime.now(timezone.utc),
        autonomous_continuation_workspace_upload_consent=True,
        autonomous_continuation_execution_consent=True,
    )
    assert granted.autonomous_continuation_enabled is True


def test_task_owner_key_is_issuer_scoped_and_unambiguous() -> None:
    first = identity_owner_key("https://issuer-a.example/", "same-subject")
    second = identity_owner_key("https://issuer-b.example/", "same-subject")
    assert first == identity_owner_key("https://issuer-a.example/", "same-subject")
    assert first != second


def _structured_task():
    from odei_api.services.tasks import TaskStep, TaskStepStatus
    return TaskRecord(
        id="task-steps", organization_id="org-1", project_id="project-1",
        owner_id="user-1", goal="Run dependent steps", plan="structured",
        status=TaskStatus.EXECUTING, version=5,
        plan_steps=(
            TaskStep("inspect", "Inspect", "Inspect files", (), ("Inspection is complete",), TaskStepStatus.READY),
            TaskStep("implement", "Implement", "Make change", ("inspect",), ("Change is tested",), TaskStepStatus.BLOCKED),
        ),
    )


def test_step_transition_blocks_dependents_until_predecessor_succeeds():
    from odei_api.services.tasks import TaskStepStatus, transition_task_step
    task = _structured_task()
    with pytest.raises(InvalidTaskTransition, match="dependencies"):
        transition_task_step(task, "implement", TaskStepStatus.RUNNING, expected_version=5)
    task = transition_task_step(task, "inspect", TaskStepStatus.RUNNING, expected_version=5)
    assert task.plan_steps[0].attempts == 1
    task = transition_task_step(task, "inspect", TaskStepStatus.VALIDATING, expected_version=6)
    with pytest.raises(InvalidTaskTransition, match="Every acceptance criterion"):
        transition_task_step(task, "inspect", TaskStepStatus.SUCCEEDED, expected_version=7)
    task = transition_task_step(
        task, "inspect", TaskStepStatus.SUCCEEDED, expected_version=7,
        verified_criteria=("Inspection is complete",),
        evidence_refs=("test://inspection/verified",),
    )
    assert task.plan_steps[1].status is TaskStepStatus.READY
    assert task.version == 8
    with pytest.raises(InvalidTaskTransition, match="Every structured plan step"):
        transition_task(task, TaskStatus.REVIEW_READY, expected_version=8)


def test_step_transition_rejects_stale_versions_and_attempt_exhaustion():
    from dataclasses import replace

    from odei_api.services.tasks import TaskStepStatus, transition_task_step
    task = _structured_task()
    with pytest.raises(InvalidTaskTransition, match="version conflict"):
        transition_task_step(task, "inspect", TaskStepStatus.RUNNING, expected_version=2)
    exhausted = replace(task, plan_steps=(replace(task.plan_steps[0], attempts=4), task.plan_steps[1]))
    with pytest.raises(InvalidTaskTransition, match="attempt limit"):
        transition_task_step(exhausted, "inspect", TaskStepStatus.RUNNING, expected_version=5)


def test_cancelling_task_cancels_all_unfinished_steps():
    from odei_api.services.tasks import TaskStepStatus, transition_task
    cancelled = transition_task(_structured_task(), TaskStatus.CANCELLED, expected_version=5)
    assert all(step.status is TaskStepStatus.CANCELLED for step in cancelled.plan_steps)
