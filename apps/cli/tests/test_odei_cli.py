from __future__ import annotations

import io
import json
import os
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from odei import (
    CliError,
    _request_json,
    _required_identifier,
    _validate_access_token,
    _validate_api_root,
    main,
)


class FakeResponse:
    def __init__(self, payload: bytes):
        self.payload = payload
    def __enter__(self):
        return self
    def __exit__(self, *_args):
        return False
    def read(self, limit: int):
        return self.payload[:limit]


class FakeOpener:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.request = None
        self.timeout = None
    def open(self, request, timeout):
        self.request = request
        self.timeout = timeout
        if self.error:
            raise self.error
        return self.response


class CliTests(unittest.TestCase):
    def test_api_root_requires_https_or_loopback_http(self):
        self.assertEqual(_validate_api_root("https://api.example.test/api/v1/"), "https://api.example.test/api/v1")
        self.assertEqual(_validate_api_root("http://127.0.0.1:8000/api/v1"), "http://127.0.0.1:8000/api/v1")
        for value in (
            "http://api.example.test/api/v1",
            "https://user:pass@api.example.test/api/v1",
            "https://api.example.test/api/v1?token=secret",
            "https://api.example.test/",
        ):
            with self.subTest(value=value), self.assertRaises(CliError):
                _validate_api_root(value)

    def test_token_must_be_trimmed_and_control_free(self):
        for token in (" token", "token ", "token\nInjected: yes", "token\tbad"):
            with self.subTest(token=token), self.assertRaises(CliError):
                _validate_access_token(token)

    def test_identifier_is_encoded_as_one_path_segment(self):
        self.assertEqual(_required_identifier("team/a", "organization"), "team%2Fa")
        with self.assertRaises(CliError):
            _required_identifier(" team ", "organization")

    def test_request_uses_bearer_and_rejects_redirects(self):
        opener = FakeOpener(response=FakeResponse(b'{"task_id":"t1"}'))
        payload = _request_json(
            api_root="https://api.example.test/api/v1",
            token="secret-token",
            path="organizations/o/projects/p/tasks/t",
            opener_factory=lambda *_: opener,
        )
        self.assertEqual(payload, {"task_id": "t1"})
        self.assertEqual(opener.request.get_method(), "GET")
        self.assertEqual(opener.request.get_header("Authorization"), "Bearer secret-token")
        self.assertEqual(opener.timeout, 15)

        redirect = HTTPError("https://api.example.test", 302, "redirect", {}, io.BytesIO(b""))
        with self.assertRaisesRegex(CliError, "HTTP 302"):
            _request_json(
                api_root="https://api.example.test/api/v1",
                token="secret-token",
                path="task",
                opener_factory=lambda *_: FakeOpener(error=redirect),
            )

    def test_request_rejects_oversized_and_non_object_json(self):
        oversized = FakeResponse(b"x" * 1_000_001)
        with self.assertRaisesRegex(CliError, "1 MB"):
            _request_json(api_root="https://api.example.test/api/v1", token="t", path="x",
                          opener_factory=lambda *_: FakeOpener(response=oversized))
        array = FakeResponse(b'[]')
        with self.assertRaisesRegex(CliError, "response shape"):
            _request_json(api_root="https://api.example.test/api/v1", token="t", path="x",
                          opener_factory=lambda *_: FakeOpener(response=array))

    def test_task_events_builds_versioned_cursor_query(self):
        opener = FakeOpener(response=FakeResponse(b'{"events":[],"has_more":false,"next_after_version":0}'))
        with patch.dict(os.environ, {
            "ODEI_API_URL": "https://api.example.test/api/v1",
            "ODEI_ACCESS_TOKEN": "short-lived",
        }):
            with patch("odei.build_opener", side_effect=lambda *_: opener):
                self.assertEqual(main([
                    "task", "events", "--organization", "org", "--project", "project",
                    "--task", "task", "--after-version", "4", "--limit", "20",
                ]), 0)
        self.assertIn("after_version=4", opener.request.full_url)
        self.assertIn("limit=20", opener.request.full_url)


    def test_execution_history_uses_server_owner_scoped_cursor(self):
        opener = FakeOpener(response=FakeResponse(b'{"runs":[],"has_more":false,"next_cursor":null}'))
        with patch.dict(os.environ, {
            "ODEI_API_URL": "https://api.example.test/api/v1",
            "ODEI_ACCESS_TOKEN": "short-lived",
        }):
            with patch("odei.build_opener", side_effect=lambda *_: opener):
                self.assertEqual(main([
                    "execution", "list", "--organization", "org", "--project", "project",
                    "--limit", "25", "--before-created-at", "2026-12-24T12:00:00+00:00",
                    "--before-run-id", "run-previous",
                ]), 0)
        self.assertIn("/organizations/org/projects/project/executions?", opener.request.full_url)
        self.assertIn("limit=25", opener.request.full_url)
        self.assertIn("before_run_id=run-previous", opener.request.full_url)
        self.assertIn("before_created_at=2026-12-24T12%3A00%3A00%2B00%3A00", opener.request.full_url)

    def test_execution_events_use_task_and_run_binding(self):
        opener = FakeOpener(response=FakeResponse(b'{"events":[],"has_more":false,"next_after_version":3}'))
        with patch.dict(os.environ, {
            "ODEI_API_URL": "https://api.example.test/api/v1",
            "ODEI_ACCESS_TOKEN": "short-lived",
        }):
            with patch("odei.build_opener", side_effect=lambda *_: opener):
                self.assertEqual(main([
                    "execution", "events", "--organization", "org", "--project", "project",
                    "--task", "task", "--run", "run", "--after-version", "3",
                ]), 0)
        self.assertIn("/tasks/task/executions/run/events?", opener.request.full_url)
        self.assertIn("after_version=3", opener.request.full_url)

    def test_execution_history_rejects_partial_cursor(self):
        with patch.dict(os.environ, {
            "ODEI_API_URL": "https://api.example.test/api/v1",
            "ODEI_ACCESS_TOKEN": "short-lived",
        }):
            with self.assertRaises(SystemExit):
                main([
                    "execution", "list", "--organization", "org", "--project", "project",
                    "--before-run-id", "run-previous",
                ])


    def test_execution_profiles_are_read_only_project_scoped(self):
        opener = FakeOpener(response=FakeResponse(b'{"profiles":[{"profile_id":"python"}]}'))
        with patch.dict(os.environ, {
            "ODEI_API_URL": "https://api.example.test/api/v1",
            "ODEI_ACCESS_TOKEN": "short-lived",
        }):
            with patch("odei.build_opener", side_effect=lambda *_: opener):
                self.assertEqual(main([
                    "execution", "profiles", "--organization", "org", "--project", "project",
                ]), 0)
        self.assertTrue(opener.request.full_url.endswith(
            "/organizations/org/projects/project/execution/profiles"
        ))

    def test_execution_show_requires_task_and_run_scope(self):
        opener = FakeOpener(response=FakeResponse(b'{"run_id":"run","task_id":"task","status":"completed"}'))
        with patch.dict(os.environ, {
            "ODEI_API_URL": "https://api.example.test/api/v1",
            "ODEI_ACCESS_TOKEN": "short-lived",
        }):
            with patch("odei.build_opener", side_effect=lambda *_: opener):
                self.assertEqual(main([
                    "execution", "show", "--organization", "org", "--project", "project",
                    "--task", "task", "--run", "run",
                ]), 0)
        self.assertTrue(opener.request.full_url.endswith(
            "/organizations/org/projects/project/tasks/task/executions/run"
        ))


    def test_task_history_uses_project_scoped_cursor(self):
        opener = FakeOpener(response=FakeResponse(b'{"tasks":[],"has_more":false,"next_cursor":null}'))
        with patch.dict(os.environ, {
            "ODEI_API_URL": "https://api.example.test/api/v1",
            "ODEI_ACCESS_TOKEN": "short-lived",
        }):
            with patch("odei.build_opener", side_effect=lambda *_: opener):
                self.assertEqual(main([
                    "task", "list", "--organization", "org", "--project", "project",
                    "--limit", "10", "--before-created-at", "2026-12-24T12:00:00+00:00",
                    "--before-task-id", "task-previous",
                ]), 0)
        self.assertIn("/organizations/org/projects/project/tasks?", opener.request.full_url)
        self.assertIn("before_task_id=task-previous", opener.request.full_url)
        self.assertIn("limit=10", opener.request.full_url)

    def test_task_history_rejects_partial_cursor(self):
        with patch.dict(os.environ, {
            "ODEI_API_URL": "https://api.example.test/api/v1",
            "ODEI_ACCESS_TOKEN": "short-lived",
        }):
            with self.assertRaises(SystemExit):
                main([
                    "task", "list", "--organization", "org", "--project", "project",
                    "--before-task-id", "task-previous",
                ])


if __name__ == "__main__":
    unittest.main()
