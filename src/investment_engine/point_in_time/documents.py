"""Raw source-document storage, per docs/ENGINE_SPEC.md §9 and
docs/data_model.md §1.2 (provenance/evidence-anchor fields).

Core rule (docs/security.md §1): external content is data, not instruction.
RawDocumentContent exists so raw text has exactly one operation — read it
back — and is never a plausible target for interpolation into a format
string, a query, or a code path. No component in this module executes,
evaluates, or interpolates document content into anything.

Correction (Phase 1 review point 4): `source_id` used to serve as both the
logical document identity AND the version lookup key, so a later
correction could change which document an old evidence anchor resolved to.
Logical identity and version identity are now separate:

  source_id             the logical document/series identity — stable
                         across corrections (e.g. "10-Q-ACME-Q2-2026")
  document_version_id   the immutable identity of THIS specific ingested
                         version — never reused, never reassigned

SourceChunk anchors to document_version_id, not source_id, so a chunk's
parent document never changes out from under it, no matter how many later
corrections are filed under the same logical source_id.
"""

from __future__ import annotations

import datetime as dt
import hashlib
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Mapping, Optional

from investment_engine._immutable import deep_freeze
from investment_engine.point_in_time.errors import ProvenanceError
from investment_engine.point_in_time.temporal import (
    AppendOnlyStore,
    AsOfMode,
    require_dependent_not_before_dependency,
    validate_temporal_fields,
)


@dataclass(frozen=True)
class RawDocumentContent:
    """Untrusted raw text from an external source, wrapped so it cannot be
    accidentally treated as anything but inert data. Equality/hash are
    content-based (useful for tests); __repr__ never dumps the full text,
    so it can't smuggle itself into a log line or exception message
    unbounded."""

    text: str

    def content_hash(self) -> str:
        return hashlib.sha256(self.text.encode("utf-8")).hexdigest()

    def __repr__(self) -> str:
        preview = self.text[:40].replace("\n", " ")
        return f"RawDocumentContent(len={len(self.text)}, preview={preview!r})"


@dataclass(frozen=True)
class SourceDocument:
    """A single ingested source document VERSION. `metadata` folds in what
    docs/data_model.md §6 lists as a separate `source_metadata` table —
    simplified here for Phase 1 minimality (see completion reports).

    `document_version_id` is this version's own permanent identity — it is
    what evidence anchors (SourceChunk, MetricObservation) reference.
    `source_id` is the logical series this version belongs to — it is what
    research_as_of/operational_replay_as_of resolve "the current version"
    for.
    """

    document_version_id: str
    source_id: str
    source_type: str
    document_location: str
    raw_content: RawDocumentContent
    content_hash: str
    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime
    source_published_at: Optional[dt.datetime] = None
    metadata: Mapping[str, Any] = field(default_factory=dict)
    superseded_publicly_at: Optional[dt.datetime] = None
    superseded_in_system_at: Optional[dt.datetime] = None

    def __post_init__(self) -> None:
        validate_temporal_fields(
            ingested_at=self.ingested_at,
            recorded_at=self.recorded_at,
            publicly_available_at=self.publicly_available_at,
            superseded_publicly_at=self.superseded_publicly_at,
            superseded_in_system_at=self.superseded_in_system_at,
        )
        object.__setattr__(self, "metadata", deep_freeze(self.metadata))
        if self.content_hash != self.raw_content.content_hash():
            raise ValueError(
                f"content_hash {self.content_hash!r} does not match the actual hash of raw_content "
                f"({self.raw_content.content_hash()!r}); provenance would be unverifiable"
            )


@dataclass(frozen=True)
class SourceChunk:
    """An evidence anchor: the exact page/section/span a claim was drawn
    from, distinct from the parent document as a whole (docs/data_model.md
    §1.2). Anchors to an exact, immutable `document_version_id` — never the
    logical `source_id` — so a later correction can never change which
    document version a chunk resolves to (Phase 1 review point 4)."""

    chunk_id: str
    document_version_id: str
    locator: str
    raw_text: RawDocumentContent
    content_hash: str
    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime
    superseded_publicly_at: Optional[dt.datetime] = None
    superseded_in_system_at: Optional[dt.datetime] = None

    def __post_init__(self) -> None:
        validate_temporal_fields(
            ingested_at=self.ingested_at,
            recorded_at=self.recorded_at,
            publicly_available_at=self.publicly_available_at,
            superseded_publicly_at=self.superseded_publicly_at,
            superseded_in_system_at=self.superseded_in_system_at,
        )
        if self.content_hash != self.raw_text.content_hash():
            raise ValueError(
                f"content_hash {self.content_hash!r} does not match the actual hash of raw_text "
                f"({self.raw_text.content_hash()!r})"
            )


class SourceDocumentRepository(ABC):
    @abstractmethod
    def add(self, document: SourceDocument) -> None: ...

    @abstractmethod
    def get_version(self, document_version_id: str) -> Optional[SourceDocument]:
        """Exact, atemporal lookup of one immutable document version. Never
        affected by later corrections filed under the same source_id — this
        is what evidence-anchor resolution must use, not a logical/"current"
        lookup (Phase 1 review point 4)."""

    @abstractmethod
    def research_as_of(self, as_of: dt.datetime) -> tuple[SourceDocument, ...]:
        """One row per logical source_id: whichever version was current
        (knowable) as of `as_of`."""

    @abstractmethod
    def operational_replay_as_of(self, as_of: dt.datetime) -> tuple[SourceDocument, ...]: ...

    @abstractmethod
    def research_as_of_lineage(self, source_id: str, as_of: dt.datetime) -> Optional[SourceDocument]:
        """Read-only scoped query (net-debt contract; owner review of #32,
        2026-10-12): the version of the one logical document `source_id`
        that is current as of `as_of` under RESEARCH_AS_OF, or None when no
        version is knowable by then. The query is restricted to that whole
        lineage BEFORE revision resolution, and resolution is the shared
        temporal resolver, unchanged. A revision tie inside the lineage
        still raises AmbiguousRevisionError; a tie in any other lineage
        cannot block this query."""

    @abstractmethod
    def operational_replay_as_of_lineage(self, source_id: str, as_of: dt.datetime) -> Optional[SourceDocument]:
        """`research_as_of_lineage`, under OPERATIONAL_REPLAY_AS_OF."""


class InMemorySourceDocumentRepository(SourceDocumentRepository):
    def __init__(self) -> None:
        self._store = AppendOnlyStore(key_fn=lambda d: d.source_id)
        self._by_version: dict[str, SourceDocument] = {}

    def add(self, document: SourceDocument) -> None:
        if document.document_version_id in self._by_version:
            raise ValueError(
                f"document_version_id {document.document_version_id!r} already exists; "
                "version identities are permanent and never reused"
            )
        self._store.add(document)
        self._by_version[document.document_version_id] = document

    def get_version(self, document_version_id: str) -> Optional[SourceDocument]:
        return self._by_version.get(document_version_id)

    def research_as_of(self, as_of: dt.datetime) -> tuple[SourceDocument, ...]:
        return tuple(self._store.as_of(as_of, AsOfMode.RESEARCH))  # type: ignore[arg-type]

    def operational_replay_as_of(self, as_of: dt.datetime) -> tuple[SourceDocument, ...]:
        return tuple(self._store.as_of(as_of, AsOfMode.OPERATIONAL_REPLAY))  # type: ignore[arg-type]

    def _lineage(self, source_id: str, as_of: dt.datetime, mode: AsOfMode) -> Optional[SourceDocument]:
        # `source_id` is the whole lineage key, so filtering on it never splits a lineage.
        current = self._store.as_of_matching(
            as_of, mode, lambda d: d.source_id == source_id,  # type: ignore[attr-defined]
        )
        return current[0] if current else None  # type: ignore[return-value]

    def research_as_of_lineage(self, source_id: str, as_of: dt.datetime) -> Optional[SourceDocument]:
        return self._lineage(source_id, as_of, AsOfMode.RESEARCH)

    def operational_replay_as_of_lineage(self, source_id: str, as_of: dt.datetime) -> Optional[SourceDocument]:
        return self._lineage(source_id, as_of, AsOfMode.OPERATIONAL_REPLAY)


class SourceChunkRepository(ABC):
    @abstractmethod
    def add(self, chunk: SourceChunk) -> None: ...

    @abstractmethod
    def for_document_version(self, document_version_id: str) -> tuple[SourceChunk, ...]: ...

    @abstractmethod
    def get(self, chunk_id: str) -> Optional[SourceChunk]: ...


class InMemorySourceChunkRepository(SourceChunkRepository):
    """Requires a SourceDocumentRepository so it can reject a chunk that
    references a document version that does not exist (Phase 1 review
    point 3: provenance violations must be explicit, not silently
    storable)."""

    def __init__(self, document_repository: SourceDocumentRepository) -> None:
        self._documents = document_repository
        self._chunks: dict[str, SourceChunk] = {}

    def add(self, chunk: SourceChunk) -> None:
        if chunk.chunk_id in self._chunks:
            raise ValueError(f"chunk_id {chunk.chunk_id!r} already exists")
        document = self._documents.get_version(chunk.document_version_id)
        if document is None:
            raise ProvenanceError(
                f"SourceChunk {chunk.chunk_id!r} references document_version_id "
                f"{chunk.document_version_id!r}, which does not exist"
            )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=chunk.publicly_available_at,
            dependent_recorded_at=chunk.recorded_at,
            dependency_publicly_available_at=document.publicly_available_at,
            dependency_recorded_at=document.recorded_at,
            dependent_label=f"SourceChunk {chunk.chunk_id!r}",
            dependency_label=f"its document version {document.document_version_id!r}",
        )
        self._chunks[chunk.chunk_id] = chunk

    def for_document_version(self, document_version_id: str) -> tuple[SourceChunk, ...]:
        return tuple(c for c in self._chunks.values() if c.document_version_id == document_version_id)

    def get(self, chunk_id: str) -> Optional[SourceChunk]:
        return self._chunks.get(chunk_id)
