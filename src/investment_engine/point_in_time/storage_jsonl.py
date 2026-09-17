"""A second SourceDocumentRepository implementation, backed by a local
JSONL file instead of an in-memory dict, existing to prove Phase 1's
storage architecture requirement: swapping the storage implementation
behind SourceDocumentRepository must not require changing any calling
code (Phase 1 Test H).

Standard library only (json, pathlib) — no real external provider is
integrated here, and this is not a recommendation to use JSONL for a real
deployment. docs/target_architecture.md §6's "recommended, not mandatory"
framing applies: DuckDB + Parquet remains the eventual recommended backend;
this file exists purely to demonstrate that the interface abstraction
actually holds, using the simplest alternative that isn't just "a second
dict."

Correction (Phase 1 review point 6): this module used to hand-roll its own
"supersede the prior current row" logic, duplicating (and, under
out-of-order insertion, diverging from) AppendOnlyStore's algorithm. It now
calls the exact same resolve_current_per_key function InMemory*Repository
uses internally, and `add()` is a pure, order-independent append — there is
now exactly one implementation of "what is current at T," shared by both
storage backends.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any, Optional

from investment_engine._immutable import to_plain
from investment_engine.point_in_time.documents import (
    RawDocumentContent,
    SourceDocument,
    SourceDocumentRepository,
)
from investment_engine.point_in_time.temporal import AsOfMode, resolve_current_per_key


def _serialize(doc: SourceDocument) -> dict[str, Any]:
    return {
        "document_version_id": doc.document_version_id,
        "source_id": doc.source_id,
        "source_type": doc.source_type,
        "document_location": doc.document_location,
        "raw_text": doc.raw_content.text,
        "content_hash": doc.content_hash,
        "publicly_available_at": doc.publicly_available_at.isoformat(),
        "ingested_at": doc.ingested_at.isoformat(),
        "recorded_at": doc.recorded_at.isoformat(),
        "source_published_at": doc.source_published_at.isoformat() if doc.source_published_at else None,
        "metadata": to_plain(doc.metadata),
        "superseded_publicly_at": doc.superseded_publicly_at.isoformat() if doc.superseded_publicly_at else None,
        "superseded_in_system_at": (
            doc.superseded_in_system_at.isoformat() if doc.superseded_in_system_at else None
        ),
    }


def _deserialize(data: dict[str, Any]) -> SourceDocument:
    return SourceDocument(
        document_version_id=data["document_version_id"],
        source_id=data["source_id"],
        source_type=data["source_type"],
        document_location=data["document_location"],
        raw_content=RawDocumentContent(data["raw_text"]),
        content_hash=data["content_hash"],
        publicly_available_at=dt.datetime.fromisoformat(data["publicly_available_at"]),
        ingested_at=dt.datetime.fromisoformat(data["ingested_at"]),
        recorded_at=dt.datetime.fromisoformat(data["recorded_at"]),
        source_published_at=(
            dt.datetime.fromisoformat(data["source_published_at"]) if data["source_published_at"] else None
        ),
        metadata=data["metadata"],
        superseded_publicly_at=(
            dt.datetime.fromisoformat(data["superseded_publicly_at"])
            if data["superseded_publicly_at"]
            else None
        ),
        superseded_in_system_at=(
            dt.datetime.fromisoformat(data["superseded_in_system_at"])
            if data["superseded_in_system_at"]
            else None
        ),
    )


class JsonlSourceDocumentRepository(SourceDocumentRepository):
    """Same interface as InMemorySourceDocumentRepository, different
    storage entirely. Deliberately simple (read-all/write-all per call) —
    this is a substitutability proof, not a performance-oriented design."""

    def __init__(self, path: Path) -> None:
        self._path = path
        if not self._path.exists():
            self._path.write_text("")

    def _read_all(self) -> list[SourceDocument]:
        text = self._path.read_text()
        return [_deserialize(json.loads(line)) for line in text.splitlines() if line.strip()]

    def _write_all(self, docs: list[SourceDocument]) -> None:
        with self._path.open("w") as f:
            for doc in docs:
                f.write(json.dumps(_serialize(doc)))
                f.write("\n")

    def add(self, document: SourceDocument) -> None:
        docs = self._read_all()
        if any(d.document_version_id == document.document_version_id for d in docs):
            raise ValueError(
                f"document_version_id {document.document_version_id!r} already exists; "
                "version identities are permanent and never reused"
            )
        # Pure append — no supersession bookkeeping happens here at all.
        # "What is current" is recomputed fresh on every query via
        # resolve_current_per_key, exactly as InMemorySourceDocumentRepository
        # does, so insertion order (including out-of-order backfills) cannot
        # cause the two backends to diverge.
        docs.append(document)
        self._write_all(docs)

    def get_version(self, document_version_id: str) -> Optional[SourceDocument]:
        for doc in self._read_all():
            if doc.document_version_id == document_version_id:
                return doc
        return None

    def research_as_of(self, as_of: dt.datetime) -> tuple[SourceDocument, ...]:
        return tuple(
            resolve_current_per_key(self._read_all(), lambda d: d.source_id, as_of, AsOfMode.RESEARCH)
        )

    def operational_replay_as_of(self, as_of: dt.datetime) -> tuple[SourceDocument, ...]:
        return tuple(
            resolve_current_per_key(
                self._read_all(), lambda d: d.source_id, as_of, AsOfMode.OPERATIONAL_REPLAY
            )
        )
