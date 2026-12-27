"""Fail-closed organization scoping primitives for Growth services.

Callers must obtain membership from the authenticated server-side identity
layer before constructing a scope. A browser-supplied organization identifier
is never sufficient evidence of authorization.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


class GrowthTenantScopeError(ValueError):
    """Raised when a Growth operation lacks a valid organization boundary."""


@dataclass(frozen=True, slots=True)
class GrowthOrganizationScope:
    """Immutable organization boundary derived from an active membership record."""

    organization_id: str

    def __post_init__(self) -> None:
        """Prevent callers from constructing an invalid tenant boundary directly."""
        if (
            not isinstance(self.organization_id, str)
            or not self.organization_id.strip()
            or self.organization_id != self.organization_id.strip()
            or len(self.organization_id) > 128
        ):
            raise GrowthTenantScopeError("Scope organization_id must be a non-empty canonical string")

    @classmethod
    def from_membership(cls, membership: Mapping[str, Any] | None) -> GrowthOrganizationScope:
        """Build a scope only from an active, server-resolved membership."""
        if not isinstance(membership, Mapping):
            raise GrowthTenantScopeError("An active organization membership is required")
        if membership.get("status") != "active":
            raise GrowthTenantScopeError("An active organization membership is required")
        organization_id = membership.get("organization_id")
        if (
            not isinstance(organization_id, str)
            or not organization_id.strip()
            or organization_id != organization_id.strip()
            or len(organization_id) > 128
        ):
            raise GrowthTenantScopeError("Membership organization_id is invalid")
        return cls(organization_id=organization_id)

    def mongo_filter(self, criteria: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """Conjoin tenant scope with caller criteria so it cannot be overwritten.

        Keeping the tenant predicate outside caller-controlled logical operators
        prevents an OR clause or conflicting top-level field from widening access.
        """
        if criteria is None:
            criteria = {}
        if not isinstance(criteria, Mapping):
            raise GrowthTenantScopeError("Growth query criteria must be a mapping")
        return {
            "$and": [
                {"organization_id": self.organization_id},
                dict(criteria),
            ]
        }

    def assert_organization(self, organization_id: str) -> None:
        """Reject resource references whose tenant differs from this scope."""
        if not isinstance(organization_id, str) or organization_id != self.organization_id:
            raise GrowthTenantScopeError("Resource belongs to a different organization")
