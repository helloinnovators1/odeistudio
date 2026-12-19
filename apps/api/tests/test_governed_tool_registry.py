import hashlib
import json
import math
import time

import pytest

from odei_api.services.governed_tool_registry import (
    GovernedToolError,
    GovernedToolExecutionUncertain,
    GovernedToolRegistry,
    ToolApproval,
    ToolDefinition,
    _validate_arguments,
)


def _registry(handler, *, audit=None, consume=None, resolver=None):
    events = []
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        approval_consumer=consume or (lambda _: True),
        approval_resolver=resolver,
        audit_sink=audit or events.append,
    )
    registry.register(ToolDefinition(
        name="run_diagnostics", capability="patch.propose",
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
            json.dumps(
                {"tool_name": "run_diagnostics", "arguments": arguments},
                sort_keys=True, separators=(",", ":"), ensure_ascii=False,
            ).encode()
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



def test_registry_resolves_and_consumes_exact_durable_approval_automatically():
    calls = []
    args = {"profile": "python"}
    resolved = []

    def resolver(tool_name, actual_arguments):
        resolved.append((tool_name, actual_arguments))
        return _approval(actual_arguments) if tool_name == "run_diagnostics" else None

    registry, _events = _registry(
        lambda value: calls.append(value) or {"ok": True},
        resolver=resolver,
    )
    assert registry.execute("run_diagnostics", args) == '{"ok": true}'
    assert resolved == [("run_diagnostics", args)]
    assert calls == [args]


def test_registry_and_approval_api_use_the_same_tool_bound_digest():
    from odei_api.services.nexus_tool_approvals import _digest as approval_digest

    arguments = {"profile": "python"}
    assert GovernedToolRegistry._digest("run_diagnostics", arguments) == approval_digest(
        "run_diagnostics", arguments,
    )


@pytest.mark.parametrize("capability", ["execution.run", "unknown.future.write"])
def test_non_read_only_capabilities_cannot_disable_approval(capability):
    registry, _ = _registry(lambda _: "executed")
    with pytest.raises(GovernedToolError, match="approval is mandatory"):
        registry.register(ToolDefinition(
            name="run_without_approval", capability=capability,
            schema={"type": "object", "properties": {}, "required": [],
                    "additionalProperties": False},
            handler=lambda _: "executed", approval_required=False,
        ))


def test_review_only_patch_proposals_may_be_registered_without_execution_approval():
    registry, _ = _registry(lambda _: "proposal-created")
    registry.register(ToolDefinition(
        name="propose_patch", capability="patch.propose",
        schema={"type": "object", "properties": {}, "required": [],
                "additionalProperties": False},
        handler=lambda _: "proposal-created", approval_required=False,
    ))
    assert registry.execute("propose_patch", {}) == "proposal-created"


def test_approval_requirement_must_be_a_boolean():
    registry, _ = _registry(lambda _: "executed")
    with pytest.raises(ValueError, match="must be a boolean"):
        registry.register(ToolDefinition(
            name="run_with_invalid_approval_flag", capability="execution.run",
            schema={"type": "object", "properties": {}, "required": [],
                    "additionalProperties": False},
            handler=lambda _: "executed", approval_required="false",
        ))


def test_handler_exception_is_uncertain_even_when_it_is_value_or_os_error():
    def partial_handler(_arguments):
        raise ValueError("failed after a possible external side effect")

    registry, events = _registry(partial_handler)
    with pytest.raises(
        GovernedToolExecutionUncertain,
        match="external side effects are uncertain",
    ):
        registry.execute(
            "run_diagnostics",
            {"profile": "python"},
            approval=_approval({"profile": "python"}),
        )
    assert [event["event"] for event in events] == [
        "nexus.tool.started", "nexus.tool.failed"
    ]


def test_durable_approval_consumer_failure_never_dispatches_handler():
    calls = []

    def fail_consume(_approval):
        raise RuntimeError("durable approval audit unavailable")

    registry, events = _registry(
        lambda args: calls.append(args) or {"unexpected": "dispatched"},
        consume=fail_consume,
    )
    arguments = {"profile": "python"}

    with pytest.raises(RuntimeError, match="durable approval audit unavailable"):
        registry.execute(
            "run_diagnostics",
            arguments,
            approval=_approval(arguments),
        )

    # Durable consumption/audit must complete before any tool handler runs.
    assert calls == []
    assert events == []



@pytest.mark.parametrize("property_schema", [
    {"type": "object", "properties": {"admin": {"type": "boolean"}},
     "required": ["admin"], "additionalProperties": False},
    {"type": "array", "items": {"type": "string"}},
])
def test_registry_rejects_nested_argument_schemas_without_recursive_validation(property_schema):
    registry, _ = _registry(lambda _: "should-not-run")
    with pytest.raises(ValueError, match="property schema is unsupported"):
        registry.register(ToolDefinition(
            name="nested_arguments", capability="workspace.read",
            schema={"type": "object", "properties": {"payload": property_schema},
                    "required": ["payload"], "additionalProperties": False},
            handler=lambda _: "should-not-run", approval_required=False,
        ))


@pytest.mark.parametrize("schema", [
    {"type": "object", "properties": {"value": {"type": "string", "minLength": "0"}},
     "required": ["value"], "additionalProperties": False},
    {"type": "object", "properties": {"value": {"type": "string", "minLength": 5, "maxLength": 2}},
     "required": ["value"], "additionalProperties": False},
    {"type": "object", "properties": {"value": {"type": "integer", "minimum": True}},
     "required": ["value"], "additionalProperties": False},
    {"type": "object", "properties": {"value": {"type": "boolean", "enum": ["true"]}},
     "required": ["value"], "additionalProperties": False},
    {"type": "object", "properties": {"value": {"type": "string"}},
     "required": ["value"], "additionalProperties": False, "description": "unsupported"},
    {"type": "object", "properties": {"value": {"type": "string"}},
     "required": ["value", ["unexpected"]], "additionalProperties": False},
])
def test_registry_rejects_malformed_or_unsupported_tool_schema_constraints(schema):
    registry, _ = _registry(lambda _: "should-not-run")
    with pytest.raises((TypeError, ValueError)):
        registry.register(ToolDefinition(
            name="malformed_schema", capability="workspace.read",
            schema=schema, handler=lambda _: "should-not-run",
            approval_required=False,
        ))


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
def test_governed_dispatch_rejects_non_finite_numeric_arguments(value):
    schema = {
        "type": "object",
        "properties": {"amount": {"type": "number"}},
        "required": ["amount"],
        "additionalProperties": False,
    }
    with pytest.raises(GovernedToolError, match="invalid type"):
        _validate_arguments(schema, {"amount": value})


@pytest.mark.parametrize("bound", [math.nan, math.inf, -math.inf])
def test_registry_rejects_non_finite_numeric_schema_bounds(bound):
    registry, _ = _registry(lambda _: "should-not-run")
    schema = {
        "type": "object",
        "properties": {"amount": {"type": "number", "minimum": bound}},
        "required": ["amount"],
        "additionalProperties": False,
    }
    with pytest.raises(ValueError, match="numeric constraint is invalid"):
        registry.register(ToolDefinition(
            name="non_finite_bound", capability="workspace.read",
            schema=schema, handler=lambda _: "should-not-run",
            approval_required=False,
        ))


@pytest.mark.parametrize("enum_value", [math.nan, math.inf, -math.inf])
def test_registry_rejects_non_finite_numeric_enum_values(enum_value):
    registry, _ = _registry(lambda _: "should-not-run")
    schema = {
        "type": "object",
        "properties": {"amount": {"type": "number", "enum": [enum_value]}},
        "required": ["amount"],
        "additionalProperties": False,
    }
    with pytest.raises(ValueError, match="enum value has an invalid type"):
        registry.register(ToolDefinition(
            name="non_finite_enum", capability="workspace.read",
            schema=schema, handler=lambda _: "should-not-run",
            approval_required=False,
        ))


class _StringSubclass(str):
    pass


class _IntegerSubclass(int):
    pass


class _FloatSubclass(float):
    pass


class _DictSubclass(dict):
    pass


@pytest.mark.parametrize(
    "schema,value",
    [
        ({"type": "string"}, _StringSubclass("python")),
        ({"type": "integer"}, _IntegerSubclass(7)),
        ({"type": "number"}, _FloatSubclass(1.5)),
    ],
)
def test_governed_dispatch_rejects_primitive_type_subclasses(schema, value):
    object_schema = {
        "type": "object",
        "properties": {"value": schema},
        "required": ["value"],
        "additionalProperties": False,
    }
    with pytest.raises(GovernedToolError, match="invalid type"):
        _validate_arguments(object_schema, {"value": value})


def test_governed_dispatch_rejects_custom_argument_mapping_before_handler():
    calls = []
    registry, _events = _registry(lambda args: calls.append(args) or "unexpected")
    with pytest.raises(GovernedToolError, match="JSON object"):
        registry.execute("run_diagnostics", _DictSubclass(profile="python"))
    assert calls == []


def test_governed_digest_rejects_custom_identity_and_argument_containers():
    with pytest.raises(GovernedToolError, match="canonical JSON"):
        GovernedToolRegistry._digest(
            _StringSubclass("run_diagnostics"), {"profile": "python"}
        )
    with pytest.raises(GovernedToolError, match="canonical JSON"):
        GovernedToolRegistry._digest(
            "run_diagnostics", _DictSubclass(profile="python")
        )


class _SchemaStringSubclass(str):
    pass


class _SchemaIntegerSubclass(int):
    pass


class _SchemaListSubclass(list):
    pass


def test_registry_rejects_subclassed_required_names_and_schema_constraints():
    registry, _ = _registry(lambda _: "should-not-run")
    base = {
        "type": "object",
        "properties": {"value": {"type": "string"}},
        "required": ["value"],
        "additionalProperties": False,
    }
    invalid_schemas = [
        {**base, "required": _SchemaListSubclass(["value"])},
        {**base, "required": [_SchemaStringSubclass("value")]},
        {
            **base,
            "properties": {
                "value": {"type": "string", "minLength": _SchemaIntegerSubclass(1)}
            },
        },
        {
            **base,
            "properties": {
                "value": {"type": "integer", "enum": [_SchemaIntegerSubclass(1)]}
            },
        },
        {
            **base,
            "properties": {
                "value": {"type": "string", "enum": [_SchemaStringSubclass("x")]}
            },
        },
    ]
    for schema in invalid_schemas:
        with pytest.raises(ValueError):
            registry.register(ToolDefinition(
                name="strict_schema", capability="workspace.read",
                schema=schema, handler=lambda _: "should-not-run",
                approval_required=False,
            ))


@pytest.mark.parametrize("expires_at", [True, "future", math.nan, math.inf])
def test_dispatch_rejects_malformed_approval_expiry_before_consumption(expires_at):
    calls = []
    consumed = []
    registry, events = _registry(
        lambda args: calls.append(args) or "unexpected",
        consume=lambda approval: consumed.append(approval) or True,
    )
    arguments = {"profile": "python"}
    approval = _approval(arguments, expires_at=expires_at)
    with pytest.raises(GovernedToolError, match="approval record is invalid"):
        registry.execute("run_diagnostics", arguments, approval=approval)
    assert calls == []
    assert consumed == []
    assert events == []


def test_dispatch_rejects_approval_string_subclasses_before_consumption():
    class ApprovalStringSubclass(str):
        pass

    calls = []
    consumed = []
    registry, events = _registry(
        lambda args: calls.append(args) or "unexpected",
        consume=lambda approval: consumed.append(approval) or True,
    )
    arguments = {"profile": "python"}
    approval = _approval(
        arguments, approval_id=ApprovalStringSubclass("approval-1")
    )
    with pytest.raises(GovernedToolError, match="approval record is invalid"):
        registry.execute("run_diagnostics", arguments, approval=approval)
    assert calls == []
    assert consumed == []
    assert events == []


def test_dispatch_requires_literal_true_from_durable_approval_consumer():
    calls = []
    registry, events = _registry(
        lambda args: calls.append(args) or "unexpected",
        consume=lambda _approval: 1,
    )
    arguments = {"profile": "python"}
    with pytest.raises(GovernedToolError, match="could not be verified or consumed"):
        registry.execute(
            "run_diagnostics", arguments, approval=_approval(arguments)
        )
    assert calls == []
    assert events == []
