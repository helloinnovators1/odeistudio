"""Authenticated MAC credentialless deployment-readiness API."""
from __future__ import annotations

import logging
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StrictStr

from odei_api.config import get_settings
from odei_api.security.auth import Principal, get_current_principal
from odei_api.security.mac_rbac import require_mac_permission, resolve_mac_access
from odei_api.services.mac_readiness_engine import build_offline_readiness_report, provider_catalogue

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
