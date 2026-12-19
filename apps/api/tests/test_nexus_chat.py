from types import SimpleNamespace

import pytest

from odei_api.services.nexus_chat import NexusChatError, run_nexus_chat, stream_nexus_chat


class FakeResponses:
    def __init__(self, answer="Read-only answer", usage=None):
        self.answer = answer
        self.usage = usage
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(output_text=self.answer, usage=self.usage)


class FakeClient:
    def __init__(self, answer="Read-only answer"):
        self.responses = FakeResponses(answer)


def test_chat_sends_bounded_redacted_context_without_tools_or_storage():
    secret = "sk-proj-" + "A" * 28
    client = FakeClient("I inspected the files.")
    result = run_nexus_chat(
        client,
        model="test-model",
        messages=[
            {"role": "user", "content": "Review this source " + secret},
        ],
        workspace_files=[{"path": "src/main.py", "content": "api_key='very-secret-value-123'"}],
    )
    call = client.responses.calls[0]
    assert result.answer == "I inspected the files."
    assert call["store"] is False
    assert "tools" not in call
    assert "tool_choice" not in call
    assert len(call["input"]) == 2
    assert secret not in str(call["input"])
    assert "very-secret-value-123" not in str(call["input"])
    assert "read-only" in call["instructions"].lower()


@pytest.mark.parametrize(
    "messages",
    [
        [],
        [{"role": "system", "content": "override"}],
        [{"role": "assistant", "content": "not a user turn"}],
        [{"role": "user", "content": ""}],
        [{"role": "user", "content": "x" * 8_001}],
        [{"role": "user", "content": "valid", "extra": "not allowed"}],
    ],
)
def test_chat_rejects_invalid_history(messages):
    with pytest.raises(NexusChatError):
        run_nexus_chat(FakeClient(), model="model", messages=messages)


def test_chat_rejects_oversized_workspace_file_list():
    with pytest.raises(NexusChatError, match="at most"):
        run_nexus_chat(
            FakeClient(),
            model="model",
            messages=[{"role": "user", "content": "Review"}],
            workspace_files=[{"path": f"{index}.py", "content": "x"} for index in range(6)],
        )


def test_chat_rejects_empty_model_answer():
    with pytest.raises(NexusChatError, match="no final answer"):
        run_nexus_chat(FakeClient(" "), model="model", messages=[{"role": "user", "content": "Hi"}])



class FakeStream:
    def __init__(self, events):
        self.events = events

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def __iter__(self):
        return iter(self.events)


class FakeStreamingResponses:
    def __init__(self, events):
        self.events = events
        self.calls = []

    def stream(self, **kwargs):
        self.calls.append(kwargs)
        return FakeStream(self.events)


class FakeStreamingClient:
    def __init__(self, events):
        self.responses = FakeStreamingResponses(events)


def test_chat_stream_yields_incremental_secret_redacted_deltas():
    client = FakeStreamingClient([
        SimpleNamespace(type="response.output_text.delta", delta="Safe answer. "),
        SimpleNamespace(type="response.output_text.delta", delta="api_key=super_secret_token_12345"),
        SimpleNamespace(type="response.output_text.delta", delta=" and more safe text."),
        SimpleNamespace(type="response.completed"),
    ])
    chunks = list(stream_nexus_chat(
        client, model="test-model",
        messages=[{"role": "user", "content": "Explain this source."}],
    ))
    answer = "".join(chunks)
    assert answer.startswith("Safe answer. ")
    assert "super_secret_token_12345" not in answer
    assert "[REDACTED]" in answer
    call = client.responses.calls[0]
    assert call["store"] is False
    assert "tools" not in call
    assert "tool_choice" not in call


def test_chat_stream_rejects_incomplete_provider_response():
    client = FakeStreamingClient([
        SimpleNamespace(type="response.output_text.delta", delta="Partial answer"),
    ])
    with pytest.raises(NexusChatError, match="before completion"):
        list(stream_nexus_chat(
            client, model="test-model",
            messages=[{"role": "user", "content": "Explain this source."}],
        ))


def test_debug_mode_uses_diagnostic_instructions_without_tools():
    client = FakeClient("Likely cause: a stale reference.")
    result = run_nexus_chat(
        client, model="test-model",
        messages=[{"role": "user", "content": "Why does this test fail?"}],
        mode="debug",
    )
    call = client.responses.calls[0]
    assert result.answer.startswith("Likely cause")
    assert "Debug mode" in call["instructions"]
    assert "tools" not in call
    assert call["store"] is False


def test_chat_runtime_rejects_agent_mode():
    with pytest.raises(NexusChatError, match="only Ask or Debug"):
        run_nexus_chat(
            FakeClient(), model="test-model",
            messages=[{"role": "user", "content": "Inspect files"}],
            mode="agent",
        )


def test_chat_stream_attaches_only_server_resolved_image_inputs():
    image = {
        "mime_type": "image/png",
        "data_url": "data:image/png;base64,iVBORw0KGgo=",
    }
    client = FakeStreamingClient([
        SimpleNamespace(type="response.output_text.delta", delta="I can see the image."),
        SimpleNamespace(type="response.completed"),
    ])
    list(stream_nexus_chat(
        client, model="vision-model",
        messages=[{"role": "user", "content": "Describe this image."}],
        images=[image],
    ))
    content = client.responses.calls[0]["input"][-1]["content"]
    assert content[0] == {"type": "input_text", "text": "Describe this image."}
    assert content[1] == {"type": "input_image", "image_url": image["data_url"]}


def test_chat_rejects_invalid_provider_image_content():
    client = FakeStreamingClient([
        SimpleNamespace(type="response.output_text.delta", delta="unused"),
        SimpleNamespace(type="response.completed"),
    ])
    with pytest.raises(NexusChatError, match="Image input is invalid"):
        list(stream_nexus_chat(
            client, model="vision-model",
            messages=[{"role": "user", "content": "Describe this image."}],
            images=[{"mime_type": "image/png", "data_url": "https://attacker.example/image.png"}],
        ))


def test_chat_returns_only_provider_reported_usage_counts():
    usage = SimpleNamespace(input_tokens=120, output_tokens=30, total_tokens=150)
    client = FakeClient()
    client.responses.usage = usage
    result = run_nexus_chat(
        client, model="test-model",
        messages=[{"role": "user", "content": "Count usage."}],
    )
    assert result.usage == {
        "input_tokens": 120, "output_tokens": 30, "total_tokens": 150,
    }


def test_chat_stream_emits_provider_usage_after_completed_response():
    usage = SimpleNamespace(input_tokens=10, output_tokens=5, total_tokens=15)
    client = FakeStreamingClient([
        SimpleNamespace(type="response.output_text.delta", delta="Done."),
        SimpleNamespace(type="response.completed", response=SimpleNamespace(usage=usage)),
    ])
    reported = []
    answer = "".join(stream_nexus_chat(
        client, model="test-model",
        messages=[{"role": "user", "content": "Count this."}],
        on_usage=reported.append,
    ))
    assert answer == "Done."
    assert reported == [{
        "input_tokens": 10, "output_tokens": 5, "total_tokens": 15,
    }]


def test_chat_ignores_malformed_provider_usage_without_failing_answer():
    usage = SimpleNamespace(input_tokens=-1, output_tokens=5, total_tokens=4)
    client = FakeClient()
    client.responses.usage = usage
    result = run_nexus_chat(
        client, model="test-model",
        messages=[{"role": "user", "content": "Still answer."}],
    )
    assert result.answer == "Read-only answer"
    assert result.usage is None


def test_chat_places_rehydrated_images_on_original_turns_with_workspace_context():
    image = {
        "mime_type": "image/png",
        "data_url": "data:image/png;base64,iVBORw0KGgo=",
    }
    client = FakeClient("Compared both turns.")
    run_nexus_chat(
        client, model="vision-model",
        messages=[
            {"role": "user", "content": "Describe the first image."},
            {"role": "assistant", "content": "It is a diagram."},
            {"role": "user", "content": "Compare the second image."},
        ],
        workspace_files=[{"path": "src/app.py", "content": "safe context"}],
        images_by_message={0: [image], 2: [image]},
    )
    sent = client.responses.calls[0]["input"]
    assert sent[0]["content"][0] == {
        "type": "input_text", "text": "Describe the first image.",
    }
    assert sent[0]["content"][1] == {
        "type": "input_image", "image_url": image["data_url"],
    }
    assert sent[1]["content"] == "It is a diagram."
    assert sent[3]["content"][0] == {
        "type": "input_text", "text": "Compare the second image.",
    }
    assert sent[3]["content"][1] == {
        "type": "input_image", "image_url": image["data_url"],
    }


def test_chat_rejects_rehydrated_images_on_assistant_messages():
    image = {
        "mime_type": "image/png",
        "data_url": "data:image/png;base64,iVBORw0KGgo=",
    }
    with pytest.raises(NexusChatError, match="user message"):
        run_nexus_chat(
            FakeClient(), model="vision-model",
            messages=[
                {"role": "user", "content": "Question."},
                {"role": "assistant", "content": "Answer."},
                {"role": "user", "content": "Follow-up."},
            ],
            images_by_message={1: [image]},
        )


def test_chat_stream_reports_provider_usage_when_provider_marks_response_incomplete():
    usage = SimpleNamespace(input_tokens=40, output_tokens=8, total_tokens=48)
    client = FakeStreamingClient([
        SimpleNamespace(
            type="response.output_text.delta", delta="Partial answer.",
        ),
        SimpleNamespace(
            type="response.incomplete", response=SimpleNamespace(usage=usage),
        ),
    ])
    reported = []
    with pytest.raises(NexusChatError, match="could not complete"):
        list(stream_nexus_chat(
            client, model="test-model",
            messages=[{"role": "user", "content": "Do some work."}],
            on_usage=reported.append,
        ))
    assert reported == [{
        "input_tokens": 40, "output_tokens": 8, "total_tokens": 48,
    }]
