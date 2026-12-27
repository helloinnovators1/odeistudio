import hashlib
import json
import time

import pytest

from odei_api.services.governed_tool_registry import (
    GovernedToolError,
    GovernedToolRegistry,
    ToolApproval,
    ToolDefinition,
)


def _registry(handler, *, audit=None, consume=None):
    events = []
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        approval_consumer=consume or (lambda _: True),
        audit_sink=audit or events.append,
    )
    registry.register(ToolDefinition(
        name="run_diagnostics", capability="execution.run",
        schema={"type": "object", "properties": {"profile": {"type": "string"}},
                "required": ["profile"], "additionalProperties": False},
        handler=handler,
    ))
    return registry, events


def _approval(arguments, **overrides):
    values = {
        "organization_id": "org-1",
        "project_id": "project-1",
        "actor_issuer": "https://identity.example",
        "actor_subject": "user-1",
        "tool_name": "run_diagnostics",
        "arguments_sha256": hashlib.sha256(
            json.dumps(arguments, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest(),
        "expires_at": time.time() + 30,
        "approval_id": "approval-1",
    }
    values.update(overrides)
    return ToolApproval(**values)


def test_side_effecting_tool_requires_scope_bound_one_use_approval():
    calls = []
    registry, events = _registry(lambda args: calls.append(args) or {"ok": True})
    args = {"profile": "python"}
    with pytest.raises(GovernedToolError, match="approval"):
        registry.execute("run_diagnostics", args)
    approval = _approval(args)
    assert registry.execute("run_diagnostics", args, approval=approval) == '{"ok": true}'
    with pytest.raises(GovernedToolError, match="consumed"):
        registry.execute("run_diagnostics", args, approval=approval)
    assert calls == [args]
    assert [event["event"] for event in events] == [
        "nexus.tool.started", "nexus.tool.completed"
    ]


@pytest.mark.parametrize("changes", [
    {"project_id": "other"}, {"actor_subject": "other"},
    {"tool_name": "delete_workspace"}, {"arguments_sha256": "0" * 64},
    {"expires_at": 0},
])
def test_approval_is_bound_to_identity_scope_tool_and_exact_arguments(changes):
    calls = []
    registry, _ = _registry(lambda args: calls.append(args))
    with pytest.raises(GovernedToolError, match="approval"):
        registry.execute(
            "run_diagnostics", {"profile": "python"},
            approval=_approval({"profile": "python"}, **changes),
        )
    assert calls == []


def test_unknown_and_mode_unauthorized_tools_fail_closed():
    registry, _ = _registry(lambda _: "ok")
    with pytest.raises(GovernedToolError, match="not registered"):
        registry.execute("run_shell", {})
    ask = GovernedToolRegistry(
        mode="ask", organization_id="org", project_id="project",
        actor_issuer="https://identity.example", actor_subject="user",
        audit_sink=lambda _: None,
    )
    with pytest.raises(GovernedToolError, match="not granted"):
        ask.register(ToolDefinition(
            name="run_diagnostics", capability="execution.run",
            schema={"type": "object", "properties": {}, "required": [], "additionalProperties": False},
            handler=lambda _: None,
        ))


def test_audit_failure_prevents_handler_execution_and_secrets_are_redacted():
    calls = []

    def fail(_):
        raise RuntimeError("offline")

    registry, _ = _registry(lambda args: calls.append(args), audit=fail)
    args = {"profile": "python"}
    with pytest.raises(GovernedToolError, match="audit unavailable"):
        registry.execute("run_diagnostics", args, approval=_approval(args))
    assert calls == []

    safe, _ = _registry(lambda _: {"token": "ghp_" + "A" * 32})
    args = {"profile": "python"}
    result = safe.execute("run_diagnostics", args, approval=_approval(args))
    assert "ghp_" not in result and "[REDACTED]" in result



def test_tool_schema_is_enforced_before_audit_or_handler():
    calls = []
    registry, events = _registry(lambda args: calls.append(args) or "ok")
    with pytest.raises(GovernedToolError, match="unsupported fields"):
        registry.execute("run_diagnostics", {"profile": "python", "admin": True},
                         approval=_approval({"profile": "python", "admin": True}))
    with pytest.raises(GovernedToolError, match="invalid type"):
        registry.execute("run_diagnostics", {"profile": 42},
                         approval=_approval({"profile": 42}))
    with pytest.raises(GovernedToolError, match="missing required"):
        registry.execute("run_diagnostics", {},
                         approval=_approval({}))
    assert calls == []
    assert events == []


def test_tool_schema_description_is_exposed_to_model():
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org", project_id="project",
        actor_issuer="https://identity.example", actor_subject="user",
        audit_sink=lambda _: None,
    )
    registry.register(ToolDefinition(
        name="read_project", capability="workspace.read",
        schema={"type": "object", "properties": {"path": {"type": "string"}},
                "required": ["path"], "additionalProperties": False},
        handler=lambda _: "ok", description="Read a bounded project file.",
        approval_required=False,
    ))
    assert registry.schemas()[0]["description"] == "Read a bounded project file."



@pytest.mark.parametrize("expiry", [float("nan"), float("inf"), float("-inf"), True, "tomorrow", None])
def test_approval_rejects_non_finite_or_non_numeric_expiry(expiry):
    calls = []
    registry, _ = _registry(lambda args: calls.append(args))
    args = {"profile": "python"}
    with pytest.raises(GovernedToolError, match="approval"):
        registry.execute(
            "run_diagnostics", args,
            approval=_approval(args, expires_at=expiry),
        )
    assert calls == []


@pytest.mark.parametrize("approval_id", ["", " ", " approval ", "x" * 257, None])
def test_approval_rejects_malformed_approval_identifier(approval_id):
    calls = []
    registry, _ = _registry(lambda args: calls.append(args))
    args = {"profile": "python"}
    with pytest.raises(GovernedToolError, match="approval"):
        registry.execute(
            "run_diagnostics", args,
            approval=_approval(args, approval_id=approval_id),
        )
    assert calls == []


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_numeric_tool_arguments_reject_non_finite_values_before_dispatch(value):
    calls = []
    events = []
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        approval_consumer=lambda _: True, audit_sink=events.append,
    )
    registry.register(ToolDefinition(
        name="set_threshold", capability="execution.run",
        schema={
            "type": "object",
            "properties": {"threshold": {"type": "number"}},
            "required": ["threshold"],
            "additionalProperties": False,
        },
        handler=lambda args: calls.append(args) or "ok",
    ))
    approval = ToolApproval(
        organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        tool_name="set_threshold", arguments_sha256="0" * 64,
        expires_at=time.time() + 30, approval_id="numeric-approval",
    )

    with pytest.raises(GovernedToolError, match="finite number"):
        registry.execute("set_threshold", {"threshold": value}, approval=approval)

    assert calls == []
    assert events == []


@pytest.mark.parametrize("specification", [
    {"type": "number", "minimum": float("nan")},
    {"type": "number", "maximum": float("inf")},
    {"type": "number", "minimum": True},
    {"type": "integer", "minimum": 1.5},
    {"type": "number", "minimum": 5, "maximum": 2},
    {"type": "string", "minLength": -1},
    {"type": "array", "minItems": True},
    {"type": "string", "minLength": 8, "maxLength": 2},
])
def test_registration_rejects_malformed_schema_bounds(specification):
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org", project_id="project",
        actor_issuer="https://identity.example", actor_subject="user",
        audit_sink=lambda _: None,
    )
    with pytest.raises(ValueError, match="schema"):
        registry.register(ToolDefinition(
            name="validate_input", capability="workspace.read",
            schema={
                "type": "object",
                "properties": {"value": specification},
                "required": ["value"],
                "additionalProperties": False,
            },
            handler=lambda _: "ok",
            approval_required=False,
        ))


@pytest.mark.parametrize("value", [
    {"nested": float("nan")},
    {"nested": [float("inf")]},
    [float("-inf")],
])
def test_nested_non_finite_values_never_reach_tool_dispatch(value):
    calls = []
    events = []
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        approval_consumer=lambda _: True, audit_sink=events.append,
    )
    registry.register(ToolDefinition(
        name="store_payload", capability="execution.run",
        schema={
            "type": "object",
            "properties": {"payload": {"type": "object"}},
            "required": ["payload"],
            "additionalProperties": False,
        },
        handler=lambda args: calls.append(args) or "ok",
    ))
    with pytest.raises(GovernedToolError, match="canonical JSON|invalid type"):
        registry.execute("store_payload", {"payload": value})

    assert calls == []
    assert events == []


def test_deeply_nested_tool_arguments_fail_closed_before_audit_or_dispatch():
    calls = []
    events = []
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        approval_consumer=lambda _: True, audit_sink=events.append,
    )
    registry.register(ToolDefinition(
        name="store_payload", capability="execution.run",
        schema={
            "type": "object",
            "properties": {"payload": {"type": "object"}},
            "required": ["payload"],
            "additionalProperties": False,
        },
        handler=lambda args: calls.append(args) or "ok",
    ))
    nested = {}
    cursor = nested
    for _ in range(2_000):
        child = {}
        cursor["child"] = child
        cursor = child

    # JSON serialization reaches its recursion guard before producing a byte
    # string; malformed-depth input must still fail before approval or dispatch.
    with pytest.raises(GovernedToolError, match="canonical JSON"):
        registry.execute("store_payload", {"payload": nested})

    assert calls == []
    assert events == []


@pytest.mark.parametrize("approval_required", [0, 1, "false", "true", None])
def test_tool_registration_rejects_non_boolean_approval_policy(approval_required):
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=lambda _: None,
    )
    with pytest.raises(ValueError, match="approval_required"):
        registry.register(ToolDefinition(
            name="read_workspace", capability="workspace.read",
            schema={
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
            handler=lambda _: "ok",
            approval_required=approval_required,
        ))


@pytest.mark.parametrize("approval_required", [True, False])
def test_tool_registration_accepts_explicit_boolean_approval_policy(approval_required):
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=lambda _: None,
    )
    registry.register(ToolDefinition(
        name="read_workspace", capability="workspace.read",
        schema={
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
        handler=lambda _: "ok",
        approval_required=approval_required,
    ))


@pytest.mark.parametrize("name", [None, 1, [], {}, "UpperCase", "not-valid"])
def test_tool_registration_rejects_malformed_names_without_type_errors(name):
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=lambda _: None,
    )
    with pytest.raises(ValueError, match="tool definition"):
        registry.register(ToolDefinition(
            name=name,
            capability="workspace.read",
            schema={
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
            handler=lambda _: "ok",
            approval_required=False,
        ))


@pytest.mark.parametrize("enum", [
    [],
    "read",
    [1, True],
    [float("nan")],
    ["read", 1],
    ["read", "read"],
    list(range(101)),
])
def test_tool_registration_rejects_malformed_enum_schema(enum):
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org", project_id="project",
        actor_issuer="https://identity.example", actor_subject="user",
        audit_sink=lambda _: None,
    )
    with pytest.raises(ValueError, match="enum"):
        registry.register(ToolDefinition(
            name="read_mode", capability="workspace.read",
            schema={
                "type": "object",
                "properties": {"mode": {"type": "string", "enum": enum}},
                "required": ["mode"],
                "additionalProperties": False,
            },
            handler=lambda _: "ok",
            approval_required=False,
        ))


def test_tool_registration_accepts_unique_type_correct_enum_schema():
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org", project_id="project",
        actor_issuer="https://identity.example", actor_subject="user",
        audit_sink=lambda _: None,
    )
    registry.register(ToolDefinition(
        name="read_mode", capability="workspace.read",
        schema={
            "type": "object",
            "properties": {"mode": {"type": "string", "enum": ["ask", "plan"]}},
            "required": ["mode"],
            "additionalProperties": False,
        },
        handler=lambda args: args["mode"],
        approval_required=False,
    ))
    assert registry.execute("read_mode", {"mode": "ask"}) == "ask"


@pytest.mark.parametrize(
    ("expected_type", "choices"),
    [
        ("number", [1, 1.0]),
        ("object", [{"amount": 1}, {"amount": 1.0}]),
        ("array", [[1], [1.0]]),
    ],
)
def test_tool_registration_rejects_json_semantically_duplicate_enum_values(
    expected_type, choices
):
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org", project_id="project",
        actor_issuer="https://identity.example", actor_subject="user",
        audit_sink=lambda _: None,
    )

    with pytest.raises(ValueError, match="duplicate values"):
        registry.register(ToolDefinition(
            name="validate_value", capability="workspace.read",
            schema={
                "type": "object",
                "properties": {"value": {"type": expected_type, "enum": choices}},
                "required": ["value"],
                "additionalProperties": False,
            },
            handler=lambda _: "ok",
            approval_required=False,
        ))


def test_tool_registration_keeps_json_boolean_and_number_enum_values_distinct():
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org", project_id="project",
        actor_issuer="https://identity.example", actor_subject="user",
        audit_sink=lambda _: None,
    )
    registry.register(ToolDefinition(
        name="read_flag", capability="workspace.read",
        schema={
            "type": "object",
            "properties": {"value": {"type": "boolean", "enum": [True, False]}},
            "required": ["value"],
            "additionalProperties": False,
        },
        handler=lambda args: str(args["value"]),
        approval_required=False,
    ))
    assert registry.execute("read_flag", {"value": True}) == "True"



def test_oversized_tool_arguments_fail_before_approval_audit_or_dispatch():
    calls = []
    events = []
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        approval_consumer=lambda _: True, audit_sink=events.append,
    )
    registry.register(ToolDefinition(
        name="store_payload", capability="execution.run",
        schema={
            "type": "object",
            "properties": {"payload": {"type": "object"}},
            "required": ["payload"],
            "additionalProperties": False,
        },
        handler=lambda args: calls.append(args) or "ok",
    ))
    with pytest.raises(GovernedToolError, match="size limit"):
        registry.execute("store_payload", {"payload": {"blob": "x" * 20_000}})
    assert calls == []
    assert events == []
