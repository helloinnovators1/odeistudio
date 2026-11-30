from __future__ import annotations

import sys
import types

import pytest

# The traversal helper is testable with mocked Win32 APIs on POSIX runners too.
# The production module imports msvcrt at module load, so supply a harmless
# import shim only when the host platform does not provide the Windows module.
try:
    import msvcrt  # noqa: F401
except ImportError:
    sys.modules["msvcrt"] = types.ModuleType("msvcrt")

from odei_api.services import windows_file_handles


class FakeKernel32:
    def __init__(self):
        self.closed = []

    def CloseHandle(self, handle):
        self.closed.append(handle)
        return 1


def test_open_relative_parent_closes_all_partial_handles_when_child_open_fails(monkeypatch):
    kernel32 = FakeKernel32()
    ntdll = object()
    opened = []

    monkeypatch.setattr(windows_file_handles, "_apis", lambda: (kernel32, ntdll))

    def open_child(_kernel32, _ntdll, parent, name, *, directory, allow_write=False):
        assert directory is True
        assert allow_write is True
        opened.append((parent, name))
        if name == "missing":
            raise OSError("injected child open failure")
        return f"handle-{name}"

    monkeypatch.setattr(windows_file_handles, "_open_child", open_child)

    with pytest.raises(OSError, match="injected child open failure"):
        windows_file_handles._open_relative_parent(
            "root-handle", ("first", "second", "missing", "file.txt"),
        )

    assert opened == [
        ("root-handle", "first"),
        ("handle-first", "second"),
        ("handle-second", "missing"),
    ]
    assert kernel32.closed == ["handle-second", "handle-first"]
