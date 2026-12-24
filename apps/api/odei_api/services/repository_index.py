"""Bounded, provenance-aware local repository index primitives for NEXUS.

This module deliberately has no database or embedding-provider dependency. It builds a
project-local, in-memory index from an already-authorized workspace root. Persistence,
tenant binding and semantic retrieval must be supplied by a separately authorized
store/adapter; callers must not treat this index as an authorization boundary.
"""
from __future__ import annotations

import hashlib
import os
import re
import stat
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

_MAX_FILES = 5_000
_MAX_FILE_BYTES = 1_048_576
_MAX_TOTAL_BYTES = 64 * 1024 * 1024
_MAX_QUERY_LENGTH = 512
_MAX_RESULTS = 100
_IGNORED_DIRS = {
    ".git", ".hg", ".svn", ".idea", ".vscode", "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", ".next", ".nuxt", ".turbo", "node_modules",
    "vendor", "dist", "build", "coverage", ".venv", "venv", "target",
    ".ssh", ".aws", ".azure", ".kube", ".gnupg",
}
_IGNORED_FILES = {
    ".npmrc", ".pypirc", ".netrc", ".git-credentials", "credentials",
    "credentials.json", "secrets.json", "id_rsa", "id_ed25519",
}
_ALLOWED_ENV_TEMPLATES = {".env.example", ".env.sample", ".env.template", ".env.dist"}
_SECRET_PATTERNS = tuple(re.compile(pattern, re.IGNORECASE) for pattern in (
    r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----",
    r"\bAKIA[0-9A-Z]{16}\b",
    r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,})\b",
    r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b",
    r"\bAIza[0-9A-Za-z_-]{35}\b",
    r"\b(?:aws_secret_access_key|client_secret|api_key|secret_key|access_token|refresh_token|password)\s*[:=]\s*['\"]?[A-Za-z0-9/+_=-]{24,}",
))


class RepositoryIndexError(ValueError):
    """The requested repository index operation violates safety or resource limits."""


@dataclass(frozen=True)
class IndexedFile:
    path: str
    sha256: str
    size_bytes: int
    line_count: int
    _content: str


@dataclass(frozen=True)
class SearchHit:
    path: str
    line: int
    snippet: str
    sha256: str
    index_revision: int


@dataclass(frozen=True)
class IndexUpdate:
    revision: int
    indexed: int
    changed: int
    unchanged: int
    removed: int
    skipped: int
    total_bytes: int


def _excluded(relative: Path, *, is_directory: bool) -> bool:
    parts = relative.parts
    lowered = tuple(part.casefold() for part in parts)
    if any(part in _IGNORED_DIRS for part in lowered[:-1] if not is_directory):
        return True
    if is_directory and lowered[-1] in _IGNORED_DIRS:
        return True
    name = lowered[-1]
    if name in _IGNORED_FILES or name.endswith((".pem", ".key", ".p12", ".pfx", ".jks")):
        return True
    if name.startswith(".env") and name not in _ALLOWED_ENV_TEMPLATES:
        return True
    if name.startswith("service-account") and name.endswith(".json"):
        return True
    return name.endswith("-credentials.json")


def _contains_secret(content: str) -> bool:
    return any(pattern.search(content) for pattern in _SECRET_PATTERNS)


def _is_reparse_point(info: os.stat_result) -> bool:
    """Return whether a filesystem entry is a Windows reparse point."""
    flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return bool(getattr(info, "st_file_attributes", 0) & flag)


def _read_index_file(
    root: Path, path: Path, max_bytes: int,
    *, root_identity: tuple[int, int] | None = None,
) -> bytes:
    """Read one file without following a swapped symlink or traversing a replaced directory.

    POSIX uses a root directory descriptor and no-follow openat calls for every
    component. Other platforms retain the lstat/fstat identity checks and reject
    hard-linked files; callers still treat an unstable read as skipped.
    """
    relative = path.relative_to(root)
    parts = relative.parts
    if not parts:
        raise OSError("repository index path is empty")

    descriptor = None
    parent_descriptor = None
    try:
        if os.name == "posix" and hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY"):
            parent_descriptor = os.open(
                root,
                os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
                | getattr(os, "O_CLOEXEC", 0),
            )
            root_info = os.fstat(parent_descriptor)
            if root_identity is not None and (root_info.st_dev, root_info.st_ino) != root_identity:
                raise OSError("repository workspace root changed after authorization")
            for component in parts[:-1]:
                child = os.open(
                    component,
                    os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
                    | getattr(os, "O_CLOEXEC", 0),
                    dir_fd=parent_descriptor,
                )
                os.close(parent_descriptor)
                parent_descriptor = child
            descriptor = os.open(
                parts[-1],
                os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
                | getattr(os, "O_NONBLOCK", 0),
                dir_fd=parent_descriptor,
            )
        else:
            before_path = path.lstat()
            reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
            if (
                stat.S_ISLNK(before_path.st_mode)
                or not stat.S_ISREG(before_path.st_mode)
                or getattr(before_path, "st_file_attributes", 0) & reparse_flag
                or getattr(before_path, "st_nlink", 1) != 1
            ):
                raise OSError("repository index target is not a safe regular file")
            descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0))
            opened_path = os.fstat(descriptor)
            if (
                before_path.st_dev != opened_path.st_dev
                or before_path.st_ino != opened_path.st_ino
                or before_path.st_size != opened_path.st_size
            ):
                raise OSError("repository index target changed before it was opened")
        before = os.fstat(descriptor)
        if (
            not stat.S_ISREG(before.st_mode)
            or getattr(before, "st_nlink", 1) != 1
            or before.st_size < 0
            or before.st_size > max_bytes
        ):
            raise OSError("repository index target is linked, non-regular or oversized")

        chunks = bytearray()
        while len(chunks) <= max_bytes:
            chunk = os.read(descriptor, min(65_536, max_bytes + 1 - len(chunks)))
            if not chunk:
                break
            chunks.extend(chunk)
        after = os.fstat(descriptor)
        stable = ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns", "st_ctime_ns")
        if (
            len(chunks) > max_bytes
            or len(chunks) != before.st_size
            or any(getattr(before, field, None) != getattr(after, field, None) for field in stable)
        ):
            raise OSError("repository index target changed while being read")
        return bytes(chunks)
    finally:
        if descriptor is not None:
            os.close(descriptor)
        if parent_descriptor is not None:
            os.close(parent_descriptor)


class RepositoryIndex:
    """Incremental exact-search index rooted at one already-authorized workspace.

    The index stores bounded text in process memory. Recreate it after process restart;
    do not share instances between tenants or projects.
    """

    def __init__(
        self,
        workspace_root: str | Path,
        *,
        max_files: int = _MAX_FILES,
        max_file_bytes: int = _MAX_FILE_BYTES,
        max_total_bytes: int = _MAX_TOTAL_BYTES,
    ) -> None:
        for name, value, maximum in (
            ("max_files", max_files, _MAX_FILES),
            ("max_file_bytes", max_file_bytes, _MAX_FILE_BYTES),
            ("max_total_bytes", max_total_bytes, _MAX_TOTAL_BYTES),
        ):
            if (
                not isinstance(value, int)
                or isinstance(value, bool)
                or not 1 <= value <= maximum
            ):
                raise ValueError(f"{name} is outside the supported range")

        supplied = Path(workspace_root)
        # Reject symlinks and Windows reparse points in every lexical component,
        # not only the final directory. Otherwise a trusted-looking child path
        # can still be reached through a linked parent directory.
        absolute_supplied = Path(os.path.abspath(supplied))
        current = Path(absolute_supplied.anchor)
        reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
        try:
            for component in absolute_supplied.parts[1:]:
                current = current / component
                component_info = current.lstat()
                if (
                    stat.S_ISLNK(component_info.st_mode)
                    or getattr(component_info, "st_file_attributes", 0) & reparse_flag
                ):
                    raise RepositoryIndexError(
                        "workspace root cannot contain a symbolic link or reparse point"
                    )
        except OSError as exc:
            raise RepositoryIndexError(
                "workspace root must be an existing real directory"
            ) from exc
        if not supplied.is_dir():
            raise RepositoryIndexError("workspace root must be an existing real directory")
        self.root = supplied.resolve(strict=True)
        root_info = self.root.stat()
        self._root_identity = (root_info.st_dev, root_info.st_ino)
        self.max_files = max_files
        self.max_file_bytes = max_file_bytes
        self.max_total_bytes = max_total_bytes
        self._files: dict[str, IndexedFile] = {}
        self._revision = 0

    @property
    def revision(self) -> int:
        return self._revision

    def _walk(self) -> Iterable[Path]:
        # os.walk materializes every entry in a directory before yielding it.
        # Use scandir incrementally and cap all encountered entries (including
        # empty/ignored directories) so a repository with no files cannot force
        # unbounded directory enumeration or traversal work.
        max_entries = min(40_000, max(8, self.max_files * 8))
        examined_entries = 0
        pending_directories = [self.root]
        while pending_directories:
            current_path = pending_directories.pop()
            child_directories: list[Path] = []
            try:
                entries = os.scandir(current_path)
            except OSError as exc:
                # An unreadable directory makes the inventory incomplete. Do
                # not publish a partial index that could silently drop files.
                raise RepositoryIndexError(
                    "repository could not be completely enumerated"
                ) from exc
            try:
                with entries:
                    for entry in entries:
                        examined_entries += 1
                        if examined_entries > max_entries:
                            raise RepositoryIndexError(
                                "repository exceeds configured indexing limits"
                            )
                        candidate = Path(entry.path)
                        relative = candidate.relative_to(self.root)
                        try:
                            info = entry.stat(follow_symlinks=False)
                        except OSError as exc:
                            raise RepositoryIndexError(
                                "repository changed during directory enumeration"
                            ) from exc
                        if (
                            stat.S_ISDIR(info.st_mode)
                            and not stat.S_ISLNK(info.st_mode)
                            and not _is_reparse_point(info)
                        ):
                            if not _excluded(relative, is_directory=True):
                                child_directories.append(candidate)
                            continue
                        if _excluded(relative, is_directory=False):
                            continue
                        if (
                            stat.S_ISREG(info.st_mode)
                            and not stat.S_ISLNK(info.st_mode)
                            and not _is_reparse_point(info)
                        ):
                            yield candidate
            except OSError as exc:
                raise RepositoryIndexError(
                    "repository could not be completely enumerated"
                ) from exc
            pending_directories.extend(sorted(child_directories, reverse=True))

    def rebuild_or_update(self) -> IndexUpdate:
        discovered: dict[str, IndexedFile] = {}
        total_bytes = 0
        skipped = 0
        changed = 0
        unchanged = 0
        examined_files = 0

        for path in self._walk():
            examined_files += 1
            if examined_files > self.max_files:
                raise RepositoryIndexError("repository exceeds configured indexing limits")
            relative = path.relative_to(self.root).as_posix()
            try:
                # Resolve once for an early containment check, then read through
                # descriptor-relative no-follow opens so a concurrent symlink or
                # directory replacement cannot redirect the indexer outside root.
                resolved = path.resolve(strict=True)
                resolved.relative_to(self.root)
                metadata = path.lstat()
                if (
                    not stat.S_ISREG(metadata.st_mode)
                    or stat.S_ISLNK(metadata.st_mode)
                    or _is_reparse_point(metadata)
                ):
                    skipped += 1
                    continue
                if metadata.st_size > self.max_file_bytes:
                    skipped += 1
                    continue
                if len(discovered) >= self.max_files:
                    raise RepositoryIndexError("repository exceeds configured indexing limits")
                raw = _read_index_file(
                    self.root, path, self.max_file_bytes,
                    root_identity=self._root_identity,
                )
                # Count bytes actually read from the opened inode, not a path
                # metadata snapshot that may predate a concurrent replacement.
                total_bytes += len(raw)
                if total_bytes > self.max_total_bytes:
                    raise RepositoryIndexError("repository exceeds configured indexing limits")
                if b"\x00" in raw:
                    skipped += 1
                    continue
                try:
                    content = raw.decode("utf-8")
                except UnicodeDecodeError:
                    skipped += 1
                    continue
                if _contains_secret(content):
                    skipped += 1
                    continue
                digest = hashlib.sha256(raw).hexdigest()
                previous = self._files.get(relative)
                if previous is not None and previous.sha256 == digest:
                    discovered[relative] = previous
                    unchanged += 1
                else:
                    discovered[relative] = IndexedFile(
                        path=relative, sha256=digest, size_bytes=len(raw),
                        line_count=len(content.splitlines()), _content=content,
                    )
                    changed += 1
            except FileNotFoundError:
                skipped += 1
                continue
            except OSError:
                skipped += 1
                continue
            except ValueError:
                # A path can become an out-of-root symlink/reparse target after
                # discovery. Treat failed containment as an excluded entry.
                skipped += 1
                continue

        removed = len(set(self._files) - set(discovered))
        if changed or removed or not self._revision:
            self._revision += 1
        self._files = discovered
        return IndexUpdate(
            revision=self._revision, indexed=len(discovered), changed=changed,
            unchanged=unchanged, removed=removed, skipped=skipped, total_bytes=total_bytes,
        )

    def search(
        self,
        query: str,
        *,
        regex: bool = False,
        case_sensitive: bool = True,
        limit: int = 20,
    ) -> list[SearchHit]:
        if not isinstance(query, str) or not query or len(query) > _MAX_QUERY_LENGTH:
            raise RepositoryIndexError("search query must contain 1 to 512 characters")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= _MAX_RESULTS:
            raise RepositoryIndexError("search limit must be between 1 and 100")
        try:
            pattern = re.compile(query if regex else re.escape(query), 0 if case_sensitive else re.IGNORECASE)
        except re.error as exc:
            raise RepositoryIndexError("search expression is invalid") from exc

        hits: list[SearchHit] = []
        for relative in sorted(self._files):
            record = self._files[relative]
            for line_number, line in enumerate(record._content.splitlines(), start=1):
                if pattern.search(line):
                    hits.append(SearchHit(
                        path=record.path, line=line_number, snippet=line[:500],
                        sha256=record.sha256, index_revision=self._revision,
                    ))
                    if len(hits) >= limit:
                        return hits
        return hits

    def file_provenance(self, path: str) -> dict[str, str | int] | None:
        """Return metadata only; never expose indexed source content."""
        record = self._files.get(path)
        if record is None:
            return None
        return {
            "path": record.path, "sha256": record.sha256,
            "size_bytes": record.size_bytes, "line_count": record.line_count,
            "index_revision": self._revision,
        }

    def iter_files(self) -> tuple[IndexedFile, ...]:
        """Return immutable indexed records for trusted persistence adapters."""
        return tuple(self._files[path] for path in sorted(self._files))

    def clear(self) -> None:
        """Drop all indexed source text and advance the revision."""
        self._files.clear()
        self._revision += 1
