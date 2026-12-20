"""Bounded native workspace filesystem watcher and in-process event fan-out.

Only relative path metadata is emitted. File contents, absolute paths, and hidden
repository internals are never broadcast to browser clients.
"""
from __future__ import annotations

import asyncio
import logging
import os
import threading
import time
from pathlib import Path

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

logger = logging.getLogger(__name__)
_IGNORED_PARTS = frozenset({".git", ".odei_snapshots", "node_modules", ".odei"})
_MAX_SUBSCRIBERS = 64
_MAX_PENDING_EVENTS = 128


class WorkspaceEventHub:
    """Bounded per-workspace async event queues owned by one companion process."""

    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue[dict[str, str]]]] = {}
        self._lock = threading.RLock()

    def subscribe(self, workspace_id: str) -> asyncio.Queue[dict[str, str]]:
        queue: asyncio.Queue[dict[str, str]] = asyncio.Queue(maxsize=_MAX_PENDING_EVENTS)
        with self._lock:
            subscribers = self._subscribers.setdefault(workspace_id, set())
            if len(subscribers) >= _MAX_SUBSCRIBERS:
                raise RuntimeError("Workspace event subscriber limit reached")
            subscribers.add(queue)
        return queue

    def unsubscribe(self, workspace_id: str, queue: asyncio.Queue[dict[str, str]]) -> None:
        with self._lock:
            subscribers = self._subscribers.get(workspace_id)
            if subscribers is None:
                return
            subscribers.discard(queue)
            if not subscribers:
                self._subscribers.pop(workspace_id, None)

    def publish(self, workspace_id: str, event: dict[str, str]) -> None:
        with self._lock:
            queues = tuple(self._subscribers.get(workspace_id, ()))
        for queue in queues:
            if queue.full():
                while not queue.empty():
                    try:
                        queue.get_nowait()
                    except asyncio.QueueEmpty:
                        break
                queue.put_nowait({
                    "label": "FILE_TREE_REFRESH",
                    "event_type": "RESYNC_REQUIRED",
                    "target": "",
                })
                continue
            queue.put_nowait(event)

    def publish_from_thread(
        self,
        loop: asyncio.AbstractEventLoop,
        workspace_id: str,
        event: dict[str, str],
    ) -> None:
        if loop.is_closed():
            return
        try:
            loop.call_soon_threadsafe(self.publish, workspace_id, event)
        except RuntimeError:
            # The event loop may close between is_closed() and scheduling.
            # A late native filesystem notification must not crash the
            # watchdog observer thread during application shutdown.
            return


class SecureWorkspaceWatcherHandler(FileSystemEventHandler):
    """Validate watcher paths and debounce duplicate native notifications."""

    def __init__(
        self,
        workspace_path: str,
        workspace_id: str,
        loop: asyncio.AbstractEventLoop,
        hub: WorkspaceEventHub,
    ) -> None:
        super().__init__()
        self.workspace_path = os.path.realpath(os.path.abspath(workspace_path))
        self.workspace_id = workspace_id
        self.loop = loop
        self.hub = hub
        self._lock = threading.Lock()
        self._last_event: dict[tuple[str, str], float] = {}

    def _relative_target(self, raw_path: str) -> str | None:
        try:
            candidate = os.path.abspath(raw_path)
            if os.path.commonpath((self.workspace_path, candidate)) != self.workspace_path:
                return None
            # Resolve every ancestor, not just the final file: a regular file
            # beneath a symlinked directory may otherwise escape the workspace.
            resolved = os.path.realpath(candidate)
            if os.path.commonpath((self.workspace_path, resolved)) != self.workspace_path:
                return None
            if os.path.lexists(candidate) and os.path.islink(candidate):
                return None
            relative = os.path.relpath(candidate, self.workspace_path)
            if relative in {"", "."}:
                return None
            parts = Path(relative).parts
            if any(part.casefold() in _IGNORED_PARTS for part in parts):
                return None
            if any(part in {"..", ""} for part in parts):
                return None
            return Path(*parts).as_posix()
        except (OSError, ValueError):
            return None

    def _dispatch(self, event_type: str, raw_path: str) -> None:
        relative = self._relative_target(raw_path)
        if relative is None:
            return
        now = time.monotonic()
        key = (event_type, relative)
        with self._lock:
            previous = self._last_event.get(key)
            if previous is not None and now - previous < 0.15:
                return
            self._last_event[key] = now
            if len(self._last_event) > 4096:
                self._last_event = {
                    item: stamp for item, stamp in self._last_event.items()
                    if now - stamp < 2.0
                }
        self.hub.publish_from_thread(self.loop, self.workspace_id, {
            "label": "FILE_TREE_REFRESH",
            "event_type": event_type,
            "target": relative,
        })

    def on_any_event(self, event: FileSystemEvent) -> None:
        if event.event_type not in {"created", "deleted", "modified", "moved"}:
            return
        self._dispatch(event.event_type.upper(), event.src_path)
        destination = getattr(event, "dest_path", None)
        if event.event_type == "moved" and isinstance(destination, str):
            self._dispatch("CREATED", destination)


class WorkspaceObserverDaemon:
    """Own one recursive native observer and stop it deterministically."""

    def __init__(self, target_path: str) -> None:
        requested_path = os.path.abspath(target_path)
        if os.path.islink(requested_path):
            raise ValueError("Workspace watcher root must not be a symbolic link")
        self.target_path = os.path.realpath(requested_path)
        if not os.path.isdir(self.target_path):
            raise ValueError("Workspace watcher root must be an existing real directory")
        self.observer = Observer()
        self._started = False

    def start_watching(
        self,
        *,
        workspace_id: str,
        loop: asyncio.AbstractEventLoop,
        hub: WorkspaceEventHub,
    ) -> None:
        if self._started:
            return
        # Revalidate the selected root at start time: the directory may have
        # been replaced or redirected after daemon construction.
        if (
            os.path.islink(self.target_path)
            or not os.path.isdir(self.target_path)
            or os.path.realpath(self.target_path) != self.target_path
        ):
            raise ValueError("Workspace watcher root changed after selection")
        handler = SecureWorkspaceWatcherHandler(
            self.target_path, workspace_id, loop, hub
        )
        self.observer.schedule(handler, path=self.target_path, recursive=True)
        self.observer.start()
        self._started = True

    def stop_watching(self) -> None:
        if not self._started:
            return
        self.observer.stop()
        self.observer.join(timeout=5)
        if self.observer.is_alive():
            # Keep the daemon marked as started while the observer thread is
            # still alive. A subsequent start must not call Observer.start()
            # a second time; callers may retry stop_watching during shutdown.
            logger.error("Workspace watcher thread did not stop within the shutdown grace period")
            return
        self._started = False
