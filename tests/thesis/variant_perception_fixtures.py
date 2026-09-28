"""Fixtures for `ThesisVariantPerceptionAssessment` tests. Builds on
`tests/thesis/fixtures.py::new_thesis_bundle()` (itself built on
`new_validated_asymmetry_bundle()` -> ... -> `new_adversarial_bundle()`),
so `claims`/`interpretations`/`challenges`/`expectations_gaps` are
already the SAME repositories a real `ThesisVersion` in this bundle was
built against -- no separate bundle composition needed, matching every
other fixtures module in this codebase.

`_build_minimal_thesis_ingredients`/`make_thesis_version` are imported
directly from `tests.thesis.test_thesis_version`, exactly like
`tests/decision/test_thesis_comparison.py`, `tests/decision/
test_human_decision.py`, and others already do -- an established,
repeated precedent in this test suite, not a new one introduced here.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from tests.thesis.fixtures import new_thesis_bundle, utc
from tests.thesis.test_thesis_version import _build_minimal_thesis_ingredients, make_thesis_version

from investment_engine.research import InMemoryResearchSynthesisRepository, ResearchSynthesizer
from investment_engine.research.alternative_hypothesis import AlternativeHypothesis, AlternativeHypothesisStatus, InMemoryAlternativeHypothesisRepository
from investment_engine.research.alternative_hypothesis_analyst import AlternativeHypothesisAnalyst
from investment_engine.research.expectations_map import ExpectationsMap, InMemoryExpectationsMapRepository
from investment_engine.thesis.variant_perception import InMemoryThesisVariantPerceptionAssessmentRepository

__all__ = [
    "utc",
    "new_variant_perception_bundle",
    "build_minimal_thesis",
    "make_hypothesis",
    "make_expectations_map",
]


def new_variant_perception_bundle():
    bundle = new_thesis_bundle()
    hypotheses = InMemoryAlternativeHypothesisRepository(
        bundle["claims"], bundle["interpretations"], bundle["challenges"],
    )
    expectations_maps = InMemoryExpectationsMapRepository(
        bundle["interpretations"], bundle["expectations_gaps"],
        research_syntheses=bundle.get("syntheses"), alternative_hypotheses=hypotheses,
    )
    assessments = InMemoryThesisVariantPerceptionAssessmentRepository(
        bundle["thesis_versions"], hypotheses, expectations_maps,
    )
    bundle["hypotheses"] = hypotheses
    bundle["expectations_maps"] = expectations_maps
    bundle["variant_perception_assessments"] = assessments
    return bundle


def build_minimal_thesis(
    bundle, thesis_version_id: str, *, ca_id: str = "CA-1", ss_id: str = "SS-1",
    survival_id: str = "SURV-1", vaa_id: str = "VAA-1",
    company_id: str = "COMPANY-1", security_id: str = "SEC-1", as_of: dt.datetime,
):
    """The smallest real object graph that legally produces a
    `ThesisVersion`, then the `ThesisVersion` itself -- mirrors
    `test_thesis_version.py`'s own `ThesisVersionRepositoryHappyPathTests`
    precedent exactly."""
    ingredients = _build_minimal_thesis_ingredients(
        bundle, ca_id=ca_id, ss_id=ss_id, survival_id=survival_id, vaa_id=vaa_id,
        company_id=company_id, security_id=security_id, as_of=as_of,
    )
    thesis = make_thesis_version(
        bundle, thesis_version_id, scenario_set_id=ss_id, validated_asymmetry_assessment_id=vaa_id,
        as_of=ingredients["as_of"], company_id=company_id, security_id=security_id,
    )
    return thesis


def make_hypothesis(
    bundle, hypothesis_id: str, *, company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    statement: str, mechanism: str, challenged_consensus_assumption: str,
    reflected_in_price: Optional[bool] = None, status: AlternativeHypothesisStatus = AlternativeHypothesisStatus.OPEN,
    as_of: dt.datetime,
) -> AlternativeHypothesis:
    """Direct construction (not the Analyst) -- a `ThesisVariantPerceptionAssessment`
    consumes an already-real `AlternativeHypothesis`; how that hypothesis
    itself was produced (Analyst-mediated or, as here, directly
    constructed for test control over `reflected_in_price`) is out of
    scope for these tests."""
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
    """A minimal `ExpectationsMap` with no ReverseDCF evidence attached
    (`expectations_interpretation_id=None`) -- these tests are about the
    alternative-hypothesis roster and the audit invariant, not about
    ReverseDCF freshness (already covered by `test_expectations_map.py`)."""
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
