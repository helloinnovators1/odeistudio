"""Authenticated MAC credentialless deployment-readiness API."""
from __future__ import annotations

import logging
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StrictStr
import hashlib

from odei_api.config import get_settings
from odei_api.security.auth import Principal, get_current_principal
from odei_api.security.mac_rbac import require_mac_permission, resolve_mac_access
from odei_api.services.mac_readiness_engine import build_offline_readiness_report, provider_catalogue
from odei_api.services.mac_provider_connections import (
    MacProviderConnectionConflict, MacProviderConnectionError,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/mac/deployment-readiness", tags=["mac"])
principal_dependency = Depends(get_current_principal)


class OfflinePreflightRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    environment: StrictStr = Field(min_length=2, max_length=32)
    service: StrictStr = Field(min_length=3, max_length=16)
    provider: StrictStr = Field(min_length=2, max_length=64)
    source_commit: StrictStr = Field(min_length=7, max_length=40)


@router.post("/preflight")
async def offline_deployment_preflight(
    payload: OfflinePreflightRequest,
    request: Request,
    principal: Principal = principal_dependency,
):
    """Return a conservative deployment plan without contacting providers."""
    settings = get_settings()
    if not settings.mac_platform_operators_json.strip():
        raise HTTPException(status_code=503, detail={
            "code": "MAC_OPERATOR_REGISTRY_NOT_CONFIGURED",
            "message": "Platform operator assignments are not configured.",
        })
    audit = getattr(request.app.state, "audit_event_store", None)
    if audit is None:
        raise HTTPException(status_code=503, detail={
            "code": "MAC_AUDIT_UNAVAILABLE",
            "message": "MAC readiness checks require durable audit storage.",
        })
    try:
        access = resolve_mac_access(
            settings.mac_platform_operators_json,
            issuer=principal.issuer,
            subject=principal.subject,
        )
        require_mac_permission(access, "mac:read")
    except HTTPException as exc:
        if exc.status_code == 403:
            try:
                await audit.append(
                    organization_id="platform",
                    actor_issuer=principal.issuer,
                    actor_subject=principal.subject,
                    action="mac.deployment_readiness.preflight",
                    target_type="deployment_target",
                    target_id=f"{payload.environment}:{payload.service}",
                    outcome="denied",
                    request_id=uuid4().hex,
                    metadata={"required_permission": "mac:read"},
                )
            except Exception as audit_exc:
                logger.error("MAC readiness denial audit failed (%s)", type(audit_exc).__name__)
                raise HTTPException(status_code=503, detail={
                    "code": "MAC_AUDIT_UNAVAILABLE",
                    "message": "Denied MAC access cannot be durably audited.",
                }) from audit_exc
        raise
    except ValueError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "MAC_OPERATOR_REGISTRY_INVALID",
            "message": "MAC operator assignments are unavailable.",
        }) from exc

    try:
        report = build_offline_readiness_report(
            environment=payload.environment,
            service=payload.service,
            provider=payload.provider,
            source_commit=payload.source_commit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={
            "code": "MAC_PREFLIGHT_INPUT_INVALID",
            "message": str(exc),
        }) from exc

    try:
        await audit.append(
            organization_id="platform",
            actor_issuer=principal.issuer,
            actor_subject=principal.subject,
            action="mac.deployment_readiness.preflight",
            target_type="deployment_target",
            target_id=f"{payload.environment}:{payload.service}:{payload.provider}",
            outcome="success",
            request_id=uuid4().hex,
            metadata={
                "overall_status": report["overall_status"],
                "gate_count": len(report["gates"]),
                "provider_account_contacted": False,
                "source_commit": report["source_commit"],
            },
        )
    except Exception as exc:
        logger.error("MAC readiness audit append failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=503, detail={
            "code": "MAC_AUDIT_UNAVAILABLE",
            "message": "Readiness report was not returned because audit storage failed.",
        }) from exc
    return {"readiness": report}



@router.get("/providers/catalogue")
async def read_provider_catalogue(
    request: Request,
    principal: Principal = principal_dependency,
):
    """List candidate provider roles without implying connectivity or adapter readiness."""
    settings = get_settings()
    if not settings.mac_platform_operators_json.strip():
        raise HTTPException(status_code=503, detail={
            "code": "MAC_OPERATOR_REGISTRY_NOT_CONFIGURED",
            "message": "Platform operator assignments are not configured.",
        })
    audit = getattr(request.app.state, "audit_event_store", None)
    if audit is None:
        raise HTTPException(status_code=503, detail={
            "code": "MAC_AUDIT_UNAVAILABLE",
            "message": "MAC provider catalogue reads require durable audit storage.",
        })
    try:
        access = resolve_mac_access(
            settings.mac_platform_operators_json,
            issuer=principal.issuer,
            subject=principal.subject,
        )
        require_mac_permission(access, "mac:read")
    except HTTPException as exc:
        if exc.status_code == 403:
            try:
                await audit.append(
                    organization_id="platform",
                    actor_issuer=principal.issuer,
                    actor_subject=principal.subject,
                    action="mac.provider_catalogue.read",
                    target_type="provider_catalogue",
                    target_id="candidate-providers",
                    outcome="denied",
                    request_id=uuid4().hex,
                    metadata={"required_permission": "mac:read"},
                )
            except Exception as audit_exc:
                logger.error("MAC provider catalogue denial audit failed (%s)", type(audit_exc).__name__)
                raise HTTPException(status_code=503, detail={
                    "code": "MAC_AUDIT_UNAVAILABLE",
                    "message": "Denied MAC access cannot be durably audited.",
                }) from audit_exc
        raise
    except ValueError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "MAC_OPERATOR_REGISTRY_INVALID",
            "message": "MAC operator assignments are unavailable.",
        }) from exc

    providers = provider_catalogue()
    try:
        await audit.append(
            organization_id="platform",
            actor_issuer=principal.issuer,
            actor_subject=principal.subject,
            action="mac.provider_catalogue.read",
            target_type="provider_catalogue",
            target_id="candidate-providers",
            outcome="success",
            request_id=uuid4().hex,
            metadata={"provider_count": len(providers), "operations_enabled": False},
        )
    except Exception as exc:
        logger.error("MAC provider catalogue audit failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=503, detail={
            "code": "MAC_AUDIT_UNAVAILABLE",
            "message": "Provider catalogue was not returned because audit storage failed.",
        }) from exc
    return {
        "providers": providers,
        "catalogue_status": "candidate_only",
        "operations_enabled": False,
    }


class ProviderConnectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: StrictStr = Field(min_length=2, max_length=64)
    label: StrictStr = Field(min_length=1, max_length=80)


def _operator_id(principal: Principal) -> str:
    identity = f"{principal.issuer}\\0{principal.subject}".encode()
    return "oidc-" + hashlib.sha256(identity).hexdigest()


async def _provider_context(request: Request, principal: Principal, permission: str):
    settings = get_settings()
    if not settings.mac_platform_operators_json.strip():
        raise HTTPException(status_code=503, detail={
            "code": "MAC_OPERATOR_REGISTRY_NOT_CONFIGURED",
            "message": "Platform operator assignments are not configured.",
        })
    try:
        access = resolve_mac_access(
            settings.mac_platform_operators_json,
            issuer=principal.issuer,
            subject=principal.subject,
        )
        require_mac_permission(access, permission)
    except HTTPException as exc:
        if exc.status_code == 403:
            audit = getattr(request.app.state, "audit_event_store", None)
            if audit is None:
                raise HTTPException(status_code=503, detail={
                    "code": "MAC_AUDIT_UNAVAILABLE",
                    "message": "Provider access decisions cannot be audited.",
                }) from exc
            try:
                await audit.append(
                    organization_id="platform", actor_issuer=principal.issuer,
                    actor_subject=principal.subject, action="mac.provider_connection.access",
                    target_type="provider_registry", target_id="provider-connections",
                    outcome="denied", request_id=uuid4().hex,
                    metadata={"required_permission": permission},
                )
            except Exception as audit_exc:
                raise HTTPException(status_code=503, detail={
                    "code": "MAC_AUDIT_UNAVAILABLE",
                    "message": "Denied provider access could not be audited.",
                }) from audit_exc
        raise
    except ValueError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "MAC_OPERATOR_REGISTRY_INVALID",
            "message": "Platform operator assignments are unavailable.",
        }) from exc
    store = getattr(request.app.state, "mac_provider_connection_store", None)
    audit = getattr(request.app.state, "audit_event_store", None)
    if store is None or audit is None:
        raise HTTPException(status_code=503, detail={
            "code": "MAC_PROVIDER_STORAGE_UNAVAILABLE",
            "message": "Provider connection inventory and audit storage are unavailable.",
        })
    return store, audit


@router.get("/providers/connections")
async def list_provider_connections(
    request: Request,
    principal: Principal = principal_dependency,
):
    store, audit = await _provider_context(request, principal, "mac:read")
    try:
        connections = await store.list_connections()
        await audit.append(
            organization_id="platform", actor_issuer=principal.issuer,
            actor_subject=principal.subject, action="mac.provider_connections.list",
            target_type="provider_registry", target_id="provider-connections",
            outcome="success", request_id=uuid4().hex,
            metadata={"connection_count": len(connections)},
        )
    except Exception as exc:
        logger.error("MAC provider inventory read failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=503, detail={
            "code": "MAC_PROVIDER_STORAGE_UNAVAILABLE",
            "message": "Provider inventory could not be safely read and audited.",
        }) from exc
    return {"connections": connections}


@router.post("/providers/connections", status_code=201)
async def request_provider_connection(
    payload: ProviderConnectionRequest,
    request: Request,
    principal: Principal = principal_dependency,
):
    store, audit = await _provider_context(request, principal, "mac:providers:manage")
    mongo_client = getattr(request.app.state, "mongo_client", None)
    if mongo_client is None:
        raise HTTPException(status_code=503, detail={
            "code": "MAC_PROVIDER_STORAGE_UNAVAILABLE",
            "message": "Transactional MongoDB storage is required for provider connection requests.",
        })
    try:
        async with mongo_client.start_session() as session:
            async with session.start_transaction():
                record = await store.request_connection(
                    provider=payload.provider,
                    label=payload.label,
                    actor=_operator_id(principal),
                    session=session,
                )
                await audit.append(
                    organization_id="platform", actor_issuer=principal.issuer,
                    actor_subject=principal.subject, action="mac.provider_connection.request",
                    target_type="provider_connection",
                    target_id=("provider-" + hashlib.sha256((record["provider"] + ":" + record["label"]).encode()).hexdigest()[:24]),
                    outcome="success", request_id=uuid4().hex,
                    metadata={
                        "connection_state": record["connection_state"],
                        "credential_values_stored": False,
                        "adapter_status": record["adapter_status"],
                    },
                    session=session,
                )
    except MacProviderConnectionError as exc:
        raise HTTPException(status_code=422, detail={
            "code": "MAC_PROVIDER_CONNECTION_INVALID",
            "message": str(exc),
        }) from exc
    except MacProviderConnectionConflict as exc:
        raise HTTPException(status_code=409, detail={
            "code": "MAC_PROVIDER_CONNECTION_CONFLICT",
            "message": str(exc),
        }) from exc
    except Exception as exc:
        logger.error("MAC provider connection transaction failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=503, detail={
            "code": "MAC_PROVIDER_TRANSACTION_UNAVAILABLE",
            "message": "Provider connection intent and audit event were not committed.",
        }) from exc
    return {"connection": record}
