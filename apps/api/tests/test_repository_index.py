from __future__ import annotations

import pytest

from odei_api.services.repository_index import RepositoryIndex, RepositoryIndexError


def test_indexes_text_and_returns_exact_search_provenance(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("alpha\nneedle here\nomega\n", encoding="utf-8")
    index = RepositoryIndex(tmp_path)
    update = index.rebuild_or_update()

    assert update.indexed == 1
    assert update.changed == 1
    hit, = index.search("needle")
    assert (hit.path, hit.line, hit.snippet) == ("src/main.py", 2, "needle here")
    assert hit.sha256 == index.file_provenance("src/main.py")["sha256"]
    assert hit.index_revision == update.revision


def test_incremental_update_skips_unchanged_and_removes_deleted_files(tmp_path):
    file = tmp_path / "a.py"
    file.write_text("one\n", encoding="utf-8")
    index = RepositoryIndex(tmp_path)
    first = index.rebuild_or_update()
    second = index.rebuild_or_update()
    assert second.changed == 0
    assert second.unchanged == 1
    assert second.revision == first.revision

    file.write_text("two\n", encoding="utf-8")
    third = index.rebuild_or_update()
    assert third.changed == 1
    assert third.revision > second.revision
    file.unlink()
    fourth = index.rebuild_or_update()
    assert fourth.removed == 1
    assert index.search("two") == []


def test_excludes_generated_credentials_and_likely_secret_content(tmp_path):
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "dep.js").write_text("ignored", encoding="utf-8")
    (tmp_path / ".env").write_text("PASSWORD=do-not-index-this-value", encoding="utf-8")
    (tmp_path / ".env.example").write_text("API_URL=https://example.invalid", encoding="utf-8")
    (tmp_path / "private.py").write_text(
        'token = "ghp_abcdefghijklmnopqrstuvwxyz0123456789"\n', encoding="utf-8"
    )
    (tmp_path / "safe.py").write_text("print('safe')\n", encoding="utf-8")

    index = RepositoryIndex(tmp_path)
    result = index.rebuild_or_update()
    assert result.indexed == 2
    assert index.search("safe")
    assert index.search("ghp_") == []
    assert index.file_provenance(".env") is None
    assert index.file_provenance("node_modules/dep.js") is None


def test_skips_binary_and_oversized_files(tmp_path):
    (tmp_path / "binary.dat").write_bytes(b"hello\x00world")
    (tmp_path / "large.txt").write_text("x" * 100, encoding="utf-8")
    index = RepositoryIndex(tmp_path, max_file_bytes=10)
    result = index.rebuild_or_update()
    assert result.indexed == 0
    assert result.skipped == 2


def test_rejects_symlink_workspace_and_does_not_follow_file_symlinks(tmp_path):
    outside = tmp_path.parent / "outside-secret.txt"
    outside.write_text("outside marker", encoding="utf-8")
    root = tmp_path / "workspace"
    root.mkdir()
    try:
        (root / "linked.txt").symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are unavailable on this platform")
    index = RepositoryIndex(root)
    index.rebuild_or_update()
    assert index.search("outside marker") == []
    with pytest.raises(RepositoryIndexError):
        RepositoryIndex(root / "linked.txt")


def test_rejects_workspace_root_that_is_itself_a_directory_symlink(tmp_path):
    actual_root = tmp_path / "actual-workspace"
    actual_root.mkdir()
    linked_root = tmp_path / "linked-workspace"
    try:
        linked_root.symlink_to(actual_root, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlinks are unavailable on this platform")

    with pytest.raises(
        RepositoryIndexError,
        match="cannot contain a symbolic link or reparse point",
    ):
        RepositoryIndex(linked_root)


def test_rejects_workspace_root_reached_through_symlinked_parent(tmp_path):
    actual_parent = tmp_path / "actual-parent"
    actual_root = actual_parent / "workspace"
    actual_root.mkdir(parents=True)
    linked_parent = tmp_path / "linked-parent"
    try:
        linked_parent.symlink_to(actual_parent, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlinks are unavailable on this platform")

    with pytest.raises(
        RepositoryIndexError,
        match="cannot contain a symbolic link or reparse point",
    ):
        RepositoryIndex(linked_parent / "workspace")


def test_search_validates_limits_and_invalid_regex(tmp_path):
    (tmp_path / "a.txt").write_text("hello", encoding="utf-8")
    index = RepositoryIndex(tmp_path)
    index.rebuild_or_update()
    with pytest.raises(RepositoryIndexError):
        index.search("")
    with pytest.raises(RepositoryIndexError):
        index.search("[", regex=True)
    with pytest.raises(RepositoryIndexError):
        index.search("hello", limit=101)


def test_clear_drops_content_and_advances_revision(tmp_path):
    (tmp_path / "a.txt").write_text("classified source", encoding="utf-8")
    index = RepositoryIndex(tmp_path)
    index.rebuild_or_update()
    previous = index.revision
    index.clear()
    assert index.revision == previous + 1
    assert index.search("classified") == []
    assert index.file_provenance("a.txt") is None


def test_reparse_point_detector_rejects_windows_reparse_attributes():
    from types import SimpleNamespace

    from odei_api.services.repository_index import _is_reparse_point

    assert _is_reparse_point(SimpleNamespace(st_file_attributes=0x400))
    assert not _is_reparse_point(SimpleNamespace(st_file_attributes=0))


def test_rejects_hard_linked_files_to_avoid_indexing_external_content(tmp_path):
    source = tmp_path.parent / "outside-sensitive.txt"
    source.write_text("external private material", encoding="utf-8")
    root = tmp_path / "workspace"
    root.mkdir()
    try:
        (root / "linked.txt").hardlink_to(source)
    except (OSError, NotImplementedError):
        pytest.skip("hard links are unavailable on this platform")

    index = RepositoryIndex(root)
    result = index.rebuild_or_update()

    assert result.indexed == 0
    assert result.skipped == 1
    assert index.search("external private material") == []


def test_descriptor_reader_rejects_final_symlink_even_when_target_is_inside_root(tmp_path):
    from odei_api.services.repository_index import _read_index_file

    target = tmp_path / "target.txt"
    target.write_text("must not be reached through a link", encoding="utf-8")
    link = tmp_path / "linked.txt"
    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are unavailable on this platform")

    with pytest.raises(OSError):
        _read_index_file(tmp_path, link, 1024)



@pytest.mark.skipif(__import__("os").name != "posix", reason="descriptor-relative root identity is POSIX-specific")
def test_rejects_workspace_root_replacement_after_index_authorization(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    (root / "original.txt").write_text("authorized content", encoding="utf-8")
    index = RepositoryIndex(root)

    moved = tmp_path / "authorized-workspace"
    root.rename(moved)
    root.mkdir()
    (root / "replacement.txt").write_text("untrusted replacement content", encoding="utf-8")

    result = index.rebuild_or_update()

    assert result.indexed == 0
    assert result.skipped == 1
    assert index.search("untrusted replacement") == []


@pytest.mark.parametrize("entry_kind", ["directory", "file"])
def test_walk_skips_windows_reparse_point_entries_on_all_test_platforms(
    tmp_path, monkeypatch, entry_kind
):
    """Simulate Windows reparse metadata at the scandir boundary on every OS."""
    import os
    from pathlib import Path
    from types import SimpleNamespace

    from odei_api.services.repository_index import RepositoryIndex

    root = tmp_path / "workspace"
    root.mkdir()
    if entry_kind == "directory":
        entry = root / "linked-dir"
        entry.mkdir()
        (entry / "nested.txt").write_text("must not be indexed", encoding="utf-8")
    else:
        entry = root / "linked.txt"
        entry.write_text("must not be indexed", encoding="utf-8")

    original_scandir = os.scandir

    class SimulatedEntry:
        def __init__(self, item):
            self._item = item
            self.path = item.path

        def stat(self, *, follow_symlinks=True):
            info = self._item.stat(follow_symlinks=follow_symlinks)
            if Path(self.path) == entry:
                return SimpleNamespace(
                    st_mode=info.st_mode,
                    st_file_attributes=0x400,
                )
            return info

    class SimulatedScandir:
        def __init__(self, iterator):
            self._iterator = iterator

        def __enter__(self):
            self._iterator.__enter__()
            return self

        def __exit__(self, exc_type, exc, traceback):
            return self._iterator.__exit__(exc_type, exc, traceback)

        def __iter__(self):
            for item in self._iterator:
                yield SimulatedEntry(item)

    def simulated_scandir(path):
        iterator = original_scandir(path)
        if Path(path) == root:
            return SimulatedScandir(iterator)
        return iterator

    monkeypatch.setattr(os, "scandir", simulated_scandir)
    index = RepositoryIndex(root)
    discovered = tuple(index._walk())

    if entry_kind == "directory":
        assert not any(path == entry or entry in path.parents for path in discovered)
    else:
        assert entry not in discovered



def test_incremental_update_evicts_previously_indexed_file_replaced_by_symlink(tmp_path):
    """A path that becomes a symlink must not leave stale private text searchable."""
    outside = tmp_path.parent / "outside-after-index.txt"
    outside.write_text("external replacement secret marker", encoding="utf-8")
    root = tmp_path / "workspace"
    root.mkdir()
    target = root / "tracked.txt"
    target.write_text("original authorized workspace marker", encoding="utf-8")

    index = RepositoryIndex(root)
    first = index.rebuild_or_update()
    assert first.indexed == 1
    assert index.search("original authorized workspace marker")

    target.unlink()
    try:
        target.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("file symlinks are unavailable on this platform")

    second = index.rebuild_or_update()

    assert second.removed == 1
    assert index.search("original authorized workspace marker") == []
    assert index.search("external replacement secret marker") == []
    assert index.file_provenance("tracked.txt") is None


def test_rejects_workspace_root_with_windows_reparse_point_ancestor_on_all_platforms(
    tmp_path, monkeypatch,
):
    """Root authorization must reject reparse ancestors even on non-Windows CI."""
    from pathlib import Path
    from types import SimpleNamespace

    actual_parent = tmp_path / "actual-parent"
    actual_root = actual_parent / "workspace"
    actual_root.mkdir(parents=True)
    linked_parent = tmp_path / "linked-parent"
    linked_parent.mkdir()
    original_lstat = Path.lstat

    def simulated_lstat(path):
        info = original_lstat(path)
        if path == linked_parent:
            return SimpleNamespace(
                st_mode=info.st_mode,
                st_file_attributes=0x400,
            )
        return info

    monkeypatch.setattr(Path, "lstat", simulated_lstat)

    with pytest.raises(
        RepositoryIndexError,
        match="cannot contain a symbolic link or reparse point",
    ):
        RepositoryIndex(linked_parent / "workspace")



@pytest.mark.parametrize(
    ("replacement", "query"),
    [
        ('token = "ghp_abcdefghijklmnopqrstuvwxyz0123456789"\n', "previously indexed public marker"),
        (b"binary\x00replacement", "previously indexed public marker"),
    ],
    ids=["newly-detected-secret", "newly-binary-content"],
)
def test_incremental_update_evicts_content_that_becomes_excluded(tmp_path, replacement, query):
    """Previously indexed text must disappear when a file later becomes excluded."""
    target = tmp_path / "tracked.txt"
    target.write_text("previously indexed public marker", encoding="utf-8")

    index = RepositoryIndex(tmp_path)
    first = index.rebuild_or_update()
    assert first.indexed == 1
    assert index.search(query)

    if isinstance(replacement, bytes):
        target.write_bytes(replacement)
    else:
        target.write_text(replacement, encoding="utf-8")

    second = index.rebuild_or_update()

    assert second.removed == 1
    assert index.search(query) == []
    assert index.file_provenance("tracked.txt") is None


def test_incremental_update_skips_path_that_resolves_outside_root_after_discovery(
    tmp_path, monkeypatch,
):
    """A post-discovery symlink swap must evict stale data, not abort the scan."""
    from pathlib import Path

    from odei_api.services.repository_index import RepositoryIndex

    root = tmp_path / "workspace"
    root.mkdir()
    target = root / "tracked.txt"
    target.write_text("previously indexed safe marker", encoding="utf-8")
    unaffected = root / "unaffected.txt"
    unaffected.write_text("unaffected workspace content", encoding="utf-8")

    index = RepositoryIndex(root)
    first = index.rebuild_or_update()
    assert first.indexed == 2
    assert index.search("previously indexed safe marker")
    assert index.search("unaffected workspace content")

    original_resolve = Path.resolve
    outside = tmp_path.parent / "outside-target.txt"

    def swapped_resolve(path, *args, **kwargs):
        if path == target:
            return outside
        return original_resolve(path, *args, **kwargs)

    monkeypatch.setattr(Path, "resolve", swapped_resolve)

    second = index.rebuild_or_update()

    assert second.indexed == 1
    assert second.removed == 1
    assert second.skipped == 1
    assert index.search("previously indexed safe marker") == []
    assert index.search("unaffected workspace content")
    assert index.file_provenance("tracked.txt") is None

@pytest.mark.parametrize(
    "limits",
    [
        {"max_files": True},
        {"max_file_bytes": False},
        {"max_total_bytes": True},
        {"max_files": 1.5},
        {"max_file_bytes": "1024"},
        {"max_total_bytes": None},
    ],
)
def test_constructor_rejects_non_integer_or_boolean_resource_limits(tmp_path, limits):
    with pytest.raises(ValueError, match="outside the supported range"):
        RepositoryIndex(tmp_path, **limits)


@pytest.mark.parametrize(
    "limits",
    [
        {"max_files": True},
        {"max_file_bytes": False},
        {"max_total_bytes": True},
        {"max_files": 1.5},
        {"max_file_bytes": "1024"},
        {"max_total_bytes": None},
    ],
)
def test_invalid_resource_limits_are_rejected_before_workspace_access(
    tmp_path, monkeypatch, limits,
):
    from pathlib import Path

    def unexpected_lstat(_path):
        raise AssertionError("workspace filesystem must not be inspected")

    monkeypatch.setattr(Path, "lstat", unexpected_lstat)
    with pytest.raises(ValueError, match="outside the supported range"):
        RepositoryIndex(tmp_path / "not-created", **limits)


def test_max_files_limit_bounds_examined_candidates_including_skipped_files(tmp_path):
    (tmp_path / "binary.dat").write_bytes(b"binary\x00content")
    (tmp_path / "safe.txt").write_text("safe content", encoding="utf-8")

    index = RepositoryIndex(tmp_path, max_files=1)

    with pytest.raises(RepositoryIndexError, match="configured indexing limits"):
        index.rebuild_or_update()

    assert index.search("safe content") == []

def test_directory_enumeration_budget_bounds_empty_directory_trees(tmp_path):
    for index in range(9):
        (tmp_path / f"empty-{index}").mkdir()

    repository_index = RepositoryIndex(tmp_path, max_files=1)

    with pytest.raises(RepositoryIndexError, match="configured indexing limits"):
        repository_index.rebuild_or_update()

    assert repository_index.revision == 0
    assert repository_index.iter_files() == ()


def test_nested_directory_enumeration_error_does_not_publish_root_files(
    tmp_path, monkeypatch,
):
    import os

    from odei_api.services.repository_index import RepositoryIndex

    (tmp_path / "a-root-file.txt").write_text(
        "must not publish partial root inventory", encoding="utf-8"
    )
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "nested-file.txt").write_text(
        "nested inventory marker", encoding="utf-8"
    )

    repository_index = RepositoryIndex(tmp_path)
    original_scandir = os.scandir

    def denied_nested_scandir(path):
        if os.path.abspath(os.fspath(path)) == os.path.abspath(os.fspath(nested)):
            raise PermissionError("nested directory access denied")
        return original_scandir(path)

    monkeypatch.setattr(os, "scandir", denied_nested_scandir)

    with pytest.raises(RepositoryIndexError, match="completely enumerated"):
        repository_index.rebuild_or_update()

    # The root file may have been discovered before the nested failure, but
    # no partial revision or searchable content may become visible.
    assert repository_index.revision == 0
    assert repository_index.iter_files() == ()
    assert repository_index.search("partial root inventory") == []


def test_directory_entry_stat_error_fails_closed_without_publishing_index(
    tmp_path, monkeypatch,
):
    import os
    from pathlib import Path

    from odei_api.services.repository_index import RepositoryIndex

    target = tmp_path / "discovered.txt"
    target.write_text("must remain unpublished after stat failure", encoding="utf-8")
    repository_index = RepositoryIndex(tmp_path)
    original_scandir = os.scandir

    class FailingEntry:
        def __init__(self, entry):
            self._entry = entry
            self.path = entry.path

        def stat(self, *, follow_symlinks=True):
            if Path(self.path) == target:
                raise PermissionError("entry metadata unavailable")
            return self._entry.stat(follow_symlinks=follow_symlinks)

    class WrappedScandir:
        def __init__(self, iterator):
            self._iterator = iterator

        def __enter__(self):
            self._iterator.__enter__()
            return self

        def __exit__(self, exc_type, exc, traceback):
            return self._iterator.__exit__(exc_type, exc, traceback)

        def __iter__(self):
            for entry in self._iterator:
                yield FailingEntry(entry)

    def failing_stat_scandir(path):
        entries = original_scandir(path)
        if Path(path) == tmp_path:
            return WrappedScandir(entries)
        return entries

    monkeypatch.setattr(os, "scandir", failing_stat_scandir)

    with pytest.raises(
        RepositoryIndexError, match="changed during directory enumeration"
    ):
        repository_index.rebuild_or_update()

    assert repository_index.revision == 0
    assert repository_index.iter_files() == ()
    assert repository_index.search("remain unpublished") == []


def test_mid_iteration_directory_error_does_not_publish_partial_index(
    tmp_path, monkeypatch,
):
    import os

    (tmp_path / "first.txt").write_text(
        "must not publish after interrupted scan", encoding="utf-8"
    )
    repository_index = RepositoryIndex(tmp_path)
    original_scandir = os.scandir

    class InterruptedScandir:
        def __init__(self, iterator):
            self._iterator = iterator

        def __enter__(self):
            self._iterator.__enter__()
            return self

        def __exit__(self, exc_type, exc, traceback):
            return self._iterator.__exit__(exc_type, exc, traceback)

        def __iter__(self):
            iterator = iter(self._iterator)
            yield next(iterator)
            raise PermissionError("directory iteration interrupted")

    def interrupted_scandir(path):
        iterator = original_scandir(path)
        if os.path.abspath(os.fspath(path)) == os.path.abspath(os.fspath(tmp_path)):
            return InterruptedScandir(iterator)
        return iterator

    monkeypatch.setattr(os, "scandir", interrupted_scandir)

    with pytest.raises(RepositoryIndexError, match="completely enumerated"):
        repository_index.rebuild_or_update()

    assert repository_index.revision == 0
    assert repository_index.iter_files() == ()
    assert repository_index.search("interrupted scan") == []


def test_failed_incremental_scan_preserves_previous_complete_index(
    tmp_path, monkeypatch,
):
    import os

    from odei_api.services.repository_index import RepositoryIndex

    original_file = tmp_path / "original.txt"
    original_file.write_text("previous complete index marker", encoding="utf-8")
    repository_index = RepositoryIndex(tmp_path)
    first = repository_index.rebuild_or_update()
    assert first.indexed == 1
    previous_revision = repository_index.revision

    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "new-file.txt").write_text(
        "must not leak from failed incremental scan", encoding="utf-8"
    )
    original_scandir = os.scandir

    def denied_nested_scandir(path):
        if os.path.abspath(os.fspath(path)) == os.path.abspath(os.fspath(nested)):
            raise PermissionError("nested directory access denied")
        return original_scandir(path)

    monkeypatch.setattr(os, "scandir", denied_nested_scandir)

    with pytest.raises(RepositoryIndexError, match="completely enumerated"):
        repository_index.rebuild_or_update()

    assert repository_index.revision == previous_revision
    assert [item.path for item in repository_index.iter_files()] == ["original.txt"]
    assert repository_index.search("previous complete index marker")
    assert repository_index.search("failed incremental scan") == []


def test_directory_enumeration_errors_fail_closed_without_publishing_partial_index(
    tmp_path, monkeypatch,
):
    import os

    repository_index = RepositoryIndex(tmp_path)
    original_scandir = os.scandir

    def denied_scandir(path):
        if os.path.abspath(os.fspath(path)) == os.path.abspath(os.fspath(tmp_path)):
            raise PermissionError("directory access denied")
        return original_scandir(path)

    monkeypatch.setattr(os, "scandir", denied_scandir)

    with pytest.raises(RepositoryIndexError, match="completely enumerated"):
        repository_index.rebuild_or_update()

    assert repository_index.revision == 0
    assert repository_index.iter_files() == ()
