"""Bounded tenant-scoped cleanup adapters for project deletion."""
from __future__ import annotations

from typing import Any
from uuid import uuid4

from odei_api.services.project_lifecycle import fence_project_write


class MongoProjectDeletionCleanupStore:
    """Remove project memberships and repository bindings after the tombstone."""

    def __init__(self, database: Any, client: Any, audit_store: Any):
        if audit_store is None:
            raise ValueError("project deletion cleanup requires an audit store")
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
