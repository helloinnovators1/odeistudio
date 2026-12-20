from types import SimpleNamespace

import pytest

from odei_api.services.agent_runtime import (
    AgentRunCancelled,
    AgentRuntimeError,
    _tool_schema_fingerprint,
    run_nexus_agent,
)
from odei_api.services.selected_excerpt_tools import SelectedExcerptTools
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

def test_agent_checkpoints_each_provider_response_and_completed_tool_round(tmp_path):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "print('ODEI')"}])
    client = FakeClient([
        _response([{
            "type": "function_call", "name": "read_attached_excerpt",
            "arguments": '{"path":"src/main.py"}', "call_id": "checkpoint_call_1",
        }]),
        _response([{"type": "message"}], "The file prints ODEI."),
    ])
    checkpoints = []
    evidence = []
    result = run_nexus_agent(
        client, model="test-model", task="Inspect the file",
        workspace_tools=tools, cloud_model_consent=True,
        continuation_sink=checkpoints.append,
        evidence_sink=evidence.append,
    )

    assert result.answer == "The file prints ODEI."
    assert [item["stage"] for item in checkpoints] == [
        "before_provider", "provider_response", "tool_round_completed",
        "provider_response", "run_completed",
    ]
    assert checkpoints[1]["history"][-1]["call_id"] == "checkpoint_call_1"
    assert checkpoints[2]["history"][-1]["type"] == "function_call_output"
    assert checkpoints[2]["tool_calls"] == 1
    assert checkpoints[3]["history"][-1]["type"] == "message"
    assert checkpoints[4]["terminal_result"]["answer"] == "The file prints ODEI."
    assert len(evidence) == 1
    assert evidence[0]["call_id"] == "checkpoint_call_1"
    assert evidence[0]["tool_name"] == "read_attached_excerpt"
    assert evidence[0]["outcome"] == "success"
    assert len(evidence[0]["arguments_sha256"]) == 64
    assert len(evidence[0]["result_sha256"]) == 64

def test_agent_persists_failed_governed_tool_result_evidence(tmp_path):
    from odei_api.services.governed_tool_registry import (
        GovernedToolError,
        GovernedToolRegistry,
        ToolDefinition,
    )
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "print('ODEI')"}])

    def fail_tool(_arguments):
        raise GovernedToolError("tool execution failed safely")

    governed = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=lambda _event: None,
    )
    governed.register(ToolDefinition(
        name="failing_read",
        capability="workspace.read",
        schema={
            "type": "object", "properties": {}, "required": [],
            "additionalProperties": False,
        },
        handler=fail_tool,
        approval_required=False,
    ))
    client = FakeClient([
        _response([{
            "type": "function_call", "name": "failing_read",
            "arguments": "{}", "call_id": "failed_evidence_call",
        }]),
        _response([{"type": "message"}], "The tool failed safely."),
    ])
    evidence = []

    result = run_nexus_agent(
        client, model="test-model", task="Inspect safely",
        workspace_tools=tools, cloud_model_consent=True,
        governed_registry=governed, evidence_sink=evidence.append,
    )

    assert result.answer == "The tool failed safely."
    assert len(evidence) == 1
    assert evidence[0]["call_id"] == "failed_evidence_call"
    assert evidence[0]["outcome"] == "failed"
    assert evidence[0]["arguments_sha256"] is not None
    assert len(evidence[0]["result_sha256"]) == 64


@pytest.mark.parametrize(
    "arguments",
    [
        '{"path":"src/main.py","path":"other.py"}',
        '{"path":NaN}',
        '{"path":Infinity}',
    ],
)
def test_agent_rejects_ambiguous_or_non_finite_tool_arguments(tmp_path, arguments):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "print('ODEI')"}])
    client = FakeClient([
        _response([{
            "type": "function_call", "name": "read_attached_excerpt",
            "arguments": arguments, "call_id": "invalid_json_call",
        }]),
        _response([{"type": "message"}], "Malformed arguments were rejected."),
    ])

    result = run_nexus_agent(
        client, model="test-model", task="Inspect the attached file",
        workspace_tools=tools, cloud_model_consent=True,
    )

    assert result.answer == "Malformed arguments were rejected."
    outputs = [
        item for item in client.responses.calls[1]["input"]
        if isinstance(item, dict) and item.get("type") == "function_call_output"
    ]
    assert len(outputs) == 1
    assert "error" in outputs[0]["output"]
    assert "print('ODEI')" not in outputs[0]["output"]



def test_agent_resumes_from_safe_tool_round_checkpoint_without_replaying_tools(tmp_path):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    workspace_files = [{"path": "src/main.py", "content": "print('ODEI')"}]
    tools = SelectedExcerptTools(workspace_files)
    original = FakeClient([
        _response([{
            "type": "function_call", "name": "read_attached_excerpt",
            "arguments": '{"path":"src/main.py"}', "call_id": "resume_call_1",
        }]),
        _response([{"type": "message"}], "Finished after inspection."),
    ])
    checkpoints = []
    run_nexus_agent(
        original, model="test-model", task="Inspect the attached file",
        workspace_tools=tools, cloud_model_consent=True, mode="agent",
        continuation_sink=checkpoints.append,
    )
    safe_checkpoint = {
        **checkpoints[2],
        "model": "test-model",
        "mode": "agent",
        "workspace_files": workspace_files,
    }

    resumed_client = FakeClient([
        _response([{"type": "message"}], "Recovered and completed."),
    ])
    resumed_checkpoints = []
    result = run_nexus_agent(
        resumed_client, model="test-model", task="",
        workspace_tools=SelectedExcerptTools(workspace_files),
        cloud_model_consent=True, mode="agent",
        resume_checkpoint=safe_checkpoint,
        continuation_sink=resumed_checkpoints.append,
    )

    assert result.answer == "Recovered and completed."
    assert result.tool_calls == 1
    assert result.tool_rounds == 1
    assert result.tool_names == ("read_attached_excerpt",)
    assert resumed_client.responses.calls[0]["input"] == safe_checkpoint["history"]
    assert len(resumed_client.responses.calls) == 1
    assert resumed_checkpoints[0]["stage"] == "before_provider"
    assert resumed_checkpoints[0]["seen_call_ids"] == ["resume_call_1"]


@pytest.mark.parametrize("stage", ["provider_response", "run_completed"])
def test_agent_rejects_unsafe_or_terminal_resume_checkpoint_before_provider(stage, tmp_path):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    client = FakeClient([])
    checkpoint = {
        "stage": stage,
        "history": [],
        "tool_rounds": 0,
        "tool_calls": 0,
        "seen_call_ids": [],
        "tool_names": [],
        "model": "test-model",
        "mode": "agent",
        "workspace_files": [{"path": "src/main.py", "content": "x"}],
    }
    if stage == "run_completed":
        checkpoint["terminal_result"] = {"output": "already completed"}
    with pytest.raises(AgentRuntimeError, match="safe replay boundary"):
        run_nexus_agent(
            client, model="test-model", task="",
            workspace_tools=SelectedExcerptTools([{"path": "src/main.py", "content": "x"}]),
            cloud_model_consent=True, resume_checkpoint=checkpoint,
        )
    assert client.responses.calls == []


def test_agent_rejects_resume_checkpoint_with_mismatched_model_or_mode(tmp_path):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    client = FakeClient([])
    checkpoint = {
        "stage": "before_provider",
        "history": [{"role": "user", "content": "Inspect this"}],
        "tool_rounds": 0,
        "tool_calls": 0,
        "seen_call_ids": [],
        "tool_names": [],
        "model": "different-model",
        "mode": "agent",
        "workspace_files": [{"path": "src/main.py", "content": "x"}],
    }
    with pytest.raises(AgentRuntimeError, match="model or mode"):
        run_nexus_agent(
            client, model="test-model", task="",
            workspace_tools=SelectedExcerptTools([{"path": "src/main.py", "content": "x"}]),
            cloud_model_consent=True, resume_checkpoint=checkpoint,
        )
    assert client.responses.calls == []


def test_agent_rejects_resume_checkpoint_with_inconsistent_call_history(tmp_path):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    client = FakeClient([])
    checkpoint = {
        "stage": "tool_round_completed",
        "history": [
            {"type": "function_call", "call_id": "different-call"},
            {"type": "function_call_output", "call_id": "different-call", "output": "ok"},
        ],
        "tool_rounds": 1,
        "tool_calls": 1,
        "seen_call_ids": ["expected-call"],
        "tool_names": ["read_attached_excerpt"],
        "model": "test-model",
        "mode": "agent",
        "tool_schema_sha256": _tool_schema_fingerprint(SelectedExcerptTools([{"path": "src/main.py", "content": "x"}]).schemas()),
        "workspace_files": [{"path": "src/main.py", "content": "x"}],
    }
    with pytest.raises(AgentRuntimeError, match="replay counters"):
        run_nexus_agent(
            client, model="test-model", task="",
            workspace_tools=SelectedExcerptTools([{"path": "src/main.py", "content": "x"}]),
            cloud_model_consent=True, resume_checkpoint=checkpoint,
        )
    assert client.responses.calls == []



def test_agent_rejects_resume_when_attached_workspace_context_changes():
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    client = FakeClient([])
    checkpoint = {
        "stage": "before_provider",
        "history": [{"role": "user", "content": "Inspect this"}],
        "tool_rounds": 0,
        "tool_calls": 0,
        "seen_call_ids": [],
        "tool_names": [],
        "model": "test-model",
        "mode": "agent",
        "tool_schema_sha256": _tool_schema_fingerprint(SelectedExcerptTools([{"path": "src/main.py", "content": "x"}]).schemas()),
        "workspace_files": [{"path": "src/original.py", "content": "trusted snapshot"}],
    }
    with pytest.raises(AgentRuntimeError, match="workspace context"):
        run_nexus_agent(
            client, model="test-model", task="",
            workspace_tools=SelectedExcerptTools([
                {"path": "src/replaced.py", "content": "different snapshot"},
            ]),
            cloud_model_consent=True, resume_checkpoint=checkpoint,
        )
    assert client.responses.calls == []


def test_agent_rejects_resume_when_tool_schema_changes():
    workspace_files = [{"path": "src/main.py", "content": "print('ODEI')"}]
    original_tools = SelectedExcerptTools(workspace_files)
    client = FakeClient([_response([{"type": "message"}], "checkpoint")])
    checkpoints = []
    run_nexus_agent(
        client, model="test-model", task="Inspect",
        workspace_tools=original_tools, cloud_model_consent=True,
        continuation_sink=checkpoints.append,
    )
    checkpoint = {
        **checkpoints[0], "model": "test-model", "mode": "agent",
        "workspace_files": workspace_files,
    }
    altered_tools = SelectedExcerptTools(workspace_files)
    original_schemas = altered_tools.schemas
    altered_tools.schemas = lambda: [*original_schemas(), {
        "type": "function", "name": "unexpected_tool",
        "description": "A changed tool contract.", "strict": True,
        "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    }]
    resumed_client = FakeClient([])
    with pytest.raises(AgentRuntimeError, match="tool schema"):
        run_nexus_agent(
            resumed_client, model="test-model", task="",
            workspace_tools=altered_tools, cloud_model_consent=True,
            resume_checkpoint=checkpoint,
        )
    assert resumed_client.responses.calls == []


def test_agent_rejects_resume_when_governed_identity_or_permissions_change():
    from odei_api.services.governed_tool_registry import (
        GovernedToolRegistry,
        ToolDefinition,
    )
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    workspace_files = [{"path": "src/main.py", "content": "print('ODEI')"}]
    tools = SelectedExcerptTools(workspace_files)

    def registry_for(project_id):
        registry = GovernedToolRegistry(
            mode="agent", organization_id="org-1", project_id=project_id,
            actor_issuer="https://identity.example", actor_subject="user-1",
            audit_sink=lambda _: None,
        )
        for definition in tools.schemas():
            name = definition["name"]
            registry.register(ToolDefinition(
                name=name,
                capability="patch.propose" if name == "propose_attached_file_change" else "workspace.read",
                schema=definition["parameters"],
                handler=lambda arguments, tool_name=name: tools.execute(tool_name, arguments),
                description=definition["description"],
                approval_required=False,
            ))
        return registry

    checkpoints = []
    run_nexus_agent(
        FakeClient([_response([{"type": "message"}], "checkpoint")]),
        model="test-model", task="Inspect", workspace_tools=tools,
        cloud_model_consent=True, governed_registry=registry_for("project-1"),
        continuation_sink=checkpoints.append,
    )
    checkpoint = {
        **checkpoints[0], "model": "test-model", "mode": "agent",
        "workspace_files": workspace_files,
    }
    assert len(checkpoint["execution_context_sha256"]) == 64

    resumed_client = FakeClient([])
    with pytest.raises(AgentRuntimeError, match="identity or governed permission context"):
        run_nexus_agent(
            resumed_client, model="test-model", task="",
            workspace_tools=SelectedExcerptTools(workspace_files),
            cloud_model_consent=True, governed_registry=registry_for("project-2"),
            resume_checkpoint=checkpoint,
        )
    assert resumed_client.responses.calls == []


def test_cooperative_stop_waits_for_inflight_tool_round_safe_checkpoint(tmp_path) -> None:
    from threading import Event

    source = tmp_path / "main.py"
    source.write_text("print('ODEI')\n", encoding="utf-8")
    registry = WorkspaceHandleRegistry()
    workspace_id = registry.register_selected_root(tmp_path)
    tools = ReadOnlyWorkspaceTools(registry, workspace_id)
    stop_requested = Event()
    checkpoints = []

    class SerializableFunctionCall:
        type = "function_call"
        name = "read_project_file"
        arguments = '{"path":"main.py"}'
        call_id = "call_stop_1"

        def model_dump(self, mode="json"):
            return {
                "type": self.type, "name": self.name,
                "arguments": self.arguments, "call_id": self.call_id,
            }

    class StopAfterProviderResponse(FakeResponses):
        def create(self, **kwargs):
            response = super().create(**kwargs)
            if len(self.calls) == 1:
                # The provider call was already in flight when stop was requested.
                stop_requested.set()
            return response

    client = FakeClient([
        _response([SerializableFunctionCall()]),
        _response([SimpleNamespace(type="message")], "finished"),
    ])
    client.responses = StopAfterProviderResponse(client.responses._responses)
    try:
        with pytest.raises(AgentRunCancelled, match="cooperative stop boundary"):
            run_nexus_agent(
                client, model="test-model", task="Read main.py",
                workspace_tools=tools, cloud_model_consent=True,
                cooperative_stop_check=stop_requested.is_set,
                continuation_sink=checkpoints.append,
            )
        assert len(client.responses.calls) == 1
        assert source.read_text(encoding="utf-8") == "print('ODEI')\n"
        assert [item["stage"] for item in checkpoints][-2:] == [
            "provider_response", "tool_round_completed",
        ]
    finally:
        registry.close()


def test_cooperative_stop_before_first_provider_uses_before_provider_checkpoint(tmp_path) -> None:
    from threading import Event

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "print('ready')"}])
    stop_requested = Event()
    stop_requested.set()
    checkpoints = []
    client = FakeClient([])
    with pytest.raises(AgentRunCancelled, match="cooperative stop boundary"):
        run_nexus_agent(
            client, model="test-model", task="Inspect the selected file",
            workspace_tools=tools, cloud_model_consent=True,
            cooperative_stop_check=stop_requested.is_set,
            continuation_sink=checkpoints.append,
        )
    assert checkpoints[-1]["stage"] == "before_provider"
    assert client.responses.calls == []
