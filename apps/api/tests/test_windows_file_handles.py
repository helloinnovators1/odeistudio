from __future__ import annotations

import ctypes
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


def test_windows_staged_patch_file_is_opened_with_write_through(monkeypatch):
    captured = {}

    class FakeNative:
        def NtCreateFile(
            self, output_handle, desired_access, _attributes, _io_status,
            _allocation_size, _file_attributes, _share_access, _disposition,
            create_options, _ea_buffer, _ea_length,
        ):
            captured["desired_access"] = desired_access
            captured["create_options"] = create_options
            ctypes.cast(
                output_handle, ctypes.POINTER(windows_file_handles.wintypes.HANDLE)
            ).contents.value = 123
            return 0

    monkeypatch.setattr(windows_file_handles, "_apis", lambda: (object(), FakeNative()))
    monkeypatch.setattr(windows_file_handles, "_check_type", lambda *_args, **_kwargs: None)
    handle = windows_file_handles._create_relative_file(
        object(), object(), object(), "staged.tmp"
    )
    assert handle.value == 123
    assert captured["create_options"] & windows_file_handles.FILE_WRITE_THROUGH


def test_windows_delete_target_is_opened_with_write_through(monkeypatch):
    captured = {}

    class FakeNative:
        def NtCreateFile(
            self, output_handle, desired_access, _attributes, _io_status,
            _allocation_size, _file_attributes, _share_access, _disposition,
            create_options, _ea_buffer, _ea_length,
        ):
            captured["desired_access"] = desired_access
            captured["create_options"] = create_options
            ctypes.cast(
                output_handle, ctypes.POINTER(windows_file_handles.wintypes.HANDLE)
            ).contents.value = 456
            return 0

    monkeypatch.setattr(windows_file_handles, "_apis", lambda: (object(), FakeNative()))
    monkeypatch.setattr(windows_file_handles, "_check_type", lambda *_args, **_kwargs: None)
    handle = windows_file_handles._open_relative_file_for_delete(
        object(), object(), object(), "target.txt"
    )
    assert handle.value == 456
    assert captured["desired_access"] & windows_file_handles.FILE_WRITE_DATA
    assert captured["create_options"] & windows_file_handles.FILE_WRITE_THROUGH


def test_windows_durable_write_through_is_confirmed_only_for_ntfs():
    class FakeKernel32:
        def __init__(self, filesystem, succeeds=True):
            self.filesystem = filesystem
            self.succeeds = succeeds

        def GetVolumeInformationByHandleW(
            self, _handle, _volume_name, _volume_name_size, _serial,
            _max_component, _flags, filesystem_name, _filesystem_name_size,
        ):
            if self.succeeds:
                filesystem_name.value = self.filesystem
            return self.succeeds

    assert windows_file_handles._supports_durable_namespace_write_through(
        FakeKernel32("NTFS"), "root"
    ) is True
    assert windows_file_handles._supports_durable_namespace_write_through(
        FakeKernel32("exFAT"), "root"
    ) is False
    assert windows_file_handles._supports_durable_namespace_write_through(
        FakeKernel32("NTFS", succeeds=False), "root"
    ) is False
