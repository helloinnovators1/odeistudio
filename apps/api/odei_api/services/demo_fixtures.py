"""Deterministic synthetic demo fixtures for autonomous tests and product walkthroughs.

Fixtures are deliberately synthetic, scoped by demo marker, and contain no credentials.
"""
from __future__ import annotations

from datetime import datetime, timezone

DEMO_MARKER = "odei-demo-v1"
DEMO_FIXTURES = (
    {
        "_id": "demo-project-001", "demo_marker": DEMO_MARKER, "kind": "project",
        "name": "Sample Commerce API", "status": "active",
        "description": "Synthetic demo project for workspace, NEXUS, and task flows.",
        "created_at": datetime(2026, 1, 15, tzinfo=timezone.utc),
    },
    {
        "_id": "demo-project-002", "demo_marker": DEMO_MARKER, "kind": "project",
        "name": "Sample Analytics Dashboard", "status": "active",
        "description": "Synthetic demo project for UI and test workflows.",
        "created_at": datetime(2026, 1, 20, tzinfo=timezone.utc),
    },
    {
        "_id": "demo-task-001", "demo_marker": DEMO_MARKER, "kind": "task",
        "project_id": "demo-project-001", "title": "Add health endpoint tests",
        "status": "completed", "priority": "normal",
    },
    {
        "_id": "demo-task-002", "demo_marker": DEMO_MARKER, "kind": "task",
        "project_id": "demo-project-001", "title": "Document API error responses",
        "status": "in_progress", "priority": "high",
    },
    {
        "_id": "demo-run-001", "demo_marker": DEMO_MARKER, "kind": "execution",
        "project_id": "demo-project-001", "profile": "python-test",
        "status": "succeeded", "duration_seconds": 18,
    },
    {
        "_id": "demo-incident-001", "demo_marker": DEMO_MARKER, "kind": "incident",
        "severity": "low", "status": "resolved",
        "title": "Synthetic worker queue latency alert",
    },
)

def validate_demo_fixtures(fixtures=DEMO_FIXTURES) -> dict:
    """Validate synthetic fixture integrity and cross-record relationships."""
    rows = [dict(item) if isinstance(item, dict) else {} for item in fixtures]
    supported = {"project", "task", "execution", "incident"}
    required = {
        "project": {"_id", "demo_marker", "kind", "name", "status", "description"},
        "task": {"_id", "demo_marker", "kind", "project_id", "title", "status", "priority"},
        "execution": {"_id", "demo_marker", "kind", "project_id", "profile", "status", "duration_seconds"},
        "incident": {"_id", "demo_marker", "kind", "title", "severity", "status"},
    }
    allowed_status = {
        "project": {"active", "archived"},
        "task": {"created", "queued", "in_progress", "completed", "failed", "cancelled"},
        "execution": {"queued", "running", "succeeded", "failed", "cancelled"},
        "incident": {"open", "acknowledged", "resolved"},
    }
    sensitive = {"password", "secret", "token", "credential", "private_key", "api_key", "authorization"}
    identifiers = [item.get("_id") for item in rows]
    kinds = [item.get("kind") for item in rows]
    # Persisted fixture documents are untrusted input: malformed BSON values must
    # produce a failed integrity check, never a TypeError/500 from set membership.
    valid_identifiers = [value for value in identifiers if isinstance(value, str)]
    project_ids = {
        item.get("_id") for item in rows
        if item.get("kind") == "project" and isinstance(item.get("_id"), str)
    }
    counts = {kind: kinds.count(kind) for kind in sorted(supported)}
    checks = []

    def check(check_id: str, label: str, passed: bool, details: str) -> None:
        checks.append({"id": check_id, "label": label, "passed": bool(passed), "details": details})

    check("marker", "Reserved synthetic marker and demo IDs", all(
        item.get("demo_marker") == DEMO_MARKER and isinstance(item.get("_id"), str)
        and item["_id"].startswith("demo-") for item in rows
    ), "Every record has the reserved marker and a synthetic demo ID.")
    check("unique_ids", "Unique fixture identifiers",
          len(valid_identifiers) == len(identifiers) and len(valid_identifiers) == len(set(valid_identifiers)),
          "Every fixture has a string ID and IDs are unique within the dataset.")
    check("module_types", "Supported module types", all(
        isinstance(kind, str) and kind in supported for kind in kinds
    ), "Fixture records use project, task, execution, or incident types.")
    check("required_fields", "Required fields and allowed states", all(
        isinstance(item.get("kind"), str)
        and required.get(item["kind"], set()).issubset(item.keys())
        and isinstance(item.get("status"), str)
        and item["status"] in allowed_status.get(item["kind"], set())
        for item in rows
    ), "Each fixture has its required fields and a supported state.")
    check("relationships", "Project relationships", all(
        isinstance(item.get("project_id"), str) and item["project_id"] in project_ids
        for item in rows if isinstance(item.get("kind"), str) and item["kind"] in {"task", "execution"}
    ), "Tasks and executions reference a project fixture.")
    check("field_values", "Priorities, severities and execution duration", all(
        (item.get("kind") != "task" or isinstance(item.get("priority"), str) and item["priority"] in {"low", "normal", "high"})
        and (item.get("kind") != "incident" or isinstance(item.get("severity"), str) and item["severity"] in {"info", "low", "warning", "critical"})
        and (item.get("kind") != "execution" or type(item.get("duration_seconds")) is int and 0 <= item["duration_seconds"] <= 3600)
        for item in rows
    ), "Priority, severity and duration fields use bounded values.")
    def has_sensitive_key(value) -> bool:
        if isinstance(value, dict):
            for key, item in value.items():
                normalized = "".join(character for character in str(key).lower() if character.isalnum())
                if normalized in sensitive or normalized.endswith((
                    "password", "secret", "token", "credential", "privatekey", "apikey", "authorization"
                )) or has_sensitive_key(item):
                    return True
            return False
        if isinstance(value, (list, tuple)):
            return any(has_sensitive_key(item) for item in value)
        return False
    check("sensitive_fields", "No credential-shaped fields", not any(has_sensitive_key(item) for item in rows),
          "No password, token, secret, credential, API-key, authorization, or private-key fields are present.");
    check("bounds", "Fixture count and size bounds", len(rows) <= 100 and all(
        len(str(item)) <= 8000 for item in rows
    ), "Dataset stays within 100 records and bounded per-record size.")
    check("expected_count", "Complete fixture dataset", len(rows) == len(DEMO_FIXTURES),
          "The expected synthetic test dataset is complete; missing or extra fixture records fail validation.")
    return {"valid": all(item["passed"] for item in checks), "fixture_count": len(rows),
            "module_counts": counts, "checks": checks}
