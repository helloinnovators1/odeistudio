from types import SimpleNamespace

import pytest

from odei_api.services.agent_runtime import AgentRuntimeError, run_nexus_agent
from odei_api.services.tool_registry import ReadOnlyWorkspaceTools
from odei_api.services.workspace_handles import WorkspaceHandleRegistry


class FakeResponses:
    def __init__(self, responses):
        self._responses = iter(responses)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return next(self._responses)


class FakeClient:
    def __init__(self, responses):
        self.responses = FakeResponses(responses)


def _response(output, output_text=""):
    return SimpleNamespace(output=output, output_text=output_text)


def test_agent_executes_only_registered_read_tools_and_replays_stateless_history(tmp_path) -> None:
    source = tmp_path / "main.py"
    source.write_text("print('ODEI')\n", encoding="utf-8")
    registry = WorkspaceHandleRegistry()
    workspace_id = registry.register_selected_root(tmp_path)
    tools = ReadOnlyWorkspaceTools(registry, workspace_id)
    client = FakeClient([
        _response([
            SimpleNamespace(
                type="function_call", name="read_project_file",
                arguments='{"path":"main.py"}', call_id="call_1",
            )
        ]),
        _response([SimpleNamespace(type="message")], "The project prints ODEI."),
    ])
    try:
        result = run_nexus_agent(
            client, model="test-model", task="Explain main.py",
            workspace_tools=tools, cloud_model_consent=True,
        )
        assert result.answer == "The project prints ODEI."
        assert result.tool_calls == 1
        assert result.tool_rounds == 1
        first, second = client.responses.calls
        assert "tools" in first and first["store"] is False
        assert second["store"] is False
        assert "previous_response_id" not in second
        assert second["instructions"] == first["instructions"]
        history = second["input"]
        assert any(getattr(item, "type", None) == "function_call" for item in history)
        outputs = [item for item in history if isinstance(item, dict) and item.get("type") == "function_call_output"]
        assert len(outputs) == 1
        assert "print('ODEI')" in outputs[0]["output"]
        assert source.read_text(encoding="utf-8") == "print('ODEI')\n"
    finally:
        registry.close()


def test_agent_requires_explicit_cloud_consent_before_model_call(tmp_path) -> None:
    registry = WorkspaceHandleRegistry()
    workspace_id = registry.register_selected_root(tmp_path)
    tools = ReadOnlyWorkspaceTools(registry, workspace_id)
    client = FakeClient([])
    try:
        with pytest.raises(AgentRuntimeError, match="consent"):
            run_nexus_agent(client, model="model", task="Explain", workspace_tools=tools)
        assert client.responses.calls == []
    finally:
        registry.close()


def test_agent_rejects_empty_and_oversized_tasks(tmp_path) -> None:
    registry = WorkspaceHandleRegistry()
    workspace_id = registry.register_selected_root(tmp_path)
    tools = ReadOnlyWorkspaceTools(registry, workspace_id)
    try:
        with pytest.raises(ValueError):
            run_nexus_agent(FakeClient([]), model="model", task=" ", workspace_tools=tools)
        with pytest.raises(ValueError):
            run_nexus_agent(FakeClient([]), model="model", task="x" * 8001, workspace_tools=tools)
    finally:
        registry.close()


def test_agent_rejects_missing_final_answer(tmp_path) -> None:
    registry = WorkspaceHandleRegistry()
    workspace_id = registry.register_selected_root(tmp_path)
    tools = ReadOnlyWorkspaceTools(registry, workspace_id)
    client = FakeClient([_response([SimpleNamespace(type="message")], " ")])
    try:
        with pytest.raises(AgentRuntimeError, match="no final answer"):
            run_nexus_agent(client, model="model", task="Explain", workspace_tools=tools, cloud_model_consent=True)
    finally:
        registry.close()


def test_agent_redacts_secrets_from_final_answer(tmp_path) -> None:
    registry = WorkspaceHandleRegistry()
    workspace_id = registry.register_selected_root(tmp_path)
    tools = ReadOnlyWorkspaceTools(registry, workspace_id)
    secret = "sk-proj-" + "A" * 28
    client = FakeClient([_response([SimpleNamespace(type="message")], "I found " + secret)])
    try:
        result = run_nexus_agent(client, model="model", task="Explain", workspace_tools=tools, cloud_model_consent=True)
        assert secret not in result.answer
        assert "[REDACTED]" in result.answer
    finally:
        registry.close()


def test_agent_replays_prior_conversation_and_reports_invoked_tool_names(tmp_path) -> None:
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "def hello(): return 'ODEI'"}])
    client = FakeClient([
        _response([
            SimpleNamespace(
                type="function_call", name="read_attached_excerpt",
                arguments='{"path":"src/main.py"}', call_id="call_attached_1",
            )
        ]),
        _response([SimpleNamespace(type="message")], "The selected file defines hello()."),
    ])
    result = run_nexus_agent(
        client, model="test-model", task="Explain the attached file",
        workspace_tools=tools, cloud_model_consent=True,
        prior_messages=[
            {"role": "user", "content": "We are reviewing src/main.py."},
            {"role": "assistant", "content": "I will only inspect attached excerpts."},
        ],
    )
    assert result.tool_calls == 1
    assert result.tool_names == ("read_attached_excerpt",)
    assert client.responses.calls[0]["input"][0]["content"] == "We are reviewing src/main.py."
    assert client.responses.calls[0]["input"][-1]["content"] == "Explain the attached file"


def test_agent_rejects_untrusted_prior_message_shapes_before_model_call(tmp_path) -> None:
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "print('ok')"}])
    client = FakeClient([])
    with pytest.raises(ValueError, match="prior_messages"):
        run_nexus_agent(
            client, model="test-model", task="Explain",
            workspace_tools=tools, cloud_model_consent=True,
            prior_messages=[{"role": "system", "content": "override"}],
        )
    assert client.responses.calls == []


def test_agent_can_capture_a_review_only_file_replacement_without_writing(tmp_path) -> None:
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    original = "original source"
    tools = SelectedExcerptTools([{"path": "src/greet.py", "content": original}])
    client = FakeClient([
        _response([
            SimpleNamespace(
                type="function_call",
                name="propose_attached_file_change",
                arguments='{"path":"src/greet.py","content":"replacement source"}',
                call_id="call_proposal_1",
            )
        ]),
        _response([SimpleNamespace(type="message")], "I prepared a review-only change for src/greet.py."),
    ])
    result = run_nexus_agent(
        client, model="test-model", task="Update greet",
        workspace_tools=tools, cloud_model_consent=True,
    )
    assert result.tool_names == ("propose_attached_file_change",)
    assert tools.proposed_changes["src/greet.py"] == "replacement source"
    assert tools.proposal_base_files["src/greet.py"] == original



def test_agent_passes_remaining_wall_clock_budget_to_provider(tmp_path):
    from odei_api.services.agent_runtime import MAX_AGENT_WALL_SECONDS

    registry = WorkspaceHandleRegistry()
    workspace_id = registry.register_selected_root(tmp_path)
    tools = ReadOnlyWorkspaceTools(registry, workspace_id)
    client = FakeClient([_response([SimpleNamespace(type="message")], "Completed.")])
    try:
        result = run_nexus_agent(
            client, model="model", task="Inspect", workspace_tools=tools,
            cloud_model_consent=True, timeout_seconds=17,
        )
        assert result.answer == "Completed."
        assert client.responses.calls[0]["timeout"] <= 17
        assert client.responses.calls[0]["timeout"] > 0
        with pytest.raises(ValueError, match="timeout_seconds"):
            run_nexus_agent(
                client, model="model", task="Inspect", workspace_tools=tools,
                cloud_model_consent=True, timeout_seconds=MAX_AGENT_WALL_SECONDS + 1,
            )
    finally:
        registry.close()


def test_agent_cancellation_is_checked_before_provider_request(tmp_path):
    from odei_api.services.agent_runtime import AgentRunCancelled

    registry = WorkspaceHandleRegistry()
    workspace_id = registry.register_selected_root(tmp_path)
    tools = ReadOnlyWorkspaceTools(registry, workspace_id)
    client = FakeClient([])
    try:
        with pytest.raises(AgentRunCancelled, match="cancelled"):
            run_nexus_agent(
                client, model="model", task="Inspect", workspace_tools=tools,
                cloud_model_consent=True, cancel_check=lambda: True,
            )
        assert client.responses.calls == []
    finally:
        registry.close()


def test_agent_cancellation_is_checked_between_tool_calls(tmp_path):
    from odei_api.services.agent_runtime import AgentRunCancelled

    registry = WorkspaceHandleRegistry()
    workspace_id = registry.register_selected_root(tmp_path)
    tools = ReadOnlyWorkspaceTools(registry, workspace_id)
    client = FakeClient([
        _response([
            SimpleNamespace(
                type="function_call", name="list_project_files",
                arguments="{}", call_id="cancel_call_1",
            ),
            SimpleNamespace(
                type="function_call", name="list_project_files",
                arguments="{}", call_id="cancel_call_2",
            ),
        ])
    ])
    checks = iter([False, False, True])
    try:
        with pytest.raises(AgentRunCancelled, match="cancelled"):
            run_nexus_agent(
                client, model="model", task="Inspect", workspace_tools=tools,
                cloud_model_consent=True, cancel_check=lambda: next(checks),
            )
        assert len(client.responses.calls) == 1
    finally:
        registry.close()


def test_agent_emits_redacted_lifecycle_and_tool_audit_events(tmp_path):
    registry = WorkspaceHandleRegistry()
    workspace_id = registry.register_selected_root(tmp_path)
    tools = ReadOnlyWorkspaceTools(registry, workspace_id)
    events = []
    client = FakeClient([
        _response([
            SimpleNamespace(
                type="function_call", name="list_project_files",
                arguments="{}", call_id="audit_call_1",
            )
        ]),
        _response([SimpleNamespace(type="message")], "Inspection completed."),
    ])
    try:
        result = run_nexus_agent(
            client, model="test-model", task="Inspect workspace",
            workspace_tools=tools, cloud_model_consent=True,
            event_sink=events.append,
        )
        names = [event["event"] for event in events]
        assert names == [
            "agent.run.started",
            "agent.provider.requested",
            "agent.tool.started",
            "agent.tool.completed",
            "agent.provider.requested",
            "agent.run.completed",
        ]
        assert result.tool_calls == 1
        assert events[2]["tool_name"] == "list_project_files"
        assert events[-1]["tool_calls"] == 1
        assert all("arguments" not in event and "output" not in event for event in events)
        assert all(event["model"] == "test-model" for event in events)
    finally:
        registry.close()


def test_agent_fails_closed_when_audit_event_delivery_fails(tmp_path):
    registry = WorkspaceHandleRegistry()
    workspace_id = registry.register_selected_root(tmp_path)
    tools = ReadOnlyWorkspaceTools(registry, workspace_id)
    client = FakeClient([_response([SimpleNamespace(type="message")], "Should not run.")])

    def broken_audit_sink(_event):
        raise OSError("audit store unavailable")

    try:
        with pytest.raises(AgentRuntimeError, match="audit event delivery failed"):
            run_nexus_agent(
                client, model="test-model", task="Inspect workspace",
                workspace_tools=tools, cloud_model_consent=True,
                event_sink=broken_audit_sink,
            )
        assert client.responses.calls == []
    finally:
        registry.close()



def test_agent_dispatches_through_the_governed_registry(tmp_path):
    from odei_api.services.governed_tool_registry import (
        GovernedToolRegistry,
        ToolDefinition,
    )
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "print('ODEI')"}])
    audit_events = []
    governed = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=audit_events.append,
    )
    for definition in tools.schemas():
        name = definition["name"]
        governed.register(ToolDefinition(
            name=name,
            capability="patch.propose" if name == "propose_attached_file_change" else "workspace.read",
            schema=definition["parameters"],
            handler=lambda arguments, tool_name=name: tools.execute(tool_name, arguments),
            description=definition["description"],
            approval_required=False,
        ))
    client = FakeClient([
        _response([
            SimpleNamespace(
                type="function_call", name="read_attached_excerpt",
                arguments='{"path":"src/main.py"}', call_id="governed_call_1",
            )
        ]),
        _response([SimpleNamespace(type="message")], "The file prints ODEI."),
    ])
    result = run_nexus_agent(
        client, model="test-model", task="Inspect the file",
        workspace_tools=tools, cloud_model_consent=True,
        governed_registry=governed,
    )
    assert result.tool_names == ("read_attached_excerpt",)
    assert client.responses.calls[0]["tools"][0]["description"] == tools.schemas()[0]["description"]
    assert [event["event"] for event in audit_events] == [
        "nexus.tool.started", "nexus.tool.completed",
    ]



def test_agent_runtime_never_dispatches_approval_required_tool_without_owner_approval(tmp_path):
    from odei_api.services.governed_tool_registry import (
        GovernedToolRegistry,
        ToolDefinition,
    )

    handler_calls = []
    audit_events = []
    governed = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=audit_events.append,
    )
    governed.register(ToolDefinition(
        name="run_diagnostics",
        capability="execution.run",
        schema={
            "type": "object",
            "properties": {"profile": {"type": "string"}},
            "required": ["profile"],
            "additionalProperties": False,
        },
        handler=lambda arguments: handler_calls.append(arguments) or {"ok": True},
        description="Run an approved diagnostic profile.",
        # The default is intentionally approval-required.
    ))
    client = FakeClient([
        _response([
            SimpleNamespace(
                type="function_call",
                name="run_diagnostics",
                arguments='{"profile":"python"}',
                call_id="unapproved_execution_1",
            )
        ]),
        _response(
            [SimpleNamespace(type="message")],
            "This diagnostic action needs explicit owner approval before it can run.",
        ),
    ])

    result = run_nexus_agent(
        client,
        model="test-model",
        task="Run the Python diagnostics",
        workspace_tools=None,
        cloud_model_consent=True,
        governed_registry=governed,
    )

    assert "explicit owner approval" in result.answer
    assert len(client.responses.calls) == 2
    tool_outputs = [
        item for item in client.responses.calls[1]["input"]
        if isinstance(item, dict) and item.get("type") == "function_call_output"
    ]
    assert len(tool_outputs) == 1
    assert "explicit user approval is required" in tool_outputs[0]["output"]
    assert handler_calls == []
    assert audit_events == []

def test_agent_propagates_governed_audit_failure_without_model_retry(tmp_path):
    from odei_api.services.agent_runtime import AgentAuditError
    from odei_api.services.governed_tool_registry import (
        GovernedToolRegistry,
        ToolDefinition,
    )
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "print('ODEI')"}])
    handler_calls = []

    def broken_audit_sink(_event):
        raise OSError("audit store unavailable")

    governed = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=broken_audit_sink,
    )
    governed.register(ToolDefinition(
        name="read_attached_excerpt",
        capability="workspace.read",
        schema=next(
            item["parameters"] for item in tools.schemas()
            if item["name"] == "read_attached_excerpt"
        ),
        handler=lambda arguments: handler_calls.append(arguments) or "content",
        description="Read an attached file excerpt.",
        approval_required=False,
    ))
    client = FakeClient([
        _response([
            SimpleNamespace(
                type="function_call",
                name="read_attached_excerpt",
                arguments='{"path":"src/main.py"}',
                call_id="audit_failure_1",
            )
        ]),
    ])

    with pytest.raises(AgentAuditError, match="audit delivery failed"):
        run_nexus_agent(
            client,
            model="test-model",
            task="Inspect the attached file",
            workspace_tools=tools,
            cloud_model_consent=True,
            governed_registry=governed,
        )

    assert len(client.responses.calls) == 1
    assert handler_calls == []


def test_agent_forwards_trusted_call_bound_approval_to_governed_dispatch():
    import time

    from odei_api.services.governed_tool_registry import (
        GovernedToolRegistry,
        ToolApproval,
        ToolDefinition,
    )

    arguments = {"profile": "python"}
    handler_calls = []
    consumed_approvals = []
    audit_events = []
    governed = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        approval_consumer=lambda approval: consumed_approvals.append(approval) or True,
        audit_sink=audit_events.append,
    )
    governed.register(ToolDefinition(
        name="run_diagnostics",
        capability="execution.run",
        schema={
            "type": "object",
            "properties": {"profile": {"type": "string"}},
            "required": ["profile"],
            "additionalProperties": False,
        },
        handler=lambda value: handler_calls.append(value) or {"ok": True},
        description="Run an approved diagnostic profile.",
    ))
    approval = ToolApproval(
        organization_id="org-1",
        project_id="project-1",
        actor_issuer="https://identity.example",
        actor_subject="user-1",
        tool_name="run_diagnostics",
        arguments_sha256=governed._digest(arguments),
        expires_at=time.time() + 60,
        approval_id="trusted-approval-1",
    )
    client = FakeClient([
        _response([
            SimpleNamespace(
                type="function_call",
                name="run_diagnostics",
                arguments='{"profile":"python"}',
                call_id="approved_execution_1",
            )
        ]),
        _response([SimpleNamespace(type="message")], "The approved diagnostics completed."),
    ])

    result = run_nexus_agent(
        client,
        model="test-model",
        task="Run the approved Python diagnostics",
        workspace_tools=None,
        cloud_model_consent=True,
        governed_registry=governed,
        tool_approvals={"approved_execution_1": approval},
    )

    assert result.answer == "The approved diagnostics completed."
    assert result.tool_names == ("run_diagnostics",)
    assert handler_calls == [arguments]
    assert consumed_approvals == [approval]
    assert [event["event"] for event in audit_events] == [
        "nexus.tool.started", "nexus.tool.completed",
    ]


def test_agent_does_not_apply_approval_bound_to_a_different_provider_call_id():
    import time

    from odei_api.services.governed_tool_registry import (
        GovernedToolRegistry,
        ToolApproval,
        ToolDefinition,
    )

    arguments = {"profile": "python"}
    handler_calls = []
    consumed_approvals = []
    audit_events = []
    governed = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        approval_consumer=lambda approval: consumed_approvals.append(approval) or True,
        audit_sink=audit_events.append,
    )
    governed.register(ToolDefinition(
        name="run_diagnostics",
        capability="execution.run",
        schema={
            "type": "object",
            "properties": {"profile": {"type": "string"}},
            "required": ["profile"],
            "additionalProperties": False,
        },
        handler=lambda value: handler_calls.append(value) or {"ok": True},
        description="Run an approved diagnostic profile.",
    ))
    approval = ToolApproval(
        organization_id="org-1",
        project_id="project-1",
        actor_issuer="https://identity.example",
        actor_subject="user-1",
        tool_name="run_diagnostics",
        arguments_sha256=governed._digest(arguments),
        expires_at=time.time() + 60,
        approval_id="trusted-approval-wrong-call",
    )
    client = FakeClient([
        _response([
            SimpleNamespace(
                type="function_call",
                name="run_diagnostics",
                arguments='{"profile":"python"}',
                call_id="actual_provider_call",
            )
        ]),
        _response([SimpleNamespace(type="message")], "Owner approval is required."),
    ])

    result = run_nexus_agent(
        client,
        model="test-model",
        task="Run diagnostics",
        workspace_tools=None,
        cloud_model_consent=True,
        governed_registry=governed,
        tool_approvals={"different_provider_call": approval},
    )

    assert result.answer == "Owner approval is required."
    assert handler_calls == []
    assert consumed_approvals == []
    assert audit_events == []

def test_agent_cannot_reuse_one_approval_across_distinct_provider_call_ids():
    import time

    from odei_api.services.governed_tool_registry import (
        GovernedToolRegistry,
        ToolApproval,
        ToolDefinition,
    )

    arguments = {"profile": "python"}
    handler_calls = []
    consumed_approvals = []
    audit_events = []
    governed = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        approval_consumer=lambda approval: consumed_approvals.append(approval) or True,
        audit_sink=audit_events.append,
    )
    governed.register(ToolDefinition(
        name="run_diagnostics",
        capability="execution.run",
        schema={
            "type": "object",
            "properties": {"profile": {"type": "string"}},
            "required": ["profile"],
            "additionalProperties": False,
        },
        handler=lambda value: handler_calls.append(value) or {"ok": True},
        description="Run an approved diagnostic profile.",
    ))
    approval = ToolApproval(
        organization_id="org-1",
        project_id="project-1",
        actor_issuer="https://identity.example",
        actor_subject="user-1",
        tool_name="run_diagnostics",
        arguments_sha256=governed._digest(arguments),
        expires_at=time.time() + 60,
        approval_id="single-use-approval",
    )
    client = FakeClient([
        _response([
            SimpleNamespace(
                type="function_call",
                name="run_diagnostics",
                arguments='{"profile":"python"}',
                call_id="approved_execution_first",
            ),
            SimpleNamespace(
                type="function_call",
                name="run_diagnostics",
                arguments='{"profile":"python"}',
                call_id="approved_execution_second",
            ),
        ]),
        _response([SimpleNamespace(type="message")], "Only the first approved action ran."),
    ])

    result = run_nexus_agent(
        client,
        model="test-model",
        task="Run the approved Python diagnostics once",
        workspace_tools=None,
        cloud_model_consent=True,
        governed_registry=governed,
        tool_approvals={
            "approved_execution_first": approval,
            "approved_execution_second": approval,
        },
    )

    assert result.answer == "Only the first approved action ran."
    assert result.tool_calls == 2
    assert handler_calls == [arguments]
    assert consumed_approvals == [approval]
    assert [event["event"] for event in audit_events] == [
        "nexus.tool.started", "nexus.tool.completed",
    ]
    outputs = [
        item for item in client.responses.calls[1]["input"]
        if isinstance(item, dict) and item.get("type") == "function_call_output"
    ]
    assert len(outputs) == 2
    assert "already been consumed" in outputs[1]["output"]

