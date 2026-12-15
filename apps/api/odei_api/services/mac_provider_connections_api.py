"""Authenticated MAC provider-connection onboarding and lifecycle API."""
from __future__ import annotations

import logging
import re
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, SecretStr, StrictStr
from pymongo.errors import DuplicateKeyError

from odei_api.config import get_settings
from odei_api.security.auth import (
    Principal,
    get_current_principal,
    require_organization_membership,
)
from odei_api.security.mac_rbac import require_mac_permission, resolve_mac_access
from odei_api.services.mac_provider_adapters import VercelProviderAdapter
from odei_api.services.mac_provider_connections import (
    ProviderConnectionError,
    ProviderConnectionNotFound,
    owner_fingerprint,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/mac/provider-connections", tags=["mac"])
principal_dependency = Depends(get_current_principal)
_ENVIRONMENTS = {"development", "staging", "production"}


class VercelConnectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    organization_id: StrictStr = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
    credential: SecretStr = Field(min_length=1, max_length=16_384)
    project_id: StrictStr = Field(min_length=8, max_length=128)


class VercelDiscoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    organization_id: StrictStr = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
    credential: SecretStr = Field(min_length=1, max_length=16_384)


class CredentialRotationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    credential: SecretStr = Field(min_length=1, max_length=16_384)


def _owner_id(principal: Principal) -> str:
    return owner_fingerprint(principal.issuer, principal.subject)


async def _authorize_organization(request: Request, principal: Principal, organization_id: str):
    if not isinstance(organization_id, str) or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", organization_id,
    ):
        raise HTTPException(status_code=422, detail={"code": "INVALID_ORGANIZATION_ID"})
    database = getattr(request.app.state, "mongo_database", None)
    if database is None:
        raise HTTPException(status_code=503, detail={"code": "ORGANIZATION_MEMBERSHIP_UNAVAILABLE"})
    try:
        await require_organization_membership(
            database["organization_memberships"], principal=principal,
            organization_id=organization_id,
        )
    except HTTPException as exc:
        if exc.status_code == 403:
            audit = getattr(request.app.state, "audit_event_store", None)
            if audit is None:
                raise HTTPException(status_code=503, detail={"code": "AUDIT_STORE_UNAVAILABLE"}) from exc
            await _audit(
                audit, principal, organization_id, "mac.provider_connection.organization_access",
                "organization", "denied", {"reason": "active_membership_required"},
            )
        raise


async def _audit(audit: Any, principal: Principal, organization_id: str,
                 action: str, connection_id: str, outcome: str, metadata: dict[str, Any] | None = None):
    await audit.append(
        organization_id=organization_id, actor_issuer=principal.issuer,
        actor_subject=principal.subject, action=action,
        target_type="mac_provider_connection", target_id=connection_id,
        outcome=outcome, request_id=uuid4().hex, metadata=metadata or {},
    )


async def _probe_vercel(credential: str, project_id: str) -> dict[str, Any]:
    adapter = VercelProviderAdapter()
    identity = await adapter.inspect_account(credential)
    project = next((item for item in identity["projects"] if item["id"] == project_id), None)
    if project is None:
        raise HTTPException(status_code=422, detail={
            "code": "VERCEL_PROJECT_NOT_ACCESSIBLE",
            "message": "The authenticated Vercel account cannot see the selected project.",
        })
    return {**identity, "selected_project": project}


@router.get("/{environment}")
async def list_provider_connections(environment: str, organization_id: str,
                                    request: Request, principal: Principal = principal_dependency):
    if environment not in _ENVIRONMENTS:
        raise HTTPException(status_code=404, detail={"code": "MAC_ENVIRONMENT_NOT_FOUND"})
    store, audit = await _context_without_org(request, principal, environment)
    await _authorize_organization(request, principal, organization_id)
    records = await store.list_owned(
        organization_id=organization_id, owner_id=_owner_id(principal), environment=environment,
    )
    await _audit(audit, principal, organization_id, "mac.provider_connection.list", "collection", "success",
                 {"count": len(records)})
    return {"connections": records}


async def _context_without_org(request: Request, principal: Principal, environment: str):
    if environment not in _ENVIRONMENTS:
        raise HTTPException(status_code=404, detail={"code": "MAC_ENVIRONMENT_NOT_FOUND"})
    settings = get_settings()
    if not settings.mac_platform_operators_json.strip():
        raise HTTPException(status_code=503, detail={"code": "MAC_OPERATOR_REGISTRY_NOT_CONFIGURED"})
    try:
        access = resolve_mac_access(settings.mac_platform_operators_json,
                                    issuer=principal.issuer, subject=principal.subject)
        require_mac_permission(access, "mac:providers:manage")
    except HTTPException as exc:
        if exc.status_code == 403:
            audit_store = getattr(request.app.state, "audit_event_store", None)
            if audit_store is None:
                raise HTTPException(status_code=503, detail={"code": "AUDIT_STORE_UNAVAILABLE"}) from exc
            await audit_store.append(
                organization_id="platform", actor_issuer=principal.issuer,
                actor_subject=principal.subject, action="mac.provider_connection.authorization",
                target_type="mac_provider_connection", target_id=environment,
                outcome="denied", request_id=uuid4().hex,
                metadata={"required_permission": "mac:providers:manage"},
            )
        raise
    except ValueError as exc:
        raise HTTPException(status_code=503, detail={"code": "MAC_OPERATOR_REGISTRY_INVALID"}) from exc
    store = getattr(request.app.state, "mac_provider_connection_store", None)
    audit = getattr(request.app.state, "audit_event_store", None)
    database = getattr(request.app.state, "mongo_database", None)
    if store is None or audit is None or database is None:
        raise HTTPException(status_code=503, detail={
            "code": "MAC_PROVIDER_CONNECTIONS_UNAVAILABLE",
            "message": "Provider connections require MongoDB, audit storage and the server encryption key.",
        })
    return store, audit


@router.post("/{environment}/vercel/discover")
async def discover_vercel_projects(
    environment: str, payload: VercelDiscoveryRequest, request: Request,
    principal: Principal = principal_dependency,
):
    _, audit = await _context_without_org(request, principal, environment)
    await _authorize_organization(request, principal, payload.organization_id)
    try:
        inventory = await VercelProviderAdapter().inspect_account(
            payload.credential.get_secret_value(),
        )
    except Exception as exc:
        logger.warning("MAC Vercel discovery failed (%s)", type(exc).__name__)
        await _audit(audit, principal, payload.organization_id,
                     "mac.provider_connection.discover", "vercel", "failure",
                     {"error_type": type(exc).__name__})
        raise HTTPException(status_code=502, detail={
            "code": "VERCEL_DISCOVERY_FAILED",
            "message": "Vercel account authentication or project discovery failed.",
        }) from exc
    await _audit(audit, principal, payload.organization_id,
                 "mac.provider_connection.discover", inventory["account_id"], "success",
                 {"provider": "vercel", "project_count": len(inventory["projects"])})
    return {
        "account": {"id": inventory["account_id"], "username": inventory["username"]},
        "projects": inventory["projects"],
        "project_inventory_truncated": inventory["project_inventory_truncated"],
        "deployment_permission_verified": False,
    }


@router.post("/{environment}/vercel", status_code=201)
async def connect_vercel(environment: str, payload: VercelConnectionRequest,
                         request: Request, principal: Principal = principal_dependency):
    store, audit = await _context_without_org(request, principal, environment)
    await _authorize_organization(request, principal, payload.organization_id)
    credential = payload.credential.get_secret_value()
    try:
        probe = await _probe_vercel(credential, payload.project_id)
        record = await store.create(
            organization_id=payload.organization_id, owner_id=_owner_id(principal),
            environment=environment, provider="vercel", account_id=probe["account_id"],
            account_username=probe.get("username"), resource_id=probe["selected_project"]["id"],
            resource_name=probe["selected_project"]["name"], credential=credential,
            capabilities=["account_identity", "project_inventory", "project_read"],
        )
    except HTTPException:
        await _audit(audit, principal, payload.organization_id, "mac.provider_connection.create",
                     "project:" + payload.project_id, "failure", {"reason": "provider_access_not_verified"})
        raise
    except DuplicateKeyError as exc:
        await _audit(audit, principal, payload.organization_id, "mac.provider_connection.create",
                     "project:" + payload.project_id, "conflict", {"provider": "vercel"})
        raise HTTPException(status_code=409, detail={
            "code": "PROVIDER_CONNECTION_ALREADY_EXISTS",
            "message": "This provider account and project are already connected in this environment.",
        }) from exc
    except Exception as exc:
        logger.warning("MAC Vercel connection failed (%s)", type(exc).__name__)
        await _audit(audit, principal, payload.organization_id, "mac.provider_connection.create",
                     "project:" + payload.project_id, "failure",
                     {"error_type": type(exc).__name__})
        raise HTTPException(status_code=502, detail={
            "code": "VERCEL_CONNECTION_PROBE_FAILED",
            "message": "Vercel authentication or project discovery failed; no connection was saved.",
        }) from exc
    await _audit(audit, principal, payload.organization_id, "mac.provider_connection.create",
                 record["connection_id"], "success", {
                     "provider": "vercel", "account_id": record["account_id"],
                     "resource_id": record["resource_id"], "deployment_permission_verified": False,
                 })
    return {"connection": record}


@router.post("/{environment}/{connection_id}/health")
async def check_connection_health(environment: str, connection_id: str, organization_id: str,
                                  request: Request, principal: Principal = principal_dependency):
    store, audit = await _context_without_org(request, principal, environment)
    await _authorize_organization(request, principal, organization_id)
    try:
        record = await store._owned(
            connection_id, organization_id=organization_id,
            owner_id=_owner_id(principal), environment=environment,
        )
        credential = await store.get_credential(
            connection_id, organization_id=organization_id, owner_id=_owner_id(principal),
            environment=environment, provider=record["provider"],
        )
        if record["provider"] != "vercel":
            raise ProviderConnectionError("Provider health probe is not implemented")
        probe = await _probe_vercel(credential, record["resource_id"])
        result = await store.record_health(
            connection_id, organization_id=organization_id, owner_id=_owner_id(principal),
            environment=environment, healthy=probe["account_id"] == record["account_id"],
            error_code=None if probe["account_id"] == record["account_id"] else "account_identity_mismatch",
        )
    except ProviderConnectionNotFound as exc:
        await _audit(audit, principal, organization_id, "mac.provider_connection.health",
                     connection_id, "failure", {"reason": "not_found_or_not_owned"})
        raise HTTPException(status_code=404, detail={"code": "PROVIDER_CONNECTION_NOT_FOUND"}) from exc
    except Exception as exc:
        if "record" in locals():
            try:
                await store.record_health(
                    connection_id, organization_id=organization_id,
                    owner_id=_owner_id(principal), environment=environment,
                    healthy=False, error_code="provider_probe_failed",
                )
            except Exception:  # noqa: BLE001 - health reporting must not mask the original probe failure
                logger.warning("MAC provider health state update failed")
        logger.warning("MAC provider health probe failed (%s)", type(exc).__name__)
        await _audit(audit, principal, organization_id, "mac.provider_connection.health",
                     connection_id, "failure", {"error_type": type(exc).__name__})
        raise HTTPException(status_code=502, detail={"code": "PROVIDER_HEALTH_CHECK_FAILED"}) from exc
    await _audit(audit, principal, organization_id, "mac.provider_connection.health",
                 connection_id, "success", {"status": result["status"]})
    return {"connection": result}


@router.put("/{environment}/{connection_id}/credential")
async def rotate_connection_credential(environment: str, connection_id: str,
                                       payload: CredentialRotationRequest, organization_id: str,
                                       request: Request, principal: Principal = principal_dependency):
    store, audit = await _context_without_org(request, principal, environment)
    await _authorize_organization(request, principal, organization_id)
    try:
        existing = await store._owned(
            connection_id, organization_id=organization_id,
            owner_id=_owner_id(principal), environment=environment,
        )
        credential = payload.credential.get_secret_value()
        probe = await _probe_vercel(credential, existing["resource_id"])
        if probe["account_id"] != existing["account_id"]:
            raise ProviderConnectionError("Credential belongs to a different provider account")
        record = await store.rotate(
            connection_id, organization_id=organization_id, owner_id=_owner_id(principal),
            environment=environment, credential=credential,
            account_id=probe["account_id"], resource_id=probe["selected_project"]["id"],
        )
    except ProviderConnectionNotFound as exc:
        await _audit(audit, principal, organization_id, "mac.provider_connection.rotate",
                     connection_id, "failure", {"reason": "not_found_or_not_owned"})
        raise HTTPException(status_code=404, detail={"code": "PROVIDER_CONNECTION_NOT_FOUND"}) from exc
    except Exception as exc:
        logger.warning("MAC provider credential rotation failed (%s)", type(exc).__name__)
        await _audit(audit, principal, organization_id, "mac.provider_connection.rotate",
                     connection_id, "failure", {"error_type": type(exc).__name__})
        raise HTTPException(status_code=422, detail={"code": "PROVIDER_CREDENTIAL_ROTATION_FAILED"}) from exc
    await _audit(audit, principal, organization_id, "mac.provider_connection.rotate",
                 connection_id, "success", {"credential_version": record["credential_version"]})
    return {"connection": record}


@router.delete("/{environment}/{connection_id}")
async def revoke_provider_connection(environment: str, connection_id: str, organization_id: str,
                                     request: Request, principal: Principal = principal_dependency):
    store, audit = await _context_without_org(request, principal, environment)
    await _authorize_organization(request, principal, organization_id)
    try:
        record = await store.revoke(
            connection_id, organization_id=organization_id, owner_id=_owner_id(principal),
            environment=environment,
        )
    except ProviderConnectionNotFound as exc:
        await _audit(audit, principal, organization_id, "mac.provider_connection.revoke",
                     connection_id, "failure", {"reason": "not_found_or_not_owned"})
        raise HTTPException(status_code=404, detail={"code": "PROVIDER_CONNECTION_NOT_FOUND"}) from exc
    await _audit(audit, principal, organization_id, "mac.provider_connection.revoke",
                 connection_id, "success", {"status": record["status"]})
    return {"connection": record}
