"""Server-owned mapping from typed NEXUS capabilities to approved profiles."""
from __future__ import annotations

import json
import re
from typing import Any

NEXUS_CAPABILITIES = frozenset({
    "workspace.inspect",
    "tests.run",
    "build.run",
    "lint.run",
    "repository.review",
})
_PROFILE_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


class NexusToolRoutingError(ValueError):
    """A plan step cannot be routed to an approved server-owned tool profile."""


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("duplicate capability mapping key")
        value[key] = item
    return value


def parse_capability_profile_map(raw: str) -> dict[str, str]:
    if not isinstance(raw, str) or not raw.strip():
        return {}
    try:
        value = json.loads(raw, object_pairs_hook=_unique_object)
    except (json.JSONDecodeError, ValueError) as exc:
        raise ValueError("NEXUS_CAPABILITY_PROFILES_JSON must be a unique-key JSON object") from exc
    if not isinstance(value, dict) or not 1 <= len(value) <= len(NEXUS_CAPABILITIES):
        raise ValueError("NEXUS_CAPABILITY_PROFILES_JSON must map 1 to 5 capabilities")
    if any(
        capability not in NEXUS_CAPABILITIES
        or not isinstance(profile, str)
        or not _PROFILE_ID.fullmatch(profile)
        for capability, profile in value.items()
    ):
        raise ValueError("NEXUS_CAPABILITY_PROFILES_JSON contains an unsupported capability or profile")
    return dict(value)


class NexusToolRouter:
    """Resolve model-proposed capability IDs only through deployment-owned mappings."""

    def __init__(self, *, registry: Any, mappings: dict[str, str]):
        if registry is None:
            raise ValueError("approved execution profile registry is required")
        if not isinstance(mappings, dict):
            raise TypeError("capability mappings must be a dictionary")
        for capability, profile_id in mappings.items():
            if capability not in NEXUS_CAPABILITIES:
                raise ValueError("unsupported NEXUS capability")
            registry.get(profile_id)
        self._registry = registry
        self._mappings = dict(mappings)

    def resolve(self, capability_id: str) -> str:
        if capability_id not in NEXUS_CAPABILITIES:
            raise NexusToolRoutingError("plan step requested an unsupported capability")
        profile_id = self._mappings.get(capability_id)
        if profile_id is None:
            raise NexusToolRoutingError("no deployment-approved profile is mapped to this capability")
        self._registry.get(profile_id)
        return profile_id
