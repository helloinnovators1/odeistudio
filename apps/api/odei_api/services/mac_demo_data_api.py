"""Authenticated and audited MAC controls for synthetic demo data."""
from __future__ import annotations

import logging
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, StrictBool

from odei_api.config import get_settings
from odei_api.security.auth import Principal, get_current_principal
from odei_api.security.mac_rbac import require_mac_permission, resolve_mac_access
from odei_api.services.demo_data_store import DemoDataError
from odei_api.services.demo_fixtures import DEMO_FIXTURES, DEMO_MARKER, validate_demo_fixtures

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/mac/demo-data", tags=["mac-demo-data"])
principal_dependency = Depends(get_current_principal)


class DemoSettingsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: StrictBool | None = None
    hidden: StrictBool | None = None


async def _context(request: Request, principal: Principal, permission: str):
    settings = get_settings()
    if not settings.mac_platform_operators_json.strip():
        raise HTTPException(status_code=503, detail={"code": "MAC_OPERATOR_REGISTRY_NOT_CONFIGURED", "message": "Platform operator assignments are not configured."})
    audit = getattr(request.app.state, "audit_event_store", None)
    try:
        access = resolve_mac_access(settings.mac_platform_operators_json, issuer=principal.issuer, subject=principal.subject)
        require_mac_permission(access, permission)
    except HTTPException as exc:
        if exc.status_code == 403:
            if audit is None:
                raise HTTPException(status_code=503, detail={"code": "MAC_AUDIT_UNAVAILABLE", "message": "Denied MAC access cannot be durably audited."}) from exc
            try:
                await audit.append(
                    organization_id="platform", actor_issuer=principal.issuer, actor_subject=principal.subject,
                    action="mac.demo_data.authorization", target_type="demo_data", target_id="synthetic-fixtures",
                    outcome="denied", request_id=uuid4().hex, metadata={"required_permission": permission},
                )
            except Exception as audit_exc:
                logger.error("MAC demo-data denial audit failed (%s)", type(audit_exc).__name__)
                raise HTTPException(status_code=503, detail={"code": "MAC_AUDIT_UNAVAILABLE", "message": "Denied MAC access cannot be durably audited."}) from audit_exc
        raise
    except ValueError as exc:
        raise HTTPException(status_code=503, detail={"code": "MAC_OPERATOR_REGISTRY_INVALID", "message": "MAC operator assignments are unavailable."}) from exc
    store = getattr(request.app.state, "demo_data_store", None)
    database = getattr(request.app.state, "mongo_database", None)
    if store is None or audit is None or database is None:
        raise HTTPException(status_code=503, detail={"code": "MAC_DEMO_DATA_UNAVAILABLE", "message": "Demo-data and audit storage are unavailable."})
    client = getattr(database, "client", None)
    if client is None or not callable(getattr(client, "start_session", None)):
        raise HTTPException(status_code=503, detail={"code": "MAC_TRANSACTION_UNAVAILABLE", "message": "Demo-data management requires MongoDB transactions."})
    return store, audit, client


async def _audit(audit: Any, principal: Principal, action: str, outcome: str, metadata: dict[str, Any], session: Any):
    try:
        await audit.append(
            organization_id="platform", actor_issuer=principal.issuer, actor_subject=principal.subject,
            action=action, target_type="demo_data", target_id="synthetic-fixtures",
            outcome=outcome, request_id=uuid4().hex, metadata=metadata, session=session,
        )
    except Exception as exc:
        logger.error("MAC demo-data audit append failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=503, detail={"code": "MAC_AUDIT_UNAVAILABLE", "message": "Demo-data change was not committed because audit storage failed."}) from exc


async def _transaction(client: Any, callback):
    async with client.start_session() as session:
        return await session.with_transaction(lambda active: callback(active))


@router.get("/validate")
async def demo_data_fixture_validation(request: Request, principal: Principal = principal_dependency):
    """Audited read-only validation of the synthetic fixture dataset."""
    store, audit, client = await _context(request, principal, "mac:read")
    async def operation(session):
        state = await store.get_state(session=session)
        fixtures = await store.list_fixtures(session=session) if state["seeded"] else DEMO_FIXTURES
        report = validate_demo_fixtures(fixtures)
        report.update({
            "source": "persisted" if state["seeded"] else "template",
            "seeded": state["seeded"],
            "enabled": state["enabled"],
            "hidden": state["hidden"],
            "configured_visible": bool(state["enabled"] and not state["hidden"]),
        })
        await _audit(
            audit, principal, "mac.demo_data.validate", "success",
            {"valid": report["valid"], "fixture_count": report["fixture_count"], "source": report["source"]}, session,
        )
        return report
    return {"demo_data": await _transaction(client, operation)}


@router.get("/fixtures")
async def demo_data_fixture_preview(request: Request, principal: Principal = principal_dependency):
    """Read-only MAC preview of the synthetic fixtures, never a product-data route."""
    store, audit, client = await _context(request, principal, "mac:read")
    async def operation(session):
        state = await store.get_state(session=session)
        fixtures = await store.list_fixtures(session=session) if state["seeded"] else []
        fixtures = [item for item in fixtures if item.get("demo_marker") == DEMO_MARKER][:100]
        await _audit(
            audit, principal, "mac.demo_data.preview", "success",
            {"fixture_count": len(fixtures), "enabled": state["enabled"], "hidden": state["hidden"]}, session,
        )
        return {"fixtures": fixtures, "enabled": state["enabled"], "hidden": state["hidden"],
                "configured_visible": bool(state["enabled"] and not state["hidden"])}
    return {"demo_data": await _transaction(client, operation)}


@router.get("")
async def demo_data_status(request: Request, principal: Principal = principal_dependency):
    store, audit, client = await _context(request, principal, "mac:read")
    async def operation(session):
        state = await store.get_state(session=session)
        await _audit(audit, principal, "mac.demo_data.read", "success", {"fixture_count": state["fixture_count"]}, session)
        return state
    return {"demo_data": await _transaction(client, operation)}


@router.patch("")
async def demo_data_settings(body: DemoSettingsRequest, request: Request, principal: Principal = principal_dependency):
    if body.enabled is None and body.hidden is None:
        raise HTTPException(status_code=422, detail={"code": "MAC_DEMO_DATA_NOOP", "message": "Specify enabled or hidden."})
    store, audit, client = await _context(request, principal, "mac:demo:manage")
    async def operation(session):
        try:
            state = await store.update_settings(enabled=body.enabled, hidden=body.hidden, session=session)
        except DemoDataError as exc:
            raise HTTPException(status_code=409, detail={"code": "MAC_DEMO_DATA_NOT_SEEDED", "message": str(exc)}) from exc
        await _audit(audit, principal, "mac.demo_data.settings.update", "success", {"enabled": state["enabled"], "hidden": state["hidden"]}, session)
        return state
    return {"demo_data": await _transaction(client, operation)}


@router.post("/seed")
async def seed_demo_data(request: Request, principal: Principal = principal_dependency):
    store, audit, client = await _context(request, principal, "mac:demo:manage")
    async def operation(session):
        count = await store.seed(session=session)
        await _audit(audit, principal, "mac.demo_data.seed", "success", {"fixture_count": count}, session)
        return await store.get_state(session=session)
    return {"demo_data": await _transaction(client, operation)}


@router.delete("")
async def remove_demo_data(request: Request, principal: Principal = principal_dependency):
    store, audit, client = await _context(request, principal, "mac:demo:manage")
    async def operation(session):
        count = await store.remove(session=session)
        await _audit(audit, principal, "mac.demo_data.remove", "success", {"removed_count": count}, session)
        return {"removed_count": count, **await store.get_state(session=session)}
    return {"demo_data": await _transaction(client, operation)}
