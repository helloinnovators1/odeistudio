"""Persisted, concurrency-safe MAD incident lifecycle.

Only aggregate alert metadata is stored. Tenant identifiers, prompts, artifacts,
command output, hostnames and credentials are deliberately excluded.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from pymongo import ASCENDING, DESCENDING

_INCIDENT_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{2,127}$")
_ACTIONS = {"acknowledge", "assign", "resolve", "reopen"}
_ALERT_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{2,127}$")
_RUNBOOK = re.compile(r"^docs/runbooks/[A-Za-z0-9][A-Za-z0-9._/-]{0,200}$")


class MadIncidentConflict(ValueError):
    """The incident state or version changed before the requested transition."""


class MadIncidentNotFound(LookupError):
    """The requested incident does not exist."""


class MadIncidentValidationError(ValueError):
    """An incident or transition contains invalid input."""


def _validate_persisted_incident(document: Any, incident_id: str) -> None:
    """Fail closed when persisted state cannot support safe CAS transitions."""
    if not isinstance(document, dict):
        raise MadIncidentConflict(
            "Persisted incident record is invalid; operator review is required"
        )
    version = document.get("version")
    status = document.get("status")
    if (
        document.get("_id") != incident_id
        or not isinstance(version, int)
        or isinstance(version, bool)
        or not 1 <= version < 2**63 - 1
        or not isinstance(status, str)
        or status not in {"firing", "acknowledged", "resolved"}
    ):
        raise MadIncidentConflict(
            "Persisted incident state is invalid; operator review is required"
        )


class MongoMadIncidentStore:
    """Persist deduplicated alert incidents with compare-and-set transitions."""

    def __init__(self, collection: Any):
        self.collection = collection

    async def initialize(self) -> None:
        await self.collection.create_index([("status", ASCENDING), ("updated_at", DESCENDING)])
        await self.collection.create_index([("severity", ASCENDING), ("updated_at", DESCENDING)])

    async def record_alerts(
        self, alerts: list[dict[str, Any]], *, session: Any | None = None,
    ) -> None:
        """Upsert alert observations, optionally in the caller's transaction."""
        if not isinstance(alerts, list) or len(alerts) > 100:
            raise MadIncidentValidationError("Alert batch size is invalid")

        # Validate the entire batch before the first database operation. This
        # prevents a malformed later item from leaving earlier alerts persisted
        # when callers use the store without a surrounding MongoDB transaction.
        for alert in alerts:
            if not isinstance(alert, dict):
                raise MadIncidentValidationError("Alert record must be an object")
            incident_id = alert.get("deduplication_key")
            if not isinstance(incident_id, str) or not _INCIDENT_ID.fullmatch(incident_id):
                raise MadIncidentValidationError("Alert deduplication key is invalid")
            alert_id = alert.get("id", incident_id)
            if not isinstance(alert_id, str) or not _ALERT_ID.fullmatch(alert_id):
                raise MadIncidentValidationError("Alert identifier is invalid")
            severity = alert.get("severity")
            if not isinstance(severity, str) or severity not in {"info", "warning", "critical"}:
                raise MadIncidentValidationError("Alert severity is invalid")
            summary = alert.get("summary")
            if not isinstance(summary, str) or not 1 <= len(summary.strip()) <= 500:
                raise MadIncidentValidationError("Alert summary is invalid")
            runbook = alert.get("runbook")
            if (
                not isinstance(runbook, str)
                or not _RUNBOOK.fullmatch(runbook)
                or any(part in {".", ".."} for part in runbook.split("/"))
                or "\\" in runbook
            ):
                raise MadIncidentValidationError("Alert runbook is invalid")

        # Validate the complete batch before the first database operation. This
        # prevents non-transactional callers from persisting a valid prefix when
        # a later alert is malformed.
        for alert in alerts:
            if not isinstance(alert, dict):
                raise MadIncidentValidationError("Alert record must be an object")
            incident_id = alert.get("deduplication_key")
            if not isinstance(incident_id, str) or not _INCIDENT_ID.fullmatch(incident_id):
                raise MadIncidentValidationError("Alert deduplication key is invalid")
            alert_id = alert.get("id", incident_id)
            if not isinstance(alert_id, str) or not _ALERT_ID.fullmatch(alert_id):
                raise MadIncidentValidationError("Alert identifier is invalid")
            severity = alert.get("severity")
            if not isinstance(severity, str) or severity not in {"info", "warning", "critical"}:
                raise MadIncidentValidationError("Alert severity is invalid")
            summary = alert.get("summary")
            runbook = alert.get("runbook")
            if not isinstance(summary, str) or not 1 <= len(summary.strip()) <= 500:
                raise MadIncidentValidationError("Alert summary is invalid")
            if (
                not isinstance(runbook, str)
                or not _RUNBOOK.fullmatch(runbook)
                or any(part in {".", ".."} for part in runbook.split("/"))
                or chr(92) in runbook
            ):
                raise MadIncidentValidationError("Alert runbook is invalid")

        now = datetime.now(timezone.utc)
        session_options = {"session": session} if session is not None else {}
        for alert in alerts:
            incident_id = alert["deduplication_key"]
            alert_id = alert.get("id", incident_id)
            severity = alert["severity"]
            summary = alert["summary"]
            runbook = alert["runbook"]

            existing = await self.collection.find_one({"_id": incident_id}, **session_options)
            if existing is None:
                document = {
                    "_id": incident_id,
                    "incident_id": incident_id,
                    "alert_id": alert_id,
                    "severity": severity,
                    "summary": summary,
                    "runbook": runbook,
                    "status": "firing",
                    "assignee": None,
                    "version": 1,
                    "first_seen_at": now,
                    "last_seen_at": now,
                    "updated_at": now,
                    "history": [{"action": "opened", "actor": "system", "at": now, "version": 1}],
                }
                try:
                    await self.collection.insert_one(document, **session_options)
                except Exception as exc:
                    # Inside a transaction, duplicate-key errors abort the transaction.
                    # Propagate them so the transaction is retried or aborted safely.
                    if session is not None or type(exc).__name__ != "DuplicateKeyError":
                        raise
                continue

            _validate_persisted_incident(existing, incident_id)
            if existing.get("status") == "resolved":
                result = await self.collection.update_one(
                    {"_id": incident_id, "version": existing["version"], "status": "resolved"},
                    {
                        "$set": {
                            "severity": severity, "summary": summary, "runbook": runbook,
                            "status": "firing", "assignee": None,
                            "last_seen_at": now, "updated_at": now,
                        },
                        "$inc": {"version": 1},
                        "$push": {"history": {"$each": [{
                            "action": "reopened", "actor": "system", "at": now,
                            "version": int(existing.get("version", 0)) + 1,
                        }], "$slice": -200}},
                    },
                    **session_options,
                )
                if result.modified_count != 1:
                    raise MadIncidentConflict("Incident changed during alert observation; retry safely")
            else:
                result = await self.collection.update_one(
                    {"_id": incident_id, "version": existing["version"], "status": existing["status"]},
                    {"$set": {
                        "severity": severity, "summary": summary, "runbook": runbook,
                        "last_seen_at": now,
                    }},
                    **session_options,
                )
                if result.modified_count != 1:
                    raise MadIncidentConflict("Incident changed during alert observation; retry safely")

    async def list_incidents(self, *, include_resolved: bool = False, limit: int = 100) -> list[dict[str, Any]]:
        if not isinstance(include_resolved, bool):
            raise MadIncidentValidationError("Resolved filter must be boolean")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise MadIncidentValidationError("Incident page size is invalid")
        query = {} if include_resolved else {"status": {"$ne": "resolved"}}
        cursor = self.collection.find(query).sort("updated_at", DESCENDING).limit(limit)
        incidents = await cursor.to_list(length=limit)
        for incident in incidents:
            if not isinstance(incident, dict):
                raise MadIncidentConflict(
                    "Persisted incident record is invalid; operator review is required"
                )
            incident_id = incident.get("_id")
            if not isinstance(incident_id, str) or not _INCIDENT_ID.fullmatch(incident_id):
                raise MadIncidentConflict(
                    "Persisted incident identity is invalid; operator review is required"
                )
            _validate_persisted_incident(incident, incident_id)
        return incidents

    async def transition(
        self, *, incident_id: str, action: str, actor: str,
        expected_version: int, assignee: str | None = None,
        session: Any | None = None,
    ) -> dict[str, Any]:
        if not isinstance(incident_id, str) or not _INCIDENT_ID.fullmatch(incident_id):
            raise MadIncidentValidationError("Incident ID is invalid")
        if not isinstance(action, str) or action not in _ACTIONS:
            raise MadIncidentValidationError("Incident action is invalid")
        if not isinstance(actor, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:@/-]{0,127}", actor):
            raise MadIncidentValidationError("Incident actor is invalid")
        if not isinstance(expected_version, int) or isinstance(expected_version, bool) or not 1 <= expected_version < 2**63 - 1:
            raise MadIncidentValidationError("Expected incident version is invalid")
        if action == "assign":
            if not isinstance(assignee, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:@/-]{0,127}", assignee):
                raise MadIncidentValidationError("Assignee is invalid")
        elif assignee is not None:
            raise MadIncidentValidationError("Assignee is only valid for assignment")

        current = await self.collection.find_one({"_id": incident_id}, session=session)
        if current is None:
            raise MadIncidentNotFound("Incident does not exist")
        _validate_persisted_incident(current, incident_id)
        status = current.get("status")
        next_status = status
        updates: dict[str, Any] = {}
        if action == "acknowledge" and status == "firing":
            next_status = "acknowledged"
        elif action == "assign" and status in {"firing", "acknowledged"}:
            updates["assignee"] = assignee
        elif action == "resolve" and status in {"firing", "acknowledged"}:
            next_status = "resolved"
        elif action == "reopen" and status == "resolved":
            next_status = "firing"
            updates["assignee"] = None
        else:
            raise MadIncidentConflict("Incident transition is not valid from its current state")

        now = datetime.now(timezone.utc)
        updates.update({"status": next_status, "updated_at": now})
        new_version = expected_version + 1
        result = await self.collection.update_one(
            {"_id": incident_id, "version": expected_version, "status": status},
            {
                "$set": updates,
                "$inc": {"version": 1},
                "$push": {"history": {"$each": [{
                    "action": action, "actor": actor, "at": now, "version": new_version,
                    **({"assignee": assignee} if action == "assign" else {}),
                }], "$slice": -200}},
            },
            session=session,
        )
        if result.modified_count != 1:
            raise MadIncidentConflict("Incident changed; refresh before retrying")
        updated = await self.collection.find_one({"_id": incident_id}, session=session)
        if updated is None:
            raise MadIncidentNotFound("Incident disappeared after transition")
        return updated
