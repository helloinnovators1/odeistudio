from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from odei_api.services import nexus_tool_execution_journal as module
from odei_api.services.nexus_tool_execution_journal import (
    MongoNexusToolExecutionJournal,
    NexusToolJournalError,
)


def _matches(row, query):
    for key, value in query.items():
        if key == "$or":
            if not any(_matches(row, clause) for clause in value):
                return False
        elif isinstance(value, dict):
            actual = row.get(key)
            if "$lte" in value and (actual is None or actual > value["$lte"]):
                return False
            if "$gt" in value and (actual is None or actual <= value["$gt"]):
                return False
        elif row.get(key) != value:
            return False
    return True


class Cursor:
    def __init__(self, rows):
        self.rows = rows

    def sort(self, key, direction):
        self.rows.sort(key=lambda row: row[key], reverse=direction < 0)
        return self

    def limit(self, count):
        self.rows = self.rows[:count]
        return self

    async def to_list(self, length):
        return self.rows[:length]


class Collection:
    def __init__(self):
        self.rows = []
        self.indexes = []

    async def create_index(self, keys, **kwargs):
        self.indexes.append((keys, kwargs))
        return "index"

    async def insert_one(self, row):
        if any(
            all(existing.get(key) == row.get(key) for key in (
                "organization_id", "project_id", "owner_issuer",
                "owner_subject", "run_id", "tool_call_id",
            ))
            for existing in self.rows
        ):
            from pymongo.errors import DuplicateKeyError
            raise DuplicateKeyError("duplicate tool call")
        self.rows.append(dict(row))
        return SimpleNamespace(inserted_id=row["_id"])

    async def find_one(self, query):
        row = next((row for row in self.rows if _matches(row, query)), None)
        return dict(row) if row is not None else None

    def find(self, query, projection=None):
        rows = [
            {key: value for key, value in row.items()
             if not (projection or {}).get(key)}
            for row in self.rows if _matches(row, query)
        ]
        return Cursor(rows)

    async def find_one_and_update(self, query, update, return_document=None):
        row = next((row for row in self.rows if _matches(row, query)), None)
        if row is None:
            return None
        row.update(update.get("$set", {}))
        for key, amount in update.get("$inc", {}).items():
            row[key] = row.get(key, 0) + amount
        return dict(row)

    async def update_many(self, query, update):
        changed = 0
        for row in self.rows:
            if _matches(row, query):
                row.update(update.get("$set", {}))
                for key, amount in update.get("$inc", {}).items():
                    row[key] = row.get(key, 0) + amount
                changed += 1
        return SimpleNamespace(modified_count=changed)


@pytest.fixture
def journal(monkeypatch):
    monkeypatch.setattr(
        module, "encrypt_agent_checkpoint",
        lambda payload, **_scope: {"ciphertext": json.dumps(payload)},
    )
    monkeypatch.setattr(
        module, "decrypt_agent_checkpoint",
        lambda encrypted, **_scope: json.loads(encrypted["ciphertext"]),
    )
    return MongoNexusToolExecutionJournal(Collection())


def scope(**overrides):
    value = {
        "organization_id": "org-1", "project_id": "project-1",
        "owner_issuer": "https://identity.example", "owner_subject": "user-1",
        "run_id": "run-1",
    }
    value.update(overrides)
    return value


@pytest.mark.asyncio
async def test_tool_intent_is_encrypted_idempotent_and_argument_bound(journal):
    await journal.initialize()
    prepared = await journal.prepare(
        tool_call_id="call-1", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    row = journal._collection.rows[0]
    assert "arguments" not in row
    assert row["encrypted_payload"]
    repeated = await journal.prepare(
        tool_call_id="call-1", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    assert repeated["journal_id"] == prepared["journal_id"]
    with pytest.raises(NexusToolJournalError):
        await journal.prepare(
            tool_call_id="call-1", tool_name="workspace.read_file",
            arguments={"path": "src/other.py"}, **scope(),
        )


@pytest.mark.asyncio
async def test_tool_dispatch_requires_prepared_state_and_fenced_completion(journal):
    prepared = await journal.prepare(
        tool_call_id="call-2", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    lease = await journal.begin_dispatch(
        tool_call_id="call-2", expected_version=prepared["version"],
        worker_id="worker-a", **scope(),
    )
    completed = await journal.complete(
        tool_call_id="call-2", lease_token=lease["lease_token"],
        expected_version=lease["version"], result={"content": "safe"},
        **scope(),
    )
    assert completed["status"] == "succeeded"
    loaded = await journal.load(tool_call_id="call-2", **scope())
    assert loaded[1]["result"] == {"content": "safe"}
    with pytest.raises(NexusToolJournalError):
        await journal.begin_dispatch(
            tool_call_id="call-2", expected_version=lease["version"],
            worker_id="worker-b", **scope(),
        )


@pytest.mark.asyncio
async def test_expired_inflight_tool_call_requires_reconciliation_not_replay(journal):
    prepared = await journal.prepare(
        tool_call_id="call-3", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    lease = await journal.begin_dispatch(
        tool_call_id="call-3", expected_version=prepared["version"],
        worker_id="worker-a", lease_seconds=5, **scope(),
    )
    journal._collection.rows[0]["lease_expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
    assert await journal.reconcile_expired_dispatches() == 1
    loaded = await journal.load(tool_call_id="call-3", **scope())
    assert loaded[0]["status"] == "reconciliation_required"
    with pytest.raises(NexusToolJournalError):
        await journal.complete(
            tool_call_id="call-3", lease_token=lease["lease_token"],
            expected_version=lease["version"], result={"content": "stale"},
            **scope(),
        )


@pytest.mark.asyncio
async def test_tool_journal_isolated_by_exact_run_principal_and_project(journal):
    await journal.prepare(
        tool_call_id="call-4", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    assert await journal.load(tool_call_id="call-4", **scope(owner_subject="other-user")) is None
    assert await journal.load(tool_call_id="call-4", **scope(project_id="other-project")) is None



@pytest.mark.asyncio
async def test_journal_listing_is_owner_scoped_and_metadata_only(journal):
    await journal.prepare(
        tool_call_id="call-list-a", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    await journal.prepare(
        tool_call_id="call-list-b", tool_name="workspace.read_file",
        arguments={"path": "src/other.py"}, **scope(),
    )
    items = await journal.list_for_owner(
        organization_id="org-1", project_id="project-1",
        owner_issuer="https://identity.example", owner_subject="user-1",
        status="prepared", limit=10,
    )
    assert {item["tool_call_id"] for item in items} == {"call-list-a", "call-list-b"}
    assert all("run_id" in item and "arguments" not in item for item in items)
    assert await journal.list_for_owner(
        organization_id="org-1", project_id="project-1",
        owner_issuer="https://identity.example", owner_subject="other-user",
    ) == []



@pytest.mark.asyncio
async def test_operator_skip_transitions_only_prepared_or_reconciliation_required_intents(journal):
    await journal.prepare(
        tool_call_id="call-skip-prepared", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    skipped_prepared = await journal.abandon_prepared(
        tool_call_id="call-skip-prepared", **scope(),
    )
    assert skipped_prepared["status"] == "failed"
    assert journal._collection.rows[0]["error_code"] == "OPERATOR_SKIPPED_UNDISPATCHED"

    uncertain = await journal.prepare(
        tool_call_id="call-skip-uncertain", tool_name="workspace.read_file",
        arguments={"path": "src/other.py"}, **scope(),
    )
    lease = await journal.begin_dispatch(
        tool_call_id="call-skip-uncertain", expected_version=uncertain["version"],
        worker_id="worker-a", **scope(),
    )
    row = next(row for row in journal._collection.rows if row["tool_call_id"] == "call-skip-uncertain")
    row.update({
        "status": "reconciliation_required", "lease_token": None,
        "lease_expires_at": None, "version": lease["version"] + 1,
    })
    skipped_uncertain = await journal.skip_reconciliation_required(
        tool_call_id="call-skip-uncertain", **scope(),
    )
    assert skipped_uncertain["status"] == "failed"
    assert row["error_code"] == "OPERATOR_SKIPPED_UNCERTAIN"

    with pytest.raises(NexusToolJournalError):
        await journal.skip_reconciliation_required(
            tool_call_id="call-skip-prepared", **scope(),
        )


@pytest.mark.parametrize("payload", [
    [],
    {"tool_call_id": "call-corrupt", "tool_name": "workspace.read_file"},
    {"tool_call_id": "call-corrupt", "tool_name": "workspace.read_file", "arguments": []},
    {"tool_call_id": "call-corrupt", "tool_name": "workspace.read_file", "arguments": {"path": "x"}, "extra": "unexpected"},
])
def test_authenticated_journal_payload_shape_errors_fail_closed(journal, monkeypatch, payload):
    monkeypatch.setattr(module, "decrypt_agent_checkpoint", lambda *_args, **_kwargs: payload)
    document = {
        "encrypted_payload": {"ciphertext": "opaque"},
        "tool_call_id": "call-corrupt",
        "tool_name": "workspace.read_file",
        "arguments_sha256": "0" * 64,
    }
    with pytest.raises(NexusToolJournalError):
        journal._decrypt(document, scope())


@pytest.mark.parametrize("field,value", [
    ("organization_id", {"$ne": None}),
    ("project_id", True),
    ("owner_issuer", "not-https://identity.example"),
    ("owner_subject", " user-1"),
])
@pytest.mark.asyncio
async def test_journal_owner_listing_rejects_untrusted_scope_values_before_query(
    journal, field, value
):
    owner = {
        "organization_id": "org-1", "project_id": "project-1",
        "owner_issuer": "https://identity.example", "owner_subject": "user-1",
    }
    owner[field] = value
    with pytest.raises(ValueError):
        await journal.list_for_owner(**owner)


@pytest.mark.asyncio
async def test_journal_listing_fails_closed_on_corrupt_persisted_digest(journal):
    await journal.prepare(
        tool_call_id="call-corrupt", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    journal._collection.rows[0]["arguments_sha256"] = "not-a-digest"
    with pytest.raises(NexusToolJournalError, match="digest"):
        await journal.list_for_owner(
            organization_id="org-1", project_id="project-1",
            owner_issuer="https://identity.example", owner_subject="user-1",
        )


@pytest.mark.asyncio
async def test_journal_metadata_rejects_corrupt_lease_token(journal):
    await journal.prepare(
        tool_call_id="call-lease", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    await journal.begin_dispatch(
        tool_call_id="call-lease", expected_version=1, worker_id="worker-a", **scope(),
    )
    row = journal._collection.rows[0]
    row["lease_token"] = None
    with pytest.raises(NexusToolJournalError, match="lease metadata"):
        journal._metadata(row, include_lease=True)


@pytest.mark.parametrize("status", [[], {}, True])
@pytest.mark.asyncio
async def test_journal_listing_rejects_non_string_status(journal, status):
    with pytest.raises(ValueError, match="status"):
        await journal.list_for_owner(
            organization_id="org-1", project_id="project-1",
            owner_issuer="https://identity.example", owner_subject="user-1",
            status=status,
        )


@pytest.mark.asyncio
async def test_journal_dispatch_rejects_whitespace_padded_worker_id(journal):
    await journal.prepare(
        tool_call_id="call-worker", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    with pytest.raises(ValueError, match="worker_id"):
        await journal.begin_dispatch(
            tool_call_id="call-worker", expected_version=1,
            worker_id=" worker-a ", **scope(),
        )


@pytest.mark.asyncio
async def test_journal_metadata_rejects_lease_fields_for_non_dispatching_state(journal):
    await journal.prepare(
        tool_call_id="call-state", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    with pytest.raises(NexusToolJournalError, match="lease metadata"):
        journal._metadata(journal._collection.rows[0], include_lease=True)


@pytest.mark.asyncio
async def test_journal_metadata_rejects_lease_expiry_outside_dispatching_state(journal):
    await journal.prepare(
        tool_call_id="call-expiry", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    journal._collection.rows[0]["lease_expires_at"] = datetime.now(timezone.utc)
    with pytest.raises(NexusToolJournalError, match="outside dispatching state"):
        journal._metadata(journal._collection.rows[0])


@pytest.mark.asyncio
async def test_journal_metadata_rejects_lease_token_outside_dispatching_state(journal):
    await journal.prepare(
        tool_call_id="call-stale-token", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    journal._collection.rows[0]["lease_token"] = "stale-worker-token"
    with pytest.raises(NexusToolJournalError, match="outside dispatching state"):
        journal._metadata(journal._collection.rows[0])


@pytest.mark.parametrize("operation", [
    "prepare", "begin_dispatch", "complete", "fail",
    "abandon_prepared", "skip_reconciliation_required", "load",
])
@pytest.mark.asyncio
async def test_journal_rejects_untrusted_tool_call_id_before_database_queries(
    journal, operation
):
    bad_id = {"$ne": None}
    with pytest.raises(ValueError, match="tool_call_id"):
        if operation == "prepare":
            await journal.prepare(
                tool_call_id=bad_id, tool_name="workspace.read_file",
                arguments={"path": "src/main.py"}, **scope(),
            )
        elif operation == "begin_dispatch":
            await journal.begin_dispatch(
                tool_call_id=bad_id, expected_version=1, worker_id="worker-a", **scope(),
            )
        elif operation == "complete":
            await journal.complete(
                tool_call_id=bad_id, lease_token="lease-token",
                expected_version=1, result={"ok": True}, **scope(),
            )
        elif operation == "fail":
            await journal.fail(
                tool_call_id=bad_id, lease_token="lease-token",
                expected_version=1, error_code="TOOL_FAILED", **scope(),
            )
        elif operation == "abandon_prepared":
            await journal.abandon_prepared(tool_call_id=bad_id, **scope())
        elif operation == "skip_reconciliation_required":
            await journal.skip_reconciliation_required(tool_call_id=bad_id, **scope())
        else:
            await journal.load(tool_call_id=bad_id, **scope())


@pytest.mark.parametrize("tool_call_id", [" call-1", "call-1 ", ""])
@pytest.mark.asyncio
async def test_journal_rejects_untrimmed_or_empty_tool_call_ids(journal, tool_call_id):
    with pytest.raises(ValueError, match="tool_call_id"):
        await journal.load(tool_call_id=tool_call_id, **scope())

@pytest.mark.parametrize("lease_token", [" lease-token", "lease-token ", "x" * 129])
@pytest.mark.asyncio
async def test_journal_metadata_rejects_malformed_persisted_lease_tokens(journal, lease_token):
    prepared = await journal.prepare(
        tool_call_id="call-malformed-lease", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    await journal.begin_dispatch(
        tool_call_id="call-malformed-lease", expected_version=prepared["version"],
        worker_id="worker-a", **scope(),
    )
    row = journal._collection.rows[0]
    row["lease_token"] = lease_token
    with pytest.raises(NexusToolJournalError, match="lease metadata"):
        journal._metadata(row, include_lease=True)

@pytest.mark.asyncio
async def test_journal_listing_validates_dispatch_lease_without_exposing_token(journal):
    prepared = await journal.prepare(
        tool_call_id="call-list-dispatching", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    await journal.begin_dispatch(
        tool_call_id="call-list-dispatching", expected_version=prepared["version"],
        worker_id="worker-a", **scope(),
    )
    items = await journal.list_for_owner(
        organization_id="org-1", project_id="project-1",
        owner_issuer="https://identity.example", owner_subject="user-1",
        status="dispatching", limit=10,
    )
    assert len(items) == 1
    assert items[0]["status"] == "dispatching"
    assert "lease_token" not in items[0]

@pytest.mark.asyncio
async def test_tool_journal_rejects_non_json_and_oversized_results_without_completing_dispatch(
    journal,
):
    prepared = await journal.prepare(
        tool_call_id="call-bounded-result", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    lease = await journal.begin_dispatch(
        tool_call_id="call-bounded-result", expected_version=prepared["version"],
        worker_id="worker-a", **scope(),
    )

    with pytest.raises(ValueError, match="canonical JSON"):
        await journal.complete(
            tool_call_id="call-bounded-result", lease_token=lease["lease_token"],
            expected_version=lease["version"], result={"invalid": float("nan")},
            **scope(),
        )
    with pytest.raises(ValueError, match="journal limit"):
        await journal.complete(
            tool_call_id="call-bounded-result", lease_token=lease["lease_token"],
            expected_version=lease["version"], result={"content": "x" * (64 * 1024)},
            **scope(),
        )

    loaded = await journal.load(tool_call_id="call-bounded-result", **scope())
    assert loaded[0]["status"] == "dispatching"
    assert loaded[0]["version"] == lease["version"]



@pytest.mark.parametrize("payload", [
    {"nested": {1: "non-string-key"}},
    {"nested": ("tuple", "is not JSON")},
    {"nested": b"bytes are not JSON"},
])
def test_tool_result_rejects_python_values_that_json_would_coerce(journal, payload):
    with pytest.raises(ValueError, match="canonical JSON"):
        journal._validate_result(payload)


def test_tool_result_rejects_circular_references(journal):
    payload = []
    payload.append(payload)
    with pytest.raises(ValueError, match="canonical JSON"):
        journal._validate_result(payload)


def test_tool_result_rejects_excessive_nesting(journal):
    payload = None
    for _ in range(102):
        payload = [payload]
    with pytest.raises(ValueError, match="canonical JSON"):
        journal._validate_result(payload)

@pytest.mark.parametrize("arguments", [
    {"nested": {1: "non-string-key"}},
    {"nested": ("tuple", "is not JSON")},
    {"nested": b"bytes are not JSON"},
    {"nested": float("nan")},
])
def test_tool_argument_digest_rejects_python_values_that_json_would_coerce(arguments):
    with pytest.raises(ValueError, match="canonical JSON"):
        MongoNexusToolExecutionJournal._digest("workspace.read_file", arguments)


def test_tool_argument_digest_rejects_circular_references():
    arguments = {}
    arguments["self"] = arguments
    with pytest.raises(ValueError, match="canonical JSON"):
        MongoNexusToolExecutionJournal._digest("workspace.read_file", arguments)


def test_tool_argument_digest_rejects_excessive_nesting():
    value = None
    for _ in range(102):
        value = [value]
    with pytest.raises(ValueError, match="canonical JSON"):
        MongoNexusToolExecutionJournal._digest("workspace.read_file", {"nested": value})


class _StringSubclass(str):
    pass


class _DictSubclass(dict):
    pass


class _IntSubclass(int):
    pass


class _DateTimeSubclass(datetime):
    pass


def test_journal_digest_rejects_custom_json_container_and_string_subclasses():
    with pytest.raises(TypeError, match="JSON object"):
        MongoNexusToolExecutionJournal._digest(
            "workspace.read_file", _DictSubclass(path="src/main.py")
        )
    with pytest.raises(ValueError, match="tool_name"):
        MongoNexusToolExecutionJournal._digest(
            _StringSubclass("workspace.read_file"), {"path": "src/main.py"}
        )


@pytest.mark.asyncio
async def test_journal_rejects_custom_identity_and_lease_type_subclasses_before_database_access(
    journal,
):
    with pytest.raises(ValueError, match="run_id"):
        await journal.load(
            tool_call_id="call-1", **scope(run_id=_StringSubclass("run-1"))
        )
    with pytest.raises(ValueError, match="tool_call_id"):
        await journal.load(
            tool_call_id=_StringSubclass("call-1"), **scope()
        )
    with pytest.raises(ValueError, match="expected_version"):
        await journal.begin_dispatch(
            tool_call_id="call-1", expected_version=_IntSubclass(1),
            worker_id="worker-a", **scope(),
        )
    assert journal._collection.rows == []


@pytest.mark.asyncio
async def test_journal_rejects_custom_worker_lease_and_limit_types(journal):
    prepared = await journal.prepare(
        tool_call_id="call-exact-types", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    with pytest.raises(ValueError, match="worker_id"):
        await journal.begin_dispatch(
            tool_call_id="call-exact-types", expected_version=prepared["version"],
            worker_id=_StringSubclass("worker-a"), **scope(),
        )
    with pytest.raises(ValueError, match="lease_seconds"):
        await journal.begin_dispatch(
            tool_call_id="call-exact-types", expected_version=prepared["version"],
            worker_id="worker-a", lease_seconds=_IntSubclass(60), **scope(),
        )
    with pytest.raises(ValueError, match="limit"):
        await journal.list_for_owner(
            organization_id="org-1", project_id="project-1",
            owner_issuer="https://identity.example", owner_subject="user-1",
            limit=_IntSubclass(10),
        )
    assert (await journal.load(tool_call_id="call-exact-types", **scope()))[0]["status"] == "prepared"


@pytest.mark.asyncio
async def test_journal_metadata_rejects_custom_persisted_field_subclasses(journal):
    await journal.prepare(
        tool_call_id="call-metadata-subclass", tool_name="workspace.read_file",
        arguments={"path": "src/main.py"}, **scope(),
    )
    row = journal._collection.rows[0]
    row["status"] = _StringSubclass("prepared")
    with pytest.raises(NexusToolJournalError, match="identity"):
        journal._metadata(row)

    row["status"] = "prepared"
    row["version"] = _IntSubclass(row["version"])
    with pytest.raises(NexusToolJournalError, match="version"):
        journal._metadata(row)

    row["version"] = 1
    row["created_at"] = _DateTimeSubclass(2026, 12, 19, tzinfo=timezone.utc)
    with pytest.raises(NexusToolJournalError, match="timestamps"):
        journal._metadata(row)



def test_journal_decrypt_rejects_noncanonical_indexed_identity_types(journal):
    class CustomString(str):
        pass

    async def scenario():
        await journal.prepare(
            tool_call_id="call-indexed-types", tool_name="workspace.read_file",
            arguments={"path": "src/main.py"}, **scope(),
        )
        row = dict(journal._collection.rows[0])
        row["tool_call_id"] = CustomString(row["tool_call_id"])
        with pytest.raises(NexusToolJournalError, match="tool_call_id"):
            journal._decrypt(row, scope())

        row = dict(journal._collection.rows[0])
        row["arguments_sha256"] = CustomString(row["arguments_sha256"])
        with pytest.raises(NexusToolJournalError, match="indexed argument digest"):
            journal._decrypt(row, scope())

    import asyncio
    asyncio.run(scenario())
