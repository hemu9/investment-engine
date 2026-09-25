"""Fixtures for `DecisionOutcome`/`PostmortemAssessment` tests.
`new_counterfactual_bundle()` (tests/counterfactuals/fixtures.py) already
returns one fully unified bundle spanning change_discovery, research,
underwriting, forecasts, thesis, decision, and counterfactuals -- this
module adds only the price-observation infrastructure (not part of any
existing bundle in that chain) and the new
`DecisionOutcomeRepository`/`PostmortemAssessmentRepository` wiring.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from investment_engine.outcomes import (
    AttributionStatus,
    DecisionOutcome,
    DirectionalJudgment,
    InMemoryDecisionOutcomeRepository,
    InMemoryPostmortemAssessmentRepository,
    OutcomeHorizon,
    OutcomeQualityJudgment,
    PostmortemAssessment,
)
from investment_engine.open_world_discovery.evaluation import JudgmentValue
from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
from investment_engine.repricing import InMemoryPriceObservationRepository, PriceAdjustmentBasis, PriceObservation
from tests.counterfactuals.fixtures import make_decision_counterfactual, new_counterfactual_bundle, utc
from tests.decision.fixtures import make_human_decision
from tests.point_in_time.fixtures import make_document
from tests.thesis.fixtures import make_thesis_version

__all__ = [
    "utc",
    "new_outcomes_bundle",
    "make_human_decision",
    "make_decision_counterfactual",
    "make_thesis_version",
    "add_price",
    "make_decision_outcome",
    "make_postmortem_assessment",
]


def new_outcomes_bundle():
    # Deliberately separate, price-scoped document/chunk repositories --
    # NOT bundle["documents"]/bundle["chunks"], which already exist
    # upstream in this same bundle chain (research/causal_fixtures.py's
    # own evidence-claim documents) and must not be clobbered.
    bundle = new_counterfactual_bundle()
    price_documents = InMemorySourceDocumentRepository()
    price_chunks = InMemorySourceChunkRepository(price_documents)
    prices = InMemoryPriceObservationRepository(price_documents, price_chunks)
    bundle["price_documents"] = price_documents
    bundle["price_chunks"] = price_chunks
    bundle["prices"] = prices
    bundle["decision_outcomes"] = InMemoryDecisionOutcomeRepository(
        human_decisions=bundle["human_decisions"], prices=prices,
        forecasts=bundle["forecasts"], expected_events=bundle["calendar"], thesis_versions=bundle["thesis_versions"],
    )
    bundle["postmortems"] = InMemoryPostmortemAssessmentRepository(
        decision_outcomes=bundle["decision_outcomes"], decision_counterfactuals=bundle["decision_counterfactuals"],
    )
    return bundle


def add_price(
    bundle, observation_id: str, security_id: str, trading_date: dt.date, close_price: float, *,
    publicly_available_at: dt.datetime,
    adjustment_basis: PriceAdjustmentBasis = PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
    claim_id: Optional[str] = None,
    ingested_at: Optional[dt.datetime] = None, recorded_at: Optional[dt.datetime] = None,
) -> PriceObservation:
    ingested_at = ingested_at or publicly_available_at
    recorded_at = recorded_at or ingested_at
    doc_id = f"PRICE-DOC-{observation_id}"
    bundle["price_documents"].add(
        make_document(
            doc_id, f"price feed record {observation_id}",
            publicly_available_at=publicly_available_at, ingested_at=ingested_at, recorded_at=recorded_at,
            source_type="PROVIDER_FEED",
        )
    )
    observation = PriceObservation(
        observation_id=observation_id, security_id=security_id, trading_date=trading_date, close_price=close_price,
        adjustment_basis=adjustment_basis, publicly_available_at=publicly_available_at,
        ingested_at=ingested_at, recorded_at=recorded_at, claim_id=claim_id, source_id=doc_id,
    )
    bundle["prices"].add(observation)
    return observation


def make_decision_outcome(
    bundle, decision_outcome_id: str, *, decision_id: str, horizon_label: OutcomeHorizon = OutcomeHorizon.HORIZON_30D,
    entry_price_observation_id: Optional[str] = None, horizon_price_observation_id: Optional[str] = None,
    absolute_return: Optional[float] = None,
    benchmark_security_id: Optional[str] = None,
    benchmark_entry_price_observation_id: Optional[str] = None,
    benchmark_horizon_price_observation_id: Optional[str] = None,
    market_relative_return: Optional[float] = None,
    referenced_forecast_ids: tuple[str, ...] = (), referenced_expected_event_ids: tuple[str, ...] = (),
    later_thesis_version_id: Optional[str] = None,
    as_of: dt.datetime,
    **overrides,
) -> DecisionOutcome:
    defaults = dict(
        decision_outcome_id=decision_outcome_id, decision_id=decision_id, horizon_label=horizon_label,
        run_id="fixture-run", methodology_version="methodology_v2.4",
        entry_price_observation_id=entry_price_observation_id, horizon_price_observation_id=horizon_price_observation_id,
        absolute_return=absolute_return,
        benchmark_security_id=benchmark_security_id,
        benchmark_entry_price_observation_id=benchmark_entry_price_observation_id,
        benchmark_horizon_price_observation_id=benchmark_horizon_price_observation_id,
        market_relative_return=market_relative_return,
        referenced_forecast_ids=referenced_forecast_ids, referenced_expected_event_ids=referenced_expected_event_ids,
        later_thesis_version_id=later_thesis_version_id,
        as_of_time=as_of, detected_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )
    defaults.update(overrides)
    outcome = DecisionOutcome(**defaults)
    bundle["decision_outcomes"].add(outcome)
    return outcome


def make_postmortem_assessment(
    bundle, postmortem_assessment_id: str, *, decision_outcome_id: str, decision_id: str,
    outcome_quality: OutcomeQualityJudgment = OutcomeQualityJudgment.NOT_EVALUABLE,
    outcome_quality_rationale: str = "Placeholder rationale for fixture default.",
    process_quality: JudgmentValue = JudgmentValue.NOT_EVALUABLE,
    process_quality_basis: str = "Placeholder ex-ante basis for fixture default.",
    fundamental_outcome_judgment: DirectionalJudgment = DirectionalJudgment.NOT_EVALUABLE,
    forecast_calibration_judgment: DirectionalJudgment = DirectionalJudgment.NOT_EVALUABLE,
    expectations_outcome_judgment: DirectionalJudgment = DirectionalJudgment.NOT_EVALUABLE,
    thesis_forecast_rationale: str = "Placeholder thesis/forecast rationale for fixture default.",
    attribution_status: AttributionStatus = AttributionStatus.NOT_EVALUABLE,
    attribution_rationale: str = "Placeholder attribution rationale for fixture default.",
    counterfactual_comparison_ids: tuple[str, ...] = (),
    counterfactual_rationale: Optional[str] = None,
    lesson_category: Optional[str] = None,
    lesson_rationale: Optional[str] = None,
    recorded_at: dt.datetime,
    **overrides,
) -> PostmortemAssessment:
    defaults = dict(
        postmortem_assessment_id=postmortem_assessment_id, decision_outcome_id=decision_outcome_id, decision_id=decision_id,
        methodology_version="methodology_v2.4",
        outcome_quality=outcome_quality, outcome_quality_rationale=outcome_quality_rationale,
        process_quality=process_quality, process_quality_basis=process_quality_basis,
        fundamental_outcome_judgment=fundamental_outcome_judgment,
        forecast_calibration_judgment=forecast_calibration_judgment,
        expectations_outcome_judgment=expectations_outcome_judgment,
        thesis_forecast_rationale=thesis_forecast_rationale,
        attribution_status=attribution_status, attribution_rationale=attribution_rationale,
        counterfactual_comparison_ids=counterfactual_comparison_ids, counterfactual_rationale=counterfactual_rationale,
        lesson_category=lesson_category, lesson_rationale=lesson_rationale,
        recorded_at=recorded_at,
    )
    defaults.update(overrides)
    assessment = PostmortemAssessment(**defaults)
    bundle["postmortems"].add(assessment)
    return assessment
