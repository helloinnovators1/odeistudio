"""Real MongoDB replica-set transaction tests.

Set MONGODB_TEST_URI to a disposable replica-set URI to enable these tests.
"""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient

from odei_api.services.audit_store import MongoAuditEventStore
from odei_api.services.task_store import MongoTaskStore
from odei_api.services.tasks import TaskRecord, TaskStatus, TaskStep, TaskStepStatus


@pytest.mark.asyncio
async def test_task_lifecycle_and_audit_share_real_mongodb_transaction():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_transaction_test_{uuid4().hex}"
    database = client[database_name]
    audit_store = MongoAuditEventStore(database["audit_events"])
    task_store = MongoTaskStore(
        database["tasks"],
        database["task_events"],
        client,
        audit_store=audit_store,
        projects=database["projects"],
    )
    task_id = f"task-{uuid4().hex}"
    base_audit_event = {
        "organization_id": "org-integration",
        "actor_issuer": "https://identity.example.test/",
        "actor_subject": "integration-user",
        "target_type": "nexus_task",
        "target_id": task_id,
        "outcome": "success",
        "request_id": f"req-{uuid4().hex}",
    }

    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"

        await database["projects"].insert_one({
            "organization_id": "org-integration",
            "project_id": "project-integration",
            "status": "active",
        })
        await audit_store.initialize()
        await task_store.initialize()
        task = TaskRecord(
            id=task_id,
            organization_id="org-integration",
            project_id="project-integration",
            owner_id="integration-user",
            goal="Verify atomic task and audit persistence",
        )
        created = await task_store.create_planned(
            task,
            plan="Create, approve, verify rollback",
            audit_event=base_audit_event | {
                "action": "nexus.task.create",
                "metadata": {"source": "replica-set-integration"},
            },
        )
        assert created.status is TaskStatus.AWAITING_APPROVAL
        assert await database["tasks"].count_documents({"_id": task_id}) == 1
        assert await database["task_events"].count_documents({"task_id": task_id}) == 4
        assert await database["audit_events"].count_documents({
            "target_id": task_id, "action": "nexus.task.create",
        }) == 1

        class FailingAuditStore:
            async def append(self, **_kwargs):
                raise RuntimeError("simulated audit write failure")

        task_store._audit_store = FailingAuditStore()
        with pytest.raises(RuntimeError, match="simulated audit write failure"):
            await task_store.transition(
                organization_id="org-integration",
                task_id=task_id,
                next_status=TaskStatus.APPROVED,
                expected_version=3,
                actor_id="integration-user",
                audit_event=base_audit_event | {
                    "action": "nexus.task.approve",
                    "request_id": f"req-{uuid4().hex}",
                    "metadata": {"version": 4},
                },
            )

        unchanged = await task_store.get(
            organization_id="org-integration", task_id=task_id
        )
        assert unchanged is not None
        assert unchanged.status is TaskStatus.AWAITING_APPROVAL
        assert unchanged.version == 3
        assert await database["task_events"].count_documents({"task_id": task_id}) == 4
        assert await database["audit_events"].count_documents({"target_id": task_id}) == 1

        task_store._audit_store = audit_store
        approved = await task_store.transition(
            organization_id="org-integration",
            task_id=task_id,
            next_status=TaskStatus.APPROVED,
            expected_version=3,
            actor_id="integration-user",
            audit_event=base_audit_event | {
                "action": "nexus.task.approve",
                "request_id": f"req-{uuid4().hex}",
                "metadata": {"version": 4},
            },
        )
        assert approved.status is TaskStatus.APPROVED
        assert approved.version == 4
        assert await database["task_events"].count_documents({"task_id": task_id}) == 5
        assert await database["audit_events"].count_documents({"target_id": task_id}) == 2
    finally:
        await client.drop_database(database_name)
        await client.close()



@pytest.mark.asyncio
async def test_project_membership_and_audit_share_real_mongodb_transaction():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_project_transaction_test_{uuid4().hex}"
    database = client[database_name]
    audit_store = MongoAuditEventStore(database["audit_events"])
    project_id = uuid4().hex
    now = datetime.now(timezone.utc)
    project = {
        "project_id": project_id,
        "organization_id": "org-project-integration",
        "name": "transaction test",
        "description": "",
        "status": "active",
        "owner_issuer": "https://identity.example.test/",
        "owner_subject": "integration-owner",
        "created_at": now,
        "updated_at": now,
    }
    membership = {
        "organization_id": "org-project-integration",
        "project_id": project_id,
        "identity_issuer": "https://identity.example.test/",
        "identity_subject": "integration-member",
        "status": "active",
        "created_at": now,
        "updated_at": now,
    }
    audit_event = {
        "organization_id": "org-project-integration",
        "actor_issuer": "https://identity.example.test/",
        "actor_subject": "integration-owner",
        "action": "project.create",
        "target_type": "project",
        "target_id": project_id,
        "outcome": "success",
        "request_id": f"req-{uuid4().hex}",
        "metadata": {"source": "replica-set-integration"},
    }

    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await audit_store.initialize()
        await database["projects"].create_index(
            [("organization_id", 1), ("project_id", 1)], unique=True
        )
        await database["project_memberships"].create_index(
            [("organization_id", 1), ("project_id", 1),
             ("identity_issuer", 1), ("identity_subject", 1)], unique=True
        )

        async with client.start_session() as session, await session.start_transaction():
            await database["projects"].insert_one(project, session=session)
            await audit_store.append(**audit_event, session=session)
        assert await database["projects"].count_documents({"project_id": project_id}) == 1
        assert await database["audit_events"].count_documents({
            "target_id": project_id, "action": "project.create",
        }) == 1

        class FailingAuditStore:
            async def append(self, **_kwargs):
                raise RuntimeError("simulated project audit failure")

        with pytest.raises(RuntimeError, match="simulated project audit failure"):
            async with client.start_session() as session, await session.start_transaction():
                await database["project_memberships"].insert_one(membership, session=session)
                await FailingAuditStore().append(
                    **(audit_event | {
                        "action": "project.member.add",
                        "target_id": project_id,
                        "request_id": f"req-{uuid4().hex}",
                    }),
                    session=session,
                )

        assert await database["project_memberships"].count_documents({
            "project_id": project_id,
        }) == 0
        assert await database["audit_events"].count_documents({
            "target_id": project_id,
        }) == 1
    finally:
        await client.drop_database(database_name)
        await client.close()



@pytest.mark.asyncio
async def test_concurrent_repair_preparation_consumes_budget_exactly_once():
    """Two concurrent retry requests cannot consume the same task version twice."""
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_repair_race_{uuid4().hex}"
    database = client[database_name]
    audit_store = MongoAuditEventStore(database["audit_events"])
    task_store = MongoTaskStore(
        database["tasks"], database["task_events"], client,
        audit_store=audit_store, projects=database["projects"],
    )
    organization_id = "org-repair-race"
    project_id = "project-repair-race"
    task_id = f"task-{uuid4().hex}"
    request_id = f"req-{uuid4().hex}"

    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await database["projects"].insert_one({
            "organization_id": organization_id,
            "project_id": project_id,
            "status": "active",
        })
        await audit_store.initialize()
        await task_store.initialize()
        task = TaskRecord(
            id=task_id, organization_id=organization_id,
            project_id=project_id, owner_id="integration-owner",
            goal="Verify concurrent repair-budget fencing",
            status=TaskStatus.REPAIRING, version=7,
            plan="Repair failed test step",
            plan_steps=(TaskStep(
                id="verify", title="Run tests",
                description="Retry the failed test profile",
                acceptance_criteria=("All tests pass",),
                capability_id="tests.run",
                status=TaskStepStatus.FAILED, attempts=1,
            ),),
        )
        await task_store.create(task)
        audit_event = {
            "organization_id": organization_id,
            "actor_issuer": "https://identity.example.test/",
            "actor_subject": "integration-owner",
            "target_type": "nexus_task",
            "target_id": task_id,
            "action": "nexus.task.repair.prepare",
            "outcome": "success",
            "request_id": request_id,
            "metadata": {"step_id": "verify"},
        }

        outcomes = await asyncio.gather(
            task_store.prepare_step_repair(
                organization_id=organization_id, project_id=project_id,
                task_id=task_id, step_id="verify", expected_version=7,
                actor_id="integration-owner", max_iterations=3,
                audit_event=audit_event,
            ),
            task_store.prepare_step_repair(
                organization_id=organization_id, project_id=project_id,
                task_id=task_id, step_id="verify", expected_version=7,
                actor_id="integration-owner", max_iterations=3,
                audit_event=audit_event,
            ),
            return_exceptions=True,
        )
        successes = [
            outcome for outcome in outcomes
            if isinstance(outcome, tuple) and len(outcome) == 2
        ]
        assert len(successes) == 1
        recovered = await task_store.get(
            organization_id=organization_id, task_id=task_id,
        )
        assert recovered is not None
        assert recovered.repair_iterations == 1
        assert recovered.version == 8
        assert recovered.plan_steps[0].status is TaskStepStatus.READY
        assert await database["task_events"].count_documents({
            "organization_id": organization_id, "task_id": task_id,
            "type": "task.step.repair.prepared",
        }) == 1
        assert await database["audit_events"].count_documents({
            "target_id": task_id, "action": "nexus.task.repair.prepare",
            "request_id": request_id,
        }) == 1
    finally:
        await client.drop_database(database_name)
        await client.close()
