from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from odei_api.services.governed_tool_approvals import MongoGovernedToolApprovalStore


class FakeSession:
    async def __aenter__(self):
        return self
    async def __aexit__(self, *_):
        return False
    async def start_transaction(self):
        return self


class FakeClient:
    def start_session(self):
        return FakeSession()


class FakeProjects:
    async def update_one(self, *_args, **_kwargs):
        return SimpleNamespace(matched_count=1)


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows
    def sort(self, *_args):
        return self
    def limit(self, count):
        self.rows = self.rows[:count]
        return self
    def __aiter__(self):
        self._iterator = iter(self.rows)
        return self
    async def __anext__(self):
        try:
            return next(self._iterator)
        except StopIteration:
            raise StopAsyncIteration


class Collection:
    def __init__(self):
        self.rows = {}
        self.indexes = []
    async def create_index(self, keys, **kwargs):
        self.indexes.append((keys, kwargs))
    async def insert_one(self, document, **_kwargs):
        self.rows[document["_id"]] = dict(document)
    async def find_one_and_update(self, query, update, **_kwargs):
        row = self.rows.get(query.get("_id") or query.get("approval_id"))
        if row is None:
            return None
        for key, expected in query.items():
            if key == "_id":
                continue
            if key == "$expr":
                field, server_now = expected["$gt"]
                assert field in {"$lease_expires_at", "$expires_at"} and server_now == "$$NOW"
                field_name = field[1:]
                if row.get(field_name) is None or row[field_name] <= datetime.now(timezone.utc):
                    return None
            elif isinstance(expected, dict) and "$gt" in expected:
                if row.get(key) is None or row[key] <= expected["$gt"]:
                    return None
            elif row.get(key) != expected:
                return None
        self._apply_update(row, update)
        return dict(row)

    @staticmethod
    def _expression(value, row, now):
        if value == "$$NOW":
            return now
        if isinstance(value, str) and value.startswith("$"):
            return row.get(value[1:])
        if isinstance(value, dict) and "$dateAdd" in value:
            spec = value["$dateAdd"]
            assert spec["startDate"] == "$$NOW" and spec["unit"] == "second"
            return now + timedelta(seconds=spec["amount"])
        if isinstance(value, dict) and "$add" in value:
            return sum(Collection._expression(item, row, now) for item in value["$add"])
        return value

    @staticmethod
    def _apply_update(row, update):
        now = datetime.now(timezone.utc)
        if isinstance(update, list):
            for stage in update:
                for key, value in stage.get("$set", {}).items():
                    row[key] = Collection._expression(value, row, now)
                unset = stage.get("$unset")
                if isinstance(unset, str):
                    row.pop(unset, None)
                elif isinstance(unset, dict):
                    for key in unset:
                        row.pop(key, None)
            return
        row.update(update.get("$set", {}))
        for key in update.get("$unset", {}):
            row.pop(key, None)
        for key, value in update.get("$inc", {}).items():
            row[key] = row.get(key, 0) + value
    def find(self, query):
        field, server_now = query["$expr"]["$lte"]
        assert field == "$lease_expires_at" and server_now == "$$NOW"
        now = datetime.now(timezone.utc)
        rows = [
            row for row in self.rows.values()
            if row.get("status") == query["status"]
            and row.get("lease_expires_at") is not None
            and row["lease_expires_at"] <= now
        ]
        return FakeCursor(rows)
    async def update_many(self, query, update):
        field, server_now = query["$expr"]["$lte"]
        assert field == "$lease_expires_at" and server_now == "$$NOW"
        now = datetime.now(timezone.utc)
        count = 0
        for row in self.rows.values():
            if (
                row.get("approval_id") in query["approval_id"]["$in"]
                and row.get("status") == query["status"]
                and row.get("lease_expires_at") is not None
                and row["lease_expires_at"] <= now
            ):
                self._apply_update(row, update)
                count += 1
        return SimpleNamespace(modified_count=count)


def values(**changes):
    result = {
        "organization_id": "org-1",
        "project_id": "project-1",
        "conversation_id": "conversation-1",
        "task_id": "task-1",
        "run_id": "run-1",
        "actor_issuer": "https://identity.example/",
        "actor_subject": "user-1",
        "tool_name": "run_diagnostics",
        "arguments_sha256": "a" * 64,
    }
    result.update(changes)
    return result


@pytest.mark.asyncio
async def test_approval_is_durable_scope_bound_and_one_use():
    collection = Collection()
    store = MongoGovernedToolApprovalStore(collection, FakeClient(), FakeProjects())
    await store.initialize()
    approval = await store.create(**values())
    assert approval["status"] == "pending"
    assert isinstance(approval["created_at"], datetime)
    assert approval["expires_at"] - approval["created_at"] == timedelta(seconds=300)
    assert len(collection.indexes) == 3

    assert await store.consume(
        approval_id=approval["approval_id"], **values(actor_subject="other")
    ) is None
    assert await store.consume(
        approval_id=approval["approval_id"], **values(conversation_id="other-conversation")
    ) is None
    assert await store.consume(
        approval_id=approval["approval_id"], **values(tool_name="delete_project")
    ) is None
    consumed = await store.consume(
        approval_id=approval["approval_id"], **values()
    )
    assert consumed["status"] == "consuming"
    assert isinstance(consumed["consumed_at"], datetime)
    assert consumed["lease_expires_at"] - consumed["consumed_at"] == timedelta(seconds=60)
    assert consumed["version"] == 2
    assert await store.consume(
        approval_id=approval["approval_id"], **values()
    ) is None

    finished = await store.finish(
        approval_id=approval["approval_id"],
        organization_id="org-1", project_id="project-1",
        claim_id=consumed["claim_id"], status="succeeded", result_sha256="b" * 64,
    )
    assert finished["status"] == "succeeded"
    assert isinstance(finished["finished_at"], datetime)
    assert finished["version"] == 3


@pytest.mark.asyncio
async def test_expired_approval_cannot_be_consumed():
    collection = Collection()
    store = MongoGovernedToolApprovalStore(collection, FakeClient(), FakeProjects())
    approval = await store.create(**values())
    collection.rows[approval["_id"]]["expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
    assert await store.consume(approval_id=approval["approval_id"], **values()) is None


@pytest.mark.asyncio
async def test_expired_consumption_lease_requires_recovery_and_is_not_requeued():
    collection = Collection()
    store = MongoGovernedToolApprovalStore(collection, FakeClient(), FakeProjects())
    approval = await store.create(**values())
    consumed = await store.consume(approval_id=approval["approval_id"], **values())
    assert consumed["status"] == "consuming"
    collection.rows[approval["_id"]]["lease_expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)

    assert await store.mark_expired_claims_for_recovery() == 1
    row = collection.rows[approval["_id"]]
    assert row["status"] == "recovery_required"
    assert isinstance(row["recovery_required_at"], datetime)
    assert "lease_expires_at" not in row
    assert await store.consume(approval_id=approval["approval_id"], **values()) is None


@pytest.mark.asyncio
async def test_invalid_binding_and_expiry_are_rejected():
    collection = Collection()
    store = MongoGovernedToolApprovalStore(collection, FakeClient(), FakeProjects())
    with pytest.raises(ValueError):
        await store.create(**values(arguments_sha256="not-a-digest"))
    with pytest.raises(ValueError):
        await store.create(**values(expires_in_seconds=True))

@pytest.mark.parametrize(
    "actor_issuer",
    [
        "http://identity.example",
        "https://",
        "https:///missing-host",
        "https://user:password@identity.example",
        "https://identity.example?tenant=other",
        "https://identity.example?",
        "https://identity.example#fragment",
        "https://identity.example#",
        "https://identity.example:invalid",
        "https://identity.example:99999",
        " https://identity.example",
        "https://identity.example\\\\attacker.example",
        "https://identity%2eexample",
        "https://identity.example\\n.evil",
    ],
)
@pytest.mark.asyncio
async def test_approval_rejects_malformed_or_noncanonical_issuer_before_persistence(
    actor_issuer,
):
    collection = Collection()
    store = MongoGovernedToolApprovalStore(collection, FakeClient(), FakeProjects())
    with pytest.raises(ValueError, match="actor_issuer"):
        await store.create(**values(actor_issuer=actor_issuer))
    assert collection.rows == {}


@pytest.mark.asyncio
async def test_concurrent_consumers_cannot_claim_the_same_approval():
    import asyncio

    collection = Collection()
    store = MongoGovernedToolApprovalStore(collection, FakeClient(), FakeProjects())
    approval = await store.create(**values())
    results = await asyncio.gather(
        store.consume(approval_id=approval["approval_id"], **values()),
        store.consume(approval_id=approval["approval_id"], **values()),
    )
    assert sum(result is not None for result in results) == 1


@pytest.mark.asyncio
async def test_completion_requires_the_exact_claim_id():
    collection = Collection()
    store = MongoGovernedToolApprovalStore(collection, FakeClient(), FakeProjects())
    approval = await store.create(**values())
    consumed = await store.consume(approval_id=approval["approval_id"], **values())
    wrong = await store.finish(
        approval_id=approval["approval_id"], claim_id="0" * 32,
        organization_id="org-1", project_id="project-1",
        status="succeeded", result_sha256="b" * 64,
    )
    assert wrong is None
    correct = await store.finish(
        approval_id=approval["approval_id"], claim_id=consumed["claim_id"],
        organization_id="org-1", project_id="project-1",
        status="succeeded", result_sha256="b" * 64,
    )
    assert correct["status"] == "succeeded"

@pytest.mark.parametrize("approval_id", [None, 7, [], "not-an-id", "a" * 31, "A" * 32])
@pytest.mark.parametrize("status", ["succeeded"])
@pytest.mark.asyncio
async def test_finish_rejects_noncanonical_approval_identifier_before_store_access(
    approval_id, status,
):
    collection = Collection()
    store = MongoGovernedToolApprovalStore(collection, FakeClient(), FakeProjects())
    with pytest.raises(ValueError, match="approval identifier"):
        await store.finish(
            approval_id=approval_id, claim_id="c" * 32,
            organization_id="org-1", project_id="project-1",
            status=status, result_sha256="b" * 64,
        )
    assert collection.rows == {}


@pytest.mark.parametrize("status", [None, 7, True, [], {}, "pending", "CONSUMING"])
@pytest.mark.asyncio
async def test_finish_rejects_non_string_or_nonterminal_status_without_store_access(status):
    collection = Collection()
    store = MongoGovernedToolApprovalStore(collection, FakeClient(), FakeProjects())
    with pytest.raises(ValueError, match="final status"):
        await store.finish(
            approval_id="a" * 32, claim_id="c" * 32,
            organization_id="org-1", project_id="project-1",
            status=status, result_sha256="b" * 64,
        )
    assert collection.rows == {}


@pytest.mark.asyncio
async def test_completion_is_bound_to_the_original_organization_and_project():
    collection = Collection()
    store = MongoGovernedToolApprovalStore(collection, FakeClient(), FakeProjects())
    approval = await store.create(**values())
    consumed = await store.consume(approval_id=approval["approval_id"], **values())

    wrong_organization = await store.finish(
        approval_id=approval["approval_id"], claim_id=consumed["claim_id"],
        organization_id="org-other", project_id="project-1",
        status="succeeded", result_sha256="b" * 64,
    )
    wrong_project = await store.finish(
        approval_id=approval["approval_id"], claim_id=consumed["claim_id"],
        organization_id="org-1", project_id="project-other",
        status="succeeded", result_sha256="b" * 64,
    )

    assert wrong_organization is None
    assert wrong_project is None
    assert collection.rows[approval["_id"]]["status"] == "consuming"


@pytest.mark.asyncio
async def test_recovered_expired_claim_cannot_be_completed_by_stale_worker():
    collection = Collection()
    store = MongoGovernedToolApprovalStore(collection, FakeClient(), FakeProjects())
    approval = await store.create(**values())
    consumed = await store.consume(approval_id=approval["approval_id"], **values())
    collection.rows[approval["_id"]]["lease_expires_at"] = (
        datetime.now(timezone.utc) - timedelta(seconds=1)
    )

    assert await store.mark_expired_claims_for_recovery() == 1
    stale_completion = await store.finish(
        approval_id=approval["approval_id"], claim_id=consumed["claim_id"],
        organization_id="org-1", project_id="project-1",
        status="succeeded", result_sha256="b" * 64,
    )

    assert stale_completion is None
    assert collection.rows[approval["_id"]]["status"] == "recovery_required"


@pytest.mark.asyncio
async def test_expired_claim_cannot_finish_before_recovery_sweeper_runs():
    collection = Collection()
    store = MongoGovernedToolApprovalStore(collection, FakeClient(), FakeProjects())
    approval = await store.create(**values())
    consumed = await store.consume(approval_id=approval["approval_id"], **values())
    collection.rows[approval["_id"]]["lease_expires_at"] = (
        datetime.now(timezone.utc) - timedelta(seconds=1)
    )

    stale_completion = await store.finish(
        approval_id=approval["approval_id"], claim_id=consumed["claim_id"],
        organization_id="org-1", project_id="project-1",
        status="succeeded", result_sha256="b" * 64,
    )

    assert stale_completion is None
    assert collection.rows[approval["_id"]]["status"] == "consuming"


@pytest.mark.parametrize("claim_id", [None, 7, [], "not-a-claim", "c" * 31, "C" * 32])
@pytest.mark.asyncio
async def test_finish_rejects_noncanonical_claim_identifier_before_store_access(claim_id):
    collection = Collection()
    store = MongoGovernedToolApprovalStore(collection, FakeClient(), FakeProjects())
    with pytest.raises(ValueError, match="claim identifier"):
        await store.finish(
            approval_id="a" * 32, claim_id=claim_id,
            organization_id="org-1", project_id="project-1",
            status="succeeded", result_sha256="b" * 64,
        )
    assert collection.rows == {}


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"status": "succeeded"}, "requires a result digest"),
        ({"status": "succeeded", "result_sha256": "not-a-digest"}, "result_sha256"),
        ({"status": "failed", "failure_code": "bad code"}, "failure_code"),
        ({"status": "failed", "failure_code": "x" * 65}, "failure_code"),
    ],
)
@pytest.mark.asyncio
async def test_finish_rejects_invalid_terminal_evidence_before_store_access(kwargs, message):
    collection = Collection()
    store = MongoGovernedToolApprovalStore(collection, FakeClient(), FakeProjects())
    with pytest.raises(ValueError, match=message):
        await store.finish(
            approval_id="a" * 32, claim_id="c" * 32,
            organization_id="org-1", project_id="project-1",
            **kwargs,
        )
    assert collection.rows == {}
