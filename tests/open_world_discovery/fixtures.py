"""Fixtures for Open-World Discovery tests. Builds on
`tests/point_in_time/fixtures.py`'s existing document/chunk repository
bundle -- no separate bundle composition needed for that part.
"""

from __future__ import annotations

import datetime as dt
from typing import Any, Optional

from investment_engine.open_world_discovery import InMemoryOpenWorldDiscoveryLeadRepository
from investment_engine.point_in_time.documents import RawDocumentContent, SourceChunk
from tests.point_in_time.fixtures import make_document, new_repo_bundle, utc

__all__ = ["utc", "new_open_world_bundle", "make_document", "make_chunk"]


def new_open_world_bundle():
    documents, chunks, observations = new_repo_bundle()
    leads = InMemoryOpenWorldDiscoveryLeadRepository(documents=documents, chunks=chunks)
    return {"documents": documents, "chunks": chunks, "observations": observations, "leads": leads}


def make_chunk(
    bundle, chunk_id: str, *, document_version_id: str, text: str = "Chunk text.",
    locator: str = "paragraph 1", publicly_available_at: dt.datetime,
    ingested_at: Optional[dt.datetime] = None, recorded_at: Optional[dt.datetime] = None,
) -> SourceChunk:
    ingested_at = ingested_at or publicly_available_at
    recorded_at = recorded_at or ingested_at
    raw = RawDocumentContent(text)
    chunk = SourceChunk(
        chunk_id=chunk_id, document_version_id=document_version_id, locator=locator, raw_text=raw,
        content_hash=raw.content_hash(),
        publicly_available_at=publicly_available_at, ingested_at=ingested_at, recorded_at=recorded_at,
    )
    bundle["chunks"].add(chunk)
    return chunk
