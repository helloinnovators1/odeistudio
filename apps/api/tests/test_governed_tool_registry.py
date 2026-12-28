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
    consumed = set()

    def consume_once(approval):
        if approval.approval_id in consumed:
            return False
        consumed.add(approval.approval_id)
        return True

    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        approval_consumer=consume or consume_once,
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
        "approval_id": "a" * 32,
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

@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_numeric_tool_arguments_fail_before_approval_audit_or_handler(value):
    calls = []
    registry, events = _registry(lambda args: calls.append(args) or "ok")
    registry.register(ToolDefinition(
        name="set_threshold", capability="execution.run",
        schema={"type": "object", "properties": {"threshold": {"type": "number"}},
                "required": ["threshold"], "additionalProperties": False},
        handler=lambda args: calls.append(args) or "ok",
    ))
    with pytest.raises(GovernedToolError, match="finite number"):
        registry.execute("set_threshold", {"threshold": value})
    assert calls == []
    assert events == []


def test_canonical_tool_argument_digest_rejects_non_finite_values():
    registry, _ = _registry(lambda _: "ok")
    with pytest.raises(GovernedToolError, match="canonical JSON"):
        registry._digest({"value": float("nan")})



def test_durable_consumer_is_authoritative_and_rejection_does_not_poison_local_state():
    attempts = []
    allowed = False

    def consume(approval):
        attempts.append(approval.approval_id)
        return allowed

    calls = []
    registry, _ = _registry(lambda args: calls.append(args) or "ok", consume=consume)
    args = {"profile": "python"}
    approval = _approval(args)
    with pytest.raises(GovernedToolError, match="consumed or could not be verified"):
        registry.execute("run_diagnostics", args, approval=approval)
    assert calls == []

    # A later durable decision can succeed; no process-local cache may veto it.
    allowed = True
    assert registry.execute("run_diagnostics", args, approval=approval) == "ok"
    assert calls == [args]
    assert attempts == ["a" * 32, "a" * 32]


def test_stateless_runtime_exposes_and_dispatches_only_non_approval_tools():
    calls = []
    registry, _ = _registry(lambda args: calls.append(args) or "ok")
    read_schema = {
        "type": "object",
        "properties": {"path": {"type": "string"}},
        "required": ["path"],
        "additionalProperties": False,
    }
    registry.register(ToolDefinition(
        name="read_project", capability="workspace.read",
        schema=read_schema, handler=lambda args: calls.append(args) or "read",
        approval_required=False,
    ))

    exposed = registry.read_only_schemas()
    assert [item["name"] for item in exposed] == ["read_project"]
    assert registry.execute_read_only("read_project", {"path": "README.md"}) == "read"
    with pytest.raises(GovernedToolError, match="disabled in the stateless agent runtime"):
        registry.execute_read_only("run_diagnostics", {"profile": "python"})
    assert calls == [{"path": "README.md"}]


def test_execution_tools_cannot_bypass_approval_or_use_non_boolean_policy():
    registry, _ = _registry(lambda _: "should not run")
    schema = {
        "type": "object",
        "properties": {},
        "required": [],
        "additionalProperties": False,
    }
    with pytest.raises(ValueError, match="must require explicit approval"):
        registry.register(ToolDefinition(
            name="unsafe_execution", capability="execution.run",
            schema=schema, handler=lambda _: "unsafe",
            approval_required=False,
        ))
    with pytest.raises(ValueError, match="must be boolean"):
        registry.register(ToolDefinition(
            name="invalid_policy", capability="workspace.read",
            schema=schema, handler=lambda _: "unsafe",
            approval_required=0,
        ))


@pytest.mark.parametrize("consumer_result", [False, None, 1, "consumed", [], {}])
def test_durable_approval_consumer_requires_exact_boolean_true(consumer_result):
    calls = []
    registry, events = _registry(
        lambda args: calls.append(args) or "should not execute",
        consume=lambda _approval: consumer_result,
    )
    args = {"profile": "python"}
    with pytest.raises(GovernedToolError, match="consumed or could not be verified"):
        registry.execute("run_diagnostics", args, approval=_approval(args))
    assert calls == []
    assert events == []

@pytest.mark.parametrize("expires_at", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_approval_expiration_is_rejected_before_consumption(expires_at):
    attempts = []
    registry, _ = _registry(
        lambda _: "must not execute",
        consume=lambda _: attempts.append(True) or True,
    )
    args = {"profile": "python"}
    with pytest.raises(GovernedToolError, match="approval does not match"):
        registry.execute("run_diagnostics", args, approval=_approval(args, expires_at=expires_at))
    assert attempts == []


@pytest.mark.parametrize("approval_id", ["", "approval-1", "a" * 31, "g" * 32, None])
def test_malformed_approval_identifier_is_rejected_before_consumption(approval_id):
    attempts = []
    registry, _ = _registry(lambda _: "must not execute", consume=lambda _: attempts.append(True) or True)
    args = {"profile": "python"}
    with pytest.raises(GovernedToolError, match="approval does not match"):
        registry.execute("run_diagnostics", args, approval=_approval(args, approval_id=approval_id))
    assert attempts == []



@pytest.mark.parametrize("issuer", [
    "",
    "https://",
    "https:///issuer",
    "http://identity.example",
    "https://user@identity.example",
    "https://user:password@identity.example",
    "https://identity.example?tenant=one",
    "https://identity.example#fragment",
    "https://identity.example:bad",
    "https://identity.example:99999",
    " https://identity.example",
    "https://identity.example\\\\@attacker.example",
])
def test_governed_registry_rejects_malformed_or_ambiguous_issuer_uris(issuer):
    with pytest.raises(ValueError, match="actor issuer"):
        GovernedToolRegistry(
            mode="agent",
            organization_id="org-1",
            project_id="project-1",
            actor_issuer=issuer,
            actor_subject="user-1",
            audit_sink=lambda _event: None,
        )


@pytest.mark.parametrize("issuer", [
    "https://identity.example",
    "https://identity.example/",
    "https://identity.example/tenant/oidc",
    "https://identity.example:8443/issuer",
])
def test_governed_registry_accepts_valid_https_issuer_uris(issuer):
    registry = GovernedToolRegistry(
        mode="agent",
        organization_id="org-1",
        project_id="project-1",
        actor_issuer=issuer,
        actor_subject="user-1",
        audit_sink=lambda _event: None,
    )
    assert registry._actor_issuer == issuer
