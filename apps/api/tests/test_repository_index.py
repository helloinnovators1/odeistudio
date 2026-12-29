from __future__ import annotations

import stat
from pathlib import Path
from types import SimpleNamespace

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


def test_does_not_follow_directory_symlink_outside_authorized_workspace(tmp_path):
    outside = tmp_path.parent / f"{tmp_path.name}-outside"
    outside.mkdir()
    (outside / "secret.py").write_text("external directory marker", encoding="utf-8")
    root = tmp_path / "workspace"
    root.mkdir()
    try:
        (root / "linked-directory").symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlinks are unavailable on this platform")

    index = RepositoryIndex(root)
    result = index.rebuild_or_update()

    assert result.indexed == 0
    assert index.search("external directory marker") == []
    assert index.file_provenance("linked-directory/secret.py") is None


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


def test_regex_search_rejects_quantified_groups_but_allows_simple_patterns(tmp_path):
    (tmp_path / "a.txt").write_text(
        "prefix ababab suffix\\n" + "a" * 256 + "!",
        encoding="utf-8",
    )
    index = RepositoryIndex(tmp_path)
    index.rebuild_or_update()

    with pytest.raises(RepositoryIndexError, match="quantified groups"):
        index.search("(a+)+$", regex=True)
    with pytest.raises(RepositoryIndexError, match="quantified groups"):
        index.search("(a|aa)+$", regex=True)

    hits = index.search("ab.*suffix", regex=True)
    assert len(hits) == 1
    assert hits[0].line == 1

    repeated_fixed_group = index.search("(?:ab)+", regex=True)
    assert len(repeated_fixed_group) == 1




def test_clear_drops_content_and_advances_revision(tmp_path):
    (tmp_path / "a.txt").write_text("classified source", encoding="utf-8")
    index = RepositoryIndex(tmp_path)
    index.rebuild_or_update()
    previous = index.revision
    index.clear()
    assert index.revision == previous + 1
    assert index.search("classified") == []
    assert index.file_provenance("a.txt") is None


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

def test_repository_walk_excludes_windows_reparse_directories_and_files(tmp_path, monkeypatch):
    from odei_api.services import repository_index

    index = RepositoryIndex(tmp_path)
    junction = tmp_path / "linked-directory"
    linked_file = tmp_path / "linked-file.txt"
    real_lstat = Path.lstat

    def fake_walk(_root, *, topdown, followlinks):
        assert topdown is True
        assert followlinks is False
        yield str(tmp_path), ["linked-directory"], ["linked-file.txt"]

    def fake_lstat(path):
        if path == junction:
            return SimpleNamespace(
                st_mode=stat.S_IFDIR | 0o755,
                st_file_attributes=0x400,
            )
        if path == linked_file:
            return SimpleNamespace(
                st_mode=stat.S_IFREG | 0o644,
                st_file_attributes=0x400,
            )
        return real_lstat(path)

    monkeypatch.setattr(repository_index.os, "walk", fake_walk)
    monkeypatch.setattr(Path, "lstat", fake_lstat)

    assert list(index._walk()) == []



def test_excludes_common_generated_and_package_cache_directories(tmp_path):
    ignored = (
        ".cache", ".tox", ".nox", ".gradle", ".terraform", ".parcel-cache",
        ".svelte-kit", ".angular", ".pnpm-store", ".yarn", ".serverless", ".vercel",
        "bower_components", "Pods", "site-packages", "__pypackages__",
        "storybook-static", "htmlcov", "out",
    )
    for directory in ignored:
        target = tmp_path / directory / "nested" / "generated.txt"
        target.parent.mkdir(parents=True)
        target.write_text("generated cache marker", encoding="utf-8")

    index = RepositoryIndex(tmp_path)
    result = index.rebuild_or_update()

    assert result.indexed == 0
    assert index.search("generated cache marker") == []
    assert all(index.file_provenance(f"{directory}/nested/generated.txt") is None for directory in ignored)


def test_excludes_generated_cache_directories_case_insensitively(tmp_path):
    generated = tmp_path / "BoWeR_CoMpOnEnTs" / "dependency.js"
    generated.parent.mkdir()
    generated.write_text("generated dependency marker", encoding="utf-8")

    index = RepositoryIndex(tmp_path)
    result = index.rebuild_or_update()

    assert result.indexed == 0
    assert result.skipped == 0
    assert index.search("generated dependency marker") == []
