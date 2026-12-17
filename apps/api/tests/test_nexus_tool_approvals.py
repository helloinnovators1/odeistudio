import hashlib
import json

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from odei_api.services.nexus_tool_approvals import (
    ConsumeToolApproval,
    ToolApprovalDecision,
    ToolApprovalRequest,
    _digest,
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


@pytest.mark.parametrize("decision", ["approve", "deny"])
def test_tool_approval_decisions_are_explicit(decision):
    assert ToolApprovalDecision(expected_version=1, decision=decision).decision == decision


def test_tool_approval_decision_and_consume_reject_unknown_fields():
    with pytest.raises(ValidationError):
        ToolApprovalDecision(expected_version=1, decision="approve", auto_execute=True)
    with pytest.raises(ValidationError):
        ConsumeToolApproval(tool_name="workspace.write_file", arguments={}, approved=True)
    with pytest.raises(ValidationError):
        ToolApprovalDecision(expected_version=1, decision="maybe")
