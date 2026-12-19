import asyncio
import hashlib
import json
from types import SimpleNamespace

from fastapi import HTTPException
from pydantic import ValidationError
import pytest

from odei_api.services.governed_tool_registry import ToolApproval
from odei_api.services.nexus_tool_approvals import (
    ConsumeToolApproval,
    ToolApprovalDecision,
    ToolApprovalRequest,
    _digest,
    consume_approved_tool_action,
    resolve_approved_tool_action,
)


def test_tool_approval_request_is_strict_and_bounded():
    payload = ToolApprovalRequest(
        tool_name="workspace.write_file",
        tool_description="Write a file to the authorized workspace.",
        arguments={"path": "src/example.py", "content": "print('safe')"},
    )
    assert payload.tool_name == "workspace.write_file"
    with pytest.raises(ValidationError):
        ToolApprovalRequest(
            tool_name="workspace.write_file",
            tool_description="Write a file.",
            arguments={"path": "x", "unexpected": True},
            bypass_approval=True,
        )


def test_tool_approval_digest_binds_tool_name_and_canonical_arguments():
    args = {"path": "src/a.py", "content": "hello"}
    digest = _digest("workspace.write_file", args)
    assert digest == _digest("workspace.write_file", {"content": "hello", "path": "src/a.py"})
    assert digest != _digest("workspace.delete_file", args)
    assert digest != _digest("workspace.write_file", {"path": "src/a.py", "content": "changed"})
    expected = hashlib.sha256(
        json.dumps(
            {"tool_name": "workspace.write_file", "arguments": args},
            sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        ).encode()
    ).hexdigest()
    assert digest == expected


def test_tool_approval_digest_rejects_non_json_and_oversized_arguments():
    with pytest.raises(HTTPException) as non_json:
        _digest("workspace.write_file", {"value": float("nan")})
    assert non_json.value.status_code == 422
    with pytest.raises(HTTPException) as oversized:
        _digest("workspace.write_file", {"content": "x" * 20_000})
    assert oversized.value.status_code == 413

@pytest.mark.parametrize(
    "arguments",
    [
        {1: "integer-key"},
        {"value": ("tuple",)},
        {"value": b"bytes"},
        {"value": float("inf")},
    ],
)
def test_tool_approval_digest_rejects_noncanonical_python_values(arguments):
    with pytest.raises(HTTPException) as invalid:
        _digest("workspace.write_file", arguments)
    assert invalid.value.status_code == 422


def test_tool_approval_digest_rejects_circular_arguments():
    arguments = {}
    arguments["self"] = arguments
    with pytest.raises(HTTPException) as invalid:
        _digest("workspace.write_file", arguments)
    assert invalid.value.status_code == 422


def test_tool_approval_digest_rejects_excessive_nesting():
    arguments = {}
    current = arguments
    for _ in range(102):
        current["nested"] = {}
        current = current["nested"]
    with pytest.raises(HTTPException) as invalid:
        _digest("workspace.write_file", arguments)
    assert invalid.value.status_code == 422


def test_tool_approval_digest_rejects_dict_subclasses():
    class CustomArguments(dict):
        pass

    with pytest.raises(HTTPException) as invalid:
        _digest("workspace.write_file", CustomArguments(path="src/a.py"))
    assert invalid.value.status_code == 422


def test_tool_approval_digest_rejects_string_subclasses_as_tool_names():
    class CustomToolName(str):
        pass

    with pytest.raises(HTTPException) as invalid:
        _digest(CustomToolName("workspace.write_file"), {})
    assert invalid.value.status_code == 422


def test_tool_approval_digest_rejects_invalid_tool_names():
    with pytest.raises(HTTPException) as invalid:
        _digest("Workspace.Write_File", {})
    assert invalid.value.status_code == 422


@pytest.mark.parametrize("decision", ["approve", "deny"])
def test_tool_approval_decisions_are_explicit(decision):
    assert ToolApprovalDecision(expected_version=1, decision=decision).decision == decision


def test_tool_approval_decision_rejects_boolean_version():
    with pytest.raises(ValidationError):
        ToolApprovalDecision(expected_version=True, decision="approve")


def test_tool_approval_decision_and_consume_reject_unknown_fields():
    with pytest.raises(ValidationError):
        ToolApprovalDecision(expected_version=1, decision="approve", auto_execute=True)
    with pytest.raises(ValidationError):
        ConsumeToolApproval(tool_name="workspace.write_file", arguments={}, approved=True)
    with pytest.raises(ValidationError):
        ToolApprovalDecision(expected_version=1, decision="maybe")


class _EmptyApprovalCursor:
    def sort(self, *_args, **_kwargs):
        return self

    def limit(self, *_args, **_kwargs):
        return self

    async def to_list(self, *, length):
        return []


class _ApprovalLookupCollection:
    def find(self, query, _projection):
        self.query = query
        return _EmptyApprovalCursor()


def test_approval_resolution_requires_audited_decision():
    collection = _ApprovalLookupCollection()
    principal = SimpleNamespace(issuer="https://identity.example", subject="user-1")

    result = asyncio.run(resolve_approved_tool_action(
        collection,
        organization_id="org-1",
        project_id="project-1",
        principal=principal,
        tool_name="execution.run",
        arguments={"command": "safe-test"},
    ))

    assert result is None
    assert collection.query["status"] == "approved"
    assert collection.query["decision_audited"] is True


class _ApprovalConsumeCollection:
    async def find_one_and_update(self, query, *_args, **_kwargs):
        self.query = query


def test_approval_consumption_fails_closed_without_transaction_capability():
    collection = _ApprovalConsumeCollection()
    principal = SimpleNamespace(issuer="https://identity.example", subject="user-1")
    arguments = {"command": "safe-test"}
    approval = ToolApproval(
        organization_id="org-1",
        project_id="project-1",
        actor_issuer=principal.issuer,
        actor_subject=principal.subject,
        tool_name="execution.run",
        arguments_sha256=_digest("execution.run", arguments),
        expires_at=4_000_000_000,
        approval_id="a" * 32,
    )

    with pytest.raises(HTTPException) as unavailable:
        asyncio.run(consume_approved_tool_action(
            collection,
            None,
            organization_id="org-1",
            project_id="project-1",
            principal=principal,
            approval=approval,
        ))

    assert unavailable.value.status_code == 503
    assert unavailable.value.detail["code"] == "TOOL_APPROVAL_TRANSACTIONS_UNAVAILABLE"


@pytest.mark.asyncio
async def test_listing_expired_approvals_is_read_only_and_does_not_skip_audit(monkeypatch):
    from datetime import datetime, timedelta, timezone
    from odei_api.services import nexus_tool_approvals as approvals

    now = datetime.now(timezone.utc)
    expired_row = {
        "approval_id": "e" * 32, "tool_name": "workspace.read_file",
        "tool_description": "Read a file", "arguments_encrypted": {},
        "arguments_sha256": "digest", "status": "pending", "version": 1,
        "created_at": now - timedelta(minutes=20),
        "expires_at": now - timedelta(minutes=5),
    }

    class Cursor:
        def __init__(self, rows):
            self.rows = rows
        def sort(self, *_args, **_kwargs):
            return self
        def limit(self, count):
            self.rows = self.rows[:count]
            return self
        async def to_list(self, *, length):
            return self.rows[:length]

    class Collection:
        def __init__(self):
            self.rows = [expired_row]
            self.query = None
        def find(self, query, _projection):
            self.query = query
            return Cursor([row.copy() for row in self.rows
                           if row["expires_at"] <= query["expires_at"]["$lte"]])
        async def update_many(self, *_args, **_kwargs):
            raise AssertionError("approval listing must not mutate stored approvals")

    class Audit:
        def __init__(self):
            self.events = []
        async def append(self, **event):
            self.events.append(event)

    collection = Collection()
    audit = Audit()
    principal = SimpleNamespace(issuer="https://identity.example", subject="user-1")
    async def fake_context(*_args, **_kwargs):
        return collection, audit
    monkeypatch.setattr(approvals, "_context", fake_context)
    monkeypatch.setattr(approvals, "_view", lambda row, _principal: {"status": row["status"]})

    result = await approvals.list_tool_approvals(
        request=SimpleNamespace(), status="expired",
        organization_id="org-1", project_id="project-1", principal=principal,
    )

    assert result == {"items": [{"status": "expired"}]}
    assert collection.rows[0]["status"] == "pending"
    assert collection.query["status"]["$in"] == ["pending", "approved", "approval_auditing"]
    assert len(audit.events) == 1
    assert audit.events[0]["action"] == "nexus.tool_approval.list"
    assert audit.events[0]["outcome"] == "success"
