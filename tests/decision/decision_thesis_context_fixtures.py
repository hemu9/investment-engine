"""Fixtures for `DecisionThesisContext` tests. `new_counterfactual_bundle()`
(tests/counterfactuals/fixtures.py) already returns one fully unified
bundle spanning change_discovery, research, underwriting, forecasts,
thesis, decision, and counterfactuals -- this module adds only the new
`AlternativeHypothesis`/`ExpectationsMap`/`ThesisVariantPerceptionAssessment`/
`DecisionThesisContext` repository wiring, reusing the SAME underlying
`claims`/`interpretations`/`challenges`/`thesis_versions`/
`human_decisions` repositories a real `ThesisVersion`/`HumanDecision` in
this bundle was already built against.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from tests.counterfactuals.fixtures import make_decision_counterfactual, make_human_decision, new_counterfactual_bundle, utc
from tests.thesis.fixtures import make_change_candidate, make_thesis_version

from investment_engine.decision.decision_thesis_context import DecisionThesisContext, InMemoryDecisionThesisContextRepository
from investment_engine.research.alternative_hypothesis import AlternativeHypothesis, AlternativeHypothesisStatus, InMemoryAlternativeHypothesisRepository
from investment_engine.research.expectations_map import ExpectationsMap, InMemoryExpectationsMapRepository
from investment_engine.thesis.variant_perception import (
    InMemoryThesisVariantPerceptionAssessmentRepository,
    ThesisAlternativeRelationship,
    ThesisVariantPerceptionAssessment,
)

__all__ = [
    "utc",
    "new_decision_thesis_context_bundle",
    "make_change_candidate",
    "make_thesis_version",
    "make_human_decision",
    "make_decision_counterfactual",
    "make_hypothesis",
    "make_expectations_map",
    "make_assessment",
]


def new_decision_thesis_context_bundle():
    bundle = new_counterfactual_bundle()
    hypotheses = InMemoryAlternativeHypothesisRepository(
        bundle["claims"], bundle["interpretations"], bundle["challenges"],
    )
    expectations_maps = InMemoryExpectationsMapRepository(
        bundle["interpretations"], bundle["expectations_gaps"],
        research_syntheses=bundle.get("syntheses"), alternative_hypotheses=hypotheses,
    )
    variant_perception_assessments = InMemoryThesisVariantPerceptionAssessmentRepository(
        bundle["thesis_versions"], hypotheses, expectations_maps,
    )
    decision_thesis_contexts = InMemoryDecisionThesisContextRepository(
        bundle["human_decisions"], variant_perception_assessments, expectations_maps,
    )
    bundle["hypotheses"] = hypotheses
    bundle["expectations_maps"] = expectations_maps
    bundle["variant_perception_assessments"] = variant_perception_assessments
    bundle["decision_thesis_contexts"] = decision_thesis_contexts
    return bundle


def make_hypothesis(
    bundle, hypothesis_id: str, *, company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    statement: str, mechanism: str, challenged_consensus_assumption: str,
    reflected_in_price: Optional[bool] = None, status: AlternativeHypothesisStatus = AlternativeHypothesisStatus.OPEN,
    as_of: dt.datetime,
) -> AlternativeHypothesis:
    hypothesis = AlternativeHypothesis(
        hypothesis_id=hypothesis_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        statement=statement, mechanism=mechanism, challenged_consensus_assumption=challenged_consensus_assumption,
        expectations_interpretation_id=None,
        supporting_evidence_claim_ids=(), contradicting_evidence_claim_ids=(),
        supporting_adversarial_challenge_ids=(), source_change_candidate_id=None,
        required_assumptions=(), expected_observable_consequences=(), falsifiers=(),
        catalysts_and_timing=None, valuation_consequence_if_true="Currently unquantifiable.",
        reflected_in_price=reflected_in_price, status=status, confidence=None,
        as_of_time=as_of, detected_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )
    bundle["hypotheses"].add(hypothesis)
    return hypothesis


def make_expectations_map(
    bundle, map_id: str, *, company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    alternative_hypothesis_ids: tuple[str, ...] = (), as_of: dt.datetime,
) -> ExpectationsMap:
    expectations_map = ExpectationsMap(
        map_id=map_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        expectations_interpretation_id=None, research_synthesis_id=None,
        alternative_hypothesis_ids=alternative_hypothesis_ids,
        treated_as_meaningful_market_expectation=None, reverse_dcf_gap_status=None,
        valuation_date_gap_days=None, fundamentals_effective_at=None, unresolved_ambiguities=(),
        as_of_time=as_of, detected_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )
    bundle["expectations_maps"].add(expectations_map)
    return expectations_map


def make_assessment(
    bundle, assessment_id: str, *, thesis_version_id: str, expectations_map_id: Optional[str] = None,
    alternative_relationships: tuple[ThesisAlternativeRelationship, ...] = (),
    unaddressed_alternative_hypothesis_ids: tuple[str, ...] = (),
    company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1", as_of: dt.datetime,
) -> ThesisVariantPerceptionAssessment:
    assessment = ThesisVariantPerceptionAssessment(
        assessment_id=assessment_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        thesis_version_id=thesis_version_id, expectations_map_id=expectations_map_id,
        alternative_relationships=alternative_relationships,
        unaddressed_alternative_hypothesis_ids=unaddressed_alternative_hypothesis_ids,
        as_of_time=as_of, detected_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )
    bundle["variant_perception_assessments"].add(assessment)
    return assessment
