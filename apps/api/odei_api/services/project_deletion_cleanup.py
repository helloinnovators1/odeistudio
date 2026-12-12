"""Bounded tenant-scoped cleanup adapters for project deletion."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from odei_api.services.project_lifecycle import fence_project_write


class MongoProjectDeletionCleanupStore:
    """Remove project memberships and repository bindings after the tombstone."""

    def __init__(self, database: Any, client: Any, audit_store: Any):
        if audit_store is None:
            raise ValueError("project deletion cleanup requires an audit store")
        self._database = database
        self._projects = database["projects"]
        self._memberships = database["project_memberships"]
        self._bindings = database["nexus_repository_bindings"]
        self._client = client
        self._audit = audit_store

    async def _delete_batch(
        self, collection: Any, *, organization_id: str, project_id: str,
        action: str, limit: int,
    ) -> dict[str, int | bool]:
        if (
            not isinstance(organization_id, str) or not organization_id
            or organization_id != organization_id.strip() or len(organization_id) > 128
            or not isinstance(project_id, str) or not project_id
            or project_id != project_id.strip() or len(project_id) > 128
            or isinstance(limit, bool) or not isinstance(limit, int)
            or not 1 <= limit <= 500
        ):
            raise ValueError("project metadata cleanup arguments are invalid")
        deleted = 0
        async with self._client.start_session() as session, await session.start_transaction():
            project = await self._projects.find_one(
                {
                    "organization_id": organization_id,
                    "project_id": project_id,
                    "status": "deleting",
                },
                session=session,
            )
            if project is None or project.get("status") != "deleting":
                raise RuntimeError("project metadata cleanup requires a committed tombstone")
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session, allow_deleting=True,
            )
            query = {"organization_id": organization_id, "project_id": project_id}
            rows = await collection.find(
                query, {"_id": 1}, session=session,
            ).sort("_id", 1).limit(limit).to_list(length=limit)
            ids = [row["_id"] for row in rows]
            if ids:
                result = await collection.delete_many(
                    {**query, "_id": {"$in": ids}}, session=session,
                )
                deleted = result.deleted_count
            remaining = await collection.count_documents(query, session=session)
            if deleted:
                await self._audit.append(
                    organization_id=organization_id,
                    actor_issuer="https://odei-studio.internal",
                    actor_subject="project-deletion-worker",
                    action=action,
                    target_type="project", target_id=project_id,
                    outcome="success", request_id=uuid4().hex,
                    metadata={"deleted": deleted, "remaining": remaining, "limit": limit},
                    session=session,
                )
        return {"deleted": deleted, "remaining": remaining, "complete": remaining == 0}

    async def reconcile_project_resources(
        self, *, organization_id: str, project_id: str,
    ) -> dict[str, Any]:
        """Inventory project-owned Mongo/GridFS resources without deleting them.

        The result is a point-in-time reconciliation receipt. Global orphan
        GridFS chunks are included as blockers because they cannot safely be
        attributed to a tenant after their file metadata has disappeared.
        """
        if (
            not isinstance(organization_id, str) or not organization_id
            or organization_id != organization_id.strip() or len(organization_id) > 128
            or not isinstance(project_id, str) or not project_id
            or project_id != project_id.strip() or len(project_id) > 128
        ):
            raise ValueError("project resource reconciliation scope is invalid")
        now = datetime.now(timezone.utc)
        async with self._client.start_session() as session, await session.start_transaction():
            project = await self._projects.find_one(
                {
                    "organization_id": organization_id,
                    "project_id": project_id,
                    "status": "deleting",
                },
                session=session,
            )
            if project is None or project.get("status") != "deleting":
                raise RuntimeError("project reconciliation requires a committed tombstone")
            await fence_project_write(
                self._projects, organization_id=organization_id,
                project_id=project_id, session=session, allow_deleting=True,
            )
            collection_names = set(await self._database.list_collection_names())
            excluded = {
                "projects", "project_deletion_jobs", "audit_events",
                "workspace_snapshot_upload_intents",
                "execution_artifact_upload_intents",
            }
            resource_counts: dict[str, int] = {}
            for name in sorted(collection_names):
                if (
                    name in excluded or name.startswith("system.")
                    or name.endswith(".chunks")
                ):
                    continue
                collection = self._database[name]
                if name.endswith(".files"):
                    query = {
                        "metadata.organization_id": organization_id,
                        "metadata.project_id": project_id,
                    }
                elif name in {
                    "workspace_snapshot_upload_intents",
                    "execution_artifact_upload_intents",
                }:
                    query = {
                        "organization_id": organization_id,
                        "project_id": project_id,
                        "state": {"$in": ["pending", "reconciling", "quarantined"]},
                    }
                else:
                    query = {
                        "organization_id": organization_id,
                        "project_id": project_id,
                    }
                count = await collection.count_documents(query, session=session)
                if count:
                    resource_counts[name] = count

            upload_intent_counts = {}
            for name in (
                "workspace_snapshot_upload_intents",
                "execution_artifact_upload_intents",
            ):
                if name in collection_names:
                    count = await self._database[name].count_documents(
                        {
                            "organization_id": organization_id,
                            "project_id": project_id,
                            "state": {"$in": ["pending", "reconciling", "quarantined"]},
                        },
                        session=session,
                    )
                    if count:
                        upload_intent_counts[name] = count

            orphan_chunk_counts: dict[str, int] = {}
            for chunks_name, files_name in (
                ("workspace_snapshot_blobs.chunks", "workspace_snapshot_blobs.files"),
                ("execution_stdout.chunks", "execution_stdout.files"),
                ("execution_stderr.chunks", "execution_stderr.files"),
            ):
                if chunks_name not in collection_names or files_name not in collection_names:
                    continue
                cursor = self._database[chunks_name].aggregate(
                    [
                        {
                            "$lookup": {
                                "from": files_name,
                                "localField": "files_id",
                                "foreignField": "_id",
                                "as": "gridfs_file",
                            },
                        },
                        {"$match": {"gridfs_file.0": {"$exists": False}}},
                        {"$count": "orphan_count"},
                    ],
                    session=session,
                )
                rows = await cursor.to_list(length=1)
                orphan_count = rows[0]["orphan_count"] if rows else 0
                if orphan_count:
                    orphan_chunk_counts[chunks_name] = orphan_count

            remaining_resources = (
                sum(resource_counts.values())
                + sum(upload_intent_counts.values())
                + sum(orphan_chunk_counts.values())
            )
            receipt = {
                "organization_id": organization_id,
                "project_id": project_id,
                "checked_at": now,
                "resource_counts": resource_counts,
                "active_upload_intent_counts": upload_intent_counts,
                "global_orphan_chunk_counts": orphan_chunk_counts,
                "remaining_resources": remaining_resources,
                "complete": remaining_resources == 0,
            }
            await self._audit.append(
                organization_id=organization_id,
                actor_issuer="https://odei-studio.internal",
                actor_subject="project-deletion-worker",
                action="project.deletion.resource_reconciliation",
                target_type="project", target_id=project_id,
                outcome="success", request_id=uuid4().hex,
                metadata={
                    "resource_counts": resource_counts,
                    "active_upload_intent_counts": upload_intent_counts,
                    "global_orphan_chunk_counts": orphan_chunk_counts,
                    "remaining_resources": remaining_resources,
                    "complete": remaining_resources == 0,
                },
                session=session,
            )
        return receipt

    async def delete_project_memberships(
        self, *, organization_id: str, project_id: str, limit: int = 100,
    ) -> dict[str, int | bool]:
        """Remove a bounded batch of memberships after project write fencing."""
        return await self._delete_batch(
            self._memberships, organization_id=organization_id,
            project_id=project_id, action="project.deletion.membership_purge_batch",
            limit=limit,
        )

    async def delete_repository_binding(
        self, *, organization_id: str, project_id: str, limit: int = 100,
    ) -> dict[str, int | bool]:
        """Remove a bounded batch of repository bindings after project write fencing."""
        return await self._delete_batch(
            self._bindings, organization_id=organization_id,
            project_id=project_id, action="project.deletion.repository_binding_purge_batch",
            limit=limit,
        )
