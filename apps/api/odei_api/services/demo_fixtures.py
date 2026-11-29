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
