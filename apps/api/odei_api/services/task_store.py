"""Tenant-scoped MongoDB task and append-only event persistence.

Task state and its corresponding event are committed in one MongoDB transaction.
The deployment must use a replica set or sharded cluster that supports transactions.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pymongo import ReturnDocument

from odei_api.services.project_lifecycle import fence_project_write
from odei_api.services.secret_redaction import redact_secrets
from odei_api.services.tasks import (
    InvalidTaskTransition,
    TaskFinalReport,
    TaskRecord,
    TaskStatus,
    TaskStep,
    TaskStepReport,
    TaskStepStatus,
    identity_owner_key,
    transition_task,
    transition_task_step,
)


class MongoTaskStore:
    def __init__(
        self, collection: Any, events_collection: Any, client: Any,
        audit_store: Any | None = None, *, projects: Any,
    ):
        if projects is None:
            raise ValueError("Project lifecycle storage is required for task mutations")
        self._collection = collection
        self._events = events_collection
        self._client = client
        self._audit_store = audit_store
        self._projects = projects

    async def _append_audit_in_transaction(
        self, audit_event: Mapping[str, Any] | None, session: Any
    ) -> None:
        if audit_event is None:
            return
        if self._audit_store is None:
            raise RuntimeError("Audit store is required for transactional task actions")
        await self._audit_store.append(**dict(audit_event), session=session)

    async def initialize(self) -> None:
        await self._collection.create_index(
            [("organization_id", 1), ("_id", 1)], unique=True
        )
        await self._collection.create_index(
            [("organization_id", 1), ("project_id", 1), ("created_at", -1)]
        )
        await self._collection.create_index([
            ("organization_id", 1), ("project_id", 1), ("conversation_id", 1),
            ("owner_id", 1), ("updated_at", -1),
        ])
        await self._events.create_index(
            [("organization_id", 1), ("task_id", 1), ("version", 1)], unique=True
        )
        await self._events.create_index(
            [("organization_id", 1), ("project_id", 1), ("occurred_at", -1)]
        )



    async def prepare_step_repair(
        self, *, organization_id: str, project_id: str, task_id: str,
        step_id: str, expected_version: int, actor_id: str,
        max_iterations: int, audit_event: Mapping[str, Any],
    ) -> tuple[TaskRecord, int] | None:
        """Atomically re-arm one failed step and consume its task repair budget."""
        if not actor_id.strip():
            raise ValueError("actor_id is required")
        if isinstance(max_iterations, bool) or not isinstance(max_iterations, int):
            raise TypeError("repair iteration ceiling must be an integer")
        if not 1 <= max_iterations <= 3:
            raise ValueError("repair iteration ceiling must be between one and three")
        if not isinstance(audit_event, Mapping):
            raise TypeError("repair audit event must be a mapping")
        now = datetime.now(timezone.utc)
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            raw = await self._collection.find_one({
                "_id": task_id, "organization_id": organization_id,
                "project_id": project_id, "status": TaskStatus.REPAIRING.value,
                "version": expected_version,
            }, session=session)
            if raw is None:
                raise InvalidTaskTransition("Task version or repair state changed; reload before retrying")
            current = self._to_record(raw)
            step = next((item for item in current.plan_steps if item.id == step_id), None)
            if step is None:
                raise KeyError("Task step not found")
            if step.status is not TaskStepStatus.FAILED:
                raise InvalidTaskTransition("Only a failed plan step can be prepared for repair")
            if step.attempts >= 4:
                raise InvalidTaskTransition("Plan-step attempt limit reached")
            iteration = raw.get("repair_iterations", 0)
            if isinstance(iteration, bool) or not isinstance(iteration, int) or iteration < 0:
                raise InvalidTaskTransition("Stored repair iteration counter is invalid")
            if iteration >= max_iterations:
                return None
            updated = transition_task_step(
                current, step_id, TaskStepStatus.READY,
                expected_version=expected_version,
            )
            changed = await self._collection.find_one_and_update({
                "_id": task_id, "organization_id": organization_id,
                "project_id": project_id, "status": TaskStatus.REPAIRING.value,
                "version": expected_version,
                "$or": [
                    {"repair_iterations": {"$lt": max_iterations}},
                    {"repair_iterations": {"$exists": False}},
                ],
            }, {
                "$set": {
                    "plan_steps": [self._step_document(item) for item in updated.plan_steps],
                    "updated_at": now, "repair_iteration_updated_at": now,
                },
                "$inc": {"version": 1, "repair_iterations": 1},
            }, return_document=ReturnDocument.AFTER, session=session)
            if changed is None:
                raise InvalidTaskTransition("Task changed concurrently while preparing repair")
            repair_iteration = int(changed["repair_iterations"])
            previous = next(item for item in current.plan_steps if item.id == step_id)
            event = dict(audit_event)
            metadata = dict(event.get("metadata") or {})
            metadata["repair_iteration"] = repair_iteration
            event["metadata"] = metadata
            await self._events.insert_one({
                "event_id": str(uuid4()), "organization_id": organization_id,
                "project_id": project_id, "task_id": task_id, "actor_id": actor_id,
                "type": "task.step.repair.prepared", "step_id": step_id,
                "from_status": previous.status.value, "to_status": TaskStepStatus.READY.value,
                "repair_iteration": repair_iteration,
                "version": updated.version, "occurred_at": now,
            }, session=session)
            await self._append_audit_in_transaction(event, session)
        return self._to_record(changed), repair_iteration

    async def create(
        self, task: TaskRecord, *, audit_event: Mapping[str, Any] | None = None
    ) -> TaskRecord:
        now = datetime.now(timezone.utc)
        document = {
            "_id": task.id,
            "organization_id": task.organization_id,
            "project_id": task.project_id,
            "owner_id": task.owner_id,
            "goal": task.goal,
            "conversation_id": task.conversation_id,
            "status": task.status.value,
            "plan": task.plan,
            "plan_steps": [self._step_document(x) for x in task.plan_steps],
            "repair_iterations": task.repair_iterations,
            "autonomous_continuation_enabled": task.autonomous_continuation_enabled,
            "autonomous_continuation_granted_by": task.autonomous_continuation_granted_by,
            "autonomous_continuation_granted_at": task.autonomous_continuation_granted_at,
            "autonomous_continuation_revoked_at": task.autonomous_continuation_revoked_at,
            "autonomous_continuation_workspace_upload_consent": task.autonomous_continuation_workspace_upload_consent,
            "autonomous_continuation_execution_consent": task.autonomous_continuation_execution_consent,
            "version": task.version,
            "created_at": now,
            "updated_at": now,
        }
        event = {
            "event_id": str(uuid4()),
            "organization_id": task.organization_id,
            "project_id": task.project_id,
            "task_id": task.id,
            "actor_id": task.owner_id,
            "type": "task.created",
            "version": task.version,
            "status": task.status.value,
            "occurred_at": now,
        }
        async with self._client.start_session() as session, await session.start_transaction():
            if self._projects is not None:
                await fence_project_write(
                    self._projects, organization_id=task.organization_id,
                    project_id=task.project_id, session=session,
                )
            await self._collection.insert_one(document, session=session)
            await self._events.insert_one(event, session=session)
            await self._append_audit_in_transaction(audit_event, session)
        return self._to_record(document)

    async def create_planned(
        self, task: TaskRecord, *, plan: str, plan_steps: tuple[TaskStep, ...] = (),
        audit_event: Mapping[str, Any] | None = None,
    ) -> TaskRecord:
        """Atomically persist an approval-ready task and ordered lifecycle events."""
        if task.status is not TaskStatus.CREATED or task.version != 0:
            raise ValueError("A planned task must start in the created state at version zero")
        if not isinstance(plan, str) or not plan.strip():
            raise ValueError("A non-empty plan is required")
        if plan_steps:
            from odei_api.services.tasks import validate_plan_steps
            validate_plan_steps(plan_steps)
        planned = task
        event_rows = [{
            "event_id": str(uuid4()), "organization_id": task.organization_id,
            "project_id": task.project_id, "task_id": task.id,
            "actor_id": task.owner_id, "type": "task.created", "version": 0,
            "status": TaskStatus.CREATED.value, "occurred_at": datetime.now(timezone.utc),
        }]
        for next_status in (
            TaskStatus.CONTEXT_GATHERING, TaskStatus.PLANNING, TaskStatus.AWAITING_APPROVAL,
        ):
            updated = transition_task(
                planned, next_status, expected_version=planned.version,
                plan=plan if next_status is TaskStatus.AWAITING_APPROVAL else None,
            )
            event_rows.append({
                "event_id": str(uuid4()), "organization_id": task.organization_id,
                "project_id": task.project_id, "task_id": task.id,
                "actor_id": task.owner_id,
                "type": "task.approval.requested" if next_status is TaskStatus.AWAITING_APPROVAL
                else "task.status_changed",
                "plan_step_count": len(plan_steps) if next_status is TaskStatus.AWAITING_APPROVAL else None,
                "from_status": planned.status.value, "to_status": updated.status.value,
                "version": updated.version,
                "occurred_at": updated.updated_at or datetime.now(timezone.utc),
            })
            planned = updated
        document = {
            "_id": planned.id, "organization_id": planned.organization_id,
            "project_id": planned.project_id, "owner_id": planned.owner_id,
            "goal": planned.goal, "conversation_id": planned.conversation_id,
            "status": planned.status.value, "plan": planned.plan,
            "plan_steps": [self._step_document(x) for x in plan_steps],
            "repair_iterations": planned.repair_iterations,
            "autonomous_continuation_enabled": planned.autonomous_continuation_enabled,
            "autonomous_continuation_granted_by": planned.autonomous_continuation_granted_by,
            "autonomous_continuation_granted_at": planned.autonomous_continuation_granted_at,
            "autonomous_continuation_revoked_at": planned.autonomous_continuation_revoked_at,
            "autonomous_continuation_workspace_upload_consent": planned.autonomous_continuation_workspace_upload_consent,
            "autonomous_continuation_execution_consent": planned.autonomous_continuation_execution_consent,
            "version": planned.version, "created_at": planned.created_at,
            "updated_at": planned.updated_at,
        }
        async with self._client.start_session() as session, await session.start_transaction():
            if self._projects is not None:
                await fence_project_write(
                    self._projects, organization_id=task.organization_id,
                    project_id=task.project_id, session=session,
                )
            await self._collection.insert_one(document, session=session)
            for event in event_rows:
                await self._events.insert_one(event, session=session)
            await self._append_audit_in_transaction(audit_event, session)
        return self._to_record(document)

    async def list_events(
        self, *, organization_id: str, task_id: str,
        after_version: int = -1, limit: int = 50,
    ) -> tuple[list[dict[str, Any]], bool]:
        """Return ordered task events after a durable version cursor."""
        if not organization_id.strip() or not task_id.strip():
            raise ValueError("organization_id and task_id are required")
        if after_version < -1 or limit < 1 or limit > 100:
            raise ValueError("event cursor or page size is invalid")
        cursor = self._events.find({
            "organization_id": organization_id,
            "task_id": task_id,
            "version": {"$gt": after_version},
        }).sort("version", 1).limit(limit + 1)
        rows = await cursor.to_list(length=limit + 1)
        has_more = len(rows) > limit
        return rows[:limit], has_more

    async def find_latest_for_conversation_owner(
        self, *, organization_id: str, project_id: str,
        conversation_id: str, owner_id: str,
    ) -> TaskRecord | None:
        if not all(isinstance(value, str) and value.strip() for value in (
            organization_id, project_id, conversation_id, owner_id,
        )):
            raise ValueError("task conversation lookup scope is invalid")
        document = await self._collection.find_one({
            "organization_id": organization_id,
            "project_id": project_id,
            "conversation_id": conversation_id,
            "owner_id": owner_id,
        }, sort=[("updated_at", -1)])
        return self._to_record(document) if document else None

    async def get(self, *, organization_id: str, task_id: str) -> TaskRecord | None:
        if not organization_id.strip() or not task_id.strip():
            raise ValueError("organization_id and task_id are required")
        document = await self._collection.find_one({
            "_id": task_id,
            "organization_id": organization_id,
        })
        return self._to_record(document) if document else None

    async def transition(
        self,
        *,
        organization_id: str,
        task_id: str,
        next_status: TaskStatus,
        expected_version: int,
        plan: str | None = None,
        actor_id: str | None = None,
        audit_event: Mapping[str, Any] | None = None,
    ) -> TaskRecord:
        current = await self.get(organization_id=organization_id, task_id=task_id)
        if current is None:
            raise KeyError("Task not found")
        updated = transition_task(
            current, next_status, expected_version=expected_version, plan=plan
        )
        occurred_at = updated.updated_at or datetime.now(timezone.utc)
        event_type = {
            TaskStatus.APPROVED: "task.approved",
            TaskStatus.CANCELLED: "task.cancelled",
            TaskStatus.COMPLETED: "task.completed",
            TaskStatus.FAILED: "task.failed",
            TaskStatus.EXPIRED: "task.expired",
        }.get(updated.status, "task.status_changed")
        event = {
            "event_id": str(uuid4()),
            "organization_id": organization_id,
            "project_id": current.project_id,
            "task_id": task_id,
            "actor_id": actor_id or current.owner_id,
            "type": event_type,
            "from_status": current.status.value,
            "to_status": updated.status.value,
            "version": updated.version,
            "occurred_at": occurred_at,
        }
        async with self._client.start_session() as session, await session.start_transaction():
            if self._projects is not None:
                await fence_project_write(
                    self._projects, organization_id=organization_id,
                    project_id=current.project_id, session=session,
                    allow_deleting=next_status in {
                        TaskStatus.CANCELLED, TaskStatus.COMPLETED,
                        TaskStatus.FAILED, TaskStatus.EXPIRED,
                    },
                )
            document = await self._collection.find_one_and_update(
                {
                    "_id": task_id,
                    "organization_id": organization_id,
                    "version": expected_version,
                    "status": current.status.value,
                },
                {
                    "$set": {
                        "status": updated.status.value,
                        "plan": updated.plan,
                        "plan_steps": [self._step_document(step) for step in updated.plan_steps],
                        "final_report": self._final_report_document(updated.final_report),
                        "autonomous_continuation_enabled": updated.autonomous_continuation_enabled,
                        "autonomous_continuation_revoked_at": updated.autonomous_continuation_revoked_at,
                        "autonomous_continuation_workspace_upload_consent": updated.autonomous_continuation_workspace_upload_consent,
                        "autonomous_continuation_execution_consent": updated.autonomous_continuation_execution_consent,
                        "updated_at": occurred_at,
                    },
                    "$inc": {"version": 1},
                },
                return_document=ReturnDocument.AFTER,
                session=session,
            )
            if document is None:
                raise InvalidTaskTransition(
                    "Task changed concurrently; reload before retrying"
                )
            await self._events.insert_one(event, session=session)
            await self._append_audit_in_transaction(audit_event, session)
        return self._to_record(document)

    async def set_autonomous_continuation(
        self, *, organization_id: str, project_id: str, task_id: str,
        expected_version: int, enabled: bool, actor_id: str,
        workspace_upload_consent: bool, execution_consent: bool,
        audit_event: Mapping[str, Any],
    ) -> TaskRecord:
        """Persist/revoke task continuation consent with CAS, event and audit in one transaction."""
        if (not isinstance(enabled, bool) or not actor_id.strip()
                or not isinstance(workspace_upload_consent, bool)
                or not isinstance(execution_consent, bool)):
            raise ValueError("continuation consent flags and actor identity are required")
        if enabled and (not workspace_upload_consent or not execution_consent):
            raise InvalidTaskTransition("both workspace-upload and code-execution consent are required")
        now = datetime.now(timezone.utc)
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            project = await self._projects.find_one({
                "organization_id": organization_id, "project_id": project_id,
            }, session=session)
            owner_issuer = project.get("owner_issuer") if project else None
            owner_subject = project.get("owner_subject") if project else None
            if (not isinstance(owner_issuer, str) or not owner_issuer.strip()
                    or not isinstance(owner_subject, str) or not owner_subject.strip()
                    or identity_owner_key(owner_issuer, owner_subject) != actor_id):
                raise InvalidTaskTransition("Only the current project owner may change continuation consent")
            current_doc = await self._collection.find_one({
                "_id": task_id, "organization_id": organization_id,
                "project_id": project_id, "version": expected_version,
            }, session=session)
            if current_doc is None:
                raise InvalidTaskTransition("Task version conflict; reload before retrying")
            current = self._to_record(current_doc)
            if enabled and (
                current.status not in {TaskStatus.APPROVED, TaskStatus.EXECUTING, TaskStatus.REPAIRING}
                or not current.plan_steps
            ):
                raise InvalidTaskTransition("Continuation consent requires an approved task with a structured plan")
            grant_by = actor_id if enabled else current.autonomous_continuation_granted_by
            grant_at = now if enabled else current.autonomous_continuation_granted_at
            revoked_at = None if enabled else now
            changed = await self._collection.find_one_and_update({
                "_id": task_id, "organization_id": organization_id,
                "project_id": project_id, "version": expected_version,
            }, {"$set": {
                "autonomous_continuation_enabled": enabled,
                "autonomous_continuation_granted_by": grant_by,
                "autonomous_continuation_granted_at": grant_at,
                "autonomous_continuation_revoked_at": revoked_at,
                "autonomous_continuation_workspace_upload_consent": enabled and workspace_upload_consent,
                "autonomous_continuation_execution_consent": enabled and execution_consent,
                "updated_at": now,
            }, "$inc": {"version": 1}}, return_document=ReturnDocument.AFTER, session=session)
            if changed is None:
                raise InvalidTaskTransition("Task changed concurrently; reload before retrying")
            await self._events.insert_one({
                "event_id": str(uuid4()), "organization_id": organization_id,
                "project_id": project_id, "task_id": task_id, "actor_id": actor_id,
                "type": "task.autonomous_continuation.enabled" if enabled else "task.autonomous_continuation.revoked",
                "version": changed["version"], "occurred_at": now,
            }, session=session)
            await self._append_audit_in_transaction(audit_event, session)
        return self._to_record(changed)

    async def transition_step(
        self, *, organization_id: str, project_id: str, task_id: str,
        step_id: str, next_status: TaskStepStatus, expected_version: int,
        actor_id: str, output_summary: str | None = None,
        verified_criteria: tuple[str, ...] | None = None,
        evidence_refs: tuple[str, ...] | None = None,
        execution_id: str | None = None,
        idempotency_key: str | None = None,
        next_task_status: TaskStatus | None = None,
        final_report: TaskFinalReport | None = None,
        audit_event: Mapping[str, Any] | None = None,
    ) -> TaskRecord:
        """Atomically persist a guarded step transition, optional task outcome, and events."""
        if not actor_id.strip():
            raise ValueError("actor_id is required")
        async with self._client.start_session() as session, await session.start_transaction():
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session,
            )
            raw = await self._collection.find_one({
                "_id": task_id, "organization_id": organization_id,
                "project_id": project_id, "version": expected_version,
            }, session=session)
            if raw is None:
                raise InvalidTaskTransition("Task version conflict; reload before retrying")
            current = self._to_record(raw)
            updated = transition_task_step(
                current, step_id, next_status, expected_version=expected_version,
                output_summary=redact_secrets(output_summary) if output_summary is not None else None,
                verified_criteria=verified_criteria, evidence_refs=evidence_refs,
                execution_id=execution_id, idempotency_key=idempotency_key,
            )
            if next_task_status is not None:
                updated = transition_task(
                    updated, next_task_status, expected_version=updated.version,
                )
            if final_report is not None:
                if next_task_status is not TaskStatus.REVIEW_READY:
                    raise InvalidTaskTransition("A successful final report requires REVIEW_READY task state")
                if any(step.status is not TaskStepStatus.SUCCEEDED for step in updated.plan_steps):
                    raise InvalidTaskTransition("A final report requires every plan step to succeed")
                updated = replace(updated, final_report=final_report)
            now = updated.updated_at or datetime.now(timezone.utc)
            changed = await self._collection.find_one_and_update({
                "_id": task_id, "organization_id": organization_id,
                "project_id": project_id, "version": expected_version,
            }, {"$set": {
                "plan_steps": [self._step_document(step) for step in updated.plan_steps],
                "status": updated.status.value,
                "final_report": self._final_report_document(updated.final_report),
                "autonomous_continuation_enabled": updated.autonomous_continuation_enabled,
                "autonomous_continuation_revoked_at": updated.autonomous_continuation_revoked_at,
                "autonomous_continuation_workspace_upload_consent": updated.autonomous_continuation_workspace_upload_consent,
                "autonomous_continuation_execution_consent": updated.autonomous_continuation_execution_consent,
                "updated_at": now,
            }, "$inc": {"version": updated.version - current.version}},
                return_document=ReturnDocument.AFTER, session=session)
            if changed is None:
                raise InvalidTaskTransition("Task changed concurrently; reload before retrying")
            previous_steps = {step.id: step for step in current.plan_steps}
            released_step_ids = [
                step.id for step in updated.plan_steps
                if previous_steps[step.id].status is TaskStepStatus.BLOCKED
                and step.status is TaskStepStatus.READY
            ]
            await self._events.insert_one({
                "event_id": str(uuid4()), "organization_id": organization_id,
                "project_id": project_id, "task_id": task_id, "actor_id": actor_id,
                "type": "task.step.reconciled" if next_task_status is not None else "task.step.status_changed",
                "step_id": step_id, "released_step_ids": released_step_ids,
                "from_status": previous_steps[step_id].status.value,
                "to_status": next_status.value,
                "task_status": updated.status.value, "version": updated.version,
                "occurred_at": now,
            }, session=session)
            await self._append_audit_in_transaction(audit_event, session)
        return self._to_record(changed)

    @staticmethod
    def _final_report_document(report: TaskFinalReport | None) -> dict[str, Any] | None:
        if report is None:
            return None
        return {
            "outcome": report.outcome, "summary": report.summary,
            "generated_at": report.generated_at,
            "steps": [{
                "id": step.id, "title": step.title, "status": step.status,
                "attempts": step.attempts,
                "verified_criteria": list(step.verified_criteria),
                "evidence_refs": list(step.evidence_refs),
                "output_summary": step.output_summary,
                "execution_id": step.execution_id,
            } for step in report.steps],
            "evidence_refs": list(report.evidence_refs),
            "unresolved_criteria": list(report.unresolved_criteria),
        }

    @staticmethod
    def _step_document(step: TaskStep) -> dict[str, Any]:
        return {
            "id": step.id, "capability_id": step.capability_id,
            "title": step.title, "description": step.description,
            "depends_on": list(step.depends_on),
            "acceptance_criteria": list(step.acceptance_criteria),
            "status": step.status.value, "attempts": step.attempts,
            "output_summary": step.output_summary,
            "verified_criteria": list(step.verified_criteria),
            "evidence_refs": list(step.evidence_refs), "execution_id": step.execution_id,
            "idempotency_key": step.idempotency_key, "updated_at": step.updated_at,
        }

    @staticmethod
    def _utc_datetime(value: Any) -> datetime:
        if not isinstance(value, datetime):
            raise TypeError("stored task report timestamp is invalid")
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value

    @staticmethod
    def _to_record(document: dict[str, Any]) -> TaskRecord:
        return TaskRecord(
            id=document["_id"],
            organization_id=document["organization_id"],
            project_id=document["project_id"],
            owner_id=document["owner_id"],
            goal=document["goal"],
            conversation_id=document.get("conversation_id"),
            status=TaskStatus(document["status"]),
            plan=document.get("plan"),
            version=document.get("version", 0),
            repair_iterations=document.get("repair_iterations", 0),
            autonomous_continuation_enabled=document.get("autonomous_continuation_enabled", False),
            autonomous_continuation_granted_by=document.get("autonomous_continuation_granted_by"),
            autonomous_continuation_granted_at=document.get("autonomous_continuation_granted_at"),
            autonomous_continuation_revoked_at=document.get("autonomous_continuation_revoked_at"),
            autonomous_continuation_workspace_upload_consent=document.get("autonomous_continuation_workspace_upload_consent", False),
            autonomous_continuation_execution_consent=document.get("autonomous_continuation_execution_consent", False),
            created_at=document.get("created_at"),
            updated_at=document.get("updated_at"),
            plan_steps=tuple(TaskStep(
                id=item["id"], capability_id=item.get("capability_id"),
                title=item["title"], description=item["description"],
                depends_on=tuple(item.get("depends_on", [])),
                acceptance_criteria=tuple(item.get("acceptance_criteria", [])),
                status=TaskStepStatus(item.get("status", "blocked")),
                attempts=item.get("attempts", 0),
                output_summary=item.get("output_summary"),
                updated_at=item.get("updated_at"),
                verified_criteria=tuple(item.get("verified_criteria", [])),
                evidence_refs=tuple(item.get("evidence_refs", [])),
                execution_id=item.get("execution_id"),
                idempotency_key=item.get("idempotency_key"),
            ) for item in document.get("plan_steps", [])),
            final_report=(TaskFinalReport(
                outcome=document["final_report"]["outcome"],
                summary=document["final_report"]["summary"],
                generated_at=MongoTaskStore._utc_datetime(document["final_report"]["generated_at"]),
                steps=tuple(TaskStepReport(
                    id=item["id"], title=item["title"], status=item["status"],
                    attempts=item["attempts"],
                    verified_criteria=tuple(item.get("verified_criteria", [])),
                    evidence_refs=tuple(item.get("evidence_refs", [])),
                    output_summary=item.get("output_summary"),
                    execution_id=item.get("execution_id"),
                ) for item in document["final_report"].get("steps", [])),
                evidence_refs=tuple(document["final_report"].get("evidence_refs", [])),
                unresolved_criteria=tuple(document["final_report"].get("unresolved_criteria", [])),
            ) if isinstance(document.get("final_report"), dict) else None),
        )
