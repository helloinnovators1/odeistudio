"""Persisted, concurrency-safe MAD incident lifecycle.

Only aggregate alert metadata is stored. Tenant identifiers, prompts, artifacts,
command output, hostnames and credentials are deliberately excluded.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from pymongo import ASCENDING, DESCENDING

from odei_api.services.secret_redaction import redact_secrets

_INCIDENT_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{2,127}$")
_ALERT_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{2,127}$")
_RUNBOOK = re.compile(r"^docs/runbooks/[A-Za-z0-9_-][A-Za-z0-9._-]{0,127}\.md$")
_ACTIONS = {"acknowledge", "assign", "resolve", "reopen"}

_HISTORY_ACTIONS = {"opened", "reopened", "alert_updated", *_ACTIONS}
_HISTORY_FIELDS = {"action", "actor", "at", "version", "assignee"}
_HISTORY_IDENTITY = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@/-]{0,127}$")


def _valid_history(value: Any, *, expected_version: int) -> bool:
    """Validate bounded persisted history and its aggregate version before use."""
    if not isinstance(value, list) or not value or len(value) > 200:
        return False
    previous_version = 0
    for event in value:
        if not isinstance(event, dict) or set(event) - _HISTORY_FIELDS:
            return False
        if (
            not isinstance(event.get("action"), str)
            or event["action"] not in _HISTORY_ACTIONS
            or not isinstance(event.get("actor"), str)
            or not _HISTORY_IDENTITY.fullmatch(event["actor"])
            or not isinstance(event.get("at"), datetime)
            or type(event.get("version")) is not int
            or event["version"] <= previous_version
        ):
            return False
        previous_version = event["version"]
        if "assignee" in event and (
            not isinstance(event["assignee"], str)
            or not _HISTORY_IDENTITY.fullmatch(event["assignee"])
        ):
            return False
    return previous_version == expected_version


def _valid_incident_timestamps(document: dict[str, Any]) -> bool:
    """Reject malformed persisted timestamps while tolerating legacy omissions."""
    for field in ("first_seen_at", "last_seen_at", "updated_at"):
        value = document.get(field)
        if value is not None and not isinstance(value, datetime):
            return False
    return True


class MadIncidentConflict(ValueError):
    """The incident state or version changed before the requested transition."""


class MadIncidentNotFound(LookupError):
    """The requested incident does not exist."""


class MadIncidentValidationError(ValueError):
    """An incident or transition contains invalid input."""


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

        # Validate and normalize the complete batch before the first database
        # write. Without this preflight, a malformed later item could leave
        # earlier observations partially persisted when no transaction is used.
        normalized_alerts: list[dict[str, str]] = []
        for alert in alerts:
            if not isinstance(alert, dict):
                raise MadIncidentValidationError("Alert entry is invalid")
            incident_id = alert.get("deduplication_key")
            if not isinstance(incident_id, str) or not _INCIDENT_ID.fullmatch(incident_id):
                raise MadIncidentValidationError("Alert deduplication key is invalid")
            alert_id = alert.get("id", incident_id)
            if not isinstance(alert_id, str) or not _ALERT_ID.fullmatch(alert_id):
                raise MadIncidentValidationError("Alert identifier is invalid")
            severity = alert.get("severity")
            if not isinstance(severity, str) or severity not in {"info", "warning", "critical"}:
                raise MadIncidentValidationError("Alert severity is invalid")
            raw_summary = alert.get("summary")
            if not isinstance(raw_summary, str):
                raise MadIncidentValidationError("Alert summary is invalid")
            redacted_summary = redact_secrets(raw_summary)
            summary = " ".join(re.sub(r"[\x00-\x1f\x7f]+", " ", redacted_summary).split())
            if not 1 <= len(summary) <= 500:
                raise MadIncidentValidationError("Alert summary is invalid")
            runbook = alert.get("runbook")
            if not isinstance(runbook, str) or not _RUNBOOK.fullmatch(runbook) or ".." in runbook:
                raise MadIncidentValidationError("Alert runbook is invalid")
            normalized_alerts.append({
                "deduplication_key": incident_id,
                "id": alert_id,
                "severity": severity,
                "summary": summary,
                "runbook": runbook,
            })

        alerts = normalized_alerts
        now = datetime.now(timezone.utc)
        session_options = {"session": session} if session is not None else {}
        for alert in alerts:
            if not isinstance(alert, dict):
                raise MadIncidentValidationError("Alert entry is invalid")
            incident_id = alert.get("deduplication_key")
            if not isinstance(incident_id, str) or not _INCIDENT_ID.fullmatch(incident_id):
                raise MadIncidentValidationError("Alert deduplication key is invalid")
            alert_id = alert.get("id", incident_id)
            if not isinstance(alert_id, str) or not _ALERT_ID.fullmatch(alert_id):
                raise MadIncidentValidationError("Alert identifier is invalid")
            severity = alert.get("severity")
            if not isinstance(severity, str) or severity not in {"info", "warning", "critical"}:
                raise MadIncidentValidationError("Alert severity is invalid")
            raw_summary = alert.get("summary")
            runbook = alert.get("runbook")
            if not isinstance(raw_summary, str):
                raise MadIncidentValidationError("Alert summary is invalid")
            # Summaries can cross an operator/model-facing boundary. Redact secrets
            # and collapse control characters before persisting or rendering them.
            redacted_summary = redact_secrets(raw_summary)
            summary = " ".join(re.sub(r"[\x00-\x1f\x7f]+", " ", redacted_summary).split())
            if not 1 <= len(summary) <= 500:
                raise MadIncidentValidationError("Alert summary is invalid")
            if not isinstance(runbook, str) or not _RUNBOOK.fullmatch(runbook) or ".." in runbook:
                raise MadIncidentValidationError("Alert runbook is invalid")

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
                    # Outside a transaction, another worker may have inserted the
                    # incident; fall through to the bounded compare-and-set retry.
                    if session is not None or type(exc).__name__ != "DuplicateKeyError":
                        raise
                else:
                    continue

            # Alert observations can race operator transitions and other workers.
            # Re-read and compare-and-set the version; never silently drop a
            # reopen/update when another writer wins the race.
            for attempt in range(3):
                current = await self.collection.find_one(
                    {"_id": incident_id}, **session_options,
                )
                if current is None:
                    if attempt < 2:
                        continue
                    raise MadIncidentConflict("Incident changed during alert ingestion")

                current_version = current.get("version")
                current_status = current.get("status")
                if (
                    not isinstance(current_version, int)
                    or isinstance(current_version, bool)
                    or current_version < 1
                    or not isinstance(current_status, str)
                    or current_status not in {"firing", "acknowledged", "resolved"}
                    or not _valid_incident_timestamps(current)
                    or (
                        "history" in current
                        and not _valid_history(current.get("history"), expected_version=current_version)
                    )
                ):
                    raise MadIncidentValidationError("Stored incident state is invalid")

                metadata_changed = any(
                    current.get(key) != value
                    for key, value in (
                        ("severity", severity), ("summary", summary), ("runbook", runbook),
                    )
                )
                if current_status == "resolved":
                    next_version = current_version + 1
                    result = await self.collection.update_one(
                        {
                            "_id": incident_id, "version": current_version,
                            "status": "resolved",
                        },
                        {
                            "$set": {
                                "severity": severity, "summary": summary, "runbook": runbook,
                                "status": "firing", "assignee": None,
                                "last_seen_at": now, "updated_at": now,
                            },
                            "$inc": {"version": 1},
                            "$push": {"history": {"$each": [{
                                "action": "reopened", "actor": "system", "at": now,
                                "version": next_version,
                            }], "$slice": -200}},
                        },
                        **session_options,
                    )
                else:
                    updates: dict[str, Any] = {
                        "severity": severity, "summary": summary, "runbook": runbook,
                        "last_seen_at": now,
                    }
                    if metadata_changed:
                        updates["updated_at"] = now
                    update: dict[str, Any] = {"$set": updates}
                    if metadata_changed:
                        update["$inc"] = {"version": 1}
                        update["$push"] = {"history": {"$each": [{
                            "action": "alert_updated", "actor": "system", "at": now,
                            "version": current_version + 1,
                        }], "$slice": -200}}
                    result = await self.collection.update_one(
                        {
                            "_id": incident_id, "version": current_version,
                            "status": current_status,
                        },
                        update,
                        **session_options,
                    )
                if result.modified_count == 1:
                    break
            else:
                raise MadIncidentConflict("Incident changed during alert ingestion")

    async def list_incidents(self, *, include_resolved: bool = False, limit: int = 100) -> list[dict[str, Any]]:
        if type(include_resolved) is not bool:
            raise MadIncidentValidationError("Resolved-incident filter is invalid")
        if type(limit) is not int or not 1 <= limit <= 200:
            raise MadIncidentValidationError("Incident page size is invalid")
        query = {} if include_resolved else {"status": {"$ne": "resolved"}}
        cursor = self.collection.find(query).sort("updated_at", DESCENDING).limit(limit)
        return await cursor.to_list(length=limit)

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
        if not isinstance(expected_version, int) or isinstance(expected_version, bool) or expected_version < 1:
            raise MadIncidentValidationError("Expected incident version is invalid")
        if action == "assign":
            if not isinstance(assignee, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:@/-]{0,127}", assignee):
                raise MadIncidentValidationError("Assignee is invalid")
        elif assignee is not None:
            raise MadIncidentValidationError("Assignee is only valid for assignment")

        current = await self.collection.find_one({"_id": incident_id}, session=session)
        if current is None:
            raise MadIncidentNotFound("Incident does not exist")
        status = current.get("status")
        stored_version = current.get("version")
        if (
            not isinstance(stored_version, int)
            or isinstance(stored_version, bool)
            or stored_version < 1
            or not isinstance(status, str)
            or status not in {"firing", "acknowledged", "resolved"}
            or not _valid_incident_timestamps(current)
            or (
                "history" in current
                and not _valid_history(current.get("history"), expected_version=stored_version)
            )
        ):
            raise MadIncidentValidationError("Stored incident state is invalid")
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
