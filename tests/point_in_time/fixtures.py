"""Synthetic fixtures for Phase 1 tests.

None of these represent a real data provider or a real company — they
exist only to exercise the point-in-time mechanism. Includes a tiny
deterministic (non-LLM) "extractor" used to prove that hostile,
instruction-like document content cannot fabricate an observation (Test G)
— Phase 1 does not need a real Evidence Extractor to establish this
contract.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import re
from typing import Any, Mapping, Optional

from investment_engine.point_in_time.documents import (
    InMemorySourceChunkRepository,
    InMemorySourceDocumentRepository,
    RawDocumentContent,
    SourceDocument,
    SourceDocumentRepository,
    SourceChunkRepository,
)
from investment_engine.point_in_time.metrics import (
    DerivationInfo,
    InMemoryMetricObservationRepository,
    MetricObservation,
    MetricObservationRepository,
    MetricValueCategory,
)


def utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


def make_document(
    document_version_id: str,
    text: str,
    *,
    source_id: Optional[str] = None,
    publicly_available_at: dt.datetime,
    ingested_at: dt.datetime,
    recorded_at: dt.datetime,
    source_type: str = "PRESS_RELEASE",
    document_location: str = "synthetic://fixtures",
    source_published_at: Optional[dt.datetime] = None,
    metadata: Optional[Mapping[str, Any]] = None,
) -> SourceDocument:
    """`source_id` (the logical series) defaults to `document_version_id`
    for tests that don't care about the logical/version distinction (a
    single-version document)."""
    raw = RawDocumentContent(text)
    return SourceDocument(
        document_version_id=document_version_id,
        source_id=source_id or document_version_id,
        source_type=source_type,
        document_location=document_location,
        raw_content=raw,
        content_hash=raw.content_hash(),
        publicly_available_at=publicly_available_at,
        ingested_at=ingested_at,
        recorded_at=recorded_at,
        source_published_at=source_published_at,
        metadata=metadata or {},
    )


def new_repo_bundle() -> tuple[SourceDocumentRepository, SourceChunkRepository, MetricObservationRepository]:
    """The three repositories a FACT/DERIVED observation chain needs,
    already wired together for provenance validation."""
    documents = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(documents)
    observations = InMemoryMetricObservationRepository(documents, chunks)
    return documents, chunks, observations


def make_fact_observation(
    observation_id: str,
    metric_id: str,
    company_id: str,
    value: Any,
    *,
    effective_at: dt.datetime,
    publicly_available_at: dt.datetime,
    ingested_at: dt.datetime,
    recorded_at: dt.datetime,
    source_id: str,
    claim_id: Optional[str] = None,
    source_chunk_id: Optional[str] = None,
    source_content_hash: Optional[str] = None,
    source_published_at: Optional[dt.datetime] = None,
) -> MetricObservation:
    """`source_id` here must be a document_version_id — the exact version a
    FACT observation is anchored to (docs/data_model.md; Phase 1 review
    point 3/4). `claim_id` defaults to `observation_id` (independent claim)
    — pass the SAME `claim_id` across two calls to model a genuine
    revision/restatement of the same claim (Phase 1 review round 2, point
    3); leave it default (or pass distinct values) to model independent,
    potentially disagreeing claims."""
    return MetricObservation(
        observation_id=observation_id,
        metric_id=metric_id,
        company_id=company_id,
        category=MetricValueCategory.FACT,
        reported_value=value,
        effective_at=effective_at,
        publicly_available_at=publicly_available_at,
        ingested_at=ingested_at,
        recorded_at=recorded_at,
        claim_id=claim_id,
        source_id=source_id,
        source_chunk_id=source_chunk_id,
        source_content_hash=source_content_hash,
        source_published_at=source_published_at,
    )


def make_derived_observation(
    observation_id: str,
    metric_id: str,
    company_id: str,
    value: Any,
    *,
    effective_at: dt.datetime,
    publicly_available_at: dt.datetime,
    ingested_at: dt.datetime,
    recorded_at: dt.datetime,
    input_observation_ids: tuple[str, ...],
    claim_id: Optional[str] = None,
    methodology_version: str = "methodology_v0-phase1-fixture",
    formula: str = "synthetic",
) -> MetricObservation:
    return MetricObservation(
        observation_id=observation_id,
        metric_id=metric_id,
        company_id=company_id,
        category=MetricValueCategory.DERIVED,
        reported_value=value,
        effective_at=effective_at,
        publicly_available_at=publicly_available_at,
        ingested_at=ingested_at,
        recorded_at=recorded_at,
        claim_id=claim_id,
        derivation=DerivationInfo(
            input_observation_ids=input_observation_ids,
            methodology_version=methodology_version,
            formula=formula,
        ),
    )


_REVENUE_PATTERN = re.compile(r"revenue:\s*\$?([\d,.]+)\s*million", re.IGNORECASE)


def deterministic_extract_revenue_millions(raw: RawDocumentContent) -> Optional[float]:
    """A tiny, deterministic, non-LLM stand-in for a future Evidence
    Extractor. Looks for an exact 'revenue: $X million' pattern and returns
    the number, or None if no such pattern is present.

    This is intentionally dumb: it does not interpret, does not follow
    instructions found in the text, and does not fall back to any default
    when nothing matches — it only ever reports what it can literally find,
    or reports nothing (see tests/point_in_time/test_hostile_content.py).
    """
    match = _REVENUE_PATTERN.search(raw.text)
    if match is None:
        return None
    return float(match.group(1).replace(",", ""))


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
