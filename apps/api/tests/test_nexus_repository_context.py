from odei_api.services.nexus_tasks import _select_repository_context


def test_repository_context_selects_relevant_bounded_excerpts():
    chunks = [
        {"path": "src/api/routes.py", "line_start": 10,
         "text": "The repository task execution route validates approval and snapshot consent."},
        {"path": "docs/architecture.md", "line_start": 4,
         "text": "A general architecture overview with no matching implementation terms."},
        {"path": "apps/api/services/task_store.py", "line_start": 90,
         "text": "Task execution stores versioned task records and plan steps in MongoDB. api_key=sk-proj-12345678901234567890"},
    ]
    context = _select_repository_context("Inspect task execution and task_store persistence", chunks)
    assert "src/api/routes.py:10" in context
    assert "apps/api/services/task_store.py:90" in context
    assert "docs/architecture.md" not in context
    assert "untrusted source data" in context
    assert "sk-proj-12345678901234567890" not in context
    assert "api_key=[REDACTED]" in context


def test_repository_context_is_bounded_and_ignores_malformed_chunks():
    chunks = [
        {"path": f"src/module_{index}.py", "line_start": index + 1,
         "text": "task execution repository inspection " + ("x" * 2_000)}
        for index in range(30)
    ]
    chunks.extend([None, {"path": 4, "text": "malformed"}, {"path": "missing-text"}])
    context = _select_repository_context("task execution repository inspection", chunks)
    assert context.count("src/module_") == 12
    assert len(context) <= 12 * 800 + 100


def test_repository_context_is_empty_without_relevant_tokens():
    assert _select_repository_context("!!!", [{"path": "main.py", "text": "source"}]) == ""
