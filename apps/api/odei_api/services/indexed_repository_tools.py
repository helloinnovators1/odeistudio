"""Bounded read-only tools over the current tenant-scoped repository index."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from typing import Any

from odei_api.services.patch_proposals import validate_patch_path
from odei_api.services.secret_redaction import redact_secrets

_MAX_CHUNKS = 500
_MAX_QUERY = 200
_MAX_RESULTS = 20
_MAX_TEXT = 8_000
_MAX_INLINE_FILE_CHARS = 10_000
_MAX_PROPOSAL_FILES = 5
_MAX_PROPOSAL_CHARS = 40_000


class IndexedRepositoryToolError(ValueError):
    """An indexed repository tool request is invalid or outside the active snapshot."""


class IndexedRepositoryTools:
    """Expose list/search/read only over chunks from one verified immutable index revision."""

    def __init__(
        self,
        chunks: list[dict[str, Any]],
        *,
        revision: int,
        snapshot_id: str,
        snapshot_sha256: str,
    ) -> None:
        if not isinstance(chunks, list) or len(chunks) > _MAX_CHUNKS:
            raise IndexedRepositoryToolError("The active repository index exceeds the bounded tool context.")
        if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
            raise IndexedRepositoryToolError("Repository index revision is invalid.")
        if not isinstance(snapshot_id, str) or not snapshot_id or len(snapshot_id) > 128:
            raise IndexedRepositoryToolError("Repository snapshot identity is invalid.")
        if not isinstance(snapshot_sha256, str) or not re.fullmatch(r"[a-f0-9]{64}", snapshot_sha256):
            raise IndexedRepositoryToolError("Repository snapshot hash is invalid.")
        self._revision = revision
        self._snapshot_id = snapshot_id
        self._snapshot_sha256 = snapshot_sha256
        self._snapshot_root: Path | None = None
        self._file_hashes: dict[str, str] = {}
        self._base_files: dict[str, str] = {}
        self._proposed_changes: dict[str, str] = {}
        self._chunks: dict[tuple[str, int], dict[str, Any]] = {}
        total = 0
        for item in chunks:
            if not isinstance(item, dict):
                raise IndexedRepositoryToolError("Repository index chunk is invalid.")
            path, line_start, value = item.get("path"), item.get("line_start"), item.get("text")
            digest = item.get("sha256")
            if (
                not isinstance(path, str) or not path or len(path) > 1_024 or "\\" in path or "\x00" in path
                or not isinstance(value, str) or not value or len(value) > _MAX_TEXT
                or isinstance(line_start, bool) or not isinstance(line_start, int) or line_start < 1
                or not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest)
                or isinstance(item.get("revision"), bool) or item.get("revision") != revision
                or item.get("snapshot_id") != snapshot_id
            ):
                raise IndexedRepositoryToolError("Repository index chunk provenance is invalid.")
            candidate = PurePosixPath(path)
            if (
                candidate.is_absolute()
                or not candidate.parts
                or any(part in {"", ".", ".."} for part in candidate.parts)
                or ":" in candidate.parts[0]
            ):
                raise IndexedRepositoryToolError("Repository index contains an unsafe relative path.")
            canonical = candidate.as_posix()
            key = (canonical, line_start)
            if key in self._chunks:
                raise IndexedRepositoryToolError("Repository index contains duplicate chunk coordinates.")
            total += len(value)
            if total > 2_000_000:
                raise IndexedRepositoryToolError("Repository index tool context exceeds its memory budget.")
            self._chunks[key] = {
                "path": canonical,
                "line_start": line_start,
                "text": redact_secrets(value),
                "sha256": digest,
                "revision": revision,
                "snapshot_id": snapshot_id,
            }

    @staticmethod
    def schemas() -> list[dict[str, Any]]:
        return [
            {
                "name": "list_indexed_repository_files",
                "description": "List files represented in the current immutable project repository index. Read-only.",
                "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
            },
            {
                "name": "search_indexed_repository",
                "description": "Search indexed repository chunks for a literal case-insensitive phrase. Returns source paths, line numbers and snapshot provenance. Read-only.",
                "parameters": {"type": "object", "properties": {"query": {"type": "string", "minLength": 1, "maxLength": _MAX_QUERY}}, "required": ["query"], "additionalProperties": False},
            },
            {
                "name": "read_indexed_repository_file",
                "description": "Read the complete bounded text file from the exact immutable workspace snapshot backing the current repository index. Read-only.",
                "parameters": {"type": "object", "properties": {"path": {"type": "string", "minLength": 1, "maxLength": 1024}}, "required": ["path"], "additionalProperties": False},
            },
            {
                "name": "propose_indexed_repository_file_change",
                "description": "Prepare a replacement for one existing indexed snapshot file as a review-only patch proposal. Never writes or applies files; owner approval and companion hash verification remain separate.",
                "parameters": {"type": "object", "properties": {"path": {"type": "string", "minLength": 1, "maxLength": 1024}, "content": {"type": "string", "maxLength": _MAX_INLINE_FILE_CHARS}}, "required": ["path", "content"], "additionalProperties": False},
            },
            {
                "name": "read_indexed_repository_chunk",
                "description": "Read one exact indexed source chunk by its relative path and starting line. Read-only.",
                "parameters": {"type": "object", "properties": {"path": {"type": "string", "minLength": 1, "maxLength": 1024}, "line_start": {"type": "integer", "minimum": 1}}, "required": ["path", "line_start"], "additionalProperties": False},
            },
        ]

    @property
    def proposed_changes(self) -> dict[str, str]:
        return dict(self._proposed_changes)

    @property
    def proposal_base_files(self) -> dict[str, str]:
        return {path: self._base_files[path] for path in self._proposed_changes}

    def bind_snapshot(self, root: str | Path, file_hashes: dict[str, str]) -> None:
        """Bind this tool set to a verified extraction of the exact indexed snapshot."""
        if not isinstance(file_hashes, dict) or len(file_hashes) > 5_000:
            raise IndexedRepositoryToolError("Indexed snapshot file manifest is invalid.")
        directory = Path(root).resolve(strict=True)
        if not directory.is_dir() or directory.is_symlink():
            raise IndexedRepositoryToolError("Indexed snapshot extraction root is invalid.")
        normalized: dict[str, str] = {}
        for path, digest in file_hashes.items():
            candidate = PurePosixPath(path) if isinstance(path, str) else None
            if (
                candidate is None or candidate.is_absolute() or not candidate.parts
                or any(part in {"", ".", ".."} for part in candidate.parts)
                or ":" in candidate.parts[0] or "\\" in path or "\x00" in path
                or not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest)
            ):
                raise IndexedRepositoryToolError("Indexed snapshot manifest contains an unsafe path or hash.")
            normalized[candidate.as_posix()] = digest
        self._snapshot_root = directory
        self._file_hashes = normalized

    def _read_snapshot_file(self, path: str) -> str:
        if self._snapshot_root is None:
            raise IndexedRepositoryToolError("Full-file access is unavailable for this repository context.")
        if not isinstance(path, str) or path not in self._file_hashes:
            raise IndexedRepositoryToolError("The requested file is not in the active indexed snapshot.")
        candidate = PurePosixPath(path)
        if candidate.is_absolute() or not candidate.parts or any(
            part in {"", ".", ".."} for part in candidate.parts
        ) or ":" in candidate.parts[0] or "\\" in path or "\x00" in path:
            raise IndexedRepositoryToolError("Repository file path is unsafe.")
        target = self._snapshot_root.joinpath(*candidate.parts)
        try:
            resolved = target.resolve(strict=True)
            resolved.relative_to(self._snapshot_root)
        except (OSError, ValueError) as exc:
            raise IndexedRepositoryToolError("Repository file is missing or outside the snapshot root.") from exc
        if target.is_symlink() or not resolved.is_file():
            raise IndexedRepositoryToolError("Repository file is not a regular snapshot file.")
        try:
            raw = resolved.read_bytes()
        except OSError as exc:
            raise IndexedRepositoryToolError("Repository file could not be read safely.") from exc
        if hashlib.sha256(raw).hexdigest() != self._file_hashes[path]:
            raise IndexedRepositoryToolError("Repository file hash no longer matches the indexed snapshot.")
        if len(raw) > 1_000_000 or b"\x00" in raw:
            raise IndexedRepositoryToolError("Repository file is binary or exceeds the inline file limit.")
        try:
            content = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise IndexedRepositoryToolError("Repository file is not UTF-8 text.") from exc
        if len(content) > _MAX_INLINE_FILE_CHARS:
            raise IndexedRepositoryToolError(
                "Repository file is too large for an inline Agent edit; attach a bounded excerpt instead."
            )
        return content

    @staticmethod
    def _encode(value: dict[str, Any]) -> str:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

    def execute(self, name: str, arguments: dict[str, Any]) -> str:
        if not isinstance(arguments, dict):
            raise IndexedRepositoryToolError("Tool arguments must be a JSON object.")
        provenance = {
            "revision": self._revision,
            "snapshot_id": self._snapshot_id,
            "snapshot_sha256": self._snapshot_sha256,
        }
        if name == "list_indexed_repository_files":
            if arguments:
                raise IndexedRepositoryToolError("list_indexed_repository_files takes no arguments.")
            files: dict[str, int] = {path: 0 for path in self._file_hashes}
            for path, _line in self._chunks:
                files[path] = files.get(path, 0) + 1
            visible = []
            truncated = len(self._chunks) >= _MAX_CHUNKS
            for path, count in sorted(files.items()):
                candidate = visible + [{"path": path, "indexed_chunks": count}]
                response = {
                    **provenance, "files": candidate,
                    "chunk_count": len(self._chunks), "truncated": truncated,
                }
                if len(self._encode(response)) > 12_000:
                    truncated = True
                    break
                visible = candidate
            return self._encode({
                **provenance, "files": visible,
                "chunk_count": len(self._chunks),
                "truncated": truncated or len(visible) < len(files),
            })
        if name == "search_indexed_repository":
            if set(arguments) != {"query"} or not isinstance(arguments["query"], str):
                raise IndexedRepositoryToolError("search_indexed_repository requires only a string query.")
            query = arguments["query"].strip()
            if not query or len(query) > _MAX_QUERY:
                raise IndexedRepositoryToolError("Repository search query must contain 1 to 200 characters.")
            matches = []
            for chunk in self._chunks.values():
                lines = chunk["text"].splitlines()
                for offset, line in enumerate(lines):
                    if query.casefold() in line.casefold():
                        match = {
                            "path": chunk["path"],
                            "line": chunk["line_start"] + offset,
                            "snippet": redact_secrets(line[:400]),
                            "sha256": chunk["sha256"],
                            "revision": chunk["revision"],
                            "snapshot_id": chunk["snapshot_id"],
                        }
                        candidate = matches + [match]
                        if (
                            len(candidate) > _MAX_RESULTS
                            or len(self._encode({**provenance, "matches": candidate, "truncated": False})) > 12_000
                        ):
                            return self._encode({**provenance, "matches": matches, "truncated": True})
                        matches = candidate
            return self._encode({**provenance, "matches": matches, "truncated": False})
        if name == "read_indexed_repository_file":
            if set(arguments) != {"path"} or not isinstance(arguments["path"], str):
                raise IndexedRepositoryToolError("read_indexed_repository_file requires only a string path.")
            path = arguments["path"]
            content = self._read_snapshot_file(path)
            encoded = self._encode({
                **provenance, "path": path,
                "sha256": self._file_hashes[path],
                "content": redact_secrets(content),
                "read_only": True,
            })
            if len(encoded) > 12_000:
                raise IndexedRepositoryToolError("Repository file exceeds the safe inline tool-response budget.")
            return encoded
        if name == "propose_indexed_repository_file_change":
            if set(arguments) != {"path", "content"} or not isinstance(arguments["path"], str) or not isinstance(arguments["content"], str):
                raise IndexedRepositoryToolError("propose_indexed_repository_file_change requires path and content.")
            path, content = arguments["path"], arguments["content"]
            try:
                validate_patch_path(path)
            except ValueError as exc:
                raise IndexedRepositoryToolError("Only patch-eligible relative repository paths may be proposed.") from exc
            if path in self._proposed_changes:
                raise IndexedRepositoryToolError("A proposal already exists for this indexed file.")
            if (
                len(self._proposed_changes) >= _MAX_PROPOSAL_FILES
                or len(content) > _MAX_INLINE_FILE_CHARS
                or "\x00" in content
            ):
                raise IndexedRepositoryToolError("Indexed file proposal exceeds its file or content limit.")
            try:
                content.encode("utf-8", errors="strict")
            except UnicodeEncodeError as exc:
                raise IndexedRepositoryToolError("Indexed file proposal must be valid UTF-8 text.") from exc
            base = self._read_snapshot_file(path)
            redacted = redact_secrets(content)
            if redacted == redact_secrets(base):
                raise IndexedRepositoryToolError("The proposed replacement is identical to the indexed base file.")
            if sum(len(value) for value in self._proposed_changes.values()) + len(redacted) > _MAX_PROPOSAL_CHARS:
                raise IndexedRepositoryToolError("Indexed file proposals exceed the combined content budget.")
            self._base_files[path] = base
            self._proposed_changes[path] = redacted
            return self._encode({
                **provenance, "proposal_captured": True, "path": path,
                "replacement_characters": len(redacted),
                "mode": "review_only", "writes_performed": False,
            })
        if name == "read_indexed_repository_chunk":
            if set(arguments) != {"path", "line_start"}:
                raise IndexedRepositoryToolError("read_indexed_repository_chunk requires path and line_start.")
            path, line_start = arguments["path"], arguments["line_start"]
            if not isinstance(path, str) or isinstance(line_start, bool) or not isinstance(line_start, int):
                raise IndexedRepositoryToolError("Repository chunk coordinates are invalid.")
            chunk = self._chunks.get((path, line_start))
            if chunk is None:
                raise IndexedRepositoryToolError("The requested chunk is not in the active repository snapshot.")
            return self._encode({**chunk, **provenance})
        raise IndexedRepositoryToolError("Indexed repository tool is not registered.")
