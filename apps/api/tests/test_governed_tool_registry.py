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
        mode="agent", organization_id="org-1", project_id="project-1", conversation_id="conversation-1",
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
        "conversation_id": "conversation-1",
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
    {"project_id": "other"}, {"conversation_id": "other-conversation"}, {"actor_subject": "other"},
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
        mode="ask", organization_id="org", project_id="project", conversation_id="conversation-1",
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
        mode="agent", organization_id="org", project_id="project", conversation_id="conversation-1",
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



def test_transient_approval_consumer_failure_does_not_poison_retry():
    attempts = []
    calls = []
    def consume(approval):
        attempts.append(approval.approval_id)
        return len(attempts) > 1

    registry, _ = _registry(lambda args: calls.append(args) or {"ok": True}, consume=consume)
    args = {"profile": "python"}
    approval = _approval(args)
    with pytest.raises(GovernedToolError, match="could not be verified or consumed"):
        registry.execute("run_diagnostics", args, approval=approval)

    assert registry.execute("run_diagnostics", args, approval=approval) == '{"ok": true}'
    assert attempts == ["approval-1", "approval-1"]
    assert calls == [args]


def test_approval_consumer_exception_fails_closed_without_poisoning_retry():
    attempts = []
    calls = []
    def consume(approval):
        attempts.append(approval.approval_id)
        if len(attempts) == 1:
            raise RuntimeError("temporary storage failure")
        return True

    registry, _ = _registry(lambda args: calls.append(args) or "ok", consume=consume)
    args = {"profile": "python"}
    approval = _approval(args)
    with pytest.raises(GovernedToolError, match="could not be verified or consumed"):
        registry.execute("run_diagnostics", args, approval=approval)

    assert registry.execute("run_diagnostics", args, approval=approval) == "ok"
    assert len(attempts) == 2
    assert calls == [args]



def test_concurrent_calls_cannot_consume_the_same_approval_twice():
    from concurrent.futures import ThreadPoolExecutor

    calls = []
    registry, _ = _registry(lambda args: calls.append(args) or "ok")
    args = {"profile": "python"}
    approval = _approval(args)

    def invoke():
        try:
            return registry.execute("run_diagnostics", args, approval=approval)
        except GovernedToolError as exc:
            return str(exc)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: invoke(), range(2)))

    assert results.count("ok") == 1
    assert sum("already been consumed" in item for item in results) == 1
    assert calls == [args]


def test_non_callable_approval_consumer_is_rejected_at_construction():
    with pytest.raises(TypeError, match="approval_consumer must be callable"):
        GovernedToolRegistry(
            mode="agent", organization_id="org", project_id="project", conversation_id="conversation-1",
            actor_issuer="https://identity.example", actor_subject="user",
            approval_consumer=True, audit_sink=lambda _: None,
        )



@pytest.mark.parametrize("expiry", [True, False, float("nan"), float("inf"), float("-inf"), 0, "2099-01-01T00:00:00Z", None])
def test_registry_rejects_invalid_approval_expiry_values(expiry):
    calls = []
    registry, _ = _registry(lambda args: calls.append(args) or "ok")
    args = {"profile": "python"}
    with pytest.raises(GovernedToolError, match="approval"):
        registry.execute(
            "run_diagnostics", args,
            approval=_approval(args, expires_at=expiry),
        )
    assert calls == []


@pytest.mark.parametrize("approval_id", ["", "   ", None, 7, "x" * 129, "x" * 257])
def test_registry_rejects_invalid_approval_identifiers(approval_id):
    calls = []
    registry, _ = _registry(lambda args: calls.append(args) or "ok")
    args = {"profile": "python"}
    with pytest.raises(GovernedToolError, match="approval"):
        registry.execute(
            "run_diagnostics", args,
            approval=_approval(args, approval_id=approval_id),
        )
    assert calls == []

@pytest.mark.parametrize("value", [
    {"nested": float("nan")},
    {"nested": float("inf")},
    {"nested": float("-inf")},
    {"nested": {"deeper": float("nan")}},
    {"nested": [float("inf")]},
])
def test_non_finite_tool_arguments_are_rejected_before_audit_or_handler(value):
    calls = []
    events = []
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1", conversation_id="conversation-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=events.append,
    )
    registry.register(ToolDefinition(
        name="inspect_value", capability="workspace.read",
        schema={
            "type": "object",
            "properties": {
                "value": {
                    "type": "object",
                    "properties": {
                        "nested": {
                            "type": "object",
                            "properties": {"deeper": {"type": "number"}},
                            "required": ["deeper"],
                            "additionalProperties": False,
                        },
                    },
                    "required": ["nested"],
                    "additionalProperties": False,
                },
            },
            "required": ["value"],
            "additionalProperties": False,
        },
        handler=lambda args: calls.append(args) or "ok",
        approval_required=False,
    ))
    with pytest.raises(GovernedToolError, match="canonical JSON"):
        registry.execute("inspect_value", {"value": value})
    assert calls == []
    assert events == []



def test_nested_object_and_array_arguments_are_validated_recursively():
    calls = []
    events = []
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1", conversation_id="conversation-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=events.append,
    )
    registry.register(ToolDefinition(
        name="inspect_manifest", capability="workspace.read",
        schema={
            "type": "object",
            "properties": {
                "manifest": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "minLength": 1, "maxLength": 40},
                        "labels": {
                            "type": "array",
                            "items": {"type": "string", "enum": ["source", "test"]},
                            "minItems": 1,
                            "maxItems": 3,
                        },
                    },
                    "required": ["name", "labels"],
                    "additionalProperties": False,
                },
            },
            "required": ["manifest"],
            "additionalProperties": False,
        },
        handler=lambda args: calls.append(args) or "ok",
        approval_required=False,
    ))
    valid = {"manifest": {"name": "api", "labels": ["source", "test"]}}
    assert registry.execute("inspect_manifest", valid) == "ok"
    assert calls == [valid]
    assert len(events) == 2


@pytest.mark.parametrize("invalid", [
    {"manifest": {"name": "api", "labels": ["source"], "admin": True}},
    {"manifest": {"name": "api", "labels": ["source", "unknown"]}},
    {"manifest": {"name": "", "labels": ["source"]}},
    {"manifest": {"name": "api", "labels": []}},
    {"manifest": {"name": "api", "labels": [42]}},
    {"manifest": {"name": "api", "labels": ["source"], "extra": "value"}},
])
def test_nested_schema_violations_stop_before_audit_or_handler(invalid):
    calls = []
    events = []
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1", conversation_id="conversation-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=events.append,
    )
    registry.register(ToolDefinition(
        name="inspect_manifest", capability="workspace.read",
        schema={
            "type": "object",
            "properties": {
                "manifest": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "minLength": 1},
                        "labels": {
                            "type": "array",
                            "items": {"type": "string", "enum": ["source", "test"]},
                            "minItems": 1,
                        },
                    },
                    "required": ["name", "labels"],
                    "additionalProperties": False,
                },
            },
            "required": ["manifest"],
            "additionalProperties": False,
        },
        handler=lambda args: calls.append(args) or "ok",
        approval_required=False,
    ))
    with pytest.raises(GovernedToolError):
        registry.execute("inspect_manifest", invalid)
    assert calls == []
    assert events == []


@pytest.mark.parametrize("schema", [
    {"type": "object", "properties": {"items": {"type": "array"}}, "required": ["items"], "additionalProperties": False},
    {"type": "object", "properties": {"nested": {"type": "object", "properties": {}, "required": [], "additionalProperties": True}}, "required": ["nested"], "additionalProperties": False},
    {"type": "object", "properties": {"nested": {"type": "object", "properties": {"x": {"type": "string"}}, "required": [], "additionalProperties": False}}, "required": ["nested"], "additionalProperties": False},
])
def test_incomplete_or_non_strict_nested_schemas_are_rejected_at_registration(schema):
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1", conversation_id="conversation-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=lambda _: None,
    )
    with pytest.raises(ValueError):
        registry.register(ToolDefinition(
            name="inspect_manifest", capability="workspace.read",
            schema=schema, handler=lambda _: "ok", approval_required=False,
        ))


@pytest.mark.parametrize("schema", [
    {"type": "object", "properties": {"x": {"type": "string", "pattern": "^[a-z]+$"}}, "required": ["x"], "additionalProperties": False},
    {"type": "object", "properties": {"x": {"type": "string", "format": "uri"}}, "required": ["x"], "additionalProperties": False},
    {"type": "object", "properties": {"x": {"type": "string", "default": "safe"}}, "required": ["x"], "additionalProperties": False},
    {"type": "object", "properties": {"x": {"type": "object", "properties": {"y": {"type": "string", "pattern": "x"}}, "required": ["y"], "additionalProperties": False}}, "required": ["x"], "additionalProperties": False},
    {"type": "object", "properties": {"x": {"type": "array", "items": {"type": "string", "format": "uri"}}}, "required": ["x"], "additionalProperties": False},
    {"type": "object", "properties": {"x": {"type": "string", "oneOf": [{"const": "a"}]}}, "required": ["x"], "additionalProperties": False},
    {"type": "object", "properties": {"x": {"type": "string", "unknownConstraint": True}}, "required": ["x"], "additionalProperties": False},
    {"type": "object", "properties": {"x": {"type": "string"}}, "required": ["x"], "additionalProperties": False, "description": "ignored by validator"},
])
def test_unsupported_schema_keywords_are_rejected_before_model_exposure(schema):
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1", conversation_id="conversation-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=lambda _: None,
    )
    with pytest.raises(ValueError, match="unsupported"):
        registry.register(ToolDefinition(
            name="inspect_schema", capability="workspace.read",
            schema=schema, handler=lambda _: "ok", approval_required=False,
        ))
    assert registry.schemas() == []


@pytest.mark.parametrize("schema", [
    {"type": "object", "properties": {"x": {"type": "string", "enum": []}}, "required": ["x"], "additionalProperties": False},
    {"type": "object", "properties": {"x": {"type": "string", "enum": [1]}}, "required": ["x"], "additionalProperties": False},
    {"type": "object", "properties": {"x": {"type": "number", "enum": [float("nan")]}}, "required": ["x"], "additionalProperties": False},
    {"type": "object", "properties": {"x": {"type": "boolean", "enum": [True, 1]}}, "required": ["x"], "additionalProperties": False},
])
def test_invalid_enum_values_are_rejected_at_registration(schema):
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1", conversation_id="conversation-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=lambda _: None,
    )
    with pytest.raises(ValueError, match="enum"):
        registry.register(ToolDefinition(
            name="inspect_enum", capability="workspace.read",
            schema=schema, handler=lambda _: "ok", approval_required=False,
        ))


@pytest.mark.parametrize("conversation_id", ["", " ", "../other", "x" * 129, None, 7])
def test_registry_rejects_invalid_conversation_scope(conversation_id):
    with pytest.raises(ValueError, match="conversation_id"):
        GovernedToolRegistry(
            mode="agent", organization_id="org-1", project_id="project-1",
            conversation_id=conversation_id,
            actor_issuer="https://identity.example", actor_subject="user-1",
            audit_sink=lambda _: None,
        )


@pytest.mark.parametrize("schema", [
    {"type": "object", "properties": {"x": {
        "type": "object", "enum": [{"safe": True}],
        "properties": {"safe": {"type": "boolean"}},
        "required": ["safe"], "additionalProperties": False,
    }}, "required": ["x"], "additionalProperties": False},
    {"type": "object", "properties": {"x": {
        "type": "array", "enum": [["safe"]],
        "items": {"type": "string"},
    }}, "required": ["x"], "additionalProperties": False},
])
def test_object_and_array_enums_are_rejected_when_not_supported(schema):
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        conversation_id="conversation-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=lambda _: None,
    )
    with pytest.raises(ValueError, match="unsupported keywords"):
        registry.register(ToolDefinition(
            name="inspect_complex_enum", capability="workspace.read",
            schema=schema, handler=lambda _: "ok", approval_required=False,
        ))
    assert registry.schemas() == []
