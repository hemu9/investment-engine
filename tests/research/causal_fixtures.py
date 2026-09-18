"""Synthetic fixtures for Causal Analyst tests. Builds on
tests/research/fixtures.py and tests/point_in_time/fixtures.py, plus
minimal direct construction of Phase 2 ChangeCandidate / Phase 3
EventRepricing objects (no full engine run needed — the Causal Analyst
consumes already-resolved objects, so tests construct them directly,
exactly like Phase 3/4's own "ConstructionInvariantTests" do).
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from tests.point_in_time.fixtures import make_document, utc
from tests.research.fixtures import new_extractor_bundle

from investment_engine.change_discovery.change_candidate import ChangeCandidate, InMemoryChangeCandidateRepository
from investment_engine.change_discovery.enums import (
    ChangeFamily,
    ComparabilityStatus,
    Direction,
    EvidenceQuality,
    MaterialityStatus,
    NoveltyStatus,
    PersistenceHypothesis,
    CandidateStatus,
)
from investment_engine.point_in_time.metrics import MetricValueCategory
from investment_engine.repricing.enums import (
    EconomicInterpretabilityStatus,
    RepricingClassification,
    ValuationConsensusStatus,
)
from investment_engine.repricing.event_repricing import EventRepricing, InMemoryEventRepricingRepository
from investment_engine.research import (
    CausalAnalyst,
    InMemoryCausalAnalysisRepository,
)
from investment_engine.research.claims import EvidenceReference, ResearchClaim

__all__ = ["utc", "make_document", "new_causal_bundle", "make_change_candidate", "make_event_repricing", "add_fact_claim"]


def new_causal_bundle(semantic_fn):
    bundle = new_extractor_bundle(lambda raw: {"facts": [], "inferences": [], "unknowns": [], "contradicting_evidence": [], "source_ids": [], "confidence": None})
    change_candidates = InMemoryChangeCandidateRepository()
    event_repricings = InMemoryEventRepricingRepository()
    analyses = InMemoryCausalAnalysisRepository(bundle["claims"], event_repricings, change_candidates)
    analyst = CausalAnalyst(analyses=analyses, semantic_fn=semantic_fn)
    bundle["change_candidates"] = change_candidates
    bundle["event_repricings"] = event_repricings
    bundle["analyses"] = analyses
    bundle["analyst"] = analyst
    return bundle


def add_fact_claim(
    bundle, claim_id: str, document_id: str, text: str, *, company_id: str = "COMPANY-1",
    security_id: Optional[str] = "SEC-1", publicly_available_at: dt.datetime, extracted_at: Optional[dt.datetime] = None,
) -> ResearchClaim:
    extracted_at = extracted_at or publicly_available_at
    document = make_document(document_id, text, publicly_available_at=publicly_available_at, ingested_at=publicly_available_at, recorded_at=publicly_available_at)
    bundle["documents"].add(document)
    claim = ResearchClaim(
        claim_id=claim_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        category=MetricValueCategory.FACT,
        company_id=company_id, security_id=security_id, change_candidate_id=None,
        claim_type="OTHER", claim_text=text,
        supporting_evidence=(EvidenceReference(source_id=document_id),), counterevidence=(),
        publicly_available_at=publicly_available_at, ingested_at=extracted_at, recorded_at=extracted_at,
    )
    bundle["claims"].add(claim)
    return claim


def make_change_candidate(
    candidate_id: str, *, company_id: str = "COMPANY-1", security_id: str = "SEC-1",
    evaluation_as_of: dt.datetime, change_summary: str = "Orders grew.",
) -> ChangeCandidate:
    return ChangeCandidate(
        candidate_id=candidate_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id, metric_id="ORDERS",
        change_family=ChangeFamily.ORDERS, change_summary=change_summary,
        detected_at=evaluation_as_of, event_time=evaluation_as_of, publicly_available_at=evaluation_as_of,
        evaluation_as_of=evaluation_as_of,
        current_state=None, prior_state=None, historical_baselines=(),
        comparability_status=ComparabilityStatus.UNKNOWN, magnitude=None, direction=Direction.INCREASE,
        persistence_hypothesis=PersistenceHypothesis.UNKNOWN, novelty=NoveltyStatus.UNKNOWN,
        primary_source_ids=(), secondary_source_ids=(), evidence_quality=EvidenceQuality.UNKNOWN,
        materiality_status=MaterialityStatus.NEEDS_RESEARCH, data_health_status=None,
        status=CandidateStatus.PENDING,
    )


def make_event_repricing(
    event_repricing_id: str, *, company_id: str = "COMPANY-1", security_id: str = "SEC-1",
    event_reference_id: Optional[str] = None, evaluation_as_of: dt.datetime,
    economic_interpretability: EconomicInterpretabilityStatus = EconomicInterpretabilityStatus.UNKNOWN,
    overlapping_event_reference_ids: Optional[tuple[str, ...]] = None,
    session_state_is_normal: Optional[bool] = None,
    event_day_return: Optional[float] = 0.05,
) -> EventRepricing:
    return EventRepricing(
        event_repricing_id=event_repricing_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id, event_reference_id=event_reference_id,
        event_time=evaluation_as_of, detected_at=evaluation_as_of, evaluation_as_of=evaluation_as_of,
        event_session_date=evaluation_as_of.date(), prior_session_date=evaluation_as_of.date() - dt.timedelta(days=1),
        prior_close=100.0, event_close=100.0 * (1 + (event_day_return or 0.0)), event_day_return=event_day_return,
        one_day_session_date=None, one_day_return=None, one_day_blocking_reason=None,
        five_day_session_date=None, five_day_return=None, five_day_blocking_reason=None,
        market_benchmark_security_id=None, market_excess_return=None, market_excess_blocking_reason=None,
        sector=None, sector_benchmark_security_id=None, sector_excess_return=None, sector_excess_blocking_reason=None,
        pre_event_valuation=None, post_event_valuation=None, pre_event_consensus=None, post_event_consensus=None,
        valuation_consensus_status=ValuationConsensusStatus.NOT_YET_ASSESSED,
        classification=RepricingClassification.UNKNOWN, blocking_reason=None, data_health_status=None,
        primary_source_ids=(), secondary_source_ids=(),
        economic_interpretability=economic_interpretability,
        overlapping_event_reference_ids=overlapping_event_reference_ids,
        session_state_is_normal=session_state_is_normal,
    )
