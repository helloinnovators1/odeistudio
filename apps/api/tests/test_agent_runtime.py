from types import SimpleNamespace

import pytest

from odei_api.services.agent_runtime import (
    MAX_TOOL_ARGUMENT_CHARS,
    AgentRuntimeError,
    AgentToolOutcomeUncertain,
    run_nexus_agent,
)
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


def _governed_registry_for_tools(tools):
    from odei_api.services.governed_tool_registry import (
        GovernedToolRegistry,
        ToolDefinition,
    )

    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=lambda _event: None,
    )
    for schema in tools.schemas():
        name = schema["name"]
        registry.register(ToolDefinition(
            name=name, capability="workspace.read",
            schema=schema["parameters"],
            handler=lambda arguments, tool_name=name: tools.execute(tool_name, arguments),
            approval_required=False,
        ))
    return registry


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


@pytest.mark.parametrize("prior_messages", [
    type("CustomMessageList", (list,), {})(
        [{"role": "user", "content": "Continue"}]
    ),
    [type("CustomMessage", (dict,), {})({"role": "user", "content": "Continue"})],
])
def test_agent_rejects_custom_prior_message_containers(prior_messages):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    client = FakeClient([])
    with pytest.raises(ValueError, match="prior_messages"):
        run_nexus_agent(
            client, model="test-model", task="Inspect",
            workspace_tools=SelectedExcerptTools([{"path": "README.md", "content": ""}]), cloud_model_consent=True,
            prior_messages=prior_messages,
        )
    assert client.responses.calls == []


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


@pytest.mark.parametrize(
    ("field", "value", "exception", "error"),
    [
        ("task", None, TypeError, "task must be a string"),
        ("task", 42, TypeError, "task must be a string"),
        ("model", None, TypeError, "model must be a string"),
        ("model", "   ", ValueError, "model must be a non-empty string"),
        ("mode", None, TypeError, "mode must be a string"),
    ],
)
def test_agent_rejects_invalid_core_input_types_before_any_side_effect(
    tmp_path, field, value, exception, error,
):
    registry = WorkspaceHandleRegistry()
    workspace_id = registry.register_selected_root(tmp_path)
    tools = ReadOnlyWorkspaceTools(registry, workspace_id)
    client = FakeClient([])
    kwargs = {
        "client": client, "model": "test-model", "task": "Inspect",
        "workspace_tools": tools, "cloud_model_consent": True,
    }
    kwargs[field] = value
    checkpoints = []
    kwargs["checkpoint_sink"] = checkpoints.append
    try:
        with pytest.raises(exception, match=error):
            run_nexus_agent(**kwargs)
        assert client.responses.calls == []
        assert checkpoints == []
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
        # The provider has already returned the batch; cancellation is enforced before the first tool dispatch.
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


def test_agent_applies_durable_steering_between_model_turns(tmp_path):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "print('ODEI')"}])
    client = FakeClient([
        _response([SimpleNamespace(type="message")], "Initial answer."),
        _response([SimpleNamespace(type="message")], "Updated answer with the requested focus."),
    ])
    pending = iter(["Focus on error handling instead.", None])
    events = []
    result = run_nexus_agent(
        client, model="test-model", task="Review this file",
        workspace_tools=tools, cloud_model_consent=True,
        steer_check=lambda: next(pending), event_sink=events.append,
    )
    assert result.answer == "Updated answer with the requested focus."
    assert len(client.responses.calls) == 2
    replayed = client.responses.calls[1]["input"]
    assert replayed[-2] == {"role": "assistant", "content": "Initial answer."}
    assert replayed[-1] == {"role": "user", "content": "Focus on error handling instead."}
    assert "agent.run.steered" in [event["event"] for event in events]


def test_agent_observes_interrupt_after_provider_final_answer(tmp_path):
    from odei_api.services.agent_runtime import AgentRunCancelled
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "print('ODEI')"}])
    client = FakeClient([_response([SimpleNamespace(type="message")], "Final answer.")])
    checks = iter([False, True])
    with pytest.raises(AgentRunCancelled, match="cancelled"):
        run_nexus_agent(
            client, model="test-model", task="Review",
            workspace_tools=tools, cloud_model_consent=True,
            cancel_check=lambda: next(checks),
        )
    assert len(client.responses.calls) == 1



def test_agent_persists_checkpoint_boundaries_before_and_after_read_tool_dispatch(tmp_path):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "print('safe')"}])
    client = FakeClient([
        _response([
            SimpleNamespace(
                type="function_call", name="read_attached_excerpt",
                arguments='{"path":"src/main.py"}', call_id="checkpoint_call_1",
            )
        ]),
        _response([SimpleNamespace(type="message")], "Inspection complete."),
    ])
    checkpoints = []
    result = run_nexus_agent(
        client, model="test-model", task="Inspect",
        workspace_tools=tools, cloud_model_consent=True,
        checkpoint_sink=checkpoints.append,
    )
    assert result.answer == "Inspection complete."
    phases = [item["phase"] for item in checkpoints]
    assert phases == ["provider_requested", "tool_calls_pending", "tool_results_recorded", "final_answer"]
    assert checkpoints[0]["history"][-1] == {"role": "user", "content": "Inspect"}
    pending = checkpoints[1]["pending_tool_calls"][0]
    assert pending["name"] == "read_attached_excerpt"
    assert pending["call_id"] == "checkpoint_call_1"
    assert checkpoints[2]["history"][-1]["type"] == "function_call_output"
    assert "safe" in checkpoints[2]["history"][-1]["output"]
    assert checkpoints[-1]["final_answer"] == "Inspection complete."


def test_agent_rejects_dict_subclass_provider_checkpoint_items():
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    class CustomOutput(dict):
        def items(self):
            raise AssertionError("custom mapping method must not be invoked")

    client = FakeClient([_response([CustomOutput({"type": "message"})], "Done.")])
    checkpoints = []
    with pytest.raises(AgentRuntimeError, match="provider output cannot be checkpointed safely"):
        run_nexus_agent(
            client, model="test-model", task="Inspect",
            workspace_tools=SelectedExcerptTools([{"path": "README.md", "content": ""}]), cloud_model_consent=True,
            checkpoint_sink=checkpoints.append,
        )
    assert len(client.responses.calls) == 1
    assert checkpoints == [{"schema_version": 1, "phase": "provider_requested", "model": "test-model", "mode": "agent", "history": [{"role": "user", "content": "Inspect"}], "tool_calls": 0, "tool_rounds": 0, "seen_call_ids": [], "invoked_tools": []}]


def test_agent_stops_when_durable_checkpoint_delivery_fails(tmp_path):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "print('safe')"}])
    client = FakeClient([_response([SimpleNamespace(type="message")], "Must not return.")])

    def unavailable(_snapshot):
        raise OSError("checkpoint database unavailable")

    with pytest.raises(AgentRuntimeError, match="checkpoint delivery failed"):
        run_nexus_agent(
            client, model="test-model", task="Inspect",
            workspace_tools=tools, cloud_model_consent=True,
            checkpoint_sink=unavailable,
        )
    assert len(client.responses.calls) == 0



def test_agent_journals_tool_intent_before_dispatch_and_result_after(tmp_path):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "print('safe')"}])
    client = FakeClient([
        _response([
            SimpleNamespace(
                type="function_call", name="read_attached_excerpt",
                arguments='{"path":"src/main.py"}', call_id="journal_call_1",
            )
        ]),
        _response([SimpleNamespace(type="message")], "Inspection complete."),
    ])
    events = []

    def journal_sink(phase, event):
        events.append((phase, dict(event)))
        if phase == "begin":
            return {"lease_token": "test-lease", "version": 2}
        return {"status": "succeeded"}

    result = run_nexus_agent(
        client, model="test-model", task="Inspect",
        workspace_tools=tools, cloud_model_consent=True,
        governed_registry=_governed_registry_for_tools(tools),
        tool_journal_sink=journal_sink,
    )
    assert result.answer == "Inspection complete."
    assert [phase for phase, _event in events] == ["begin", "complete"]
    assert events[0][1]["tool_call_id"] == "journal_call_1"
    assert events[0][1]["arguments"] == {"path": "src/main.py"}
    assert events[1][1]["expected_version"] == 2
    assert "safe" in events[1][1]["result"]


@pytest.mark.parametrize(
    "lease",
    [
        {"lease_token": "", "version": 2},
        {"lease_token": " padded ", "version": 2},
        {"lease_token": "x" * 129, "version": 2},
        {"lease_token": "valid", "version": True},
        {"lease_token": "valid", "version": 0},
        {"lease_token": "valid", "version": "2"},
    ],
)
def test_agent_rejects_malformed_journal_lease_before_tool_dispatch(tmp_path, lease):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "print('safe')"}])
    executions = []
    original_execute = tools.execute

    def track_execute(name, arguments):
        executions.append(name)
        return original_execute(name, arguments)

    tools.execute = track_execute
    client = FakeClient([
        _response([
            SimpleNamespace(
                type="function_call", name="read_attached_excerpt",
                arguments='{"path":"src/main.py"}', call_id="bad_lease_call",
            )
        ])
    ])
    def malformed_lease(_phase, _event):
        return lease

    with pytest.raises(AgentRuntimeError, match="valid dispatch lease"):
        run_nexus_agent(
            client, model="test-model", task="Inspect",
            workspace_tools=tools, cloud_model_consent=True,
            governed_registry=_governed_registry_for_tools(tools),
            tool_journal_sink=malformed_lease,
        )
    assert executions == []


def test_agent_fails_closed_when_tool_intent_cannot_be_journaled(tmp_path):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "print('safe')"}])
    client = FakeClient([
        _response([
            SimpleNamespace(
                type="function_call", name="read_attached_excerpt",
                arguments='{"path":"src/main.py"}', call_id="journal_call_2",
            )
        ])
    ])

    def unavailable(_phase, _event):
        raise RuntimeError("journal unavailable")

    with pytest.raises(RuntimeError, match="journal unavailable"):
        run_nexus_agent(
            client, model="test-model", task="Inspect",
            workspace_tools=tools, cloud_model_consent=True,
            governed_registry=_governed_registry_for_tools(tools),
            tool_journal_sink=unavailable,
        )



def _continuation(phase, **extra):
    return {
        "schema_version": 1,
        "phase": phase,
        "history": [{"role": "user", "content": "Continue the inspection"}],
        "tool_calls": 0,
        "tool_rounds": 0,
        "seen_call_ids": [],
        "invoked_tools": [],
        **extra,
    }


@pytest.mark.parametrize(
    "metadata",
    [
        {"seen_call_ids": [" padded "], "tool_calls": 1},
        {"seen_call_ids": ["x" * 129], "tool_calls": 1},
        {"seen_call_ids": ["call-1"], "tool_calls": 1, "invoked_tools": [" padded "]},
        {"seen_call_ids": ["call-1"], "tool_calls": 1, "invoked_tools": ["x" * 129]},
    ],
)
def test_agent_rejects_malformed_continuation_identifiers_before_provider_or_checkpoint(metadata):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    client = FakeClient([])
    checkpoints = []
    with pytest.raises(AgentRuntimeError, match="continuation metadata is invalid"):
        run_nexus_agent(
            client, model="test-model", task="resume-placeholder",
            workspace_tools=SelectedExcerptTools([{"path": "README.md", "content": ""}]), cloud_model_consent=True,
            continuation=_continuation("provider_requested", **metadata),
            checkpoint_sink=checkpoints.append,
        )
    assert client.responses.calls == []
    assert checkpoints == []


def test_agent_rejects_prior_messages_when_resuming_continuation_before_side_effects():
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    client = FakeClient([])
    checkpoints = []
    with pytest.raises(ValueError, match="prior_messages cannot be supplied"):
        run_nexus_agent(
            client, model="test-model", task="resume-placeholder",
            workspace_tools=SelectedExcerptTools([{"path": "README.md", "content": ""}]), cloud_model_consent=True,
            continuation=_continuation("provider_requested"),
            prior_messages=[{"role": "user", "content": "Conflicting history"}],
            checkpoint_sink=checkpoints.append,
        )
    assert client.responses.calls == []
    assert checkpoints == []


def test_agent_resumes_replay_safe_provider_boundary_without_new_user_turn():
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "print('ODEI')"}])
    client = FakeClient([_response([SimpleNamespace(type="message")], "Recovered answer.")])
    result = run_nexus_agent(
        client, model="test-model", task="resume-placeholder",
        workspace_tools=tools, cloud_model_consent=True,
        continuation=_continuation("provider_requested"),
    )
    assert result.answer == "Recovered answer."
    assert client.responses.calls[0]["input"] == [
        {"role": "user", "content": "Continue the inspection"},
    ]


def test_agent_returns_persisted_final_answer_without_duplicate_provider_call():
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "print('ODEI')"}])
    client = FakeClient([])
    result = run_nexus_agent(
        client, model="test-model", task="resume-placeholder",
        workspace_tools=tools, cloud_model_consent=True,
        continuation=_continuation("final_answer", final_answer="Already completed."),
    )
    assert result.answer == "Already completed."
    assert client.responses.calls == []


@pytest.mark.parametrize("field,value", [
    ("model", "different-model"),
    ("mode", "plan"),
])
def test_agent_rejects_continuation_bound_to_different_model_or_mode(field, value):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    continuation = _continuation("provider_requested", model="test-model", mode="agent")
    continuation[field] = value
    client = FakeClient([])
    with pytest.raises(AgentRuntimeError, match="model or mode does not match"):
        run_nexus_agent(
            client, model="test-model", task="resume-placeholder",
            workspace_tools=SelectedExcerptTools([{"path": "README.md", "content": ""}]), cloud_model_consent=True,
            continuation=continuation,
        )
    assert client.responses.calls == []


def test_agent_rejects_boolean_continuation_schema_version():
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    continuation = _continuation("provider_requested")
    continuation["schema_version"] = True
    client = FakeClient([])
    with pytest.raises(AgentRuntimeError, match="continuation metadata is invalid"):
        run_nexus_agent(
            client, model="test-model", task="resume-placeholder",
            workspace_tools=SelectedExcerptTools([{"path": "README.md", "content": ""}]), cloud_model_consent=True,
            continuation=continuation,
        )
    assert client.responses.calls == []


@pytest.mark.parametrize("continuation", [
    [],
    {"schema_version": 1, "phase": []},
    {"schema_version": 1, "phase": {}},
])
def test_agent_rejects_malformed_continuation_envelopes(continuation):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    client = FakeClient([])
    with pytest.raises(AgentRuntimeError, match="continuation metadata|replay-safe boundary"):
        run_nexus_agent(
            client, model="test-model", task="resume-placeholder",
            workspace_tools=SelectedExcerptTools([{"path": "README.md", "content": ""}]), cloud_model_consent=True,
            continuation=continuation,
        )
    assert client.responses.calls == []


def test_agent_rejects_dict_subclass_continuation_before_side_effects():
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    class CustomContinuation(dict):
        def get(self, key, default=None):
            if key == "phase":
                return "final_answer"
            return super().get(key, default)

    client = FakeClient([])
    checkpoints = []
    with pytest.raises(TypeError, match="continuation must be a dictionary"):
        run_nexus_agent(
            client, model="test-model", task="resume-placeholder",
            workspace_tools=SelectedExcerptTools([{"path": "README.md", "content": ""}]), cloud_model_consent=True,
            continuation=CustomContinuation(_continuation("provider_requested")),
            checkpoint_sink=checkpoints.append,
        )
    assert client.responses.calls == []
    assert checkpoints == []


@pytest.mark.parametrize("argument,value", [
    ("model", type("CustomString", (str,), {})("test-model")),
    ("task", type("CustomString", (str,), {})("Inspect")),
    ("mode", type("CustomString", (str,), {})("agent")),
])
def test_agent_rejects_string_subclasses_at_public_entry(argument, value):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    kwargs = {
        "model": "test-model", "task": "Inspect", "mode": "agent",
        "workspace_tools": SelectedExcerptTools([{"path": "README.md", "content": ""}]), "cloud_model_consent": True,
    }
    kwargs[argument] = value
    client = FakeClient([])
    with pytest.raises(TypeError):
        run_nexus_agent(client, **kwargs)
    assert client.responses.calls == []





def test_agent_rejects_custom_history_item_and_model_binding_types():
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    cases = []
    custom_item = type("CustomItem", (dict,), {})(
        {"role": "user", "content": "Continue"}
    )
    bad_history = _continuation("provider_requested")
    bad_history["history"] = [custom_item]
    cases.append(bad_history)

    bad_model = _continuation("provider_requested")
    bad_model["model"] = type("CustomString", (str,), {})("test-model")
    cases.append(bad_model)

    bad_mode = _continuation("provider_requested")
    bad_mode["mode"] = type("CustomString", (str,), {})("agent")
    cases.append(bad_mode)

    for continuation in cases:
        client = FakeClient([])
        checkpoints = []
        with pytest.raises(AgentRuntimeError):
            run_nexus_agent(
                client, model="test-model", task="resume-placeholder",
                workspace_tools=SelectedExcerptTools([{"path": "README.md", "content": ""}]), cloud_model_consent=True,
                continuation=continuation, checkpoint_sink=checkpoints.append,
            )
        assert client.responses.calls == []
        assert checkpoints == []


def test_agent_refuses_to_replay_unreconciled_pending_tool_calls():
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "src/main.py", "content": "print('ODEI')"}])
    client = FakeClient([])
    with pytest.raises(AgentRuntimeError, match="pending tool calls require reconciliation"):
        run_nexus_agent(
            client, model="test-model", task="resume-placeholder",
            workspace_tools=tools, cloud_model_consent=True,
            continuation=_continuation("tool_calls_pending"),
        )
    assert client.responses.calls == []


def test_uncertain_governed_handler_failure_keeps_tool_journal_in_flight(tmp_path):
    from odei_api.services.governed_tool_registry import (
        GovernedToolRegistry,
        ToolDefinition,
    )

    selected = tmp_path / "project"
    selected.mkdir()
    workspace_registry = WorkspaceHandleRegistry()
    workspace_id = workspace_registry.register_selected_root(selected)
    tools = ReadOnlyWorkspaceTools(workspace_registry, workspace_id)
    audit_events = []
    governed = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=audit_events.append,
    )

    def handler(_arguments):
        raise ValueError("handler failed after dispatch")

    governed.register(ToolDefinition(
        name="read_probe", capability="workspace.read",
        schema={"type": "object", "properties": {}, "required": [],
                "additionalProperties": False},
        handler=handler, approval_required=False,
    ))
    client = FakeClient([_response([
        SimpleNamespace(
            type="function_call", name="read_probe", arguments="{}",
            call_id="uncertain-call",
        )
    ])])
    journal_events = []

    def journal_sink(phase, event):
        journal_events.append((phase, event))
        if phase == "begin":
            return {"lease_token": "lease-token", "version": 1}
        return {"status": "unexpected"}

    try:
        with pytest.raises(
            AgentToolOutcomeUncertain,
            match="in-flight for authenticated reconciliation",
        ):
            run_nexus_agent(
                client, model="test-model", task="Inspect",
                workspace_tools=tools, cloud_model_consent=True,
                governed_registry=governed,
                tool_journal_sink=journal_sink,
            )
        assert [phase for phase, _event in journal_events] == ["begin"]
        assert [event["event"] for event in audit_events] == [
            "nexus.tool.started", "nexus.tool.failed"
        ]
        assert len(client.responses.calls) == 1
    finally:
        workspace_registry.close()


def test_live_agent_loop_consumes_exact_one_use_approval_before_write_handler(monkeypatch):
    import time

    from odei_api.services.nexus_capabilities import NexusCapabilityPolicy

    original_allows = NexusCapabilityPolicy.allows
    monkeypatch.setattr(
        NexusCapabilityPolicy,
        "allows",
        staticmethod(lambda mode, capability: (
            mode == "agent" and capability == "execution.run"
        ) or original_allows(mode, capability)),
    )

    from odei_api.services.governed_tool_registry import (
        GovernedToolRegistry,
        ToolApproval,
        ToolDefinition,
    )
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    arguments = {"command": "deploy-preview"}
    order = []
    handler_calls = []
    audit_events = []
    approval = None
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        approval_resolver=lambda name, supplied: (
            approval if name == "execution_run" and supplied == arguments else None
        ),
        approval_consumer=lambda candidate: (
            order.append(("consume", candidate.approval_id)) or candidate == approval
        ),
        audit_sink=lambda event: (order.append(("audit", event["event"])), audit_events.append(event)),
    )
    approval = ToolApproval(
        organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        tool_name="execution_run",
        arguments_sha256=registry._digest("execution_run", arguments),
        expires_at=time.time() + 60, approval_id="one-use-approval",
    )

    def handler(supplied):
        order.append(("handler", supplied["command"]))
        handler_calls.append(dict(supplied))
        return {"accepted": True}

    registry.register(ToolDefinition(
        name="execution_run", capability="execution.run",
        schema={
            "type": "object",
            "properties": {"command": {"type": "string", "minLength": 1, "maxLength": 80}},
            "required": ["command"],
            "additionalProperties": False,
        },
        handler=handler,
    ))
    client = FakeClient([
        _response([SimpleNamespace(
            type="function_call", name="execution_run",
            arguments='{"command":"deploy-preview"}', call_id="approved-call",
        )]),
        _response([SimpleNamespace(type="message")], "Execution completed."),
    ])
    journal_events = []

    def journal_sink(phase, event):
        journal_events.append((phase, dict(event)))
        if phase == "begin":
            order.append(("journal", "begin"))
            return {"lease_token": "lease-1", "version": 1}
        order.append(("journal", phase))
        return {"status": "succeeded"}

    tools = SelectedExcerptTools([{"path": "README.md", "content": "preview"}])
    result = run_nexus_agent(
        client, model="test-model", task="Deploy a preview",
        workspace_tools=tools, cloud_model_consent=True,
        governed_registry=registry, tool_journal_sink=journal_sink,
    )

    assert result.answer == "Execution completed."
    assert handler_calls == [arguments]
    assert order.index(("journal", "begin")) < order.index(("consume", "one-use-approval"))
    assert order.index(("consume", "one-use-approval")) < order.index(("handler", "deploy-preview"))
    assert order.index(("handler", "deploy-preview")) < order.index(("journal", "complete"))
    assert [phase for phase, _event in journal_events] == ["begin", "complete"]
    assert [event["event"] for event in audit_events] == [
        "nexus.tool.started", "nexus.tool.completed",
    ]


def test_live_agent_loop_never_calls_write_handler_when_approval_consumption_fails(monkeypatch):
    from odei_api.services.nexus_capabilities import NexusCapabilityPolicy

    original_allows = NexusCapabilityPolicy.allows
    monkeypatch.setattr(
        NexusCapabilityPolicy,
        "allows",
        staticmethod(lambda mode, capability: (
            mode == "agent" and capability == "execution.run"
        ) or original_allows(mode, capability)),
    )
    from odei_api.services.governed_tool_registry import (
        GovernedToolRegistry,
        ToolApproval,
        ToolDefinition,
    )
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    arguments = {"command": "deploy-preview"}
    handler_calls = []
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        approval_resolver=lambda _name, _arguments: ToolApproval(
            organization_id="org-1", project_id="project-1",
            actor_issuer="https://identity.example", actor_subject="user-1",
            tool_name="execution_run",
            arguments_sha256=GovernedToolRegistry._digest("execution_run", arguments),
            expires_at=4_102_444_800, approval_id="rejected-approval",
        ),
        approval_consumer=lambda _approval: False,
        audit_sink=lambda _event: None,
    )
    registry.register(ToolDefinition(
        name="execution_run", capability="execution.run",
        schema={
            "type": "object",
            "properties": {"command": {"type": "string", "minLength": 1, "maxLength": 80}},
            "required": ["command"],
            "additionalProperties": False,
        },
        handler=lambda supplied: handler_calls.append(dict(supplied)),
    ))
    client = FakeClient([
        _response([SimpleNamespace(
            type="function_call", name="execution_run",
            arguments='{"command":"deploy-preview"}', call_id="rejected-call",
        )]),
        _response([SimpleNamespace(type="message")], "The action was not authorized."),
    ])
    journal_phases = []

    def journal_sink(phase, _event):
        journal_phases.append(phase)
        return {"lease_token": "lease-2", "version": 1} if phase == "begin" else {"status": "failed"}

    tools = SelectedExcerptTools([{"path": "README.md", "content": "preview"}])
    result = run_nexus_agent(
        client, model="test-model", task="Deploy a preview",
        workspace_tools=tools, cloud_model_consent=True,
        governed_registry=registry, tool_journal_sink=journal_sink,
    )

    assert result.answer == "The action was not authorized."
    assert handler_calls == []
    assert journal_phases == ["begin", "fail"]
    assert len(client.responses.calls) == 2


def test_live_agent_loop_leaves_journal_in_flight_when_completion_audit_fails():
    from odei_api.services.governed_tool_registry import (
        GovernedToolAuditError,
        GovernedToolRegistry,
        ToolDefinition,
    )
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    order = []
    handler_calls = []

    def audit_sink(event):
        order.append(("audit", event["event"]))
        if event["event"] == "nexus.tool.completed":
            raise RuntimeError("completion audit unavailable")

    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=audit_sink,
    )
    registry.register(ToolDefinition(
        name="read_probe", capability="workspace.read",
        schema={"type": "object", "properties": {}, "required": [],
                "additionalProperties": False},
        handler=lambda _arguments: handler_calls.append("called") or {"ok": True},
        approval_required=False,
    ))
    client = FakeClient([_response([SimpleNamespace(
        type="function_call", name="read_probe", arguments="{}",
        call_id="audit-uncertain-call",
    )])])
    journal_phases = []

    def journal_sink(phase, _event):
        journal_phases.append(phase)
        if phase == "begin":
            return {"lease_token": "lease-audit", "version": 1}
        raise AssertionError("an unaudited handler result must not be committed")

    tools = SelectedExcerptTools([{"path": "README.md", "content": "read-only"}])
    with pytest.raises(GovernedToolAuditError, match="tool result is uncertain"):
        run_nexus_agent(
            client, model="test-model", task="Inspect",
            workspace_tools=tools, cloud_model_consent=True,
            governed_registry=registry, tool_journal_sink=journal_sink,
        )

    assert handler_calls == ["called"]
    assert journal_phases == ["begin"]
    assert [event for kind, event in order if kind == "audit"] == [
        "nexus.tool.started", "nexus.tool.completed",
    ]
    assert len(client.responses.calls) == 1


def test_journal_completion_commit_failure_keeps_dispatched_tool_in_flight(tmp_path):
    from odei_api.services.governed_tool_registry import (
        GovernedToolRegistry,
        ToolDefinition,
    )
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    handler_calls = []
    registry = GovernedToolRegistry(
        mode="agent", organization_id="org-1", project_id="project-1",
        actor_issuer="https://identity.example", actor_subject="user-1",
        audit_sink=lambda _event: None,
    )
    registry.register(ToolDefinition(
        name="read_probe", capability="workspace.read",
        schema={"type": "object", "properties": {}, "required": [],
                "additionalProperties": False},
        handler=lambda _arguments: handler_calls.append("completed") or {"ok": True},
        approval_required=False,
    ))
    client = FakeClient([_response([SimpleNamespace(
        type="function_call", name="read_probe", arguments="{}",
        call_id="journal-commit-failure",
    )])])
    journal_phases = []

    def journal_sink(phase, _event):
        journal_phases.append(phase)
        if phase == "begin":
            return {"lease_token": "lease-commit", "version": 1}
        raise ValueError("journal result serialization failed")

    with pytest.raises(
        AgentToolOutcomeUncertain,
        match="result was not durably recorded",
    ):
        run_nexus_agent(
            client, model="test-model", task="Inspect",
            workspace_tools=SelectedExcerptTools([{"path": "README.md", "content": ""}]), cloud_model_consent=True,
            governed_registry=registry, tool_journal_sink=journal_sink,
        )

    assert handler_calls == ["completed"]
    assert journal_phases == ["begin", "complete"]
    assert len(client.responses.calls) == 1

@pytest.mark.parametrize("call_id", ["", " padded-call ", "x" * 129])
def test_agent_rejects_invalid_tool_call_ids_before_journal_dispatch(call_id):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "README.md", "content": "safe"}])
    client = FakeClient([
        _response([
            SimpleNamespace(
                type="function_call", name="read_attached_excerpt",
                arguments='{"path":"README.md"}', call_id=call_id,
            )
        ])
    ])
    journal_events = []
    checkpoint_phases = []

    def journal_sink(phase, payload):
        journal_events.append((phase, payload))
        return {"lease_token": "lease-token", "version": 2}

    def checkpoint_sink(snapshot):
        checkpoint_phases.append(snapshot["phase"])

    with pytest.raises(AgentRuntimeError, match="tool call ID"):
        run_nexus_agent(
            client, model="test-model", task="Inspect",
            workspace_tools=tools, cloud_model_consent=True,
            governed_registry=_governed_registry_for_tools(tools),
            tool_journal_sink=journal_sink,
            checkpoint_sink=checkpoint_sink,
        )

    assert journal_events == []
    assert checkpoint_phases == ["provider_requested"]
    assert len(client.responses.calls) == 1

def test_agent_rejects_duplicate_tool_call_ids_in_same_batch_before_checkpoint():
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "README.md", "content": "safe"}])
    client = FakeClient([
        _response([
            SimpleNamespace(
                type="function_call", name="read_attached_excerpt",
                arguments='{"path":"README.md"}', call_id="duplicate-id",
            ),
            SimpleNamespace(
                type="function_call", name="read_attached_excerpt",
                arguments='{"path":"README.md"}', call_id="duplicate-id",
            ),
        ])
    ])
    journal_events = []
    checkpoint_phases = []

    def journal_sink(phase, payload):
        journal_events.append((phase, payload))
        return {"lease_token": "lease-token", "version": 2}

    def checkpoint_sink(snapshot):
        checkpoint_phases.append(snapshot["phase"])

    with pytest.raises(AgentRuntimeError, match="tool call ID"):
        run_nexus_agent(
            client, model="test-model", task="Inspect",
            workspace_tools=tools, cloud_model_consent=True,
            governed_registry=_governed_registry_for_tools(tools),
            tool_journal_sink=journal_sink,
            checkpoint_sink=checkpoint_sink,
        )

    assert journal_events == []
    assert checkpoint_phases == ["provider_requested"]
    assert len(client.responses.calls) == 1


@pytest.mark.parametrize(
    ("tool_name", "arguments", "error"),
    [
        (None, "{}", "invalid function call"),
        (" ", "{}", "invalid function call"),
        ("read_attached_excerpt", None, "invalid function call"),
        ("read_attached_excerpt", "x" * (MAX_TOOL_ARGUMENT_CHARS + 1), "oversized tool arguments"),
    ],
)
def test_agent_rejects_invalid_tool_metadata_before_pending_checkpoint(
    tool_name, arguments, error,
):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    tools = SelectedExcerptTools([{"path": "README.md", "content": "safe"}])
    client = FakeClient([
        _response([SimpleNamespace(
            type="function_call", name=tool_name,
            arguments=arguments, call_id="valid-call-id",
        )])
    ])
    journal_events = []
    checkpoint_phases = []

    def journal_sink(phase, payload):
        journal_events.append((phase, payload))
        return {"lease_token": "lease-token", "version": 2}

    def checkpoint_sink(snapshot):
        checkpoint_phases.append(snapshot["phase"])

    with pytest.raises(AgentRuntimeError, match=error):
        run_nexus_agent(
            client, model="test-model", task="Inspect",
            workspace_tools=tools, cloud_model_consent=True,
            governed_registry=_governed_registry_for_tools(tools),
            tool_journal_sink=journal_sink,
            checkpoint_sink=checkpoint_sink,
        )

    assert journal_events == []
    assert checkpoint_phases == ["provider_requested"]
    assert len(client.responses.calls) == 1


@pytest.mark.parametrize("field,value", [
    ("history", type("CustomList", (list,), {})(
        [{"role": "user", "content": "Continue the inspection"}]
    )),
    ("seen_call_ids", type("CustomList", (list,), {})()),
    ("invoked_tools", type("CustomList", (list,), {})()),
    ("phase", type("CustomString", (str,), {})("provider_requested")),
    ("tool_calls", type("CustomInt", (int,), {})(0)),
    ("tool_rounds", type("CustomInt", (int,), {})(0)),
])
def test_agent_rejects_noncanonical_continuation_field_types(field, value):
    from odei_api.services.selected_excerpt_tools import SelectedExcerptTools

    continuation = _continuation("provider_requested")
    continuation[field] = value
    client = FakeClient([])
    checkpoints = []
    with pytest.raises(AgentRuntimeError, match="continuation metadata is invalid"):
        run_nexus_agent(
            client, model="test-model", task="resume-placeholder",
            workspace_tools=SelectedExcerptTools([{"path": "README.md", "content": ""}]), cloud_model_consent=True,
            continuation=continuation, checkpoint_sink=checkpoints.append,
        )
    assert client.responses.calls == []
    assert checkpoints == []
