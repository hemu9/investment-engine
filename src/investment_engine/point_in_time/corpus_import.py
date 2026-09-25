"""Manifest-driven real-document corpus importer, per
docs/OPEN_WORLD_DISCOVERY_REAL_CORPUS_DESIGN.md.

Turns a local manifest + local text files into real, PIT-valid
`SourceDocument`/`SourceChunk` records in an existing repository pair
(any `SourceDocumentRepository`/`SourceChunkRepository` implementation --
`InMemory*` for tests, `Jsonl*` for a real, reloadable corpus). No
crawler, no browser automation, no LLM call, and no network access of any
kind happens anywhere in this module -- every document's raw text is
already a local file the caller supplies.

The manifest is the sole source of truth for `publicly_available_at`/
`retrieved_at` -- this module never reads a file's own filesystem
creation/modification time, and never substitutes the moment
`import_corpus()` happens to run for either. A manifest entry missing
either value is rejected outright (the whole entry fails; nothing
partially written for it) -- never defaulted, never inferred (design doc
§A.2).

`document_version_id` is the manifest's own explicit, curator-chosen,
permanent identity -- never re-derived, never derived from LLM output
(there is no LLM call in this module at all). Re-importing an identical
manifest entry is a safe no-op (recomputed content hash matches);
re-importing the same `document_version_id` with genuinely different
file content is rejected outright -- `document_version_id`'s own
immutability guarantee forbids silently treating that as a new version
(design doc §A.3).

Chunking is deterministic and non-semantic: paragraph-boundary splitting,
greedily grouped up to a fixed character budget, positional chunk ids
(`{document_version_id}-chunk-{ordinal}`) -- re-chunking identical text
with the identical `chunk_size_chars` always reproduces the identical
chunk id sequence and the identical, cryptographically-verified content
hashes (design doc §A.4). No embeddings, no semantic segmentation.
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from investment_engine._immutable import canonical_hash
from investment_engine.point_in_time.documents import (
    RawDocumentContent,
    SourceChunk,
    SourceChunkRepository,
    SourceDocument,
    SourceDocumentRepository,
)
from investment_engine.point_in_time.temporal import require_timezone_aware

__all__ = [
    "DEFAULT_CHUNK_SIZE_CHARS",
    "CorpusDocumentEntry",
    "CorpusManifest",
    "CorpusImportResult",
    "chunk_text",
    "load_manifest",
    "import_corpus",
]


DEFAULT_CHUNK_SIZE_CHARS = 2000


def _require_non_blank(name: str, value: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


@dataclass(frozen=True)
class CorpusDocumentEntry:
    """One manifest document entry, already parsed and validated for
    shape (not yet imported -- import_corpus() does the actual
    content-hash/identity/PIT work). See this module's own docstring and
    design doc §A.1 for the exact field-by-field rationale."""

    document_version_id: str
    source_type: str
    source_locator: str
    publicly_available_at: dt.datetime
    retrieved_at: dt.datetime
    document_path: str
    source_id: Optional[str] = None
    company_id: Optional[str] = None
    security_id: Optional[str] = None
    source_published_at: Optional[dt.datetime] = None

    def __post_init__(self) -> None:
        _require_non_blank("document_version_id", self.document_version_id)
        _require_non_blank("source_type", self.source_type)
        _require_non_blank("source_locator", self.source_locator)
        _require_non_blank("document_path", self.document_path)
        require_timezone_aware("publicly_available_at", self.publicly_available_at)
        require_timezone_aware("retrieved_at", self.retrieved_at)
        require_timezone_aware("source_published_at", self.source_published_at)


@dataclass(frozen=True)
class CorpusManifest:
    """A fully-parsed manifest -- `raw` is the exact plain dict it was
    parsed from, retained so `canonical_hash(raw)` (design doc §A.6) is
    computed over precisely what was on disk, not over a
    reconstruction that could silently drift from it."""

    corpus_id: str
    documents: tuple[CorpusDocumentEntry, ...]
    raw: dict

    def __post_init__(self) -> None:
        _require_non_blank("corpus_id", self.corpus_id)
        if not self.documents:
            raise ValueError("a CorpusManifest must declare at least one document")


def _parse_datetime(value, *, field: str, entry_id: str) -> dt.datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            f"manifest entry {entry_id!r} is missing required field {field!r} -- import rejected rather than "
            "inferring it from file metadata or the current time (docs/OPEN_WORLD_DISCOVERY_REAL_CORPUS_DESIGN.md §A.2)"
        )
    parsed = dt.datetime.fromisoformat(value)
    require_timezone_aware(field, parsed)
    return parsed


def _parse_optional_datetime(value, *, field: str) -> Optional[dt.datetime]:
    if value is None:
        return None
    parsed = dt.datetime.fromisoformat(value)
    require_timezone_aware(field, parsed)
    return parsed


def load_manifest(manifest_path: Path) -> CorpusManifest:
    """Parses and shape-validates a manifest -- does not touch any
    repository and does not read any referenced document file yet."""
    raw = json.loads(manifest_path.read_text())
    corpus_id = raw.get("corpus_id")
    if not isinstance(corpus_id, str) or not corpus_id.strip():
        raise ValueError(f"manifest {manifest_path} is missing a non-empty 'corpus_id'")

    raw_documents = raw.get("documents")
    if not isinstance(raw_documents, list) or not raw_documents:
        raise ValueError(f"manifest {manifest_path} must declare a non-empty 'documents' list")

    entries: list[CorpusDocumentEntry] = []
    for item in raw_documents:
        if not isinstance(item, dict):
            raise ValueError(f"manifest {manifest_path} contains a non-object document entry: {item!r}")
        entry_id = item.get("document_version_id", "<unknown>")
        entries.append(
            CorpusDocumentEntry(
                document_version_id=item.get("document_version_id", ""),
                source_type=item.get("source_type", ""),
                source_locator=item.get("source_locator", ""),
                publicly_available_at=_parse_datetime(item.get("publicly_available_at"), field="publicly_available_at", entry_id=entry_id),
                retrieved_at=_parse_datetime(item.get("retrieved_at"), field="retrieved_at", entry_id=entry_id),
                document_path=item.get("document_path", ""),
                source_id=item.get("source_id"),
                company_id=item.get("company_id"),
                security_id=item.get("security_id"),
                source_published_at=_parse_optional_datetime(item.get("source_published_at"), field="source_published_at"),
            )
        )

    return CorpusManifest(corpus_id=corpus_id, documents=tuple(entries), raw=raw)


def chunk_text(text: str, *, chunk_size_chars: int = DEFAULT_CHUNK_SIZE_CHARS) -> tuple[str, ...]:
    """Deterministic, non-semantic chunking (design doc §A.4): split on
    blank-line paragraph boundaries, then greedily group consecutive
    paragraphs up to `chunk_size_chars`. The identical text with the
    identical `chunk_size_chars` always produces the identical sequence
    of chunk texts -- no randomness, no embeddings, no LLM call."""
    if chunk_size_chars <= 0:
        raise ValueError(f"chunk_size_chars must be positive, got {chunk_size_chars}")

    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    if not paragraphs:
        return ()

    chunks: list[str] = []
    current: list[str] = []
    current_len = 0
    for paragraph in paragraphs:
        added_len = len(paragraph) + (2 if current else 0)
        if current and current_len + added_len > chunk_size_chars:
            chunks.append("\n\n".join(current))
            current = [paragraph]
            current_len = len(paragraph)
        else:
            current.append(paragraph)
            current_len += added_len
    if current:
        chunks.append("\n\n".join(current))
    return tuple(chunks)


@dataclass(frozen=True)
class CorpusImportResult:
    """Design doc §A.6: `manifest_hash` is this corpus's frozen identity
    -- a later benchmark run records it, and comparing hashes (not file
    timestamps, not a mutable "frozen" flag) is how silent corpus-
    membership drift is detected."""

    corpus_id: str
    manifest_hash: str
    imported_document_version_ids: tuple[str, ...]
    already_present_document_version_ids: tuple[str, ...]
    chunk_ids_by_document: dict[str, tuple[str, ...]]


def import_corpus(
    manifest_path: Path,
    *,
    documents_root: Path,
    documents: SourceDocumentRepository,
    chunks: SourceChunkRepository,
    recorded_at: dt.datetime,
    chunk_size_chars: int = DEFAULT_CHUNK_SIZE_CHARS,
) -> CorpusImportResult:
    """Imports every entry in `manifest_path` into `documents`/`chunks`.
    `recorded_at` is a required, caller-supplied, deterministic input --
    no hidden `datetime.now()` anywhere in this function (matches every
    other producer in this codebase, e.g. `extract_state_inception_leads`'s
    own required `recorded_at` parameter).

    Exact-replay idempotency (design doc §A.3): re-running this over the
    identical manifest is safe -- an already-present document_version_id
    with matching content is a no-op; one with DIFFERENT content raises.
    """
    require_timezone_aware("recorded_at", recorded_at)
    manifest = load_manifest(manifest_path)
    manifest_hash = canonical_hash(manifest.raw)

    imported: list[str] = []
    already_present: list[str] = []
    chunk_ids_by_document: dict[str, tuple[str, ...]] = {}

    for entry in manifest.documents:
        file_path = documents_root / entry.document_path
        if not file_path.exists():
            raise ValueError(f"manifest entry {entry.document_version_id!r} references document_path {entry.document_path!r}, which does not exist under {documents_root}")
        raw_content = RawDocumentContent(file_path.read_text())
        content_hash = raw_content.content_hash()

        existing = documents.get_version(entry.document_version_id)
        if existing is not None:
            if existing.content_hash != content_hash:
                raise ValueError(
                    f"manifest entry {entry.document_version_id!r} already exists with a DIFFERENT content_hash "
                    f"({existing.content_hash!r} stored, {content_hash!r} in this file) -- document_version_id is "
                    "a permanent identity; a genuinely different version needs its own new document_version_id "
                    "(docs/OPEN_WORLD_DISCOVERY_REAL_CORPUS_DESIGN.md §A.3), never silently overwritten"
                )
            already_present.append(entry.document_version_id)
            chunk_ids_by_document[entry.document_version_id] = tuple(
                c.chunk_id for c in chunks.for_document_version(entry.document_version_id)
            )
            continue

        document = SourceDocument(
            document_version_id=entry.document_version_id,
            source_id=entry.source_id or entry.document_version_id,
            source_type=entry.source_type,
            document_location=entry.source_locator,
            raw_content=raw_content,
            content_hash=content_hash,
            publicly_available_at=entry.publicly_available_at,
            ingested_at=entry.retrieved_at,
            recorded_at=recorded_at,
            source_published_at=entry.source_published_at,
            metadata={"company_id": entry.company_id, "security_id": entry.security_id} if (entry.company_id or entry.security_id) else {},
        )
        documents.add(document)
        imported.append(entry.document_version_id)

        chunk_texts = chunk_text(raw_content.text, chunk_size_chars=chunk_size_chars)
        chunk_ids: list[str] = []
        for ordinal, text in enumerate(chunk_texts):
            chunk_raw = RawDocumentContent(text)
            chunk = SourceChunk(
                chunk_id=f"{entry.document_version_id}-chunk-{ordinal}",
                document_version_id=entry.document_version_id,
                locator=f"paragraph-group {ordinal}",
                raw_text=chunk_raw,
                content_hash=chunk_raw.content_hash(),
                publicly_available_at=entry.publicly_available_at,
                ingested_at=entry.retrieved_at,
                recorded_at=recorded_at,
            )
            chunks.add(chunk)
            chunk_ids.append(chunk.chunk_id)
        chunk_ids_by_document[entry.document_version_id] = tuple(chunk_ids)

    return CorpusImportResult(
        corpus_id=manifest.corpus_id,
        manifest_hash=manifest_hash,
        imported_document_version_ids=tuple(imported),
        already_present_document_version_ids=tuple(already_present),
        chunk_ids_by_document=chunk_ids_by_document,
    )
