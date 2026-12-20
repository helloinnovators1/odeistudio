from __future__ import annotations

import asyncio
import os

import pytest

from odei_api.services.workspace_file_watcher import (
    SecureWorkspaceWatcherHandler,
    WorkspaceEventHub,
    WorkspaceObserverDaemon,
)


def test_watcher_only_emits_relative_paths_and_ignores_internal_directories(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    loop = asyncio.new_event_loop()
    hub = WorkspaceEventHub()
    queue = hub.subscribe("workspace-id")
    handler = SecureWorkspaceWatcherHandler(str(root), "workspace-id", loop, hub)
    try:
        handler._dispatch("CREATED", str(root / "src" / "main.py"))
        event = loop.run_until_complete(queue.get())
        assert event == {
            "label": "FILE_TREE_REFRESH",
            "event_type": "CREATED",
            "target": "src/main.py",
        }
        handler._dispatch("MODIFIED", str(root / ".git" / "index"))
        handler._dispatch("MODIFIED", str(root / ".odei_snapshots" / "backup"))
        loop.run_until_complete(asyncio.sleep(0))
        assert queue.empty()
    finally:
        hub.unsubscribe("workspace-id", queue)
        loop.close()


def test_watcher_rejects_a_symbolic_link_as_the_selected_root(tmp_path):
    if not hasattr(os, "symlink"):
        pytest.skip("Symlinks are unavailable")
    actual = tmp_path / "actual"
    actual.mkdir()
    alias = tmp_path / "workspace-link"
    try:
        alias.symlink_to(actual, target_is_directory=True)
    except OSError:
        pytest.skip("Symlink creation is not permitted")
    with pytest.raises(ValueError, match="must not be a symbolic link"):
        WorkspaceObserverDaemon(str(alias))


def test_watcher_rejects_paths_outside_selected_root(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("not part of workspace", encoding="utf-8")
    loop = asyncio.new_event_loop()
    hub = WorkspaceEventHub()
    queue = hub.subscribe("workspace-id")
    handler = SecureWorkspaceWatcherHandler(str(root), "workspace-id", loop, hub)
    try:
        handler._dispatch("MODIFIED", str(outside))
        loop.run_until_complete(asyncio.sleep(0))
        assert queue.empty()
    finally:
        hub.unsubscribe("workspace-id", queue)
        loop.close()


def test_watcher_rejects_symlinked_file(tmp_path):
    if not hasattr(os, "symlink"):
        pytest.skip("Symlinks are unavailable")
    root = tmp_path / "workspace"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("secret", encoding="utf-8")
    link = root / "external-link"
    try:
        link.symlink_to(outside)
    except OSError:
        pytest.skip("Symlink creation is not permitted")
    loop = asyncio.new_event_loop()
    hub = WorkspaceEventHub()
    queue = hub.subscribe("workspace-id")
    handler = SecureWorkspaceWatcherHandler(str(root), "workspace-id", loop, hub)
    try:
        handler._dispatch("MODIFIED", str(link))
        loop.run_until_complete(asyncio.sleep(0))
        assert queue.empty()
    finally:
        hub.unsubscribe("workspace-id", queue)
        loop.close()


def test_watcher_rejects_files_reached_through_symlinked_directories(tmp_path):
    if not hasattr(os, "symlink"):
        pytest.skip("Symlinks are unavailable")
    root = tmp_path / "workspace"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    secret = outside / "secret.txt"
    secret.write_text("not part of workspace", encoding="utf-8")
    link = root / "external"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Symlink creation is not permitted")
    loop = asyncio.new_event_loop()
    hub = WorkspaceEventHub()
    queue = hub.subscribe("workspace-id")
    handler = SecureWorkspaceWatcherHandler(str(root), "workspace-id", loop, hub)
    try:
        handler._dispatch("MODIFIED", str(link / "secret.txt"))
        loop.run_until_complete(asyncio.sleep(0))
        assert queue.empty()
    finally:
        hub.unsubscribe("workspace-id", queue)
        loop.close()


def test_watcher_ignores_internal_directories_case_insensitively(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    loop = asyncio.new_event_loop()
    hub = WorkspaceEventHub()
    queue = hub.subscribe("workspace-id")
    handler = SecureWorkspaceWatcherHandler(str(root), "workspace-id", loop, hub)
    try:
        handler._dispatch("MODIFIED", str(root / ".GIT" / "config"))
        loop.run_until_complete(asyncio.sleep(0))
        assert queue.empty()
    finally:
        hub.unsubscribe("workspace-id", queue)
        loop.close()


def test_event_hub_bounds_slow_subscribers_and_requests_full_resync():
    loop = asyncio.new_event_loop()
    hub = WorkspaceEventHub()
    queue = hub.subscribe("workspace-id")
    try:
        for index in range(200):
            hub.publish("workspace-id", {
                "label": "FILE_TREE_REFRESH",
                "event_type": "MODIFIED",
                "target": f"src/file-{index}.py",
            })
        items = []
        while not queue.empty():
            items.append(queue.get_nowait())
        assert len(items) <= 128
        assert any(item["event_type"] == "RESYNC_REQUIRED" for item in items)
        assert all(item["target"] == "" or not os.path.isabs(item["target"]) for item in items)
    finally:
        hub.unsubscribe("workspace-id", queue)
        loop.close()

def test_watcher_revalidates_root_if_it_changes_after_selection(tmp_path):
    if not hasattr(os, "symlink"):
        pytest.skip("Symlinks are unavailable")
    root = tmp_path / "workspace"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    alias = tmp_path / "workspace-link"
    try:
        alias.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Symlink creation is not permitted")

    daemon = WorkspaceObserverDaemon(str(root))
    daemon.target_path = str(alias)
    loop = asyncio.new_event_loop()
    try:
        with pytest.raises(ValueError, match="changed after selection"):
            daemon.start_watching(
                workspace_id="workspace-id",
                loop=loop,
                hub=WorkspaceEventHub(),
            )
        assert daemon._started is False
    finally:
        loop.close()


def test_watcher_remains_started_when_shutdown_join_times_out(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    daemon = WorkspaceObserverDaemon(str(root))

    class StuckObserver:
        def __init__(self):
            self.alive = True
            self.stop_calls = 0
            self.start_calls = 0

        def stop(self):
            self.stop_calls += 1

        def join(self, timeout):
            assert timeout == 5

        def is_alive(self):
            return self.alive

        def start(self):
            self.start_calls += 1

    observer = StuckObserver()
    daemon.observer = observer
    daemon._started = True
    loop = asyncio.new_event_loop()
    try:
        daemon.stop_watching()
        assert daemon._started is True
        assert observer.stop_calls == 1

        # A still-live observer must not be started a second time.
        daemon.start_watching(
            workspace_id="workspace-id",
            loop=loop,
            hub=WorkspaceEventHub(),
        )
        assert observer.start_calls == 0

        # A later shutdown retry may complete and clear the state.
        observer.alive = False
        daemon.stop_watching()
        assert daemon._started is False
        assert observer.stop_calls == 2
    finally:
        loop.close()


def test_event_hub_ignores_loop_closed_during_threadsafe_dispatch_race():
    hub = WorkspaceEventHub()

    class ClosingLoop:
        def is_closed(self):
            return False

        def call_soon_threadsafe(self, *_args):
            raise RuntimeError("Event loop is closed")

    # The loop can close after is_closed() but before call_soon_threadsafe().
    # This race must not escape into watchdog's native observer thread.
    hub.publish_from_thread(
        ClosingLoop(),
        "workspace-id",
        {"label": "FILE_TREE_REFRESH", "event_type": "MODIFIED", "target": "src/a.py"},
    )
