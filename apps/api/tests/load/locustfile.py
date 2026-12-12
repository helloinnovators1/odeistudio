"""Configurable Locust WebSocket load worker for the governed collaboration gateway.

This intentionally requires the deployed collaboration route and its exact
wire-format frames to be supplied through environment variables. It does not
invent a room endpoint or protocol that the current companion does not expose.
"""
from __future__ import annotations

import json
import logging
import os
import random
import time
import uuid
from urllib.parse import urlsplit, urlunsplit

from locust import User, between, task
from locust.exception import StopUser
from websocket import WebSocketException, create_connection

logger = logging.getLogger(__name__)


def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"{name} is required for collaboration WebSocket load testing")
    return value


def _load_frame(name: str) -> dict:
    try:
        value = json.loads(_required(name))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{name} must contain one valid JSON object") from exc
    if not isinstance(value, dict):
        raise TypeError(f"{name} must contain one JSON object")
    return value


def _replace_markers(value, context):
    if isinstance(value, dict):
        return {key: _replace_markers(item, context) for key, item in value.items()}
    if isinstance(value, list):
        return [_replace_markers(item, context) for item in value]
    if isinstance(value, str) and value.startswith("$"):
        return context.get(value[1:], value)
    return value


class CollaborativeWorkspaceWorker(User):
    """One virtual developer using a configured authenticated collaboration room."""

    wait_time = between(1, 3)

    def on_start(self):
        self.username = "load_dev_" + uuid.uuid4().hex[:10]
        self.room_id = os.getenv("ODEI_COLLAB_ROOM_ID", "load-test")
        tokens = [item.strip() for item in _required("ODEI_COLLAB_BEARER_TOKENS").split(";") if item.strip()]
        self.token = random.choice(tokens)
        self.path = _required("ODEI_COLLAB_WS_PATH")
        parsed = urlsplit(self.path)
        if not self.path.startswith("/") or parsed.scheme or parsed.netloc or parsed.fragment or ".." in parsed.path.split("/"):
            raise RuntimeError("ODEI_COLLAB_WS_PATH must be a safe absolute path on the configured Locust host")
        self.path = self.path.replace("{room_id}", self.room_id)
        self.cursor_frame = _load_frame("ODEI_COLLAB_CURSOR_FRAME_JSON")
        self.text_frame = _load_frame("ODEI_COLLAB_TEXT_FRAME_JSON")
        self.ws = None

        host = urlsplit(self.host)
        if host.scheme not in {"http", "https"} or not host.netloc:
            raise RuntimeError("Locust --host must be an explicit HTTP(S) origin")
        scheme = "wss" if host.scheme == "https" else "ws"
        ws_url = urlunsplit((scheme, host.netloc, self.path, parsed.query, ""))
        started = time.perf_counter()
        try:
            self.ws = create_connection(
                ws_url,
                timeout=5,
                header=[f"Authorization: Bearer {self.token}"],
                origin=os.getenv("ODEI_COLLAB_ORIGIN") or self.host,
                enable_multithread=False,
            )
            self.environment.events.request.fire(
                request_type="WS_CONNECT",
                name="/collaboration/[room]",
                response_time=(time.perf_counter() - started) * 1000,
                response_length=0,
                exception=None,
            )
        except (OSError, WebSocketException, ValueError) as exc:
            self.environment.events.request.fire(
                request_type="WS_CONNECT",
                name="/collaboration/[room]",
                response_time=(time.perf_counter() - started) * 1000,
                response_length=0,
                exception=exc,
            )
            self.ws = None
            raise StopUser()

    def on_stop(self):
        if self.ws is not None:
            try:
                self.ws.close()
            except (OSError, WebSocketException) as exc:
                logger.debug("WebSocket close during load-user shutdown: %s", type(exc).__name__)
            self.ws = None

    def _send_frame(self, label: str, template: dict):
        if self.ws is None:
            raise StopUser()
        context = {
            "username": self.username,
            "room_id": self.room_id,
            "timestamp": time.time(),
            "line": random.randint(1, 500),
            "column": random.randint(1, 120),
            "delta": random.choice([
                "import os\\n",
                "def verify_workspace(context):\\n",
                "    return bool(context)\\n",
                "logger.info('workspace event')\\n",
            ]),
        }
        payload = _replace_markers(template, context)
        raw = json.dumps(payload, separators=(",", ":"))
        started = time.perf_counter()
        try:
            self.ws.send(raw)
            self.environment.events.request.fire(
                request_type="WS_SEND",
                name=f"/collaboration/{label}",
                response_time=(time.perf_counter() - started) * 1000,
                response_length=len(raw.encode("utf-8")),
                exception=None,
            )
        except (WebSocketException, OSError) as exc:
            self.environment.events.request.fire(
                request_type="WS_SEND",
                name=f"/collaboration/{label}",
                response_time=(time.perf_counter() - started) * 1000,
                response_length=0,
                exception=exc,
            )
            self.on_stop()
            raise StopUser()

    @task(3)
    def cursor_movement(self):
        self._send_frame("cursor", self.cursor_frame)

    @task(7)
    def text_mutation(self):
        self._send_frame("mutation", self.text_frame)
