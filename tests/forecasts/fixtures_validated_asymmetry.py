"""Fixtures for `ValidatedAsymmetryAssessment` golden-case/referential-
integrity/tampering tests. `new_forecasts_bundle()` (tests/forecasts/
fixtures.py) already returns ONE fully unified bundle -- it builds on
`new_underwriting_bundle` -> `new_inside_outside_bundle` ->
`new_synthesis_bundle` -> `new_adversarial_bundle`, so `claims`,
`analyses`, `interpretations`, `validation_assessments`,
`survival_assessments`, `relationships`, `scenario_sets`,
`completeness`, `payoffs`, `forecasts`, and `calendar` are all the SAME
set of repositories -- no separate bundle composition is needed here.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from investment_engine.forecasts import InMemoryValidatedAsymmetryAssessmentRepository
from investment_engine.point_in_time.evidence_lineage import ClaimDirectness
from investment_engine.research import (
    ConcernLevel,
    DimensionAssessment,
    RelationshipCategory,
    RunwayVsCatalystStatus,
    SurvivalAssessment,
    SurvivalDimension,
    SurvivalFinancialFacts,
    SurvivalStatus,
    ValidatorIdentityStatus,
    ValidatorRelationship,
    AssessmentLevel,
    CommitmentStrength,
    RelationshipCurrentStatus,
)
from tests.forecasts.fixtures import make_expected_event, make_forecast, make_ready_causal_analysis, make_scenario_set, new_forecasts_bundle, utc
from tests.research.adversarial_fixtures import make_external_validation_assessment
from tests.underwriting.fixtures import (
    make_completeness_assessment,
    make_expectations_interpretation_via_solved_gap,
    make_full_branch_citations,
    make_payoff_assessment,
)

__all__ = [
    "utc",
    "new_validated_asymmetry_bundle",
    "make_ready_causal_analysis",
    "make_scenario_set",
    "make_completeness_assessment",
    "make_full_branch_citations",
    "make_payoff_assessment",
    "make_forecast",
    "make_expected_event",
    "make_expectations_interpretation_via_solved_gap",
    "make_external_validation_assessment",
    "make_survival_assessment",
    "make_qualifying_relationship",
    "make_non_qualifying_relationship",
]


def new_validated_asymmetry_bundle():
    bundle = new_forecasts_bundle()
    bundle["validated_asymmetry_assessments"] = InMemoryValidatedAsymmetryAssessmentRepository(
        survival_assessments=bundle["survival_assessments"],
        payoff_assessments=bundle["payoffs"],
        scenario_sets=bundle["scenario_sets"],
        completeness_assessments=bundle["completeness"],
        external_validation_assessments=bundle["validation_assessments"],
        validator_relationships=bundle["relationships"],
        expectations_interpretations=bundle["interpretations"],
        forecasts=bundle["forecasts"],
        calendar=bundle["calendar"],
    )
    return bundle


def make_survival_assessment(
    bundle, assessment_id: str, *, company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    as_of_time: dt.datetime, survival_status: SurvivalStatus = SurvivalStatus.PASS,
    status_rationale: Optional[str] = "Adequate liquidity and no near-term threats.",
    cash_runway_months: Optional[float] = None, is_self_funding: Optional[bool] = None,
    financial_facts: Optional[SurvivalFinancialFacts] = None,
) -> SurvivalAssessment:
    """Direct construction (not the shared `research/adversarial_fixtures`
    helper, which hardcodes `is_self_funding=None` and cannot express
    `financial_facts`) -- mirrors `tests/forecasts/test_catalyst_alignment
    .py`'s own precedent of building `SurvivalAssessment` directly when a
    test needs fields the shared fixture does not expose."""
    dimensions = tuple(
        DimensionAssessment(
            dimension=dimension, concern_level=ConcernLevel.UNKNOWN, rationale=None,
            supporting_evidence_claim_ids=(), counterevidence_claim_ids=(),
        )
        for dimension in SurvivalDimension
    )
    assessment = SurvivalAssessment(
        assessment_id=assessment_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        survival_status=survival_status, status_rationale=status_rationale,
        dimensions=dimensions, financial_facts=financial_facts, financial_facts_publicly_available_at=None,
        cash_runway_months=cash_runway_months, is_self_funding=is_self_funding, near_term_debt_maturities=(),
        runway_vs_catalyst_status=RunwayVsCatalystStatus.UNKNOWN,
        referenced_validator_relationship_ids=(), unknowns=(), falsifier=None, confidence=None,
        as_of_time=as_of_time, detected_at=as_of_time, ingested_at=as_of_time, recorded_at=as_of_time,
    )
    bundle["survival_assessments"].add(assessment)
    return assessment


def make_qualifying_relationship(
    bundle, relationship_id: str, *, company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    validator_id: str, publicly_available_at: dt.datetime, claim_id: str,
    category: RelationshipCategory = RelationshipCategory.CUSTOMER_OR_COMMERCIAL,
) -> ValidatorRelationship:
    """A relationship that qualifies (per `research.validation.qualifies`)
    for whichever dimension `category` supports -- NAMED identity (so it
    forms its own independence group keyed by `validator_id`), ACTIVE,
    DIRECT evidence, HIGH domain relevance, and a qualifying commitment
    strength."""
    relationship = ValidatorRelationship(
        relationship_id=relationship_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        validator_identity_status=ValidatorIdentityStatus.NAMED, validator_id=validator_id, validator_type="CUSTOMER",
        validator_credibility=AssessmentLevel.HIGH, domain_relevance=AssessmentLevel.HIGH,
        relationship_type="CUSTOMER", relationship_start=None, relationship_end=None,
        current_status=RelationshipCurrentStatus.ACTIVE,
        diligence_depth=AssessmentLevel.HIGH, economic_exposure=AssessmentLevel.HIGH,
        reputational_exposure=AssessmentLevel.HIGH, recency=AssessmentLevel.HIGH,
        evidence_directness=ClaimDirectness.DIRECT,
        source_ids=(claim_id,), economic_validation_evidence="Disclosed non-cancellable take-or-pay commitment.",
        validator_independence_group=None, confidence=None,
        publicly_available_at=publicly_available_at, ingested_at=publicly_available_at, recorded_at=publicly_available_at,
        relationship_category=category, commitment_strength=CommitmentStrength.NON_CANCELLABLE_COMMITMENT,
    )
    bundle["relationships"].add(relationship)
    return relationship


def make_non_qualifying_relationship(
    bundle, relationship_id: str, *, company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    publicly_available_at: dt.datetime, claim_id: str, category: RelationshipCategory = RelationshipCategory.CUSTOMER_OR_COMMERCIAL,
) -> ValidatorRelationship:
    """A relationship that IS a candidate for `category`'s dimension
    (so it counts toward ASSESSED_ZERO_RELATIONSHIPS-vs-WEAK) but never
    clears `qualifies()` -- weak commitment strength."""
    relationship = ValidatorRelationship(
        relationship_id=relationship_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        validator_identity_status=ValidatorIdentityStatus.UNDISCLOSED, validator_id=None, validator_type="CUSTOMER",
        validator_credibility=AssessmentLevel.UNKNOWN, domain_relevance=AssessmentLevel.HIGH,
        relationship_type="CUSTOMER", relationship_start=None, relationship_end=None,
        current_status=RelationshipCurrentStatus.ACTIVE,
        diligence_depth=AssessmentLevel.UNKNOWN, economic_exposure=AssessmentLevel.UNKNOWN,
        reputational_exposure=AssessmentLevel.UNKNOWN, recency=AssessmentLevel.UNKNOWN,
        evidence_directness=ClaimDirectness.DIRECT,
        source_ids=(claim_id,), economic_validation_evidence=None,
        validator_independence_group=None, confidence=None,
        publicly_available_at=publicly_available_at, ingested_at=publicly_available_at, recorded_at=publicly_available_at,
        relationship_category=category, commitment_strength=CommitmentStrength.EXPRESSED_INTEREST_OR_PASSIVE,
    )
    bundle["relationships"].add(relationship)
    return relationship
