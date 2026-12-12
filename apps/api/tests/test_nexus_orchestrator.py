from dataclasses import replace

import pytest

from odei_api.services.nexus_orchestrator import (
    StepDispatchResult,
    StepVerificationResult,
    execute_next_ready_step,
    step_idempotency_key,
)
from odei_api.services.tasks import (
    TaskRecord,
    TaskStatus,
    TaskStep,
    TaskStepStatus,
    transition_task_step,
)


class Store:
    def __init__(self, task): self.task = task
    async def transition_step(self, **kw):
        self.task = transition_task_step(self.task, kw["step_id"], kw["next_status"],
            expected_version=kw["expected_version"], output_summary=kw.get("output_summary"),
            verified_criteria=kw.get("verified_criteria"),
            evidence_refs=kw.get("evidence_refs"), execution_id=kw.get("execution_id"),
            idempotency_key=kw.get("idempotency_key"))
        return self.task
    async def get(self, **kw): return self.task

def make_task():
    return TaskRecord(id="task-1", organization_id="org-1", project_id="project-1",
        owner_id="owner", goal="dependent work", status=TaskStatus.EXECUTING, version=4,
        plan_steps=(TaskStep("inspect","Inspect","Inspect workspace",(),
            ("Workspace inspected",),TaskStepStatus.READY),
            TaskStep("change","Change","Change workspace",("inspect",),
            ("Tests passed",),TaskStepStatus.BLOCKED)))

@pytest.mark.asyncio
async def test_step_is_dispatched_and_only_succeeds_after_all_criteria_are_verified():
    store=Store(make_task()); calls=[]
    async def dispatch(task, step, key):
        calls.append((step.id,key)); return StepDispatchResult("run-1","inspection completed")
    async def verify(task, step, result):
        return StepVerificationResult(step.acceptance_criteria,("artifact://evidence/1",))
    outcome=await execute_next_ready_step(task=store.task,store=store,dispatcher=dispatch,
        verifier=verify,actor_id="worker")
    assert outcome.outcome=="verified"
    assert outcome.task.plan_steps[0].status is TaskStepStatus.SUCCEEDED
    assert outcome.task.plan_steps[1].status is TaskStepStatus.READY
    assert outcome.task.plan_steps[0].evidence_refs == ("artifact://evidence/1",)
    assert outcome.task.plan_steps[0].execution_id == "run-1"
    assert outcome.task.plan_steps[0].idempotency_key == "nexus:org-1:project-1:task-1:inspect:1"
    assert calls==[("inspect","nexus:org-1:project-1:task-1:inspect:1")]

@pytest.mark.asyncio
async def test_partial_verification_fails_step():
    store=Store(make_task())
    async def dispatch(*args): return StepDispatchResult("run-1","done")
    async def verify(*args): return StepVerificationResult(())
    outcome=await execute_next_ready_step(task=store.task,store=store,dispatcher=dispatch,
        verifier=verify,actor_id="worker")
    assert outcome.outcome=="verification_failed"
    assert outcome.task.plan_steps[0].status is TaskStepStatus.FAILED

@pytest.mark.asyncio
async def test_running_step_is_not_redispatched_without_recovery():
    task=make_task()
    task=transition_task_step(task,"inspect",TaskStepStatus.RUNNING,expected_version=4)
    async def forbidden(*args): raise AssertionError("must not dispatch")
    with pytest.raises(Exception,match="recovery"):
        await execute_next_ready_step(task=task,store=Store(task),dispatcher=forbidden,
            verifier=forbidden,actor_id="worker")

def test_idempotency_key_is_attempt_scoped():
    task=make_task()
    assert step_idempotency_key(task,task.plan_steps[0]).endswith(":inspect:1")


@pytest.mark.asyncio
async def test_step_cannot_succeed_without_persistable_evidence():
    store = Store(make_task())

    async def dispatch(*args):
        return StepDispatchResult("run-1", "done")

    async def verify(*args):
        return StepVerificationResult(("Workspace inspected",), ())

    outcome = await execute_next_ready_step(
        task=store.task, store=store, dispatcher=dispatch,
        verifier=verify, actor_id="worker",
    )
    assert outcome.outcome == "verification_failed"
    assert outcome.task.plan_steps[0].status is TaskStepStatus.FAILED



@pytest.mark.asyncio
async def test_dependency_ready_steps_continue_in_order_across_multiple_dispatches():
    store = Store(make_task())
    dispatched = []

    async def dispatch(task, step, key):
        dispatched.append((step.id, key))
        return StepDispatchResult(f"run-{step.id}", f"{step.title} completed")

    async def verify(_task, step, _result):
        return StepVerificationResult(
            step.acceptance_criteria,
            (f"artifact://{step.id}/stdout",),
        )

    first = await execute_next_ready_step(
        task=store.task, store=store, dispatcher=dispatch,
        verifier=verify, actor_id="worker",
    )
    assert first.outcome == "verified"
    assert first.step_id == "inspect"
    assert first.task.plan_steps[1].status is TaskStepStatus.READY

    second = await execute_next_ready_step(
        task=store.task, store=store, dispatcher=dispatch,
        verifier=verify, actor_id="worker",
    )
    assert second.outcome == "verified"
    assert second.step_id == "change"
    assert [step_id for step_id, _key in dispatched] == ["inspect", "change"]
    assert all(step.status is TaskStepStatus.SUCCEEDED for step in second.task.plan_steps)
    assert second.task.plan_steps[1].evidence_refs == ("artifact://change/stdout",)

    # With no remaining dependency-ready work, continuation must stop cleanly.
    stopped = await execute_next_ready_step(
        task=store.task, store=store, dispatcher=dispatch,
        verifier=verify, actor_id="worker",
    )
    assert stopped.outcome == "no_ready_step"
    assert len(dispatched) == 2


@pytest.mark.asyncio
async def test_review_ready_task_cannot_reenter_execution_without_new_approval():
    """A verified review boundary must stop further dispatch at the orchestration layer."""
    task = replace(make_task(), status=TaskStatus.REVIEW_READY)
    store = Store(task)
    dispatched = False

    async def forbidden_dispatch(*args):
        nonlocal dispatched
        dispatched = True
        raise AssertionError("review-ready task must not dispatch")

    async def forbidden_verify(*args):
        raise AssertionError("review-ready task must not verify")

    with pytest.raises(Exception, match="Task must be executing"):
        await execute_next_ready_step(
            task=task, store=store, dispatcher=forbidden_dispatch,
            verifier=forbidden_verify, actor_id="worker",
        )
    assert dispatched is False
    assert store.task.status is TaskStatus.REVIEW_READY
