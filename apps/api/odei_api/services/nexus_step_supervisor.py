"""Reconcile completed worker runs into artifact-backed NEXUS step outcomes.

Only narrowly machine-verifiable criteria are auto-accepted. Unknown criteria remain
failed for bounded owner-directed repair rather than being guessed as successful.
"""
from __future__ import annotations

import logging
import re
import tempfile
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from pymongo.errors import PyMongoError

from odei_api.services.execution_runs import ExecutionRun, ExecutionRunConflict, ExecutionRunStatus
from odei_api.services.nexus_orchestrator import next_ready_step, step_idempotency_key
from odei_api.services.secret_redaction import redact_secrets
from odei_api.services.tasks import (
    InvalidTaskTransition,
    TaskFinalReport,
    TaskStatus,
    TaskStep,
    TaskStepReport,
    TaskStepStatus,
)
from odei_api.services.workspace_snapshots import SnapshotError, WorkspaceSnapshotIngestor

logger = logging.getLogger(__name__)

_TEST_SUMMARY = re.compile(
    # Require positive counts or an explicit all-tests-passed assertion.
    # A generic 'tests passed' alternative would also match '0 tests passed'.
    r"(?:\b[1-9]\d*\s+passed\b|\bTest Suites:\s*[1-9]\d*\s+passed\b|"
    r"\bTests:\s*[1-9]\d*\s+passed\b|\bOK\s*\([1-9]\d*\s+tests?\)|"
    r"\b(?:all|every)\s+tests?\s+passed\b)",
    re.IGNORECASE,
)
_SUCCESS_WORDS = re.compile(r"\b(pass(?:ed|es)?|succeed(?:ed|s)?|successful|clean|no errors)\b", re.IGNORECASE)
_BUILD_SUCCESS = re.compile(
    r"\b(?:build|compilation|bundle|package)\b.{0,80}\b(?:completed|succeeded|successful|successfully|finished)\b"
    r"|\b(?:built|compiled) successfully\b|\bwebpack compiled successfully\b",
    re.IGNORECASE,
)
_BUILD_FAILURE = re.compile(r"\b(?:build|compilation|bundle|package) failed\b|\bfatal error\b", re.IGNORECASE)
_LINT_SUCCESS = re.compile(
    r"\b(?:lint(?:ing)? passed|no lint errors|no errors found|no issues found|found 0 errors|0 errors)\b",
    re.IGNORECASE,
)
_LINT_FAILURE = re.compile(r"\b[1-9]\d*\s+(?:errors?|problems?)\b|\blint failed\b|\berror:", re.IGNORECASE)


def verify_execution_artifact(step: TaskStep, artifact: dict[str, Any]) -> tuple[tuple[str, ...], tuple[str, ...], str]:
    """Return verified criteria, validated artifact refs and a bounded diagnostic."""
    if not isinstance(artifact, dict):
        return (), (), "Execution artifact is unavailable."
    artifact_id = artifact.get("artifact_id")
    run_id = artifact.get("run_id")
    if not isinstance(artifact_id, str) or not artifact_id or not isinstance(run_id, str) or not run_id:
        return (), (), "Execution artifact identity is incomplete."
    refs = (
        f"execution-artifact://{artifact_id}/stdout",
        f"execution-artifact://{artifact_id}/stderr",
    )
    exit_code = artifact.get("exit_code")
    if isinstance(exit_code, bool) or not isinstance(exit_code, int) or exit_code != 0 or artifact.get("timed_out") is not False:
        return (), refs, "Worker did not complete successfully (non-zero exit or timeout)."
    if artifact.get("stdout_truncated") is not False or artifact.get("stderr_truncated") is not False:
        return (), refs, "Execution output was truncated; acceptance evidence is incomplete."
    stdout = artifact.get("stdout")
    stderr = artifact.get("stderr")
    if not isinstance(stdout, str) or not isinstance(stderr, str):
        return (), refs, "Execution output could not be read as text."
    combined = stdout + "\n" + stderr
    if step.capability_id == "tests.run":
        if not _TEST_SUMMARY.search(combined):
            return (), refs, "Test capability produced no recognized passing test summary."
        if re.search(r"\b\d+\s+failed\b|\bFAIL(?:ED)?\b", combined, re.IGNORECASE):
            return (), refs, "Test output contains a failure marker."
        verified = tuple(
            criterion for criterion in step.acceptance_criteria
            if re.search(r"\b(test|tests|pytest|unit|integration|suite)\b", criterion, re.IGNORECASE)
            and _SUCCESS_WORDS.search(criterion)
        )
    elif step.capability_id == "build.run":
        if not _BUILD_SUCCESS.search(combined) or _BUILD_FAILURE.search(combined):
            return (), refs, "Build output contains no trusted success marker or includes a failure marker."
        verified = tuple(
            criterion for criterion in step.acceptance_criteria
            if re.search(r"\b(build|compile|compiled|bundle|package)\b", criterion, re.IGNORECASE)
            and _SUCCESS_WORDS.search(criterion)
        )
    elif step.capability_id == "lint.run":
        if not _LINT_SUCCESS.search(combined) or _LINT_FAILURE.search(combined):
            return (), refs, "Lint output contains no trusted clean-result marker or includes reported errors."
        verified = tuple(
            criterion for criterion in step.acceptance_criteria
            if re.search(r"\b(lint|format|type.?check|static analysis)\b", criterion, re.IGNORECASE)
            and _SUCCESS_WORDS.search(criterion)
        )
    else:
        return (), refs, "This capability requires human review; no automatic acceptance rule is configured."
    if len(verified) != len(step.acceptance_criteria):
        return verified, refs, "One or more acceptance criteria are not covered by a trusted automatic check."
    return verified, refs, "All supported acceptance criteria passed against the stored worker artifact."


class NexusStepSupervisor:
    """Reconcile VALIDATING plan steps from tenant-scoped completed runs and artifacts."""

    def __init__(self, *, tasks: Any, task_store: Any, runs: Any, artifacts: Any,
                 worker_id: str, snapshots: Any | None = None, registry: Any | None = None,
                 tool_router: Any | None = None, task_events: Any | None = None):
        self.tasks = tasks
        self.task_store = task_store
        self.runs = runs
        self.artifacts = artifacts
        self.worker_id = worker_id
        self.snapshots = snapshots
        self.registry = registry
        self.tool_router = tool_router
        self.task_events = task_events

    def _audit(self, task, step: TaskStep, *, action: str, outcome: str, metadata: dict[str, Any]):
        return {
            "organization_id": task.organization_id,
            "actor_issuer": "https://odei-studio.internal",
            "actor_subject": self.worker_id,
            "action": action,
            "target_type": "nexus_task_step",
            "target_id": f"{task.id}:{step.id}",
            "outcome": outcome,
            "request_id": uuid4().hex,
            "metadata": metadata,
        }

    async def _cleanup_uncommitted_snapshot(self, task: Any, snapshot_id: str) -> None:
        """Best-effort cleanup; never hide the dispatch failure that triggered it.

        A process crash can still interrupt cleanup, so the snapshot retention
        sweeper remains the durable backstop for unreferenced snapshots.
        """
        try:
            await self.snapshots.delete_for_tenant(
                organization_id=task.organization_id,
                project_id=task.project_id,
                snapshot_id=snapshot_id,
            )
        except Exception as exc:  # noqa: BLE001 - best-effort cleanup must not mask the dispatch failure.
            logger.warning(
                "NEXUS uncommitted snapshot cleanup deferred to retention sweep (%s)",
                type(exc).__name__,
            )

    async def _dispatch_next_ready_step(self, task: Any) -> bool:
        """Resume only owner-consented no-change plans from their exact immutable snapshot."""
        if (
            self.snapshots is None or self.registry is None or self.tool_router is None
            or self.task_events is None or task.status is not TaskStatus.EXECUTING
            or not task.autonomous_continuation_enabled
            or any(step.status in {TaskStepStatus.RUNNING, TaskStepStatus.VALIDATING}
                   for step in task.plan_steps)
        ):
            return False
        step = next_ready_step(task)
        if step is None or step.capability_id not in {"tests.run", "build.run", "lint.run"}:
            # Repository publication and human-review capabilities require a fresh
            # owner-controlled dispatch; task continuation consent is not publish consent.
            return False
        completed = {
            item.id: item for item in task.plan_steps
            if item.status is TaskStepStatus.SUCCEEDED and item.execution_id
        }
        if step.depends_on:
            # A DAG step must continue from its own dependency frontier, never
            # from an unrelated step that happened to finish more recently.
            if any(dependency_id not in completed for dependency_id in step.depends_on):
                return False
            source_steps = [completed[dependency_id] for dependency_id in step.depends_on]
        else:
            # Preserve sequential-plan behavior for steps without explicit edges.
            if not completed:
                return False
            source_steps = [max(
                completed.values(),
                key=lambda item: item.updated_at or datetime.min.replace(tzinfo=timezone.utc),
            )]

        verified_sources = []
        for source_step in source_steps:
            source_run = await self.runs.get(
                organization_id=task.organization_id, run_id=source_step.execution_id,
            )
            if (source_run is None or source_run.status is not ExecutionRunStatus.COMPLETED
                    or source_run.project_id != task.project_id or source_run.task_id != task.id
                    or source_run.plan_step_id != source_step.id
                    or source_run.idempotency_key != source_step.idempotency_key
                    or not source_run.snapshot_id):
                return False
            source_artifact = await self.artifacts.get_for_tenant(
                organization_id=task.organization_id, project_id=task.project_id,
                task_id=task.id, run_id=source_run.id, include_workspace_changes=True,
            )
            changes = source_artifact.get("workspace_changes") if source_artifact else None
            if (source_artifact is None or source_artifact.get("run_id") != source_run.id
                    or source_artifact.get("workspace_changes_status") != "unchanged"
                    or not isinstance(changes, dict) or changes.get("status") != "unchanged"
                    or changes.get("snapshot_sha256") != source_run.snapshot_sha256
                    or source_artifact.get("stdout_truncated") or source_artifact.get("stderr_truncated")
                    or source_artifact.get("timed_out") or source_artifact.get("exit_code") != 0):
                return False
            verified_sources.append((source_step, source_run, source_artifact))

        # All direct dependencies must describe the same immutable workspace.
        # Divergent snapshots require an explicit merge/review, not an arbitrary
        # "latest completed" choice that could discard one dependency's state.
        if len({source[1].snapshot_sha256 for source in verified_sources}) != 1:
            return False
        _previous_step, previous_run, _artifact = max(
            verified_sources,
            key=lambda source: source[0].updated_at or datetime.min.replace(tzinfo=timezone.utc),
        )
        stored = await self.snapshots.get_archive_for_worker(snapshot_id=previous_run.snapshot_id)
        if stored is None:
            return False
        metadata, archive = stored
        if (metadata.get("organization_id") != task.organization_id
                or metadata.get("project_id") != task.project_id
                or metadata.get("task_id") != task.id
                or metadata.get("sha256") != previous_run.snapshot_sha256
                or not isinstance(metadata.get("file_count"), int)
                or not isinstance(metadata.get("total_bytes"), int)):
            return False
        # Re-ingest the immutable archive before cloning it for another run. This
        # recomputes the normalized manifest digest instead of trusting metadata.
        try:
            with tempfile.TemporaryDirectory(prefix="odei-nexus-continuation-snapshot-") as temporary:
                verified_snapshot = WorkspaceSnapshotIngestor(Path(temporary)).ingest(archive)
        except SnapshotError:
            return False
        if (verified_snapshot.sha256 != previous_run.snapshot_sha256
                or verified_snapshot.file_count != metadata["file_count"]
                or verified_snapshot.total_bytes != metadata["total_bytes"]):
            return False
        try:
            profile_id = self.tool_router.resolve(step.capability_id)
            self.registry.get(profile_id)
        except (TypeError, ValueError, KeyError):
            return False
        idempotency_key = step_idempotency_key(task, step)
        existing = await self.runs.get_by_idempotency_key(
            organization_id=task.organization_id, idempotency_key=idempotency_key,
        )
        if existing is not None:
            return False
        snapshot = await self.snapshots.put(
            organization_id=task.organization_id, project_id=task.project_id,
            task_id=task.id, owner_issuer=previous_run.requester_issuer,
            owner_subject=previous_run.requester_subject, archive=archive,
            sha256=previous_run.snapshot_sha256, file_count=metadata["file_count"],
            total_bytes=metadata["total_bytes"],
        )
        run = ExecutionRun(
            id=uuid4().hex, organization_id=task.organization_id,
            project_id=task.project_id, task_id=task.id,
            requester_issuer=previous_run.requester_issuer,
            requester_subject=previous_run.requester_subject,
            profile_id=profile_id, snapshot_sha256=previous_run.snapshot_sha256,
            arguments=(), snapshot_id=snapshot["snapshot_id"],
            idempotency_key=idempotency_key, plan_step_id=step.id,
        )
        try:
            await self.runs.create_approved_task_run(
                run, tasks=self.tasks, task_events=self.task_events,
                expected_task_version=task.version,
                require_autonomous_continuation=True, dispatch_actor_id=self.worker_id,
                audit_event={
                    "organization_id": task.organization_id,
                    "actor_issuer": "https://odei-studio.internal",
                    "actor_subject": self.worker_id,
                    "action": "nexus.execution.autonomous_continue",
                    "target_type": "nexus_execution_run", "target_id": run.id,
                    "outcome": "success", "request_id": uuid4().hex,
                    "metadata": {"task_id": task.id, "step_id": step.id,
                                 "source_run_id": previous_run.id,
                                 "snapshot_sha256": previous_run.snapshot_sha256,
                                 "idempotency_key": idempotency_key},
                },
            )
        except ExecutionRunConflict as exc:
            await self._cleanup_uncommitted_snapshot(task, snapshot["snapshot_id"])
            logger.info("NEXUS autonomous continuation dispatch was fenced (%s)", type(exc).__name__)
            return False
        except Exception:
            await self._cleanup_uncommitted_snapshot(task, snapshot["snapshot_id"])
            raise
        return True

    async def reconcile_once(self, *, limit: int = 25) -> int:
        if not 1 <= limit <= 100:
            raise ValueError("supervisor batch limit must be between 1 and 100")
        cursor = self.tasks.find({
            "status": TaskStatus.EXECUTING.value,
            "plan_steps.status": TaskStepStatus.VALIDATING.value,
        }).limit(limit)
        documents = await cursor.to_list(length=limit)
        reconciled = 0
        for document in documents:
            task = await self.task_store.get(
                organization_id=document["organization_id"], task_id=document["_id"],
            )
            if task is None or task.status is not TaskStatus.EXECUTING:
                continue
            for step in task.plan_steps:
                if step.status is not TaskStepStatus.VALIDATING or not step.execution_id:
                    continue
                run = await self.runs.get(
                    organization_id=task.organization_id, run_id=step.execution_id,
                )
                if run is None:
                    diagnostic = (
                        "The validating step references an execution run that is missing "
                        "from the tenant-scoped run store. This is an execution-provenance "
                        "integrity failure and cannot be accepted as successful."
                    )
                    exhausted = task.repair_iterations >= 3 or step.attempts >= 4
                    next_task_status = TaskStatus.FAILED if exhausted else TaskStatus.REPAIRING
                    try:
                        await self.task_store.transition_step(
                            organization_id=task.organization_id, project_id=task.project_id,
                            task_id=task.id, step_id=step.id, next_status=TaskStepStatus.FAILED,
                            expected_version=task.version, actor_id=self.worker_id,
                            output_summary=redact_secrets(diagnostic), evidence_refs=(),
                            next_task_status=next_task_status,
                            audit_event=self._audit(
                                task, step, action="nexus.step.execution_missing",
                                outcome="failure",
                                metadata={"run_id": step.execution_id,
                                          "next_task_status": next_task_status.value},
                            ),
                        )
                    except (InvalidTaskTransition, PyMongoError, RuntimeError, ValueError, KeyError) as exc:
                        logger.info("NEXUS missing-run reconciliation raced with another writer (%s)", type(exc).__name__)
                        break
                    reconciled += 1
                    break
                if (
                    run.project_id != task.project_id or run.task_id != task.id
                    or run.plan_step_id != step.id or run.idempotency_key != step.idempotency_key
                ):
                    diagnostic = (
                        "The referenced execution run does not match this task's project, "
                        "task, plan step and idempotency key. Execution provenance is invalid."
                    )
                    exhausted = task.repair_iterations >= 3 or step.attempts >= 4
                    next_task_status = TaskStatus.FAILED if exhausted else TaskStatus.REPAIRING
                    try:
                        await self.task_store.transition_step(
                            organization_id=task.organization_id, project_id=task.project_id,
                            task_id=task.id, step_id=step.id, next_status=TaskStepStatus.FAILED,
                            expected_version=task.version, actor_id=self.worker_id,
                            output_summary=redact_secrets(diagnostic), evidence_refs=(),
                            next_task_status=next_task_status,
                            audit_event=self._audit(
                                task, step, action="nexus.step.execution_mismatch",
                                outcome="failure",
                                metadata={"run_id": run.id,
                                          "next_task_status": next_task_status.value},
                            ),
                        )
                    except (InvalidTaskTransition, PyMongoError, RuntimeError, ValueError, KeyError) as exc:
                        logger.info("NEXUS mismatched-run reconciliation raced with another writer (%s)", type(exc).__name__)
                        break
                    reconciled += 1
                    break
                if run.status is not ExecutionRunStatus.COMPLETED:
                    if run.status not in {
                        ExecutionRunStatus.FAILED,
                        ExecutionRunStatus.CANCELLED,
                        ExecutionRunStatus.EXPIRED,
                    }:
                        continue
                    diagnostic = redact_secrets(
                        f"Correlated execution run ended in terminal state: {run.status.value}. "
                        "The plan step was not accepted and requires bounded repair or review."
                    )
                    exhausted = task.repair_iterations >= 3 or step.attempts >= 4
                    next_task_status = TaskStatus.FAILED if exhausted else TaskStatus.REPAIRING
                    try:
                        await self.task_store.transition_step(
                            organization_id=task.organization_id, project_id=task.project_id,
                            task_id=task.id, step_id=step.id, next_status=TaskStepStatus.FAILED,
                            expected_version=task.version, actor_id=self.worker_id,
                            output_summary=diagnostic, evidence_refs=(),
                            next_task_status=next_task_status,
                            audit_event=self._audit(
                                task, step, action="nexus.step.execution_terminal",
                                outcome="failure",
                                metadata={"run_id": run.id, "run_status": run.status.value,
                                          "diagnostic": diagnostic[:500],
                                          "next_task_status": next_task_status.value},
                            ),
                        )
                    except (InvalidTaskTransition, PyMongoError, RuntimeError, ValueError, KeyError) as exc:
                        logger.info("NEXUS terminal-run reconciliation raced with another writer (%s)", type(exc).__name__)
                        break
                    reconciled += 1
                    break
                artifact = await self.artifacts.get_for_tenant(
                    organization_id=task.organization_id, project_id=task.project_id,
                    task_id=task.id, run_id=run.id, include_workspace_changes=True,
                )
                if artifact is None or artifact.get("run_id") != run.id:
                    diagnostic = (
                        "Completed execution run has no matching tenant-scoped artifact. "
                        "The worker persists artifacts before marking a run completed; "
                        "missing evidence is therefore treated as an integrity failure."
                    )
                    exhausted = task.repair_iterations >= 3 or step.attempts >= 4
                    next_task_status = TaskStatus.FAILED if exhausted else TaskStatus.REPAIRING
                    try:
                        await self.task_store.transition_step(
                            organization_id=task.organization_id, project_id=task.project_id,
                            task_id=task.id, step_id=step.id, next_status=TaskStepStatus.FAILED,
                            expected_version=task.version, actor_id=self.worker_id,
                            output_summary=redact_secrets(diagnostic), evidence_refs=(),
                            next_task_status=next_task_status,
                            audit_event=self._audit(
                                task, step, action="nexus.step.artifact_missing",
                                outcome="failure",
                                metadata={"run_id": run.id, "next_task_status": next_task_status.value},
                            ),
                        )
                    except (InvalidTaskTransition, PyMongoError, RuntimeError, ValueError, KeyError) as exc:
                        logger.info("NEXUS missing-artifact reconciliation raced with another writer (%s)", type(exc).__name__)
                        break
                    reconciled += 1
                    break
                verified, refs, diagnostic = verify_execution_artifact(step, artifact)
                safe_diagnostic = redact_secrets(diagnostic)
                succeeded = len(verified) == len(step.acceptance_criteria) and bool(refs)
                next_status = TaskStepStatus.SUCCEEDED if succeeded else TaskStepStatus.FAILED
                next_task_status = (
                    TaskStatus.FAILED if task.repair_iterations >= 3 or step.attempts >= 4 else TaskStatus.REPAIRING
                ) if not succeeded else None
                if succeeded:
                    projected = tuple(
                        replace(item, status=TaskStepStatus.SUCCEEDED,
                                verified_criteria=verified, evidence_refs=refs,
                                output_summary=safe_diagnostic)
                        if item.id == step.id else item
                        for item in task.plan_steps
                    )
                    if all(item.status is TaskStepStatus.SUCCEEDED for item in projected):
                        next_task_status = TaskStatus.REVIEW_READY
                final_report = None
                if next_task_status is TaskStatus.REVIEW_READY:
                    final_report = TaskFinalReport(
                        outcome="review_ready",
                        summary=f"All {len(projected)} plan steps passed their configured acceptance checks. The task is ready for owner review.",
                        generated_at=datetime.now(timezone.utc),
                        steps=tuple(TaskStepReport(
                            id=item.id, title=item.title, status=item.status.value,
                            attempts=item.attempts, verified_criteria=item.verified_criteria,
                            evidence_refs=item.evidence_refs, output_summary=item.output_summary,
                            execution_id=item.execution_id,
                        ) for item in projected),
                        evidence_refs=tuple(dict.fromkeys(
                            ref for item in projected for ref in item.evidence_refs
                        )),
                    )
                try:
                    await self.task_store.transition_step(
                        organization_id=task.organization_id, project_id=task.project_id,
                        task_id=task.id, step_id=step.id, next_status=next_status,
                        expected_version=task.version, actor_id=self.worker_id,
                        output_summary=safe_diagnostic, verified_criteria=verified,
                        evidence_refs=refs, next_task_status=next_task_status,
                        final_report=final_report,
                        audit_event=self._audit(
                            task, step, action="nexus.step.verify",
                            outcome="success" if succeeded else "failure",
                            metadata={"run_id": run.id, "artifact_id": artifact.get("artifact_id", "unavailable"),
                                      "verified_criteria": list(verified),
                                      "evidence_refs": list(refs), "diagnostic": safe_diagnostic[:500],
                                      "next_task_status": next_task_status.value if next_task_status else None},
                        ),
                    )
                except (InvalidTaskTransition, PyMongoError, RuntimeError, ValueError, KeyError) as exc:
                    logger.info("NEXUS step reconciliation raced with another writer (%s)", type(exc).__name__)
                    break
                reconciled += 1
                break
        # Also recover the crash window after a successful step commit but before
        # the next run was enqueued. The run-store CAS/idempotency key fences races.
        if (self.snapshots is not None and self.registry is not None
                and self.tool_router is not None and self.task_events is not None):
            ready_cursor = self.tasks.find({
                "status": TaskStatus.EXECUTING.value,
                "autonomous_continuation_enabled": True,
                "plan_steps.status": TaskStepStatus.READY.value,
            }).limit(limit)
            ready_documents = await ready_cursor.to_list(length=limit)
            for document in ready_documents:
                task = await self.task_store.get(
                    organization_id=document["organization_id"], task_id=document["_id"],
                )
                if task is not None and await self._dispatch_next_ready_step(task):
                    reconciled += 1
        return reconciled
