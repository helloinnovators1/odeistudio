"""Fail-closed project authorization using server-owned project records."""
from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

from fastapi import HTTPException


def _canonical_resource_id(value: Any, *, name: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or len(value) > 128
    ):
        raise ValueError(f"{name} must be a non-empty canonical string")
    return value


def _canonical_identity(issuer: Any, subject: Any) -> tuple[str, str]:
    if (
        not isinstance(issuer, str)
        or not issuer
        or issuer != issuer.strip()
        or not isinstance(subject, str)
        or not subject
        or subject != subject.strip()
        or len(subject) > 256
    ):
        raise ValueError("identity issuer and subject must be canonical strings")
    try:
        parsed = urlsplit(issuer)
        valid_issuer = (
            parsed.scheme == "https"
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
            and parsed.query == ""
            and parsed.fragment == ""
        )
        # Accessing .port validates malformed port syntax as well.
        _ = parsed.port
    except ValueError:
        valid_issuer = False
    if not valid_issuer:
        raise ValueError("identity issuer must be a canonical HTTPS URL")
    return issuer, subject


async def require_project_access(
    projects: Any,
    project_memberships: Any,
    *,
    organization_id: str,
    project_id: str,
    identity_issuer: str,
    identity_subject: str,
) -> dict[str, Any]:
    """Return an active project only for its owner or an active project member."""
    organization_id = _canonical_resource_id(organization_id, name="organization_id")
    project_id = _canonical_resource_id(project_id, name="project_id")
    identity_issuer, identity_subject = _canonical_identity(
        identity_issuer, identity_subject
    )

    project = await projects.find_one({
        "organization_id": organization_id,
        "project_id": project_id,
        "status": "active",
    })
    if project is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROJECT_NOT_FOUND", "message": "Project was not found."},
        )
    is_owner = (
        project.get("owner_issuer") == identity_issuer
        and project.get("owner_subject") == identity_subject
    )
    if is_owner:
        return project
    membership = await project_memberships.find_one({
        "organization_id": organization_id,
        "project_id": project_id,
        "identity_issuer": identity_issuer,
        "identity_subject": identity_subject,
        "status": "active",
    })
    if membership is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROJECT_NOT_FOUND", "message": "Project was not found."},
        )
    return project
