"""Synthetic fixtures for Adversarial Analyst tests. Builds on
tests/research/causal_fixtures.py (so `CausalAnalysis`/claims share one
underlying claims/documents repository) and adds `ValidatorRelationship`/
`SurvivalAssessment`/`ExpectationsInterpretation` repositories on that
SAME claims repository, plus helpers to construct real context objects
for a single COMPANY-1/SEC-1 target so association tests have a genuine
mismatch to detect.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle
from tests.point_in_time.fixtures import make_document, utc
from tests.research.causal_fixtures import add_fact_claim, new_causal_bundle
from tests.research.survival_fixtures import add_validator_relationship

from investment_engine.change_discovery.enums import Direction
from investment_engine.expectations import ReverseDCFAssumptions, TargetVariable
from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository
from investment_engine.research import (
    AdversarialAnalyst,
    AssessmentLevel,
    CausalAnalysis,
    CausalEdge,
    ConcernLevel,
    DimensionAssessment,
    ExpectationsInterpretation,
    ExternalValidationAssessment,
    InMemoryAdversarialAssessmentRepository,
    InMemoryAdversarialChallengeRepository,
    InMemoryExpectationsInterpretationRepository,
    InMemoryExternalValidationAssessmentRepository,
    InMemorySurvivalAssessmentRepository,
    InMemoryValidatorRelationshipRepository,
    ObservedChange,
    ObservedChangeProvenance,
    PossibleCause,
    RunwayVsCatalystStatus,
    SurvivalAssessment,
    SurvivalDimension,
    SurvivalStatus,
)

__all__ = [
    "utc", "make_document", "add_fact_claim", "add_validator_relationship", "new_adversarial_bundle",
    "make_causal_analysis", "make_expectations_interpretation", "make_survival_assessment",
    "make_external_validation_assessment", "solve_gap",
]


def new_adversarial_bundle(semantic_fn):
    bundle = new_causal_bundle(lambda inputs: {
        "observed_change": "x", "possible_causes": [], "preferred_cause_id": None,
        "preferred_explanation_rationale": None, "persistence": None, "financial_consequences": None, "unknowns": [],
    })
    metric_observations = InMemoryMetricObservationRepository(bundle["documents"], bundle["chunks"])
    relationships = InMemoryValidatorRelationshipRepository(bundle["claims"])
    survival_assessments = InMemorySurvivalAssessmentRepository(bundle["claims"], relationships, metric_observations)
    validation_assessments = InMemoryExternalValidationAssessmentRepository(relationships)

    engine_bundle = new_engine_bundle()
    interpretations = InMemoryExpectationsInterpretationRepository(
        engine_bundle["expectations_gaps"], bundle["claims"], bundle["analyses"],
    )

    challenges = InMemoryAdversarialChallengeRepository(
        bundle["claims"], bundle["analyses"], interpretations, relationships, survival_assessments,
    )
    adversarial_assessments = InMemoryAdversarialAssessmentRepository(challenges, bundle["analyses"])
    analyst = AdversarialAnalyst(challenges=challenges, assessments=adversarial_assessments, semantic_fn=semantic_fn)

    bundle["metric_observations"] = metric_observations
    bundle["relationships"] = relationships
    bundle["survival_assessments"] = survival_assessments
    bundle["validation_assessments"] = validation_assessments
    bundle["adversarial_assessments"] = adversarial_assessments
    bundle["engine_bundle"] = engine_bundle
    bundle["expectations_gaps"] = engine_bundle["expectations_gaps"]
    bundle["reverse_dcf_engine"] = engine_bundle["engine"]
    bundle["interpretations"] = interpretations
    bundle["challenges"] = challenges
    bundle["adversarial_analyst"] = analyst
    return bundle


def make_causal_analysis(
    bundle, analysis_id: str, *, company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    edge_ids: tuple[str, ...] = ("EDGE-1",), evidence_claim_id: str, as_of_time: dt.datetime,
) -> CausalAnalysis:
    edges = tuple(
        CausalEdge(
            edge_id=edge_id, run_id="fixture-run", methodology_version="methodology_v2.2",
            from_node="ORDERS_INCREASE", to_node="REVENUE_GROWTH", relationship="drives",
            direction=Direction.INCREASE,
            evidence_ids=(evidence_claim_id,), contradictory_evidence_ids=(),
            confidence=0.6, falsification_condition="Orders growth reverses within two quarters.",
        )
        for edge_id in edge_ids
    )
    cause = PossibleCause(cause_id="CAUSE-1", description="Durable demand increase.", edges=edges)
    analysis = CausalAnalysis(
        analysis_id=analysis_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id, change_candidate_id=None, event_repricing_id=None,
        observed_change=ObservedChange(description="Orders increased 20% QoQ.", provenance=ObservedChangeProvenance.LLM_DESCRIBED),
        possible_causes=(cause,), preferred_cause_id=None, preferred_explanation_rationale=None,
        persistence=None, financial_consequences=None, unknowns=(),
        as_of_time=as_of_time, detected_at=as_of_time, ingested_at=as_of_time, recorded_at=as_of_time,
    )
    bundle["analyses"].add(analysis)
    return analysis


def _assumptions(**overrides) -> ReverseDCFAssumptions:
    defaults = dict(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
        discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
        fixed_terminal_growth=0.03,
    )
    defaults.update(overrides)
    return ReverseDCFAssumptions(**defaults)


def solve_gap(bundle, *, company_id: str = "COMPANY-1", security_id: str = "SEC-1", as_of: dt.datetime, **assumption_overrides):
    """Solves a genuine `ExpectationsGap` via the real, frozen Phase 4
    `ReverseDCFEngine` — matching test_expectations_analyst.py's own
    precedent of never hand-building a stand-in Phase 4 object."""
    engine_bundle = bundle["engine_bundle"]
    add_metric(engine_bundle, "OBS-REVENUE", "REVENUE", company_id, 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_metric(engine_bundle, "OBS-NET-DEBT", "NET_DEBT", company_id, 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_metric(engine_bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", company_id, 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_price(engine_bundle, "OBS-PRICE", security_id, dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))
    return bundle["reverse_dcf_engine"].evaluate(
        company_id=company_id, security_id=security_id, as_of=as_of, assumptions=_assumptions(**assumption_overrides),
    )


def make_expectations_interpretation(
    bundle, interpretation_id: str, gap, *, as_of_time: dt.datetime, interpretation_text: str = "Conditional interpretation of the reverse-DCF scalar.",
    **overrides,
) -> ExpectationsInterpretation:
    defaults = dict(
        interpretation_id=interpretation_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        expectations_gap_id=gap.expectations_gap_id, company_id=gap.company_id, security_id=gap.security_id,
        interpretation_text=interpretation_text,
        identifiability_status=gap.identifiability.status if gap.identifiability is not None else None,
        model_applicability=gap.identifiability.model_applicability if gap.identifiability is not None else None,
        consensus_status=gap.consensus_and_internal_status,
        business_evidence_claim_ids=(), evidence_against_interpretation=(), supporting_causal_edge_ids=(),
        causal_analysis_id=None, unknowns=(), falsifier=None, confidence=None, potential_mismatch_note=None,
        as_of_time=as_of_time, detected_at=as_of_time, ingested_at=as_of_time, recorded_at=as_of_time,
    )
    defaults.update(overrides)
    interpretation = ExpectationsInterpretation(**defaults)
    bundle["interpretations"].add(interpretation)
    return interpretation


def make_survival_assessment(
    bundle, assessment_id: str, *, company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    as_of_time: dt.datetime, survival_status: SurvivalStatus = SurvivalStatus.PASS,
    status_rationale: Optional[str] = "Adequate liquidity and no near-term threats.",
    cash_runway_months: Optional[float] = None, dims_overrides: Optional[dict] = None,
) -> SurvivalAssessment:
    dims_overrides = dims_overrides or {}
    dimensions = tuple(
        dims_overrides.get(dimension, DimensionAssessment(
            dimension=dimension, concern_level=ConcernLevel.UNKNOWN, rationale=None,
            supporting_evidence_claim_ids=(), counterevidence_claim_ids=(),
        ))
        for dimension in SurvivalDimension
    )
    assessment = SurvivalAssessment(
        assessment_id=assessment_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        survival_status=survival_status, status_rationale=status_rationale,
        dimensions=dimensions, financial_facts=None, financial_facts_publicly_available_at=None,
        cash_runway_months=cash_runway_months, is_self_funding=None, near_term_debt_maturities=(),
        runway_vs_catalyst_status=RunwayVsCatalystStatus.UNKNOWN,
        referenced_validator_relationship_ids=(), unknowns=(), falsifier=None, confidence=None,
        as_of_time=as_of_time, detected_at=as_of_time, ingested_at=as_of_time, recorded_at=as_of_time,
    )
    bundle["survival_assessments"].add(assessment)
    return assessment


def make_external_validation_assessment(
    bundle, assessment_id: str, *, company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    relationship_ids: tuple[str, ...] = (), unknowns: tuple[str, ...] = (), as_of_time: dt.datetime,
) -> ExternalValidationAssessment:
    assessment = ExternalValidationAssessment(
        assessment_id=assessment_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        relationship_ids=relationship_ids, unknowns=unknowns,
        as_of_time=as_of_time, detected_at=as_of_time, ingested_at=as_of_time, recorded_at=as_of_time,
    )
    bundle["validation_assessments"].add(assessment)
    return assessment
