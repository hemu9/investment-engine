"""Synthetic fixtures for Phase 5 (Structured Research) tests.

Builds on tests/point_in_time/fixtures.py exactly as every other phase's
own fixtures module does.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from tests.point_in_time.fixtures import make_document, utc

from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
from investment_engine.point_in_time.evidence_lineage import InMemoryEvidenceLineageRepository
from investment_engine.research import EvidenceExtractor, InMemoryResearchClaimRepository

__all__ = ["utc", "make_document", "new_extractor_bundle"]


def new_extractor_bundle(extraction_fn):
    documents = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(documents)
    lineage = InMemoryEvidenceLineageRepository(documents)
    claims = InMemoryResearchClaimRepository(documents, chunks)
    extractor = EvidenceExtractor(claims=claims, extraction_fn=extraction_fn)
    return {
        "documents": documents,
        "chunks": chunks,
        "lineage": lineage,
        "claims": claims,
        "extractor": extractor,
    }
