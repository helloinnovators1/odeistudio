"""Safe MongoDB index migrations required by API startup."""
from __future__ import annotations

from typing import Any

from pymongo import ASCENDING


async def ensure_unique_project_identity_index(collection: Any) -> None:
    """Ensure organization/project identity is unique without hiding duplicates.

    Older deployments may have created the same compound index without the
    unique option. MongoDB cannot alter an index in place, so inspect existing
    data first, then replace only the conflicting non-unique index.
    """
    keys = [("organization_id", ASCENDING), ("project_id", ASCENDING)]
    indexes = await collection.index_information()

    for name, specification in indexes.items():
        if list(specification.get("key", ())) != keys:
            continue
        if specification.get("unique") is True:
            return

        cursor = await collection.aggregate([
            {
                "$group": {
                    "_id": {
                        "organization_id": "$organization_id",
                        "project_id": "$project_id",
                    },
                    "count": {"$sum": 1},
                }
            },
            {"$match": {"count": {"$gt": 1}}},
            {"$limit": 1},
        ])
        duplicates = await cursor.to_list(length=1)
        if duplicates:
            raise RuntimeError(
                "Cannot enforce unique organization/project identity: "
                "duplicate project records must be reconciled first."
            )

        await collection.drop_index(name)
        break

    await collection.create_index(keys, unique=True)
