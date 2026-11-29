"""Real MongoDB integration tests for persistent patch proposal decisions."""
from __future__ import annotations

import os
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient
from pymongo.errors import PyMongoError

from odei_api.services.audit_store import MongoAuditEventStore
from odei_api.services.nexus_patch_proposals import MongoPatchProposalStore


class FailingAuditStore:
    async def append(self, **_event):
        raise PyMongoError("audit write failed")


@pytest.mark.asyncio
async def test_patch_proposal_store_persists_owner_decisions_with_optimistic_versions():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("MONGODB_TEST_URI is not configured")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5_000)
    database_name = f"odei_patch_proposal_test_{uuid4().hex}"
    database = client[database_name]
    await database["projects"].insert_one({
        "organization_id": "org-integration",
        "project_id": "project-integration",
        "status": "active",
    })
    store = MongoPatchProposalStore(
        database["nexus_patch_proposals"], client, database["projects"],
    )
    try:
        topology = await client.admin.command("hello")
        assert topology.get("setName") or topology.get("msg") == "isdbgrid"
        await store.initialize()
        audit_store = MongoAuditEventStore(database["audit_events"])
        audit_store = MongoAuditEventStore(database["audit_events"])
        failed_proposal_id = uuid4().hex
        with pytest.raises(PyMongoError, match="audit write failed"):
            await store.create(
                organization_id="org-integration",
                project_id="project-integration",
                owner_issuer="https://identity.example.test/",
                owner_subject="proposal-author",
                title="Must roll back",
                proposal_id=failed_proposal_id,
                files=[],
                audit_store=FailingAuditStore(),
                audit_event={
                    "organization_id": "org-integration",
                    "actor_issuer": "https://identity.example.test/",
                    "actor_subject": "proposal-author",
                    "action": "nexus.patch_proposal.create",
                    "target_type": "nexus_patch_proposal",
                    "target_id": failed_proposal_id,
                    "outcome": "success",
                    "request_id": uuid4().hex,
                },
            )
        assert await database["nexus_patch_proposals"].count_documents({
            "proposal_id": failed_proposal_id,
        }) == 0
        proposal_id = uuid4().hex
        created = await store.create(
            organization_id="org-integration",
            project_id="project-integration",
            owner_issuer="https://identity.example.test/",
            owner_subject="proposal-author",
            title="Integration proposal",
            proposal_id=proposal_id,
            files=[{
                "path": "main.py",
                "operation": "update",
                "base_sha256": "a" * 64,
                "result_sha256": "b" * 64,
                "content": "print('approved')\n",
                "unified_diff": "-print('old')\n+print('approved')\n",
            }],
            audit_store=audit_store,
            audit_event={
                "organization_id": "org-integration",
                "actor_issuer": "https://identity.example.test/",
                "actor_subject": "proposal-author",
                "action": "nexus.patch_proposal.create",
                "target_type": "nexus_patch_proposal",
                "target_id": proposal_id,
                "outcome": "success",
                "request_id": uuid4().hex,
                "metadata": {"project_id": "project-integration", "file_count": 1, "version": 0},
            },
        )
        assert await database["audit_events"].count_documents({
            "action": "nexus.patch_proposal.create",
            "target_id": proposal_id,
            "outcome": "success",
        }) == 1
        assert created["status"] == "pending"
        assert created["version"] == 0
        loaded = await store.get(
            organization_id="org-integration",
            project_id="project-integration",
            proposal_id=created["proposal_id"],
        )
        assert loaded is not None
        assert loaded["files"][0]["content"] == "print('approved')\n"
        listed = await store.list_for_project(
            organization_id="org-integration",
            project_id="project-integration",
            owner_issuer="https://identity.example.test/",
            owner_subject="proposal-author",
        )
        assert len(listed) == 1

        with pytest.raises(PyMongoError, match="audit write failed"):
            await store.decide(
                organization_id="org-integration",
                project_id="project-integration",
                proposal_id=proposal_id,
                expected_version=0,
                decision="approved",
                actor_issuer="https://identity.example.test/",
                actor_subject="project-owner",
                audit_store=FailingAuditStore(),
                audit_event={
                    "organization_id": "org-integration",
                    "actor_issuer": "https://identity.example.test/",
                    "actor_subject": "project-owner",
                    "action": "nexus.patch_proposal.decision",
                    "target_type": "nexus_patch_proposal",
                    "target_id": proposal_id,
                    "outcome": "success",
                    "request_id": uuid4().hex,
                },
            )
        still_pending = await store.get(
            organization_id="org-integration",
            project_id="project-integration",
            proposal_id=proposal_id,
        )
        assert still_pending["status"] == "pending"
        assert still_pending["version"] == 0

        approved = await store.decide(
            organization_id="org-integration",
            project_id="project-integration",
            proposal_id=created["proposal_id"],
            expected_version=0,
            decision="approved",
            actor_issuer="https://identity.example.test/",
            actor_subject="project-owner",
            audit_store=audit_store,
            audit_event={
                "organization_id": "org-integration",
                "actor_issuer": "https://identity.example.test/",
                "actor_subject": "project-owner",
                "action": "nexus.patch_proposal.decision",
                "target_type": "nexus_patch_proposal",
                "target_id": proposal_id,
                "outcome": "success",
                "request_id": uuid4().hex,
                "metadata": {"project_id": "project-integration", "decision": "approved"},
            },
        )
        assert approved is not None
        assert approved["status"] == "approved"
        assert approved["version"] == 1
        assert await database["audit_events"].count_documents({
            "action": "nexus.patch_proposal.decision",
            "target_id": proposal_id,
            "outcome": "success",
            "metadata.version": 1,
            "metadata.file_count": 1,
        }) == 1
        assert await store.decide(
            organization_id="org-integration",
            project_id="project-integration",
            proposal_id=created["proposal_id"],
            expected_version=0,
            decision="rejected",
            actor_issuer="https://identity.example.test/",
            actor_subject="project-owner",
        ) is None
    finally:
        await client.drop_database(database_name)
        await client.close()
