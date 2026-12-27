import pytest
from fastapi import HTTPException

from odei_api.services.project_access import require_project_access


class Collection:
    def __init__(self, document):
        self.document = document
        self.query = None

    async def find_one(self, query):
        self.query = query
        return self.document


@pytest.mark.asyncio
async def test_project_owner_is_authorized_without_membership_record():
    project = {
        "organization_id": "org-1", "project_id": "project-1", "status": "active",
        "owner_issuer": "https://identity.example/", "owner_subject": "user-1",
    }
    result = await require_project_access(
        Collection(project), Collection(None), organization_id="org-1",
        project_id="project-1", identity_issuer="https://identity.example/",
        identity_subject="user-1",
    )
    assert result is project


@pytest.mark.asyncio
async def test_active_project_member_is_authorized():
    project = {
        "organization_id": "org-1", "project_id": "project-1", "status": "active",
        "owner_issuer": "https://identity.example/", "owner_subject": "owner",
    }
    memberships = Collection({"status": "active"})
    await require_project_access(
        Collection(project), memberships, organization_id="org-1",
        project_id="project-1", identity_issuer="https://identity.example/",
        identity_subject="member",
    )
    assert memberships.query == {
        "organization_id": "org-1", "project_id": "project-1",
        "identity_issuer": "https://identity.example/", "identity_subject": "member",
        "status": "active",
    }


@pytest.mark.asyncio
async def test_unauthorized_project_is_hidden():
    project = {
        "organization_id": "org-1", "project_id": "project-1", "status": "active",
        "owner_issuer": "https://identity.example/", "owner_subject": "owner",
    }
    with pytest.raises(HTTPException) as error:
        await require_project_access(
            Collection(project), Collection(None), organization_id="org-1",
            project_id="project-1", identity_issuer="https://identity.example/",
            identity_subject="intruder",
        )
    assert error.value.status_code == 404
    assert error.value.detail["code"] == "PROJECT_NOT_FOUND"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("organization_id", " org-1"),
        ("organization_id", "org-1 "),
        ("organization_id", ""),
        ("organization_id", None),
        ("organization_id", "x" * 129),
        ("project_id", " project-1"),
        ("project_id", "project-1 "),
        ("project_id", ""),
        ("project_id", None),
        ("project_id", "x" * 129),
        ("identity_issuer", " http://identity.example/"),
        ("identity_issuer", "https://identity.example/?tenant=other"),
        ("identity_issuer", "https://user:pass@identity.example/"),
        ("identity_issuer", "https://identity.example/#fragment"),
        ("identity_issuer", "https://identity.example?"),
        ("identity_issuer", "https://identity.example#"),
        ("identity_issuer", "https://identity.example\\\\attacker.example"),
        ("identity_issuer", "https://identity%2eexample/"),
        ("identity_issuer", "https://bad host.example/"),
        ("identity_issuer", "https://identity.example\\n.evil/"),
        ("identity_issuer", None),
        ("identity_subject", " user-1"),
        ("identity_subject", "user-1 "),
        ("identity_subject", ""),
        ("identity_subject", None),
        ("identity_subject", "x" * 257),
    ],
)
async def test_noncanonical_project_scope_is_rejected_before_database_lookup(field, value):
    params = {
        "organization_id": "org-1",
        "project_id": "project-1",
        "identity_issuer": "https://identity.example/",
        "identity_subject": "user-1",
    }
    params[field] = value
    projects = Collection(None)
    memberships = Collection(None)
    with pytest.raises(ValueError):
        await require_project_access(projects, memberships, **params)
    assert projects.query is None
    assert memberships.query is None


@pytest.mark.asyncio
async def test_project_query_is_tenant_and_active_status_scoped():
    projects = Collection(None)
    with pytest.raises(HTTPException):
        await require_project_access(
            projects, Collection(None), organization_id="org-1", project_id="project-1",
            identity_issuer="https://identity.example/", identity_subject="user",
        )
    assert projects.query == {
        "organization_id": "org-1", "project_id": "project-1", "status": "active",
    }
