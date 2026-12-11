from odei_api.services.nexus_step_supervisor import verify_execution_artifact
from odei_api.services.tasks import TaskStep


def make_step(*, capability="tests.run", criteria=("All tests pass",)):
    return TaskStep(
        id="verify", title="Verify", description="Verify the change",
        acceptance_criteria=criteria, capability_id=capability,
    )


def make_artifact(**overrides):
    return {
        "artifact_id": "artifact-1", "run_id": "run-1",
        "exit_code": 0, "timed_out": False,
        "stdout_truncated": False, "stderr_truncated": False,
        "stdout": "================ 4 passed in 0.20s ================",
        "stderr": "",
        **overrides,
    }


def test_test_capability_requires_real_passing_test_summary_and_returns_artifact_refs():
    verified, refs, diagnostic = verify_execution_artifact(make_step(), make_artifact())
    assert verified == ("All tests pass",)
    assert refs == (
        "execution-artifact://artifact-1/stdout",
        "execution-artifact://artifact-1/stderr",
    )
    assert "passed" in diagnostic


def test_test_capability_does_not_accept_exit_zero_without_test_summary():
    verified, refs, diagnostic = verify_execution_artifact(
        make_step(), make_artifact(stdout="No tests were discovered"),
    )
    assert verified == ()
    assert refs
    assert "no recognized passing test summary" in diagnostic


def test_test_capability_rejects_failure_markers_even_when_exit_code_is_zero():
    verified, _refs, diagnostic = verify_execution_artifact(
        make_step(), make_artifact(stdout="4 passed, 1 failed"),
    )
    assert verified == ()
    assert "failure marker" in diagnostic


def test_truncated_artifacts_are_never_accepted():
    verified, refs, diagnostic = verify_execution_artifact(
        make_step(), make_artifact(stdout_truncated=True),
    )
    assert verified == ()
    assert refs
    assert "truncated" in diagnostic


def test_unknown_criteria_fail_closed_instead_of_being_marked_verified():
    verified, refs, diagnostic = verify_execution_artifact(
        make_step(criteria=("The application behaves correctly",)),
        make_artifact(),
    )
    assert verified == ()
    assert refs
    assert "not covered" in diagnostic


def test_build_criteria_require_successful_worker_exit_and_typed_capability():
    verified, refs, diagnostic = verify_execution_artifact(
        make_step(capability="build.run", criteria=("Production build succeeds",)),
        make_artifact(stdout="Build completed successfully"),
    )
    assert verified == ("Production build succeeds",)
    assert refs
    assert "All supported" in diagnostic


def test_workspace_inspection_is_not_auto_accepted_without_review_policy():
    verified, refs, diagnostic = verify_execution_artifact(
        make_step(capability="workspace.inspect", criteria=("Repository inspected",)),
        make_artifact(),
    )
    assert verified == ()
    assert refs
    assert "human review" in diagnostic
