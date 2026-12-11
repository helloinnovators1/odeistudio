"""Authenticated, account-scoped NEXUS contribution preference storage and API.

Preferences are persisted for future ODEI contribution features. No ODEI
model-improvement collection pipeline is active in this release.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from pymongo.errors import DuplicateKeyError, PyMongoError

from odei_api.config import get_settings
from odei_api.security.auth import Principal, get_current_principal, require_organization_membership

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter()
principal_dependency = Depends(get_current_principal)
NOTICE_VERSION = "2026-12-10"
PREFERENCE_FIELDS = ("share_chats", "share_coding_sessions", "share_code_snippets")


class NexusPrivacyPreferenceConflict(RuntimeError):
    """Raised when a preference update is based on a stale version."""


class NexusPrivacyPreferenceCorrupt(RuntimeError):
    """Raised when persisted preference data violates the strict storage contract."""


class NexusPrivacyPreferenceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_version: int = Field(ge=0)
    share_chats: StrictBool
    share_coding_sessions: StrictBool
    share_code_snippets: StrictBool


class MongoNexusPrivacyPreferenceStore:
    """One versioned preference document per identity and organization."""

    def __init__(self, collection):
        self._collection = collection

    async def initialize(self) -> None:
        await self._collection.create_index(
            [("organization_id", 1), ("identity_issuer", 1), ("identity_subject", 1)],
            unique=True,
        )
        await self._collection.create_index(
            [("organization_id", 1), ("updated_at", -1)],
        )

    @staticmethod
    def _identity(organization_id: str, principal: Principal) -> dict:
        return {
            "organization_id": organization_id,
            "identity_issuer": principal.issuer,
            "identity_subject": principal.subject,
        }

    @staticmethod
    def _response(document: dict | None, organization_id: str) -> dict:
        defaults = {field: False for field in PREFERENCE_FIELDS}
        if document is None:
            return {
                "organization_id": organization_id,
                "preferences": defaults,
                "version": 0,
                "notice_version": NOTICE_VERSION,
                "updated_at": None,
                "saved": False,
                "collection_active": False,
                "collection_status": "not_implemented",
            }
        preferences = {field: document.get(field, False) for field in PREFERENCE_FIELDS}
        if any(type(value) is not bool for value in preferences.values()):
            raise NexusPrivacyPreferenceCorrupt("Stored preference values are not booleans.")
        version = document.get("version")
        if type(version) is not int or version < 1:
            raise NexusPrivacyPreferenceCorrupt("Stored preference version is invalid.")
        notice_version = document.get("notice_version")
        if not isinstance(notice_version, str) or not notice_version.strip():
            raise NexusPrivacyPreferenceCorrupt("Stored privacy notice version is invalid.")
        updated_at = document.get("updated_at")
        if not isinstance(updated_at, datetime):
            raise NexusPrivacyPreferenceCorrupt("Stored preference timestamp is invalid.")
        if updated_at.tzinfo is None or updated_at.utcoffset() is None:
            updated_at = updated_at.replace(tzinfo=timezone.utc)
        return {
            "organization_id": organization_id,
            "preferences": preferences,
            "version": version,
            "notice_version": notice_version,
            "updated_at": updated_at.isoformat(),
            "saved": True,
            "collection_active": False,
            "collection_status": "not_implemented",
        }

    async def get_for_identity(self, *, organization_id: str, principal: Principal) -> dict:
        document = await self._collection.find_one(self._identity(organization_id, principal))
        return self._response(document, organization_id)

    async def save_for_identity(
        self, *, organization_id: str, principal: Principal,
        expected_version: int, preferences: dict[str, bool],
    ) -> dict:
        if set(preferences) != set(PREFERENCE_FIELDS) or any(
            type(preferences[field]) is not bool for field in PREFERENCE_FIELDS
        ):
            raise ValueError("All three privacy preferences must be explicit booleans.")
        identity = self._identity(organization_id, principal)
        current = await self._collection.find_one(identity)
        now = datetime.now(timezone.utc)
        if current is None:
            if expected_version != 0:
                raise NexusPrivacyPreferenceConflict("Privacy preferences changed in another session.")
            document = {
                **identity,
                **preferences,
                "version": 1,
                "notice_version": NOTICE_VERSION,
                "created_at": now,
                "updated_at": now,
            }
            try:
                await self._collection.insert_one(document)
            except DuplicateKeyError as exc:
                raise NexusPrivacyPreferenceConflict(
                    "Privacy preferences changed in another session."
                ) from exc
            return self._response(document, organization_id)
        if current.get("version") != expected_version:
            raise NexusPrivacyPreferenceConflict("Privacy preferences changed in another session.")
        result = await self._collection.update_one(
            {**identity, "version": expected_version},
            {"$set": {
                **preferences,
                "notice_version": NOTICE_VERSION,
                "updated_at": now,
            }, "$inc": {"version": 1}},
        )
        if result.matched_count != 1:
            raise NexusPrivacyPreferenceConflict("Privacy preferences changed in another session.")
        updated = await self._collection.find_one(identity)
        if updated is None:
            raise RuntimeError("Saved privacy preferences could not be read back.")
        return self._response(updated, organization_id)


async def _authorize_organization(
    request: Request, organization_id: str, principal: Principal,
) -> None:
    database = getattr(request.app.state, "mongo_database", None)
    if database is None:
        raise HTTPException(status_code=503, detail={
            "code": "PRIVACY_PREFERENCE_STORE_UNAVAILABLE",
            "message": "Privacy preference storage is not configured.",
        })
    if organization_id != organization_id.strip():
        raise HTTPException(status_code=422, detail={
            "code": "INVALID_ORGANIZATION_ID", "message": "Organization identifier is invalid.",
        })
    try:
        await require_organization_membership(
            database["organization_memberships"],
            principal=principal,
            organization_id=organization_id,
        )
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "MEMBERSHIP_STORE_UNAVAILABLE",
            "message": "Organization membership storage is temporarily unavailable.",
        }) from exc


async def _audit(
    request: Request, principal: Principal, organization_id: str,
    outcome: str, metadata: dict | None = None,
) -> None:
    audit = getattr(request.app.state, "audit_event_store", None)
    if audit is None:
        raise HTTPException(status_code=503, detail={
            "code": "AUDIT_STORE_UNAVAILABLE", "message": "Privacy audit storage is not available.",
        })
    try:
        await audit.append(
            organization_id=organization_id,
            actor_issuer=principal.issuer,
            actor_subject=principal.subject,
            action="nexus.privacy_preferences.update" if outcome != "read" else "nexus.privacy_preferences.read",
            target_type="nexus_privacy_preferences",
            target_id="account",
            outcome="success" if outcome in {"success", "read"} else outcome,
            request_id=uuid4().hex,
            metadata=metadata or {},
        )
    except Exception as exc:
        logger.error("NEXUS privacy preference audit failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail={
            "code": "AUDIT_STORE_UNAVAILABLE",
            "message": "Privacy preference audit storage is temporarily unavailable.",
        }) from exc


def _store(request: Request):
    store = getattr(request.app.state, "nexus_privacy_preference_store", None)
    if store is None:
        raise HTTPException(status_code=503, detail={
            "code": "PRIVACY_PREFERENCE_STORE_UNAVAILABLE",
            "message": "Privacy preference storage is not configured.",
        })
    return store


@router.get(
    f"{settings.api_prefix}/organizations/{{organization_id}}/nexus/privacy-preferences",
    tags=["nexus", "privacy"],
)
async def get_nexus_privacy_preferences(
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    await _authorize_organization(request, organization_id, principal)
    try:
        result = await _store(request).get_for_identity(
            organization_id=organization_id, principal=principal,
        )
    except (PyMongoError, NexusPrivacyPreferenceCorrupt) as exc:
        logger.error("NEXUS privacy preference record could not be read safely: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail={
            "code": "PRIVACY_PREFERENCE_READ_FAILED",
            "message": "Privacy preferences are temporarily unavailable.",
        }) from exc
    await _audit(request, principal, organization_id, "read", {"version": result["version"]})
    return result


@router.put(
    f"{settings.api_prefix}/organizations/{{organization_id}}/nexus/privacy-preferences",
    tags=["nexus", "privacy"],
)
async def update_nexus_privacy_preferences(
    payload: NexusPrivacyPreferenceRequest,
    request: Request,
    organization_id: str = Path(min_length=1, max_length=128),
    principal: Principal = principal_dependency,
) -> dict:
    await _authorize_organization(request, organization_id, principal)
    preferences = {field: getattr(payload, field) for field in PREFERENCE_FIELDS}
    await _audit(
        request, principal, organization_id, "started",
        {"expected_version": payload.expected_version, "notice_version": NOTICE_VERSION},
    )
    try:
        result = await _store(request).save_for_identity(
            organization_id=organization_id,
            principal=principal,
            expected_version=payload.expected_version,
            preferences=preferences,
        )
    except NexusPrivacyPreferenceConflict as exc:
        await _audit(
            request, principal, organization_id, "denied",
            {"reason": "version_conflict", "expected_version": payload.expected_version},
        )
        raise HTTPException(status_code=409, detail={
            "code": "PRIVACY_PREFERENCE_CONFLICT",
            "message": "Privacy preferences changed in another session. Reload before saving.",
        }) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "PRIVACY_PREFERENCE_WRITE_FAILED",
            "message": "Privacy preferences could not be saved.",
        }) from exc
    await _audit(
        request, principal, organization_id, "success",
        {"version": result["version"], "notice_version": NOTICE_VERSION, **preferences},
    )
    return result
