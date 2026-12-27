from __future__ import annotations

import pytest

from odei_api.services.growth_tenancy import (
    GrowthOrganizationScope,
    GrowthTenantScopeError,
)


def test_scope_requires_active_server_resolved_membership():
    scope = GrowthOrganizationScope.from_membership({
        "organization_id": "org-a",
        "status": "active",
    })
    assert scope.organization_id == "org-a"


@pytest.mark.parametrize("membership", [
    None,
    {},
    {"organization_id": "org-a", "status": "pending"},
    {"organization_id": "org-a", "status": "disabled"},
    {"organization_id": "", "status": "active"},
    {"organization_id": "   ", "status": "active"},
    {"organization_id": " org-a ", "status": "active"},
    {"organization_id": 42, "status": "active"},
    {"organization_id": "o" * 129, "status": "active"},
])
def test_scope_rejects_missing_or_invalid_membership(membership):
    with pytest.raises(GrowthTenantScopeError):
        GrowthOrganizationScope.from_membership(membership)


def test_scope_conjoins_organization_with_query_criteria():
    scope = GrowthOrganizationScope.from_membership({
        "organization_id": "org-a",
        "status": "active",
    })
    query = scope.mongo_filter({"connection_id": "connection-1"})
    assert query == {
        "$and": [
            {"organization_id": "org-a"},
            {"connection_id": "connection-1"},
        ]
    }


def test_scope_cannot_be_overridden_by_conflicting_tenant_predicate():
    scope = GrowthOrganizationScope.from_membership({
        "organization_id": "org-a",
        "status": "active",
    })
    query = scope.mongo_filter({
        "$or": [
            {"organization_id": "org-b"},
            {"connection_id": "connection-1"},
        ]
    })
    assert query["$and"][0] == {"organization_id": "org-a"}
    assert query["$and"][1]["$or"][0]["organization_id"] == "org-b"


def test_scope_cannot_be_overridden_by_top_level_tenant_criteria():
    scope = GrowthOrganizationScope.from_membership({
        "organization_id": "org-a",
        "status": "active",
    })
    query = scope.mongo_filter({
        "organization_id": "org-b",
        "connection_id": "connection-1",
    })
    assert query == {
        "$and": [
            {"organization_id": "org-a"},
            {"organization_id": "org-b", "connection_id": "connection-1"},
        ]
    }


def test_scope_rejects_non_mapping_query_criteria():
    scope = GrowthOrganizationScope.from_membership({
        "organization_id": "org-a",
        "status": "active",
    })
    with pytest.raises(GrowthTenantScopeError):
        scope.mongo_filter(["organization_id", "org-b"])


def test_scope_rejects_cross_organization_resource_reference():
    scope = GrowthOrganizationScope.from_membership({
        "organization_id": "org-a",
        "status": "active",
    })
    scope.assert_organization("org-a")
    with pytest.raises(GrowthTenantScopeError):
        scope.assert_organization("org-b")
    with pytest.raises(GrowthTenantScopeError):
        scope.assert_organization(None)


@pytest.mark.parametrize("organization_id", ["", " ", " org-a ", None, 42, "o" * 129])
def test_direct_scope_construction_rejects_invalid_organization_identifier(organization_id):
    with pytest.raises(GrowthTenantScopeError):
        GrowthOrganizationScope(organization_id=organization_id)
