"""Replica-set acceptance tests for transactional NEXUS approval decisions/consumption."""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pymongo import AsyncMongoClient

from odei_api.security.auth import Principal
from odei_api.services.audit_store import MongoAuditEventStore
from odei_api.services.governed_tool_registry import ToolApproval
from odei_api.services import nexus_tool_approvals as approvals


@pytest.mark.asyncio
async def test_approval_consumption_rolls_back_audit_failure_and_allows_one_concurrent_winner(monkeypatch):
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_approval_test_{uuid4().hex}"
    database = client[database_name]
    collection = database["nexus_tool_approvals"]
    audit_collection = database["audit_events"]
    audit_store = MongoAuditEventStore(audit_collection)
    principal = Principal(
        subject="integration-user",
        issuer="https://identity.example.test/",
    )
    arguments = {"path": "src/main.py"}
    tool_name = "workspace.read_file"
    approval_id = uuid4().hex
    digest = approvals._digest(tool_name, arguments)
    now = datetime.now(timezone.utc)
    scope = {
        "organization_id": "org-integration",
        "project_id": "project-integration",
        "owner_issuer": principal.issuer,
        "owner_subject": principal.subject,
    }
    approval = ToolApproval(
        organization_id=scope["organization_id"],
        project_id=scope["project_id"],
        actor_issuer=principal.issuer,
        actor_subject=principal.subject,
        tool_name=tool_name,
        arguments_sha256=digest,
        expires_at=(now + timedelta(minutes=5)).timestamp(),
        approval_id=approval_id,
    )
    row = {
        **scope,
        "approval_id": approval_id,
        "tool_name": tool_name,
        "tool_description": "Read a file",
        "arguments_encrypted": {"ciphertext": "integration-placeholder"},
        "arguments_sha256": digest,
        "status": "approved",
        "decision_audited": True,
        "version": 2,
        "created_at": now,
        "expires_at": now + timedelta(minutes=5),
    }

    class FailingAudit:
        async def append(self, **_event):
            raise RuntimeError("simulated audit outage")

    monkeypatch.setattr(
        approvals, "_arguments",
        lambda _row, _principal: dict(arguments),
    )
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await audit_store.initialize()
        await collection.insert_one(row)

        with pytest.raises(HTTPException) as failed:
            await approvals.consume_approved_tool_action(
                collection, FailingAudit(),
                organization_id=scope["organization_id"],
                project_id=scope["project_id"],
                principal=principal,
                approval=approval,
            )
        assert failed.value.status_code == 503
        persisted = await collection.find_one({"approval_id": approval_id})
        assert persisted["status"] == "approved"
        assert await audit_collection.count_documents({}) == 0

        outcomes = await asyncio.gather(
            *[
                approvals.consume_approved_tool_action(
                    collection, audit_store,
                    organization_id=scope["organization_id"],
                    project_id=scope["project_id"],
                    principal=principal,
                    approval=approval,
                )
                for _ in range(2)
            ],
            return_exceptions=True,
        )
        assert sum(outcome is True for outcome in outcomes) == 1
        assert all(
            outcome is False or outcome is True or isinstance(outcome, HTTPException)
            for outcome in outcomes
        )
        persisted = await collection.find_one({"approval_id": approval_id})
        assert persisted["status"] == "consumed"
        assert await audit_collection.count_documents({
            "action": "nexus.tool_approval.consumed",
            "target_id": approval_id,
        }) == 1
    finally:
        await client.drop_database(database_name)
        await client.close()


@pytest.mark.asyncio
async def test_approval_decision_and_audit_commit_or_rollback_together(monkeypatch):
    from types import SimpleNamespace

    from starlette.requests import Request

    from odei_api.services.nexus_tool_approvals import ToolApprovalDecision, decide_tool_approval
    from odei_api.main import app

    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_approval_decision_test_{uuid4().hex}"
    database = client[database_name]
    collection = database["nexus_tool_approvals"]
    audit_collection = database["audit_events"]
    audit_store = MongoAuditEventStore(audit_collection)
    principal = Principal(subject="decision-user", issuer="https://identity.example.test/")
    approval_id = uuid4().hex
    now = datetime.now(timezone.utc)
    arguments = {"path": "src/main.py"}
    row = {
        "organization_id": "org-integration",
        "project_id": "project-integration",
        "owner_issuer": principal.issuer,
        "owner_subject": principal.subject,
        "approval_id": approval_id,
        "tool_name": "workspace.read_file",
        "tool_description": "Read a file",
        "arguments_encrypted": {"ciphertext": "integration-placeholder"},
        "arguments_sha256": approvals._digest("workspace.read_file", arguments),
        "status": "pending",
        "decision_audited": False,
        "version": 1,
        "created_at": now,
        "expires_at": now + timedelta(minutes=5),
    }

    class FailingAudit:
        async def append(self, **_event):
            raise RuntimeError("simulated decision audit outage")

    previous_mongo_client = getattr(app.state, "mongo_client", None)
    app.state.mongo_client = client
    fake_app = SimpleNamespace(state=SimpleNamespace(mongo_client=client))
    request = Request({"type": "http", "app": fake_app})

    async def fake_context(*_args, **_kwargs):
        return collection, current_audit

    current_audit = FailingAudit()
    monkeypatch.setattr(approvals, "_context", fake_context)
    monkeypatch.setattr(approvals, "_arguments", lambda _row, _principal: dict(arguments))
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await audit_store.initialize()
        await collection.insert_one(row)

        with pytest.raises(HTTPException) as failed:
            await decide_tool_approval(
                ToolApprovalDecision(expected_version=1, decision="approve"),
                request, approval_id, "org-integration", "project-integration", principal,
            )
        assert failed.value.status_code == 503
        persisted = await collection.find_one({"approval_id": approval_id})
        assert persisted["status"] == "pending"
        assert persisted["decision_audited"] is False
        assert await audit_collection.count_documents({}) == 0

        current_audit = audit_store
        decided = await decide_tool_approval(
            ToolApprovalDecision(expected_version=1, decision="approve"),
            request, approval_id, "org-integration", "project-integration", principal,
        )
        assert decided["status"] == "approved"
        assert decided["version"] == 2
        assert decided["decision_audited"] is True
        assert await audit_collection.count_documents({
            "action": "nexus.tool_approval.approved",
            "target_id": approval_id,
        }) == 1
    finally:
        app.state.mongo_client = previous_mongo_client
        await client.drop_database(database_name)
        await client.close()
