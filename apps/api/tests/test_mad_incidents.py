import asyncio
from copy import deepcopy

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
@pytest.mark.parametrize("bad_alert", [
    None,
    [],
    {"deduplication_key": "incident-malformed", "id": [], "severity": "warning",
     "summary": "Alert", "runbook": "docs/runbooks/VALID.md"},
    {"deduplication_key": "incident-malformed", "severity": [],
     "summary": "Alert", "runbook": "docs/runbooks/VALID.md"},
    {"deduplication_key": "incident-malformed", "severity": "warning",
     "summary": "Alert", "runbook": "docs/runbooks/../../secrets.txt"},
    {"deduplication_key": "incident-malformed", "severity": "warning",
     "summary": "Alert", "runbook": "docs/runbooks\\..\\secrets.txt"},
])
async def test_record_alerts_rejects_malformed_records_and_unsafe_runbook_paths(bad_alert):
    store = MongoMadIncidentStore(IncidentCollection())
    with pytest.raises(MadIncidentValidationError):
        await store.record_alerts([bad_alert])
    assert store.collection.documents == {}


@pytest.mark.asyncio
@pytest.mark.parametrize("limit", [True, False, 0, 201, 1.5, "10"])
async def test_incident_list_rejects_non_integer_or_out_of_range_limits(limit):
    store = MongoMadIncidentStore(IncidentCollection())
    with pytest.raises(MadIncidentValidationError):
        await store.list_incidents(limit=limit)


@pytest.mark.asyncio
async def test_incident_list_rejects_non_boolean_resolved_filter_and_unhashable_action():
    store = MongoMadIncidentStore(IncidentCollection())
    with pytest.raises(MadIncidentValidationError):
        await store.list_incidents(include_resolved="yes")
    with pytest.raises(MadIncidentValidationError):
        await store.transition(
            incident_id="missing-incident", action=[], actor="operator-1",
            expected_version=1,
        )



@pytest.mark.asyncio
async def test_record_alerts_prevalidates_entire_batch_before_any_database_write():
    store = MongoMadIncidentStore(IncidentCollection())
    valid = {
        "id": "mad.execution.queue_backlog",
        "deduplication_key": "batch-valid-first",
        "severity": "warning",
        "summary": "Queue is delayed.",
        "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
    }
    invalid_later = {
        "id": "mad.execution.invalid",
        "deduplication_key": "batch-invalid-later",
        "severity": "warning",
        "summary": "Invalid runbook path.",
        "runbook": r"docs/runbooks\\..\\secrets.txt",
    }
    with pytest.raises(MadIncidentValidationError):
        await store.record_alerts([valid, invalid_later])
    assert store.collection.documents == {}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("stored_status", "stored_version"),
    [("unknown", 1), ("firing", True), ("firing", 0), ("firing", "1"), ("firing", 2**63 - 1), ("firing", 2**63), (None, 1)],
)
async def test_alert_observation_fails_closed_on_corrupt_persisted_incident_state(stored_status, stored_version):
    collection = IncidentCollection()
    collection.documents["persisted-corrupt"] = {
        "_id": "persisted-corrupt", "status": stored_status, "version": stored_version,
    }
    store = MongoMadIncidentStore(collection)
    alert = {
        "id": "mad.execution.queue_backlog",
        "deduplication_key": "persisted-corrupt",
        "severity": "warning",
        "summary": "Queue is delayed.",
        "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
    }
    with pytest.raises(MadIncidentConflict, match="Persisted incident state is invalid"):
        await store.record_alerts([alert])
    assert collection.documents["persisted-corrupt"]["version"] == stored_version


@pytest.mark.asyncio
@pytest.mark.parametrize(("stored_status", "stored_version"), [("unknown", 1), ("firing", True), ("firing", 0), ("firing", "1"), (None, 1)])
async def test_incident_transition_fails_closed_on_corrupt_persisted_state(stored_status, stored_version):
    collection = IncidentCollection()
    collection.documents["persisted-corrupt"] = {"_id": "persisted-corrupt", "status": stored_status, "version": stored_version}
    store = MongoMadIncidentStore(collection)
    with pytest.raises(MadIncidentConflict, match="Persisted incident state is invalid"):
        await store.transition(
            incident_id="persisted-corrupt", action="resolve",
            actor="operator-1", expected_version=1,
        )
    assert collection.documents["persisted-corrupt"]["version"] == stored_version


@pytest.mark.asyncio
@pytest.mark.parametrize("stored_status", [[], {}, 1, True])
async def test_corrupt_non_string_incident_status_fails_closed_without_type_error(stored_status):
    collection = IncidentCollection()
    collection.documents["persisted-corrupt"] = {"_id": "persisted-corrupt", "status": stored_status, "version": 1}
    store = MongoMadIncidentStore(collection)
    with pytest.raises(MadIncidentConflict, match="Persisted incident state is invalid"):
        await store.transition(
            incident_id="persisted-corrupt", action="resolve",
            actor="operator-1", expected_version=1,
        )


@pytest.mark.asyncio
async def test_incident_listing_rejects_corrupt_persisted_records():
    collection = IncidentCollection()
    collection.documents["persisted-corrupt"] = {
        "_id": "persisted-corrupt", "status": "unknown", "version": 1,
        "updated_at": 0,
    }
    store = MongoMadIncidentStore(collection)
    with pytest.raises(MadIncidentConflict, match="Persisted incident state is invalid"):
        await store.list_incidents()


class RacingIncidentCollection(IncidentCollection):
    def __init__(self):
        super().__init__()
        self.race_next_update = False

    async def update_one(self, query, update, session=None):
        if self.race_next_update:
            self.race_next_update = False
            current = self.documents[query["_id"]]
            current["version"] += 1
            current["summary"] = "Concurrent operator update."
        return await super().update_one(query, update, session=session)


@pytest.mark.asyncio
async def test_alert_observation_does_not_overwrite_concurrent_incident_transition():
    collection = RacingIncidentCollection()
    store = MongoMadIncidentStore(collection)
    original = {
        "id": "mad.execution.queue_backlog",
        "deduplication_key": "cas-active-incident",
        "severity": "warning",
        "summary": "Original summary.",
        "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
    }
    await store.record_alerts([original])
    collection.race_next_update = True
    changed = {**original, "summary": "Stale observation must not overwrite operator data."}
    with pytest.raises(MadIncidentConflict, match="changed during alert observation"):
        await store.record_alerts([changed])
    assert collection.documents["cas-active-incident"]["summary"] == "Concurrent operator update."


@pytest.mark.asyncio
async def test_reopened_alert_observation_uses_version_cas():
    collection = RacingIncidentCollection()
    store = MongoMadIncidentStore(collection)
    alert = {
        "id": "mad.execution.failure_burst",
        "deduplication_key": "cas-resolved-incident",
        "severity": "warning",
        "summary": "Failure burst.",
        "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
    }
    await store.record_alerts([alert])
    await store.transition(
        incident_id="cas-resolved-incident", action="resolve",
        actor="operator-1", expected_version=1,
    )
    collection.race_next_update = True
    with pytest.raises(MadIncidentConflict, match="changed during alert observation"):
        await store.record_alerts([{**alert, "summary": "Stale reopen observation."}])
    assert collection.documents["cas-resolved-incident"]["summary"] == "Concurrent operator update."


@pytest.mark.asyncio
async def test_non_object_persisted_incident_fails_closed():
    collection = IncidentCollection()
    collection.documents["persisted-corrupt"] = ["not", "a", "document"]
    store = MongoMadIncidentStore(collection)
    with pytest.raises(MadIncidentConflict, match="Persisted incident record is invalid"):
        await store.transition(
            incident_id="persisted-corrupt", action="resolve",
            actor="operator-1", expected_version=1,
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("expected_version", [True, 0, -1, 2**63 - 1, 2**63])
async def test_incident_transition_rejects_versions_that_cannot_be_safely_incremented(expected_version):
    store = MongoMadIncidentStore(IncidentCollection())
    with pytest.raises(MadIncidentValidationError, match="Expected incident version"):
        await store.transition(
            incident_id="missing-incident", action="resolve",
            actor="operator-1", expected_version=expected_version,
        )


@pytest.mark.asyncio
async def test_record_alerts_validates_entire_batch_before_persisting_any_alert():
    collection = IncidentCollection()
    store = MongoMadIncidentStore(collection)
    valid_alert = {
        "id": "mad.execution.queue_backlog",
        "deduplication_key": "execution-queue-backlog",
        "severity": "warning",
        "summary": "Queue is delayed.",
        "runbook": "docs/runbooks/MAD_EXECUTION_WORKERS.md",
    }
    invalid_alert = {
        "id": "mad.execution.bad_runbook",
        "deduplication_key": "execution-bad-runbook",
        "severity": "critical",
        "summary": "Malformed runbook.",
        "runbook": "docs/runbooks/../../secrets.txt",
    }

    with pytest.raises(MadIncidentValidationError, match="runbook"):
        await store.record_alerts([valid_alert, invalid_alert])

    assert collection.documents == {}
