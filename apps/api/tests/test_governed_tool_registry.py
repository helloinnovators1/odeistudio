import hashlib
import json
import time

import pytest

from odei_api.services.governed_tool_registry import (
    GovernedToolAuditError,
    GovernedToolError,
    GovernedToolInputError,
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



def test_tool_schema_rejects_non_object_nested_schema_nodes():
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        approval_consumer=lambda _: True, audit_sink=lambda _: None,
    )
    with pytest.raises(TypeError, match="schema node must be an object"):
        registry.register(ToolDefinition(
            name="invalid_nested_schema", capability="workspace.read",
            schema={
                "type": "object",
                "properties": {"payload": []},
                "required": ["payload"],
                "additionalProperties": False,
            },
            handler=lambda _: None, approval_required=False,
        ))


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


def test_completion_audit_failure_is_fatal_after_handler_may_have_run():
    calls = []
    audit_events = []

    def audit(event):
        audit_events.append(event["event"])
        if event["event"] == "nexus.tool.completed":
            raise RuntimeError("audit store unavailable")

    registry, _ = _registry(
        lambda args: calls.append(args) or {"changed": True},
        audit=audit,
    )
    args = {"profile": "python"}
    with pytest.raises(GovernedToolAuditError, match="completion audit"):
        registry.execute("run_diagnostics", args, approval=_approval(args))

    # The side effect may have happened, so the caller must stop and reconcile;
    # it must never treat this as an ordinary recoverable tool error.
    assert calls == [args]
    assert audit_events == ["nexus.tool.started", "nexus.tool.completed"]

def test_non_finite_json_numbers_are_rejected_before_tool_execution():
    calls = []
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org", project_id="project",
        actor_issuer="https://identity.example", actor_subject="user",
        audit_sink=lambda _: None,
    )
    registry.register(ToolDefinition(
        name="inspect_payload", capability="workspace.read",
        schema={
            "type": "object",
            "properties": {"payload": {"type": "object", "properties": {"measurement": {"type": "number"}}, "required": ["measurement"], "additionalProperties": False}},
            "required": ["payload"],
            "additionalProperties": False,
        },
        handler=lambda args: calls.append(args) or {"ok": True},
        approval_required=False,
    ))
    with pytest.raises(GovernedToolInputError, match="finite"):
        registry.execute("inspect_payload", {"payload": {"measurement": float("nan")}})
    with pytest.raises(GovernedToolInputError, match="finite"):
        registry.execute("inspect_payload", {"payload": {"measurement": float("inf")}})
    assert calls == []


def _nested_registry(handler):
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org", project_id="project",
        actor_issuer="https://identity.example", actor_subject="user",
        audit_sink=lambda _: None,
    )
    registry.register(ToolDefinition(
        name="inspect_nested", capability="workspace.read",
        schema={
            "type": "object",
            "properties": {
                "payload": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "minLength": 1, "maxLength": 80},
                        "flags": {
                            "type": "array", "minItems": 1, "maxItems": 3,
                            "items": {"type": "string", "enum": ["safe", "dry_run"]},
                        },
                    },
                    "required": ["path", "flags"],
                    "additionalProperties": False,
                }
            },
            "required": ["payload"],
            "additionalProperties": False,
        },
        handler=handler,
        approval_required=False,
    ))
    return registry


@pytest.mark.parametrize("arguments", [
    {"payload": {"path": "src/main.py", "flags": ["safe"], "admin": True}},
    {"payload": {"path": "", "flags": ["safe"]}},
    {"payload": {"path": "src/main.py", "flags": ["unsafe"]}},
    {"payload": {"path": "src/main.py", "flags": [42]}},
    {"payload": {"path": "src/main.py", "flags": []}},
    {"payload": {"path": "src/main.py", "flags": ["safe"]}, "tenant": "other"},
])
def test_nested_tool_arguments_are_recursively_constrained(arguments):
    calls = []
    registry = _nested_registry(lambda value: calls.append(value) or "ok")
    with pytest.raises(GovernedToolError):
        registry.execute("inspect_nested", arguments)
    assert calls == []


def test_nested_tool_arguments_accept_only_schema_conforming_values():
    calls = []
    registry = _nested_registry(lambda value: calls.append(value) or "ok")
    arguments = {"payload": {"path": "src/main.py", "flags": ["safe", "dry_run"]}}
    assert registry.execute("inspect_nested", arguments) == "ok"
    assert calls == [arguments]


def test_nested_array_schema_must_define_item_schema():
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org", project_id="project",
        actor_issuer="https://identity.example", actor_subject="user",
        audit_sink=lambda _: None,
    )
    with pytest.raises(ValueError, match="item constraints"):
        registry.register(ToolDefinition(
            name="unsafe_schema", capability="workspace.read",
            schema={
                "type": "object",
                "properties": {"values": {"type": "array"}},
                "required": ["values"], "additionalProperties": False,
            },
            handler=lambda _: "no",
            approval_required=False,
        ))


@pytest.mark.parametrize("schema", [
    {
        "type": "object", "properties": {"path": {"type": "string", "pattern": "^src/"}},
        "required": ["path"], "additionalProperties": False,
    },
    {
        "type": "object", "properties": {"path": {"type": "string", "format": "uri"}},
        "required": ["path"], "additionalProperties": False,
    },
])
def test_tool_schema_rejects_unenforced_constraints(schema):
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org", project_id="project",
        actor_issuer="https://identity.example", actor_subject="user",
        audit_sink=lambda _: None,
    )
    with pytest.raises(ValueError, match="unsupported or unenforced"):
        registry.register(ToolDefinition(
            name="unsupported_schema", capability="workspace.read",
            schema=schema, handler=lambda _: "no", approval_required=False,
        ))


def test_tool_schema_rejects_cyclic_or_excessively_deep_definitions():
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org", project_id="project",
        actor_issuer="https://identity.example", actor_subject="user",
        audit_sink=lambda _: None,
    )
    cyclic = {"type": "object", "properties": {}, "required": ["self"], "additionalProperties": False}
    cyclic["properties"]["self"] = cyclic
    with pytest.raises(ValueError, match="cyclic or too deep"):
        registry.register(ToolDefinition(
            name="cyclic_schema", capability="workspace.read",
            schema=cyclic, handler=lambda _: "no", approval_required=False,
        ))

    nested = {"type": "string"}
    for _ in range(18):
        nested = {"type": "array", "items": nested}
    deep = {
        "type": "object", "properties": {"value": nested},
        "required": ["value"], "additionalProperties": False,
    }
    with pytest.raises(ValueError, match="cyclic or too deep"):
        registry.register(ToolDefinition(
            name="deep_schema", capability="workspace.read",
            schema=deep, handler=lambda _: "no", approval_required=False,
        ))


@pytest.mark.parametrize("enum", [
    [True, 1],
    ["valid", 42],
    [float("nan")],
    ["duplicate", "duplicate"],
])
def test_tool_schema_rejects_wrong_typed_nonfinite_or_duplicate_enum_values(enum):
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org", project_id="project",
        actor_issuer="https://identity.example", actor_subject="user",
        audit_sink=lambda _: None,
    )
    with pytest.raises(ValueError, match="enum"):
        registry.register(ToolDefinition(
            name="invalid_enum", capability="workspace.read",
            schema={
                "type": "object",
                "properties": {"value": {"type": "string", "enum": enum}},
                "required": ["value"], "additionalProperties": False,
            },
            handler=lambda _: "no", approval_required=False,
        ))


def test_tool_schema_accepts_type_consistent_enum_values():
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org", project_id="project",
        actor_issuer="https://identity.example", actor_subject="user",
        audit_sink=lambda _: None,
    )
    registry.register(ToolDefinition(
        name="valid_enum", capability="workspace.read",
        schema={
            "type": "object",
            "properties": {"value": {"type": "integer", "enum": [1, 2]}},
            "required": ["value"], "additionalProperties": False,
        },
        handler=lambda _: "ok", approval_required=False,
    ))
    assert registry.execute("valid_enum", {"value": 2}) == "ok"


def test_continuation_context_fingerprint_binds_scope_and_permission_contract():
    first, _ = _registry(lambda _: "ok")
    other_scope = GovernedToolRegistry(
        mode="agent", organization_id="org-2", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        approval_consumer=lambda _: True, audit_sink=lambda _: None,
    )
    other_scope.register(ToolDefinition(
        name="run_diagnostics", capability="execution.run",
        schema={"type": "object", "properties": {"profile": {"type": "string"}},
                "required": ["profile"], "additionalProperties": False},
        handler=lambda _: "ok",
    ))
    other_permission = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        approval_consumer=lambda _: True, audit_sink=lambda _: None,
    )
    other_permission.register(ToolDefinition(
        name="run_diagnostics", capability="workspace.read",
        schema={"type": "object", "properties": {"profile": {"type": "string"}},
                "required": ["profile"], "additionalProperties": False},
        handler=lambda _: "ok",
    ))
    assert len(first.continuation_context_sha256) == 64
    assert first.continuation_context_sha256 != other_scope.continuation_context_sha256
    assert first.continuation_context_sha256 != other_permission.continuation_context_sha256
