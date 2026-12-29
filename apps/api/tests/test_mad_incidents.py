import asyncio
from copy import deepcopy
from datetime import datetime, timezone

import pytest

from odei_api.services.mad_incidents import (
    MadIncidentConflict,
    MadIncidentNotFound,
    MadIncidentValidationError,
    MongoMadIncidentStore,
)


class UpdateResult:
    def __init__(self, modified_count):
        self.modified_count = modified_count


class Cursor:
    def __init__(self, documents):
        self.documents = documents

    def sort(self, *_args):
        return self

    def limit(self, count):
        self.documents = self.documents[:count]
        return self

    async def to_list(self, length):
        return deepcopy(self.documents[:length])


class IncidentCollection:
    def __init__(self):
        self.documents = {}
        self.indexes = []

    async def create_index(self, keys, **options):
        self.indexes.append((keys, options))

    async def find_one(self, query, session=None):
        return deepcopy(self.documents.get(query["_id"]))

    async def insert_one(self, document):
        if document["_id"] in self.documents:
            from pymongo.errors import DuplicateKeyError
            raise DuplicateKeyError("duplicate")
        self.documents[document["_id"]] = deepcopy(document)

    async def update_one(self, query, update, session=None):
        current = self.documents.get(query["_id"])
        if current is None:
            return UpdateResult(0)
        for key, expected in query.items():
            actual = current.get(key)
            if isinstance(expected, dict) and "$ne" in expected:
                if actual == expected["$ne"]:
                    return UpdateResult(0)
            elif actual != expected:
                return UpdateResult(0)
        current.update(deepcopy(update.get("$set", {})))
        for key, amount in update.get("$inc", {}).items():
            current[key] = current.get(key, 0) + amount
        for key, value in update.get("$push", {}).items():
            if isinstance(value, dict) and "$each" in value:
                current.setdefault(key, []).extend(deepcopy(value["$each"]))
                if "$slice" in value:
                    current[key] = current[key][value["$slice"]:]
            else:
                current.setdefault(key, []).append(deepcopy(value))
        return UpdateResult(1)

    def find(self, query):
        values = list(self.documents.values())
        if query.get("status") == {"$ne": "resolved"}:
            values = [item for item in values if item["status"] != "resolved"]
        return Cursor(sorted(values, key=lambda item: item["updated_at"], reverse=True))


@pytest.mark.asyncio
async def test_incident_store_persists_deduplicated_alert_and_lifecycle():
    collection = IncidentCollection()
    store = MongoMadIncidentStore(collection)
    await store.initialize()
    alert = {
        "id": "mad.execution.queue_backlog",
        "deduplication_key": "execution-queue-backlog",
        "severity": "warning",
        "summary": "Queue is older than baseline.",
        "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
    }
    await store.record_alerts([alert, alert])
    assert len(collection.documents) == 1
    incident = await store.transition(
        incident_id="execution-queue-backlog", action="acknowledge",
        actor="operator-1", expected_version=1,
    )
    assert incident["status"] == "acknowledged"
    assert incident["version"] == 2
    assigned = await store.transition(
        incident_id="execution-queue-backlog", action="assign",
        actor="operator-1", expected_version=2, assignee="oncall-team",
    )
    assert assigned["assignee"] == "oncall-team"
    resolved = await store.transition(
        incident_id="execution-queue-backlog", action="resolve",
        actor="operator-1", expected_version=3,
    )
    assert resolved["status"] == "resolved"
    assert (await store.list_incidents()) == []
    reopened = await store.transition(
        incident_id="execution-queue-backlog", action="reopen",
        actor="operator-1", expected_version=4,
    )
    assert reopened["status"] == "firing"
    assert len(reopened["history"]) == 5


@pytest.mark.asyncio
async def test_incident_store_reopens_resolved_alert_when_it_fires_again():
    collection = IncidentCollection()
    store = MongoMadIncidentStore(collection)
    await store.record_alerts([{
        "id": "mad.execution.failure_burst",
        "deduplication_key": "execution-failure-burst",
        "severity": "warning",
        "summary": "Failure burst.",
        "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
    }])
    await store.transition(
        incident_id="execution-failure-burst", action="resolve",
        actor="operator-1", expected_version=1,
    )
    await store.record_alerts([{
        "id": "mad.execution.failure_burst",
        "deduplication_key": "execution-failure-burst",
        "severity": "critical",
        "summary": "Failure burst returned.",
        "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
    }])
    incident = await store.collection.find_one({"_id": "execution-failure-burst"})
    assert incident["status"] == "firing"
    assert incident["severity"] == "critical"
    assert incident["version"] == 3
    assert incident["history"][-1]["action"] == "reopened"


@pytest.mark.asyncio
async def test_incident_store_rejects_stale_versions_invalid_transitions_and_unknown_ids():
    collection = IncidentCollection()
    store = MongoMadIncidentStore(collection)
    await store.record_alerts([{
        "id": "mad.execution.worker_pool_unavailable",
        "deduplication_key": "execution-worker-pool-unavailable",
        "severity": "critical",
        "summary": "No fresh workers.",
        "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
    }])
    with pytest.raises(MadIncidentConflict):
        await store.transition(
            incident_id="execution-worker-pool-unavailable", action="resolve",
            actor="operator-1", expected_version=2,
        )
    with pytest.raises(MadIncidentConflict):
        await store.transition(
            incident_id="execution-worker-pool-unavailable", action="reopen",
            actor="operator-1", expected_version=1,
        )
    with pytest.raises(MadIncidentNotFound):
        await store.transition(
            incident_id="missing-incident", action="resolve",
            actor="operator-1", expected_version=1,
        )


@pytest.mark.asyncio
async def test_alert_metadata_changes_use_compare_and_set_version_and_history():
    collection = IncidentCollection()
    store = MongoMadIncidentStore(collection)
    base_alert = {
        "id": "mad.execution.queue_backlog",
        "deduplication_key": "versioned-queue-backlog",
        "severity": "warning",
        "summary": "Queue is delayed.",
        "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
    }
    await store.record_alerts([base_alert])
    await store.record_alerts([{**base_alert, "severity": "critical", "summary": "Queue is critically delayed."}])
    incident = await collection.find_one({"_id": "versioned-queue-backlog"})
    assert incident["version"] == 2
    assert incident["severity"] == "critical"
    assert incident["history"][-1]["action"] == "alert_updated"
    assert incident["history"][-1]["version"] == 2

    # Repeated observations with unchanged metadata refresh last_seen_at without
    # invalidating an operator's optimistic-concurrency version.
    await store.record_alerts([{**base_alert, "severity": "critical", "summary": "Queue is critically delayed."}])
    unchanged = await collection.find_one({"_id": "versioned-queue-backlog"})
    assert unchanged["version"] == 2
    assert len(unchanged["history"]) == 2


@pytest.mark.asyncio
async def test_alert_observation_retries_after_concurrent_operator_transition():
    class RacingIncidentCollection(IncidentCollection):
        def __init__(self):
            super().__init__()
            self.race_once = True

        async def update_one(self, query, update, session=None):
            if self.race_once and query.get("status") == "firing":
                self.race_once = False
                current = self.documents[query["_id"]]
                # Simulate an operator winning the CAS between the observer's
                # read and write. The observer must re-read and preserve state.
                current["status"] = "acknowledged"
                current["version"] += 1
                current["history"].append({
                    "action": "acknowledge", "actor": "operator-1",
                    "at": current["updated_at"], "version": current["version"],
                })
            return await super().update_one(query, update, session=session)

    collection = RacingIncidentCollection()
    store = MongoMadIncidentStore(collection)
    alert = {
        "id": "mad.execution.queue_backlog",
        "deduplication_key": "cas-race-queue-backlog",
        "severity": "warning",
        "summary": "Queue is delayed.",
        "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
    }
    await store.record_alerts([alert])
    await store.record_alerts([{
        **alert, "severity": "critical", "summary": "Queue is critically delayed.",
    }])

    incident = await collection.find_one({"_id": "cas-race-queue-backlog"})
    assert incident["status"] == "acknowledged"
    assert incident["version"] == 3
    assert incident["severity"] == "critical"
    assert [event["action"] for event in incident["history"]] == [
        "opened", "acknowledge", "alert_updated",
    ]


class FakeMongoSession:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def with_transaction(self, callback):
        return await callback(self)


class FakeMongoClient:
    def start_session(self):
        return FakeMongoSession()


class AuditStore:
    def __init__(self):
        self.events = []

    async def append(self, **event):
        self.events.append(event)


def test_mad_incident_routes_enforce_scopes_and_audit_transitions():
    from fastapi.testclient import TestClient

    from odei_api.main import app
    from odei_api.security.auth import Principal, get_current_principal

    collection = IncidentCollection()
    incident_store = MongoMadIncidentStore(collection)
    audit = AuditStore()
    previous_incidents = getattr(app.state, "mad_incident_store", None)
    previous_audit = getattr(app.state, "audit_event_store", None)
    previous_client = getattr(app.state, "mongo_client", None)
    app.state.mad_incident_store = incident_store
    app.state.audit_event_store = audit
    app.state.mongo_client = FakeMongoClient()
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        subject="operator-1", issuer="https://identity.example.test/",
        scopes=frozenset({"mad:read"}),
    )
    try:
        denied = TestClient(app).post(
            "/api/v1/mad/incidents/example-incident/transitions",
            json={"action": "resolve", "expected_version": 1},
        )
        assert denied.status_code == 403
        assert audit.events[-1]["outcome"] == "denied"

        asyncio.run(incident_store.record_alerts([{
            "id": "mad.execution.queue_backlog",
            "deduplication_key": "example-incident",
            "severity": "warning",
            "summary": "Queue is delayed.",
            "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
        }]))
        app.dependency_overrides[get_current_principal] = lambda: Principal(
            subject="operator-1", issuer="https://identity.example.test/",
            scopes=frozenset({"mad:incident:manage", "mad:read"}),
        )
        client = TestClient(app)
        listed = client.get("/api/v1/mad/incidents")
        assert listed.status_code == 200
        assert listed.json()["incidents"][0]["status"] == "firing"
        changed = client.post(
            "/api/v1/mad/incidents/example-incident/transitions",
            json={"action": "acknowledge", "expected_version": 1},
        )
        assert changed.status_code == 200
        assert changed.json()["incident"]["status"] == "acknowledged"
        assert audit.events[-1]["action"] == "mad.incident.acknowledge"
    finally:
        app.dependency_overrides.pop(get_current_principal, None)
        app.state.mad_incident_store = previous_incidents
        app.state.audit_event_store = previous_audit
        app.state.mongo_client = previous_client


@pytest.mark.asyncio
@pytest.mark.parametrize("alert", [
    None,
    {
        "id": "mad.execution.bad/id",
        "deduplication_key": "invalid-alert-id",
        "severity": "warning",
        "summary": "Invalid id.",
        "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
    },
    {
        "id": "mad.execution.path",
        "deduplication_key": "invalid-runbook-path",
        "severity": "warning",
        "summary": "Invalid path.",
        "runbook": "docs/runbooks/../../secrets.md",
    },
])
async def test_incident_store_rejects_malformed_alert_metadata(alert):
    store = MongoMadIncidentStore(IncidentCollection())
    with pytest.raises(MadIncidentValidationError):
        await store.record_alerts([alert])


@pytest.mark.asyncio
async def test_incident_store_redacts_secrets_and_normalizes_control_characters():
    collection = IncidentCollection()
    store = MongoMadIncidentStore(collection)
    secret = "Bearer " + ("s" * 40)
    await store.record_alerts([{
        "id": "mad.execution.redaction",
        "deduplication_key": "execution-redaction-check",
        "severity": "warning",
        "summary": "Provider failed:\n" + secret + "\x00 retry safely.",
        "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
    }])
    incident = await collection.find_one({"_id": "execution-redaction-check"})
    assert secret not in incident["summary"]
    assert "[REDACTED]" in incident["summary"]
    assert "\x00" not in incident["summary"]
    assert "\n" not in incident["summary"]


@pytest.mark.asyncio
@pytest.mark.parametrize("limit", [True, False, 0, 201, 1.5, "10"])
async def test_incident_list_rejects_non_integer_or_out_of_range_limits(limit):
    store = MongoMadIncidentStore(IncidentCollection())
    with pytest.raises(MadIncidentValidationError, match="page size"):
        await store.list_incidents(limit=limit)


@pytest.mark.asyncio
@pytest.mark.parametrize("include_resolved", [None, 0, 1, "false", []])
async def test_incident_list_requires_boolean_resolved_filter(include_resolved):
    store = MongoMadIncidentStore(IncidentCollection())
    with pytest.raises(MadIncidentValidationError, match="filter"):
        await store.list_incidents(include_resolved=include_resolved)


@pytest.mark.asyncio
@pytest.mark.parametrize("action", [None, [], {}, 1])
async def test_incident_transition_rejects_non_string_action_without_type_error(action):
    store = MongoMadIncidentStore(IncidentCollection())
    with pytest.raises(MadIncidentValidationError, match="action"):
        await store.transition(
            incident_id="missing-incident", action=action,
            actor="operator-1", expected_version=1,
        )



@pytest.mark.asyncio
@pytest.mark.parametrize("corrupt_status", [None, 1, [], {}, {"status": "firing"}])
async def test_alert_observation_rejects_non_string_persisted_status(corrupt_status):
    collection = IncidentCollection()
    collection.documents["corrupt-incident-state"] = {
        "_id": "corrupt-incident-state",
        "version": 1,
        "status": corrupt_status,
        "severity": "warning",
        "summary": "Existing summary.",
        "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
        "updated_at": None,
    }
    store = MongoMadIncidentStore(collection)
    with pytest.raises(MadIncidentValidationError, match="Stored incident state"):
        await store.record_alerts([{
            "id": "mad.execution.corrupt_state",
            "deduplication_key": "corrupt-incident-state",
            "severity": "critical",
            "summary": "New observation.",
            "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
        }])


@pytest.mark.asyncio
@pytest.mark.parametrize("corrupt_status", [None, 1, [], {}, {"status": "firing"}, "unknown"])
async def test_incident_transition_rejects_corrupt_persisted_status(corrupt_status):
    collection = IncidentCollection()
    collection.documents["corrupt-transition-state"] = {
        "_id": "corrupt-transition-state",
        "version": 1,
        "status": corrupt_status,
        "assignee": None,
        "history": [],
        "updated_at": None,
    }
    store = MongoMadIncidentStore(collection)
    with pytest.raises(MadIncidentValidationError, match="Stored incident state"):
        await store.transition(
            incident_id="corrupt-transition-state", action="resolve",
            actor="operator-1", expected_version=1,
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("corrupt_version", [None, True, 0, -1, 1.5, "1"])
async def test_incident_transition_rejects_corrupt_persisted_version(corrupt_version):
    collection = IncidentCollection()
    collection.documents["corrupt-transition-version"] = {
        "_id": "corrupt-transition-version",
        "version": corrupt_version,
        "status": "firing",
        "assignee": None,
        "history": [],
        "updated_at": None,
    }
    store = MongoMadIncidentStore(collection)
    with pytest.raises(MadIncidentValidationError, match="Stored incident state"):
        await store.transition(
            incident_id="corrupt-transition-version", action="resolve",
            actor="operator-1", expected_version=1,
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("corrupt_history", [None, "not-a-list", 7, {"event": "opened"}])
async def test_incident_transition_rejects_corrupt_persisted_history(corrupt_history):
    collection = IncidentCollection()
    collection.documents["corrupt-transition-history"] = {
        "_id": "corrupt-transition-history",
        "version": 1,
        "status": "firing",
        "history": corrupt_history,
        "updated_at": None,
    }
    store = MongoMadIncidentStore(collection)
    with pytest.raises(MadIncidentValidationError, match="Stored incident state"):
        await store.transition(
            incident_id="corrupt-transition-history", action="resolve",
            actor="operator-1", expected_version=1,
        )
    assert collection.documents["corrupt-transition-history"]["status"] == "firing"


@pytest.mark.asyncio
async def test_incident_transition_initializes_missing_legacy_history():
    collection = IncidentCollection()
    collection.documents["legacy-transition-history"] = {
        "_id": "legacy-transition-history",
        "version": 1,
        "status": "firing",
        "updated_at": None,
    }
    store = MongoMadIncidentStore(collection)
    incident = await store.transition(
        incident_id="legacy-transition-history", action="resolve",
        actor="operator-1", expected_version=1,
    )
    assert incident["status"] == "resolved"
    assert incident["history"][-1]["action"] == "resolve"


@pytest.mark.asyncio
@pytest.mark.parametrize("corrupt_history", [None, "not-a-list", 7, {"event": "opened"}])
async def test_alert_observation_rejects_corrupt_persisted_history(corrupt_history):
    collection = IncidentCollection()
    collection.documents["corrupt-alert-history"] = {
        "_id": "corrupt-alert-history",
        "version": 1,
        "status": "firing",
        "history": corrupt_history,
        "updated_at": None,
    }
    store = MongoMadIncidentStore(collection)
    with pytest.raises(MadIncidentValidationError, match="Stored incident state"):
        await store.record_alerts([{
            "id": "mad.execution.queue_backlog",
            "deduplication_key": "corrupt-alert-history",
            "severity": "warning",
            "summary": "Queue is delayed.",
            "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
        }])
    assert collection.documents["corrupt-alert-history"]["version"] == 1

@pytest.mark.asyncio
@pytest.mark.parametrize("event", [
    None,
    {},
    {"action": "unknown", "actor": "system", "at": datetime.now(timezone.utc), "version": 1},
    {"action": "resolve", "actor": [], "at": datetime.now(timezone.utc), "version": 1},
    {"action": "resolve", "actor": "system", "at": None, "version": 1},
    {"action": "resolve", "actor": "system", "at": datetime.now(timezone.utc), "version": True},
    {"action": "resolve", "actor": "system", "at": datetime.now(timezone.utc), "version": 0},
    {"action": "assign", "actor": "system", "at": datetime.now(timezone.utc), "version": 2, "assignee": []},
    {"action": "resolve", "actor": "system", "at": datetime.now(timezone.utc), "version": 1, "unexpected": "field"},
])
async def test_incident_transition_rejects_malformed_history_entries(event):
    collection = IncidentCollection()
    collection.documents["corrupt-history-entry"] = {
        "_id": "corrupt-history-entry", "version": 1, "status": "firing",
        "history": [event], "updated_at": None,
    }
    store = MongoMadIncidentStore(collection)
    with pytest.raises(MadIncidentValidationError, match="Stored incident state"):
        await store.transition(
            incident_id="corrupt-history-entry", action="resolve",
            actor="operator-1", expected_version=1,
        )
    assert collection.documents["corrupt-history-entry"]["status"] == "firing"


@pytest.mark.asyncio
@pytest.mark.parametrize("versions", [[2, 1], [1, 1], [1, 3, 2]])
async def test_incident_transition_rejects_non_monotonic_persisted_history_versions(versions):
    collection = IncidentCollection()
    now = datetime.now(timezone.utc)
    collection.documents["non-monotonic-history"] = {
        "_id": "non-monotonic-history",
        "version": 3,
        "status": "firing",
        "history": [
            {"action": "opened", "actor": "system", "at": now, "version": version}
            for version in versions
        ],
        "updated_at": now,
    }
    store = MongoMadIncidentStore(collection)
    with pytest.raises(MadIncidentValidationError, match="Stored incident state"):
        await store.transition(
            incident_id="non-monotonic-history", action="resolve",
            actor="operator-1", expected_version=3,
        )
    assert collection.documents["non-monotonic-history"]["status"] == "firing"


@pytest.mark.asyncio
async def test_incident_observation_rejects_oversized_persisted_history():
    collection = IncidentCollection()
    valid_event = {
        "action": "opened", "actor": "system",
        "at": datetime.now(timezone.utc), "version": 1,
    }
    collection.documents["oversized-history"] = {
        "_id": "oversized-history", "version": 1, "status": "firing",
        "history": [valid_event] * 201, "updated_at": None,
    }
    store = MongoMadIncidentStore(collection)
    with pytest.raises(MadIncidentValidationError, match="Stored incident state"):
        await store.record_alerts([{
            "id": "mad.execution.queue_backlog",
            "deduplication_key": "oversized-history",
            "severity": "warning",
            "summary": "Queue is delayed.",
            "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
        }])



@pytest.mark.asyncio
async def test_incident_store_prevalidates_entire_alert_batch_before_any_write():
    collection = IncidentCollection()
    store = MongoMadIncidentStore(collection)
    valid = {
        "id": "mad.execution.queue_backlog",
        "deduplication_key": "execution-queue-backlog",
        "severity": "warning",
        "summary": "Queue is delayed.",
        "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
    }
    invalid = {
        "id": "mad.execution.invalid",
        "deduplication_key": "execution-invalid",
        "severity": "critical",
        "summary": "Invalid later alert.",
        "runbook": "../outside/runbook.md",
    }

    with pytest.raises(MadIncidentValidationError, match="runbook"):
        await store.record_alerts([valid, invalid])

    assert collection.documents == {}


@pytest.mark.asyncio
async def test_incident_store_rejects_non_object_later_alert_before_any_write():
    collection = IncidentCollection()
    store = MongoMadIncidentStore(collection)
    valid = {
        "id": "mad.execution.queue_backlog",
        "deduplication_key": "execution-queue-backlog",
        "severity": "warning",
        "summary": "Queue is delayed.",
        "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
    }

    with pytest.raises(MadIncidentValidationError, match="entry"):
        await store.record_alerts([valid, None])

    assert collection.documents == {}


@pytest.mark.asyncio
@pytest.mark.parametrize("history_versions,stored_version", [
    ([1], 2),
    ([1, 2], 3),
    ([2, 3], 4),
])
async def test_incident_transition_rejects_history_that_does_not_reach_document_version(
    history_versions, stored_version,
):
    collection = IncidentCollection()
    now = datetime.now(timezone.utc)
    collection.documents["history-version-mismatch"] = {
        "_id": "history-version-mismatch",
        "version": stored_version,
        "status": "firing",
        "history": [
            {"action": "opened" if index == 0 else "alert_updated",
             "actor": "system", "at": now, "version": version}
            for index, version in enumerate(history_versions)
        ],
        "updated_at": now,
    }
    store = MongoMadIncidentStore(collection)
    with pytest.raises(MadIncidentValidationError, match="Stored incident state"):
        await store.transition(
            incident_id="history-version-mismatch", action="resolve",
            actor="operator-1", expected_version=stored_version,
        )
    assert collection.documents["history-version-mismatch"]["status"] == "firing"


@pytest.mark.asyncio
async def test_incident_transition_rejects_present_but_empty_history():
    collection = IncidentCollection()
    collection.documents["empty-present-history"] = {
        "_id": "empty-present-history", "version": 1, "status": "firing",
        "history": [], "updated_at": None,
    }
    store = MongoMadIncidentStore(collection)
    with pytest.raises(MadIncidentValidationError, match="Stored incident state"):
        await store.transition(
            incident_id="empty-present-history", action="resolve",
            actor="operator-1", expected_version=1,
        )

@pytest.mark.asyncio
async def test_incident_transition_rejects_version_that_cannot_be_incremented():
    maximum = (1 << 63) - 1
    collection = IncidentCollection()
    now = datetime.now(timezone.utc)
    collection.documents["max-version-transition"] = {
        "_id": "max-version-transition", "version": maximum, "status": "firing",
        "history": [{
            "action": "opened", "actor": "system", "at": now, "version": maximum,
        }],
        "updated_at": now,
    }
    store = MongoMadIncidentStore(collection)

    with pytest.raises(MadIncidentValidationError, match="Expected incident version"):
        await store.transition(
            incident_id="max-version-transition", action="resolve",
            actor="operator-1", expected_version=maximum,
        )

    assert collection.documents["max-version-transition"]["version"] == maximum
    assert collection.documents["max-version-transition"]["status"] == "firing"


@pytest.mark.asyncio
async def test_alert_observation_rejects_version_overflow_before_update():
    maximum = (1 << 63) - 1
    collection = IncidentCollection()
    now = datetime.now(timezone.utc)
    collection.documents["max-version-alert"] = {
        "_id": "max-version-alert", "version": maximum, "status": "resolved",
        "severity": "warning", "summary": "Queue is delayed.",
        "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
        "history": [{
            "action": "opened", "actor": "system", "at": now, "version": maximum,
        }],
        "updated_at": now,
    }
    store = MongoMadIncidentStore(collection)

    with pytest.raises(MadIncidentValidationError, match="cannot be incremented"):
        await store.record_alerts([{
            "id": "mad.execution.queue_backlog",
            "deduplication_key": "max-version-alert",
            "severity": "warning",
            "summary": "Queue is delayed.",
            "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
        }])

    assert collection.documents["max-version-alert"]["version"] == maximum
    assert collection.documents["max-version-alert"]["status"] == "resolved"
